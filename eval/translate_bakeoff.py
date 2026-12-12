# ruff: noqa: E501
"""Translation bake-off (P-023): the app's English lines against three small MT models, on
the same Japanese sentences, for speed, memory and quality.

    uv run python -m eval.translate_bakeoff plan
    uv run python -m eval.translate_bakeoff run --model qwen35_9b --backend metal [--limit N]
    uv run python -m eval.translate_bakeoff report
    uv run python -m eval.translate_bakeoff recheck qwen35_9b_metal_p023 qwen35_9b_metal cat_3_3b_metal

Sentences: cited sentences of the open-license dev documents only (license_class "open"):
rules citations plus the list-field citations kept in the v0.2.0 dev baseline trace, one per
distinct text, a seeded sample of SAMPLE. A separate reference set: the sentences of 12f50d06
(open, dev) that line up with a Gemini JA/EN line (D-96: evaluation reference only, silver).

Baseline: shiori_core.translate.translate, the app's own prompt, glossary, masking and JSON
schema, through the shipped llama-server build (b12651) with the app's flags. Candidates: the
model card's own prompt, sent raw to /completion, temperature 0, at most 512 tokens.

One llama-server at a time on 127.0.0.1, run under /usr/bin/time -l for peak memory, with
`-lm none` so the weights count in the footprint (the app uses mmap, which makes the same pages
file-backed instead). Answers are cached in data/cache/translate_bakeoff/ (gitignored); a
stopped run resumes. Dev-time only, no cloud call, no network.
"""

import argparse
import json
import random
import re
import signal
import socket
import statistics
import subprocess
import sys
import time
import unicodedata
import urllib.request
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from shiori_core import translate as app
from shiori_core.extract.llm import Client
from shiori_core.translate import (
    EN_NUMBER,
    find_abbreviations,
    needed,
    numbers_match,
    one_line,
    translate,
)

BINARY = Path("packaging/build/llama/macos-arm64/llama-b12651/llama-server")
OUTSIDE = (
    Path.home() / "Coding/Etc/shiori-bakeoff-models"
)  # downloads live outside the repo
CACHE = Path("data/cache/translate_bakeoff")
REPORT = Path("eval/reports/translate_bakeoff.md")
TRACE = Path("data/cache/hybrid/trace_dev_baseline_v0_2_0.json")
GEMINI = Path("data/cache/gemini_ref/batch_06.md")
REF_DOC = "12f50d06"
PORT = 8793
SEED = 20261212
SAMPLE = 200
CPU_LIMIT = 30  # CPU-only speed runs use the first N of the sample
MAX_OUT = 512

C3TR_SYSTEM = ""  # filled from the model card (README.md), see c3tr_prompt


def cat_prompt(ja: str) -> str:
    # The card's user message through the sarashina2.2 chat template (chat_template.jinja).
    return f"<|user|>Translate the following Japanese text into English.\n\n{ja}</s><|assistant|>"


def c3tr_prompt(ja: str) -> str:
    return f"{C3TR_SYSTEM}\n\n<start_of_turn>### Instruction:\nTranslate Japanese to English.\n\n### Input:\n{ja}\n\n<end_of_turn>\n<start_of_turn>### Response:\n"


MODELS: dict[str, dict] = {
    "qwen35_9b": {"label": "Qwen3.5-9B Q4_K_M (app)", "gguf": Path("models/Qwen3.5-9B-Q4_K_M.gguf"), "app": True, "license": "Apache-2.0"},
    "cat_1_4b": {"label": "CAT-Translate-1.4b Q8_0", "gguf": OUTSIDE / "gguf/CAT-Translate-1.4b-Q8_0.gguf", "prompt": cat_prompt, "license": "MIT"},
    "cat_3_3b": {"label": "CAT-Translate-3.3b Q8_0", "gguf": OUTSIDE / "gguf/CAT-Translate-3.3b-Q8_0.gguf", "prompt": cat_prompt, "license": "MIT"},
    "c3tr": {"label": "C3TR-Adapter Q4_K_M (Gemma 2 9B)", "gguf": OUTSIDE / "hf/c3tr/C3TR-Adapter-Q4_k_m.gguf", "prompt": c3tr_prompt, "license": "Gemma terms (adapter Apache-2.0)"},
}  # fmt: skip


def server_args(name: str, backend: str) -> list[str]:
    app = MODELS[name].get("app")
    args = ["-m", str(MODELS[name]["gguf"]), "--host", "127.0.0.1", "--port", str(PORT),
            "-c", "16384" if app else "4096", "-np", "1", "--no-webui"]  # fmt: skip
    if app:
        args += ["--reasoning", "off"]  # app/electron/llama.ts
    return args + (
        ["-ngl", "99"] if backend == "metal" else ["-ngl", "0", "--device", "none"]
    )


# --- sentences --------------------------------------------------------------------------


def key(text: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


def sentences() -> dict:
    """{"cited": [...], "ref": [...]}; each item doc, id, ja, abbreviations, names (, ref_en)."""
    from shiori_core.extract.rules import extract

    from eval.documents import load_sentences
    from eval.silver import run

    kept: dict[str, set[str]] = {}
    for doc, rec in json.loads(TRACE.read_text()):
        for item, status in rec["trace"]:
            if status == "kept":
                kept.setdefault(doc[:8], set()).update(item["citations"])
    rows = [r for r in run.select("dev") if r.license_class == "open"]
    cited, ref, seen = [], [], set()
    for row in rows:
        sents = load_sentences(row)
        ja = {s.id: s for s in sents if s.language == "ja"}
        abbr = find_abbreviations(s.text_norm for s in ja.values())
        got = extract(row.doc_type, sents)
        off = got.get("contracting_officer")
        names = {sid: [off.normalized["name"]] for sid in off.citations} if off and off.normalized and off.normalized.get("name") else {}  # fmt: skip
        ids = dict.fromkeys(i for x in got.values() for i in x.citations)
        ids |= dict.fromkeys(sorted(kept.get(row.doc_id[:8], ())))
        for sid in ids:
            if sid in ja and key(ja[sid].text_orig) not in seen:
                seen.add(key(ja[sid].text_orig))
                cited.append({"doc": row.doc_id[:8], "id": sid, "ja": ja[sid].text_orig, "abbreviations": abbr, "names": names.get(sid, [])})  # fmt: skip
        if row.doc_id.startswith(REF_DOC):
            ref = reference_pairs(row.doc_id[:8], list(ja.values()), abbr)
    sample = random.Random(SEED).sample(cited, min(SAMPLE, len(cited)))
    return {
        "cited_total": len(cited),
        "documents": len(rows),
        "cited": sample,
        "ref": ref,
    }


def reference_pairs(doc: str, sents: list, abbr: dict) -> list[dict]:
    """12f50d06 sentences whose text matches a Gemini JA line at ratio >= 0.9, with its EN line."""
    text = GEMINI.read_text()
    a = text.index(f"# FILE: 06-2_{doc}")
    b = text.find("# FILE:", a + 10)
    pairs = re.findall(r"^JA: (.*)\nEN: (.*)$", text[a : b if b > 0 else None], re.M)
    out = []
    for s in sents:
        r, en = max(
            (SequenceMatcher(None, key(s.text_orig), key(j)).ratio(), e)
            for j, e in pairs
        )
        if r >= 0.9:
            out.append({"doc": doc, "id": s.id, "ja": s.text_orig, "abbreviations": abbr, "names": [], "ref_en": re.sub(r"\$[^$]*\$", "", en).strip()})  # fmt: skip
    return out


# --- server -----------------------------------------------------------------------------


class Server:
    def __init__(self, name: str, backend: str, log: Path) -> None:
        busy = subprocess.run(
            ["pgrep", "-x", "llama-server"], capture_output=True, text=True
        )
        if busy.stdout.strip():
            raise RuntimeError(
                f"a llama-server is already running (pid {busy.stdout.split()[0]})"
            )
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                raise RuntimeError(f"port {PORT} is in use")
        self.mem = log.with_suffix(".time")
        cmd = [
            "/usr/bin/time",
            "-l",
            "-o",
            str(self.mem),
            str(BINARY),
            *server_args(name, backend),
        ]
        self.proc = subprocess.Popen(
            cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT
        )
        t0 = time.time()
        while time.time() - t0 < 600:
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited while loading, see {log}")
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/health", timeout=2
                ) as r:
                    if r.status == 200:
                        self.load_seconds = time.time() - t0
                        return
            except OSError:
                pass
            time.sleep(0.5)
        self.stop()
        raise RuntimeError("llama-server not ready in 600 s")

    def stop(self) -> dict:
        """SIGTERM to llama-server (the child of /usr/bin/time, found by parent pid), then the
        peak memory lines /usr/bin/time wrote."""
        kids = subprocess.run(["pgrep", "-P", str(self.proc.pid)], capture_output=True, text=True).stdout.split()  # fmt: skip
        for pid in kids:
            subprocess.run(["kill", "-TERM", pid])
        try:
            self.proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            self.proc.send_signal(signal.SIGKILL)
        text = self.mem.read_text() if self.mem.exists() else ""

        def grab(label: str) -> int | None:
            m = re.search(rf"(\d+)\s+{label}", text)
            return int(m.group(1)) if m else None

        return {
            "max_rss": grab("maximum resident set size"),
            "peak_footprint": grab("peak memory footprint"),
        }


def complete_raw(prompt: str) -> str:
    body = {"prompt": prompt, "temperature": 0, "n_predict": MAX_OUT, "cache_prompt": True, "repeat_penalty": 1.0}  # fmt: skip
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})  # fmt: skip
    with urllib.request.urlopen(req, timeout=600) as r:  # noqa: S310 (127.0.0.1 only)
        return json.load(r)["content"]


def run_model(name: str, backend: str, limit: int | None) -> Path:
    pool = sentences()
    items = pool["cited"] + (pool["ref"] if backend == "metal" else [])
    items = items[:limit] if limit else items
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{name}_{backend}.json"
    done: dict = json.loads(out.read_text()) if out.exists() else {"answers": {}}
    todo = [x for x in items if f"{x['doc']}:{x['id']}" not in done["answers"]]
    print(f"{name} {backend}: {len(items)} sentences, {len(todo)} to do", flush=True)
    assert name != "c3tr" or C3TR_SYSTEM, "C3TR system prompt not found in its card"
    srv = Server(name, backend, CACHE / f"{name}_{backend}.log")
    done.setdefault("load_seconds", []).append(round(srv.load_seconds, 1))
    client = Client(PORT)
    try:
        for n, x in enumerate(todo, 1):
            t0 = time.time()
            try:
                if MODELS[name].get("app"):
                    raw = translate(client, x["ja"], x["abbreviations"], x["names"]).en
                else:
                    raw = complete_raw(MODELS[name]["prompt"](one_line(x["ja"])))
                err = None
            except Exception as e:  # noqa: BLE001  the type is recorded, never the text
                raw, err = "", type(e).__name__
            done["answers"][f"{x['doc']}:{x['id']}"] = {"raw": raw, "seconds": round(time.time() - t0, 2), "error": err}  # fmt: skip
            out.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            if n % 10 == 0:
                print(f"  {n}/{len(todo)}", flush=True)
    finally:
        mem = srv.stop()
        if todo:  # a run with nothing to do measured an idle server only
            done.setdefault("memory", []).append(mem)
        out.write_text(json.dumps(done, ensure_ascii=False, indent=1))
    print(f"wrote {out}; memory {mem}", flush=True)
    return out


# --- quality checks ---------------------------------------------------------------------

EXTRA = re.compile(
    r"(?i)\b(note|notes|explanation|translation)\s*[:：]|###|<start_of_turn>|<end_of_turn>|<\|\w+\|>|\(注|※訳"
)
JA_CHAR = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def extra_text(ja: str, raw: str) -> bool:
    """Text the model added to the translation: a note or label, a template token, the same
    paragraph twice, or the Japanese source echoed next to English. A line break alone is
    not counted (the source sentence may span lines, such as an address)."""
    body = raw.strip()
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    echoed = key(ja) in key(body) and bool(re.search(r"[A-Za-z]{3}", body))
    return bool(EXTRA.search(body)) or len(paras) != len(set(paras)) or echoed


def japanese_left(en: str) -> bool:
    """More than 30% of the letters in the answer are kana or kanji (a kept name is less)."""
    letters = [c for c in en if c.isalpha()]
    return sum(bool(JA_CHAR.match(c)) for c in letters) > 0.3 * max(len(letters), 1)


def plain_numbers(ja: str) -> str:
    """The Japanese with what the app's numbers check cannot read made readable: commas inside
    a number dropped (２１，２００千円), and 100分のN written N% (shortcut: other fractions stay
    as they are; widen only if they show up in the flags)."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", unicodedata.normalize("NFKC", ja))
    return re.sub(r"100分の(\d+)", r"\1%", text)


def wrong_year(ja: str, en: str) -> bool:
    return any(re.fullmatch(r"(19|20)\d\d", n) for n in added_numbers(ja, en))


def numbers_ok(ja: str, en: str) -> bool:
    """The app's numbers check (shiori_core.translate.numbers_match) on plain_numbers(ja)."""
    return numbers_match(plain_numbers(ja), en)


def added_numbers(ja: str, en: str) -> set[str]:
    """Numbers in the English that no number in the Japanese accounts for. The minutes of a
    clock time (11:00) are not counted."""
    text = plain_numbers(ja)
    ok = set().union(*needed(text)) | {
        d.lstrip("0") or "0" for d in re.findall(r"\d+", text)
    }
    en = re.sub(r"(?<=\d):\d\d\b", "", en)
    return {n for n in (m.replace(",", "").lstrip("0") or "0" for m in EN_NUMBER.findall(en)) if n not in ok}  # fmt: skip


def chrf(hyps: list[str], refs: list[str], order: int = 6, beta: float = 2.0) -> float:
    """Corpus chrF (character n-grams 1..6, beta 2, spaces removed), as sacrebleu computes it:
    match counts summed over the corpus per order, then the mean of precision and recall over
    the orders, then F-beta."""
    match, hyp_n, ref_n = [0] * order, [0] * order, [0] * order
    for h, r in zip(hyps, refs, strict=True):
        h, r = h.replace(" ", ""), r.replace(" ", "")
        for n in range(1, order + 1):
            hc = Counter(h[i : i + n] for i in range(len(h) - n + 1))
            rc = Counter(r[i : i + n] for i in range(len(r) - n + 1))
            match[n - 1] += sum((hc & rc).values())
            hyp_n[n - 1] += sum(hc.values())
            ref_n[n - 1] += sum(rc.values())
    p = statistics.mean(m / h if h else 0 for m, h in zip(match, hyp_n, strict=True))
    r = statistics.mean(m / t if t else 0 for m, t in zip(match, ref_n, strict=True))
    return 100 * (1 + beta**2) * p * r / (beta**2 * p + r) if p + r else 0.0


def _selfcheck() -> None:
    assert round(chrf(["the bid is due"], ["the bid is due"]), 6) == 100
    assert chrf(["abc"], ["xyz"]) == 0
    assert 0 < chrf(["the bid is due"], ["the bids are due"]) < 100
    assert extra_text("入札日", "Bid date\n\nNote: this is formal.")
    assert extra_text("入札日", "Bid date\n\nBid date")
    assert extra_text("契約期間", "契約期間 (Contract period)")
    assert not extra_text("入札日", "Bid date")
    assert not extra_text("東京都\n千代田区", "Tokyo\nChiyoda")
    assert japanese_left("契約期間 ---") and not japanese_left(
        "Director of the Example Center 山田 太郎"
    )
    assert added_numbers("令和6年7月16日11時", "July 16, 2024 at 11:00") == set()
    assert added_numbers("100万円", "1,000,000 yen and 5 more") == {"5"}
    assert numbers_ok("金２１，２００千円", "21,200 thousand yen")
    assert wrong_year("令和８年９月１７日", "September 17, 2023") and not wrong_year(
        "令和８年９月１７日", "September 17, 2026"
    )
    assert numbers_ok(
        "契約金額の１００分の１０以上", "at least 10% of the contract amount"
    )
    assert not numbers_ok(
        "契約金額の１００分の１０以上", "not less than 1/100 of the contract amount"
    )


# --- report -----------------------------------------------------------------------------


def mib(b: int | None) -> str:
    return f"{b / 2**20:,.0f} MiB" if b else "-"


def load(name: str, backend: str) -> dict | None:
    p = CACHE / f"{name}_{backend}.json"
    return json.loads(p.read_text()) if p.exists() else None


def write_report(notes: str) -> Path:
    _selfcheck()
    pool = sentences()
    cited, ref = pool["cited"], pool["ref"]
    ver = subprocess.run([str(BINARY), "--version"], capture_output=True, text=True)
    build = next((x for x in (ver.stdout + ver.stderr).splitlines() if x.startswith("version:")), "unknown")  # fmt: skip
    L = ["# Translation bake-off (P-023)", "",
         f"Date {time.strftime('%Y-%m-%d')}. MacBook Air M4, 24 GB. llama-server `{build}` (the pinned build in `packaging/build/llama/macos-arm64`). Dev only, open-license documents only, no cloud call.", "",
         "## Sentences", "",
         f"- Cited set: {pool['cited_total']} distinct cited sentences in the {pool['documents']} open dev documents (rules citations plus the list-field citations kept in the v0.2.0 dev baseline trace); a seeded sample of {len(cited)} (seed {SEED}). CPU-only speed runs use the first {CPU_LIMIT} of the sample.",
         f"- Reference set: {len(ref)} sentences of {REF_DOC} (open, dev) that line up with a Gemini JA/EN line at similarity 0.9 or more. Gemini is silver (D-96: evaluation reference only), and {REF_DOC} has no cited sentence, so chrF does not cover the cited set. The four other open dev documents with a Gemini report (batch 01) have English only, no JA lines to align to.", ""]  # fmt: skip
    L += ["## Speed and memory", "",
          "| Model | Size on disk | Backend | Sentences | Seconds per sentence (mean / median) | Load seconds | Peak memory footprint | Max RSS |",
          "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for name, m in MODELS.items():
        size = mib(m["gguf"].stat().st_size) if m["gguf"].exists() else "not built"
        for backend in ("metal", "cpu"):
            d = load(name, backend)
            if not d:
                L.append(f"| {m['label']} | {size} | {backend} | not run | | | | |")
                continue
            secs = [a["seconds"] for a in d["answers"].values() if not a["error"]]
            mem = max(d.get("memory", [{}]), key=lambda x: x.get("peak_footprint") or 0)
            L.append(f"| {m['label']} | {size} | {backend} | {len(d['answers'])} | {statistics.mean(secs):.2f} / {statistics.median(secs):.2f} | {min(d['load_seconds'])} | {mib(mem.get('peak_footprint'))} | {mib(mem.get('max_rss'))} |")  # fmt: skip
    L += ["", "Seconds are wall time per request, prompt and answer, one request at a time. Peak memory is the whole llama-server process (`/usr/bin/time -l`), weights memory-mapped as the app loads them (llama-server's default). Max RSS counts the mapped weight pages that are resident; the peak footprint counts private and GPU memory and leaves clean mapped pages out, so neither alone is the whole cost. On CPU the footprint includes the CPU backend's repacked copy of the weights. Qwen runs with the app's flags (context 16384), the candidates with context 4096, so part of Qwen's footprint is its larger KV cache.", ""]  # fmt: skip
    L += ["## Quality", "",
          "| Model | chrF on reference set | Numbers check failed (cited) | Added numbers (cited) | Wrong year (cited) | Extra text (cited) | Japanese left (cited) | Errors |",
          "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for name, m in MODELS.items():
        d = load(name, "metal")
        if not d:
            L.append(f"| {m['label']} | not run | | | | | | |")
            continue
        A = d["answers"]
        got = [x for x in cited if f"{x['doc']}:{x['id']}" in A]
        en = {f"{x['doc']}:{x['id']}": one_line(A[f"{x['doc']}:{x['id']}"]["raw"]) for x in cited + ref if f"{x['doc']}:{x['id']}" in A}  # fmt: skip
        rx = [x for x in ref if f"{x['doc']}:{x['id']}" in A]
        score = f"{chrf([en[x['doc'] + ':' + x['id']] for x in rx], [x['ref_en'] for x in rx]):.1f} (n={len(rx)})" if rx else "-"  # fmt: skip
        nm = sum(not numbers_ok(x["ja"], en[f"{x['doc']}:{x['id']}"]) for x in got)
        add = sum(
            bool(added_numbers(x["ja"], en[f"{x['doc']}:{x['id']}"])) for x in got
        )
        ex = sum(extra_text(x["ja"], A[f"{x['doc']}:{x['id']}"]["raw"]) for x in got)
        wy = sum(wrong_year(x["ja"], en[f"{x['doc']}:{x['id']}"]) for x in got)
        jl = sum(japanese_left(en[f"{x['doc']}:{x['id']}"]) for x in got)
        errs = sum(bool(A[f"{x['doc']}:{x['id']}"]["error"]) for x in got)
        L.append(f"| {m['label']} | {score} | {nm} of {len(got)} | {add} of {len(got)} | {wy} of {len(got)} | {ex} of {len(got)} | {jl} of {len(got)} | {errs} |")  # fmt: skip
    L += ["", "These are automatic flags, not error counts: the hand-checked counts are in Notes.", "",
          "- Numbers check failed: the app's own check (`shiori_core.translate.numbers_match`): a number in the Japanese with no matching spelling in the English (era years may be Gregorian, months may be names, 万/千/億 may be multiplied out). Run on the Japanese with commas inside numbers dropped and 100分のN read as N%, which the app's check cannot read (it fails a correct 21,200 thousand yen for ２１，２００千円).",
          "- Added numbers: a number in the English that no number in the Japanese accounts for (clock minutes such as :00 not counted).",
          "- Wrong year: an added number that is a year (1900 to 2099), almost always an era year converted wrongly (令和8年 written 2023).",
          "- Extra text: a note or label, a template token, the same paragraph twice, or the Japanese echoed next to the English. Qwen answers inside a JSON schema, so text outside the translation cannot reach the app; the candidates' raw output is checked as it came back.",
          "- Japanese left: more than 30% of the letters in the answer are kana or kanji (a kept person name is less).",
          "- Qwen gets the app's glossary, date and placeholder rules; the candidates get only their card's prompt. That is the comparison asked for (what each would do as shipped), not a like-for-like prompt test.", ""]  # fmt: skip
    L += side_by_side(cited, ref)
    L += ["## Licenses", "",
          "- CAT-Translate-1.4b and 3.3b: MIT (base sarashina2.2, MIT). Could ship in the app: yes, with the MIT notice.",
          "- C3TR-Adapter GGUF: a merged Gemma 2 9B, so the Gemma Terms of Use and prohibited use policy apply (the adapter alone is Apache-2.0). Could ship only under the Gemma terms (pass-through of the use restrictions, notice); not the plain-license kind the app ships today.",
          "- Qwen3.5-9B (today): Apache-2.0.", ""]  # fmt: skip
    L += ["## Notes", "", notes.strip(), ""]
    REPORT.write_text("\n".join(L))
    return REPORT


def side_by_side(cited: list[dict], ref: list[dict]) -> list[str]:
    """10 examples: the reference set first (with Gemini's line), then cited sentences, picked
    with the seed. All open documents."""
    runs = {n: load(n, "metal") for n in MODELS}
    have = [x for x in ref + cited if all(r and f"{x['doc']}:{x['id']}" in r["answers"] for r in runs.values())]  # fmt: skip
    if not have:
        return ["## Side by side", "", "Not every model has run yet.", ""]
    rx = [x for x in have if "ref_en" in x]
    pick = random.Random(SEED).sample(rx, min(4, len(rx)))
    rest = [x for x in have if "ref_en" not in x]
    pick += random.Random(SEED).sample(rest, min(10 - len(pick), len(rest)))
    L = ["## Side by side (10 examples, open documents only)", ""]
    for n, x in enumerate(pick, 1):
        L.append(f"### {n}. `{x['doc']}` {x['id']}")
        L.append(f"- JA: {one_line(x['ja'])}")
        if "ref_en" in x:
            L.append(f"- Gemini reference: {x['ref_en']}")
        for name, r in runs.items():
            assert r is not None
            L.append(
                f"- {MODELS[name]['label']}: {one_line(r['answers'][x['doc'] + ':' + x['id']]['raw'])}"
            )
        L.append("")
    return L


def show_flags() -> None:
    """Every cited answer a check flags, per model, for the hand check. Terminal only."""
    cited = sentences()["cited"]
    for name in MODELS:
        d = load(name, "metal")
        if not d:
            continue
        print(f"==== {name}")
        for x in cited:
            raw = d["answers"][f"{x['doc']}:{x['id']}"]["raw"]
            en = one_line(raw)
            why = [w for w, hit in (("NUM", not numbers_ok(x["ja"], en)), (f"ADD{sorted(added_numbers(x['ja'], en))}", bool(added_numbers(x["ja"], en))), ("EXTRA", extra_text(x["ja"], raw)), ("JP", japanese_left(en))) if hit]  # fmt: skip
            if why:
                print(
                    f"{x['doc']} {x['id']} {' '.join(why)}\n  JA: {one_line(x['ja'])}\n  EN: {en}"
                )


def app_flags(x: dict, en: str) -> list[str]:
    """Why the app's two-way check (P-024) shows "numbers differ" for this answer: MISS (a
    Japanese number not in the English), ADD[...] (an English number the Japanese does not
    account for), JP (kana or kanji outside what the app masks)."""
    raw = en
    for kept in app.protect(x["ja"], x["names"])[1].values():
        # the cache holds the restored English, as one line
        raw = raw.replace(one_line(kept), "")
    add = sorted(app.added_numbers(x["ja"], en))
    return [w for w, hit in (("MISS", not app.numbers_match(x["ja"], en)), (f"ADD{add}", bool(add)), ("JP", app.japanese_left(raw))) if hit]  # fmt: skip


def recheck(stems: list[str]) -> None:
    """The app's P-024 check over cached answers (data/cache/translate_bakeoff/<stem>.json) of
    the cited set: count flagged, and list the answers it flags or no longer flags compared with
    the P-023 report's flags (numbers check, added numbers, Japanese left). Terminal only."""
    cited = sentences()["cited"]
    for stem in stems:
        A = json.loads((CACHE / f"{stem}.json").read_text())["answers"]
        got = [x for x in cited if f"{x['doc']}:{x['id']}" in A]
        new = old = 0
        print(f"==== {stem}")
        for x in got:
            raw = A[f"{x['doc']}:{x['id']}"]["raw"]
            en = one_line(raw)
            now = app_flags(x, en)
            before = (
                not numbers_ok(x["ja"], en)
                or bool(added_numbers(x["ja"], en))
                or japanese_left(en)
            )
            new += bool(now)
            old += before
            if now or before:
                tag = (
                    "both" if now and before else ("new only" if now else "P-023 only")
                )
                print(
                    f"{x['doc']} {x['id']} [{tag}] {' '.join(now)}\n  JA: {one_line(x['ja'])}\n  EN: {en}"
                )
        print(
            f"{stem}: app check flags {new} of {len(got)}; P-023 flags {old} of {len(got)}"
        )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="eval.translate_bakeoff", description=(__doc__ or "").split("\n")[0]
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r = sub.add_parser("run")
    r.add_argument("--model", required=True, choices=sorted(MODELS))
    r.add_argument("--backend", required=True, choices=["metal", "cpu"])
    r.add_argument(
        "--limit", type=int, help=f"first N sentences (cpu default {CPU_LIMIT})"
    )
    sub.add_parser(
        "flags", help="print every flagged cited answer per model (terminal only)"
    )
    rc = sub.add_parser(
        "recheck", help="the app's P-024 check over cached answers (terminal only)"
    )
    rc.add_argument("stems", nargs="+")
    rp = sub.add_parser("report")
    rp.add_argument(
        "--notes", type=Path, help="markdown file appended as the Notes section"
    )
    a = ap.parse_args(argv)
    load_c3tr_system()
    if a.cmd == "plan":
        p = sentences()
        print(f"{p['documents']} open dev documents, {p['cited_total']} distinct cited sentences, sample {len(p['cited'])}, reference set {len(p['ref'])}")  # fmt: skip
        for name, m in MODELS.items():
            print(f"  {name}: {m['gguf']} {'ok' if m['gguf'].exists() else 'MISSING'}")
        return 0
    if a.cmd == "run":
        run_model(
            a.model, a.backend, a.limit or (CPU_LIMIT if a.backend == "cpu" else None)
        )
        return 0
    if a.cmd == "recheck":
        recheck(a.stems)
        return 0
    if a.cmd == "flags":
        show_flags()
        return 0
    print(f"wrote {write_report(a.notes.read_text() if a.notes else '')}")
    return 0


def load_c3tr_system() -> None:
    """The system paragraph, verbatim from the C3TR model card (the downloaded README.md): the
    text of the card's first llama-cli -p "..." from 'You are a highly skilled' to the line end."""
    global C3TR_SYSTEM
    card = OUTSIDE / "hf/c3tr/README.md"
    if card.exists():
        m = re.search(
            r'-p "(You are a highly skilled professional Japanese-English[^\n]*)',
            card.read_text(),
        )
        C3TR_SYSTEM = m.group(1).strip() if m else ""


if __name__ == "__main__":
    sys.exit(main())
