"""How many pages for Google the catalogue can carry today, and which come first: a read-only look
(owner, 2026-12-25: «Μέσα στο πλάνο σου δεν βλέπω τα pages έχουμε πει ότι κινούμαστε και μέσω seo»,
«χτυπάμε τα χαμηλά λέξεις κλειδιά και ότι θα γίνουνε pages για όλο το site σταδιακά»).

    look_google_pages.py CATALOGUE [--more CATALOGUE] [--paying "Shop" ...] [--kinds 60] [--page kind:word ...]

A page answers a distinct set of products, never a wording (docs/PICWISE_GOOGLE_PAGES_SPEC.md,
section 1), and goes to Google only past the strategy's gate of 27/11: a list page with at least
`LEAST` products from at least `SHOPS` shops, no shop over `MOST_OF_ONE` of them. Counted here:

1. the kinds' own pages ("office chair");
2. the pages of a kind with one property: a brand's ("Dell laptop"), or a word or a measure the
   titles carry ("27 inch monitor", "3 seater sofa"), each only when its set of products is its own
   (under `OWN` of the kind's) and past the gate; two words that name the same products count once;
3. the products two shops or more sell, by their code: a page with every price.

Then the kinds past the gate, those whose products cost £80 or more first (the owner's rule of
13/11 for the first batch), with their shops and the share of their products the shops that pay
hold; the first properties of the first kinds; and how far the shops that pay carry the pages alone
(the owner, the same day: the shops that do not pay replaced by those that do).

`--more`, a second prepared catalogue counted beside the first: the shops about to come in. Counts,
kinds, words of titles and shops' names; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import argparse
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

LEAST = 8
SHOPS = 3
MOST_OF_ONE = 0.6
OWN = 0.8
DEAR = 80.0
# A word of a title says a property only when it is one: these are none.
_NOT_A_PROPERTY = frozenset("""
the and for with of in on to a an by from your our new free uk set pack pcs piece pieces x plus pro max mini series model type
edition version quality premium style design home house black white grey gray silver gold red blue green brown beige cream
pink purple yellow orange navy multicolour multicolor natural size small medium large xl xxl s m l one single double
seater seat inch inches litre litres drawer drawers door doors delivery stock warranty year years mens men women womens ladies unisex adult adults item range collection classic modern
""".split()) - {"single", "double"}
_MEASURE = re.compile(r"\b(\d+(?:\.\d+)?)\s*-?\s*(\"|''|inch(?:es)?|in|l|litres?|w|kw|v|gb|tb|kg|cm|mm|m|ft|seater|seat|drawers?|doors?"
                      r"|hz|mah|person|lumens?|lm|k)(?![a-z])", flags=re.IGNORECASE)
_UNIT = {"\"": "inch", "''": "inch", "in": "inch", "inches": "inch", "litre": "l", "litres": "l", "seat": "seater",
         "drawers": "drawer", "doors": "door", "lumen": "lm", "lumens": "lm"}


def _ready() -> None:
    root = Path(__file__).resolve().parents[2]
    for folder in (root, root / "src"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


class Row:
    __slots__ = ("shop", "price", "kinds", "code", "words", "brand", "title")

    def __init__(self, shop: str, price: float, kinds: frozenset[str], code: str, words: frozenset[str], brand: str,
                 title: str) -> None:
        self.shop, self.price, self.kinds, self.code, self.words, self.brand = shop, price, kinds, code, words, brand
        self.title = title


def properties_of(title: str, brand: str) -> frozenset[str]:
    """The measures and words of a title a page could be about, folded."""
    from picwise_nlu.concept_understanding import normalize_understanding_text

    found = set()
    for number, unit in _MEASURE.findall(title):
        unit = unit.lower()
        found.add(f"{number.rstrip('0').rstrip('.') if '.' in number else number} {_UNIT.get(unit, unit)}")
    own = set(normalize_understanding_text(brand).split())
    for word in normalize_understanding_text(title).split():
        if len(word) > 2 and word.isalpha() and word not in _NOT_A_PROPERTY and word not in own:
            found.add(word)
    return frozenset(found)


def rows_of(path: Path) -> list[Row]:
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure
    from picwise_providers.product_identity import same_product_key

    prepared = read_prepared_catalogue_to_measure(path)
    if prepared is None:
        print(f"{path.name}: not a prepared catalogue")
        return []
    rows = []
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if not_new:
            continue
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        brand = " ".join(str(product.brand or "").split())
        rows.append(Row(
            shop=" ".join(str(extract_merchant_name(raw) or "").split()),
            price=parse_price_amount(str(product.price_text or "")) or 0.0,
            kinds=frozenset(kind for kind in kinds if not kind.startswith("__")),
            code=same_product_key(raw, brand=brand),
            words=properties_of(str(product.title or ""), brand),
            brand=brand.casefold(),
            title=" ".join(str(product.title or "").split()),
        ))
    return rows


def passes(shops: Counter) -> bool:
    count = sum(shops.values())
    return count >= LEAST and len(shops) >= SHOPS and max(shops.values()) <= MOST_OF_ONE * count


def property_pages(members: Sequence[Row], own_words: frozenset[str]) -> tuple[list, list]:
    """The kind's pages of one property past the gate: (word, products) and (brand, products)."""
    by_word: dict[str, list[int]] = defaultdict(list)
    by_brand: dict[str, list[int]] = defaultdict(list)
    for place, row in enumerate(members):
        for word in row.words:
            by_word[word].append(place)
        if row.brand and row.brand != row.shop.casefold():
            by_brand[row.brand].append(place)

    def kept(groups: Mapping[str, list[int]]) -> list[tuple[str, int, int]]:
        found, seen = [], []
        for name, places in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])):
            if len(places) < LEAST or len(places) > OWN * len(members) or name in own_words:
                continue
            shops = Counter(members[place].shop for place in places)
            if not passes(shops):
                continue
            mine = frozenset(places)
            # Two words for the same products are one page ("faux", "leather").
            if any(len(mine & other) > OWN * len(mine | other) for other in seen):
                continue
            seen.append(mine)
            found.append((name, len(places), len(shops)))
        return found

    return kept(by_word), kept(by_brand)


def look(rows: Sequence[Row], paying: frozenset[str], *, label: str, listed: int) -> None:
    from picwise_nlu.concept_understanding import normalize_understanding_text
    from picwise_nlu.product_concepts import get_product_concepts_by_id

    concepts = get_product_concepts_by_id()
    pays = lambda row: row.shop.casefold() in paying  # noqa: E731
    by_kind: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        for kind in row.kinds:
            by_kind[kind].append(row)
    sellers: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row.code:
            sellers[row.code].add(row.shop)
    shared = [code for code, shops in sellers.items() if len(shops) >= 2]
    shared_paying = sum(1 for code in shared if any(shop.casefold() in paying for shop in sellers[code]))
    past = {kind: members for kind, members in by_kind.items() if passes(Counter(row.shop for row in members))}
    word_pages = brand_pages = 0
    properties: dict[str, tuple[list, list]] = {}
    for kind, members in past.items():
        concept = concepts.get(kind)
        own_words = frozenset(word for name in (concept.english if concept else ()) for word in normalize_understanding_text(name).split())
        properties[kind] = property_pages(members, own_words)
        word_pages += len(properties[kind][0])
        brand_pages += len(properties[kind][1])
    alone = [kind for kind, members in by_kind.items() if sum(1 for row in members if pays(row)) >= LEAST]
    print(f"\n== {label} ==")
    print(f"{len(rows):,} products of {len({row.shop for row in rows})} shops; {sum(1 for row in rows if pays(row)):,} of "
          f"{len({row.shop for row in rows if pays(row)})} shops that pay ({100 * sum(1 for row in rows if pays(row)) / max(1, len(rows)):.1f}%)")
    print(f"kinds with products {len(by_kind)}; past the gate ({LEAST} products, {SHOPS} shops, none over {MOST_OF_ONE:.0%}): {len(past)}")
    print(f"pages of a kind with a word or a measure of its own, past the gate: {word_pages:,}; with a brand: {brand_pages:,}")
    print(f"products two shops or more sell: {len(shared):,}; one of them a shop that pays: {shared_paying:,}")
    print(f"kinds where the shops that pay alone hold {LEAST} products or more: {len(alone)} of {len(by_kind)}")
    print(f"the {listed} first kinds past the gate, by their products of £{DEAR:.0f} or more:")
    order = sorted(past, key=lambda kind: (-sum(1 for row in past[kind] if row.price >= DEAR), kind))
    for kind in order[:listed]:
        members = past[kind]
        shops = Counter(row.shop for row in members)
        prices = [row.price for row in members if row.price]
        first, most = shops.most_common(1)[0]
        words, brands = properties[kind]
        print(f"  {kind}: {len(members):,} products, {sum(1 for row in members if row.price >= DEAR):,} of £80 or more, middle price "
              f"£{statistics.median(prices) if prices else 0:,.0f}; {len(shops)} shops, {first} {100 * most / len(members):.0f}%; "
              f"pay {100 * sum(1 for row in members if pays(row)) / len(members):.0f}%; sold by two or more "
              f"{sum(1 for code in {row.code for row in members if row.code} if len(sellers[code]) >= 2):,}; pages: words {len(words)}, brands {len(brands)}")
        if words or brands:
            print("      " + ", ".join(f"{name} {count}/{shops_count}" for name, count, shops_count in words[:14])
                  + (" | brands " + ", ".join(f"{name} {count}/{shops_count}" for name, count, shops_count in brands[:8]) if brands else ""))


def one_page(rows: Sequence[Row], paying: frozenset[str], named: str) -> None:
    """One page asked for (`kind` or `kind:word`, `kind:word+word`): its products, shops, prices, the
    share of the shops that pay, whether it is past the gate, and a few titles over its prices."""
    kind, _, words = named.partition(":")
    wanted = {word.strip() for word in words.split("+") if word.strip()}
    members = [row for row in rows if kind in row.kinds and wanted <= row.words]
    if not members:
        print(f"  {named}: none")
        return
    shops = Counter(row.shop for row in members)
    prices = sorted(row.price for row in members if row.price)
    sellers: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row.code:
            sellers[row.code].add(row.shop)
    shared = {row.code for row in members if row.code and len(sellers[row.code]) >= 2}
    print(f"  {named}: {len(members):,} products, {sum(1 for row in members if row.price >= DEAR):,} of £80 or more, £{prices[0]:,.0f} to "
          f"£{prices[-1]:,.0f}, middle £{statistics.median(prices):,.0f}; {len(shops)} shops ("
          + ", ".join(f"{shop} {count}" for shop, count in shops.most_common(5))
          + f"); pay {100 * sum(1 for row in members if row.shop.casefold() in paying) / len(members):.0f}%; sold by two or more {len(shared):,}; "
          + ("past the gate" if passes(shops) else "NOT past the gate"))
    ordered = sorted(members, key=lambda row: row.price)
    for place in sorted({0, len(ordered) // 3, 2 * len(ordered) // 3, len(ordered) - 1}):
        row = ordered[place]
        print(f"      £{row.price:,.2f} {row.title[:90]} | {row.shop}")


def main(argv: Iterable[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--more", type=Path, action="append", default=[])
    parser.add_argument("--paying", action="append", default=[])
    parser.add_argument("--kinds", type=int, default=60)
    parser.add_argument("--page", action="append", default=[], help="kind, or kind:word, or kind:word+word")
    args = parser.parse_args(list(argv))
    _ready()
    paying = frozenset(" ".join(name.split()).casefold() for name in args.paying)
    rows = rows_of(args.catalogue)
    look(rows, paying, label="the catalogue today", listed=args.kinds)
    for path in args.more:
        rows = rows + rows_of(path)
    if args.more:
        look(rows, paying, label="with the shops about to come in, as if every product passed the checks", listed=args.kinds)
    if args.page:
        print("\n== the pages asked for, with the shops about to come in ==")
        for named in args.page:
            one_page(rows, paying, named)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
