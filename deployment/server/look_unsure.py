"""The searches whose kind is known and that one word of theirs makes unsure: answered with nothing, or by other things that say the words (1 January 2027).
Read-only; titles alone.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_unsure.py FILE [FILE ...]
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
    searches: list[str] = []
    for name in sys.argv[1:]:
        searches.extend(str(one) for one in json.loads(Path(name).read_text(encoding="utf-8")) if isinstance(one, str))
    searches = list(dict.fromkeys(searches))
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    of_kind = Counter(kind for kinds in prepared.kinds for kind in kinds)
    from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query
    from picwise_nlu.product_concepts import broader_concepts
    from picwise_search import resolve_live_search

    began, states = time.monotonic(), Counter()
    nothing: dict[tuple[str, str], list[str]] = defaultdict(list)
    others: list[str] = []
    empty: list[str] = []
    for query in searches:
        found = resolve_live_search(query)
        state = str(found.provider_feed_selection_status)
        kind = understand_product_query(query).concept_id
        states[state if not found.provider_feed_selected_products else "answered"] += 1
        unmatched = tuple(str(term) for term in (found.provider_feed_unmatched_query_terms or ()))
        if not found.provider_feed_selected_products:
            if kind and of_kind[kind] >= 4:
                nothing[(kind, " ".join(unmatched) or state)].append(query)
            if state == "selected":
                empty.append(f"E|{query}|{kind} {of_kind[kind] if kind else 0}|{found.provider_feed_total_count}|{','.join(str(code) for code in found.reason_codes)[:160]}")
            continue
        if any("unsure_reading_answered_by_words" in str(code) for code in found.reason_codes) and kind:
            family = {kind, *broader_concepts(kind)}
            strangers = []
            for product in found.provider_feed_selected_products[:4]:
                kinds = {one for one in annotate_product_concepts("", "", str(product.get("title") or "")) if not one.startswith("__")}
                if kinds and not kinds & family and not any(kind in broader_concepts(one) for one in kinds):
                    strangers.append(f"{str(product.get('title'))[:60]} ({sorted(kinds)[0]})")
            others.append(f"W|{query}|{kind} {of_kind[kind]}|{found.provider_feed_total_count}|strangers {len(strangers)}|" + " ¦ ".join(strangers[:2] or [str(product.get("title") or "")[:60] for product in found.provider_feed_selected_products[:2]]))
    print(f"T|{len(searches)} searches, {time.monotonic() - began:.0f} s, {dict(states)}")
    for (kind, word), asked in sorted(nothing.items(), key=lambda row: (-len(row[1]), row[0])):
        print(f"N|{kind} {of_kind[kind]}|{word}|{len(asked)}|" + ", ".join(asked[:8]))
    for line in (*others, *empty):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
