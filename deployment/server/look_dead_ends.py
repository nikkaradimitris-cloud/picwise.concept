"""Which everyday searches the site answers with nothing, or by leaving out one of their words: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... [PICWISE_LOOK_KINDS=...] look_dead_ends.py SEARCHES.json

A line a search: Z (no product; the kind read, the state, the kinds the page would ask between), U (words no product carries),
F (fewer than four products). Then how many of each. No AI, nothing kept. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main(searches: str) -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    if os.environ.get("PICWISE_LOOK_KINDS"):
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            return dataclasses.replace(prepared, kinds=type(prepared.kinds)([changed.get(place, held) for place, held in enumerate(prepared.kinds)]))

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_search import resolve_live_search
    from picwise_surface.reference import provider_feed_cards_will_render

    counts = {"Z": 0, "U": 0, "F": 0, "fine": 0}
    for query in json.loads(Path(searches).read_text(encoding="utf-8")):
        try:
            answer = resolve_live_search(query, shown=4)
        except Exception as error:  # noqa: BLE001
            print(f"X|{query}|{type(error).__name__}")
            continue
        kind = understand_product_query(query).concept_id or "-"
        unmatched = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())]
        total = int(answer.provider_feed_total_count or 0)
        if not provider_feed_cards_will_render(answer):
            counts["Z"] += 1
            families = [str(name) for name in (answer.provider_feed_ambiguous_product_families or ())][:5]
            print(f"Z|{query}|{kind}|{answer.provider_feed_selection_status}|{families}|{unmatched}")
        elif unmatched:
            counts["U"] += 1
            print(f"U|{query}|{kind}|{total}|{unmatched}")
        elif total < 4:
            counts["F"] += 1
            print(f"F|{query}|{kind}|{total}|" + " ¦ ".join(str(product.get("title") or "")[:60] for product in answer.provider_feed_selected_products))
        else:
            counts["fine"] += 1
    print(counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
