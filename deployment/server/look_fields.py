"""What a search reads of a few products, field by field: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_fields.py "the search" "a pattern of their titles" ["another search" "its pattern"] ...

For each search: its units, as they ask, and the products whose title fits the pattern: their title, type and maker as a filter reads them,
the first colours of each, and which units they carry. Titles and types only, never a link. Always exits 0.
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
    from picwise_providers import search_selection as selection
    from picwise_providers.title_colours import first_colours

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_search import resolve_live_search

    asked: list = []
    was, carries = selection._filter_units, selection._carries

    def noted(*args, **kwargs):
        units = was(*args, **kwargs)
        asked.append((kwargs.get("colours_in_turn"), units))
        return units

    selection._filter_units = noted
    given = sys.argv[1:]
    for query, pattern in zip(given[::2], given[1::2]):
        asked.clear()
        read: dict[str, dict] = {}

        def seen(unit, texts, pattern=re.compile(pattern, re.I)):
            told = carries(unit, texts)
            title = texts.get(("title",), "")
            if pattern.search(title):
                read.setdefault(title, {"texts": texts, "units": {}})["units"][(unit.terms, unit.first_colour)] = told
            return told

        selection._carries = seen
        answer = resolve_live_search(query, shown=24)
        print(f"== {query}: {answer.provider_feed_selection_status}, {answer.provider_feed_total_count} products, not {answer.provider_feed_unmatched_query_terms}")
        for in_turn, units in asked:
            print("   units", "in turn" if in_turn else "anywhere", [(unit.terms, unit.first_colour, unit.fields, unit.pattern.pattern[:140]) for unit in units])
        for title, told in list(read.items())[:12]:
            both = told["texts"].get(("title", "product_type"), "")
            print(f"   . {both[:260]} || first: {first_colours(both)[:160]} || {told['units']}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
