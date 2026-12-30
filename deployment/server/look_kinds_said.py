"""Kinds whose name the shops' titles say while the catalogue files the products as something else: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_kinds_said.py [LEAST]

For each kind of the lexicon: the new products whose title (its first part, before a dash or a bar) says one of the kind's own names whole;
how many of them the catalogue holds as that kind; what the search for the kind's first name finds; and, where LEAST products or more (2)
that say it are held as another, as what, with some titles. The most missed first. Titles and counts, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import normalize_understanding_text
    from picwise_nlu.product_concepts import get_product_concepts
    from picwise_search import resolve_live_search

    by_name: dict[tuple[str, ...], set[str]] = defaultdict(set)
    for concept in get_product_concepts():
        weak = {normalize_understanding_text(name) for name in concept.weak}
        for name in concept.english:
            name = normalize_understanding_text(name)
            if name and name not in weak:
                by_name[tuple(name.split())].add(concept.concept_id)
    longest = max(map(len, by_name))
    said: Counter = Counter()
    right: Counter = Counter()
    other: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, list[str]] = defaultdict(list)
    for product, kinds, condition in zip(held.products, held.kinds, held.non_new):
        if condition:
            continue
        title = re.split(r"\s[-\u2013\u2014|]\s", str(product.title or ""))[0]
        words = normalize_understanding_text(title).split()
        named = set()
        for at in range(len(words)):
            for size in range(1, longest + 1):
                named |= by_name.get(tuple(words[at : at + size]), set())
        for kind in named:
            said[kind] += 1
            if kind in kinds:
                right[kind] += 1
                continue
            real = sorted(one for one in kinds if not one.startswith("__")) or ["-"]
            other[kind].update(real)
            if title not in examples[kind]:
                examples[kind].append(title)
    names = {concept.concept_id: concept.english[0] for concept in get_product_concepts() if concept.english}
    print(f"KINDS said {len(said)}")
    for kind, count in sorted(said.items(), key=lambda pair: -(pair[1] - right[pair[0]])):
        missed = count - right[kind]
        if missed < least or right[kind] > 0.8 * count:
            continue
        found = resolve_live_search(names[kind], shown=1).provider_feed_total_count
        shown = examples[kind][:: max(1, len(examples[kind]) // 4)][:4]
        print(f"K|{kind}|said {count}|held so {right[kind]}|found {found}|{' '.join(f'{one}:{many}' for one, many in other[kind].most_common(4))}|{' ¦ '.join(one[:70] for one in shown)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
