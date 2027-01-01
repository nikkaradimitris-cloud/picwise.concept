"""The Recommended of every open page, where its title does not say what the page is called: read-only; titles and prices alone, no shop,
no link (1 January 2027; the page "Spanners" recommended a torque wrench).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_recommended.py [all]
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def singular(word: str) -> str:
    return re.sub(r"(?<=[a-z]{2})(?:(?<=ch|sh|ss)es|(?<!s)s)$", "", word)


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface.category_pages import open_pages

    began, asked, told = time.monotonic(), 0, 0
    for page in open_pages():
        if not page.query:
            continue
        found = resolve_live_search(page.query)
        products = {str(product.get("product_id") or product.get("provider_product_id") or ""): product for product in found.provider_feed_selected_products}
        chosen = products.get(str(found.provider_feed_recommended_product_id or ""))
        asked += 1
        if chosen is None:
            print(f"N|{page.slug}|no Recommended of {found.provider_feed_total_count or len(products)}|keys {sorted(products)[:1] and len(products)}")
            continue
        title = str(chosen.get("title") or "")
        words = {singular(word) for word in re.findall(r"[a-z0-9]+", title.lower())}
        joined = "".join(re.findall(r"[a-z0-9]+", title.lower()))
        asks = [singular(word) for word in re.findall(r"[a-z0-9]+", page.query.lower()) if word not in {"of", "and", "with", "for", "in", "the", "a"}]
        missing = [word for word in asks if word not in words and word not in joined]
        if missing or sys.argv[1:] == ["all"]:
            told += 1
            price = chosen.get("price_text") or chosen.get("price") or ""
            print(f"R|{page.slug}|{found.provider_feed_total_count}|{price}|{title[:110]}|not said: {' '.join(missing)}")
    print(f"T|{asked} pages, {told} told, {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
