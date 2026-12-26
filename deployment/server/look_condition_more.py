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
    columns = Counter()
    declared, prose, makers = [], Counter(), Counter()
    words = re.compile(r"refurb\w*|recondition\w*|renewed|pre[- ]?owned|second[- ]hand|ex[- ]lease|remanufactured|open box|used condition|previously used", re.I)
    around = []
    for product in held.products:
        raw = product.raw
        shop = str(extract_merchant_name(raw) or "").strip()
        value = next((" ".join(str(raw.get(key) or "").split()) for key in CONDITION_KEYS if raw.get(key)), "")
        columns[(value.lower() or "(silent)")] += 1
        if product_non_new_condition(product):
            continue
        description = str(raw.get("description") or raw.get("product_short_description") or "")
        title = str(product.title or "")
        if _DECLARED_REFURBISHED_RE.search(description):
            declared.append((shop, value, product.price_text, title))
        else:
            match = words.search(description)
            if match:
                prose[(match.group(0).lower(), shop)] += 1
                if sum(1 for row in around if row[0] == shop and row[1] == match.group(0).lower()) < 3:
                    around.append((shop, match.group(0).lower(), title[:60], " ".join(description[max(0, match.start() - 70): match.end() + 70].split())))
        if re.match(r"(?:A2C|T1A|Circular Computing|CIRCULAR|Refurb)\b", title) or re.search(r"\b(?:A2C|T1A|Circular Computing)\b", str(product.brand or "")):
            makers[(shop, title[:80], product.price_text, value)] += 1
    print("the condition columns:", columns.most_common(12))
    print(f"\ndeclared refurbished in the description, shown as new: {len(declared)}")
    for shop, value, price, title in declared[:60]:
        print(f"   {price} | {title[:110]} | {shop} | {value}")
    print(f"\nmade by a refurbisher, by its name: {sum(makers.values())}")
    for (shop, title, price, value), _count in list(makers.items())[:40]:
        print(f"   {price} | {title} | {shop} | {value}")
    print(f"\nthe words in other descriptions: {sum(prose.values())}")
    for (word, shop), count in prose.most_common(30):
        print(f"   {count:5} | {word} | {shop}")
    for shop, word, title, text in around[:40]:
        print(f"   {shop} | {title} | ...{text}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
