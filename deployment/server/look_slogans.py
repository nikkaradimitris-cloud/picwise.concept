"""The distinct designs a shop prints on clothes, each once, without its colour and size: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_slogans.py "Shop one" "Shop two" ...

Titles as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(shops: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    asked = {shop.casefold() for shop in shops}
    designs: dict[str, Counter] = {}
    for product in held.products:
        shop = " ".join(str(extract_merchant_name(product.raw) or "").split())
        if shop.casefold() not in asked:
            continue
        design = re.split(r"\s-\s(?!.*\s-\s)", str(product.title or ""), maxsplit=1)[0]
        design = re.sub(r"\b(funny|rude|christmas|stag do|hen do|pun|t-?shirts?|tee|sweatshirts?|hoodies?|jumpers?|male|female|classic fit\.?|male t-shirt\.?)\b", " ", design, flags=re.I)
        designs.setdefault(shop, Counter())[" ".join(design.split())] += 1
    for shop, count in designs.items():
        print(f"\nSHOP {shop}: {sum(count.values())} products, {len(count)} designs")
        line = ""
        for design, many in sorted(count.items()):
            piece = f"{design} ({many})"
            if len(line) + len(piece) > 330:
                print("D| " + line)
                line = ""
            line += (" ¦ " if line else "") + piece
        if line:
            print("D| " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
