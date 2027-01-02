"""The price notes as a code's own cards would read them, one line a product, from the memory of prices copied to GitHub's runner: a read-only
look (2/1/2027), to hold a branch's against the site's.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_notes_read.py ROOT MEMORY.sqlite OUT.json.gz LINES.txt

The lines stay on the runner; the log gets how many of each kind.
"""
import gzip
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

root, memory, out, lines = sys.argv[1:5]
sys.path[:0] = [root, str(Path(root) / "src")]
from picwise_providers import price_history  # noqa: E402

with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
    head = handle.read(4000)
when = datetime.fromisoformat(re.search(r'"prepared_at": "([^"]+)"', head).group(1))
price_history.write_price_notes(Path(memory), Path(out), prepared_at=when)
keys = sorted(json.load(gzip.open(out, "rt", encoding="utf-8"))["notes"])
notes = price_history.read_price_notes(Path(out))
kinds = Counter()
with open(lines, "w", encoding="utf-8") as handle:
    for key in keys:
        shop, _, product_id = key.partition("\x1f")
        note = notes.note(shop, product_id, currency="GBP")
        kinds[None if note is None else note.kind] += 1
        said = None if note is None else (note.kind, str(note.night), note.currency, note.change_pence, str(note.since), note.nights,
                                          [(str(run.start), str(run.end), run.nights, run.pence, run.currency) for run in note.runs])
        handle.write(json.dumps([key, said]) + "\n")
print("R|", len(keys), dict(kinds))
