# Shiori v0.2.0

Shiori has been run by hand on one Mac (Apple Silicon) only. Keep the original files of anything you care about.

## What Shiori is

Shiori reads Japanese public tender documents (入札公告, 仕様書, 入札説明書) and gives you an English summary and key fields such as the deadline, who can bid and what documents to send. It runs on your own computer, and every field points to the exact Japanese sentence it came from.

## What changed since v0.1

- **Saved Library.** After your first document finishes, Shiori asks whether to keep documents in your Library between sessions. Saving stays off until you say Yes. Saved documents are encrypted on your computer, and you can turn saving off, delete one document, or delete all of them in Settings.
- On macOS the master key is kept in the Keychain. Builds are not signed with a paid certificate, so after each update your Mac asks once for your login password. Type it and choose Always Allow, and it won't ask again until the next update. Settings shows this note on macOS only.
- Delete removes the document's key first, so the app can no longer open it. Old disk blocks and earlier backups can still hold an encrypted copy.
- The Summary tab no longer comes up empty on real documents. When no English is stored for a line, it shows the document's Japanese (D-128).

## What changed since v0.2.0-rc1

- The Library, the Summary tab and the top bar now show the same English as the Fields tab, marked as machine translation. Until the English is ready they show the Japanese.
- A long card in the Fields tab keeps its "Machine translation" label instead of cutting it off.
- Electron, the base the app is built on, is updated from 44.4.5 to 44.12.2 for its security fixes.
- An image library the app never used (Pillow) is no longer packed into it.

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
- A field can say Verified and still be wrong. One known case: on one tender notice, Performance period shows the section heading instead of the period under it. Check answers against the Japanese.

## Testing status

Checked by hand on macOS 26.5.1, Apple Silicon. "The rc1 build" below is a packaged build of the code that became v0.2.0-rc1, made just before the version number changed:

- With the rc1 build launched from Finder: the keep-documents question, two saved documents found again after quit and reopen, one Keychain prompt after an update, delete one and Delete all, and the Summary on two documents (D-131).
- With the rc1 build installed (D-132): a renamed copy of a saved file reused its saved entry and its highlights still landed on the right lines. With the question not answered, and with No, no document was saved. A search of the app's data folder for a marker word from made-up test documents found nothing readable, also with saving on.
- With a development build (not a packaged one): the English in the Library, Summary and top bar on the open Wakayama notice, including save, restart and reopen.

Checked by script on the same Mac for the two changes since rc1 that are not in the app's screens:

- The packaged reading engine built without Pillow gave exactly the same results as the one with it on the open Wakayama notice, and still refused an image-only PDF with the scan message.
- A development build on Electron 44.12.2 opened a document saved by the earlier Electron and put the highlight on the right line. This used a test keychain, not the real one.

The macOS Apple Silicon installer, built locally from this release's code, was run by hand on 2026-12-11: installed over 0.1.2 with a document saved by the old version, one login-password prompt (Always Allow) on first launch and none after a restart, the saved document reopened with its English title, issuer and top bar, and clicking Title boxed the right sentence on page 1. The installers CI builds from the tag have not been run by hand. The saved-file format and the app's storage code did not change since rc1.

Not tried by hand: Windows, Linux and Intel Macs. Saving has not been tried on Windows or Linux at all. As before, the macOS Intel, Windows and Linux installers are built by CI, and CI starts the packaged sidecar and llama-server on macOS, Windows and Linux.

## Dependency audits

Run on 11 December 2026, after the two changes above.

- npm, runtime packages (`npm audit --omit=dev`): 0.
- npm, everything (`npm audit`): 13 packages flagged (1 critical, 1 high, 11 moderate). All are build tools that are not in the installer. Electron, which does ship, is no longer flagged.
- Python, project runtime list (`pip-audit`, 30 packages): 42 advisories, all in Pillow 12.3.0. The audit reads the project's dependency list, which still has Pillow for the OCR code. **The app itself no longer contains Pillow**, checked on the macOS Apple Silicon build.
- Python, with developer tools too (49 packages): also 3 in soupsieve and 1 in certifi. Neither ships.

## Privacy

\*Privacy in Shiori means this: the app reads and processes your documents only on your own computer, runs its language model locally, makes no network requests while you work, and sends no telemetry. The only network use is downloading a model, which you start yourself and which sends none of your documents. This describes the shipped app, not how it was built: during development, some public tender documents, including some whose sites reserve rights, were sent to cloud AI services to prepare reference labels (docs/decisions.md, D-111). The app does not call any cloud service.

What was checked: during one full session on a Mac with the rc1 build (extraction, translation, every tab, a citation click, both exports, Settings), a per-app firewall (LuLu) saw no outbound connection from Shiori. That is a firewall check, not a packet capture. It allowed DNS, Apple programs and local traffic between the app's own parts, it did not cover a model download, and it was run on a Mac only (docs/decisions.md, D-131). Some lines of the privacy checklist are still open (`docs/privacy.md`).

## License

AGPL-3.0-only. Shiori uses PyMuPDF, which is AGPL-3.0, so the whole app is AGPL-3.0.

## Checksums

Each installer comes with a SHA256SUMS file in the release assets. Compare it with the hash of your download before you run it.
