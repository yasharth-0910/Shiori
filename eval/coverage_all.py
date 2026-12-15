# ruff: noqa: E501
"""Verified / Needs review / Not found per organization x doc type x field over every non-test
document (P-034), to see where Shiori fails outside the 15 labeled dev documents.

    uv run python -m eval.coverage_all rules            # read every document (OCR included), rules only
    uv run python -m eval.coverage_all hybrid           # about 40 train documents + the 15 dev ones, one local llama-server
    uv run python -m eval.coverage_all report [--notes F]   # eval/reports/coverage_all_v0_3.md from the caches
    uv run python -m eval.coverage_all compare [--before rules_before_p036]   # rules states, a saved cache vs the current one

The app's own path (sidecar build_fields, app/src/status.ts stateOf). Manifest doc types, not the
detected ones. Both stages resume from data/cache/coverage_all/ (gitignored; holds document text).
The report holds counts, issuer names and doc id prefixes only. "Verified" means the citation
checks passed, not that the value is right. Issuers in the test split are never opened.
"""

import argparse
import json
import random
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from shiori_core.checks import cue_at_heading, cue_in
from shiori_core.doctype import detect_doc_type, first_page_lines
from shiori_core.extract import rules
from shiori_core.fields import BY_ID, FIELD_IDS
from shiori_core.html_ingest import load_html_document
from shiori_core.ingest import read_pages
from shiori_core.models import Sentence
from shiori_core.segment import segment

from eval.coverage_report import applicable
from sidecar.server import build_fields

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data/cache/coverage_all"
OUT = ROOT / "eval/reports/coverage_all_v0_3.md"
SEED = 20261214
SAMPLE = 40
STATES = ("verified", "needs_review", "not_found", "other_document")


def corpus() -> list[dict]:
    """Manifest rows outside the test split, with split and `labeled` (one of the 15) added."""
    splits = json.loads((ROOT / "data/eval/splits.json").read_text())
    labeled = {p.stem for p in (ROOT / "data/eval/dev/labels").glob("*.jsonl")}
    rows = [json.loads(x) for x in (ROOT / "data/manifests/documents.jsonl").read_text().splitlines()]  # fmt: skip
    out = [
        {**r, "split": splits[r["issuer_org"]], "labeled": r["doc_id"] in labeled}
        for r in rows
        if splits[r["issuer_org"]] != "test"
    ]
    assert sum(r["labeled"] for r in out) == len(labeled) == 15
    return out


def kind(r: dict) -> str:
    return r["doc_type"] + ("/html" if r["format"] == "html" else "")


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    tmp.replace(path)


def read_one(r: dict) -> str:
    """Ingest, segment, rules and checks for one document, cached."""
    out = CACHE / "rules" / f"{r['doc_id']}.json"
    if out.exists():
        return "cached"
    meta = {"pages": 0, "kinds": {}, "detected": None, "error": None}
    try:
        t0 = time.time()
        path = ROOT / r["path"]
        if r["format"] == "html":
            doc = load_html_document(path)
            sents, text = doc.sentences, doc.text
        else:
            doc = read_pages(path)
            sents, text = segment(doc.pages), None
            meta["pages"] = len(doc.pages)
            meta["kinds"] = dict(Counter(p.kind for p in doc.pages))
            meta["detected"] = detect_doc_type(first_page_lines(doc.pages[0])) if doc.pages else "notice"  # fmt: skip
        found = rules.extract(r["doc_type"], sents)
        fields = build_fields(r["doc_id"], doc.filename, r["doc_type"], sents, found, text).model_dump(mode="json")  # fmt: skip
        write(CACHE / "sentences" / f"{r['doc_id']}.json", {"sentences": [s.model_dump(mode="json") for s in sents]})  # fmt: skip
        write(out, {**meta, "fields": fields, "seconds": time.time() - t0})
    except Exception as e:  # counted by type; never the message
        write(out, {**meta, "error": type(e).__name__, "fields": None})
        return type(e).__name__
    return "ok"


def rules_stage() -> None:
    todo = [r for r in corpus() if r["format"] != "zip"]
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = {pool.submit(read_one, r): r["doc_id"][:8] for r in todo}
        for i, j in enumerate(as_completed(jobs), 1):
            print(f"{i}/{len(todo)} {jobs[j]} {j.result()}", flush=True)


def cached(stage: str, doc_id: str) -> dict | None:
    p = CACHE / stage / f"{doc_id}.json"
    return json.loads(p.read_text()) if p.exists() else None


def ocr_pages(c: dict) -> int:
    return c["kinds"].get("scanned", 0) + c["kinds"].get("outlined", 0)


def sample(rows: list[dict]) -> list[dict]:
    """About SAMPLE train documents: every organization with a notice, bid instructions or spec,
    some with OCR pages, the three types balanced, then PDF notices topped up to 8. Seeded."""
    rng = random.Random(SEED)
    pool = [r for r in rows if r["split"] == "train" and not r["labeled"] and applicable(r["doc_type"])]  # fmt: skip
    pool = [r for r in pool if (c := cached("rules", r["doc_id"])) and not c["error"]]
    rng.shuffle(pool)
    want = {"notice": 18, "bid_instructions": 12, "spec": 10}
    group = lambda r: "notice" if r["doc_type"] == "tender_page" else r["doc_type"]  # noqa: E731
    picked: list[dict] = []
    per_org: Counter = Counter()
    have: Counter = Counter()

    def take(cands: list[dict]) -> None:
        r = max(cands, key=lambda r: (want[group(r)] - have[group(r)], -per_org[r["issuer_org"]]))  # fmt: skip
        picked.append(r)
        pool.remove(r)
        per_org[r["issuer_org"]] += 1
        have[group(r)] += 1

    for _ in range(6):  # OCR documents first, one per organization while possible
        cands = [r for r in pool if ocr_pages(cached("rules", r["doc_id"]))]  # pyright: ignore[reportArgumentType]
        if cands:
            take([r for r in cands if not per_org[r["issuer_org"]]] or cands)
    for org in sorted({r["issuer_org"] for r in pool}):
        if not per_org[org]:
            take([r for r in pool if r["issuer_org"] == org])
    while len(picked) < SAMPLE and pool:
        fewest = min(per_org[r["issuer_org"]] for r in pool if have[group(r)] < want[group(r)])  # fmt: skip
        take([r for r in pool if have[group(r)] < want[group(r)] and per_org[r["issuer_org"]] == fewest])  # fmt: skip
    # HTML notices fill the notice quota; PDF notices are the layout no dev notice has, so top them up to 8.
    pdf_notice = lambda r: r["doc_type"] == "notice" and r["format"] == "pdf"  # noqa: E731
    while sum(map(pdf_notice, picked)) < 8 and (
        cands := [r for r in pool if pdf_notice(r)]
    ):
        take(cands)
    assert all(r["split"] == "train" for r in picked)
    return picked


def hybrid_stage() -> None:
    from shiori_core.extract import llm

    from eval import hybrid
    from sidecar.__main__ import extract_with_progress

    rows = corpus()
    todo = sample(rows) + [r for r in rows if r["labeled"]]
    write(CACHE / "sample.json", {"doc_ids": [r["doc_id"] for r in todo]})
    todo = [r for r in todo if not cached("hybrid", r["doc_id"])]
    if not todo:
        return
    server = hybrid.Server()
    try:
        client = llm.Client(hybrid.PORT)
        failed: list[str] = []

        class Counting:
            def complete(self, *a):
                try:
                    return client.complete(*a)
                except Exception as e:
                    failed.append(type(e).__name__)
                    raise

        for i, r in enumerate(todo, 1):
            sents = [Sentence.model_validate(s) for s in cached("sentences", r["doc_id"])["sentences"]]  # type: ignore[index]  # fmt: skip
            text = load_html_document(ROOT / r["path"]).text if r["format"] == "html" else None  # fmt: skip
            failed.clear()
            t0 = time.time()
            found = rules.extract(r["doc_type"], sents) | extract_with_progress(Counting(), r["doc_type"], sents)  # pyright: ignore[reportArgumentType]  # fmt: skip
            secs = time.time() - t0
            fields = build_fields(r["doc_id"], Path(r["path"]).name, r["doc_type"], sents, found, text).model_dump(mode="json")  # fmt: skip
            write(CACHE / "hybrid" / f"{r['doc_id']}.json", {"seconds": secs, "failed_calls": failed[:], "fields": fields})  # fmt: skip
            print(f"{i}/{len(todo)} {r['doc_id'][:8]} {secs:.0f}s failed={len(failed)}", flush=True)  # fmt: skip
    finally:
        server.stop()


def states(stage: str, rows: list[dict]) -> dict[str, dict[str, str]]:
    """doc id -> applicable field -> state, by the app's own stateOf (node)."""
    docs = [(r, c) for r in rows if (c := cached(stage, r["doc_id"])) and c["fields"]]
    js = (
        "import {stateOf} from './app/src/status.ts'; let s=''; process.stdin.on('data',d=>s+=d).on('end',()=>{"
        "for (const l of s.split('\\n').filter(Boolean)) { const fx=JSON.parse(l);"
        "console.log(JSON.stringify(Object.fromEntries(fx.fields.map(f=>[f.field, stateOf(f, fx.sentences)])))) }})"
    )
    out = subprocess.run(
        ["node", "--no-warnings", "--experimental-strip-types", "--input-type=module", "-e", js],
        input="".join(json.dumps(c["fields"]) + "\n" for _, c in docs),
        capture_output=True, text=True, encoding="utf-8", cwd=ROOT, check=True,
    ).stdout.splitlines()  # fmt: skip
    assert len(out) == len(docs)
    res = {}
    for (r, _), line in zip(docs, out, strict=True):
        s = json.loads(line)
        res[r["doc_id"]] = {f: s[f] for f in applicable(r["doc_type"])}
    return res


# --- tables ---------------------------------------------------------------------------------------


def shares(c: Counter) -> str:
    n = sum(c.values())
    return "/".join(f"{100 * c[s] / n:.0f}" for s in STATES[:3]) if n else "-"


def tally(rows: list[dict], st: dict, key) -> dict:
    out: dict = defaultdict(Counter)
    for r in rows:
        for f, s in st.get(r["doc_id"], {}).items():
            out[key(r, f)][s] += 1
    return out


def org_table(rows: list[dict], st: dict) -> list[str]:
    """One row per organization x doc type: documents, then v/r/n/o counts per field."""
    groups: dict = defaultdict(list)
    for r in rows:
        if st.get(r["doc_id"]):
            groups[(r["issuer_org"], kind(r))].append(r)
    out = ["| organization | doc type | docs | " + " | ".join(FIELD_IDS) + " |", "|---|---|---|" + "---|" * len(FIELD_IDS)]  # fmt: skip
    for (org, k), rs in sorted(groups.items()):
        t = tally(rs, st, lambda r, f: f)
        cells = ["/".join(str(t[f][s]) for s in STATES) if f in t else "-" for f in FIELD_IDS]  # fmt: skip
        out.append(f"| {org} | {k} | {len(rs)} | " + " | ".join(cells) + " |")
    return out


def type_table(dev: list[dict], rest: list[dict], st: dict) -> list[str]:
    """Per doc type x field: V/R/N shares on the 15 dev documents beside the other documents."""
    d = tally(dev, st, lambda r, f: (r["doc_type"], f))
    o = tally(rest, st, lambda r, f: (kind(r), f))
    kinds = sorted({k for k, _ in o})
    out: list[str] = []
    for k in kinds:
        base = k.removesuffix("/html")
        base = "notice" if base == "tender_page" else base
        n_dev = sum(r["doc_type"] == base and r["doc_id"] in st for r in dev)
        n = sum(kind(r) == k and r["doc_id"] in st for r in rest)
        out += ["", f"### {k}: {n} documents, against {n_dev} dev documents of type {base}", "",
                "| field | these: V/R/N % | dev 15: V/R/N % |", "|---|---|---|"]  # fmt: skip
        out += [f"| {f} | {shares(o[(k, f)])} | {shares(d[(base, f)])} |" for f in FIELD_IDS if (k, f) in o]  # fmt: skip
    return out


def gaps(dev: list[dict], rest: list[dict], st: dict, key) -> list[tuple]:
    """(excess, group, field, not found, n, expected rate) where Not found is far above the dev
    documents of the same type, for fields that type normally has (not found on at most half).
    "Far": 30 points or more, and 2 documents or more above what the dev rate predicts."""
    d = tally(dev, st, lambda r, f: (r["doc_type"], f))
    acc: dict = defaultdict(lambda: [0, 0, 0.0])  # nf, n, expected nf
    for r in rest:
        base = "notice" if r["doc_type"] == "tender_page" else r["doc_type"]
        for f, s in st.get(r["doc_id"], {}).items():
            c = d[(base, f)]
            if not c or c["not_found"] / sum(c.values()) > 0.5:
                continue
            a = acc[(key(r), f)]
            a[0] += s == "not_found"
            a[1] += 1
            a[2] += c["not_found"] / sum(c.values())
    out = [
        (nf - exp, g, f, nf, n, exp / n)
        for (g, f), (nf, n, exp) in acc.items()
        if nf - exp >= 2 and nf / n - exp / n >= 0.3
    ]
    return sorted(out, key=lambda t: (-t[0], t[1], t[2]))


def gap_table(found: list[tuple], first: str, top: int) -> list[str]:
    out = [f"| # | {first} | field | not found | dev 15 rate | documents above the dev rate |", "|---|---|---|---|---|---|"]  # fmt: skip
    out += [f"| {i} | {g} | {f} | {nf}/{n} ({100 * nf / n:.0f}%) | {100 * e:.0f}% | {x:.0f} |" for i, (x, g, f, nf, n, e) in enumerate(found[:top], 1)]  # fmt: skip
    return out


# Words that show a document talks about the field at all, looked for in text_norm when the field's own
# cues (fields.py) are absent. A fixed list: the report prints these terms, never document text.
ALSO = {
    "title": ("業務名", "委託名", "名称", "案件名", "品名"),
    "contracting_officer": (
        "支出負担行為担当官",
        "契約担当官",
        "契約担当者",
        "市長",
        "知事",
    ),
    "procurement_type": (
        "一般競争",
        "指名競争",
        "随意契約",
        "公募",
        "企画競争",
        "プロポーザル",
    ),
    "award_method": ("落札者の決定", "落札者決定", "落札方式", "最低価格", "総合評価"),
    "item_category": ("品目分類", "営業種目", "業種"),
    "scope_summary": ("業務内容", "業務の概要", "業務概要", "委託内容", "調達内容"),
    "performance_period": (
        "契約期間",
        "委託期間",
        "借入期間",
        "賃貸借期間",
        "業務期間",
        "実施期間",
        "利用期間",
    ),
    "unified_qualification": (
        "統一資格",
        "全省庁",
        "名簿に登載",
        "有資格者名簿",
        "資格者名簿",
    ),
    "submission_modes": ("郵送", "持参", "電子入札", "電子調達"),
    "bid_bond": ("入札保証",),
    "performance_bond": ("契約保証", "契約の保証"),
    "tax_basis": ("消費税", "税抜", "税込"),
    "language_currency": ("日本語", "通貨"),
    "contact": (
        "問合せ",
        "問い合わせ",
        "問合わせ",
        "照会先",
        "連絡先",
        "担当",
        "電話",
        "TEL",
    ),
    "wto_covered": ("WTO", "政府調達", "世界貿易機関", "特定調達"),
}
WHY = ("heading", "body", "other_word", "none")


def mention(doc_id: str, field: str) -> tuple[str, str | None, bool]:
    """(why bucket, first matching sentence id, is that sentence OCR) for one Not found.
    heading: a field cue at a heading; body: a field cue elsewhere; other_word: only a word from
    ALSO; none: neither, so the field is probably not in the document."""
    ss = [Sentence.model_validate(s) for s in cached("sentences", doc_id)["sentences"]]  # type: ignore[index]
    ss = [s for s in ss if s.language == "ja"]
    cues = BY_ID[field].cues
    tests = (
        ("heading", lambda s: any(cue_at_heading(c, s) for c in cues)),
        ("body", lambda s: any(cue_in(c, s.text_norm) for c in cues)),
        ("other_word", lambda s: any(w in s.text_norm for w in ALSO.get(field, ()))),
    )
    for why, hit in tests:
        if s := next((s for s in ss if hit(s)), None):
            return why, s.id, s.source == "ocr"
    return "none", None, False


def why_table(found: list[tuple], rest: list[dict], st: dict, top: int) -> list[str]:
    """For each ranked gap: what the Not found documents say about the field, and 2 example ids."""
    out = ["| # | doc type | field | not found | cue at a heading | cue in body only | other word only | no mention | hit on an OCR page | examples (doc:sentence, bucket) |",
           "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for i, (_, g, f, nf, *_) in enumerate(found[:top], 1):
        # open licence first: only those may be read by a person in a chat to check the bucket (D-111)
        misses = [r for r in rest if kind(r) == g and st.get(r["doc_id"], {}).get(f) == "not_found"]  # fmt: skip
        docs = [r["doc_id"] for r in sorted(misses, key=lambda r: (r["license_class"] != "open", r["doc_id"]))]  # fmt: skip
        hits = {d: mention(d, f) for d in docs}
        c = Counter(w for w, _, _ in hits.values())
        ex = [(d, w, s) for w, _ in c.most_common() if w != "none" for d, (x, s, _) in hits.items() if x == w][:2]  # fmt: skip
        if len(ex) < 2:
            ex += [(d, "none", "-") for d, h in hits.items() if h[0] == "none"][: 2 - len(ex)]  # fmt: skip
        out.append(f"| {i} | {g} | {f} | {nf} | " + " | ".join(str(c[w]) for w in WHY)
                   + f" | {sum(o for _, _, o in hits.values())} | " + ", ".join(f"{d[:8]}:{s} ({w})" for d, w, s in ex) + " |")  # fmt: skip
    return out


def overall(groups: list[tuple[str, list[dict], dict]]) -> list[str]:
    out = ["| documents | n | fields asked | verified | needs review | not found | see other document |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    for name, rows, st in groups:
        c = Counter(s for r in rows for s in st.get(r["doc_id"], {}).values())
        n = sum(c.values())
        cells = [f"{c[s]} ({100 * c[s] / n:.0f}%)" if n else "-" for s in STATES]
        out.append(f"| {name} | {sum(bool(st.get(r['doc_id'])) for r in rows)} | {n} | " + " | ".join(cells) + " |")  # fmt: skip
    return out


def report(notes: Path | None) -> None:
    rows = corpus()
    read = [(r, c) for r in rows if (c := cached("rules", r["doc_id"]))]
    failed = Counter(c["error"] for _, c in read if c["error"])
    st = states("rules", rows)
    dev = [r for r in rows if r["labeled"]]
    rest = [r for r in rows if not r["labeled"] and st.get(r["doc_id"])]
    asked = [r for r in rows if st.get(r["doc_id"])]
    ocr = [(r, ocr_pages(c)) for r, c in read if not c["error"] and ocr_pages(c)]
    pdfs = [(r, c) for r, c in read if r["format"] == "pdf" and not c["error"]]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # fmt: skip
    L = [
        "# Coverage over the non-test corpus (P-034)", "",
        f"- date: {date.today().isoformat()}, git commit {commit} plus the working tree (P-035 contact cue in fields.py)",
        f"- non-test manifest rows: {len(rows)} ({dict(Counter(r['license_class'] for r in rows))}); zip bundles skipped: {sum(r['format'] == 'zip' for r in rows)}",
        f"- documents read: {len(read) - sum(failed.values())} ({len(pdfs)} PDF, {len(read) - sum(failed.values()) - len(pdfs)} HTML); failed: {dict(failed) or 'none'}",
        f"- documents with fields to answer (notice, tender_page, bid_instructions, spec): {len(asked)}; the other types have no fields and are not in the tables",
        "- states are the app's own (build_fields + status.ts). Verified means the citation checks passed, **not** that the value is right: only the 15 dev documents have labels.",
        "",
    ]  # fmt: skip
    if notes:
        L += [notes.read_text().rstrip(), ""]
    L += ["## OCR", "",
          f"{len(ocr)} of {len(pdfs)} PDFs had scanned or outlined pages: {sum(n for _, n in ocr)} of {sum(c['pages'] for _, c in pdfs)} pages went through OCR. {sum(bool(st.get(r['doc_id'])) for r, _ in ocr)} of those documents have fields to answer. The shipped v0.2.x app has no OCR and refuses these files (D-112), so their results here are not what a user gets today.", "",
          "| document | type | license | OCR pages |", "|---|---|---|---|"]  # fmt: skip
    L += [f"| {r['doc_id'][:8]} | {r['doc_type']} | {r['license_class']} | {n} |" for r, n in sorted(ocr, key=lambda t: t[0]["doc_id"])]  # fmt: skip
    wrong = Counter((r["doc_type"], c["detected"]) for r, c in pdfs if applicable(r["doc_type"]) and c["detected"] != r["doc_type"])  # fmt: skip
    L += ["", "Document type: these tables use the manifest type. The app reads it from page 1; on PDFs with fields it disagreed here: "
          + (", ".join(f"{a} read as {b}: {n}" for (a, b), n in sorted(wrong.items())) or "never") + f" (of {sum(bool(applicable(r['doc_type'])) for r, _ in pdfs)})."]  # fmt: skip

    hy_ids = (json.loads((CACHE / "sample.json").read_text())["doc_ids"] if (CACHE / "sample.json").exists() else [])  # fmt: skip
    by_id = {r["doc_id"]: r for r in rows}
    hy = [by_id[i] for i in hy_ids if cached("hybrid", i)]
    hst = states("hybrid", hy)
    h_dev = [r for r in hy if r["labeled"]]
    h_train = [r for r in hy if not r["labeled"]]

    L += ["", "## Overall, rules only (no model)", ""]
    L += overall([("15 labeled dev", dev, st), ("all others", rest, st),
                  ("others, train", [r for r in rest if r["split"] == "train"], st),
                  ("others, dev", [r for r in rest if r["split"] == "dev"], st)])  # fmt: skip
    L += [
        "",
        "## Overall, hybrid (rules + Qwen3.5-9B, what the app runs with a model)",
        "",
    ]
    L += overall([("15 labeled dev", h_dev, hst), ("train sample", h_train, hst),
                  ("train sample, rules only (same documents)", h_train, st)])  # fmt: skip

    L += ["", "## Overall by doc type", ""]
    for title, pool, s_ in (("Rules only", rest, st), ("Hybrid, train sample", h_train, hst), ("Hybrid, 15 labeled dev", h_dev, hst)):  # fmt: skip
        L += [f"{title}:", ""]
        L += overall([(k, [r for r in pool if kind(r) == k], s_) for k in sorted({kind(r) for r in pool if s_.get(r["doc_id"])})])  # fmt: skip
        L += [""]
    L += ["Rules only, other documents with OCR pages:", ""]
    L += overall([("OCR", [r for r, _ in ocr if not r["labeled"]], st)])

    L += ["", "## Gaps: Not found far above the dev documents", "",
          "Compared by document type. All 12 dev notices are HTML, so every PDF notice is a template the rules never saw. The dev baseline for bid_instructions is 2 documents and for spec 1, so treat those two as rough. A Not found can also be right: the document may not have the field.", "",
          "### Rules only, by doc type", ""]  # fmt: skip
    by_type = gaps(dev, rest, st, kind)
    L += gap_table(by_type, "doc type", 30)
    L += ["", "### What the Not found documents say about the field (rules only)", "",
          "Counted by code over each document's sentences. `no mention` means neither the field's cues (fields.py) nor the extra words in eval/coverage_all.py ALSO occur, so the field is probably truly absent. The other buckets mean the words are there and the rules gave nothing, which is not proof the value is there.", ""]  # fmt: skip
    L += why_table(by_type, rest, st, 30)
    L += ["", "### Rules only, by organization", ""]
    L += gap_table(gaps(dev, rest, st, lambda r: f"{r['issuer_org']} ({kind(r)})"), "organization", 40)  # fmt: skip
    L += ["", "### Hybrid train sample, by doc type", ""]
    L += gap_table(gaps(h_dev, h_train, hst, kind), "doc type", 30)

    L += [
        "",
        "## Per doc type x field, rules only (shares, Verified/Needs review/Not found)",
    ]
    L += type_table(dev, rest, st)
    L += ["", "## Per doc type x field, hybrid train sample"]
    L += type_table(h_dev, h_train, hst)
    L += ["", "## Per organization x doc type x field, rules only", "",
          "Cell: verified/needs review/not found/see other document, as document counts. `-`: the field does not apply to the type. All non-test documents, the 15 dev ones included.", ""]  # fmt: skip
    L += org_table(asked, st)
    L += ["", "## Per organization x doc type x field, hybrid train sample", ""]
    L += org_table(h_train, hst)

    L += ["", "## Hybrid sample and seconds per document", ""]
    if h_train:
        secs = sorted(cached("hybrid", r["doc_id"])["seconds"] for r in h_train)  # type: ignore[index]
        fails = sum(len(cached("hybrid", r["doc_id"])["failed_calls"]) for r in hy)  # type: ignore[index]
        L += [f"{len(h_train)} train documents (seed {SEED}), {len({r['issuer_org'] for r in h_train})} organizations; model seconds per document: median {secs[len(secs) // 2]:.0f}, mean {sum(secs) / len(secs):.0f}, max {secs[-1]:.0f}. Failed model calls (all {len(hy)} documents): {fails}. MacBook Air M4, one run; not Windows numbers.", "",
              "| document | organization | type | license | pages | OCR pages | s |", "|---|---|---|---|---|---|---|"]  # fmt: skip
        for r in h_train:
            c, h = cached("rules", r["doc_id"]), cached("hybrid", r["doc_id"])
            assert c and h
            L.append(f"| {r['doc_id'][:8]} | {r['issuer_org']} | {kind(r)} | {r['license_class']} | {c['pages'] or '-'} | {ocr_pages(c)} | {h['seconds']:.0f} |")  # type: ignore[arg-type,index]  # fmt: skip
        none = sorted({r["issuer_org"] for r in rows if r["split"] == "train"} - {r["issuer_org"] for r in h_train})  # fmt: skip
        L += ["", f"Train organizations with no notice, bid instructions or spec, so none in the sample: {', '.join(none) or 'none'}."]  # fmt: skip
    OUT.write_text("\n".join(L) + "\n")
    print(
        f"wrote {OUT.relative_to(ROOT)}: {len(asked)} documents rules, {len(hy)} hybrid"
    )


def compare(before: str) -> None:
    """Rules only, a saved cache (data/cache/coverage_all/<before>/) against the current one:
    states per doc type, then every doc type x field whose states moved, with the
    organizations of the documents that moved (P-036). Prints markdown; counts only."""
    rows = corpus()
    a, b = states(before, rows), states("rules", rows)
    kinds = sorted({kind(r) for r in rows if r["doc_id"] in b})
    print("| documents | doc type | n | fields | not found before | after | verified before | after | needs review before | after |")  # fmt: skip
    print("|---|---|---|---|---|---|---|---|---|---|")
    for label, keep in (("15 labeled dev", True), ("all others", False)):
        for k in kinds:
            ds = [
                r
                for r in rows
                if kind(r) == k and r["labeled"] == keep and r["doc_id"] in b
            ]
            if not any(b[r["doc_id"]] for r in ds):
                continue  # a doc type with no fields to answer
            ca = Counter(s for r in ds for s in a.get(r["doc_id"], {}).values())
            cb = Counter(s for r in ds for s in b[r["doc_id"]].values())
            n = sum(cb.values())
            pct = lambda c, s, n=n: f"{c[s]} ({100 * c[s] / n:.0f}%)"  # noqa: E731
            print(f"| {label} | {k} | {len(ds)} | {n} | {pct(ca, 'not_found')} | {pct(cb, 'not_found')} | {pct(ca, 'verified')} | {pct(cb, 'verified')} | {pct(ca, 'needs_review')} | {pct(cb, 'needs_review')} |")  # fmt: skip
    moved: dict = defaultdict(list)
    for r in rows:
        for f, s in b.get(r["doc_id"], {}).items():
            if (s0 := a.get(r["doc_id"], {}).get(f)) != s:
                moved[(kind(r), f, s0, s)].append(r)
    print(
        "\n| doc type | field | before | after | documents | organizations (documents) | doc ids |"
    )
    print("|---|---|---|---|---|---|---|")
    for (k, f, s0, s), ds in sorted(moved.items(), key=lambda t: (t[0][1], t[0][0])):
        orgs = ", ".join(f"{o} {n}" for o, n in Counter(r["issuer_org"] for r in ds).most_common())  # fmt: skip
        ids = " ".join(sorted(r["doc_id"][:8] for r in ds))
        print(f"| {k} | {f} | {s0} | {s} | {len(ds)} | {orgs} | {ids} |")


def main() -> None:
    ap = argparse.ArgumentParser(prog="eval.coverage_all")
    ap.add_argument("stage", choices=["rules", "hybrid", "report", "sample", "compare"])
    ap.add_argument(
        "--before",
        default="rules_before_p036",
        help="compare: the saved rules cache folder",
    )
    ap.add_argument(
        "--notes", type=Path, help="markdown placed under the report header"
    )
    a = ap.parse_args()
    if a.stage == "rules":
        rules_stage()
    elif a.stage == "hybrid":
        hybrid_stage()
    elif a.stage == "sample":
        for r in sample(corpus()):
            print(
                r["doc_id"][:8],
                kind(r),
                r["issuer_org"],
                ocr_pages(cached("rules", r["doc_id"])),  # pyright: ignore[reportArgumentType]
            )
    elif a.stage == "compare":
        compare(a.before)
    else:
        report(a.notes)


if __name__ == "__main__":
    main()
