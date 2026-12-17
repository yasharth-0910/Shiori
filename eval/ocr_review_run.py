# ruff: noqa: E501
"""P-042, D-146: an answer that cites a sentence read by OCR is Needs review, never Verified.

    SHIORI_NDLOCR_DIR=<OCR pack folder> uv run python -m eval.ocr_review_run [--docs 12e3ac14 ...] [--pdf <file.pdf> --type notice]

Rules only (no model, no network, no cloud call), the same path as eval.ocr_pack_run: read the document with the engine
from the OCR pack, build the fields, and ask the app's own stateOf (node, app/src/status.ts) for each applicable field twice:
as the app shows it now, and with every sentence's ocr flag cleared (what v0.3.0 showed). The check: every field that moved
from Verified to Needs review cites an OCR sentence, and no other field changed state. Counts and 8-character id prefixes only,
no document text. Writes eval/reports/ocr_review_p042.md. `--docs` takes non-test corpus documents (default: every one with OCR
pages in the P-034 cache); `--pdf` is one file of the user's choosing (for example a scan copy made with eval.ocr_pack_run).
"""

import argparse
import hashlib
import os
import sys
import time
from collections import Counter
from pathlib import Path

from shiori_core.extract import rules
from shiori_core.ingest import read_pages
from shiori_core.ocr.ndlocr import ENV_VAR, engine_installed, ndlocr_dir
from shiori_core.segment import segment

from eval.coverage_all import cached, corpus, ocr_pages
from eval.coverage_report import applicable
from eval.ocr_pack_run import ROOT, STATES, TimedEngine, app_states
from sidecar.server import build_fields

OUT = ROOT / "eval/reports/ocr_review_p042.md"


def one(
    engine: TimedEngine, label: str, lic: str, pdf: Path, doc_type: str, doc_id: str
) -> tuple[str, bool]:
    engine.pages.clear()
    doc = read_pages(pdf, engine)
    sents = segment(doc.pages)
    found = rules.extract(doc_type, sents)
    fx = build_fields(doc_id, doc.filename, doc_type, sents, found).model_dump(
        mode="json"
    )
    app = applicable(doc_type)
    now = app_states(fx["fields"], fx["sentences"])
    plain = {i: {**s, "ocr": False} for i, s in fx["sentences"].items()}
    before = app_states(fx["fields"], plain)
    cites = {
        f["field"]: any(
            fx["sentences"].get(i, {}).get("ocr")
            for i in [
                *f["citations"],
                *(c for it in f["items"] for c in it["citations"]),
            ]
        )  # fmt: skip
        for f in fx["fields"]
    }
    moved = [f for f in app if before[f] == "verified" and now[f] == "needs_review"]
    other = [f for f in app if now[f] != before[f] and f not in moved]
    ok = (
        all(cites[f] for f in moved)
        and not other
        and all(now[f] == before[f] for f in app if not cites[f])
    )
    n = Counter(now[f] for f in app)
    b = Counter(before[f] for f in app)
    row = (
        f"| {label} | {lic} | {doc_type} | {len(doc.pages)} | {len(engine.pages)} | {sum(cites[f] for f in app)} | "
        + " / ".join(str(n[s]) for s in STATES[:3]) + " | " + " / ".join(str(b[s]) for s in STATES[:3])
        + f" | {len(moved)} | {len(other)} | {'yes' if ok else '**NO**'} |"
    )  # fmt: skip
    return row, ok


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument(
        "--docs",
        nargs="*",
        default=None,
        help="8-character id prefixes of non-test corpus documents",
    )
    ap.add_argument("--pdf", type=Path)
    ap.add_argument("--type", default="notice", help="document type for --pdf")
    a = ap.parse_args()
    root = ndlocr_dir()
    if not os.environ.get(ENV_VAR) or not engine_installed(root):
        sys.exit(f"set {ENV_VAR} to the folder the OCR pack was unpacked into")
    rows = {r["doc_id"][:8]: r for r in corpus()}  # the test split is not in it
    if a.docs is None and not a.pdf:
        a.docs = sorted(
            p
            for p, r in rows.items()
            if (c := cached("rules", r["doc_id"])) and ocr_pages(c)
        )
    missing = [p for p in a.docs or [] if p not in rows]
    if missing:
        sys.exit(f"not in the non-test corpus (or in the test split): {missing}")
    engine = TimedEngine()
    lines: list[str] = []
    all_ok = True
    for p in a.docs or []:
        r = rows[p]
        row, ok = one(
            engine, p, r["license_class"], ROOT / r["path"], r["doc_type"], r["doc_id"]
        )
        lines.append(row)
        all_ok &= ok
        print(row, flush=True)
    if a.pdf:
        h = hashlib.sha256(a.pdf.read_bytes()).hexdigest()
        row, ok = one(
            engine,
            f"{h[:8]} (file given)",
            "open (image-only copy made from an open notice)",
            a.pdf,
            a.type,
            h,
        )
        lines.append(row)
        all_ok &= ok
        print(row, flush=True)
    OUT.write_text(
        "# OCR-read answers are Needs review (P-042, D-146)\n\n"
        f"Date: {time.strftime('%Y-%m-%d')}. Rules only, engine from the OCR pack. For each document the states are Verified / Needs review / Not found over its applicable fields, "
        "by the app's own `stateOf`: as shown now, and with the OCR flag cleared (what v0.3.0 showed). Counts only; no document text.\n\n"
        "Check per document: every field that went from Verified to Needs review cites an OCR sentence, and nothing else changed state.\n\n"
        "| document | license | type | pages | OCR pages | fields citing OCR | now V / NR / NF | before V / NR / NF | Verified to Needs review | other changes | check holds |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(lines) + "\n"
    )
    print(f"wrote {OUT.relative_to(ROOT)}; check {'holds' if all_ok else 'FAILED'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
