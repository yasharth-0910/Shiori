# ruff: noqa: E501
"""Heading survey for planning v0.3.0 (read-only; no model, no cloud call, no OCR).

    uv run python -m eval.heading_survey

Reads the cached text-layer sentences in data/processed/<doc_id>/sentences_textlayer.json
(written by eval.repo_scan; text_orig and text_norm interleaved) for every manifest row whose
issuer is not in the test split of data/eval/splits.json, and writes
data/cache/analysis/heading_survey.md (gitignored) with four sections:

1. size per document and what translating it would cost
2. heading wordings, grouped, and whether today's cues already match them
3. title by shape (largest font on page 1) on the 15 labeled dev documents
4. issuer by place-name pattern on the 15 labeled dev documents

Heading sentences are the segmenter's own: segment.parse_marker, segment._push and
segment._title replayed over the cached sentences in order (the stored section_titles come
from the same code). The cache has no table flags, so table numbering is not kept apart.
Text from restricted or unknown documents is never written: a wording seen only there gets
a count and doc id prefixes. The open marker is license_class == "open", as eval.silver --open-only.
"""

import ast
import json
import re
import statistics
import subprocess
import sys
import time
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pymupdf
from shiori_core import doctype
from shiori_core.extract import rules
from shiori_core.fields import SPECS, UNMAPPED_CUES
from shiori_core.models import EXTRACTOR_VERSION
from shiori_core.normalize import normalize
from shiori_core.segment import _is_ijo, _is_ki, _push, _title, parse_marker

from collector.manifest import ManifestRow, read_rows
from eval.silver.agree import similar
from eval.silver.config import FUZZY_SHORT

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "cache" / "analysis" / "heading_survey.md"
PROCESSED = ROOT / "data" / "processed"
SPLITS = ROOT / "data" / "eval" / "splits.json"
DEV_LABELS = ROOT / "data" / "eval" / "dev" / "labels"
RULES_RUN = (
    ROOT / "eval" / "reports" / "run_issuer_after.json"
)  # latest dev run (2026-11-23), rules extractor
SCAN = ROOT / "data" / "cache" / "rules_title_issuer_scan.txt"
TRANSLATION_CHECK = ROOT / "data" / "cache" / "translation_check"
SPEED = "docs/speed_analysis.md"
FEASIBILITY = "eval/reports/model_feasibility.md"
CUE_FILES = (
    "core/shiori_core/fields.py",
    "core/shiori_core/extract/rules.py",
    "core/shiori_core/doctype.py",
)
LABEL_LINE_MAX = 20  # an unnumbered sentence this short, without 。 or digits, counts as a label line
TOP = 40

_JA = re.compile(r"[぀-ヿ一-鿿々]")
_JA_RUN = re.compile(r"[぀-ヿ一-鿿々]{2,}")
_CLASS = re.compile(r"\[[^\]]*\]")
# 京都府, 東京都 and 北海道 first, or the lazy forms would stop at 京都 or find 水道.
PLACE = re.compile(
    r"北海道|東京都|京都府|大阪府|[一-鿿]{2,3}県|[一-鿿々ヶ]{1,5}?[市町村]"
)


@dataclass
class Group:
    docs: set[str] = field(default_factory=set)
    open_docs: set[str] = field(default_factory=set)
    kinds: set[str] = field(default_factory=set)


def ws(s: str) -> str:
    return re.sub(r"\s+", "", s)


def form_of(s: str) -> str:
    """NFKC, no whitespace, no trailing colon. Numbering is already gone (heading titles
    come from segment._title; label lines have no marker by definition)."""
    return ws(unicodedata.normalize("NFKC", s)).rstrip(":：")


# --- cues ---------------------------------------------------------------------------


def schema_cues() -> list[str]:
    """Heading cues column of the field table in docs/field_schema.md (Japanese entries only)."""
    out = []
    for line in (ROOT / "docs" / "field_schema.md").read_text().splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 5 and cells[1].startswith("`"):
            out += [c.strip() for c in cells[4].split(",") if _JA.search(c)]
    return out


def code_cues() -> list[re.Pattern]:
    """Every pattern or cue string the three cue files hold: module-level values (f-strings
    already joined) and string constants inside functions. Only patterns with 2+ literal
    Japanese characters outside a [...] class count, so generic shapes like a name pattern
    do not match every heading. Strings that do not compile as a regex give their Japanese runs."""
    raw: list[str | re.Pattern] = []

    def walk(v: object) -> None:
        if isinstance(v, (str, re.Pattern)):
            raw.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(k)
                walk(x)
        elif isinstance(v, (tuple, list, set, frozenset)):
            for x in v:
                walk(x)

    for mod in (rules, doctype):
        for name, v in vars(mod).items():
            if not name.startswith("__"):
                walk(v)
    walk([s.cues for s in SPECS])
    walk(UNMAPPED_CUES)
    for f in CUE_FILES:
        tree = ast.parse((ROOT / f).read_text())
        docs = {
            id(n.value)
            for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
        }
        raw += [
            n.value
            for n in ast.walk(tree)
            if isinstance(n, ast.Constant)
            and isinstance(n.value, str)
            and id(n) not in docs
        ]
    out: dict[str, re.Pattern] = {}
    for r in raw:
        src = r.pattern if isinstance(r, re.Pattern) else r
        if not isinstance(src, str) or not _JA_RUN.search(_CLASS.sub("", src)):
            continue
        try:
            out[src] = r if isinstance(r, re.Pattern) else re.compile(src)
        except re.error:
            for run in _JA_RUN.findall(_CLASS.sub("", src)):
                out[run] = re.compile(re.escape(run))
    return list(out.values())


# --- per document -------------------------------------------------------------------


def load_cache(row: ManifestRow) -> dict | None:
    p = PROCESSED / row.doc_id / "sentences_textlayer.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text())
    return data if data["extractor_version"] == EXTRACTOR_VERSION else None


def headings(origs: list[str]) -> list[str]:
    """Section titles the segmenter would open, replayed over sentences in order."""
    stack: list = []
    out = []
    for t in origs:
        if _is_ki(t) or _is_ijo(t):
            stack = []
            continue
        m = parse_marker(t)
        if m is None or m.style == "bullet":
            continue
        norm, n2o = normalize(t, m.end)
        title = _title(norm, n2o, m.end)
        new = _push(stack, m, title)
        if (
            new is not stack
        ):  # _push hands back the same list when it rejects the marker
            out.append(title)
        stack = new
    return out


def label_lines(origs: list[str]) -> list[str]:
    out = []
    for t in origs:
        f = form_of(t)
        if (
            parse_marker(t) is None
            and 2 <= len(f) <= LABEL_LINE_MAX
            and "。" not in f
            and not re.search(r"\d", f)
            and len(_JA.findall(f)) == len(f)
        ):
            out.append(f)
    return out


def category(form: str) -> str:
    if re.search(r"(説明書|公告|仕様書)$|件名|名称", form):
        return "title-like"
    if re.search(r"長$|担当官|部局$", form):
        return "issuer-like"
    return "other"


# --- section helpers ----------------------------------------------------------------


def q(xs: list[float]) -> tuple[float, float, float]:
    xs = sorted(xs)
    return (
        statistics.median(xs),
        statistics.quantiles(xs, n=10, method="inclusive")[8],
        xs[-1],
    )


def nearest(xs: list[int], v: float) -> int:
    return min(xs, key=lambda x: abs(x - v))


def translation_rate() -> tuple[float, int, int, float] | None:
    """(seconds per character, rows, characters, seconds) over every row of the cached
    translation check files: each row is one sentence sent to the model, with its seconds."""
    secs = chars = n = 0.0
    for p in sorted(TRANSLATION_CHECK.glob("*.txt")):
        s = None
        for line in p.read_text().splitlines():
            if m := re.search(r"seconds=([\d.]+)", line):
                s = float(m.group(1))
            elif line.startswith("JA: ") and s is not None:
                secs, chars, n, s = secs + s, chars + len(ws(line[4:])), n + 1, None
    return (secs / chars, int(n), int(chars), secs) if chars else None


def largest_text(pdf: Path) -> tuple[str, bool]:
    """(text at the largest span size on page 1, whether every span on the page has that size)."""
    with pymupdf.open(pdf) as doc:
        spans = [
            s
            for b in cast(dict[str, Any], doc[0].get_text("dict"))["blocks"]
            for ln in b.get("lines", [])
            for s in ln["spans"]
            if s["text"].strip()
        ]
    if not spans:
        return "", False
    sizes = {round(s["size"], 1) for s in spans}
    top = max(sizes)
    return "".join(s["text"] for s in spans if round(s["size"], 1) == top).strip(), len(
        sizes
    ) == 1


def place_in_zone(origs: list[str]) -> str | None:
    for t in origs[: rules.SIGN_ZONE]:
        if m := PLACE.search(unicodedata.normalize("NFKC", t)):
            return m.group(0)
    return None


def outcome(rules_ok: bool, shape_ok: bool) -> str:
    if shape_ok and not rules_ok:
        return "would fix"
    if rules_ok and not shape_ok:
        return "would break"
    return "no change"


# --- main ---------------------------------------------------------------------------


def _selfcheck() -> None:
    assert [
        m.group(0)
        for m in PLACE.finditer("京都府知事 東京都千代田区 和歌山県 横須賀市長 水道")
    ] == ["京都府", "東京都", "和歌山県", "横須賀市"]
    assert headings(["１ 調達内容 テスト業務", "（１） 名称", "記", "２ 履行期間"]) == [
        "調達内容",
        "名称",
        "履行期間",
    ]
    assert (
        form_of("（契約担当官）：") != form_of("契約担当官")
        and form_of("件 名：") == "件名"
    )


def main() -> None:
    _selfcheck()
    t0 = time.monotonic()
    split = json.loads(SPLITS.read_text())
    rows = read_rows()
    dev15 = {p.stem for p in DEV_LABELS.glob("*.jsonl")}
    test = [r for r in rows if split.get(r.issuer_org) == "test"]
    kept = [r for r in rows if split.get(r.issuer_org) != "test"]
    is_open = {r.doc_id: r.license_class == "open" for r in rows}
    train = {r.doc_id for r in kept if split.get(r.issuer_org) == "train"}

    sizes: list[dict] = []
    no_cache: list[str] = []
    groups: dict[str, Group] = defaultdict(Group)
    origs_of: dict[str, list[str]] = {}
    latin: set[str] = set()
    # "１ 件名": segment's unit list holds 件, so a bare number then 件名 is read as a quantity.
    unit_miss: set[str] = set()
    for r in kept:
        data = load_cache(r)
        if data is None:
            no_cache.append(f"{r.doc_id[:8]} ({r.format})")
            continue
        origs = data["texts"][0::2]
        origs_of[r.doc_id] = origs
        if any(
            re.match(r"\s*[0-9０-９]{1,2}[ 　]+件[ 　]*名", t)
            and parse_marker(t) is None
            for t in origs
        ):
            unit_miss.add(r.doc_id)
        heads = headings(origs)
        sizes.append(
            {
                "doc": r.doc_id,
                "format": r.format,
                "pages": r.pages,
                "ocr_skipped": data["ocr_skipped"],
                "sentences": len(origs),
                "chars": sum(len(ws(t)) for t in origs),
                "ja_chars": sum(len(_JA.findall(t)) for t in origs),
                "ja_sentence_chars": sum(len(ws(t)) for t in origs if _JA.search(t)),
                "headings": len(heads),
                "heading_chars": sum(len(ws(h)) for h in heads if _JA.search(h)),
            }
        )
        for kind, forms in (
            ("heading", [form_of(h) for h in heads]),
            ("label line", label_lines(origs)),
        ):
            for f in forms:
                if not _JA.search(f):
                    latin.add(f)
                    continue
                g = groups[f]
                g.docs.add(r.doc_id)
                g.kinds.add(kind)
                if is_open[r.doc_id]:
                    g.open_docs.add(r.doc_id)

    cues = code_cues()
    schema = schema_cues()

    def matched(f: str) -> bool:
        # A hit must cover 2+ Japanese characters: optional-only patterns match the empty string everywhere.
        return any(c in f for c in schema) or any(
            len(_JA.findall(m.group(0))) >= 2 for p in cues for m in p.finditer(f)
        )

    L: list[str] = []
    w = L.append
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    ).stdout.strip()
    w("# Heading survey for v0.3.0 planning")
    w("")
    w(
        f"Written by `uv run python -m eval.heading_survey` on {datetime.now(UTC):%Y-%m-%d %H:%M} UTC, commit {commit} (working tree), extractor {EXTRACTOR_VERSION}. Read-only: no model, no cloud call, no OCR, no pipeline run."
    )
    w("")
    w(
        f"Corpus: {len(rows)} manifest rows. Test split left out of every section: {len(test)} rows (issuers marked test in `data/eval/splits.json`). Of the other {len(kept)}: {len(sizes)} read from the cache, {len(no_cache)} skipped with no cache: {', '.join(no_cache)}."
    )
    w("")
    w(
        'Restricted and unknown documents: counts and doc id prefixes only, never text. Open marker: `license_class == "open"`, the same one `eval.silver --open-only` uses.'
    )
    w("")

    # 1 ---------------------------------------------------------------------------
    w("## 1. Size per document and translation cost")
    w("")
    w(
        "Heading sentences: the segmenter's own section detection (`segment.parse_marker`, `_push`, `_title`) replayed over the cached sentences in order, so a heading is a sentence whose numbering opens or continues a section. Not exactly the stored `section_titles`: the cache has no table flags, so numbered table rows count as headings too, and a marker in the middle of a line counts. Characters are non-whitespace characters of `text_orig`; Japanese characters are kana, kanji and 々. Pages come from the manifest (PDF only). Scanned or outlined pages have no text in the cache, so documents with such pages are undercounted."
    )
    w("")
    pdfs = [s for s in sizes if s["format"] == "pdf"]
    w(
        f"{len(sizes)} documents ({len(pdfs)} PDF, {len(sizes) - len(pdfs)} HTML). {sum(s['ocr_skipped'] > 0 for s in sizes)} PDFs have scanned or outlined pages ({sum(s['ocr_skipped'] for s in sizes)} pages) and are undercounted."
    )
    w("")
    w("| measure | documents | median | 90th percentile | max |")
    w("|---|---|---|---|---|")
    for key, label, subset in (
        ("pages", "pages (PDF)", pdfs),
        ("sentences", "sentences", sizes),
        ("chars", "characters", sizes),
        ("ja_chars", "Japanese characters", sizes),
        ("ja_sentence_chars", "characters in sentences with Japanese", sizes),
        ("headings", "heading sentences", sizes),
        ("heading_chars", "heading characters (section titles)", sizes),
    ):
        vals = [s[key] for s in subset if s[key] is not None]
        m, p90, mx = q(vals)
        w(f"| {label} | {len(vals)} | {m:g} | {p90:g} | {mx:g} |")
    w("")
    cm, cp90, _ = q([s["ja_sentence_chars"] for s in sizes])
    hm, hp90, _ = q([s["heading_chars"] for s in sizes])
    w("### Estimates")
    w("")
    w(
        f"- **Characters per token: no report in the repo has one.** Searched `{SPEED}`, `{FEASIBILITY}`, `eval/reports/local_labeler_bakeoff.md`, `data/cache/translation_check/`. `speed_analysis.md` counts tokens per call, not per character. So the token columns below are not computed; a `llama-tokenize` count of a few documents (vocabulary only, no inference) would give the ratio."
    )
    w(
        f"- **Generation speed, Qwen3.5-9B Q4_K_M on the MacBook Air M4 (Metal)**: about 105 prompt and 10 output tokens per second, least-squares fit over 56 calls (`{SPEED}`, section on costs per token; repeat runs measured 76 to 99 prompt and 8.7 to 10.1 output tokens per second)."
    )
    w(
        f"- **Mac CPU only (no GPU)**: Qwen3.5-9B 8.5 to 9.4 prompt and 2.7 to 4.8 output tokens per second (`{FEASIBILITY}`, three documents). **Windows 16 GB CPU: no measurement in the repo.**"
    )
    tr = translation_rate()
    if tr:
        rate, n, ch, secs = tr
        w(
            f"- **The only direct time measure**: `data/cache/translation_check/*.txt` holds {n} sentence translations of one open document (2aa7506a), {ch} Japanese characters in {secs:.1f} s, so {rate:.3f} s per character, one request per sentence (request overhead included). The files do not say which model, machine or settings, so treat the minutes below as rough."
        )
    w("")
    w("| document | characters | tokens | minutes at the translation-check rate |")
    w("|---|---|---|---|")
    for label, v in (
        ("median, every sentence", cm),
        ("90th percentile, every sentence", cp90),
        ("median, headings only", hm),
        ("90th percentile, headings only", hp90),
    ):
        mins = f"{v * tr[0] / 60:.1f}" if tr else "not computed"
        w(f"| {label} | {v:g} | not computed (no ratio) | {mins} |")
    w("")
    w(
        "Every-sentence rows count the characters of sentences with at least one Japanese character (English Summary sentences need no translation). Headings-only rows count the section title text (`_title`), not the whole heading sentence, and translate each title on its own; per-request overhead would dominate those, so the rate above (measured on whole sentences) is a lower bound for them."
    )
    w("")

    # 2 ---------------------------------------------------------------------------
    w("## 2. Heading wordings")
    w("")
    w(
        f"Two kinds of line are grouped: **heading** (the section title `_title` gives after a numbering marker, as above) and **label line** (my addition, not a pipeline concept: an unnumbered sentence of 2 to {LABEL_LINE_MAX} characters, all kana or kanji, no 。 and no digits, like a standalone 調達案件名称 or 支出負担行為担当官 line). Forms are NFKC with whitespace and a trailing colon removed, then grouped when identical. `_title` stops at the first space, so a spaced heading such as `件 名` shows up as `件`."
    )
    w("")
    w(
        f"**Matched** means some cue already finds it: a heading cue in `docs/field_schema.md` is inside the form, or one of {len(cues)} patterns and cue strings taken from {', '.join(f'`{f}`' for f in CUE_FILES)} (module values and string constants inside functions, only those with 2 or more literal Japanese characters) finds a hit of 2 or more Japanese characters in the form. This is looser than the rules, which anchor cues to positions, so the unmatched list is the wordings nothing touches at all."
    )
    w("")
    w(
        "Outside the 15: documents not among the 15 labeled dev documents (the D-96 hold-out rule). Train: documents whose issuer is in the train split."
    )
    w("")
    multi = {f: g for f, g in groups.items() if len(g.docs) >= 2}
    um = {f: g for f, g in multi.items() if not matched(f)}
    w(
        f"Left out: {len(latin)} forms with no Japanese character (mostly the English WTO Summary headings: Summary, Nature, Contact...)."
    )
    w("")
    w(
        f"{len(groups)} distinct forms, {len(multi)} seen in 2 or more documents; of those, {len(multi) - len(um)} matched and {len(um)} unmatched."
    )
    w("")
    w("| category | forms in 2+ docs | matched | unmatched |")
    w("|---|---|---|---|")
    for c in ("title-like", "issuer-like", "other"):
        fs = [f for f in multi if category(f) == c]
        w(
            f"| {c} | {len(fs)} | {sum(matched(f) for f in fs)} | {sum(not matched(f) for f in fs)} |"
        )
    w("")
    w(
        f"Side finding: in {len(unit_miss)} documents ({len(unit_miss - dev15)} outside the 15, {sum(is_open[d] for d in unit_miss)} open) a sentence starts with a bare number, a space and 件名 (`１ 件名`, `１ 件 名`). `segment.parse_marker` reads that as the quantity `1 件` (件 is in its unit list), so no section opens and the 件名 heading is not in `section_titles`. Doc id prefixes: {' '.join(sorted(d[:8] for d in unit_miss)[:10])}."
    )
    w("")
    w(
        "Title-like: ends in 説明書, 公告 or 仕様書, or contains 件名 or 名称. Issuer-like: ends in 長 or 部局, or contains 担当官 (契約担当官 and 支出負担行為担当官). Other: the rest."
    )
    w("")
    order = {"title-like": 0, "issuer-like": 1, "other": 2}
    top = sorted(
        um.items(), key=lambda kv: (order[category(kv[0])], -len(kv[1].docs), kv[0])
    )[:TOP]
    w(
        f"### The {TOP} most common unmatched groups (title-like first, then issuer-like, then other; each by documents)"
    )
    w("")
    w(
        "| # | form | category | kind | documents | outside the 15 | train | open | doc id prefixes (first 5) |"
    )
    w("|---|---|---|---|---|---|---|---|---|")
    for i, (f, g) in enumerate(top, 1):
        shown = f if g.open_docs else "(restricted only, text withheld)"
        pre = " ".join(sorted(d[:8] for d in g.docs)[:5])
        w(
            f"| {i} | {shown} | {category(f)} | {', '.join(sorted(g.kinds))} | {len(g.docs)} | {len(g.docs - dev15)} | {len(g.docs & train)} | {len(g.open_docs)} | {pre} |"
        )
    w("")
    w("### Matched title-like and issuer-like groups (for reference)")
    w("")
    w("| form | category | documents | outside the 15 | open |")
    w("|---|---|---|---|---|")
    ref = sorted(
        ((f, g) for f, g in multi.items() if matched(f) and category(f) != "other"),
        key=lambda kv: (order[category(kv[0])], -len(kv[1].docs), kv[0]),
    )
    for f, g in ref[:30]:
        shown = f if g.open_docs else "(restricted only, text withheld)"
        w(
            f"| {shown} | {category(f)} | {len(g.docs)} | {len(g.docs - dev15)} | {len(g.open_docs)} |"
        )
    w("")
    w(
        f"### The earlier dev scan, against the whole non-test corpus (`{SCAN.relative_to(ROOT)}`)"
    )
    w("")
    w(
        "Each label pattern the scan found on the 15 dev documents, searched in every grouped form (heading or label line). Documents counts are over the whole non-test corpus."
    )
    w("")
    w("| scan pattern | forms it hits | documents | outside the 15 | train |")
    w("|---|---|---|---|---|")
    seen = set()
    for line in SCAN.read_text().splitlines() if SCAN.exists() else []:
        m = re.match(r"^(\S+)\s+\[(?:alone|inline)\]", line)
        if not m or m.group(1) in seen:
            continue
        pat = m.group(1)
        seen.add(pat)
        hit = [g for f, g in groups.items() if re.search(pat, f)]
        docs = set().union(*(g.docs for g in hit)) if hit else set()
        w(
            f"| `{pat}` | {len(hit)} | {len(docs)} | {len(docs - dev15)} | {len(docs & train)} |"
        )
    w("")

    # 3 and 4 -----------------------------------------------------------------------
    run = json.loads(RULES_RUN.read_text())
    rec = {(x["doc"], x["field"]): x for x in run["records"]}
    labels = {
        p.stem: {
            json.loads(x)["field"]: json.loads(x)
            for x in p.read_text().splitlines()
            if x.strip()
        }
        for p in DEV_LABELS.glob("*.jsonl")
    }
    by_id = {r.doc_id: r for r in rows}
    w("## 3. Title by shape (15 labeled dev documents)")
    w("")
    w(
        f"Rules today: `{RULES_RUN.relative_to(ROOT)}` ({run['date'][:10]}, extractor `{run['extractor']}`, commit {run['git_commit'][:7]}), field `value_ok` (the run's scorer: `eval.silver.compare.score`). Commits 9600939 (D-108, issuer rules for bid instructions and specs) and later rules changes may postdate the commit it names; the run was not repeated here."
    )
    w("")
    w(
        f"Shape: on page 1 of the raw PDF (PyMuPDF span sizes, rounded to 0.1 pt), every span at the largest size, joined in reading order. Right when it is `similar` to the label's `value_ja` at the scorer's short-text threshold ({FUZZY_SHORT}); the scorer's citation-overlap part is not applied, since a shape answer has no sentence ids. A label of absent makes any shape answer wrong. No text on page 1 means no answer and no change. HTML documents have no page or font size, so shape gives nothing there and they count as no change."
    )
    w("")
    counts = {"would fix": 0, "would break": 0, "no change": 0}
    guarded = dict(counts)  # same, but no answer when every span on page 1 has one size
    w(
        "| doc | format | label status | rules right | shape text | shape right | outcome |"
    )
    w("|---|---|---|---|---|---|---|")
    for doc in sorted(labels):
        r = by_id[doc]
        gold = labels[doc].get("title")
        rr = rec.get((doc[:12], "title"))
        if gold is None or rr is None:
            w(f"| {doc[:8]} | {r.format} | no label or no run record | | | | skipped |")
            continue
        if r.format != "pdf":
            counts["no change"] += 1
            guarded["no change"] += 1
            w(
                f"| {doc[:8]} | html | {gold['status']} | {rr['value_ok']} | (n/a) | (n/a) | no change |"
            )
            continue
        text, one_size = largest_text(Path(r.path))
        ok = (
            gold["status"] == "present"
            and bool(text)
            and similar(text, gold["value_ja"], FUZZY_SHORT)
        )
        o = outcome(rr["value_ok"], ok) if text else "no change"
        counts[o] += 1
        guarded["no change" if one_size else o] += 1
        shown = (
            (
                text[:50]
                + (f"... ({len(ws(text))} characters)" if len(text) > 50 else "")
            )
            if is_open[doc]
            else "(restricted)"
        )
        if one_size:
            shown += "; every span on page 1 has this one size"
        w(
            f"| {doc[:8]} | pdf | {gold['status']} | {rr['value_ok']} | {shown} | {ok} | {o} |"
        )
    w("")
    w(
        f"**Would fix {counts['would fix']}, would break {counts['would break']}, no change {counts['no change']}** (of which {sum(by_id[d].format != 'pdf' for d in labels)} are HTML, where shape cannot apply). With a guard that gives no answer when every span on page 1 has the same size: would fix {guarded['would fix']}, would break {guarded['would break']}, no change {guarded['no change']}."
    )
    w("")
    sec3 = dict(counts)

    w("## 4. Issuer by place-name pattern (15 labeled dev documents)")
    w("")
    w(
        f"Pattern: the first place name in the first {rules.SIGN_ZONE} sentences of the document (`rules.SIGN_ZONE`, which the rules already treat as the page-1 signature zone, so this covers the top of page 1 and a page-1 signature block). A place name is 北海道, 東京都, 京都府, 大阪府, 2 or 3 kanji then 県, or 1 to 5 kanji then 市, 町 or 村 (shortest match). Sentences come from the same cache as sections 1 and 2. Right when `similar` to the label at {FUZZY_SHORT}, as in section 3. No place found means the pattern gives no answer and the rules' answer stands: no change."
    )
    w("")
    counts = {"would fix": 0, "would break": 0, "no change": 0}
    w(
        "| doc | format | label status | label | rules right | place found | pattern right | outcome |"
    )
    w("|---|---|---|---|---|---|---|---|")
    for doc in sorted(labels):
        gold = labels[doc].get("issuer_org")
        rr = rec.get((doc[:12], "issuer_org"))
        origs = origs_of.get(doc)
        if gold is None or rr is None or origs is None:
            w(f"| {doc[:8]} | | no label, run record or cache | | | | | skipped |")
            continue
        place = place_in_zone(origs)
        ok = (
            place is not None
            and gold["status"] == "present"
            and similar(place, gold["value_ja"], FUZZY_SHORT)
        )
        o = outcome(rr["value_ok"], ok) if place else "no change"
        counts[o] += 1
        lab = (gold.get("value_ja") or "") if is_open[doc] else "(restricted)"
        w(
            f"| {doc[:8]} | {by_id[doc].format} | {gold['status']} | {lab} | {rr['value_ok']} | {place or '-'} | {ok} | {o} |"
        )
    w("")
    w(
        f"**Would fix {counts['would fix']}, would break {counts['would break']}, no change {counts['no change']}.** Every document here is one of the 15 tuning documents, so under D-96 a fix seen here still needs an example from outside them."
    )
    w("")
    sec4 = dict(counts)

    w("## Uncertain readings (also in Open questions, docs/decisions.md)")
    w("")
    w(
        "- Bare 名称: the work's name (title), a company's or an office's name; the field depends on what sits above it."
    )
    w(
        "- 委託候補者の名称及び評価点, 契約候補者の名称及び評価点: read here as the chosen candidate's name and score in a result, so not a title. Not verified by a reader."
    )
    w(
        "- 競争入札に参加する者に必要な資格: read here as the eligibility heading; no eligibility cue is inside it."
    )
    w(
        "- Categories in section 2 are by wording only: 商号又は名称 is title-like by that test, yet it is a bidder's name."
    )
    w("")
    secs = time.monotonic() - t0
    w("## Run")
    w("")
    w(
        f"Run time {secs:.1f} s. Documents read from the cache: {len(sizes)}. Skipped with no cache: {len(no_cache)}. Test split left out: {len(test)}. Raw PDFs opened: {sum(by_id[d].format == 'pdf' for d in labels)} (page 1 only, section 3)."
    )
    w("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L))
    print(f"wrote {OUT.relative_to(ROOT)} in {secs:.1f} s")
    print(
        f"docs read {len(sizes)}, no cache {len(no_cache)}, test left out {len(test)}"
    )
    print(f"chars median {cm:g} p90 {cp90:g}; heading chars median {hm:g} p90 {hp90:g}")
    print(f"forms {len(groups)}, in 2+ docs {len(multi)}, unmatched {len(um)}")
    print(f"title by shape {sec3}; issuer by pattern {sec4}")


if __name__ == "__main__":
    sys.exit(main())
