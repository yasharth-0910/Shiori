# Coverage over the test split (P-037)

- date: 2026-12-15, git commit df902ef, extractor 0.3.0; rules, prompts and labels as frozen by D-144
- test-split manifest rows with fields to answer: 93 of 144 (zip bundles and 52bba5f9 left out, D-102); read without error: 144; failed: none
- organizations in the test split: 北海道 28, 岡山県 23, 船橋市 12, 防衛省 8, 最高裁判所 8, 経済産業省 8, 気象衛星センター 3, 文部科学省 3
- states are the app's own (build_fields + status.ts). Verified means the citation checks passed, **not** that the value is right. The scored numbers on the 10 labeled test documents are in `test_milestone_v0_3.md`.
- hybrid: 30 test documents (10 labeled + 20 sampled, seed 20261215) through the app's path with the packaged llama-server b12651 and Qwen3.5-9B; model seconds per document: median 113, mean 122, max 298; failed model calls: 0. One MacBook Air M4, one run.
- OCR: 1 test PDFs had scanned or outlined pages (1 pages); the shipped v0.2.x app refuses those files (D-112).

## Overall, rules only (no model)

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| test split, all documents | 93 | 1845 | 330 (18%) | 92 (5%) | 1409 (76%) | 14 (1%) |
| train, all documents (P-034 corpus, current rules) | 139 | 2718 | 708 (26%) | 184 (7%) | 1754 (65%) | 72 (3%) |
| 15 labeled dev | 15 | 324 | 149 (46%) | 36 (11%) | 118 (36%) | 21 (6%) |

## Overall, hybrid (rules + Qwen3.5-9B)

The train sample and dev rows come from the P-034 run (rules as of 2026-12-14, before P-035 and P-036); the test rows are the frozen v0.3.0 rules. Test documents therefore carry the later rule gains and the train sample does not.

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| test split, labeled + sampled | 30 | 574 | 160 (28%) | 47 (8%) | 359 (63%) | 8 (1%) |
| test split, 10 labeled | 10 | 190 | 58 (31%) | 18 (9%) | 113 (59%) | 1 (1%) |
| test split, sampled | 20 | 384 | 102 (27%) | 29 (8%) | 246 (64%) | 7 (2%) |
| train sample (P-034) | 47 | 887 | 267 (30%) | 85 (10%) | 512 (58%) | 23 (3%) |
| 15 labeled dev (P-034) | 15 | 324 | 174 (54%) | 51 (16%) | 78 (24%) | 21 (6%) |

## By doc type, rules only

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

## By doc type, hybrid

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

## Per doc type x field, rules only: test split against the 15 dev documents (V/R/N %)

### bid_instructions: 11 documents, against 2 dev documents of type bid_instructions

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 55/9/36 | 100/0/0 |
| issuer_org | 0/0/100 | 50/0/50 |
| contracting_officer | 0/0/100 | 0/0/100 |
| procurement_type | 0/36/64 | 0/100/0 |
| award_method | 0/0/100 | 0/0/100 |
| scope_summary | 0/0/100 | 0/0/50 |
| performance_period | 0/0/100 | 100/0/0 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 0/0/100 | 0/0/100 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 45/0/55 | 50/0/50 |
| bid_bond | 0/0/100 | 0/0/100 |
| performance_bond | 0/0/100 | 100/0/0 |
| tax_basis | 45/45/9 | 100/0/0 |
| language_currency | 0/0/100 | 50/50/0 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 0/0/100 | 50/0/50 |
| wto_covered | 0/0/100 | 0/0/100 |
| spec_access | 0/0/100 | 0/0/100 |

### notice: 21 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 24/0/76 | 67/25/8 |
| issuer_org | 67/0/33 | 0/83/17 |
| contracting_officer | 81/0/19 | 83/0/17 |
| notice_date | 90/0/10 | 83/0/17 |
| procurement_type | 19/0/81 | 83/17/0 |
| award_method | 29/5/67 | 67/25/8 |
| item_category | 14/0/86 | 75/0/25 |
| scope_summary | 0/0/86 | 0/0/33 |
| performance_period | 0/0/95 | 33/8/17 |
| delivery_deadline | 10/0/90 | 0/0/100 |
| delivery_location | 0/0/90 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 14/0/86 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 38/0/62 | 92/0/8 |
| bid_bond | 14/0/86 | 92/0/8 |
| performance_bond | 14/0/86 | 92/0/8 |
| tax_basis | 33/33/33 | 0/100/0 |
| language_currency | 19/0/81 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 29/0/71 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

### notice/html: 31 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 32/45/23 | 67/25/8 |
| issuer_org | 0/48/52 | 0/83/17 |
| contracting_officer | 42/0/58 | 83/0/17 |
| notice_date | 77/0/23 | 83/0/17 |
| procurement_type | 84/10/6 | 83/17/0 |
| award_method | 16/0/84 | 67/25/8 |
| item_category | 23/0/77 | 75/0/25 |
| scope_summary | 0/0/97 | 0/0/33 |
| performance_period | 10/0/84 | 33/8/17 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/84 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 61/16/23 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 39/6/55 | 92/0/8 |
| bid_bond | 52/6/42 | 92/0/8 |
| performance_bond | 45/6/48 | 92/0/8 |
| tax_basis | 6/61/32 | 0/100/0 |
| language_currency | 29/0/71 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 35/10/55 | 83/0/17 |
| wto_covered | 87/0/13 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

### spec: 16 documents, against 1 dev documents of type spec

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 38/0/62 | 100/0/0 |
| issuer_org | 6/0/94 | 0/0/100 |
| scope_summary | 0/0/100 | 0/0/100 |
| performance_period | 12/0/88 | 100/0/0 |
| delivery_deadline | 6/0/94 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |

### tender_page/html: 14 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 0/0/100 | 67/25/8 |
| issuer_org | 0/0/100 | 0/83/17 |
| contracting_officer | 0/0/100 | 83/0/17 |
| notice_date | 0/0/100 | 83/0/17 |
| procurement_type | 0/57/43 | 83/17/0 |
| award_method | 0/0/100 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 0/0/100 | 0/0/33 |
| performance_period | 0/0/100 | 33/8/17 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 14/0/86 | 92/0/8 |
| bid_bond | 0/0/100 | 92/0/8 |
| performance_bond | 0/0/100 | 92/0/8 |
| tax_basis | 0/0/100 | 0/100/0 |
| language_currency | 0/0/100 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 0/7/93 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

## Per doc type x field, hybrid: test split against the 15 dev documents (V/R/N %)

### bid_instructions: 7 documents, against 2 dev documents of type bid_instructions

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 86/0/14 | 100/0/0 |
| issuer_org | 0/0/100 | 50/0/50 |
| contracting_officer | 0/0/100 | 0/0/100 |
| procurement_type | 0/57/43 | 0/100/0 |
| award_method | 0/0/100 | 0/0/100 |
| scope_summary | 0/0/100 | 0/0/50 |
| performance_period | 14/14/71 | 100/0/0 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |
| eligibility | 57/29/14 | 100/0/0 |
| unified_qualification | 0/0/100 | 0/0/100 |
| deadlines | 86/0/14 | 50/50/0 |
| submission_modes | 71/0/29 | 50/0/50 |
| bid_bond | 0/0/100 | 0/0/100 |
| performance_bond | 0/0/100 | 100/0/0 |
| tax_basis | 43/43/14 | 100/0/0 |
| language_currency | 0/0/100 | 50/50/0 |
| required_documents | 43/57/0 | 50/50/0 |
| contact | 0/0/100 | 50/0/50 |
| wto_covered | 0/0/100 | 0/0/100 |
| spec_access | 0/0/100 | 0/0/100 |

### notice: 8 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 62/0/38 | 67/25/8 |
| issuer_org | 50/0/50 | 0/83/17 |
| contracting_officer | 88/0/12 | 83/0/17 |
| notice_date | 100/0/0 | 83/0/17 |
| procurement_type | 50/0/50 | 83/17/0 |
| award_method | 38/12/50 | 67/25/8 |
| item_category | 38/0/62 | 75/0/25 |
| scope_summary | 0/0/62 | 0/0/33 |
| performance_period | 0/0/88 | 42/8/8 |
| delivery_deadline | 12/0/88 | 0/0/100 |
| delivery_location | 12/0/62 | 0/0/58 |
| eligibility | 75/25/0 | 83/8/8 |
| unified_qualification | 38/0/62 | 83/0/17 |
| deadlines | 62/12/25 | 83/0/17 |
| submission_modes | 50/0/50 | 92/0/8 |
| bid_bond | 38/0/62 | 92/0/8 |
| performance_bond | 38/0/62 | 92/0/8 |
| tax_basis | 12/62/25 | 0/100/0 |
| language_currency | 38/0/62 | 67/17/17 |
| required_documents | 0/62/38 | 0/100/0 |
| contact | 38/0/62 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

### notice/html: 6 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 33/50/17 | 67/25/8 |
| issuer_org | 0/33/67 | 0/83/17 |
| contracting_officer | 67/0/33 | 83/0/17 |
| notice_date | 83/0/17 | 83/0/17 |
| procurement_type | 67/33/0 | 83/17/0 |
| award_method | 17/0/83 | 67/25/8 |
| item_category | 33/0/67 | 75/0/25 |
| scope_summary | 0/0/100 | 0/0/33 |
| performance_period | 17/0/67 | 42/8/8 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 17/0/67 | 0/0/58 |
| eligibility | 83/17/0 | 83/8/8 |
| unified_qualification | 83/0/17 | 83/0/17 |
| deadlines | 100/0/0 | 83/0/17 |
| submission_modes | 67/17/17 | 92/0/8 |
| bid_bond | 50/0/50 | 92/0/8 |
| performance_bond | 33/0/67 | 92/0/8 |
| tax_basis | 17/33/50 | 0/100/0 |
| language_currency | 33/0/67 | 67/17/17 |
| required_documents | 17/83/0 | 0/100/0 |
| contact | 33/0/67 | 83/0/17 |
| wto_covered | 83/0/17 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

### spec: 6 documents, against 1 dev documents of type spec

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 33/17/50 | 100/0/0 |
| issuer_org | 17/0/83 | 0/0/100 |
| scope_summary | 17/0/83 | 0/0/100 |
| performance_period | 33/0/67 | 100/0/0 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |

### tender_page/html: 3 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 0/0/100 | 67/25/8 |
| issuer_org | 0/0/100 | 0/83/17 |
| contracting_officer | 0/0/100 | 83/0/17 |
| notice_date | 0/0/100 | 83/0/17 |
| procurement_type | 0/67/33 | 83/17/0 |
| award_method | 0/0/100 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 0/0/100 | 0/0/33 |
| performance_period | 0/0/100 | 42/8/8 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/58 |
| eligibility | 0/0/100 | 83/8/8 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 67/0/33 | 83/0/17 |
| submission_modes | 33/0/67 | 92/0/8 |
| bid_bond | 0/0/100 | 92/0/8 |
| performance_bond | 0/0/100 | 92/0/8 |
| tax_basis | 0/0/100 | 0/100/0 |
| language_currency | 0/0/100 | 67/17/17 |
| required_documents | 0/0/100 | 0/100/0 |
| contact | 0/0/100 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

## Per organization x doc type x field, rules only (verified/needs review/not found/see other document, document counts)

| organization | doc type | docs | title | issuer_org | contracting_officer | notice_date | procurement_type | award_method | item_category | scope_summary | performance_period | delivery_deadline | delivery_location | eligibility | unified_qualification | deadlines | submission_modes | bid_bond | performance_bond | tax_basis | language_currency | required_documents | contact | wto_covered | spec_access |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 北海道 | bid_instructions | 1 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 北海道 | notice | 12 | 1/0/11/0 | 12/0/0/0 | 12/0/0/0 | 12/0/0/0 | 1/0/11/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 3/0/9/0 | 0/0/12/0 | 0/0/12/0 | 7/0/5/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 |
| 北海道 | spec | 7 | 3/0/4/0 | 0/0/7/0 | - | - | - | - | - | 0/0/7/0 | 0/0/7/0 | 0/0/7/0 | 0/0/7/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 北海道 | tender_page/html | 8 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/8/0/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 2/0/6/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/1/7/0 | 0/0/8/0 | 0/0/8/0 |
| 岡山県 | bid_instructions | 6 | 1/1/4/0 | 0/0/6/0 | 0/0/6/0 | - | 0/0/6/0 | 0/0/6/0 | - | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 2/4/0/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 |
| 岡山県 | notice | 6 | 1/0/5/0 | 2/0/4/0 | 2/0/4/0 | 4/0/2/0 | 0/0/6/0 | 4/0/2/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 2/0/4/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 2/0/4/0 | 0/0/6/0 | 0/0/6/0 | 0/4/2/0 | 1/0/5/0 | 0/0/6/0 | 4/0/2/0 | 0/0/6/0 | 0/0/6/0 |
| 岡山県 | spec | 5 | 1/0/4/0 | 0/0/5/0 | - | - | - | - | - | 0/0/5/0 | 0/0/5/0 | 1/0/4/0 | 0/0/5/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 岡山県 | tender_page/html | 6 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 |
| 文部科学省 | notice/html | 3 | 0/3/0/0 | 0/3/0/0 | 2/0/1/0 | 3/0/0/0 | 2/1/0/0 | 1/0/2/0 | 1/0/2/0 | 0/0/2/1 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 0/2/1/0 | 3/0/0/0 | 1/0/2/0 | 0/1/2/0 | 1/0/2/0 | 0/0/3/0 | 1/0/2/0 | 3/0/0/0 | 0/0/3/0 |
| 最高裁判所 | notice/html | 8 | 6/2/0/0 | 0/0/8/0 | 4/0/4/0 | 8/0/0/0 | 8/0/0/0 | 4/0/4/0 | 4/0/4/0 | 0/0/8/0 | 1/0/5/2 | 0/0/8/0 | 0/0/6/2 | 0/0/8/0 | 7/0/1/0 | 0/0/8/0 | 3/0/5/0 | 4/0/4/0 | 4/0/4/0 | 0/4/4/0 | 4/0/4/0 | 0/0/8/0 | 5/0/3/0 | 8/0/0/0 | 0/0/8/0 |
| 気象衛星センター | notice | 3 | 3/0/0/0 | 0/0/3/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 2/1/0/0 | 3/0/0/0 | 0/0/0/3 | 0/0/2/1 | 0/0/3/0 | 0/0/1/2 | 0/0/3/0 | 3/0/0/0 | 0/0/3/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 0/3/0/0 | 3/0/0/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 |
| 経済産業省 | notice/html | 8 | 1/3/4/0 | 0/5/3/0 | 5/0/3/0 | 5/0/3/0 | 8/0/0/0 | 0/0/8/0 | 2/0/6/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 8/0/0/0 | 0/0/8/0 | 5/0/3/0 | 8/0/0/0 | 8/0/0/0 | 0/8/0/0 | 4/0/4/0 | 0/0/8/0 | 4/0/4/0 | 8/0/0/0 | 0/0/8/0 |
| 船橋市 | bid_instructions | 4 | 4/0/0/0 | 0/0/4/0 | 0/0/4/0 | - | 0/4/0/0 | 0/0/4/0 | - | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 4/0/0/0 | 0/0/4/0 | 0/0/4/0 | 3/1/0/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 |
| 船橋市 | notice/html | 4 | 2/0/2/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/2/2/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 1/0/3/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 | 0/3/1/0 | 0/0/4/0 | 0/0/4/0 |
| 船橋市 | spec | 4 | 2/0/2/0 | 1/0/3/0 | - | - | - | - | - | 0/0/4/0 | 2/0/2/0 | 0/0/4/0 | 0/0/4/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 防衛省 | notice/html | 8 | 1/6/1/0 | 0/7/1/0 | 2/0/6/0 | 8/0/0/0 | 8/0/0/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 0/0/5/3 | 0/0/8/0 | 2/5/1/0 | 0/0/8/0 | 3/0/5/0 | 1/2/5/0 | 1/2/5/0 | 2/6/0/0 | 0/0/8/0 | 0/0/8/0 | 1/0/7/0 | 8/0/0/0 | 0/0/8/0 |

## Per organization x doc type x field, hybrid (same cell form)

| organization | doc type | docs | title | issuer_org | contracting_officer | notice_date | procurement_type | award_method | item_category | scope_summary | performance_period | delivery_deadline | delivery_location | eligibility | unified_qualification | deadlines | submission_modes | bid_bond | performance_bond | tax_basis | language_currency | required_documents | contact | wto_covered | spec_access |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 北海道 | bid_instructions | 1 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 北海道 | notice | 3 | 1/0/2/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 3/0/0/0 | 0/0/3/0 | 2/0/1/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 1/0/2/0 | 0/0/3/0 | 0/1/2/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 |
| 北海道 | spec | 2 | 1/0/1/0 | 0/0/2/0 | - | - | - | - | - | 0/0/2/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 北海道 | tender_page/html | 2 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 |
| 岡山県 | bid_instructions | 2 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | - | 0/0/2/0 | 0/0/2/0 | - | 0/0/2/0 | 0/1/1/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 |
| 岡山県 | notice | 2 | 1/0/1/0 | 1/0/1/0 | 1/0/1/0 | 2/0/0/0 | 0/0/2/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 1/0/1/0 | 1/0/1/0 | 0/2/0/0 | 0/0/2/0 | 0/1/1/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/1/1/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 |
| 岡山県 | spec | 2 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 岡山県 | tender_page/html | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 文部科学省 | notice/html | 1 | 0/1/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| 最高裁判所 | notice/html | 2 | 2/0/0/0 | 0/0/2/0 | 1/0/1/0 | 2/0/0/0 | 2/0/0/0 | 1/0/1/0 | 1/0/1/0 | 0/0/2/0 | 0/0/1/1 | 0/0/2/0 | 0/0/1/1 | 1/1/0/0 | 2/0/0/0 | 2/0/0/0 | 1/0/1/0 | 1/0/1/0 | 1/0/1/0 | 0/1/1/0 | 1/0/1/0 | 0/2/0/0 | 1/0/1/0 | 2/0/0/0 | 0/0/2/0 |
| 気象衛星センター | notice | 3 | 3/0/0/0 | 0/0/3/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 2/1/0/0 | 3/0/0/0 | 0/0/0/3 | 0/0/2/1 | 0/0/3/0 | 0/0/1/2 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 3/0/0/0 | 0/3/0/0 | 3/0/0/0 | 0/3/0/0 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 |
| 経済産業省 | notice/html | 1 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 |
| 船橋市 | bid_instructions | 4 | 4/0/0/0 | 0/0/4/0 | 0/0/4/0 | - | 0/4/0/0 | 0/0/4/0 | - | 0/0/4/0 | 1/0/3/0 | 0/0/4/0 | 0/0/4/0 | 4/0/0/0 | 0/0/4/0 | 4/0/0/0 | 4/0/0/0 | 0/0/4/0 | 0/0/4/0 | 3/1/0/0 | 0/0/4/0 | 2/2/0/0 | 0/0/4/0 | 0/0/4/0 | 0/0/4/0 |
| 船橋市 | notice/html | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 船橋市 | spec | 2 | 1/1/0/0 | 1/0/1/0 | - | - | - | - | - | 1/0/1/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 防衛省 | notice/html | 1 | 0/1/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |

## The hybrid test documents

| document | organization | type | license | labeled | pages | OCR pages | model s |
|---|---|---|---|---|---|---|---|
| 7362dc8f | 北海道 | spec | open | yes | 3 | 0 | 34 |
| 84f65380 | 北海道 | notice | open | yes | 4 | 0 | 110 |
| e8ca985b | 北海道 | bid_instructions | open | yes | 4 | 0 | 92 |
| 427784e8 | 岡山県 | bid_instructions | open | yes | 5 | 0 | 173 |
| 44473a6e | 岡山県 | notice | open | yes | 3 | 0 | 135 |
| 75a7ffe0 | 岡山県 | spec | open | yes | 4 | 0 | 20 |
| b66a3908 | 岡山県 | bid_instructions | open | yes | 4 | 0 | 115 |
| 262e3a41 | 最高裁判所 | notice/html | open | yes | - | 0 | 113 |
| 209ff219 | 気象衛星センター | notice | open | yes | 10 | 0 | 172 |
| 1bfaa824 | 経済産業省 | notice/html | open | yes | - | 0 | 88 |
| 233eeb55 | 北海道 | tender_page/html | open | no | - | 0 | 66 |
| 25db67b3 | 北海道 | notice | open | no | 3 | 0 | 79 |
| 33c5ad40 | 北海道 | spec | open | no | 7 | 0 | 24 |
| caba0430 | 北海道 | notice | open | no | 2 | 0 | 163 |
| e3b04934 | 北海道 | tender_page/html | open | no | - | 0 | 60 |
| 3fc2a22e | 岡山県 | spec | open | no | 7 | 0 | 23 |
| 736f3ec6 | 岡山県 | tender_page/html | open | no | - | 0 | 13 |
| b534eae1 | 岡山県 | notice | open | no | 3 | 0 | 112 |
| 83f8537f | 文部科学省 | notice/html | open | no | - | 0 | 102 |
| 21d46b5c | 最高裁判所 | notice/html | open | no | - | 0 | 119 |
| 2aa7506a | 気象衛星センター | notice | open | no | 12 | 0 | 144 |
| 47fcd6f2 | 気象衛星センター | notice | open | no | 12 | 0 | 192 |
| 44757f5c | 船橋市 | bid_instructions | restricted | no | 7 | 0 | 298 |
| 669e7155 | 船橋市 | notice/html | restricted | no | - | 0 | 205 |
| 8666347d | 船橋市 | spec | restricted | no | 11 | 0 | 47 |
| a8a47b94 | 船橋市 | bid_instructions | restricted | no | 5 | 0 | 280 |
| b2e1faa5 | 船橋市 | spec | restricted | no | 3 | 0 | 24 |
| bc1edf9d | 船橋市 | bid_instructions | restricted | no | 8 | 0 | 238 |
| d59d1fe9 | 船橋市 | bid_instructions | restricted | no | 10 | 0 | 254 |
| f51508fa | 防衛省 | notice/html | open | no | - | 0 | 156 |
