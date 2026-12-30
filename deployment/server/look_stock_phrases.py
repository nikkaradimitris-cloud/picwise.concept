"""What the catalogue holds of the things a shopper types, whatever the search makes of them: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_stock_phrases.py PHRASES.json

A typed search that finds nothing is a fault only when the shops sell the thing. For each asked phrase (a pattern over the title, whole words)
the new products whose title holds it, how the catalogue files them (their kinds, their shops' types) and who sells them, with some titles.
S|label|titles|products with a kind|kinds:count|types:count|shops:count|titles. Counts, kinds, shops' names and titles as the site shows them,
never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    asked = {label: re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.IGNORECASE) for label, pattern in json.loads(Path(sys.argv[1]).read_text()).items()}
    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    found: dict[str, list[int]] = {label: [] for label in asked}
    for place, product in enumerate(prepared.products):
        title = product.title or ""
        for label, pattern in asked.items():
            if pattern.search(title):
                found[label].append(place)
    print(f"STOCK products {len(prepared.products)}, phrases asked {len(asked)}")
    for label, places in found.items():
        kinds, types, shops = Counter(), Counter(), Counter()
        with_kind = 0
        for place in places:
            product = prepared.products[place]
            raw = product.raw or {}
            held = prepared.kinds[place]
            with_kind += bool(held)
            kinds.update(held or ("-",))
            types[str(raw.get("product_type") or raw.get("category") or "-").split(">")[-1].strip()[:40]] += 1
            shops[str(raw.get("merchant_name") or "-")[:22]] += 1
        step = max(1, len(places) // 8)
        said = lambda counter, many: " ".join(f"{name}:{count}" for name, count in counter.most_common(many))
        print(f"S|{label}|{len(places)}|{with_kind}|{said(kinds, 6)}|{' ; '.join(f'{name}:{count}' for name, count in types.most_common(4))}|"
              f"{' ; '.join(f'{name}:{count}' for name, count in shops.most_common(4))}|"
              + " ¦ ".join((prepared.products[place].title or "")[:95] for place in places[::step][:8]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
