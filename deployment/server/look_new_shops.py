"""What a shop's products are read as, on the server's catalogue: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_new_shops.py "Lights.co.uk" "My Tool Shed" "Discount Golf Store"

Of each shop: how many, the kinds with the most products and two titles of each, and the titles with no kind. Titles, prices and
counts only; never an address or an id.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(asked: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shops, paged, sources = Counter(), Counter(), Counter()
    rows = defaultdict(list)
    for product, kinds in zip(held.products, held.kinds):
        shop = str(extract_merchant_name(product.raw) or "").strip()
        shops[shop] += 1
        source = str(product.raw.get("price_source") or "")
        if source:
            paged[shop] += 1
            sources[source] += 1
        if shop in asked:
            rows[shop].append((product, sorted(kinds)))
    print(f"{len(held.products):,} products of {len(shops)} shops, prepared {held.prepared_at:%d/%m %H:%M} UTC")
    print("at the page's price:", dict(sources), "|", ", ".join(f"{shop} {count:,} of {shops[shop]:,}" for shop, count in paged.most_common(20)))
    print("shops:", ", ".join(f"{shop} {count:,}" for shop, count in shops.most_common(110)))
    for shop in asked:
        found = rows[shop]
        by_kind = Counter(kind for _product, kinds in found for kind in (kinds or ["(none)"]))
        print(f"\n== {shop}: {len(found):,} products, {by_kind['(none)']:,} with no kind")
        for kind, count in by_kind.most_common(60):
            told = [f"{str(product.title)[:74]} {product.price_text}" for product, kinds in found if (kinds or ["(none)"])[0] == kind][:2]
            print(f"  {count:5} {kind}: " + " ¦ ".join(told))
        none = [product for product, kinds in found if not kinds]
        step = max(1, len(none) // 60)
        for product in none[::step][:60]:
            print(f"     no kind | {str(product.title)[:100]} | {product.price_text} | {str(product.raw.get('product_type') or product.category_text or '')[:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
