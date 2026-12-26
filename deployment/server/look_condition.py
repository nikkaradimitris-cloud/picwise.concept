"""Products the site shows as new whose own title says they are not: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_condition.py

Prints counts, titles, prices, shops and what the condition column says; never an address or an id.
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
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.product_condition import CONDITION_KEYS, non_new_words_in_text, stated_condition

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    print(f"{len(held.products):,} products, {sum(map(bool, held.non_new)):,} not new")
    loose = re.compile(r"\b(refurb\w*|recondition\w*|renewed|pre[- ]?owned|pre[- ]?loved|second[- ]?hand|used|open[- ]?box|ex[- ]?display|ex[- ]?demo|graded?|b[- ]stock|clearance|returned?|opened|damaged|unboxed)\b", re.I)
    told, other = [], []
    columns, words = Counter(), Counter()
    for product, used in zip(held.products, held.non_new):
        if used:
            continue
        title = str(product.title or "")
        raw = product.raw
        shop = str(extract_merchant_name(raw) or "").strip()
        found = non_new_words_in_text(title)
        if found:
            columns[(shop, stated_condition(raw) or "-")] += 1
            told.append((shop, title, product.price_text, stated_condition(raw)))
            continue
        match = loose.search(title)
        if match:
            words[(match.group(0).lower(), shop)] += 1
            other.append((match.group(0).lower(), shop, title, product.price_text, stated_condition(raw)))
    print(f"\nshown as new, though the site's own words find the title says otherwise: {len(told)}")
    for (shop, column), count in columns.most_common(20):
        print(f"  {count:5} | {shop} | the condition column: {column}")
    for shop, title, price, column in told[:70]:
        print(f"    {price} | {title[:120]} | {shop} | {column}")
    print(f"\nother words that may say it: {len(other)}")
    for (word, shop), count in words.most_common(60):
        print(f"  {count:5} | {word} | {shop}")
    seen = Counter()
    for word, shop, title, price, column in other:
        if seen[(word, shop)] < 3:
            seen[(word, shop)] += 1
            print(f"    {word} | {price} | {title[:110]} | {shop} | {column}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
