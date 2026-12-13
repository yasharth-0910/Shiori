# ruff: noqa: E501
"""Timing smoke run of an installed Shiori on one open document (P-027, .github/workflows/windows_smoke.yml).

Starts the installed app's own llama-server and frozen sidecar the way app/electron/llama.ts and sidecar.ts do
(same flags, key in the environment, sidecar stdin held open), posts one PDF, waits for "done", and prints a JSON
line: machine, model load time, processing time, peak memory, and the Verified / Needs review / Not found counts
from the app's own countStates (app/src/fields.ts, run with node). Timing only: no scoring, no labels, no tuning.

Run with psutil, which is not a project dependency:
    uv run --no-project --with psutil python eval/windows_smoke.py --resources <app resources dir> --models <dir> \
        --doc tests/fixtures/pdf/wakayama_summary.pdf [--fetch-only] [--llama-args "-t 4 -ub 1024"] [--sidecar-source]
--llama-args go after the app's own flags (llama.cpp keeps the last value of a flag). --sidecar-source runs the
sidecar from this checkout with uv instead of the installed frozen one (P-031). Per model call it reports
llama-server's own timings, read from its log (numbers only; the log holds no document text at the default level),
and a hash of the answers, so two runs can be compared without printing any text.
Stdlib and psutil only, so it runs without `uv sync`. The model is downloaded only when missing, from the pinned URL
in app/electron/registry.ts, and its SHA-256 is checked every run. Prints no document text.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import secrets
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import psutil  # pyright: ignore[reportMissingImports]

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "app" / "electron" / "registry.ts"
EXE = ".exe" if sys.platform == "win32" else ""
HOST = "127.0.0.1"


def pinned_model() -> tuple[str, str, str]:
    """(file, url, sha256) of the first registry entry, the app's default model."""
    m = re.search(
        r'file: "([^"]+)".*?url: "([^"]+)",\s*sha256: "([0-9a-f]{64})"',
        REGISTRY.read_text("utf-8"),
        re.S,
    )
    assert m, "no pinned model found in registry.ts"
    return m[1], m[2], m[3]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def ensure_model(models: Path) -> Path:
    name, url, want = pinned_model()
    path = models / name
    if not path.exists():
        models.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        print(f"downloading {name}", flush=True)
        with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as out:
            while b := r.read(1 << 24):
                out.write(b)
        part.replace(path)
    got = sha256(path)
    if got != want:
        path.unlink()  # a wrong file must not be cached
        sys.exit(f"model SHA-256 mismatch: got {got}, want {want}")
    print(f"model SHA-256 ok ({name})", flush=True)
    return path


def free_port() -> int:
    with socket.socket() as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def http(
    url: str, token: str | None = None, body: dict | None = None, timeout: float = 30
) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        url, data=data, headers=headers, method="GET" if body is None else "POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


class Peak(threading.Thread):
    """Highest RSS (bytes) of a process and its children, sampled every 0.5 s.
    shortcut: sampling can miss a spike shorter than 0.5 s; llama-server's RSS counts the mapped model pages it touched."""

    def __init__(self, pid: int) -> None:
        super().__init__(daemon=True)
        self.proc, self.peak, self.stop = psutil.Process(pid), 0, threading.Event()

    def run(self) -> None:
        while not self.stop.wait(0.5):
            try:
                tree = [self.proc, *self.proc.children(recursive=True)]
                self.peak = max(self.peak, sum(p.memory_info().rss for p in tree))
            except psutil.Error:
                pass


def cpu_name() -> str:
    try:
        if sys.platform == "win32":
            cmd = [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Processor).Name",
            ]
        elif sys.platform == "darwin":
            cmd = ["sysctl", "-n", "machdep.cpu.brand_string"]
        else:
            return next(
                ln.split(":", 1)[1].strip()
                for ln in open("/proc/cpuinfo")
                if ln.startswith("model name")
            )
        return subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        ).stdout.strip()
    except Exception:
        return platform.processor()


def app_counts(fields: dict) -> dict:
    """The app's own countStates, so the counts are the ones its Library pill shows."""
    js = "import {countStates} from './app/src/fields.ts'; let s=''; process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(countStates(JSON.parse(s)))))"
    out = subprocess.run(
        [
            "node",
            "--no-warnings",
            "--experimental-strip-types",
            "--input-type=module",
            "-e",
            js,
        ],
        input=json.dumps(fields),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        check=True,
    )
    return json.loads(out.stdout)


TASK = r"task (\d+) \|"
TIMING = {
    "prefill_s": re.compile(
        TASK + r" prompt processing, n_tokens = +\d+, progress = 1\.00, t = +([\d.]+) s"
    ),
    "prompt": re.compile(TASK + r" prompt eval time = +([\d.]+) ms / +(\d+) tokens"),
    "gen": re.compile(TASK + r" +eval time = +([\d.]+) ms / +(\d+) tokens"),
    "end": re.compile(TASK + r" stop processing: n_tokens = (\d+)"),
}


def call_timings(log: str) -> list[dict]:
    """One entry per finished request, in order, from llama-server's own print_timing lines. prompt_ms counts from
    the start of the prompt to the first answer token (so it holds the grammar setup and first sample too); prefill_s is
    when the last prompt batch finished, when the server printed it. prompt_tokens = processed + reused from cache."""
    calls: dict[str, dict] = {}
    for line in log.splitlines():
        for key, rx in TIMING.items():
            if m := rx.search(line):
                c = calls.setdefault(m[1], {"task": int(m[1])})
                if key == "prefill_s":
                    c["prefill_ms"] = round(float(m[2]) * 1000)
                elif key == "prompt":
                    c["prompt_ms"], c["prompt_processed"] = (
                        round(float(m[2])),
                        int(m[3]),
                    )
                elif key == "gen":
                    c["gen_ms"], c["gen_tokens"] = round(float(m[2])), int(m[3])
                elif "gen_tokens" in c:
                    c["prompt_tokens"] = (
                        int(m[2]) - c["gen_tokens"] + 1
                    )  # the slot holds prompt + answer - 1
                    c["reused"] = c["prompt_tokens"] - c["prompt_processed"]
    return [c for c in calls.values() if "prompt_tokens" in c]


def answers_hash(fields: dict) -> tuple[str, dict[str, str]]:
    """sha256 of every field's state, value, normalized value, items, citations and checks (English left out:
    it is filled later and is not an extraction answer), and an 8-character hash per field."""

    def ja_only(v: object) -> object:
        if isinstance(v, dict):
            return {k: ja_only(x) for k, x in v.items() if not k.endswith("_en")}
        return [ja_only(x) for x in v] if isinstance(v, list) else v

    per = {f["field"]: hashlib.sha256(json.dumps(ja_only(f), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8] for f in fields["fields"]}  # fmt: skip
    return hashlib.sha256(json.dumps(per, sort_keys=True).encode()).hexdigest()[
        :16
    ], per


def run(
    resources: Path, model: Path, doc: Path, llama_args: list[str], sidecar_source: bool
) -> dict:
    llama_bin = resources / "llama" / f"llama-server{EXE}"
    sidecar_bin = (
        resources / "sidecar" / f"shiori-sidecar{EXE}"
    )  # sidecarCommand() in app/electron/paths.ts
    version = subprocess.run(
        [llama_bin, "--version"], capture_output=True, text=True, timeout=60
    )
    llama_version = next(
        (
            ln
            for ln in (version.stdout + version.stderr).splitlines()
            if ln.startswith("version")
        ),
        "?",
    )

    port, key = free_port(), secrets.token_hex(32)
    # Same command line as buildArgs() in app/electron/llama.ts; the key goes in the environment, output discarded.
    args = [
        "-m",
        str(model),
        "--host",
        HOST,
        "--port",
        str(port),
        "-c",
        "16384",
        "-np",
        "1",
        "--reasoning",
        "off",
        "--no-webui",
        "-ngl",
        "99",
        *llama_args,
    ]
    log = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    t0 = time.monotonic()
    llama = subprocess.Popen(
        [llama_bin, *args],
        env={**os.environ, "LLAMA_API_KEY": key},
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    llama_peak = Peak(llama.pid)
    llama_peak.start()
    sidecar = None
    try:
        while True:  # llama.ts waits up to 600 s
            assert llama.poll() is None, "llama_exited_while_loading"
            assert time.monotonic() - t0 < 600, "llama_not_ready"
            try:
                urllib.request.urlopen(f"http://{HOST}:{port}/health", timeout=2)
                break
            except OSError:
                time.sleep(1)
        load_s = time.monotonic() - t0

        # sidecar.ts: --llama-url in argv, the key in SHIORI_LLAMA_KEY, stdin a pipe held open.
        env = {
            k: v
            for k, v in os.environ.items()
            if not re.match(r"^(OTEL_|FASTAPI_OTEL_AUTO_CONFIGURE$)", k, re.I)
        }
        cmd = (
            ["uv", "run", "--frozen", "python", "-m", "sidecar"]
            if sidecar_source
            else [sidecar_bin]
        )
        env.pop(
            "VIRTUAL_ENV", None
        )  # this script's own uv env must not stand in for the project's
        sidecar = subprocess.Popen(
            [*cmd, "--llama-url", f"http://{HOST}:{port}"],
            env={**env, "SHIORI_LLAMA_KEY": key},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            cwd=ROOT,
        )
        sidecar_peak = Peak(sidecar.pid)
        sidecar_peak.start()
        assert sidecar.stdout
        hello = json.loads(sidecar.stdout.readline())
        base, token = f"http://{HOST}:{hello['port']}", hello["token"]

        t1 = time.monotonic()
        doc_id = http(f"{base}/documents", token, {"path": str(doc.resolve())})[
            "doc_id"
        ]
        while True:
            s = http(f"{base}/documents/{doc_id}/status?since=999999", token)
            if s["stage"] in ("done", "failed", "cancelled"):
                break
            assert time.monotonic() - t1 < 4 * 3600, "processing over 4 h"
            time.sleep(
                0.25
            )  # short, so no translation call can finish between "done" and reading the log
        total_s = time.monotonic() - t1
        log.flush()
        log.seek(0)
        calls = call_timings(
            log.read()
        )  # read at "done": the translation queue comes after and is not counted
        assert s["stage"] == "done", f"stage {s['stage']}, error {s['error']}"
        # field names of the "reading" events, in call order (their sentence text is never kept)
        asked = [e["field"] for e in http(f"{base}/documents/{doc_id}/status?since=0", token)["events"] if e["kind"] == "reading"]  # fmt: skip
        fields = http(f"{base}/documents/{doc_id}/fields", token)
        llama_peak.stop.set()
        sidecar_peak.stop.set()
    finally:
        if sidecar:
            assert sidecar.stdin
            sidecar.stdin.close()  # the sidecar quits on stdin EOF, as when the app quits
            try:
                sidecar.wait(30)
            except subprocess.TimeoutExpired:
                sidecar.kill()
        llama.terminate()
        llama.wait(30)
        log.close()

    # One call per asked list field, then the scalar call. Any other count means a retry: kinds are left unknown.
    kinds = asked + ["scalars"] if len(calls) == len(asked) + 1 else asked if len(calls) == len(asked) else ["?"] * len(calls)  # fmt: skip
    for c, k in zip(calls, kinds, strict=True):
        c["kind"] = k
    split = {
        g: {k: sum(c[k] for c in calls if g == "all" or (c["kind"] == "scalars") == (g == "scalars")) for k in ("prompt_tokens", "reused", "prompt_ms", "gen_tokens", "gen_ms")}
        for g in ("lists", "scalars", "all")
    }  # fmt: skip
    digest, per_field = answers_hash(fields)

    gib = 1024**3
    return {
        "os": platform.platform(),
        "cpu": cpu_name(),
        "cpu_logical": psutil.cpu_count(),
        "cpu_physical": psutil.cpu_count(logical=False),
        "ram_gib": round(psutil.virtual_memory().total / gib, 1),
        "llama_server": llama_version,
        "llama_args": llama_args,
        "sidecar": "source" if sidecar_source else "installed",
        "model": model.name,
        "doc": doc.name,
        "doc_type": s["doc_type"],
        "pages": s["pages"],
        "sentences": s["sentences"],
        "model_load_s": round(load_s, 1),
        "processing_s": round(total_s, 1),
        "stage_s": s["seconds"],
        "peak_llama_gib": round(llama_peak.peak / gib, 2),
        "peak_sidecar_gib": round(sidecar_peak.peak / gib, 2),
        "counts": app_counts(fields),
        "answers_sha256": digest,
        "field_hashes": per_field,
        "time_split": split,
        "calls": calls,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--resources", type=Path, help="the installed app's resources folder"
    )
    ap.add_argument(
        "--models",
        type=Path,
        required=True,
        help="folder holding (or to hold) the pinned model",
    )
    ap.add_argument(
        "--doc",
        type=Path,
        default=ROOT / "tests" / "fixtures" / "pdf" / "wakayama_summary.pdf",
    )
    ap.add_argument("--out", type=Path)
    ap.add_argument(
        "--llama-args",
        default="",
        help="extra llama-server flags, after the app's own (P-031)",
    )
    ap.add_argument(
        "--sidecar-source",
        action="store_true",
        help="run the sidecar from this checkout with uv",
    )
    ap.add_argument(
        "--fetch-only",
        action="store_true",
        help="download and check the model, then stop",
    )
    a = ap.parse_args()
    model = ensure_model(a.models)
    if a.fetch_only:
        return
    assert a.resources, "--resources is required"
    result = run(a.resources, model, a.doc, shlex.split(a.llama_args), a.sidecar_source)
    print(json.dumps(result, indent=1))
    if a.out:
        a.out.write_text(json.dumps(result, indent=1), "utf-8")


if __name__ == "__main__":
    main()
