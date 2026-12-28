# Hybrid extractor: list fields (dev_p047_hybrid)

Rules for everything they answer, `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 for eligibility, deadlines and required_documents. Split `dev`, 15 documents scored, extractor version 0.3.0, schema 1.1.0, 2026-12-28T06:28:03+00:00. Retrieval: sections whose heading holds a field cue plus 3 sentences each side, at most 7000 characters; one call per field; JSON-schema output; every item checked against its cited sentences.

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## The three list fields, hybrid against the rules extractor and the grouped bake-off

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| extractor | item precision | item recall | whole-field accuracy (value correct) | whole-field verified | dropped items (failed a check) | seconds per document | seconds per call |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid (rules + model) | 141 of 168 (84%) | 141 of 198 (71%) | 17 of 42 (40%) | 17 of 42 (40%) | 37 of 206 (18%) | 247 (model calls only) | 66 |
| rules only (0 items by design) | - (0 items given) | 0 of 198 (0%) | 1 of 42 (2%) | 1 of 42 (2%) | - | 0 | - |
| grouped bake-off, Qwen3.5-9B (all 23 fields in grouped calls, 5 pilot documents) | not measured | not measured | 1 of 12 (8%) | not measured | not measured | 419 to 1530 (all fields) | not measured |

Item precision = answer items paired one to one with a label item (eval.silver.compare.item_pairs, the agreement rule the harness uses) over answer items; recall = the same pairs over label items. Whole-field accuracy is the harness's value rule: every item must pair, so one extra or missing item makes the whole field wrong. The rules row counts the fields whose label is absent as correct. The bake-off row is from `eval/reports/local_labeler_bakeoff.md` (D-67): 5 pilot documents, different prompt, all fields in one grouped call, so it is a reference point and not the same denominator (42 fields here).

Calls: 56 calls (1 retried), 1 not found after the retry (TimeoutError). Items proposed 206, kept 169; dropped by reason: date_or_time_not_in_citation 9, duplicate 15, portal_window_date 1, same_sentence 1, unknown_id 1, value_not_in_citation 2.

## By field

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| field | item precision | item recall | whole-field (value correct) | whole-field verified |
| --- | --- | --- | --- | --- |
| eligibility | 60 of 65 (92%) | 60 of 84 (71%) | 8 of 14 (57%) | 8 of 14 (57%) |
| deadlines | 25 of 37 (68%) | 25 of 45 (56%) | 4 of 14 (29%) | 4 of 14 (29%) |
| required_documents | 56 of 66 (85%) | 56 of 69 (81%) | 5 of 14 (36%) | 5 of 14 (36%) |

## By document

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| document | type | model seconds | items paired / label items / answer items | dropped items |
| --- | --- | --- | --- | --- |
| f19cddbd4cba | notice | 172 | 7 / 8 / 8 | 0 |
| 58f13b9c2e87 | notice | 166 | 5 / 10 / 6 | 3 |
| a81e99fecea5 | notice | 212 | 13 / 18 / 15 | 1 |
| 136dfba9ee59 | notice | 174 | 6 / 9 / 9 | 1 |
| d230e51e2805 | notice | 242 | 10 / 11 / 12 | 4 |
| 6b7142ab74f4 | notice | 233 | 10 / 10 / 12 | 4 |
| 84e9d0c8325c | notice | 218 | 13 / 16 / 14 | 1 |
| 594c3cb69c53 | notice | 169 | 10 / 11 / 11 | 0 |
| 5d75d4a67c71 | notice | 196 | 9 / 11 / 9 | 5 |
| a13baaac55c8 | notice | 267 | 15 / 17 / 17 | 1 |
| 563042df9941 | notice | 200 | 8 / 10 / 10 | 2 |
| 4b0b9d8229c7 | notice | 98 | 4 / 5 / 5 | 0 |
| d40000275df6 | bid_instructions | 954 | 12 / 37 / 16 | 3 |
| 28ad40ea4b1f | bid_instructions | 351 | 19 / 25 / 24 | 4 |
| 4c40bbd831fe | spec | 49 | 0 / 0 / 0 | 0 |

## Calls

| document | field | sentences sent | seconds | retries | items proposed | kept | dropped by reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f19cddbd4cba | eligibility | 20 | 74 | 0 | 5 | 4 | - |
| f19cddbd4cba | deadlines | 20 | 34 | 0 | 2 | 2 | - |
| f19cddbd4cba | required_documents | 26 | 29 | 0 | 2 | 2 | - |
| f19cddbd4cba | scalars | 53 | 35 | 0 | 0 | 0 | - |
| 58f13b9c2e87 | eligibility | 19 | 68 | 0 | 5 | 4 | - |
| 58f13b9c2e87 | deadlines | 17 | 54 | 0 | 3 | 0 | date_or_time_not_in_citation 3 |
| 58f13b9c2e87 | required_documents | 25 | 27 | 0 | 2 | 2 | - |
| 58f13b9c2e87 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| a81e99fecea5 | eligibility | 30 | 102 | 0 | 8 | 7 | - |
| a81e99fecea5 | deadlines | 27 | 55 | 0 | 5 | 4 | date_or_time_not_in_citation 1 |
| a81e99fecea5 | required_documents | 35 | 42 | 0 | 4 | 4 | - |
| a81e99fecea5 | scalars | 40 | 14 | 0 | 0 | 0 | - |
| 136dfba9ee59 | eligibility | 28 | 76 | 0 | 6 | 5 | value_not_in_citation 1 |
| 136dfba9ee59 | deadlines | 35 | 42 | 0 | 2 | 2 | - |
| 136dfba9ee59 | required_documents | 51 | 29 | 0 | 2 | 2 | - |
| 136dfba9ee59 | scalars | 40 | 27 | 0 | 1 | 1 | - |
| d230e51e2805 | eligibility | 20 | 122 | 0 | 10 | 5 | duplicate 4 |
| d230e51e2805 | deadlines | 18 | 76 | 0 | 5 | 5 | - |
| d230e51e2805 | required_documents | 34 | 28 | 0 | 2 | 2 | - |
| d230e51e2805 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| 6b7142ab74f4 | eligibility | 20 | 127 | 0 | 10 | 5 | duplicate 4 |
| 6b7142ab74f4 | deadlines | 20 | 50 | 0 | 3 | 3 | - |
| 6b7142ab74f4 | required_documents | 26 | 37 | 0 | 4 | 4 | - |
| 6b7142ab74f4 | scalars | 40 | 19 | 0 | 0 | 0 | - |
| 84e9d0c8325c | eligibility | 30 | 106 | 0 | 8 | 7 | - |
| 84e9d0c8325c | deadlines | 27 | 57 | 0 | 4 | 3 | date_or_time_not_in_citation 1 |
| 84e9d0c8325c | required_documents | 35 | 41 | 0 | 4 | 4 | - |
| 84e9d0c8325c | scalars | 40 | 14 | 0 | 0 | 0 | - |
| 594c3cb69c53 | eligibility | 20 | 88 | 0 | 6 | 6 | - |
| 594c3cb69c53 | deadlines | 22 | 36 | 0 | 3 | 3 | - |
| 594c3cb69c53 | required_documents | 25 | 29 | 0 | 2 | 2 | - |
| 594c3cb69c53 | scalars | 40 | 16 | 0 | 0 | 0 | - |
| 5d75d4a67c71 | eligibility | 19 | 83 | 0 | 8 | 4 | duplicate 3 |
| 5d75d4a67c71 | deadlines | 19 | 68 | 0 | 5 | 3 | duplicate 1, same_sentence 1 |
| 5d75d4a67c71 | required_documents | 26 | 25 | 0 | 2 | 2 | - |
| 5d75d4a67c71 | scalars | 40 | 21 | 0 | 0 | 0 | - |
| a13baaac55c8 | eligibility | 22 | 80 | 0 | 5 | 5 | - |
| a13baaac55c8 | deadlines | 61 | 41 | 0 | 2 | 2 | - |
| a13baaac55c8 | required_documents | 67 | 108 | 0 | 10 | 10 | - |
| a13baaac55c8 | scalars | 53 | 39 | 0 | 1 | 0 | unknown_id 1 |
| 563042df9941 | eligibility | 13 | 88 | 0 | 7 | 5 | duplicate 1 |
| 563042df9941 | deadlines | 32 | 49 | 0 | 3 | 3 | - |
| 563042df9941 | required_documents | 31 | 36 | 0 | 2 | 2 | - |
| 563042df9941 | scalars | 40 | 27 | 0 | 1 | 0 | portal_window_date 1 |
| 4b0b9d8229c7 | deadlines | 14 | 43 | 0 | 3 | 3 | - |
| 4b0b9d8229c7 | required_documents | 14 | 20 | 0 | 2 | 2 | - |
| 4b0b9d8229c7 | scalars | 40 | 35 | 0 | 0 | 0 | - |
| d40000275df6 | eligibility | 56 | 600 | 1 | 0 | 0 | TimeoutError |
| d40000275df6 | deadlines | 89 | 83 | 0 | 4 | 1 | date_or_time_not_in_citation 3 |
| d40000275df6 | required_documents | 170 | 226 | 0 | 15 | 15 | - |
| d40000275df6 | scalars | 61 | 45 | 0 | 0 | 0 | - |
| 28ad40ea4b1f | eligibility | 16 | 84 | 0 | 8 | 8 | - |
| 28ad40ea4b1f | deadlines | 80 | 95 | 0 | 6 | 3 | duplicate 2, date_or_time_not_in_citation 1 |
| 28ad40ea4b1f | required_documents | 106 | 142 | 0 | 14 | 13 | value_not_in_citation 1 |
| 28ad40ea4b1f | scalars | 40 | 30 | 0 | 0 | 0 | - |
| 4c40bbd831fe | scalars | 90 | 49 | 0 | 0 | 0 | - |

## What this does not tell you

- Same documents for tuning and scoring, so the numbers are a fit, not a forecast. A hold-out of reviewed documents the prompt never saw is still needed (project_log.md, Phase 4).
- One run, temperature 0, one machine (MacBook Air M4). Seconds are not Windows 16 GB numbers.
- Documents that are not notice-like (specs) have no list fields and are not counted.
