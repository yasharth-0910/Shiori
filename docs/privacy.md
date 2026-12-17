# Privacy design

The promise: **the app never sends a document, extracted text or result off the user's machine.** Saving is off by default, so it keeps results in memory only (D-116) and writes no document or result file of its own until you say yes. Files you export are plain text and yours to look after, including whatever your calendar or sync tools do with them. Encrypted saving and delete are built: the main process does both (D-121), the screens call it (D-123, `storage_design.md`), and both were run by hand in a packaged macOS build on 2026-12-09 (D-131). Not run on Windows or Linux.

This file says what the code does today (checked 2026-11-27; saving, delete and the network check updated 2026-12-09, D-131). Anything marked **Planned, not built** is not in the app. Releases v0.1.0 and v0.1.1 do not have the spellchecker and HTTP cache settings described below (D-118).

## What privacy means in Shiori

**In scope (the shipped app):**
- Your documents are processed only on your own machine. Text, results and the PDF viewer never touch a remote server.
- The language model runs locally (llama.cpp, a GGUF file on disk).
- The app makes no network request while you work. The page that shows your document is blocked from the network, and tests scan the app code for network use.
- No telemetry, analytics, crash reporting, remote fonts or auto-update calls.
- The only network uses are two downloads, each started by you with a click, neither sending any of your documents: a model file (Hugging Face, pinned URL and SHA-256), and, optionally, the OCR files that read scanned PDFs (one archive on a Shiori GitHub release, pinned URL and SHA-256, about 138 MB; D-145). Each file is checked against its hash before anything is used. OCR runs on this computer once installed. Without it a PDF with scanned pages is not read.
- A model found on this computer is used where it is (D-146): Shiori reads the file's SHA-256 once, when you pick it, and keeps its path, size and modified time in `models-in-place.json` in the app's user data folder. The path stays in main (the screens see a model name, never a path), is not logged, and is not sent anywhere. Nothing is copied. If the file moves or changes, Shiori stops using it and asks again.
- "Find models on this computer" (D-115) reads files locally, only after a click, and only in the app's models folder, the Hugging Face cache, LM Studio and Ollama folders, or one folder you pick. It compares size and SHA-256 with the pinned models. It makes no network request, keeps its result in memory only, and writes no file path or file name to any log.

**Out of scope (not covered by the promise above):**
- How the project was built. During development, some public tender documents were sent to cloud AI services to prepare reference labels, including some whose source sites reserve rights. The rules and the exact facts are in D-42, D-44, D-50 and D-111 (`docs/decisions.md`). The shipped app does not call any cloud service.
- The licenses of downloaded models. Each model keeps its own license, and the user is responsible for accepting it.

## Threats we design for

| Threat | What the code does today |
|---|---|
| App or a dependency sends data out | Page requests cancelled at the Electron session; CSP; shipped Python may not import network or cloud SDK modules (tests); sidecar telemetry off (D-117) |
| Another local app queries our model or sidecar | Bind to 127.0.0.1, random ports, a new token or key at each start |
| Laptop stolen or disk imaged | By default nothing is saved. Saved copies (only if you answered Yes) are encrypted (`storage_design.md`); checked by hand on macOS in a dev run (2026-11-27) and a packaged build (2026-12-09, D-131). Your original files and exports are not protected by it |
| Deleted documents recovered from SSD | Delete removes the document's key file first (`app/electron/store.ts`). Old disk blocks and earlier backups can still hold it (`storage_design.md` section 3). |
| Document text ends up in logs or crash dumps | The app's own log lines carry no document text; the app never starts Electron's crash reporter. Child process output is not passed through to any log (see "Logging") |
| User documents end up in training data | No code uploads documents or results |

Out of scope: a compromised OS or a malicious user with full access to an unlocked session.

## Design

**Network**
- In main, `session.defaultSession.webRequest.onBeforeRequest` (`app/electron/netfilter.ts`) cancels every request from the page unless its address starts with `shiori:`, `devtools:`, `data:` or `blob:`. So `file:`, `127.0.0.1` and `localhost` are cancelled too. This is the same in packaged and dev builds. Cancelled requests are counted, not listed. Every permission request from the page is refused.
- That filter covers page requests only. It does not cover the main process (the model download and the calls to the sidecar) or requests Chromium makes on its own. A per-app firewall (LuLu) saw no outbound connection from the packaged app on macOS during one full session (2026-12-09, D-131); that is a firewall check, not a packet capture, and it allowed DNS and Apple-signed processes.
- Renderer CSP (`app/index.html`): `default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; worker-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-src 'none'; object-src 'none'`. The page can connect only to its own `shiori://` address and reaches the main process over IPC. No remote fonts, no CDN scripts.
- Spellchecker off. On Windows and Linux, Electron by default downloads spellcheck dictionaries from a Google CDN. Chromium loads every listed dictionary when a session is made, whether the checker is on or not, so `main.ts` empties the list at that moment, turns the checker off, and sets `spellcheck: false` on the window. That this stops the download comes from reading the source (D-118); it has not been run on Windows or Linux. macOS uses the system checker and downloads nothing.
- HTTP cache off (`disable-http-cache`, set before the app is ready). Checked in a real Electron run on the dev Mac (2026-11-27); not run on Windows or Linux.
- No auto-update calls. Updates are manual downloads.
- A "check for updates" button that only fetches a version file: **Planned, not built** (`storage_design.md` does not cover it).
- The only network use in the app's code is `app/electron/download.ts`, for two files. The model download starts only when you click Download, on first run or later from the Models screen. The OCR download (D-145) starts only when you click "Download OCR", on the Models screen or on the screen that says a PDF has scanned pages; it takes no argument (there is one pack), so the renderer cannot name a URL. Both use pinned https URLs (the registry allows exactly two hosts: huggingface.co and this repository's GitHub release assets), follow redirects over https only, and keep a file only if its size and SHA-256 match. The OCR archive is unpacked after the hash matches, by `app/electron/untar.ts`, which refuses links, names outside the folder and non-ASCII names, into an ASCII-only folder next to the app's data (on Windows with a non-ASCII user name, `%ProgramData%\Shiori\ocr`), and only whole: the folder is renamed into place when complete. The page stays blocked before, during and after. The request filter is unchanged: it covers page requests, not the main process where both downloads run. "Choose a model file from disk" works for air-gapped machines and copies a file only if its hash matches a listed model.

**Local services**
- The sidecar and llama-server are started on 127.0.0.1, never 0.0.0.0, each on a random free port.
- The sidecar makes a new random 32-byte token at each start and answers 401 to any request without it. It does not check the `Origin` header and sends no CORS headers.
- llama-server gets a new random 32-byte API key at each start, through its environment. How llama-server enforces it (for example on `/health`) is its own behaviour and is not tested here.

**Storage**
- By default the Library, results and translations are held in memory and are gone when the app quits (D-116).
- The app writes model files and partial downloads, the exports you choose to save, and whatever Electron itself keeps in the user data folder.
- No temp files for document text: no code in `core/` or `sidecar/` that the app runs writes one. OCR is an optional download (D-145). With the engine's temp folder and working folder empty and bytecode writing off, reading a scanned page wrote nothing there (one fixture; not a full audit of the engine).
- Encrypted saved documents: built in the main process (D-119, D-121) and used only when `settings.json` says `"saveDocuments": "yes"`. The question, the switch and a Library that shows saved documents are built (D-123), tested with a fake bridge, and run by hand in a packaged macOS build (2026-12-09, D-131).

**Deletion**
- Delete of one saved document and "Delete all": built in the main process behind a confirm dialog (D-121). Buttons for them are built (D-123), tested with a fake bridge, and run by hand in a packaged macOS build: a deleted document and Delete all stayed gone after a restart (2026-12-09, D-131).
- Quitting drops what the app held in memory. Operating system swap files are not covered.

**Ephemeral mode**
- Off is the default: until the saved answer is yes, no document data is written (tested with a temp folder). The switch in Settings is built (D-123) and was seen in a packaged macOS build (2026-12-09). Directory snapshots of the user data folder were compared on macOS (2026-12-10, D-132): with saving not answered, nothing new was written; with No, only `settings.json`; the only other changes were Chromium's own cache and storage files, and a canary search found no document text anywhere in the folder. Not run on Windows or Linux, nor with the switch turned off after a Yes.

**Logging**
- The app writes no log file. Messages go to the terminal output of the process.
- Event lines hold names, timings, counts, byte sizes, model ids and error types. The sidecar also logs the first 8 characters of the document id, which is a hash of the file.
- A failed read, stat or write of a path you chose, in `main.ts`, logs the error type only (`app/electron/userfile.ts`). Download and model scan lines hold no path or file name (tested). Not every other error path has been audited.
- llama-server's output is discarded. The sidecar's error output is read and only counted: the app logs the number of lines and the exit code, never a line (`app/electron/child.ts`, D-126, `app/test/child.test.ts`). Its stdout is read for the one port and token line and otherwise discarded.
- The app never starts Electron's crash reporter. There is no test for this. Crash reports made by the operating system are outside the app.
- Dev checks (`SHIORI_HLCHECK`, `SHIORI_SHOT*`) print text from the screen, which can be document text. A packaged app ignores them.

**Training**
- No fine-tuning exists yet (`training/` holds a readme only). If it is added, it trains on public tenders only.
- No code sends user data anywhere. Document content leaves the app only when you export or copy it.
- Saying this about training in the UI and the README is not done yet.

## Threat model and static checks

The full threat table (threat, mitigation, the test that proves it, status) is in `threat_model.md`. `tests/test_security_static.py` enforces the code-level rules on the Python in `core/`, `sidecar/` and `app/` with `ast`, and checks that only `download.ts` imports a network module in the app's TypeScript; allowlist entries need a written reason. It sits next to `tests/test_import_boundaries.py`, which it does not repeat.

## Dependency audits (manual, not in CI)

CI exists: `.github/workflows/checks.yml` runs ruff, pyright, pytest, the app tests and the app type check on pushes to `main` and on pull requests (Linux only). Neither it nor `release.yml` runs a dependency audit, so nobody runs these automatically. Run both before every release and after any dependency change. Neither adds a dependency to the project: `uvx` runs pip-audit from a temporary environment, and `npm audit` ships with npm.

```
uv export --no-dev --no-hashes --frozen | uvx pip-audit -r /dev/stdin --no-deps --disable-pip
cd app && npm audit --omit=dev
```

Status: **not run in CI**. Last run by hand on 2026-12-11, for v0.2.0, after moving Electron to 44.12.2 (D-134):
- pip-audit, runtime: 42, all Pillow 12.3.0 (fixed in 13.0.0). Pillow is 13.0.0 since D-145 (pip-audit: none), because the OCR engine imports it and the frozen sidecar carries it again.
- pip-audit, all groups: also soupsieve 3 and certifi 1. Developer tools, not shipped.
- `npm audit --omit=dev`: 0.
- `npm audit`: 13 packages (1 critical, 1 high, 11 moderate), all build tools, none in the installer.

Electron is listed as a dev dependency but ships inside the app, so `--omit=dev` does not cover it. Check it in the full `npm audit`.

On a finding:
1. Read the advisory. Does the vulnerable code path run in Shiori (a PDF parser bug matters; a server-only bug in a package we only import for types may not)?
2. If a fixed version exists, upgrade inside the allowed range, re-lock (`uv lock` or `npm install`), run the full test suite, and note the change in `decisions.md` if it is a runtime dependency.
3. If no fix exists, remove or replace the package, or isolate it (for the PDF parser, a low-privilege subprocess, which is not built). Record an accepted risk in `decisions.md` with the advisory ID, why it does not apply, and a date to look again.
4. Never suppress a finding without that note. Dev-only packages (`eval/`, `training/`, `collector/`) are audited too, but a finding there does not block a release, since they are never shipped.

## User-visible proof

- A Settings -> Network activity screen listing outbound and blocked requests: **Planned, not built** (`storage_design.md` does not cover it). Today the app prints one line when it quits with the number of blocked page requests.
- Demo test: turn off Wi-Fi, process a document end to end. Not done yet (the 2026-12-09 firewall check ran with Wi-Fi on).

## Measured so far

<!-- net_sample:start -->
Network sample (2026-11-23, `scripts/net_sample.py`): one full extraction of the open Wakayama notice 2f2f5bd3
(Qwen3.5-9B, English queue included) on the dev Mac. Every 2 seconds `lsof` listed the internet sockets of the Electron
process tree (Electron, the sidecar, llama-server). 103 samples. Distinct remote endpoints that were not loopback:
none. Distinct loopback endpoints seen: 27. Sockets listening on a non-loopback address: none.
The app's own quit line was "renderer requests blocked: 0". Sampled, not a packet capture: a connection shorter than 2 seconds can be missed,
and it does not cover other processes on the machine.
<!-- net_sample:end -->

Firewall check (2026-12-09, D-131): packaged build of 4b20e5d (`npm run dist`, ad-hoc signed, launched from Finder) on the dev Mac,
macOS 26.5.1, with LuLu 4.6.0, a per-app outbound firewall. LuLu settings: allow Apple programs on, allow DNS on, allow
localhost on, allow already installed programs off; no rule for Shiori before the run. One full session with Wi-Fi on:
add the Wakayama notice 2f2f5bd3, extraction with Qwen3.5-9B, background translation of 20 cited sentences, the Summary,
Fields and Deadlines tabs, a citation click, Export CSV and .ics from the panel, Settings, quit. Result: 0 LuLu alerts,
and a rule search for "Shiori" was still empty afterwards. Limits: a firewall check, not a packet capture; localhost
traffic (sidecar, llama-server) is allowed by design; DNS and Apple-signed processes were allowed by LuLu; the model
download was not exercised; Mac only.

Real model download (2026-11-22): through the Setup screen, Gemma 4 E4B, 4.98 GB, about 18 minutes, SHA-256 verified against the registry hash. The terminal log shows the `download_done` event. Figures are from the terminal log of that run; no packet capture was taken during it.

## Checklist (must all pass before release)

Updated 2026-12-11 (D-134). A ticked box says what was run; an open one says what is missing. Ticked from a Mac run means Mac only.

- [x] Packet capture (e.g. Little Snitch on Mac, Wireshark) during a full session shows zero outbound connections after model setup. Done on macOS with LuLu, a per-app firewall of the same kind as Little Snitch (2026-12-09, D-131, "Measured so far"): 0 alerts in a full session. Not a packet capture; DNS, Apple-signed processes and localhost were allowed; model download not exercised; Windows and Linux not run
- [x] Test: renderer `fetch` to an outside host is blocked. `tests/test_app_filter_electron.py` (runs against the built `dist-electron`, skipped without it); ran and passed on 2026-12-09 on macOS (no test skipped in that `uv run pytest` run)
- [x] Test: sidecar and llama-server refuse connections from non-loopback interfaces. Both bind 127.0.0.1 only (`tests/test_sidecar.py::test_binds_loopback_only`, `tests/test_app_llama.py`), and the 2026-11-23 socket sample saw no socket listening on a non-loopback address. No connection from another machine was attempted
- [x] Test: sidecar returns 401 without the token. `tests/test_sidecar.py::test_every_request_without_the_token_gets_401`, passes
- [ ] Test: `grep` for CJK characters in all log output after processing 10 docs finds nothing. Not run
- [x] Test: after delete, the saved document can't be opened (key gone). Tests (`app/test/store.test.ts`, `app/test/storage.test.ts`) pass; in a packaged macOS build a deleted document and Delete all stayed gone after a restart (2026-12-09). The store folder was not inspected by hand
- [x] Test: ephemeral mode leaves no new files on disk (compare directory snapshots). macOS only. The service writes nothing in a temp folder (`app/test/storage.test.ts`). On macOS 2026-12-10 (D-132, `storage_design.md` steps 7 and 8 result) in the installed v0.2.0-rc.1: not answered, 65 files before and after, `settings.json` not written, store unchanged; No, the only new file is `settings.json`; the other changed files are Chromium's (GPU and Dawn caches, Local Storage, Session Storage), which change on every launch; a canary search (UTF-8, UTF-16LE, UTF-16BE) over the whole user data folder found no hit with saving not answered, No and Yes. Not run: Windows, Linux, Intel Mac, and the Settings switch turned off after a Yes
- [x] Import-boundary test passes (no collector/eval/training/cloud SDK imports in shipped Python). `tests/test_import_boundaries.py`, passes
- [x] Static security test passes (`tests/test_security_static.py`: no network, shell, unsafe-load or non-loopback bind code outside the allowlist). Passes
- [ ] Dependency audits run and every finding handled (see "Dependency audits" above), results noted in the release notes. Run and noted 2026-12-11 (D-134): nothing found is left in the shipped app (Electron upgraded, Pillow left out of the macOS arm64 build that was checked). Still open: the findings in developer and build tools, which by the rule above do not block a release
- [ ] Every threat in `threat_model.md` is "done"; none says "Planned, not built" at release. Only row 13 says done today; row 14 still reads as before the screens were built (D-123) and needs a refresh
- [ ] Spellchecker, HTTP cache, auto-update confirmed off. Source tests exist (`tests/test_app_no_network.py`); runtime checked on macOS only (2026-11-27), and the 2026-12-09 firewall check saw no outbound connection on macOS. Windows and Linux not run
- [ ] Every shipped dependency reviewed for telemetry. FastAPI is covered (D-117); no record of a full review
