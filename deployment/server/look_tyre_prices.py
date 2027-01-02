"""What car tyres cost night by night since the nights began to be kept: a read-only look (2/1/2027), for a tyre trade site and for our own pages of tyres.

    look_tyre_prices.py ROOT MEMORY.sqlite

From the memory of prices alone (`look_prices_between.prices_kept`): every car tyre of the shops that sell a hundred or more, told by the size in its
title, its season by its maker's line as the site's search reads it. An index a night, 100 on the first: of the tyres seen on two nights one after the
other, the mean of how much each one's price moved (geometric, so that a rise and the same fall back end where they began), carried on from night to night.
Then the typical price of the commonest sizes, on the first nights and on the last, of the same tyres; and how many change price on a night.

Counts, shares, sizes, shops' names and days only. Always exits 0.
"""
from __future__ import annotations

import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from look_prices_between import moved, price_on, prices_kept

SIZE = re.compile(r"(?<!\d)(\d{3})/(\d{2})\s*Z?R\s*(1[2-9]|2[0-3])(?!\d)")


def main(root: str, memory: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers.search_selection import _ALL_SEASON_LINES, _WINTER_LINES
    from picwise_surface.shop_names import shop_display_name

    winter, all_season = re.compile(_WINTER_LINES, re.IGNORECASE), re.compile(_ALL_SEASON_LINES, re.IGNORECASE)
    nights, rows, prices = prices_kept(memory)
    sized = {key: SIZE.search(row[1]) for key, row in rows.items()}
    of_shop = Counter(rows[key][0] for key, found in sized.items() if found)
    shops = {shop for shop, count in of_shop.items() if count >= 100}
    tyres = [key for key, found in sized.items() if found and rows[key][0] in shops]
    season = {key: "winter" if winter.search(rows[key][1]) else "all season" if all_season.search(rows[key][1]) else "summer" for key in tyres}
    rim = {key: int(sized[key].group(3)) for key in tyres}
    print("the nights:", len(nights), nights[0], "to", nights[-1], "|", len(tyres), "tyres of", ", ".join(f"{shop_display_name(shop)} {of_shop[shop]}" for shop in sorted(shops)))
    print("by season:", dict(Counter(season.values())))
    stood = {key: [price_on(rows[key], prices[key], night) for night in range(len(nights))] for key in tyres}
    groups = {
        "every tyre": tyres, **{name: [key for key in tyres if season[key] == name] for name in ("winter", "all season", "summer")},
        "up to 15 inch": [key for key in tyres if rim[key] <= 15], "16 and 17 inch": [key for key in tyres if rim[key] in (16, 17)], "18 inch and more": [key for key in tyres if rim[key] >= 18],
        "winter, up to 16 inch": [key for key in tyres if season[key] == "winter" and rim[key] <= 16], "winter, 17 inch and more": [key for key in tyres if season[key] == "winter" and rim[key] >= 17],
    }
    kept: dict[str, list[float]] = {}
    for name, keys in groups.items():
        index, line = 100.0, [100.0]
        for night in range(1, len(nights)):
            steps = [math.log(stood[key][night] / stood[key][night - 1]) for key in keys if stood[key][night] and stood[key][night - 1]]
            # One wild step is one tyre's, not the market's.
            steps = [step for step in steps if abs(step) < math.log(2)]
            index *= math.exp(statistics.fmean(steps)) if len(steps) >= 30 else 1.0
            line.append(round(index, 2))
        kept[name] = line
        print(f"I|{name}|{len(keys)}|" + " ".join(f"{night[5:]}:{value:.1f}" for night, value in zip(nights, line)))
    print("\nhow many changed price on a night, of those seen on it and the one before")
    told = []
    for night in range(1, len(nights)):
        both = [key for key in tyres if stood[key][night] and stood[key][night - 1]]
        ways = Counter(moved(stood[key][night - 1], stood[key][night]) for key in both)
        told.append((nights[night], len(both), ways[-1], ways[1]))
    print("N|" + " ".join(f"{night[5:]}:{down}-/{up}+/{both}" for night, both, down, up in told))
    print("\nthe commonest sizes, the same tyres on the first night of the shop's and on the last, the middle price")
    first_of = next(night for night in range(len(nights)) if sum(1 for key in tyres if stood[key][night]) > 0.3 * len(tyres))
    last = len(nights) - 1
    friday = nights.index("2026-11-27") if "2026-11-27" in nights else first_of
    print("first:", nights[first_of], "| Black Friday:", nights[friday], "| last:", nights[last])
    sizes = Counter(f"{sized[key].group(1)}/{sized[key].group(2)} R{sized[key].group(3)}" for key in tyres)
    for size, _count in sizes.most_common(14):
        for name in ("winter", "all season", "summer"):
            keys = [key for key in tyres if season[key] == name and f"{sized[key].group(1)}/{sized[key].group(2)} R{sized[key].group(3)}" == size and stood[key][last] and stood[key][first_of] and stood[key][friday]]
            if len(keys) >= 8:
                at = lambda night: statistics.median(stood[key][night] for key in keys) / 100
                cheapest = lambda night: min(stood[key][night] for key in keys) / 100
                print(f"S|{size}|{name}|{len(keys)} tyres|middle £{at(first_of):.2f} -> £{at(friday):.2f} -> £{at(last):.2f}|cheapest £{cheapest(first_of):.2f} -> £{cheapest(friday):.2f} -> £{cheapest(last):.2f}")
    print("\nsince Black Friday and since the week before Christmas, the same tyres, each by the cards' rule")
    for base in ("2026-11-15", "2026-11-27", "2026-12-18"):
        if base not in nights:
            continue
        then = nights.index(base)
        for name in ("every tyre", "winter", "all season", "summer"):
            keys = [key for key in groups[name] if stood[key][then] and stood[key][last]]
            ways = Counter(moved(stood[key][then], stood[key][last]) for key in keys)
            change = [100 * (stood[key][last] / stood[key][then] - 1) for key in keys]
            if keys:
                print(f"C|{base}|{name}|{len(keys)} tyres|cheaper {ways[-1]} ({100 * ways[-1] / len(keys):.0f}%)|dearer {ways[1]} ({100 * ways[1] / len(keys):.0f}%)|middle change {statistics.median(change):+.1f}%|mean {statistics.fmean(change):+.1f}%")
    makers = defaultdict(list)
    then = nights.index("2026-11-15") if "2026-11-15" in nights else first_of
    for key in tyres:
        if season[key] == "winter" and stood[key][then] and stood[key][last]:
            makers[rows[key][1].split()[0]].append(100 * (stood[key][last] / stood[key][then] - 1))
    print("\nwinter tyres by maker, since", nights[then], "| the mean change of the same tyres")
    print("M|" + " ".join(f"{maker}:{statistics.fmean(changes):+.1f}%({len(changes)})" for maker, changes in sorted(makers.items(), key=lambda row: -len(row[1]))[:16]))
    print("\nFIGURES", json.dumps({"nights": [night for night in nights], "index": kept}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:3]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
