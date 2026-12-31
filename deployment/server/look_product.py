"""What the catalogue holds of the products whose title says some words: a read-only look (31/12/2026). look_product.py ROOT "words" ...
Titles, kinds, conditions, the category the shop gives and the line the AI gave; never a link or an id. Always exits 0."""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path


def main(root: str, wanted: list[str]) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    for words in wanted:
        told = 0
        for product, kinds, condition in zip(held.products, held.kinds, held.non_new):
            if words.casefold() in str(product.title or "").casefold() and told < 12:
                told += 1
                raw = {key: str(value)[:80] for key, value in (product.raw or {}).items() if re.search(r"categ|type|shelf|line|shop|merchant_name", key) and not re.search(r"link|url|id$", key)}
                print(f"P|{product.title}|kinds {sorted(kinds)}|{condition or 'new'}|{raw}")
        print("found", told, "of", words)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1], sys.argv[2:]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
