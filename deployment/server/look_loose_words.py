"""Searches for a thing we do not know, answered by their last word while a word before it is said not matched: "dog collars" with dresses that have
a collar, "car accessories" with wallets, "ear drops" with earrings (1 January 2027). A read-only look on the night's catalogue: the search, the words
left out, how many answer and the first titles; nothing else.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_loose_words.py ROOT LIST.json|LIST.txt
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from pathlib import Path


def main(root: str, listed: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_providers.search_selection import _DESCRIBING_WORDS, _MEASURE_WORDS, _ROOMS, is_known_english_word
    from picwise_search import live_search_resolver as R

    R.resolve_live_search("kettle")
    text = Path(listed).read_text(encoding="utf-8")
    queries = json.loads(text) if listed.endswith(".json") else [line for line in text.split("\n") if line]
    asked, rows = 0, []
    for query in dict.fromkeys(queries):
        answer = R.resolve_live_search(query)
        asked += 1
        codes = {*answer.reason_codes, *answer.provider_feed_reason_codes, *answer.provider_feed_selection_reason_codes}
        left = [str(term) for term in answer.provider_feed_unmatched_query_terms or ()]
        if "product_named_by_words" not in codes or not left or not answer.provider_feed_total_count:
            continue
        nouns = [term for term in left for word in term.split() if is_known_english_word(word) and word not in _DESCRIBING_WORDS | _MEASURE_WORDS | _ROOMS]
        titles = " ¦ ".join(str(product.get("title") or "")[:44] for product in (answer.provider_feed_selected_products or ())[:3])
        rows.append((bool(nouns), query, left, answer.provider_feed_total_count, titles))
    print(f"T|{asked} searches, {len(rows)} by their last word with a word left out, {sum(row[0] for row in rows)} of them a thing's")
    for noun, query, left, count, titles in sorted(rows, key=lambda row: (not row[0], row[1].split()[-1], row[1])):
        print(f"L|{'N' if noun else '-'}|{query}|{','.join(left)}|{count}|{titles}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
