# PyInstaller spec for the sidecar (D-112). Build from the repo root:
#   uv run pyinstaller packaging/sidecar.spec --noconfirm
# Output: dist/shiori-sidecar/shiori-sidecar (onedir). The frozen sidecar does not need the repo:
# shiori_core has no data files. The OCR engine's own files (NDLOCR-Lite's src/ and models) are NOT in it: the user
# downloads them once (D-145) and the sidecar imports them from that folder at run time. Their imports cannot be seen from
# here, so the third-party packages they need are listed as hidden imports below (P-041). Without the files a scan is
# refused with scan_not_supported.
# Dev-time code (collector, eval, training) is never imported by the sidecar and is excluded.
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH).parent  # repo root; SPECPATH is this file's folder

hidden = [
    *collect_submodules("uvicorn"),  # loops, protocols and lifespan are chosen by name at run time
    *collect_submodules("starlette"),
    *collect_submodules("fastapi"),
    *collect_submodules("pydantic"),
    *collect_submodules("pydantic_core"),
    *collect_submodules("shiori_core"),
    *collect_submodules("sidecar"),
    "pymupdf",
    "anyio._backends._asyncio",
    # What NDLOCR-Lite's src/ imports when it runs (found by reading its imports at commit 636d1cf; a missing one shows as
    # an ImportError on the first scanned page, which tests/test_ocr_pack.py cannot see: run the frozen check in D-145).
    "onnxruntime",
    "cv2",
    "yaml",
    "lxml",
    "lxml.etree",
    "lxml._elementpath",
    "tqdm",
    "PIL",
    "PIL.Image",
    "PIL.ImageDraw",
    *collect_submodules("networkx"),
    # its standard-library imports, which nothing else in the sidecar may import
    "argparse", "collections", "concurrent.futures", "copy", "enum", "functools", "glob", "io", "itertools", "json",
    "logging", "math", "random", "re", "shutil", "time", "tomllib", "typing", "uuid", "xml.etree.ElementTree",
]

a = Analysis(
    [str(root / "sidecar" / "__main__.py")],
    pathex=[str(root), str(root / "core")],
    hiddenimports=hidden,
    # PIL was excluded in v0.2.0 (P-020, Pillow advisories, nothing used it). The OCR engine imports it, so it is back (D-145).
    excludes=["collector", "eval", "training", "tkinter", "pytest", "httpx", "bs4", "openpyxl"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="shiori-sidecar",
    console=True,  # stdout carries the {"port","token"} line the app reads
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="shiori-sidecar", upx=False)
