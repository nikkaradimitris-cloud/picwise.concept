"""What each kind's products are called, for choosing the pages for Google by hand: a read-only look
(owner, 2026-12-25: «δες πόσες υποκατηγορίες έχει», «τα χαμηλά λέξεις κλειδιά»).

    look_page_facets.py CATALOGUE [--more CATALOGUE] [--most 90] [--kinds a,b,c]

For each kind with `LEAST` products or more: how many, their shops, the share of the largest, the
middle price; then the words of one, two and three that its titles carry, from `LEAST` products of two
shops or more with none over `MOST_OF_ONE`, the most products first. Words naming the same products
as longer ones are left to those. Titles' words, counts and shops' names only. Always exits 0.
"""
from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

LEAST = 8
MOST_OF_ONE = 0.7
_EDGE = frozenset("the and for with of in on to a an by from your our or at as is it x no new uk free".split())


def _ready() -> None:
    root = Path(__file__).resolve().parents[2]
    for folder in (root, root / "src", root / "deployment" / "server"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


class One:
    __slots__ = ("shop", "price", "kinds", "words", "brand")

    def __init__(self, shop, price, kinds, words, brand) -> None:
        self.shop, self.price, self.kinds, self.words, self.brand = shop, price, kinds, words, brand


def read(path: Path) -> list[One]:
    from picwise_nlu.concept_understanding import normalize_understanding_text
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure

    prepared = read_prepared_catalogue_to_measure(path)
    if prepared is None:
        print(f"{path.name}: not a prepared catalogue")
        return []
    rows = []
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if not_new:
            continue
        raw = product.raw if isinstance(product.raw, dict) else {}
        rows.append(One(
            " ".join(str(extract_merchant_name(raw) or "").split()),
            parse_price_amount(str(product.price_text or "")) or 0.0,
            frozenset(kind for kind in kinds if not kind.startswith("__")),
            tuple(normalize_understanding_text(str(product.title or "")).split()),
            frozenset(normalize_understanding_text(str(product.brand or "")).split()),
        ))
    return rows


def grams(row: One) -> set[tuple[str, ...]]:
    words = row.words
    found = set()
    for size in (1, 2, 3):
        for start in range(len(words) - size + 1):
            gram = words[start:start + size]
            if gram[0] in _EDGE or gram[-1] in _EDGE or any(word in row.brand for word in gram):
                continue
            if size == 1 and (len(gram[0]) < 3 or gram[0].isdigit()):
                continue
            if all(word.isdigit() for word in gram):
                continue
            found.add(gram)
    return found


def main(argv: Iterable[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--more", type=Path, action="append", default=[])
    parser.add_argument("--most", type=int, default=90)
    parser.add_argument("--kinds", default="")
    args = parser.parse_args(list(argv))
    _ready()
    today = read(args.catalogue)
    rows = list(today)
    for path in args.more:
        rows += read(path)
    first = len(today)
    by_kind: dict[str, list[int]] = defaultdict(list)
    for place, row in enumerate(rows):
        for kind in row.kinds:
            by_kind[kind].append(place)
    wanted = {name.strip() for name in args.kinds.split(",") if name.strip()}
    print(f"{first:,} products today, {len(rows) - first:,} about to come in")
    for kind in sorted(by_kind, key=lambda name: -len(by_kind[name])):
        places = by_kind[kind]
        if len(places) < LEAST or (wanted and kind not in wanted):
            continue
        shops = Counter(rows[place].shop for place in places)
        prices = [rows[place].price for place in places if rows[place].price]
        top = shops.most_common(1)[0]
        here = sum(1 for place in places if place < first)
        print(f"\n# {kind}: {len(places):,} (today {here:,}); {len(shops)} shops, "
              + ", ".join(f"{name} {count}" for name, count in shops.most_common(4))
              + f"; middle £{statistics.median(prices) if prices else 0:,.0f}")
        if len(shops) < 2 or top[1] > 0.9 * len(places):
            continue
        found: dict[tuple[str, ...], list[int]] = defaultdict(list)
        for place in places:
            for gram in grams(rows[place]):
                found[gram].append(place)
        kept = []
        for gram, held in found.items():
            if len(held) < LEAST or len(held) > 0.9 * len(places):
                continue
            counted = Counter(rows[place].shop for place in held)
            if len(counted) < 2 or max(counted.values()) > MOST_OF_ONE * len(held):
                continue
            kept.append((gram, held, counted))
        kept.sort(key=lambda item: (-len(item[1]), -len(item[0]), item[0]))
        # A word whose products a longer name of the kept ones holds nearly all of is that name's.
        longer: dict[str, list[tuple[tuple[str, ...], int]]] = defaultdict(list)
        for gram, held, _counted in kept:
            if len(gram) > 1:
                for word in gram:
                    longer[word].append((gram, len(held)))
        lines = []
        for gram, held, counted in kept:
            if any(len(other) > len(gram) and count >= 0.85 * len(held)
                   and any(other[i:i + len(gram)] == gram for i in range(len(other) - len(gram) + 1))
                   for other, count in longer.get(gram[0], ())):
                continue
            here = sum(1 for place in held if place < first)
            price = [rows[place].price for place in held if rows[place].price]
            lines.append(f"{' '.join(gram)} {len(held)}{'' if here == len(held) else f'({here})'}/{len(counted)}"
                         f" {100 * max(counted.values()) // len(held)}% £{statistics.median(price) if price else 0:.0f}")
            if len(lines) >= args.most:
                break
        print("  " + "; ".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
