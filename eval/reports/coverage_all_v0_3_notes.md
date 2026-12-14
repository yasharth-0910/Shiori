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
