# Hybrid extractor: list fields (dev_p032_vote)

Rules for everything they answer, `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 for eligibility, deadlines and required_documents. Split `dev`, 15 documents scored, extractor version 0.3.0, schema 1.1.0, 2026-12-13T18:27:49+00:00. Retrieval: sections whose heading holds a field cue plus 3 sentences each side, at most 7000 characters; one call per field; JSON-schema output; every item checked against its cited sentences.

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## The three list fields, hybrid against the rules extractor and the grouped bake-off

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| extractor | item precision | item recall | whole-field accuracy (value correct) | whole-field verified | dropped items (failed a check) | seconds per document | seconds per call |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid (rules + model) | 118 of 141 (84%) | 118 of 198 (60%) | 12 of 42 (29%) | 12 of 42 (29%) | 444 of 586 (76%) | 279 (model calls only) | 75 |
| rules only (0 items by design) | - (0 items given) | 0 of 198 (0%) | 1 of 42 (2%) | 1 of 42 (2%) | - | 0 | - |
| grouped bake-off, Qwen3.5-9B (all 23 fields in grouped calls, 5 pilot documents) | not measured | not measured | 1 of 12 (8%) | not measured | not measured | 419 to 1530 (all fields) | not measured |

Item precision = answer items paired one to one with a label item (eval.silver.compare.item_pairs, the agreement rule the harness uses) over answer items; recall = the same pairs over label items. Whole-field accuracy is the harness's value rule: every item must pair, so one extra or missing item makes the whole field wrong. The rules row counts the fields whose label is absent as correct. The bake-off row is from `eval/reports/local_labeler_bakeoff.md` (D-67): 5 pilot documents, different prompt, all fields in one grouped call, so it is a reference point and not the same denominator (42 fields here).

Calls: 56 calls (0 retried), 0 not found after the retry (none). Items proposed 586, kept 142; dropped by reason: date_or_time_not_in_citation 17, duplicate 11, portal_window_date 1, same_sentence 1, schema 2, unknown_id 3, value_not_in_citation 12, vote 379.

## By field

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| field | item precision | item recall | whole-field (value correct) | whole-field verified |
| --- | --- | --- | --- | --- |
| eligibility | 59 of 69 (86%) | 59 of 84 (70%) | 7 of 14 (50%) | 7 of 14 (50%) |
| deadlines | 20 of 27 (74%) | 20 of 45 (44%) | 2 of 14 (14%) | 2 of 14 (14%) |
| required_documents | 39 of 45 (87%) | 39 of 69 (57%) | 3 of 14 (21%) | 3 of 14 (21%) |

## By document

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| document | type | model seconds | items paired / label items / answer items | dropped items |
| --- | --- | --- | --- | --- |
| f19cddbd4cba | notice | 234 | 6 / 8 / 7 | 20 |
| 58f13b9c2e87 | notice | 213 | 6 / 10 / 6 | 22 |
| a81e99fecea5 | notice | 332 | 13 / 18 / 13 | 35 |
| 136dfba9ee59 | notice | 236 | 5 / 9 / 5 | 24 |
| d230e51e2805 | notice | 302 | 8 / 11 / 9 | 30 |
| 6b7142ab74f4 | notice | 321 | 10 / 10 / 12 | 29 |
| 84e9d0c8325c | notice | 318 | 10 / 16 / 12 | 32 |
| 594c3cb69c53 | notice | 226 | 8 / 11 / 8 | 21 |
| 5d75d4a67c71 | notice | 226 | 8 / 11 / 10 | 22 |
| a13baaac55c8 | notice | 301 | 12 / 17 / 13 | 37 |
| 563042df9941 | notice | 244 | 7 / 10 / 9 | 25 |
| 4b0b9d8229c7 | notice | 112 | 4 / 5 / 4 | 14 |
| d40000275df6 | bid_instructions | 690 | 14 / 37 / 20 | 66 |
| 28ad40ea4b1f | bid_instructions | 411 | 7 / 25 / 13 | 49 |
| 4c40bbd831fe | spec | 25 | 0 / 0 / 0 | 0 |

## Calls

| document | field | sentences sent | seconds | retries | items proposed | kept | dropped by reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f19cddbd4cba | eligibility | 20 | 139 | 0 | 17 | 4 | value_not_in_citation 3, vote 8 |
| f19cddbd4cba | deadlines | 9 | 46 | 0 | 6 | 2 | vote 4 |
| f19cddbd4cba | required_documents | 22 | 28 | 0 | 6 | 1 | vote 5 |
| f19cddbd4cba | scalars | 40 | 20 | 0 | 0 | 0 | - |
| 58f13b9c2e87 | eligibility | 19 | 105 | 0 | 14 | 4 | value_not_in_citation 1, vote 7 |
| 58f13b9c2e87 | deadlines | 10 | 66 | 0 | 8 | 0 | date_or_time_not_in_citation 5, same_sentence 1, vote 2 |
| 58f13b9c2e87 | required_documents | 18 | 32 | 0 | 8 | 2 | vote 6 |
| 58f13b9c2e87 | scalars | 40 | 10 | 0 | 0 | 0 | - |
| a81e99fecea5 | eligibility | 22 | 163 | 0 | 23 | 7 | vote 14 |
| a81e99fecea5 | deadlines | 16 | 99 | 0 | 14 | 2 | value_not_in_citation 1, duplicate 1, vote 10 |
| a81e99fecea5 | required_documents | 35 | 62 | 0 | 13 | 4 | vote 9 |
| a81e99fecea5 | scalars | 40 | 8 | 0 | 0 | 0 | - |
| 136dfba9ee59 | eligibility | 28 | 135 | 0 | 18 | 4 | value_not_in_citation 4, vote 10 |
| 136dfba9ee59 | deadlines | 11 | 33 | 0 | 4 | 0 | date_or_time_not_in_citation 4, vote 0 |
| 136dfba9ee59 | required_documents | 38 | 48 | 0 | 7 | 1 | vote 6 |
| 136dfba9ee59 | scalars | 40 | 20 | 0 | 1 | 1 | - |
| d230e51e2805 | eligibility | 20 | 137 | 0 | 18 | 5 | duplicate 1, vote 10 |
| d230e51e2805 | deadlines | 18 | 112 | 0 | 15 | 2 | schema 1, value_not_in_citation 1, vote 11 |
| d230e51e2805 | required_documents | 27 | 37 | 0 | 8 | 2 | vote 6 |
| d230e51e2805 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| 6b7142ab74f4 | eligibility | 20 | 195 | 0 | 25 | 7 | duplicate 4, vote 12 |
| 6b7142ab74f4 | deadlines | 9 | 68 | 0 | 9 | 3 | vote 6 |
| 6b7142ab74f4 | required_documents | 22 | 46 | 0 | 9 | 2 | duplicate 1, vote 6 |
| 6b7142ab74f4 | scalars | 40 | 12 | 0 | 0 | 0 | - |
| 84e9d0c8325c | eligibility | 22 | 169 | 0 | 24 | 7 | vote 15 |
| 84e9d0c8325c | deadlines | 16 | 84 | 0 | 12 | 3 | value_not_in_citation 1, vote 8 |
| 84e9d0c8325c | required_documents | 35 | 52 | 0 | 10 | 2 | vote 8 |
| 84e9d0c8325c | scalars | 40 | 12 | 0 | 0 | 0 | - |
| 594c3cb69c53 | eligibility | 20 | 121 | 0 | 17 | 5 | vote 11 |
| 594c3cb69c53 | deadlines | 8 | 55 | 0 | 9 | 3 | vote 6 |
| 594c3cb69c53 | required_documents | 22 | 37 | 0 | 4 | 0 | vote 4 |
| 594c3cb69c53 | scalars | 40 | 12 | 0 | 0 | 0 | - |
| 5d75d4a67c71 | eligibility | 19 | 117 | 0 | 18 | 5 | vote 10 |
| 5d75d4a67c71 | deadlines | 9 | 60 | 0 | 9 | 3 | vote 6 |
| 5d75d4a67c71 | required_documents | 20 | 32 | 0 | 8 | 2 | vote 6 |
| 5d75d4a67c71 | scalars | 40 | 17 | 0 | 0 | 0 | - |
| a13baaac55c8 | eligibility | 17 | 95 | 0 | 12 | 4 | vote 8 |
| a13baaac55c8 | deadlines | 30 | 39 | 0 | 4 | 0 | schema 1, vote 3 |
| a13baaac55c8 | required_documents | 67 | 144 | 0 | 33 | 9 | value_not_in_citation 1, duplicate 1, vote 22 |
| a13baaac55c8 | scalars | 53 | 22 | 0 | 1 | 0 | unknown_id 1 |
| 563042df9941 | eligibility | 8 | 112 | 0 | 18 | 5 | duplicate 1, vote 10 |
| 563042df9941 | deadlines | 13 | 68 | 0 | 9 | 3 | vote 6 |
| 563042df9941 | required_documents | 31 | 49 | 0 | 8 | 1 | vote 7 |
| 563042df9941 | scalars | 40 | 16 | 0 | 1 | 0 | portal_window_date 1 |
| 4b0b9d8229c7 | deadlines | 14 | 69 | 0 | 12 | 2 | vote 10 |
| 4b0b9d8229c7 | required_documents | 14 | 27 | 0 | 6 | 2 | vote 4 |
| 4b0b9d8229c7 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| d40000275df6 | eligibility | 28 | 200 | 0 | 19 | 7 | vote 12 |
| d40000275df6 | deadlines | 82 | 130 | 0 | 15 | 1 | date_or_time_not_in_citation 7, duplicate 2, vote 5 |
| d40000275df6 | required_documents | 170 | 323 | 0 | 52 | 12 | vote 40 |
| d40000275df6 | scalars | 61 | 37 | 0 | 0 | 0 | - |
| 28ad40ea4b1f | eligibility | 7 | 147 | 0 | 18 | 5 | vote 13 |
| 28ad40ea4b1f | deadlines | 61 | 128 | 0 | 16 | 3 | date_or_time_not_in_citation 1, vote 12 |
| 28ad40ea4b1f | required_documents | 105 | 123 | 0 | 28 | 5 | unknown_id 2, vote 21 |
| 28ad40ea4b1f | scalars | 40 | 13 | 0 | 0 | 0 | - |
| 4c40bbd831fe | scalars | 90 | 25 | 0 | 0 | 0 | - |

## What this does not tell you

- Same documents for tuning and scoring, so the numbers are a fit, not a forecast. A hold-out of reviewed documents the prompt never saw is still needed (project_log.md, Phase 4).
- One run, temperature 0, one machine (MacBook Air M4). Seconds are not Windows 16 GB numbers.
- Documents that are not notice-like (specs) have no list fields and are not counted.
