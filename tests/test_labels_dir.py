# ruff: noqa: E501
"""D-151: --labels-dir for eval.validate_labels and scripts/export_chatml.py, and the --format doc record."""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from eval import validate_labels
from eval.silver.prompt import line
from eval.silver.run import ja_sentences

PLAN = Path("data/eval/train/key_plan.json")
OPEN_DIR = Path("data/eval/train/labels")
PRIVATE_DIR = Path("data/eval_private/train/labels")

pytestmark = (
    pytest.mark.corpus
)  # reads data/raw/ and the train labels; skipped when they are missing


def _plan() -> list[dict]:
    if not PLAN.exists():
        pytest.skip("no key_plan.json")
    return json.loads(PLAN.read_text())


def _export():
    spec = importlib.util.spec_from_file_location(
        "export_chatml", Path("scripts/export_chatml.py")
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _open_main_label() -> Path:
    for p in _plan():
        f = OPEN_DIR / f"{p['doc_id']}.jsonl"
        if p["group"] == "main" and p["license_class"] == "open" and f.exists():
            return f
    pytest.skip("no open main label file")


def test_validate_labels_dir_skips_only_the_path_rule(tmp_path):
    src = _open_main_label()
    dst = tmp_path / src.name  # not under data/eval/<split>/labels/
    shutil.copy(src, dst)
    assert validate_labels.main(["--labels-dir", str(tmp_path)]) == 0
    assert (
        validate_labels.main([str(dst)]) == 1
    )  # the same file as a plain path breaks the path rule
    dst.write_text(
        dst.read_text().replace('"status": "present"', '"status": "bogus"', 1)
    )
    assert (
        validate_labels.main(["--labels-dir", str(tmp_path)]) == 1
    )  # everything else is still checked


def test_export_labels_dir_needs_out_and_open_documents(tmp_path):
    export = _export()
    src = _open_main_label()
    shutil.copy(src, tmp_path / src.name)
    assert export.main(["--labels-dir", str(tmp_path)]) == 2  # no --out
    restricted = next((p for p in _plan() if p["license_class"] == "restricted" and (PRIVATE_DIR / f"{p['doc_id']}.jsonl").exists()), None)  # fmt: skip
    if restricted:
        bad = tmp_path / "bad"
        bad.mkdir()
        shutil.copy(PRIVATE_DIR / f"{restricted['doc_id']}.jsonl", bad)
        assert (
            export.main(["--labels-dir", str(bad), "--out", str(tmp_path / "o.jsonl")])
            == 1
        )


def test_export_doc_format_and_runtime_from_a_labels_dir(tmp_path):
    export = _export()
    src = _open_main_label()
    labels = tmp_path / "labels"
    labels.mkdir()
    shutil.copy(src, labels / src.name)
    out = tmp_path / "doc.jsonl"
    assert (
        export.main(["--labels-dir", str(labels), "--format", "doc", "--out", str(out)])
        == 0
    )
    (rec,) = [json.loads(x) for x in out.read_text().splitlines()]
    from collector.manifest import read_rows

    row = next(r for r in read_rows() if r.doc_id == src.stem)
    system, user, assistant = (m["content"] for m in rec["messages"])
    assert user.splitlines()[3:] == [
        line(s) for s in ja_sentences(row)
    ]  # the lines `eval.silver show` prints
    fields = json.loads(assistant)["fields"]
    gold = [json.loads(x) for x in src.read_text().splitlines()]
    assert set(fields) == {g["field"] for g in gold}
    assert all(set(v) == {"status", "value_ja", "value_en", "normalized", "citations"} for v in fields.values())  # fmt: skip
    assert "provenance" not in assistant and "provenance" not in user
    rt = tmp_path / "rt.jsonl"
    assert export.main(["--labels-dir", str(labels), "--out", str(rt)]) == 0
    assert rt.exists() and (tmp_path / "rt_window_misses.md").exists()
