"""Why a product stands where it stands: its kinds, the type and the shelf it was read by. A read-only look (28/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_why_kinds.py

Titles, kinds, shelves, brands, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

# What to look for: (name, words in the title, a kind it must have or "", how many at most)
ASKED = [
    ("lego", r"\blego\b", "", 40),
    ("dect", r"\bdect\b|base station", "", 14),
    ("golf boots", r"golf (?:boot|shoe)s?\b", "", 8),
    ("football boots", r"predator|indoor boots?|copa|x crazyfast", "", 12),
    ("charm", r"pendant charm|charms? only", "", 14),
    ("bluetooth", r"bluetooth[^|]{0,30}adapt|usb-bt|bluetooth [\d.]+ (?:nano|usb|mbit)", "", 14),
    ("shelf", r"\bshel(?:f|ves|ving)\b|picture rail", "shelving_unit", 70),
    ("console titles", r"\((?:ps ?\d|xbox[^)]*|nintendo[^)]*|wii[^)]*|switch)\)", "", 16),
    ("ouija", r"ouija", "", 4),
    ("percolator", r"percolator|\bmoka\b|stove ?top|espresso", "", 20),
    ("multi tool", r"multi[- ]?tool", "", 60),
    ("microderm", r"microderm", "", 6),
    ("rack", r"\brack\b", "", 30),
    ("fleece", r"fleece", "", 30),
    ("duct", r"diffuseair|dispenser fan|diffuser|duct", "", 24),
    ("aquarium", r"hydor|aquarium|fish tank", "", 12),
    ("miniature", r"miniature|28mm|tabletop", "", 30),
    ("costume", r"", "costume", 12),
    ("fancy", r"fancy dress|cosplay|costume", "", 20),
    ("foam gun", r"foam gun|sealant gun|caulk", "", 14),
    ("spokeshave", r"spokeshave", "", 4),
    ("jardin", r"secret jardin|grow tent", "", 14),
    ("steam", r"\bsteam", "", 24),
    ("trimmer", r"grass trimmer|strimmer|brush ?cutter", "", 8),
    ("inspired", r"inspired by|our impression|alternative to|smells like|\bdupe\b", "", 14),
    ("head", r"\bhead ?(?:lamp|light|torch)s?\b", "", 16),
]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    asked = [(name, re.compile(words, re.I), kind, most, []) for name, words, kind, most in ASKED]
    many = Counter()
    for product, kinds, fields in zip(prepared.products, prepared.kinds, prepared.search_fields):
        for name, words, kind, most, rows in asked:
            if (not kind or kind in kinds) and words.search(product.title):
                many[name] += 1
                if len(rows) < most:
                    rows.append(f"W|{name}|{','.join(k for k in kinds if not k.startswith('__')) or '-'}|{product.title[:100]}|{str((product.raw or {}).get('merchant_name') or '')[:16]}"
                                f"|type {str(fields.get('product_type') or '')[-60:]}|shelf {str(product.category_text or '')[-80:]}|brand {str(fields.get('brand') or '')[:20]}")
    for name, _words, _kind, _most, rows in asked:
        print(f"W## {name}: {many[name]}")
        print("\n".join(rows))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
