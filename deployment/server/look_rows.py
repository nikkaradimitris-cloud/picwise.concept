"""What the shops say of products whose titles hold these words: the title, their type, Google's shelf and how this code reads them. Read-only.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_rows.py "garden chair" "outdoor chairs" ...
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    for words in sys.argv[1:]:
        pattern = re.compile(words, flags=re.IGNORECASE)
        rows = [(product, kinds) for product, kinds in zip(prepared.products, prepared.kinds) if pattern.search(str(product.title or ""))]
        print(f"R|{words}|{len(rows)}")
        for product, kinds in rows[:40]:
            raw = product.raw if isinstance(product.raw, dict) else {}
            kind, shelf = str(raw.get("product_type") or ""), str(raw.get("google_product_category") or product.category_text or "")
            now = annotate_product_concepts(kind, shelf, str(product.title or ""))
            print(f"  {str(product.title)[:80]}|type {kind[:70]}|shelf {shelf[:90]}|was {sorted(kinds)}|now {sorted(now)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
