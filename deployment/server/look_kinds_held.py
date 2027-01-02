"""How many products of some kinds a prepared catalogue holds, by shop and by price: a read-only look (2/1/2027). Counts, shops' names, titles and prices.

    look_kinds_held.py ROOT CATALOGUE.json.gz rug mirror curtains cushion
"""
import gzip
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

root, path, kinds = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
sys.path[:0] = [root, str(Path(root) / "src")]
from picwise_providers import prepared_catalogue  # noqa: E402
from picwise_providers.decision_labels import parse_price_amount  # noqa: E402
from picwise_surface.shop_names import shop_display_name  # noqa: E402

with gzip.open(path, "rt", encoding="ascii") as handle:
    stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
print(f"K|{len(held.products):,} products of {held.shop_count} shops")
for kind in kinds:
    found = [product for product, of_it in zip(held.products, held.kinds) if kind in of_it]
    shops = Counter(shop_display_name(str((product.raw or {}).get("merchant_name") or "")) for product in found)
    prices = sorted(float(parse_price_amount(product.price_text) or 0) for product in found)
    print(f"K|{kind}|{len(found):,}|" + (f"£{prices[0]:.0f} to £{prices[-1]:.0f}, middle £{statistics.median(prices):.0f}|" if prices else "|") + ", ".join(f"{shop} {count}" for shop, count in shops.most_common(9)))
    step = max(1, len(found) // 14)
    for product in found[::step][:14]:
        print(f"P|{kind}|{product.price_text}|{str(product.title)[:100]}|{str(product.category_text or '')[:70]}")
