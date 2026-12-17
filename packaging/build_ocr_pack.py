# ruff: noqa: E501
"""Dev-time only: build the OCR pack, the one archive the app downloads (P-041, D-145). Never imported by the app.

    git clone --depth 1 https://github.com/ndl-lab/ndlocr-lite models/ndlocr-lite   # once (D-36), at commit 636d1cf
    uv run python packaging/build_ocr_pack.py       # writes packaging/build/ndlocr-lite-636d1cf.tar.gz (+ .sha256)

The pack is NDLOCR-Lite's `src/` folder (code, config and the four ONNX models) plus its `LICENCE`
(CC BY 4.0), taken from the files git tracks at the pinned commit, so a stray `__pycache__` or a
local edit cannot get in. The archive is built to be the same bytes every time (sorted names, mtime 0,
owner 0, gzip header with no name or time): build it twice and the SHA-256 must match. It is plain
ustar with short ASCII names, which is all the app's own extractor (app/electron/untar.ts) reads.

The printed SHA-256, size and unpacked size go into `OCR_PACK` in app/electron/registry.ts. The archive
is uploaded to a Shiori GitHub release by hand; this script never uploads anything.
"""

import argparse
import gzip
import hashlib
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMIT = "636d1cfeb1331f89f4048f416e49e23a09a714b5"
NAME = f"ndlocr-lite-{COMMIT[:7]}.tar.gz"
# The same rule as the extractor: ASCII segments that do not start with a dot, no backslash, no spaces.
SAFE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*(/[A-Za-z0-9_][A-Za-z0-9_.-]*)*$")
# Not part of the engine: a notebook checkpoint a contributor committed by mistake.
SKIP = (".ipynb_checkpoints",)
# What the app checks after unpacking (registry.ts `required`); app/test and tests/test_ocr_pack.py keep the lists equal.
REQUIRED = (
    "src/ocr.py",
    "src/deim.py",
    "src/parseq.py",
    "src/config/ndl.yaml",
    "src/config/NDLmoji.yaml",
    "src/model/deim-s-1024x1024.onnx",
    "src/model/parseq-ndl-24x256-30-tiny-189epoch-tegaki3-r8data-202604.onnx",
    "src/model/parseq-ndl-24x384-50-tiny-300epoch-tegaki3-r8data-202604.onnx",
    "src/model/parseq-ndl-24x768-100-tiny-153epoch-tegaki3-r8data-202604.onnx",
    "LICENCE",
)


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True
    ).stdout


def pack_files(repo: Path) -> list[str]:
    """Tracked files under src/, plus LICENCE, at the pinned commit; refuses a checkout that is not it."""
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    if head != COMMIT:
        sys.exit(f"{repo} is at {head[:7]}, the pack is pinned to {COMMIT[:7]}")
    if git(repo, "status", "--porcelain", "--untracked-files=no").strip():
        sys.exit(
            f"{repo} has local changes to tracked files; the pack is built from the commit"
        )
    names = [n for n in git(repo, "ls-files", "-z", "src").decode().split("\0") if n]
    names = sorted({*names, "LICENCE"})
    names = [n for n in names if not any(s in n.split("/") for s in SKIP)]
    bad = [n for n in names if not SAFE.match(n) or len(n) > 99]
    if bad:
        sys.exit(f"names the extractor would refuse: {bad[:3]}")
    missing = [r for r in REQUIRED if r not in names]
    if missing:
        sys.exit(f"required files missing: {missing}")
    return names


def build(repo: Path, out: Path) -> tuple[str, int, int, int]:
    names = pack_files(repo)
    raw = io.BytesIO()
    unpacked = 0
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for n in names:
            data = (repo / n).read_bytes()
            info = tarfile.TarInfo(n)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))
            unpacked += len(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as f:
        # filename="" and mtime=0: no name and no time in the gzip header, so the bytes repeat
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=f, mtime=0, compresslevel=9
        ) as gz:
            gz.write(raw.getvalue())
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_name(out.name + ".sha256").write_text(f"{digest}  {out.name}\n")
    return digest, out.stat().st_size, unpacked, len(names)


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--repo", type=Path, default=ROOT / "models" / "ndlocr-lite")
    ap.add_argument("--out", type=Path, default=ROOT / "packaging" / "build" / NAME)
    a = ap.parse_args()
    digest, size, unpacked, count = build(a.repo, a.out)
    print(f"file       {a.out}")
    print(f"sha256     {digest}")
    print(f"sizeBytes  {size}")
    print(f"unpackedBytes {unpacked}  ({count} files)")


if __name__ == "__main__":
    main()
