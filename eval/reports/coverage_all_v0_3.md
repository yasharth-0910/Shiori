# Coverage over the non-test corpus (P-034)

- date: 2026-12-14, git commit f5c5af3 plus the working tree (P-035 contact cue in fields.py)
- non-test manifest rows: 360 ({'open': 170, 'restricted': 138, 'unknown': 52}); zip bundles skipped: 2
- documents read: 358 (224 PDF, 134 HTML); failed: none
- documents with fields to answer (notice, tender_page, bid_instructions, spec): 238; the other types have no fields and are not in the tables
- states are the app's own (build_fields + status.ts). Verified means the citation checks passed, **not** that the value is right: only the 15 dev documents have labels.

## How Shiori does beyond the 15 dev documents

Much worse. With the model, Not found goes from 24% on those 15 to 58% elsewhere; without it, from 36% to 65%.

| | 15 dev: Verified / Needs review / Not found | other documents |
|---|---|---|
| rules only (223 documents) | 46 / 11 / 36 % | 25 / 7 / 65 % |
| hybrid (47 train documents) | 54 / 16 / 24 % | 30 / 10 / 58 % |

(The rest is "see other document".)

- Closest to home are HTML notices, the layout of 12 of the 15 dev documents. Hybrid: Not found 20% on dev, 34% on 16 train documents.
- Everything else is far behind. Hybrid Not found: PDF notices 66% (8 documents), spec 73% (10), bid instructions 80% (12). The one tender page run had 91%; rules only on all 21 tender pages gave 90%.
- Part of this is the document mix, not the rules. City documents have no 品目分類番号 and mostly no WTO line, and the dev documents are mostly central government notices.
- Verified only means the citation checks passed. There are no labels outside the 15 dev documents, so whether these Verified answers are right is **not measured**.
- The model helps with eligibility, deadlines and required documents (hybrid verified 267 of 887 against 200 with rules only on the same documents). On the five biggest rules gaps below it changed nothing: the Not found counts are identical with and without it.

## The 5 biggest gaps (rules only, all documents), with cause

| # | doc type, field | not found (dev rate) | cause | examples |
|---|---|---|---|---|
| 1 | notice/html, item_category | 64 of 92 (25%) | **Truly absent** in 60: no 品目分類番号 or similar wording. The one checked is a WTO対象外 notice with only a 分類 line. The other 4 give a category name under 調達品目分類 with no number. Not an overfitting gap. | ba53fb9e:h_s6, 41b53faa:h_s18 |
| 2 | notice/html, contact | 51 of 92 (17%) | **Heading cue missing** in 43: no line is a 問い合わせ先 / 連絡先 heading (36 of them do print a phone line). The office sits under 担当部局, 契約条項を示す場所 and similar. In 5 more the heading matched but the office name is glued to an address or floor number in one token (**template differs**). 3 others not traced. | d610caef:h_s51 (cue), 0107de41:h_s59 (template) |
| 3 | notice/html, language_currency | 51 of 92 (17%) | **Truly absent** in 44. Of the 7 that mention 日本語, one writes 日本通貨 where the rule wants 日本国通貨 or 日本円 (**template differs**); 09b6b67b names a language and no currency, and the rule needs both. | 389a7520:h_s73, 09b6b67b:h_s40 |
| 4 | bid_instructions, performance_bond | 34 of 41 (0%, from only 2 dev documents) | **Truly absent** in 23. Of the other 11, one says 全額免除, which is not accepted (**template differs**), and one loses its rate to a layout space in 100分の 10 (01e953d8, **text extraction**). The other 9 are not traced. | c8448fb9:p2_s20, 01e953d8:p7_s26 |
| 5 | notice/html, award_method | 39 of 92 (8%) | **Template differs** in 20: the 落札者の決定方法 heading is there, with 総合評価 (14) or 最低価格 (6) worded in ways the two patterns do not accept. 18 have no mention, 1 points to 入札心得. | 0107de41:h_s96 (wording), 1b38eb87:h_s108 (pointer) |

OCR misread does not explain any of these: four gaps are HTML only, and 2 of the 34 bond misses are in documents with OCR pages.

## Other real gaps found on the way

- **PDF notices, contracting_officer: 27 of 27 not found** (dev 17%). 22 have a mayor or governor signature line on page 1, and none has a 支出負担行為担当官 or 契約担当官 line, which is all the rule reads. Template differs.
- **HTML notices, bid_bond and performance_bond:** 全額免除 appears in 10 of 31 misses for each (7a5c335a, 1b38eb87, 6c1702bc, 40e49be4). The rule accepts 免除 only. Probably the cheapest fix here.
- **PDF notices, title: 15 of 27 not found** (dev 8%). 10 have no line the title pattern accepts.
- **Eligibility in the model path:** on all 6 train misses (4 bid instructions, 2 PDF notices) retrieval found no section, so the model was never asked. 7677f1e5 writes 応募資格, which is not a cue. The other 5 use none of 参加資格, 応募資格, 参加要件, 応募要件, 資格要件.
- **Bid instructions, deadlines:** empty on 8 of 12. In 5 the model got sentences and there is a dated limit line, but no item was kept. Not traced further.
- **Tender pages (21 city web pages, restricted):** 90% not found. Not read, so whether they carry the tender text at all is not checked.

## Limits

- Gap causes are word counts by code over each document. Sentences were read only in open-licence documents; restricted and unknown ones are counts and ids.
- The dev baseline for bid instructions is 2 documents and for spec 1.
- The sample is 40 documents drawn by organization and type, plus 7 PDF notices added after the first draw held only 1. 3 have OCR pages. 松江市 and 鹿児島市 have no document type with fields.
- Test split not opened. No rule, prompt, label or EXTRACTOR_VERSION change.

## OCR

8 of 224 PDFs had scanned or outlined pages: 32 of 1357 pages went through OCR. 6 of those documents have fields to answer. The shipped v0.2.x app has no OCR and refuses these files (D-112), so their results here are not what a user gets today.

| document | type | license | OCR pages |
|---|---|---|---|
| 01204a43 | notice | restricted | 1 |
| 12e3ac14 | spec | restricted | 4 |
| 4c51f1da | other | restricted | 4 |
| 6df340ac | bid_instructions | restricted | 1 |
| 7c76af66 | bid_instructions | unknown | 11 |
| aeedf544 | spec | restricted | 5 |
| e102e3ce | other | restricted | 5 |
| e81e9338 | bid_instructions | restricted | 1 |

Document type: these tables use the manifest type. The app reads it from page 1; on PDFs with fields it disagreed here: bid_instructions read as notice: 4, spec read as notice: 1 (of 113).

## Overall, rules only (no model)

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| 15 labeled dev | 15 | 324 | 149 (46%) | 36 (11%) | 118 (36%) | 21 (6%) |
| all others | 223 | 4333 | 1094 (25%) | 303 (7%) | 2817 (65%) | 119 (3%) |
| others, train | 139 | 2718 | 659 (24%) | 184 (7%) | 1803 (66%) | 72 (3%) |
| others, dev | 84 | 1615 | 435 (27%) | 119 (7%) | 1014 (63%) | 47 (3%) |

## Overall, hybrid (rules + Qwen3.5-9B, what the app runs with a model)

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| 15 labeled dev | 15 | 324 | 174 (54%) | 51 (16%) | 78 (24%) | 21 (6%) |
| train sample | 47 | 887 | 267 (30%) | 85 (10%) | 512 (58%) | 23 (3%) |
| train sample, rules only (same documents) | 47 | 887 | 200 (23%) | 56 (6%) | 608 (69%) | 23 (3%) |

## Overall by doc type

Rules only:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 41 | 861 | 110 (13%) | 41 (5%) | 705 (82%) | 5 (1%) |
| notice | 27 | 621 | 143 (23%) | 24 (4%) | 447 (72%) | 7 (1%) |
| notice/html | 92 | 2116 | 760 (36%) | 221 (10%) | 1029 (49%) | 106 (5%) |
| spec | 42 | 252 | 47 (19%) | 3 (1%) | 202 (80%) | 0 (0%) |
| tender_page/html | 21 | 483 | 34 (7%) | 14 (3%) | 434 (90%) | 1 (0%) |

Hybrid, train sample:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 12 | 252 | 34 (13%) | 16 (6%) | 201 (80%) | 1 (0%) |
| notice | 8 | 184 | 51 (28%) | 11 (6%) | 121 (66%) | 1 (1%) |
| notice/html | 16 | 368 | 169 (46%) | 53 (14%) | 125 (34%) | 21 (6%) |
| spec | 10 | 60 | 13 (22%) | 3 (5%) | 44 (73%) | 0 (0%) |
| tender_page/html | 1 | 23 | 0 (0%) | 2 (9%) | 21 (91%) | 0 (0%) |

Hybrid, 15 labeled dev:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| bid_instructions | 2 | 42 | 16 (38%) | 5 (12%) | 20 (48%) | 1 (2%) |
| notice/html | 12 | 276 | 156 (57%) | 46 (17%) | 54 (20%) | 20 (7%) |
| spec | 1 | 6 | 2 (33%) | 0 (0%) | 4 (67%) | 0 (0%) |

Rules only, other documents with OCR pages:

| documents | n | fields asked | verified | needs review | not found | see other document |
|---|---|---|---|---|---|---|
| OCR | 6 | 98 | 14 (14%) | 4 (4%) | 80 (82%) | 0 (0%) |

## Gaps: Not found far above the dev documents

Compared by document type. All 12 dev notices are HTML, so every PDF notice is a template the rules never saw. The dev baseline for bid_instructions is 2 documents and for spec 1, so treat those two as rough. A Not found can also be right: the document may not have the field.

### Rules only, by doc type

| # | doc type | field | not found | dev 15 rate | documents above the dev rate |
|---|---|---|---|---|---|
| 1 | notice/html | item_category | 64/92 (70%) | 25% | 41 |
| 2 | notice/html | contact | 51/92 (55%) | 17% | 36 |
| 3 | notice/html | language_currency | 51/92 (55%) | 17% | 36 |
| 4 | bid_instructions | performance_bond | 34/41 (83%) | 0% | 34 |
| 5 | notice/html | award_method | 39/92 (42%) | 8% | 31 |
| 6 | bid_instructions | language_currency | 30/41 (73%) | 0% | 30 |
| 7 | notice/html | performance_period | 45/92 (49%) | 17% | 30 |
| 8 | notice/html | scope_summary | 59/92 (64%) | 33% | 28 |
| 9 | notice/html | unified_qualification | 43/92 (47%) | 17% | 28 |
| 10 | bid_instructions | performance_period | 26/41 (63%) | 0% | 26 |
| 11 | notice | wto_covered | 27/27 (100%) | 8% | 25 |
| 12 | spec | performance_period | 24/42 (57%) | 0% | 24 |
| 13 | notice | contracting_officer | 27/27 (100%) | 17% | 22 |
| 14 | notice | unified_qualification | 27/27 (100%) | 17% | 22 |
| 15 | notice | item_category | 27/27 (100%) | 25% | 20 |
| 16 | notice | award_method | 22/27 (81%) | 8% | 20 |
| 17 | tender_page/html | performance_bond | 21/21 (100%) | 8% | 19 |
| 18 | tender_page/html | wto_covered | 21/21 (100%) | 8% | 19 |
| 19 | bid_instructions | procurement_type | 19/41 (46%) | 0% | 19 |
| 20 | bid_instructions | tax_basis | 19/41 (46%) | 0% | 19 |
| 21 | bid_instructions | scope_summary | 39/41 (95%) | 50% | 18 |
| 22 | tender_page/html | submission_modes | 20/21 (95%) | 8% | 18 |
| 23 | spec | title | 18/42 (43%) | 0% | 18 |
| 24 | tender_page/html | contracting_officer | 21/21 (100%) | 17% | 18 |
| 25 | tender_page/html | issuer_org | 21/21 (100%) | 17% | 18 |
| 26 | tender_page/html | language_currency | 21/21 (100%) | 17% | 18 |
| 27 | tender_page/html | notice_date | 21/21 (100%) | 17% | 18 |
| 28 | tender_page/html | unified_qualification | 21/21 (100%) | 17% | 18 |
| 29 | tender_page/html | award_method | 19/21 (90%) | 8% | 17 |
| 30 | tender_page/html | bid_bond | 19/21 (90%) | 8% | 17 |

### What the Not found documents say about the field (rules only)

Counted by code over each document's sentences. `no mention` means neither the field's cues (fields.py) nor the extra words in eval/coverage_all.py ALSO occur, so the field is probably truly absent. The other buckets mean the words are there and the rules gave nothing, which is not proof the value is there.

| # | doc type | field | not found | cue at a heading | cue in body only | other word only | no mention | hit on an OCR page | examples (doc:sentence, bucket) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | notice/html | item_category | 64 | 0 | 0 | 4 | 60 | 0 | 41b53faa:h_s18 (other_word), 4a61127f:h_s18 (other_word) |
| 2 | notice/html | contact | 51 | 19 | 5 | 23 | 4 | 0 | 29367ecd:h_s21 (other_word), 389a7520:h_s22 (other_word) |
| 3 | notice/html | language_currency | 51 | 0 | 0 | 7 | 44 | 0 | 09b6b67b:h_s40 (other_word), 389a7520:h_s73 (other_word) |
| 4 | bid_instructions | performance_bond | 34 | 10 | 1 | 0 | 23 | 0 | c8448fb9:p2_s20 (heading), 070b894e:p3_s26 (heading) |
| 5 | notice/html | award_method | 39 | 21 | 0 | 0 | 18 | 0 | 0107de41:h_s96 (heading), 1b38eb87:h_s108 (heading) |
| 6 | bid_instructions | language_currency | 30 | 0 | 0 | 8 | 22 | 0 | 01e953d8:p3_s32 (other_word), cca048bc:p2_s19 (other_word) |
| 7 | notice/html | performance_period | 45 | 14 | 1 | 0 | 30 | 0 | 1b38eb87:h_s30 (heading), 2fa0d5a4:h_s31 (heading) |
| 8 | notice/html | scope_summary | 59 | 10 | 1 | 8 | 40 | 0 | 2edf2494:h_s12 (heading), 389a7520:h_s27 (heading) |
| 9 | notice/html | unified_qualification | 43 | 25 | 7 | 0 | 11 | 0 | 0107de41:h_s50 (heading), 08558fc7:h_s38 (heading) |
| 10 | bid_instructions | performance_period | 26 | 14 | 1 | 0 | 11 | 0 | 081d2756:p1_s20 (heading), 74aed2a5:p3_s2 (heading) |
| 11 | notice | wto_covered | 27 | 1 | 0 | 0 | 26 | 0 | 2f2f5bd3:p3_s27 (heading), 01204a43:- (none) |
| 12 | spec | performance_period | 24 | 10 | 1 | 2 | 11 | 1 | 22e6f85e:p2_s6 (heading), 6af28f88:p2_s14 (heading) |
| 13 | notice | contracting_officer | 27 | 0 | 0 | 26 | 1 | 0 | 2f2f5bd3:p1_s4 (other_word), 01204a43:p1_s3 (other_word) |
| 14 | notice | unified_qualification | 27 | 2 | 0 | 6 | 19 | 0 | 4397a109:p1_s21 (other_word), 5f565582:p1_s20 (other_word) |
| 15 | notice | item_category | 27 | 0 | 0 | 6 | 21 | 0 | 01204a43:p1_s19 (other_word), 314ec6bd:p2_s14 (other_word) |
| 16 | notice | award_method | 22 | 4 | 0 | 6 | 12 | 0 | 2f2f5bd3:p2_s10 (other_word), 7887110a:p4_s6 (other_word) |
| 17 | tender_page/html | performance_bond | 21 | 3 | 0 | 0 | 18 | 0 | 5d76c6a0:h_s43 (heading), 65c79a8b:h_s124 (heading) |
| 18 | tender_page/html | wto_covered | 21 | 0 | 0 | 0 | 21 | 0 | 04a141d5:- (none), 07f44fd3:- (none) |
| 19 | bid_instructions | procurement_type | 19 | 13 | 3 | 1 | 2 | 1 | 081d2756:p1_s22 (heading), 2baf6023:p4_s7 (heading) |
| 20 | bid_instructions | tax_basis | 19 | 3 | 0 | 0 | 16 | 1 | e5602807:p1_s13 (heading), 63a52ed6:p3_s5 (heading) |
| 21 | bid_instructions | scope_summary | 39 | 32 | 3 | 0 | 4 | 1 | 01e953d8:p1_s4 (heading), 4a654d88:p1_s6 (heading) |
| 22 | tender_page/html | submission_modes | 20 | 7 | 0 | 0 | 13 | 0 | 04a141d5:h_s14 (heading), 07f44fd3:h_s30 (heading) |
| 23 | spec | title | 18 | 7 | 0 | 7 | 4 | 0 | 12f50d06:p2_s5 (other_word), 1d5b1d3c:p1_s8 (other_word) |
| 24 | tender_page/html | contracting_officer | 21 | 0 | 0 | 3 | 18 | 0 | 5d76c6a0:h_s48 (other_word), 65c79a8b:h_s16 (other_word) |
| 25 | tender_page/html | issuer_org | 21 | 0 | 0 | 0 | 21 | 0 | 04a141d5:- (none), 07f44fd3:- (none) |
| 26 | tender_page/html | language_currency | 21 | 0 | 0 | 0 | 21 | 0 | 04a141d5:- (none), 07f44fd3:- (none) |
| 27 | tender_page/html | notice_date | 21 | 0 | 0 | 0 | 21 | 0 | 04a141d5:- (none), 07f44fd3:- (none) |
| 28 | tender_page/html | unified_qualification | 21 | 0 | 0 | 4 | 17 | 0 | 49f6c5dc:h_s38 (other_word), 5d76c6a0:h_s22 (other_word) |
| 29 | tender_page/html | award_method | 19 | 1 | 0 | 1 | 17 | 0 | 27a247ae:h_s39 (other_word), 65c79a8b:h_s115 (heading) |
| 30 | tender_page/html | bid_bond | 19 | 2 | 0 | 0 | 17 | 0 | 07f44fd3:h_s36 (heading), 65c79a8b:h_s124 (heading) |

### Rules only, by organization

| # | organization | field | not found | dev 15 rate | documents above the dev rate |
|---|---|---|---|---|---|
| 1 | 八王子市 (bid_instructions) | language_currency | 12/12 (100%) | 0% | 12 |
| 2 | 八王子市 (bid_instructions) | performance_bond | 12/12 (100%) | 0% | 12 |
| 3 | 八王子市 (bid_instructions) | performance_period | 9/12 (75%) | 0% | 9 |
| 4 | 郡山市 (notice) | award_method | 9/9 (100%) | 8% | 8 |
| 5 | 郡山市 (notice) | wto_covered | 9/9 (100%) | 8% | 8 |
| 6 | デジタル庁 (bid_instructions) | performance_bond | 8/8 (100%) | 0% | 8 |
| 7 | デジタル庁 (bid_instructions) | procurement_type | 8/8 (100%) | 0% | 8 |
| 8 | デジタル庁 (notice/html) | procurement_type | 8/16 (50%) | 0% | 8 |
| 9 | デジタル庁 (notice/html) | tax_basis | 8/16 (50%) | 0% | 8 |
| 10 | 郡山市 (tender_page/html) | tax_basis | 8/8 (100%) | 0% | 8 |
| 11 | 郡山市 (notice) | contact | 9/9 (100%) | 17% | 8 |
| 12 | 郡山市 (notice) | contracting_officer | 9/9 (100%) | 17% | 8 |
| 13 | 郡山市 (notice) | unified_qualification | 9/9 (100%) | 17% | 8 |
| 14 | 郡山市 (tender_page/html) | award_method | 8/8 (100%) | 8% | 7 |
| 15 | 郡山市 (tender_page/html) | bid_bond | 8/8 (100%) | 8% | 7 |
| 16 | 郡山市 (tender_page/html) | performance_bond | 8/8 (100%) | 8% | 7 |
| 17 | 郡山市 (tender_page/html) | submission_modes | 8/8 (100%) | 8% | 7 |
| 18 | 郡山市 (tender_page/html) | wto_covered | 8/8 (100%) | 8% | 7 |
| 19 | デジタル庁 (bid_instructions) | language_currency | 7/8 (88%) | 0% | 7 |
| 20 | デジタル庁 (bid_instructions) | performance_period | 7/8 (88%) | 0% | 7 |
| 21 | デジタル庁 (bid_instructions) | tax_basis | 7/8 (88%) | 0% | 7 |
| 22 | デジタル庁 (notice/html) | item_category | 11/16 (69%) | 25% | 7 |
| 23 | 八王子市 (bid_instructions) | tax_basis | 7/12 (58%) | 0% | 7 |
| 24 | 和歌山県 (notice/html) | tax_basis | 7/7 (100%) | 0% | 7 |
| 25 | 郡山市 (notice) | item_category | 9/9 (100%) | 25% | 7 |
| 26 | デジタル庁 (notice/html) | award_method | 8/16 (50%) | 8% | 7 |
| 27 | デジタル庁 (notice/html) | bid_bond | 8/16 (50%) | 8% | 7 |
| 28 | デジタル庁 (notice/html) | performance_bond | 8/16 (50%) | 8% | 7 |
| 29 | デジタル庁 (notice/html) | wto_covered | 8/16 (50%) | 8% | 7 |
| 30 | 国土交通省 (notice/html) | contact | 8/8 (100%) | 17% | 7 |
| 31 | 国土交通省 (notice/html) | language_currency | 8/8 (100%) | 17% | 7 |
| 32 | 財務省 (notice/html) | performance_period | 8/8 (100%) | 17% | 7 |
| 33 | 郡山市 (tender_page/html) | contracting_officer | 8/8 (100%) | 17% | 7 |
| 34 | 郡山市 (tender_page/html) | issuer_org | 8/8 (100%) | 17% | 7 |
| 35 | 郡山市 (tender_page/html) | language_currency | 8/8 (100%) | 17% | 7 |
| 36 | 郡山市 (tender_page/html) | notice_date | 8/8 (100%) | 17% | 7 |
| 37 | 郡山市 (tender_page/html) | performance_period | 8/8 (100%) | 17% | 7 |
| 38 | 郡山市 (tender_page/html) | unified_qualification | 8/8 (100%) | 17% | 7 |
| 39 | 和歌山県 (notice/html) | award_method | 7/7 (100%) | 8% | 6 |
| 40 | 和歌山県 (notice/html) | bid_bond | 7/7 (100%) | 8% | 6 |

### Hybrid train sample, by doc type

| # | doc type | field | not found | dev 15 rate | documents above the dev rate |
|---|---|---|---|---|---|
| 1 | bid_instructions | performance_bond | 12/12 (100%) | 0% | 12 |
| 2 | bid_instructions | language_currency | 11/12 (92%) | 0% | 11 |
| 3 | notice/html | contact | 11/16 (69%) | 17% | 8 |
| 4 | notice/html | language_currency | 11/16 (69%) | 17% | 8 |
| 5 | bid_instructions | deadlines | 8/12 (67%) | 0% | 8 |
| 6 | bid_instructions | tax_basis | 8/12 (67%) | 0% | 8 |
| 7 | notice | performance_bond | 8/8 (100%) | 8% | 7 |
| 8 | notice | wto_covered | 8/8 (100%) | 8% | 7 |
| 9 | bid_instructions | performance_period | 7/12 (58%) | 0% | 7 |
| 10 | bid_instructions | procurement_type | 7/12 (58%) | 0% | 7 |
| 11 | bid_instructions | title | 7/12 (58%) | 0% | 7 |
| 12 | notice/html | item_category | 11/16 (69%) | 25% | 7 |
| 13 | notice | unified_qualification | 8/8 (100%) | 17% | 7 |
| 14 | notice/html | award_method | 8/16 (50%) | 8% | 7 |
| 15 | notice/html | performance_period | 8/16 (50%) | 8% | 7 |
| 16 | notice | item_category | 8/8 (100%) | 25% | 6 |
| 17 | notice | contact | 7/8 (88%) | 17% | 6 |
| 18 | notice | contracting_officer | 7/8 (88%) | 17% | 6 |
| 19 | notice | award_method | 6/8 (75%) | 8% | 5 |
| 20 | notice | bid_bond | 6/8 (75%) | 8% | 5 |
| 21 | bid_instructions | issuer_org | 11/12 (92%) | 50% | 5 |
| 22 | bid_instructions | scope_summary | 11/12 (92%) | 50% | 5 |
| 23 | notice | language_currency | 6/8 (75%) | 17% | 5 |
| 24 | notice | title | 5/8 (62%) | 8% | 4 |
| 25 | bid_instructions | eligibility | 4/12 (33%) | 0% | 4 |
| 26 | notice | spec_access | 8/8 (100%) | 50% | 4 |
| 27 | spec | performance_period | 4/10 (40%) | 0% | 4 |
| 28 | notice | performance_period | 4/8 (50%) | 8% | 3 |
| 29 | notice | scope_summary | 6/8 (75%) | 33% | 3 |
| 30 | notice | submission_modes | 4/8 (50%) | 8% | 3 |

## Per doc type x field, rules only (shares, Verified/Needs review/Not found)

### bid_instructions: 41 documents, against 2 dev documents of type bid_instructions

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 63/0/37 | 100/0/0 |
| issuer_org | 17/5/78 | 50/0/50 |
| contracting_officer | 2/0/98 | 0/0/100 |
| procurement_type | 0/54/46 | 0/100/0 |
| award_method | 5/0/95 | 0/0/100 |
| scope_summary | 0/0/95 | 0/0/50 |
| performance_period | 29/7/63 | 100/0/0 |
| delivery_deadline | 2/0/98 | 0/0/100 |
| delivery_location | 0/0/95 | 0/0/100 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 10/0/90 | 0/0/100 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 32/5/63 | 50/0/50 |
| bid_bond | 7/0/93 | 0/0/100 |
| performance_bond | 17/0/83 | 100/0/0 |
| tax_basis | 24/29/46 | 100/0/0 |
| language_currency | 27/0/73 | 50/50/0 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 32/0/68 | 50/0/50 |
| wto_covered | 0/0/100 | 0/0/100 |
| spec_access | 0/0/98 | 0/0/100 |

### notice: 27 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 44/0/56 | 67/25/8 |
| issuer_org | 81/0/19 | 0/83/17 |
| contracting_officer | 0/0/100 | 83/0/17 |
| notice_date | 93/0/7 | 83/0/17 |
| procurement_type | 59/19/22 | 83/17/0 |
| award_method | 19/0/81 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 0/0/81 | 0/0/33 |
| performance_period | 59/11/30 | 33/8/17 |
| delivery_deadline | 4/0/96 | 0/0/100 |
| delivery_location | 0/0/96 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 30/0/70 | 92/0/8 |
| bid_bond | 37/0/63 | 92/0/8 |
| performance_bond | 33/0/67 | 92/0/8 |
| tax_basis | 19/52/30 | 0/100/0 |
| language_currency | 37/0/63 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 15/7/78 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/96 | 33/0/50 |

### notice/html: 92 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 53/35/12 | 67/25/8 |
| issuer_org | 0/89/11 | 0/83/17 |
| contracting_officer | 73/0/27 | 83/0/17 |
| notice_date | 84/0/16 | 83/0/17 |
| procurement_type | 80/11/9 | 83/17/0 |
| award_method | 49/9/42 | 67/25/8 |
| item_category | 30/0/70 | 75/0/25 |
| scope_summary | 0/0/64 | 0/0/33 |
| performance_period | 33/3/49 | 33/8/17 |
| delivery_deadline | 8/0/90 | 0/0/100 |
| delivery_location | 0/0/55 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 49/4/47 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 70/1/29 | 92/0/8 |
| bid_bond | 66/0/34 | 92/0/8 |
| performance_bond | 66/0/34 | 92/0/8 |
| tax_basis | 0/75/25 | 0/100/0 |
| language_currency | 39/5/55 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 37/8/55 | 83/0/17 |
| wto_covered | 80/0/20 | 92/0/8 |
| spec_access | 9/0/74 | 33/0/50 |

### spec: 42 documents, against 1 dev documents of type spec

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 55/2/43 | 100/0/0 |
| issuer_org | 10/5/86 | 0/0/100 |
| scope_summary | 0/0/100 | 0/0/100 |
| performance_period | 43/0/57 | 100/0/0 |
| delivery_deadline | 5/0/95 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |

### tender_page/html: 21 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 48/0/52 | 67/25/8 |
| issuer_org | 0/0/100 | 0/83/17 |
| contracting_officer | 0/0/100 | 83/0/17 |
| notice_date | 0/0/100 | 83/0/17 |
| procurement_type | 14/43/43 | 83/17/0 |
| award_method | 10/0/90 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 0/0/100 | 0/0/33 |
| performance_period | 19/5/76 | 33/8/17 |
| delivery_deadline | 5/0/95 | 0/0/100 |
| delivery_location | 0/0/95 | 0/0/58 |
| eligibility | 0/0/100 | 0/0/100 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 0/0/100 | 0/0/100 |
| submission_modes | 5/0/95 | 92/0/8 |
| bid_bond | 10/0/90 | 92/0/8 |
| performance_bond | 0/0/100 | 92/0/8 |
| tax_basis | 10/10/81 | 0/100/0 |
| language_currency | 0/0/100 | 67/17/17 |
| required_documents | 0/0/100 | 0/0/100 |
| contact | 43/10/48 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

## Per doc type x field, hybrid train sample

### bid_instructions: 12 documents, against 2 dev documents of type bid_instructions

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 42/0/58 | 100/0/0 |
| issuer_org | 0/8/92 | 50/0/50 |
| contracting_officer | 0/0/100 | 0/0/100 |
| procurement_type | 0/42/58 | 0/100/0 |
| award_method | 0/0/100 | 0/0/100 |
| scope_summary | 0/0/92 | 0/0/50 |
| performance_period | 17/25/58 | 100/0/0 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |
| eligibility | 58/8/33 | 100/0/0 |
| unified_qualification | 8/0/92 | 0/0/100 |
| deadlines | 33/0/67 | 50/50/0 |
| submission_modes | 33/0/67 | 50/0/50 |
| bid_bond | 0/0/100 | 0/0/100 |
| performance_bond | 0/0/100 | 100/0/0 |
| tax_basis | 8/25/67 | 100/0/0 |
| language_currency | 8/0/92 | 50/50/0 |
| required_documents | 50/25/25 | 50/50/0 |
| contact | 25/0/75 | 50/0/50 |
| wto_covered | 0/0/100 | 0/0/100 |
| spec_access | 0/0/100 | 0/0/100 |

### notice: 8 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 25/12/62 | 67/25/8 |
| issuer_org | 75/0/25 | 0/83/17 |
| contracting_officer | 12/0/88 | 83/0/17 |
| notice_date | 75/0/25 | 83/0/17 |
| procurement_type | 62/0/38 | 83/17/0 |
| award_method | 25/0/75 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 12/0/75 | 0/0/33 |
| performance_period | 25/25/50 | 42/8/8 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/58 |
| eligibility | 75/0/25 | 83/8/8 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 75/0/25 | 83/0/17 |
| submission_modes | 50/0/50 | 92/0/8 |
| bid_bond | 25/0/75 | 92/0/8 |
| performance_bond | 0/0/100 | 92/0/8 |
| tax_basis | 50/25/25 | 0/100/0 |
| language_currency | 25/0/75 | 67/17/17 |
| required_documents | 12/75/12 | 0/100/0 |
| contact | 12/0/88 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

### notice/html: 16 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 62/38/0 | 67/25/8 |
| issuer_org | 0/100/0 | 0/83/17 |
| contracting_officer | 100/0/0 | 83/0/17 |
| notice_date | 94/0/6 | 83/0/17 |
| procurement_type | 94/0/6 | 83/17/0 |
| award_method | 44/6/50 | 67/25/8 |
| item_category | 31/0/69 | 75/0/25 |
| scope_summary | 0/0/56 | 0/0/33 |
| performance_period | 31/0/50 | 42/8/8 |
| delivery_deadline | 12/0/88 | 0/0/100 |
| delivery_location | 0/0/56 | 0/0/58 |
| eligibility | 81/12/6 | 83/8/8 |
| unified_qualification | 56/6/38 | 83/0/17 |
| deadlines | 88/0/12 | 83/0/17 |
| submission_modes | 69/0/31 | 92/0/8 |
| bid_bond | 62/0/38 | 92/0/8 |
| performance_bond | 62/0/38 | 92/0/8 |
| tax_basis | 0/81/19 | 0/100/0 |
| language_currency | 31/0/69 | 67/17/17 |
| required_documents | 19/81/0 | 0/100/0 |
| contact | 25/6/69 | 83/0/17 |
| wto_covered | 94/0/6 | 92/0/8 |
| spec_access | 0/0/75 | 33/0/50 |

### spec: 10 documents, against 1 dev documents of type spec

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 60/10/30 | 100/0/0 |
| issuer_org | 10/10/80 | 0/0/100 |
| scope_summary | 10/0/90 | 0/0/100 |
| performance_period | 50/10/40 | 100/0/0 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/100 |

### tender_page/html: 1 documents, against 12 dev documents of type notice

| field | these: V/R/N % | dev 15: V/R/N % |
|---|---|---|
| title | 0/0/100 | 67/25/8 |
| issuer_org | 0/0/100 | 0/83/17 |
| contracting_officer | 0/0/100 | 83/0/17 |
| notice_date | 0/0/100 | 83/0/17 |
| procurement_type | 0/100/0 | 83/17/0 |
| award_method | 0/0/100 | 67/25/8 |
| item_category | 0/0/100 | 75/0/25 |
| scope_summary | 0/0/100 | 0/0/33 |
| performance_period | 0/0/100 | 42/8/8 |
| delivery_deadline | 0/0/100 | 0/0/100 |
| delivery_location | 0/0/100 | 0/0/58 |
| eligibility | 0/0/100 | 83/8/8 |
| unified_qualification | 0/0/100 | 83/0/17 |
| deadlines | 0/0/100 | 83/0/17 |
| submission_modes | 0/0/100 | 92/0/8 |
| bid_bond | 0/0/100 | 92/0/8 |
| performance_bond | 0/0/100 | 92/0/8 |
| tax_basis | 0/0/100 | 0/100/0 |
| language_currency | 0/0/100 | 67/17/17 |
| required_documents | 0/100/0 | 0/100/0 |
| contact | 0/0/100 | 83/0/17 |
| wto_covered | 0/0/100 | 92/0/8 |
| spec_access | 0/0/100 | 33/0/50 |

## Per organization x doc type x field, rules only

Cell: verified/needs review/not found/see other document, as document counts. `-`: the field does not apply to the type. All non-test documents, the 15 dev ones included.

| organization | doc type | docs | title | issuer_org | contracting_officer | notice_date | procurement_type | award_method | item_category | scope_summary | performance_period | delivery_deadline | delivery_location | eligibility | unified_qualification | deadlines | submission_modes | bid_bond | performance_bond | tax_basis | language_currency | required_documents | contact | wto_covered | spec_access |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| こども家庭庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| サイバー通信情報監理委員会 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| デジタル庁 | bid_instructions | 8 | 6/0/2/0 | 0/1/7/0 | 1/0/7/0 | - | 0/0/8/0 | 0/0/8/0 | - | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 4/0/4/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/1/7/0 | 1/0/7/0 | 0/0/8/0 | 6/0/2/0 | 0/0/8/0 | 0/0/8/0 |
| デジタル庁 | notice/html | 16 | 13/3/0/0 | 0/16/0/0 | 16/0/0/0 | 16/0/0/0 | 8/0/8/0 | 4/4/8/0 | 5/0/11/0 | 0/0/11/5 | 13/0/1/2 | 0/0/15/1 | 0/0/11/5 | 0/0/16/0 | 13/0/3/0 | 0/0/16/0 | 9/0/7/0 | 8/0/8/0 | 8/0/8/0 | 0/8/8/0 | 8/2/6/0 | 0/0/16/0 | 9/4/3/0 | 8/0/8/0 | 4/0/12/0 |
| デジタル庁 | spec | 8 | 3/0/5/0 | 0/2/6/0 | - | - | - | - | - | 0/0/8/0 | 4/0/4/0 | 0/0/8/0 | 0/0/8/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 人事院 | notice/html | 2 | 0/2/0/0 | 0/2/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 1/0/1/0 | 0/0/2/0 | 0/0/0/2 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 |
| 個人情報保護委員会 | notice/html | 4 | 4/0/0/0 | 0/4/0/0 | 4/0/0/0 | 4/0/0/0 | 4/0/0/0 | 4/0/0/0 | 2/0/2/0 | 0/0/0/4 | 2/0/0/2 | 0/0/4/0 | 0/0/0/4 | 0/0/4/0 | 4/0/0/0 | 0/0/4/0 | 4/0/0/0 | 4/0/0/0 | 4/0/0/0 | 0/4/0/0 | 2/0/2/0 | 0/0/4/0 | 2/0/2/0 | 4/0/0/0 | 0/0/2/2 |
| 八王子市 | bid_instructions | 12 | 7/0/5/0 | 0/0/12/0 | 0/0/12/0 | - | 0/8/4/0 | 0/0/12/0 | - | 0/0/12/0 | 3/0/9/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 0/0/12/0 | 5/0/7/0 | 0/0/12/0 | 0/0/12/0 | 3/2/7/0 | 0/0/12/0 | 0/0/12/0 | 2/0/10/0 | 0/0/12/0 | 0/0/12/0 |
| 八王子市 | notice | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 八王子市 | notice/html | 3 | 3/0/0/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/3/0/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/1/2/0 | 0/0/3/0 | 0/0/3/0 |
| 八王子市 | spec | 5 | 3/0/2/0 | 0/0/5/0 | - | - | - | - | - | 0/0/5/0 | 1/0/4/0 | 0/0/5/0 | 0/0/5/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 公正取引委員会 | notice/html | 1 | 0/1/0/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 |
| 内閣府 | notice/html | 8 | 5/3/0/0 | 0/8/0/0 | 6/0/2/0 | 4/0/4/0 | 8/0/0/0 | 4/3/1/0 | 4/0/4/0 | 0/0/1/7 | 1/3/0/4 | 0/0/8/0 | 0/0/0/8 | 0/0/8/0 | 8/0/0/0 | 0/0/8/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 0/7/1/0 | 7/0/1/0 | 0/0/8/0 | 4/0/4/0 | 8/0/0/0 | 3/0/2/3 |
| 厚生労働省 | notice/html | 8 | 7/0/1/0 | 0/8/0/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 7/1/0/0 | 7/0/1/0 | 0/0/4/4 | 7/0/1/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 4/0/4/0 | 0/0/8/0 | 4/0/4/0 | 8/0/0/0 | 8/0/0/0 | 0/8/0/0 | 4/4/0/0 | 0/0/8/0 | 7/1/0/0 | 8/0/0/0 | 0/0/8/0 |
| 和歌山県 | bid_instructions | 8 | 6/0/2/0 | 2/0/6/0 | 0/0/8/0 | - | 0/7/1/0 | 0/0/8/0 | - | 0/0/7/1 | 6/0/2/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 5/0/3/0 | 1/0/7/0 | 7/0/1/0 | 5/2/1/0 | 4/1/3/0 | 0/0/8/0 | 4/0/4/0 | 0/0/8/0 | 0/0/8/0 |
| 和歌山県 | notice | 1 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/0/1 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 和歌山県 | notice/html | 8 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 2/6/0/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/1/7/0 | 0/0/8/0 | 0/0/8/0 | 3/0/5/0 | 0/0/8/0 | 0/0/8/0 |
| 和歌山県 | spec | 8 | 6/0/2/0 | 0/0/8/0 | - | - | - | - | - | 0/0/8/0 | 7/0/1/0 | 0/0/8/0 | 0/0/8/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 国土交通省 | notice/html | 8 | 0/8/0/0 | 0/8/0/0 | 8/0/0/0 | 7/0/1/0 | 8/0/0/0 | 8/0/0/0 | 0/0/8/0 | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 0/0/4/4 | 0/0/8/0 | 0/3/5/0 | 0/0/8/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 0/8/0/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 8/0/0/0 | 0/0/8/0 |
| 奈良市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 |
| 奈良市 | notice | 5 | 0/0/5/0 | 4/0/1/0 | 0/0/5/0 | 4/0/1/0 | 5/0/0/0 | 3/0/2/0 | 0/0/5/0 | 0/0/5/0 | 0/3/2/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 1/1/3/0 | 0/0/5/0 | 0/0/5/0 | 2/0/3/0 | 0/0/5/0 | 0/0/5/0 |
| 奈良市 | spec | 5 | 3/0/2/0 | 0/0/5/0 | - | - | - | - | - | 0/0/5/0 | 3/0/2/0 | 0/0/5/0 | 0/0/5/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 奈良市 | tender_page/html | 5 | 2/0/3/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/3/2/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/1/4/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 1/0/4/0 | 0/0/5/0 | 0/0/5/0 | 1/0/4/0 | 0/0/5/0 | 0/0/5/0 | 2/1/2/0 | 0/0/5/0 | 0/0/5/0 |
| 富山市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 |
| 川口市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 川口市 | spec | 1 | 1/0/0/0 | 0/0/1/0 | - | - | - | - | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 復興庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/0/1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| 新潟県 | bid_instructions | 2 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | - | 0/0/2/0 | 2/0/0/0 | - | 0/0/1/1 | 0/0/2/0 | 1/0/1/0 | 0/0/0/2 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 2/0/0/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/1/1 |
| 新潟県 | notice | 3 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | 3/0/0/0 | 0/1/2/0 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 1/0/2/0 | 0/0/2/1 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 1/2/0/0 | 0/0/3/0 | 0/0/3/0 | 1/2/0/0 | 0/0/3/0 | 0/0/3/0 |
| 新潟県 | spec | 3 | 0/0/3/0 | 0/0/3/0 | - | - | - | - | - | 0/0/3/0 | 0/0/3/0 | 1/0/2/0 | 0/0/3/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 新潟県 | tender_page/html | 3 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/1/2/0 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | 1/0/2/0 | 1/0/2/0 | 0/0/2/1 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 1/2/0/0 | 0/0/3/0 | 0/0/3/0 | 0/1/2/0 | 0/0/3/0 | 0/0/3/0 |
| 旭川市 | bid_instructions | 6 | 5/0/1/0 | 6/0/0/0 | 0/0/6/0 | - | 0/6/0/0 | 0/0/6/0 | - | 0/0/6/0 | 3/0/3/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 2/0/4/0 | 3/3/0/0 | 6/0/0/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 |
| 旭川市 | notice | 6 | 5/0/1/0 | 6/0/0/0 | 0/0/6/0 | 6/0/0/0 | 1/4/1/0 | 0/0/6/0 | 0/0/6/0 | 0/0/4/2 | 4/0/2/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 0/0/6/0 | 2/0/4/0 | 0/0/6/0 | 3/0/3/0 | 0/2/4/0 | 5/0/1/0 | 0/0/6/0 | 1/0/5/0 | 0/0/6/0 | 0/0/5/1 |
| 旭川市 | spec | 7 | 5/1/1/0 | 3/0/4/0 | - | - | - | - | - | 0/0/7/0 | 2/0/5/0 | 1/0/6/0 | 0/0/7/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 旭川市 | tender_page/html | 5 | 5/0/0/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 2/3/0/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 3/0/2/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 0/0/5/0 | 5/0/0/0 | 0/0/5/0 | 0/0/5/0 |
| 横須賀市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 横須賀市 | spec | 1 | 1/0/0/0 | 0/0/1/0 | - | - | - | - | - | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 法務省 | notice/html | 8 | 4/4/0/0 | 0/7/1/0 | 6/0/2/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 7/0/1/0 | 0/0/8/0 | 1/0/4/3 | 0/0/7/1 | 0/0/7/1 | 0/0/8/0 | 6/0/2/0 | 0/0/8/0 | 7/1/0/0 | 7/0/1/0 | 7/0/1/0 | 0/8/0/0 | 8/0/0/0 | 0/0/8/0 | 7/0/1/0 | 8/0/0/0 | 4/0/4/0 |
| 消費者庁 | notice/html | 2 | 2/0/0/0 | 0/2/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 0/0/2/0 | 0/0/0/2 | 2/0/0/0 | 0/0/2/0 | 0/0/0/2 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 0/0/0/2 |
| 環境省 | notice/html | 8 | 7/1/0/0 | 0/8/0/0 | 7/0/1/0 | 8/0/0/0 | 8/0/0/0 | 3/0/5/0 | 5/0/3/0 | 0/0/1/7 | 1/1/6/0 | 6/0/2/0 | 0/0/0/8 | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 0/8/0/0 | 8/0/0/0 | 0/0/8/0 | 4/0/4/0 | 8/0/0/0 | 0/0/1/7 |
| 総務省 | notice/html | 8 | 1/4/3/0 | 0/8/0/0 | 7/0/1/0 | 8/0/0/0 | 8/0/0/0 | 2/0/6/0 | 1/0/7/0 | 0/0/7/1 | 0/0/3/5 | 0/0/8/0 | 0/0/0/8 | 0/0/8/0 | 1/0/7/0 | 0/0/8/0 | 8/0/0/0 | 6/0/2/0 | 6/0/2/0 | 0/8/0/0 | 1/0/7/0 | 0/0/8/0 | 1/0/7/0 | 8/0/0/0 | 1/0/7/0 |
| 衆議院 | notice/html | 2 | 2/0/0/0 | 0/2/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/0/2 | 0/0/0/2 | 0/0/2/0 | 0/0/0/2 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 |
| 財務省 | notice/html | 8 | 1/7/0/0 | 0/8/0/0 | 8/0/0/0 | 8/0/0/0 | 8/0/0/0 | 3/0/5/0 | 2/0/6/0 | 0/0/6/2 | 0/0/8/0 | 0/0/8/0 | 0/0/7/1 | 0/0/8/0 | 3/1/4/0 | 0/0/8/0 | 2/0/6/0 | 2/0/6/0 | 2/0/6/0 | 0/8/0/0 | 1/1/6/0 | 0/0/8/0 | 2/0/6/0 | 8/0/0/0 | 0/0/8/0 |
| 農林水産省 | notice/html | 7 | 5/2/0/0 | 0/7/0/0 | 3/0/4/0 | 6/0/1/0 | 4/3/0/0 | 6/1/0/0 | 1/0/6/0 | 0/0/2/5 | 4/0/3/0 | 0/0/7/0 | 0/0/4/3 | 0/0/7/0 | 6/0/1/0 | 0/0/7/0 | 7/0/0/0 | 7/0/0/0 | 7/0/0/0 | 0/6/1/0 | 2/0/5/0 | 0/0/7/0 | 1/0/6/0 | 7/0/0/0 | 0/0/3/4 |
| 郡山市 | bid_instructions | 3 | 2/0/1/0 | 0/1/2/0 | 0/0/3/0 | - | 0/3/0/0 | 0/0/3/0 | - | 0/0/2/1 | 1/2/0/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 0/2/1/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 |
| 郡山市 | notice | 9 | 5/0/4/0 | 9/0/0/0 | 0/0/9/0 | 9/0/0/0 | 9/0/0/0 | 0/0/9/0 | 0/0/9/0 | 0/0/7/2 | 9/0/0/0 | 0/0/9/0 | 0/0/9/0 | 0/0/9/0 | 0/0/9/0 | 0/0/9/0 | 3/0/6/0 | 5/0/4/0 | 5/0/4/0 | 1/8/0/0 | 4/0/5/0 | 0/0/9/0 | 0/0/9/0 | 0/0/9/0 | 0/0/9/0 |
| 郡山市 | spec | 5 | 2/0/3/0 | 1/0/4/0 | - | - | - | - | - | 0/0/5/0 | 1/0/4/0 | 0/0/5/0 | 0/0/5/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 郡山市 | tender_page/html | 8 | 1/0/7/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 1/2/5/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 0/0/8/0 | 2/0/6/0 | 0/0/8/0 | 0/0/8/0 |
| 金沢市 | notice | 2 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 |

## Per organization x doc type x field, hybrid train sample

| organization | doc type | docs | title | issuer_org | contracting_officer | notice_date | procurement_type | award_method | item_category | scope_summary | performance_period | delivery_deadline | delivery_location | eligibility | unified_qualification | deadlines | submission_modes | bid_bond | performance_bond | tax_basis | language_currency | required_documents | contact | wto_covered | spec_access |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| こども家庭庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| サイバー通信情報監理委員会 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| デジタル庁 | bid_instructions | 2 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | - | 0/0/2/0 | 0/0/2/0 | - | 0/0/2/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 1/0/1/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/1/1/0 | 0/0/2/0 | 0/2/0/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 |
| デジタル庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 |
| デジタル庁 | spec | 2 | 1/1/0/0 | 0/1/1/0 | - | - | - | - | - | 1/0/1/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 人事院 | notice/html | 1 | 0/1/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/0/1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 |
| 個人情報保護委員会 | notice/html | 2 | 2/0/0/0 | 0/2/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 1/0/1/0 | 0/0/0/2 | 1/0/0/1 | 0/0/2/0 | 0/0/0/2 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 1/0/1/0 | 0/2/0/0 | 1/0/1/0 | 2/0/0/0 | 0/0/1/1 |
| 八王子市 | bid_instructions | 3 | 2/0/1/0 | 0/0/3/0 | 0/0/3/0 | - | 0/2/1/0 | 0/0/3/0 | - | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 |
| 八王子市 | notice | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 八王子市 | spec | 2 | 1/0/1/0 | 0/0/2/0 | - | - | - | - | - | 0/0/2/0 | 0/1/1/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 公正取引委員会 | notice/html | 1 | 0/1/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/1/0/0 | 0/1/0/0 | 1/0/0/0 | 0/0/1/0 |
| 国土交通省 | notice/html | 2 | 0/2/0/0 | 0/2/0/0 | 2/0/0/0 | 1/0/1/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/1/1 | 1/0/1/0 | 0/1/1/0 | 1/0/1/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 |
| 奈良市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 |
| 奈良市 | notice | 3 | 0/1/2/0 | 2/0/1/0 | 1/0/2/0 | 2/0/1/0 | 3/0/0/0 | 2/0/1/0 | 0/0/3/0 | 1/0/2/0 | 0/2/1/0 | 0/0/3/0 | 0/0/3/0 | 2/0/1/0 | 0/0/3/0 | 3/0/0/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 | 1/1/1/0 | 0/0/3/0 | 0/3/0/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 |
| 奈良市 | spec | 2 | 2/0/0/0 | 0/0/2/0 | - | - | - | - | - | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 奈良市 | tender_page/html | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 富山市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 |
| 川口市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 川口市 | spec | 1 | 1/0/0/0 | 0/0/1/0 | - | - | - | - | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 復興庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/0/1 | 0/0/1/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 |
| 横須賀市 | bid_instructions | 1 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | - | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | 0/0/1/0 |
| 横須賀市 | spec | 1 | 1/0/0/0 | 0/0/1/0 | - | - | - | - | - | 0/0/1/0 | 1/0/0/0 | 0/0/1/0 | 0/0/1/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 消費者庁 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 0/0/1/0 | 0/0/0/1 | 1/0/0/0 | 0/0/1/0 | 0/0/0/1 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 0/0/1/0 | 0/1/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/0/1 |
| 環境省 | notice/html | 2 | 2/0/0/0 | 0/2/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/0/2 | 1/0/1/0 | 1/0/1/0 | 0/0/0/2 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/2/0/0 | 2/0/0/0 | 0/2/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/0/2 |
| 衆議院 | notice/html | 1 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 | 1/0/0/0 | 0/0/0/1 | 0/0/0/1 | 0/0/1/0 | 0/0/0/1 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 0/1/0/0 | 1/0/0/0 | 1/0/0/0 | 0/0/1/0 |
| 財務省 | notice/html | 2 | 0/2/0/0 | 0/2/0/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 1/0/1/0 | 1/0/1/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 |
| 郡山市 | bid_instructions | 3 | 2/0/1/0 | 0/1/2/0 | 0/0/3/0 | - | 0/3/0/0 | 0/0/3/0 | - | 0/0/2/1 | 1/2/0/0 | 0/0/3/0 | 0/0/3/0 | 3/0/0/0 | 0/0/3/0 | 1/0/2/0 | 1/0/2/0 | 0/0/3/0 | 0/0/3/0 | 0/2/1/0 | 1/0/2/0 | 3/0/0/0 | 0/0/3/0 | 0/0/3/0 | 0/0/3/0 |
| 郡山市 | notice | 2 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/1/1 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 1/0/1/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 1/1/0/0 | 2/0/0/0 | 1/1/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 |
| 郡山市 | spec | 2 | 0/0/2/0 | 1/0/1/0 | - | - | - | - | - | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | - | - | - | - | - | - | - | - | - | - | - | - |
| 金沢市 | notice | 2 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 2/0/0/0 | 2/0/0/0 | 0/0/2/0 | 2/0/0/0 | 0/0/2/0 | 0/2/0/0 | 0/0/2/0 | 0/0/2/0 | 0/0/2/0 |

## Hybrid sample and seconds per document

47 train documents (seed 20261214), 19 organizations; model seconds per document: median 106, mean 119, max 362. Failed model calls (all 62 documents): 0. MacBook Air M4, one run; not Windows numbers.

| document | organization | type | license | pages | OCR pages | s |
|---|---|---|---|---|---|---|
| 7c76af66 | 富山市 | bid_instructions | unknown | 11 | 11 | 191 |
| 6df340ac | 八王子市 | bid_instructions | restricted | 1 | 1 | 20 |
| 12e3ac14 | 八王子市 | spec | restricted | 4 | 4 | 33 |
| d610caef | こども家庭庁 | notice/html | open | - | 0 | 120 |
| 1b38eb87 | サイバー通信情報監理委員会 | notice/html | open | - | 0 | 106 |
| 937425e4 | デジタル庁 | notice/html | open | - | 0 | 84 |
| 40e49be4 | 人事院 | notice/html | open | - | 0 | 106 |
| 568ec732 | 個人情報保護委員会 | notice/html | open | - | 0 | 91 |
| 6c1702bc | 公正取引委員会 | notice/html | open | - | 0 | 101 |
| b7283266 | 国土交通省 | notice/html | open | - | 0 | 65 |
| 80214b42 | 奈良市 | tender_page/html | restricted | - | 0 | 31 |
| 98485b73 | 川口市 | bid_instructions | unknown | 3 | 0 | 79 |
| f88c8dbe | 復興庁 | notice/html | open | - | 0 | 140 |
| ab5e74f1 | 横須賀市 | bid_instructions | restricted | 11 | 0 | 213 |
| 79db780e | 消費者庁 | notice/html | open | - | 0 | 104 |
| 92d544a7 | 環境省 | notice/html | open | - | 0 | 116 |
| 836c1996 | 衆議院 | notice/html | open | - | 0 | 137 |
| 8c37e495 | 財務省 | notice/html | open | - | 0 | 163 |
| 6bed5f04 | 郡山市 | spec | unknown | 12 | 0 | 16 |
| 6c7ed844 | 金沢市 | notice | restricted | 3 | 0 | 263 |
| faef6e6a | 奈良市 | spec | restricted | 8 | 0 | 20 |
| c8448fb9 | デジタル庁 | bid_instructions | open | 4 | 0 | 110 |
| 6df62fa3 | 郡山市 | spec | unknown | 20 | 0 | 60 |
| d360751d | 川口市 | spec | unknown | 1 | 0 | 14 |
| d97dc236 | 横須賀市 | spec | restricted | 11 | 0 | 18 |
| 2a39b2d1 | 環境省 | notice/html | open | - | 0 | 119 |
| f6d46ea3 | 財務省 | notice/html | open | - | 0 | 195 |
| 6f9dfa93 | 国土交通省 | notice/html | open | - | 0 | 163 |
| ec4355a2 | 個人情報保護委員会 | notice/html | open | - | 0 | 107 |
| 0db0e8c0 | 八王子市 | bid_instructions | restricted | 3 | 0 | 69 |
| b04d58bd | デジタル庁 | bid_instructions | open | 4 | 0 | 150 |
| fd2cdc49 | 奈良市 | bid_instructions | restricted | 6 | 0 | 188 |
| 63a52ed6 | 郡山市 | bid_instructions | unknown | 12 | 0 | 362 |
| 2fd6e787 | 八王子市 | spec | restricted | 4 | 0 | 27 |
| 45f0a917 | デジタル庁 | spec | open | 1 | 0 | 10 |
| af51a0ac | 郡山市 | bid_instructions | unknown | 12 | 0 | 331 |
| 9744e5f8 | 奈良市 | spec | restricted | 7 | 0 | 14 |
| 7677f1e5 | 八王子市 | bid_instructions | restricted | 2 | 0 | 76 |
| 756d17c8 | デジタル庁 | spec | open | 38 | 0 | 61 |
| c665449c | 郡山市 | bid_instructions | unknown | 5 | 0 | 199 |
| d43dd5c2 | 金沢市 | notice | restricted | 3 | 0 | 291 |
| 94521ecf | 奈良市 | notice | restricted | 4 | 0 | 238 |
| f5f4ea6c | 郡山市 | notice | unknown | 3 | 0 | 128 |
| c74468a3 | 八王子市 | notice | restricted | 1 | 0 | 18 |
| 314ec6bd | 奈良市 | notice | restricted | 5 | 0 | 148 |
| 356ac12b | 郡山市 | notice | unknown | 4 | 0 | 183 |
| d2d48af7 | 奈良市 | notice | restricted | 3 | 0 | 89 |

Train organizations with no notice, bid instructions or spec, so none in the sample: 松江市, 鹿児島市.
