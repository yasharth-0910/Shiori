# Windows CI smoke run of the published installer (P-027)

Workflow: `.github/workflows/windows_smoke.yml` (run by hand only, `workflow_dispatch`). Driver: `eval/windows_smoke.py`. Decision: D-137.

**Status: run once, 2026-12-13 (run 49027282803, job 150802695367, 19 min 27 s in all).** The Windows build installed silently, started, processed the notice and gave the same field counts as the Mac. Extraction took 624 s on the runner against 240 s on the Mac.

## What it does

1. Downloads `Shiori-<version>-win-x64.exe` and `SHA256SUMS-windows-x64.txt` from the GitHub release (default tag `v0.2.1`) and checks the SHA-256.
2. Installs it silently on `windows-latest` (`/S /D=C:\ShioriSmoke`) and times the install.
3. Restores the model from `actions/cache`. On a miss it downloads the app's first registry model (`Qwen3.5-9B-Q4_K_M.gguf`) from the pinned URL in `app/electron/registry.ts`. The SHA-256 is checked on every run, cache hit or not, and a wrong file is deleted, not cached.
4. Starts the installed `resources\llama\llama-server.exe` with the same command line as `buildArgs()` in `app/electron/llama.ts` (`-c 16384 -np 1 --reasoning off --no-webui -ngl 99`, key in `LLAMA_API_KEY`, output discarded) and waits for `/health`, as the app does. That wait is the model load time.
5. Starts the installed `resources\sidecar\shiori-sidecar.exe` the way `app/electron/sidecar.ts` does (`--llama-url`, key in `SHIORI_LLAMA_KEY`, OTEL variables removed, stdin held open), posts one PDF without a doc type (as the app does), and polls `/status` until `done`. That is the processing time.
6. Reads `/fields` and counts Verified / Needs review / Not found with the app's own `countStates` (`app/src/fields.ts`, run with node), so the counts are the ones the Library shows.
7. Samples the RSS of each process and its children every 0.5 s and keeps the peak. Then it closes the sidecar's stdin (the sidecar quits, as when the app quits) and stops llama-server.

The JSON result goes to the job summary and to the `windows-smoke` artifact.

Document: `tests/fixtures/pdf/wakayama_summary.pdf`, the whole 4-page notice 2f2f5bd3 (Wakayama Prefecture, dev split, `webcheck` says open, already committed). The fixture was re-saved when it was cut, so the sidecar gives it a different doc id (853c0ab3). Timing only: nothing is scored against labels and nothing was tuned.

## Results

| | Mac (2026-12-13, dry run) | Windows CI runner (2026-12-13) |
|---|---|---|
| App | installed `/Applications/Shiori.app` 0.2.1 (see note) | v0.2.1 release installer |
| OS | macOS 26.5.1 arm64 | Windows Server 2025 (10.0.26100) |
| CPU | Apple M4, 10 cores | Intel Xeon Platinum 8573C, 4 logical / 2 physical cores |
| RAM | 24 GiB | 16 GiB |
| llama-server | b12651 (commit f5e6915c2), Metal | b12651 (commit f5e6915c2), CPU build |
| Model | Qwen3.5-9B-Q4_K_M, SHA-256 matches the pin | Qwen3.5-9B-Q4_K_M, SHA-256 checked in the workflow |
| Model load (start to `/health`) | 8.1 s | 8.3 s |
| Processing (post to `done`) | 239.7 s (extract 239.1 s, ingest 0.2 s) | 624.0 s (extract 623.7 s, ingest 0.2 s) |
| Peak RSS, llama-server | 4.54 GiB | 8.2 GiB |
| Peak RSS, sidecar | 0.11 GiB | 0.1 GiB |
| Pages / sentences / doc type | 4 / 90 / notice | 4 / 90 / notice |
| Verified / Needs review / Not found | 12 / 3 / 8 (0 see other document) | 12 / 3 / 8 (0 see other document) |

Notes on the Mac column:

- The installed app's `app.asar` is byte-identical to a local 0.2.1 build, and its frozen sidecar is not, so it is most likely the published CI dmg. Not confirmed against the release dmg hash.
- The model file had just been hashed, so it was in the page cache. The 8.1 s load is a warm load. The CI run also hashes the file just before, so its load is warm too.
- On the Mac the weights sit in Metal memory, so llama-server's RSS likely undercounts what it uses. On the Windows CPU build the mapped weights count in RSS, so the two peaks are not directly comparable.
- The sidecar's log said `sentences=100` at the segment stage; `/status` reported 90. The table uses the `/status` value.
- Both processes were gone after the run (checked with `ps`).


Notes on the Windows column:

- Same answers as the Mac: 12 / 3 / 8. The CPU build and Metal gave the same field states on this document.
- 624 s is 2.6 times the Mac's 240 s. The runner has only 2 physical cores; most 16 GB laptops have 4 or more, so a laptop may well be faster. Not measured.
- Against the targets in `docs/architecture.md` (a 30-page text PDF under 4 min, first fields within 60 s on a 16 GB CPU laptop), a 4-page notice at 10.4 min is far over. Where the time goes (prompt reading versus answer writing, thread count) is not measured here.
- Peak RSS 8.2 GiB includes the mapped model weights; it fits in 16 GiB with room left.
- The translation queue (21 sentences) started after `done` and was not timed.

## What this does not test

- **The UI.** Electron is installed but never opened. No screen, no click, no highlight, no translation queue (the run stops at `done`, before the English lines finish).
- **Saving.** The encrypted store, Windows DPAPI through `safeStorage` and the `LOCALAPPDATA` path are never touched.
- **A laptop CPU.** A runner is a server VM with 4 vCPUs and 16 GB, no thermal limits and no battery saver. A 16 GB laptop may be slower or faster; this says nothing about it.
- **W01 (Visual C++ runtime).** The runner has Visual Studio installed, so `VCRUNTIME140.dll` and friends are present. A clean PC without the redistributable may still fail to start llama-server (`docs/windows_audit.md` W01). A pass here does not close W01.
- **The first-run download screen and the model scan.** The model comes from the cache or the script, not from the app's own download.
- **Windows Defender and SmartScreen on a real desktop**, an upgrade over an older install, uninstall, and any other document or document type.
- **Accuracy.** One document, no labels, no comparison to the dev baseline.
