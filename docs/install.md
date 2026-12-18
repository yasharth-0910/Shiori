# Installing and running Shiori

Moved from the README on 2026-12-11 so the README stays short. Nothing here changed.

## Install the app

Installers are built by GitHub Actions (`.github/workflows/release.yml`) and attached to each release. Every push to main that changes code or packaging files also builds installers for four platforms and keeps them as run artifacts for 14 days. Each release also has a `SHA256SUMS-*.txt` file per platform; compare it with your download (`shasum -a 256 <file>` on macOS and Linux, `certutil -hashfile <file> SHA256` on Windows).

**The builds are not notarized or signed by a known developer.** That needs paid accounts (Apple Developer, a Windows code-signing certificate) and this is a solo project without them. The macOS app has an ad-hoc signature, which only seals the bundle so macOS does not call it damaged; it does not make Apple trust it. Your OS will warn you the first time. Only macOS on Apple Silicon (arm64) has been tested, by me. The macOS Intel, Windows and Linux builds are made by CI from the same pinned inputs and have not been run by anyone.

- **macOS.** Download `Shiori-<version>-mac-arm64.dmg` for Apple Silicon (M1 and newer) or `Shiori-<version>-mac-x64.dmg` for Intel (same signing, but nobody has run it).
  1. Open the .dmg and drag Shiori to Applications.
  2. Double-click Shiori in Applications. macOS says it cannot verify the app. Click Done (or OK).
  3. Open System Settings, Privacy & Security, scroll down to the message about Shiori and click Open Anyway. Enter your password or Touch ID, then click Open.
  After that it opens normally. If macOS still says "Shiori is damaged and can't be opened", the download flag is the cause. Clear it and try again:
  ```bash
  xattr -cr /Applications/Shiori.app
  ```
  The app is not notarized because notarizing needs a paid Apple Developer account, which this project does not have.
- **Windows.** Run `Shiori-<version>-win-x64.exe`. If SmartScreen says it protected your PC, click More info, then Run anyway.
- **Linux.** Download `Shiori-<version>-linux-x64.AppImage`, then `chmod +x Shiori-*.AppImage` and run it. On Ubuntu 22.04 and later it will not start without FUSE 2: `sudo apt install libfuse2`.

The installer does not contain a language model. On first run the app shows a Setup screen, where you click Download to get the model (about 5.7 GB, SHA-256 checked, see below). Scanned PDFs (pages that are images) need an optional OCR download of about 138 MB (SHA-256 checked, D-145), which the app offers when you add one. Those two downloads, each started by you, are the only network use, and they send none of your documents.

Manual test list (for the author, per platform):
1. Install on a clean user account (not the one used for development).
2. With Wi-Fi on, start the app and download the model on the Setup screen.
3. Turn Wi-Fi off.
4. Add a sample tender PDF and wait for it to finish.
5. Click a field's citation and check that the PDF opens on that page with the sentence highlighted.

Build an installer yourself (macOS arm64 shown; run from the repo root):

```
uv sync
uv run pyinstaller packaging/sidecar.spec --noconfirm --distpath packaging/build/sidecar --workpath build/pyi
uv run python packaging/fetch_llama.py --target macos-arm64
cd app && npm ci && cd ..
uv run python packaging/third_party_notices.py
cd app && npm run dist
```

The installer ends up in `app/release/`.

## Run it from source

You need: macOS (the only machine it has been run on), Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 22.13 or newer, and `llama-server` from llama.cpp (for example `brew install llama.cpp`).

```
uv sync
cd app
npm install
npm run dev
```

The first time, no model is installed, so the app opens a Setup screen. Pick a model and click Download. It downloads the GGUF file (Qwen3.5-9B is about 5.7 GB) from a pinned Hugging Face address and checks its SHA-256 before using it; if the hash does not match, the file is deleted. The only network use is downloading a model, which you start yourself and which sends none of your documents. If you already have the file, "Choose a model file from disk" uses it where it is after the same hash check (D-146). Then click Add document and choose a tender PDF. In my runs of this one notice on an M4 Mac, the model job took 116 s and 190 s (two runs, not a benchmark).

Details: `app/electron/registry.ts` (models, URLs, hashes) and `docs/decisions.md` D-99 and D-100.

