# Shiori v0.2.0-rc1

This is a release candidate. It has been run by hand on one Mac (Apple Silicon) only. Try it, but keep the original files of anything you care about.

## What Shiori is

Shiori reads Japanese public tender documents (入札公告, 仕様書, 入札説明書) and gives you an English summary and key fields such as the deadline, who can bid and what documents to send. It runs on your own computer, and every field points to the exact Japanese sentence it came from.

## What changed

- **Saved Library.** After your first document finishes, Shiori asks whether to keep documents in your Library between sessions. Saving stays off until you say Yes. Saved documents are encrypted on your computer, and you can turn saving off, delete one document, or delete all of them in Settings.
- On macOS the master key is kept in the Keychain. Builds are not signed with a paid certificate, so after each update your Mac asks once for your login password. Type it and choose Always Allow, and it won't ask again until the next update. Settings shows this note on macOS only.
- Delete removes the document's key first, so the app can no longer open it. Old disk blocks and earlier backups can still hold an encrypted copy.
- The Summary tab no longer comes up empty on real documents. When no English is stored for a line, it shows the document's Japanese (D-128).

## What works

- Offline reading of PDFs that have a text layer, and of HTML tender notices.
- English fields with their source sentences. Click a field and the PDF opens at that page with the source text highlighted.
- Deadlines tab and export to CSV and calendar (.ics) files.
- First-run setup: the app can scan your computer for a supported model you already have, or download one. Downloads are checked against a pinned SHA-256 hash.
- Saving, reopening after a restart, delete one and Delete all (checked by hand on macOS).

## What does not work yet

- Scanned PDFs (pages that are images) are refused with a clear message. OCR comes later as an optional download.
- There is no code-signing certificate. The first open needs the normal Gatekeeper (macOS) or SmartScreen (Windows) steps. See the Install section of README.md.
- Processing takes several minutes per document on a laptop.
- The Export button in the top bar stays disabled while a document is open. Use Export in the document panel instead.
- In the Library, a document's title and issuer can read "Untitled" and a dash until its title has been translated.

## Testing status

Checked by hand on macOS 26.5.1, Apple Silicon, with the packaged app launched from Finder: the keep-documents question, two saved documents found again after quit and reopen, one Keychain prompt after an update, delete one and Delete all, and the Summary on two documents.

Not tried by hand: Windows, Linux and Intel Macs. Saving has not been tried on Windows or Linux at all. As before, the macOS Intel, Windows and Linux installers are built by CI, and CI starts the packaged sidecar and llama-server on macOS, Windows and Linux.

Dependency audits (`pip-audit`, `npm audit`) were not run for this release candidate.

## Privacy

\*Privacy in Shiori means this: the app reads and processes your documents only on your own computer, runs its language model locally, makes no network requests while you work, and sends no telemetry. The only network use is downloading a model, which you start yourself and which sends none of your documents. This describes the shipped app, not how it was built: during development, some public tender documents, including some whose sites reserve rights, were sent to cloud AI services to prepare reference labels (docs/decisions.md, D-111). The app does not call any cloud service.

What was checked for this release: during one full session on a Mac (extraction, translation, every tab, a citation click, both exports, Settings), a per-app firewall (LuLu) saw no outbound connection from Shiori. That is a firewall check, not a packet capture. It allowed DNS, Apple programs and local traffic between the app's own parts, it did not cover a model download, and it was run on a Mac only (docs/decisions.md, D-131).

## License

AGPL-3.0-only. Shiori uses PyMuPDF, which is AGPL-3.0, so the whole app is AGPL-3.0.

## Checksums

Each installer comes with a SHA256SUMS file in the release assets. Compare it with the hash of your download before you run it.
