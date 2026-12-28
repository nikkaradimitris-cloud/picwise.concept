"""The signs of a sale, a delivery or a stock that a shop leaves in its titles: a read-only look (28/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_sale_signs.py

By sign and shop, with examples; titles as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
SIGNS = (
    "black friday", r"\bbf\b", r"cyber (?:monday|week|sale|deal)", r"boxing day", r"(?:january|winter|summer|christmas|xmas|flash|mega|big|end of season) (?:sale|deal|offer)s?",
    r"\bsale\b", r"clearance", r"special offers?", r"\boffers?\b", r"\bdeals?\b", r"limited time", r"\d+\s?% off", r"half price", r"free (?:uk )?(?:delivery|shipping|postage|p&p)",
    r"best ?sell(?:er|ing)", r"new arrivals?", r"\bpromo\w*", r"discount(?!\s+golf)", r"\breduced\b", r"\bsave (?:£|up|\d)", r"pre[- ]?orders?", r"\b(?:in|uk) stock\b", r"next day",
    r"\bnew!?$", r"^new\b", r"out of stock", r"discontinued", r"last (?:one|few|chance)", r"ex[- ]display", r"\bhot\b(?! (?:plate|tub|water|air|pink|wheels|drink|chocolate|dog|pot|sauce|melt|glue|wire|swap|shoe|toddy|rod|cross|stone|rollers?|brush|pants|toys))",
    r"\bfree gift", r"\bgift with", r"buy (?:one|1|2|two)", r"\bbogof\b", r"3 for 2", r"!{1,}", r"\*{2,}", r"★|☆|✓|🔥|⭐",
)


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    signs = [(sign, re.compile(sign, re.IGNORECASE)) for sign in SIGNS]
    found: dict[tuple[str, str], list[str]] = defaultdict(list)
    for product in prepared.products:
        shop = str((product.raw or {}).get("merchant_name") or "")
        for sign, mark in signs:
            if mark.search(product.title):
                found[(sign, shop)].append(product.title)
                break
    for (sign, shop), titles in sorted(found.items(), key=lambda row: (SIGNS.index(row[0][0]), -len(row[1]))):
        if len(titles) < 2 and sign in (r"\bnew!?$", r"^new\b", r"!{1,}"):
            continue
        print(f"SIGN {sign} | {shop[:24]} | {len(titles)} | " + " ## ".join(title[:110] for title in titles[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
