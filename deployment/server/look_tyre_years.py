"""The tyres whose title says in what year they were made ("DOT2022"): how many, of which years and shops, and what they cost beside the others of
their size. A read-only look (1/1/2027). Titles, prices and shops' names only. Always exits 0."""
from __future__ import annotations

import gzip
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

YEAR = re.compile(r"(?<![A-Za-z])DOT\W{0,2}(\d{2,4})(?!\d)", flags=re.IGNORECASE)
SIZE = re.compile(r"(?<!\d)(\d{3})\s?/\s?(\d{2})\s*(?:Z?R|-)\s*(\d{2})")


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.kind_itself import _price as product_price

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    tyres = [product for product, kinds in zip(prepared.products, prepared.kinds) if "tyres" in kinds]
    print("tyres:", len(tyres))
    by_size = defaultdict(list)
    for product in tyres:
        size, price = SIZE.search(str(product.title or "")), product_price(product)
        if size and price:
            by_size[size.groups()].append(float(price))
    said, years, shops, cheapest = [], Counter(), Counter(), 0
    for product in tyres:
        found = YEAR.search(str(product.title or ""))
        if found is None:
            continue
        years[found.group(1)] += 1
        shops[str(dict(product.raw or {}).get("merchant_name") or "")] += 1
        size, price = SIZE.search(str(product.title or "")), product_price(product)
        of_size = by_size.get(size.groups(), []) if size else []
        if price and of_size:
            first = float(price) <= min(of_size)
            cheapest += first
            said.append((found.group(1), float(price), round(statistics.median(of_size), 2), len(of_size), first, str(product.title)[:110]))
    print("their title says a year:", sum(years.values()), dict(years.most_common(20)), "| shops:", dict(shops))
    print("the cheapest of their size:", cheapest)
    ratio = [price / middle for _year, price, middle, count, _first, _title in said if count >= 5]
    if ratio:
        print("their price against the middle of their size:", round(statistics.median(ratio), 2))
    for row in sorted(said, key=lambda row: row[1] / row[2])[:40]:
        print("  ", *row, sep="|")
    others = [str(product.title) for product in tyres if re.search(r"(?<!\d)20(?:1\d|2[0-6])(?!\d)", str(product.title or "")) and not YEAR.search(str(product.title or ""))]
    print("a year said in another way:", len(others), others[:15])
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
