"""The price notes a branch's code would write tonight, from the memory of prices copied to GitHub's runner: a read-only look (2/1/2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_notes_written.py ROOT MEMORY.sqlite OUT.json.gz

How many of each form, how many of the price of 30 nights ago, and how long and how large. Counts only.
"""
import gzip
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

root, memory, out = sys.argv[1:4]
sys.path[:0] = [root, str(Path(root) / "src")]
from picwise_providers import price_history  # noqa: E402

with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
    head = handle.read(4000)
when = datetime.fromisoformat(re.search(r'"prepared_at": "([^"]+)"', head).group(1))
began = time.perf_counter()
print("W|", price_history.write_price_notes(Path(memory), Path(out), prepared_at=when), f"{time.perf_counter() - began:.1f} s, {Path(out).stat().st_size // 1024} KB")
notes = json.load(gzip.open(out, "rt", encoding="utf-8"))["notes"]
forms = Counter("same, and then" if isinstance(value, int) and value > 1000 else "same" if isinstance(value, int) else f"{value[0]}{'' if len(value) in (3, 6) else ' without then'}" for value in notes.values())
print("W|", dict(forms))
