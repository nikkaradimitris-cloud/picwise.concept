"""The titles whose letters a shop's file broke, as this code mends them: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_mended.py

How many, by shop, with some before and after; and what is still odd after mending. Titles as the site shows them. Always exits 0.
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
    from picwise_providers import prepared_catalogue
    from picwise_providers.broken_letters import with_letters_mended
    from picwise_providers.normalization import extract_merchant_name

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shops, some, odd = Counter(), defaultdict(list), defaultdict(list)
    letters = Counter()
    for product in held.products:
        title, shop = str(product.title or ""), " ".join(str(extract_merchant_name(product.raw) or "").split())
        mended = with_letters_mended(title)
        letters.update(character for character in mended if ord(character) > 126)
        if mended != title:
            shops[shop] += 1
            if len(some[shop]) < 8:
                some[shop].append(f"{title[:110]}  ->  {mended[:110]}")
        if re.search("[ÂÃÄÅâ�][^\\x00-\\x7fa-zA-Z]|ï¿½|�", mended) and len(odd[shop]) < 6:
            odd[shop].append(mended[:120])
    print("mended:", dict(shops.most_common()))
    for shop, rows in some.items():
        print(f"== {shop}", *rows, sep="\n    ")
    print("still odd:")
    for shop, rows in odd.items():
        print(f"== {shop}", *rows, sep="\n    ")
    print("letters:", " ".join(f"{character}{count}" for character, count in letters.most_common(90)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
