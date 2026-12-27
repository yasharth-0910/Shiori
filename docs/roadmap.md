# Roadmap

## Current phase

**v0.4.0 is ready to tag (2026-12-18, P-043): scanned PDFs are read with an optional pinned-hash OCR download (P-041, D-145), an answer that cites an OCR sentence shows Needs review, and a found or chosen model file is used where it is (P-042, D-146). Extraction on text-layer documents is unchanged, so the test numbers below are still the v0.3.0 milestone ones. See the v0.4.0 release notes for what was checked. v0.3.0 was released on 2026-12-15 (P-038): rules for contact, item_category and pointer answers (P-030, D-138), the 問合せ先 cue and a working top-bar Export (P-035, D-141), and 全額免除, three award wordings and the head-of-body officer (P-036, D-142). One test-split run on 10 unseen documents (P-037, D-144, `eval/reports/test_milestone_v0_3.md`): 49% right (94 of 190, v0.1 43%), 13% wrong shown, 0 of 76 shown answers unsupported by their citation, 40% of existing answers still Not found (50 of 126, v0.1 50%); dev is 81% on the same rules, so the gap to unseen agencies is 32 points. The labels are silver and not yet read by a native reader. A local macOS arm64 build was made from the working tree; see the release notes for what was checked by hand. v0.2.1 was ready to tag on 2026-12-12 (P-025): a field no longer shows its heading in place of its value (B44), 100分のN reaches the model as N% (B47), comma numbers are read whole (B31), and the translation numbers check looks both ways (D-136). A local macOS arm64 build showed 10% for a 100分の10 sentence; no other packaged check was run. v0.2.0 was tagged on 2026-12-11 (D-134): the saved, encrypted Library, and English in the Library, Summary and top bar. The open privacy checklist lines and the Windows run stay open. v0.1.0 was released on 2026-11-24. The app is built end to end: Processing, Workspace, Summary, Deadlines, Export (CSV and .ics), HTML notices, and first-run onboarding with a model scan and a pinned-hash download (D-99, D-100, D-103, D-115). Installers come from electron-builder in CI for macOS arm64, macOS Intel, Windows and Linux (D-112 to D-114); only macOS arm64 has been run by hand, the other three are built in CI and untested. Phase 5 is closed by decision (D-74). Phase 6 is not started (it waits on the gates in `measurement_plan.md`, D-125). Not done: the Windows 16 GB run, the base-model decision entry, the native-speaker audit and and the test split labeling (D-68); scanned PDFs were refused with a message (D-112) until v0.4.0. v0.2.0-rc.1 (2026-12-09, D-131) adds opt-in encrypted saving (D-119, D-123): the Keychain gate passed with one login-password prompt per update (D-130), and the packaged checks of storage step 9 passed on macOS only; saving is untested on Windows and Linux. A LuLu firewall check of a full session found no outbound connection (not a packet capture). The step 7 and 8 hand checks (no answer, No, renamed original, snapshot and canary search) passed on macOS on 2026-12-10 (D-132). Next: the Windows 16 GB run and answers checked by a native reader; then sharper lists (Phase 6, behind its gates). See "After v0.1" below.**

Measurement protocol, label counts, reader sheet spec and LoRA gates: [`measurement_plan.md`](measurement_plan.md) (2026-11-28).

Update this line whenever a phase's exit criteria are met. Don't start the next phase's heavy work early, except where noted as parallel.

## v0.1 plan (2026-11-21)

Exit for v0.1: a tester installs it on a Mac, adds a tender PDF with Wi-Fi off, sees English fields where every citation highlights the right Japanese text, and exports a CSV and a calendar file. The README carries real numbers, including a test-split run.

The phase checklists below stay as they are. This plan says which parts of them get done, in what order, over six weeks.

| Week | Dates | Work |
|---|---|---|
| 1 | 21 to 27 Nov | **Phase 5 close-out:** notice_date guard; precision audit of the remaining rule fields against the Gemini references; list-field comparison against Gemini (a long model job, run in the morning); issuer rules for bid instructions and specs. Done when no known wrong Verified answer remains on the 50 documents and the coverage table is re-run. **Phase 7:** Yasharth checks click-to-highlight by hand (10 citations on 3 documents); the wrong highlights are listed and fixed. **Phases 3 and 9:** a framing paragraph (public tenders are the test bed, confidential documents are the target users), the hold-out rule, and the Later list. Native-reader outreach starts this week. |
| 2 | 28 Nov to 4 Dec | **Phase 7:** ~~Deadlines tab~~ (done 2026-11-22) and ~~Export (CSV and .ics)~~ (done 2026-11-22); ~~opening HTML notices (181 documents today)~~ (done 2026-11-23, D-103; real-app check passed on 136dfba9: 8 clicks, 0 offset mismatches). |
| 3 | 5 to 11 Dec | **Phases 7 and 4:** Setup and model-download screen with pinned URLs and SHA-256; the Wi-Fi-off test; the Windows 16 GB run. |
| 4 | 12 to 18 Dec | **Phase 3:** the section-path fix and the one EXTRACTOR_VERSION bump, then freeze the rules. Label a small test set of about 10 documents with the same silver plus review process, excluding 52bba5f9 when choosing the test documents to label and run (D-102). A native-reader review of a sample. |
| 5 | 19 to 25 Dec | **Phases 4 and 9:** one test-split run for the milestone report (fixes only for bugs, never for tuning); archive old runs in `eval/reports/`; README with real numbers; demo video with Wi-Fi off. |
| 6 | 26 Dec to 1 Jan | Buffer. **Phase 8:** a Mac installer if easy; repo history cleanup. Outreach to a Japanese engineer with the demo. v0.1 to a first outside tester. |

Cut order if time runs short: Windows installer and Windows polish first, then test labels down to 5 documents, then video polish. Never cut the highlight check, Export or the hold-out run.

Hold-out rule (D-96): a new rule needs an example from outside the 15 dev documents. The test split is run once, for the milestone, after the rules freeze.

## After v0.1

From the open questions in `docs/decisions.md` (numbered there, not repeated here): the labeler `schema_valid` versus `repair` mismatch, the roster and spec_access pointer questions, the Hokkaido numbering check, the two-office contact rule, the weekday typo in the Okayama notice, `contact.phone` copying, issuer_org for schools and centres, cover-line issuers, and the pending dev relabel to kind `application` (answers not yet imported, so the old-label reports are stale).

Also:

- Library persistence: processed documents are kept only in memory and are gone after a quit or reinstall (found 2026-11-24). Done in v0.2.0: saving is built (D-119, D-123) and storage steps 6 to 9 passed on macOS (D-130 to D-132). Windows and Linux are untested.
- Windows 16 GB run.
- Native review of the 5 test items settled by rule.
- Line-join and section-path fix, with an EXTRACTOR_VERSION bump.
- Title cue misses: need a new example from outside the 15 dev documents (D-96).
- ~~Use models in place instead of copying them (D-115).~~ Done in P-042 (D-146).
- ~~Optional OCR download.~~ Built (P-041, D-145); the release asset `ocr-pack-1` is uploaded; Wi-Fi-off, Windows and Linux are untested.
- Models page restyle.
- Orphaned llama-server after a force-quit (D-112).
- Spacing gap on the model scan results screen.

## v0.3.0 starting point (2026-12-11)

Dev baseline of the v0.2.0 pipeline: [`eval/reports/dev_baseline_v0_2_0.md`](../eval/reports/dev_baseline_v0_2_0.md). Verified 228 of 324 (70%), wrong shown 25 (23 of them in deadlines, required_documents, eligibility), over-abstention 46 of 250, on 15 documents the rules were written from. Compare every v0.3.0 rule change against `run_dev_baseline_v0_2_0.json` (hybrid) or `run_dev_baseline_v0_2_0_rules.json` (rules only) with `eval.bootstrap`. Rule candidates and their counts outside the 15 (D-96):

- B43 (`１ 件名`): 8 documents outside the 15, none open; B43 changes extraction, so it waits for the unfreeze and an EXTRACTOR_VERSION decision.
- Bare 名称 title heading: 9 outside the 15 (5 open); needs the reader's answer (Q18) first.
- 北海道 issuer (B07): no usable example, every 北海道 document is test split.
- B44: not a rules value problem on 2f2f5bd3; check the app side first.

## Ground rules for the whole plan

- Each phase has exit criteria. A phase is done when those are met, not when the code "looks finished".
- Nothing in the app gets built on top of an unmeasured pipeline. Measure first, then build UI around what works.
- Yasharth has placement season and applications running through Oct 2026 (OIST deadline 15 Oct). Phases 0 to 2 are light enough to fit around that. Heavy work starts after.

---

## Phase 0: Repo setup

- [x] `pyproject.toml` with uv, ruff, pyright, pytest configured
- [x] Package skeletons: `collector/`, `core/shiori_core/`, `eval/`, `training/`, `sidecar/` (empty `__init__.py` + README each)
- [x] `data/` layout from `data/README.md`, with `.gitkeep` files where needed
- [x] `.gitignore` confirmed (raw PDFs, models, venvs, node_modules ignored)
- [x] Import-boundary test: fails if `core/` or `sidecar/` imports from `collector`, `eval`, `training`, or any cloud SDK (`anthropic`, `openai`, `google`, `requests` to non-localhost is checked later in privacy tests)
- [x] CI-free is fine for now; `uv run pytest` passing locally is the bar

**Exit:** `uv sync && uv run pytest` passes on the Mac.

## Phase 1: Collect public tenders

Goal: a real, varied corpus of Japanese tender PDFs with clean provenance.

- [x] Verify each source in `docs/sources.md` is reachable and note how documents are linked (direct PDF, listing page, search UI)
- [x] Write `collector/` scripts per source, following the etiquette in `CLAUDE.md`
- [x] Target corpus: **150 to 200 documents** across **at least 15 issuing organizations**, including:
  - [x] National ministries and agencies (調達ポータル linked notices, ministry procurement pages)
  - [x] At least some IT/system procurement (システム, 運用保守, 開発 in the title). These matter most for the software-vendor use case
  - [x] Local governments (prefectures, designated cities) for format variety
  - [x] WTO-covered notices that have a JETRO English counterpart (useful cross-check, see sources.md). Met through D-26: the English Summary inside p-portal WTO notices
  - [x] ~~At least 15 scanned (image-only) PDFs~~ Replaced by D-23: no scans turned up in current tenders. Keep any real image-only or outlined-text PDF found (one so far, Toyama) for the OCR test set
  - [x] Bundles where possible: 入札公告 + 入札説明書 + 仕様書 for the same tender
- [x] Manifest rows for every file (`data/manifests/documents.jsonl`)
- [x] `collector/report.py` prints corpus stats: docs per org, per doc type, text-layer vs scanned, page count distribution
- [x] Spot-check 10 random files open correctly and match their manifest rows

**Exit:** corpus stats report committed to `data/manifests/corpus_report.md` and meets the targets above.

Closed 2026-10-02: 519 documents, 37 organizations, 21 of them with 5+ documents (target read as 15 orgs with 5+ each), 47 complete bundles, 224 IT documents by D-27. The JETRO item is met through D-26: 46 WTO notices from p-portal, 38 with the English Summary inside the notice. Spot check in corpus_report.md.

## Phase 2: Extractor (PDF -> sentences with IDs and boxes)

This comes before labeling because labels point at sentence IDs.

- [x] `core/shiori_core/ingest`: open PDF, detect text layer vs scanned per page
- [x] Text-layer extraction with character-level bounding boxes
- [x] OCR path for scanned pages (NDLOCR-Lite first, PaddleOCR as fallback), line-level boxes (D-36: NDLOCR-Lite works, no fallback needed)
- [x] Rendered-scan OCR test set (D-23): render pages of text PDFs to images, keep their text layer as ground truth, plus the real image-only/outlined-text PDFs found in Phase 1. Script it so it can be rebuilt (`eval/ocr_report.py`, 200 pages at 200 dpi, clean and degraded; one DPI, not several)
- [x] Header/footer removal (page numbers like "- 3 -", repeated org names)
- [x] Normalization with offset map (see japanese_rules.md section 1)
- [x] Segmentation into sentences/items with stable IDs (`p{page}_s{n}`)
- [x] Section parser for 公用文 numbering (第1 / 1 / (1) / ア / (ア)) so each sentence knows its section path
- [x] Debug renderer: `uv run python -m shiori_core.debug_render <doc_id>` writes a PDF/PNG with every sentence box drawn and labeled
- [x] Tests on at least 5 real documents, including 1 rendered or outlined-text page (D-23) and 1 with tables
- [x] HTML ingest for p-portal notices and tender pages, sentences anchored by character offsets (D-37)
- [x] English Summary handling: `Sentence.language`, Summary heading path only (D-37)

**Exit:** debug renders for 20 random docs look right (boxes on the right text, sensible sentence breaks, section paths correct). Extraction failures are logged by type in `docs/decisions.md` open questions.

Closed 2026-10-02: Yasharth checked the debug renders. Every box above is ticked; limits found are in the open questions (A3 pages, diagram text, OCR digit and era misreads).

## Phase 3: Labeling and eval set

Labels are silver, not gold. Yasharth reads Japanese at beginner level, so no label he checks counts as human-verified. The provenance states (D-41) say what each label has been through; only a native speaker's review makes a label `human_audited`.

Part A: schema, splits, formats (no cloud calls, no labeling)
- [x] Field schema frozen as 1.0.0 in `docs/field_schema.md` and `core/shiori_core/fields.py`, with a doc/code agreement test (D-39)
- [x] Label file format and validator (`eval/label_format.py`, `uv run python -m eval.validate_labels`), documented in `eval_protocol.md` and `data/README.md` (D-41)
- [x] Org-level split frozen in `data/eval/splits.json`, constraint checks in `data/eval/splits.md`, frozen-copy test (D-40)
- [x] Label set `data/eval/label_set.json`: 60 dev + 40 test documents, seeded and stratified, report in `data/eval/label_set.md` (D-40)
- [x] Decisions for the freeze, provenance, splits and seeds, cloud pre-labeling (D-39 to D-42)

Part B: labeling (needs cloud calls; check provider terms first, D-42)
- [x] `labeler` module: shows a document's sentences with IDs and writes label lines (`eval/silver/`; pilot run)
- [x] `silver_pipeline`: pre-label with two labelers, run the auto checks, set `agreement` (terms in D-42; run on the pilot and gold wave 1)
- [x] Model review (`claude_chat`, later `claude_code`) of disagreements and failed checks (pilot and gold wave 1)
- [ ] Yasharth's pass with the heading cues, normalized values and the English Summary (`review_note` only; does not change the state)
- [ ] Find a native speaker for a sample (open question); only their review gives `human_audited`
- [ ] 60 dev + 40 test documents labeled for all 23 v1 fields, all files passing `eval.validate_labels` (not done: D-61 replaced it with the gold set, and D-68 stopped it at 9 reviewed documents; the test split is labeled at the end)
- [ ] Translation subset: ~300 sentences with reference English, for hover translation scoring

Part C: pipeline v2 from the pilot review (D-46, D-47; no labeling calls)
- [x] Text fields accept `see_other_document` with a ref; F-0029 imported
- [x] `docs/labeling_guide.md`, sent in the sv2 prompt
- [x] Providers run independently; one ledger for every request; backoff and `provider_unavailable`
- [x] Per-field strict schema, field groups for Groq, chunk merging, ellipsis tolerance, cue fix
- [x] Agreement relaxations replayed on the 37 reviewed items; 3 switched on
- [x] Review export with C and `mapping.json`; `reviewed_choice`; `review-stats`; pilot mapping recovered
- [x] sv2 pilot: 28ad40ea4b1f and 4c40bbd831fe for real, the 3 reviewed documents in comparison mode (`eval/reports/silver_pilot_sv2.md`, D-48)
- [x] Answer F-0022 (563042df9941 notice_date) so that document's label file can be written (answered absent, `pilot-extra2.txt`)

Part D: pipeline v3 from the sv2 pilot (D-49 to D-51)
- [x] Gemini in JSON mode, forms generated from `fields.py`, one shape repair request through the ledger
- [x] Second labeler: local Qwen3.5-9B on every document; Groq only for restricted and unknown documents; `labeler_overlap` on every Qwen-assisted label; `--local-fallback` removed
- [x] Local model: output cap 8,192 bounded by the context, field groups under 60% of it, truncations recorded and not retried
- [x] Groq: `json_validate_failed` part retried once as two half field groups
- [x] Labeling guide sv3: org rule for local bodies (教育庁 is a department), answer forms
- [x] 4c40bbd831fe: delivery_deadline reopened with Qwen's answer as C (`reopen`); F-0039 still flagged
- [x] sv3 pilot: 28ad40ea4b1f for real, the 3 reviewed documents in comparison mode (`eval/reports/silver_pilot_sv3.md`, D-51)
- [x] Decide on a shape repair for the local model (it left `normalized` null on 2 of 4 pilot documents): D-52, plain message D-53
- [x] Review the exported flags of 28ad40ea4b1f and 4c40bbd831fe (F-0039 last, `pilot4.txt`; all 5 pilot label files validate)

Part E: sv4 and review in Claude Code (D-54, D-55; no labeling calls)
- [x] Prompt sv4 for every labeler: the pending guide rules, the client-organization rule for issuer_org and the contact vs delivery place rule in the prompt; one grouped local call, focused calls behind `--local-focused`; repair message for a present entry with no citations
- [x] Each pre-labeler records its own prompt version
- [x] Reviewer `claude_code`, `docs/review_session.md`, UNSURE notes listed on import, `calibrate`
- [x] Dev run plan and review-item projection (`eval/reports/dev_run_plan_sv4.md`)
- [ ] Dev run (after Yasharth's go-ahead): the 5 pilot documents first as an sv4 gate, then the daily selections of the plan
- [ ] Calibrate the first Claude Code batches against a chat review of the same batch

**Exit:** all label files pass the validator, and a second pass over 10 random documents finds fewer than 5% label errors (a native speaker if one is found, otherwise a different model, reported as silver). Silver cloud labels are not LoRA targets until D-10 is resolved.

## Phase 4: Baseline benchmark and model choice

- [x] Eval harness (`eval/run.py`): runs pipeline config on a split, writes JSON + markdown report
- [x] Extraction pipeline v0 (candidate retrieval by heading cues + LLM extraction with JSON-schema constrained output + deterministic normalization + citation verification)
- [x] Run 5 to 7 candidate models from `docs/sources.md` on **dev** (list fields, 8 models plus Qwen3.5-4B and Gemma 4 E4B in D-70; `eval/reports/model_compare_list_fields.md`)
- [ ] Record per model: verified field accuracy, citation precision/recall, hallucination rate, latency per doc, peak RAM, model file size, license (partly: accuracy, wall time and license are recorded for the list fields; the full table, peak RAM included, is not confirmed)
- [ ] Run the best 2 on Windows 16 GB CPU-only (borrow a machine if needed) for latency

**Exit:** a decision entry in `docs/decisions.md` naming the base model, with the benchmark table attached.

## Phase 5: Failure analysis and pipeline fixes

- [ ] Categorize every dev-set error (list fields done in `eval/reports/phase5_design_review.md`, `phase5_remaining_errors_after_fix4.md` and the wrong-value report; the other fields not) (extraction, segmentation, retrieval miss, model misread, normalization, verification false reject)
- [x] Fix the non-ML causes first (rules, retrieval, prompts, glossary) (fixes 1 to 5 done on list fields: unpaired deadlines, required_documents prompt line, eligibility proviso and 第73条 kind, same-sentence deadline copies, merged-proviso copies and the bid receipt cue; the rest needs a native reader or a different model, D-74)
- [x] Re-run dev after each change; keep a changelog of score movements in the report folder (`eval/reports/phase5_fix*` and `phase5_summary_after_fix4.md`; fixes 3 to 5 are replays on saved traces, not new model runs)

**Exit:** two consecutive changes give under 1 point of improvement, meaning the cheap fixes are exhausted. **Closed by decision, not met (D-74):** each row is 2.4 points on 42 rows, so the 1 point line cannot be read; the remaining errors need a native reader or a different model.

## Phase 6: LoRA fine-tuning

Gates and training data rule: [`measurement_plan.md`](measurement_plan.md) section 6. Targets are the validated label files of the `main` train group, exported by `scripts/export_chatml.py` (D-147, which supersedes D-125); `check`, `buffer`, dev and test are never exported. D-10's provider terms record for Claude Code written targets is still open, and the gates decide whether an adapter is used.

- [ ] Build training set from **train split only**: numbered sentences -> JSON fields with sentence IDs
- [ ] Check data provenance and terms (see decisions.md) before using any cloud-model-generated targets for training
- [ ] Train with `mlx-lm` on the Mac (fallback: Colab/Kaggle GPU)
- [ ] Merge adapter, convert to GGUF, quantize (Q4_K_M first)
- [ ] Evaluate quantized model on dev, then run test once for the milestone

**Exit:** fine-tuned quantized model beats the best baseline on dev by a margin worth the effort (aim for 5+ points verified field accuracy), and test confirms it.

## Phase 7: Desktop app MVP

Can start in parallel once Phase 2 is done, using gold labels as fake model output, because the viewer and highlight logic don't depend on the model.

- [x] Electron shell, React renderer, strict CSP, contextIsolation on, nodeIntegration off
- [x] Main process spawns sidecar and llama-server on 127.0.0.1 with random ports and a session token
- [x] PDF.js viewer with highlight overlay from stored boxes
- [x] Fields panel: English value, status (verified / not found), citation chips
- [x] Click citation -> jump to page, highlight, show original Japanese + on-demand English for that sentence
- [x] Executive summary panel generated from verified fields only
- [x] Progress reporting while a document processes
- [x] Model registry, automatic llama-server and model discovery, model picker with info card (D-99, 2026-11-22)
- [x] Setup and model-download screen: pinned URLs and SHA-256, one network file (`download.ts`), renderer request filter (D-100, 2026-11-22). Not yet done: a real download of a full model with the hash check, and the Wi-Fi-off run after it

**Exit:** a full tender processes end to end on the Mac with Wi-Fi off, and on a Windows 16 GB laptop.

## Phase 8: Privacy hardening and packaging

- [ ] Everything in the `docs/privacy.md` checklist passes (2026-12-10: 8 of 13 ticked, D-132)
- [x] Encrypted per-document storage, crypto-shred delete, ephemeral mode (built, D-119 to D-124; storage step 9 passed on macOS 2026-12-09, D-131; Windows and Linux untested; the ephemeral snapshot check passed on macOS 2026-12-10, D-132)
- [ ] Network activity screen
- [ ] Packaging: sidecar via PyInstaller, llama-server binaries per OS, signed builds if possible
- [x] License review of every shipped component (PyMuPDF decision settled: AGPL-3.0, D-110; items marked unconfirmed in D-110 stay open)
- [x] Replace real examples from restricted documents in the working tree with open-license ones: `uv run python -m eval.repo_scan --tree-only --public` exits 0 (D-64, D-129)
  - Git history: rewritten in place on 2026-12-09 instead of a fresh repo (D-133); tags v0.1.0 to v0.1.2 moved. On 2026-12-11 plain `--public` exits 0 with history, known debt 0 entries. Still open: GitHub Support purging cached views of old commits (requested 9 Dec).

**Exit:** privacy checklist all green, installers for Mac and Windows.

## Phase 9: Write-up and public benchmark

Packaging for v0.1 (D-112). The generic "Packaging" line of Phase 8 above is done here for v0.1; it stays unchecked there until an installer exists.

- [x] Packaged-mode paths (sidecar, llama-server, models in userData) as tested pure functions; llama.ts tracks its own child
- [x] Scans refused whole with `scan_not_supported` and a plain message; OCR deferred to an optional pinned-hash download after v0.1 (built in P-041, D-145)
- [x] `packaging/sidecar.spec` (PyInstaller onedir); frozen sidecar answers `/health` and gives the same JSON as the unfrozen one on two dev documents
- [x] `packaging/fetch_llama.py` and `packaging/llama_pins.json` (b12651, four targets, SHA-256 pinned)
- [x] electron-builder config that copies `dist/sidecar/shiori-sidecar` and the flattened llama folder into `resources/`, and builds an unsigned macOS arm64 app
- [x] Run the packaged app on macOS arm64 with Wi-Fi off; pdf.js worker and cMaps load from the bundle
- [x] macOS Intel, Windows x64 and Linux x64 builds: built in CI, untested
- [ ] Frozen build on Windows 16 GB laptop (not tested)

- [ ] Public README with real numbers and limitations
- [ ] Publish the eval set (public documents, labels, scripts) if source terms allow
- [ ] Short technical write-up / blog post
- [ ] Demo video (Wi-Fi off, process a tender, click through citations)

## Later (not v1)

- More document types: contracts (契約書), meeting minutes, emails
- Korean and German adapters on the same pipeline
- MCP server exposing the local document store to other local tools
- Agentic workflows (compare two tenders, draft a bid/no-bid checklist)

Parked after the v0.1 plan (2026-11-21), one line each on why:

- Phase 6, LoRA on a small model: waits on the gates in `measurement_plan.md` (D-125, superseded for training data by D-147; D-10's terms record is still open), and rules gave larger gains than the model changes did.
- Phase 10, full document translation: it is a reading aid and not needed for the v0.1 exit; it starts after Phase 9 (D-78).
- Bundle reconciliation (a Q&A overriding the notice): needs links between documents of one tender, and v0.1 reads one document at a time.
- Pluggable schemas: the 23 v1 fields are still being fixed by the audit, so opening the schema to other users would freeze it too early.
- "Other notable terms" field: the model lists a few conditions that none of the 23 fields cover, each with a citation checked by the same code, always shown as Needs review, schema 1.2.0 additive. Parked because it needs a schema bump, adds noise on small models and cannot be measured without labels. First item after v0.1.

## Phase 10: full document translation

Final goal, after everything above. Starts only when Phase 9 is done (D-78). Field extraction stays Japanese-first with code-verified citations; this phase adds a reading aid next to it, not a replacement.

- [ ] Sentence-aligned machine translation of every sentence in a document (one English line per sentence ID)
- [ ] Japanese and English shown side by side in the app
- [ ] Every English line labelled as machine translation
- [ ] The original Japanese is always visible, never replaced
- [ ] Translation quality measurement: p-portal English Summaries as a reference for the passages they cover, plus review by a native Japanese reader (a bilingual reviewer is needed before this phase starts)
- [ ] Model decision: which model translates, with its license noted in `docs/decisions.md` before it enters `core/`

**Exit:** a full tender translates sentence by sentence on the dev machine and a 16 GB Windows laptop with Wi-Fi off, quality is measured and reported with its limits, and the app labels all of it as machine translation.
