"""Products shown as new whose description, maker or words may say they are not: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_condition_more.py

Prints counts, titles, prices, shops and the words around "refurbished"; never an address or an id.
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
    from picwise_providers.product_condition import _DECLARED_REFURBISHED_RE, CONDITION_KEYS
    from picwise_providers.search_selection import product_non_new_condition

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    keys = Counter()
    for product in held.products[:3000]:
        keys.update(product.raw.keys())
    print("a row's columns:", ", ".join(f"{key} {count}" for key, count in keys.most_common(60)))
    sheet = re.compile(r"\brefurbished\s*[.:]?\s*yes\b", re.I)
    item = re.compile(r"\bcondition\s*:\s*(?:refurb\w*|recondition\w*|used|pre[- ]?owned|second[- ]?hand|open[- ]?box|renewed|ex[- ]?display|graded?)\b[^.;:]{0,30}", re.I)
    this = re.compile(r"\b(?:this|these|it)\s+(?:is|are)\s+(?:an?\s+)?(?:pre[- ]?owned|refurbished|reconditioned|second[- ]?hand|used)\s+(?:item|product|unit|laptop|phone|console|game|machine|device|piece)s?\b", re.I)
    found = {"sheet": [], "item": [], "this": []}
    for product in held.products:
        raw = product.raw
        shop = str(extract_merchant_name(raw) or "").strip()
        description = str(raw.get("description") or "")
        title = str(product.title or "")
        for name, pattern in (("sheet", sheet), ("item", item), ("this", this)):
            match = pattern.search(description)
            if match:
                text = " ".join(description[max(0, match.start() - 40): match.end() + 40].split())
                found[name].append((shop, bool(product_non_new_condition(product)), product.price_text, title, text))
        if re.match(r"(?:A2C|T1A|Circular Computing)\b", title):
            print("REFURBISHER", product.price_text, title[:90], "| brand", product.brand, "|", " ".join(description.split())[:700])
    for name, rows in found.items():
        print(f"{name}: {len(rows)}, of them known as not new {sum(1 for row in rows if row[1])}")
        for shop, known, price, title, text in rows[:60]:
            print(f"   {'known' if known else 'NEW'} | {price} | {title[:80]} | {shop} | ...{text}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
