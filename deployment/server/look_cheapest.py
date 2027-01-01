"""The cheapest cards of every open page of a plain kind, or of every page: read-only; titles and prices alone, no shop, no link (1 January 2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_cheapest.py [all]
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_search import resolve_live_search
    from picwise_surface.category_pages import open_pages

    began, asked = time.monotonic(), 0
    for page in open_pages():
        reading = understand_product_query(page.query) if page.query else None
        if reading is None or not reading.concept_id or (sys.argv[1:] != ["all"] and (reading.filters or reading.specs)):
            continue
        found = resolve_live_search(page.query)
        chosen = str(found.provider_feed_recommended_product_id or "")
        cheapest = [product for product in found.provider_feed_selected_products if str(product.get("provider_product_id") or product.get("product_id") or "") != chosen]
        asked += 1
        print(f"F|{page.slug}|{found.provider_feed_total_count}|" + " ¦ ".join(f"{product.get('price_text')} {str(product.get('title'))[:64]}" for product in cheapest[:3]))
    print(f"T|{asked} pages, {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
