"""Which products a kind's plain word names and the kind does not hold: a read-only look
(2026-12-26: "outdoor light", "bathroom light" and "garden light" found no kind).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_kind_names.py KIND WORD[,WORD...]

For the products whose title says one of the words: how many the kind holds and how many it does
not, by the kind they were given, with their shops, types and some titles; and the two words
before the word in the titles of both, the most common first. Titles as the site shows them,
never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

for folder in (Path.cwd(), Path.cwd() / "src"):
    sys.path.insert(0, str(folder))


def main(argv: list[str]) -> int:
    kind, words = argv[0], argv[1].split(",")
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    named = re.compile(rf"\b({'|'.join(words)})\b", re.I)
    before = re.compile(rf"([a-z0-9]+)[\s-]+([a-z0-9]+)[\s-]+(?:{'|'.join(words)})\b|([a-z0-9]+)[\s-]+(?:{'|'.join(words)})\b", re.I)
    held, others, samples, shops = 0, Counter(), defaultdict(list), defaultdict(Counter)
    phrase_in, phrase_out = Counter(), Counter()
    for product, kinds, non_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if non_new or not named.search(product.title):
            continue
        shown = sorted(str(value) for value in kinds)
        phrases = {match.group(0).lower() for match in re.finditer(rf"[a-z]+[\s-]+(?:{'|'.join(words)})\b", product.title, re.I)}
        if kind in shown:
            held += 1
            phrase_in.update(phrases)
            continue
        key = ",".join(shown) or "none"
        others[key] += 1
        phrase_out.update(phrases)
        shop = str((product.raw or {}).get("merchant_name") or "")
        kept = str((product.raw or {}).get("product_type") or (product.raw or {}).get("merchant_product_category_path") or product.category_text or "")
        shops[key][shop] += 1
        if len(samples[key]) < 5 and all(shop != row[0] or len(samples[key]) < 3 for row in samples[key]):
            samples[key].append((shop, kept[:60], product.title[:80]))
    print(f"{kind}: {held} products whose title says {words} are its own; {sum(others.values())} are not")
    for key, count in others.most_common(45):
        print(f"K|{key}|{count}|{', '.join(f'{shop} {n}' for shop, n in shops[key].most_common(4))}")
        for shop, kept, title in samples[key]:
            print(f"   {shop[:18]} | {kept} | {title}")
    print("in the kind:", "; ".join(f"{phrase} {count}" for phrase, count in phrase_in.most_common(130)))
    print("not in the kind:", "; ".join(f"{phrase} {count}" for phrase, count in phrase_out.most_common(130)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
