# Hybrid extractor: list fields (dev_p031_cpu)

Rules for everything they answer, `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 for eligibility, deadlines and required_documents. Split `dev`, 15 documents scored, extractor version 0.3.0, schema 1.1.0, 2026-12-13T11:34:09+00:00. Retrieval: sections whose heading holds a field cue plus 3 sentences each side, at most 7000 characters; one call per field; JSON-schema output; every item checked against its cited sentences.

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## The three list fields, hybrid against the rules extractor and the grouped bake-off

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| extractor | item precision | item recall | whole-field accuracy (value correct) | whole-field verified | dropped items (failed a check) | seconds per document | seconds per call |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hybrid (rules + model) | 141 of 177 (80%) | 141 of 198 (71%) | 15 of 42 (36%) | 15 of 42 (36%) | 31 of 209 (15%) | 272 (model calls only) | 73 |
| rules only (0 items by design) | - (0 items given) | 0 of 198 (0%) | 1 of 42 (2%) | 1 of 42 (2%) | - | 0 | - |
| grouped bake-off, Qwen3.5-9B (all 23 fields in grouped calls, 5 pilot documents) | not measured | not measured | 1 of 12 (8%) | not measured | not measured | 419 to 1530 (all fields) | not measured |

Item precision = answer items paired one to one with a label item (eval.silver.compare.item_pairs, the agreement rule the harness uses) over answer items; recall = the same pairs over label items. Whole-field accuracy is the harness's value rule: every item must pair, so one extra or missing item makes the whole field wrong. The rules row counts the fields whose label is absent as correct. The bake-off row is from `eval/reports/local_labeler_bakeoff.md` (D-67): 5 pilot documents, different prompt, all fields in one grouped call, so it is a reference point and not the same denominator (42 fields here).

Calls: 56 calls (1 retried), 0 not found after the retry (none). Items proposed 209, kept 178; dropped by reason: date_or_time_not_in_citation 12, duplicate 5, portal_window_date 1, same_sentence 2, unknown_id 2, value_not_in_citation 1.

## By field

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| field | item precision | item recall | whole-field (value correct) | whole-field verified |
| --- | --- | --- | --- | --- |
| eligibility | 61 of 70 (87%) | 61 of 84 (73%) | 8 of 14 (57%) | 8 of 14 (57%) |
| deadlines | 25 of 41 (61%) | 25 of 45 (56%) | 3 of 14 (21%) | 3 of 14 (21%) |
| required_documents | 55 of 66 (83%) | 55 of 69 (80%) | 4 of 14 (29%) | 4 of 14 (29%) |

## By document

**Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

| document | type | model seconds | items paired / label items / answer items | dropped items |
| --- | --- | --- | --- | --- |
| f19cddbd4cba | notice | 194 | 7 / 8 / 8 | 0 |
| 58f13b9c2e87 | notice | 232 | 6 / 10 / 7 | 3 |
| a81e99fecea5 | notice | 273 | 13 / 18 / 14 | 1 |
| 136dfba9ee59 | notice | 226 | 6 / 9 / 7 | 3 |
| d230e51e2805 | notice | 270 | 10 / 11 / 12 | 4 |
| 6b7142ab74f4 | notice | 251 | 9 / 10 / 14 | 0 |
| 84e9d0c8325c | notice | 253 | 13 / 16 / 17 | 0 |
| 594c3cb69c53 | notice | 228 | 10 / 11 / 10 | 0 |
| 5d75d4a67c71 | notice | 224 | 8 / 11 / 8 | 3 |
| a13baaac55c8 | notice | 278 | 13 / 17 / 15 | 1 |
| 563042df9941 | notice | 191 | 8 / 10 / 10 | 1 |
| 4b0b9d8229c7 | notice | 125 | 4 / 5 / 5 | 0 |
| d40000275df6 | bid_instructions | 811 | 17 / 37 / 25 | 3 |
| 28ad40ea4b1f | bid_instructions | 433 | 17 / 25 / 25 | 4 |
| 4c40bbd831fe | spec | 94 | 0 / 0 / 0 | 0 |

## Calls

| document | field | sentences sent | seconds | retries | items proposed | kept | dropped by reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f19cddbd4cba | eligibility | 20 | 58 | 0 | 5 | 4 | - |
| f19cddbd4cba | deadlines | 9 | 48 | 0 | 2 | 2 | - |
| f19cddbd4cba | required_documents | 22 | 47 | 0 | 2 | 2 | - |
| f19cddbd4cba | scalars | 40 | 42 | 0 | 0 | 0 | - |
| 58f13b9c2e87 | eligibility | 19 | 92 | 0 | 5 | 4 | - |
| 58f13b9c2e87 | deadlines | 10 | 48 | 0 | 3 | 0 | date_or_time_not_in_citation 3 |
| 58f13b9c2e87 | required_documents | 18 | 57 | 0 | 3 | 3 | - |
| 58f13b9c2e87 | scalars | 40 | 35 | 0 | 0 | 0 | - |
| a81e99fecea5 | eligibility | 22 | 123 | 0 | 8 | 7 | - |
| a81e99fecea5 | deadlines | 16 | 67 | 0 | 5 | 4 | date_or_time_not_in_citation 1 |
| a81e99fecea5 | required_documents | 35 | 52 | 0 | 3 | 3 | - |
| a81e99fecea5 | scalars | 40 | 31 | 0 | 0 | 0 | - |
| 136dfba9ee59 | eligibility | 28 | 96 | 0 | 6 | 5 | value_not_in_citation 1 |
| 136dfba9ee59 | deadlines | 11 | 30 | 0 | 2 | 0 | date_or_time_not_in_citation 2 |
| 136dfba9ee59 | required_documents | 38 | 59 | 0 | 2 | 2 | - |
| 136dfba9ee59 | scalars | 40 | 41 | 0 | 1 | 1 | - |
| d230e51e2805 | eligibility | 20 | 126 | 0 | 10 | 5 | duplicate 4 |
| d230e51e2805 | deadlines | 18 | 64 | 0 | 5 | 5 | - |
| d230e51e2805 | required_documents | 27 | 40 | 0 | 2 | 2 | - |
| d230e51e2805 | scalars | 40 | 40 | 0 | 0 | 0 | - |
| 6b7142ab74f4 | eligibility | 20 | 107 | 0 | 7 | 7 | - |
| 6b7142ab74f4 | deadlines | 9 | 42 | 0 | 3 | 3 | - |
| 6b7142ab74f4 | required_documents | 22 | 60 | 0 | 4 | 4 | - |
| 6b7142ab74f4 | scalars | 40 | 42 | 0 | 0 | 0 | - |
| 84e9d0c8325c | eligibility | 22 | 98 | 0 | 8 | 7 | - |
| 84e9d0c8325c | deadlines | 16 | 59 | 0 | 5 | 5 | - |
| 84e9d0c8325c | required_documents | 35 | 65 | 0 | 5 | 5 | - |
| 84e9d0c8325c | scalars | 40 | 31 | 0 | 0 | 0 | - |
| 594c3cb69c53 | eligibility | 20 | 101 | 0 | 6 | 5 | - |
| 594c3cb69c53 | deadlines | 8 | 40 | 0 | 3 | 3 | - |
| 594c3cb69c53 | required_documents | 22 | 55 | 0 | 2 | 2 | - |
| 594c3cb69c53 | scalars | 40 | 32 | 0 | 0 | 0 | - |
| 5d75d4a67c71 | eligibility | 19 | 80 | 0 | 5 | 4 | - |
| 5d75d4a67c71 | deadlines | 9 | 67 | 0 | 6 | 3 | duplicate 1, same_sentence 2 |
| 5d75d4a67c71 | required_documents | 20 | 37 | 0 | 1 | 1 | - |
| 5d75d4a67c71 | scalars | 40 | 39 | 0 | 0 | 0 | - |
| a13baaac55c8 | eligibility | 17 | 62 | 0 | 4 | 4 | - |
| a13baaac55c8 | deadlines | 30 | 37 | 0 | 1 | 1 | - |
| a13baaac55c8 | required_documents | 67 | 112 | 0 | 10 | 10 | - |
| a13baaac55c8 | scalars | 53 | 67 | 0 | 1 | 0 | unknown_id 1 |
| 563042df9941 | eligibility | 8 | 53 | 0 | 6 | 5 | - |
| 563042df9941 | deadlines | 13 | 42 | 0 | 3 | 3 | - |
| 563042df9941 | required_documents | 31 | 49 | 0 | 2 | 2 | - |
| 563042df9941 | scalars | 40 | 47 | 0 | 1 | 0 | portal_window_date 1 |
| 4b0b9d8229c7 | deadlines | 14 | 42 | 0 | 3 | 3 | - |
| 4b0b9d8229c7 | required_documents | 14 | 23 | 0 | 2 | 2 | - |
| 4b0b9d8229c7 | scalars | 40 | 60 | 0 | 0 | 0 | - |
| d40000275df6 | eligibility | 28 | 132 | 0 | 7 | 7 | - |
| d40000275df6 | deadlines | 82 | 141 | 0 | 6 | 3 | date_or_time_not_in_citation 3 |
| d40000275df6 | required_documents | 170 | 447 | 1 | 15 | 15 | - |
| d40000275df6 | scalars | 61 | 92 | 0 | 0 | 0 | - |
| 28ad40ea4b1f | eligibility | 7 | 81 | 0 | 6 | 6 | - |
| 28ad40ea4b1f | deadlines | 61 | 133 | 0 | 9 | 6 | date_or_time_not_in_citation 3 |
| 28ad40ea4b1f | required_documents | 105 | 168 | 0 | 14 | 13 | unknown_id 1 |
| 28ad40ea4b1f | scalars | 40 | 51 | 0 | 0 | 0 | - |
| 4c40bbd831fe | scalars | 90 | 94 | 0 | 0 | 0 | - |

## What this does not tell you

- Same documents for tuning and scoring, so the numbers are a fit, not a forecast. A hold-out of reviewed documents the prompt never saw is still needed (project_log.md, Phase 4).
- One run, temperature 0, one machine (MacBook Air M4). Seconds are not Windows 16 GB numbers.
- Documents that are not notice-like (specs) have no list fields and are not counted.
