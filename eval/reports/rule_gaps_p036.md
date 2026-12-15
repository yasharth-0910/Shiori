# Rule gaps across organizations (P-036)

- date: 2026-12-14, git commit b697929 plus the working tree
- file changed: `core/shiori_core/extract/rules.py` (bonds, award_method, contracting_officer). Tests in `tests/test_rules.py`, open documents only. `eval/coverage_all.py` gained a `compare` command for the table below.
- not changed: prompts, labels, fields.py cues, EXTRACTOR_VERSION (0.3.0), app/, the test split (not run, not opened).
- bar for a fix: the wording must hold in 2 or more organizations outside the 15 labeled dev documents (counted by code over `data/cache/coverage_all/sentences/`). Sentences were read only in open-licence documents; restricted and unknown ones are counts and ids.

## 0. Restricted text in rules_contact_pointer_dev.md

`repo_scan --tree-only --public` flagged one 12-character sentence from restricted document b8560657 in that report. It was a stock phrase (a "details are in the spec" pointer), used as an example. Replaced with a description of the phrase. The scan now reports `restricted text: ok (0 findings)` and exits 0.

## 1. What was fixed, per gap

| gap | wording now read | organizations outside dev (documents) | result |
|---|---|---|---|
| a) bonds | `全額免除`, alone or after the heading; `<law article>により全額免除する` | 全額免除: 財務省 6, 人事院 2, サイバー通信情報監理委員会 1, 公正取引委員会 1, デジタル庁 1. Law article in front: 財務省 6, 郡山市 1 | waived |
| b) contracting_officer | no officer line, and a page-1 signature of the prefecture or city head (the same line and condition issuer_org already uses) | 郡山市 9, 旭川市 6, 奈良市 4, 金沢市 2, 和歌山県 1 | title = the post (和歌山県知事), name = the person; 2 郡山市 lines have no name (title only, allowed by the schema) |
| c) contact, HTML, no known heading | nothing | see below | no rule |
| d) award_method | `総合評価(の)方式をもって / により`; `総合評価…方法によって得られた数値の最も高い者`; `最低の価格をもって…落札者とする` | 衆議院 2, 内閣府 1; 総務省 5, 環境省 5; 財務省 5, 和歌山県 2, 新潟県 1 | best_value, best_value, lowest_price |
| e) language_currency | nothing | see below | no rule |

How the bond rule changed: the value sentence under a bond heading was only read when it was 30 characters or less. The 財務省 sentence is longer. Now it is read whenever the whole sentence is a waiver, so the length limit is gone but the match is still anchored at both ends. 一部免除 (partly waived) is still not read (test).

The lowest-price wording skips `…他の者のうち最低の価格をもって…落札者とすることがある`, the fallback clause for an abnormally low bid, which several notices carry next to their real method (test, d610caef).

### Not fixed, and why

- **c) contact.** In 44 HTML notices with no contact heading the office and phone sit under 契約条項を示す場所 (and 入札説明書を交付する場所), in 11 organizations. The labeling guide says contact comes from a 問い合わせ先 or 担当 line only, and dev 563042df, with that heading and no inquiry wording, is labeled absent. So that heading is not a contact cue under today's guide. A 担当 line naming an office with a phone holds in 総務省 only (6 documents, one template); the other 担当 lines (復興庁, 和歌山県, 八王子市, 横須賀市) name people, not an office. Nothing reached 2 organizations. Whether the 契約条項を示す場所 office should count is in Open questions (decisions.md).
- **e) language_currency.** Two misses read the same meaning in two different spellings, one organization each: 日本語及び日本通貨 (農林水産省, 389a7520) and 日本語、日本円 (和歌山県, 01e953d8). 八王子市 (4 bid instructions) names a foreign language too, which the rule refuses on purpose. No single spelling reached 2 organizations.
- One-organization wordings left out: bonds `入札保証金及び契約保証金は免除する` (法務省, 9c955892); award `総合評価落札方式の入札である` and `総合評価によって落札者を決定` (環境省 only), `最低価格を持って` (総務省, 6f9db391), `最低価格の/で…落札者` (奈良市 only).
- Not in scope: 6 HTML notices that do have a 問合せ先 heading but still give no contact (環境省 4, 法務省 08558fc7, サイバー通信情報監理委員会 1b38eb87). That is 3 organizations and the next candidate.

## 2. Rules only, dev (against run_dev_p035_rules.json)

`eval.run --split dev --extractor rules --name dev_p036_rules`, then `eval.bootstrap`:

- Verified 244 of 324 before and after, 0 false to true, 0 true to false. Wrong-answer rate 4 of 324 both.
- Every one of the 324 records (prediction included) is identical to P-035. None of the new wordings occurs in the 15 dev documents, so dev cannot show a gain; the new rules are measured only by the coverage table below.
- The unchanged tree was run first (`run_dev_p036_pre_rules.json`) and was also identical to P-035.

## 3. Coverage, rules only, before and after (all 358 non-test documents re-read)

`eval.coverage_all rules` on the new rules; `eval.coverage_all compare` against the saved P-034/P-035 cache (`data/cache/coverage_all/rules_before_p036/`). 358 of 358 documents read, no failure.

| documents | doc type | n | fields | not found before | after | verified before | after | needs review before | after |
|---|---|---|---|---|---|---|---|---|---|
| 15 labeled dev | bid_instructions | 2 | 42 | 26 (62%) | 26 (62%) | 12 (29%) | 12 (29%) | 3 (7%) | 3 (7%) |
| 15 labeled dev | notice/html | 12 | 276 | 88 (32%) | 88 (32%) | 135 (49%) | 135 (49%) | 33 (12%) | 33 (12%) |
| 15 labeled dev | spec | 1 | 6 | 4 (67%) | 4 (67%) | 2 (33%) | 2 (33%) | 0 (0%) | 0 (0%) |
| all others | bid_instructions | 41 | 861 | 705 (82%) | 702 (82%) | 110 (13%) | 112 (13%) | 41 (5%) | 42 (5%) |
| all others | notice | 27 | 621 | 447 (72%) | 423 (68%) | 143 (23%) | 166 (27%) | 24 (4%) | 25 (4%) |
| all others | notice/html | 92 | 2116 | 1029 (49%) | 991 (47%) | 760 (36%) | 798 (38%) | 221 (10%) | 221 (10%) |
| all others | spec | 42 | 252 | 202 (80%) | 202 (80%) | 47 (19%) | 47 (19%) | 3 (1%) | 3 (1%) |
| all others | tender_page/html | 21 | 483 | 434 (90%) | 433 (90%) | 34 (7%) | 34 (7%) | 14 (3%) | 15 (3%) |

Every state that moved (no answer moved away from Verified or Needs review; nothing went the other way):

| doc type | field | before | after | documents | organizations (documents) | doc ids |
|---|---|---|---|---|---|---|
| bid_instructions | award_method | not_found | needs_review | 1 | 和歌山県 1 | 081d2756 |
| notice | award_method | not_found | needs_review | 1 | 和歌山県 1 | 2f2f5bd3 |
| notice | award_method | not_found | verified | 1 | 新潟県 1 | b16ad988 |
| notice/html | award_method | not_found | verified | 18 | 環境省 5, 総務省 5, 財務省 5, 衆議院 2, 内閣府 1 | 0107de41 2a39b2d1 2fa0d5a4 30ec7cc0 435d2881 5c428ce7 72b0c67c 756e47b3 836c1996 8c37e495 92d544a7 bf99e8ba d854437c e2bdde37 e3a06882 efff9396 f08ea5ae f6d46ea3 |
| tender_page/html | award_method | not_found | needs_review | 1 | 新潟県 1 | 65c79a8b |
| notice/html | bid_bond | not_found | verified | 10 | 財務省 6, 人事院 2, サイバー通信情報監理委員会 1, 公正取引委員会 1 | 1b38eb87 40e49be4 6c1702bc 756e47b3 7a5c335a 8c37e495 e3a06882 efff9396 f6682b29 f6d46ea3 |
| notice | contracting_officer | not_found | verified | 22 | 郡山市 9, 旭川市 6, 奈良市 4, 金沢市 2, 和歌山県 1 | 01204a43 0f87cfc3 2f2f5bd3 314ec6bd 356ac12b 43e3356b 5f565582 6a447150 6b1d5a3c 6c7ed844 7887110a 88d80c6c 94521ecf a1ba0660 b3f69141 c8145351 cc3c1c34 cf4dccbc d43dd5c2 d8bc447b e420f76b f5f4ea6c |
| bid_instructions | performance_bond | not_found | verified | 2 | デジタル庁 1, 郡山市 1 | c665449c c8448fb9 |
| notice/html | performance_bond | not_found | verified | 10 | 財務省 6, 人事院 2, サイバー通信情報監理委員会 1, 公正取引委員会 1 | 1b38eb87 40e49be4 6c1702bc 756e47b3 7a5c335a 8c37e495 e3a06882 efff9396 f6682b29 f6d46ea3 |

In short: PDF notices Not found 72% to 68% (contracting_officer 27 of 27 not found to 5 of 27), HTML notices 49% to 47%, bid instructions 705 to 702, tender pages 434 to 433. 66 field answers moved in all (63 to Verified, 3 to Needs review).

The three 和歌山県 and 新潟県 award answers show Needs review because the award sentence has no 落札者の決定方法 heading in its first 15 characters (heading_cue), the same check every rule answer goes through.

Checked by eye: every new answer on an open document was read against its sentence (bonds, award, and the one open officer line, 2f2f5bd3). The 21 restricted officer answers were checked by shape only: all titles end in 市長, names are 3 or 4 characters, 2 have none. Correctness outside dev is not measured: there are no labels there.

## 4. Hybrid, dev (against run_dev_p030_hybrid.json)

`SHIORI_SCALARS=1`, llama-server b12651 from `packaging/build/llama/macos-arm64/llama-b12651`, Qwen3.5-9B-Q4_K_M, the setup P-030 recorded. `eval.run --split dev --extractor hybrid --name dev_p036_hybrid`, then `eval.bootstrap`:

- Verified 261 of 324 before and after, 0 false to true, 0 true to false; wrong-answer rate 27 of 324 both; tier 1 108 of 140; over-abstention 25 of 250.
- All 324 records identical. All 57 model calls (42 list calls, 15 scalar-fallback calls) identical to the P-030 trace apart from timings.

A first hybrid run of this task lost one row (136dfba9 performance_period, 261 to 260). Cause: I left out `SHIORI_SCALARS=1` and the run used the Homebrew llama-server (build 11146) from PATH, so the 15 scalar calls never ran, and that row is answered only by the scalar fallback. Not a rule effect. That run is kept out of `eval/reports/` (moved to `data/cache/hybrid/run_dev_p036_hybrid_wrongsetup.*`).

## Limits

- The 2-organization bar was counted over the non-test corpus by regex, not by reading every restricted sentence. For restricted documents the wording was matched by code only.
- Head-of-body as contracting_officer is my reading of how a local notice is signed; the labeling guide only describes the national 支出負担行為担当官 / 契約担当官 line. Added to Open questions.
- Dev has no PDF notice and none of these wordings, so the dev runs show only that nothing broke.
