"""The words of our own titles that a search would take for another thing: "choker" for a cooker, "smock" for socks, "baccarat" for a
drinks trolley, "flowerbomb" for flower bulbs (28/12/2026).

Worked out with the prepared feed each night, since the shops' names change with their products: a word of `IN_TITLES` titles or more
that is no known word of English, which a search alone would correct into a kind that none of its titles is, though some are of a kind.
A search then reads it as written (`concept_understanding.set_brand_names`), as it reads the brands' names.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Collection, Sequence

from picwise_nlu.concept_understanding import is_known_english_word, normalize_understanding_text, understand_product_query

from .contracts import ProviderProduct

IN_TITLES = 3
_WORD = re.compile(r"(?<![a-z0-9])[a-z]{4,}(?![a-z0-9])")


def own_words(products: Sequence[ProviderProduct], kinds: Sequence[Collection[str]]) -> tuple[str, ...]:
    """Those words of these products' titles, in order; `kinds` holds each product's kinds as the search reads them."""
    titles: Counter[str] = Counter()
    kinds_of: dict[str, set[str]] = defaultdict(set)
    for product, product_kinds in zip(products, kinds):
        real = [kind for kind in product_kinds if not kind.startswith("__")]
        for word in set(_WORD.findall(normalize_understanding_text(product.title))):
            titles[word] += 1
            kinds_of[word].update(real)
    found = []
    for word, count in titles.items():
        # A word no title of a kind holds may be a slip of the shop's own ("Armchiar").
        if count < IN_TITLES or not kinds_of[word] or is_known_english_word(word):
            continue
        reading = understand_product_query(word)
        if reading.concept_id is not None and not reading.exact and reading.concept_id not in kinds_of[word]:
            found.append(word)
    return tuple(sorted(found))
