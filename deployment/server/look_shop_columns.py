"""A look at what a shop's rows carry, column by column, in the feed's copies on the server: read-only.

The general manager's order, step 1 (`docs/PICWISE_DAILY_WORK.md`): a shop that pays comes in by
itself. The Happy Puzzle Company, joined at Awin, is named each night by the joined shops' list, yet
none of its products arrives: its rows carry no words in the four columns a product's category is read
from (`merchant_product_category_path`, `category_name`, `merchant_category`, `product_type`; the trial
of 25/12, run 51792522224), and the contract asks of every card "a product type or category"
(`docs/PICWISE_DECISION_CONTRACT.md`). Before anything is proposed, this look says whether any other
column of its rows carries such words (a shelf, a type, keywords), so that a column the code does not
read yet is told apart from a shop that files nothing.

For each shop named on the command line, from every copy of the feed the preparation downloaded
(`/srv/picwise/shared/cache/picwise_awin_feed_*.bin`, read row by row): its rows; for each column, how
many rows fill it; and for the columns that could name a kind (`WORDY`), the commonest values, cut to
`CUT` characters. Never a link, an address, a price's history or an id: columns of those (`NEVER`) are
counted, never shown. Changes nothing.

    ssh picwise 'sudo systemd-run ... /usr/bin/python3 - "The Happy Puzzle Company"' < look_shop_columns.py
"""
from __future__ import annotations

import csv
import glob
import gzip
import io
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

CACHE_DIR = "/srv/picwise/shared/cache"
_GZIP_MAGIC = b"\x1f\x8b"
# A column whose words could say what a product is: shown by its commonest values.
WORDY = re.compile(
    r"categor|type|keyword|custom_\d|fashion:|suitable|department|aisle|shelf|range|collection|tag|genre|"
    r"short_description|specifications|product_model|condition|brand",
    re.IGNORECASE,
)
# Never shown, only counted: links, addresses, ids, prices.
NEVER = re.compile(r"link|url|image|thumb|_id$|^id$|ean|gtin|upc|isbn|mpn|price|cost|sku|deep", re.IGNORECASE)
CUT = 60
SHOWN = 8


def copies(cache_dir: str = CACHE_DIR) -> list[str]:
    return sorted(glob.glob(os.path.join(cache_dir, "picwise_awin_feed_*.bin")), key=os.path.getmtime, reverse=True)


def _rows(path: str):
    with open(path, "rb") as probe:
        gzipped = probe.read(2) == _GZIP_MAGIC
    binary = gzip.open(path, "rb") if gzipped else open(path, "rb")
    with io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace", newline="") as text:
        reader = csv.reader(text)
        header = [name.strip() for name in next(reader, None) or []]
        yield header
        for row in reader:
            yield row


def _clean(value: str) -> str:
    words = " ".join(str(value or "").split())
    if re.search(r"https?:|www\.|\.(?:com|co\.uk|net|org)\b|@", words, re.IGNORECASE):
        return "(an address)"
    return words if len(words) <= CUT else words[: CUT - 1] + "…"


def look(shops: list[str], paths: list[str]) -> list[str]:
    wanted = {" ".join(name.split()).casefold(): name for name in shops}
    lines: list[str] = []
    for path in paths:
        rows = _rows(path)
        header = next(rows, [])
        lower = [name.lower() for name in header]
        name_at = next((lower.index(name) for name in ("merchant_name", "advertiser_name") if name in lower), None)
        if name_at is None:
            lines.append(f"a copy of {len(header)} columns: no shop's name column")
            continue
        filled: dict[str, Counter] = {name: Counter() for name in wanted}
        values: dict[str, dict[int, Counter]] = {name: {} for name in wanted}
        count: Counter = Counter()
        for row in rows:
            shop = " ".join((row[name_at] if name_at < len(row) else "").split()).casefold()
            if shop not in wanted:
                continue
            count[shop] += 1
            for at, value in enumerate(row[: len(header)]):
                if not str(value or "").strip():
                    continue
                filled[shop][at] += 1
                column = header[at]
                if WORDY.search(column) and not NEVER.search(column):
                    values[shop].setdefault(at, Counter())[_clean(value)] += 1
        written = datetime.fromtimestamp(os.path.getmtime(path), timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines.append(f"a copy of {len(header)} columns, written {written}")
        for shop, name in wanted.items():
            if not count[shop]:
                lines.append(f"  {name}: no rows in this copy")
                continue
            lines.append(f"  {name}: {count[shop]:,} rows")
            for at, number in sorted(filled[shop].items(), key=lambda item: (-item[1], header[item[0]])):
                column = header[at]
                line = f"    {column}: {number:,}"
                if at in values[shop]:
                    common = values[shop][at].most_common(SHOWN)
                    line += f" ({len(values[shop][at]):,} different) " + " | ".join(f"{value} ×{times}" for value, times in common)
                lines.append(line)
            empty = [header[at] for at in range(len(header)) if at not in filled[shop]]
            lines.append(f"    empty on every row: {len(empty)} columns" + (": " + ", ".join(empty[:60]) if empty else ""))
    return lines


def main(argv: list[str]) -> int:
    shops = [name for name in argv if name.strip()] or ["The Happy Puzzle Company"]
    paths = copies()
    if not paths:
        print("no copy of the feed on the server")
        return 0
    for line in look(shops, paths):
        print(line, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
