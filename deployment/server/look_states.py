"""What each search of a list is answered with, one line each: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_states.py LIST.json [LIST2.json ...]

First the searches answered with nothing, or with a question, by why; then those with words that could not be matched; then the rest. Titles
and prices as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(HERE)]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    if os.environ.get("PICWISE_LOOK_KINDS"):
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            from look_names import as_this_code_names, as_this_code_prepares

            prepared = as_prepared(*args, **kwargs)
            kinds = [changed.get(place, held) for place, held in enumerate(prepared.kinds)]
            products, fields, _places = as_this_code_names(prepared.products, prepared.search_fields)
            return dataclasses.replace(
                prepared, kinds=type(prepared.kinds)(kinds), products=type(prepared.products)(products),
                search_fields=type(prepared.search_fields)(fields), **as_this_code_prepares(products, kinds, prepared.non_new),
            )

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_search import resolve_live_search

    queries: list[str] = []
    for name in sys.argv[1:]:
        queries += json.loads(Path(name).read_text(encoding="utf-8"))
    rows: dict[str, list[str]] = defaultdict(list)
    for query in dict.fromkeys(queries):
        answer = resolve_live_search(query, shown=4)
        kind = understand_product_query(query).concept_id
        total = int(answer.provider_feed_total_count or 0)
        missed = ", ".join(answer.provider_feed_unmatched_query_terms or ())
        first = " ¦ ".join(f"{str(product.get('title'))[:52]} £{product.get('price_text')}" for product in tuple(answer.provider_feed_selected_products)[:2])
        if not total or not answer.provider_feed_selected_products:
            families = ", ".join(tuple(answer.provider_feed_ambiguous_product_families or ())[:4])
            rows["none"].append(f"0|{query}|{kind}|{answer.provider_feed_selection_status}|{families}")
        elif missed:
            rows["missed"].append(f"M|{query}|{kind}|{total}|not {missed}|{first}")
        else:
            rows["whole"].append(f"W|{query}|{kind}|{total}|{first}")
    for name in ("none", "missed", "whole"):
        print(f"== {name}: {len(rows[name])} of {len(dict.fromkeys(queries))}")
        for row in rows[name]:
            print(row)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
