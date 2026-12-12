# Error budget of the v0.2.0 dev baseline (P-029)

Written 2026-12-13 from the saved outputs of P-022 only: `eval/reports/run_dev_baseline_v0_2_0.json` (324 rows, 96 not verified), `eval/reports/hybrid_diagnostic_dev_baseline_v0_2_0.md`, the trace `data/cache/hybrid/trace_dev_baseline_v0_2_0.json` (57 model calls: 42 list calls, 15 scalar calls), the dev label files and the cached sentences. No model was run. No code, rule, prompt, label, threshold or EXTRACTOR_VERSION changed. Nothing under `data/eval/test/` or `data/eval_private/test/` was opened.

**These are fit numbers.** The rules and prompts were written from these 15 documents and the labels are model-reviewed silver labels (D-41). The "at most" counts below are upper bounds on dev, not forecasts, and a new rule still needs an example outside the 15 (D-96).

## How the rows were read

What the saved files hold and what was recomputed:

- The run JSON has, per row, the label status, the answer status and the verdict, but not the answer's value or citations. The rules are deterministic and `core/shiori_core/extract/`, `checks.py`, `eval/run.py`, `eval/hybrid.py` and `eval/silver/` are unchanged since the P-022 commit 46cd66f (only `translate.py` changed), so the rules' answers were recomputed. Check: the recomputed rules give the same status as `run_dev_baseline_v0_2_0_rules.json` on 324 of 324 rows.
- The scalar trace holds the sentence ids sent, how many fields the model proposed and why any were dropped, but not which field a dropped answer was for. The fields asked and the window were recomputed (`llm.scalar_sentences` over the fields the rules left empty). Check: the recomputed window equals the saved `retrieved` list on 15 of 15 documents.
- The list trace holds every proposed item with its verdict, so the item categories of `eval/hybrid.py` `classify` (a not in window, b not produced, c dropped by a check, d wrong value or kind) were reused as they are.

Field type: list = eligibility, deadlines, required_documents (model only); scalar = every other field (rules, plus the scalar model call for title, issuer_org, contracting_officer, notice_date, scope_summary, performance_period, delivery_deadline, delivery_location).

### The buckets, in the order they are tested

A scalar row goes to the first bucket that holds:

1. **model never asked**: the field has no rule and no model call (contact, item_category).
2. **label doubtful**: only with a written reason (a report, a decision entry, the field schema).
3. **rule did not fire**: a rule exists, its cue is in the label sentence or its heading, and the rule gave nothing or left out part of the value (one row, 58f13b9c unified_qualification, fired but left out the region).
4. **cue missing from the document**: a rule-only field and none of its cues is anywhere in the document.
5. **retrieval window missed the label sentence**: the scalar call was made but no label sentence was sent.
6. **check rejected**: the model's answer was dropped by a named check and the trace ties the drop to this field.
7. **misread**: the label sentence was sent and the model answered null or wrong.
8. **other**: everything else, with the reason. This includes pointer labels on scalar fields, which no path in the pipeline can return (see "Other").

A list row can fail for several reasons at once, one per failing label item or extra answer item ("part" below). Each part gets a bucket: a = window; b = misread; c = check (the check is named); d = misread, except that a d item whose label sentence was not sent is window, and a d item the diagnostic calls "convention" was read by hand (label doubtful or other, reason given per item). Extra answer items that share no sentence with a missed label item were read by hand. The row goes to the bucket that holds most of its parts; a tie goes to the bucket earliest in the pipeline (rule, cue, window, misread, check, never asked, label, other). 10 of the 25 list rows are mixed; they are listed below, and the fix counts at the end only count a row for a fix when every failing part of it is in that fix's bucket.

The hand reads of Japanese in this report are mine, not a native reader's. Where I could not tell, the row or part went to "other".

## Result: 96 rows, one bucket each

| bucket | scalar | list | total |
|---|---|---|---|
| rule did not fire | 9 | 0 | 9 |
| cue missing from the document | 2 | 0 | 2 |
| retrieval window missed the label sentence | 2 | 5 | 7 |
| model asked with the right sentence, answered wrong (misread) | 11 | 18 | 29 |
| model answered right, a check rejected it | 0 | 0 | 0 |
| model never asked | 21 | 0 | 21 |
| label doubtful | 5 | 1 | 6 |
| other | 21 | 1 | 22 |
| **total** | **71** | **25** | **96** |

The same 96 by part, for the list rows only (63 parts): misread 33, window 20, label doubtful 4, other 4, check 2.

### Per field

| field | rule | cue | window | misread | never | label | other | rows |
|---|---|---|---|---|---|---|---|---|
| scope_summary | | | | 2 | | 1 | 12 | 15 |
| contact | | | | | 12 | | | 12 |
| deadlines | | | 1 | 8 | | 1 | 1 | 11 |
| delivery_location | | | 1 | 3 | | | 6 | 10 |
| item_category | | | | | 9 | | | 9 |
| required_documents | | | | 8 | | | | 8 |
| spec_access | 4 | | | | | 4 | | 8 |
| eligibility | | | 4 | 2 | | | | 6 |
| issuer_org | | | 1 | 3 | | | | 4 |
| award_method | | 2 | | | | | | 2 |
| delivery_deadline | | | | 1 | | | 1 | 2 |
| performance_period | 1 | | | 1 | | | | 2 |
| submission_modes | 1 | | | | | | 1 | 2 |
| unified_qualification | 2 | | | | | | | 2 |
| contracting_officer | 1 | | | | | | | 1 |
| procurement_type | | | | | | | 1 | 1 |
| title | | | | 1 | | | | 1 |

## Each bucket, with two examples

Examples give `doc id prefix / field`, then the label sentence ids.

**Rule did not fire: 9 (all scalar).** spec_access 4 (a link line on a tender page, a posting on a website, a pointer under a 業務内容 heading: all three listed as not read in `rules_v4_side_by_side.md`; and 入札説明書及び仕様書による on 5d75d4a6, which `pointer()` refuses by design because it names two documents), unified_qualification 2, performance_period 1, contracting_officer 1, submission_modes 1. Each needs its own small rule; no two share a cause.
- `136dfba9 / performance_period`, h_s34 + h_s35: the 履行期間 line is cut mid-date across two sentences, so the headed value is incomplete.
- `5d75d4a6 / unified_qualification`, h_s37: the grade is written as C or above (Ｃ以上), which the grade pattern does not read.

**Cue missing from the document: 2 (scalar).** Both award_method on proposal documents that describe scoring without any award_method cue (no 総合評価), as `rules_v4_side_by_side.md` already notes.
- `28ad40ea / award_method`, p4_s21 + p4_s25.
- `d4000027 / award_method`, p10_s16 + p11_s9.

**Retrieval window missed the label sentence: 7 (2 scalar, 5 list); 20 list parts.** 13 of the 20 parts are on one row, d4000027 eligibility: the items of its list (p2_s4, p2_s5, p3_s2 to p3_s8) were never sent; the diagnostic counted 7 of them as d4 (wrong sentence) because they share the header sentence p2_s17, but their own sentences were not in the window, so they are window misses here. Scalar: 28ad40ea issuer_org (the label sentence is a submission address on page 4, outside the head and every cue window) and 4c40bbd8 delivery_location (heading 納品場所, not a cue).
- `d4000027 / eligibility #13`, p2_s17 + p3_s2: p3_s2 not sent.
- `4c40bbd8 / delivery_location`, p5_s20 + p5_s21: not in the scalar window.

**Misread: 29 (11 scalar, 18 list); 33 list parts.** Scalar: in all 11 the label sentence was in the scalar window and the model proposed nothing for any field on that document (proposed 0). Three are plain heading lines (履行場所, 納入場所, 借入場所 for delivery_location); two are a 納入期間 line the prompt's 納入期限/納期 wording excludes (5d75d4a6 delivery_deadline and performance_period, both labeled with the same date); the rest are issuer_org from a signature or prose (3), a title from a headline (1) and scope_summary from purpose text (2). List: deadlines 8 (wrong kind, such as bid_in_person for an electronic receipt; 令和4年 written as 2024 on 58f13b9c; 必着 sentence not cited), required_documents 8 (split differently from the label, or not produced, or 入札説明書 and 仕様書 listed as documents to submit on 6b7142ab), eligibility 2 (an award-method line made into a requirement on 594c3cb6; the なお sentence made its own item on 136dfba9).
- `58f13b9c / deadlines #1`, h_s49: 令和４年 read as 2024; the date check then dropped all three items.
- `f19cddbd / delivery_location`, h_s35: a `(5) 履行場所 ...` line was sent; the model answered null.

**Model answered right, a check rejected it: 0 rows; 2 list parts.** Both on 136dfba9, whose lines are wrapped mid-sentence in the source. Neither row is in this bucket because each also has a misread part (tie goes to misread).
- `136dfba9 / deadlines #2`, h_s81 + h_s82: right date and kind, both sentences cited, dropped by `date_or_time_not_in_citation`, because the time is split across the two sentences and `_deadline_when` needs the time inside the date's own sentence.
- `136dfba9 / eligibility #5`, h_s56 + h_s57: right text, but the model cited only h_s57, so `value_not_in_citation` dropped it.

The 3 scalar answers that a check dropped are not in this bucket: on 563042df it was notice_date (`portal_window_date`, the only check tied to one field), a row that is right; on 136dfba9 (`schema_valid`) and a13baaac (`unknown_id`) the trace does not say which field, and both possible failing rows (136dfba9 performance_period, a13baaac contracting_officer) were already placed under "rule did not fire" by the order above.

**Model never asked: 21 (scalar).** contact 12, item_category 9: no rule and no model call exists for either field. The field's heading cue is in the label sentence on 9 of 9 item_category rows and 10 of 12 contact rows.
- `58f13b9c / item_category`, h_s30.
- `136dfba9 / contact`, h_s70 to h_s73.

**Label doubtful: 6 (5 scalar, 1 list); 4 list parts.** spec_access 4: 136dfba9, 84e9d0c8, a81e99fe and f19cddbd are "labeled differently from each other on near-identical wording" (`rules_v4_side_by_side.md`). f19cddbd scope_summary: the label value is the title word for word; the scalar prompt says scope_summary is never a copy of the title, and the same kind of label on 563042df was reopened (F-0024 to F-0057). List parts: two proposal deadlines labeled `other` where `field_schema.md` now names 提案書の提出期限 as `application` (the labels predate kind application, schema 1.1.0), and two eligibility items in the legal-or-other split that is an open question (D-74 consequences).
- `f19cddbd / scope_summary`, h_s32.
- `d230e51e / deadlines #2`, h_s58 (技術等提案書の受領期限, labeled other, model application).

**Other: 22 (21 scalar, 1 list).**
- 19 scalar rows are **pointer labels** (scope_summary 12, delivery_location 6, delivery_deadline 1): the label is see_other_document, for a line such as `(3) 調達案件の仕様等 入札説明書による。`. No path can answer them: the scalar prompt tells the model to answer null for 仕様書による, a scalar answer has no pointer status, and no rule reads a pointer for scope_summary or delivery_location (the delivery_deadline rule reads 納入期限 only; f19cddbd's line is 履行期限, whose label also differs between goods and services documents per `rules_v4_side_by_side.md`). Not a misread (the model did as told) and not a doubtful label.
- `4b0b9d82 / procurement_type`: right value; the rule cites h_s4, the label h_s1, and both hold the value. A citation mismatch.
- `5d75d4a6 / submission_modes`: the rule read electronic (h_s57); the label adds in_person from h_s46, which says weekdays (平日) or the electronic system. Whether 平日 alone means in person needs a reader.
- `4b0b9d82 / deadlines` (list): its only failing part is a 参加表明書 deadline, labeled other (kept as other in the 24 Nov relabel `aa6b163`) and answered application. Whether a declaration of intent counts as "an application" in `field_schema.md` is not settled, so the part cannot be called a misread or a bad label. The same open boundary decides one part each on 28ad40ea and d4000027 deadlines.
- Examples: `58f13b9c / scope_summary`, h_s33 (pointer); `4b0b9d82 / procurement_type`, h_s1 against h_s4.

### Mixed list rows (10 of 25)

| row | bucket given | parts |
|---|---|---|
| d4000027 eligibility | window | window 13, misread 2 |
| 28ad40ea eligibility | window | window 2, label 2, misread 1 |
| a13baaac deadlines | window | window 1, misread 1 |
| a81e99fe deadlines | misread | misread 2, window 1 |
| 84e9d0c8 deadlines | misread | misread 2, window 1 |
| 28ad40ea deadlines | misread | misread 3, label 1, other 1 |
| 136dfba9 eligibility | misread | misread 1, check 1 |
| 136dfba9 deadlines | misread | misread 1, check 1 |
| d4000027 deadlines | misread | misread 1, other 1 |
| d230e51e deadlines | label | label 1, other 1 |

## Which bucket is largest, and what it points to

**Misread is the largest bucket: 29 rows**, 23 of them with no other cause. It is not one fix:

- 18 list rows (12 with nothing but misread parts): deadline kinds, the 令和 year, required_documents splits. They point at the model's reading of the list fields: a prompt change, or Phase 6 fine-tuning once its gates in `measurement_plan.md` pass. A perfect fix moves at most 12 rows alone, 18 if the window and label parts of the mixed rows are fixed too.
- 11 scalar rows where the scalar call saw the label sentence and answered null. 3 of them (delivery_location heading lines) a rule can take, see below. The other 8 need the model to answer, and the scalar call proposed nothing at all on 12 of 15 documents.

Every fix, at most (rows on dev, each counted once; "alone" = rows where every failing part is in that bucket):

| fix | rows at most | from which buckets |
|---|---|---|
| An extractor for contact and item_category (rule or model) | 21 | never asked 21. The categories for these fields are still an open question (D-74), so a rule needs that decided first |
| Heading rules for scope_summary and delivery_location that read a value or a pointer (the existing `headed()` and `pointer()` helpers) | 17 | other 14 (pointer: 9 scope_summary, 5 delivery_location; `pointer()` reads 15 of the 19 pointer labels with the label's ref kind, and the 4 it misses name two documents or start with 詳細は; the 15th is f19cddbd delivery_deadline, see the next line), misread 3 (履行場所, 納入場所, 借入場所 lines) |
| The list-field model reading the sentences it was given | 12 alone, 18 with the mixed rows | misread |
| Six small rules (spec_access forms, a date cut across sentences, Ｃ以上, region, 持参の場合 wording, an officer with no name) | 9 | rule did not fire. Two of them are refusals by design (two documents in one pointer, an officer line with page text) |
| A reader's decision or relabel | 5 alone, 6 | label doubtful. A relabel moves the score either way; it is not a gain |
| A wider list window (the ア to ケ items on d4000027, h_s85 on a81e99fe and 84e9d0c8) and scalar window (納品場所, an address line) | 4 alone, 7 | window |
| A 履行期限 pointer for delivery_deadline | 1 | other 1 (f19cddbd), but its label differs between goods and services documents, so a reader should decide first |
| A rule for proposal scoring without 総合評価 | 2 | cue missing |
| Reading a time or text across the next sentence in the date and value checks | 0 alone | check: both parts sit on 136dfba9 rows that also have a misread part |

The largest single deterministic step is the pair of heading rules for scope_summary and delivery_location (at most 17 rows), and the largest by row count is a contact and item_category extractor (at most 21), which waits on the field categories. Both counts are fits on the documents the numbers come from; D-96 asks for an example outside the 15 before either rule is written.

## Uncertain, needs a Japanese reader

Added to Open questions in `docs/decisions.md`:
- Is a 参加表明書 or 応募表明書 deadline (declaration of intent) kind `application` or `other`? Decides one part each on 4b0b9d82, 28ad40ea and d4000027 deadlines.
- Does `...までの平日又は電子調達システム` (5d75d4a6 h_s46) mean in-person submission is allowed?
- d230e51e h_s61/h_s62: an electronic-receipt heading whose value is posted on the system from the notice date with no date. Should the label hold a deadline item there?

My own readings that a reader should check: the six misread calls on extra items (6b7142ab, 594c3cb6, 136dfba9, 28ad40ea), the two proposal deadlines called label doubtful, and the f19cddbd scope_summary label.

## Not covered

- No new model run, so "misread" means what this one run at temperature 0 answered; run-to-run noise is not measured (P-022 made one run).
- The scalar trace does not record which field a dropped answer was for (2 drops unattributed, see the check bucket).
- The bucket of a mixed list row depends on the tie rule above; the fix counts do not.

## Appendix: all 96 rows

Sorted by bucket, then field. List rows give each failing part: `#n` is the label item (counting from 1 in the label file), `extra` an answer item with no label item. "label" is the label status (pointer = see_other_document).

| doc | field | type | label | bucket | why |
|---|---|---|---|---|---|
| a13baaac | contracting_officer | scalar | present | rule | the officer title (支出負担行為担当官) stands alone at h_s120; the post line h_s121 has no name and page text stuck to it, which the rule refuses by design (label h_s120+h_s121) |
| 136dfba9 | performance_period | scalar | present | rule | 履行期間 cue at h_s34; the date is cut across h_s34/h_s35, so the headed value is incomplete. (The scalar call also had 1 answer dropped by schema_valid; the trace does not say which field.) (label h_s34+h_s35) |
| 28ad40ea | spec_access | scalar | pointer | rule | a pointer under a 業務内容 heading is not read (rules_v4_side_by_side.md) (label p1_s7) |
| 4b0b9d82 | spec_access | scalar | present | rule | a link line on a tender page is not read (rules_v4_side_by_side.md) (label h_s44) |
| 5d75d4a6 | spec_access | scalar | pointer | rule | 入札説明書及び仕様書による names two documents; pointer() refuses that by design (one ref kind only) (label h_s29) |
| d4000027 | spec_access | scalar | present | rule | a posting on a website is not read (rules_v4_side_by_side.md) (label p4_s2+p4_s7) |
| 28ad40ea | submission_modes | scalar | present | rule | 提出方法 heading at p3_s26/p3_s28; the 持参の場合 / 郵送又はメールの場合 wording is not in the mode patterns (label p3_s26+p3_s28) |
| 58f13b9c | unified_qualification | scalar | present | rule | fired on the label sentence h_s43 but left region (関東・甲信越) empty; grades and category match (label h_s43) |
| 5d75d4a6 | unified_qualification | scalar | present | rule | 全省庁統一資格 cue at h_s37; the grade is written as C or above (Ｃ以上), which the grade pattern does not read (label h_s37) |
| 28ad40ea | award_method | scalar | present | cue missing | no award_method cue anywhere in the document; scoring is described without 総合評価 (label p4_s21+p4_s25) |
| d4000027 | award_method | scalar | present | cue missing | no award_method cue anywhere in the document; scoring is described without 総合評価 (label p10_s16+p11_s9) |
| a13baaac | deadlines | list | present | window | #1 misread (d1); #2 window (label sentences not sent) |
| 4c40bbd8 | delivery_location | scalar | present | window | label sentences not in the scalar window (label p5_s20+p5_s21) |
| 28ad40ea | eligibility | list | present | window | #1 misread (label sentence sent, item not produced); #6 label doubtful (legal or other: an open question (D-74 consequences); labels disagree with each other); #7 label doubtful (legal or other: an open question (D-74 consequences)); #8 window (label sentences not sent); #9 window (label sentences not sent) |
| a13baaac | eligibility | list | present | window | #1 window (d3, but label sentence ['h_s29'] was not sent) |
| a81e99fe | eligibility | list | present | window | #8 window (label sentences not sent) |
| d4000027 | eligibility | list | present | window | #1 window (label sentences not sent); #2 window (label sentences not sent); #3 window (label sentences not sent); #4 window (label sentences not sent); #5 window (label sentences not sent); #6 window (label sentences not sent); #11 misread (d2); #12 misread (d2); #13 window (d4, but label sentence ['p3_s2'] was not sent); #14 window (d4, but label sentence ['p3_s3'] was not sent); #15 window (d4, but label sentence ['p3_s4'] was not sent); #16 window (d4, but label sentence ['p3_s5'] was not sent); #17 window (d4, but label sentence ['p3_s6'] was not sent); #18 window (d4, but label sentence ['p3_s7'] was not sent); #19 window (d4, but label sentence ['p3_s8'] was not sent) |
| 28ad40ea | issuer_org | scalar | present | window | label sentences not in the scalar window (label p4_s2) |
| 136dfba9 | deadlines | list | present | misread | #1 misread (d1); #2 check (dropped by date_or_time_not_in_citation) |
| 28ad40ea | deadlines | list | present | misread | #1 misread (d5); #2 other (declaration-of-intent deadline (応募表明書) labeled other, model application; whether that counts as an application is not settled (4b0b9d82's 参加表明書 stayed other in the 24 Nov relabel)); #3 label doubtful (proposal deadline (企画提案書類) labeled other; same reason as d230e51e #2); extra p1_s25 misread (the L1 question deadline built on the schedule summary line; the 必着 flag sits in p2_s13, which it did not cite); extra p2_s18 misread (the date answers to questions are published, made into a question deadline; labels leave answer dates out (d4000027 p3_s12 too)) |
| 563042df | deadlines | list | present | misread | #1 misread (d1) |
| 58f13b9c | deadlines | list | present | misread | #1 misread (d5); #2 misread (label sentence sent, item not produced); #3 misread (d5) |
| 6b7142ab | deadlines | list | present | misread | #2 misread (d1) |
| 84e9d0c8 | deadlines | list | present | misread | #1 misread (label sentence sent, item not produced); #2 misread (label sentence sent, item not produced); #4 window (d1, but label sentence ['h_s85'] was not sent) |
| a81e99fe | deadlines | list | present | misread | #1 misread (d5); #4 misread (d1); #5 window (d1, but label sentence ['h_s85'] was not sent) |
| d4000027 | deadlines | list | present | misread | #2 other (参加表明書類 deadline: label other, model bid_in_person; same open boundary, and the model's kind is doubtful too); #3 misread (d1) |
| 5d75d4a6 | delivery_deadline | scalar | present | misread | scalar call had the label sentence, answered null (label h_s30) |
| 5d75d4a6 | delivery_location | scalar | present | misread | scalar call had the label sentence, answered null (label h_s31) |
| 6b7142ab | delivery_location | scalar | present | misread | scalar call had the label sentence, answered null (label h_s35) |
| f19cddbd | delivery_location | scalar | present | misread | scalar call had the label sentence, answered null (label h_s35) |
| 136dfba9 | eligibility | list | present | misread | #5 check (dropped by value_not_in_citation); extra h_s47+h_s48+h_s49+h_s50 misread (the なお sentence made into its own item; the guide merges it into the 第70条 item before it) |
| 594c3cb6 | eligibility | list | present | misread | extra h_s58 misread (the 落札者の決定方法 line (how the winner is picked) made into a participation requirement) |
| 4b0b9d82 | issuer_org | scalar | present | misread | scalar call had the label sentence, answered null (label h_s2) |
| 4c40bbd8 | issuer_org | scalar | present | misread | scalar call had the label sentence, answered null (label p5_s20+p1_s23+p5_s5) |
| f19cddbd | issuer_org | scalar | present | misread | scalar call had the label sentence, answered null (label h_s27) |
| 5d75d4a6 | performance_period | scalar | present | misread | scalar call had the label sentence, answered null (label h_s30) |
| 563042df | required_documents | list | present | misread | #1 misread (d3) |
| 58f13b9c | required_documents | list | present | misread | #3 misread (d3) |
| 594c3cb6 | required_documents | list | present | misread | #1 misread (label sentence sent, item not produced) |
| 5d75d4a6 | required_documents | list | present | misread | #2 misread (label sentence sent, item not produced); #4 misread (label sentence sent, item not produced) |
| 6b7142ab | required_documents | list | present | misread | extra h_s33+h_s45+h_s47+h_s48+h_s54+h_s59 misread (入札説明書 listed as a document to submit; it is handed out by the issuer); extra h_s33+h_s34 misread (仕様書 listed as a document to submit; it is a pointer to the spec) |
| a13baaac | required_documents | list | present | misread | #7 misread (label sentence sent, item not produced) |
| d4000027 | required_documents | list | present | misread | #10 misread (d3); #12 misread (d3); #13 misread (d3); #15 misread (d3) |
| f19cddbd | required_documents | list | present | misread | #2 misread (d3) |
| 4b0b9d82 | scope_summary | scalar | present | misread | scalar call had the label sentence, answered null (label h_s4) |
| 4c40bbd8 | scope_summary | scalar | present | misread | scalar call had the label sentence, answered null (label p1_s5+p1_s6) |
| 4b0b9d82 | title | scalar | present | misread | scalar call had the label sentence, answered null (label h_s1) |
| 136dfba9 | contact | scalar | present | never asked | no rule, no model call for this field (label h_s70+h_s71+h_s72+h_s73) |
| 28ad40ea | contact | scalar | present | never asked | no rule, no model call for this field (label p7_s9+p7_s10+p7_s11) |
| 4b0b9d82 | contact | scalar | present | never asked | no rule, no model call for this field (label h_s49+h_s53+h_s54) |
| 58f13b9c | contact | scalar | present | never asked | no rule, no model call for this field (label h_s48) |
| 594c3cb6 | contact | scalar | present | never asked | no rule, no model call for this field (label h_s46) |
| 5d75d4a6 | contact | scalar | present | never asked | no rule, no model call for this field (label h_s43+h_s44) |
| 6b7142ab | contact | scalar | present | never asked | no rule, no model call for this field (label h_s46) |
| 84e9d0c8 | contact | scalar | present | never asked | no rule, no model call for this field (label h_s53+h_s54+h_s55+h_s56) |
| a81e99fe | contact | scalar | present | never asked | no rule, no model call for this field (label h_s53+h_s54+h_s55+h_s56) |
| d230e51e | contact | scalar | present | never asked | no rule, no model call for this field (label h_s50+h_s51) |
| d4000027 | contact | scalar | present | never asked | no rule, no model call for this field (label p13_s10+p13_s13+p13_s15) |
| f19cddbd | contact | scalar | present | never asked | no rule, no model call for this field (label h_s46) |
| 136dfba9 | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s30) |
| 58f13b9c | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s30) |
| 594c3cb6 | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s29) |
| 5d75d4a6 | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s27) |
| 6b7142ab | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s31) |
| 84e9d0c8 | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s30) |
| a81e99fe | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s30) |
| d230e51e | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s28) |
| f19cddbd | item_category | scalar | present | never asked | no rule, no model call for this field (label h_s31) |
| d230e51e | deadlines | list | present | label doubtful | #2 label doubtful (proposal deadline (技術等提案書) labeled other; field_schema.md names 提案書の提出期限 as application, and the label predates kind application (schema 1.1.0)); extra h_s61+h_s62 other (an electronic item with only relative text (posted on the system from the notice date) under an electronic-receipt heading; whether the label should hold an item here needs a reader) |
| f19cddbd | scope_summary | scalar | present | label doubtful | the label value is the title, word for word; the scalar prompt says scope_summary is never a copy of the title, and the same kind of label on 563042df was reopened (F-0024 to F-0057) (label h_s32) |
| 136dfba9 | spec_access | scalar | pointer | label doubtful | one of four documents labeled differently on near-identical wording (rules_v4_side_by_side.md: 136dfba9, 84e9d0c8, a81e99fe, f19cddbd) (label h_s33) |
| 84e9d0c8 | spec_access | scalar | pointer | label doubtful | same four-document inconsistency (rules_v4_side_by_side.md) (label h_s33+h_s34) |
| a81e99fe | spec_access | scalar | present | label doubtful | same four-document inconsistency (rules_v4_side_by_side.md) (label h_s58+h_s59) |
| f19cddbd | spec_access | scalar | pointer | label doubtful | same four-document inconsistency (rules_v4_side_by_side.md) (label h_s33) |
| 4b0b9d82 | deadlines | list | present | other | #2 other (参加表明書 deadline: label other (kept in the 24 Nov relabel), model application; same open boundary) |
| f19cddbd | delivery_deadline | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s34) |
| 136dfba9 | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s36) |
| 563042df | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s30) |
| 58f13b9c | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s35) |
| 594c3cb6 | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s33) |
| a13baaac | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s27) |
| d230e51e | delivery_location | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s33) |
| 4b0b9d82 | procurement_type | scalar | present | other | right value; the rule cites h_s4 and the label h_s1, both hold 公募型プロポーザル: a citation mismatch, not a wrong answer (label h_s1) |
| 136dfba9 | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s33) |
| 28ad40ea | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label p1_s7) |
| 563042df | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s28) |
| 58f13b9c | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s33) |
| 594c3cb6 | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s31) |
| 5d75d4a6 | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s29) |
| 6b7142ab | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s33) |
| 84e9d0c8 | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s34) |
| a13baaac | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s25) |
| a81e99fe | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s34) |
| d230e51e | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label h_s31) |
| d4000027 | scope_summary | scalar | pointer | other | pointer label, no path returns a pointer for this field (label p1_s13) |
| 5d75d4a6 | submission_modes | scalar | present | other | the rule read electronic (h_s57); the label adds in_person from h_s46, which says weekdays (平日) or the electronic system. Whether 平日 alone means in person needs a reader, so the rule cannot be called wrong from the saved data (label h_s46+h_s57) |
