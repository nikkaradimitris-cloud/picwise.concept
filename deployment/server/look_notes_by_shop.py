"""Which shops the night's falls and rises are of, and which began on the last night: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_PRICE_NOTES_FILE=... look_notes_by_shop.py "MyBeauty.Boutique" ...

Prints counts by shop, and of the named shops a few products with their runs: titles, prices and nights; never an address or an id.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(asked: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.price_history import DOWN, UP, read_price_notes

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    print(f"the notes of {notes.night}, {len(notes):,}; the catalogue of {held.prepared_at:%d/%m %H:%M} UTC, {len(held.products):,} products")
    down, up, new_down, new_up, noted, runs1 = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    examples: dict[str, list[str]] = {}
    for product in held.products:
        shop = str(extract_merchant_name(product.raw) or "").strip()
        note = notes.note(shop, product.provider_product_id)
        if note is None:
            continue
        noted[shop] += 1
        runs1[shop] += len(note.runs) == 1 and note.runs[0].nights <= 1
        if note.kind == DOWN:
            down[shop] += 1
            new_down[shop] += note.since == notes.night
        elif note.kind == UP:
            up[shop] += 1
            new_up[shop] += note.since == notes.night
        if shop in asked and len(examples.setdefault(shop, [])) < 6:
            told = " , ".join(f"{run.nights}n £{run.pence / 100:.2f}" for run in note.runs[-4:])
            examples[shop].append(f"     {note.kind} | now {product.price_text} | {told} | {str(product.title or '')[:70]}")
    print(f"down {sum(down.values()):,}, of the last night {sum(new_down.values()):,} | up {sum(up.values()):,}, of the last night {sum(new_up.values()):,}")
    for name, counted, new in (("down", down, new_down), ("up", up, new_up)):
        print(f"{name}:")
        for shop, count in counted.most_common(22):
            print(f"  {count:5,} of {noted[shop]:6,} | of the last night {new[shop]:5,} | {shop}")
    print("a history of one night only:")
    for shop, count in runs1.most_common(14):
        if count:
            print(f"  {count:5,} of {noted[shop]:6,} | {shop}")
    for shop in asked:
        print(f"{shop}: {noted[shop]:,} with a history, {down[shop]} down, {up[shop]} up")
        for line in examples.get(shop, ()):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
