"""Products read as a console's game whose title says nothing of one, with what their shop files them under (1 January 2027). Read-only; titles and shelves.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_misread.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)

    says = re.compile(r"(?i)\b(?:ps ?[1-5]|ps ?vita|psp|xbox|switch|nintendo|wii|3?ds|n64|gamecube|game ?boy|pc|mac|playstation|games?|steam|sega|dlc|download|videogame|sealed|edition|amiibo|dreamcast|mega drive)\b")
    shelves: Counter[str] = Counter()
    for place, product in enumerate(prepared.products):
        kinds = prepared.kinds[place]
        if "video_game" not in kinds:
            continue
        raw = product.raw or {}
        shelf = " > ".join(str(raw.get(key) or "") for key in ("product_type", "category", "google_product_category", "merchant_category") if raw.get(key))[:110]
        if says.search(str(product.title or "")):
            continue
        shelves[shelf] += 1
        print(f"M|{sorted(kinds)[:3]}|{product.price_text}|{str(product.title)[:90]}|{shelf}")
    for shelf, count in shelves.most_common(20):
        print(f"S|{count}|{shelf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
