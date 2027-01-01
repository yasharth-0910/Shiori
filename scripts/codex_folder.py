# ruff: noqa: E501
"""Build and check ~/Coding/Etc/shiori-teacher/, the folder Codex labels the open train documents from (P-048A, D-151).

    PYTHONPATH=. uv run python scripts/codex_folder.py build [--dir DIR]
    PYTHONPATH=. uv run python scripts/codex_folder.py check [--dir DIR]

build: docs/<doc id>.txt for each open document of group `main` of data/eval/train/key_plan.json and
docs_reserve/<doc id>.txt for each open document of group `buffer` (the output of
`scripts/show_doc.py`, i.e. `eval.silver show` for any manifest document: `show` itself only finds dev and test), the labeling guide, the field schema, the Japanese rules, one open
dev label file as the format example, and README.md. Nothing else. Refuses a document that is not open in both
key_plan.json and the manifest. Dev-time only; no model, no network.

build-restricted (2026-12-29, D-151 addendum): docs_restricted/<doc id>.txt for each restricted or unknown document of group `main`
(never open, check or buffer), plus the "Restricted documents" section in README.md. Only with the owner's say-so: these documents
go to Codex only with ChatGPT model training turned off. `check` then also verifies docs_restricted/.

check: every document id in the folder is licence class open (manifest) and in group main (docs/) or buffer
(docs_reserve/) of the plan, never check; the file set is exactly the one above (existing labels, a dev or test
document, anything else is a failure); prints the counts. Exit 1 on any failure.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from collector.manifest import read_rows
from eval.silver.prompt import line
from eval.silver.run import ja_sentences

PLAN = Path("data/eval/train/key_plan.json")
DEFAULT = Path.home() / "Coding/Etc/shiori-teacher"
GUIDES = ("labeling_guide.md", "field_schema.md", "japanese_rules.md")
EXAMPLE_SRC = Path("data/eval/dev/labels/136dfba9ee5931a6913c268344daa03160bfd2623b75fc76eb6da34181f4303c.jsonl")  # fmt: skip
EXAMPLE = "example_label_136dfba9.jsonl"
DOC_ID = re.compile(r"[0-9a-f]{64}")

README = """# Labeling job: Japanese tender documents

You are writing the labels for Shiori, a local app that reads Japanese public tender documents (入札公告, 仕様書,
入札説明書) and pulls out key fields, each with the exact sentences it came from. These labels become the answer key
that other models are trained on, so accuracy matters more than speed. A field that is not in the document is
`absent`. Never guess.

## What is in this folder

- `docs/<doc id>.txt`: the main documents (one file each).
- `docs_reserve/<doc id>.txt`: the reserve documents. Do `docs/` first, then `docs_reserve/`.
- `labeling_guide.md`, `field_schema.md`, `japanese_rules.md`: the rules. Read all three before the first document.
  `field_schema.md` lists the 23 fields, which document types each applies to, and the shape of each `normalized`
  value. `labeling_guide.md` settles how a field is written when the facts are clear but the shape is not. Where it
  says "the whole answer is one object" and talks about labelers, ignore that part: your output format is the
  example below, not that JSON.
- `example_label_136dfba9.jsonl`: one finished label file, for a different document. It shows the format.

## Each document file

The first line is `doc <full doc id> | doc_type <type> | license open`. Every other line is one sentence:
`<sentence id> | <section path> | <text>`. The sentence ids (like `h_s9`) are what you cite. Read the WHOLE document
before you label it, every sentence.

## What to write

For every document, write one file `labels/<doc id>.jsonl` (for a document from `docs_reserve/`, write
`labels_reserve/<doc id>.jsonl`). Create the `labels/` and `labels_reserve/` folders yourself. The file name is the
full doc id from the first line, plus `.jsonl`. Nothing else: no notes files, no summaries, no scripts, no changes to
any other file.

The file has exactly 23 lines, one per field, in the order of the example. Each line is one JSON object on one line,
in the same keys and format as the example:

    {"doc_id": "<full doc id>", "extractor_version": "0.3.0", "schema_version": "1.1.0", "field": "<field id>",
     "status": "present" | "absent" | "see_other_document", "value_ja": ..., "normalized": ..., "value_en": ...,
     "citations": ["<sentence id>", ...], "provenance": {...}}

Rules that are easy to get wrong:

- `value_ja` is copied EXACTLY from the cited sentences, character for character. Never shorten it, never add an
  ellipsis, never fix a typo, never paraphrase. If a value needs two separate parts, cite both sentences and join the
  parts with a line break.
- `citations` are sentence ids that exist in this document's file. Cite every sentence the answer rests on, no
  others. Cite only Japanese sentences.
- `normalized` holds the structured value in the shape `field_schema.md` and `labeling_guide.md` give (dates as
  YYYY-MM-DD, deadlines as ISO datetimes with +09:00, and so on). Text fields (title, issuer_org, scope_summary,
  delivery_location) have `normalized` null. Every normalized value must be readable in the sentences you cite.
- `value_en` is a short, faithful English rendering of the value.
- `absent`: the document does not say it, or the field does not apply to this document's type (see `applies_to`).
  Then `value_ja`, `normalized`, `value_en` are null and `citations` is `[]`.
- `see_other_document`: the document only points elsewhere (仕様書による and similar). `normalized` is
  `{"ref": {"kind": ..., "text_ja": ...}}`; `citations` holds the sentence that points.
- If you cannot decide a field, still give your best answer and write `UNSURE: <one short English reason>` in
  `review_note`. Otherwise `review_note` is null.
- Do not use anything outside the document, the three rule files and the example. No web search, no other files.

`provenance` is the same on every line, with your own details (use the exact id of the model you are running as, and
today's date):

    "provenance": {"pre_labelers": [{"provider": "openai", "model": "<the exact model id you run as>", "date": "<YYYY-MM-DD>"}],
                   "agreement": null, "auto_checks": [], "reviewed_by": null, "review_note": null,
                   "final_state": "silver_unreviewed", "prompt_version": null, "labeler_overlap": false,
                   "reviewed_choice": null}

## Before you move to the next document

Check your own file: 23 lines, one per field, all valid JSON; every citation id appears in the document file;
every `value_ja` is a character-for-character copy of the cited text; absent lines have no value and no citations;
every status is one of the three.

Work one document at a time and write its file before starting the next. If `labels/<doc id>.jsonl` already exists,
skip that document, so the job can stop and resume. Do not delete or edit a finished file.
"""


README_RESTRICTED = """
## Restricted documents (second job, only after `docs/` and `docs_reserve/` are done)

- `docs_restricted/<doc id>.txt`: main documents whose licence class is restricted or unknown. The first line says which:
  `doc <full doc id> | doc_type <type> | license restricted` (or `unknown`). Everything else about the file is the same as in `docs/`.
- Write the labels to `labels_restricted/<doc id>.jsonl` (create the folder yourself). Same rules as above, in full: the whole
  document, 23 lines, `value_ja` copied exactly, citations, `UNSURE:` in `review_note`, the same provenance block, one file at a time,
  skip a document whose file exists, nothing else written.
- These documents are not open. Do not copy their text anywhere outside this folder: not into notes, not into the log workbook,
  not into a message. Ids and counts only.
"""


def plan_docs() -> tuple[list[str], list[str]]:
    plan = json.loads(PLAN.read_text())
    rows = {r.doc_id: r for r in read_rows()}
    out = []
    for group in ("main", "buffer"):
        ids = sorted(p["doc_id"] for p in plan if p["group"] == group and p["license_class"] == "open")  # fmt: skip
        if bad := [i[:8] for i in ids if rows[i].license_class != "open"]:
            raise SystemExit(f"refusing: not open in the manifest: {bad}")
        out.append(ids)
    return out[0], out[1]


def build(d: Path) -> int:
    main_ids, reserve_ids = plan_docs()
    rows = {r.doc_id: r for r in read_rows()}
    for sub, ids in (("docs", main_ids), ("docs_reserve", reserve_ids)):
        (d / sub).mkdir(parents=True, exist_ok=True)
        for doc_id in ids:
            row = rows[doc_id]
            head = f"doc {row.doc_id} | doc_type {row.doc_type} | license {row.license_class}"
            text = "\n".join([head, *(line(x) for x in ja_sentences(row))]) + "\n"
            (d / sub / f"{doc_id}.txt").write_text(text)
    for g in GUIDES:
        shutil.copy(Path("docs") / g, d / g)
    shutil.copy(EXAMPLE_SRC, d / EXAMPLE)
    (d / "README.md").write_text(
        README + (README_RESTRICTED if (d / "docs_restricted").is_dir() else "")
    )
    print(f"built {d}")
    return check(d)


def restricted_ids() -> list[str]:
    plan = json.loads(PLAN.read_text())
    rows = {r.doc_id: r for r in read_rows()}
    ids = sorted(p["doc_id"] for p in plan if p["group"] == "main" and p["license_class"] != "open")  # fmt: skip
    if bad := [i[:8] for i in ids if rows[i].license_class == "open"]:
        raise SystemExit(f"refusing: open in the manifest but not in the plan: {bad}")
    return ids


def build_restricted(d: Path) -> int:
    rows = {r.doc_id: r for r in read_rows()}
    (d / "docs_restricted").mkdir(parents=True, exist_ok=True)
    for doc_id in restricted_ids():
        row = rows[doc_id]
        head = (
            f"doc {row.doc_id} | doc_type {row.doc_type} | license {row.license_class}"
        )
        text = "\n".join([head, *(line(x) for x in ja_sentences(row))]) + "\n"
        (d / "docs_restricted" / f"{doc_id}.txt").write_text(text)
    (d / "README.md").write_text(README + README_RESTRICTED)
    print(f"built docs_restricted in {d}")
    return check(d)


def check(d: Path) -> int:
    plan = {p["doc_id"]: p for p in json.loads(PLAN.read_text())}
    rows = {r.doc_id: r for r in read_rows()}
    fails: list[str] = []
    counts = {}
    for sub, group in (("docs", "main"), ("docs_reserve", "buffer")):
        files = sorted((d / sub).glob("*")) if (d / sub).is_dir() else []
        counts[sub] = len(files)
        for f in files:
            i = f.stem
            if f.suffix != ".txt" or not DOC_ID.fullmatch(i):
                fails.append(f"{sub}/{f.name}: not <doc id>.txt")
            elif i not in plan or i not in rows:
                fails.append(f"{sub}/{i[:8]}: not in the plan or the manifest")
            elif rows[i].license_class != "open" or plan[i]["license_class"] != "open":
                fails.append(
                    f"{sub}/{i[:8]}: licence class {rows[i].license_class}, not open"
                )
            elif plan[i]["group"] != group:
                fails.append(
                    f"{sub}/{i[:8]}: group {plan[i]['group']}, folder wants {group}"
                )
            elif not f.read_text().startswith(
                f"doc {i} | doc_type {rows[i].doc_type} | license open"
            ):
                fails.append(f"{sub}/{i[:8]}: header line does not match the manifest")
    restricted = (d / "docs_restricted").is_dir()
    rcount = 0
    if restricted:
        for f in sorted((d / "docs_restricted").glob("*")):
            i, rcount = f.stem, rcount + 1
            if f.suffix != ".txt" or not DOC_ID.fullmatch(i):
                fails.append(f"docs_restricted/{f.name}: not <doc id>.txt")
            elif i not in plan or i not in rows:
                fails.append(
                    f"docs_restricted/{i[:8]}: not in the plan or the manifest"
                )
            elif plan[i]["group"] != "main":
                fails.append(
                    f"docs_restricted/{i[:8]}: group {plan[i]['group']}, only main"
                )
            elif rows[i].license_class == "open" or plan[i]["license_class"] == "open":
                fails.append(
                    f"docs_restricted/{i[:8]}: open document, belongs in docs/"
                )
            elif rows[i].license_class != plan[i]["license_class"]:
                fails.append(
                    f"docs_restricted/{i[:8]}: licence class differs between plan and manifest"
                )
            elif not f.read_text().startswith(f"doc {i} | doc_type {rows[i].doc_type} | license {rows[i].license_class}"):  # fmt: skip
                fails.append(
                    f"docs_restricted/{i[:8]}: header line does not match the manifest"
                )
        if (
            sorted(f.stem for f in (d / "docs_restricted").glob("*.txt"))
            != restricted_ids()
        ):
            fails.append(
                "docs_restricted/: not exactly the restricted and unknown main documents"
            )
        if "Restricted documents" not in (d / "README.md").read_text():
            fails.append("README.md has no Restricted documents section")
    want = {"README.md", EXAMPLE, *GUIDES, "docs", "docs_reserve"} | ({"docs_restricted"} if restricted else set())  # fmt: skip
    have = {p.name for p in d.iterdir()} - {"FIX.md"}  # the owner's fix list for failing label files
    labels = {
        "labels",
        "labels_reserve",
        "labels_restricted",
    } & have  # made by Codex; contents are checked by eval.validate_labels
    fails += [f"unexpected entry: {n}" for n in sorted(have - want - labels)]
    fails += [f"missing: {n}" for n in sorted(want - have)]
    print(f"docs/ (open, main): {counts['docs']}")
    print(f"docs_reserve/ (open, buffer): {counts['docs_reserve']}")
    if restricted:
        print(f"docs_restricted/ (restricted or unknown, main): {rcount}")
    print(f"other files: {sorted(have & ({'README.md', EXAMPLE, *GUIDES}))}")
    if labels:
        print(
            f"label folders present (Codex output, not checked here): {sorted(labels)}"
        )
    for f in fails:
        print("FAIL", f)
    print("check:", "FAILED" if fails else "ok")
    return 1 if fails else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "check", "build-restricted"))
    ap.add_argument("--dir", default=str(DEFAULT))
    a = ap.parse_args()
    run = {"build": build, "check": check, "build-restricted": build_restricted}[a.cmd]
    sys.exit(run(Path(a.dir)))
