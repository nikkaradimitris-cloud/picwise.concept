"""A feed of many more shops, made from a real one, for the trial at the size of 600 shops.

The owner, 2026-12-05 (16:31 Athens): «Αυτό που θέλω είναι να χωρέσουνε τουλάχιστον 600
καταστήματα». Before the night's preparation is given a feed of 600 shops and more, it is tried on
one of that size on GitHub's runner, never on the server (`.github/workflows/trial-600-shops.yml`):
each row of the real feed written `--copies` times, the first time as it is and every other time as
a row of another shop, with its own ids, codes and links, so that each copy is a shop of its own
selling products of its own (the same titles, prices, shelves and stock: the night's work for a row
is the same, so its time and memory are those of a real row).

    python3 tools/synthetic_feed.py REAL.csv[.gz] OUT.csv.gz --copies 5 [--up-to 20000]
    python3 tools/synthetic_feed.py --count REAL.csv[.gz] [REAL2.csv[.gz]]

`--up-to ROWS` copies only the shops with that many rows or fewer, the larger ones written once:
many shops of the size most shops are, rather than every shop of today's feed, the largest
among them, `--copies` times. `--count` prints, as JSON, how many rows each shop has (by name).

What changes in copy N (N from 1): the shop's name gets " N" and its ids "N" more; a row's ids
"-cN"; a barcode keeps its length and a check digit that holds (`product_identity.gtin_is_valid`
reads it so), two of its digits moved on by N; a part number "-N"; a link the parameter "pwcopy=N". The photos stay
the same. Prints counts only: rows and shops, never a link, an id or a name.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import sys

# The columns a row names its shop by (`normalization._MERCHANT_KEYS`), and the shop's ids.
SHOP_NAMES = ("merchant_name", "merchant", "advertiser_name", "advertiser", "retailer_name", "retailer",
              "store_name", "store")
SHOP_IDS = ("merchant_id", "advertiser_id", "data_feed_id")
ROW_IDS = ("aw_product_id", "id", "merchant_product_id", "sku", "item_group_id")
CODES = ("ean", "gtin", "upc", "isbn", "product_GTIN")
PARTS = ("mpn", "manufacturer_part_number", "model_number")
LINKS = ("aw_deep_link", "merchant_deep_link", "link", "mobile_link", "aw_mobile_link", "aw_deep_link_mobile")


def check_digit(digits: str) -> str:
    """The GS1 check digit of a code's other digits."""
    total = sum(int(digit) * (3 if place % 2 == 0 else 1) for place, digit in enumerate(reversed(digits)))
    return str((10 - total % 10) % 10)


def code_copy(code: str, copy: int) -> str:
    """A barcode of the same length for copy `copy`, its check digit holding; other text marked."""
    text = code.strip()
    if text.isdigit() and len(text) in (8, 12, 13, 14):
        body = text[:-1]
        # Two digits moved on by the copy's number: another code for each copy below 100.
        body = body[:1] + f"{(int(body[1:3]) + copy) % 100:02d}" + body[3:]
        return body + check_digit(body)
    return f"{text}-c{copy}" if text else text


def link_copy(link: str, copy: int) -> str:
    text = link.strip()
    if not text:
        return text
    return text + ("&" if "?" in text else "?") + f"pwcopy={copy}"


def _open_text(path: str, encoding: str) -> io.TextIOWrapper:
    with open(path, "rb") as handle:
        gzipped = handle.read(2) == b"\x1f\x8b"
    binary = gzip.open(path, "rb") if gzipped else open(path, "rb")
    return io.TextIOWrapper(binary, encoding=encoding, newline="")


def _shop(row: list[str], names: list[int]) -> str:
    return next((row[place].strip() for place in names if place < len(row) and row[place].strip()), "")


def count_shops(source: str) -> dict[str, int]:
    """How many rows each shop has in `source`, by its name."""
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            counts: dict[str, int] = {}
            with _open_text(source, encoding) as text:
                reader = csv.reader(text)
                header = next(reader)
                names = [header.index(name) for name in SHOP_NAMES if name in header]
                for row in reader:
                    if row:
                        shop = _shop(row, names)
                        counts[shop] = counts.get(shop, 0) + 1
            return counts
        except UnicodeDecodeError:
            continue
    raise ValueError("the feed is neither UTF-8 nor Latin-1")


def make(source: str, target: str, copies: int, up_to: int | None = None) -> dict[str, int]:
    """Write `target` from `source`, `copies` times each row (only of the shops with `up_to` rows or
    fewer, when given); counts of rows and shops."""
    small = None
    if up_to is not None:
        small = {shop for shop, rows in count_shops(source).items() if rows <= up_to}
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return _make(source, target, copies, encoding, small)
        except UnicodeDecodeError:
            continue
    raise ValueError("the feed is neither UTF-8 nor Latin-1")


def _make(source: str, target: str, copies: int, encoding: str, small: set[str] | None = None) -> dict[str, int]:
    rows_in = rows_out = 0
    shops: set[str] = set()
    with _open_text(source, encoding) as text, gzip.open(target, "wt", encoding="utf-8", newline="", compresslevel=3) as out:
        reader = csv.reader(text)
        header = next(reader)
        writer = csv.writer(out)
        writer.writerow(header)
        where = {name: place for place, name in enumerate(header)}
        names = [where[name] for name in SHOP_NAMES if name in where]
        ids = [where[name] for name in SHOP_IDS if name in where]
        rows = [where[name] for name in ROW_IDS if name in where]
        codes = [where[name] for name in CODES if name in where]
        parts = [where[name] for name in PARTS if name in where]
        links = [where[name] for name in LINKS if name in where]
        width = len(header)
        for row in reader:
            if not row:
                continue
            rows_in += 1
            shop = _shop(row, names)
            for copy in range(copies if small is None or shop in small else 1):
                if copy == 0:
                    writer.writerow(row)
                    shops.add(shop)
                    rows_out += 1
                    continue
                made = list(row) + [""] * (width - len(row)) if len(row) < width else list(row)
                for place in names:
                    if made[place].strip():
                        made[place] = f"{made[place]} {copy}"
                for place in ids:
                    if made[place].strip():
                        made[place] = f"{made[place].strip()}{copy}"
                for place in rows:
                    if made[place].strip():
                        made[place] = f"{made[place].strip()}-c{copy}"
                for place in codes:
                    made[place] = code_copy(made[place], copy)
                for place in parts:
                    if made[place].strip():
                        made[place] = f"{made[place].strip()}-{copy}"
                for place in links:
                    made[place] = link_copy(made[place], copy)
                writer.writerow(made)
                shops.add(f"{shop} {copy}" if shop else "")
                rows_out += 1
    shops.discard("")
    return {"rows_in": rows_in, "rows_out": rows_out, "shops_out": len(shops)}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--count":
        import json

        totals: dict[str, int] = {}
        for source in argv[1:]:
            for shop, rows in count_shops(source).items():
                totals[shop] = totals.get(shop, 0) + rows
        print(json.dumps(totals))
        return 0
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--copies", type=int, required=True)
    parser.add_argument("--up-to", type=int, default=None)
    args = parser.parse_args(argv)
    if args.copies < 1:
        parser.error("--copies is 1 or more")
    counts = make(args.source, args.target, args.copies, args.up_to)
    print(f"synthetic_feed: {counts['rows_in']:,} rows read, {counts['rows_out']:,} written, "
          f"{counts['shops_out']:,} shops (copies {args.copies})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
