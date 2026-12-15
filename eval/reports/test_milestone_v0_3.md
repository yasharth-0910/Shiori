# v0.3 milestone report, test split (v0_3)

Run 2026-12-15 09:00 to 2026-12-15 09:14 UTC, extractor 0.3.0, schema 1.1.0, commit df902ef9b992be8e2bac3763a5899cac19ec182e, pipeline: rules + local `Qwen3.5-9B-Q4_K_M.gguf` through llama-server on 127.0.0.1 (`eval.hybrid`, the same code the app ships). 10 labeled test documents, one run, no cloud call. Frozen by D-109, D-144.

Scores are against model-reviewed silver labels (D-41), not human-verified ones, and Qwen3.5-9B was one of the two labelers (D-50), so it leans optimistic. Every number is given twice: all items, and without the 5 label lines whose note says "settled by rule, native check pending" (D-105 to D-107). No document text in this report.

## What this run says, in plain words

One scored run on the same 10 labeled test documents as v0.1, with the same label files (190 asked fields, 356 label citations in both runs). Rules, prompts and retrieval were frozen at commit df902ef (D-144); the code digest is the same before and after the run, and nothing was changed because of a test number.

- Right field and right sentence: **94 of 190 (49%)**, against 82 (43%) at v0.1. Without the 5 settled lines: 92 of 185 (50%), against 81 of 185 (44%). Six documents went up (12 fields in all), four stayed the same, none went down.
- Wrong answer shown: **25 of 190 (13%)**, against 23 (12%). Two more than v0.1, both fields that used to be Not found: `contact` on 44473a6e7b5e and `performance_period` on 7362dc8f3628. 18 of the 25 are still the three list fields (eligibility, deadlines, required_documents: 6 wrong out of 8 documents each).
- Shown, but the value is not in its own cited sentences: **0 of 76** shown answers (v0.1: 0 of 63).
- Said Not found while the label had a value: 50 of 126 (40%), against 63 of 126 (50%). That is where the gain comes from: 13 fewer over-abstentions, 11 more shown-and-right answers.
- On agencies the rules never saw, v0.3.0 is clearly worse than on dev: **49% here against 81% on dev** (261 of 324, the last dev hybrid run of the frozen rules). At v0.1 the gap was 43% against 70% (226 of 324, 21 Nov). Dev went up 11 points since then, the test documents 6. Details and the caveats on comparing them are under "Test against dev" below.
- Coverage on the whole test split (Verified, Needs review and Not found only, no correctness): rules alone leave 76% of the asked fields Not found (train 65%, dev 36%), and the hybrid path leaves 63% (train sample 58%, dev 24%). The three prefecture and city issuers (北海道, 岡山県, 船橋市) are 63 of the 93 test documents and sit at 86% to 92% Not found with rules only; the national agencies sit at 36% to 62%.

## Freeze evidence

`git status --short core/ eval/ docs/` before the model started (empty means clean). Lines here are the run's own new files, nothing under `core/`:

```
M docs/decisions.md
 M eval/milestone.py
?? eval/coverage_test.py
```

Same command after the model stopped:

```
M docs/decisions.md
 M eval/milestone.py
?? eval/coverage_test.py
```

SHA-256 over every .py file in core/ and eval/ and the test label files: before `d2177e5babb7b4ed`, after `d2177e5babb7b4ed`, identical.

`git diff --stat HEAD -- core/` before the run: empty (core/ matches the last commit).

Settled-by-rule label lines found: 5 (1bfaa8243f97 spec_access, 262e3a41d23a spec_access, 44473a6e7b5e delivery_deadline, e8ca985baaa7 contact, e8ca985baaa7 procurement_type).

## Headline

| rate | all items | without the 5 settled |
|---|---|---|
| Verified field accuracy (headline) | 94 of 190 (49%) | 92 of 185 (50%) |
| Value accuracy (citations ignored) | 94 of 190 (49%) | 92 of 185 (50%) |
| Citation precision (predicted cites in the label's cites) | 156 of 175 (89%) | 155 of 174 (89%) |
| Citation recall (label cites that were predicted) | 156 of 356 (44%) | 155 of 350 (44%) |
| Not found (answer absent) | 113 of 190 (59%) | 109 of 185 (59%) |
| Wrong value shown (shown but wrong, or label absent) | 25 of 190 (13%) | 25 of 185 (14%) |
| Hallucination (shown, value not in cited sentences) | 0 of 76 (0%) | 0 of 75 (0%) |
| Over-abstention (label present, not found) | 50 of 126 (40%) | 49 of 124 (40%) |

## By field

| | verified (all)| verified (w/o 5) | not found (all)| not found (w/o 5) |
|---|---|---|---|---|
| award_method | 2 of 8 (25%) | 2 of 8 (25%) | 6 of 8 (75%) | 6 of 8 (75%) |
| bid_bond | 4 of 8 (50%) | 4 of 8 (50%) | 5 of 8 (62%) | 5 of 8 (62%) |
| contact | 2 of 8 (25%) | 2 of 7 (29%) | 5 of 8 (62%) | 4 of 7 (57%) |
| contracting_officer | 7 of 8 (88%) | 7 of 8 (88%) | 4 of 8 (50%) | 4 of 8 (50%) |
| deadlines | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) |
| delivery_deadline | 10 of 10 (100%) | 9 of 9 (100%) | 9 of 10 (90%) | 9 of 9 (100%) |
| delivery_location | 5 of 10 (50%) | 5 of 10 (50%) | 9 of 10 (90%) | 9 of 10 (90%) |
| eligibility | 2 of 8 (25%) | 2 of 8 (25%) | 1 of 8 (12%) | 1 of 8 (12%) |
| issuer_org | 2 of 10 (20%) | 2 of 10 (20%) | 9 of 10 (90%) | 9 of 10 (90%) |
| item_category | 5 of 5 (100%) | 5 of 5 (100%) | 2 of 5 (40%) | 2 of 5 (40%) |
| language_currency | 8 of 8 (100%) | 8 of 8 (100%) | 5 of 8 (62%) | 5 of 8 (62%) |
| notice_date | 5 of 5 (100%) | 5 of 5 (100%) | 0 of 5 (0%) | 0 of 5 (0%) |
| performance_bond | 4 of 8 (50%) | 4 of 8 (50%) | 5 of 8 (62%) | 5 of 8 (62%) |
| performance_period | 2 of 10 (20%) | 2 of 10 (20%) | 8 of 10 (80%) | 8 of 10 (80%) |
| procurement_type | 4 of 8 (50%) | 3 of 7 (43%) | 5 of 8 (62%) | 4 of 7 (57%) |
| required_documents | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) |
| scope_summary | 1 of 10 (10%) | 1 of 10 (10%) | 9 of 10 (90%) | 9 of 10 (90%) |
| spec_access | 1 of 8 (12%) | 1 of 6 (17%) | 8 of 8 (100%) | 6 of 6 (100%) |
| submission_modes | 0 of 8 (0%) | 0 of 8 (0%) | 5 of 8 (62%) | 5 of 8 (62%) |
| tax_basis | 8 of 8 (100%) | 8 of 8 (100%) | 1 of 8 (12%) | 1 of 8 (12%) |
| title | 5 of 10 (50%) | 5 of 10 (50%) | 4 of 10 (40%) | 4 of 10 (40%) |
| unified_qualification | 7 of 8 (88%) | 7 of 8 (88%) | 5 of 8 (62%) | 5 of 8 (62%) |
| wto_covered | 8 of 8 (100%) | 8 of 8 (100%) | 6 of 8 (75%) | 6 of 8 (75%) |

## Not found by document type

Not found counts every asked field whose answer was absent, including fields whose label is absent too.

| | verified (all)| verified (w/o 5) | not found (all)| not found (w/o 5) |
|---|---|---|---|---|
| bid_instructions (3 docs) | 29 of 63 (46%) | 28 of 61 (46%) | 50 of 63 (79%) | 48 of 61 (79%) |
| notice (5 docs) | 58 of 115 (50%) | 57 of 112 (51%) | 53 of 115 (46%) | 51 of 112 (46%) |
| spec (2 docs) | 7 of 12 (58%) | 7 of 12 (58%) | 10 of 12 (83%) | 10 of 12 (83%) |

## By document

| document | type | verified (all) | seconds, whole document | seconds, model calls only | seconds, loading sentences |
|---|---|---|---|---|---|
| 1bfaa8243f97 | notice | 14 of 23 (61%) | 71 | 71 | 0 |
| 209ff2190e47 | notice | 13 of 23 (57%) | 102 | 98 | 0 |
| 262e3a41d23a | notice | 14 of 23 (61%) | 100 | 100 | 0 |
| 427784e8a916 | bid_instructions | 7 of 21 (33%) | 149 | 149 | 0 |
| 44473a6e7b5e | notice | 8 of 23 (35%) | 121 | 120 | 0 |
| 7362dc8f3628 | spec | 3 of 6 (50%) | 25 | 25 | 0 |
| 75a7ffe05c5b | spec | 4 of 6 (67%) | 33 | 33 | 0 |
| 84f6538008a9 | notice | 9 of 23 (39%) | 73 | 73 | 0 |
| b66a39082840 | bid_instructions | 8 of 21 (38%) | 101 | 101 | 0 |
| e8ca985baaa7 | bid_instructions | 14 of 21 (67%) | 67 | 67 | 0 |

Time per document: mean 84 s, median 100 s, max 149 s; total 841 s. Seconds are from one MacBook Air M4, not the Windows 16 GB machine.
Peak memory (getrusage, bytes to MiB): this process 86 MiB; llama-server (largest waited-for child) 6561 MiB. Memory of the model is mapped, so treat these as rough.

## Wrong Verified answers

A Verified answer is a field shown as present. Listed: shown and not Verified-correct (wrong value, label absent, or right value with no cited sentence in common with the label). Cause is a mechanical category, not a diagnosis.

| document | field | cause category | one of the 5 settled |
|---|---|---|---|
| 209ff2190e47 | eligibility | value differs from the label | no |
| 209ff2190e47 | unified_qualification | value differs from the label | no |
| 209ff2190e47 | deadlines | value differs from the label | no |
| 209ff2190e47 | submission_modes | value differs from the label | no |
| 209ff2190e47 | required_documents | value differs from the label | no |
| 84f6538008a9 | eligibility | value differs from the label | no |
| 84f6538008a9 | deadlines | value differs from the label | no |
| 1bfaa8243f97 | title | value differs from the label | no |
| 1bfaa8243f97 | deadlines | value differs from the label | no |
| 1bfaa8243f97 | submission_modes | value differs from the label | no |
| 262e3a41d23a | eligibility | value differs from the label | no |
| 262e3a41d23a | deadlines | value differs from the label | no |
| 262e3a41d23a | required_documents | value differs from the label | no |
| 44473a6e7b5e | eligibility | value differs from the label | no |
| 44473a6e7b5e | deadlines | value differs from the label | no |
| 44473a6e7b5e | required_documents | value differs from the label | no |
| 44473a6e7b5e | contact | value differs from the label | no |
| e8ca985baaa7 | submission_modes | value differs from the label | no |
| e8ca985baaa7 | required_documents | value differs from the label | no |
| b66a39082840 | eligibility | value differs from the label | no |
| b66a39082840 | required_documents | value differs from the label | no |
| 427784e8a916 | eligibility | value differs from the label | no |
| 427784e8a916 | deadlines | value differs from the label | no |
| 427784e8a916 | required_documents | value differs from the label | no |
| 7362dc8f3628 | performance_period | value differs from the label | no |

Count: 25 of 190 asked fields (25 without the 5 settled).

## What this does not tell you

- Silver labels, 10 documents, one run, one machine. Small n: a single field moves a rate by several points.
- The 5 settled items wait for a native reader; the second column shows what they change.
- Item-level precision and recall for the three list fields are in the dev reports only; here a list field counts as one field (every item must pair).

## Side by side with v0.1, by field

Same 10 documents, same labels. v0.1 is `test_milestone_v0_1.md` (extractor 0.3.0, commit 7e08799, 23 Nov). Verified = right value and a cited sentence the label also cites, or an absent label answered as absent.

| field | v0.1 verified | v0.3 verified | v0.1 not found | v0.3 not found |
|---|---|---|---|---|
| award_method | 2 of 8 (25%) | 2 of 8 (25%) | 6 of 8 (75%) | 6 of 8 (75%) |
| bid_bond | 3 of 8 (38%) | 4 of 8 (50%) | 6 of 8 (75%) | 5 of 8 (62%) |
| contact | 0 of 8 (0%) | 2 of 8 (25%) | 8 of 8 (100%) | 5 of 8 (62%) |
| contracting_officer | 6 of 8 (75%) | 7 of 8 (88%) | 5 of 8 (62%) | 4 of 8 (50%) |
| deadlines | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) |
| delivery_deadline | 9 of 10 (90%) | 10 of 10 (100%) | 10 of 10 (100%) | 9 of 10 (90%) |
| delivery_location | 4 of 10 (40%) | 5 of 10 (50%) | 10 of 10 (100%) | 9 of 10 (90%) |
| eligibility | 2 of 8 (25%) | 2 of 8 (25%) | 1 of 8 (12%) | 1 of 8 (12%) |
| issuer_org | 2 of 10 (20%) | 2 of 10 (20%) | 9 of 10 (90%) | 9 of 10 (90%) |
| item_category | 2 of 5 (40%) | 5 of 5 (100%) | 5 of 5 (100%) | 2 of 5 (40%) |
| language_currency | 8 of 8 (100%) | 8 of 8 (100%) | 5 of 8 (62%) | 5 of 8 (62%) |
| notice_date | 5 of 5 (100%) | 5 of 5 (100%) | 0 of 5 (0%) | 0 of 5 (0%) |
| performance_bond | 3 of 8 (38%) | 4 of 8 (50%) | 6 of 8 (75%) | 5 of 8 (62%) |
| performance_period | 1 of 10 (10%) | 2 of 10 (20%) | 10 of 10 (100%) | 8 of 10 (80%) |
| procurement_type | 4 of 8 (50%) | 4 of 8 (50%) | 5 of 8 (62%) | 5 of 8 (62%) |
| required_documents | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) | 1 of 8 (12%) |
| scope_summary | 0 of 10 (0%) | 1 of 10 (10%) | 10 of 10 (100%) | 9 of 10 (90%) |
| spec_access | 1 of 8 (12%) | 1 of 8 (12%) | 8 of 8 (100%) | 8 of 8 (100%) |
| submission_modes | 0 of 8 (0%) | 0 of 8 (0%) | 5 of 8 (62%) | 5 of 8 (62%) |
| tax_basis | 8 of 8 (100%) | 8 of 8 (100%) | 1 of 8 (12%) | 1 of 8 (12%) |
| title | 5 of 10 (50%) | 5 of 10 (50%) | 4 of 10 (40%) | 4 of 10 (40%) |
| unified_qualification | 7 of 8 (88%) | 7 of 8 (88%) | 5 of 8 (62%) | 5 of 8 (62%) |
| wto_covered | 8 of 8 (100%) | 8 of 8 (100%) | 6 of 8 (75%) | 6 of 8 (75%) |

By document type (all items): notice 47 of 115 (41%) to 58 of 115 (50%); bid_instructions 28 of 63 (44%) to 29 of 63 (46%); spec 7 of 12 (58%) to 7 of 12 (58%).

By document (verified, v0.1 to v0.3): 1bfaa8243f97 10 to 14, 209ff2190e47 11 to 13, 262e3a41d23a 12 to 14, 427784e8a916 6 to 7, 44473a6e7b5e 6 to 8, 84f6538008a9 8 to 9; 7362dc8f3628 3, 75a7ffe05c5b 4, b66a39082840 8 and e8ca985baaa7 14 did not move. Seconds per document: mean 84 against 104 (the same Mac, the packaged llama-server b12651 here and the Homebrew one in v0.1, so not a like-for-like speed test).

## Breakdown of the 190 fields, v0.1 to v0.3

Same derivation as the v0.1 report's breakdown, but computed from the saved per-field records of this run (`data/cache/milestone/records_v0_3.json`, ids and booleans only, gitignored); v0.1 did not save them, so its column is the number from that report. Cells read `v0.1 > v0.3`. `Answered see other document` is a v0.3 state: the rules now answer that pointer themselves (P-030), and the one such answer here is right.

| field | asked | shown, fully right | shown, wrong | Not found, correct | Not found, over-abstained | Not found, label says see other document | answered see other document |
|---|---|---|---|---|---|---|---|
| award_method | 8 | 2 to 2 | 0 to 0 | 0 to 0 | 5 to 5 | 1 to 1 | 0 |
| bid_bond | 8 | 2 to 3 | 0 to 0 | 1 to 1 | 2 to 1 | 3 to 3 | 0 |
| contact | 8 | 0 to 2 | 0 to 1 | 0 to 0 | 8 to 5 | 0 to 0 | 0 |
| contracting_officer | 8 | 3 to 4 | 0 to 0 | 3 to 3 | 2 to 1 | 0 to 0 | 0 |
| deadlines | 8 | 1 to 1 | 6 to 6 | 0 to 0 | 1 to 1 | 0 to 0 | 0 |
| delivery_deadline | 10 | 0 to 1 | 0 to 0 | 9 to 9 | 1 to 0 | 0 to 0 | 0 |
| delivery_location | 10 | 0 to 1 | 0 to 0 | 4 to 4 | 4 to 3 | 2 to 2 | 0 |
| eligibility | 8 | 1 to 1 | 6 to 6 | 1 to 1 | 0 to 0 | 0 to 0 | 0 |
| issuer_org | 10 | 1 to 1 | 0 to 0 | 1 to 1 | 8 to 8 | 0 to 0 | 0 |
| item_category | 5 | 0 to 3 | 0 to 0 | 2 to 2 | 3 to 0 | 0 to 0 | 0 |
| language_currency | 8 | 3 to 3 | 0 to 0 | 5 to 5 | 0 to 0 | 0 to 0 | 0 |
| notice_date | 5 | 5 to 5 | 0 to 0 | 0 to 0 | 0 to 0 | 0 to 0 | 0 |
| performance_bond | 8 | 2 to 3 | 0 to 0 | 1 to 1 | 2 to 1 | 3 to 3 | 0 |
| performance_period | 10 | 0 to 1 | 0 to 1 | 1 to 1 | 8 to 6 | 1 to 1 | 0 |
| procurement_type | 8 | 3 to 3 | 0 to 0 | 1 to 1 | 4 to 4 | 0 to 0 | 0 |
| required_documents | 8 | 1 to 1 | 6 to 6 | 0 to 0 | 1 to 1 | 0 to 0 | 0 |
| scope_summary | 10 | 0 to 0 | 0 to 0 | 0 to 0 | 3 to 3 | 7 to 6 | 1 |
| spec_access | 8 | 0 to 0 | 0 to 0 | 1 to 1 | 2 to 2 | 5 to 5 | 0 |
| submission_modes | 8 | 0 to 0 | 3 to 3 | 0 to 0 | 5 to 5 | 0 to 0 | 0 |
| tax_basis | 8 | 7 to 7 | 0 to 0 | 1 to 1 | 0 to 0 | 0 to 0 | 0 |
| title | 10 | 5 to 5 | 1 to 1 | 0 to 0 | 4 to 4 | 0 to 0 | 0 |
| unified_qualification | 8 | 2 to 2 | 1 to 1 | 5 to 5 | 0 to 0 | 0 to 0 | 0 |
| wto_covered | 8 | 2 to 2 | 0 to 0 | 6 to 6 | 0 to 0 | 0 to 0 | 0 |
| total | 190 | 40 to 51 | 23 to 25 | 42 to 42 | 63 to 50 | 22 to 21 | 1 |

Reproducing the 94: 51 shown fully right + 42 Not found correct + 1 see other document answered right = 94 of 190. The other 96 = 25 shown wrong + 50 over-abstained + 21 Not found where the label says see other document.

## Test against dev

Dev side: `run_dev_p036_hybrid.json` (the last full dev hybrid run of the frozen rules; the P-033 control run gave the same 261). Test side: this run. Same metric code, same scorer.

| | dev, 15 documents | test, 10 documents |
|---|---|---|
| Verified field accuracy | 261 of 324 (81%) | 94 of 190 (49%) |
| Not found | 78 of 324 (24%) | 113 of 190 (59%) |
| Wrong value shown | 27 of 324 (8%) | 25 of 190 (13%) |
| Over-abstention | 25 of 250 (10%) | 50 of 126 (40%) |
| Shown, value not in its cited sentences | 1 of 225 | 0 of 76 |

By kind of field (verified / Not found / wrong shown):

| kind | dev | test |
|---|---|---|
| structured (scalar fields) | 200 of 222 / 54 / 4 | 77 of 126 / 79 / 6 |
| text (title, scope and similar) | 44 of 60 / 21 / 0 | 13 of 40 / 31 / 1 |
| list (eligibility, deadlines, required_documents) | 17 of 42 / 3 / 23 | 4 of 24 / 3 / 18 |

Over time: dev hybrid verified was 226 of 324 (70%) on 21 Nov (P-022) and is 261 (81%) now, +11 points. The same 10 test documents went from 82 to 94 of 190, +6 points. So the rule work moved the test numbers by roughly half as much as the dev numbers, and the dev-to-test gap went from 27 points to 32.

What the comparison can and cannot show:

- Dev is the set the rules and prompts were fitted on (9 of the 15 documents tuned the prompts, all 15 shaped the rules), so the dev figure is a fit and the test figure is the honest one. The test figure is 10 documents; a single field moves it by half a point, a single document by 2 to 5 points.
- The mixes differ. 12 of the 15 dev documents are HTML notices; of the 10 test documents 3 are PDF notices, 2 HTML notices, 3 bid instructions and 2 specs. Inside the test run, the 3 PDF notices score 30 of 69 (43%) and the 2 HTML notices 28 of 46 (61%), so the layout matters, and the 2 HTML notices (61% each) are below all 12 dev notices (65% to 96% per document, median 85%).
- The biggest gap is not wrong answers but silence: over-abstention is 40% on test against 10% on dev. The wrong-answer rate is 13% against 8%, and 18 of the 25 test errors are the three list fields, as at v0.1.
- Silver labels (D-41) with Qwen3.5-9B as one of the two labelers (D-50), on both sides. Nothing here has been read by a native reader.

How v0.3.0 does on agencies it has not seen, in one line: it shows an answer for 40 of every 100 asked fields (76 of 190), about two thirds of those answers are right (51 of 76), it never showed a value missing from its own citation, and it is silent on most of the rest; on dev it showed 76% of the fields.

## Coverage on the whole test split

Full detail (per doc type x field, per organization, the sampled documents with seconds): `eval/reports/test_coverage_v0_3.md`, written by `uv run python -m eval.coverage_test report`. No labels are involved, so these are Verified / Needs review / Not found as the app would show them, not correctness. Source of the other columns: P-034 and the same caches (`eval/reports/coverage_all_v0_3.md`).

- date: 2026-12-15, git commit df902ef, extractor 0.3.0; rules, prompts and labels as frozen by D-144
- test-split manifest rows with fields to answer: 93 of 144 (zip bundles and 52bba5f9 left out, D-102); read without error: 144; failed: none
- organizations in the test split: 北海道 28, 岡山県 23, 船橋市 12, 防衛省 8, 最高裁判所 8, 経済産業省 8, 気象衛星センター 3, 文部科学省 3
- states are the app's own (build_fields + status.ts). Verified means the citation checks passed, **not** that the value is right. The scored numbers on the 10 labeled test documents are in `test_milestone_v0_3.md`.
- hybrid: 30 test documents (10 labeled + 20 sampled, seed 20261215) through the app's path with the packaged llama-server b12651 and Qwen3.5-9B; model seconds per document: median 113, mean 122, max 298; failed model calls: 0. One MacBook Air M4, one run.
- OCR: 1 test PDFs had scanned or outlined pages (1 pages); the shipped v0.2.x app refuses those files (D-112).


#### Overall, rules only (no model)

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| test split, all documents | 93 | 1845 | 330 (18%) | 92 (5%) | 1409 (76%) | 14 (1%) |
| train, all documents (P-034 corpus, current rules) | 139 | 2718 | 708 (26%) | 184 (7%) | 1754 (65%) | 72 (3%) |
| 15 labeled dev | 15 | 324 | 149 (46%) | 36 (11%) | 118 (36%) | 21 (6%) |

#### Overall, hybrid (rules + Qwen3.5-9B)

The train sample and dev rows come from the P-034 run (rules as of 2026-12-14, before P-035 and P-036); the test rows are the frozen v0.3.0 rules. Test documents therefore carry the later rule gains and the train sample does not.

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| test split, labeled + sampled | 30 | 574 | 160 (28%) | 47 (8%) | 359 (63%) | 8 (1%) |
| test split, 10 labeled | 10 | 190 | 58 (31%) | 18 (9%) | 113 (59%) | 1 (1%) |
| test split, sampled | 20 | 384 | 102 (27%) | 29 (8%) | 246 (64%) | 7 (2%) |
| train sample (P-034) | 47 | 887 | 267 (30%) | 85 (10%) | 512 (58%) | 23 (3%) |
| 15 labeled dev (P-034) | 15 | 324 | 174 (54%) | 51 (16%) | 78 (24%) | 21 (6%) |

#### By doc type, rules only

Test split:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 11 | 231 | 16 (7%) | 10 (4%) | 205 (89%) | 0 (0%) |
| notice | 21 | 483 | 104 (22%) | 8 (2%) | 365 (76%) | 6 (1%) |
| notice/html | 31 | 713 | 198 (28%) | 65 (9%) | 442 (62%) | 8 (1%) |
| spec | 16 | 96 | 10 (10%) | 0 (0%) | 86 (90%) | 0 (0%) |
| tender_page/html | 14 | 322 | 2 (1%) | 9 (3%) | 311 (97%) | 0 (0%) |

Train (P-034 corpus):

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 27 | 567 | 52 (9%) | 21 (4%) | 493 (87%) | 1 (0%) |
| notice | 17 | 391 | 103 (26%) | 12 (3%) | 274 (70%) | 2 (1%) |
| notice/html | 57 | 1311 | 519 (40%) | 142 (11%) | 581 (44%) | 69 (5%) |
| spec | 25 | 150 | 24 (16%) | 2 (1%) | 124 (83%) | 0 (0%) |
| tender_page/html | 13 | 299 | 10 (3%) | 7 (2%) | 282 (94%) | 0 (0%) |

15 labeled dev:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 2 | 42 | 12 (29%) | 3 (7%) | 26 (62%) | 1 (2%) |
| notice/html | 12 | 276 | 135 (49%) | 33 (12%) | 88 (32%) | 20 (7%) |
| spec | 1 | 6 | 2 (33%) | 0 (0%) | 4 (67%) | 0 (0%) |

#### By doc type, hybrid

Test split (labeled + sampled):

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 7 | 147 | 28 (19%) | 14 (10%) | 105 (71%) | 0 (0%) |
| notice | 8 | 184 | 67 (36%) | 14 (8%) | 97 (53%) | 6 (3%) |
| notice/html | 6 | 138 | 56 (41%) | 16 (12%) | 64 (46%) | 2 (1%) |
| spec | 6 | 36 | 6 (17%) | 1 (3%) | 29 (81%) | 0 (0%) |
| tender_page/html | 3 | 69 | 3 (4%) | 2 (3%) | 64 (93%) | 0 (0%) |

Train sample (P-034):

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 12 | 252 | 34 (13%) | 16 (6%) | 201 (80%) | 1 (0%) |
| notice | 8 | 184 | 51 (28%) | 11 (6%) | 121 (66%) | 1 (1%) |
| notice/html | 16 | 368 | 169 (46%) | 53 (14%) | 125 (34%) | 21 (6%) |
| spec | 10 | 60 | 13 (22%) | 3 (5%) | 44 (73%) | 0 (0%) |
| tender_page/html | 1 | 23 | 0 (0%) | 2 (9%) | 21 (91%) | 0 (0%) |

15 labeled dev (P-034):

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 2 | 42 | 16 (38%) | 5 (12%) | 20 (48%) | 1 (2%) |
| notice/html | 12 | 276 | 156 (57%) | 46 (17%) | 54 (20%) | 20 (7%) |
| spec | 1 | 6 | 2 (33%) | 0 (0%) | 4 (67%) | 0 (0%) |

Reading the tables:

- Rules only, Not found: test 76%, train 65%, dev 36%. The train figure uses today's rules, so it includes P-035 and P-036; the test figure is 11 points worse than train even though no rule was written from a test document. Hybrid: test 63% (30 documents), train sample 58% (47 documents) and dev 24% (15 documents) from the P-034 run, which ran before P-035 and P-036; I did not re-run it, so the hybrid train column is slightly pessimistic against the test column.
- By doc type the test split is worse than train almost everywhere with rules only: HTML notices 62% against 44% Not found, PDF notices 76% against 70%, bid instructions 89% against 87%, specs 90% against 83%, tender pages 97% against 94%. The gains of P-030 to P-036 are real on documents like the ones they were found in; they do not carry over in full to other agencies.
- Per issuer, rules only, Not found: 北海道 88% (28 documents), 岡山県 92% (23), 船橋市 86% (12), 防衛省 62% (8), 最高裁判所 57% (8), 経済産業省 55% (8), 文部科学省 54% (3), 気象衛星センター 36% (3). The three local governments are 63 of the 93 test documents and are where nearly all the silence is. Hybrid on the sample: 北海道 80%, 岡山県 80%, 船橋市 67% against 23% to 43% for the national agencies.
- On the same 30 documents the model moves 68 fields out of Not found (rules alone: 427 Not found, hybrid: 359; Verified 114 to 160, Needs review 25 to 47). It does not rescue the local-government templates (北海道 and 岡山県 stay at 80%).
- The model finished all 30 documents with 0 failed calls, median 113 s per document, max 298 s, on the Mac.
- One test PDF needed OCR (1 page); the shipped app refuses scanned pages (D-112).
- 52bba5f9 is in none of these tables (D-102). Zip bundles have no fields to answer.

## README and website numbers to update (not edited here)

`README.md`, section "How well it works today" (lines 47 to 55):

| now says | v0.3.0 test run says |
|---|---|
| "One test on 10 tenders it had never seen, run once (Nov 2026, v0.1)" | run once on 2026-12-15, v0.3.0 (extractor 0.3.0, commit df902ef); same 10 tenders |
| Pointed at the right sentence 88% (136 of 155) | 89% (156 of 175) |
| Got the field right 43% (82 of 190) | 49% (94 of 190) |
| Showed a wrong answer 12% (23 of 190) | 13% (25 of 190) |
| Showed an answer its own source didn't support: 0 of 63 | 0 of 76 |
| "about half of the answers that exist still come out as Not found" | 40% of the answers that exist (50 of 126) still come out as Not found |
| link to `test_milestone_v0_1.md` | link to `test_milestone_v0_3.md` (keep the v0.1 link as the earlier run) |

The line "the long lists ... are the weak spot" still holds (18 of 25 wrong answers). A sentence on unseen agencies is worth adding: on documents from issuers it was not built around, it is silent on about two thirds of the asked fields (coverage, not a correctness number).

`website/index.html` lines 196 to 203 (the "honest numbers" bars; the page text says "One test, 10 unseen tenders, run once"): 88 and "136 of 155" to 89 and "156 of 175"; 43 and "82 of 190" to 49 and "94 of 190"; 12 and "23 of 190, mostly long lists" to 13 and "25 of 190, mostly long lists"; 50 and "63 of 126" to 40 and "50 of 126"; "0 of 63" to "0 of 76". The `--v` values on the bars follow the same numbers.

Also stale after this run (not part of the README ask): `docs/roadmap.md` current-phase line still lists "the test-split milestone run" as not done; `docs/project_log.md` has no entry for P-037 yet; D-109's run log is for v0.1 only.

## What this run does not tell you (v0.3 additions)

- 10 documents, one run, one machine, silver labels with Qwen3.5-9B as a labeler. A 6-point change on 190 fields is 12 fields; it is a direction, not a measured size. v0.1 did not save per-field predictions, so there is no paired bootstrap against it; the comparison is by field and by document counts only.
- Two new wrong answers (contact on 44473a6e7b5e, performance_period on 7362dc8f3628) are not diagnosed: the saved records say the value differs from the label, not which path produced it. They are listed for a later look under a new decision entry; nothing was changed for them (D-144 (4)).
- The coverage numbers carry no label comparison; Verified means the citation checks passed.
- The hybrid sample is 20 documents plus the 10 labeled ones, picked by seed 20261215 before any result was read. Its group quotas (5 PDF notices, 4 HTML notices, 3 tender pages, 4 bid instructions, 4 specs) are mine; the picker takes the issuer picked least so far (the 10 labeled documents count), so all 4 bid-instruction picks went to 船橋市 (all 4 of its bid instructions) and none to 岡山県, which has 4 more unlabeled bid instructions left out; the hybrid bid_instructions row is therefore a 船橋市 row more than a test-split row.
- Wall seconds are Mac seconds; nothing here speaks for the Windows 16 GB machine.
