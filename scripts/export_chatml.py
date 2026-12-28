# ruff: noqa: E501
"""Export the `main` group's validated train labels as ChatML records for LoRA training (D-147).

    PYTHONPATH=. uv run python scripts/export_chatml.py [--skip-unsure] [--augment-scalar-subsets N]
    PYTHONPATH=. uv run python scripts/export_chatml.py --format sv4 [--skip-unsure] [--max-tokens N]

Only documents of group `main` in data/eval/train/key_plan.json are read (the `check` and
`buffer` groups never are, so they cannot leak into training), and only train-split ones.

--format runtime (default): the calls the app makes (`core/shiori_core/extract/llm.py`,
`sidecar/__main__.py`), one record per call:

    {"messages": [system, user, assistant], "meta": {"doc": <8-char prefix>, "call": ..., "empty": bool}}

- eligibility, deadlines, required_documents: `llm.SYSTEM` and `llm.prompt(field, llm.retrieve(...))`,
  for each list field that applies to the document type and retrieves at least one sentence
  (no sentence, no call at run time, no record).
- scalars: `llm.SCALAR_SYSTEM` and `llm.scalar_prompt` for the scalar fields that apply and that
  `rules.extract` did not find, with `llm.scalar_sentences` as the window.
- scalars_aug: --augment-scalar-subsets N extra scalar calls per document (default 1), each on a
  random subset of at least half the applicable scalar fields (seeded by doc id), as on an
  unseen agency's template where the rules miss most fields. A subset equal to a call already
  made for the document is skipped.

The assistant turn is the gold answer in the runtime schema (`llm.schema_for`, `llm.scalar_schema`):
list items without flags or translations, an empty list when the window holds no gold item,
null for an absent field and for see_other_document (the scalar call has no way to say it).
Raw JSON, no <think> block: the app runs llama-server with --reasoning off.

Window rule: a gold item or field is only a target when its cited sentences are in that call's
window. An item with some ids outside keeps the ids inside when it still passes `llm._check`,
else it is dropped; a scalar field with ids outside is taken out of the call (and the window is
built again without it). A list field with gold items whose retrieval finds nothing (so the
app makes no call) is a "no call" row. Each case is a row of data/eval_private/train/window_misses.md
(ids and field names, no text). Every assistant JSON is then checked against the runtime schema
and read back the way the app reads it (`llm.read_items`, `llm._scalar_answer`), then `checks.run_checks`
(the hard checks: schema_valid, citations_exist, value_in_citation, values_roundtrip). A record
that fails is not written and is listed. --skip-unsure: a list call whose field is UNSURE is not
written; an UNSURE scalar field is left out of its call.

--drop-hazards (default; --no-drop-hazards keeps them): a list record is not written when the window
leaves a contradictory negative (a gold item dropped while one of its own citations is still in
the prompt) or an ungrounded deadline mode (an electronic, bid_in_person or mail_arrival item whose
cited sentences naming that mode were all trimmed out). Counts are printed by hazard type (P-045).
--dedupe (default; --no-dedupe keeps them): a record with the same system, prompt and answer as one
before it is dropped, and of the records of one call with an identical answer whose prompts have a
character 5-gram Jaccard of 0.90 or more only the one with the lowest doc id stays (P-045).

--labels-dir DIR (P-048A, D-151): build the records from the label files in DIR (`<doc id>.jsonl`, written
by Codex per ~/Coding/Etc/shiori-teacher/README.md) instead of the train labels. Every filter stays on.
The documents are the file names; each must be open licence and in group main or buffer of
key_plan.json (never check, never restricted or unknown). Needs --out, so main_chatml.jsonl is never
overwritten; the window-miss list goes next to it. The files are validated with
`eval.validate_labels` minus the path rule.

--format doc (P-048A, D-151): one record per document, for models that are not tied to the app's prompts:
user = the document type and every Japanese sentence as `id | section | text` (what `eval.silver show`
prints), assistant = {"fields": {field: {status, value_ja, value_en, normalized, citations}}} for every
field of the label file, no provenance. The system text is `DOC_SYSTEM` here, fixed, and does not read
llm.py or eval.silver.prompt, so a later change to either leaves these records as they are. No window cut, no
token filter (a model with a short context chunks them itself); the token estimate is printed.

--format sv4: one record per document, what the local labeler gets in a normal call (sv4, D-54): the
system prompt of `eval.silver.prompt.system_prompt` for the fields that apply to the
document's type, and the user prompt `Document type: ... Sentences (id | section | text)`
with the same lines `eval.silver show` prints. assistant is the answer the labeler's
parser reads (`rows_of`, `from_row`): {"fields": {f: entry}, "normalized": {f: value}},
built from the label file, nothing else. Every record's assistant text passes
`eval.silver.checks.shape_errors` before it is written.

--skip-unsure: a field whose review note starts with UNSURE: is left out of the field
list in the system prompt and out of the answer, so prompt and answer stay in step.
Documents whose label file does not validate, or whose estimated prompt plus answer does
not fit the local context (`LOCAL_CTX`), are skipped and listed with the reason.
Reads label files and manifest rows; no model, no network. Dev-time only.
"""

import argparse
import json
import os
import random
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

from shiori_core.checks import run_checks
from shiori_core.extract import llm, rules
from shiori_core.fields import BY_ID

from collector.manifest import read_rows
from eval.documents import load_sentences
from eval.silver.checks import HARD, shape_errors
from eval.silver.config import LOCAL_CTX
from eval.silver.pipeline import CTX_MARGIN
from eval.silver.prompt import (
    applicable_fields,
    est_tokens,
    system_prompt,
    user_prompt,
)
from eval.silver.run import ja_sentences
from eval.validate_labels import SPLITS_PATH, validate_file

PLAN = Path("data/eval/train/key_plan.json")
LABEL_DIRS = (Path("data/eval/train/labels"), Path("data/eval_private/train/labels"))
OUT = Path("data/eval_private/train/main_chatml.jsonl")
MISSES = Path("data/eval_private/train/window_misses.md")
PATH_RULE = True  # False with --labels-dir: the files are not under data/eval/ (D-151)
APP_CTX = 16384  # app/electron/llama.ts CTX
DEV_SWITCHES = (
    llm.LEAN,
    llm.THINK,
    llm.VOTE,
    llm.NO_NULL,
)  # each changes a prompt or a schema


def read_label(doc_id: str) -> tuple[Path, list[dict]] | None:
    for d in LABEL_DIRS:
        p = d / f"{doc_id}.jsonl"
        if p.exists():
            return p, [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return None


def is_unsure(line: dict) -> bool:
    return (line["provenance"]["review_note"] or "").startswith("UNSURE:")


def entry_of(line: dict) -> tuple[dict, dict | None]:
    """The label line as the labeler's answer shape: (entry for `fields`, normalized)."""
    status, norm = line["status"], line["normalized"]
    if status == "absent":
        return {"status": "absent", "ref": None, "value_ja": "", "value_en": "",
                "citations": [], "reason": ""}, None  # fmt: skip
    see = status == "see_other_document"
    entry = {
        "status": status,
        "ref": norm["ref"] if see else None,
        "value_ja": line["value_ja"] or "",
        "value_en": line["value_en"] or "",
        "citations": line["citations"],
        "reason": "",
    }
    return entry, (None if see or BY_ID[line["field"]].model is None else norm)


def record_of(
    row, lines: list[dict], skip_unsure: bool
) -> tuple[dict | None, int, str]:
    by_field = {x["field"]: x for x in lines}
    ids = [
        f
        for f in applicable_fields(row.doc_type)
        if not (skip_unsure and is_unsure(by_field[f]))
    ]
    sentences = ja_sentences(row)
    system, user = system_prompt(ids), user_prompt(row.doc_type, sentences)
    answer: dict = {"fields": {}, "normalized": {}}
    for f in ids:
        entry, norm = entry_of(by_field[f])
        answer["fields"][f] = entry
        if BY_ID[f].model is not None:
            answer["normalized"][f] = norm
    assistant = json.dumps(answer, ensure_ascii=False)
    if errs := shape_errors(assistant, ids):
        return None, 0, f"shape errors: {errs[:3]}"
    need = est_tokens(system) + est_tokens(user) + est_tokens(assistant)
    return {"messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
        {"role": "assistant", "content": assistant},
    ]}, need, ""  # fmt: skip


# --- runtime format -------------------------------------------------------------------------

ITEM_KEYS = {
    "eligibility": ("kind", "polarity", "text_ja", "citations"),
    "deadlines": ("kind", "datetime", "relative_text", "citations"),
    "required_documents": ("name_ja", "citations"),
}


def schema_errors(v, s: dict, root: dict, at: str = "$") -> list[str]:
    """The JSON-schema keywords `llm.schema_for` and `llm.scalar_schema` use, and nothing more."""
    if "$ref" in s:
        s = root["$defs"][s["$ref"].rsplit("/", 1)[1]]
    if "anyOf" in s:
        return [] if any(not schema_errors(v, x, root, at) for x in s["anyOf"]) else [f"{at}: no anyOf branch fits"]  # fmt: skip
    names = {"string": str, "array": list, "object": dict, "null": type(None)}
    types = s.get("type", [])
    types = [types] if isinstance(types, str) else types
    if types and not any(isinstance(v, names[x]) for x in types):
        return [f"{at}: not {types}"]
    errs = [f"{at}: not in enum"] if "enum" in s and v not in s["enum"] else []
    if isinstance(v, str) and not s.get("minLength", 0) <= len(v) <= s.get(
        "maxLength", 10**9
    ):
        errs.append(f"{at}: length {len(v)}")
    if isinstance(v, list):
        if not s.get("minItems", 0) <= len(v) <= s.get("maxItems", 10**9):
            errs.append(f"{at}: {len(v)} items")
        errs += [
            e
            for n, x in enumerate(v)
            for e in schema_errors(x, s.get("items", {}), root, f"{at}[{n}]")
        ]
    if isinstance(v, dict):
        props = s.get("properties", {})
        errs += [f"{at}: no {k}" for k in s.get("required", []) if k not in v]
        if s.get("additionalProperties") is False:
            errs += [f"{at}: extra {k}" for k in v if k not in props]
        errs += [
            e
            for k, x in v.items()
            if k in props
            for e in schema_errors(x, props[k], root, f"{at}.{k}")
        ]
    return errs


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


# The wording that names a deadline's submission mode (the kinds the labeling guide ties to one).
MODE_WORDS = {
    "electronic": re.compile(r"電子(?:調達|入札)"),
    "bid_in_person": re.compile(r"紙入札|紙による|持参"),
    "mail_arrival": re.compile(r"郵送|郵便"),
}
HAZARDS = ("contradictory_negative", "ungrounded_mode")


def gold_items(
    fld: str, line: dict, by_id: dict, doc: dict
) -> tuple[list[dict], list[tuple], list[tuple]]:
    """The gold list items that fit the window `by_id`, in the runtime item shape, the misses
    as (item number, ids outside, outcome) and the hazards as (item number, hazard). `doc` maps
    every id of the document to its sentence.

    Hazards (P-045): contradictory_negative, a gold item dropped while at least one of its own
    citations is still in the window (the target tells the model to stay silent about a
    sentence it can see); ungrounded_mode, a deadline kept as electronic, bid_in_person or
    mail_arrival after every cited sentence that names that mode was trimmed out."""
    if line["status"] != "present":
        return [], [], []
    items, misses, hazards = [], [], []
    for n, it in enumerate(line["normalized"]["items"], 1):
        out = {k: it.get(k) for k in ITEM_KEYS[fld]}
        if fld == "eligibility":
            out["text_ja"] = out["text_ja"].replace(
                "\n", ""
            )  # the app joins them the same way (llm._check)
        outside = [c for c in out["citations"] if c not in by_id]
        if outside:
            out["citations"] = [c for c in out["citations"] if c in by_id]
            if not out["citations"] or llm._check(fld, dict(out), by_id)[0] is None:
                misses.append((n, outside, "item dropped"))
                if out["citations"]:
                    hazards.append((n, "contradictory_negative"))
                continue
            misses.append((n, outside, "citations trimmed"))
            rx = MODE_WORDS.get(out.get("kind") or "") if fld == "deadlines" else None
            if rx and any(rx.search(doc[c].text_norm) for c in outside if c in doc) and not any(rx.search(by_id[c].text_norm) for c in out["citations"]):  # fmt: skip
                hazards.append((n, "ungrounded_mode"))
        items.append(out)
    return items, misses, hazards


def check_list(fld: str, raw: str, by_id: dict, doc_type: str, electronic: bool) -> str:
    """'' when the answer fits the schema, the app keeps every item and the hard checks pass."""
    obj = json.loads(raw)
    if errs := schema_errors(obj, llm.schema_for(fld), llm.schema_for(fld)):
        return f"schema: {errs[0]}"
    stat = llm.CallStat(fld)
    kept = llm.read_items(fld, raw, by_id, stat, electronic)
    if len(kept) != len(obj["items"]):
        return f"app drops items: {dict(stat.dropped) or 'merged'}"
    if not kept:
        return ""
    ids = list(dict.fromkeys(i for it in kept for i in it["citations"]))
    x = rules.Extracted(field=fld, value_ja=llm._value_ja(fld, kept, by_id), normalized={"items": kept}, citations=ids)  # fmt: skip
    bad = [n for n, ok in run_checks(x, doc_type, by_id) if not ok and n in HARD]
    return f"checks: {bad}" if bad else ""


def list_records(
    row, ja: list, by_field: dict, skip_unsure: bool, drop_hazards: bool = True
) -> tuple[list[dict], list[tuple], list[str], list[tuple]]:
    """(records, misses, failed, hazards as (doc, call, item, hazard, record dropped))."""
    modes = rules.submission_modes(ja)
    electronic = modes is not None and modes[0]["modes"] == ["electronic"]
    doc = {s.id: s for s in ja}
    records, misses, failed, hazards = [], [], [], []
    for fld in llm.LIST_FIELDS:
        if row.doc_type not in BY_ID[fld].applies_to or (
            skip_unsure and is_unsure(by_field[fld])
        ):
            continue
        sent = llm.retrieve(fld, ja)
        if not sent:  # no call at run time; a gold answer here is a retrieval miss
            if by_field[fld]["status"] == "present":
                n = len(by_field[fld]["normalized"]["items"])
                misses.append((row.doc_id[:8], fld, fld, f"all {n}", ["-"], "no call: nothing retrieved"))  # fmt: skip
            continue
        by_id = {s.id: s for s in sent}
        items, miss, haz = gold_items(fld, by_field[fld], by_id, doc)
        misses += [
            (row.doc_id[:8], fld, fld, f"item {n}", ids, why) for n, ids, why in miss
        ]
        hazards += [(row.doc_id[:8], fld, n, h, drop_hazards) for n, h in haz]
        if haz and drop_hazards:
            continue
        raw = json.dumps({"items": items}, ensure_ascii=False)
        if why := check_list(fld, raw, by_id, row.doc_type, electronic):
            failed.append(f"{row.doc_id[:8]} {fld}: {why}")
            continue
        records.append(
            record(llm.SYSTEM, llm.prompt(fld, sent), raw, row.doc_id, fld, not items)
        )
    return records, misses, failed, hazards


NEAR = 0.90  # prompt char 5-gram Jaccard at or above which two records of one call are near repeats


def _grams(s: str) -> set[str]:
    return {s[i : i + 5] for i in range(len(s) - 4)}


def dedupe(records: list[dict]) -> tuple[list[dict], list[str], list[str]]:
    """(records kept in their order, exact repeats dropped, near repeats dropped) as 'doc call'.
    Exact: same system, prompt and answer as a record kept before. Near: same call, identical
    answer JSON and prompt Jaccard >= NEAR with a record kept before. Records are taken by doc id,
    so the lowest doc id of a cluster stays (each record is compared with the kept ones only)."""
    seen: set[tuple[str, str, str]] = set()
    kept: dict[tuple[str, str], list[tuple[set[str], int]]] = {}
    exact, near, drop = [], [], set()
    for i in sorted(range(len(records)), key=lambda k: (records[k]["meta"]["doc"], k)):
        r = records[i]
        system, user, answer = (m["content"] for m in r["messages"])
        tag = f"{r['meta']['doc']} {r['meta']['call']}"
        if (system, user, answer) in seen:
            exact.append(tag)
            drop.add(i)
            continue
        seen.add((system, user, answer))
        g = _grams(user)
        same = kept.setdefault((r["meta"]["call"], answer), [])
        if any(len(g & h) / len(g | h) >= NEAR for h, _ in same):
            near.append(tag)
            drop.add(i)
            continue
        same.append((g, i))
    return [r for i, r in enumerate(records) if i not in drop], exact, near


def scalar_value(f: str, line: dict, by_id: dict) -> dict | None:
    """The gold scalar field as the scalar call answers it; None for absent and see_other_document."""
    if line["status"] != "present":
        return None
    cites = line["citations"]
    value = line["value_ja"]
    lines = [llm.one_line(by_id[c]) for c in cites if c in by_id]
    if _squash("".join(lines)) == _squash(
        value
    ):  # the whole cited sentences: copied one per line, no added spaces
        value = "\n".join(lines)
    extra = {k: (line["normalized"] or {}).get(k) for k in llm.SCALAR_EXTRA.get(f, {})}
    return {"value_ja": value, "citations": cites, **extra}


def scalar_record(
    row, ja: list, by_field: dict, fields: list[str], call: str
) -> tuple[dict | None, list[tuple], str]:
    """One scalar call on `fields`: (record or None, misses, failure)."""
    prev = {b.id: a for a, b in zip(ja, ja[1:], strict=False)}
    omitted: list[tuple] = []
    while True:
        sent = llm.scalar_sentences(fields, ja) if fields else []
        if not sent:
            return None, omitted, ""
        by_id = {s.id: s for s in sent}
        answer, trimmed, out_of_window = {}, [], None
        for f in fields:
            v = scalar_value(f, by_field[f], {s.id: s for s in ja})
            outside = [c for c in (v or {}).get("citations", []) if c not in by_id]
            if v and outside:
                v = {**v, "citations": [c for c in v["citations"] if c in by_id]}
                if (
                    not v["citations"]
                    or llm._scalar_answer(f, v, by_id, row.doc_type, prev)[0] is None
                ):
                    out_of_window = (f, outside)
                    break
                trimmed.append(
                    (row.doc_id[:8], call, f, "-", outside, "citations trimmed")
                )
            answer[f] = v
        if out_of_window is None:
            break
        f, outside = out_of_window
        omitted.append(
            (row.doc_id[:8], call, f, "-", outside, "field left out of the call")
        )
        fields = [x for x in fields if x != f]
    misses = omitted + trimmed
    schema = llm.scalar_schema(fields)
    if errs := schema_errors(answer, schema, schema):
        return None, misses, f"schema: {errs[0]}"
    for f, v in answer.items():
        if v is not None and (
            why := llm._scalar_answer(f, v, by_id, row.doc_type, prev)[1]
        ):
            return None, misses, f"{f}: {why}"
    raw = json.dumps(answer, ensure_ascii=False)
    empty = all(v is None for v in answer.values())
    return (
        record(
            llm.scalar_system(),
            llm.scalar_prompt(fields, sent),
            raw,
            row.doc_id,
            call,
            empty,
        ),
        misses,
        "",
    )


def scalar_records(
    row, ja: list, by_field: dict, skip_unsure: bool, augment: int
) -> tuple[list[dict], list[tuple], list[str], int]:
    applicable = [
        f
        for f in llm.SCALAR_FIELDS
        if row.doc_type in BY_ID[f].applies_to
        and not (skip_unsure and is_unsure(by_field[f]))
    ]
    have = set(rules.extract(row.doc_type, ja))
    calls = [("scalars", [f for f in applicable if f not in have])]
    seen, dupes = {tuple(calls[0][1])}, 0
    for k in range(augment):
        rng = random.Random(f"{row.doc_id}:aug{k}")
        if not applicable:
            break
        pick = set(
            rng.sample(
                applicable,
                rng.randint(max(1, (len(applicable) + 1) // 2), len(applicable)),
            )
        )
        subset = [f for f in applicable if f in pick]
        if tuple(subset) in seen:
            dupes += 1
            continue
        seen.add(tuple(subset))
        calls.append(("scalars_aug", subset))
    records, misses, failed = [], [], []
    for call, fields in calls:
        rec, miss, why = scalar_record(row, ja, by_field, fields, call)
        misses += miss
        if why:
            failed.append(f"{row.doc_id[:8]} {call}: {why}")
        elif rec is not None:
            records.append(rec)
    return records, misses, failed, dupes


def record(
    system: str, user: str, assistant: str, doc_id: str, call: str, empty: bool
) -> dict:
    return {"messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
        {"role": "assistant", "content": assistant},
    ], "meta": {"doc": doc_id[:8], "call": call, "empty": empty}}  # fmt: skip


def write_misses(misses: list[tuple], docs: int) -> None:
    head = (
        "# Window misses (scripts/export_chatml.py, --format runtime)\n\n"
        "Gold items and fields whose cited sentences are outside the window the app sends for that call "
        f"(`llm.retrieve`, `llm.scalar_sentences`). {docs} main documents read. Ids and field names only.\n\n"
        "| doc | call | field | item | ids outside the window | outcome |\n|---|---|---|---|---|---|\n"
    )
    rows = "".join(
        f"| {d} | {c} | {f} | {i} | {', '.join(ids)} | {o} |\n"
        for d, c, f, i, ids, o in misses
    )
    MISSES.write_text(head + (rows or "| - | - | - | - | - | none |\n"))


def print_hazards(hazards: list[tuple], dropped: bool) -> None:
    """Hazard items and the list records they sit in, by hazard type."""
    word = "dropped" if dropped else "kept (--no-drop-hazards)"
    recs = {(d, c) for d, c, _, _, _ in hazards}
    print(f"hazard records {word}: {len(recs)}")
    for h in HAZARDS:
        its = [x for x in hazards if x[3] == h]
        print(
            f"  {h}: {len(its)} items in {len({(d, c) for d, c, _, _, _ in its})} records"
        )
    for d, c in sorted(recs):
        print(f"    {d} {c}: " + ", ".join(f"item {n} {h}" for x, y, n, h, _ in hazards if (x, y) == (d, c)))  # fmt: skip


def print_balance(records: list[dict]) -> None:
    """Item kinds, polarity and scalar null rates in the assistant turns written."""
    count: dict[str, Counter] = {k: Counter() for k in ("eligibility", "deadlines", "required_documents", "scalars")}  # fmt: skip
    for r in records:
        call, ans = r["meta"]["call"], json.loads(r["messages"][2]["content"])
        if call == "eligibility":
            count[call].update(f"{it['kind']}/{it['polarity']}" for it in ans["items"])
        elif call == "deadlines":
            count[call].update(it["kind"] for it in ans["items"])
        elif call == "required_documents":
            count[call]["items"] += len(ans["items"])
        else:
            count["scalars"].update(f"{f} {'null' if v is None else 'value'}" for f, v in ans.items())  # fmt: skip
    for k, c in count.items():
        print(f"  balance {k}: " + ", ".join(f"{x} {n}" for x, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))))  # fmt: skip


def runtime_main(a, main_ids: list[str], rows: dict, splits: dict) -> int:
    if on := [s for s in DEV_SWITCHES if os.environ.get(s)]:
        print(f"refusing: dev switches {on} change the app's prompts")
        return 1
    records: list[dict] = []
    misses: list[tuple] = []
    failed: list[str] = []
    skipped: list[str] = []
    hazards: list[tuple] = []
    waiting = docs = dupes = 0
    for doc_id in main_ids:
        found = read_label(doc_id)
        if found is None:
            waiting += 1
            continue
        path, lines = found
        row = rows[doc_id]
        assert splits.get(row.issuer_org) == "train", (
            f"{doc_id[:8]} is not a train document"
        )
        if errs := validate_file(path, rows, splits, path_rule=PATH_RULE):
            skipped.append(f"{doc_id[:8]}: label file does not validate ({len(errs)})")
            continue
        docs += 1
        by_field = {x["field"]: x for x in lines}
        ja = [s for s in load_sentences(row) if s.language == "ja"]
        r1, m1, f1, h1 = list_records(row, ja, by_field, a.skip_unsure, a.drop_hazards)
        hazards += h1
        r2, m2, f2, d = scalar_records(
            row, ja, by_field, a.skip_unsure, a.augment_scalar_subsets
        )
        records += r1 + r2
        misses += m1 + m2
        failed += f1 + f2
        dupes += d
    exact: list[str] = []
    near: list[str] = []
    if a.dedupe:
        records, exact, near = dedupe(records)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    write_misses(misses, docs)
    print(
        f"main documents in plan: {len(main_ids)}, labeled and read: {docs}, not labeled yet: {waiting}"
    )
    print_hazards(hazards, a.drop_hazards)
    if a.dedupe:
        print(f"dedupe: exact repeats dropped {len(exact)}, near repeats dropped {len(near)} (prompt Jaccard >= {NEAR}, same call, identical answer)")  # fmt: skip
        for tag in exact:
            print(f"  exact {tag}")
        for tag in near:
            print(f"  near {tag}")
    print(f"records written: {len(records)} -> {OUT}")
    calls = ("eligibility", "deadlines", "required_documents", "scalars", "scalars_aug")
    for c in calls:
        rs = [r for r in records if r["meta"]["call"] == c]
        print(f"  {c}: {len(rs)} ({sum(r['meta']['empty'] for r in rs)} empty)")
    toks = sorted(sum(est_tokens(m["content"]) for m in r["messages"]) for r in records)
    if toks:
        print(
            f"tokens per record (est_tokens, deliberately high): min {toks[0]}, median {statistics.median(toks):.0f}, max {toks[-1]}; over {APP_CTX}: {sum(t > APP_CTX for t in toks)}"
        )
    for c in calls:
        ts = sorted(sum(est_tokens(m["content"]) for m in r["messages"]) for r in records if r["meta"]["call"] == c)  # fmt: skip
        if ts:
            print(f"  {c} tokens: min {ts[0]}, median {statistics.median(ts):.0f}, p90 {ts[int(0.9 * (len(ts) - 1))]}, max {ts[-1]}")  # fmt: skip
    print_balance(records)
    print(f"augment subsets skipped as duplicates: {dupes}")
    print(f"failed the checks, not written: {len(failed)}")
    for s in failed + [f"skipped {x}" for x in skipped]:
        print("  " + s)
    print(f"window misses: {len(misses)} -> {MISSES}")
    return 0


# --- document format (P-048A, D-151) ---------------------------------------------------------------

DOC_SYSTEM = (
    "You read one Japanese public tender document, given as numbered sentences (id | section | text). "
    'Answer with one JSON object {"fields": {<field>: {"status", "value_ja", "value_en", "normalized", "citations"}}} '
    "with an entry for every field of the schema. status is present, absent or see_other_document. "
    "value_ja is copied exactly from the cited sentences, citations are sentence ids, absent fields have no citations."
)


def sentence_line(s) -> str:
    """One sentence as `eval.silver show` prints it (copied, so a change to the labeler prompt cannot move it)."""
    return (
        f"{s.id} | {'/'.join(s.section_path) or '-'} | {' '.join(s.text_orig.split())}"
    )


def doc_record(row, lines: list[dict], ja: list, skip_unsure: bool) -> dict:
    by_field = {x["field"]: x for x in lines}
    fields = {
        f: {
            k: x[k]
            for k in ("status", "value_ja", "value_en", "normalized", "citations")
        }
        for f, x in by_field.items()
        if not (skip_unsure and is_unsure(x))
    }
    user = f"Document type: {row.doc_type}\n\nSentences (id | section | text):\n" + "\n".join(sentence_line(s) for s in ja)  # fmt: skip
    return {"messages": [
        {"role": "system", "content": DOC_SYSTEM},
        {"role": "user", "content": user},
        {"role": "assistant", "content": json.dumps({"fields": fields}, ensure_ascii=False)},
    ], "meta": {"doc": row.doc_id[:8], "call": "doc", "empty": False}}  # fmt: skip


def doc_main(a, ids: list[str], rows: dict, splits: dict) -> int:
    records, skipped = [], []
    for doc_id in ids:
        found = read_label(doc_id)
        if found is None:
            skipped.append(f"{doc_id[:8]}: no label file")
            continue
        path, lines = found
        if errs := validate_file(path, rows, splits, path_rule=PATH_RULE):
            skipped.append(f"{doc_id[:8]}: label file does not validate ({len(errs)})")
            continue
        ja = [s for s in load_sentences(rows[doc_id]) if s.language == "ja"]
        records.append(doc_record(rows[doc_id], lines, ja, a.skip_unsure))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    toks = sorted(sum(est_tokens(m["content"]) for m in r["messages"]) for r in records)
    print(f"documents: {len(ids)}, records written: {len(records)} -> {OUT}")
    if toks:
        print(f"tokens per record (est_tokens, deliberately high): min {toks[0]}, median {statistics.median(toks):.0f}, max {toks[-1]}; over {APP_CTX}: {sum(t > APP_CTX for t in toks)}")  # fmt: skip
    for x in skipped:
        print("skipped", x)
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=("runtime", "sv4", "doc"), default="runtime")
    ap.add_argument("--skip-unsure", action="store_true")
    ap.add_argument("--augment-scalar-subsets", type=int, default=1)
    ap.add_argument("--dedupe", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument(
        "--drop-hazards", action=argparse.BooleanOptionalAction, default=True
    )
    ap.add_argument("--max-tokens", type=int, default=LOCAL_CTX - CTX_MARGIN)
    ap.add_argument("--labels-dir", help="build from the label files in this folder (Codex labels, D-151); needs --out")  # fmt: skip
    ap.add_argument(
        "--out", help="output file (default data/eval_private/train/main_chatml.jsonl)"
    )
    a = ap.parse_args(argv)
    global LABEL_DIRS, OUT, MISSES, PATH_RULE
    plan = json.loads(PLAN.read_text())
    rows = {r.doc_id: r for r in read_rows()}
    splits = json.loads(SPLITS_PATH.read_text())
    main_ids = [p["doc_id"] for p in plan if p["group"] == "main"]
    if a.out:
        OUT = Path(a.out)
    if a.labels_dir:
        if not a.out:
            print("--labels-dir needs --out (main_chatml.jsonl is not overwritten)")
            return 2
        d = Path(a.labels_dir)
        by_plan = {p["doc_id"]: p for p in plan}
        main_ids = sorted(f.stem for f in d.glob("*.jsonl"))
        if bad := [i[:8] for i in main_ids if i not in by_plan or by_plan[i]["group"] not in ("main", "buffer") or by_plan[i]["license_class"] != "open" or rows[i].license_class != "open"]:  # fmt: skip
            print(f"refusing: not an open main or buffer document: {', '.join(bad)}")
            return 1
        LABEL_DIRS, PATH_RULE = (d,), False
        MISSES = OUT.with_name(OUT.stem + "_window_misses.md")
    other_ids = {p["doc_id"] for p in plan if p["group"] == "check"}
    assert not other_ids & set(main_ids), "check id in the list"
    if a.format == "doc":
        return doc_main(a, main_ids, rows, splits)
    if a.format == "runtime":
        return runtime_main(a, main_ids, rows, splits)
    records: list[dict] = []
    skipped: list[str] = []
    waiting = 0
    for doc_id in main_ids:
        found = read_label(doc_id)
        if found is None:
            waiting += 1
            continue
        path, lines = found
        if errs := validate_file(path, rows, splits, path_rule=PATH_RULE):
            skipped.append(f"{doc_id[:8]}: label file does not validate ({len(errs)})")
            continue
        rec, need, why = record_of(rows[doc_id], lines, a.skip_unsure)
        if rec is None:
            skipped.append(f"{doc_id[:8]}: {why}")
        elif need > a.max_tokens:
            skipped.append(
                f"{doc_id[:8]}: ~{need} tokens, too long for one call, needs chunking"
            )
        else:
            records.append(rec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    print(f"main documents in plan: {len(main_ids)}, not labeled yet: {waiting}")
    print(f"records written: {len(records)} -> {OUT}")
    for s in skipped:
        print("skipped", s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
