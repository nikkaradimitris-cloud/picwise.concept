"""What the shops file the plush bottles and the baby comforters under, and what they are read as (1 January 2027). Read-only.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_plush.py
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
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import annotate_product_concepts

    wanted = re.compile(r"(?i)\b(?:water bottle|comforter|backpack|slippers|blanket|night ?light|hot water bottle|pencil case|key ?ring|keychain|cushion|pyjamas|costume|mug)\b")
    told: Counter[tuple] = Counter()
    for place, product in enumerate(prepared.products):
        kinds = prepared.kinds[place]
        if not kinds & {"soft_toy", "toy"} or not wanted.search(str(product.title or "")):
            continue
        raw = product.raw or {}
        shelf = " | ".join(f"{key}={str(raw.get(key))[:70]}" for key in ("product_type", "category", "category_name", "google_product_category", "merchant_category", "category_path") if raw.get(key))
        by_title = sorted(one for one in annotate_product_concepts("", "", str(product.title)))
        told[(tuple(sorted(kinds)), shelf)] += 1
        print(f"P|{sorted(kinds)}|title alone {by_title[:3]}|{str(product.title)[:80]}|{shelf}")
    for (kinds, shelf), count in told.most_common(30):
        print(f"S|{count}|{list(kinds)}|{shelf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
