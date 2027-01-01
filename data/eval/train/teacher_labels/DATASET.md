# teacher_labels: Codex-written labels for open train documents

Written 2026-12-29 (P-048A2, D-151, D-153). Plain label files, one per document, in the label file format (schema 1.1.0, extractor 0.3.0). This card says what they are and how to rebuild training records from them.

## What this is

- 56 label files for open-licence train documents: `main/` has 44 (group `main` of `data/eval/train/key_plan.json`), `reserve/` has 12 (group `buffer`).
- Every file has 23 lines, one per field, with sentence ids as citations. Provenance on every line: `pre_labelers [{provider openai, model gpt-6, date 2026-12-29}]`, `reviewed_by` null, `final_state` silver_unreviewed. The writer is an OpenAI model run through Codex on Yasharth's ChatGPT account (the model id is what the model wrote about itself in the files).
- `MANIFEST.json` lists, per file: doc id, organization, document type, group, licence class and note, SHA-256, model, date, and the fields marked UNSURE. It also lists the 6 files that failed validation and are not stored.
- The labels are not reviewed by a person. They have not been read by a native speaker. They are silver labels (D-41).

## What is not here

- 62 files were written (48 main, 14 reserve). 6 fail `eval.validate_labels` and were left out, nothing fixed by hand: main 6444d13c (2 times not read in its cited sentences), 6e073c8a, 7cd8b37f, 9577b796 (one date each), reserve 28e4e612 (one time) and 6f9dfa93 (six dates). The errors are in MANIFEST.json under `not_stored`. The source copies stay in `~/Coding/Etc/shiori-teacher/`.
- Restricted `main` documents (38 of 86: all 21 of 八王子市 and all 17 of 郡山市) were never sent to Codex, so there is no Codex label for any municipal document. The stored main files are national agencies only (デジタル庁 29, 財務省 7, 人事院 2, 消費者庁 2, こども家庭庁 1, サイバー通信情報監理委員会 1, 公正取引委員会 1, 復興庁 1).

## Source licences

Every document is `open` in the manifest. Main: 政府標準利用規約 第2.0版 (CC BY 4.0 compatible) for 20 documents and 公共データ利用規約 第1.0版 (PDL1.0) for 24 (デジタル庁). Reserve: 政府標準利用規約 第2.0版 for all 12 (個人情報保護委員会 3, 国土交通省 7, 衆議院 2). The exact note and check date are in MANIFEST.json per file. The Codex folder held only these documents (`scripts/codex_folder.py check`, `eval.silver webcheck` on all 62).

## Reserve

`reserve/` is not used for training, scoring or any export until a decision entry says so (D-151, 4). `eval.teacher_labels export` refuses any id that is in `reserve/` or not in group `main`.

## Open items and limits

- 60 fields in the 62 written files carry `UNSURE:` in `review_note` (54 in the 56 stored files: 38 in `main/`, 16 in `reserve/`). The exports are run with `--skip-unsure`, which leaves those fields out of the prompt and the answer.
- Codex reported that it scanned the longest specifications by program and read selected passages, not every sentence. This is what Codex said in its final report, as passed on by Yasharth; it was not checked here. Labels on the longest documents may therefore miss items that are far from the passages it read. The README it worked from asked for the whole document to be read.
- The OpenAI terms line in D-151 (which terms, read on what date) is still blank. Weights trained on these labels stay local until it is filled.
- Against the Claude Code key (44 documents) Codex agrees on 70% of the rows the base model could change and writes `required_documents` items the key does not (the two writers split items differently). That is agreement between two silver writers, not accuracy. See `data/eval_private/train/p048a2_tables.md` (gitignored).

## How it was made

The folder `~/Coding/Etc/shiori-teacher/` held the documents (`docs/` main, `docs_reserve/` buffer, as `scripts/show_doc.py` prints them), `labeling_guide.md`, `field_schema.md`, `japanese_rules.md`, one open dev label file as the format example, and the README below. Codex was started once with the C-1 prompt below (strongest Codex model, one run, resuming from files on disk, a self-check per file, a log row every 8 documents). It finished at 00:55 on 29 Dec: 62 files, 60 UNSURE, 0 self-check failures. Nothing under `data/` was visible to it, so the labels are independent of the Claude Code key.

### README.md given to Codex (copied)

````
# Labeling job: Japanese tender documents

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
````

### C-1 prompt (copied from the Prompt Ledger)

````
This is for Shiori, a free offline desktop app that reads Japanese public tenders and gives English fields, each citing the exact source sentence, checked by code. Your labels are the answers a small local model will learn from, so a wrong value is worse than a missing one.

Paths:
- Work folder: ~/Coding/Etc/shiori-teacher
- Read: ~/Coding/Etc/shiori-teacher/README.md, labeling_guide.md, field_schema.md, japanese_rules.md, example_label_136dfba9.jsonl
- Documents to label: ~/Coding/Etc/shiori-teacher/docs/ (main) and ~/Coding/Etc/shiori-teacher/docs_reserve/ (reserve)
- Write labels to: ~/Coding/Etc/shiori-teacher/labels/ and ~/Coding/Etc/shiori-teacher/labels_reserve/
- Log to: ~/Coding/Etc/project-logs/Shiori_Project_Bible.xlsx
- Never open: anything under ~/Coding/Etc/Shiori/data/ (other labels and restricted documents live there; your labels must stay independent of them). You may read ~/Coding/Etc/Shiori/docs/ and the code if a rule is unclear.

Goal: every file in docs/ has a label file in labels/, and every file in docs_reserve/ has one in labels_reserve/. Work until that is true. The files on disk are your memory: if this session ends early, the same prompt in a new session picks up where the last one stopped.

1. Read the files under Read. Read README.md again after every 8 documents.
2. First check the label files that already exist with the self-check in step 4 and fix any that fail.
3. Then take the next document with no label file (docs/ first, then docs_reserve/). Treat each document on its own: read all of it, label every field exactly as the README says, copy Japanese values exactly and cite the sentence ids they come from. Use absent only when the document does not say it, after reading the whole document. When the document says it but you are not sure of the reading, write your best answer and start its review_note with UNSURE: and the reason; those lines are kept out of training.
4. Self-check each file before moving on, with a small Python script: 23 lines, one per field; every cited id exists in the document; every value_ja and every list item's text_ja is found in its cited sentences, ignoring line breaks and spaces. Fix and check again until it passes.
5. After every 8 documents, and at the end, log in the workbook with Python openpyxl. Open the file right before writing, add rows only, copy the style of the row above, never edit or delete existing rows. Prompt Ledger: one row with ID "C-1 batch <n>" (n continues from the last C-1 batch row), Date (IST), Project Shiori, Who ran it "Codex", Model (the model you are), Goal "Label open train documents", What came back (doc id prefixes done, documents left, UNSURE count, files fixed in step 2), Status "Done". Workbook Log: one line, Who "Codex", what you added. No Japanese document text there. If the save fails, try once more, then say so.

At the end, say how many files are in labels/ and labels_reserve/, the total UNSURE count, and anything that did not pass the self-check. Write nothing outside the two label folders and the workbook, and do not edit docs/ or docs_reserve/.
````

## Rebuild records for any prompt or model

Reads label files and manifest rows. No model, no network. Output goes under `data/eval_private/` (gitignored).

```bash
# the app's own calls (prompts from core/shiori_core/extract/llm.py), one record per call
PYTHONPATH=. uv run python scripts/export_chatml.py --labels-dir data/eval/train/teacher_labels/main --skip-unsure --format runtime --out data/eval_private/train/teacher_chatml.jsonl

# one record per document, numbered sentences in and the full field JSON out, fixed system text
PYTHONPATH=. uv run python scripts/export_chatml.py --labels-dir data/eval/train/teacher_labels/main --skip-unsure --format doc --out data/eval_private/train/teacher_doc.jsonl

# the same, built twice with a byte check, and refusing any reserve or non-main id
uv run python -m eval.teacher_labels export
```

Validate, re-store and score against the key:

```bash
uv run python -m eval.validate_labels --labels-dir data/eval/train/teacher_labels/main
uv run python -m eval.teacher_labels store      # validates ~/Coding/Etc/shiori-teacher/labels* again and copies the valid files
uv run python -m eval.teacher_labels compare    # Codex as an extractor against the Claude Code key
uv run python -m eval.teacher_labels replay     # policy replay with the paired bootstrap
```

Do not pass `teacher_labels/reserve`, any `check` document, or a dev or test document to the exporters. The Claude Code labels in `data/eval/train/labels/` are the scoring key, never targets or filters (D-151, 3).
