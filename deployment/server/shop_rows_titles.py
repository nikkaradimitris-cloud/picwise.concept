"""A shop's rows, as the AI's shelves would read them, from the feed's copies on the server: read-only.

For the trial of The Happy Puzzle Company (the general manager's order, step 1; `.github/scripts/trial_titles_lines.py`):
its rows carry only a title, prices and links (look 52190693275), so the only line of Google's taxonomy it could have is
the one the AI names from its title. Prints, one JSON object a line, each row's title, price and currency, and nothing
else: no link, no address, no id. The workflow keeps the lines in a file on its runner and prints only their count.

    ssh picwise 'sudo systemd-run ... /usr/bin/python3 - "The Happy Puzzle Company"' < shop_rows_titles.py > rows.jsonl
"""
import csv
import glob
import gzip
import io
import json
import os
import sys

CACHE_DIR = "/srv/picwise/shared/cache"


def rows_of(shop: str, cache_dir: str = CACHE_DIR):
    wanted = " ".join(shop.split()).casefold()
    for path in sorted(glob.glob(os.path.join(cache_dir, "picwise_awin_feed_*.bin")), key=os.path.getmtime, reverse=True):
        with open(path, "rb") as probe:
            gzipped = probe.read(2) == b"\x1f\x8b"
        binary = gzip.open(path, "rb") if gzipped else open(path, "rb")
        found = False
        with io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace", newline="") as text:
            reader = csv.reader(text)
            header = [name.strip().lower() for name in next(reader, None) or []]
            at = {name: header.index(name) for name in ("merchant_name", "product_name", "search_price", "currency") if name in header}
            if "merchant_name" not in at or "product_name" not in at:
                continue
            for row in reader:
                if " ".join((row[at["merchant_name"]] if at["merchant_name"] < len(row) else "").split()).casefold() != wanted:
                    continue
                found = True
                pick = lambda name: (row[at[name]] if name in at and at[name] < len(row) else "").strip()
                yield {"t": " ".join(pick("product_name").split()), "p": pick("search_price"), "c": pick("currency")}
        if found:
            return


def main(argv):
    shop = " ".join(argv) or "The Happy Puzzle Company"
    for row in rows_of(shop):
        print(json.dumps(row, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
