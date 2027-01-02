"""The price notes a branch's code would write tonight, from the memory of prices copied to GitHub's runner: a read-only look (2/1/2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_notes_written.py ROOT MEMORY.sqlite OUT.json.gz

How many of each form, how many of the price of 30 nights ago, and how long and how large. Counts only.
"""
import gzip
import json
import os
import re
import sqlite3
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
forms = Counter("same, and then" if isinstance(value, int) and value > 100 else "same" if isinstance(value, int) else f"{value[0]}{'' if len(value) in (3, 6) else ' without then'}" for value in notes.values())
print("W|", dict(forms))
with sqlite3.connect(f"file:{memory}?mode=ro", uri=True) as db:
    night = db.execute("SELECT MAX(night) FROM nights").fetchone()[0]
    for what, where in (
        ("seen tonight", "1"),
        ("with no record of a price", "NOT EXISTS (SELECT 1 FROM prices WHERE key = products.key)"),
        ("changed, with one record", "price_changed_on IS NOT NULL AND (SELECT COUNT(*) FROM prices WHERE key = products.key) = 1"),
        ("changed, with no record", "price_changed_on IS NOT NULL AND NOT EXISTS (SELECT 1 FROM prices WHERE key = products.key)"),
        ("changed in the last 30 nights, with one record", f"price_changed_on > date('{night}', '-30 days') AND (SELECT COUNT(*) FROM prices WHERE key = products.key) = 1"),
        ("their own site's price", "EXISTS (SELECT 1 FROM price_sources WHERE key = products.key)"),
    ):
        print("M|", what, db.execute(f"SELECT COUNT(*), COUNT(DISTINCT shop) FROM products WHERE last_seen = ? AND {where}", (night,)).fetchone())

# The records the next night would write for the prices that have none, on a copy, and whether tonight's notes stay as they are.
from contextlib import closing  # noqa: E402
import shutil  # noqa: E402

from picwise_providers import catalogue_memory  # noqa: E402

copy = f"{memory}.copy"
shutil.copyfile(memory, copy)
with closing(sqlite3.connect(copy)) as db, db:
    before = db.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    began = time.perf_counter()
    catalogue_memory._write_prices_without_a_record(db)
    took = time.perf_counter() - began
    after = db.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    print("M|", f"records {before:,} then {after:,}, in {took:.1f} s; still without one:", db.execute("SELECT COUNT(*) FROM products WHERE price_pence IS NOT NULL AND NOT EXISTS (SELECT 1 FROM prices WHERE key = products.key)").fetchone()[0])
price_history.write_price_notes(Path(copy), Path(f"{out}.copy"), prepared_at=when)
again = json.load(gzip.open(f"{out}.copy", "rt", encoding="utf-8"))["notes"]
print("M|", "notes that differ with them:", sum(again.get(key) != value for key, value in notes.items()) + len(again.keys() - notes.keys()))
