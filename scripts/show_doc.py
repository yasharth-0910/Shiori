# ruff: noqa: E501
"""Print a document's Japanese sentences like `eval.silver show`, for any manifest document.

    PYTHONPATH=. uv run python scripts/show_doc.py <doc id or prefix>

`eval.silver show` only finds documents in data/eval/label_set.json (dev and test).
This reads the manifest instead, so train documents work. Same output format: the
header line, then one `id | section | text` line per Japanese sentence. Dev-time only.
"""

import sys

from collector.manifest import read_rows
from eval.silver.prompt import line
from eval.silver.run import ja_sentences


def main(prefix: str) -> int:
    rows = [r for r in read_rows() if r.doc_id.startswith(prefix)]
    if len(rows) != 1:
        print(f"{len(rows)} documents match {prefix}")
        return 1
    row = rows[0]
    print(f"doc {row.doc_id} | doc_type {row.doc_type} | license {row.license_class}")
    for s in ja_sentences(row):
        print(line(s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
