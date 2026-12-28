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
