# ruff: noqa: E501
"""P-041: read the documents that needed OCR in P-034 with the engine installed from the OCR pack.

    SHIORI_NDLOCR_DIR=<folder the app unpacked the pack into> uv run python -m eval.ocr_pack_run [--docs 12e3ac14 ...]
    uv run python -m eval.ocr_pack_run --scan-copy <pdf> <out.pdf> [--dpi 150]    # an image-only copy of a PDF, to try the app on

Rules only (no model, no network, no cloud call), the same path as P-034's `coverage_all rules`: for each document the
pages read by OCR, seconds per OCR page, and Verified / Needs review / Not found over the document's applicable fields,
next to the P-034 numbers from `data/cache/coverage_all/rules/` (a difference means the pack's engine reads a page
differently from the checkout's). Counts and 8-character id prefixes only: no document text is written. Writes
eval/reports/ocr_pack_p041.md. Non-test documents only: it refuses a document in the test split.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pymupdf
from shiori_core.extract import rules
from shiori_core.ingest import read_pages
from shiori_core.ocr import OcrLine, default_engine
from shiori_core.ocr.ndlocr import ENV_VAR, engine_installed, ndlocr_dir
from shiori_core.segment import segment

from eval.coverage_all import cached, corpus, ocr_pages
from eval.coverage_report import applicable
from sidecar.server import build_fields

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "eval/reports/ocr_pack_p041.md"
STATES = ("verified", "needs_review", "not_found", "other_document")


class TimedEngine:
    """The shared engine, with the seconds of every page it reads."""

    name = "ndlocr-lite"

    def __init__(self) -> None:
        t0 = time.monotonic()
        self.inner = default_engine()
        self.load_seconds = time.monotonic() - t0
        self.pages: list[float] = []

    def recognize(self, image: np.ndarray) -> list[OcrLine]:
        t0 = time.monotonic()
        out = self.inner.recognize(image)
        self.pages.append(time.monotonic() - t0)
        return out


def app_states(fields: list[dict], sentences: dict) -> dict[str, str]:
    """field -> state, by the app's own stateOf (node), as coverage_all does."""
    js = (
        "import {stateOf} from './app/src/status.ts'; let s=''; process.stdin.on('data',d=>s+=d).on('end',()=>{"
        "const fx=JSON.parse(s); console.log(JSON.stringify(Object.fromEntries(fx.fields.map(f=>[f.field, stateOf(f, fx.sentences)]))))})"
    )
    out = subprocess.run(
        ["node", "--no-warnings", "--experimental-strip-types", "--input-type=module", "-e", js],
        input=json.dumps({"fields": fields, "sentences": sentences}),
        capture_output=True, text=True, encoding="utf-8", cwd=ROOT, check=True,
    ).stdout  # fmt: skip
    return json.loads(out)


def run(prefixes: list[str]) -> None:
    root = ndlocr_dir()
    if not os.environ.get(ENV_VAR) or not engine_installed(root):  # no fallback to the repo checkout: this run is about the pack
        sys.exit(f"set {ENV_VAR} to the folder the OCR pack was unpacked into")
    rows = {r["doc_id"][:8]: r for r in corpus()}  # the test split is not in it
    wanted = prefixes or sorted(p for p, r in rows.items() if (c := cached("rules", r["doc_id"])) and ocr_pages(c))  # fmt: skip
    missing = [p for p in wanted if p not in rows]
    if missing:
        sys.exit(f"not in the non-test corpus (or in the test split): {missing}")
    engine = TimedEngine()
    print(f"engine loaded in {engine.load_seconds:.1f} s", flush=True)
    lines = []
    totals: Counter[str] = Counter()
    for p in wanted:
        r = rows[p]
        before = cached("rules", r["doc_id"]) or {}
        engine.pages.clear()
        t0 = time.monotonic()
        doc = read_pages(ROOT / r["path"], engine)
        sents = segment(doc.pages)
        found = rules.extract(r["doc_type"], sents)
        fields = build_fields(r["doc_id"], doc.filename, r["doc_type"], sents, found).model_dump(mode="json")  # fmt: skip
        total = time.monotonic() - t0
        st = app_states(fields["fields"], fields["sentences"])
        app = applicable(r["doc_type"])
        got = Counter(st[f] for f in app)
        ocr_fields = sum(
            1 for f in fields["fields"] if f["field"] in app and any(fields["sentences"].get(i, {}).get("ocr") for i in f["citations"])  # fmt: skip
        )
        then = None
        if before.get("fields"):
            then = Counter(app_states(before["fields"]["fields"], before["fields"]["sentences"])[f] for f in app)  # fmt: skip
        n_ocr = len(engine.pages)
        totals.update({"docs": 1, "ocr_pages": n_ocr, "pages": len(doc.pages)})
        totals["ocr_seconds"] += round(sum(engine.pages), 1)  # type: ignore[assignment]
        lines.append(
            f"| {p} | {r['license_class']} | {r['doc_type']} | {len(doc.pages)} | {n_ocr} | "
            f"{(sum(engine.pages) / n_ocr if n_ocr else 0):.1f} | {total:.0f} | "
            + " / ".join(str(got[s]) for s in STATES[:3])
            + f" | {ocr_fields} | "
            + (" / ".join(str(then[s]) for s in STATES[:3]) if then else "no fields then")
            + (" | same |" if (then and then == got) or (not app and not then) else " | **differs** |")
        )
        print(lines[-1], flush=True)
    OUT.write_text(
        "# OCR pack run on the P-034 documents (P-041)\n\n"
        f"Date: {time.strftime('%Y-%m-%d')}. Engine installed from the OCR pack (`{ENV_VAR}`), model-free rules path, engine load {engine.load_seconds:.1f} s. "
        "States are Verified / Needs review / Not found over the document's applicable fields. "
        "Counts only; no document text. P-034 column: the cached rules run from the repo checkout of the engine.\n\n"
        f"{totals['docs']} documents, {totals['ocr_pages']} OCR pages of {totals['pages']}, {totals['ocr_seconds']:.0f} s of OCR "
        f"({totals['ocr_seconds'] / max(totals['ocr_pages'], 1):.1f} s per page).\n\n"
        "| document | license | type | pages | OCR pages | s per OCR page | s total | now V / NR / NF | fields citing OCR | P-034 V / NR / NF | vs P-034 |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(lines) + "\n"
    )
    print(f"wrote {OUT.relative_to(ROOT)}")


def scan_copy(src: Path, dst: Path, dpi: int) -> None:
    """An image-only copy of `src`: each page rendered and put back as a picture, so it has no text layer."""
    out = pymupdf.open()
    with pymupdf.open(src) as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi)
            new = out.new_page(width=page.rect.width, height=page.rect.height)
            new.insert_image(new.rect, pixmap=pix)
    out.save(dst)
    print(f"wrote {dst} ({out.page_count} pages, {dpi} dpi, image only)")


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--docs", nargs="*", default=[], help="8-character id prefixes; default: every non-test PDF with OCR pages in the P-034 cache")  # fmt: skip
    ap.add_argument("--scan-copy", nargs=2, metavar=("SRC", "DST"))
    ap.add_argument("--dpi", type=int, default=150)
    a = ap.parse_args()
    if a.scan_copy:
        scan_copy(Path(a.scan_copy[0]), Path(a.scan_copy[1]), a.dpi)
    else:
        run(a.docs)


if __name__ == "__main__":
    main()
