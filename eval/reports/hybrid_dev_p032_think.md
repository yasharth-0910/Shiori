# Hybrid extractor: list fields (dev_p032_think)

Rules for everything they answer, `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 for eligibility, deadlines and required_documents. Split `dev`, 15 documents scored, extractor version 0.3.0, schema 1.1.0, 2026-12-13T17:17:46+00:00. Retrieval: sections whose heading holds a field cue plus 3 sentences each side, at most 7000 characters; one call per field; JSON-schema output; every item checked against its cited sentences.

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## The three list fields, hybrid against the rules extractor and the grouped bake-off

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| extractor | item precision | item recall | whole-field accuracy (value correct) | whole-field verified | dropped items (failed a check) | seconds per document | seconds per call |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid (rules + model) | 114 of 140 (81%) | 114 of 198 (58%) | 14 of 42 (33%) | 14 of 42 (33%) | 11 of 152 (7%) | 767 (model calls only) | 205 |
| rules only (0 items by design) | - (0 items given) | 0 of 198 (0%) | 1 of 42 (2%) | 1 of 42 (2%) | - | 0 | - |
| grouped bake-off, Qwen3.5-9B (all 23 fields in grouped calls, 5 pilot documents) | not measured | not measured | 1 of 12 (8%) | not measured | not measured | 419 to 1530 (all fields) | not measured |

Item precision = answer items paired one to one with a label item (eval.silver.compare.item_pairs, the agreement rule the harness uses) over answer items; recall = the same pairs over label items. Whole-field accuracy is the harness's value rule: every item must pair, so one extra or missing item makes the whole field wrong. The rules row counts the fields whose label is absent as correct. The bake-off row is from `eval/reports/local_labeler_bakeoff.md` (D-67): 5 pilot documents, different prompt, all fields in one grouped call, so it is a reference point and not the same denominator (42 fields here).

Calls: 56 calls (3 retried), 2 not found after the retry (TimeoutError). Items proposed 152, kept 141; dropped by reason: date_or_time_not_in_citation 7, portal_window_date 1, unknown_id 1, value_not_in_citation 2.

## By field

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| field | item precision | item recall | whole-field (value correct) | whole-field verified |
| --- | --- | --- | --- | --- |
| eligibility | 50 of 59 (85%) | 50 of 84 (60%) | 4 of 14 (29%) | 4 of 14 (29%) |
| deadlines | 24 of 37 (65%) | 24 of 45 (53%) | 4 of 14 (29%) | 4 of 14 (29%) |
| required_documents | 40 of 44 (91%) | 40 of 69 (58%) | 6 of 14 (43%) | 6 of 14 (43%) |

## By document

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| document | type | model seconds | items paired / label items / answer items | dropped items |
| --- | --- | --- | --- | --- |
| f19cddbd4cba | notice | 745 | 5 / 8 / 8 | 0 |
| 58f13b9c2e87 | notice | 575 | 5 / 10 / 7 | 2 |
| a81e99fecea5 | notice | 800 | 13 / 18 / 16 | 1 |
| 136dfba9ee59 | notice | 793 | 6 / 9 / 8 | 2 |
| d230e51e2805 | notice | 663 | 8 / 11 / 10 | 0 |
| 6b7142ab74f4 | notice | 715 | 9 / 10 / 10 | 0 |
| 84e9d0c8325c | notice | 703 | 14 / 16 / 15 | 0 |
| 594c3cb69c53 | notice | 775 | 10 / 11 / 10 | 0 |
| 5d75d4a67c71 | notice | 823 | 6 / 11 / 9 | 0 |
| a13baaac55c8 | notice | 1197 | 2 / 17 / 4 | 1 |
| 563042df9941 | notice | 813 | 10 / 10 / 10 | 1 |
| 4b0b9d8229c7 | notice | 539 | 4 / 5 / 5 | 0 |
| d40000275df6 | bid_instructions | 1469 | 4 / 37 / 6 | 1 |
| 28ad40ea4b1f | bid_instructions | 858 | 18 / 25 / 22 | 3 |
| 4c40bbd831fe | spec | 33 | 0 / 0 / 0 | 0 |

## Calls

| document | field | sentences sent | seconds | retries | items proposed | kept | dropped by reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f19cddbd4cba | eligibility | 20 | 250 | 0 | 4 | 4 | - |
| f19cddbd4cba | deadlines | 9 | 230 | 0 | 2 | 2 | - |
| f19cddbd4cba | required_documents | 22 | 256 | 0 | 2 | 2 | - |
| f19cddbd4cba | scalars | 40 | 9 | 0 | 0 | 0 | - |
| 58f13b9c2e87 | eligibility | 19 | 163 | 0 | 4 | 3 | value_not_in_citation 1 |
| 58f13b9c2e87 | deadlines | 10 | 194 | 0 | 3 | 2 | date_or_time_not_in_citation 1 |
| 58f13b9c2e87 | required_documents | 18 | 207 | 0 | 2 | 2 | - |
| 58f13b9c2e87 | scalars | 40 | 10 | 0 | 0 | 0 | - |
| a81e99fecea5 | eligibility | 22 | 266 | 0 | 7 | 7 | - |
| a81e99fecea5 | deadlines | 16 | 264 | 0 | 5 | 4 | date_or_time_not_in_citation 1 |
| a81e99fecea5 | required_documents | 35 | 257 | 0 | 5 | 5 | - |
| a81e99fecea5 | scalars | 40 | 13 | 0 | 0 | 0 | - |
| 136dfba9ee59 | eligibility | 28 | 281 | 0 | 6 | 6 | - |
| 136dfba9ee59 | deadlines | 11 | 249 | 0 | 2 | 0 | date_or_time_not_in_citation 2 |
| 136dfba9ee59 | required_documents | 38 | 244 | 0 | 2 | 2 | - |
| 136dfba9ee59 | scalars | 40 | 20 | 0 | 1 | 1 | - |
| d230e51e2805 | eligibility | 20 | 231 | 0 | 5 | 5 | - |
| d230e51e2805 | deadlines | 18 | 213 | 0 | 3 | 3 | - |
| d230e51e2805 | required_documents | 27 | 205 | 0 | 2 | 2 | - |
| d230e51e2805 | scalars | 40 | 14 | 0 | 0 | 0 | - |
| 6b7142ab74f4 | eligibility | 20 | 255 | 0 | 5 | 5 | - |
| 6b7142ab74f4 | deadlines | 9 | 223 | 0 | 3 | 3 | - |
| 6b7142ab74f4 | required_documents | 22 | 225 | 0 | 2 | 2 | - |
| 6b7142ab74f4 | scalars | 40 | 13 | 0 | 0 | 0 | - |
| 84e9d0c8325c | eligibility | 22 | 249 | 0 | 7 | 7 | - |
| 84e9d0c8325c | deadlines | 16 | 217 | 0 | 4 | 4 | - |
| 84e9d0c8325c | required_documents | 35 | 228 | 0 | 4 | 4 | - |
| 84e9d0c8325c | scalars | 40 | 8 | 0 | 0 | 0 | - |
| 594c3cb69c53 | eligibility | 20 | 263 | 0 | 5 | 5 | - |
| 594c3cb69c53 | deadlines | 8 | 249 | 0 | 3 | 3 | - |
| 594c3cb69c53 | required_documents | 22 | 249 | 0 | 2 | 2 | - |
| 594c3cb69c53 | scalars | 40 | 14 | 0 | 0 | 0 | - |
| 5d75d4a67c71 | eligibility | 19 | 282 | 0 | 4 | 4 | - |
| 5d75d4a67c71 | deadlines | 9 | 265 | 0 | 3 | 3 | - |
| 5d75d4a67c71 | required_documents | 20 | 256 | 0 | 2 | 2 | - |
| 5d75d4a67c71 | scalars | 40 | 20 | 0 | 0 | 0 | - |
| a13baaac55c8 | eligibility | 17 | 292 | 0 | 3 | 3 | - |
| a13baaac55c8 | deadlines | 30 | 271 | 0 | 1 | 1 | - |
| a13baaac55c8 | required_documents | 67 | 600 | 1 | 0 | 0 | TimeoutError |
| a13baaac55c8 | scalars | 53 | 35 | 0 | 1 | 0 | unknown_id 1 |
| 563042df9941 | eligibility | 8 | 281 | 0 | 5 | 5 | - |
| 563042df9941 | deadlines | 13 | 258 | 0 | 3 | 3 | - |
| 563042df9941 | required_documents | 31 | 255 | 0 | 2 | 2 | - |
| 563042df9941 | scalars | 40 | 19 | 0 | 1 | 0 | portal_window_date 1 |
| 4b0b9d8229c7 | deadlines | 14 | 264 | 0 | 3 | 3 | - |
| 4b0b9d8229c7 | required_documents | 14 | 248 | 0 | 2 | 2 | - |
| 4b0b9d8229c7 | scalars | 40 | 28 | 0 | 0 | 0 | - |
| d40000275df6 | eligibility | 28 | 600 | 1 | 0 | 0 | TimeoutError |
| d40000275df6 | deadlines | 82 | 284 | 0 | 4 | 3 | date_or_time_not_in_citation 1 |
| d40000275df6 | required_documents | 170 | 552 | 1 | 3 | 3 | - |
| d40000275df6 | scalars | 61 | 33 | 0 | 0 | 0 | - |
| 28ad40ea4b1f | eligibility | 7 | 272 | 0 | 6 | 5 | value_not_in_citation 1 |
| 28ad40ea4b1f | deadlines | 61 | 279 | 0 | 5 | 3 | date_or_time_not_in_citation 2 |
| 28ad40ea4b1f | required_documents | 105 | 293 | 0 | 14 | 14 | - |
| 28ad40ea4b1f | scalars | 40 | 14 | 0 | 0 | 0 | - |
| 4c40bbd831fe | scalars | 90 | 33 | 0 | 0 | 0 | - |

## What this does not tell you

- Same documents for tuning and scoring, so the numbers are a fit, not a forecast. A hold-out of reviewed documents the prompt never saw is still needed (project_log.md, Phase 4).
- One run, temperature 0, one machine (MacBook Air M4). Seconds are not Windows 16 GB numbers.
- Documents that are not notice-like (specs) have no list fields and are not counted.
