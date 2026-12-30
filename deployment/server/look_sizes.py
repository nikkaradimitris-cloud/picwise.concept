"""How the shops' titles write a size, a count and a neckline, by kind: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_sizes.py

For each kind with sizes of two sides in its titles: how many, how they are written ("160x230cm", "160cm x 230cm"), and the commonest
with their products, brands and shops. Then the sizes of one side ("60cm", 18"), the counts ("set of 4") and how necklines are written.
Titles' words, numbers and shops counted; never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

UNIT = r"(?:cm|mm|m|ft|in|inch|inches|\"|''|”|′′|″|'|’|′)"
SIDE = r"(\d{1,4}(?:[.,]\d{1,2})?)"
TWO = re.compile(rf"(?<![\d.,]){SIDE}\s?({UNIT})?\s?(\([a-z]{{1,6}}\)|[wlhd])?\s?(x|×|\*|by)\s?(?:[wlhd]\s?)?{SIDE}\s?({UNIT})?(?![a-z0-9])", re.IGNORECASE)
ONE = re.compile(r"(?<![\d.,x×])(\d{1,4}(?:[.,]\d{1,2})?)\s?(cm|mm|inch|inches|\"|”|″|kg|ml|ct|w|v|tog|l|ltr|litres?|ft|m)(?![a-z0-9])", re.IGNORECASE)
COUNT = re.compile(r"(?<!\w)(?:(set|pack|box|pair)s? of (\d{1,3})|(\d{1,3})[\s-]?(pack|pk|pcs?|pieces?|x)(?!\w))", re.IGNORECASE)
NECK = re.compile(r"(?<!\w)(\w{1,8})([^\w]{0,2})(neck(?:line|ed)?s?)(?!\w)", re.IGNORECASE)
SAME = {'"': "inch", "''": "inch", "”": "inch", "″": "inch", "′′": "inch", "in": "inch", "inches": "inch", "'": "ft", "’": "ft", "′": "ft"}


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)

    totals: Counter = Counter()
    forms: dict[str, Counter] = defaultdict(Counter)
    two: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(lambda: [0, set(), set(), ""]))
    one: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(lambda: [0, set(), set(), ""]))
    counted: dict[str, Counter] = defaultdict(Counter)
    necks: Counter = Counter()
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        named = [kind for kind in kinds if not kind.startswith("__")]
        if not named or not_new or any(kind.startswith("__") for kind in kinds):
            continue
        title = str(product.title or "")
        raw = product.raw or {}
        brand, shop = str(product.brand or "").strip().lower(), str(raw.get("merchant_name") or "")
        sides = TWO.search(title)
        alone = ONE.search(title)
        many = COUNT.search(title)
        for kind in named:
            totals[kind] += 1
            if sides:
                first, unit_a, marked, by, second, unit_b = sides.groups()
                unit = SAME.get((unit_b or unit_a or "").lower(), (unit_b or unit_a or "").lower())
                form = f"A{'u' if unit_a else ''}{'(w)' if marked else ''}{' ' if ' ' in sides.group(0) else ''}{by.lower()}B{'u' if unit_b else ''}"
                forms[kind][form] += 1
                row = two[kind][f"{first}x{second}{unit}"]
                row[0] += 1; row[1].add(brand); row[2].add(shop); row[3] = row[3] or title[:70]
            if alone:
                unit = SAME.get(alone.group(2).lower(), alone.group(2).lower())
                row = one[kind][f"{alone.group(1)}{unit}"]
                row[0] += 1; row[1].add(brand); row[2].add(shop); row[3] = row[3] or title[:70]
            if many:
                counted[kind][f"{(many.group(1) or many.group(4)).lower()} {many.group(2) or many.group(3)}"] += 1
        if {"dress", "t_shirt", "top", "jumper", "sweatshirt", "blouse"} & set(named):
            for before, between, neck in NECK.findall(title):
                necks[f"{before.lower()}|{between!r}|{neck.lower()}"] += 1
    print("== sizes of two sides, by kind")
    for kind, sizes in sorted(two.items(), key=lambda row: -sum(entry[0] for entry in row[1].values()))[:70]:
        held = sum(entry[0] for entry in sizes.values())
        if held < 15:
            continue
        print(f"T|{kind}|{totals[kind]} products, {held} with a size|{', '.join(f'{form} {count}' for form, count in forms[kind].most_common(6))}")
        for size, (count, brands, shops, example) in sorted(sizes.items(), key=lambda row: -row[1][0])[:18]:
            if count >= 4:
                print(f"   {size}: {count}, {len(brands)} brands, {len(shops)} shops ({', '.join(sorted(shops))[:60]}) | {example}")
    print("== sizes of one side, by kind")
    for kind, sizes in sorted(one.items(), key=lambda row: -sum(entry[0] for entry in row[1].values()))[:110]:
        held = sum(entry[0] for entry in sizes.values())
        if held < 25:
            continue
        rows = [f"{size} {count}/{len(brands)}b/{len(shops)}s" for size, (count, brands, shops, _example) in sorted(sizes.items(), key=lambda row: -row[1][0])[:16] if count >= 5]
        print(f"O|{kind}|{totals[kind]} products, {held} with a size|{', '.join(rows)}")
    print("== counts, by kind")
    for kind, rows in sorted(counted.items(), key=lambda row: -sum(row[1].values()))[:60]:
        if sum(rows.values()) >= 10:
            print(f"C|{kind}|{totals[kind]} products, {sum(rows.values())} counted|{', '.join(f'{name} {count}' for name, count in rows.most_common(14))}")
    print("== necklines as written")
    for name, count in necks.most_common(60):
        print(f"N|{name}|{count}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
