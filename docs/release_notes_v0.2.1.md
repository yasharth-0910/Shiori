# Shiori v0.2.1

Shiori has been run by hand on one Mac (Apple Silicon) only. Keep the original files of anything you care about.

## What Shiori is

Shiori reads Japanese public tender documents (入札公告, 仕様書, 入札説明書) and gives you an English summary and key fields such as the deadline, who can bid and what documents to send. It runs on your own computer, and every field points to the exact Japanese sentence it came from.

## What changed since v0.2.0

- **A field no longer shows its section heading instead of its value (B44).** On one tender notice, Performance period showed the heading above the period. The short line on a Fields card and the Summary line now use the English of the sentence that holds the value, not the first sentence cited.
- **100分のN now reads as N% (B47).** 100分の10 means 10%, but the model wrote it as "1/100" or "one-hundredth" in 5 of 6 cited sentences. Shiori now hands the model "10%" in place of 100分の10. The Japanese you see in the app is not changed. Other fractions, such as 110分の100, stay as written.
- **Numbers with commas are read whole (B31).** The numbers check read ２１，２００千円 as 21 and 200千, and warned on a correct line.
- **The numbers check now looks both ways.** Before, it only warned when a number in the Japanese was missing from the English. It now also warns when the English has a number the Japanese does not account for, when a fraction is written the wrong way round, and when Japanese is left in the English. All of these show the same note as before: numbers differ, check the Japanese.

Rules, field extraction and the saved-file format did not change.

## How the translation changes were measured

On 200 cited sentences from development documents, with the same model and settings as the app (`eval/reports/translate_bakeoff.md`, P-024 section).

What the model writes, one run before and one after the change:

| | Before (v0.2.0) | After (v0.2.1) |
|---|---|---|
| 100分の10 written as 10% (6 sentences) | 1 of 6 | 6 of 6 |
| 110分の100 written as 100/110 (10 sentences) | 8 of 10 | 10 of 10 |

The numbers check, old and new, run over the same 200 English lines from before the change, where 7 real number errors were found by hand:

| | Old check (v0.2.0) | New check (v0.2.1) |
|---|---|---|
| Lines with a "numbers differ" note | 15 | 8 |
| Real errors with a note | 5 of 7 | 7 of 7 |
| Correct lines with a note (false warnings) | 10 | 1 |

On the new English from v0.2.1, the new check puts a note on 3 of 200 lines: 2 real errors and 1 false warning.

The two errors left are the model's own (a date added to an amount that has none, and one sentence left in Japanese), and both now carry the note. The one false warning is a sentence where 1件当たり became "per item", so the 1 is missing.

The check looks at numbers only, not meaning. A wrong word with the right numbers, and numbers written in kanji (三年), still pass without a note.

## What works

- Offline reading of PDFs that have a text layer, and of HTML tender notices.
- English fields with their source sentences. Click a field and the PDF opens at that page with the source text highlighted.
- Deadlines tab and export to CSV and calendar (.ics) files.
- First-run setup: the app can scan your computer for a supported model you already have, or download one. Downloads are checked against a pinned SHA-256 hash.
- Saving, reopening after a restart, delete one and Delete all (checked by hand on macOS).

## What does not work yet

- Scanned PDFs (pages that are images) are refused with a clear message. OCR comes later as an optional download.
- There is no code-signing certificate. The first open needs the normal Gatekeeper (macOS) or SmartScreen (Windows) steps. See `docs/install.md`.
- Processing takes several minutes per document on a laptop.
- The Export button in the top bar stays disabled while a document is open. Use Export in the document panel instead.
- A field can say Verified and still be wrong. Check answers against the Japanese.

## Testing status

Checked on macOS 26.5.1, Apple Silicon, on 2026-12-12:

- A macOS Apple Silicon build made locally from this release's code (the reading engine rebuilt with the translation change) opened an open-license Wakayama bid notice that has a 100分の10 sentence. The Tax basis field's English line said "an amount equivalent to 10%" and "100/110", with no "numbers differ" note, the Japanese under it still showed 100分の10, and clicking it highlighted the right sentence on page 2.
- That run used a fresh, empty profile, and the keep-documents question was left unanswered, so nothing was saved. It did not try an update over v0.2.0, the Keychain prompt or saved documents. The saved-file format and the storage code did not change since v0.2.0.
- The B44 fix was checked in a development build on the Wakayama notice where it was found: Performance period now shows the period, not its heading.
- The translation counts above come from a script run, not from the app.

Not tried by hand: Windows, Linux and Intel Macs. Saving has not been tried on Windows or Linux at all. As before, the macOS Intel, Windows and Linux installers are built by CI, and CI starts the packaged sidecar and llama-server on macOS, Windows and Linux. The installers CI builds from the tag have not been run by hand.

## Privacy

\*Privacy in Shiori means this: the app reads and processes your documents only on your own computer, runs its language model locally, makes no network requests while you work, and sends no telemetry. The only network use is downloading a model, which you start yourself and which sends none of your documents. This describes the shipped app, not how it was built: during development, some public tender documents, including some whose sites reserve rights, were sent to cloud AI services to prepare reference labels (docs/decisions.md, D-111). The app does not call any cloud service.

Nothing in this release touches the network code. The firewall check from v0.2.0-rc1 (D-131) was not repeated. Some lines of the privacy checklist are still open (`docs/privacy.md`).

## License

AGPL-3.0-only. Shiori uses PyMuPDF, which is AGPL-3.0, so the whole app is AGPL-3.0.

## Checksums

Each installer comes with a SHA256SUMS file in the release assets. Compare it with the hash of your download before you run it.
