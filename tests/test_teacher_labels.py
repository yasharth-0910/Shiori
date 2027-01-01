# ruff: noqa: E501
"""P-048A2, D-153: the stored Codex labels match their manifest, stay in their group, and the policy table is consistent."""

import json
from pathlib import Path

import pytest

from eval import teacher_labels as tl

STORE = Path("data/eval/train/teacher_labels")


def test_wrong_pointer_is_not_wrong_shown():
    r = {"pred": "see_other_document", "value_ok": False, "wrong_shown": False}
    assert tl.is_wrong_pointer(r) and tl.row_wrong(r)
    assert not tl.is_wrong_pointer({**r, "value_ok": True})


def test_policies_only_turn_on_model_calls():
    assert tl.POLICIES["rules only"] == set()
    assert tl.POLICIES["full hybrid"] == set(tl.MODEL_CALLS)
    assert all(on <= set(tl.MODEL_CALLS) for on in tl.POLICIES.values())


def test_stored_labels_match_manifest_and_groups():
    if not (STORE / "MANIFEST.json").exists():
        pytest.skip("no stored teacher labels")
    plan = tl.plan()
    manifest = json.loads((STORE / "MANIFEST.json").read_text())
    for e in manifest["files"]:
        f = STORE / e["set"] / f"{e['doc_id']}.jsonl"
        assert tl.sha(f) == e["sha256"]
        assert (
            plan[e["doc_id"]]["group"]
            == {"main": "main", "reserve": "buffer"}[e["set"]]
        )
        assert plan[e["doc_id"]]["license_class"] == "open"
    assert len({e["doc_id"] for e in manifest["files"]}) == len(manifest["files"])
