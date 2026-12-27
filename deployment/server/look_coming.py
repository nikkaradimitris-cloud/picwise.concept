"""What the shops about to come in are read as, prepared by themselves on GitHub's runner: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_coming.py

Of each shop: its kinds with the most products and some titles of each, then what no kind reads by the shop's own type and
Google's shelf. Titles, prices, words and counts only; never an address or an id.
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
    rows = defaultdict(list)
    for product, kinds, fields in zip(held.products, held.kinds, held.search_fields):
        rows[str(extract_merchant_name(product.raw) or "").strip()].append((product, kinds, product_kind_key(product, fields)))
    print("shops:", ", ".join(f"{shop} {len(found):,}" for shop, found in sorted(rows.items(), key=lambda pair: -len(pair[1]))))
    for shop, found in sorted(rows.items(), key=lambda pair: -len(pair[1])):
        read = [(product, tuple(sorted(kinds)), key) for product, kinds, key in found if any(not kind.startswith("__") for kind in kinds)]
        print(f"\n== {shop}: {len(found):,} products, {len(read):,} read as a kind")
        groups, titles = Counter(), defaultdict(dict)
        for product, kinds, key in read:
            groups[(kinds, key[0], key[1])] += 1
            titles[(kinds, key[0], key[1])].setdefault(f"{str(product.title)[:80]} {product.price_text}", None)
        for group, count in groups.most_common(45):
            print(f"R|{count}|{','.join(group[0])}|{group[1][:70]}|{group[2][-80:]}| " + " ¦ ".join(list(titles[group])[:4]))
        groups, titles = Counter(), defaultdict(dict)
        for product, kinds, key in found:
            if any(not kind.startswith("__") for kind in kinds):
                continue
            group = (key[0], key[1], ",".join(sorted(kinds)) or "none")
            groups[group] += 1
            titles[group].setdefault(f"{str(product.title)[:90]} {product.price_text}", None)
        for group, count in groups.most_common(70):
            many = list(titles[group])
            print(f"T|{count}|{group[2]}|{group[0][:80]}|{group[1][-90:]}| " + " ¦ ".join(many[:: max(1, len(many) // 9)][:10]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
