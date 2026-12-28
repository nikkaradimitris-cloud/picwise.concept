"""What a shop's "In Stock", "Special Deal", "Pre-Order" and "First 5 Orders" are, by their prices and by what its own page said of
them: a read-only look (28/12/2026). Titles, prices and the checks' words only; never a link or an id. Always exits 0.

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LEDGER_FILE=... look_order_options.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
WORDS = re.compile(r"(?i)\b(in stock|special deal|pre[- ]?order|first \d+ orders?|back[- ]?order|complete set)\b")


def main() -> int:
    from picwise_checks import ledger as L
    from picwise_checks.rows import row_of
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    book = L.load(Path(os.environ["PICWISE_LEDGER_FILE"]))
    families = defaultdict(list)
    shops, said = Counter(), Counter()
    for product in held.products:
        if not WORDS.search(product.title):
            continue
        row = row_of(product)
        checked = book.products.get(row.key)
        shop = row.shop
        shops[shop] += 1
        for word in WORDS.findall(product.title):
            said[(shop, word.lower(), (checked.stock if checked else "unknown") or "-")] += 1
        families[(shop, product.title.split(" - ")[0])].append((product.title.partition(" - ")[2][:70], row.price, checked))
    print("O|", shops.most_common(8))
    for (shop, word, stock), number in sorted(said.items()):
        print(f"O|{shop}|{word}|page says {stock}|{number}")
    for name in list(shops)[:4]:
        entry = book.shops.get(name)
        if entry:
            print("O|", name, "reader", entry.reader, "stock proven", L.stock_proven(entry), "price stands", L.page_price_stands(name, entry), "stock proof", list(entry.stock_proof)[-3:])
    shown = 0
    for (shop, title), rows in sorted(families.items(), key=lambda item: -len(item[1])):
        pre = any(re.search(r"(?i)pre[- ]?order|first \d+", option) for option, _price, _checked in rows)
        if not pre and shown >= 25:
            continue
        shown += 1
        print(f"F|{shop}|{title[:80]}")
        for option, price, checked in rows[:9]:
            print(f"   {option} | £{price} | " + (f"stock {checked.stock or '-'} on {checked.stock_on or '-'}, tie {checked.tie or '-'}, page £{checked.site_price or '-'}, options {str(checked.options)[:120]}" if checked else "not in the ledger"))
    # The same shop's whole choice by one family: every product of it, whatever its option says.
    want = {title for (_shop, title), rows in families.items() if len(rows) >= 2}
    others = Counter()
    for product in held.products:
        head = product.title.split(" - ")[0]
        if head in want and not WORDS.search(product.title):
            others[head] += 1
    print("O| the same heads with other options:", others.most_common(10))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
