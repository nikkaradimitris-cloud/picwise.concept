"""The brand columns that name no maker ("Perfume Shop S" over two thousand perfumes of eighty makers): a read-only look (28/12/2026).
Brands' and shops' names, words of titles and counts only. Always exits 0.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_brand_columns.py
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
    from picwise_providers.brand_list import BrandReader, brand_key, is_placeholder, plain, spoken

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    names = {spoken(brand.name): brand.products for brand in prepared.brands}
    of: dict[str, list] = defaultdict(list)
    written: dict[str, Counter] = defaultdict(Counter)
    for product in prepared.products:
        name = " ".join(str(product.brand or "").split())
        key = brand_key(name)
        if not name or is_placeholder(key):
            key = ""
        of[key].append(product)
        written[key][name] += 1

    def opens_with(title: str, own: str) -> str:
        words = plain(title).split()
        for size in range(min(4, len(words)), 0, -1):
            said = " ".join(words[:size])
            if said in names and said != own and len(said) > 2:
                return said
        return ""

    rows = []
    for key, products in of.items():
        if len(products) < 12:
            continue
        name = written[key].most_common(1)[0][0]
        own = spoken(name)
        said = sum(bool(own) and own in plain(product.title) for product in products)
        first = sum(bool(own) and own.split()[0] in plain(product.title).split() for product in products)
        others = Counter(filter(None, (opens_with(product.title, own) for product in products)))
        rows.append((len(products), name, said, first, sum(others.values()), others.most_common(6), Counter(str((product.raw or {}).get("merchant_name") or "") for product in products).most_common(2), products))
    rows.sort(key=lambda row: -row[0])
    print(f"BRANDS columns with 12 products or more: {len(rows)}; products with no brand column: {len(of.get('', ()))}")
    odd = [row for row in rows if row[2] < 0.1 * row[0] and row[3] < 0.1 * row[0]]
    print(f"BRANDS their titles do not say them: {len(odd)}, {sum(row[0] for row in odd)} products")
    for number, name, said, _first, opened, others, shops, products in odd[:170]:
        print(f"O|{name}|{number}|{said} say it|{opened} open with another's|{others[:4]}|{shops}|{products[0].title[:60]}")
    # The first words of the titles under the columns that are plainly a seller's.
    sellers = [row for row in odd if row[4] >= 0.15 * row[0] or re.search(r"(?i)shop|beauty|fragrance|bargain|gadget|uk\b|store|deals|sales|direct|warehouse", row[1])]
    for number, name, _said, _first, _opened, _others, _shops, products in sellers[:40]:
        two = Counter(" ".join(plain(product.title).split()[:2]) for product in products)
        print(f"S|{name}|{number}|" + ";".join(f"{words}:{count}" for words, count in two.most_common(130)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
