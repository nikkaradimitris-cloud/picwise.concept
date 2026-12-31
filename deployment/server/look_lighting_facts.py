"""What the titles of lights say of themselves that a buyer chooses by: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_lighting_facts.py ROOT

The pages of tyres, mattresses and laptops say under each title what tells it from the next one, and what each size costs; those of lights
say nothing. For each page of lights: how many titles say an IP number, a diameter, a height, a width, a base (E27, GU10), how many bulbs,
a wattage, a sensor; and what the products of each IP number and each base cost in the middle. Counts and prices alone. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

FACTS = {
    "ip": re.compile(r"\bIP\s?(\d{2})\b", re.I),
    "across": re.compile(r"(?:Ø|dia(?:meter)?\.?)\s*(\d{1,3}(?:[.,]\d)?)\s*(cm|mm)|\b(\d{2,3})\s?mm (?:round|flush)", re.I),
    "high": re.compile(r"\bheight\s+(\d{1,3}(?:[.,]\d)?)\s*cm|\b(\d{1,3}(?:[.,]\d)?)\s*cm high", re.I),
    "wide": re.compile(r"\b(?:width|length|wide)\s+(\d{1,3}(?:[.,]\d)?)\s*cm|\b(\d{1,3}(?:[.,]\d)?)\s*cm (?:W\b|wide|long)", re.I),
    "cm": re.compile(r"\b\d{1,3}(?:[.,]\d)?\s*cm\b", re.I),
    "base": re.compile(r"\b(E14|E27|G9|GU10|G4|GX53|B22|G13|R7s)\b", re.I),
    "bulbs": re.compile(r"\b(\d{1,2})[- ](?:bulb|light|lt|head|lamp|arm)s?\b", re.I),
    "watts": re.compile(r"\b(\d{1,3}(?:[.,]\d)?)\s?W\b"),
    "sensor": re.compile(r"\b(sensor|PIR|motion)\b", re.I),
    "led": re.compile(r"\bLED\b"),
    "kelvin": re.compile(r"\b(\d[,.]?\d00)\s?K\b|\b(warm|cool|daylight|neutral) white\b|\bCCT\b", re.I),
    "dimmable": re.compile(r"\bdimm", re.I),
}


def main(root: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_search import resolve_live_search

    resolve_live_search("kettle")
    for query in ("wall light", "outdoor wall light", "ceiling light", "pendant light", "table lamp", "floor lamp", "spotlight", "downlight", "chandelier", "outdoor light", "bathroom light", "led ceiling light", "flush ceiling light", "picture light"):
        answer = resolve_live_search(query, shown=100_000)
        products = tuple(answer.provider_feed_selected_products or ()) + tuple(answer.provider_feed_more_products or ())
        rows = [(str(product.get("title") or ""), parse_price_amount(str(product.get("price_text") or "")) or 0.0) for product in products]
        if not rows:
            continue
        shares = {name: sum(1 for title, _ in rows if pattern.search(title)) for name, pattern in FACTS.items()}
        print(f"F|{query}|{len(rows)}|" + " ".join(f"{name} {100 * count // len(rows)}%" for name, count in shares.items()))
        for name in ("ip", "base"):
            groups = defaultdict(list)
            for title, price in rows:
                found = FACTS[name].search(title)
                if found and price:
                    groups[found.group(1).upper()].append(price)
            print(f"   {name}: " + " ; ".join(f"{group} {len(prices)} £{statistics.median(prices):.0f}" for group, prices in sorted(groups.items(), key=lambda pair: -len(pair[1]))[:8]))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
