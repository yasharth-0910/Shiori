# ruff: noqa: E501
"""The optional OCR download (P-041, D-145), Python side: the file lists the three places keep
(the build script, the app's registry, the engine check) agree; an unpacked-but-incomplete
folder counts as not installed; OCR sentences carry a flag the UI reads; a scan reports
which page it is on."""

import hashlib
import re
import sys
from pathlib import Path

import pymupdf
import pytest
from shiori_core.ingest import read_pages
from shiori_core.models import Sentence
from shiori_core.ocr import OcrEngine, OcrUnavailableError
from shiori_core.ocr.ndlocr import ENV_VAR, REQUIRED, NdlocrEngine, engine_installed
from test_ocr import FakeEngine, _image_page

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = (ROOT / "app" / "electron" / "registry.ts").read_text()
sys.path.insert(0, str(ROOT / "packaging"))
import build_ocr_pack  # noqa: E402  # pyright: ignore[reportMissingImports]


def _registry_required() -> list[str]:
    block = REGISTRY[REGISTRY.index("required: [") :]
    return re.findall(r'"([^"]+)"', block[: block.index("]")])


def test_the_three_file_lists_agree() -> None:
    """build script = registry `required` = the engine's own check (which does not need LICENCE)."""
    assert list(build_ocr_pack.REQUIRED) == _registry_required()
    assert [r for r in _registry_required() if r != "LICENCE"] == list(REQUIRED)


def test_registry_pins_the_archive_the_build_script_makes() -> None:
    assert f'file: "{build_ocr_pack.NAME}"' in REGISTRY
    assert f"releases/download/ocr-pack-1/{build_ocr_pack.NAME}" in REGISTRY
    built = ROOT / "packaging" / "build" / build_ocr_pack.NAME
    if not built.is_file():
        pytest.skip("pack not built here (uv run python packaging/build_ocr_pack.py)")
    digest = hashlib.sha256(built.read_bytes()).hexdigest()
    assert f'sha256: "{digest}"' in REGISTRY
    assert f"sizeBytes: {built.stat().st_size}," in REGISTRY


def _folder(root: Path, skip: str | None = None, empty: str | None = None) -> Path:
    for rel in REQUIRED:
        if rel == skip:
            continue
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"" if rel == empty else b"x")
    return root


def test_an_incomplete_folder_is_not_installed(tmp_path: Path) -> None:
    assert engine_installed(_folder(tmp_path / "a"))
    assert not engine_installed(None)
    assert not engine_installed(tmp_path / "nothing")
    for rel in REQUIRED:
        assert not engine_installed(_folder(tmp_path / f"s{hash(rel)}", skip=rel)), rel
    assert not engine_installed(_folder(tmp_path / "e", empty=REQUIRED[-1]))


def test_the_engine_refuses_an_incomplete_folder_without_naming_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = _folder(tmp_path / "ocr-中", skip=REQUIRED[-1])
    monkeypatch.setenv(ENV_VAR, str(root))
    with pytest.raises(OcrUnavailableError) as e:
        NdlocrEngine()
    assert str(root) not in str(e.value) and "ocr-" not in str(e.value)


def test_the_folder_may_appear_after_the_sidecar_started(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The app names the folder before OCR is installed; looking again later must work (no cached 'missing')."""
    root = tmp_path / "ocr"
    monkeypatch.setenv(ENV_VAR, str(root))
    with pytest.raises(OcrUnavailableError):
        NdlocrEngine()
    _folder(
        root
    )  # installed now; the next call finds it (it fails later, at import, not here)
    assert engine_installed(root)


def test_a_scan_reports_the_page_it_is_on(tmp_path: Path) -> None:
    pdf = tmp_path / "scan.pdf"
    doc = pymupdf.open()
    _image_page(doc)
    _image_page(doc)
    doc.save(pdf)
    seen: list[tuple[int, int]] = []
    engine: OcrEngine = FakeEngine()
    got = read_pages(pdf, engine, progress=lambda n, of: seen.append((n, of)))
    assert seen == [(1, 2), (2, 2)]
    assert all(ln.source == "ocr" for p in got.pages for ln in p.lines)


def test_sentences_from_ocr_carry_the_flag_and_others_do_not() -> None:
    from sidecar.server import build_fields

    def sent(i: str, source: str) -> Sentence:
        return Sentence(
            id=i, page=1, section_path=[], section_titles=[], text_orig="令和8年10月13日",
            text_norm="令和8年10月13日", norm_to_orig=list(range(9)), boxes=[], source=source,  # type: ignore[arg-type]
        )  # fmt: skip

    from shiori_core.extract.rules import Extracted

    x = Extracted(
        field="title", value_ja="令和8年10月13日", normalized={}, citations=["a", "b"]
    )
    got = build_fields("d", "f.pdf", "notice", [sent("a", "ocr"), sent("b", "text_layer")], {"title": x})  # fmt: skip
    assert got.sentences["a"].ocr is True
    assert got.sentences["b"].ocr is False
