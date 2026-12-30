"""What each search of a list is answered with, in short: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_phrases.py SEARCHES.json [CARDS]

One line a search: how many products, the kind it was read as, what the page asks; then its first CARDS cards (3). Titles, prices and
shops' names as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    searches = json.loads(Path(sys.argv[1]).read_text())
    cards = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_search import resolve_live_search

    for search in searches:
        try:
            answer = resolve_live_search(search, shown=cards)
        except Exception as error:  # a look goes on
            print(f"F|{search}|{type(error).__name__}: {error}")
            continue
        asks = [f"{name}: {', '.join(str(one) for one in getattr(answer, name))}" for name in ("did_you_mean", "kind_choices") if getattr(answer, name, None)]
        lost = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())] + [f"{term}:{many}" for term, many in (answer.provider_feed_partially_matched_terms or ())]
        print(f"F|{search}|{answer.provider_feed_total_count}|{answer.understood_concept_name}|{'; '.join(asks)[:160]}|{'left out ' + ', '.join(lost) if lost else ''}")
        for product in tuple(answer.provider_feed_selected_products)[:cards]:
            print(f"   > {str(product.get('title'))[:80]} [{product.get('price_text')} {str(product.get('merchant_name'))[:22]}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
