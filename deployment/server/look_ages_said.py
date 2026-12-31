"""How the shops say for what age a game or a toy is, counted on the prepared catalogue (1 January 2027). Read-only; titles and prices only.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_ages_said.py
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
    kinds_asked = {
        "video games": {"video_game", "ps5_game", "ps4_game", "xbox_game", "xbox_series_game", "xbox_one_game", "switch_game", "switch_2_game", "pc_game"},
        "toys": {"toy", "soft_toy", "doll", "playset", "playhouse", "lego", "building_blocks", "ride_on_car"},
        "board and card games": {"board_game", "card_game"},
        "jigsaw puzzles": {"jigsaw_puzzle"},
        "bicycles, scooters, helmets": {"bicycle", "e_bike", "scooter", "e_scooter", "helmet", "bicycle_helmet", "life_jacket"},
    }
    says = {
        "pegi": re.compile(r"\bpegi\b.{0,24}", re.I),
        "age or rated": re.compile(r"(?:\bage rating\b|\brated\b|\bcertificate\b).{0,24}", re.I),
        "18+": re.compile(r"(?<!\d)18\s?\+.{0,20}"),
        "boy or girl in the title": re.compile(r"(?<!\w)(?:boys?|girls?)(?!\w)", re.I),
    }
    for name, kinds in kinds_asked.items():
        rows = [product for place, product in enumerate(prepared.products) if set(prepared.kinds[place]) & kinds]
        described = [str((product.raw or {}).get("description") or "") for product in rows]
        print(f"== {name}: {len(rows)} products, {sum(bool(text.strip()) for text in described)} with a description; shops {Counter(str(product.provider_name if hasattr(product, 'provider_name') else '') for product in rows).most_common(2)}")
        for what, pattern in says.items():
            texts = [str(product.title or "") for product in rows] if "title" in what else [f"{product.title}. {text}" for product, text in zip(rows, described)]
            found = [match.group(0) for text in texts for match in [pattern.search(text)] if match]
            print(f"   {what}: {len(found)}; {Counter(' '.join(one.split())[:34].lower() for one in found).most_common(6)}")
        for product, text in list(zip(rows, described))[:: max(1, len(rows) // 5)][:5]:
            print(f"   . {str(product.title)[:70]} | {' '.join(text.split())[:230]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
