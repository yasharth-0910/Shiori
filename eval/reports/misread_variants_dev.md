# Misread rows: three model-side variants on dev (P-032)

Date: 2026-12-13. Target: the 29 "misread" rows of `eval/reports/error_budget_dev_v0_2_0.md` (18 list rows, 11 scalar rows answered null). Baseline: `run_dev_p030_hybrid.json` (Metal). Every variant is a full dev hybrid run on the Mac (M4, 24 GB, Metal, llama-server b12651, `SHIORI_SCALARS=1`), one at a time, compared with `eval.bootstrap`. No prompt wording, retrieval window, rule, label, test-split file, `EXTRACTOR_VERSION` (0.3.0) or `app/` file was changed. The new switches in `core/shiori_core/extract/llm.py` are off by default, and with them off the request is byte for byte the shipped one (the control run below proves it). Decision: D-140.

Scores are a fit to 15 dev documents against model-reviewed silver labels (D-41, D-96). They say which way a change points, not what it would do on new documents.

## Short answer

- **None of the three variants should ship.** Each one fixes a few misread rows and breaks more rows that P-030 had right. All three score lower than P-030, and every difference sits well inside the bootstrap's noise (the smallest gain it can read here is about 6.8 points; the largest change seen is 1.5 points).
- **Q6_K**: 258 verified (-3), fixes 1 misread row, breaks 4. 24% slower, about 2 GB more RSS.
- **Reasoning on for the list calls**: 258 verified (-3), fixes 5 misread rows (the most), breaks 8. Six times slower (767 s per document against 124 s), and 2 list calls hit the 300 s per-attempt timeout twice and became not found.
- **Ask 3 times, keep items found in 2**: 256 verified (-5), fixes 3, breaks 8. 2.2 times slower.
- **The 11 scalar nulls have one shared cause, not 11.** The grouped scalar call answers null for almost every field on almost every document (3 proposals in 44 asked fields across the 15 documents). The label sentence was inside the window the model saw on all 11 rows. Proposed, not applied: measure the scalar call without its per-field null lines, or with thinking on (section 2).
- **Metal at temperature 0 is deterministic.** A rerun of the shipped defaults gave the same 57 call outputs and the same 324 scores as P-030.

## 1. One row per variant

"Misread fixed" counts the 29 error-budget rows that turn verified. "Others broken" counts rows outside those 29 that were verified in P-030 and are not any more ("others gained" was 0 for every variant). Model s/doc is model time from the run's trace (scalar plus list calls), averaged over the 15 documents. Peak memory is the D-34 method: peak RSS of the llama-server process and the peak rise in the GPU's "in use system memory" over the run, sampled every second; both count the same weights on unified memory, so they are not added.

| variant | verified (of 324) | wrong shown | over-abstention (of 250) | misread fixed (of 29) | others broken | model s/doc (lists) | wall s | peak RSS MB | peak GPU delta MB |
|---|---|---|---|---|---|---|---|---|---|
| P-030 baseline (Metal) | 261 | 27 | 25 | 0 | 0 | 111 (96) | | | |
| control (defaults rerun) | 261 | 27 | 25 | 0 | 0 | 124 (108) | 1,873 | 6,536 | 6,693 |
| Q6_K | 258 | 30 | 25 | 1 | 4 | 153 (135) | 2,304 | 8,663 | 7,486 |
| reasoning on, list calls | 258 | 29 | 26 | 5 | 8 | 767 (748) | 12,779 | 6,449 | 6,268 |
| ask 3 times, 2 of 3 | 256 | 30 | 27 | 3 | 8 | 279 (262) | 4,194 | 7,287 | 6,735 |

Bootstrap against P-030 (10,000 resamples over documents, seed 20261128; label files SHA-256 equal for all 15 documents in every comparison):

| variant | verified delta, points (95% interval) | flips false to true / true to false | wrong-answer rate delta (95% interval) | verdict |
|---|---|---|---|---|
| control | +0.00 (+0.00 to +0.00) | 0 / 0 | +0.00 | identical |
| Q6_K | -0.93 (-2.36 to +0.00) | 1 / 4 | +0.93 (+0.00 to +2.36) | no measurable difference |
| reasoning on | -0.93 (-3.17 to +1.47) | 5 / 8 | +0.62 (-2.15 to +3.28) | no measurable difference |
| ask 3 times | -1.54 (-3.40 to +0.31) | 3 / 8 | +0.93 (-1.47 to +3.21) | no measurable difference |

No gain is larger than the bootstrap can detect; none is a gain at all. The control's model time (124 s per document against P-030's 111 s) is run-to-run noise on a Mac with other load, since its outputs were identical.

### Which rows moved

| variant | misread rows fixed | rows broken |
|---|---|---|
| Q6_K | 6b7142ab deadlines | 6b7142ab eligibility, 84e9d0c8 eligibility, 84e9d0c8 required_documents, f19cddbd eligibility |
| reasoning on | 563042df deadlines, 563042df required_documents, 594c3cb6 eligibility, 6b7142ab deadlines, 6b7142ab required_documents | 28ad40ea required_documents, 58f13b9c eligibility, 5d75d4a6 deadlines, 5d75d4a6 eligibility, 6b7142ab eligibility, a81e99fe required_documents, d230e51e eligibility, f19cddbd eligibility |
| ask 3 times | 594c3cb6 eligibility, 6b7142ab deadlines, 6b7142ab required_documents | 136dfba9 required_documents, 28ad40ea required_documents, 5d75d4a6 deadlines, 5d75d4a6 eligibility, 6b7142ab eligibility, 84e9d0c8 required_documents, d230e51e required_documents, f19cddbd deadlines |

6b7142ab deadlines is fixed by all three variants, and 6b7142ab eligibility is broken by all three: on that document the temperature-0 answer looks like one draw from a spread, not a stable reading. 5d75d4a6 deadlines and eligibility and 28ad40ea required_documents break under both reasoning and voting. No variant changed a scalar row; the scalar call is not touched by any of them.

## 2. Scalar nulls (no model run)

From the saved P-030 trace, with the scalar window recomputed by the same code (it equals the trace's `retrieved` list on all 15 documents).

- **The answer was in front of the model.** On all 11 rows the label's sentence is inside the window sent to the scalar call (4c40bbd8 issuer_org: one of its three label sentences is, at position 22). Most sit near the top: 4b0b9d82 title, issuer_org and scope_summary at window positions 0, 1 and 3; 4c40bbd8 scope_summary at 4 and 5. Retrieval is not the cause.
- **The call answers null nearly everywhere.** The grouped scalar call proposed a value for 3 of the 44 fields it was asked across the 15 documents, and for none on 12 of them. Of the 3, one was kept (136dfba9), one dropped as an unknown sentence id (a13baaac) and one dropped by the portal-window date check (563042df).
- **Two rows have a prompt line that points to null on its own.** 6b7142ab delivery_location: the sentence's heading is 借入場所, and the prompt says to use the field only for a place labelled 納入場所, 履行場所 or 委託場所. 5d75d4a6 delivery_deadline: the heading is 納入期間 (a period), and the prompt says null unless the document gives 納入期限 or 納期. Whether 借入場所 (a rental site) should count as a delivery location is a label convention question, not a model error (Open questions, D-140).
- **The other 9 rows have no line that excludes them** (f19cddbd delivery_location sits under 履行場所, which the prompt names; 5d75d4a6 delivery_location under 納入場所; 5d75d4a6 performance_period under 納入期間 with no performance_period exclusion; the title, issuer_org and scope_summary rows have no exclusion either).
- **The shared cause is call-level.** D-95 already measured this: each "null" sentence added to the grouped prompt cut non-null answers across all fields, not only its own (variant B 36 non-null answers on 50 documents, B2 26, B2 plus one issuer line 15). The shipped prompt still holds five per-field "null unless" sentences, every schema field is `anyOf [object, null]` so null is always a legal shape, and reasoning is off, so the first token the grammar allows decides. A toy probe in this task showed the same pattern for a list call: no thinking under the grammar gave an empty list.

**Proposal (not applied, per the task):** one dev run of the scalar call without the five per-field null sentences (as D-95's variant B did on the Gemini comparison), and one with thinking on for the scalar call only, each scored with the bootstrap against P-030. This covers the 9 rows without an excluding line; the two excluded rows need a label decision first. It is a prompt change, so it needs Yasharth's go-ahead.

## 3. Setups

### Q6_K
- File: `models/Qwen3.5-9B-Q6_K.gguf` from the same Hugging Face repo and revision as the shipped file (`unsloth/Qwen3.5-9B-GGUF`, revision `3885219b6810b007914f3a7950a8d1b469d598a5`).
- SHA-256 `91898433cf5ce0a8f45516a4cc3e9343b6e01d052d01f684309098c66a326c59` (matches the repo's linked etag), 7,458,301,152 bytes. The shipped Q4_K_M rehashed to its pin (`03b74727...`).
- Run: `eval.run --split dev --extractor hybrid --name dev_p032_q6k --model models/Qwen3.5-9B-Q6_K.gguf`. Everything else as shipped.

### Reasoning on, list calls only
- b12651 supports it per request: `chat_template_kwargs: {"enable_thinking": true}` turns thinking on for that call even though the server runs with `--reasoning off`. The thinking goes to `reasoning_content`, and the JSON grammar applies to the answer after it.
- Unbounded thinking ran 3,000 tokens on a toy prompt without answering (203 s), so the server gets `--reasoning-budget 2048` (through `SHIORI_LLAMA_ARGS`), and the list calls get `max_tokens` 4096 (2048 answer plus 2048 thinking). The budget flag only acts on calls that think, so the scalar call was the shipped one.
- Switch: `SHIORI_LIST_THINK=1`. Run: `SHIORI_LIST_THINK=1 SHIORI_LLAMA_ARGS="--reasoning-budget 2048" eval.run ... --name dev_p032_think`.
- Time per document: list calls median 256 s against 30 s in the control (max 600 s). Model time 767 s per document, wall time 3 h 33 min for 15 documents.
- Failures: a13baaac required_documents and d4000027 eligibility timed out on both attempts (300 s each, the shipped timeout, left unchanged) and count as not found. The first was a misread row already; the second was a wrong answer shown in P-030 (a window miss in the error budget), so not found there is not a loss. The variant proposed fewer list items than the control (149 against 208), so thinking made the model more selective, not more complete.

### Ask 3 times, keep items found in 2
- Each list call is sent 3 times with `temperature` 0.7 and `seed` 1, 2 and 3; top-k, top-p and min-p stay at the server defaults. Each answer goes through the usual checks first; then an item is kept if the same key appears in at least 2 of the 3 checked answers, as many times as the second-largest count among the 3 (so a deadline that legitimately appears twice can stay twice). Key: the sorted citation ids plus `kind`; required_documents has no kind, so its Japanese name stands in.
- A field fails only if all 3 calls fail. Stats sum over the 3 calls; items left out by the vote are counted as dropped `vote`.
- Switch: `SHIORI_LIST_VOTE=1`. Run: `SHIORI_LIST_VOTE=1 eval.run ... --name dev_p032_vote`.
- Counts: 583 items proposed over the 3 samples, 141 kept (control 174), 379 left out by the vote. Matching on exact citation sets is strict: two samples that find the same requirement but cite one more or one fewer sentence do not agree, which is part of why it loses rows.

## 4. Recommendation

Ship none. Keep Q4_K_M, reasoning off and one temperature-0 call per list field, as today. The two flags stay in `llm.py` off by default for later dev runs. Reasoning is the only variant with a real signal on the misread rows (5 of 18 list rows), but it breaks more than it fixes and is 6 times slower, which rules it out for 16 GB Windows laptops with no GPU, where list calls already take minutes (D-139). The next useful step is the scalar prompt experiment in section 2, because 11 of the 29 rows share one cause there.

## Files

- Runs: `eval/reports/run_dev_p032_{control,q6k,think,vote}.json` and `.md`, `hybrid_dev_p032_*.md`, `hybrid_diagnostic_dev_p032_*.md`.
- Traces and memory samples (not committed): `data/cache/hybrid/trace_dev_p032_*.json`, `p032_*.mem.json`.
- Code: `core/shiori_core/extract/llm.py` (`SHIORI_LIST_THINK`, `SHIORI_LIST_VOTE`, `Client.complete(..., extra=None)`), `tests/test_llm_extract.py` (two vote tests).
