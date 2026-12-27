"""The types and shelves of the products no kind reads, by shop: a read-only look for new kinds (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_types.py

Of each shop: the shop's own word for the product (its type), the line of Google's tree it stands under, how many, and some
titles. Titles, words and counts only; never an address or an id.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shown = {name: int(many) for name, many in (part.rsplit("=", 1) for part in os.environ["PICWISE_LOOK_SHOPS"].split(";") if part)}
    groups, samples = defaultdict(Counter), defaultdict(lambda: defaultdict(dict))
    for product, kinds, fields in zip(held.products, held.kinds, held.search_fields):
        shop = str(extract_merchant_name(product.raw) or "").strip()
        if shop not in shown or any(not kind.startswith("__") for kind in kinds):
            continue
        product_type, category, title = product_kind_key(product, fields)
        key = (product_type, category, "doubt" if "__uncertain_kind__" in kinds else "none")
        groups[shop][key] += 1
        samples[shop][key].setdefault(title[:95], None)
    for shop, many in shown.items():
        print(f"\n== {shop}: {sum(groups[shop].values())} products, {len(groups[shop])} groups")
        for key, count in groups[shop].most_common(70):
            product_type, category, how = key
            print(f"T|{count}|{how}|{product_type[:90]}|{category[-110:]}")
            print("   " + " ¦ ".join(list(samples[shop][key])[:many]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
