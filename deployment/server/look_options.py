"""Do the sizes and colours in stock that the bot reads on shops' own pages reach the cards: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LEDGER_FILE=... look_options.py

How many products of the catalogue carry `shop_options` (`checks_applied.OPTIONS_COLUMN`), per shop; and in the checks'
ledger, how many products have options read, by the night they were read. Counts and shops' names only. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_checks import ledger as L
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    carry, every = Counter(), Counter()
    for product in held.products:
        shop = str(product.raw.get("merchant_name") or product.raw.get("advertiser_name") or "?")
        every[shop] += 1
        carry[shop] += bool(product.raw.get("shop_options"))
    print(f"O|{sum(carry.values())} of {sum(every.values())} products carry their page's options: {[(s, n) for s, n in carry.most_common(12) if n]}")
    book = L.load(Path(os.environ["PICWISE_LEDGER_FILE"]))
    nights, readers, filled = Counter(), Counter(), Counter()
    for product in book.products.values():
        nights[product.options_on or "never"] += 1
        filled[bool(product.options)] += 1
    for name, shop in book.shops.items():
        readers[shop.reader or "-"] += 1
    print(f"O|options read on: {nights.most_common(8)}; products with options {filled[True]}, without {filled[False]}; readers {dict(readers)}")
    variants = Counter()
    for product in held.products:
        shop = str(product.raw.get("merchant_name") or product.raw.get("advertiser_name") or "?")
        if (book.shops.get(shop) or L.Shop()).reader == "shopify":
            variants[shop] += 1
    print(f"O|products of Shopify shops: {sum(variants.values())}, the largest {variants.most_common(12)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
