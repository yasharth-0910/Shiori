# Shiori v0.4.0

Shiori has been run by hand on one Mac (Apple Silicon) only. Keep the original files of anything you care about.

## What Shiori is

Shiori reads Japanese public tender documents (入札公告, 仕様書, 入札説明書) and gives you an English summary and key fields such as the deadline, who can bid and what documents to send. It runs on your own computer, and every field points to the exact Japanese sentence it came from.

## How well it works

These are the v0.3.0 numbers. The test was not run again for this release, because nothing changed in how a PDF with a text layer is read: the rules, prompts and model are the same, and all 10 test documents have a text layer. The changes to reading are for scanned pages only, so these numbers say nothing about scans.

Tested once on 10 tender documents it had never seen (run on 2026-12-15), against reference answers made with AI help. A native Japanese reader has not checked those reference answers yet, so treat the numbers as early.

- It got the field right on **49%** (94 of 190 asked fields). v0.1 got 43% (82 of 190) on the same 10 documents.
- It showed a wrong answer on **13%** (25 of 190). v0.1: 12% (23 of 190). 18 of the 25 are the three long lists (eligibility, deadlines, required documents).
- It said **Not found when the answer was there on 40%** (50 of 126 fields that have an answer). v0.1: 50% (63 of 126). Counting every asked field, including ones with no answer in the document, 59% (113 of 190) came out as Not found.
- Of the 76 answers it showed, 0 had a value that was missing from its own cited sentences. v0.1: 0 of 63.
- When it showed a citation, 89% (156 of 175) pointed at a sentence the reference answer also uses.

On the development documents the rules were written from, the same rules get 81%. So on tenders from agencies it was not built around, expect results closer to 49% than to 81%. On the 93 documents of the test set that have fields to answer, the rules alone leave 76% of the asked fields as Not found, and most of that silence is on the three local-government issuers (北海道, 岡山県, 船橋市).

Full report: `eval/reports/test_milestone_v0_3.md`.

## What changed since v0.3.0

### Scanned PDFs can now be read (P-041)

- Reading scans needs an **optional download of about 138 MB**. When you add a PDF with scanned pages (or pages whose text is drawn as shapes), Shiori shows a **Download OCR** button. The same button is on the Models screen. Nothing is downloaded until you click it.
- It is one file from a Shiori release on GitHub, checked against a pinned SHA-256 hash before it is unpacked. After it is installed, the document you added is processed by itself. OCR runs on your computer.
- **Every answer that cites a sentence read by OCR shows Needs review**, never Verified, with the note "Read by OCR from a scanned page. Check digits and dates against the page." Shiori can check that a value is in the cited sentence, but not that OCR read the sentence correctly.
- The OCR engine is NDLOCR-Lite from the National Diet Library, Japan (CC BY 4.0). The credit and licence are in Settings, Licences.
- The installers are bigger than v0.3.0's even if you never download OCR, because the libraries the engine runs on are inside the app. The macOS arm64 .dmg built locally went from 172 MB to 255 MB.

### Your model file is used where it is (P-042)

- **Use this one** and **Choose a model file from disk** no longer copy the model. Shiori checks the file's SHA-256 once and remembers where it is.
- If you move, change or delete that file, Shiori says so at the next start and asks you to pick it again. A file on an external drive has to be plugged in when Shiori starts.
- A model you download in Shiori still goes into the app's models folder, as before.

**Freeing about 5.7 GB.** If you set up a model in an older version with one of those two buttons, that version made a copy, and Shiori keeps using the copy. If you still have the original file, you can quit Shiori and delete the `.gguf` file from the app's models folder, then open Shiori and pick the original with "Find models on this computer" or "Choose a model file from disk". The folder is `~/Library/Application Support/shiori-app/models` on macOS (on Windows `%APPDATA%\shiori-app\models`, on Linux `~/.config/shiori-app/models`; these two have not been checked). If you got the model with Shiori's Download button, the file in that folder is your only copy: do not delete it.

## What works

- Offline reading of PDFs that have a text layer, of HTML tender notices, and, after the OCR download, of scanned PDFs.
- English fields with their source sentences. Click a field and the PDF opens at that page with the source text highlighted.
- Deadlines tab and export to CSV and calendar (.ics) files, from the document panel and from the top bar.
- A saved, encrypted Library (opt-in) from v0.2.0.
- First-run setup: the app can scan your computer for a supported model you already have, or download one. Downloads are checked against a pinned SHA-256 hash.

## What does not work yet

- The long lists (eligibility, deadlines, required documents) are wrong on most documents. Read them against the Japanese.
- OCR misreads some characters, digits and era years included. How often the fields from a scanned document are right has not been measured.
- Many notices from local governments still come out mostly Not found.
- There is no code-signing certificate. The first open needs the normal Gatekeeper (macOS) or SmartScreen (Windows) steps. See `docs/install.md`.
- Processing takes several minutes per document on a laptop.
- A field can say Verified and still be wrong. Verified means the cited sentence was found and the value is in it, not that the value is right. Check answers against the Japanese.

## Testing status

Checked on macOS 26.5.1, Apple Silicon, on 2026-12-18, on this release's code:

- Automated: the app tests (321) and type check, the Python tests (1129), lint, and the repository scan for secrets and restricted text all passed.
- A macOS arm64 build was made locally (sidecar re-frozen, version 0.4.0, ad-hoc signature verifies). The app's window was not opened and the .dmg was not installed from.
- A script ran that build's own model server and sidecar, without the window. On a 4-page open notice with a text layer: 12 Verified, 3 Needs review, 7 Not found, 1 See other document. On an image-only copy of an open notice (the OCR engine taken from a source checkout, not downloaded): 0 Verified, 14 Needs review, 8 Not found, 1 See other document. Reading the 4 scanned pages took about 7 seconds, and the sidecar's memory peaked at about 1.3 GB.
- The OCR file on the GitHub release is listed with the size and SHA-256 the app expects.

Checked on 2026-12-17 during the work, on earlier builds:

- A local macOS arm64 build installed OCR from a local test server that answers like a GitHub release, read an image-only copy of an open notice by itself after the install, and showed fields with working highlights and the OCR note. It held only local (127.0.0.1) connections. This was before OCR answers were changed to Needs review.
- In a development run: **Use this one** kept only a small record and no copy of the model, the model server started from the original file, and pointing the record at a missing file brought the setup screen back with the message.
- **Choose a model file from disk** using the file in place is covered by automated tests only.

Not tried by hand: an update over v0.3.0, the Keychain prompt and saved documents, the real OCR download from GitHub in the app, Wi-Fi off, installing from the .dmg, Windows, Linux and Intel Macs. The macOS Intel, Windows and Linux installers are built by CI, and the installers CI builds from the tag have not been run by hand.

## Privacy

\*Privacy in Shiori means this: the app reads and processes your documents only on your own computer, runs its language model and OCR locally, makes no network requests while you work, and sends no telemetry. The only network use is two downloads, a model and the optional OCR files, each of which you start yourself and neither of which sends any of your documents. This describes the shipped app, not how it was built: during development, some public tender documents, including some whose sites reserve rights, were sent to cloud AI services to prepare reference labels (docs/decisions.md, D-111). The app does not call any cloud service.

This release changes the download code, to add the OCR download. The firewall check from v0.2.0-rc1 (D-131) was not repeated. Some lines of the privacy checklist are still open (`docs/privacy.md`).

## License

AGPL-3.0-only. Shiori uses PyMuPDF, which is AGPL-3.0, so the whole app is AGPL-3.0. The optional OCR files are NDLOCR-Lite, CC BY 4.0.

## Checksums

Each installer comes with a SHA256SUMS file in the release assets. Compare it with the hash of your download before you run it.
