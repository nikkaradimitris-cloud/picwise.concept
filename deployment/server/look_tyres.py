"""How a tyre's size is said by a shop whose titles leave it out: a read-only look (2026-12-26).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_tyres.py

For the tyres whose title has no size: which column says it, its forms, whether one size alone is said, and
how many tyres of the two shops share a barcode or a size. Texts as the site may show them; never a link,
an id or a barcode. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
SIZE = re.compile(r"(?<![\d.,])(\d{2,3})\s*/\s*(\d{2,3})\s*[- ]?\s*(Z?R[F]?|B|-)?\s*(\d{2})(C?)(?![\d/])", re.I)
WORDS = re.compile(r"(?i)\b(winter|all[- ]?season|summer|run[- ]?flat|suv|van|4x4|snow|extra load|xl)\b")


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    columns, forms, many, words, shown = Counter(), Counter(), Counter(), Counter(), 0
    keys = Counter()
    sizes = defaultdict(Counter)
    barcodes = defaultdict(set)
    lengths = Counter()
    for product, kinds, non_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if non_new or not {"tyres", "motorcycle_tyres"} & set(kinds):
            continue
        raw = product.raw or {}
        shop = str(raw.get("merchant_name") or "")
        code = str(raw.get("ean") or raw.get("gtin") or raw.get("product_GTIN") or "").lstrip("0")
        if code:
            barcodes[code].add(shop)
        in_title = SIZE.search(product.title)
        if in_title:
            sizes[f"{in_title.group(1)}/{in_title.group(2)} {in_title.group(4)}"][shop] += 1
            continue
        said = [key for key, value in raw.items() if isinstance(value, str) and "link" not in key and "url" not in key and SIZE.search(value)]
        for key in said:
            columns[(shop, key)] += 1
        keys.update((shop, key) for key, value in raw.items() if value)
        text = str(raw.get("description") or raw.get("product_short_description") or "")
        lengths[(shop, min(len(text) // 100 * 100, 1000))] += 1
        found = {match.group(0) for match in SIZE.finditer(text)}
        many[(shop, len(found))] += 1
        for match in list(SIZE.finditer(text))[:1]:
            forms[(shop, re.sub(r"\d", "9", match.group(0)))] += 1
            sizes[f"{match.group(1)}/{match.group(2)} {match.group(4)}"][shop] += 1
        for word in WORDS.findall(text):
            words[(shop, word.lower())] += 1
        if zlib.crc32(product.title.encode()) % 61 == 0 and shown < 34 and shop:
            shown += 1
            safe = re.sub(r"https?://\S+", "[link]", re.sub(r"<[^>]*>", " ", text))
            print(f"{shop[:10]} | {product.title} | brand {product.brand} | type {str(raw.get('product_type') or '')[:80]} | mpn {'yes' if raw.get('mpn') else 'no'} | {safe[:420]}")
    print("columns that say a size", columns.most_common(12))
    print("the columns filled", [(shop[:8], key, count) for (shop, key), count in keys.most_common(60)])
    print("how a size is written there", forms.most_common(20))
    print("how many different sizes one text says", many.most_common(12))
    print("lengths", sorted(lengths.items())[:24])
    print("words of the season", words.most_common(20))
    both = [(size, counts) for size, counts in sizes.items() if len(counts) > 1]
    print("sizes", len(sizes), "of both shops", len(both))
    print("; ".join(f"{size} {'+'.join(str(n) for n in counts.values())}" for size, counts in sorted(both, key=lambda row: -sum(row[1].values()))[:150]))
    print("barcodes", len(barcodes), "at both shops", sum(1 for shops in barcodes.values() if len(shops) > 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
