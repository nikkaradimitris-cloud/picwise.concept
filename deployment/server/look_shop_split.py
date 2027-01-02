"""What some shops show on the live catalogue, by their shelf's first word and by kind: a read-only look (2 January 2027). Counts alone.

    look_shop_split.py ROOT CATALOGUE.json.gz "Homespace Direct" ...
"""
import gzip
import re
import sys
from collections import Counter
from pathlib import Path

root, path, shops = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
sys.path[:0] = [root, str(Path(root) / "src")]
from picwise_providers import prepared_catalogue  # noqa: E402
from picwise_providers.normalization import extract_merchant_name  # noqa: E402
from picwise_surface.shop_names import shop_display_name  # noqa: E402

with gzip.open(path, "rt", encoding="ascii") as handle:
    stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
of = Counter()
tops: dict[str, Counter] = {}
kinds: dict[str, Counter] = {}
for product, of_it in zip(held.products, held.kinds):
    shop = shop_display_name(str(extract_merchant_name(product.raw or {}) or ""))
    of[shop] += 1
    if shop in shops:
        tops.setdefault(shop, Counter())[" > ".join(str(product.category_text or "-").split(" > ")[:2])] += 1
        kinds.setdefault(shop, Counter()).update(kind for kind in of_it if not kind.startswith("__"))
print(f"S|{len(held.products):,} products of {held.shop_count} shops")
for shop in shops:
    print(f"S|{shop}|{of[shop]:,}|" + "; ".join(f"{name} {count}" for name, count in tops.get(shop, Counter()).most_common(14)))
    print(f"S|{shop}|kinds|" + ", ".join(f"{name} {count}" for name, count in kinds.get(shop, Counter()).most_common(30)))
