"""Why a search answers as it does, on the server's catalogue copied to GitHub's runner: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_why.py ROOT "super mario 3" "ventilation" ...

For each search: the answer a visitor gets, the search read once (`_resolve_one_search`), what the brands' reading makes of it, each
kind its words fit asked as the page asks it (`several_kinds`), and the maker's nearest. Counts and the products' titles only, never a
link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path


def main(root: str, queries: list[str]) -> int:
    if queries and queries[0].startswith("@"):
        import json

        queries = json.loads(Path(queries[0][1:]).read_text(encoding="utf-8"))
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_search import live_search_resolver as R
    from picwise_search import several_kinds as K

    def told(answer) -> str:
        first = [str(product.get("title") or "")[:44] for product in (answer.provider_feed_selected_products or ())[:4]]
        return (f"{answer.provider_feed_selection_status} {answer.provider_feed_total_count} not {list(answer.provider_feed_unmatched_query_terms)} kinds {list(answer.provider_feed_ambiguous_product_families)}"
                f" choices {list(answer.kind_choices)} read as {getattr(answer, 'understood_concept_name', '')!r} brand {answer.understood_brand_name!r} | {' ¦ '.join(first)} | {[code for code in answer.reason_codes][:9]}")

    R.resolve_live_search("kettle")
    for query in queries:
        K._KEPT.clear()
        began = time.perf_counter()
        answer = R.resolve_live_search(query)
        print(f"\nW|{query}|{1000 * (time.perf_counter() - began):.0f} ms|{told(answer)}")
        if os.environ.get("SHORT"):
            continue
        reading = understand_product_query(query)
        print(f"  read: concept {reading.concept_id} filters {list(reading.filters)} tokens {list(reading.tokens)}")
        brand = R.search_brands().read(query)
        print(f"  brands: corrected {brand.corrected!r} to {brand.corrected_to!r}")
        one = R._resolve_one_search(query)
        print(f"  once: {told(one)}")
        if brand.corrected:
            print(f"  as typed: {told(R._resolve_one_search(query, _brand_read=True))}")
            print(f"  corrected: {told(R._resolve_one_search(brand.corrected, _brand_read=True))}")
        for text in K.searches_of_kinds(query, one.provider_feed_ambiguous_product_families)[:7]:
            asked = R._resolve_one_search(text)
            print(f"  kind {text!r}: offered {K._found(asked) and K._is_offered(text, query, asked)} | {told(asked)}")
        nearest = R._nearest_of_the_maker_named(query, one)
        if nearest is not None:
            print(f"  the maker's nearest: {nearest}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1], sys.argv[2:]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(traceback.format_exc().splitlines(True)[-6:]))
        raise SystemExit(0)
