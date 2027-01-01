# Project log

What actually happened against the plan in `docs/roadmap.md`, one section per phase. Read it right after the roadmap. Update it when a plan changes, a fallback is taken, or something is dropped, and at the end of each phase.

Rules for this file: every line cites a decision number (D-NN, `docs/decisions.md`) or a file. A line that could not be confirmed from those files says "not confirmed". Phases 0 to 3 were written on 2026-11-16 from `docs/decisions.md` (D-01 to D-68), `docs/roadmap.md`, `eval/reports/` and `data/manifests/` only. No label file, cache or code was read to write it.

---

## Phase 0: Repo setup

### Achieved
- All six checklist items ticked, exit is `uv sync && uv run pytest` passing on the Mac (roadmap, Phase 0).
- Import-boundary test exists: fails if `core/` or `sidecar/` imports `collector`, `eval`, `training` or a cloud SDK (roadmap, Phase 0; D-12).
- Founding decisions D-01 to D-07 recorded: separate from Klaro, extraction with citations, model cites sentence IDs, every citation verified, v1 scope is public tenders, Electron + Python sidecar + llama.cpp, org-level split.

### Changed from the plan (what, why, decision number)
- pydantic added as the first runtime dependency; license noted as CLAUDE.md requires (D-11).
- httpx and beautifulsoup4 kept out of runtime dependencies, in a dev-only `collector` group; the boundary test was extended to fail if they appear in `[project].dependencies` (D-12).
- PyMuPDF put in a dev-only `research` group instead of runtime, because of AGPL-3.0 (D-13). This was reversed in Phase 2 (D-28).

### Fallbacks taken
- None recorded in the files.

### Missed or still open
- D-08 (PyMuPDF licensing) and D-09 (model download is the only network path) are still `Status: proposed`, not accepted (decisions.md).
- Whether the exit check was re-run after later phases: not confirmed.

### Lessons
- Dependency licenses and the runtime/dev split are decided at the moment a package is added, not later (D-11, D-12, D-13).

---

## Phase 1: Collect public tenders

### Achieved
- Closed 2026-10-02: 519 documents, 37 organizations, 21 of them with 5+ documents, 47 complete bundles, 224 IT documents under D-27 (roadmap, Phase 1; `data/manifests/corpus_report.md` line 5 says 519 documents, 37 organizations, 191 bundles).
- 46 WTO notices from p-portal, 38 with the English Summary inside the notice (D-26).
- 16 ZIPs, 160 members, 34 PDFs extracted after part D, with their own manifest rows (D-21).
- Spot check of 10 random files recorded in `data/manifests/corpus_report.md` (section at line 405).

### Changed from the plan (what, why, decision number)
- "15 orgs" was read as 15 organizations with 5+ documents each; the corpus has 21 (roadmap, Phase 1 closing note).
- GEPS bid documents declared out of scope, not downloaded by hand either, because they sit behind a contact-details form (D-15, building on D-14).
- Sites that forbid crawlers or block our User-Agent are skipped: Kanpo, 官公需情報ポータルサイト, Tokyo e-procurement, JPO (D-14, D-17).
- p-portal notices collected as HTML text, not PDF, so they get no page highlights (D-18). Tender pages whose HTML is the notice are saved as html notices (D-20).
- Restricted and unknown documents may be used locally on the basis of Copyright Act Art. 30-4 but never redistributed (D-22). Each document gets a license class (D-16). Labels for restricted documents live outside git (D-24).
- Scanned-PDF target (at least 15) dropped: 0 of 89 PDFs were raster scans; replaced by a rendered-scan OCR test set (D-23).
- JETRO English counterpart item replaced by the English Summary inside p-portal WTO notices (D-26).
- "IT" given one strict definition after the loose one tagged every p-portal notice as IT: 224 of 503 documents, ZIPs not counted (D-27).
- p-portal notices filed under the 調達機関, original notice only (D-25).

### Fallbacks taken
- JETRO cross-check replaced by the English Summary (D-26).
- Real scans replaced by rendered text pages plus the few real image-only or outlined PDFs found (D-23).
- Restricted local-government documents used locally under Art. 30-4 so that the corpus can reach enough organizations for an org-level split (D-22).

### Missed or still open
- `jetro_ref` is empty in the manifest; JETRO's search returned 403 and its terms forbid reuse (D-26).
- Whether JPO's 403 is a bot block or an IP block: unresolved (decisions.md open questions).
- 気象庁 / 気象衛星センター name merge: only needs doing if p-portal ever brings 気象庁 notices (D-25, open questions).
- Four near-duplicate p-portal notices (高松国税総合庁舎 elevators): not decided (open questions).
- How often national versus local agencies use scanned PDFs: unanswered (open questions).
- doc_type cues in `collector/collect.py` were not checked by a Japanese reader (open questions).
- IT misses (ネットワーク, サーバ, ICT and others) and false hits (データ入力) are known and unfixed (D-27).

### Lessons
- Rendered pages are cleaner than real scans, so scores on them are an upper bound (D-23).
- IT counts depend on one fixed definition; change it only with a new decision (D-27).
- Collection rests on the site's robots.txt and terms, and a blocked site is skipped, not worked around (D-14, D-17).

---

## Phase 2: Extractor (PDF to sentences with IDs and boxes)

### Achieved
- Closed 2026-10-02: Yasharth checked the debug renders; every roadmap box is ticked (roadmap, Phase 2).
- 49,312 sentences over the corpus, 88% with a non-empty section path (D-32; `data/manifests/segmentation_report.md` line 15 shows 42,743, 88%).
- OCR with NDLOCR-Lite: character error rate 6.9% on clean and 6.8% degraded rendered pages (200 pages at 200 dpi), about 1 to 2 s per page (D-36; `data/manifests/ocr_report.md`).
- HTML ingest: all 181 HTML files in the corpus load (D-37).
- Value converters for dates, times, amounts, fiscal years, tax wording (D-33, D-38).
- Model feasibility on the dev Mac for eight GGUFs: speed, memory, JSON validity, not accuracy (D-34, `eval/reports/model_feasibility.md`).

### Changed from the plan (what, why, decision number)
- PyMuPDF moved from the dev-only group into runtime dependencies, behind one module `core/shiori_core/pdf/` (D-28).
- Boxes are stored in displayed-page coordinates and text comes from MuPDF with `TEXT_INHIBIT_SPACES` (D-29).
- Only page numbers and page-wide repeats are left out of sentences; repeated table headers stay in (D-30).
- Ruled tables come from `find_tables`, one-row tables ignored (D-31).
- NDLOCR-Lite chosen and PaddleOCR never downloaded, because NDLOCR worked (D-36; roadmap Phase 2 line on OCR).
- Whole-page "line" boxes are dropped before OCR text is used (D-36).
- HTML sentences anchored by character offsets; English Summary marked `en`, not parsed as Japanese (D-37).
- A date whose weekday disagrees now returns the date with a warning instead of no value (D-38, superseding part of D-33).
- Segmentation changes from review bumped `EXTRACTOR_VERSION` to 0.3.0 (D-37).

### Fallbacks taken
- PaddleOCR was the named fallback and was not needed (D-36).
- NDLOCR-Lite is loaded by adding its `src/` to `sys.path`, not installed as a package, because its pins (flet, reportlab, pypdf and others) are not needed (D-36).
- Lines are flagged, never deleted, so a wrong flag can be undone (D-29).

### Missed or still open
- Pages larger than A4 are not tiled for OCR: 24% CER on 10 such pages (D-36, open questions).
- Text inside diagrams, Gantt charts and screenshots is read badly or not at all (open questions).
- OCR misreads that still look valid: 令和8年 as 令和6年, 令和 as 昭和, 円 as 門 (D-36).
- NDLOCR-Lite with a Japanese install path on Windows: not tried (D-36, open questions).
- Two-column pages interleave (4 Okayama pages); vertical text is not joined into lines (D-32, open questions).
- A heading fused to its body (Hokkaido `p3_s9`) is not split; a weekday split from its date by `<br>` is not joined (open questions).
- Mixed pages are not OCR'd; 3 of 10 hold text outside the text layer (open questions).
- PyMuPDF AGPL-3.0 licensing is unresolved; it must be settled before Phase 8 (D-08, D-28).
- Speed numbers for models are from one run and a Mac CPU, optimistic for a Windows laptop (D-34).

### Lessons
- MuPDF's default inserted spaces were the cause of the `1 6 日` case; the flag fixed it, so any replacement backend must reproduce it (D-29).
- Model output must be treated as untrusted: invented IDs, rewritten quotes, contradictory fields were all seen (D-34).
- A wrong value that still looks plausible is the failure to fear from OCR (D-36).

---

## Phase 3: Labeling and eval set

### Achieved
- Field schema 1.0.0 frozen with 23 fields, with a doc/code agreement test (D-39). Splits frozen (37 orgs: train 21, dev 8, test 8) (D-40). Label provenance states defined (D-41).
- Silver pipeline built in `eval/silver/`: two labelers, auto checks, agreement rules, review export and import (D-43 to D-47, D-49 to D-59).
- Pilot: 5 documents labeled and reviewed (roadmap Part C, D; `eval/reports/silver_pilot_*.md`).
- Gold wave 1: 4 of 5 documents labeled, reviewed and imported. The gold set is now 9 reviewed label files in `data/eval/dev/labels/` (D-68).
- Local labeler bake-off on the 5 pilot documents: Qwen3.5-9B tier 1 fields 30 of 40, Qwen3-Swallow-8B 19 of 40, LFM2.5-8B-A1B 5 of 40, LFM2.5-1.2B-JP 3 of 40, Gemini sv4 reference 32 of 40 (D-67, `eval/reports/local_labeler_bakeoff.md`).
- Security baseline: threat model and static tests (D-65). Scan tooling for restricted text (D-60, D-64).

### Changed from the plan (what, why, decision number)
- 60 dev + 40 test documents became the gold-first plan: 20 open dev documents in waves of 5, tier 1 fields always reviewed (D-61), then stopped at 9 reviewed documents; waves 2 and 3 not run (D-68). The 60 + 40 labeled-set line in the roadmap is still unchecked (roadmap Part B).
- Second labeler: Groq replaced by the local Qwen3.5-9B on every document; Groq kept only for documents Gemini may not see (restricted, unknown) (D-50). Gold waves never use Groq (D-62). Groq's 8,000 tokens a minute and 200,000 a day made it the bottleneck, and its candidate was right 10 of 37 times against Gemini's 29 of 37 in the sv1 pilot review (D-50). Later, the cloud labeler left the roadmap altogether; the code stays unused (D-68).
- Gemini: strict schema refused with HTTP 400, so it moved to JSON mode with one repair request (D-48, D-49). Its quota day is Pacific, and failed requests count against 20 a day (D-57). Capped at 3 tries per request (D-58).
- Reviewer moved from a chat to Claude Code, `reviewed_by: claude_code`, still never `human_audited` (D-55).
- Prompt frozen as sv4 for the whole run after the gate (D-58). The gate bar was 90% and Gemini got 85 of 96 (89%); it was declared passed in substance (D-58).
- A daily cap now stops one provider, not the run (D-56). The gold daemon was built to wait for quota resets (D-62, D-66).
- Repo going public: D-64 planned a fresh-history repo (old private repo stays private, `eval.repo_scan --tree-only --public` exits 0 first). The repo was rebuilt with fresh history as planned: the first commit is bb56b82 "Initial public commit" (`git log --oneline`, 2026-11-16) and the remote is origin https://github.com/yasharth-0910/Shiori.git (`git remote -v`). Whether the repo is public: no file in the repo says so, so this log does not state it. D-60 had earlier allowed pushing private with known debt.
- Local labeler stays Qwen3.5-9B, Qwen3-Swallow-8B is the non-overlap check (D-67).

### Fallbacks taken
- Gemini cap: 20 requests a day, 503s counted against it, daily-quota 429 hit on the first sv4 gate attempt (D-46, D-57). Fallback was waiting for the Pacific reset and the daemon sleeping to it (D-62).
- Gemini 503s on document `389a7520420c` on every retry on 2026-11-16 (5 of 7 requests that day). The document is parked, not relabeled; no label file exists (D-68).
- Groq parked: restricted-only after D-50, never used for gold (D-62), no longer a roadmap dependency (D-68).
- Local Qwen3.5-9B stands in as the second labeler, so every silver label carries `labeler_overlap` (D-50). Qwen3.5-9B is excluded from the Phase 4 model comparison or reported apart (D-50, open questions).
- Local shape repair: one repair request for empty `normalized` values (D-52, D-53).
- Gemini fix A (JSON mode) chosen over field groups (D-49).
- If more labeled documents are needed after Phase 5: two local voices from different families, or Claude Code reviewing every tier 1 field. Not decided yet (D-68).

### Missed or still open
- No native-speaker audit yet, so there are no `human_audited` labels. Yasharth reads at beginner level and his check does not change a label's state (D-41; roadmap Phase 3 lines on the native speaker; open questions).
- Every label is silver, reviewed by a model (`claude_chat` or `claude_code`), not verified truth (D-41, D-55).
- Silver error estimate: 6% (2 of 34 consensus spot-check items changed on review, n=34). Source: eval.silver status output, 2026-11-16, line "consensus spot-check: 34 reviewed, 2 changed (6% silver error estimate, n=34)". It is a model-reviewed estimate on a small n, not a human audit (D-41, D-43).
- Phase 3 exit (second pass over 10 random documents with under 5% label errors): not confirmed as run. The roadmap leaves the line unchecked.
- Test split labeling: not done, stays for the end (D-68; roadmap Part B).
- Translation subset of about 300 sentences: not started (roadmap Part B).
- Yasharth's pass over the labels (`review_note` only): not done (roadmap Part B).
- 60 + 40 labeled set: not done (roadmap Part B; D-68).
- PyMuPDF license unresolved (D-08, D-28; roadmap Phase 8).
- `known_debt` cleanup: 15 entries in `eval/repo_scan_allow.json` still match old history and are deleted only after the history is gone (D-64). The roadmap says dropping history is "not yet done" (roadmap Phase 8). Whether the fresh-history repo exists now: not confirmed.
- Windows 16 GB test: not run. All speed numbers are from the MacBook Air M4 (D-34, D-67; roadmap Phase 4).
- Qwen3.5-4B and Gemma 4 E4B were not in the bake-off (no standard GGUF); Nemotron Nano 9B JP was not run because `--max-calls 25` ran out first, and D-34 measured 0.6 tok/s for it on CPU (D-67; open questions follow-up bake-off).
- Pair agreement numbers, flag rate and wrong-accept numbers are not in the bake-off report (D-67).
- Local models got at most 1 of 12 list fields right; list fields are the first target for Phase 5 (D-67).
- Bake-off covers 5 documents, 3 from one Wakayama template family; it can rule models out but not rank close ones (D-67).
- 389a7520420c parked with no label (D-68). `gold_set.json` still lists 20 selected and 5 reserve documents, not the 9 reviewed (D-68).
- Splitter cuts dates and phone numbers across line breaks, so those labels carry less structure (open questions, 2026-11-16).
- Silver cloud labels are not LoRA targets until D-10's check of provider output terms is settled (D-42).

### Lessons
- A bar set without evidence behind the number (90%) had to be waived later (D-58).
- Provider quotas are per provider and have their own time zone; failures count (D-57).
- Rules written from the pilot make a comparison on the pilot optimistic (D-54).
- A local model's labels share its blind spots with the labels it helped make, so scores against them are optimistic (D-50, D-67).
- A small, fully reviewed set that can be defended beat a large silver set that was costing many quota days (D-61, D-68).
- Labeling that runs unattended needs hard stops written down first: `--max-calls`, STOP file, three failures in a row, battery (D-62).

---

## Phase 4: Baseline benchmark and model choice

### Achieved
- The eval harness `eval/run.py` exists. Its stub extractor (not found everywhere) gives the floor: 37 of 186 verified, tier 1 10 of 80.
- The rules-only extractor (`core/shiori_core/extract/rules.py`) exists and scores 84 of 186 verified, tier 1 42 of 80, on the 9 dev documents it was written from. That is not a generalization number.
- Still needed: a hold-out of reviewed documents the rules never saw, so the rules score can be read as more than a fit to those 9.
- Hybrid extractor built (2026-11-16, D-69): `core/shiori_core/extract/llm.py` answers eligibility, deadlines and required_documents with local Qwen3.5-9B, rules answer the rest, `eval.run --extractor hybrid`. Its prompts and retrieval window are tuned on the same 9 documents they are scored on, so its numbers are a fit too. Run on the 9 dev documents (`eval/reports/hybrid_dev_hybrid.md`, 8 of them notice-like): item precision 55 of 78 (71%), item recall 55 of 127 (43%), whole-field 5 of 24 (21%) against 1 of 24 for rules and 1 of 12 for the grouped bake-off (other denominator); 10 of 88 proposed items dropped by the citation check; 107 s per document and 42 s per call of model time. These are fit numbers (same documents tuned and scored, Qwen3.5-9B was a labeler of them). required_documents retrieval was widened once, after a 2-document trial found nothing under its own cues (D-69). One call (an unlabeled document's deadlines, 58f13b9c) ran 230 s and returned broken JSON: the answer hit the 2,048 token cap while looping in the unbounded `flags` array (`finish_reason` length, same output twice at temperature 0). Fixed in `llm.py`: no `flags` in the model's schema (set in code), every array bounded, a 300 s call timeout, one retry then not found, no retry for a cut answer. The same call now takes 35 s.
- Second pass (2026-11-16, D-69): a deadline's time must sit in its date's own span in the same sentence (594c3cb6 shape); prompt examples moved to unlabeled dev documents (a90497874108, 08558fc7fe0a, 5d75d4a67c71), so the leak from f19cddbd4cba is gone. Dev, 9 documents, fit numbers: item precision 55 of 78 to 54 of 79, item recall 55 to 54 of 127, whole-field 5 to 6 of 24 (`eval/reports/hybrid_dev_hybrid_v2.md`). The time rule costs deadlines whose date and time were split across two sentences by the segmenter (136dfba9 h_s79 to h_s82). Diagnostic of the 127 label items (`eval/reports/hybrid_diagnostic_dev_hybrid_v2.md`): 54 hit, 41 not in the retrieved window (32 of them required_documents), 3 not produced, 2 dropped by a check, 27 produced but wrong in value or kind. Nothing was tuned from it yet.
- Third pass (2026-11-16, D-69 addendum 2): category d (19 eligibility and 7 deadlines items) split by reading model and label side by side: eligibility 4 kind, 5 polarity, 3 split, 7 wrong sentence; deadlines 5 kind, 2 flags (`hybrid_diagnostic_dev_hybrid_v2b.md`, a re-run of the v2 code that reproduced the v2 counts exactly and saved the traces). Convention differences: 4 eligibility kind, 3 polarity, 1 deadlines kind; the other 18 are real. required_documents retrieval widened by heading cues (書類, 入札方法, 入札者に要求される事項) and nothing else: required_documents item recall 18 of 51 to 38 of 51 (precision 18 of 21 to 38 of 45), category a 32 to 0, whole-field 2 of 8 unchanged; eligibility and deadlines identical. Extractor frozen (`hybrid_freeze_dev_hybrid_v3.md`). Next: a hold-out of reviewed documents the cues never saw.
- Hold-out run (2026-11-16, frozen v3, hashes checked first, one run each): 5 open notices (58f13b9c, a81e99fe, d230e51e, 6b7142ab, 594c3cb6; no bid_instructions, no spec), model-reviewed labels, candidates from Gemini and Qwen3.5-9B so it leans toward the extractor, n small. Verified accuracy, dev-9 to hold-out: hybrid 89 of 186 (48%) to 49 of 115 (43%), rules 84 of 186 (45%) to 45 of 115 (39%); tier 1 hybrid 45 of 80 to 25 of 50; the 8 rules fields 61 of 62 to 39 of 40; list fields whole-field 6 of 24 to 4 of 15 (rules 1 of 24 to 0 of 15). List items: precision 74 of 103 to 49 of 61, recall 74 of 127 to 49 of 60. Dropped items 10 of 113 to 11 of 72; 130 to 95 s per document (different document mix). Miss categories on 60 label items: hit 49, a 1, b 2, c 0, d 8 (deadlines 6 of 19 in d). `--diagnose` counts untraced dev-9 documents as category a, so the hold-out counts were taken by subtracting the dev-9 ones (reproduces totals exactly); not edited. Side by side: `eval/reports/holdout_v3_side_by_side.md`. These five documents now count as dev for any later tuning.
- Rules v4 (2026-11-17): six more deterministic fields in `rules.py`: award_method, spec_access, submission_modes, delivery_deadline, performance_period, contracting_officer. The 14 labeled dev documents (dev-9 plus the five hold-out documents, now dev) score verified accuracy 129 of 301 (43%) to 178 of 301 (59%), tier 1 66 of 130 (51%) to 93 of 130 (72%); per field before to after: award_method 1 to 11 of 13, spec_access 0 to 6 of 13, submission_modes 1 to 12 of 13, performance_period 0 to 13 of 14, contracting_officer 3 to 12 of 13, delivery_deadline 13 to 13 of 14 (silent: no 納入期限 line in the 14). Wrong value shown stays 1 of 301 (unified_qualification, 58f13b9c, from before), hallucination 0. These are fits: the rules were written from these 14 documents and there is no unseen set for the six fields. Left out: see `eval/reports/rules_v4_side_by_side.md` (spec_access is the weakest; the four near-identical Ministry notices are labeled differently, so unreadable 交付方法 lines answer nothing). `Extracted` gained a `status` so pointers score as see_other_document. Freeze record `eval/reports/freeze_rules_v4.md`; the v3 hybrid freeze record is untouched and its hashes no longer match.
- Measurement fix (2026-11-17): `eval.hybrid --diagnose` now counts only documents with calls in the trace (`traced_rows`, test in `tests/test_hybrid_diagnostic.py`). Hold-out v3 trace: 60 label items (eligibility 27, deadlines 19, required_documents 14), hit 49, a 1, b 2, c 0, d 8, instead of 187 items and 128 in category a; this matches the subtraction written in `holdout_v3_side_by_side.md`.
- Phase 5 fix 2 (2026-11-18): the 8 required_documents items Qwen3.5-9B left out of its window: 5 were a skipped run in one flat list (28ad40ea), 3 were merged into a multi-sentence item; none truncated, capped or late. One rule line added to the required_documents prompt only. Dev, 13 rows, real runs before and after: rows right 5 to 6 of 13, items hit 50 to 56 of 65, b 8 to 2, one row went right to wrong (6b7142ab, 2 extra items). A fit, one run each (`eval/reports/phase5_fix2_required_documents.md`).
### Changed from the plan (what, why, decision number)
### Fallbacks taken
### Missed or still open
### Lessons

---

## Phase 5: Failure analysis and pipeline fixes

### Achieved
- Phase 5 design review (2026-11-18, read-only, no model, no code change): why list fields stay at 26 to 28% verified (11 of 39 for both Qwen3.5-9B after fix 2 and Gemma 4 E4B after fix 1). Of the 28 rows not right per model, rows touched / rows where it is the only cause, Qwen: label or convention 16 / 11, retrieval 4 / 0, value and kind normalization 5 / 2, validator reading one sentence at a time 10 / 2, model 7 / 2 (Gemma: 19 / 8, 4 / 0, 10 / 3, 11 / 0, 5 / 0). With the labels as they are, Qwen can reach at most 23 of 39. The proviso and electronic-kind rules are in the prompt and both models still miss them. Recommended next: settle conventions and extra items with a native reader, let the validator read the neighbouring sentence, set deadline kind and missing dates in code. Upper bounds, fit to these 14 documents (`eval/reports/phase5_design_review.md`).
- Fix 4 (2026-11-18, D-72): same-datetime, same-sentence deadline copies. On 5d75d4a67c71 Qwen3.5-9B and Gemma 4 E4B each gave 6 deadline rows for 3 events; replay on the saved traces (no model run) leaves 3 each, other models unchanged (`eval/reports/phase5_fix4_deadline_dupes.md`). Item counts only, not rescored.
- Fix 5 (2026-11-19, D-73): drop copies of a merged proviso item; a bid receipt line the model called other becomes electronic on an electronic-only notice. Replay on the saved traces (no model run) against the corrected dev labels, rows right of 42: Qwen3.5-9B 15 to 19, Gemma 4 E4B 16 to 18, no row lost (`eval/reports/phase5_fix5_copies_and_deadline_cue.md`).
- Phase 5 summary (2026-11-19, D-74): five list-field fixes, rows right of all three list fields on dev: Qwen3.5-9B 10 of 39 at the start, 19 of 42 now; Gemma 4 E4B 10 of 39 at the start, 18 of 42 now. Steps: fix 1 date recovery and polarity, fix 2 required_documents prompt line, fix 3 proviso merge and 第73条 kind (D-71), fix 4 same-sentence deadline copies (D-72), fix 5 merged-proviso copies and the bid receipt cue (D-73). The table per step is `eval/reports/phase5_summary_after_fix4.md`; fix 5 is `eval/reports/phase5_fix5_copies_and_deadline_cue.md` (Qwen 15 to 19, Gemma 16 to 18, no row lost). Part of the gain is dev label corrections (`9deb37d`, `4719503`), not code, and every number is fitted to the dev documents the models and prompts were tuned on. The 14th document adds 3 rows, so start and end do not share a denominator. The exit criterion was not met (every change moved more than 1 point; one row is 2.4 points of 42); Phase 5 is closed by decision (D-74) because the 55 rows still wrong need a native reader or a different model (`eval/reports/phase5_remaining_errors_after_fix4.md`), and the group 3 rule rested on one example and was skipped. Base model state: Qwen3.5-9B leads by one row; Gemma's license is still unverified (D-70 Open question).
### Changed from the plan (what, why, decision number)
- Exit criterion closed by decision instead of met: one row is 2.4 points on 42 rows, so a 1 point line cannot be read, and the remaining errors need a native reader or a different model (D-74).
### Fallbacks taken
### Missed or still open
- Open at the end of Phase 5 (D-74): the label or convention questions (eligibility legal or other, required_documents name boundary, extra answer items), retrieval misses (a model run is needed to measure a window change), and the categories for the non-list fields. The Phase 4 and Phase 3 leftovers are unchanged.
### Lessons

---

## Phase 6: LoRA fine-tuning

### Achieved
### Changed from the plan (what, why, decision number)
### Fallbacks taken
### Missed or still open
### Lessons

---

## Phase 7: Desktop app MVP

### Achieved
- Step 1 (2026-11-19, D-75): Electron + React + Vite shell in `app/`, PDF.js viewer, fields panel from a fixture of one open dev document, citation chip jumps to the page and draws the box. `tests/test_app_no_network.py`. Checked by screenshot at devicePixelRatio 2 (p1 title line, p4 issuer line).
- Live Processing screen (2026-11-20, D-90): events with a cursor in the status call, per-group "Now reading" cards with the sentences given to the model, one answer card per field as its group finishes (`on_field`, an optional callback in `llm.extract_lists`), cooperative cancel. Check on notice-2aa7506a with the real Qwen3.5-9B model, run through the sidecar before and after the callback: the fields JSON (23 fields: status, value_ja, citations, items, normalized, checks) is byte-identical (`cmp`), 14 fields answered both times. Real-app checks: mid-extraction cards, Cancel (Library back after 125 s: the model call in progress had to finish; sidecar logged cancel_asked then job_cancelled, no later model call), 640 px window (one column, no sideways scroll), prefers-reduced-motion (computed animation none).
- Document type from the first page (2026-11-20, D-92): `shiori_core.doctype` picks notice, bid_instructions or spec when a document is added; 105 of 113 right on the non-test corpus (a fit). The Workspace shows a "Read as" chip. The spec 4965207b still answers 0 of its 6 fields (rules do not read 委託期間 or an unlabeled title); notice output byte-identical.
- Spec rules and grouped fields (2026-11-20, D-93): on a spec the rules read the 業務の名称 title and the 委託期間 period (a ただし clause cut off), and the Workspace puts fields that do not apply to the document type in one collapsed section, out of the counts. Rules dev eval unchanged for every field and document; notice rules output byte-identical.
- Heading cues and scalar fallback (2026-11-20, D-94, D-95): 業務の名称 and 委託期間 are accepted cues, so the spec answers show Verified. One grouped model call fills scalar fields the rules missed; on dev it moved 1 row not found to right and none to wrong.
### Changed from the plan (what, why, decision number)
### Fallbacks taken
### Missed or still open
### Lessons

---

## Phase 8: Privacy hardening and packaging

### Achieved
### Changed from the plan (what, why, decision number)
### Fallbacks taken
### Missed or still open
### Lessons

---

## Phase 9: Write-up and public benchmark

### Achieved
### Changed from the plan (what, why, decision number)
### Fallbacks taken
### Missed or still open
### Lessons

- 2026-11-21 (D-97): schema 1.1.0, deadline kind `application`, two cues (公募期間, 応募期間). Dev eval stopped at 4 right-to-wrong `deadlines` rows (see Open questions); changes left in the working tree, not tuned further.

- 2026-11-23 (D-103): HTML notices in the app. Built the sidecar change, the text viewer and the highlight check for HTML (136dfba9, p-portal, dev split, open licence). Unit and sidecar tests pass. Real-app highlight check passed on 136dfba9: 8 clicks, 0 offset mismatches. The Deadlines click and the English Summary screenshot are covered in the v0.1 wrap-up checks.

- 2026-11-24 (D-112): packaging path. Packaged-mode paths, llama.ts child tracking, `scan_not_supported`, PyInstaller spec, `fetch_llama.py` with pinned hashes. Frozen sidecar (macOS arm64) gave the same fields JSON as the unfrozen one on two dev documents. OCR dropped from v0.1 (optional download after). No installer yet. A llama-server left by a SIGKILLed app is no longer cleaned up on the next start.

- 2026-11-27 (D-119): accepted the storage design. Encrypted files owned by the main process replace the SQLCipher plan; saving is off by default. Steps 0 and 1 done (`app/electron/store.ts`, not imported anywhere). Nothing is saved yet.

- 2026-11-27: storage step 2b done (delete one, delete all, startup cleanup in `store.ts`, tests only). Still not imported by app code, so nothing is saved.

- 2026-11-27: storage step 3 code and tests (`keeper.ts`, `storageBase` in `paths.ts`, single instance lock in `main.ts`). The keeper is not imported by app code. By-hand Mac check passed in a dev run (reported by Yasharth): a master key was made and survived a restart, and a second app copy did not start. Not run on Windows, Linux or a packaged build.

- 2026-11-27 (D-120): storage step 4, first part: `settings.ts` reads and writes the saved answer, tests only. The key changed from `keepDocuments` to `saveDocuments`. The rest of step 4 (the first Yes, off blocking translation updates) is not built. Nothing is saved yet.

- 2026-11-27 (D-121): storage step 5. `storage.ts` is wired into `main.ts`; the bridge has twenty functions. Tests use a fake `safeStorage`, fake settings and a temp folder, plus a one-off run of the compiled `main.js` against a stand-in Electron. Not run in real Electron; the by-hand check of step 5 is open. Do not release before steps 6 to 8.

- 2026-11-27: the by-hand check of storage step 5 passed on macOS in a dev run (reported by Yasharth): saved, found again after a restart, no text or path in the log, no readable Japanese in the store. Next is step 6, the Keychain gate (`storage_design.md` section 7).

- 2026-11-28 (D-122): tested llama.cpp ngram speculative decoding (`ngram-map-k`) on the 15 dev documents. It changed 2 of 56 answers in all three flagged runs, one document's eligibility became not found, and the time saved (7.4%) was within the gap between two unflagged runs. Dropped; the app's server flags are unchanged. Details in `speed_analysis.md` section 6.

- 2026-11-28 (D-123): storage steps 7 and 8 built in the renderer, before step 6. Plan change: no `getStorage` at startup, so a locked store is not announced until Settings opens or a document finishes (open question). Screens rendered with a fake bridge only. The update sentence is still a placeholder.

- 2026-11-28 (D-124): fixed Windows audit rows W05, W08 and W18 and the two D-123 open questions in `app/`. Plan change: `getStorage` is now asked at startup when saved folders exist. Tested with fakes only, not in real Electron and not on Windows.

- 2026-11-28 (D-126): Windows audit W03 and U1 fixed in `app/` (`child.ts`: no console window, sidecar stderr counted and never logged). The sidecar's log lines are no longer visible, in dev runs too. W01 is a design only. Not run on Windows.

- 2026-11-28 (D-125): measurement plan written (`docs/measurement_plan.md`). Plan change: Phase 6 now waits on its gates, not on D-10, and trains only on filtered Qwen self-distillation. No gate passes yet. Review gates cover open documents only (37 dev, 29 test) and count reviewed rows only. Training data is open documents only (88 from 12 train orgs today).

- 2026-11-29 (D-127): project website in `website/` for Vercel: status, honest test numbers, roadmap, direct downloads from the latest GitHub release, and a launch trailer rendered from fresh real screenshots of the app. Not deployed yet; it will live at shiori.yasharth.xyz.

- 2026-11-29 (D-128): fixed the empty Summary on real documents (the sidecar stores no English) in `app/src/summary.ts`, and shortened the welcome privacy text. Plan change: Summary lines may carry the document's Japanese. Not checked in the running app.

- 2026-12-09 (D-130): storage step 6, the Keychain gate, passed (hand run by Yasharth on a second macOS user, macOS 26.5.1): after an update the ad-hoc signed build asks for the login password once, Always Allow stops it until the next update, and the store files were unchanged. The result rests on one update, A to B; steps 12 (build C) and 13 (Finder launch) were not run, and the Finder launch moves to the hand checks. Plan change: the update sentence in Settings is shown on macOS only, because the gate never ran on Windows or Linux. Next: the hand checks of steps 7 and 8, then step 9.

- 2026-12-09 (D-131): storage step 9 passed on macOS in a packaged build of 4b20e5d launched from Finder (hand run by Yasharth): question line, Yes, two saved documents back after a restart, one Keychain prompt per update, delete one and Delete all stayed gone after a restart. A LuLu firewall check of a full session gave 0 alerts. Plan change: the privacy checklist's packet-capture line is ticked on a firewall check, with its limits written next to it; a real packet capture is still worth running. Privacy checklist: 7 of 13 ticked. Version 0.2.0-rc.1, release notes in `docs/release_notes_v0.2.0-rc1.md`. Not run: Windows, Linux, Intel Mac, the rest of the step 7 and 8 hand checks.

- 2026-12-10 (D-132): the rest of the storage step 7 and 8 hand checks passed on macOS in the installed v0.2.0-rc.1 (hand run by Yasharth): renamed original keeps its highlights, no answer writes nothing (65 files before and after), No writes only `settings.json`, delete one drops a store folder, and a canary search over the whole user data folder found no hit with no answer, No and Yes. Privacy checklist: the ephemeral line ticked for macOS only, 8 of 13 ticked. Not run: Windows, Linux, Intel Mac, the Settings switch off after a Yes. Side findings logged, not fixed: a second 件名 citation with "No section", Performance period reading its own heading on 2f2f5bd3, and "Untitled" in the Library after translation.

- 2026-12-10 (P-012): `threat_model.md` row 14 brought up to date with D-131 and D-132: the question line and Settings switch are built, and the snapshot and canary checks passed on macOS. Status now done on macOS, Windows and Linux untested. Docs only.

- 2026-12-11 (P-019): the Library title and issuer and the Summary lines now show the same English as the Fields tab, labelled as machine translation, and the Japanese until it arrives (B38, B39, `app/` only; no store or sidecar change). Checked on the open notice 2f2f5bd3 in a dev build on macOS, including save, restart and reopen. The top-bar title above an open document shows it too (follow-up the same day). Also fixed B45: the two-line clamp on a Fields card cut off the Machine translation label and its warning note.

- 2026-12-11 (P-020, D-134): v0.2.0 prepared for tagging: version 0.2.0, `docs/release_notes_v0.2.0.md`, README and website roadmap, fresh app screenshots with a new Library shot. Plan change: v0.2.0 goes out with five privacy checklist lines still open and no Windows run, which D-132 had listed as open before a final v0.2.0. The first audits found 2 advisories in Electron 44.4.5 and 42 in Pillow. Plan change the same day: Electron moved to 44.12.2 and Pillow left out of the frozen sidecar (same fields JSON with and without it on 2f2f5bd3); installer rebuilt. The packaged 0.2.0 check is Yasharth's and not done.

- 2026-12-11 (P-022): fresh dev baseline of the shipped v0.2.0 pipeline (`eval/reports/dev_baseline_v0_2_0.md`; tag v0.2.0, 15 labeled dev documents, scalar fallback on, llama.cpp b12651, Qwen3.5-9B with the pinned hash, 30 min, no failed call). Verified 228 of 324 (70%), tier 1 108 of 140, wrong shown 25, over-abstention 46 of 250, citation precision 392 of 515. The 23 Nov run named in P-010 is rules only: rules today give all 324 rows the same (212 verified). Against the last hybrid run (21 Nov, 226 verified) two rows moved: 594c3cb6 deadlines (label change `aa6b163`) and d4000027 issuer_org (D-108); all 42 list-field model calls are identical to 21 Nov. Fit numbers, not accuracy claims. Candidates, 15 / outside: B43 0 / 8 (none open), bare 名称 1 / 9, 北海道 issuer 0 / 0 (all test, nothing usable), B44 0 / 0 by rules value (the rules value on 2f2f5bd3 is the period; the heading display is not traced, look at the app). No rule, prompt, label or EXTRACTOR_VERSION changed.

- 2026-12-12 (B44): Performance period showed its heading on 2f2f5bd3 because the collapsed Fields line and the Summary line used the English of the first cited sentence (the heading). `collapsedLine` now takes the sentences and uses the one holding the value, and waits for its English (`app/src/fieldview.ts`, `summary.ts`, `Workspace.tsx`; test in `app/test/fieldview.test.ts`, invented strings). Rules, prompts and EXTRACTOR_VERSION untouched. Checked in a dev build on 2f2f5bd3: the card reads "From the date of contract conclusion until September 30, 2033 (Friday)". typecheck clean, npm test 286.

- 2026-12-12 (P-025): v0.2.1 prepared for tagging: version 0.2.1, `docs/release_notes_v0.2.1.md` (B44, B47, B31 and the two-way numbers check, counts from the P-024 section of `translate_bakeoff.md`), Current phase line. Installer built locally for macOS arm64 from the working tree (sidecar re-frozen with the new `translate.py`). Plan change: the built app was run with a throwaway `--user-data-dir` (model linked in, saving never answered Yes) instead of the installed profile, so the Keychain prompt and the upgrade over 0.2.0 were not tried. Rules, extract/, EXTRACTOR_VERSION, labels and the test split untouched.

- 2026-12-13 (P-027, D-137): `.github/workflows/windows_smoke.yml` (hand-run only) installs a release's Windows installer silently on windows-latest, checks and caches the pinned model, and runs the installed llama-server and sidecar on one open dev document (`eval/windows_smoke.py`, `tests/fixtures/pdf/wakayama_summary.pdf`). Not run on Windows yet (needs a push). Mac dry run of the installed 0.2.1: model load 8.1 s, processing 239.7 s, peak RSS llama-server 4.54 GiB and sidecar 0.11 GiB, 12 Verified / 3 Needs review / 8 Not found (`eval/reports/windows_ci_smoke.md`). A pass would not close W01 (the runner has the Visual C++ runtime) or the Windows laptop run.

- 2026-12-13 (P-030, D-138): rules now answer `item_category` (品目分類番号 digits), `contact` (問い合わせ先 / 連絡先 block; two offices: the contract office, marked Needs review through a new two_offices check), and see_other_document for `scope_summary` and `delivery_location` when their sentence is a pointer. Dev rules only 212 to 244 verified (32 up, 0 down); hybrid 228 to 261 (33 up, 0 down), wrong shown 25 to 27 (`eval/reports/rules_contact_pointer_dev.md`). Plan change: no 履行期限 pointer for delivery_deadline (no example outside the 15 dev documents). Prompts, segmentation, labels, EXTRACTOR_VERSION and the test split untouched.

- 2026-12-13 (P-031, D-139): where the Windows extraction time goes. Mac CPU-only stand-in (`-ngl 0 --device none -t 4`, b12651) on the smoke fixture: 55% reading prompts, 45% writing answers; the scalar call is reading-heavy. One setting at a time: `-fa on`, `--cache-reuse 256` and `--no-cache-prompt` gave identical answers and no measurable gain; `-ub` 256/1024/2048, `-fa off` and q8_0 KV changed answers. Two identical baseline runs differed by 34% (other load on the Mac). App flags and request options unchanged. `eval/windows_smoke.py` and `windows_smoke.yml` take extra llama-server flags and can run the sidecar from source; the driver now reports per-call server timings and an answer hash. Dev hybrid in CPU mode with today's settings against P-030 (Metal): verified 261 to 259, 3 rows lost and 1 gained, 21 of 57 list calls changed (`eval/reports/windows_speed.md`). Plan change: the done criterion "no row lost" is not met; the cause is CPU against Metal, not a setting, so nothing was changed to chase it. Not run: the Windows runner with the new inputs (needs a push), thread count on a 2-core / 4-thread machine.

- 2026-12-13 (P-032, D-140): three model-side variants against the 29 misread rows of the error budget, each a full dev hybrid run on Metal (`eval/reports/misread_variants_dev.md`). Against P-030 (261 verified): Q6_K 258 (1 misread fixed, 4 other rows broken, 24% slower, RSS 8.7 GB against 6.5 GB), reasoning on for the list calls 258 (5 fixed, 8 broken, 767 s per document against 124 s, 2 calls timed out), ask 3 times at temperature 0.7 and keep items in 2 of 3: 256 (3 fixed, 8 broken, 2.2 times slower). Bootstrap: no measurable difference for any of them; nothing ships. A rerun of the defaults matched P-030 call for call (Metal at temperature 0 is deterministic). The 11 scalar nulls share one call-level cause (3 proposals in 44 asked fields; the label sentence was in the window on all 11); a scalar prompt run without the per-field null lines is proposed, not applied. `llm.py` gains `SHIORI_LIST_THINK` and `SHIORI_LIST_VOTE`, off by default. Prompts, retrieval, rules, labels, EXTRACTOR_VERSION, app/ and the test split untouched.

- 2026-12-14 (P-035, D-141): two small fixes for v0.3.0. 問合せ先 is now a contact heading cue (the 3 dev contacts from P-030 pass `heading_cue`; rules dev run records unchanged). The top-bar Export button works: it runs the open document's own export (`app/src/TopExport.ts`), and is hidden on the Models screen. Checked in the built app with a fake bridge; no packaged build. No model run.

- 2026-12-14 (P-034): coverage over all 358 non-test documents (`eval/coverage_all.py`, `eval/reports/coverage_all_v0_3.md`). Beyond the 15 dev documents Not found goes from 36% to 65% with rules only (223 documents) and from 24% to 58% hybrid (47 train documents); correctness of the Verified answers outside dev is not measured. Biggest real causes: contact blocks under other headings, PDF city notices signed by a mayor or governor (contracting_officer 27 of 27 not found), award method and 全額免除 wording the patterns do not accept. 8 PDFs (32 pages) needed OCR. No rule, prompt, label or EXTRACTOR_VERSION change; test split not opened.

- 2026-12-14 (P-036, D-142): rule gaps across organizations in `rules.py`: 全額免除 (also after a law article) reads as waived; three award wordings (総合評価(の)方式をもって, …方法によって得られた数値の最も高い者, 最低の価格をもって…落札者とする); a city or prefecture head's page-1 signature as contracting_officer when there is no officer line. Each wording holds in 2+ organizations outside dev. Plan change: no rule for contact on HTML notices without a known heading (the office sits under 契約条項を示す場所, which the labeling guide does not count as a contact line; open question) and none for language_currency (each spelling is one organization). Dev rules 244 and hybrid 261 of 324, every record identical to P-035 and P-030. Rules coverage over 358 documents: 66 answers out of Not found (63 Verified, 3 Needs review), PDF notices Not found 72% to 68%. A first hybrid run without `SHIORI_SCALARS=1` and with the Homebrew llama-server lost one row; rerun with P-030's setup lost none. Also removed a restricted phrase from `rules_contact_pointer_dev.md` (repo scan back to 0). `eval/reports/rule_gaps_p036.md`.
- 2026-12-15 (P-033, D-143): two prompt-side experiments, neither ships. Scalar call without its per-field "null unless" lines: dev 261 to 264 verified but wrong shown 27 to 31. Eligibility text filled by code: fewer tokens, 3 dev rows broken. Both switches stay in `llm.py`, off. `eval/reports/p033_scalar_and_lean.md`.
- 2026-12-15 (P-037, D-144): the one test-split run for v0.3.0, frozen at commit df902ef. Scored run on the 10 labeled test documents (`eval.milestone --name v0_3`, SHIORI_SCALARS=1, packaged llama-server b12651): verified 94 of 190 (49%) against 82 (43%) at v0.1, wrong shown 25 (13%) against 23, 0 of 76 shown answers unsupported by their citation, over-abstention 40% against 50%; no document went down. Dev is 81% on the same rules, so the gap to unseen agencies is 32 points (27 at v0.1). Coverage on the whole test split (`eval/coverage_test.py`, new): Not found 76% with rules only and 63% hybrid (30 documents), against 65% and 58% on train and 36% and 24% on dev; the three local-government issuers (北海道, 岡山県, 船橋市) are 63 of 93 test documents and sit at 86% to 92% Not found with rules only. Plan change: `eval.run` refuses the test split on purpose, so the scored run used `eval.milestone` as in D-109; `eval/milestone.py` now saves per-field records (ids and booleans) and takes `--decisions`. Rules, prompts, labels, retrieval, EXTRACTOR_VERSION and app/ untouched. README and website numbers are listed in the report, not edited. Report: `eval/reports/test_milestone_v0_3.md`, coverage detail `eval/reports/test_coverage_v0_3.md`.
- 2026-12-15 (P-038): v0.3.0 prepared for tagging: `app/package.json` and the lockfile at 0.3.0, `docs/release_notes_v0.3.0.md` (P-030, P-035, P-036, the test numbers and the plain caveats), README table, five website bars and the roadmap Current phase line, all from `eval/reports/test_milestone_v0_3.md` (89% cites, 49% right, 13% wrong shown, 0 of 76 unsupported, 40% over-abstention). Local macOS arm64 build run by hand on two open-license HTML notices: contracting officer and contact shown, the two-office notice shows contact as Needs review, top-bar Export wrote the CSV and the .ics. One display problem found (collapsed Contact card showed its heading). Plan change: the file picker needed full-screen control, so the two notices were opened through the picker's Go to Folder box. Rules, prompts, labels, test split and EXTRACTOR_VERSION untouched. `repo_scan --tree-only --public` exit 0.
- 2026-12-15 (P-039): the collapsed Contact card line now uses the office sentence, not the heading cited first. Cause: contact's value is several lines (office, phone, email), so no one sentence held the whole value, `valueFirst` and `collapsedLine` found no match and fell back to the first citation. Fix in `app/src/fieldview.ts`: a multi-line value is looked up by its first line (`needle`); the Summary and the Fields tab share it. New test in `app/test/fieldview.test.ts`; `npm test` 289 passed, typecheck clean. Checked in `npm run dev` on 84e9d0c8: the card line shows the office and opening the card highlights the office sentence. Not run: the packaged app. core/, rules, prompts, labels, test split and EXTRACTOR_VERSION untouched.
- 2026-12-17 (P-040): reader package v5 built by `eval/audit_v5.py` into `data/cache/audit/send/` (nothing sent yet). Check sheet: new Part 1 of 48 rows (Shiori's own Verified 28 / Needs review 20 answers, open train documents only, from the coverage caches; list fields from the hybrid cache, the rest from the P-036 rules cache), then the 158 v4 rows unchanged as Parts 2 to 4. Plan change: Part 1 is 48 rows, not about 60, because the pool has 12 organizations and the cap is 4 per organization; 5 per organization gives exactly 60. Questions sheet: 18 v4 plus 10 new (P-029 x3, P-030 x4, P-032, P-036 x2; P-033 logged none), ordered by documents then organizations affected. Both files byte for byte equal on a second build; all 62 documents pass webcheck. Rules, prompts, labels, test split, EXTRACTOR_VERSION and app/ untouched.
- 2026-12-17 (P-040 follow-up): Part 1 stays 48 rows. Question 1 keeps fb226cbd (test split, the only open document with the 落札者と契約の締結を行わない clause) but is counted for that clause alone: 1 document, 1 organization, so it moves to the bottom of the order; the key notes that its answer corrects the test label only and that no rule basis outside the test split was found. Questions file and key rebuilt, identical on a second build; webcheck exit 0 on 62 documents. Check sheet unchanged.
- 2026-12-17 (P-041, D-145): OCR for scanned PDFs as an optional pinned-hash download. `packaging/build_ocr_pack.py` builds `ndlocr-lite-636d1cf.tar.gz` (138,120,958 bytes, SHA-256 3d8cb4ba...ed17, same bytes on two builds), pinned in `app/electron/registry.ts` as `OCR_PACK` with the release URL for tag `ocr-pack-1`; not uploaded yet. `download.ts` takes a list of pinned files and an install hook; `untar.ts` and `ocr.ts` unpack safely into an ASCII-only folder (`ocrDir()`, Windows non-ASCII user name falls back to `%ProgramData%\Shiori\ocr`). The sidecar gets `SHIORI_NDLOCR_DIR` at start and re-checks the files each time a scan needs them. A scanned document now shows a "Download OCR (about 138 MB)" card instead of the refusal and is processed again after the install; OCR sentences carry `ocr: true` and the field view says so. Licence text in Settings and the notices. Pillow back in the frozen sidecar, so uv.lock moves 12.3.0 to 13.0.0 (sidecar 86 to 289 MB, dmg 172 to 255 MB). Dev run on the 8 P-034 documents that need OCR: same field states, about 1 s per page (none is open license, so run locally, counts only). Local macOS arm64 build installed OCR from a local HTTPS server shaped like the GitHub release, then read a scan of an open notice with fields, highlights and the OCR note. Not done: Wi-Fi-off check, Windows, Linux, the upload. Plan change: no open document in P-034 needs OCR, so the packaged check used a synthetic image-only copy of the open Wakayama notice 2f2f5bd3.
- 2026-12-17 (P-042, D-146): three items for v0.4.0. (a) `stateOf` makes any field that cites an OCR sentence Needs review, with the OCR note as the reason (D-145's open question, answered yes). Dev run `eval/ocr_review_run.py` (`eval/reports/ocr_review_p042.md`, counts only): open image-only copy of a notice, 11 fields cite OCR, 7 went Verified to Needs review, nothing else changed; the 8 P-034 documents that need OCR, 5 moved, all citing OCR. (b) A found model is used in place: one SHA-256 read at pick time, path, size and modified time kept in `models-in-place.json`, size and time compared at each start, moved or changed means asked again; existing copies win and keep working. Dev app run on macOS: llama-server started with `-m` the original `models/` path, no .gguf or models folder in the profile, a record pointed at a missing file brought Onboarding back with the moved line. "Choose a model file from disk" uses the file in place too (same day follow-up). (c) The website privacy text names the model and the optional OCR files, a click to start each, pinned SHA-256 hashes; a test keeps the app text and the website in step. Not done: Windows, Linux, an Ollama blob in place, an unplugged drive.
- 2026-12-27 (P-044-R1, D-147): plan change: D-147 supersedes D-125's training data rule. Validated label files of the `main` group of `data/eval/train/key_plan.json` (86 train documents, open and restricted) may be exported for local LoRA training; `check`, `buffer`, dev and test never are, and D-10's provider terms record for Claude Code written targets is still open. Run 1's 10 label files audited against the full text: 10 lines changed in 7 files (8 value changes, 2 review notes only), Q28 settled except 314ec6bd delivery_deadline (kept UNSURE), `eval.validate_labels` 10 files 0 errors. `scripts/export_chatml.py` now writes the app's own calls by default (`--format runtime`: the three list calls, the grouped scalar call and one augmented scalar subset per document, gold items cut to each call's window, every answer read back through `llm.read_items` / `llm._scalar_answer` and `checks.run_checks`); sv4 stays behind `--format sv4`. 24 records from the 7 labeled main documents, 0 failed the checks, 12 window misses in `data/eval_private/train/window_misses.md` (gitignored). No model run, no cloud call; core/, sidecar/, app/, dev, test and existing tests untouched.
- 2026-12-27 (P-044-R5-R6): runs 5 and 6 of 13, 60 of 126 train documents labeled. Q31 settled. Two Run 2 labels were brought in line with the guide: d360751d and 0107de41 performance_period are now absent, because a 納入期限 line fills delivery_deadline only. Correction to Run 4: the 94521ecf tax fractions fail because normalization turns full-width 100 into `1 00`; the PDF text layer is fine (B52). A midway rules-only diagnostic sits in `data/eval_private/train/midway_diagnostic_r6.md` (gitignored, ids and counts only). Every list-field retrieval miss in `window_misses.md` is a cue miss and none is a budget cut; the biggest single gap is a スケジュール heading for deadlines.
- 2026-12-27 (P-044-R7-R8): runs 7 and 8 of 13, 80 of 126 train documents labeled (main 57 of 86, check 23 of 23). Q32 settled: point-scored proposals are best_value, and a fixed agency fee with no bidder price has no tax basis (c8448fb9 tax_basis now absent). Regional offices and bureaus (中国四国地方環境事務所, 高松国税局) follow Q31: the ministry is the org, the office goes in department. New B52 pattern: an era year with the western year in brackets before 年 is not read by `find_dates` (c9b8a031). Export: 214 records from 57 main documents, the same 2 known check failures, window misses 94 to 144. One new UNSURE (Q33, d2d48af7, a check document): a city council (協議会) as issuer.
- 2026-12-27 (P-044-R9-R10): runs 9 and 10 of 13, 100 of 126 train documents labeled (main 77 of 86, check 23 of 23; 9 main and 17 buffer left). Q33 settled: a council (協議会) that issues a notice in its own name from its own grant is its own issuing body (d2d48af7 kept, UNSURE cleared). 制限付一般競争入札 (郡山市) is labeled open_competitive, and waived_with_proviso is used for the first time (bonds waived on a condition). Export: 301 records from 77 main documents; 8 deadlines calls fail the checks, all B52 pattern 1 (split-cell time), 6 of them new (five 郡山市 notices, 95647214). Window misses 144 to 209. One new UNSURE (Q34, c74468a3): a list of two notices has no single title.
- 2026-12-27 (P-044-R11): run 11 of 13, 109 of 126 train documents labeled (main 86 of 86, check 23 of 23; the 17 buffer documents stay unlabeled in reserve). Q34 settled: a list table of several notices has no single title (c74468a3 title absent). The 9 Run 11 notices gave no UNSURE and no new B52 pattern. Export: 347 records from 86 main documents, the same 8 deadlines failures (B52 pattern 1), window misses 209 to 233. A full rules-only pre-fix diagnostic sits in `data/eval_private/train/full_diagnostic_r11.md` (gitignored, ids and counts only): main 62% verified, 4% wrong shown; every list-field window miss is a heading-cue miss and none is a budget cut. Plan change: `eval.repo_scan --tree-only --public` exits 1 since the Runs 9-10 commit (B53): two open label files share a short contract-period phrase word for word with restricted documents. The scan had passed because those files were untracked when it ran. Not fixed here: the allowlist step of D-129 needs Yasharth's yes.
- 2026-12-27 (P-045, D-148): fixes from the Run 11 diagnostic, measured on the 86 main train documents (fits, not forecasts). B53 fixed: two contract-period sentence hashes shared with open documents added to the repo_scan allowlist (18 to 20); `repo_scan --tree-only --public` exit 0, the 8 untracked Run 11 label files included. `llm.HEADING_CUES`: eligibility 資格, 応募条件; deadlines スケジュール, 日程, 日時, 実施日, 通知, 入札者に要求される事項, 電子調達 (not 期間); required_documents 申込, 応募要領, 提出, 誓約書; and issuer_org 問合せ先, 提出先, 提出場所, 申込先 for the scalar window (15 of 19 deep issuer rows back over 3 organizations, nothing pushed over SCALAR_BUDGET, no dev citation lost). B52 pattern 1: a deadline's date and time in two neighbouring cited sentences now pass (D-107 join, only as a fallback). B52 pattern 8: `find_dates` reads 令和8(2026)年; c9b8a031 performance_period gets its end date. `scripts/export_chatml.py` drops hazard records and repeats by default. Window misses 233 to 64, deadlines read-back failures 8 to 0, main_chatml.jsonl 347 to 331 records. Plan change: the wider windows uncovered 3 gold items the app cannot keep (two eligibility texts that drop a mid-item bullet, one pair of same-kind deadlines on one date), so those 3 records are listed, not written, and logged as open questions instead of fixed (only one label line was in scope). Rules-only dev identical to P-036; no model run, so the effect of the new cues on dev hybrid is not measured.
- 2026-12-27 (P-045 follow-up, D-148): dev hybrid run with the P-045 code (P-030 setup: SHIORI_SCALARS=1, packaged llama-server b12651). Against P-036 hybrid: verified 261 to 259 of 324 (1 gained, 3 lost), wrong shown 27 to 29, bootstrap no measurable difference. Cause of the 3 lost rows: on 3 national electronic notices the wider deadlines window (日時, 入札者に要求される事項, 電子調達) shows the paper-bid wording and the model labels the bid receipt bid_in_person instead of electronic. d4000027 eligibility now hits the token cap (資格 window doubled) and is Not found. Not fixed; waiting on Yasharth's choice.
- 2026-12-27 (P-045, D-148): Yasharth's decision: keep the P-045 cues as they are, with the dev hybrid at 259 of 324 (from 261). The D-73 receipt-rule extension and dropping the national-notice deadlines cues were not taken. The eligibility token-cap risk (d4000027) stays open.
- 2026-12-27 (P-046, D-149): final pre-LoRA core pass, no model run. Q35 settled (d4be5408, d69caea0 eligibility text_ja keeps the later bullets) and Q36 settled (`llm._repeats`: two kind other deadlines on one date are one only when they share a cited sentence); export read-back failures 3 to 0. List answer cap 2048 to 4096: the d4000027 window is its real 必要な資格 section, so no tighter 資格 cue shrinks it; every tighter cue set lost 0 to 3 main items. D-73 extended to bid_in_person on electronic-only notices (0 conflicts on main, but only 1 main notice qualifies). rules.py wordings from the main train documents, each in 2+ organizations, for submission_modes, title, contact, unified_qualification, issuer_org, spec_access and award_method: main rules only 1013 to 1091 of 1626 verified (62% to 67%), wrong shown 69 to 35, 0 rows down; check headline 258 to 260 of 404, wrong 8 to 8; dev 244 to 245, wrong 4 to 3, no measurable difference. main_chatml.jsonl 331 to 336 records (same bytes on two runs), window misses 64 to 63. Plan change: one-organization wordings were measured and left out (listed in D-149), so contact keeps 8 デジタル庁 `_atmark_` wrong rows and 郡山市 keeps its e-mail-guard misses; one new label question (paper bidding on request, 4 main rows). Not run: dev hybrid with the new cap and the D-73 extension.

- 2026-12-28 (P-047, D-150): Q37 settled, paper bidding allowed counts as in_person (4 label lines; main rules 1091 to 1095 verified, wrong shown 35 to 31). Frozen pre-LoRA hybrid baseline at commit ee94928: dev (rerun on mains power, `dev_p047_hybrid_power`, 0 failed calls; the battery run had one timeout and is not the baseline) 262 of 324 verified, 27 wrong shown, 24 of 250 over-abstention, 77 not found; check 272 of 404 verified, 42 wrong shown, 78 of 286 over-abstention, 180 not found, 0 failed calls (headline counts only). New `eval/train_score.py` scores main or check with rules or hybrid. Dev bootstrap vs p036 and p045: no measurable difference.
- 2026-12-28 (P-048A, D-151): plan change: no local teacher model. A first attempt (Qwen3.8-27B-UD-IQ4_XS, Apache-2.0, 14.35 GB downloaded into `models/`, a `--teacher` export mode) was dropped before any teacher answer; the LoRA targets will be written per document by an OpenAI model through Codex on Yasharth's ChatGPT account, open-licence `main` (48) and `buffer` (14) documents only, in `~/Coding/Etc/shiori-teacher/` (`scripts/codex_folder.py build|check`). `scripts/export_chatml.py` takes `--labels-dir` and `--out` (all filters on) and has `--format doc` (one record per document, fixed system text); `eval.validate_labels --labels-dir` skips only the path rule. Claude Code labels are the scoring reference, never targets or filters. Buffer labels are a reserve. Step 1 (base model on `main`, rules only against hybrid per field and call type) is `eval.train_score --records-out` plus `eval/teacher.py`, written to `data/eval_private/train/p048a_step1.md`. Step 1 result (base Qwen3.5-9B-Q4_K_M, `main`, 86 documents, 1626 rows, mains power, 275 calls, 0 failed, 10548 model seconds): rules only 1095 verified, 31 wrong shown; hybrid 1140 verified (70%), 173 wrong shown (11%), not found 1020 to 833, over-abstention 246 of 1013. The model adds 45 verified and 142 wrong shown rows (rules lose 0 wrong rows to it): eligibility +11 verified and 49 wrong shown, deadlines +5 and 47, required_documents +17 and 42, the scalar call +12 and 4 (title 1, contracting_officer 1, performance_period 2). So the wrong shown rows come from the three list calls, not the scalar call. Table: `data/eval_private/train/p048a_step1.md` (gitignored). Full suite 1188 passed.
- 2026-12-29 (P-052, D-152): model-written list items show Needs review until the user confirms the field; a call that did not finish (timeout, truncated, request failed) shows "Couldn't finish checking" with a one-call Retry, and the reason is kept through the sidecar result, the saved Library entry and the CSV Note column; the .ics leaves out Needs review events unless each is ticked in a dialog with its sentence; Verified reads "Source checked" in the UI. Plan change: the item-level error sort could not be run on `main`: the P-048A hybrid run saved only scored booleans, no trace of the model's items, and a rerun is a model run (about 3 hours), which the task excluded. `eval/list_errors.py` is written and checked on dev (24 list wrong-shown rows, 0 unexplained); it needs `--trace <name>` from a run that saved one.
- 2026-12-29 (P-052 follow-up, D-152 addendum): a saved list answer with no source flag is model-written, so it opens as Needs review; the Confirm click and deadline ticks are saved with the document beside the answer (new `saveConfirmed` bridge function, 24 in all), stay after reopening, and feed the Summary, counts and Library due date. No model run.
- 2026-12-29 (P-048A2, D-153): the 62 Codex label files were checked, 6 fail eval.validate_labels (main 6444d13c, 6e073c8a, 7cd8b37f, 9577b796; reserve 28e4e612, 6f9dfa93: a time or date not found in its cited sentences) and were left out, nothing fixed by hand. 44 main and 12 reserve files are stored in `data/eval/train/teacher_labels/` with `MANIFEST.json` and `DATASET.md` (`eval/teacher_labels.py store|compare|replay|export`). Against the Claude Code key on the 44 open main documents, Codex verified 188 of the 269 rows the base model could change (70%) against 141 for the base hybrid and 111 for rules only; list calls pooled 44 against 25 verified, wrong shown 64 against 80, so the go rule is met, but required_documents is worse than the base model (28 wrong shown against 20) and there is no Codex label for any municipal document. Policy replay on the 86 main documents: every model call adds verified rows and wrong shown rows, none passes section 5 against rules only (more wrong answers; 47 new wrong deadlines with the deadlines call). Export `teacher_chatml.jsonl` (161 records, 42 documents) and `teacher_doc.jsonl` (44), each built twice with identical bytes. D-153: the LoRA is an experimental track judged by the P-049 rule against the P-047 baseline; no production claim without a native reader audit. No model run, nothing committed.
- 2026-12-29 (P-048A3, D-151 addendum): three no-model jobs for the LoRA track. (1) `~/Coding/Etc/shiori-teacher/FIX.md` lists the 6 failing label files with every error (doc prefix, field, the date or time, cited ids, what the checker did read). Reading the numerals in the cited sentences, all 6 look like limits of the checker's reader, not wrong labels: a lot number running into the hour (6444d13c), a reserve day written as month and day only (6e073c8a, 7cd8b37f, 9577b796), an afternoon marker with a 24-hour hour (28e4e612), dates with spaces between the era characters and digits (6f9dfa93); FIX.md tells Codex not to change a value that matches its sentence. (2) `docs_restricted/` in the Codex folder holds the 38 restricted and unknown `main` documents (21 and 17) with a README section (labels to `labels_restricted/`); `scripts/codex_folder.py build-restricted` and `check` (main group only, tested). Nothing was sent. D-151 addendum: restricted documents go to Codex only with ChatGPT model training off, adapters trained on them stay local and are never shipped; D-111's reserved-rights reason is not settled by it. (3) `data/eval_private/train/teacher_chatml_v1.jsonl`: 140 records (deadlines 29, eligibility 30, scalars 40, scalars_aug 41, 42 documents), teacher_chatml.jsonl without required_documents. No model run, nothing committed.
- 2027-01-01 (P-053, D-155): the four B56 date and time forms are read; all 13 failing Codex files validate and none of the 280 broke. Rules only unchanged on dev and main; new pre-LoRA baseline equals D-150 on every headline count. The first hybrid attempt used Homebrew llama-server b11146 by mistake (wrong PATH) and was thrown away. The Codex store (D-153) still leaves the 6 open files out; re-storing them is a separate step.
