# ruff: noqa: E501
"""P-052: why the model's list answers are wrong when shown. Sorts every list wrong-shown row by item.

    uv run python -m eval.list_errors --records data/eval_private/train/p048a_main_hybrid.json --trace p048a_main --labels train
    uv run python -m eval.list_errors --records eval/reports/run_dev_p047_hybrid_power.json --trace dev_p047_hybrid_power --labels dev --name dev_check

`--records` is a scored run (a json list of records, or an eval report with "records"), `--trace` the name of
the saved hybrid trace of the same run (data/cache/hybrid/trace_<name>.json: each call's kept and dropped items,
eval.hybrid.save_trace). The items of a row are the call's items marked "kept" in that trace, against the label's
items, paired the way the scorer pairs them (eval.silver.agree.item_same, one to one). Dev-time only, no model, no
network. Writes <name>.json and <name>.md under data/eval_private/train/ (gitignored): doc prefixes, field names,
organizations and counts; no document text.

Causes, one per item problem (a row can have several; its main cause is the first in CAUSES that it has):
  label_doubtful      the label item itself does not hold up (reason given), so the pairing says nothing about the model
  polarity_flipped    eligibility: same wording and kind, polarity differs
  wrong_kind          same sentence, the kind (deadlines: the kind or submission mode) differs
  wrong_datetime      deadlines: same kind, the date or the time differs
  split_merged        the same content is cut or joined differently (several answer items for one label item or the reverse,
                      or the text of the item differs from the label's on the same sentence)
  extra_item          an answer item with no label item on its sentences
  missing_item        a label item with no answer item on its sentences
  unexplained         the scorer calls the row wrong but no item problem was found (the trace and the run disagree)
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from shiori_core.extract import llm
from shiori_core.extract.rules import value_in_citation

from collector.manifest import read_rows
from eval.documents import load_sentences
from eval.run import read_labels
from eval.silver.agree import (
    ACTIVE,
    FUZZY_LONG,
    _match,
    item_same,
    overlap,
    similar,
)

OUT = Path("data/eval_private/train")
TRACES = Path("data/cache/hybrid")
LABEL_DIRS = {
    "train": [Path("data/eval/train/labels"), Path("data/eval_private/train/labels")],
    "dev": [Path("data/eval/dev/labels"), Path("data/eval_private/dev/labels")],
}
CAUSES = (
    "label_doubtful",
    "polarity_flipped",
    "wrong_kind",
    "wrong_datetime",
    "split_merged",
    "extra_item",
    "missing_item",
    "unexplained",
)
# The likely fix for each cause, and why. A judgment written here, not measured: the counts say how many rows each could reach at most.
FIX = {
    "label_doubtful": ("scoring convention or label review", "the label, not the model, is in question; a fix is a label decision, not code"),
    "polarity_flipped": ("code check", "the guide rule on a kept negation (NEGATION_END) already sets polarity; a wider rule is a check, and training can also teach it"),
    "wrong_kind": ("training", "the kind is the model's reading of the sentence; D-73 style cue rules reach only the electronic receipt cases"),
    "wrong_datetime": ("code check", "the date and time are in the cited sentence: read them from it (as _recover_date does) instead of trusting the model's"),
    "split_merged": ("scoring convention", "the same content is cut differently; a looser item match (list_items_by_citation) or a labeling rule would count it, training would not change how a human cuts it"),
    "extra_item": ("training", "the model adds items nobody labeled; abstaining is learned, a check cannot know the label"),
    "missing_item": ("training, or retrieval when the label's sentence was not sent", "split in the table into not_retrieved (retrieval) and retrieved (training)"),
    "unexplained": ("none", "check the trace against the run"),
}  # fmt: skip


def label_items(line: dict | None) -> list[dict]:
    if not line or line["status"] != "present":
        return []
    return list((line.get("normalized") or {}).get("items", []))


def kept(stat: dict | None) -> list[dict]:
    """The call's items that survived every check, from the saved trace."""
    return [it for it, verdict in (stat or {}).get("trace", []) if verdict == "kept"]


def doubtful(field: str, g: dict, by_id: dict) -> str | None:
    """Why a label item does not hold up, or None. Only what code can see: its text is not in the sentences it cites, or it has no date."""
    cited = [by_id[c] for c in g.get("citations", []) if c in by_id]
    if not cited:
        return "label item cites no sentence of the document"
    if field == "deadlines":
        return (
            None
            if g.get("datetime") or g.get("relative_text")
            else "label deadline has no date and no relative text"
        )
    value = g.get(llm.TEXT_KEY[field]) or ""
    return (
        None
        if value_in_citation(value, cited)
        else "label text is not inside its cited sentences"
    )


def near(field: str, p: dict, g: dict) -> str:
    """The cause of a pair that share a sentence but are not the same item."""
    if field == "eligibility":
        if similar(p.get("text_ja"), g.get("text_ja"), FUZZY_LONG):
            if p.get("polarity") != g.get("polarity"):
                return "polarity_flipped"
            return "wrong_kind" if p.get("kind") != g.get("kind") else "split_merged"
        return "split_merged"
    if field == "deadlines":
        if p.get("kind") != g.get("kind"):
            return "wrong_kind"
        return (
            "wrong_datetime"
            if p.get("datetime") != g.get("datetime")
            else "split_merged"
        )  # flags or relative text differ
    return "split_merged"  # required_documents: the name differs on the same sentence


def classify(
    field: str, gold: list[dict], pred: list[dict], by_id: dict, sent_ids: set[str]
) -> list[tuple[str, str]]:
    """(cause, detail) for every item problem of one row; empty when the scorer would accept the row."""
    if _match(pred, gold, lambda p, g: item_same(field, p, g, ACTIVE)):
        return []
    free_g = list(range(len(gold)))
    free_p: list[int] = []
    for k, p in enumerate(pred):  # same items pair first, one to one
        hit = next((i for i in free_g if item_same(field, p, gold[i], ACTIVE)), None)
        if hit is None:
            free_p.append(k)
        else:
            free_g.remove(hit)
    out: list[tuple[str, str]] = []
    todo_g = set(free_g)
    todo_p = set(free_p)
    while todo_p:  # groups of unpaired items that share a cited sentence
        k = todo_p.pop()
        grp_p, grp_g = {k}, set()
        grew = True
        while grew:
            grew = False
            for i in list(todo_g):
                if any(
                    overlap(pred[x].get("citations", []), gold[i].get("citations", []))
                    for x in grp_p
                ):
                    grp_g.add(i)
                    todo_g.discard(i)
                    grew = True
            for x in list(todo_p):
                if any(
                    overlap(pred[x].get("citations", []), gold[i].get("citations", []))
                    for i in grp_g
                ):
                    grp_p.add(x)
                    todo_p.discard(x)
                    grew = True
        if not grp_g:
            out.append(
                (
                    "extra_item",
                    "label has no item"
                    if not gold
                    else "no label item on its sentences",
                )
            )
        elif (
            why := next(
                (w for i in grp_g if (w := doubtful(field, gold[i], by_id))), None
            )
        ) is not None:
            out.append(("label_doubtful", why))
        elif len(grp_p) != len(grp_g):
            out.append(
                (
                    "split_merged",
                    f"{len(grp_p)} answer items for {len(grp_g)} label items",
                )
            )
        else:
            out.append((near(field, pred[min(grp_p)], gold[min(grp_g)]), ""))
    for i in sorted(todo_g):
        why = doubtful(field, gold[i], by_id)
        if why:
            out.append(("label_doubtful", why))
        else:
            seen = bool(set(gold[i].get("citations", [])) & sent_ids)
            out.append(("missing_item", "retrieved" if seen else "not_retrieved"))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eval.list_errors")
    ap.add_argument("--records", required=True, type=Path)
    ap.add_argument(
        "--trace",
        required=True,
        help="name of data/cache/hybrid/trace_<name>.json from the same run",
    )
    ap.add_argument("--labels", default="train", choices=sorted(LABEL_DIRS))
    ap.add_argument("--name", default="p052_list_errors")
    a = ap.parse_args(argv)
    raw = json.loads(a.records.read_text())
    recs = raw["records"] if isinstance(raw, dict) else raw
    trace = json.loads((TRACES / f"trace_{a.trace}.json").read_text())
    calls = {(d, s["field"]): s for d, s in trace}
    docs = {r["doc"] for r in recs}
    rows = {r.doc_id[:12]: r for r in read_rows() if r.doc_id[:12] in docs}
    rep: dict = {
        "records": str(a.records),
        "trace": a.trace,
        "rows": [],
        "by_cause": {},
    }
    wrong = [r for r in recs if r["field"] in llm.LIST_FIELDS and r["wrong_shown"]]
    for r in sorted(wrong, key=lambda r: (r["doc"], r["field"])):
        row = rows[r["doc"]]
        gold = read_labels(row.doc_id, LABEL_DIRS[a.labels]) or {}
        by_id = {s.id: s for s in load_sentences(row) if s.language == "ja"}
        stat = calls.get((r["doc"], r["field"]))
        causes = classify(
            r["field"],
            label_items(gold.get(r["field"])),
            kept(stat),
            by_id,
            set((stat or {}).get("retrieved", [])),
        )
        if not causes:
            causes = [("unexplained", "no call in the trace" if stat is None else "")]
        main_cause = next(c for c in CAUSES if any(x[0] == c for x in causes))
        rep["rows"].append(
            {
                "doc": r["doc"],
                "field": r["field"],
                "org": row.issuer_org,
                "main": main_cause,
                "causes": causes,
            }
        )
    rows_by: dict[str, set[tuple[str, str]]] = defaultdict(set)
    items_by: Counter = Counter()
    for x in rep["rows"]:
        for c, d in x["causes"]:
            key = c if c != "missing_item" else f"missing_item ({d})"
            rows_by[key].add((x["doc"], x["field"]))
            items_by[key] += 1
    rep["by_cause"] = {
        k: {"rows": len(v), "items": items_by[k]} for k, v in sorted(rows_by.items())
    }
    rep["main_cause_rows"] = dict(Counter(x["main"] for x in rep["rows"]))
    rep["by_field"] = {
        f: dict(Counter(x["main"] for x in rep["rows"] if x["field"] == f))
        for f in llm.LIST_FIELDS
    }
    rep["by_org"] = {
        o: dict(Counter(x["main"] for x in rep["rows"] if x["org"] == o))
        for o in sorted({x["org"] for x in rep["rows"]})
    }
    md = [f"# P-052: list wrong-shown rows by cause ({a.name})", "",
          f"Records `{a.records.name}`, trace `{a.trace}`, labels {a.labels}. {len(rep['rows'])} list wrong-shown rows. Doc prefixes, fields, organizations and counts only.", "",
          "A row can have several item problems; `main` is the first of the order below that the row has. `rows` counts rows that have the cause at all (the most a fix for it could reach); `items` counts item problems.", "",
          "| cause | main cause rows | rows with it | items | likely fix | why |", "|---|---|---|---|---|---|"]  # fmt: skip
    for c in CAUSES:
        keys = [k for k in rep["by_cause"] if k == c or k.startswith(c + " (")]
        n_rows = len({t for k in keys for t in rows_by[k]})
        if not n_rows and not rep["main_cause_rows"].get(c):
            continue
        fix, why = FIX[c]
        md.append(
            f"| {c} | {rep['main_cause_rows'].get(c, 0)} | {n_rows} | {sum(items_by[k] for k in keys)} | {fix} | {why} |"
        )
    for k in rep["by_cause"]:
        if k.startswith("missing_item ("):
            md.append(
                f"| &nbsp;&nbsp;{k} | | {rep['by_cause'][k]['rows']} | {rep['by_cause'][k]['items']} | {'retrieval' if 'not_retrieved' in k else 'training'} | |"
            )
    md += [
        "",
        "## Main cause per field",
        "",
        "| field | " + " | ".join(CAUSES) + " |",
        "|---|" + "---|" * len(CAUSES),
    ]
    md += [
        f"| {f} | " + " | ".join(str(v.get(c, 0)) for c in CAUSES) + " |"
        for f, v in rep["by_field"].items()
    ]
    md += [
        "",
        "## Main cause per organization",
        "",
        "| organization | rows | " + " | ".join(CAUSES) + " |",
        "|---|---|" + "---|" * len(CAUSES),
    ]
    md += [
        f"| {o} | {sum(v.values())} | "
        + " | ".join(str(v.get(c, 0)) for c in CAUSES)
        + " |"
        for o, v in rep["by_org"].items()
    ]
    md += ["", "## Rows", ""] + [
        f"- {x['doc']} {x['field']}: {x['main']} ({', '.join(c + (' ' + d if d else '') for c, d in x['causes'])})"
        for x in rep["rows"]
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.name}.json").write_text(
        json.dumps(rep, indent=1, ensure_ascii=False) + "\n"
    )
    (OUT / f"{a.name}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:30]))
    print(f"wrote {OUT / (a.name + '.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
