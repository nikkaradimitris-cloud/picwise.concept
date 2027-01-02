"""Searches answered by a branch's code with the kinds it gives the night's products, beside what the night's kinds answer: a read-only look
(1 January 2027). Counts, titles and prices alone; no shop, no link.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_new_kinds.py ROOT "metzeler tyres" ...
"""
from __future__ import annotations

import dataclasses
import gzip
import os
import re
import sys
import time
from pathlib import Path


def main(root: str, queries: list[str]) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers.search_selection import product_kind_key

    as_prepared, changed = prepared_catalogue._catalogue_from_payload, 0
    if not os.environ.get("AS_IT_WAS"):
        def with_new_kinds(*args, **kwargs):
            nonlocal changed
            prepared = as_prepared(*args, **kwargs)
            kinds = []
            for product, fields, held in zip(prepared.products, prepared.search_fields, prepared.kinds):
                # What the lists and the AI took from a product stays taken: only a product this code reads another way is changed.
                now = annotate_product_concepts(*product_kind_key(product, fields))
                markers = {kind for kind in held if kind.startswith("__")}
                real_now, real_held = {kind for kind in now if not kind.startswith("__")}, {kind for kind in held if not kind.startswith("__")}
                if real_now != real_held and real_held and (real_held - real_now or real_now - real_held):
                    changed += 1
                    kinds.append(frozenset(now))
                else:
                    kinds.append(held if real_held or not markers else frozenset(now) if real_now and "__uncertain_kind__" in markers else held)
            return dataclasses.replace(prepared, kinds=type(prepared.kinds)(kinds))

        prepared_catalogue._catalogue_from_payload = with_new_kinds
    from picwise_search import live_search_resolver as R
    from picwise_surface.category_pages import open_pages

    R.resolve_live_search("kettle")
    print(f"T|{Path(root).name}|{'as it was' if os.environ.get('AS_IT_WAS') else f'{changed} products of another kind'}")
    pages = {page.slug: page.query for page in open_pages() if page.query}
    for name in queries:
        began = time.perf_counter()
        answer = R.resolve_live_search(pages.get(name, name))
        chosen = str(answer.provider_feed_recommended_product_id or "")
        first = []
        for product in (answer.provider_feed_selected_products or ())[:4]:
            best = str(product.get("provider_product_id") or product.get("product_id") or "") == chosen
            first.append(f"{'* ' if best else ''}{product.get('price_text')} {str(product.get('title') or '')[:66]}")
        print(f"W|{name}|{answer.provider_feed_total_count} not {list(answer.provider_feed_unmatched_query_terms)}|{1000 * (time.perf_counter() - began):.0f} ms|{' ¦ '.join(first)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2:]))
