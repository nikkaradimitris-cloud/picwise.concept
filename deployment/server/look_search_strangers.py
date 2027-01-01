"""The first four cards of a few thousand searches whose own title calls them another thing than was asked (1 January 2027). Read-only; titles alone.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_search_strangers.py EVERY FILE [FILE ...]
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    every = int(sys.argv[1])
    searches: list[str] = []
    for name in sys.argv[2:]:
        held = json.loads(Path(name).read_text(encoding="utf-8"))
        held = held if isinstance(held, list) else [one for group in held.values() for one in (group if isinstance(group, list) else [group])]
        searches.extend([str(one) for one in held if isinstance(one, str)][:: every if "all_searches" in name else 1])
    searches = list(dict.fromkeys(searches))
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query
    from picwise_nlu.product_concepts import broader_concepts
    from picwise_search import resolve_live_search

    began = time.monotonic()
    pairs: Counter[tuple[str, str]] = Counter()
    seen: dict[tuple[str, str], list[str]] = defaultdict(list)
    told: dict[str, frozenset[str]] = {}
    answered = cards = 0
    for query in searches:
        if time.monotonic() - began > 2400:
            break
        found = resolve_live_search(query)
        kind = found.understood_concept_id or understand_product_query(query).concept_id
        shown = found.provider_feed_selected_products[:4]
        if not shown:
            continue
        answered += 1
        family = {kind, *broader_concepts(kind)} if kind else set()
        for product in shown:
            cards += 1
            title = str(product.get("title") or "")
            kinds = told.get(title)
            if kinds is None:
                kinds = told[title] = frozenset(one for one in annotate_product_concepts("", "", title) if not one.startswith("__"))
            if not kinds or not kind or kinds & family or any(kind in broader_concepts(one) for one in kinds):
                continue
            pair = (kind, sorted(kinds)[0])
            pairs[pair] += 1
            if len(seen[pair]) < 5 and not any(title[:50] in one for one in seen[pair]):
                seen[pair].append(f"{query} => {title[:80]}")
    print(f"T|{len(searches)} searches, {answered} answered, {cards} first cards, {time.monotonic() - began:.0f} s, {sum(pairs.values())} whose title calls them another thing")
    for (kind, other), count in pairs.most_common():
        print(f"X|{kind}|{other}|{count}|" + " ¦ ".join(seen[(kind, other)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
