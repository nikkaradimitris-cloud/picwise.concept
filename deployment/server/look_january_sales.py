"""What the prices the memory keeps did after Christmas, against Black Friday: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_january_sales.py ROOT MEMORY.sqlite [NIGHT]

The figures of the price check's page (`picwise_surface.price_check`), counted from the memory of the catalogue
(`picwise_providers.catalogue_memory`: each product's price on the night it was first seen and on each night it changed, and the
nights it was seen on) and tonight's catalogue (its kinds, and whether its shop marks it as reduced):

  A  tonight's price against the lowest of Black Friday to Cyber Monday, each product once;
  B  tonight's price against the week before Christmas, each product once, by department and by shop;
  C  the products a shop marks as reduced tonight: what each cost before.

Counts, shares, shops' names and days only; never a link or an id. A change is told as on the cards: £1 and 1% at least, in
pounds. A product in its sizes is counted once: the products of a shop whose titles begin alike and whose prices moved alike.
Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sqlite3
import statistics
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

LEAST_PENCE, LEAST_PART = 100, 0.01
WEEKEND = ("2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01")
BEFORE_FRIDAY, BEFORE_CHRISTMAS = "2026-11-20", "2026-12-18"


def moved(before: int, after: int) -> int:
    """-1 cheaper, 1 dearer, 0 the same, by the cards' rule."""
    change = after - before
    if abs(change) < LEAST_PENCE or abs(change) < LEAST_PART * before:
        return 0
    return -1 if change < 0 else 1


def part(some: int, whole: int) -> str:
    return f"{some:,} ({100 * some / max(1, whole):.1f}%)"


def middle(values: list[float]) -> float:
    return round(statistics.median(values), 1) if values else 0.0


def main(root: str, memory: str, last_night: str = "") -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue
    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.normalization import SALE_USED, sale_price_reading
    from picwise_surface.price_check import _departments
    from picwise_surface.shop_names import shop_display_name

    db = sqlite3.connect(f"file:{memory}?mode=ro", uri=True)
    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
    place = {night: at for at, night in enumerate(nights)}
    today = place[last_night] if last_night in place else len(nights) - 1
    print("the nights:", len(nights), nights[0], "to", nights[-1], "| tonight:", nights[today])
    prices: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key, night, pence, currency in db.execute("SELECT key, night, price_pence, currency FROM prices ORDER BY key, night"):
        if pence and currency == "GBP" and night in place:
            prices[key].append((place[night], pence))
    rows = {}
    for key, shop, title, last_seen, seen in db.execute("SELECT key, shop, title, last_seen, seen_nights FROM products"):
        if key in prices and last_seen in place:
            rows[key] = (key, shop, " ".join(title.split()), place[last_seen], int(seen or 1))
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

    weekend = [place[night] for night in WEEKEND if night in place]
    friday, christmas = place[BEFORE_FRIDAY], place[BEFORE_CHRISTMAS]

    def lowest_of_the_weekend(row) -> int | None:
        seen = [price for price in (on(row, night) for night in weekend) if price is not None]
        return min(seen) if len(seen) >= 3 else None

    def once(found: list, marks) -> list:
        """One of each product's sizes: the same shop, the same first words, the same prices where looked at."""
        first = {}
        for row in found:
            first.setdefault((row[1], row[2][:30].casefold(), marks(row)), row)
        return list(first.values())

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    if stated:
        prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    print("the catalogue:", held.prepared_at.isoformat(timespec="minutes"), len(held.products), "products of", held.shop_count, "shops")
    department_of, names = _departments()
    department, reduced, new = {}, {}, set()
    for product, kinds, used in zip(held.products, held.kinds, held.non_new):
        key = product_key(product)
        department[key] = names.get(department_of.get(min((kind for kind in kinds if kind in department_of), default=""), ""), "")
        if not used:
            new.add(key)
        raw = product.raw if isinstance(product.raw, dict) else dict(product.raw or {})
        if raw.get("price_source") != "shop site" and sale_price_reading(raw, now=held.prepared_at) == SALE_USED:
            reduced[key] = True
    del held
    print("marked as reduced by the shop's feed tonight:", len(reduced), "| in a department:", sum(1 for name in department.values() if name))

    def told(name: str, found: list, whole: int, most: int = 12) -> None:
        shops = Counter(shop_display_name(row[1]) for row in found)
        print(f"  {name}: {part(len(found), whole)} of {len(shops)} shops | most: " + ", ".join(f"{shop} {count}" for shop, count in shops.most_common(most)))

    # A. Tonight against the lowest price of Black Friday to Cyber Monday.
    lowest = {key: low for key, row in rows.items() if on(row, today) is not None and (low := lowest_of_the_weekend(row)) is not None}
    followed = once([rows[key] for key in lowest], lambda row: (lowest[row[0]], on(row, today)))
    way = {row[0]: moved(lowest[row[0]], on(row, today)) for row in followed}
    down = [row for row in followed if way[row[0]] < 0]
    up = [row for row in followed if way[row[0]] > 0]
    falls = [100 * (lowest[row[0]] - on(row, today)) / lowest[row[0]] for row in down]
    print(f"\nA. tonight against Black Friday's lowest: {len(followed)} products of {len({row[1] for row in followed})} shops")
    told("cheaper now", down, len(followed))
    told("dearer now", up, len(followed))
    print("  the middle cut:", middle(falls), "| cut over 10%:", sum(1 for fall in falls if fall > 10), "| over 25%:", sum(1 for fall in falls if fall > 25))
    print("FIGURES A", json.dumps({
        "friday": "2026-11-27", "until": "2026-11-30", "now": nights[today], "products": len(followed), "shops": len({row[1] for row in followed}),
        "cheaper": len(down), "dearer": len(up), "shops_cheaper": len({row[1] for row in down}), "shops_dearer": len({row[1] for row in up}), "typical_fall": middle(falls)}))

    # B. Tonight against a week before Christmas: what the sales after Christmas brought down.
    both = [row for row in rows.values() if on(row, christmas) is not None and on(row, today) is not None]
    since = once(both, lambda row: (on(row, christmas), on(row, today), lowest.get(row[0])))
    change = {row[0]: moved(on(row, christmas), on(row, today)) for row in since}
    fell = [row for row in since if change[row[0]] < 0]
    rose = [row for row in since if change[row[0]] > 0]
    cuts = [100 * (on(row, christmas) - on(row, today)) / on(row, christmas) for row in fell]
    print(f"\nB. tonight against {nights[christmas]}: {len(since)} products of {len({row[1] for row in since})} shops")
    told("cheaper now", fell, len(since), 25)
    told("dearer now", rose, len(since), 25)
    print("  the middle cut:", middle(cuts), "| cuts by size:", " ".join(f"{low}-{high}%:{sum(1 for cut in cuts if low <= cut < high)}" for low, high in ((1, 5), (5, 10), (10, 20), (20, 30), (30, 50), (50, 101))))
    known = [row for row in fell if row[0] in lowest]
    against = Counter(moved(lowest[row[0]], on(row, today)) for row in known)
    print(f"  of the {len(known)} that fell and were followed since Black Friday: cheaper than then {part(against[-1], len(known))}, at that price {part(against[0], len(known))}, dearer {part(against[1], len(known))}")
    marked = [row for row in fell if row[0] in reduced]
    print(f"  of those that fell, marked as reduced by the shop's feed: {part(len(marked), len(fell))}")
    print("FIGURES B", json.dumps({
        "before_christmas": nights[christmas], "now": nights[today], "products": len(since), "shops": len({row[1] for row in since}), "cheaper": len(fell), "dearer": len(rose),
        "shops_cheaper": len({row[1] for row in fell}), "typical_fall": middle(cuts), "followed_since_friday": len(known), "below_friday": against[-1], "at_friday": against[0], "above_friday": against[1]}))
    print("  by department: products | cheaper than before Christmas, the middle cut | dearer | followed since Black Friday | cheaper than then | dearer than then")
    by_department: dict[str, list] = defaultdict(list)
    for row in since:
        by_department[department.get(row[0], "")].append(row)
    for name, of_it in sorted(by_department.items(), key=lambda item: -len(item[1])):
        cut = [row for row in of_it if change[row[0]] < 0]
        old = [row for row in of_it if row[0] in lowest]
        then = Counter(moved(lowest[row[0]], on(row, today)) for row in old)
        first = Counter(shop_display_name(row[1]) for row in cut).most_common(2)
        print(f"  D|{name or '(no department)'}|{len(of_it)}|{part(len(cut), len(of_it))}, {middle([100 * (on(row, christmas) - on(row, today)) / on(row, christmas) for row in cut])}%|"
              f"{part(sum(1 for row in of_it if change[row[0]] > 0), len(of_it))}|{len(old)}|{part(then[-1], len(old))}|{part(then[1], len(old))}|" + ", ".join(f"{shop} {count}" for shop, count in first))
    print("  by shop, 20 products or more: products | cheaper than before Christmas, the middle cut | dearer | followed since Black Friday | cheaper than then | dearer than then")
    by_shop: dict[str, list] = defaultdict(list)
    for row in since:
        by_shop[row[1]].append(row)
    some_cut = 0
    listed = []
    for shop, of_it in by_shop.items():
        cut = [row for row in of_it if change[row[0]] < 0]
        some_cut += bool(cut)
        old = [row for row in of_it if row[0] in lowest]
        then = Counter(moved(lowest[row[0]], on(row, today)) for row in old)
        if len(of_it) >= 20 and cut:
            listed.append((len(cut) / len(of_it), f"  S|{shop_display_name(shop)}|{len(of_it)}|{part(len(cut), len(of_it))}, {middle([100 * (on(row, christmas) - on(row, today)) / on(row, christmas) for row in cut])}%|"
                           f"{part(sum(1 for row in of_it if change[row[0]] > 0), len(of_it))}|{len(old)}|{part(then[-1], len(old))}|{part(then[1], len(old))}"))
    print(f"  {len(by_shop)} shops, {sum(1 for of_it in by_shop.values() if len(of_it) >= 20)} with 20 products or more, {some_cut} cut something")
    for _share, line in sorted(listed, reverse=True)[:40]:
        print(line)
    night_of_fall = Counter()
    for row in fell:
        now = on(row, today)
        at = today
        while at > christmas and (price := on(row, at - 1)) is not None and moved(now, price) == 0:
            at -= 1
        night_of_fall[nights[at]] += 1
    print("  the night tonight's price began, of those that fell:", " ".join(f"{night[5:]}:{count}" for night, count in sorted(night_of_fall.items())))

    # What the page tells (`data/january_sales_2027.json`): car tyres apart, whose two shops change their prices every day.
    apart = names.get("car-tyres", "Car tyres")
    slug_of = {name: slug for slug, name in names.items()}
    whole = [row for row in followed if department.get(row[0], "") != apart]
    less, more = [row for row in whole if way[row[0]] < 0], [row for row in whole if way[row[0]] > 0]
    of_shop = Counter(shop_display_name(row[1]) for row in less)
    of_shops: dict[str, Counter] = defaultdict(Counter)
    for row in whole:
        of_shops[row[1]]["all"] += 1
        of_shops[row[1]]["less"] += way[row[0]] < 0
    after = [row for row in since if department.get(row[0], "") != apart]
    came_down, went_up = [row for row in after if change[row[0]] < 0], [row for row in after if change[row[0]] > 0]
    lines = []
    for name in sorted({department.get(row[0], "") for row in followed} - {""}):
        of_it = [row for row in followed if department.get(row[0], "") == name]
        if len(of_it) >= 200:
            cut = [row for row in of_it if way[row[0]] < 0]
            lines.append([slug_of[name], len(of_it), len(cut), sum(1 for row in of_it if way[row[0]] > 0), len({row[1] for row in cut})])
    page = {
        "friday": "2026-11-27", "until": "2026-11-30", "before_christmas": nights[christmas], "now": nights[today], "products": len(whole),
        "shops": len({row[1] for row in whole}), "cheaper": len(less), "dearer": len(more), "shops_cheaper": len({row[1] for row in less}),
        "shops_cheaper_tenth": sum(1 for count in of_shops.values() if count["all"] >= 5 and count["less"] >= 0.1 * count["all"]),
        "typical_fall": middle([100 * (lowest[row[0]] - on(row, today)) / lowest[row[0]] for row in less]),
        "first_shop": [*of_shop.most_common(1)[0]] if of_shop else [], "dearer_first_shop": [*Counter(shop_display_name(row[1]) for row in more).most_common(1)[0]] if more else [],
        "since_christmas": {"products": len(after), "shops": len({row[1] for row in after}), "cheaper": len(came_down), "dearer": len(went_up),
                            "shops_cheaper": len({row[1] for row in came_down}), "shops_dearer": len({row[1] for row in went_up})},
        "departments": sorted(lines, key=lambda line: -line[1]),
    }
    print("\nFIGURES PAGE", json.dumps(page))
    # For the letters and the page's lines on shops: which shops moved a price on any night since before Christmas, not only from the first to
    # the last, of the products seen on both; the product's price of a night against that of the night before it was seen.
    followed_since = [row for row in rows.values() if on(row, christmas) is not None and on(row, today) is not None]
    lowered_by, raised_by, shops_by = defaultdict(set), defaultdict(set), defaultdict(set)
    for row in followed_since:
        name = department.get(row[0], "")
        path_of = [price for price in (on(row, night) for night in range(christmas, today + 1)) if price is not None]
        ways = {moved(before, then) for before, then in zip(path_of, path_of[1:])}
        for held_by in (name, "" if name == apart else "all"):
            if held_by:
                shops_by[held_by].add(row[1])
                if -1 in ways:
                    lowered_by[held_by].add(row[1])
                if 1 in ways:
                    raised_by[held_by].add(row[1])
    all_shops, lowered, raised = shops_by["all"], lowered_by["all"], raised_by["all"]
    print("FIGURES LETTER", json.dumps({"since": nights[christmas], "now": nights[today], "nights": today - christmas, "shops": len(all_shops), "changed none on any night": len(all_shops - lowered - raised),
                                        "lowered": len(lowered), "raised": len(raised), "both": len(lowered & raised), "changed none from the first to the last": len({row[1] for row in after} - {row[1] for row in came_down} - {row[1] for row in went_up})}))
    trades = sorted(([slug_of[name], len(held), len(lowered_by[name]), len(raised_by[name])] for name, held in shops_by.items() if name in slug_of and name != apart and len(held) >= 5), key=lambda line: -line[1])
    # The page's own file, ready to be kept as it is (`data/january_sales_2027.json`, its `about` and `run` apart).
    print("FILE", json.dumps({
        "friday": page["friday"], "until": page["until"], "before_christmas": page["before_christmas"], "now": page["now"], "apart": "car-tyres", "products": page["products"], "shops": page["shops"],
        "cheaper": page["cheaper"], "cheaper_first_shop": (page["first_shop"] or ["", 0])[1], "dearer": page["dearer"], "dearer_first_shop": (page["dearer_first_shop"] or ["", 0])[1], "shops_cheaper": page["shops_cheaper"],
        "since_christmas": {"shops": len(all_shops), "shops_still": len(all_shops - lowered - raised), "shops_cheaper": len(lowered), "shops_dearer": len(raised), "trades": trades},
        "departments": [line[:4] for line in page["departments"]]}))
    for name in sorted({department.get(row[0], "") for row in followed} - {""}):
        of_it = [row for row in followed if department.get(row[0], "") == name]
        cut, dear = [row for row in of_it if way[row[0]] < 0], [row for row in of_it if way[row[0]] > 0]
        since_it = [row for row in since if department.get(row[0], "") == name]
        fell_it, rose_it = [row for row in since_it if change[row[0]] < 0], [row for row in since_it if change[row[0]] > 0]
        first = Counter(shop_display_name(row[1]) for row in cut).most_common(1)
        print(f"  E|{name}|against Black Friday: {len(of_it)} products of {len({row[1] for row in of_it})} shops, cheaper {part(len(cut), len(of_it))} of {len({row[1] for row in cut})} shops"
              f" (the most of one shop {first[0][1] if first else 0}), dearer {part(len(dear), len(of_it))} of {len({row[1] for row in dear})} shops, the middle cut {middle([100 * (lowest[row[0]] - on(row, today)) / lowest[row[0]] for row in cut])}%"
              f"|since {nights[christmas]}: {len(since_it)} products of {len({row[1] for row in since_it})} shops, cheaper {part(len(fell_it), len(since_it))} of {len({row[1] for row in fell_it})}, dearer {part(len(rose_it), len(since_it))} of {len({row[1] for row in rose_it})}"
              f"|on any night: {len(shops_by[name])} shops, lowered {len(lowered_by[name])}, raised {len(raised_by[name])}")
    told("the page's cheaper now", less, len(whole))
    told("the page's dearer now", more, len(whole))
    told("the page's cheaper since before Christmas", came_down, len(after))
    told("the page's dearer since before Christmas", went_up, len(after))

    # C. What the products a shop marks as reduced tonight cost before.
    marks = [row for key, row in rows.items() if key in reduced and on(row, today) is not None]
    for label, start in (("20 November", friday), ("the week before Christmas", christmas)):
        then_seen = once([row for row in marks if on(row, start) is not None], lambda row: (on(row, start), on(row, today)))
        compared = Counter(moved(on(row, start), on(row, today)) for row in then_seen)
        print(f"\nC. marked as reduced tonight and followed since {label}: {len(then_seen)} products of {len({row[1] for row in then_seen})} shops: cheaper now {part(compared[-1], len(then_seen))}, "
              f"the same {part(compared[0], len(then_seen))}, dearer {part(compared[1], len(then_seen))}")
        told("the same or dearer now", [row for row in then_seen if moved(on(row, start), on(row, today)) >= 0], len(then_seen))
        told("cheaper now", [row for row in then_seen if moved(on(row, start), on(row, today)) < 0], len(then_seen))
        if start == friday:
            always = 0
            for row in then_seen:
                path_of = [price for price in (on(row, night) for night in range(start, today + 1)) if price is not None]
                always += moved(min(path_of), max(path_of)) == 0
            print(f"  never at another price on any night since: {part(always, len(then_seen))}")
            print("FIGURES C", json.dumps({"from": nights[start], "now": nights[today], "marked": len(then_seen), "shops": len({row[1] for row in then_seen}),
                                           "cheaper": compared[-1], "same": compared[0], "dearer": compared[1], "never_moved": always}))
        by = defaultdict(Counter)
        for row in then_seen:
            by[shop_display_name(row[1])][moved(on(row, start), on(row, today))] += 1
        print("  by shop (cheaper, the same, dearer): " + " ¦ ".join(f"{shop} {count[-1]}/{count[0]}/{count[1]}" for shop, count in sorted(by.items(), key=lambda item: -sum(item[1].values()))[:25]))
    everything = Counter(row[1] for row in marks)
    print("\nmarked tonight, by shop:", ", ".join(f"{shop_display_name(shop)} {count}" for shop, count in everything.most_common(30)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:4]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
