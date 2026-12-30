"""Pairs of words of the stock's own titles read as another thing than the products that hold them: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_pairs.py [LEAST] [MOST]

Every two neighbouring words in the titles of LEAST new products or more (4) are typed as a search, with the catalogue's own names given to
the reading as the site gives them. P1: read as a kind that fewer than one in ten of those products is, though most of them have a kind.
P2: not read at all, though nine in ten of them are of one kind. MOST lines of each (400), the most common first. Words, kinds and counts
only. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

LEFT_OUT = frozenset(
    "and the for with from size sizes uk eu us in of to by on or a an cm mm ml kg set pack new black white grey gray blue red green pink "
    "navy brown beige cream silver gold yellow orange purple dark light one two three pcs piece pieces x".split()
)


def main() -> int:
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    most = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    from picwise_providers import prepared_catalogue, state

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import normalize_understanding_text, set_brand_names, understand_product_query

    reader = state._prepared_brand_reader(held)
    set_brand_names(*reader.reading_names())
    titles: dict[str, set[str]] = defaultdict(set)
    kinds: dict[str, Counter] = defaultdict(Counter)
    products: Counter = Counter()
    with_kind: Counter = Counter()
    for product, its_kinds, condition in zip(held.products, held.kinds, held.non_new):
        if condition:
            continue
        title = re.split(r" - (?=[^-]*$)", str(product.title or ""))[0]
        words = normalize_understanding_text(title).split()
        real = [kind for kind in its_kinds if not kind.startswith("__")]
        line = " ".join(words)
        for one, two in {pair for pair in zip(words, words[1:])}:
            if not (one.isalpha() and two.isalpha() and len(one) > 2 and len(two) > 2) or one in LEFT_OUT or two in LEFT_OUT:
                continue
            pair = f"{one} {two}"
            titles[pair].add(line)
            products[pair] += 1
            if real:
                with_kind[pair] += 1
                kinds[pair].update(real)
    asked = sorted((pair for pair, its_titles in titles.items() if len(its_titles) >= least), key=lambda pair: (-len(titles[pair]), pair))
    print(f"PAIRS {len(asked):,} of {least} titles or more")
    other, unread = [], []
    for pair in asked:
        reading = understand_product_query(pair)
        share = with_kind[pair] / products[pair]
        first = kinds[pair].most_common(1)
        if reading.concept_id:
            if share >= 0.6 and kinds[pair][reading.concept_id] < 0.1 * with_kind[pair]:
                other.append((pair, reading))
        elif share >= 0.6 and first and first[0][1] >= 0.9 * with_kind[pair]:
            unread.append((pair, first[0][0]))
    print(f"P1 {len(other)} read as another kind; P2 {len(unread)} not read, of one kind")
    for pair, reading in other[:most]:
        said = " ".join(f"{kind}:{count}" for kind, count in kinds[pair].most_common(3))
        print(f"P1|{len(titles[pair])}|{pair}|{reading.concept_id}|{'exact' if reading.exact else 'corrected'}|{said}|{sorted(titles[pair])[0][:80]}")
    for pair, kind in unread[:most]:
        print(f"P2|{len(titles[pair])}|{pair}|{kind}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
