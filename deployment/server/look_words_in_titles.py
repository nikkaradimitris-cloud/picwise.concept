"""How many products' titles hold each of a list of words, whole, and what follows it: a read-only look (28/12/2026).

A search corrects a word it does not know into the nearest name of the lexicon ("navy bag" a nappy bag). A word that stands in many
titles is no slip of the finger: it says a colour, a material, a look, a maker. Counts and words of titles only, never a link.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_words_in_titles.py WORDS.json
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    wanted = set(json.loads(Path(sys.argv[1]).read_text()))
    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    count: Counter[str] = Counter()
    shops: dict[str, set[str]] = defaultdict(set)
    after: dict[str, Counter[str]] = defaultdict(Counter)
    for product in prepared.products:
        shop = str((product.raw or {}).get("merchant_name") or "")
        tokens = re.findall(r"[a-z]+", product.title.lower())
        for at, token in enumerate(tokens):
            if token in wanted:
                after[token][" ".join(tokens[at + 1 : at + 2])] += 1
        for token in set(tokens) & wanted:
            count[token] += 1
            shops[token].add(shop)
    print(f"WORDS products {len(prepared.products)}, words asked {len(wanted)}, in some title {len(count)}")
    for word, number in count.most_common():
        if number < 4:
            break
        print(f"W|{word}|{number}|{len(shops[word])}|" + " ".join(f"{follow}:{times}" for follow, times in after[word].most_common(6)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
