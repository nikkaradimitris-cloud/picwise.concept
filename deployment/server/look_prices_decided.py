"""What the next recording will decide of prices, on the server's own ledger: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LEDGER_FILE=... look_prices_decided.py

The checks' decisions (`picwise_checks.ledger.decisions`) of the last night, worked out with this branch's code: whose
page's price stands, on how many products, how far from the feed's, and how long it takes. The rows are the shown ones,
each at its feed's price (the reading's own, where the card already shows the page's). Counts, prices and shops' names
only. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_checks import ledger as L
    from picwise_checks.rows import row_of
    from picwise_providers import prepared_catalogue
    from picwise_providers.eligibility import LEFT_OUT_SHOPS, shop_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    book = L.load(Path(os.environ["PICWISE_LEDGER_FILE"]))
    night = date.fromisoformat(book.nights[-1]["night"])
    rows, sources, left = {}, Counter(), Counter()
    for product in held.products:
        if shop_key(product.raw) in LEFT_OUT_SHOPS:
            left[shop_key(product.raw)] += 1
            continue
        row = row_of(product)
        if product.raw.get("price_source") == "shop site":
            sources[row.shop] += 1
            known = book.products.get(row.key)
            # Shown at its page's price before the feed's was kept beside it: the feed's from the night's reading.
            if known is not None and known.feed_price:
                row = dataclasses.replace(row, price=float(known.feed_price))
        rows[row.key] = row
    print(f"the night of {night}: {len(rows)} rows shown, {dict(left)} left out; shown at the page's price today: {dict(sources)}")
    began = time.monotonic()
    made = L.decisions(book, night, rows, shown=rows.keys(), pass_nights=L.PASS_NIGHTS_DAY, passed_over=5000)
    print(f"decided in {time.monotonic() - began:.1f} s: {len(made['prices'])} at the page's price, {len(made['cut'])} cut, {sum(1 for _ in made['wait'])} waiting")
    by_shop, ratios, examples = Counter(), defaultdict(Counter), defaultdict(list)
    for key, (price, _on) in made["prices"].items():
        row = rows[key]
        by_shop[row.shop] += 1
        ratios[row.shop][round(float(price) / row.price, 2)] += 1
        if len(examples[row.shop]) < 4:
            examples[row.shop].append(f"£{row.price:,.2f} -> £{float(price):,.2f}")
    every = Counter(row.shop for row in rows.values())
    for shop, many in by_shop.most_common():
        kept = book.shops[shop]
        why = "agrees" if L.brakes.reader_proven((tied, same) for _n, tied, same in kept.proof) else "VAT" if L.brakes.feed_leaves_vat_out(kept.ratios) else "by hand"
        print(f"D|{shop}|{many} of {every[shop]}|{why}|{ratios[shop].most_common(4)}|{examples[shop]}")
    print("by hand, with nothing to change: " + ", ".join(name for name in L.PAGE_PRICE_STANDS if not any(L.shop_name_key(name) == L.shop_name_key(shop) for shop in by_shop)))
    vat = [shop for shop, kept in book.shops.items() if L.brakes.feed_leaves_vat_out(kept.ratios)]
    print(f"feeds that leave the VAT out: {vat}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
