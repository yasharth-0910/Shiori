# ruff: noqa: E501
"""Coverage over the test split (P-037, D-144): the same states as eval.coverage_all (Verified /
Needs review / Not found, by the app's own build_fields + status.ts), on documents of the issuers
that were never looked at while the rules were written.

    uv run python -m eval.coverage_test rules      # every test document with fields to answer, rules only
    uv run python -m eval.coverage_test sample     # print the hybrid sample (labeled ones plus a seeded stratified pick)
    uv run python -m eval.coverage_test hybrid     # that sample through the app's path, one local llama-server
    uv run python -m eval.coverage_test report     # eval/reports/test_coverage_v0_3.md from the caches

Dev-time only, no cloud call, nothing scored: there is no label comparison here, so "Verified"
means the citation checks passed, not that the value is right (the scored run is eval.milestone).
Caches are in data/cache/coverage_test/ (gitignored, they hold document text); the report holds
counts, issuer names and doc id prefixes only. 52bba5f9 is left out everywhere (D-102). Reuses
eval.coverage_all by swapping its cache folder and its corpus, so nothing there changes.
"""

import argparse
import json
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import UTC, datetime

from eval import coverage_all as ca
from eval.coverage_report import applicable

ROOT = ca.ROOT
CACHE = ROOT / "data/cache/coverage_test"
OUT = ROOT / "eval/reports/test_coverage_v0_3.md"
LABELS = ROOT / "data/eval/test/labels"
EXCLUDED = "52bba5f9"  # D-102
SEED = 20261215
# documents per group in the hybrid sample, on top of the labeled ones; PDF notices are the layout the dev notices never had
WANT = {"notice/pdf": 5, "notice/html": 4, "tender_page/html": 3, "bid_instructions/pdf": 4, "spec/pdf": 4}  # fmt: skip


def corpus() -> list[dict]:
    """Manifest rows of the test split (zip bundles and 52bba5f9 out), `labeled` = has a test label file."""
    splits = json.loads((ROOT / "data/eval/splits.json").read_text())
    labeled = {p.stem for p in LABELS.glob("*.jsonl")}
    rows = [json.loads(x) for x in (ROOT / "data/manifests/documents.jsonl").read_text().splitlines()]  # fmt: skip
    out = [{**r, "split": "test", "labeled": r["doc_id"] in labeled} for r in rows
           if splits[r["issuer_org"]] == "test" and not r["doc_id"].startswith(EXCLUDED) and r["format"] != "zip"]  # fmt: skip
    assert sum(r["labeled"] for r in out) == len(labeled) == 10
    return out


def group(r: dict) -> str:
    return f"{r['doc_type']}/{r['format']}"


def pick(rows: list[dict]) -> list[dict]:
    """WANT documents per group among the unlabeled ones that were read without error and have fields
    to answer; inside a group always from the organization picked least so far (all groups together)."""
    rng = random.Random(SEED)
    pool = [r for r in rows if not r["labeled"] and applicable(r["doc_type"]) and (c := ca.cached("rules", r["doc_id"])) and not c["error"]]  # fmt: skip
    rng.shuffle(pool)
    per_org: Counter = Counter(r["issuer_org"] for r in rows if r["labeled"])
    out: list[dict] = []
    for g, n in WANT.items():
        cands = [r for r in pool if group(r) == g]
        for _ in range(min(n, len(cands))):
            r = min(
                cands, key=lambda r: per_org[r["issuer_org"]]
            )  # min() keeps the first of ties: the shuffled order
            out.append(r)
            cands.remove(r)
            per_org[r["issuer_org"]] += 1
    assert all(r["split"] == "test" and not r["labeled"] for r in out)
    return out


@contextmanager
def patched():
    """eval.coverage_all pointed at the test split for the length of the block."""
    old = (ca.CACHE, ca.corpus, ca.sample)
    ca.CACHE, ca.corpus, ca.sample = CACHE, corpus, pick
    try:
        yield
    finally:
        ca.CACHE, ca.corpus, ca.sample = old


def _init() -> None:  # runs in each worker process
    ca.CACHE = CACHE


def rules_stage() -> None:
    todo = corpus()
    with ProcessPoolExecutor(max_workers=3, initializer=_init) as pool:
        jobs = {pool.submit(ca.read_one, r): r["doc_id"][:8] for r in todo}
        for i, j in enumerate(as_completed(jobs), 1):
            print(f"{i}/{len(todo)} {jobs[j]} {j.result()}", flush=True)


def report() -> None:
    from eval.coverage_all import kind, org_table, overall, type_table

    with patched():
        rows = corpus()
        st = ca.states("rules", rows)
        read = [(r, c) for r in rows if (c := ca.cached("rules", r["doc_id"]))]
        failed = Counter(c["error"] for _, c in read if c["error"])
        asked = [r for r in rows if st.get(r["doc_id"])]
        ids = json.loads((CACHE / "sample.json").read_text())["doc_ids"] if (CACHE / "sample.json").exists() else []  # fmt: skip
        by_id = {r["doc_id"]: r for r in rows}
        hy = [by_id[i] for i in ids if ca.cached("hybrid", i)]
        hst = ca.states("hybrid", hy)
        secs = [ca.cached("hybrid", r["doc_id"])["seconds"] for r in hy]  # type: ignore[index]
        fails = sum(len(ca.cached("hybrid", r["doc_id"])["failed_calls"]) for r in hy)  # type: ignore[index]
        ocr = [
            (r, ca.ocr_pages(c)) for r, c in read if not c["error"] and ca.ocr_pages(c)
        ]
    # the non-test documents P-034 and P-036 left in the original caches: dev 15, train sample, rules-only others
    base = ca.corpus()
    bst = ca.states("rules", base)
    dev = [r for r in base if r["labeled"]]
    train_rules = [r for r in base if r["split"] == "train" and bst.get(r["doc_id"])]
    b_ids = json.loads((ca.CACHE / "sample.json").read_text())["doc_ids"]
    b_by = {r["doc_id"]: r for r in base}
    b_hy = [b_by[i] for i in b_ids if ca.cached("hybrid", i)]
    bhst = ca.states("hybrid", b_hy)
    h_dev, h_train = (
        [r for r in b_hy if r["labeled"]],
        [r for r in b_hy if not r["labeled"]],
    )
    h_test_lab, h_test_smp = (
        [r for r in hy if r["labeled"]],
        [r for r in hy if not r["labeled"]],
    )
    allst, allhst = bst | st, bhst | hst
    commit = ca.subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # fmt: skip

    L = [
        "# Coverage over the test split (P-037)", "",
        f"- date: {datetime.now(UTC).strftime('%Y-%m-%d')}, git commit {commit}, extractor 0.3.0; rules, prompts and labels as frozen by D-144",
        f"- test-split manifest rows with fields to answer: {len(asked)} of {len(rows)} (zip bundles and {EXCLUDED} left out, D-102); read without error: {len(read) - sum(failed.values())}; failed: {dict(failed) or 'none'}",
        f"- organizations in the test split: {', '.join(f'{o} {n}' for o, n in Counter(r['issuer_org'] for r in asked).most_common())}",
        "- states are the app's own (build_fields + status.ts). Verified means the citation checks passed, **not** that the value is right. The scored numbers on the 10 labeled test documents are in `test_milestone_v0_3.md`.",
        f"- hybrid: {len(hy)} test documents ({len(h_test_lab)} labeled + {len(h_test_smp)} sampled, seed {SEED}) through the app's path with the packaged llama-server b12651 and Qwen3.5-9B; model seconds per document: median {sorted(secs)[len(secs) // 2]:.0f}, mean {sum(secs) / len(secs):.0f}, max {max(secs):.0f}; failed model calls: {fails}. One MacBook Air M4, one run.",
        f"- OCR: {len(ocr)} test PDFs had scanned or outlined pages ({sum(n for _, n in ocr)} pages); the shipped v0.2.x app refuses those files (D-112).",
        "",
        "## Overall, rules only (no model)", "",
    ]  # fmt: skip
    L += overall([("test split, all documents", asked, st), ("train, all documents (P-034 corpus, current rules)", train_rules, bst),
                  ("15 labeled dev", dev, bst)])  # fmt: skip
    L += ["", "## Overall, hybrid (rules + Qwen3.5-9B)", "",
          "The train sample and dev rows come from the P-034 run (rules as of 2026-12-14, before P-035 and P-036); the test rows are the frozen v0.3.0 rules. Test documents therefore carry the later rule gains and the train sample does not.", ""]  # fmt: skip
    L += overall([("test split, labeled + sampled", hy, hst), ("test split, 10 labeled", h_test_lab, hst), ("test split, sampled", h_test_smp, hst),
                  ("train sample (P-034)", h_train, bhst), ("15 labeled dev (P-034)", h_dev, bhst)])  # fmt: skip
    L += ["", "## By doc type, rules only", ""]
    for title, pool, s_ in (
        ("Test split", asked, st),
        ("Train (P-034 corpus)", train_rules, bst),
        ("15 labeled dev", dev, bst),
    ):
        L += [f"{title}:", ""]
        L += overall([(k, [r for r in pool if kind(r) == k], s_) for k in sorted({kind(r) for r in pool if s_.get(r["doc_id"])})]) + [""]  # fmt: skip
    L += ["## By doc type, hybrid", ""]
    for title, pool, s_ in (
        ("Test split (labeled + sampled)", hy, hst),
        ("Train sample (P-034)", h_train, bhst),
        ("15 labeled dev (P-034)", h_dev, bhst),
    ):
        L += [f"{title}:", ""]
        L += overall([(k, [r for r in pool if kind(r) == k], s_) for k in sorted({kind(r) for r in pool if s_.get(r["doc_id"])})]) + [""]  # fmt: skip
    L += [
        "## Per doc type x field, rules only: test split against the 15 dev documents (V/R/N %)"
    ]
    L += type_table(dev, asked, allst)
    L += [
        "",
        "## Per doc type x field, hybrid: test split against the 15 dev documents (V/R/N %)",
    ]
    L += type_table(h_dev, hy, allhst)
    L += ["", "## Per organization x doc type x field, rules only (verified/needs review/not found/see other document, document counts)", ""]  # fmt: skip
    L += org_table(asked, st)
    L += ["", "## Per organization x doc type x field, hybrid (same cell form)", ""]
    L += org_table(hy, hst)
    L += ["", "## The hybrid test documents", "", "| document | organization | type | license | labeled | pages | OCR pages | model s |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in sorted(hy, key=lambda r: (not r["labeled"], r["issuer_org"], r["doc_id"])):
        with patched():
            c, h = ca.cached("rules", r["doc_id"]), ca.cached("hybrid", r["doc_id"])
        assert c and h
        L.append(f"| {r['doc_id'][:8]} | {r['issuer_org']} | {kind(r)} | {r['license_class']} | {'yes' if r['labeled'] else 'no'} | {c['pages'] or '-'} | {ca.ocr_pages(c)} | {h['seconds']:.0f} |")  # type: ignore[arg-type,index]  # fmt: skip
    OUT.write_text("\n".join(L) + "\n")
    print(
        f"wrote {OUT.relative_to(ROOT)}: {len(asked)} documents rules, {len(hy)} hybrid"
    )


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="eval.coverage_test", description=(__doc__ or "").split("\n")[0]
    )
    ap.add_argument("stage", choices=["rules", "sample", "hybrid", "report"])
    a = ap.parse_args()
    if a.stage == "report":
        report()
        return
    with patched():
        if a.stage == "rules":
            rules_stage()
        elif a.stage == "sample":
            rows = corpus()
            for r in [r for r in rows if r["labeled"]] + pick(rows):
                print(
                    r["doc_id"][:8],
                    group(r),
                    r["issuer_org"],
                    "labeled" if r["labeled"] else "sampled",
                )
        else:
            ca.hybrid_stage()


if __name__ == "__main__":
    main()
