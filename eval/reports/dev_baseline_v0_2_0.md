# Dev baseline of the v0.2.0 pipeline (P-022)

Run 2026-12-11 on the dev split, 15 labeled documents (12 HTML notices, 2 bid instructions, 1 spec; all open license). Tag `v0.2.0`, commit 46cd66f, extractor 0.3.0, schema 1.1.0. No rule, prompt, threshold, label file or EXTRACTOR_VERSION changed. No cloud call. Nothing under `data/eval/test/` or `data/eval_private/test/` was opened (the candidate counts below read the non-test documents only, picked by `splits.json` before any file was opened).

Files: `run_dev_baseline_v0_2_0.{json,md}` (hybrid), `hybrid_dev_baseline_v0_2_0.md`, `hybrid_diagnostic_dev_baseline_v0_2_0.md`, `run_dev_baseline_v0_2_0_rules.{json,md}` (rules only, same code, no model). The JSON holds the SHA-256 of every label file used.

**These are fit numbers.** The rules and prompts were written from these 15 documents, and the labels are model-reviewed silver labels (D-41). Use this as a starting point for paired comparison, not as an accuracy claim.

## How it matches the shipped app

- Command: `SHIORI_SCALARS=1 uv run python -m eval.run --split dev --extractor hybrid --name dev_baseline_v0_2_0`, with `llama-server` b12651 from `packaging/build/llama/macos-arm64` first on PATH. `SHIORI_SCALARS=1` turns on the scalar fallback (D-95), which the app always runs (the app turns it off only with `SHIORI_NO_SCALARS`). Without it the harness would not match the app.
- Model: `Qwen3.5-9B-Q4_K_M.gguf`, SHA-256 equal to the pin in `app/electron/registry.ts`. Server flags are the harness's own, which are the same as `app/electron/llama.ts` (`-c 16384 -np 1 --reasoning off -ngl 99`).
- Checked on all 15: the document type the app would pick from page 1 (HTML is read as notice) equals the manifest type the harness uses, and a fresh read without OCR gives the same sentences, ids and section titles as the cache the harness reads.
- Not the same as the app: one run per document, not through the sidecar and Electron. Time 1,798 s for the whole run (about 120 s of model time per document), no failed call, 0 retries.

## What the last dev run was

`run_issuer_after.json` (23 Nov) is a **rules-only** run, so it cannot be compared with a hybrid run field by field for the list fields (it answers none). Two comparisons are therefore made:

1. Rules only, today against 23 Nov: same code since D-108 except `core/shiori_core/ocr/ndlocr.py`. Result: **all 324 rows identical** (212 of 324 verified, 2 wrong, 85 over-abstained).
2. Hybrid, today against `run_application_after.json` (21 Nov), the last hybrid run with the prompt that shipped (`application_after2` was a rejected variant, D-97). It had no scalar fallback. No hybrid dev run exists after 21 Nov.

## Headline

| rate | today, hybrid | 21 Nov hybrid | 23 Nov rules only |
|---|---|---|---|
| Verified field accuracy | 228 of 324 (70%) | 226 | 212 |
| Tier 1 verified | 108 of 140 (77%) | 107 | 98 of 140 |
| Value accuracy | 229 of 324 | 227 | 213 |
| Wrong value shown | 25 of 324 (8%) | 26 | 2 |
| Over-abstention | 46 of 250 (18%) | 47 | 85 |
| Not found | 113 of 324 | 114 | 152 |
| Citation exists | 204 of 204 | 203 of 203 | 165 of 165 |
| Value in citation | 203 of 204 | 202 of 203 | 165 of 165 |
| Citation precision (protocol definition, today only) | 392 of 515 (76%) | not recorded | not recorded |

Citation precision is predicted citations that are in the label's citations, over all predicted citations, for shown answers whose label has citations. The run reports do not store predicted citations, so it was computed from a dump of this run's answers and has no old value. Low values are mostly fields where the rules cite a heading as well as the value (title 14 of 41, issuer_org 11 of 19, performance_period 8 of 15, submission_modes 24 of 39) and the list fields (deadlines 41 of 57, required_documents 71 of 117); the label cites one sentence.

## Per field (verified, today against 21 Nov hybrid and 23 Nov rules)

Only fields in the table where numbers differ from the 21 Nov hybrid run are marked. Everything else is identical in verified, wrong shown and over-abstention.

| field | verified | wrong shown | over-abstention | citation precision |
|---|---|---|---|---|
| award_method | 12/14 (12 / 12) | 0 | 2/13 | 12/12 |
| bid_bond | 14/14 (14 / 14) | 0 | 0/11 | 13/14 |
| contact | 2/14 (2 / 2) | 0 | 12/12 | none shown |
| contracting_officer | 13/14 (13 / 13) | 0 | 1/11 | 22/22 |
| **deadlines** | **3/14 (2 / 0)** | 9 (was 10) | 2/14 | 41/57 |
| delivery_deadline | 13/15 (13 / 13) | 0 | 1/1 | none shown |
| delivery_location | 5/15 (5 / 5) | 0 | 4/4 | none shown |
| eligibility | 8/14 (8 / 1) | 6 | 0/13 | 85/86 |
| **issuer_org** | **11/15 (10 / 11)** | 0 | 4/15 (was 5) | 11/19 |
| item_category | 3/12 (3 / 3) | 0 | 9/9 | none shown |
| language_currency | 14/14 (14 / 14) | 0 | 0/12 | 12/12 |
| notice_date | 12/12 (12 / 12) | 0 | 0/10 | 10/10 |
| performance_bond | 14/14 (14 / 14) | 0 | 0/13 | 15/16 |
| performance_period | 13/15 (13 / 13) | 0 | 2/10 | 8/15 |
| procurement_type | 13/14 (13 / 13) | 0 | 0/14 | 13/14 |
| required_documents | 6/14 (6 / 0) | 8 | 0/14 | 71/117 |
| scope_summary | 0/15 (0 / 0) | 0 | 3/3 | none shown |
| spec_access | 6/14 (6 / 6) | 0 | 3/7 | 4/4 |
| submission_modes | 12/14 (12 / 12) | 1 | 1/13 | 24/39 |
| tax_basis | 14/14 (14 / 14) | 0 | 0/14 | 15/15 |
| title | 14/15 (14 / 14) | 0 | 1/15 | 14/41 |
| unified_qualification | 12/14 (12 / 12) | 1 | 1/11 | 11/11 |
| wto_covered | 14/14 (14 / 14) | 0 | 0/11 | 11/11 |

Bracket: 21 Nov hybrid / 23 Nov rules only. The 21 Nov hybrid has no entry for fields it answered with the same numbers.

## What moved since 21 Nov, and why

Two rows changed, out of 324.

- **594c3cb6 deadlines, wrong to right (+1 row).** Traced to `aa6b163` (24 Nov): four dev deadline rows were relabeled to the kind `application` (4b0b9d82, 563042df, 594c3cb6, d4000027). It is a label change, not a pipeline gain. The other three relabeled rows did not change verdict.
- **d4000027 issuer_org, not found to right (+1 row).** Traced to `9600939` (D-108, 24 Nov), the department-heading and spec-opening issuer rule. d4000027 is a bid instructions document and one of the 3 that D-108 was written from, so this is a fit. (The 23 Nov rules run already contained D-108, which is why it shows no change against that run.)

The deadlines item score also moved from 21 of 45 to 23 of 45 label items hit (item recall 47% to 51%). Same cause (relabel).

Untouched by any change since 21 Nov, with a check behind it: all 42 list-field model calls give the same proposed count, kept count and drop reasons as the 21 Nov trace (0 of 42 differ), even though today's llama.cpp is b12651 and the 21 Nov run used whatever the dev machine had then. `llm.py` is unchanged since `d299182`. The scalar fallback moved no verified row against the 21 Nov hybrid (it was off then, so any move would show; none did).

Commits since 21 Nov that changed anything the score can see: `d299182` (kind `application`, in both runs), `5527359` (D-107, `values_roundtrip` joins adjacent cited sentences; no row moved), `9600939` (D-108), `aa6b163` (relabel). Everything else (packaging, app, docs) does not touch scoring. No movement is untraced.

## Where the errors are today (the starting point)

- Wrong shown 25: deadlines 9, required_documents 8, eligibility 6, submission_modes 1, unified_qualification 1. The list fields hold 23 of the 25. The 25 includes the known 58f13b9c unified_qualification row.
- Hallucination (value not in the cited sentences): 1 of 204, 136dfba9 eligibility, the same row as on 21 Nov.
- List items: precision 142 of 174 (82%), recall 142 of 198 (72%); whole-field verified 17 of 42. Misses by category: 10 not in the window, 8 not produced, 2 dropped by a check, 36 wrong value or kind (`hybrid_diagnostic_dev_baseline_v0_2_0.md`).
- Rules fields that are weak and rule-reachable: issuer_org 4 of 15 over-abstained, title 14 of 15, performance_period 13 of 15, spec_access 6 of 14, scope_summary 0 of 15, item_category 3 of 12, contact 2 of 14, delivery_location 5 of 15. Several of these need a reader's decision on the field, not a rule.

## v0.3.0 rule candidates against this baseline

Counts over non-test documents only: "15" is the 15 labeled dev documents, "outside" is every other non-test document (dev split or train). Counts and id prefixes only. Rules only, no model. The hold-out rule (D-96) needs an example outside the 15.

| candidate | touches the 15 today | outside the 15 | usable example outside the 15? |
|---|---|---|---|
| B43: `１ 件名` read as a quantity | 0 | 8 (all train; 0 open): 63a52ed6 b3f69141 a1ba0660 ac58cfb9 1b0397f3 7677f1e5 9ed82116 0db0e8c0 | Yes, 8, but none open, so a test needs restricted text kept out of the repo. Rules already find a title in all 8 today, so the effect on a score is only the extra "No section" citation, not a missing answer. |
| bare 名称 title heading | 1 (d4000027, title already right) | 9: 2f2f5bd3 081d2756 (dev, open), d313a509 756d17c8 56d0c0a1 (train, open), 6df62fa3 1d5b1d3c 624348e8 133bbf88 (train, not open) | Yes, 5 open. Rules find no title on 8 of the 10. Which field the heading names is not settled (Q18), so no cue until a reader answers. |
| issuer for 北海道 documents (B07) | 0 | 0 | No. All 62 北海道 documents are test split, so none may be read. The three non-test documents with 北海道 in the first lines belong to a Hokkaido city in dev (2ed05ba9, 9b6a573a, 47165125); two already get an issuer. A place-name rule needs its example from there, not from 北海道 (D-102). |
| B44: Performance period shows its heading | 0 by rules value | 0 by rules value | Not reproduced in the rules answer: on 2f2f5bd3 the rules `value_ja` is the period itself and the heading is only its first citation. The heading shown in the app is therefore either the citation order or the English card, not traced; look at the app side (`valueFirst`, Fields tab) before touching the rule. |

Context for the issuer candidates: the rules find no issuer on 108 of 360 non-test documents (4 of the 15). The P-010 place-name pattern fixed 1 of the 15 (4b0b9d82) and broke 0; that row is still wrong today in this baseline's issuer_org count of 4 over-abstained.

## Not covered

- No test split, no `data/eval_private`, no cloud call.
- Citation precision has no earlier value to compare with.
- The 21 Nov run's llama.cpp build is unknown. The 42 identical model calls say it did not matter for these inputs.
- One run: the model is at temperature 0, but a second run was not made to measure run-to-run noise.
