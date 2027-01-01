"""Why a page shows no Recommended: what the answer says of itself. Read-only; titles and prices alone (1 January 2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_undecided.py "black jumper" ...
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface.category_pages import open_pages

    queries = {page.slug: page.query for page in open_pages()}
    for name in sys.argv[1:]:
        found = resolve_live_search(queries.get(name, name))
        said = {key: getattr(found, key) for key in dir(found) if not key.startswith("_") and any(part in key for part in ("recommend", "status", "reason", "total", "undecided")) and not callable(getattr(found, key))}
        print(f"U|{name}|{queries.get(name, name)}|{str(said)[:1500]}")
        for product in found.provider_feed_selected_products:
            print(f"  {product.get('price_text')}|{str(product.get('title'))[:90]}|id {str(product.get('provider_product_id') or product.get('product_id'))[-4:]}|{[key for key in product if 'recomm' in key or 'badge' in key or 'role' in key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
