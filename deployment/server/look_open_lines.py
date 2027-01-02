"""What would be found if some closed lines of the categories' list were open: a read-only look (2/1/2027), before the owner is asked.

    look_open_lines.py FEED.bin WORK_DIR

The night's own preparation, on copies, as far as the step where the list decides each product (`category_scope.settle_or_keep`): there every product a
card can show is counted by the line the AI gave it, by shop and by price, and the run ends. Lines, shops' names, counts and prices only; nothing is
written anywhere but the runner's own folder.
"""
from __future__ import annotations

import os
import runpy
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from picwise_providers import ai_shelves, category_scope  # noqa: E402
from picwise_providers.catalogue_cap import shop_of  # noqa: E402

# The closed lines looked at, each told by the lines under it.
FAMILIES = (
    "Home & Garden > Decor", "Home & Garden > Linens & Bedding", "Home & Garden > Bathroom Accessories", "Luggage & Bags", "Animals & Pet Supplies", "Baby & Toddler",
    "Home & Garden > Fireplaces", "Home & Garden > Pool & Spa", "Apparel & Accessories > Clothing > Underwear & Socks", "Health & Beauty > Personal Care > Cosmetics > Makeup",
    "Health & Beauty > Personal Care > Cosmetics > Skin Care", "Health & Beauty > Personal Care > Hair Care", "Hardware > Tool Accessories", "Arts & Entertainment", "Media",
)
MOST = 5000  # the most a shop shows


def price_of(product) -> float:
    for name in ("price_amount", "price"):
        value = getattr(product, name, None)
        try:
            if value is not None:
                return float(getattr(value, "amount", value))
        except (TypeError, ValueError):
            pass
    from picwise_providers.decision_labels import parse_price_amount

    return float(parse_price_amount(str(getattr(product, "price_text", "") or "")) or 0.0)


def counted(products) -> None:
    switches, table, second = category_scope.read_switches(), ai_shelves.answers(), ai_shelves.second_answers()
    families = [category_scope.levels_of(name) for name in FAMILIES]
    open_now: Counter = Counter()
    found: dict[str, dict[str, list[tuple[str, float]]]] = defaultdict(lambda: defaultdict(list))
    by_shop: dict[str, Counter] = defaultdict(Counter)
    for product in products:
        levels, _second = category_scope.judged_levels(product, switches, table, second)
        if levels is None:
            continue
        shop = shop_of(product)
        if switches.is_open(levels):
            if switches.under_floor(levels, product) is None:
                open_now[shop] += 1
            continue
        for name, family in zip(FAMILIES, families):
            if levels[: len(family)] == family:
                found[name][" > ".join(levels[: len(family) + 1])].append((shop, price_of(product)))
                by_shop[shop][name] += 1
    print(f"T|{len(products):,} products a card can show; {sum(open_now.values()):,} on an open line; the families looked at hold {sum(len(rows) for lines in found.values() for rows in lines.values()):,}; the first as read: {families[0]}")
    for name in FAMILIES:
        lines = found[name]
        every = [row for rows in lines.values() for row in rows]
        if not every:
            continue
        room = [row for row in every if open_now[row[0]] < MOST]
        print(f"F|{name}|{len(every):,} products of {len({shop for shop, _price in every})} shops|{len(room):,} at shops that show fewer than {MOST:,}")
        for line, rows in sorted(lines.items(), key=lambda pair: -len(pair[1]))[:24]:
            fit = [row for row in rows if open_now[row[0]] < MOST]
            prices = [price for _shop, price in fit if price > 0]
            shops = Counter(shop for shop, _price in fit)
            print(f"L|{line}|{len(rows):,}|with room {len(fit):,}|of {len(shops)} shops|£15 or more {sum(price >= 15 for price in prices):,}|middle £{statistics.median(prices) if prices else 0:.0f}|"
                  + ", ".join(f"{shop} {count}" for shop, count in shops.most_common(6)))
    print("\nshops with room: on an open line now, and what each would bring")
    for shop, lines in sorted(by_shop.items(), key=lambda pair: -sum(pair[1].values())):
        if open_now[shop] < MOST and sum(lines.values()) >= 25:
            print(f"S|{shop}|{open_now[shop]:,}|" + "; ".join(f"{name.split(' > ')[-1]} {count:,}" for name, count in lines.most_common(6)))


def main(feed: str, folder: str) -> int:
    def recording(products):
        try:
            counted(products)
        except Exception as error:  # noqa: BLE001
            import traceback

            print("the look stopped:", type(error).__name__, error)
            print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1200:])
        sys.stdout.flush()
        os._exit(0)

    category_scope.settle_or_keep = recording
    sys.argv = ["prepare_catalogue.py", "--keep-going", "--feed-file", feed, "--out", f"{folder}/catalogue.json.gz", "--static-dir", folder]
    runpy.run_path(str(ROOT / "tools" / "prepare_catalogue.py"), run_name="__main__")
    print("the preparation ended before the list was asked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
