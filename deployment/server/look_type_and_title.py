"""Products whose title and whose shop's own type say the same kind while the catalogue holds them as another: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_type_and_title.py ROOT

Found by eye that day: "Satin Heart Pillowcase ...", its shop's type "Pillowcases", held as a dress, because the shop files it at Google's
line for dresses. Two of the shop's own words against one: for each kind that a title says whole (its first part, never a weak name) and the
shop's type says too, while the product is held as neither it nor a broader or narrower one: how many, as what, some titles. Titles, types
and lines as the shops write them, never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def main(root: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import normalize_understanding_text
    from picwise_nlu.product_concepts import get_product_concepts

    concepts = {concept.concept_id: concept for concept in get_product_concepts()}

    def line_of(kind: str) -> set[str]:
        found, asked = set(), [kind]
        while asked:
            one = asked.pop()
            if one and one not in found:
                found.add(one)
                asked.extend(concepts[one].broader if one in concepts else ())
        return found

    by_name: dict[tuple[str, ...], set[str]] = defaultdict(set)
    for concept in concepts.values():
        weak = {normalize_understanding_text(name) for name in concept.weak}
        for name in concept.english:
            name = normalize_understanding_text(name)
            if name and name not in weak:
                by_name[tuple(name.split())].add(concept.concept_id)
    longest = max(map(len, by_name))

    def says(text: str) -> set[str]:
        words, found, at = normalize_understanding_text(text).split(), set(), 0
        while at < len(words):
            for size in range(longest, 0, -1):
                named = by_name.get(tuple(words[at : at + size]))
                if named:
                    found |= named
                    at += size - 1
                    break
            at += 1
        return found

    pairs: dict[tuple[str, str], list[str]] = defaultdict(list)
    looked = agreed = 0
    for product, kinds, condition in zip(held.products, held.kinds, held.non_new):
        if condition:
            continue
        raw = product.raw or {}
        kind_of_shop = " ".join(str(raw.get(key) or "") for key in ("product_type", "merchant_category", "category_name"))
        if not kind_of_shop.strip():
            continue
        looked += 1
        both = says(re.split(r"\s[-\u2013\u2014|]\s", str(product.title or ""))[0]) & says(re.split(r"[>|/]", kind_of_shop)[-1])
        if not both:
            continue
        agreed += 1
        real = {kind for kind in kinds if not kind.startswith("__")}
        near = set().union(*(line_of(kind) for kind in real)) if real else set()
        if any(kind in near or line_of(kind) & real for kind in both):
            continue
        pairs[(",".join(sorted(both)), ",".join(sorted(real)) or "-")].append(
            f"{str(product.title)[:80]} [{str(raw.get('merchant_name') or '?')[:20]} | {kind_of_shop.strip()[:46]} | {str(raw.get('google_product_category') or '')[-60:]}]")
    print("new products with a type of their shop", looked, "| title and type say one kind", agreed, "| held as another", sum(map(len, pairs.values())), "in", len(pairs), "pairs")
    for (said, as_what), texts in sorted(pairs.items(), key=lambda pair: -len(pair[1])):
        print(f"T|{said}|{as_what}|{len(texts)}")
        distinct = list(dict.fromkeys(texts))
        for text in distinct[:: max(1, len(distinct) // 4)][:4]:
            print("   ", text)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(traceback.format_exc().splitlines(True)[-6:]))
        raise SystemExit(0)
