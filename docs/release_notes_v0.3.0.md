# Shiori v0.3.0

Shiori has been run by hand on one Mac (Apple Silicon) only. Keep the original files of anything you care about.

## What Shiori is

Shiori reads Japanese public tender documents (入札公告, 仕様書, 入札説明書) and gives you an English summary and key fields such as the deadline, who can bid and what documents to send. It runs on your own computer, and every field points to the exact Japanese sentence it came from.

## How well it works

Tested once on 10 tender documents it had never seen (run on 2026-12-15), against reference answers made with AI help. A native Japanese reader has not checked those reference answers yet, so treat the numbers as early.

- It got the field right on **49%** (94 of 190 asked fields). v0.1 got 43% (82 of 190) on the same 10 documents.
- It showed a wrong answer on **13%** (25 of 190). v0.1: 12% (23 of 190). 18 of the 25 are the three long lists (eligibility, deadlines, required documents).
- It said **Not found when the answer was there on 40%** (50 of 126 fields that have an answer). v0.1: 50% (63 of 126). Counting every asked field, including ones with no answer in the document, 59% (113 of 190) came out as Not found.
- Of the 76 answers it showed, 0 had a value that was missing from its own cited sentences. v0.1: 0 of 63.
- When it showed a citation, 89% (156 of 175) pointed at a sentence the reference answer also uses.

On the development documents the rules were written from, the same version gets 81%. So on tenders from agencies it was not built around, expect results closer to 49% than to 81%. On the 93 documents of the test set that have fields to answer, the rules alone leave 76% of the asked fields as Not found, and most of that silence is on the three local-government issuers (北海道, 岡山県, 船橋市).

Full report: `eval/reports/test_milestone_v0_3.md`.

## What changed since v0.2.1

- **Contact and item category are now answered (P-030).** The rules read the 問い合わせ先 / 連絡先 block into a contact (department, phone, and so on) and the 品目分類番号 digits into an item category. When a notice lists two offices, the contract office is picked and the field is marked Needs review, so you look at it.
- **"See the other document" answers (P-030).** When the scope or the delivery place is only a pointer to another document, Shiori now says so instead of showing Not found.
- **問合せ先 counts as a contact heading (P-035).** The spelling without い was not recognised, so three correct contacts stayed at Needs review.
- **The Export button in the top bar works (P-035).** It runs the open document's export (CSV and calendar). Before, it stayed disabled and you had to use Export in the document panel.
- **More wordings read correctly (P-036).** 全額免除 (also after a law article) reads as waived. Three award wordings are recognised: 総合評価(の)方式をもって, ...方法によって得られた数値の最も高い者, and 最低の価格をもって...落札者とする. On a city or prefecture notice with no contracting officer line, the head who signs page 1 (市長, 県知事) is shown as the contracting officer. Every one of these wordings was seen in two or more organizations outside the development set.

- **The collapsed Contact card shows the office (P-039).** It used to show the English of the heading cited first (for example 契約条項を示す場所、入札説明書の交付及び問合せ先), because the contact value is several lines (office, phone, email) and no single sentence holds all of it. The card, and the same line in the Summary, now use the sentence that holds the office. This is the same idea as the B44 fix in v0.2.1. Only the app's display changed; the answers did not.

Things tried and not shipped: running the model on CPU only (P-031), a bigger model file, reasoning mode and voting for the lists (P-032), and two scalar prompt switches (P-033). None measured better, so the app settings did not change.

## What works

- Offline reading of PDFs that have a text layer, and of HTML tender notices.
- English fields with their source sentences. Click a field and the PDF opens at that page with the source text highlighted.
- Deadlines tab and export to CSV and calendar (.ics) files, from the document panel and from the top bar.
- A saved, encrypted Library (opt-in) from v0.2.0.
- First-run setup: the app can scan your computer for a supported model you already have, or download one. Downloads are checked against a pinned SHA-256 hash.

## What does not work yet

- The long lists (eligibility, deadlines, required documents) are wrong on most documents. Read them against the Japanese.
- Scanned PDFs (pages that are images) are refused with a clear message. OCR comes later as an optional download.
- Many notices from local governments still come out mostly Not found.
- There is no code-signing certificate. The first open needs the normal Gatekeeper (macOS) or SmartScreen (Windows) steps. See `docs/install.md`.
- Processing takes several minutes per document on a laptop.
- A field can say Verified and still be wrong. Verified means the cited sentence was found and the value is in it, not that the value is right. Check answers against the Japanese.

## Testing status

Checked on macOS 26.5.1, Apple Silicon, on 2026-12-15, in the app built locally from this release's code (sidecar re-frozen, `Shiori.app` from `app/release/mac-arm64`, ad-hoc signed; the .dmg was built but not installed from):

- A fresh, empty profile with the model linked in. The keep-documents question was left unanswered, so nothing was saved.
- An open-license HTML bid notice (84e9d0c8, Ministry of Health, Labour and Welfare): 15 Verified, 4 Needs review, 3 Not found, 1 See other document. Contracting officer shows as Verified with the officer's title and name. Contact shows as Verified with the office, phone and email cards, and clicking the citation highlights the heading sentence in the Japanese text. In that first build the collapsed Contact card showed the English of its heading; P-039 fixed it and the dev build was checked again (see below).
- An open-license two-office notice (7bddb428, Digital Agency): 7 Verified, 2 Needs review, 14 Not found. Contact shows as Needs review with the contract office picked from the two offices, and contracting officer is Verified.
- The Export button in the top bar, on the first notice: it asked for two save locations and wrote a fields CSV (110 lines) and a deadlines .ics (3 events), and the panel said "Saved the fields file and a calendar file with 3 events". Open in Calendar was not clicked.
- The P-039 fix was checked in a development build (`npm run dev`) on the same notice, 84e9d0c8: the collapsed Contact line shows the office, expanding the card lists the office sentence first and highlights it, and the contact answer itself is the same. The first build above was made before the fix, so the packaged app was not rebuilt or re-run for it.
- A macOS security prompt came up during the first run. I did not read it, and what it was is not confirmed.
- The model's English was still being written for some sentences when I looked at the second notice.

Not tried by hand: an update over v0.2.1, the Keychain prompt and saved documents, Wi-Fi off, installing from the .dmg, Windows, Linux and Intel Macs. As before, the macOS Intel, Windows and Linux installers are built by CI, and the installers CI builds from the tag have not been run by hand. Rules and the saved-file format changed only as listed above; the test numbers come from a script run (`eval.milestone`), not from the app.

## Privacy

\*Privacy in Shiori means this: the app reads and processes your documents only on your own computer, runs its language model locally, makes no network requests while you work, and sends no telemetry. The only network use is downloading a model, which you start yourself and which sends none of your documents. This describes the shipped app, not how it was built: during development, some public tender documents, including some whose sites reserve rights, were sent to cloud AI services to prepare reference labels (docs/decisions.md, D-111). The app does not call any cloud service.

Nothing in this release touches the network code. The firewall check from v0.2.0-rc1 (D-131) was not repeated. Some lines of the privacy checklist are still open (`docs/privacy.md`).

## License

AGPL-3.0-only. Shiori uses PyMuPDF, which is AGPL-3.0, so the whole app is AGPL-3.0.

## Checksums

Each installer comes with a SHA256SUMS file in the release assets. Compare it with the hash of your download before you run it.
