# Where the Windows extraction time goes, and which runtime settings help (P-031)

Date: 2026-12-13. Mac CPU-only runs as a stand-in for the Windows runner, then one setting at a time. No prompt, retrieval window, rule, label, test-split file or `EXTRACTOR_VERSION` (0.3.0) was changed. App defaults (`app/electron/llama.ts`, `core/shiori_core/extract/llm.py`) are unchanged: nothing tested was both faster and answer-neutral. Decision: D-139. The dev check found something else: CPU-only answers differ from Metal answers on 4 verified rows (section 4).

## Short answer

- **The time splits about evenly.** On the fixture, the Mac CPU stand-in spent 55% of model time reading prompts (109.6 s of 198.4 s) and 45% writing answers (88.8 s). Neither side dominates, so this is not a "only a shorter window would help" case. The list fields are balanced (72.0 s reading, 72.2 s writing); the scalar call is reading-heavy (37.6 s reading, 16.6 s writing).
- **No runtime setting is both faster and answer-neutral on the Mac.** The settings that keep answers byte-identical (`-fa on`, `--cache-reuse 256`, `--no-cache-prompt`) are the current behaviour under another name or do nothing. The settings that could change speed (`-ub` 256/1024/2048, `-fa off`, q8_0 KV cache) all changed the required_documents answer, some eligibility too.
- **Run-to-run noise is bigger than any setting.** The same command gave 198.9 s and 267.0 s (34% apart) with identical answers. The Mac had other load (a browser tab near one core, 7.7 GB of swap in use).
- **Thread count matters most and can only be judged on the runner.** `-t 2` against `-t 4` on the Mac: 280.6 s against 198.9 s, same answers. Reading prompts scales with cores, writing less. The runner has 2 physical / 4 logical cores; whether hyperthreads help needs a runner run (commands below).
- **Prompt cache reuse is already on and has almost nothing left to reuse.** `cache_prompt` is sent on every call; the server reused 140 of 4,458 prompt tokens (the system prompt and template of two calls). Putting the document sentences first would share at most one 521-character run on this document (about 350 tokens, once), and it changes the prompt, so it was not tried.
- **CPU and Metal give different answers.** The dev run in CPU mode (today's settings, the Windows path) against P-030 (Metal): verified 259 against 261 of 324, 3 rows lost and 1 gained, 21 of 57 list calls with different output. Bootstrap: no measurable difference (-0.62 points, -1.79 to +0.61). Not caused by any setting.
- **A max-tokens cap cannot speed up a normal document.** The longest answer on the 15 dev documents is 844 tokens (P-030 log), against caps of 2048 (lists) and 1500 (scalars). A lower cap only stops a runaway answer, and a cut answer is a lost field (`Truncated`). Not changed.

## Method

- Driver: `eval/windows_smoke.py` (the P-027 smoke run) with two new options: `--llama-args` (extra flags after the app's own; llama.cpp keeps the last value of a flag) and `--sidecar-source` (sidecar from this checkout with uv). It now reads llama-server's own log and reports, per model call, prompt tokens (processed and reused), prompt ms, answer tokens and answer ms, plus a hash of every field's answer (state, value, normalized, items, citations, checks; English left out), so runs are compared without printing any text. Tested in `tests/test_windows_smoke.py`.
- Document: `tests/fixtures/pdf/wakayama_summary.pdf` (open notice 2f2f5bd3, dev split; doc id 853c0ab3 after the re-save), the same fixture as P-027.
- llama-server: b12651 from the installed `/Applications/Shiori.app` (the same build the Windows installer carries), Qwen3.5-9B-Q4_K_M (pinned hash checked each run). CPU stand-in flags on top of the app's: `-ngl 0 --device none -t 4`. `--device none` keeps Metal out of prompt processing too (plain `-ngl 0` would still offload large batches).
- Sidecar from source (working tree after P-030). The installed 0.2.1 sidecar predates the P-030 rules, so its scalar call asks other fields; the counts here (12 / 2 / 8 / 1 see other document) differ from P-027's (12 / 3 / 8 / 0) for that reason, not because of CPU mode.
- Mac: M4 (4 performance + 6 efficiency cores), 24 GB, AC power, macOS 26.5.1. Runs one at a time, 11 in a row, 15:06 to 15:55.

Limits of the stand-in: an M4 performance core is much faster than a Xeon VM core and has far more memory bandwidth, and the Mac build also has an Accelerate BLAS device that `--device none` does not turn off. The Mac CPU run (199 to 267 s) is faster than the Mac Metal smoke run (240 s, older sidecar), so it says nothing about absolute runner times. The split and the answer-change results carry over; seconds do not.

## 1. Time breakdown, Mac CPU stand-in

Run `base1`, `-ngl 0 --device none -t 4`, the app's flags otherwise. Server timings per call ("prompt" runs from the start of the prompt to the first answer token).

| call | prompt tokens (reused) | prompt s | prompt tok/s | answer tokens | answer s | answer tok/s |
|---|---|---|---|---|---|---|
| eligibility | 1,040 (0) | 23.8 | 43.7 | 433 | 36.9 | 11.7 |
| deadlines | 1,038 (70) | 25.5 | 40.7 | 280 | 26.1 | 10.7 |
| required_documents | 1,032 (70) | 22.7 | 45.4 | 105 | 9.2 | 11.4 |
| scalars | 1,348 (0) | 37.6 | 35.9 | 143 | 16.6 | 8.6 |
| list fields | 3,110 (140) | 72.0 | | 818 | 72.2 | |
| scalar fallback | 1,348 (0) | 37.6 | | 143 | 16.6 | |
| all | 4,458 (140) | 109.6 (55%) | | 961 | 88.8 (45%) | |

Processing 198.9 s (extract 198.6 s, ingest 0.1 s), model load 6.1 s, peak RSS of llama-server 9.17 GiB (CPU mode maps the weights into RSS).

The closing run `base2` (same command) took 267.0 s: prompt 148.4 s (56%), answers 118.2 s (44%). The split held; the seconds did not.

On Metal the P-030 dev log shows 3 to 6 s per call between the last prompt batch and the first answer token. On CPU that gap is 0.15 to 0.4 s, so it does not matter for Windows.

## 2. One setting at a time

Every row adds its flags to `-ngl 0 --device none -t 4`. "Answers" compares the per-field hash with `base1`.

| run | extra flags | processing s | prompt s | answer s | answer tokens | answers | fields changed |
|---|---|---|---|---|---|---|---|
| base1 | (none) | 198.9 | 109.6 | 88.8 | 961 | baseline | |
| t2 | `-t 2` | 280.6 | 171.7 | 108.7 | 961 | identical | |
| ub256 | `-ub 256` | 236.9 | 134.8 | 101.7 | 904 | changed | required_documents |
| ub1024 | `-ub 1024` | 240.6 | 136.9 | 103.4 | 889 | changed | eligibility, required_documents |
| ub2048 | `-b 2048 -ub 2048` | 244.4 | 139.5 | 104.5 | 904 | changed | required_documents |
| faon | `-fa on` | 254.0 | 142.5 | 111.2 | 961 | identical | |
| faoff | `-fa off` | 246.5 | 144.7 | 101.4 | 904 | changed | required_documents |
| kvq8 | `-fa on -ctk q8_0 -ctv q8_0` | 262.4 | 152.9 | 109.1 | 901 | changed | eligibility, required_documents |
| cachereuse | `--cache-reuse 256` | 269.0 | 146.6 | 121.7 | 961 | identical | |
| nocache | `--no-cache-prompt` | 267.9 | 150.7 | 116.8 | 961 | identical | |
| base2 | (none) | 267.0 | 148.4 | 118.2 | 961 | identical | |

What each row says:

- **Threads.** Halving the threads made prompt reading 57% slower and answer writing 22% slower. The app passes no `-t`, so llama.cpp picks its default (the physical core count on Windows, the performance cores on the Mac). On the runner (2 physical, 4 logical) the open question is whether `-t 4`, or `-t 2 -tb 4` (all logical cores for the prompt only), beats the default. That needs the runner.
- **Batch / ubatch.** Every ubatch other than the default 512 changed answers. The required_documents answer went from 105 tokens to 48 in each case, so the counts in the Library stayed 12 / 2 / 8 / 1 but the item list is not the same. A different batch split changes floating-point sums, and at temperature 0 one flipped token changes the rest of the answer. None was faster than `base2`, the nearest run in time.
- **Flash attention.** `-fa on` gives the exact baseline answers, so the default `auto` already turns it on for CPU. `-fa off` changed required_documents.
- **KV cache type.** q8_0 K and V changed two fields. Qwen3.5-9B has only a few full-attention layers, so its KV cache is small to begin with (peak RSS 9.25 GiB against 9.17 to 9.6 for the others).
- **Prompt cache.** `--cache-reuse 256` reused nothing more (140 tokens, as in every run). `--no-cache-prompt` changed nothing either, because the request's own `cache_prompt: true` wins over the server flag. Within one document there is little to reuse: each call starts with a different system prompt or field name after about 70 tokens, and this hybrid model restores only from saved checkpoints (`docs/speed_analysis.md` section 3).
- **Noise.** Calls slowed through the sweep for both prompt and answer, including on runs whose flags cannot touch answer speed (`--cache-reuse`). `base1` to `base2` is 34%. Speed differences between rows are inside that band; answer changes are not noise (the same flags gave the same hash every time they repeated: `-ub 256`, `-ub 2048` and `-fa off` all gave hash `1840bd36`).

## 3. Max-tokens cap per call type

Not run as a setting, because it cannot change the time of an answer shorter than the cap. Answer sizes from the P-030 dev log (56 calls, Metal): largest 844, next 680, 663, 611, 574 tokens; on the fixture at most 433. Caps today: `MAX_OUT` 2048 (lists), `SCALAR_MAX_OUT` 1500 (scalar call). A cap of 1024 would leave every dev answer as it is and save time only on a runaway answer, which then becomes not found. No runaway has been seen. Left as is.

## 4. Dev hybrid run, CPU mode

The recommended settings are today's defaults, so this run checks the path Windows already takes: the app's flags plus `-ngl 0 --device none -t 4` (CPU only), through `SHIORI_LLAMA_ARGS` (new in `eval/hybrid.py`, empty by default). Same setup as P-030 otherwise: `SHIORI_SCALARS=1`, llama-server b12651 from `packaging/build/llama/macos-arm64` first on PATH, Qwen3.5-9B-Q4_K_M, the 15 labeled dev documents, label files byte-equal (SHA-256 checked by the bootstrap).

Command: `PATH=packaging/build/llama/macos-arm64/llama-b12651:$PATH SHIORI_SCALARS=1 SHIORI_LLAMA_ARGS="-ngl 0 --device none -t 4" uv run python -m eval.run --split dev --extractor hybrid --name dev_p031_cpu`, then `uv run python -m eval.bootstrap eval/reports/run_dev_p030_hybrid.json eval/reports/run_dev_p031_cpu.json`.

| | P-030 (Metal) | P-031 (CPU only) |
|---|---|---|
| Verified | 261 of 324 (80.6%) | 259 of 324 (79.9%) |
| Wrong shown | 27 | 29 |
| Rows verified, false to true / true to false | | 1 / 3 |
| Bootstrap delta, verified | | -0.62 points, 95% interval -1.79 to +0.61 |
| Model calls with identical output | | 36 of 57 (all 15 scalar calls identical) |
| Model seconds (client wall) | 1,672 | 4,084 |

**Rows lost: 3, so the done criterion "no row lost" is not met, and no setting caused it.** No flag differs from P-030 except CPU against Metal. The CPU backend sums in a different order, and at temperature 0 one flipped token changes the rest of an answer. These are the answers Windows users already get from v0.2.x; the P-027 smoke run hid it because its counts matched on one document.

Rows that changed (field and doc id prefix only):

| doc | field | P-030 | CPU only |
|---|---|---|---|
| 6b7142ab | eligibility | verified | wrong shown (proposed 10 to 7 items, kept 5 to 7) |
| 84e9d0c8 | required_documents | verified | wrong shown (proposed and kept 4 to 5) |
| a81e99fe | required_documents | verified | wrong shown (proposed and kept 4 to 3) |
| 594c3cb6 | eligibility | wrong shown | verified (kept 6 to 5) |
| 136dfba9 | eligibility | marked hallucinated | not marked (still not verified) |

Calls whose output changed but whose row score did not: f19cddbd eligibility; 58f13b9c required_documents; a81e99fe eligibility and deadlines; 136dfba9 eligibility; d230e51e required_documents; 6b7142ab required_documents; 84e9d0c8 eligibility and deadlines; 5d75d4a6 eligibility and required_documents; a13baaac required_documents; 563042df eligibility and required_documents; 4b0b9d82 required_documents; d4000027 deadlines; 28ad40ea deadlines. None failed, none was retried, none was cut at the token cap.

Time: 2.4 times the Metal run on the same Mac, with the other load described above. Not a Windows estimate.

These are fit numbers on the 15 documents the prompts were tuned on (D-96), scored against model-reviewed silver labels (D-41). The verdict of the bootstrap is "no measurable difference"; the 3 rows are listed because the task asked for every change.

## 5. Recommendation

- **Keep the app's llama-server flags and request options as they are.** Nothing measured here is both faster and answer-neutral. Batch size, flash attention off and KV quantization all change answers, and the answer-neutral ones change nothing.
- **Measure threads on the runner before changing anything.** It is the only lever left that cannot change answers in principle (thread count does not change the batch split, and `t2` gave identical answers here), and its effect on a 2-core / 4-thread VM cannot be stood in for on a Mac. Run 2 below decides it. If `-t 2 -tb 4` or `-t 4` is clearly faster on two runs, the change in `buildArgs` would be Windows-only and needs its own dev check.
- **Windows answers are not Mac answers.** CPU against Metal moved 4 verified rows on the dev set and changed 21 of 57 list-field outputs (section 4). Any future Windows-only flag has to be judged against a CPU-mode baseline (`run_dev_p031_cpu.json`), not against the Metal P-030 run, or the backend difference is blamed on the flag.
- **The real cut is fewer tokens, not flags.** At these rates the time is the 4,458 prompt tokens and 961 answer tokens of four calls. The options with the most effect are in `docs/speed_analysis.md` section 5 (compact JSON output, short sentence ids, skipping the scalar call where it never helps). All of them change prompts or grammar, so they are outside this task.

## 6. Windows runner commands

The workflow file and the driver must be pushed first: `workflow_dispatch` runs the YAML and the checkout of the ref you name, and the workflow is already on `main` (P-027), so pushing these changes to `main` is enough; with `--ref <branch>` the branch's copy of both files runs instead. All three runs use the v0.2.1 installer; the timing breakdown comes from the driver, so it works with the installed sidecar too.

```bash
gh workflow run windows_smoke.yml --ref main -f tag=v0.2.1
```

```bash
gh workflow run windows_smoke.yml --ref main -f tag=v0.2.1 -f "llama_args=-t 4"
```

```bash
gh workflow run windows_smoke.yml --ref main -f tag=v0.2.1 -f "llama_args=-t 2 -tb 4"
```

To run the current sidecar code instead of the installed one, add `-f sidecar_source=true` (uv installs the project's dependencies on the runner first; that time is not counted). Then:

```bash
gh run list --workflow windows_smoke.yml --limit 5
```

```bash
gh run watch <run id>
```

```bash
gh run download <run id> -n windows-smoke -D windows-smoke-<run id>
```

Each `windows_smoke.json` has `time_split` (prompt and answer seconds for the list calls, the scalar call and all), `calls` (one row per model call) and `answers_sha256` (same hash, same answers). Run each twice: a CI VM is noisy too.

## What this does not show

- The Windows split. The Mac stand-in has much faster cores and memory; the runner may lean further toward prompt reading (compute) or toward answer writing (memory bandwidth). Run 1 above answers it.
- Hyperthreads, AMX on the runner's Xeon, or OpenMP thread settings of the Windows build.
- Any document but the fixture for the sweep (the dev run covers 15 documents for the CPU path only).
- Whether the changed required_documents answer under `-ub` / `-fa off` is better or worse. Not scored: those settings were dropped for changing answers at all.
