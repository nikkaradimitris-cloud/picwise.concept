"""Of the products a shop's own page shows as reduced tonight ("was £X, now £Y"), how many did PicWise ever see at £X? A read-only
look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_was_prices.py ROOT MEMORY.sqlite FOLDER_OF_THE_NIGHTS_ANSWERS

The feeds say no "was" price. The shops' pages do: the checks' bots read each shown product's page every day and keep the page's
offers with their regular prices (`shop_checks_bot.answer_record`, "g", since 27/12) until the night is recorded (03:07 UTC), so
this runs before that. The price each product stood at on each night since 12/11 is the memory's (`catalogue_memory`).

Counted once a product, its sizes joined; only products whose page's price tonight is the memory's price, so that both speak of the
same price. The repository is public: counts and shares only, no shop named beside them, never a link or an id. Always exits 0.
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
BEFORE_FRIDAY = "2026-11-26"


def moved(before: int, after: int) -> int:
    """-1 cheaper, 1 dearer, 0 the same, by the cards' rule."""
    change = after - before
    if abs(change) < LEAST_PENCE or abs(change) < LEAST_PART * before:
        return 0
    return -1 if change < 0 else 1


def part(some: int, whole: int) -> str:
    return f"{some:,} ({100 * some / max(1, whole):.1f}%)"


def middle(values: list) -> float:
    return round(statistics.median(values), 1) if values else 0.0


def kept_nights(held: list, last: int, seen: int, nights: int) -> dict[int, int]:
    """The price a product stood at on each night it was seen on, from its price's first night."""
    found = {}
    for night in range(held[0][0], nights):
        back = last - night
        if 0 <= back <= 61 and (seen >> back) & 1:
            at = bisect_right(held, (night, 1 << 60)) - 1
            if at >= 0:
                found[night] = held[at][1]
    return found


def judged(was: int, now: int, path: dict[int, int]) -> str:
    """What the nights say of a "was" price: `charged` (it stood there on some night), `never dearer` (tonight's price on every
    night), `between` (dearer than tonight on some night, never at the "was" price)."""
    top = max(path.values())
    if moved(top, was) <= 0:
        return "charged"
    return "never dearer" if moved(now, top) <= 0 else "between"


def main(root: str, memory: str, folder: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src"), str(Path(root) / "deployment" / "bot")]
    import shop_checks_bot as bot
    from picwise_checks.bot_rows import catalogue_rows_of
    from picwise_checks.verdicts import address_parts, page_verdict, same_price, tie
    from picwise_providers import prepared_catalogue
    from picwise_providers.catalogue_memory import product_key
    from picwise_surface.price_check import _departments

    db = sqlite3.connect(f"file:{memory}?mode=ro", uri=True)
    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
    place = {night: at for at, night in enumerate(nights)}
    print("the nights:", len(nights), nights[0], "to", nights[-1])
    prices: dict[str, list] = defaultdict(list)
    for key, night, pence, currency in db.execute("SELECT key, night, price_pence, currency FROM prices ORDER BY key, night"):
        if pence and currency == "GBP" and night in place:
            prices[key].append((place[night], pence))
    known = {key: (shop, " ".join(title.split()), place[last], int(seen or 1))
             for key, shop, title, last, seen in db.execute("SELECT key, shop, title, last_seen, seen_nights FROM products") if key in prices and last in place}
    sources = Counter(row[0] for row in db.execute("SELECT source FROM price_sources"))
    print("products with a price in pounds:", len(known), "| price sources:", dict(sources))

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    if stated:
        prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    print("the catalogue:", held.prepared_at.isoformat(timespec="minutes"), len(held.products), "products of", held.shop_count, "shops")
    department_of, names = _departments()
    department, used = {}, set()
    for product, kinds, second_hand in zip(held.products, held.kinds, held.non_new):
        key = product_key(product)
        department[key] = names.get(department_of.get(min((kind for kind in kinds if kind in department_of), default=""), ""), "")
        if second_hand:
            used.add(key)
    rows, _parts, shared, _orders, _dearer = catalogue_rows_of(held)
    del held
    by_page = bot.prices_by_page(rows.values())

    # Tonight's answers, read a file at a time: only what a product's own page says of its price is kept.
    said, count = {}, Counter()
    for path in sorted(Path(folder).glob("tonight-*.jsonl")):
        answers = bot.Tonight(path).load()
        count["answers"] += len(answers)
        for key, answer in answers.items():
            row = rows.get(key)
            if row is None or key not in known:
                count["not shown, or not in the memory"] += 1
                continue
            if page_verdict(row, answer, shop_reads_pages=True, shared_id=row.product_id in shared).state != "passed" or not answer.read.found:
                count["the page not passed or not read"] += 1
                continue
            tied, _how = tie(row, answer.read, feed_rows_one_price=len(by_page.get(address_parts(row.address), ())) <= 1)
            if tied is None or not tied.price:
                count["no price of its own on the page"] += 1
                continue
            said[key] = (int(round(tied.price * 100)), int(round((tied.regular or 0) * 100)))
        del answers
    print("tonight's answers:", dict(count), "| pages with the product's own price:", len(said))

    today = len(nights) - 1
    first_of = place[BEFORE_FRIDAY]
    left, chosen = Counter(), []
    pages_of, marked_of = Counter(), Counter()
    for key, (now, was) in said.items():
        shop, title, last, seen = known[key]
        pages_of[shop] += 1
        if moved(now, was) <= 0:
            continue
        marked_of[shop] += 1
        path = kept_nights(prices[key], last, seen, today + 1)
        if key in used:
            left["used or refurbished"] += 1
        elif not path or not same_price(path[max(path)] / 100, now / 100):
            left["the page's price is not the memory's"] += 1
        elif min(path) > first_of:
            left["first seen after Black Friday began"] += 1
        elif len([night for night in path if night >= first_of]) < 0.8 * (today + 1 - first_of):
            left["seen on fewer than 8 nights in 10"] += 1
        else:
            chosen.append((key, shop, title, now, was, path))
    marked = sum(marked_of.values())
    print(f"marked as reduced on their own page tonight: {part(marked, len(said))} of {len(marked_of)} shops of {len(pages_of)} | left out: {dict(left)} | followed: {len(chosen)}")
    first = {}
    for one in chosen:
        first.setdefault((one[1], one[2][:30].casefold(), one[3], one[4]), one)
    once = list(first.values())
    whole = [(department.get(one[0], ""), one[1], judged(one[4], one[3], one[5]), one) for one in once]
    apart = names.get("car-tyres", "Car tyres")

    def told(label: str, found: list) -> dict:
        ways = Counter(way for _name, _shop, way, _one in found)
        shops = defaultdict(Counter)
        for _name, shop, way, _one in found:
            shops[shop][way] += 1
        big = [count for count in shops.values() if sum(count.values()) >= 10]
        never = ways["never dearer"] + ways["between"]
        claimed = [100 * (one[4] - one[3]) / one[4] for *_x, one in found]
        usual = [100 * (statistics.median(one[5].values()) - one[3]) / statistics.median(one[5].values()) for *_x, one in found]
        most = max((sum(count.values()) for count in shops.values()), default=0)
        print(f"{label}: {len(found)} products of {len(shops)} shops (the most of one {part(most, len(found))}) | at the \"was\" price on some night {part(ways['charged'], len(found))}"
              f" | never {part(never, len(found))}, of which tonight's price or lower on every night {part(ways['never dearer'], len(found))}, dearer on some night but under it {part(ways['between'], len(found))}"
              f" | the middle cut claimed {middle(claimed)}%, against its own usual price {middle(usual)}%"
              f" | shops with 10 or more: {len(big)}, over half never at it {sum(1 for count in big if 2 * count['charged'] < sum(count.values()))}, none ever at it {sum(1 for count in big if not count['charged'])}"
              f", all of them at it {sum(1 for count in big if count['charged'] == sum(count.values()))}")
        return {"products": len(found), "shops": len(shops), "charged": ways["charged"], "never": never, "never_dearer": ways["never dearer"], "most_of_one": most,
                "claimed": middle(claimed), "usual": middle(usual), "shops_of_10": len(big), "shops_over_half_never": sum(1 for count in big if 2 * count["charged"] < sum(count.values())),
                "shops_none_ever": sum(1 for count in big if not count["charged"])}

    lengths = [len(one[5]) for *_x, one in whole]
    print("the first night of each:", " ".join(f"{night[5:]}:{count}" for night, count in sorted(Counter(nights[min(one[5])] for *_x, one in whole).items())))
    print("nights each was seen on: the middle", middle(lengths), "the fewest", min(lengths, default=0), "the most", max(lengths, default=0))
    figures = told("ALL", whole)
    told("without car tyres", [line for line in whole if line[0] != apart])
    for name in sorted({line[0] for line in whole}):
        found = [line for line in whole if line[0] == name]
        if len(found) >= 50:
            told(f"  D|{name or '(no department)'}", found)
    print("FIGURES WAS", json.dumps({"from": nights[0], "now": nights[-1], "nights": len(nights), "pages": len(said), "marked": marked, "shops_marked": len(marked_of), "shops_read": len(pages_of), **figures}))
    # The shops, without their names: of each with 10 or more, its products, the share at the "was" price on some night, the middle cut claimed.
    shops = defaultdict(list)
    for name, shop, way, one in whole:
        shops[shop].append((name, way, 100 * (one[4] - one[3]) / one[4]))
    for number, (_shop, found) in enumerate(sorted(shops.items(), key=lambda item: -len(item[1])), 1):
        if len(found) >= 10:
            ways = Counter(way for _name, way, _cut in found)
            print(f"  shop {number}|{Counter(name for name, _way, _cut in found).most_common(1)[0][0]}|{len(found)}|at it {part(ways['charged'], len(found))}|never dearer {part(ways['never dearer'], len(found))}|between {ways['between']}"
                  f"|claimed {middle([cut for _name, _way, cut in found])}%")
    # Up to three products of each, for `look_was_shown.py`: how their own pages show the higher price. Never printed.
    if os.environ.get("SAMPLE"):
        sample = []
        for number, (shop, found) in enumerate(sorted(shops.items(), key=lambda item: -len(item[1])), 1):
            mine = [one for _name, held_by, _way, one in whole if held_by == shop]
            picked = mine[::max(1, len(mine) // 3)][:3]
            sample.append({"number": number, "trade": Counter(name for name, _way, _cut in found).most_common(1)[0][0], "pages": [[rows[one[0]].address, one[3], one[4]] for one in picked if rows[one[0]].address]})
        numbers = {shop: number for number, (shop, _found) in enumerate(sorted(shops.items(), key=lambda item: -len(item[1])), 1)}
        slug_of = {name: slug for slug, name in names.items()}
        Path(os.environ["SAMPLE"]).write_text(json.dumps({
            "from": nights[0], "now": nights[-1], "read": len(said), "shops_read": len(pages_of), "marked": marked, "shops_marked": len(marked_of),
            "shops": [shop for shop in sample if shop["pages"]],
            "products": [[numbers[shop], slug_of.get(name, ""), way, one[3], one[4], nights[min(one[5])]] for name, shop, way, one in whole]}), encoding="utf-8")
    at_it = [sum(1 for price in one[5].values() if moved(price, one[4]) <= 0) for _name, _shop, way, one in whole if way == "charged"]
    print("of those at the \"was\" price on some night, the nights at it: the middle", middle(at_it), "| on 7 or more", sum(1 for count in at_it if count >= 7), "| on 28 or more", sum(1 for count in at_it if count >= 28))
    shares = sorted((marked_of[shop] / pages_of[shop] for shop in pages_of if pages_of[shop] >= 20), reverse=True)
    print(f"shops with 20 pages read or more: {len(shares)} | over 9 in 10 of their products marked as reduced: {sum(1 for share in shares if share > 0.9)} | over half: {sum(1 for share in shares if share > 0.5)}"
          f" | under 1 in 10: {sum(1 for share in shares if share < 0.1)} | none: {sum(1 for share in shares if not share)}")
    # What a reader may check: four of each kind, without the shop or the product's name.
    for way in ("never dearer", "between", "charged"):
        for name, _shop, _way, one in [line for line in whole if line[2] == way][::max(1, sum(1 for line in whole if line[2] == way) // 4)][:4]:
            steps = [(nights[night][5:], price / 100) for at, (night, price) in enumerate(sorted(one[5].items())) if not at or price != one[5][sorted(one[5])[at - 1]]]
            print(f"  {way}|{name}|was {one[4] / 100} now {one[3] / 100}|{steps[:8]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:4]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
