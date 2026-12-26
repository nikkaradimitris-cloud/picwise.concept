"""How many products of a prepared catalogue more than one shop sells, by their code (decision 4
of the strategy for Google of 27/11; trial-prepare.yml): for each catalogue given, the products,
the codes sold by two shops or more and the offers of them, and the shops most of those come
from. Counts and shop names only, never a link or an id.

    python3 .github/scripts/count_shared.py LABEL=catalogue.json.gz [LABEL=catalogue.json.gz ...]
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def main(argv: list[str]) -> int:
    from picwise_providers.catalogue_cap import shop_of
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure
    from picwise_providers.product_identity import same_product_key

    for argument in argv:
        label, _, path = argument.partition("=")
        prepared = read_prepared_catalogue_to_measure(Path(path)) if path and Path(path).is_file() else None
        if prepared is None:
            print(f"{label}: no catalogue to read")
            continue
        shops_of: dict[str, set[str]] = defaultdict(set)
        rows: Counter = Counter()
        for product in prepared.products:
            raw = product.raw if isinstance(product.raw, dict) else {}
            code = same_product_key(raw, brand=str(product.brand or ""))
            if code:
                shops_of[code].add(shop_of(product))
                rows[code] += 1
        shared = {code for code, shops in shops_of.items() if len(shops) > 1}
        by_shop: Counter = Counter()
        for code in shared:
            for shop in shops_of[code]:
                by_shop[shop] += 1
        print(f"{label}: {len(prepared.products):,} products; codes sold by two shops or more {len(shared):,}, "
              f"their offers {sum(rows[code] for code in shared):,}; by shop: "
              + ", ".join(f"{shop} {count:,}" for shop, count in by_shop.most_common(12)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
