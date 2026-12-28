# ruff: noqa: E501
"""Score the rules or the hybrid extractor on one key_plan group of train documents.

    uv run python -m eval.train_score --group main --extractor rules
    SHIORI_SCALARS=1 uv run python -m eval.train_score --group check --extractor hybrid --name check_p047_hybrid

`main` is the tuning group: the report keeps the per-field and per-record rows. `check` is
the held-back group (D-147): the saved report and the terminal show headline counts only
(overall and tier 1, document count, model seconds, calls, failed calls); no document id,
no field, no record, no text. Same scoring as eval.run (eval.run.evaluate), so the numbers
are comparable with the dev runs. Dev-time only; train, never dev or test; no cloud call.
"""

import argparse
import json
import sys
from pathlib import Path

from collector.manifest import read_rows
from eval import run

KEY_PLAN = Path("data/eval/train/key_plan.json")
DIRS = [Path("data/eval/train/labels"), Path("data/eval_private/train/labels")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eval.train_score")
    ap.add_argument("--group", required=True, choices=["main", "check"])
    ap.add_argument("--extractor", default="rules", choices=["rules", "hybrid"])
    ap.add_argument(
        "--name", help="save eval/reports/run_<name>.json (and .md for main)"
    )
    ap.add_argument(
        "--records-out",
        help="main only: write the scored records (doc prefix, field, booleans; no text) to this json file (P-048A)",
    )
    a = ap.parse_args(argv)
    ids = {
        e["doc_id"] for e in json.loads(KEY_PLAN.read_text()) if e["group"] == a.group
    }
    rows = [r for r in read_rows() if r.doc_id in ids]
    from eval.documents import load_sentences

    try:
        recs, skipped = run.evaluate(
            rows, DIRS, run.EXTRACTORS[a.extractor], load_sentences
        )
    finally:
        if a.extractor == "hybrid":
            from eval import hybrid

            hybrid.stop()
    scored = [r for r in rows if r.doc_id not in skipped]
    rep = run.build(recs, skipped, scored, a.name or f"train_{a.group}_{a.extractor}",
                    f"train/{a.group}", a.extractor, run.reviewed_count(scored, DIRS), {})  # fmt: skip
    if a.extractor == "hybrid":
        from eval import hybrid

        st = [s for _, s in hybrid.State.stats]
        rep["model"] = {
            "model_file": hybrid.MODEL.name, "calls": len([s for s in st if s.sentences_sent]),
            "failed_calls": sum(bool(s.call_failed) for s in st),
            "model_seconds": round(sum(s.seconds for s in st), 1),
        }  # fmt: skip
    print(
        f"{a.group}: {len(scored)} documents scored, {len(skipped)} skipped (no label file)"
    )
    for k, v in rep["overall"].items():
        print(f"  {k}: {run.cell(*v)}")
    print(f"  tier 1 verified accuracy: {run.cell(*rep['tier1']['verified_accuracy'])}")
    if "model" in rep:
        print(f"  model: {rep['model']}")
    if a.group == "main":
        sm = [r for r in recs if r["field"] == "submission_modes"]
        print(f"  submission_modes: verified {sum(r['verified_ok'] for r in sm)} of {len(sm)}, "
              f"wrong shown {sum(r['wrong_shown'] for r in sm)}")  # fmt: skip
    if a.records_out:
        if a.group != "main":
            raise SystemExit("--records-out is for the main group only")
        Path(a.records_out).write_text(json.dumps(recs) + "\n")
        print(f"wrote {a.records_out}")
    if a.name:
        if (
            a.group == "check"
        ):  # counts only: no ids, fields, records or per-field tables
            keep = ("name", "split", "extractor", "date", "git_commit", "extractor_version",
                    "schema_version", "overall", "tier1", "model")  # fmt: skip
            rep = {k: rep[k] for k in keep if k in rep}
            rep["documents_scored"] = len(scored)
            out = run.REPORTS / f"run_{a.name}.json"
            if out.exists():
                raise SystemExit(f"{out} exists; pick a new --name")
            out.write_text(json.dumps(rep, indent=1) + "\n")
            print(f"wrote {out}")
        else:
            print("wrote", *run.write(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
