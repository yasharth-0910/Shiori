# ruff: noqa: E501
"""Turn one hand-written label spec into a label file (23 lines) and validate it.

    PYTHONPATH=. uv run python scripts/write_label.py <spec.json>

The spec is written by the labeler (a person or Claude Code reading the document), this
script only adds the boilerplate: doc_id, versions, provenance, the path rule (open
documents under data/eval/<split>/labels/, others under data/eval_private/<split>/labels/,
D-24), one line per field in schema order, list-field citations as the union of the items.
It extracts nothing from the document. A field missing from the spec is absent.

spec = {"doc": "<id prefix>", "fields": {"<field>": {
    "s": "present" | "absent" | "see",   # see = see_other_document
    "ja": str, "en": str, "n": normalized dict, "c": [sentence ids], "note": str}}}

It prints a warning when a quoted Japanese part (value_ja, text_ja, name_ja, split on
line breaks) is not found in the cited sentences, then the validate_labels result.
Dev-time only. Prints ids and rule names, never document text.
"""

import json
import re
import sys
from pathlib import Path

from shiori_core.fields import FIELD_IDS
from shiori_core.models import EXTRACTOR_VERSION

from collector.manifest import read_rows
from eval.documents import load_sentences
from eval.validate_labels import EVAL_DIR, PRIVATE_DIR, SPLITS_PATH, validate_file

SCHEMA_VERSION = "1.1.0"
LIST_FIELDS = {"eligibility", "deadlines", "required_documents"}


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def _provenance(note: str | None) -> dict:
    return {
        "pre_labelers": [],
        "agreement": None,
        "auto_checks": [],
        "reviewed_by": "claude_code",
        "review_note": note,
        "final_state": "silver_model_reviewed",
        "prompt_version": None,
        "labeler_overlap": False,
        "reviewed_choice": None,
    }


def _quoted(field: str, f: dict) -> list[str]:
    parts = [p for p in (f.get("ja") or "").split("\n") if p]
    for it in (f.get("n") or {}).get("items", []):
        for key in ("text_ja", "name_ja"):
            parts += [p for p in (it.get(key) or "").split("\n") if p]
    return parts


def build(spec: dict) -> tuple[Path, list[dict], list[str]]:
    rows = [r for r in read_rows() if r.doc_id.startswith(spec["doc"])]
    assert len(rows) == 1, f"{len(rows)} documents match {spec['doc']}"
    row = rows[0]
    splits = json.loads(SPLITS_PATH.read_text())
    root = EVAL_DIR if row.license_class == "open" else PRIVATE_DIR
    path = root / splits[row.issuer_org] / "labels" / f"{row.doc_id}.jsonl"
    by_id = {s.id: s for s in load_sentences(row)}
    unknown = set(spec["fields"]) - set(FIELD_IDS)
    assert not unknown, f"unknown fields {unknown}"
    lines: list[dict] = []
    warns: list[str] = []
    for field in FIELD_IDS:
        f = spec["fields"].get(field, {"s": "absent"})
        status = {"present": "present", "see": "see_other_document"}.get(
            f["s"], "absent"
        )
        cites = list(f.get("c", []))
        if field in LIST_FIELDS and status == "present":
            cites = list(
                dict.fromkeys(c for it in f["n"]["items"] for c in it["citations"])
            )
        if status == "absent":
            cites, ja, en, norm = [], None, None, None
        else:
            ja, en, norm = f.get("ja"), f.get("en"), f.get("n")
        blob = _squash("".join(by_id[c].text_orig for c in cites if c in by_id))
        warns += [
            f"{field}: quoted part not found in cited sentences"
            for p in _quoted(field, f)
            if status != "absent" and _squash(p) not in blob
        ]
        lines.append(
            {
                "doc_id": row.doc_id,
                "extractor_version": EXTRACTOR_VERSION,
                "schema_version": SCHEMA_VERSION,
                "field": field,
                "status": status,
                "value_ja": ja,
                "normalized": norm,
                "value_en": en,
                "citations": cites,
                "provenance": _provenance(f.get("note")),
            }
        )
    return path, lines, warns


def main(spec_path: str) -> int:
    spec = json.loads(Path(spec_path).read_text())
    path, lines, warns = build(spec)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))
    rows = {r.doc_id: r for r in read_rows()}
    errs = validate_file(path, rows, json.loads(SPLITS_PATH.read_text()))
    present = sum(x["status"] != "absent" for x in lines)
    print(f"{path}: {present} present/see, {len(lines) - present} absent")
    for w in warns:
        print("WARN", w)
    for e in errs:
        print("ERROR", e)
    unsure = [
        x["field"]
        for x in lines
        if (x["provenance"]["review_note"] or "").startswith("UNSURE:")
    ]
    print("UNSURE:", unsure)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
