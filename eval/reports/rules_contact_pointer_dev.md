# Rules for contact and item_category, pointers for scope_summary and delivery_location (P-030)

Written 2026-12-13. Code: commit e2660e2 plus the working tree (`core/shiori_core/extract/rules.py`, `sidecar/server.py`, `app/src/status.ts`, tests). The run JSONs carry e2660e2 as their commit, but they were run on the working tree. No label file, prompt (`llm.py`), segmentation, threshold or EXTRACTOR_VERSION changed (0.3.0; sentence ids are untouched because nothing before the extractor changed). No cloud call. Nothing under `data/eval/test/` or `data/eval_private/test/` was opened.

**These are fit numbers.** The 15 dev documents are the ones the error budget (`error_budget_dev_v0_2_0.md`) was read from, and the labels are model-reviewed silver labels (D-41). The outside examples below show that each wording exists beyond the 15. They were read by me, not scored (train has no labels).

## Does D-74 block item_category?

No. D-74 leaves open "the categories for the non-list fields". That is the error categorization (roadmap Phase 5 checklist: "Categorize every dev-set error ... the other fields not"), not a question about what the field means. `field_schema.md` already defines item_category as the numeric codes after 品目分類番号, `{codes: [string]}`, and all 9 dev labels follow it. So the rule was written.

## Outside examples first (D-96)

Train split, open license, the 88 train documents with a text layer (sentences built without OCR and cached in `data/processed/`). Doc id prefixes:

| rule | outside examples (train, open) | wording |
|---|---|---|
| item_category, same line | 6444d13c, 5c428ce7, 28e4e612, 78cbeb82 and 9 more | `(1) 品目分類番号 93`, `71,27`, `71、27` |
| item_category, codes on the next line | 0107de41, d854437c, 53fa87f6, 92d544a7 | heading alone, codes below |
| scope_summary pointer | 78cbeb82 (調達件名の仕様等), 805667f3 (仕様等), 5c428ce7 (調達案件の仕様等), ec4355a2 (仕様), 10f4a05d (業務内容, a doc of type other) | `... 入札説明書による。` / `仕様書のとおり。` |
| delivery_location pointer | 9cb7e0fb, 5c428ce7 (履行場所 入札説明書による), e9196a6d, 6f9dfa93 (履行場所 仕様書のとおり) | |
| delivery_deadline pointer (納入期限, the existing rule) | bf7e14e1 | `(4) 納入期限 入札説明書による。` |
| delivery_deadline pointer (履行期限) | **none**: 履行期限 appears only in contract prose (10f4a05d, 75a0c527, abb78830), never as a heading line | not written |
| contact, one sentence | 28e4e612, 5c428ce7, 78cbeb82 | address, office, phone in one line |
| contact, separate lines | 9cb7e0fb, 6444d13c, 72340455 | office line, then 電話 / 電話番号 line |
| contact, two offices, one named for the contract | 7bddb428 (契約に関する問い合わせ vs 調達仕様書等), cd66d317 (same), 6c1702bc (入札手続関係 vs 仕様関係) | |
| contact, two offices, neither named for the contract | c8448fb9 (① and ② units, no 契約 / 入札 / 手続) | must answer nothing |

## What the rules do

- **item_category**: the digits after 品目分類番号, on the same line or the next. Anything other than codes after the heading answers nothing.
- **scope_summary, delivery_location**: only a pointer, read with the existing `pointer()` helper (new `pointer_only`, which `spec_access` now shares). Headings: 調達案件の / 調達件名の + 仕様等 / 特質等, 仕様, 業務内容; 納入 / 履行 / 納品 / 借入 + 場所. A value under these headings stays with the model, as before. `pointer()` still refuses two documents in one line (入札説明書及び仕様書による) and a pointer inside a sentence (a line that starts 詳細は and then names the spec).
- **delivery_deadline**: no change. It already returns a pointer for a 納入期限 line. A 履行期限 pointer has no outside example, and per the labeling guide it counts only on goods tenders, which the wording can't tell apart, so it was not added.
- **contact**: a line that starts as a heading ending in 問い合わせ先 / 問合せ先 / 連絡先, then up to 8 lines until the next numbered item (a 問い合わせ sub-heading doesn't end the block). The office is a run of words ending in a unit word (課, 係, 室, 局, 班, 部, 官, センター, グループ, チーム, 事務所, 担当, G); an address, a person's name or a label breaks the run. org = the leading 省 / 庁 / 府 / 院 / 委員会 or prefecture / city of the office, else null (it is not borrowed from elsewhere in the document). department = the rest, as written. phone (after 電話, TEL or 連絡先) and e-mail: the single one written after the office, the same characters with the width folded (０３－ becomes 03-, which is how the labeling guide writes it); two different ones: null. `value_ja` keeps the original wording.
- **Two offices** (in one block or across blocks): the office whose own lines say 契約, 入札 or 手続 is answered, with `Extracted.review = "two_offices"`. If no office says it, or more than one does: nothing. The sidecar stores the reason as a failed check named `two_offices`, and `app/src/status.ts` treats it like a failed heading_cue: **Needs review**. No layout changed, so the Workspace shows no note explaining why. Which office is the contact stays an open question (decisions.md, F-0304); this rule only follows the reviewer's UNSURE answer there.

Outside, by eye (88 train documents, unscored): contact answered on 32, `two_offices` on 3 (7bddb428, cd66d317, 6c1702bc, each the contract office), nothing on c8448fb9. Two mistakes found in that pass were fixed before the dev runs: a bullet stuck to the org (・人事院, 40e49be4) and 入札手続関係 taken as a unit (関係 ends in 係, 6c1702bc). org is null on 5 of the 32 (an 事務所, 大学校 or 研修所 named without its ministry). item_category answered 17, scope_summary 24, delivery_location 26.

## Rules-only dev run (`run_dev_p030_rules.json`)

Against the rules baseline (`run_dev_baseline_v0_2_0_rules.json`, same extractor):

| | baseline rules | P-030 rules |
|---|---|---|
| Verified | 212 of 324 | 244 of 324 |
| Wrong shown | 2 | 4 |
| Over-abstention | 85 of 250 (P-022) | 65 of 250 |

Bootstrap: +9.88 points, 95% interval +7.26 to +12.50; 32 false to true, **0 true to false**. Wrong-answer rate +0.62 points (+0.00 to +1.55), 2 rows.

Against `run_dev_baseline_v0_2_0.json` (the hybrid baseline, as asked): 228 to 244, +4.94 points (+2.65 to +7.33); 32 false to true, 16 true to false. Wrong-answer rate 25 to 4. The 16 are all list rows (eligibility 7, required_documents 6, deadlines 3), which only the model answers, so this comparison measures "no model", not the new rules.

## Hybrid dev run (`run_dev_p030_hybrid.json`)

`SHIORI_SCALARS=1`, llama-server b12651 from `packaging/build/llama/macos-arm64`, Qwen3.5-9B-Q4_K_M, the same setup as P-022. Against `run_dev_baseline_v0_2_0.json`:

| | baseline hybrid | P-030 hybrid |
|---|---|---|
| Verified | 228 of 324 (70.4%) | 261 of 324 (80.6%) |
| Tier 1 verified | 108 of 140 | 108 of 140 |
| Wrong shown | 25 | 27 |
| Over-abstention | 46 of 250 | 25 of 250 |

Bootstrap: +10.19 points, 95% interval +7.55 to +12.80; 33 false to true, **0 true to false**. Wrong-answer rate +0.62 points (+0.00 to +1.55), 2 rows false to true, none back. Label files: SHA-256 equal on all 15.

All 42 list-field calls proposed, kept and dropped the same as in the baseline.

### Rows moved, per field

| field | rows up | documents |
|---|---|---|
| item_category | 9 | 136dfba9, 58f13b9c, 594c3cb6, 5d75d4a6, 6b7142ab, 84e9d0c8, a81e99fe, d230e51e, f19cddbd |
| scope_summary (pointer) | 9 | 136dfba9, 28ad40ea, 563042df, 58f13b9c, 594c3cb6, 84e9d0c8, a13baaac, a81e99fe, d230e51e |
| contact | 9 | 4b0b9d82, 58f13b9c, 594c3cb6, 5d75d4a6, 6b7142ab, 84e9d0c8, a81e99fe, d230e51e, f19cddbd |
| delivery_location (pointer) | 5 | 563042df, 58f13b9c, 594c3cb6, a13baaac, d230e51e |
| performance_period | 1 | 136dfba9, a side effect (see below) |
| **rows down** | **0** | |

**136dfba9 performance_period**: the scalar call is asked only the fields the rules leave empty. Now that the rules answer scope_summary, the call asks one field fewer. In the baseline, its one proposal on this document was dropped by schema_valid. Here, its one proposal passed and matches the label. Same 40 sentences sent. This is a change in the model's answer from a different field list, not something a rule reads, and one document can't say whether it holds.

### Rows that got worse

None lost verification. Two rows now **show a wrong value** where they showed nothing before (the +2 in wrong shown, both contact):

- **136dfba9 contact**: org, department and phone are read from the block. The label has phone null, although the block gives a number across a line wrap (電話03－ / 3591－6753). I think the label missed the phone; a reader should check.
- **28ad40ea contact**: the rule cuts the department at `（担当：...）`. The label keeps that tail (a group name). d4000027's label drops the same kind of tail, which there holds staff names. The labels disagree with each other. Cutting matches d4000027 and keeps names out.

Still not answered on dev: d4000027 contact (its block heading is 事務を担当する部局, not a contact cue); scope_summary on 5d75d4a6 and 6b7142ab (two documents named) and d4000027 (詳細は...); delivery_location on 136dfba9 (two documents named); f19cddbd delivery_deadline (履行期限, not written, see above). The value lines of delivery_location (履行場所 ... が指定する場所) were not asked for here and stay with the model.

## In the app

- 3 of the 9 dev contact answers fail heading_cue (84e9d0c8, a81e99fe, f19cddbd): the heading spells 問合せ先, which is not one of contact's cues in `fields.py`, and the cue sits past the first 15 characters of a long heading. These show **Needs review**, not Verified. Adding 問合せ先 as a cue is a schema change and was not made.
- Pointers show as "See other document". The app decides that before reading checks, so the scope pointer failing heading_cue (仕様等 is not a scope cue) changes nothing on screen.
- No packaged app was built or opened for this task. The status rule is covered by `app/test/status.test.ts` and the stored check by `tests/test_sidecar.py`.

## Checks run

`uv run pytest` 1102 passed (before the last formatting pass; `tests/test_rules.py` and `tests/test_sidecar.py` 197 passed after it), `ruff check .` clean, `pyright core sidecar` 0 errors, `npm test` in app/ 287 passed, `npm run typecheck` clean.

## Uncertain, needs a Japanese reader

- Is the contract office the right pick when a block names two offices (F-0304 was answered with the procedure office, UNSURE)? The rule takes 契約 / 入札 / 手続 in the office's own lines as the sign; that is my reading of the wording, not verified.
- 136dfba9 contact phone (label null) and the `（担当：...）` tail (28ad40ea against d4000027): label questions, added to Open questions.
- org null when the block names only an office below the ministry (5d75d4a6 市原刑務所, label 法務省; train 環境事務所 lines). The rule doesn't guess the ministry; the label does.
