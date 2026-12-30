"""Which words of the stock's own titles a search respells into another: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_words_respelled.py [LEAST]

Every word of three letters or more in the titles of LEAST products or more (3) is typed as a search alone: what the first corrector
(`typo_normalizer`) makes of it, and which kind the second (`concept_understanding`) reads by correcting it. "handball" was a handbag
and "gazelles" gazebos. Words and counts only. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    words: Counter = Counter()
    beside: dict[str, Counter] = {}
    for product in held.products:
        # One title in ten sizes is one title.
        title = re.split(r" - (?=[^-]*$)", str(product.title or ""))[0].lower()
        found = re.findall(r"[a-z]{3,}", title.replace("'", ""))
        for word in set(found):
            words[(word, title)] += 1
    by_word: Counter = Counter()
    example: dict[str, str] = {}
    for word, title in words:
        by_word[word] += 1
        example.setdefault(word, title)
    from picwise_nlu.concept_understanding import normalize_understanding_text, understand_product_query
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_nlu.typo_normalizer import normalize_greeklish_and_typos

    names = get_product_concepts_by_id()
    asked = [word for word, count in by_word.most_common() if count >= least]
    print(f"{len(asked):,} words of {least} titles or more")
    first = [(word, normalize_greeklish_and_typos(word)) for word in asked]
    first = [(word, now) for word, now in first if now.lower() != word]
    print(f"the first corrector changes {len(first)}")
    for word, now in first:
        print(f"R1|{by_word[word]}|{word}|{now}|{example[word][:80]}")
    second = []
    for word in asked:
        reading = understand_product_query(word)
        if not reading.concept_id:
            continue
        spelt = set()
        for name in (*names[reading.concept_id].english, *names[reading.concept_id].weak):
            spelt.update(normalize_understanding_text(name).split())
        if word in spelt or word + "s" in spelt or word.rstrip("s") in spelt or word.rstrip("es") in spelt:
            continue
        second.append((word, reading.concept_id, reading.exact))
    print(f"read as a kind whose names do not hold the word: {len(second)}")
    for word, kind, exact in second:
        print(f"R2|{by_word[word]}|{word}|{kind}|{'exact' if exact else 'corrected'}|{example[word][:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
