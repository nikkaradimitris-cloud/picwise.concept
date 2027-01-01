"""Searches a word of which is found in the maker's name alone: "single bed mattress" showed a double of "Starlight Beds" (1 January 2027). A read-only
look on the night's catalogue: the search, the word, the maker, how many answer now and how many without the word. Titles and counts alone.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_maker_words.py ROOT LIST.json
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path


def main(root: str, listed: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held: dict[str, str] = {}
    as_prepared = prepared_catalogue._catalogue_from_payload

    def with_brands(*args, **kwargs):
        prepared = as_prepared(*args, **kwargs)
        for product, fields in zip(prepared.products, prepared.search_fields):
            held[str(product.provider_product_id)] = " ".join(str(fields.get("brand") or "").split())
        return prepared

    prepared_catalogue._catalogue_from_payload = with_brands
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_search import live_search_resolver as R

    R.resolve_live_search("kettle")
    print(f"T|{len(held)} products, {len(set(held.values()))} makers")
    stem = lambda word: word[:-1] if word.endswith("s") and len(word) > 3 else word
    told, asked = [], 0
    for query in dict.fromkeys(json.load(open(listed, encoding="utf-8"))):
        reading = understand_product_query(query)
        words = [word for term in reading.filters for word in term.split() if word.isalpha() and len(word) > 2]
        if not reading.concept_id or not words:
            continue
        asked += 1
        answer = R.resolve_live_search(query)
        cards = [*(answer.provider_feed_selected_products or ())]
        if len(cards) < 2:
            continue
        unmatched = {part for term in answer.provider_feed_unmatched_query_terms or () for part in str(term).split()}
        for word in dict.fromkeys(words):
            if word in unmatched:
                continue
            same, makers = re.compile(rf"(?<!\w){re.escape(stem(word))}(?:s|es)?(?!\w)", re.IGNORECASE), Counter()
            for card in cards:
                maker, title = held.get(str(card.get("provider_product_id") or card.get("product_id") or ""), ""), str(card.get("title") or "")
                if not maker or not same.search(maker) or len(maker.split()) < 2:
                    break
                if same.search(re.sub(re.escape(maker), " ", title, flags=re.IGNORECASE)):
                    break
                if sum(part in query for part in maker.lower().split()) > 1:
                    break
                makers[maker] += 1
            else:
                fewer = R.resolve_live_search(" ".join(part for part in query.split() if stem(part) != stem(word)))
                told.append((query, word, makers.most_common(2), answer.provider_feed_total_count, fewer.provider_feed_total_count))
    print(f"T|{asked} searches with a wish, {len(told)} told by a maker's name alone")
    for query, word, makers, now, without in told:
        print(f"M|{query}|{word}|{'; '.join(f'{maker} {count}' for maker, count in makers)}|{now} now, {without} without it")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
