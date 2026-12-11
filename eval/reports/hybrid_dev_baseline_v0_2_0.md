# Hybrid extractor: list fields (dev_baseline_v0_2_0)

Rules for everything they answer, `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 for eligibility, deadlines and required_documents. Split `dev`, 15 documents scored, extractor version 0.3.0, schema 1.1.0, 2026-12-11T17:41:56+00:00. Retrieval: sections whose heading holds a field cue plus 3 sentences each side, at most 7000 characters; one call per field; JSON-schema output; every item checked against its cited sentences.

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## The three list fields, hybrid against the rules extractor and the grouped bake-off

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| extractor | item precision | item recall | whole-field accuracy (value correct) | whole-field verified | dropped items (failed a check) | seconds per document | seconds per call |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid (rules + model) | 142 of 174 (82%) | 142 of 198 (72%) | 17 of 42 (40%) | 17 of 42 (40%) | 37 of 211 (18%) | 120 (model calls only) | 32 |
| rules only (0 items by design) | - (0 items given) | 0 of 198 (0%) | 1 of 42 (2%) | 1 of 42 (2%) | - | 0 | - |
| grouped bake-off, Qwen3.5-9B (all 23 fields in grouped calls, 5 pilot documents) | not measured | not measured | 1 of 12 (8%) | not measured | not measured | 419 to 1530 (all fields) | not measured |

Item precision = answer items paired one to one with a label item (eval.silver.compare.item_pairs, the agreement rule the harness uses) over answer items; recall = the same pairs over label items. Whole-field accuracy is the harness's value rule: every item must pair, so one extra or missing item makes the whole field wrong. The rules row counts the fields whose label is absent as correct. The bake-off row is from `eval/reports/local_labeler_bakeoff.md` (D-67): 5 pilot documents, different prompt, all fields in one grouped call, so it is a reference point and not the same denominator (42 fields here).

Calls: 56 calls (0 retried), 0 not found after the retry (none). Items proposed 211, kept 174; dropped by reason: date_or_time_not_in_citation 10, duplicate 13, portal_window_date 1, same_sentence 2, schema_valid 1, unknown_id 2, value_not_in_citation 1.

## By field

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| field | item precision | item recall | whole-field (value correct) | whole-field verified |
| --- | --- | --- | --- | --- |
| eligibility | 61 of 69 (88%) | 61 of 84 (73%) | 8 of 14 (57%) | 8 of 14 (57%) |
| deadlines | 23 of 38 (61%) | 23 of 45 (51%) | 3 of 14 (21%) | 3 of 14 (21%) |
| required_documents | 58 of 67 (87%) | 58 of 69 (84%) | 6 of 14 (43%) | 6 of 14 (43%) |

## By document

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| document | type | model seconds | items paired / label items / answer items | dropped items |
| --- | --- | --- | --- | --- |
| f19cddbd4cba | notice | 60 | 7 / 8 / 8 | 0 |
| 58f13b9c2e87 | notice | 69 | 6 / 10 / 7 | 3 |
| a81e99fecea5 | notice | 109 | 14 / 18 / 16 | 0 |
| 136dfba9ee59 | notice | 88 | 6 / 9 / 7 | 4 |
| d230e51e2805 | notice | 134 | 10 / 11 / 12 | 4 |
| 6b7142ab74f4 | notice | 118 | 9 / 10 / 12 | 4 |
| 84e9d0c8325c | notice | 103 | 13 / 16 / 14 | 0 |
| 594c3cb69c53 | notice | 103 | 10 / 11 / 11 | 0 |
| 5d75d4a67c71 | notice | 129 | 9 / 11 / 9 | 6 |
| a13baaac55c8 | notice | 156 | 13 / 17 / 15 | 1 |
| 563042df9941 | notice | 94 | 8 / 10 / 10 | 1 |
| 4b0b9d8229c7 | notice | 56 | 4 / 5 / 5 | 0 |
| d40000275df6 | bid_instructions | 308 | 16 / 37 / 25 | 5 |
| 28ad40ea4b1f | bid_instructions | 235 | 17 / 25 / 23 | 2 |
| 4c40bbd831fe | spec | 32 | 0 / 0 / 0 | 0 |

## Calls

| document | field | sentences sent | seconds | retries | items proposed | kept | dropped by reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f19cddbd4cba | eligibility | 20 | 25 | 0 | 5 | 4 | - |
| f19cddbd4cba | deadlines | 9 | 14 | 0 | 2 | 2 | - |
| f19cddbd4cba | required_documents | 22 | 11 | 0 | 2 | 2 | - |
| f19cddbd4cba | scalars | 40 | 10 | 0 | 0 | 0 | - |
| 58f13b9c2e87 | eligibility | 19 | 26 | 0 | 5 | 4 | - |
| 58f13b9c2e87 | deadlines | 10 | 19 | 0 | 3 | 0 | date_or_time_not_in_citation 3 |
| 58f13b9c2e87 | required_documents | 18 | 13 | 0 | 3 | 3 | - |
| 58f13b9c2e87 | scalars | 40 | 11 | 0 | 0 | 0 | - |
| a81e99fecea5 | eligibility | 22 | 46 | 0 | 8 | 7 | - |
| a81e99fecea5 | deadlines | 16 | 33 | 0 | 5 | 5 | - |
| a81e99fecea5 | required_documents | 35 | 20 | 0 | 4 | 4 | - |
| a81e99fecea5 | scalars | 40 | 10 | 0 | 0 | 0 | - |
| 136dfba9ee59 | eligibility | 28 | 42 | 0 | 6 | 5 | value_not_in_citation 1 |
| 136dfba9ee59 | deadlines | 11 | 13 | 0 | 2 | 0 | date_or_time_not_in_citation 2 |
| 136dfba9ee59 | required_documents | 38 | 16 | 0 | 2 | 2 | - |
| 136dfba9ee59 | scalars | 40 | 17 | 0 | 1 | 0 | schema_valid 1 |
| d230e51e2805 | eligibility | 20 | 68 | 0 | 10 | 5 | duplicate 4 |
| d230e51e2805 | deadlines | 18 | 41 | 0 | 5 | 5 | - |
| d230e51e2805 | required_documents | 27 | 16 | 0 | 2 | 2 | - |
| d230e51e2805 | scalars | 40 | 10 | 0 | 0 | 0 | - |
| 6b7142ab74f4 | eligibility | 20 | 67 | 0 | 10 | 5 | duplicate 4 |
| 6b7142ab74f4 | deadlines | 9 | 21 | 0 | 3 | 3 | - |
| 6b7142ab74f4 | required_documents | 22 | 21 | 0 | 4 | 4 | - |
| 6b7142ab74f4 | scalars | 40 | 9 | 0 | 0 | 0 | - |
| 84e9d0c8325c | eligibility | 22 | 48 | 0 | 8 | 7 | - |
| 84e9d0c8325c | deadlines | 16 | 25 | 0 | 3 | 3 | - |
| 84e9d0c8325c | required_documents | 35 | 21 | 0 | 4 | 4 | - |
| 84e9d0c8325c | scalars | 40 | 9 | 0 | 0 | 0 | - |
| 594c3cb69c53 | eligibility | 20 | 49 | 0 | 6 | 6 | - |
| 594c3cb69c53 | deadlines | 8 | 24 | 0 | 3 | 3 | - |
| 594c3cb69c53 | required_documents | 22 | 19 | 0 | 2 | 2 | - |
| 594c3cb69c53 | scalars | 40 | 11 | 0 | 0 | 0 | - |
| 5d75d4a67c71 | eligibility | 19 | 54 | 0 | 8 | 4 | duplicate 3 |
| 5d75d4a67c71 | deadlines | 9 | 45 | 0 | 6 | 3 | duplicate 1, same_sentence 2 |
| 5d75d4a67c71 | required_documents | 20 | 15 | 0 | 2 | 2 | - |
| 5d75d4a67c71 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| a13baaac55c8 | eligibility | 17 | 38 | 0 | 4 | 4 | - |
| a13baaac55c8 | deadlines | 30 | 15 | 0 | 1 | 1 | - |
| a13baaac55c8 | required_documents | 67 | 71 | 0 | 10 | 10 | - |
| a13baaac55c8 | scalars | 58 | 31 | 0 | 1 | 0 | unknown_id 1 |
| 563042df9941 | eligibility | 8 | 31 | 0 | 5 | 5 | - |
| 563042df9941 | deadlines | 13 | 27 | 0 | 3 | 3 | - |
| 563042df9941 | required_documents | 31 | 18 | 0 | 2 | 2 | - |
| 563042df9941 | scalars | 40 | 19 | 0 | 1 | 0 | portal_window_date 1 |
| 4b0b9d8229c7 | deadlines | 14 | 26 | 0 | 3 | 3 | - |
| 4b0b9d8229c7 | required_documents | 14 | 10 | 0 | 2 | 2 | - |
| 4b0b9d8229c7 | scalars | 40 | 19 | 0 | 0 | 0 | - |
| d40000275df6 | eligibility | 28 | 74 | 0 | 7 | 7 | - |
| d40000275df6 | deadlines | 82 | 66 | 0 | 8 | 3 | date_or_time_not_in_citation 5 |
| d40000275df6 | required_documents | 170 | 140 | 0 | 15 | 15 | - |
| d40000275df6 | scalars | 61 | 28 | 0 | 0 | 0 | - |
| 28ad40ea4b1f | eligibility | 7 | 60 | 0 | 6 | 6 | - |
| 28ad40ea4b1f | deadlines | 61 | 55 | 0 | 5 | 4 | duplicate 1 |
| 28ad40ea4b1f | required_documents | 105 | 97 | 0 | 14 | 13 | unknown_id 1 |
| 28ad40ea4b1f | scalars | 54 | 22 | 0 | 0 | 0 | - |
| 4c40bbd831fe | scalars | 90 | 32 | 0 | 0 | 0 | - |

## What this does not tell you

- Same documents for tuning and scoring, so the numbers are a fit, not a forecast. A hold-out of reviewed documents the prompt never saw is still needed (project_log.md, Phase 4).
- One run, temperature 0, one machine (MacBook Air M4). Seconds are not Windows 16 GB numbers.
- Documents that are not notice-like (specs) have no list fields and are not counted.
