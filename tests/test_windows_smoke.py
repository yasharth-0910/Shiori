# ruff: noqa: E501
"""eval/windows_smoke.py: llama-server timing lines and the answer hash (P-031). Invented log lines and fields."""

import importlib.util
import sys
import types
from pathlib import Path

sys.modules.setdefault(
    "psutil", types.ModuleType("psutil")
)  # not a project dependency; unused by these functions
_spec = importlib.util.spec_from_file_location(
    "windows_smoke", Path(__file__).parent.parent / "eval" / "windows_smoke.py"
)
assert _spec and _spec.loader
ws = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ws)

LOG = """\
0.04.254.807 I slot launch_slot_: id  0 | task 0 | processing task, is_child = 0
0.07.901.423 I slot print_timing: id  0 | task 0 | prompt processing, n_tokens =   1132, progress = 1.00, t =   3.65 s / 310.43 tokens per second
0.28.850.944 I slot print_timing: id  0 | task 0 | prompt eval time =    6617.10 ms /  1136 tokens (    5.82 ms per token,   171.68 tokens per second)
0.28.850.949 I slot print_timing: id  0 | task 0 |        eval time =   17979.00 ms /   313 tokens (   57.63 ms per token,    17.35 tokens per second)
0.28.851.381 I slot      release: id  0 | task 0 | stop processing: n_tokens = 1448, truncated = 0
0.42.427.544 I slot print_timing: id  0 | task 317 | prompt eval time =    4819.14 ms /   781 tokens (    6.17 ms per token,   162.06 tokens per second)
0.42.427.552 I slot print_timing: id  0 | task 317 |        eval time =    8719.01 ms /   145 tokens (   60.55 ms per token,    16.52 tokens per second)
0.42.428.853 I slot      release: id  0 | task 317 | stop processing: n_tokens = 995, truncated = 0
0.43.000.000 I slot print_timing: id  0 | task 465 | prompt eval time =    1000.00 ms /   100 tokens (unfinished: no release line)
"""


def test_call_timings_reads_each_finished_request() -> None:
    a, b = ws.call_timings(LOG)  # task 465 has not finished, so it is left out
    assert a == {"task": 0, "prefill_ms": 3650, "prompt_ms": 6617, "prompt_processed": 1136, "gen_ms": 17979, "gen_tokens": 313, "prompt_tokens": 1136, "reused": 0}  # fmt: skip
    assert (b["prompt_tokens"], b["reused"], b["gen_tokens"]) == (851, 70, 145)
    assert "prefill_ms" not in b  # a short prompt prints no progress line


def test_answers_hash_ignores_english_only() -> None:
    f = {"fields": [{"field": "title", "value_ja": "件名", "value_en": None, "items": [{"name_ja": "x", "name_en": None}]}]}  # fmt: skip
    g = {"fields": [{"field": "title", "value_ja": "件名", "value_en": "Title", "items": [{"name_ja": "x", "name_en": "X"}]}]}  # fmt: skip
    h = {"fields": [{"field": "title", "value_ja": "件名2", "value_en": None, "items": [{"name_ja": "x", "name_en": None}]}]}  # fmt: skip
    assert ws.answers_hash(f) == ws.answers_hash(g)
    assert ws.answers_hash(f)[0] != ws.answers_hash(h)[0]
