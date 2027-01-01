# ruff: noqa: E501
"""D-151: scripts/codex_folder.py check refuses anything that is not an open main or buffer document."""

import importlib.util
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.corpus
PLAN = Path("data/eval/train/key_plan.json")


def _mod():
    spec = importlib.util.spec_from_file_location(
        "codex_folder", Path("scripts/codex_folder.py")
    )
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_check_refuses_restricted_check_and_stray_files(tmp_path, capsys):
    if not PLAN.exists():
        pytest.skip("no key_plan.json")
    m = _mod()
    plan = json.loads(PLAN.read_text())
    assert m.build(tmp_path) == 0
    assert m.check(tmp_path) == 0
    restricted = next(p["doc_id"] for p in plan if p["license_class"] == "restricted")
    check_doc = next(p["doc_id"] for p in plan if p["group"] == "check")
    (tmp_path / "docs" / f"{restricted}.txt").write_text("x")
    (tmp_path / "docs_reserve" / f"{check_doc}.txt").write_text("x")
    (tmp_path / "notes.md").write_text("x")
    assert m.check(tmp_path) == 1
    out = capsys.readouterr().out
    assert (
        out.count("FAIL") == 4
    )  # restricted, not open + group of the check doc, the stray file


def test_restricted_folder_holds_only_main_documents(tmp_path, capsys):
    if not PLAN.exists():
        pytest.skip("no key_plan.json")
    m = _mod()
    plan = json.loads(PLAN.read_text())
    assert m.build(tmp_path) == 0
    assert m.build_restricted(tmp_path) == 0
    assert "Restricted documents" in (tmp_path / "README.md").read_text()
    n = len(list((tmp_path / "docs_restricted").glob("*.txt")))
    assert n == sum(p["group"] == "main" and p["license_class"] != "open" for p in plan)
    buffer_r = next(p["doc_id"] for p in plan if p["group"] == "buffer" and p["license_class"] != "open")  # fmt: skip
    open_main = next(p["doc_id"] for p in plan if p["group"] == "main" and p["license_class"] == "open")  # fmt: skip
    (tmp_path / "docs_restricted" / f"{buffer_r}.txt").write_text("x")
    (tmp_path / "docs_restricted" / f"{open_main}.txt").write_text("x")
    capsys.readouterr()
    assert m.check(tmp_path) == 1
    out = capsys.readouterr().out
    assert "group buffer, only main" in out and "open document" in out
