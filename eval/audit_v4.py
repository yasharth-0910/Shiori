# ruff: noqa: E501
"""Native reader package v4 (measurement_plan.md section 3; dev-time only).

    uv run python -m eval.audit_v4

Writes into data/cache/audit/ (gitignored):
- readers_audit_v4.xlsx: Start here tab plus 3 tabs of rows (seed 20261128, quota 158)
- readers_audit_v4_key.json: what the sheet hides (split, label state, providers,
  agreement, cluster, stratum, inclusion weight, label file SHA-256)
- open_questions.xlsx: reader questions from decisions.md Open questions and roadmap Q18
- readers_audit_v4_build.md: counts, shortfalls, clusters, documents, excluded items

Reads dev and test label files (read-only) of open documents. Writes no label file and
makes no model or network call. Test verdicts are counts only (D-96).
"""

import hashlib
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path
from typing import Any

from shiori_core.fields import BY_ID, FIELD_IDS
from shiori_core.segment import parse_marker

from eval.audit_trim import AUDIT_KEYWORDS, RealSentences, clean_en
from eval.silver.config import TIER1
from eval.silver.prompt import applicable_fields

AUDIT_DIR = Path("data/cache/audit")
SHEET_OUT = AUDIT_DIR / "readers_audit_v4.xlsx"
KEY_OUT = AUDIT_DIR / "readers_audit_v4_key.json"
OQ_OUT = AUDIT_DIR / "open_questions.xlsx"
REPORT_OUT = AUDIT_DIR / "readers_audit_v4_build.md"
LABEL_DIRS = {
    "dev": Path("data/eval/dev/labels"),
    "test": Path("data/eval/test/labels"),
}
SEED = 20261128
QUOTA_TIER1, QUOTA_OTHER = 8, 6
JACCARD = (
    0.85  # starting value from the spec; check clusters by eye in the build report
)
TABS = 3
MAX_CANDIDATES = 4
DOC_TYPE_ORDER = ("notice", "bid_instructions", "spec")
# Extra body-text words for absent rows (D-81), on top of the field's heading cues and
# eval.audit_trim's lists. notice_date has no heading cue, so it gets the 公告 line.
EXTRA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "notice_date": ("公告", "令和"),
    "delivery_deadline": ("納期", "納入期日", "履行期限"),
}

MEANING = {
    "title": "The name of the work or purchase being tendered",
    "issuer_org": "The government body that issues the tender",
    "contracting_officer": "The official who signs the contract (title, name)",
    "notice_date": "The date the notice was published",
    "procurement_type": "Kind of procedure (open bid, proposal competition, etc.)",
    "award_method": "How the winner is chosen (lowest price, best value)",
    "item_category": "Category code numbers of what is bought",
    "scope_summary": "A short description of what the work or purchase is",
    "performance_period": "The period when the work is done",
    "delivery_deadline": "The last date to deliver the goods",
    "delivery_location": "Where the goods or work are delivered",
    "eligibility": "One condition a bidder must meet, or one reason that rules a bidder out",
    "unified_qualification": "The national unified bidder qualification needed (grade, category, region)",
    "deadlines": "One dated step: bid due, opening, questions due, briefing, etc.",
    "submission_modes": "How bids can be handed in (electronically, in person, by mail)",
    "bid_bond": "Deposit a bidder pays before bidding: required or waived",
    "performance_bond": "Deposit the winner pays for the contract: required or waived",
    "tax_basis": "Whether the bid amount includes or excludes consumption tax",
    "language_currency": "Language and currency used in the procedure",
    "required_documents": "One document a bidder must hand in",
    "contact": "Who to ask about the tender (office, phone or email)",
    "wto_covered": "Whether the WTO Government Procurement Agreement applies",
    "spec_access": "How a bidder gets the specification",
}
DEADLINE_KIND = {
    "bid_in_person": "Bids handed in person",
    "mail_arrival": "Mailed bids must arrive by",
    "electronic": "Electronic bids due",
    "bid_opening": "Bid opening",
    "question": "Questions due",
    "briefing": "Briefing",
    "document_request": "Request or collect the documents by",
    "application": "Application or proposal due",
    "other": "Dated step",
}
ELIG_POLARITY = {"requirement": "Requirement", "disqualification": "Cannot bid if"}
ISO = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:T(\d\d:\d\d):\d\d\+09:00)?")
YNU = " (Yes / No / Unsure)"
HEADERS = [
    "No", "Document", "Field", "Japanese source sentence(s)", "Our English answer",
    "Is the value correct?" + YNU, "Is this the right sentence for this field?" + YNU,
    "Is something missing from this answer?" + YNU, "Correct English (if No)",
    "Correct Japanese (if wrong)", "Comment",
]  # fmt: skip


@dataclass
class Unit:
    """One scalar label row or one list item: the thing a reader judges."""

    doc: str  # 8-char prefix
    doc_id: str
    split: str
    doc_type: str  # stratum: notice (incl. tender_page), bid_instructions, spec
    field: str
    status: str
    item: int | None  # list item index, None for a scalar row
    citations: list[str]
    en: str
    label: dict[str, Any]
    label_sha: str
    match: str = ""  # matching copy, never shown
    members: list["Unit"] = dc_field(
        default_factory=list
    )  # cluster, for representatives
    candidates: list[tuple[str, str, str]] = dc_field(default_factory=list)


def matching_copy(texts: list[str]) -> str:
    """NFKC, item numbering cut from each sentence, whitespace gone, digit runs to #."""
    out = []
    for t in texts:
        t = unicodedata.normalize("NFKC", t)
        m = parse_marker(t.lstrip())
        t = t.lstrip()[m.end :] if m else t
        out.append(re.sub(r"\d+", "#", re.sub(r"\s+", "", t)))
    return "".join(out)


def grams(s: str) -> set[str]:
    return {s[i : i + 3] for i in range(len(s) - 2)} or {s}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def cluster(units: list[Unit], threshold: float = JACCARD) -> list[list[Unit]]:
    """Single-link clusters of units whose matching copies are similar enough."""
    gs = [grams(u.match) for u in units]
    parent = list(range(len(units)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(units)):
        for j in range(i + 1, len(units)):
            if jaccard(gs[i], gs[j]) >= threshold:
                parent[root(i)] = root(j)
    groups: dict[int, list[Unit]] = defaultdict(list)
    for i, u in enumerate(units):
        groups[root(i)].append(u)
    return list(groups.values())


def fmt_dt(item: dict) -> str:
    if item.get("datetime"):
        m = ISO.match(item["datetime"])
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" + (
                f" {m.group(4)}" if m.group(4) else ""
            )
    return item.get("relative_text") or "(no date)"


def item_en(fieldname: str, item: dict) -> str:
    if fieldname == "eligibility":
        pol = ELIG_POLARITY.get(item.get("polarity", ""), "Condition")
        return f"{pol}: {item.get('text_en') or item.get('text_ja', '')}"
    if fieldname == "deadlines":
        en = f"{DEADLINE_KIND.get(item.get('kind', ''), 'Dated step')}: {fmt_dt(item)}"
        if "arrival_required" in (item.get("flags") or []):
            en += " (must arrive by then)"
        return en
    return item.get("name_en") or item.get("name_ja", "")


def scalar_en(label: dict) -> str:
    en = (label.get("value_en") or "").strip()
    if en:
        return clean_en(en) or en
    norm = label.get("normalized")
    return clean_en(json.dumps(norm, ensure_ascii=False)) or (
        label.get("value_ja") or ""
    )


def stratum(doc_type: str) -> str:
    return "notice" if doc_type == "tender_page" else doc_type


def load_units(lookup: RealSentences) -> tuple[list[Unit], dict[str, Any], list[str]]:
    """Units of every scored label row in dev and test whose document is open."""
    from collector.manifest import read_rows

    manifest = {r.doc_id: r for r in read_rows()}
    units: list[Unit] = []
    docs: dict[str, Any] = {}
    excluded: list[str] = []
    for split, folder in LABEL_DIRS.items():
        for p in sorted(folder.glob("*.jsonl")):
            raw = p.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            rows = [json.loads(x) for x in raw.decode().splitlines() if x.strip()]
            row = manifest.get(rows[0]["doc_id"])
            if row is None or row.license_class != "open":
                excluded.append(f"{p.name[:8]} ({split}, not open)")
                continue
            docs[row.doc_id[:8]] = row
            scored = set(applicable_fields(row.doc_type))
            for lab in rows:
                if lab["field"] not in scored:
                    continue
                base: dict[str, Any] = dict(
                    doc=row.doc_id[:8], doc_id=row.doc_id, split=split,
                    doc_type=stratum(row.doc_type), field=lab["field"],
                    status=lab["status"], label=lab, label_sha=sha,
                )  # fmt: skip
                items = (lab.get("normalized") or {}).get("items")
                if lab["status"] == "present" and BY_ID[lab["field"]].kind == "list":
                    for i, it in enumerate(items or []):
                        units.append(
                            Unit(
                                **base,
                                item=i,
                                citations=it.get("citations", []),
                                en=item_en(lab["field"], it),
                            )  # fmt: skip
                        )
                else:
                    en = "Not found" if lab["status"] == "absent" else scalar_en(lab)
                    units.append(
                        Unit(
                            **base,
                            item=None,
                            citations=lab.get("citations") or [],
                            en=en,
                        )
                    )
    for u in units:
        texts = [lookup.get(u.doc, c) for c in u.citations]
        u.match = matching_copy([t[1] for t in texts if t])
    return units, docs, excluded


def keywords(fieldname: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            BY_ID[fieldname].cues
            + AUDIT_KEYWORDS.get(fieldname, ())
            + EXTRA_KEYWORDS.get(fieldname, ())
        )
    )


def candidates(
    doc: str, fieldname: str, lookup: RealSentences
) -> list[tuple[str, str, str]]:
    """D-81: sentences with the most distinct keywords, then document order."""
    words = keywords(fieldname)
    scored = []
    for i, (sid, section, text) in enumerate(lookup.all_of(doc)):
        hits = sum(w in text for w in words)
        if hits:
            scored.append((-hits, i, (sid, section, text)))
    return [c for _, _, c in sorted(scored)[:MAX_CANDIDATES]]


@dataclass
class Picked:
    rows: list[Unit]
    shortfall: dict[str, int]  # field -> rows short of its own quota
    patterns: dict[str, int]  # field -> distinct patterns (incl. 1 absent row if any)
    clusters_in_stratum: Counter  # (field, doc type) -> clusters
    absent_pool: Counter  # field -> absent label rows
    auto_confirmed: list[str]  # absent rows dropped for no keyword hit


def pick(units: list[Unit], lookup: RealSentences, seed: int = SEED) -> Picked:
    rng = random.Random(seed)
    used: Counter = Counter()
    queues: dict[str, list[Unit]] = {}
    clusters_in_stratum: Counter = Counter()
    absent_pool: Counter = Counter()
    auto: list[str] = []
    absent_pick: dict[str, Unit] = {}
    for f in FIELD_IDS:
        mine = [u for u in units if u.field == f]
        reps: list[Unit] = []
        for status in sorted({u.status for u in mine} - {"absent"}):
            for group in cluster([u for u in mine if u.status == status]):
                group.sort(key=lambda u: (u.doc_id, u.item or 0))
                rep = rng.choice(group)
                rep.members = group
                reps.append(rep)
                clusters_in_stratum[(f, rep.doc_type)] += 1
        rng.shuffle(reps)
        queues[f] = reps
        absent = sorted(
            (u for u in mine if u.status == "absent"), key=lambda u: u.doc_id
        )
        absent_pool[f] = len(absent)
        rng.shuffle(absent)
        for a in absent:  # at most 1 absent row per field, one with candidates
            a.candidates = candidates(a.doc, f, lookup)
            if a.candidates:
                a.members = [a]
                absent_pick[f] = a
                break
            auto.append(f"{f} {a.doc}")

    chosen: list[Unit] = []
    by_field: Counter = Counter()

    def take_from(f: str) -> bool:
        """Round robin over doc types, least-used document first."""
        q = queues[f]
        if not q:
            return False
        done = Counter(u.doc_type for u in chosen if u.field == f)
        types = sorted(
            {u.doc_type for u in q},
            key=lambda t: (
                done[t],
                DOC_TYPE_ORDER.index(t) if t in DOC_TYPE_ORDER else 9,
            ),
        )
        pool = [u for u in q if u.doc_type == types[0]]
        best = min(pool, key=lambda u: used[u.doc])  # ties: seeded queue order
        q.remove(best)
        chosen.append(best)
        used[best.doc] += 1
        by_field[f] += 1
        return True

    shortfall: dict[str, int] = {}
    patterns: dict[str, int] = {}
    for f in FIELD_IDS:
        quota = QUOTA_TIER1 if f in TIER1 else QUOTA_OTHER
        patterns[f] = len(queues[f]) + (f in absent_pick)
        if f in absent_pick:
            chosen.append(absent_pick[f])
            used[absent_pick[f].doc] += 1
            by_field[f] += 1
        while by_field[f] < quota and take_from(f):
            pass
        if by_field[f] < quota:
            shortfall[f] = quota - by_field[f]
    extra = sum(shortfall.values())
    tier1 = [f for f in FIELD_IDS if f in TIER1]
    while extra and any(queues[f] for f in tier1):
        for f in tier1:
            if extra and take_from(f):
                extra -= 1
    return Picked(chosen, shortfall, patterns, clusters_in_stratum, absent_pool, auto)


def source_cell(u: Unit, lookup: RealSentences) -> str:
    if u.status == "absent":
        return (
            "Not found. Sentences in this document that might be about it:\n"
            + "\n".join(
                f"{i}) [{sid}] {sec + ' > ' if sec else ''}{text}"
                for i, (sid, sec, text) in enumerate(u.candidates, 1)
            )
        )
    lines = []
    first = lookup.get(u.doc, u.citations[0]) if u.citations else None
    if first and first[0]:
        lines.append(f"Section: {first[0]}")
    for c in u.citations:
        t = lookup.get(u.doc, c)
        lines.append(f"[{c}] {t[1] if t else '(sentence not found)'}")
    return "\n".join(lines)


def split_tabs(rows: list[Unit], tabs: int = TABS) -> list[list[Unit]]:
    """Whole documents per tab, filled in order to about len/tabs rows each."""
    target = len(rows) / tabs
    out: list[list[Unit]] = [[]]
    for doc in dict.fromkeys(u.doc for u in rows):
        group = [u for u in rows if u.doc == doc]
        if len(out) < tabs and len(out[-1]) >= target * 0.95:
            out.append([])
        out[-1].extend(group)
    return out


def inclusion(p: Picked, u: Unit) -> tuple[float, float]:
    """(inclusion probability, weight = cluster size / probability)."""
    if u.status == "absent":
        prob = 1 / p.absent_pool[u.field]
        return prob, 1 / prob
    picked = sum(
        1
        for r in p.rows
        if r.field == u.field and r.doc_type == u.doc_type and r.status != "absent"
    )
    prob = picked / p.clusters_in_stratum[(u.field, u.doc_type)]
    return prob, len(u.members) / prob


def key_row(no: int, tab: str, u: Unit, p: Picked) -> dict:
    prov = u.label.get("provenance") or {}
    prob, weight = inclusion(p, u)
    return {
        "no": no, "tab": tab, "doc": u.doc, "doc_id": u.doc_id, "split": u.split,
        "field": u.field, "item_index": u.item, "status": u.status,
        "tier1": u.field in TIER1, "stratum": f"{u.field} x {u.doc_type}",
        "cluster_size": len(u.members),
        "cluster_members": [[m.doc, m.item] for m in u.members],
        "inclusion_probability": round(prob, 4), "inclusion_weight": round(weight, 4),
        "final_state": prov.get("final_state"),
        "pre_labelers": [f"{x.get('provider')}/{x.get('model')}" for x in prov.get("pre_labelers", [])],
        "agreement": prov.get("agreement"), "reviewed_by": prov.get("reviewed_by"),
        "candidate_ids": [c[0] for c in u.candidates],
        "label_file_sha256": u.label_sha,
    }  # fmt: skip


# --- workbook styling (same look as eval/audit_trim.py) ---
NAVY, GREEN, SAND, WHITE = "2B4263", "2F6B4F", "F6EFE0", "FFFFFF"
ANSWER_FILL, NF_FILL, LINE = "EEF5F0", "FFF3D6", "CFC8B4"
WIDTHS = (6, 30, 24, 64, 40, 18, 18, 18, 32, 32, 28)
JP_FONT = "Noto Sans JP"  # Excel and Sheets fall back to a Japanese font if missing


def _styles() -> Any:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    thin = Side(style="thin", color=LINE)
    return Alignment, Border, Font, PatternFill, Side, thin


def write_start(
    ws: Any, title: str, minutes: str, guide: list[tuple[str, str]]
) -> None:
    Alignment, Border, Font, _, _, thin = _styles()
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 110
    ws["B2"] = title
    ws["B2"].font = Font(name="Arial", size=20, bold=True, color=NAVY)
    ws["B3"] = minutes
    ws["B3"].font = Font(name="Arial", size=12, color="5A5446")
    for i, (label, text) in enumerate(guide, 5):
        for col, val, bold in (("B", label, True), ("C", text, False)):
            c = ws[f"{col}{i}"]
            c.value = val
            c.font = Font(
                name="Arial", size=11, bold=bold, color=NAVY if bold else None
            )
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(bottom=thin)
        ws.row_dimensions[i].height = 20 + 15 * (len(text) // 95)


def write_rows_sheet(ws: Any, headers: list[str], rows: list[list[str]], widths: tuple, n_shown: int, docs_of: list[str], nf: list[bool], dropdown_cols: str) -> None:  # fmt: skip
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.worksheet.datavalidation import DataValidation

    Alignment, Border, Font, PatternFill, Side, thin = _styles()

    def fill(rgb: str) -> Any:
        return PatternFill("solid", fgColor=rgb)

    ws.append(headers)
    for r in rows:
        ws.append(r)
    for j, c in enumerate(ws[1]):
        c.font = Font(name="Arial", size=11, bold=True, color=WHITE)
        c.fill = fill(NAVY if j < n_shown else GREEN)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for j, w in enumerate(widths):
        ws.column_dimensions[chr(65 + j)].width = w
    ws.row_dimensions[1].height = 60
    ws.freeze_panes = "A2"
    dv = DataValidation(type="list", formula1='"Yes,No,Unsure"', allow_blank=True)
    ws.add_data_validation(dv)
    shade, prev = SAND, None
    for i, doc in enumerate(docs_of, 2):
        if prev is not None and doc != prev:
            shade = WHITE if shade == SAND else SAND
        new_doc, prev = doc != prev, doc
        for j, c in enumerate(ws[i]):
            c.fill = fill(
                ANSWER_FILL
                if j >= n_shown
                else (NF_FILL if nf[i - 2] and j in (3, 4) else shade)
            )
            top = Side(style="medium", color=NAVY) if new_doc and i > 2 else thin
            c.border = Border(left=thin, right=thin, top=top, bottom=thin)
            c.font = Font(
                name=JP_FONT if j in (1, 3) else "Arial", size=10, bold=j == 2
            )
            c.alignment = Alignment(wrap_text=True, vertical="top")
        dv.add(f"{dropdown_cols[0]}{i}:{dropdown_cols[1]}{i}")
    last = len(rows) + 1
    for word, bg, fg in (("Yes", "CFE8D5", "1E5B33"), ("No", "F6CFCB", "8A1F14"), ("Unsure", "FBE7B5", "7A5300")):  # fmt: skip
        ws.conditional_formatting.add(
            f"{dropdown_cols[0]}2:{dropdown_cols[1]}{last}",
            CellIsRule(
                operator="equal",
                formula=[f'"{word}"'],
                fill=PatternFill(bgColor=bg, fill_type="solid"),
                font=Font(color=fg),
            ),  # fmt: skip
        )


AUDIT_GUIDE = [
    ("What this is", "A computer program read public Japanese procurement documents and "
     "wrote short English answers, one field at a time. Each row on the Part 1, Part 2 and "
     "Part 3 tabs shows the Japanese sentence(s) it used and the English answer."),
    ("What to do", "For each row answer the three green Yes / No / Unsure columns. If the "
     "answer is wrong, type the correct English (and the Japanese, if you can)."),
    ("Is the value correct?", "Does the English say what the Japanese says, for this field?"),
    ("Right sentence?", "Is this the sentence that answers this field (column C explains "
     "the field)? A correct value from the wrong place is No here."),
    ("Something missing?", "Does the sentence say more that belongs in this answer (for "
     "example a second date, a condition or an exception)? Yes means something is missing."),
    ("Not found rows (yellow)", "The program found nothing for that field. Column D lists up "
     "to 4 sentences from the same document picked by keyword. 'Is the value correct?' = Yes "
     "if none of them answers the field. If one does, answer No and type its number in "
     "Comment. Right sentence: leave blank or Unsure. Missing: Yes if one of them answers it."),
    ("Similar rows", "Many documents repeat the same standard sentences. Each row stands for "
     "a group of near-identical sentences. Judge only the sentence shown in the row."),
    ("If you are not sure", "Choose Unsure. That is a fine answer."),
    ("Is this graded?", "No. You are not being tested. The program is."),
    ("The documents", "All the documents are public and have an open licence."),
]  # fmt: skip

OQ_GUIDE = [
    ("What this is", "Questions about Japanese wording that the author (a beginner in "
     "Japanese) could not settle. Each row has the sentence(s), where they come from, one "
     "line of context and the question."),
    ("What to do", "Type your answer in the green Answer column, and a note if you like. "
     "Unsure is a fine answer."),
    ("The documents", "All the documents are public and have an open licence."),
]  # fmt: skip


@dataclass
class OQ:
    """One reader question. Sentences come from the document at build time."""

    ref: str  # where it is logged
    doc: str
    sids: list[str]
    context: str
    question: str


# From docs/decisions.md Open questions and roadmap Q18. English only here; the
# Japanese is read from the documents when the sheet is built.
OPEN_QUESTIONS = [
    OQ("decisions.md Open questions (D-128)", "fb226cbd", ["p2_s1", "p2_s2"],
       "We list this as an eligibility item: 'Cannot bid if' the bidder is a gang-related business.",
       "Is this a condition for taking part in the bid, or only about not signing a contract with a winner?"),
    OQ("decisions.md Open questions (D-128)", "2f2f5bd3", ["p1_s34", "p1_s35", "p1_s36", "p2_s1", "p2_s2", "p2_s8"],
       "Our answer for 'how bids can be handed in' says mail only, but there is also a bid place and time.",
       "Can bids be handed in person at the bid place, by mail, or both?"),
    OQ("decisions.md Open questions (F-0262)", "1bfaa824", ["h_s32"],
       "This line sits inside the notice itself, under the specification heading.",
       "Does it send the reader to another document for the specification? If so, which one (spec, another notice, bid instructions)?"),
    OQ("decisions.md Open questions (F-0264)", "262e3a41", ["h_s34"],
       "Under the specification heading; we read it as 'see the bid instructions'.",
       "Does this point to the bid instructions for the specification, or say something else?"),
    OQ("decisions.md Open questions (F-0268)", "e8ca985b", ["p1_s1", "p1_s2"],
       "The document asks for a proposal and has a selection committee, but never says 企画競争 or プロポーザル.",
       "Is this procedure a proposal competition (choosing the best proposal), or another kind?"),
    OQ("decisions.md Open questions (F-0304)", "e8ca985b", ["p4_s5", "p4_s6", "p4_s7", "p4_s8", "p4_s9", "p4_s10"],
       "The contact section names two offices. We used the first one (procedure and contract).",
       "Which office is the contact for a bidder's questions about the tender? Or both?"),
    OQ("decisions.md Open questions (dev relabel)", "563042df", ["h_s48", "h_s49"],
       "We call this deadline an 'application' deadline (end of the period to hand in a proposal). Judged by cue words only.",
       "Is this the deadline to hand in the proposal or application?"),
    OQ("decisions.md Open questions (dev relabel)", "4b0b9d82", ["h_s38", "h_s39"],
       "Same as above: called an 'application' deadline from cue words only.",
       "Is this the deadline to hand in the proposal or application?"),
    OQ("decisions.md Open questions (model-proposed application rows)", "d230e51e", ["h_s58"],
       "A model called this an 'application' deadline; nobody checked it against the sentence.",
       "What is due at this time? Is it the proposal or application deadline?"),
    OQ("decisions.md Open questions (model-proposed application rows)", "28ad40ea", ["p2_s24"],
       "A model called this an 'application' deadline; nobody checked it.",
       "What is due at this time? Is it the proposal or application deadline?"),
    OQ("decisions.md Open questions (model-proposed application rows)", "28ad40ea", ["p3_s20"],
       "A model called this an 'application' deadline; nobody checked it.",
       "What is due at this time? Is it the proposal or application deadline?"),
    OQ("decisions.md Open questions (model-proposed application rows)", "84e9d0c8", ["h_s66"],
       "A model called this an 'application' deadline; nobody checked it.",
       "What is due at this time? Is it the proposal or application deadline?"),
    OQ("decisions.md Open questions (model-proposed application rows)", "a81e99fe", ["h_s66"],
       "A model called this an 'application' deadline; nobody checked it.",
       "What is due at this time? Is it the proposal or application deadline?"),
    OQ("roadmap Q18 (bare 名称 heading)", "d4000027", ["p1_s14", "p1_s15"],
       "A heading that is only 名称 ('name'). Here it sits under a heading about the office the work is commissioned to.",
       "Whose name follows this 名称: the work's, a company's or an office's?"),
    OQ("roadmap Q18 (bare 名称 heading)", "081d2756", ["p5_s36", "p5_s37"],
       "Another bare 名称 heading, under the office that handles the contract.",
       "Whose name follows this 名称: the work's, a company's or an office's? Could a bare 名称 ever be the work's title?"),
    OQ("decisions.md Open questions (heading survey 2)", "53320d90", ["p5_s17"],
       "We read this heading as the chosen candidate's name and score in a selection result, so not the work's title.",
       "Is that right? What does this heading introduce?"),
    OQ("decisions.md Open questions (heading survey 2)", "01e953d8", ["p6_s7"],
       "Same reading as above, for 契約候補者.",
       "Is that right? What does this heading introduce?"),
    OQ("decisions.md Open questions (heading survey 3)", "29367ecd", ["h_s39"],
       "We read this as the heading of the bidder eligibility conditions, though it has no 参加資格 word.",
       "Is this the eligibility heading (the conditions a bidder must meet)?"),
]  # fmt: skip
# Logged reader questions left out, with the reason (for the build report).
OQ_LEFT_OUT = [
    "issuer_org for a school or centre (99044e93, f31471b2, 070b894e): documents restricted",
    "cover line that is only a place name (e81e9338, 94b7145f): documents restricted",
    "Hokkaido 84f65380 numbering 2の(5): a PDF check of numbers, not a reading question",
    "Okayama 44473a6e weekday: date arithmetic, a reader cannot tell which part is the typo either",
    "roster, contact.phone, schema_valid, storage questions: decided or not about Japanese",
]


def oq_rows(lookup: RealSentences) -> list[list[str]]:
    out = []
    for i, q in enumerate(OPEN_QUESTIONS, 1):
        lines = []
        for sid in q.sids:
            t = lookup.get(q.doc, sid)
            if t is None:
                raise SystemExit(f"open question {i}: {q.doc} {sid} not found")
            lines.append(f"[{sid}] {t[1]}")
        sec = lookup.get(q.doc, q.sids[0])
        section = f"Section: {sec[0]}\n" if sec and sec[0] else ""
        out.append(
            [
                str(i),
                q.doc,
                section + "\n".join(lines),
                ", ".join(q.sids),
                q.context,
                q.question,
                "",
                "",
            ]
        )
    return out


def write_open_questions(
    lookup: RealSentences, docs_title: dict[str, str], path: Path = OQ_OUT
) -> list[str]:
    from openpyxl import Workbook

    rows = oq_rows(lookup)
    for r in rows:
        r[1] = f"{docs_title.get(r[1], '')} [{r[1]}]"
    wb = Workbook()
    start = wb.active
    assert start is not None
    start.title = "Start here"
    write_start(
        start,
        "Shiori: open questions",
        f"{len(rows)} short questions, about 20 to 30 minutes.",
        OQ_GUIDE,
    )
    ws = wb.create_sheet("Questions")
    headers = [
        "No",
        "Document",
        "Japanese sentence(s)",
        "Sentence id",
        "Context",
        "Question",
        "Answer",
        "Comment",
    ]
    write_rows_sheet(
        ws,
        headers,
        rows,
        (6, 28, 64, 14, 40, 40, 40, 28),
        6,
        [r[1] for r in rows],
        [False] * len(rows),
        "GG",
    )
    ws.data_validations.dataValidation = []  # free-text answers here, no dropdown
    wb.active = 1
    wb.save(path)
    return sorted({q.doc for q in OPEN_QUESTIONS})


def build() -> None:
    from openpyxl import Workbook

    lookup = RealSentences()
    units, docs, excluded = load_units(lookup)
    p = pick(units, lookup)
    rows = sorted(p.rows, key=lambda u: (u.doc, FIELD_IDS.index(u.field), u.item or 0))
    tabs = split_tabs(rows)
    wb = Workbook()
    start = wb.active
    assert start is not None
    start.title = "Start here"
    write_start(start, "Shiori: reader check",
                f"{len(rows)} rows in 3 parts. About 2 to 2.5 hours in all; one part at a sitting is fine.",
                AUDIT_GUIDE)  # fmt: skip
    key, no = [], 0
    for t, tab_rows in enumerate(tabs, 1):
        name = f"Part {t}"
        values = []
        for u in tab_rows:
            no += 1
            values.append([
                str(no), f"{docs[u.doc].title_ja} [{u.doc}]",
                f"{u.field}\n{MEANING[u.field]}", source_cell(u, lookup), u.en,
                "", "", "", "", "", "",
            ])  # fmt: skip
            key.append(key_row(no, name, u, p))
        write_rows_sheet(wb.create_sheet(name), HEADERS, values, WIDTHS, 5,
                         [u.doc for u in tab_rows], [u.status == "absent" for u in tab_rows], "FH")  # fmt: skip
    wb.active = 1
    wb.save(SHEET_OUT)
    key += [
        {"no": None, "doc": a.split()[1], "field": a.split()[0], "status": "absent",
         "kind": "auto_confirmed_no_keyword_hit",
         "note": "no keyword match in the document; not proof of absence (D-81)"}
        for a in p.auto_confirmed
    ]  # fmt: skip
    KEY_OUT.write_text(json.dumps(key, ensure_ascii=False, indent=1))
    oq_docs = write_open_questions(
        lookup, {k: v.title_ja for k, v in docs.items()} | titles(OPEN_QUESTIONS)
    )
    write_report(p, rows, tabs, units, excluded, oq_docs)
    print(REPORT_OUT.read_text())


def titles(qs: list[OQ]) -> dict[str, str]:
    from collector.manifest import read_rows

    want = {q.doc for q in qs}
    return {r.doc_id[:8]: r.title_ja for r in read_rows() if r.doc_id[:8] in want}


def write_report(p: Picked, rows: list[Unit], tabs: list[list[Unit]], units: list[Unit], excluded: list[str], oq_docs: list[str]) -> None:  # fmt: skip
    by_field = Counter(u.field for u in rows)
    lines = [
        "# Reader package v4: build report", "",
        f"Seed {SEED}, Jaccard {JACCARD}, quota {QUOTA_TIER1} x tier 1 + {QUOTA_OTHER} x other "
        f"= {QUOTA_TIER1 * len(TIER1) + QUOTA_OTHER * (len(FIELD_IDS) - len(TIER1))}.",
        f"Rows in the sheet: {len(rows)}; tabs: {', '.join(str(len(t)) for t in tabs)}.",
        f"Units before dedupe (scored rows and list items, open documents): {len(units)}.",
        f"Documents in the sheet: {len({u.doc for u in rows})}; splits: {dict(Counter(u.split for u in rows))}.",
        f"Statuses: {dict(Counter(u.status for u in rows))}; doc types: {dict(Counter(u.doc_type for u in rows))}.",
        f"Label files excluded (not open): {excluded or 'none'}.",
        f"Absent rows dropped for no keyword hit (D-81): {p.auto_confirmed or 'none'}.", "",
        "| field | tier 1 | quota | rows | distinct patterns | units | absent labels | shortfall |",
        "|---|---|---|---|---|---|---|---|",
    ]  # fmt: skip
    for f in FIELD_IDS:
        quota = QUOTA_TIER1 if f in TIER1 else QUOTA_OTHER
        n_units = sum(u.field == f for u in units)
        lines.append(
            f"| {f} | {'yes' if f in TIER1 else ''} | {quota} | {by_field[f]} | {p.patterns[f]} "
            f"| {n_units} | {p.absent_pool[f]} | {p.shortfall.get(f, '')} |"
        )
    lines += ["", f"Shortfall total {sum(p.shortfall.values())}, given to tier 1 fields "
              f"as far as they had patterns left.", "",
              "Clusters of 3 or more in the sheet (check by eye that they are near-duplicates):", ""]  # fmt: skip
    for u in rows:
        if len(u.members) >= 3:
            lines.append(
                f"- {u.field} {u.status}: {len(u.members)} units, docs {sorted({m.doc for m in u.members})}"
            )
    lines += ["", "Notes:",
              "- Date-only sentences collapse into one pattern (digit runs become #), so "
              "notice_date has 3 patterns for 17 rows and one deadlines cluster joins date "
              "lines whose kind may differ. That follows the spec; the digits are the content there.",
              "- The workbook has a Start here tab before the 3 tabs of rows."]  # fmt: skip
    lines += ["", f"Documents per row count: {dict(Counter(u.doc for u in rows))}", "",
              f"Open questions sheet: {len(OPEN_QUESTIONS)} questions, documents {oq_docs}.",
              "Left out:", *[f"- {x}" for x in OQ_LEFT_OUT]]  # fmt: skip
    REPORT_OUT.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
