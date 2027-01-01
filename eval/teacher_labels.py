# ruff: noqa: E501
"""P-048A2: store the Codex labels, score them against the Claude Code key, replay the model-call policies, export.

    uv run python -m eval.teacher_labels store            # validate both Codex folders, copy the valid files, write MANIFEST.json
    uv run python -m eval.teacher_labels compare          # step 3: Codex labels as an extractor, next to rules only and base hybrid
    uv run python -m eval.teacher_labels replay           # step 4: policies from the P-048A records, paired bootstrap against rules only
    uv run python -m eval.teacher_labels export           # step 6: teacher_chatml.jsonl and teacher_doc.jsonl, each built twice

Dev-time only. No model, no network. Reads train documents only (key_plan main and buffer, open licence) and the
P-048A records; never data/eval/test or data/eval_private/test. Tables go to data/eval_private/train/p048a2_tables.md
(doc prefixes, field names and counts; no document text).
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from collector.manifest import read_rows
from eval import bootstrap as bs
from eval import run
from eval.documents import load_sentences
from eval.silver.model import Candidate
from eval.silver.prompt import applicable_fields
from eval.teacher import call_type, rules_keys_of
from eval.validate_labels import SPLITS_PATH, validate_file

PLAN = Path("data/eval/train/key_plan.json")
KEY_DIR = Path("data/eval/train/labels")
STORE = Path("data/eval/train/teacher_labels")
SRC = Path.home() / "Coding/Etc/shiori-teacher"
PRIV = Path("data/eval_private/train")
TABLES = PRIV / "p048a2_tables.md"
RULES_JSON, HYBRID_JSON = (
    PRIV / "p048a_main_rules.json",
    PRIV / "p048a_main_hybrid.json",
)
LISTS = ("eligibility", "deadlines", "required_documents")
CALLS = (*LISTS, "scalars", "rules")
MODEL_CALLS = (*LISTS, "scalars")  # the calls the base model makes


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def plan() -> dict[str, dict]:
    return {e["doc_id"]: e for e in json.loads(PLAN.read_text())}


def put_section(name: str, text: str) -> None:
    """Replace (or add) one marked section of the tables file."""
    old = (
        TABLES.read_text()
        if TABLES.exists()
        else "# P-048A2 tables\n\nDoc prefixes, field names and counts only; no document text.\n"
    )
    block = f"<!-- {name} -->\n{text.rstrip()}\n<!-- /{name} -->\n"
    pat = re.compile(rf"<!-- {name} -->.*?<!-- /{name} -->\n", re.S)
    TABLES.write_text(
        pat.sub(lambda _: block, old)
        if pat.search(old)
        else old.rstrip() + "\n\n" + block
    )


def table(head: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]  # fmt: skip


# --- store (steps 1 and 2) ----------------------------------------------------------------------------


def store() -> int:
    rows = {r.doc_id: r for r in read_rows()}
    splits = json.loads(SPLITS_PATH.read_text())
    pl = plan()
    entries, rejected, out = (
        [],
        [],
        ["## Validation (eval.validate_labels --labels-dir, path rule skipped)", ""],
    )
    for src, dst, want in (
        ("labels", "main", "main"),
        ("labels_reserve", "reserve", "buffer"),
    ):
        files = sorted((SRC / src).glob("*.jsonl"))
        ok = bad = 0
        for f in files:
            e = pl.get(f.stem)
            assert e and e["group"] == want and e["license_class"] == "open" and rows[f.stem].license_class == "open", f"{f.stem[:8]} is not an open {want} document"  # fmt: skip
            errs = validate_file(f, rows, splits, path_rule=False)
            if errs:
                bad += 1
                rejected.append({"doc_id": f.stem, "set": dst, "errors": errs})
                continue
            ok += 1
            (STORE / dst).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, STORE / dst / f.name)
            lines = [json.loads(x) for x in f.read_text().splitlines()]
            pre = lines[0]["provenance"]["pre_labelers"][0]
            r = rows[f.stem]
            entries.append({
                "doc_id": f.stem, "set": dst, "organization": r.issuer_org, "doc_type": r.doc_type, "group": e["group"],
                "license_class": r.license_class, "license_note": r.license_note, "sha256": sha(f),
                "model": f"{pre['provider']}/{pre['model']}", "date": pre["date"], "lines": len(lines),
                "unsure_fields": [x["field"] for x in lines if (x["provenance"]["review_note"] or "").startswith("UNSURE:")],
            })  # fmt: skip
        out.append(
            f"- {src}: {len(files)} files, {ok} valid and copied to {STORE / dst}, {bad} failed"
        )
    out += ["", "Failing files (left out; nothing fixed by hand):", ""]
    out += [
        f"- {x['set']} {x['doc_id'][:8]}: {e}" for x in rejected for e in x["errors"]
    ]
    manifest = {
        "dataset": "teacher_labels",
        "writer": "openai/gpt-6 through Codex",
        "files": entries,
        "not_stored": rejected,
    }
    (STORE / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    )
    c = Counter(e["set"] for e in entries)
    out += ["", f"Stored: main {c['main']}, reserve {c['reserve']}; UNSURE fields in the stored files: {sum(len(e['unsure_fields']) for e in entries)}."]  # fmt: skip
    put_section("validation", "\n".join(out))
    print("\n".join(out))
    return 0


# --- compare (step 3) ---------------------------------------------------------------------------------


def candidate(line: dict) -> Candidate:
    return Candidate(
        line["field"],
        line["status"],
        line["value_ja"],
        line["value_en"],
        line["normalized"],
        line["citations"],
    )


def is_wrong_pointer(r: dict) -> bool:
    return r["pred"] == "see_other_document" and not r["value_ok"]


def counts(rs: list[dict]) -> dict[str, int]:
    return {
        "rows": len(rs), "verified": sum(r["verified_ok"] for r in rs), "wrong_shown": sum(r["wrong_shown"] for r in rs),
        "wrong_pointer": sum(map(is_wrong_pointer, rs)), "not_found": sum(r["pred"] == "absent" for r in rs),
    }  # fmt: skip


def cells(c: dict) -> list[str]:
    n = c["rows"]
    return [
        f"{c['verified']} ({100 * c['verified'] / n:.0f}%)" if n else "0",
        str(c["wrong_shown"]),
        str(c["wrong_pointer"]),
        str(c["not_found"]),
    ]


def codex_records(docs: list[str]) -> list[dict]:
    rows = {r.doc_id: r for r in read_rows()}
    out = []
    for d in docs:
        row = rows[d]
        gold = run.read_labels(d, [KEY_DIR])
        lines = {
            json.loads(x)["field"]: json.loads(x)
            for x in (STORE / "main" / f"{d}.jsonl").read_text().splitlines()
        }
        by_id = {s.id: s for s in load_sentences(row)}
        for f in applicable_fields(row.doc_type):
            if gold and f in gold:
                rec = run.record(row, f, candidate(lines[f]), gold[f], by_id)
                rec["unsure"] = (
                    lines[f]["provenance"]["review_note"] or ""
                ).startswith("UNSURE:")
                out.append(rec)
    return out


def compare() -> int:
    docs = sorted(p.stem for p in (STORE / "main").glob("*.jsonl"))
    pre = {d[:12] for d in docs}
    codex = codex_records(docs)
    rules = [r for r in json.loads(RULES_JSON.read_text()) if r["doc"] in pre]
    hyb = [r for r in json.loads(HYBRID_JSON.read_text()) if r["doc"] in pre]
    keys = rules_keys_of(pre)
    ks = lambda rs: sorted((r["doc"], r["field"]) for r in rs)  # noqa: E731
    assert ks(codex) == ks(rules) == ks(hyb), "the three sides score different rows"
    ct = lambda r: call_type(r, keys)  # noqa: E731
    side = {"rules": rules, "hybrid": hyb, "codex": codex}
    out = [f"## Step 3: Codex labels as an extractor against the Claude Code key, {len(docs)} open main documents ({len(codex)} rows)", "",
           "Rules only and base hybrid come from the P-048A records on the same documents. Cells: verified (share of rows), wrong shown, wrong pointers (see_other_document and wrong), not found. A different split of the same content counts as wrong (the same agreement rule as every eval run).", "",
           "### Per call type", ""]  # fmt: skip
    head = ["call type", "rows"] + [
        f"{s} {m}"
        for s in side
        for m in ("verified", "wrong shown", "wrong ptr", "not found")
    ]
    body, res = [], {}
    for name, sel in [*((c, lambda r, c=c: ct(r) == c) for c in CALLS), ("model rows (eligibility, deadlines, required_documents, scalars)", lambda r: ct(r) in MODEL_CALLS),
                      ("list calls pooled", lambda r: ct(r) in LISTS), ("all rows", lambda r: True)]:  # fmt: skip
        c = {s: counts([r for r in rs if sel(r)]) for s, rs in side.items()}
        res[name] = c
        body.append([name, c["rules"]["rows"]] + [x for s in side for x in cells(c[s])])
    out += table(head, body)
    # keys of Codex answers on rows where Codex itself says UNSURE
    un = [r for r in codex if r["unsure"]]
    cu = counts([r for r in codex if not r["unsure"] and ct(r) in MODEL_CALLS])
    split_rows = []
    for c in CALLS:
        cells_ = []
        for rs in side.values():
            w = [r for r in rs if ct(r) == c and r["wrong_shown"]]
            cells_ += [
                sum(r["gold"] == "absent" for r in w),
                sum(r["gold"] != "absent" for r in w),
            ]
        split_rows.append([c, *cells_])
    out += [
        "",
        "Wrong shown rows split by the key's status: key absent (the answer shows a value the key does not have) or key has a value that the answer does not match.",
        "",
    ]
    out += table(
        [
            "call type",
            *[f"{s_} {m}" for s_ in side for m in ("key absent", "value differs")],
        ],
        split_rows,
    )
    out += ["", f"Codex rows marked UNSURE in the {len(docs)} files: {len(un)} ({', '.join(sorted({r['field'] for r in un}))}). Model rows without them: {cu['rows']} rows, verified {cu['verified']}, wrong shown {cu['wrong_shown']}, wrong pointers {cu['wrong_pointer']}.", "",
            "### Per field (rows the model could change; rows the rules own are left out)", ""]  # fmt: skip
    body = []
    for f in sorted({r["field"] for r in codex}):
        sel = lambda r, f=f: r["field"] == f and ct(r) in MODEL_CALLS  # noqa: E731
        c = {s: counts([r for r in rs if sel(r)]) for s, rs in side.items()}
        if c["rules"]["rows"]:
            body.append(
                [
                    f,
                    next(
                        ct(r) for r in codex if r["field"] == f and ct(r) in MODEL_CALLS
                    ),
                    c["rules"]["rows"],
                ]
                + [x for s in side for x in cells(c[s])]
            )
    out += table(
        ["field", "call", "rows"]
        + [
            f"{s} {m}"
            for s in side
            for m in ("verified", "wrong shown", "wrong ptr", "not found")
        ],
        body,
    )
    # the same fields on the rows the rules own, Codex only
    own = counts([r for r in codex if ct(r) == "rules"])
    own_r = counts([r for r in rules if ct(r) == "rules"])
    out += ["", f"Rows the rules own ({own['rows']}): Codex verified {own['verified']}, wrong shown {own['wrong_shown']}; rules {own_r['verified']} and {own_r['wrong_shown']} (the hybrid is the same as the rules here).", ""]  # fmt: skip
    # item counts for the list fields
    out += ["### List fields: items per document, Codex against the key", ""]
    body = []
    rows = {r.doc_id: r for r in read_rows()}
    for f in LISTS:
        n_docs = same = k_items = c_items = both = k_only = c_only = 0
        for d in docs:
            if f not in applicable_fields(rows[d].doc_type):
                continue
            kl = (run.read_labels(d, [KEY_DIR]) or {})[f]
            cl = json.loads(
                next(
                    x
                    for x in (STORE / "main" / f"{d}.jsonl").read_text().splitlines()
                    if json.loads(x)["field"] == f
                )
            )
            kn = len(kl["normalized"]["items"]) if kl["status"] == "present" else 0
            cn = len(cl["normalized"]["items"]) if cl["status"] == "present" else 0
            n_docs += 1
            k_items += kn
            c_items += cn
            same += kn == cn
            both += kn > 0 and cn > 0
            k_only += kn > 0 and cn == 0
            c_only += cn > 0 and kn == 0
        body.append([f, n_docs, k_items, c_items, same, both, k_only, c_only])
    out += table(
        [
            "field",
            "documents",
            "key items",
            "Codex items",
            "documents with the same count",
            "both have items",
            "key has items, Codex none",
            "Codex has items, key none",
        ],
        body,
    )
    out += ["", "The base hybrid's item counts are not available: the P-048A run saved only scored booleans, no trace of the model's items (P-052, D-152).", ""]  # fmt: skip
    # verdict
    g = (
        res["list calls pooled"],
        res["model rows (eligibility, deadlines, required_documents, scalars)"],
    )

    def pts(c: dict) -> float:
        return (
            100
            * (c["codex"]["verified"] - c["hybrid"]["verified"])
            / c["codex"]["rows"]
        )

    checks = []
    for name, c in (("list calls pooled", g[0]), ("model rows pooled", g[1])):
        checks.append(
            (
                name,
                pts(c),
                c["codex"]["wrong_shown"],
                c["hybrid"]["wrong_shown"],
                pts(c) >= 5 and c["codex"]["wrong_shown"] < c["hybrid"]["wrong_shown"],
            )
        )
    per = [
        (
            c,
            pts(res[c]),
            res[c]["codex"]["wrong_shown"],
            res[c]["hybrid"]["wrong_shown"],
            pts(res[c]) >= 5
            and res[c]["codex"]["wrong_shown"] < res[c]["hybrid"]["wrong_shown"],
        )
        for c in CALLS[:4]
    ]
    out += ["### Go / no-go for training", "", "Rule (step 5): go if Codex is at least 5 points ahead of base Qwen on verified and lower on wrong shown, in the list calls above all. Points are percentage points of verified over the rows the model could change.", ""]  # fmt: skip
    out += table(
        [
            "rows",
            "Codex verified minus hybrid (points)",
            "Codex wrong shown",
            "hybrid wrong shown",
            "meets the rule",
        ],
        [
            [n, f"{p:+.1f}", a, b, "yes" if ok else "no"]
            for n, p, a, b, ok in [*checks, *per]
        ],
    )
    verdict = "GO" if checks[0][4] else "NO-GO"
    out += ["", f"Verdict: **{verdict}** (list calls pooled: {checks[0][1]:+.1f} points verified, wrong shown {checks[0][2]} against {checks[0][3]}).",
            "", "What this measures: agreement of two label writers (Codex gpt-6 and Claude Code), not accuracy. The key is silver, not native-reviewed (D-41). A row where Codex is right and the key is wrong counts against Codex.", ""]  # fmt: skip
    put_section("compare", "\n".join(out))
    (PRIV / "p048a2_compare.json").write_text(
        json.dumps({"counts": res, "verdict": verdict}, indent=1) + "\n"
    )
    print("\n".join(out))
    return 0


# --- replay (step 4) ---------------------------------------------------------------------------------

POLICIES = {
    "rules only": set(), "rules + scalar fill": {"scalars"}, "rules + eligibility": {"eligibility"}, "rules + deadlines": {"deadlines"},
    "rules + required_documents": {"required_documents"}, "rules + all 3 list calls": set(LISTS), "full hybrid": set(MODEL_CALLS),
}  # fmt: skip


def row_wrong(r: dict) -> bool:
    return r["wrong_shown"] or is_wrong_pointer(r)


def replay() -> int:
    rules = json.loads(RULES_JSON.read_text())
    hyb = {(r["doc"], r["field"]): r for r in json.loads(HYBRID_JSON.read_text())}
    keys = rules_keys_of({r["doc"] for r in rules})
    pl = {e["doc_id"][:12]: e for e in plan().values()}
    pol = {
        n: [
            hyb[(r["doc"], r["field"])] if call_type(r, keys) in on else r
            for r in rules
        ]
        for n, on in POLICIES.items()
    }
    base = pol["rules only"]
    docs = len({r["doc"] for r in rules})
    out = [f"## Step 4: policy replay on the {docs} main documents ({len(rules)} rows), from the P-048A records", "",
           "A policy takes the hybrid record for rows of the call types it turns on and the rules-only record for every other row (the model is never asked for a row the rules own, so both agree there). Newly wrong: rows wrong in the policy and not in rules only (wrong shown or a wrong pointer). Lost correct: rows verified in rules only and not in the policy. Fits to the tuning group, not forecasts.", ""]  # fmt: skip
    body, stats = [], {}
    for n, rs in pol.items():
        c = counts(rs)
        new = sum(
            row_wrong(a) and not row_wrong(b) for a, b in zip(rs, base, strict=True)
        )
        lost = sum(
            b["verified_ok"] and not a["verified_ok"]
            for a, b in zip(rs, base, strict=True)
        )
        gained = sum(
            a["verified_ok"] and not b["verified_ok"]
            for a, b in zip(rs, base, strict=True)
        )
        stats[n] = {
            **c,
            "newly_wrong": new,
            "lost_correct": lost,
            "gained_verified": gained,
        }
        body.append(
            [
                n,
                c["rows"],
                f"{c['verified']} ({100 * c['verified'] / c['rows']:.1f}%)",
                c["wrong_shown"],
                c["wrong_pointer"],
                new,
                lost,
                gained,
                c["not_found"],
            ]
        )
    out += ["### Pooled", ""] + table(
        [
            "policy",
            "rows",
            "verified",
            "wrong shown",
            "wrong pointers",
            "newly wrong",
            "lost correct",
            "newly verified",
            "not found",
        ],
        body,
    )
    # per organization
    orgs = sorted({pl[r["doc"]]["organization"] for r in rules})
    ndocs = Counter(pl[d]["organization"] for d in {r["doc"] for r in rules})
    out += ["", "### Per organization (verified / wrong shown + wrong pointers)", ""]
    body = []
    for o in orgs:
        cells_ = []
        for rs in pol.values():
            c = counts([r for r in rs if pl[r["doc"]]["organization"] == o])
            cells_.append(f"{c['verified']} / {c['wrong_shown'] + c['wrong_pointer']}")
        body.append(
            [
                o,
                ndocs[o],
                sum(pl[r["doc"]]["organization"] == o for r in rules),
                *cells_,
            ]
        )
    out += table(["organization", "docs", "rows", *POLICIES], body)
    # paired bootstrap
    wrap = lambda rs: {(r["doc"], r["field"]): bs.Record.model_validate(r) for r in rs}  # noqa: E731
    ra = wrap(base)
    out += [
        "",
        f"### Paired document bootstrap against rules only (seed {bs.SEED}, {bs.RESAMPLES} resamples, a drawn document brings all its rows)",
        "",
    ]
    body, passes = [], {}
    for n, rs in pol.items():
        if n == "rules only":
            continue
        rb = wrap(rs)
        v, w = bs.bootstrap(ra, rb, "verified_ok"), bs.bootstrap(ra, rb, "wrong_shown")
        shown = [r for r in rs if r["pred"] == "present"]
        cite_ok = sum(
            r["cite_exists"] is True and r["value_in"] is not False for r in shown
        )
        new_dl = sum(
            row_wrong(a)
            and not row_wrong(b)
            and a["field"] in ("deadlines", "delivery_deadline")
            for a, b in zip(rs, base, strict=True)
        )
        tot_w, base_w = sum(map(row_wrong, rs)), sum(map(row_wrong, base))
        gain = v["low"] > 0
        conds = {
            "1 citation pass < 100%": cite_ok < len(shown),
            "2 more wrong answers than rules only": tot_w > base_w,
            "3 a new wrong deadline": new_dl > 0,
            "4 upper bound of accuracy below 0": v["high"] < 0,
        }
        ok = gain and not any(conds.values())
        passes[n] = {
            "gain": gain,
            "fires": [k for k, x in conds.items() if x],
            "pass": ok,
        }
        body.append([n, f"{100 * v['delta']:+.2f} ({100 * v['low']:+.2f} to {100 * v['high']:+.2f})", f"{v['false_to_true']} up, {v['true_to_false']} down",
                     f"{100 * w['delta']:+.2f} ({100 * w['low']:+.2f} to {100 * w['high']:+.2f})", f"{cite_ok} of {len(shown)}", f"{tot_w} vs {base_w}", new_dl,
                     "yes" if gain else "no", ", ".join(passes[n]["fires"]) or "none", "PASS" if ok else "fail"])  # fmt: skip
    out += table(
        [
            "policy",
            "verified delta, points (95%)",
            "rows flipped",
            "wrong shown delta, points (95%)",
            "citation pass",
            "wrong answers (policy vs rules)",
            "new wrong deadlines",
            "gain (lower bound > 0)",
            "no-go conditions fired",
            "section 5",
        ],
        body,
    )
    out += ["", "Section 5 reading: a gain is claimed only when the lower bound of verified accuracy is above 0; a change is not adopted when a no-go condition fires (1: citation pass below 100% of shown answers; 2: more wrong answers than the baseline, wrong pointers included; 3: any new wrong deadline, read here as `deadlines` or `delivery_deadline`; 4: upper bound of the accuracy difference below 0; 5, a rule change whose only example is dev, does not apply). \"PASS\" needs a gain and none of 1 to 4.",
            f"Policies that pass against rules only: {', '.join(n for n, p in passes.items() if p['pass']) or 'none'}.", ""]  # fmt: skip
    put_section("replay", "\n".join(out))
    (PRIV / "p048a2_replay.json").write_text(
        json.dumps({"stats": stats, "section5": passes}, indent=1) + "\n"
    )
    print("\n".join(out))
    return 0


# --- export (step 6) ----------------------------------------------------------------------------------


def export() -> int:
    pl, rows = plan(), {r.doc_id: r for r in read_rows()}
    ids = sorted(p.stem for p in (STORE / "main").glob("*.jsonl"))
    reserve = {p.stem for p in (STORE / "reserve").glob("*.jsonl")}
    bad = [
        i[:8]
        for i in ids
        if i in reserve
        or pl.get(i, {}).get("group") != "main"
        or pl[i]["license_class"] != "open"
        or rows[i].license_class != "open"
    ]
    if bad:
        print(f"refusing: not an open main document: {bad}")
        return 1
    scratch = Path(os.environ.get("TMPDIR", "/tmp")) / "p048a2_second"
    scratch.mkdir(exist_ok=True)
    env = {**os.environ, "PYTHONPATH": "."}
    un = Counter(json.loads(x)["field"] for p in (STORE / "main").glob("*.jsonl") for x in p.read_text().splitlines() if (json.loads(x)["provenance"]["review_note"] or "").startswith("UNSURE:"))  # fmt: skip
    out = ["## Step 6: export from teacher_labels/main (--skip-unsure)", "", f"UNSURE fields in the 44 main files, left out of both formats: {sum(un.values())} ({', '.join(f'{k} {v}' for k, v in sorted(un.items()))}).", ""]  # fmt: skip
    for fmt, name in (
        ("runtime", "teacher_chatml.jsonl"),
        ("doc", "teacher_doc.jsonl"),
    ):
        first, second = PRIV / name, scratch / name
        logs = []
        for dst in (first, second):
            cmd = [
                sys.executable,
                "scripts/export_chatml.py",
                "--labels-dir",
                str(STORE / "main"),
                "--skip-unsure",
                "--format",
                fmt,
                "--out",
                str(dst),
            ]
            p = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True)
            logs.append(p.stdout)
        same = sha(first) == sha(second)
        recs = [json.loads(x) for x in first.read_text().splitlines()]
        by_org, by_call = Counter(), Counter()
        for r in recs:
            by_org[
                pl[next(k for k in pl if k.startswith(r["meta"]["doc"]))][
                    "organization"
                ]
            ] += 1
            by_call[r["meta"]["call"]] += 1
        extra = []
        if fmt == "runtime":
            miss = [x.split("|")[-2].strip() for x in (PRIV / "teacher_chatml_window_misses.md").read_text().splitlines() if x.startswith("| ") and not x.startswith(("| doc", "| ---"))]  # fmt: skip
            gone = sorted(
                p.stem[:8]
                for p in (STORE / "main").glob("*.jsonl")
                if p.stem[:8] not in {r["meta"]["doc"] for r in recs}
            )
            extra = [f"- window misses {len(miss)}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(miss).items())),
                     f"- documents with no record (every call a repeat of another document's, or skipped): {', '.join(gone) or 'none'}"]  # fmt: skip
            # v1 (P-048A3): Codex is behind the base model on required_documents, so those records are left out
            v1 = [
                x
                for x in first.read_text().splitlines()
                if json.loads(x)["meta"]["call"] != "required_documents"
            ]
            (PRIV / "teacher_chatml_v1.jsonl").write_text("".join(x + "\n" for x in v1))
            v1_calls = Counter(json.loads(x)["meta"]["call"] for x in v1)
            extra += [f"- teacher_chatml_v1.jsonl (no required_documents records): {len(v1)} records, SHA-256 {sha(PRIV / 'teacher_chatml_v1.jsonl')}, "
                      + ", ".join(f"{k} {v}" for k, v in sorted(v1_calls.items()))]  # fmt: skip
        out += [f"### {fmt} -> {first}", "", f"- records {len(recs)}, unique documents {len({r['meta']['doc'] for r in recs})}",
                f"- SHA-256 {sha(first)}", f"- second build SHA-256 {sha(second)}: {'bytes match' if same else 'BYTES DIFFER'}",
                f"- per call type: {', '.join(f'{k} {v}' for k, v in sorted(by_call.items()))}",
                f"- per organization: {', '.join(f'{k} {v}' for k, v in sorted(by_org.items()))}", *extra, "", "Exporter output (first build):", "", "```", logs[0].strip(), "```", ""]  # fmt: skip
        if not same:
            print(f"{fmt}: bytes differ between two builds")
    put_section("export", "\n".join(out))
    print("\n".join(out))
    return 0


def main(argv: list[str]) -> int:
    cmds = {"store": store, "compare": compare, "replay": replay, "export": export}
    if len(argv) != 1 or argv[0] not in cmds:
        print(__doc__)
        return 2
    return cmds[argv[0]]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
