# ruff: noqa: E501
"""P-048A step 1: where the base model adds wrong answers on `main` (rules only against hybrid).

    uv run python -m eval.teacher      # reads data/eval_private/train/p048a_main_{rules,hybrid}.json (eval.train_score --records-out)

Dev-time only, no model, no network. Writes data/eval_private/train/p048a_step1.md and .json: document prefixes,
field names and counts, no document text.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from shiori_core.extract import llm
from shiori_core.extract.rules import extract as rules_extract

from collector.manifest import read_rows
from eval.documents import load_sentences

PLAN = Path("data/eval/train/key_plan.json")
OUT = Path("data/eval_private/train")
RULES_JSON = OUT / "p048a_main_rules.json"
HYBRID_JSON = OUT / "p048a_main_hybrid.json"


# --- shared -----------------------------------------------------------------------------------


def call_type(rec: dict, rules_keys: dict[str, set[str]]) -> str:
    """The call that could change this row: the list field's own call, the grouped scalar call for a scalar
    field the rules did not answer, else 'rules' (the model is never asked, so rules and hybrid agree)."""
    f = rec["field"]
    if f in llm.LIST_FIELDS:
        return f
    if f in llm.SCALAR_FIELDS and f not in rules_keys.get(rec["doc"], set()):
        return "scalars"
    return "rules"


def rules_keys_of(doc_prefixes: set[str]) -> dict[str, set[str]]:
    out = {}
    for r in read_rows():
        if r.doc_id[:12] in doc_prefixes:
            ja = [s for s in load_sentences(r) if s.language == "ja"]
            out[r.doc_id[:12]] = set(rules_extract(r.doc_type, ja))
    return out


def cnt(recs: list[dict]) -> dict[str, int]:
    return {
        "rows": len(recs),
        "verified": sum(r["verified_ok"] for r in recs),
        "wrong_shown": sum(r["wrong_shown"] for r in recs),
        "not_found": sum(r["pred"] == "absent" for r in recs),
    }


def pct(n: int, m: int) -> str:
    return f"{n} ({100 * n / m:.1f}%)" if m else f"{n}"


# --- step 1 -------------------------------------------------------------------------------------


def table() -> int:
    rules = json.loads(RULES_JSON.read_text())
    hyb = json.loads(HYBRID_JSON.read_text())
    assert len(rules) == len(hyb), "the two runs score different rows"
    docs = {r["doc"] for r in rules}
    keys = rules_keys_of(docs)
    pair = {(r["doc"], r["field"]): r for r in rules}
    both = [(pair[(h["doc"], h["field"])], h) for h in hyb]
    out: dict = {
        "by_call": {},
        "by_field": {},
        "gained_wrong_shown": [],
        "lost_wrong_shown": [],
    }
    by_call: dict[str, list] = defaultdict(list)
    by_field: dict[str, list] = defaultdict(list)
    for r, h in both:
        ct = call_type(h, keys)
        by_call[ct].append((r, h))
        by_field[h["field"]].append((ct, r, h))
        if h["wrong_shown"] and not r["wrong_shown"]:
            out["gained_wrong_shown"].append([h["doc"][:8], h["field"], ct])
        if r["wrong_shown"] and not h["wrong_shown"]:
            out["lost_wrong_shown"].append([h["doc"][:8], h["field"], ct])
    md = ["# P-048A step 1: base Qwen3.5-9B-Q4_K_M against rules only, `main` group (86 train documents)", "",
          "Setup as P-047: `SHIORI_SCALARS=1`, packaged llama-server b12651, commit ee94928 (core/ unchanged). Rules-only and hybrid score the same rows against the main labels. Ids and field names only; no text.",
          "", "Call type: a list field is its own call (eligibility, deadlines, required_documents). `scalars` is a scalar field the rules did not answer on that document (the grouped scalar call could change it). `rules` is every other row (the model is never asked; both columns agree).", "",
          "## Per call type (rows the call could change)", "",
          "| call type | rows | rules verified | hybrid verified | rules wrong shown | hybrid wrong shown | rules not found | hybrid not found |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    order = ["eligibility", "deadlines", "required_documents", "scalars", "rules"]
    for ct in order:
        rs, hs = [r for r, _ in by_call[ct]], [h for _, h in by_call[ct]]
        a, b = cnt(rs), cnt(hs)
        out["by_call"][ct] = {"rules": a, "hybrid": b}
        md.append(f"| {ct} | {a['rows']} | {a['verified']} | {b['verified']} | {a['wrong_shown']} | {b['wrong_shown']} | {a['not_found']} | {b['not_found']} |")  # fmt: skip
    mod = [x for ct in order[:4] for x in by_call[ct]]
    a, b = cnt([r for r, _ in mod]), cnt([h for _, h in mod])
    out["model_rows"] = {"rules": a, "hybrid": b}
    md.append(f"| **model rows (first four)** | {a['rows']} | {a['verified']} | {b['verified']} | {a['wrong_shown']} | {b['wrong_shown']} | {a['not_found']} | {b['not_found']} |")  # fmt: skip
    a, b = cnt([r for r, _ in both]), cnt([h for _, h in both])
    out["all_rows"] = {"rules": a, "hybrid": b}
    md.append(f"| **all rows** | {a['rows']} | {a['verified']} | {b['verified']} | {a['wrong_shown']} | {b['wrong_shown']} | {a['not_found']} | {b['not_found']} |")  # fmt: skip
    md += ["", "## Per field (rows where the model could change the answer; rows the rules own are left out)", "",
           "| field | call | rows | rules verified | hybrid verified | rules wrong shown | hybrid wrong shown | wrong shown gained | wrong shown lost |", "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    gain_fields = []
    for f in sorted(by_field):
        rows = [(ct, r, h) for ct, r, h in by_field[f] if ct != "rules"]
        if not rows:
            continue
        rs, hs = [r for _, r, _ in rows], [h for _, _, h in rows]
        a, b = cnt(rs), cnt(hs)
        g = sum(h["wrong_shown"] and not r["wrong_shown"] for _, r, h in rows)
        lost = sum(r["wrong_shown"] and not h["wrong_shown"] for _, r, h in rows)
        out["by_field"][f] = {
            "call": rows[0][0],
            "rules": a,
            "hybrid": b,
            "gained": g,
            "lost": lost,
        }
        if g:
            gain_fields.append(f)
        md.append(f"| {f} | {rows[0][0]} | {a['rows']} | {a['verified']} | {b['verified']} | {a['wrong_shown']} | {b['wrong_shown']} | {g} | {lost} |")  # fmt: skip
    out["gain_fields"] = gain_fields
    md += ["", f"Fields that gained wrong shown rows over rules only: {', '.join(gain_fields) or 'none'}.", "",
           f"Wrong shown rows gained by the model: {len(out['gained_wrong_shown'])}; lost (rules wrong, hybrid not): {len(out['lost_wrong_shown'])}.", "",
           "## Rows that gained wrong shown (doc prefix, field, call)", ""]  # fmt: skip
    md += [f"- {d} {f} ({c})" for d, f, c in sorted(out["gained_wrong_shown"])]
    (OUT / "p048a_step1.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    )
    (OUT / "p048a_step1.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[: 30 + len(out["by_field"])]))
    print(f"wrote {OUT / 'p048a_step1.md'}")
    return 0


def main() -> int:
    return table()


if __name__ == "__main__":
    sys.exit(main())
