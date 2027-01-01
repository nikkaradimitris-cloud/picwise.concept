"""Which toys the ages' reading calls fit for one under three, and by which words of their shop (1 January 2027). Read-only; titles and the words read.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_small_ages.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from collections import Counter

    from picwise_providers.product_description import product_description_text
    from picwise_search.ages import _ages_of, _is_played_with

    seen: Counter[str] = Counter()
    played = 0
    for place, product in enumerate(prepared.products):
        if not any(_is_played_with(kind) for kind in prepared.kinds[place]):
            continue
        played += 1
        ages = _ages_of(product)
        seen["none" if ages is None else f"{ages[0] // 12} years"] += 1
        if ages is None or ages[0] >= 36:
            continue
        text = " ".join(f"{product.title}. {product_description_text(product.raw or {}, title=str(product.title))}".split())
        near = [text[max(0, found.start() - 45) : found.end() + 30] for found in re.finditer(r"(?i)\b\d{1,2}\s?(?:\+|-|to|years?|yrs?|months?|mths?|m\b)|\bbirth\b|\bages?d?\b|newborn", text)][:5]
        print(f"A|{ages}|{sorted(prepared.kinds[place])[:2]}|{str(product.title)[:70]}|" + " ¦ ".join(near))
    print("B|", played, "played with;", dict(seen.most_common()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
