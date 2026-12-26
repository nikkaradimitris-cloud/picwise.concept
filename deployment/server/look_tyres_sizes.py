"""Tyres UK's tyres whose name still says no size, and why; and the titles of the catalogue that end in the
middle of a sign: a read-only look (2026-12-26, after the categories' pages went up).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_tyres_sizes.py

Texts as the site shows them; never a link, an id or a barcode. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
SIZE = re.compile(r"(?<![\w.,/])\d{2,3}(?:\s*/\s*\d{2,3})?\s*-?\s*(?:z?rf?|b|d|v|h|s)?\s*-?\s*\d{2}(?:\.\d)?c?(?![\w.,/])", re.I)


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.awin_adapter import _OF_A_SIZE_RE, _RIM_RE
    from picwise_providers.normalization import readable_title

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    why, samples, shelves, cut, shops = Counter(), {}, Counter(), [], Counter()
    all_of, with_size = 0, 0
    for product, kinds in zip(prepared.products, prepared.kinds):
        raw = product.raw or {}
        shop = str(raw.get("merchant_name") or raw.get("advertiser_name") or "")
        shops[shop] += 1
        if readable_title(product.title) != " ".join(product.title.split()):
            cut.append((shop, product.title[-40:], readable_title(product.title)[-30:]))
        if shop != "Tyres UK":
            continue
        all_of += 1
        said = " ".join(str(raw.get("description") or "").split())
        if SIZE.search(product.title):
            with_size += 1
            continue
        parts = said.split()
        reason = ("no description" if not said else "long" if len(said) > 30 else
                  "shelf " + product.category_text[-50:] if "tires" not in product.category_text.lower() else
                  "no rim" if not any(_RIM_RE.match(part) for part in parts) else
                  "a word that is no size: " + " ".join(sorted({part for part in parts if not _OF_A_SIZE_RE.match(part)})) if not all(_OF_A_SIZE_RE.match(part) for part in parts)
                  else "other")
        why[reason] += 1
        samples.setdefault(reason, []).append(f"{product.brand} | {product.title} | {said[:70]} | {sorted(kinds)}")
    print(f"Tyres UK: {all_of} products, {with_size} with a size in their name")
    for reason, count in why.most_common(40):
        print(f"  {count:5d}  {reason}")
        for line in samples[reason][:4]:
            print(f"           {line}")
    print(f"titles that end in the middle of a sign: {len(cut)}; by shop {Counter(row[0] for row in cut).most_common(8)}")
    for shop, before, after in cut[:25]:
        print(f"  {shop}: …{before!r} -> …{after!r}")
    print("shops of the catalogue:", len(shops))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
