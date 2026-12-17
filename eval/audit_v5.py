# ruff: noqa: E501
"""Native reader package v5 (P-040; dev-time only; measurement_plan.md section 3).

    uv run python -m eval.audit_v5

Writes into data/cache/audit/send/ (gitignored):
- Shiori reader check v5.xlsx: Start here, Part 1 (Shiori's own Verified and Needs review
  answers on open train documents), Parts 2 to 4 (the 158 label-audit rows of v4, same seed)
- Shiori reader questions v5.xlsx: the 18 v4 questions plus the reader questions logged since,
  ordered by how many documents and organizations the answer would settle
- KEY v5 (not for readers).json: what the sheets hide
and data/cache/audit/readers_audit_v5_build.md (counts, shortfalls, webcheck result).

Part 1 comes from the coverage caches (data/cache/coverage_all/: rules cache = P-036 rules,
hybrid cache = P-034 model run, used only for the three model-read list fields). Train split,
open licence only: no dev label, no test document is read for Part 1. Parts 2 to 4 reuse
eval.audit_v4 (reads dev and test label files read-only, as v4 did). No model, no network.
Both files are byte for byte the same on a second run (zip timestamps and properties fixed).
"""

import json
import math
import random
import re
import subprocess
import unicodedata
import zipfile
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from shiori_core.fields import FIELD_IDS

from eval import audit_v4 as v4
from eval import coverage_all as ca
from eval.audit_trim import RealSentences
from eval.coverage_report import applicable
from eval.silver.config import TIER1

SEND_DIR = Path("data/cache/audit/send")
CHECK_OUT = SEND_DIR / "Shiori reader check v5.xlsx"
QUESTIONS_OUT = SEND_DIR / "Shiori reader questions v5.xlsx"
KEY_OUT = SEND_DIR / "KEY v5 (not for readers).json"
REPORT_OUT = Path("data/cache/audit/readers_audit_v5_build.md")
V4_KEY = Path("data/cache/audit/readers_audit_v4_key.json")

SEED1 = 20261217  # Part 1 only; Parts 2 to 4 keep v4's seed (20261128)
TARGET1, MAX_PER_ORG, REVIEW_SHARE = 60, 4, 0.4
MODEL_FIELDS = (
    "eligibility",
    "deadlines",
    "required_documents",
)  # read by the model in the hybrid path (D-69)
FIXED_TIME = datetime(2026, 12, 17)

# --- styling, matching data/cache/audit/send/*.xlsx ---------------------------------------------
BLUE, GREEN = "2D4A8A", "2F6B4F"  # header fill: reading columns, answer columns
SAND, WHITE, ANSWER, YELLOW = "FBF7EE", "FFFFFF", "E6F2E8", "FFF2C2"
LINE, INK, GREY = "D9CFBD", "1C1A19", "5E5850"
JP, LATIN = "Yu Gothic", "Arial"
YNU = " (Yes / No / Unsure)"
HEADERS = [
    "No", "Document", "Field", "Japanese source sentence(s)", "Our answer",
    "Is the value correct?" + YNU, "Is this the right sentence for this field?" + YNU,
    "Is something missing from this answer?" + YNU, "Correct English (if No)",
    "Correct Japanese (if wrong)", "Comment",
]  # fmt: skip
WIDTHS = (6, 28, 26, 58, 36, 16, 18, 18, 30, 30, 24)
Q_HEADERS = [
    "No", "Document", "Japanese sentence(s)", "Sentence id", "Context", "Question",
    "Documents it affects", "Organizations it affects", "Answer", "Comment",
]  # fmt: skip
Q_WIDTHS = (6, 26, 58, 13, 36, 40, 13, 14, 30, 26)


def _x() -> Any:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    return Alignment, Border, Font, PatternFill, Side


def _wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in "WF"


def n_lines(text: str, width: float, jp: bool) -> int:
    """Wrapped lines of a cell at a column width (Excel units). Slightly generous, so nothing is cut."""
    cjk, lat = (2.3, 1.1) if jp else (2.1, 1.05)
    return sum(
        max(
            1,
            math.ceil(sum(cjk if _wide(c) else lat for c in par) / max(width - 1.5, 1)),
        )
        for par in (text or "").split("\n")
    )


def row_height(
    cells: list[str], widths: tuple, jp_cols: set[int], floor: int = 24
) -> float:
    h = floor
    for j, t in enumerate(cells):
        per = 18 if j in jp_cols else 15
        h = max(h, per * n_lines(t, widths[j], j in jp_cols) + 12)
    return min(h, 409)


def fill(rgb: str) -> Any:
    return _x()[3]("solid", fgColor=rgb)


def write_start(ws: Any, title: str, sub: str, guide: list[tuple[str, str]], key: list[tuple[str, str]]) -> None:  # fmt: skip
    Alignment, Border, Font, _, Side = _x()
    thin = Side(style="thin", color=LINE)
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    for col, w in (("A", 3), ("B", 26), ("C", 95)):
        ws.column_dimensions[col].width = w
    ws["B2"], ws["B3"] = title, sub
    ws["B2"].font = Font(name=LATIN, size=22, bold=True, color=INK)
    ws["B3"].font = Font(name=LATIN, size=12, color=GREY)
    ws.row_dimensions[2].height, ws.row_dimensions[3].height = 34, 20
    r = 5
    for label, text in guide:
        for col, val, bold in (("B", label, True), ("C", text, False)):
            c = ws[f"{col}{r}"]
            c.value = val
            c.font = Font(name=LATIN, size=12, bold=bold, color=BLUE if bold else INK)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.fill = fill(SAND)
            c.border = Border(bottom=thin)
        ws.row_dimensions[r].height = max(27, 17 * n_lines(text, 95, False) + 10)
        r += 1
    r += 1
    ws[f"B{r}"] = "Colours"
    ws[f"B{r}"].font = Font(name=LATIN, size=12, bold=True, color=BLUE)
    for rgb, text in key:
        r += 1
        sw, c = ws[f"B{r}"], ws[f"C{r}"]
        sw.fill = fill(rgb)
        sw.border = Border(left=thin, right=thin, top=thin, bottom=thin)
        c.value = text
        c.font = Font(name=LATIN, size=12, color=INK)
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[r].height = max(24, 17 * n_lines(text, 95, False) + 8)


def write_table(
    ws: Any, headers: list[str], rows: list[list[str]], widths: tuple, n_read: int,
    jp_cols: set[int], yellow: list[bool], freeze: str, dropdown: str | None,
    center_cols: tuple[int, ...] = (),
) -> None:  # fmt: skip
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    Alignment, Border, Font, PatternFill, Side = _x()
    thin = Side(style="thin", color=LINE)
    ws.sheet_view.showGridLines = False
    ws.append(headers)
    for r in rows:
        ws.append(r)
    for j, c in enumerate(ws[1]):
        c.font = Font(name=LATIN, size=12, bold=True, color=WHITE)
        c.fill = fill(BLUE if j < n_read else GREEN)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for j, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(j + 1)].width = w
    ws.row_dimensions[1].height = max(44, 17 * max(n_lines(h, widths[j], False) for j, h in enumerate(headers)) + 8)  # fmt: skip
    ws.freeze_panes = freeze
    ws.page_setup.orientation = "landscape"  # prints and converts to PDF one sheet wide
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    for i, vals in enumerate(rows, 2):
        base = SAND if i % 2 else WHITE
        for j, c in enumerate(ws[i]):
            c.fill = fill(
                ANSWER if j >= n_read else (YELLOW if yellow[i - 2] and j < 5 else base)
            )
            c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
            c.font = Font(name=JP if j in jp_cols else LATIN, size=12 if j in jp_cols else 11, bold=j == 0, color=INK)  # fmt: skip
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if j in center_cols else None)  # fmt: skip
        ws.row_dimensions[i].height = row_height(
            [str(v or "") for v in vals], widths, jp_cols
        )
    if dropdown:
        dv = DataValidation(type="list", formula1='"Yes,No,Unsure"', allow_blank=True)
        ws.add_data_validation(dv)
        rng = f"{dropdown}2:H{len(rows) + 1}"  # dropdown = first answer column
        dv.add(rng)
        for word, bg, fg in (("Yes", "CFE8D5", "1E5B33"), ("No", "F6CFCB", "8A1F14"), ("Unsure", "FBE7B5", "7A5300")):  # fmt: skip
            ws.conditional_formatting.add(
                rng,
                CellIsRule(
                    operator="equal",
                    formula=[f'"{word}"'],
                    fill=PatternFill(bgColor=bg, fill_type="solid"),
                    font=Font(color=fg),
                ),  # fmt: skip
            )


def save_fixed(wb: Any, path: Path) -> None:
    """Same bytes on every run: fixed document properties and zip entry times."""
    wb.properties.created = wb.properties.modified = FIXED_TIME
    wb.properties.creator = wb.properties.lastModifiedBy = "Shiori"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    with zipfile.ZipFile(path) as z:
        items = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    # openpyxl stamps the save time into core.xml whatever the property says; pin it
    items = [(n, re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", rb"\g<1>2026-12-17T00:00:00Z", d) if n == "docProps/core.xml" else d) for n, d in items]  # fmt: skip
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            zi = zipfile.ZipInfo(name, (2026, 12, 17, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)


# --- Part 1: Shiori's own answers ---------------------------------------------------------------
ENUM = {
    "procurement_type": ("type", {"open_competitive": "Open competitive bidding", "designated_competitive": "Selective bidding", "proposal_competition": "Proposal competition", "open_counter": "Open counter"}),
    "award_method": ("method", {"best_value": "Best-value award", "lowest_price": "Lowest-price award"}),
}  # fmt: skip
MODES: dict[str, str] = {
    "in_person": "in person",
    "mail": "by mail",
    "electronic": "electronically",
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]  # fmt: skip


def iso_en(iso: Any) -> str | None:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", iso) if isinstance(iso, str) else None
    return f"{MONTHS[int(m[2]) - 1]} {int(m[3])}, {m[1]}" if m else None


def answer_en(f: dict, item: dict | None) -> tuple[str, bool]:
    """(answer, in_english). English is written by code from the stored value where the value is a
    date, a code or a fixed set of words. Free text has no English in the caches (the app translates it
    on screen), so the Japanese value is shown as the program extracted it, marked in_english False."""
    name: str = f["field"]
    n: dict[str, Any] = f.get("normalized") or {}
    if item is not None:
        if name == "deadlines":
            return v4.item_en(name, item), True
        if name == "eligibility":
            pol = v4.ELIG_POLARITY.get(item.get("polarity") or "", "Condition")
            return f"{pol}: {item.get('text_ja') or ''}", False
        return item.get("text_ja") or item.get("name_ja") or "", False
    if name in ENUM and ENUM[name][1].get(n.get(ENUM[name][0], "")):
        return ENUM[name][1][n[ENUM[name][0]]], True
    if name in ("notice_date", "delivery_deadline") and iso_en(n.get("date")):
        return iso_en(n["date"]) or "", True
    if name == "performance_period" and (n.get("end") or n.get("start")):
        a = iso_en(n.get("start")) or n.get("relative_text") or "(start not stated)"
        return f"From {a} to {iso_en(n.get('end')) or '(end not stated)'}", True
    if name == "unified_qualification" and n.get("grades"):
        return f"Grades {', '.join(n['grades'])} in {n.get('category') or '(category not stated)'}" + (f", region {n['region']}" if n.get("region") else ""), True  # fmt: skip
    if name == "submission_modes" and n.get("modes"):
        modes = ", ".join(MODES.get(str(m), str(m)) for m in n["modes"])
        return f"Bids accepted: {modes}" + ("; mail is not allowed" if n.get("mail_not_allowed") else ""), True  # fmt: skip
    if name in ("bid_bond", "performance_bond") and n.get("status"):
        return {"waived": "Waived (not required)", "required": "Required"}.get(str(n["status"]), str(n["status"])) + (f", {n['rate_percent']}%" if n.get("rate_percent") else ""), True  # fmt: skip
    if name == "tax_basis" and n.get("basis"):
        return {"bid_excludes_tax": "Bid amount excludes consumption tax (tax is added)", "bid_includes_tax": "Bid amount includes consumption tax"}.get(str(n["basis"]), str(n["basis"])), True  # fmt: skip
    if name == "wto_covered" and "covered" in n:
        return "WTO Government Procurement Agreement applies" if n["covered"] else "WTO Government Procurement Agreement does not apply", True  # fmt: skip
    if name == "language_currency" and n.get("language"):
        return f"Language: {({'ja': 'Japanese'}).get(str(n['language']), n['language'])}; currency: {({'JPY': 'Japanese yen'}).get(str(n.get('currency')), n.get('currency'))}", True  # fmt: skip
    if name == "item_category" and n.get("codes"):
        return "Category codes: " + ", ".join(n["codes"]), True
    if name == "contracting_officer" and (n.get("title") or n.get("name")):
        return f"Title: {n.get('title') or '-'}; name: {n.get('name') or '-'}", False
    if name == "contact" and n:
        return "; ".join(f"{k}: {n[k]}" for k in ("org", "department", "phone", "email") if n.get(k)), False  # fmt: skip
    if name == "spec_access" and n.get("mode"):
        return f"Specification: {n['mode']}", True
    return f.get("value_en") or f.get("value_ja") or "", bool(f.get("value_en"))


def merged_states(fixtures: list[dict]) -> list[dict[str, str]]:
    """The app's own stateOf (app/src/status.ts) per field, as eval.coverage_all.states does it."""
    js = (
        "import {stateOf} from './app/src/status.ts'; let s=''; process.stdin.on('data',d=>s+=d).on('end',()=>{"
        "for (const l of s.split('\\n').filter(Boolean)) { const fx=JSON.parse(l);"
        "console.log(JSON.stringify(Object.fromEntries(fx.fields.map(f=>[f.field, stateOf(f, fx.sentences)])))) }})"
    )
    out = subprocess.run(
        ["node", "--no-warnings", "--experimental-strip-types", "--input-type=module", "-e", js],
        input="".join(json.dumps(fx) + "\n" for fx in fixtures),
        capture_output=True, text=True, encoding="utf-8", cwd=ca.ROOT, check=True,
    ).stdout.splitlines()  # fmt: skip
    assert len(out) == len(fixtures)
    return [json.loads(x) for x in out]


@dataclass
class P1:
    unit: v4.Unit
    org: str
    state: str
    in_english: bool
    source: str  # which cache the answer came from
    sections: list[str]


class CacheSentences:
    """get / all_of over the sentences stored in a coverage cache (the sentences Shiori saw)."""

    def __init__(self, sentences: dict[str, dict]) -> None:
        self.s = sentences

    @staticmethod
    def section(s: dict) -> str:
        return " > ".join(t or p for p, t in zip(s["section_path"], s["section_titles"], strict=False))  # fmt: skip

    def get(self, sid: str) -> tuple[str, str] | None:
        s = self.s.get(sid)
        return (self.section(s), s["text_orig"]) if s else None


def part1_pool() -> tuple[list[P1], dict[str, dict], dict[str, CacheSentences], dict]:
    rows = ca.corpus()
    pool = [r for r in rows if r["split"] == "train" and r["license_class"] == "open" and not r["labeled"] and r["format"] != "zip" and applicable(r["doc_type"])]  # fmt: skip
    pool.sort(key=lambda r: r["doc_id"])
    fixtures, meta = [], []
    for r in pool:
        c = ca.cached("rules", r["doc_id"])
        if not c or not c["fields"]:
            continue
        fx = json.loads(json.dumps(c["fields"]))  # a copy
        h = ca.cached("hybrid", r["doc_id"])
        src = {f["field"]: "rules" for f in fx["fields"]}
        if h and h["fields"]:
            hf = {f["field"]: f for f in h["fields"]["fields"]}
            fx["fields"] = [hf[f["field"]] if f["field"] in MODEL_FIELDS and f["field"] in hf else f for f in fx["fields"]]  # fmt: skip
            src |= {k: "hybrid" for k in MODEL_FIELDS}
        fixtures.append(fx)
        meta.append((r, src))
    states = merged_states(fixtures)
    units: list[P1] = []
    docs, sent = {}, {}
    for (r, src), fx, st in zip(meta, fixtures, states, strict=True):
        d = r["doc_id"][:8]
        docs[d] = r
        sent[d] = CacheSentences(fx["sentences"])
        for f in fx["fields"]:
            if f["field"] not in applicable(r["doc_type"]) or st[f["field"]] not in ("verified", "needs_review"):  # fmt: skip
                continue
            targets: list[tuple[int | None, dict | None, list[str]]] = (
                [(i, it, it["citations"]) for i, it in enumerate(f["items"])]
                if f["items"]
                else [(None, None, f["citations"])]  # fmt: skip
            )
            for i, it, cites in targets:
                cites = [c for c in cites if c in fx["sentences"]]
                if not cites:
                    continue
                en, in_en = answer_en(f, it)
                u = v4.Unit(
                    doc=d, doc_id=r["doc_id"], split="train", doc_type=v4.stratum(r["doc_type"]),
                    field=f["field"], status=st[f["field"]], item=i, citations=cites, en=en,
                    label={}, label_sha="",
                )  # fmt: skip
                u.match = v4.matching_copy(
                    [fx["sentences"][c]["text_orig"] for c in cites]
                )
                units.append(P1(u, r["issuer_org"], st[f["field"]], in_en, src[f["field"]], [sent[d].section(fx["sentences"][c]) for c in cites]))  # fmt: skip
    stats = {"documents": len(docs), "units": len(units)}
    return units, docs, sent, stats


def pick_part1(units: list[P1]) -> tuple[list[P1], dict]:  # fmt: skip
    rng = random.Random(SEED1)
    by_key: dict[tuple[str, str], list[P1]] = defaultdict(list)
    for p in sorted(
        units, key=lambda p: (p.unit.doc_id, p.unit.field, p.unit.item or 0)
    ):
        by_key[(p.unit.field, p.state)].append(p)
    reps: list[P1] = []
    clusters = 0
    for key in sorted(
        by_key
    ):  # one representative per cluster of near-identical rows (as v4)
        for group in v4.cluster([p.unit for p in by_key[key]]):
            group.sort(key=lambda u: (u.doc_id, u.item or 0))
            rep = rng.choice(group)
            rep.members = group
            reps.append(next(p for p in by_key[key] if p.unit is rep))
            clusters += 1
    by_org: dict[str, list[P1]] = defaultdict(list)
    for p in reps:
        by_org[p.org].append(p)
    for org in by_org:
        rng.shuffle(by_org[org])
    orgs = sorted(by_org)
    rng.shuffle(orgs)
    picked: list[P1] = []
    per_org, per_field, per_strat, per_doc = Counter(), Counter(), Counter(), Counter()
    n_review = 0
    while len(picked) < TARGET1:
        moved = False
        for org in sorted(orgs, key=lambda o: (per_org[o], orgs.index(o))):
            if per_org[org] >= MAX_PER_ORG or not by_org[org] or len(picked) >= TARGET1:
                continue
            want = (
                "needs_review"
                if n_review < REVIEW_SHARE * (len(picked) + 1)
                else "verified"
            )
            best = min(
                by_org[org],
                key=lambda p: (
                    per_strat[(org, p.unit.doc_type, p.unit.field)],
                    per_field[p.unit.field],
                    p.state != want,
                    per_doc[p.unit.doc],
                    p.unit.field not in TIER1,
                ),
            )  # ties: the seeded shuffle above
            by_org[org].remove(best)
            picked.append(best)
            per_org[org] += 1
            per_field[best.unit.field] += 1
            per_strat[(org, best.unit.doc_type, best.unit.field)] += 1
            per_doc[best.unit.doc] += 1
            n_review += best.state == "needs_review"
            moved = True
        if not moved:
            break
    left = Counter(o for o in by_org for _ in by_org[o])
    return picked, {"pool_by_field": dict(Counter(p.unit.field for p in reps)), "clusters": clusters, "left_per_org": dict(left), "per_org": dict(per_org), "pool_orgs": len(orgs)}  # fmt: skip


def source_cell(sent: CacheSentences, cites: list[str]) -> str:
    lines: list[str] = []
    first = sent.get(cites[0])
    if first and first[0]:
        lines.append(f"Section: {first[0]}")
    lines += [
        f"[{c}] {t[1] if (t := sent.get(c)) else '(sentence not found)'}" for c in cites
    ]
    return "\n".join(lines)


# --- the questions ----------------------------------------------------------------------------
NEW_QUESTIONS = [
    v4.OQ("decisions.md Open questions (P-029 Q19)", "4b0b9d82", ["h_s36", "h_s37"],
          "A deadline for handing in a declaration of intent to take part (参加表明書). We label it an 'application' deadline; the other reading is 'other'.",
          "Is this the deadline to hand in an application, or only the deadline to say you intend to take part (a separate, earlier step)?"),
    v4.OQ("decisions.md Open questions (P-029 Q20)", "5d75d4a6", ["h_s46"],
          "We could not tell whether this lets a bidder hand the bid in in person.",
          "Does 平日又は電子調達システム mean the bid can be handed in in person on a weekday, through the electronic system, or both?"),
    v4.OQ("decisions.md Open questions (P-029 Q21)", "d230e51e", ["h_s61", "h_s62"],
          "A heading for the electronic bid deadline. The line under it says only that it is posted on the system from the notice date. No date is given.",
          "Is this a deadline at all, or only a note that the system takes bids from the notice date? Should we record a deadline here?"),
    v4.OQ("decisions.md Open questions (P-030 Q1)", "136dfba9", ["h_s70", "h_s71", "h_s72", "h_s73"],
          "Our reference answer has no phone number for the contact, but this block has one (03-3591-6753).",
          "Is that phone number the contact's for questions about the tender? Or is it not the contact's?"),
    v4.OQ("decisions.md Open questions (P-030 Q2)", "28ad40ea", ["p7_s7", "p7_s9", "p7_s11"],
          "One of our answers keeps the part （担当：…） after the office name; another drops personal names.",
          "Should the contact's department include （担当：地域振興・防災グループ） (a group), or only the office name?"),
    v4.OQ("decisions.md Open questions (P-030 Q3)", "7bddb428", ["h_s43", "h_s46", "h_s47", "h_s48", "h_s50", "h_s51"],
          "The contact section names two offices: one for submitting documents and contracts, one for the specification. We pick the first.",
          "Which office is the contact for a bidder's questions about the tender? Or both?"),
    v4.OQ("decisions.md Open questions (P-030 Q4)", "9cb7e0fb", ["h_s44", "h_s48", "h_s49"],
          "The office name has no 省, 庁, 府, 院, 県 or 市 in it, so our answer has no organization.",
          "Which organization is this office part of? Should the contact's organization come from the issuer of the notice?"),
    v4.OQ("decisions.md Open questions (P-032, D-140)", "6b7142ab", ["h_s35"],
          "Our reference answer for where the goods or work are delivered comes from this line, under 借入場所 (a place where something is rented).",
          "Does 借入場所 count as the delivery place?"),
    v4.OQ("decisions.md Open questions (P-036, D-142 Q1)", "2f2f5bd3", ["p1_s4"],
          "This notice has no 契約担当官 line. Page 1 is signed by the head of the prefecture. We give that signer as 'the official who signs the contract'.",
          "Is the governor (or mayor) who signs page 1 the person who signs the contract? Or does a different official sign it?"),
    v4.OQ("decisions.md Open questions (P-036, D-142 Q2)", "805667f3", ["h_s46", "h_s47", "h_s48"],
          "This notice has no 問い合わせ先 line. The office and its phone sit under 契約条項を示す場所 (where the contract terms are shown).",
          "Is this the office a bidder should ask about the tender? Or only where the contract terms and bid instructions are handed out?"),
]  # fmt: skip
FB226CBD_NOTE = (
    "The example document fb226cbd is in the test split. The reader's answer corrects the test label only. "
    "The clause counted here (落札者 ... 契約の締結を行わない) appears in no other non-test document, open, "
    "restricted or unknown, by a search of every sentence; a window search for 暴力団 next to a no-contract "
    "phrase and 落札 also found none. So no rule basis outside the test split has been found; a rule would need "
    "unknown-licence train documents with the same wording, and none was found."
)
LEFT_OUT = [
    "P-033 (D-143): no reader question was logged in Open questions (its two experiments are prompt-side); nothing to add. The nearest entry with a reader question is P-032 (D-140), included.",
    "Not reader questions: dev reports with old labels, storage and Keychain questions. P-036 Q1 was decided by Yasharth on 2026-12-15 (keep the rule) but no reader has checked it, so it stays.",
    "Same restrictions as v4 (restricted documents, date arithmetic, PDF numbering): see readers_audit_v4_build.md.",
]  # fmt: skip


class Doc:
    """One non-test document for the counts: its sentences and its stored fields."""

    def __init__(self, r: dict, sents: list[dict], fields: dict[str, dict]) -> None:
        self.prefix, self.org, self.sents, self.fields = r["doc_id"][:8], r["issuer_org"], sents, fields  # fmt: skip
        self.text = [s["text_orig"] for s in sents]
        self.by_id = {s["id"]: s for s in sents}

    def has(self, pat: str) -> bool:
        return any(re.search(pat, t) for t in self.text)

    def field(self, name: str) -> dict | None:
        return self.fields.get(name)


def corpus_docs() -> list[Doc]:
    out = []
    for r in ca.corpus():
        c = ca.cached("rules", r["doc_id"])
        s = ca.cached("sentences", r["doc_id"])
        if c and c["fields"] and s:
            out.append(
                Doc(r, s["sentences"], {f["field"]: f for f in c["fields"]["fields"]})
            )
    return out


def _cites(d: Doc, name: str) -> str:
    f = d.field(name)
    return "".join(
        d.by_id[i]["text_orig"] for i in (f["citations"] if f else []) if i in d.by_id
    )


def _two_offices(d: Doc) -> bool:
    f = d.field("contact")
    return bool(f and f["status"] == "present" and any(c["name"] == "two_offices" and not c["passed"] for c in f["checks"]))  # fmt: skip


APPLICATION = r"(提案書|申請書|表明書|応募書類).{0,12}(提出期限|受領期限|提出期間)"
# (ref contains, doc or None, how counted, predicate). First match wins. Counts are over every non-test
# document the rules cache read (open, restricted and unknown): numbers only, no text of a restricted document.
COUNTS: list[tuple[str, str | None, str, Callable[[Doc], bool]]] = [
    (
        "(D-128)",
        "fb226cbd",
        "a sentence says 落札者 and 契約の締結を行わない (the no-contract clause itself; no other non-test document has it, so the count is the question's own document)",
        lambda d: d.has("落札者.{0,60}契約の締結を行わない"),
    ),
    (
        "(D-128)",
        "2f2f5bd3",
        "submission_modes answered 'mail' alone",
        lambda d: bool(
            (f := d.field("submission_modes"))
            and f["status"] == "present"
            and (f["normalized"] or {}).get("modes") == ["mail"]
        ),
    ),  # fmt: skip
    (
        "(F-0262)",
        None,
        "a sentence says 入札公告による",
        lambda d: d.has("入札公告による"),
    ),
    (
        "(F-0264)",
        None,
        "a sentence says 「入札説明書」で指定する",
        lambda d: d.has("入札説明書」で指定する"),
    ),
    (
        "(F-0268)",
        None,
        "mentions 企画提案書 but never 企画競争 or プロポーザル",
        lambda d: d.has("企画提案書") and not d.has("企画競争|プロポーザル"),
    ),  # fmt: skip
    (
        "(F-0304)",
        None,
        "contact answered with the two_offices check failed",
        _two_offices,
    ),
    (
        "(dev relabel)",
        None,
        "a sentence names a proposal or application document with its submission limit",
        lambda d: d.has(APPLICATION),
    ),  # fmt: skip
    (
        "(model-proposed application rows)",
        None,
        "same as the dev relabel rows",
        lambda d: d.has(APPLICATION),
    ),  # fmt: skip
    (
        "roadmap Q18",
        None,
        "a sentence that is only 名称",
        lambda d: any(re.fullmatch(r"\s*名称\s*", t) for t in d.text),
    ),  # fmt: skip
    (
        "(heading survey 2)",
        None,
        "a sentence says 候補者の名称",
        lambda d: d.has("候補者の名称"),
    ),
    (
        "(heading survey 3)",
        None,
        "a sentence says 競争入札に参加する者に必要な資格",
        lambda d: d.has("競争入札に参加する者に必要な資格"),
    ),  # fmt: skip
    (
        "P-029 Q19",
        None,
        "a sentence says 参加表明書 or 応募表明書 with a limit",
        lambda d: d.has(r"(参加|応募)表明書.{0,12}(期限|まで)"),
    ),  # fmt: skip
    (
        "P-029 Q20",
        None,
        "a sentence says 又は電子調達システム",
        lambda d: d.has("又は電子調達システム"),
    ),
    (
        "P-029 Q21",
        None,
        "a sentence says it is posted on the system from the notice date",
        lambda d: d.has(r"公告の日から.{0,20}掲載"),
    ),  # fmt: skip
    (
        "P-030 Q1",
        None,
        "one reference label (136dfba9); no other document is affected",
        lambda d: d.prefix == "136dfba9",
    ),  # fmt: skip
    (
        "P-030 Q2",
        None,
        "contact cites a （担当：…） tail",
        lambda d: bool(re.search(r"[（(]担当[:：]", _cites(d, "contact"))),
    ),  # fmt: skip
    (
        "P-030 Q3",
        None,
        "contact answered with the two_offices check failed",
        _two_offices,
    ),
    (
        "P-030 Q4",
        None,
        "contact answered with no organization",
        lambda d: bool(
            (f := d.field("contact"))
            and f["status"] == "present"
            and not (f["normalized"] or {}).get("org")
        ),
    ),  # fmt: skip
    ("P-032", None, "a sentence says 借入場所", lambda d: d.has("借入場所")),
    (
        "D-142 Q1",
        None,
        "contracting_officer cites a head's title (…長, 知事) and no 担当官",
        lambda d: bool(
            (f := d.field("contracting_officer"))
            and f["status"] == "present"
            and "担当官" not in _cites(d, "contracting_officer")
            and re.search(
                r"(市|県|府|都|道|区|町|村)長|知事", _cites(d, "contracting_officer")
            )
        ),
    ),  # fmt: skip
    (
        "D-142 Q2",
        None,
        "a sentence says 契約条項を示す場所 and contact is Not found",
        lambda d: (
            d.has("契約条項を示す場所")
            and bool((f := d.field("contact")) and f["status"] == "absent")
        ),
    ),  # fmt: skip
]


def count_for(
    q: v4.OQ, docs: list[Doc], org_of: dict[str, str]
) -> tuple[int, int, str]:
    """Documents and organizations. The question's own document always counts (it may be a test
    document, which the non-test universe leaves out)."""
    ref, doc, basis, pred = next(
        c for c in COUNTS if c[0] in q.ref and c[1] in (None, q.doc)
    )
    hit = {d.prefix: d.org for d in docs if pred(d)}
    hit.setdefault(q.doc, org_of[q.doc])
    return len(hit), len(set(hit.values())), basis


def question_rows(lookup: RealSentences) -> tuple[list[list[str]], list[dict]]:
    docs = corpus_docs()
    org_of = {r.doc_id[:8]: r.issuer_org for r in lookup.manifest}
    items = []
    for i, q in enumerate(v4.OPEN_QUESTIONS + NEW_QUESTIONS):
        n_docs, n_orgs, basis = count_for(q, docs, org_of)
        items.append((i, q, n_docs, n_orgs, basis))
    items.sort(key=lambda t: (-t[2], -t[3], t[0]))
    titles = {r.doc_id[:8]: r.title_ja for r in lookup.manifest}
    rows, key = [], []
    for no, (i, q, n_docs, n_orgs, basis) in enumerate(items, 1):
        lines = []
        for sid in q.sids:
            t = lookup.get(q.doc, sid)
            if t is None:
                raise SystemExit(f"question {q.ref} {q.doc}: sentence {sid} not found")
            lines.append(f"[{sid}] {t[1]}")
        first = lookup.get(q.doc, q.sids[0])
        sect = f"Section: {first[0]}\n" if first and first[0] else ""
        rows.append([str(no), f"{titles[q.doc]} [{q.doc}]", sect + "\n".join(lines), ", ".join(q.sids), q.context, q.question, str(n_docs), str(n_orgs), "", ""])  # fmt: skip
        key.append({"no": no, "v4_order": i + 1, "ref": q.ref, "doc": q.doc, "sids": q.sids, "documents": n_docs, "organizations": n_orgs, "counted_as": basis, "new_since_v4": i >= len(v4.OPEN_QUESTIONS), **({"note": FB226CBD_NOTE} if q.doc == "fb226cbd" else {})})  # fmt: skip
    return rows, key


# --- build ------------------------------------------------------------------------------------
CHECK_GUIDE = [
    ("What this is", "A computer program read public Japanese procurement documents and wrote short answers, one field at a time. Each row shows the Japanese sentence(s) it used and the program's answer."),
    ("Part 1 matters most", "Part 1 is the program's own answers on public documents it was not tuned on. If you only have time for one part, do Part 1 and stop there. Parts 2 to 4 are more rows of the same kind, from other documents."),
    ("What to do", "For each row answer the three green Yes / No / Unsure columns. If the answer is wrong, type the correct English (and the Japanese, if you can)."),
    ("Is the value correct?", "Does the answer say what the Japanese says, for this field?"),
    ("Right sentence?", "Is this the sentence that answers this field (column C explains the field)? A correct value from the wrong place is No here."),
    ("Something missing?", "Does the sentence say more that belongs in this answer (for example a second date, a condition or an exception)? Yes means something is missing."),
    ("Answers in Japanese", "Where a value is a date, a code or a fixed set of words, the answer is in English. Where it is free text (a name, a condition, a document), the program has no English yet, so column E shows the Japanese it took from the source. Judge it against the source sentence."),
    ("Not found rows (yellow)", "Parts 2 to 4 only. The program found nothing for that field. Column D lists up to 4 sentences from the same document picked by keyword. 'Is the value correct?' = Yes if none of them answers the field. If one does, answer No and type its number in Comment. Right sentence: leave blank or Unsure. Missing: Yes if one of them answers it."),
    ("Similar rows", "Many documents repeat the same standard sentences. Each row stands for a group of near-identical sentences. Judge only the sentence shown in the row."),
    ("If you are not sure", "Choose Unsure. That is a fine answer."),
    ("Is this graded?", "No. You are not being tested. The program is."),
    ("The documents", "All the documents are public and have an open licence."),
]  # fmt: skip
QUESTIONS_GUIDE = [
    ("What this is", "Questions about Japanese wording that the author (a beginner in Japanese) could not settle. Each row has the sentence(s), where they come from, one line of context and the question."),
    ("What to do", "Type your answer in the green Answer column, and a note if you like. Unsure is a fine answer."),
    ("The order", "The questions are ordered by how many documents (and how many organizations) your answer would settle, most first. The two number columns show that. If you only have time for some, do the first ones."),
    ("The documents", "All the documents are public and have an open licence."),
]  # fmt: skip
COLOUR_KEY = [
    (SAND, "Light rows: the Japanese sentence and the program's answer. You only read these."),
    (YELLOW, "Yellow rows: the program found nothing. Check the listed sentences."),
    (ANSWER, "Green columns: your answers. Pick Yes, No or Unsure from the list, and type corrections if needed."),
    (BLUE, "Blue column heads: what to read. Green column heads: where you answer."),
]  # fmt: skip
Q_COLOUR_KEY = [
    (SAND, "Light rows: the question and the Japanese. You only read these."),
    (ANSWER, "Green columns: type your answer here. Unsure is a fine answer."),
    (BLUE, "Blue column heads: what to read. Green column heads: where you answer."),
]  # fmt: skip


def build() -> None:
    from openpyxl import Workbook

    lookup = RealSentences()
    # Part 1
    units, p1_docs, sents, p1_stats = part1_pool()
    p1, p1_info = pick_part1(units)
    p1.sort(
        key=lambda p: (
            p.org,
            p.unit.doc,
            FIELD_IDS.index(p.unit.field),
            p.unit.item or 0,
        )
    )
    # Parts 2 to 4: v4, same seed
    v_units, v_docs, v_excluded = v4.load_units(lookup)
    vp = v4.pick(v_units, lookup)
    v_rows = sorted(
        vp.rows, key=lambda u: (u.doc, FIELD_IDS.index(u.field), u.item or 0)
    )
    v_tabs = v4.split_tabs(v_rows)
    v4_key = json.loads(V4_KEY.read_text())
    same = [(k["doc"], k["field"], k["item_index"]) for k in v4_key if k.get("no")] == [(u.doc, u.field, u.item) for t in v_tabs for u in t]  # fmt: skip
    assert same, "Parts 2 to 4 differ from the v4 rows (readers_audit_v4_key.json)"

    wb = Workbook()
    start = wb.active
    assert start is not None
    start.title = "Start here"
    write_start(start, "Shiori: reader check",
                f"{len(p1)} rows in Part 1 (about {round(len(p1) * 0.9 / 5) * 5} minutes, matters most), then {len(v_rows)} rows in Parts 2 to 4 (about 2 to 2.5 hours; one part at a sitting is fine).",
                CHECK_GUIDE, COLOUR_KEY)  # fmt: skip
    key: list[dict] = []
    no = 0
    values = []
    for p in p1:
        no += 1
        u = p.unit
        values.append([str(no), f"{p1_docs[u.doc]['title_ja']} [{u.doc}]", f"{u.field}\n{v4.MEANING[u.field]}", source_cell(sents[u.doc], u.citations), u.en, "", "", "", "", "", ""])  # fmt: skip
        key.append({"no": no, "tab": "Part 1", "doc": u.doc, "doc_id": u.doc_id, "organization": p.org, "split": "train", "field": u.field, "item_index": u.item, "doc_type": u.doc_type, "state": p.state, "answer_from": p.source, "answer_in_english": p.in_english, "cluster_size": len(u.members), "cluster_members": [[m.doc, m.item] for m in u.members], "citations": u.citations})  # fmt: skip
    write_table(wb.create_sheet("Part 1"), HEADERS, values, WIDTHS, 5, {1, 3}, [False] * len(values), "C2", "F")  # fmt: skip
    for t, tab_rows in enumerate(v_tabs, 2):
        name, values = f"Part {t}", []
        for u in tab_rows:
            no += 1
            values.append([str(no), f"{v_docs[u.doc].title_ja} [{u.doc}]", f"{u.field}\n{v4.MEANING[u.field]}", v4.source_cell(u, lookup), u.en, "", "", "", "", "", ""])  # fmt: skip
            k = v4.key_row(no, name, u, vp)
            k["organization"] = v_docs[u.doc].issuer_org
            key.append(k)
        write_table(wb.create_sheet(name), HEADERS, values, WIDTHS, 5, {1, 3}, [u.status == "absent" for u in tab_rows], "C2", "F")  # fmt: skip
    wb.active = 1
    save_fixed(wb, CHECK_OUT)

    # questions
    q_values, q_key = question_rows(lookup)
    wb2 = Workbook()
    s2 = wb2.active
    assert s2 is not None
    s2.title = "Start here"
    write_start(s2, f"Shiori: {len(q_values)} short questions", "About 30 to 45 minutes. Thank you for helping.", QUESTIONS_GUIDE, Q_COLOUR_KEY)  # fmt: skip
    write_table(wb2.create_sheet("Questions"), Q_HEADERS, q_values, Q_WIDTHS, 8, {1, 2}, [False] * len(q_values), "B2", None, center_cols=(6, 7))  # fmt: skip
    wb2.active = 1
    save_fixed(wb2, QUESTIONS_OUT)

    KEY_OUT.write_text(json.dumps({"seeds": {"part1": SEED1, "parts_2_4": v4.SEED}, "check": key, "questions": q_key}, ensure_ascii=False, indent=1))  # fmt: skip
    all_docs = sorted({k["doc"] for k in key} | {q["doc"] for q in q_key})
    web = subprocess.run(["uv", "run", "python", "-m", "eval.silver", "webcheck", "--docs", ",".join(all_docs)], capture_output=True, text=True)  # fmt: skip
    write_report(
        p1, p1_info, p1_stats, v_rows, v_tabs, vp, q_key, all_docs, web, same, v_docs
    )
    print(REPORT_OUT.read_text())
    if web.returncode:
        raise SystemExit("webcheck failed: " + web.stdout + web.stderr)


def write_report(p1: list[P1], info: dict, stats: dict, v_rows: list[v4.Unit], v_tabs: list, vp: v4.Picked, q_key: list[dict], all_docs: list[str], web: subprocess.CompletedProcess, same: bool, v_docs: dict) -> None:  # fmt: skip
    f_ids = [f for f in FIELD_IDS]
    L = [
        "# Reader package v5: build report (P-040)", "",
        f"Part 1: {len(p1)} rows, seed {SEED1}, cap {MAX_PER_ORG} per organization, target {TARGET1}; reached {len(p1)}. "
        f"Pool: {stats['documents']} open train documents, {stats['units']} Verified or Needs review units, {info['clusters']} distinct patterns after dedupe, {info['pool_orgs']} organizations.",
        f"Part 1 states: {dict(Counter(p.state for p in p1))}; doc types {dict(Counter(p.unit.doc_type for p in p1))}; answers from {dict(Counter(p.source for p in p1))}; answer in English {sum(p.in_english for p in p1)} of {len(p1)}.",
        f"Part 1 patterns available per field (after dedupe; a field with 0 has no Verified or Needs review answer in the pool): { {f: info['pool_by_field'].get(f, 0) for f in FIELD_IDS} }.",
        f"Part 1 shortfall against about 60: {max(0, TARGET1 - len(p1))}. Cause: {info['pool_orgs']} organizations x cap {MAX_PER_ORG} = {info['pool_orgs'] * MAX_PER_ORG}. Patterns left per organization after the cap (what a higher cap could add): {info['left_per_org']}.", "",
        f"Parts 2 to 4: {len(v_rows)} rows ({', '.join(str(len(t)) for t in v_tabs)}), seed {v4.SEED}; identical doc, field and item sequence to readers_audit_v4_key.json: {same}.",
        f"Parts 2 to 4 splits: {dict(Counter(u.split for u in v_rows))}; statuses {dict(Counter(u.status for u in v_rows))}.", "",
        "## Part 1: rows per organization and field", "",
        "| organization | rows | " + " | ".join(f_ids) + " |", "|---|---|" + "---|" * len(f_ids),
    ]  # fmt: skip
    orgs = sorted({p.org for p in p1})
    for o in orgs:
        mine = [p for p in p1 if p.org == o]
        c = Counter(p.unit.field for p in mine)
        L.append(
            f"| {o} | {len(mine)} | "
            + " | ".join(str(c[f]) if c[f] else "" for f in f_ids)
            + " |"
        )
    c = Counter(p.unit.field for p in p1)
    L.append(
        f"| total | {len(p1)} | "
        + " | ".join(str(c[f]) if c[f] else "" for f in f_ids)
        + " |"
    )
    L += ["", "## Parts 2 to 4: rows per organization and field", "",
          "| organization | rows | " + " | ".join(f_ids) + " |", "|---|---|" + "---|" * len(f_ids)]  # fmt: skip
    for o in sorted({v_docs[u.doc].issuer_org for u in v_rows}):
        mine = [u for u in v_rows if v_docs[u.doc].issuer_org == o]
        c = Counter(u.field for u in mine)
        L.append(
            f"| {o} | {len(mine)} | "
            + " | ".join(str(c[f]) if c[f] else "" for f in f_ids)
            + " |"
        )
    c = Counter(u.field for u in v_rows)
    L.append(
        f"| total | {len(v_rows)} | "
        + " | ".join(str(c[f]) if c[f] else "" for f in f_ids)
        + " |"
    )
    L += ["", "## Questions", "", f"{len(q_key)} questions ({sum(not q['new_since_v4'] for q in q_key)} from v4, {sum(q['new_since_v4'] for q in q_key)} new), ordered by documents then organizations affected (counts over every non-test document the rules cache read, plus the question's own document; numbers only).", "",
          "| no | doc | ref | documents | organizations | counted as |", "|---|---|---|---|---|---|"]  # fmt: skip
    L += [f"| {q['no']} | {q['doc']} | {q['ref']} | {q['documents']} | {q['organizations']} | {q['counted_as']}{' (new)' if q['new_since_v4'] else ''} |" for q in q_key]  # fmt: skip
    splits = json.loads(Path("data/eval/splits.json").read_text())
    rows = {r["doc_id"][:8]: r for r in (json.loads(x) for x in Path("data/manifests/documents.jsonl").read_text().splitlines())}  # fmt: skip
    q_test = sorted(
        {q["doc"] for q in q_key if splits[rows[q["doc"]]["issuer_org"]] == "test"}
    )
    L += ["", f"Question documents in the test split (open licence; all from v4, unchanged): {q_test or 'none'}.", "Left out:", *[f"- {x}" for x in LEFT_OUT]]  # fmt: skip
    L += ["", "## Checks", "", f"- Documents in both files: {len(all_docs)}.", f"- Part 1 documents all train split and open: {all(splits[rows[p.unit.doc]['issuer_org']] == 'train' and rows[p.unit.doc]['license_class'] == 'open' for p in p1)}.", f"- webcheck exit code {web.returncode}; output: {web.stdout.strip() or web.stderr.strip()[:300]}"]  # fmt: skip
    REPORT_OUT.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    build()
