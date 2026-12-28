# ruff: noqa: E501
"""uv run python -m sidecar [--llama-url http://127.0.0.1:8792]

Starts the server on 127.0.0.1 and a random free port with a random session token, and
prints one JSON line on stdout: {"port": 51234, "token": "..."}. Without --llama-url
only the rules extractor runs. Logs go to stderr.
"""

import argparse
import json
import logging
import os
import secrets
import signal
import sys
import threading
from urllib.parse import urlparse

import uvicorn
from shiori_core import translate as tr
from shiori_core.extract import llm, rules
from shiori_core.fields import BY_ID

from sidecar.server import (
    HOST,
    SHOWN_CHARS,
    bind_loopback,
    check_cancel,
    create_app,
    emit_answer,
    emit_event,
    note_reason,
    report,
)


def watch_stdin(stop) -> None:
    # raw fd read: a thread blocked in sys.stdin.buffer.read aborts the interpreter at exit
    while os.read(0, 4096):
        pass
    stop()


def extract_with_progress(client: llm.Client, doc_type: str, ss) -> dict:
    """llm.extract_lists, reporting "<field> (n of m)" before each model call, and for the live
    screen (D-90): a "reading" event with the sentences the model is given, the first time a field
    is asked; an answer card as soon as that field is done (`on_field`); a "none" event for a
    field that was read and gave no answer. Stops before a model call when the user cancelled."""
    fields = [f for f in llm.LIST_FIELDS if doc_type in BY_ID[f].applies_to]
    ja = [s for s in ss if s.language == "ja"]
    read: list[str] = []  # fields announced, in order
    answered: set[str] = set()
    stats: list[llm.CallStat] = []
    why = lambda f: next((s.outcome for s in stats if s.field == f), None)  # noqa: E731  why a call gave nothing (P-052)

    def settle() -> (
        None
    ):  # the group before this one is over: say so if it gave nothing
        for f in read:
            if f not in answered:
                answered.add(f)
                emit_event("none", field=f, reason=why(f))

    def got(x) -> None:
        answered.add(x.field)
        emit_answer(x)

    def complete(system: str, user: str, schema: dict, max_out: int) -> str:
        check_cancel()
        f = user.split("Field: ", 1)[1].split("\n", 1)[0]
        if f in fields:
            report(f"{f} ({fields.index(f) + 1} of {len(fields)})")
            if f not in read:  # the retry asks again; the same sentences are not news
                settle()
                read.append(f)
                cand = llm.retrieve(
                    f, ja
                )  # the same call extract_lists made for this prompt
                emit_event(
                    "reading", field=f, count=len(cand),
                    sentences=[{"page": s.page, "section": " > ".join(s.section_titles[:2]), "text": s.text_orig[:SHOWN_CHARS]} for s in cand],
                )  # fmt: skip
        return client.complete(system, user, schema, max_out)

    out = llm.extract_lists(doc_type, ss, complete, stats, on_field=got)
    settle()
    for (
        f
    ) in fields:  # an empty answer keeps its reason: a failed call is not "not found"
        if f not in out and (r := why(f)):
            note_reason(f, r)
    # Scalar fields the rules left not found: one more grouped call (D-95). Answers only fill gaps.
    if not os.environ.get("SHIORI_NO_SCALARS"):  # dev switch, for before/after checks
        have = set(rules.extract(doc_type, ss))
        report("Other fields")
        out |= llm.extract_scalars(doc_type, ss, complete, have, stats, on_field=got)
        for st in stats:
            if st.field == "scalars" and st.outcome in llm.UNFINISHED:
                for f in st.asked:
                    if f not in out:
                        note_reason(f, st.outcome)
    return out


def redo_one(client: llm.Client, field: str, doc_type: str, ss, have: set[str]):
    """One model call again, for the app's Retry (P-052): a list field's own call, or the grouped scalar call
    for a scalar field. Returns (fields the call covered, its answers, why the others have none)."""
    stats: list[llm.CallStat] = []
    if field in llm.LIST_FIELDS:
        got = llm.extract_lists(doc_type, ss, client.complete, stats, only=[field])
        why = {s.field: s.outcome for s in stats if s.outcome and s.field not in got}
        return [field], got, why
    got = llm.extract_scalars(doc_type, ss, client.complete, have, stats)
    st = stats[0] if stats else None
    asked = st.asked if st else [field]
    why = (
        {f: st.outcome for f in asked if f not in got}
        if st and st.outcome in llm.UNFINISHED
        else {}
    )
    return asked, got, why


def main() -> None:
    ap = argparse.ArgumentParser(prog="sidecar")
    ap.add_argument(
        "--llama-url", help="llama-server on 127.0.0.1, e.g. http://127.0.0.1:8792"
    )
    a = ap.parse_args()
    lists = translator = abort = redo = None
    if a.llama_url:
        u = urlparse(a.llama_url)
        if u.scheme != "http" or u.hostname != HOST or u.port is None:
            sys.exit(f"--llama-url must be http://{HOST}:<port>")
        # The key comes from the environment, not argv (argv shows in `ps`).
        client = llm.Client(u.port, api_key=os.environ.get("SHIORI_LLAMA_KEY") or None)
        abort = client.abort
        lists = lambda doc_type, ss: extract_with_progress(client, doc_type, ss)  # noqa: E731
        redo = lambda *args: redo_one(client, *args)  # noqa: E731
        translator = lambda text, abbrs, names: tr.translate(client, text, abbrs, names)  # noqa: E731
    logging.basicConfig(
        level=logging.INFO, stream=sys.stderr, format="%(asctime)s %(message)s"
    )
    token = secrets.token_urlsafe(32)
    sock = bind_loopback()
    print(json.dumps({"port": sock.getsockname()[1], "token": token}), flush=True)
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(token, lists, translator=translator, abort=abort, redo=redo),
            log_level="warning",
            access_log=False,
        )
    )

    def stop(
        *_: object,
    ) -> None:  # Ctrl+C or terminate: leave the serve loop, no traceback
        server.should_exit = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    if (
        not sys.stdin.isatty()
    ):  # the app holds our stdin open; when it quits or dies, so do we
        threading.Thread(target=watch_stdin, args=(stop,), daemon=True).start()
    server.run(sockets=[sock])


if __name__ == "__main__":
    main()
