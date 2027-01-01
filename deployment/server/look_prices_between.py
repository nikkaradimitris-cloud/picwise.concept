"""What the prices of some kinds of thing did between two nights: a read-only look (1/1/2027), for the counts a month that go to the press.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_prices_between.py ROOT MEMORY.sqlite FROM TO "perfume; necklace,earrings,ring,bracelet; flowers"

From the memory of prices the nights keep (`picwise_providers.catalogue_memory`: each product's price on the night it was first seen and on each
night it changed, and the nights it was seen on) and tonight's catalogue (its kinds): of each group of kinds, and of everything else beside it, the
products seen on both nights, each once whatever its sizes; how many cost more, how many less, by how much; how many shops moved them, and how much
of it is one shop's; and what the same basket cost on each night. A change is told as on the cards: £1 and 1% at least, in pounds.

Counts, shares, shops' names and days only; never a link, an id or a title. Always exits 0.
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
# How far back of a product's last night the memory says on which nights it was seen; before that its price is the one that stood.
NIGHTS_SEEN = 61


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


def prices_kept(memory: str) -> tuple[list[str], dict[str, tuple[str, str, int, int]], dict[str, list[tuple[int, int]]]]:
    """The nights, each product's shop, title, last night and nights seen, and its prices in pounds from the night each began."""
    db = sqlite3.connect(f"file:{memory}?mode=ro", uri=True)
    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
    place = {night: at for at, night in enumerate(nights)}
    prices: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key, night, pence, currency in db.execute("SELECT key, night, price_pence, currency FROM prices ORDER BY key, night"):
        if pence and currency == "GBP" and night in place:
            prices[key].append((place[night], pence))
    rows = {
        key: (shop, " ".join(title.split()), place[last_seen], int(seen or 1))
        for key, shop, title, last_seen, seen in db.execute("SELECT key, shop, title, last_seen, seen_nights FROM products")
        if key in prices and last_seen in place
    }
    return nights, rows, prices


def price_on(row: tuple[str, str, int, int], held: list[tuple[int, int]], night: int) -> int | None:
    """The price a product stood at on a night; None when it was not seen, or was not known yet."""
    _shop, _title, last, seen = row
    back = last - night
    if back < 0 or (back <= NIGHTS_SEEN and not (seen >> back) & 1):
        return None
    at = bisect_right(held, (night, 1 << 60)) - 1
    return held[at][1] if at >= 0 else None


def once(rows: dict[str, tuple[str, str, int, int]], then: dict[str, int], now: dict[str, int]) -> list[str]:
    """One of each product's sizes: the same shop, the same first words, the same prices on the two nights."""
    first: dict[tuple[object, ...], str] = {}
    for key in then:
        first.setdefault((rows[key][0], rows[key][1][:30].casefold(), then[key], now[key]), key)
    return list(first.values())


def told(name: str, keys: list[str], rows, then: dict[str, int], now: dict[str, int], shop_name) -> dict[str, object]:
    """One group's line, and its figures."""
    way = {key: moved(then[key], now[key]) for key in keys}
    down, up = [key for key in keys if way[key] < 0], [key for key in keys if way[key] > 0]
    shops = {rows[key][0] for key in keys}
    first_down, first_up = (Counter(shop_name(rows[key][0]) for key in some).most_common(3) for some in (down, up))
    basket = round(100 * (sum(now[key] for key in keys) / max(1, sum(then[key] for key in keys)) - 1), 2)
    # Each shop one voice: what a shop with many products did does not speak for the rest.
    by_shop: dict[str, list[float]] = defaultdict(list)
    for key in keys:
        by_shop[rows[key][0]].append(100 * (now[key] / then[key] - 1))
    a_shop = round(statistics.mean(statistics.mean(changes) for changes in by_shop.values()), 2) if by_shop else 0.0
    figures = {
        "group": name, "products": len(keys), "shops": len(shops), "cheaper": len(down), "dearer": len(up), "shops_cheaper": len({rows[key][0] for key in down}),
        "shops_dearer": len({rows[key][0] for key in up}), "typical_fall": middle([100 * (1 - now[key] / then[key]) for key in down]),
        "typical_rise": middle([100 * (now[key] / then[key] - 1) for key in up]), "basket": basket, "a_shop": a_shop,
        "typical_then": middle([then[key] / 100 for key in keys]), "typical_now": middle([now[key] / 100 for key in keys]),
    }
    print(f"{name}: {len(keys):,} products of {len(shops)} shops | cheaper {part(len(down), len(keys))} of {figures['shops_cheaper']} shops, the middle cut {figures['typical_fall']}% "
          f"| dearer {part(len(up), len(keys))} of {figures['shops_dearer']} shops, the middle rise {figures['typical_rise']}% | the same basket {basket:+.2f}%, the mean of the shops {a_shop:+.2f}% "
          f"| the middle price £{figures['typical_then']} then, £{figures['typical_now']} now")
    print("    cheaper, the most: " + (", ".join(f"{shop} {count}" for shop, count in first_down) or "none") + " | dearer, the most: " + (", ".join(f"{shop} {count}" for shop, count in first_up) or "none"))
    return figures


def main(root: str, memory: str, from_night: str, to_night: str, groups: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue
    from picwise_providers.catalogue_memory import product_key
    from picwise_surface.shop_names import shop_display_name

    nights, rows, prices = prices_kept(memory)
    place = {night: at for at, night in enumerate(nights)}
    print("the nights:", len(nights), nights[0], "to", nights[-1], "| products with a price in pounds:", len(rows))
    if from_night not in place or to_night not in place:
        print("no such night:", [night for night in (from_night, to_night) if night not in place], "| the last ten:", nights[-10:])
        return 0
    then, now = {}, {}
    for key, row in rows.items():
        before, after = (price_on(row, prices[key], place[night]) for night in (from_night, to_night))
        if before and after:
            then[key], now[key] = before, after
    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    if stated:
        prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    kinds_of = {product_key(product): frozenset(kinds) for product, kinds, used in zip(held.products, held.kinds, held.non_new) if not used}
    print("the catalogue:", held.prepared_at.isoformat(timespec="minutes"), len(held.products), "products of", held.shop_count, "shops")
    del held
    # A product that left since has no kind to be told by: only those still there are counted, and said so.
    followed = [key for key in once(rows, then, now) if key in kinds_of]
    print(f"from {from_night} to {to_night}: {len(followed):,} products still here, each once\n")
    asked: dict[str, frozenset[str]] = {text.strip(): frozenset(kind.strip() for kind in text.split(",") if kind.strip()) for text in groups.split(";") if text.strip()}
    figures = []
    for name, kinds in asked.items():
        figures.append(told(name, [key for key in followed if kinds_of[key] & kinds], rows, then, now, shop_display_name))
    of_any = frozenset().union(*asked.values())
    rest = [key for key in followed if not kinds_of[key] & of_any and "tyres" not in kinds_of[key]]
    figures.append(told("everything else, car tyres apart", rest, rows, then, now, shop_display_name))
    print("\nFIGURES", json.dumps({"from": from_night, "to": to_night, "nights": place[to_night] - place[from_night], "groups": figures}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:6]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
