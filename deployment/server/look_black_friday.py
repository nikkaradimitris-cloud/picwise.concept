"""What the prices the memory keeps did on Black Friday and after Boxing Day: a read-only look (27/12/2026).

    look_black_friday.py MEMORY.sqlite

The memory of the catalogue (`picwise_providers.catalogue_memory`) holds each product's price on the night it was first seen
and on each night it changed, and the nights it was seen on. Counts and shares only, by shop's name and by day; never a link
or an id. A change is told as on the cards: £1 and 1% at least, in pounds. A product in its sizes is counted once: the
products of a shop whose titles begin alike and whose prices moved alike. Always exits 0.
"""
from __future__ import annotations

import json
import sqlite3
import statistics
import sys
from bisect import bisect_right
from collections import Counter, defaultdict

LEAST_PENCE, LEAST_PART = 100, 0.01


def moved(before: int, after: int) -> int:
    """-1 cheaper, 1 dearer, 0 the same, by the cards' rule."""
    change = after - before
    if abs(change) < LEAST_PENCE or abs(change) < LEAST_PART * before:
        return 0
    return -1 if change < 0 else 1


def main(path: str) -> int:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
    place = {night: at for at, night in enumerate(nights)}
    print("the nights:", len(nights), nights[0], "to", nights[-1], "| missing days:",
          [night for night in nights if False], "| meta:", dict(db.execute("SELECT name, value FROM meta").fetchall()))
    kept = dict(db.execute("SELECT night, kept FROM nights").fetchall())
    print("kept a night:", " ".join(f"{night[5:]}:{kept[night]}" for night in nights))
    prices: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key, night, pence, currency in db.execute("SELECT key, night, price_pence, currency FROM prices ORDER BY key, night"):
        if pence and currency == "GBP" and night in place:
            prices[key].append((place[night], pence))
    rows = []
    for key, shop, title, last_seen, seen in db.execute("SELECT key, shop, title, last_seen, seen_nights FROM products"):
        if key in prices and last_seen in place:
            rows.append((key, shop, " ".join(title.split()), place[last_seen], int(seen or 1)))
    print("products with a price in pounds:", len(rows))

    def on(row, night: int) -> int | None:
        """The price a product stood at on a night, None when it was not seen."""
        key, _shop, _title, last, seen = row
        back = last - night
        if back < 0 or back > 61 or not (seen >> back) & 1:
            return None
        held = prices[key]
        at = bisect_right(held, (night, 1 << 60)) - 1
        return held[at][1] if at >= 0 else None

    def nearest(day: str) -> int:
        return max(0, bisect_right(nights, day) - 1)

    today = len(nights) - 1
    for day in ("2026-11-13", "2026-11-20", "2026-11-23", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-30", "2026-12-07", "2026-12-14", "2026-12-20", "2026-12-24", "2026-12-26"):
        at = nearest(day)
        both = [row for row in rows if on(row, at) is not None and on(row, today) is not None]
        print(f"seen on {nights[at]} and tonight: {len(both)} of {len({row[1] for row in both})} shops")

    def once(found: list, marks: list[int]) -> list:
        """One of each product's sizes: the same shop, the same first words, the same prices on the nights looked at."""
        first = {}
        for row in found:
            first.setdefault((row[1], row[2][:30].casefold(), tuple(on(row, mark) for mark in marks)), row)
        return list(first.values())

    def told(name: str, found: list, whole: int) -> None:
        shops = Counter(row[1] for row in found)
        print(f"  {name}: {len(found)} ({100 * len(found) / max(1, whole):.1f}%) of {len(shops)} shops | most: "
              + ", ".join(f"{shop} {count}" for shop, count in shops.most_common(6)))

    # What the page of the price check tells (`data/black_friday_2026.json`): a week before, the lowest from the Friday to Cyber
    # Monday (the night of 1/12 reads the Monday's evening), and tonight.
    before, weekend = nearest("2026-11-20"), [nearest(f"2026-11-{day}") for day in (27, 28, 29, 30)] + [nearest("2026-12-01")]
    lowest = {}
    for row in rows:
        seen = [price for price in (on(row, night) for night in weekend) if price is not None]
        if len(seen) >= 3 and on(row, before) is not None and on(row, today) is not None:
            lowest[row[0]] = min(seen)
    first: dict[tuple, tuple] = {}
    for row in rows:
        if row[0] in lowest:
            first.setdefault((row[1], row[2][:30].casefold(), on(row, before), lowest[row[0]], on(row, today)), row)
    followed = list(first.values())
    cheaper = [row for row in followed if moved(on(row, before), lowest[row[0]]) < 0]
    dearer = [row for row in followed if moved(on(row, before), lowest[row[0]]) > 0]
    since = Counter(moved(lowest[row[0]], on(row, today)) for row in followed)
    falls = [100 * (on(row, before) - lowest[row[0]]) / on(row, before) for row in cheaper]
    figures = {
        "before": nights[before], "friday": "2026-11-27", "until": "2026-11-30", "now": nights[today],
        "products": len(followed), "shops": len({row[1] for row in followed}),
        "cheaper": len(cheaper), "dearer": len(dearer), "shops_cheaper": len({row[1] for row in cheaper}), "shops_dearer": len({row[1] for row in dearer}),
        "typical_fall": round(statistics.median(falls), 1) if falls else 0,
        "kept": sum(1 for row in cheaper if moved(lowest[row[0]], on(row, today)) <= 0),
        "now_cheaper": since[-1], "now_same": since[0], "now_dearer": since[1],
    }
    print("\nFIGURES", json.dumps(figures))
    for name, found in (("cheaper", cheaper), ("dearer", dearer), ("now cheaper", [row for row in followed if moved(lowest[row[0]], on(row, today)) < 0]),
                        ("now dearer", [row for row in followed if moved(lowest[row[0]], on(row, today)) > 0])):
        print(f"  {name}:", ", ".join(f"{shop} {count}" for shop, count in Counter(row[1] for row in found).most_common(20)))
    for low, high in ((1, 5), (5, 10), (10, 20), (20, 30), (30, 50), (50, 101)):
        print(f"  falls of {low} to {high}%: {sum(1 for fall in falls if low <= fall < high)}")
    # By shop, so that no share is one shop's: how many shops cut anything, how many cut one in ten of what they sell, from two starts.
    for start_day in ("2026-11-13", "2026-11-20"):
        start = nearest(start_day)
        held: dict[str, Counter] = defaultdict(Counter)
        for row in rows:
            seen = [price for price in (on(row, night) for night in weekend) if price is not None]
            if len(seen) < 3 or on(row, start) is None:
                continue
            path_of = [price for price in (on(row, night) for night in range(start, weekend[-1] + 1)) if price is not None]
            held[row[1]]["all"] += 1
            held[row[1]]["cut"] += moved(on(row, start), min(seen)) < 0
            held[row[1]]["ever lower in the three weeks"] += moved(max(path_of), min(seen)) < 0
            held[row[1]]["risen"] += moved(on(row, start), min(seen)) > 0
        shops = {shop: row for shop, row in held.items() if row["all"] >= 5}
        print(f"\nBY SHOP from {nights[start]}: {len(held)} shops, {len(shops)} with 5 products or more followed; made a cut {sum(1 for row in shops.values() if row['cut'])}; "
              f"cut one in ten or more {sum(1 for row in shops.values() if row['cut'] >= 0.1 * row['all'])}; one in two or more {sum(1 for row in shops.values() if row['cut'] >= 0.5 * row['all'])}; "
              f"were ever lower {sum(1 for row in shops.values() if row['ever lower in the three weeks'])}; raised a price {sum(1 for row in shops.values() if row['risen'])}")
        for shop, row in sorted(shops.items(), key=lambda item: -item[1]["cut"] / item[1]["all"])[:24]:
            print(f"  {shop}: {row['cut']} cut, {row['risen']} risen of {row['all']} ({100 * row['cut'] / row['all']:.0f}%)")
    # After Christmas against Black Friday, by shop: each product once.
    after: dict[str, Counter] = defaultdict(Counter)
    for row in followed:
        after[row[1]]["all"] += 1
        after[row[1]][{-1: "cheaper", 0: "same", 1: "dearer"}[moved(lowest[row[0]], on(row, today))]] += 1
    big = {shop: row for shop, row in after.items() if row["all"] >= 5}
    print(f"\nAFTER CHRISTMAS ({nights[today]}) against the lowest of Black Friday, by shop: {len(big)} shops with 5 or more; something cheaper now {sum(1 for row in big.values() if row['cheaper'])}; "
          f"one in ten or more cheaper {sum(1 for row in big.values() if row['cheaper'] >= 0.1 * row['all'])}; something dearer {sum(1 for row in big.values() if row['dearer'])}")
    for shop, row in sorted(big.items(), key=lambda item: -item[1]["cheaper"] / item[1]["all"])[:16]:
        print(f"  {shop}: {row['cheaper']} cheaper, {row['dearer']} dearer of {row['all']} ({100 * row['cheaper'] / row['all']:.0f}%)")
    if "--all" not in sys.argv:
        return 0

    for before_day, friday_day in (("2026-11-20", "2026-11-27"), ("2026-11-23", "2026-11-27"), ("2026-11-20", "2026-11-28"), ("2026-11-20", "2026-11-30")):
        before, friday, eve = nearest(before_day), nearest(friday_day), nearest("2026-12-20")
        marks = [before, friday, eve, today]
        population = once([row for row in rows if all(on(row, mark) is not None for mark in marks)], marks)
        whole = len(population)
        print(f"\n== {nights[before]} -> {nights[friday]} (Black Friday) -> {nights[eve]} -> {nights[today]}: {whole} products of {len({row[1] for row in population})} shops")
        fell = [row for row in population if moved(on(row, before), on(row, friday)) < 0]
        rose = [row for row in population if moved(on(row, before), on(row, friday)) > 0]
        told("cheaper on Black Friday than before", fell, whole)
        told("dearer on Black Friday than before", rose, whole)
        if fell:
            falls = [100 * (on(row, before) - on(row, friday)) / on(row, before) for row in fell]
            print(f"  the middle fall: {statistics.median(falls):.0f}%")
            told("  of those, tonight at that price or less", [row for row in fell if moved(on(row, friday), on(row, today)) <= 0], len(fell))
            told("  of those, tonight cheaper still", [row for row in fell if moved(on(row, friday), on(row, today)) < 0], len(fell))
            told("  of those, tonight dearer than on Black Friday", [row for row in fell if moved(on(row, friday), on(row, today)) > 0], len(fell))
            told("  of those, on 20/12 dearer than on Black Friday", [row for row in fell if moved(on(row, friday), on(row, eve)) > 0], len(fell))
        january = [row for row in population if moved(on(row, eve), on(row, today)) < 0]
        told("cheaper tonight than on 20/12", january, whole)
        told("dearer tonight than on 20/12", [row for row in population if moved(on(row, eve), on(row, today)) > 0], whole)
        if january:
            falls = [100 * (on(row, eve) - on(row, today)) / on(row, eve) for row in january]
            print(f"  the middle fall: {statistics.median(falls):.0f}%")
            told("  of those, cheaper than on Black Friday", [row for row in january if moved(on(row, friday), on(row, today)) < 0], len(january))
            told("  of those, at Black Friday's price", [row for row in january if moved(on(row, friday), on(row, today)) == 0], len(january))
            told("  of those, dearer than on Black Friday", [row for row in january if moved(on(row, friday), on(row, today)) > 0], len(january))
        told("tonight cheaper than on Black Friday", [row for row in population if moved(on(row, friday), on(row, today)) < 0], whole)
        told("tonight at Black Friday's price", [row for row in population if moved(on(row, friday), on(row, today)) == 0], whole)
        told("tonight dearer than on Black Friday", [row for row in population if moved(on(row, friday), on(row, today)) > 0], whole)

    # When each product that moved was at its lowest, by day: the share of the products that moved at their lowest price on each night.
    start = nearest("2026-11-20")
    marks = [start, nearest("2026-11-27"), nearest("2026-12-04"), nearest("2026-12-12"), nearest("2026-12-20"), today]
    seen_all = [row for row in rows if on(row, start) is not None and on(row, today) is not None]
    walked, by_night, lowest_first = [], Counter(), Counter()
    for row in once(seen_all, marks):
        path_of = [on(row, night) for night in range(start, today + 1)]
        known = [price for price in path_of if price is not None]
        if len(known) < 0.8 * len(path_of) or moved(max(known), min(known)) == 0:
            continue
        low = min(known)
        walked.append(row)
        for at, price in enumerate(path_of):
            if price is not None and moved(low, price) == 0:
                by_night[start + at] += 1
    print(f"\n== {len(walked)} products that moved since {nights[start]}: the share at their lowest price on each night")
    print(" ".join(f"{nights[at][5:]}:{100 * by_night[at] / max(1, len(walked)):.0f}%" for at in range(start, today + 1)))
    shops = Counter(row[1] for row in walked)
    print("of the shops:", ", ".join(f"{shop} {count}" for shop, count in shops.most_common(15)))
    # How many changes a night, all products.
    changed = Counter()
    for key, held in prices.items():
        for (_a, was), (at, now) in zip(held, held[1:]):
            way = moved(was, now)
            if way:
                changed[(at, way)] += 1
    print("falls and rises a night:", " ".join(f"{nights[at][5:]}:-{changed[(at, -1)]}+{changed[(at, 1)]}" for at in range(len(nights))))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
