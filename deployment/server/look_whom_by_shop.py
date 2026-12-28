"""Whom the shown products are for, by shop, as their titles say it; and the games by their machine: a read-only look (28/12/2026).
Shops' names, kinds, words of titles and counts only. Always exits 0.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_whom_by_shop.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

MEN = re.compile(r"(?<!\w)(?:men|mens|men's|gents|male)(?!\w)", re.I)
WOMEN = re.compile(r"(?<!\w)(?:women|womens|women's|ladies|female)(?!\w)", re.I)
CHILD = re.compile(r"(?<!\w)(?:boys?|girls?|kids?|juniors?|children|childrens|baby|toddlers?)(?!\w)", re.I)
MACHINES = {
    "ps1": r"\bps1\b|playstation 1\b", "ps2": r"\bps ?2\b|playstation 2\b", "ps3": r"\bps ?3\b|playstation 3\b", "ps4": r"\bps ?4\b|playstation 4\b",
    "ps5": r"\bps ?5\b|playstation 5\b", "psp": r"\bpsp\b", "vita": r"\bvita\b", "xbox 360": r"xbox 360", "xbox one": r"xbox one", "xbox series": r"xbox series",
    "wii u": r"\bwii ?u\b", "wii": r"\bwii\b(?! ?u\b)", "3ds": r"\b3ds\b", "ds": r"nintendo ds|\bnds\b|\(ds\)", "gamecube": r"gamecube", "switch 2": r"switch 2\b",
    "switch": r"\bswitch\b(?! 2\b)", "pc": r"\(pc[^)]*\)|\bpc download\b",
}


def main() -> int:
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    worn = {name for name, concept in get_product_concepts_by_id().items() if concept.mega_category_id in {
        "clothing_apparel_workwear", "footwear_shoes_sneakers_boots", "jewelry_watches_bags_fashion_accessories"}}
    said: dict[str, Counter] = defaultdict(Counter)
    kinds_of: dict[str, Counter] = defaultdict(Counter)
    none_of: dict[str, list] = defaultdict(list)
    machines: dict[str, Counter] = defaultdict(Counter)
    names = {}
    for product, kinds, fields in zip(prepared.products, prepared.kinds, prepared.search_fields):
        title = product.title
        shop = str((product.raw or {}).get("merchant_name") or getattr(product, "merchant_name", "") or fields.get("merchant") or "?")
        own = [kind for kind in kinds if kind in worn]
        if own:
            whom = "men" if MEN.search(title) and not WOMEN.search(title) else "women" if WOMEN.search(title) and not MEN.search(title) else "both" if MEN.search(title) else "child" if CHILD.search(title) else "none"
            said[shop][whom] += 1
            kinds_of[shop][own[0]] += 1
            if whom == "none" and len(none_of[shop]) < 5:
                none_of[shop].append(title[:60])
        for machine, words in MACHINES.items():
            if re.search(words, title, re.I):
                game = [kind for kind in kinds if kind.endswith("game")]
                machines[machine][",".join(game) or ",".join(k for k in kinds if not k.startswith("__")) or "-"] += 1
    for shop, counts in sorted(said.items(), key=lambda pair: -sum(pair[1].values())):
        if sum(counts.values()) >= 25:
            print(f"B| {shop} | {dict(counts.most_common())} | {dict(kinds_of[shop].most_common(7))} | {' ¦ '.join(none_of[shop])}")
    for machine, counts in machines.items():
        print(f"B# {machine}: {sum(counts.values())} | {dict(counts.most_common(6))}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
