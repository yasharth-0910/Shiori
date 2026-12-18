<p align="center"><img src="docs/assets/shiori-banner.png" alt="Shiori: Japanese tenders, in English, with receipts. A Japanese deadline line is boxed in red and linked to its English answer, 26 Oct 2026, 17:00 JST, Verified." width="100%"></p>

<p align="center">
<a href="https://shiori.yasharth.xyz"><b>Website</b></a> ·
<a href="https://github.com/yasharth-0910/Shiori/releases/latest"><b>Download</b></a> ·
<a href="https://youtu.be/O2WyxcuTm4k">Trailer (36 s)</a> ·
<a href="#help-wanted">Read Japanese? Help check it</a>
</p>

> **Early, and still being built.** It works on real tenders today, tested on macOS (Apple Silicon). Expect rough edges, and check answers against the Japanese.

Japanese public tenders are long and written in dense official Japanese. Shiori reads one on your own computer and tells you, in English, what you need before you bid: the title, who issued it, the deadlines, who may bid, what to send. Every answer points to the sentence it came from, so you can check it yourself.

<p align="center"><img src="docs/assets/shiori-receipt.gif" alt="Clicking the Title answer in Shiori opens the PDF on its Japanese sentence; the sentence is linked to the English answer card." width="720"></p>
<p align="center"><sub>Click an answer and the PDF opens on its sentence. Real output on a 2026 Wakayama Prefecture tender notice.</sub></p>

## What you get

| | |
|---|---|
| **23 fields in English** | Title, issuer, deadlines, eligibility, required documents, bonds and more. |
| **A receipt for every answer** | Click it and the PDF opens on that page with the source sentence boxed in red. |
| **Verified, Needs review or Not found** | Code checks each answer against the sentence it cites. No proof means Not found, not a guess. |
| **Deadlines in your time zone** | Japan time and yours, the original wording, the page, and export to your calendar. |
| **Your documents stay on your computer** | The model runs locally. The app goes online only to download it (and, if you choose, the OCR files for scanned PDFs), and your documents never go with it. |

<table>
<tr>
<td width="50%"><img src="docs/assets/shiori-fields.png" alt="Fields tab: 12 Verified, 3 Needs review, 8 Not found, with the title, issuer and notice date in English"><br><sub><b>Fields.</b> Every field says how sure it is.</sub></td>
<td width="50%"><img src="docs/assets/shiori-deadlines.png" alt="Deadlines tab: bid by mail 26 Oct 2026 17:00 JST and bid in person 27 Oct 2026 14:00 JST, both Verified, page 2"><br><sub><b>Deadlines.</b> Japan time, your time, the page.</sub></td>
</tr>
</table>

## Get it

Download from **[shiori.yasharth.xyz](https://shiori.yasharth.xyz)** or [GitHub Releases](https://github.com/yasharth-0910/Shiori/releases/latest).

- **macOS on Apple Silicon** is the build I've tested. Intel Mac, Windows and Linux builds exist, but nobody has run them yet.
- On first launch you download the model (about 5.7 GB) with a click, or point Shiori at a copy you already have, which it uses where it is. After that it makes no network requests while you work.
- The app isn't signed, so your computer warns you the first time. [What to click](docs/install.md).
- Scanned PDFs (pages that are images) are read with an optional OCR download (about 138 MB), which the app offers when you add one. Answers read by OCR always show Needs review.
- Shiori can keep your documents in a saved Library, encrypted on your computer. It stays off until you say Yes, and saving has only been tried on macOS. After an update your Mac asks once for your login password: choose Always Allow.

## How well it works today

One test on 10 tenders it had never seen, run once (15 Dec 2026, v0.3.0; the same 10 tenders as v0.1, which got 43%). v0.4.0 reads PDFs with a text layer the same way, so the test was not run again, and these numbers say nothing about scans:

| | |
|---|---|
| Pointed at the right sentence | 89% (156 of 175) |
| Got the field right | 49% (94 of 190) |
| Showed a wrong answer | 13% (25 of 190) |
| Showed an answer its own source didn't support | 0 of 76 |

It's cautious: 40% of the answers that exist (50 of 126) still come out as Not found, and the long lists (eligibility, deadlines, required documents) are the weak spot (18 of the 25 wrong answers). On agencies it wasn't built around it is much quieter than on the documents it was built on (49% here, 81% on the development set), mostly on notices from local governments. The reference answers haven't been checked by a native reader yet, so treat these numbers as early. Full report: [`eval/reports/test_milestone_v0_3.md`](eval/reports/test_milestone_v0_3.md). The earlier run: [`eval/reports/test_milestone_v0_1.md`](eval/reports/test_milestone_v0_1.md).

## Privacy

Your document, its text and the results stay on your machine. The window that shows your document can't reach the internet, there's no telemetry, and the only network use is two downloads you start yourself: the model, and the optional OCR files. What was measured, and what wasn't yet, is in [`docs/privacy.md`](docs/privacy.md).

One thing to know about how it was built: during development, some public tender documents were sent to cloud AI services to make reference answers for testing (D-111). The app itself never calls a cloud service.

## Roadmap

- **Done:** v0.1 (read, check, export), installers for every desktop, and v0.2 (a saved Library, encrypted on your disk).
- **Now:** everyday Windows laptops, and answers checked by native readers.
- **Next:** sharper lists from a model fine-tuned on real tenders (LoRA).

## Help wanted

If you read Japanese, try Shiori on one tender and tell me where the English or the boxed sentence is wrong. Open an [issue](https://github.com/yasharth-0910/Shiori/issues/new) or message me on [LinkedIn](https://www.linkedin.com/in/yasharth-singh-b2493b284/). A native reader's check is the main thing missing.

If it's useful to you, you can [buy me a coffee](https://buymeacoffee.com/yashaarth/shiori-reading-japanese-tender-documents-english-sources).

## For developers

```
uv sync
cd app && npm install && npm run dev
```

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 22.13+, and `llama-server` from llama.cpp (`brew install llama.cpp`). Tests: `uv run pytest`. Building installers and the rest: [`docs/install.md`](docs/install.md). Design docs start at [`docs/roadmap.md`](docs/roadmap.md).

## Sources and license

The tender in the screenshots is the 2026 Wakayama Prefecture financial accounting system notice (入札公告), published at pref.wakayama.lg.jp under the prefecture's website terms of use (compatible with CC BY 4.0). Open documents used in this repo come from the Digital Agency, the Japan Meteorological Agency, the Government Procurement Portal, Hokkaido, Wakayama and Okayama prefectures, under PDL 1.0, the Government Standard Terms of Use 2.0, or CC BY 4.0-compatible terms. Documents whose terms don't allow redistribution are used locally only and are not in this repo. Details: [`docs/sources.md`](docs/sources.md).

Shiori is licensed under the GNU AGPL v3.0 (`LICENSE`), because it uses PyMuPDF, which is AGPL-3.0 (D-110). Models you download keep their own licenses.

A personal project by [Yasharth Singh](https://www.linkedin.com/in/yasharth-singh-b2493b284/).
