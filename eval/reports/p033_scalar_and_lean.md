# Two experiments: scalar "null unless" lines, and a lean list answer (P-033)

Date: 2026-12-15. Every run: `SHIORI_SCALARS=1`, llama-server b12651 from `packaging/build/llama/macos-arm64`, Qwen3.5-9B-Q4_K_M, temperature 0, reasoning off, one at a time on the Mac (M4, 24 GB). Both switches are in `core/shiori_core/extract/llm.py`, off by default; with them off the prompts, schemas and system texts are identical to the committed code (compared against `git show HEAD:`). No rule, retrieval, label, test-split file, `EXTRACTOR_VERSION` (0.3.0) or `app/` file was changed. Decision: D-143.

Dev scores are a fit to 15 documents against model-reviewed silver labels (D-41, D-96).

## Short answer

| experiment | dev rows fixed / broken | wrong shown | model s/doc | generated tokens per doc | verdict |
|---|---|---|---|---|---|
| (1) scalar call without the per-field null lines | 3 / 0 | 27 to 31 | scalar call: dev 19 to 21 s, train 24 to 31 s | scalar call: dev 43 to 69, train 69 to 141 | **don't ship** |
| (2) eligibility `text_ja` filled by code, Metal | 0 / 3 | 27 to 30 | lists 99 to 87 s | lists 822 to 586 | **don't ship** |
| (2) same, CPU mode | 0 / 1 | 29 to 30 | lists 223 to 195 s (total 272 to 244) | eligibility 188 per doc (no CPU baseline count) | **don't ship** |

## 1. Scalar prompt without the per-field "null unless" lines

`SHIORI_SCALAR_NO_NULL=1` cuts `SCALAR_SYSTEM` before its first per-field sentence. Gone: the four sentences that hold the five per-field conditions (scope_summary only-see-the-spec, delivery_location without a place label, scope_summary copy of the title, delivery_deadline without 納入期限 or 納期, delivery_location bid and inquiry places). Kept: "or null when the document does not state it", copy exactly, and the ISO date line.

### Dev (full hybrid run `dev_p033_nonull` against `dev_p036_hybrid`)

- Verified 261 to 264 of 324. Wrong shown 27 to 31. Over-abstention 25 to 20. Hallucinated 1 to 1.
- Fixed: f19cddbd delivery_location, 5d75d4a6 delivery_deadline, 5d75d4a6 delivery_location. Broken: none.
- New wrong answers, all four on rows that showed "not found" before: f19cddbd issuer_org and scope_summary (wrong value), f19cddbd delivery_deadline and 136dfba9 delivery_location (the label says see_other_document, the model now gives a value).
- Scalar answers proposed 3 to 12, kept 1 to 8. All 42 list calls gave the same items as P-036.
- Bootstrap: verified +0.93 points (0.00 to +2.35), wrong-answer rate +1.23 (0.00 to +3.26). No measurable difference.

### Train sample (47 documents from P-034, scalar call only, both prompts in one session)

List-field states are taken from the P-034 hybrid cache (list calls are not touched); rules are today's.

| all 887 asked fields | Verified | Needs review | Not found | see other document |
|---|---|---|---|---|
| with the lines (shipped) | 289 (32.6%) | 91 (10.3%) | 484 (54.6%) | 23 (2.6%) |
| without | 302 (34.0%) | 125 (14.1%) | 437 (49.3%) | 23 (2.6%) |

| the 211 scalar fields asked | proposed | kept | failed a check |
|---|---|---|---|
| with the lines | 21 | 15 | 6 |
| without | 77 | 62 | 15 |

- New answers (null before): 56. Kept 46, failed a check 10 (schema_valid 5, value_not_in_citation 4, portal window date 1). No kept answer was lost; 1 kept value changed.
- 47 answers are shown that were not before; 34 of them land in Needs review and 13 in Verified.
- What the new answers are, counted by code (no labels exist outside dev, so correctness is not measured):

| field | new kept answers | of the kind a removed line excluded |
|---|---|---|
| delivery_deadline | 12 | 11 cite nothing that says 納入期限 or 納期 |
| delivery_location | 14 | 9 have no 納入場所, 履行場所 or 委託場所 near the citation; 2 say to see the spec |
| scope_summary | 10 | 4 are a copy of the title |

"Near the citation" means the cited sentence, the one before it and its section titles. An answer could be right under another label, but these are exactly what the lines were written to stop.

### Verdict: don't ship

The rule was: dev loses nothing, and the train sample improves without more failed checks. Dev loses no verified row but shows 4 more wrong answers, which counts as a loss here ("not found" beats a wrong answer). The train sample has fewer Not found, but failed checks go from 6 to 15, and much of the gain is answers the lines existed to block.

## 2. Lean list answers

### Where the list tokens go

Raw answers of the 42 list calls on dev (`data/cache/audit_repeat/run1`, same prompts, same token totals as this session's run), tokenized by llama-server, each token counted once:

| part | eligibility | deadlines | required_documents | all |
|---|---|---|---|---|
| value: text_ja / name_ja | 2,981 | | 922 | 3,903 (32%) |
| key names and quotes | 1,353 | 756 | 614 | 2,723 (22%) |
| value: citations | 506 | 358 | 723 | 1,587 (13%) |
| value: datetime | | 1,352 | | 1,352 (11%) |
| whitespace | 101 | 547 | 327 | 975 (8%) |
| braces, commas, colons | 298 | 260 | 238 | 796 (6%) |
| value: kind | 324 | 211 | | 535 (4%) |
| value: polarity | 352 | | | 352 (3%) |
| value: relative_text | | 71 | | 71 (1%) |
| total | 5,915 | 3,555 | 2,824 | 12,294 |

One-line JSON (no newlines or indentation) would be 11,170 tokens, 1,124 fewer (9%). Dropping eligibility's `text_ja` key and value drops 3,433 (28%), the most of any single change that leaves the shown fields as they are. `name_ja` cannot be filled by code: it is a name inside a sentence.

### The format tested

`SHIORI_LIST_LEAN=1`: eligibility items are `kind`, `polarity`, `citations`. The four places in the eligibility rules that mention `text_ja`, and the example answer, are reworded to match. Code sets `text_ja` to the cited sentences without the first list number, leaving out a trailing なお or ただし sentence. `normalized` has the same shape as today, so **no `app/` change is needed**. Deadlines and required_documents are unchanged.

On the baseline's own 69 kept items this fill gives the model's exact string on 65; on 2 the model had copied only part of the sentence, on 2 it differed otherwise.

**A cost that the numbers do not show:** because code writes `text_ja` from the citation, the "is the value in the cited sentence" check always passes for these items. A wrong but existing sentence id would now be shown as Verified text. On the baseline run that check dropped 1 of 88 proposed eligibility items.

### Dev on Metal (`dev_p033_lean` against `dev_p036_hybrid`)

- Verified 261 to 258. Wrong shown 27 to 30. Over-abstention 25 to 25.
- Fixed: none. Broken: 6b7142ab, 84e9d0c8 and 5d75d4a6 eligibility.
- Why: on 6b7142ab the model added 2 items and on 84e9d0c8 1 item that the label does not have; on 5d75d4a6 it cited two sentences in one item and code joined them, so one label item is missing. 9 of 14 eligibility calls gave different items once the model no longer wrote the text; of 60 items with the same citations, 57 have the same text.
- Deadlines and required_documents: all 28 calls gave the same items.
- Bootstrap: verified -0.93 points (-1.93 to 0.00), wrong-answer rate +0.93 (0.00 to +1.93). No measurable difference.

| per run of 15 documents | eligibility tokens | all list tokens | eligibility answer s | list model s/doc |
|---|---|---|---|---|
| shipped format (same prompts, `dev_p033_nonull` run) | 5,928 | 12,335 | 507 | 99 (eligibility 40) |
| lean | 2,380 | 8,787 | 222 | 87 (eligibility 23) |

The times are compared with the run made earlier in the same session, not with `dev_p036_hybrid` (216 s per document in total on a loaded machine; P-030 took 111). Deadlines and required_documents calls are identical in both and differ by 6 to 13% in time, so read seconds with that much noise. Tokens are exact.

### Dev in CPU mode (`dev_p033_lean_cpu` against `dev_p031_cpu`)

Same flags as P-031 (`-ngl 0 --device none -t 4`), the baseline for any CPU run.

- Verified 259 to 258. Wrong shown 29 to 30. Fixed: none. Broken: 5d75d4a6 eligibility (the two-sentence item above).
- Model seconds per document 272 to 244 (10% less). Eligibility 81 to 52; deadlines 57 to 58, required_documents 85 to 86 and scalars 50 to 49, so this pair of runs is quiet enough for the 28 s to be read as the change.
- Eligibility generated 2,815 tokens at about 7.8 tokens/s. The P-031 server log was not kept, so there is no CPU token count for the shipped format. 8 of 14 eligibility calls gave different items; all deadlines and required_documents calls gave the same items as P-031.
- Both runs had one retry on the same call (d4000027 required_documents, about 445 s each).
- Bootstrap: verified -0.31 points (-0.97 to 0.00). No measurable difference.

### Verdict: don't ship

The token and time saving is real (60% of eligibility tokens), but 3 dev rows break, 3 more wrong answers are shown, and the citation check for eligibility text stops meaning anything.

## Files

- `eval/reports/run_dev_p033_{nonull,lean,lean_cpu}.json` and `.md`, with `hybrid_*` and `hybrid_diagnostic_*`.
- Code: `core/shiori_core/extract/llm.py` (`SHIORI_SCALAR_NO_NULL`, `SHIORI_LIST_LEAN`), 3 tests in `tests/test_llm_extract.py`.
- Scripts and raw output (gitignored, hold document text): `data/cache/p033/` (`scalars.py` train sample, `dev.py` run comparison, `guards.py` the counts by code).
