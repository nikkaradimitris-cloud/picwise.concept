"""The products on our open pages whose own title calls them another thing than the page (1 January 2027). Read-only; titles and shelves, no shop.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_page_strangers.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query
    from picwise_nlu.product_concepts import broader_concepts
    from picwise_search import resolve_live_search
    from picwise_surface.category_pages import open_pages

    began = time.monotonic()
    pairs: Counter[tuple[str, str]] = Counter()
    seen: dict[tuple[str, str], list[str]] = defaultdict(list)
    asked = products_read = 0
    told: dict[str, frozenset[str]] = {}
    for page in open_pages():
        if not page.query:
            continue
        found = resolve_live_search(page.query, shown=400)
        kind = understand_product_query(page.query).concept_id or found.understood_concept_id
        if not kind:
            continue
        asked += 1
        family = {kind, *broader_concepts(kind)}
        for product in (*found.provider_feed_selected_products, *(found.provider_feed_more_products or ())):
            title = str(product.get("title") or "")
            products_read += 1
            kinds = told.get(title)
            if kinds is None:
                kinds = told[title] = frozenset(one for one in annotate_product_concepts("", "", title) if not one.startswith("__"))
            if not kinds or kinds & family or any(kind in broader_concepts(one) for one in kinds):
                continue
            pair = (kind, sorted(kinds)[0])
            pairs[pair] += 1
            if len(seen[pair]) < 6 and not any(title[:60] in one for one in seen[pair]):
                seen[pair].append(f"{title[:95]} [{page.slug}]")
    print(f"T|{asked} pages, {products_read} products read, {time.monotonic() - began:.0f} s, {sum(pairs.values())} whose title calls them another thing")
    for (kind, other), count in pairs.most_common():
        print(f"X|{kind}|{other}|{count}|" + " ¦ ".join(seen[(kind, other)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
