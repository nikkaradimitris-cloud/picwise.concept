"""The names of the tyres the shops sell, each once, and the sizes no pattern read: a read-only look
(2026-12-26), so that a winter tyre is known by its maker's own name for it.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_tyres.py

Then how a ring shop says whom its rings are for. Texts as the site shows them; never a link, an id or a
barcode. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
SIZE = re.compile(r"(?<![\w.,/])\d{2,3}\s*/\s*\d{2,3}\s*-?\s*(?:z?rf?|b|d)?\s*-?\s*\d{2}c?(?![\w.,/])", re.I)


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    names = defaultdict(Counter)
    unread = Counter()
    long_ones = []
    marks = Counter()
    rings = []
    for product, kinds, non_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if non_new:
            continue
        raw = product.raw or {}
        shop = str(raw.get("merchant_name") or "")
        if shop.startswith("Stattics") and len(rings) < 6:
            rings.append({key: (value[:60] if isinstance(value, str) else value) for key, value in raw.items() if "link" not in key and "url" not in key and "id" not in key.split("_") and key not in {"ean", "gtin", "product_GTIN", "description"}})
        if not {"tyres", "motorcycle_tyres"} & set(kinds):
            continue
        brand = " ".join(str(product.brand or "").lower().split())
        title = product.title
        said = str(raw.get("description") or "") if shop == "Tyres UK" else title
        if shop == "Tyres UK":
            if len(said) > 30:
                long_ones.append(said[:80])
            for mark in re.findall(r"[A-Za-z/()+*]+", SIZE.sub(" ", said)):
                marks[mark] += 1
        if not SIZE.search(said):
            unread[re.sub(r"\d", "9", re.sub(r"^.*\(", "(", said))[:40]] += 1
        name = re.sub(r"\s*\(.*$", "", title).strip().lower()
        if name.startswith(brand):
            name = name[len(brand):].strip()
        names[brand][name] += 1
    for brand, held in sorted(names.items(), key=lambda row: -sum(row[1].values())):
        print(f"B|{brand}|{sum(held.values())}|" + "; ".join(f"{name} {count}" for name, count in held.most_common()))
    print("sizes no pattern read", unread.most_common(60))
    print("longer than 30", long_ones[:12])
    print("marks beside the size", marks.most_common(60))
    print("rings", *rings, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
