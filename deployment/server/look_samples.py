"""How the shops' titles are written for a few kinds, to read their measures rightly: a read-only look
(2026-12-26: tyres by size, memory cards by form, rings for men).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_samples.py

Titles, types and shelves as the site shows them; never a link or an id. Always exits 0.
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

SAMPLES = {  # kind: (how many of each shop, only titles that say)
    "tyres": (14, ""), "winter_tyres": (8, ""), "motorcycle_tyres": (8, ""), "memory_card": (14, "(?i)micro|sd"),
    "ring": (6, ""), "laptop": (10, ""), "monitor": (10, ""), "storage_drive": (10, ""), "ram_memory": (10, ""),
    "television": (8, ""), "printer": (8, ""), "network_switch": (8, ""), "power_supply": (6, ""), "watch": (8, ""), "perfume": (6, ""),
}
SIZE = re.compile(r"(?<!\d)(\d{3})\s*/\s*(\d{2})\s*[- ]?\s*(Z?R[F]?)\s*(\d{2})(C?)(?!\d)", re.I)


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shown = defaultdict(Counter)
    lines = defaultdict(list)
    sizes, forms, unread, size_shops = Counter(), Counter(), [], defaultdict(set)
    for product, kinds, non_new, fields in zip(prepared.products, prepared.kinds, prepared.non_new, prepared.search_fields):
        if non_new:
            continue
        shop = str((product.raw or {}).get("merchant_name") or "")
        for kind, (each, only) in SAMPLES.items():
            if kind in kinds and shown[kind][shop] < each and (not only or re.search(only, product.title)):
                # Spread over the shop's own list, not its first lines alone.
                if zlib.crc32(product.title.encode()) % 7:
                    continue
                shown[kind][shop] += 1
                lines[kind].append(f"{shop[:18]} | {product.title[:120]} | type {str(fields.get('product_type') or '')[:60]} | shelf {str(product.category_text or '')[-70:]} | brand {str(fields.get('brand') or '')[:20]}")
        if {"tyres", "motorcycle_tyres"} & set(kinds):
            found = SIZE.search(product.title)
            if found:
                sizes[f"{found.group(1)}/{found.group(2)} R{found.group(4)}{found.group(5).upper()}"] += 1
                size_shops[f"{found.group(1)}/{found.group(2)} R{found.group(4)}{found.group(5).upper()}"].add(shop)
                forms[(shop[:12], re.sub(r"\d", "9", found.group(0)))] += 1
            elif len(unread) < 40:
                unread.append(f"{shop[:12]}: {product.title[:100]}")
    for kind, rows in lines.items():
        print(f"## {kind}")
        print("\n".join(sorted(rows)))
    print("## tyre sizes as written", forms.most_common(30))
    print("## tyres whose size was not read", *unread, sep="\n")
    print("## sizes", len(sizes), "of two shops", sum(1 for size in sizes if len(size_shops[size]) > 1))
    print("; ".join(f"{size} {count}/{len(size_shops[size])}" for size, count in sizes.most_common(260)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
