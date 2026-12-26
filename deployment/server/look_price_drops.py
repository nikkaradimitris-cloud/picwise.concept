"""Products shown at a price far under their own price of the nights before: a read-only look.

Seen on 9/12 by the daily task: the quality meter's cards of 8/12 and the deployment of 8/12's
own searches show PCHUB.UK products at £3 (a "Wacom Intuos Pro Large graphic tablet", a "PICO
Neo 3 pro" headset, a "Sandberg Speaker Radio"), each the cheapest card of its search; and the
preparation of that evening's deployment kept 388 of PCHUB.UK's products where the morning's
kept 4,857. PicWise works out no price (`PROJECT_RULES.md` §5): a card shows the shop's own,
its feed's sale price where it is in force (`normalization.sale_price_in_force`), or, after the
checks, its own page's (`checks_applied`, the column `price_source`). Which of them gave such a
price, and since which night, is what this look says, on copies of the server's files only:

    python3 deployment/server/look_price_drops.py CATALOGUE.json.gz --memory MEMORY.sqlite [--shop NAME]

- per shop, the products a card can show and where each one's price comes from: the shop's
  own page, the feed's sale price in force, the feed's usual price;
- the products shown at under half the price the catalogue's memory held for them before
  (`catalogue_memory`: a product's price on the night it was first seen and on each night it
  changed), by shop and by where the price comes from, and how many at under a tenth; for
  each shop its examples, the farthest first: the price now, where it comes from and the night
  it came, the price before and its night, and the row's own price fields;
- the prices under £10 that many products of one shop are shown at;
- for `--shop`, its products by price band and its cheapest, with the same fields and the
  last prices the memory holds for each; its last nights in the memory (rows in the feed, a
  card can show, kept), how many it kept the night before and not tonight and how many are
  new tonight, tonight's by the feed's top shelf and with a barcode; and, given the night's
  public note (`--note`, `/prepared.json`), how many of its products the lowest prices of the
  categories left out, and what its main category and its cap did;
- given the AI's categories (`--shelves`, its answers file copied from the server; added by the
  daily task of 12/12, when three LG 4K televisions of PCHUB.UK were shown at £6.68 though the
  owner's list sets £80 for televisions): how many products a card can show have a line, none
  or no answer yet, by shop; those shown though the categories' list closes their line or their
  price is under the lowest price their line sets, which the night's scope should have left out
  (any is a gap), with the day each was answered, and how many were answered on the catalogue's
  own day, after its preparation; and, for `--shop`, its cheapest with each one's line and that
  lowest price;
- given the checks' ledger (`--ledger`, copied from the server; 12/12): how many of the products a
  card can show it knows and with the site's price read, by shop those with none read; and, for
  `--shop`, its cheapest with each one's state, nights, the site's price read and its tie;
- given the night's decisions of the checks (`--decisions`, what the preparation read; 12/12): of
  the products shown though the categories' list leaves them out, which of the decisions' sets
  each was in (may enter, back within 7 nights of a cut, passed while shown, waiting, cut);
- given the memory too (13/12, when the decisions named the 79 such products in none of their sets:
  kept the night before, so not asked at the gate that night): when each came to be shown, the night
  its unbroken run of kept nights began, the night it was first kept, and the nights it was not
  kept before that run (back after a gap, as a product back from a cut is, or new);
- given `--find` words (13/12, a men's eau de toilette among the cards of "watches"): the products
  whose title holds them, each with its shelves from the feed and the kinds it was read as;
- given `--kind` names (14/12, motorcycle tyres among the cards of "car tyres"): the products read as
  each kind, by their category, by each shelf field and by shop, and its cheapest with their shelves
  and every kind each was read as;
- given `--kinds-again` (14/12): each product's kinds read again by the code on the runner against
  those the night's preparation read: a change of the kind reader measured before it goes up;
- given `--search` words (14/12): each search answered on the copy as the site answers it, with the
  night's kinds and with the kinds read again, its first cards before and after;
- given `--unread-lines` with the AI's categories (15/12, when Google's "Perfume & Cologne", the
  perfume's one line, held some 1,500 products a card can show and the kind 80: the lexicon knew
  neither "Eau de Toilette" nor "Cologne"): for each kind with a list, the products whose AI line is
  on it and how the night read them (as the kind, another kind, an accessory, or no kind or doubtful,
  which no search for the kind shows), the kinds with the most read as no kind first, with their
  cheapest such; with `--kinds-again`, read with the code on the runner too. A gap of the lexicon
  or the reader shows here before any meter sees it: the meter judges the cards a search shows,
  never the products it misses. `--unread-detail N` gives the first N kinds and lines their examples
  (12 by default).

Half is the checks' own measure of a price far apart (`picwise_checks.verdicts.far_apart`,
the rules' 7.5). Counts, shops, titles, prices and nights only: never a link or an id. Run by
.github/workflows/server-look-price-drops.yml on GitHub's runner; nothing on the server or the
site changes. Always exits 0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

EXAMPLES = 12
SHOPS_LISTED = 25
# Under half the price before: the checks' own "far apart" (rules 7.5).
FAR = 0.5
VERY_FAR = 0.1
# A price that many of one shop's products are shown at, under this, is listed.
LOW = 10.0
MANY = 20
# The row's own fields printed beside an example: where a price can come from.
FIELDS = ("price", "sale_price", "sale_price_effective_date", "search_price", "price_source")

PAGE = "the shop's page"
SALE = "the feed's sale price"
USUAL = "the feed's usual price"
SOURCES = (PAGE, SALE, USUAL)


def _ready() -> None:
    root = Path(__file__).resolve().parents[2]
    for folder in (root, root / "src"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


def _short(text: Any, width: int = 70) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= width else text[: width - 3] + "..."


def _pounds(pence: int | None) -> str:
    return "?" if pence is None else f"£{pence / 100:,.2f}"


def source_of(raw: Mapping[str, Any], prepared_at: Any) -> str:
    """Where a shown product's price comes from, as the preparation chose it."""
    from picwise_providers.checks_applied import PRICE_SOURCE_COLUMN, SHOP_SITE
    from picwise_providers.normalization import SALE_USED, sale_price_reading

    if str(raw.get(PRICE_SOURCE_COLUMN) or "") == SHOP_SITE:
        return PAGE
    if sale_price_reading(raw, now=prepared_at) == SALE_USED:
        return SALE
    return USUAL


def fields_of(raw: Mapping[str, Any]) -> str:
    said = [f"{name}={_short(raw.get(name), 40)}" for name in FIELDS if str(raw.get(name) or "").strip()]
    return "; ".join(said) or "no price field"


def history(db: sqlite3.Connection | None, key: str) -> list[tuple[str, int | None, str]]:
    """The memory's prices of a product, the oldest first: (night, pence, currency)."""
    if db is None:
        return []
    return [tuple(row) for row in db.execute(
        "SELECT night, price_pence, currency FROM prices WHERE key = ? ORDER BY night", (key,)
    )]


def before_and_since(prices: Sequence[tuple[str, int | None, str]], now_pence: int,
                     currency: str) -> tuple[tuple[str, int] | None, str]:
    """The last price the memory held that is not today's, with its night, and the night the
    product's price became today's ("" when the memory never held another)."""
    since = ""
    for night, pence, its_currency in reversed(prices):
        if pence is None:
            continue
        if pence == now_pence and (not its_currency or not currency or its_currency == currency):
            since = night
            continue
        if its_currency and currency and its_currency != currency:
            return None, since
        return (night, pence), since
    return None, since


def look(products: Sequence[Any], prepared_at: Any, db: sqlite3.Connection | None, *, shop_named: str = "") -> None:
    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name

    by_shop: dict[str, Counter] = defaultdict(Counter)
    sources: Counter = Counter()
    drops: dict[str, list[tuple[float, str, str, str, int, str, int, str, str]]] = defaultdict(list)
    at_price: Counter = Counter()
    named: list[tuple[int, str, str, str, list]] = []
    for product in products:
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        shop = " ".join(str(extract_merchant_name(raw) or "").split()) or "(no shop named)"
        source = source_of(raw, prepared_at)
        sources[source] += 1
        by_shop[shop][source] += 1
        amount = parse_price_amount(product.price_text)
        if amount is None:
            by_shop[shop]["no price read"] += 1
            continue
        now_pence = int(round(amount * 100))
        currency = str(product.currency or "").strip().upper()
        if amount < LOW:
            at_price[(shop, now_pence)] += 1
        prices = history(db, product_key(product))
        before, since = before_and_since(prices, now_pence, currency)
        if shop_named and shop == shop_named:
            named.append((now_pence, source, _short(product.title), fields_of(raw), prices[-3:]))
        if before is None or before[1] <= 0 or now_pence >= FAR * before[1]:
            continue
        drops[shop].append((now_pence / before[1], source, since or "?", before[0], before[1], _short(product.title),
                            now_pence, fields_of(raw), currency))

    total = sum(sources.values())
    nights = []
    if db is not None:
        nights = [tuple(row) for row in db.execute("SELECT night, kept FROM nights ORDER BY night")]
    print(f"the catalogue of {prepared_at.isoformat() if hasattr(prepared_at, 'isoformat') else prepared_at}: "
          f"{total:,} products a card can show, {len(by_shop):,} shops")
    if nights:
        print(f"the memory: {len(nights)} nights, the last {', '.join(f'{night} ({kept:,} kept)' for night, kept in nights[-3:])}")
    else:
        print("the memory: not read")
    print("where the prices come from: " + "; ".join(f"{name} {sources[name]:,}" for name in SOURCES))
    print(f"by shop (the {SHOPS_LISTED} with most products):")
    for shop, counts in sorted(by_shop.items(), key=lambda item: (-sum(item[1][s] for s in SOURCES), item[0]))[:SHOPS_LISTED]:
        print(f"  {shop}: {sum(counts[s] for s in SOURCES):,}; its page {counts[PAGE]:,}, the feed's sale price "
              f"{counts[SALE]:,}, the feed's usual price {counts[USUAL]:,}")

    shown_far = sum(len(rows) for rows in drops.values())
    very_far = sum(1 for rows in drops.values() for row in rows if row[0] < VERY_FAR)
    print()
    print(f"shown at under half their price before: {shown_far:,} products of {len(drops):,} shops; "
          f"under a tenth: {very_far:,}")
    for shop, rows in sorted(drops.items(), key=lambda item: (-len(item[1]), item[0])):
        by_source = Counter(row[1] for row in rows)
        came = Counter(row[2] for row in rows)
        print(f"  {shop}: {len(rows):,} ({', '.join(f'{name} {by_source[name]:,}' for name in SOURCES if by_source[name])}); "
              f"under a tenth {sum(1 for row in rows if row[0] < VERY_FAR):,}; the night each came: "
              + ", ".join(f"{night} {count:,}" for night, count in sorted(came.items())))
        for ratio, source, since, night_before, before_pence, title, now_pence, fields, _currency in sorted(rows)[:EXAMPLES]:
            print(f"      {_pounds(now_pence)} ({source}, since {since}), was {_pounds(before_pence)} ({night_before}): "
                  f"{title} | {fields}")

    print()
    common = [(count, shop, pence) for (shop, pence), count in at_price.items() if count >= MANY]
    print(f"prices under £{LOW:.0f} that {MANY} or more of one shop's products are shown at: {len(common)}")
    for count, shop, pence in sorted(common, key=lambda item: (-item[0], item[1], item[2]))[:SHOPS_LISTED]:
        print(f"  {shop}: {count:,} at {_pounds(pence)}")

    if shop_named:
        print()
        bands = Counter()
        for pence, *_rest in named:
            pounds = pence / 100
            bands["under £5" if pounds < 5 else "£5 to £20" if pounds < 20 else "£20 to £100" if pounds < 100
                  else "£100 and over"] += 1
        print(f"{shop_named}: {len(named):,} products a card can show; "
              + ", ".join(f"{band} {bands[band]:,}" for band in ("under £5", "£5 to £20", "£20 to £100", "£100 and over")))
        cheap = Counter(source for pence, source, *_rest in named if pence < 500)
        print(f"{shop_named}, under £5, where the price comes from: "
              + "; ".join(f"{name} {cheap[name]:,}" for name in SOURCES))
        print(f"{shop_named}, its {EXAMPLES * 2} cheapest (the price, where it comes from, the title, the row's fields, "
              "the memory's last prices):")
        for pence, source, title, fields, last in sorted(named)[: EXAMPLES * 2]:
            said = ", ".join(f"{night} {_pounds(price)}" for night, price, _currency in last) or "none"
            print(f"  {_pounds(pence)} ({source}): {title} | {fields} | memory: {said}")


def shop_story(db: sqlite3.Connection | None, products: Sequence[Any], shop_named: str,
               note: Mapping[str, Any] | None = None) -> None:
    """How the shop named came to show what it shows tonight: the memory's nights of it, what
    left and came, tonight's by the feed's top shelf and with a barcode, and the night's note."""
    from picwise_providers.normalization import extract_merchant_name

    if db is not None:
        rows = [tuple(row) for row in db.execute(
            "SELECT night, rows, shown, kept FROM shop_nights WHERE shop = ? ORDER BY night", (shop_named,))]
        print(f"{shop_named}, its last nights in the memory (rows in the feed / a card can show / kept): "
              + ("; ".join(f"{night} {r:,}/{s:,}/{k:,}" for night, r, s, k in rows[-7:]) or "none"))
        nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
        if len(nights) >= 2:
            last, before = nights[-1], nights[-2]
            left = db.execute("SELECT COUNT(*) FROM products WHERE shop = ? AND last_seen = ?",
                              (shop_named, before)).fetchone()[0]
            new = db.execute("SELECT COUNT(*) FROM products WHERE shop = ? AND first_seen = ?",
                             (shop_named, last)).fetchone()[0]
            print(f"{shop_named}, in the memory: kept on {before} and not on {last} {left:,}; "
                  f"first kept on {last} {new:,}")
    shelves: Counter = Counter()
    barcodes = 0
    mine = 0
    for product in products:
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        if " ".join(str(extract_merchant_name(raw) or "").split()) != shop_named:
            continue
        mine += 1
        shelves[str(product.category_text or "").split(">")[0].strip() or "(none)"] += 1
        if str(raw.get("gtin") or raw.get("ean") or raw.get("upc") or "").strip():
            barcodes += 1
    print(f"{shop_named}, tonight's {mine:,} by the feed's top shelf: "
          + ", ".join(f"{name} {count:,}" for name, count in shelves.most_common(6)) + f"; with a barcode {barcodes:,}")
    if not isinstance(note, Mapping):
        return
    checks = note.get("checks") if isinstance(note.get("checks"), Mapping) else {}
    department = checks.get("main_department") if isinstance(checks.get("main_department"), Mapping) else {}
    for entry in department.get("shops") or []:
        if isinstance(entry, Mapping) and entry.get("shop") == shop_named:
            print(f"{shop_named}, its main category tonight: {entry.get('main')} ({int(entry.get('main_rows') or 0):,} of "
                  f"{int(entry.get('rows') or 0):,} rows; closed: {bool(entry.get('closed'))}); "
                  f"{int(entry.get('products') or 0):,} a card can show, {int(entry.get('kept') or 0):,} of its main category")
    categories = note.get("categories") if isinstance(note.get("categories"), Mapping) else {}
    if "under_floor" in categories:
        mine_under = next((int(entry.get("under_floor") or 0) for entry in categories.get("under_floor_by_shop") or []
                           if isinstance(entry, Mapping) and entry.get("shop") == shop_named), 0)
        print(f"{shop_named}, under the lowest price of their category tonight (the owner's list, 24/11): {mine_under:,} "
              f"of its products a card can show; of every shop {int(categories.get('under_floor') or 0):,}")
    cap = checks.get("shop_cap") if isinstance(checks.get("shop_cap"), Mapping) else {}
    for entry in cap.get("shops") or []:
        if isinstance(entry, Mapping) and entry.get("shop") == shop_named:
            steps = entry.get("kept_by_step") if isinstance(entry.get("kept_by_step"), Mapping) else {}
            print(f"{shop_named}, its cap tonight: kept {int(entry.get('kept') or 0):,} of {int(entry.get('products') or 0):,} ("
                  + ", ".join(f"{name} {int(count or 0):,}" for name, count in steps.items() if count)
                  + f"); waiting at the gate {int(entry.get('waiting_at_the_gate') or 0):,}")


def answer_days(path: Path | None, keys: set[str]) -> dict[str, str]:
    """The day each of these keys was answered (the scan's answers file, its "at"); {} unread."""
    import gzip

    if path is None:
        return {}
    found: dict[str, str] = {}
    try:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for text in handle:
                try:
                    record = json.loads(text)
                except ValueError:
                    continue
                if isinstance(record, dict) and record.get("k") in keys:
                    found[record["k"]] = str(record.get("at") or "")
    except (OSError, EOFError):
        return {}
    return found


def categories_look(products: Sequence[Any], *, shop_named: str = "", night: str = "") -> list[Any]:
    """The AI's categories of the products a card can show, read from its answers file (`--shelves`,
    copied from the server; the second reading's beside it): how many have a line, none or no answer
    yet, by shop; those the categories' list closes or whose price is under the lowest price their
    line sets (the owner's list of 24/11), which the night's scope should have left out, so that any
    is a gap; the day each of those was answered, and how many products were answered on the
    catalogue's own day (`night`: the scan runs at 05:20 UTC, after the preparation of 04:17, so the
    preparation could not read those answers); and, for the shop named, its cheapest with each
    one's line and that lowest price."""
    from picwise_providers import ai_shelves
    from picwise_providers.category_scope import judged_levels, read_switches
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name

    table = ai_shelves.answers()
    if not table:
        print("the AI's categories: no answers could be read")
        return []
    switches = read_switches()
    if switches is None:
        print("the AI's categories: the categories' list could not be read")
        return []
    second = ai_shelves.second_answers() if switches.second else {}
    left_out: list[Any] = []
    words = {"line": "a line", "none": "no line", "unasked": "no answer yet"}
    seen: list[tuple[str, str, str, int, str, str, str, str]] = []
    for product in products:
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        shop = " ".join(str(extract_merchant_name(raw) or "").split()) or "(no shop named)"
        key = ai_shelves.key_of(product.title, product.brand, raw)
        state = ai_shelves.category_state(product.title, product.brand, raw) or "unasked"
        amount = parse_price_amount(product.price_text)
        pence = int(round(amount * 100)) if amount is not None else -1
        said, line, gap = words.get(state, state), "", ""
        levels, by_second = judged_levels(product, switches, table, second)
        if levels is not None:
            # The AI's own words for its line; the second reading's as the list reads them.
            line = (" > ".join(levels) + " (the second reading)" if by_second
                    else " ".join(str(ai_shelves.line_of(product.title, product.brand, raw, table, key) or "").split()))
            said = line
            lowest = switches.floor(levels)
            if lowest is not None:
                said += f"; its lowest price £{float(lowest.min_price or 0):g} ({lowest.google})"
            gap = ("closed" if not switches.is_open(levels)
                   else "under" if switches.under_floor(levels, product) is not None else "")
            if gap:
                said += ": CLOSED BY THE LIST" if gap == "closed" else ": UNDER IT"
        seen.append((shop, key, state, pence, _short(product.title, 60), line, gap, said))
        if gap or state == "none":
            left_out.append(product)
    configured = str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip()
    days = answer_days(Path(configured) if configured else None, {row[1] for row in seen})

    def answered(key: str) -> str:
        return f" (answered {days[key]})" if days.get(key) else ""

    states = Counter(row[2] for row in seen)
    print()
    print(f"the AI's categories of the {len(seen):,} products a card can show: "
          + ", ".join(f"{words[state]} {states[state]:,}" for state in words))
    for state in ("unasked", "none"):
        shops = Counter(row[0] for row in seen if row[2] == state)
        if shops:
            print(f"  {words[state]}, by shop: " + ", ".join(f"{shop} {count:,}" for shop, count in shops.most_common(10)))
    if night and days:
        today = [row for row in seen if days.get(row[1]) == night]
        print(f"answered on {night}, after the night's preparation (the scan runs at 05:20 UTC, the preparation at "
              f"04:17): {len(today):,} of them; closed by the list {sum(1 for row in today if row[6] == 'closed'):,}, "
              f"under their line's lowest price {sum(1 for row in today if row[6] == 'under'):,}, "
              f"no line {sum(1 for row in today if row[2] == 'none'):,}")
    for gap, told in (("closed", "closed by the categories' list"),
                      ("under", "under the lowest price their line sets")):
        rows = [row for row in seen if row[6] == gap]
        shops = Counter(row[0] for row in rows)
        print(f"shown though {told}: {len(rows):,}"
              + (" (" + ", ".join(f"{shop} {count:,}" for shop, count in shops.most_common(10)) + ")" if rows else ""))
        for shop, key, _state, pence, title, line, _gap, _said in sorted(rows, key=lambda row: (row[3], row[4]))[:EXAMPLES]:
            print(f"      {_pounds(pence if pence >= 0 else None)} {shop}: {title} | {line}{answered(key)}")
    if shop_named:
        mine = sorted((row for row in seen if row[0] == shop_named), key=lambda row: (row[3], row[4]))
        print(f"{shop_named}, its {EXAMPLES * 2} cheapest with the AI's line and the lowest price it sets:")
        for _shop, key, _state, pence, title, _line, _gap, said in mine[: EXAMPLES * 2]:
            print(f"  {_pounds(pence if pence >= 0 else None)}: {title} | {said}{answered(key)}")
    return left_out


def decisions_look(products: Sequence[Any], decisions_path: Path) -> None:
    """What the night's decisions of the checks (`--decisions`, copied from the server: what the
    preparation read at 04:17) said of the products given, those the categories' list leaves out
    though shown: whether each was among the products that may enter (`enter`: not shown the night
    before, passed), back within 7 nights of a cut (`returning`, 8.2), passed while shown
    (`passed`), waiting (`wait`) or cut (`cut`), and the night of its pass. To read how they
    passed the gate (`checks_applied.may_enter`) with no category answered yet."""
    import gzip

    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.decision_labels import parse_price_amount

    try:
        with gzip.open(decisions_path, "rt", encoding="utf-8") as handle:
            document = json.load(handle)
    except (OSError, EOFError, ValueError) as error:
        print(f"the night's decisions could not be read: {type(error).__name__}")
        return
    sets = {name: frozenset(document.get(name) or ()) for name in ("enter", "returning", "passed")}
    wait = document.get("wait") or {}
    cut = document.get("cut") or {}
    night_of: dict[str, str] = {}
    for night, keys in (document.get("passed_on") or {}).items():
        for key in keys:
            night_of[key] = night
    print()
    print(f"the night's decisions ({document.get('night') or '?'}): enter {len(sets['enter']):,}, returning "
          f"{len(sets['returning']):,}, passed {len(sets['passed']):,}, wait {len(wait):,}, cut {len(cut):,}")
    if not products:
        return
    tally: Counter = Counter()
    print(f"of the {len(products):,} products shown though the categories' list leaves them out:")
    for product in sorted(products, key=lambda item: (parse_price_amount(item.price_text) or 0.0, str(item.title))):
        key = product_key(product)
        said = [name for name in ("enter", "returning", "passed") if key in sets[name]]
        if key in wait:
            said.append(f"wait ({wait[key]})")
        if key in cut:
            said.append(f"cut ({cut[key]})")
        if key in night_of:
            said.append(f"passed on {night_of[key]}")
        tally[", ".join(name for name in said if not name.startswith("passed on")) or "in none"] += 1
        print(f"  {_short(product.title, 60)} | " + ("; ".join(said) or "in none of them"))
    print("  in all: " + ", ".join(f"{name} {count:,}" for name, count in tally.most_common()))


def memory_nights_look(products: Sequence[Any], db: sqlite3.Connection | None) -> None:
    """When each product the categories' list leaves out though shown came to be shown, by the catalogue's
    memory (the daily task of 13/12): the night its unbroken run of kept nights up to its last began, the
    night it was first kept, and how many prepared nights it was not kept before that run. A product back
    from a cut (the checks' 8.2) shows a gap before its run; one first kept on its run's first night came
    new. To read how they passed the categories' gate when the night's decisions name them in none of
    their sets (kept the night before, so not asked at the gate tonight)."""
    if db is None or not products:
        return
    from picwise_providers.catalogue_memory import SEEN_NIGHTS_KEPT, product_key
    from picwise_providers.decision_labels import parse_price_amount

    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night DESC")]
    if not nights:
        print("the memory names no night")
        return
    tally: Counter = Counter()
    print()
    print(f"of the {len(products):,} products shown though the categories' list leaves them out, when each came "
          f"to be shown (the memory's {len(nights)} nights, the last {nights[0]}):")
    for product in sorted(products, key=lambda item: (parse_price_amount(item.price_text) or 0.0, str(item.title))):
        row = db.execute("SELECT first_seen, last_seen, seen_nights FROM products WHERE key = ?",
                         (product_key(product),)).fetchone()
        if row is None:
            tally["not in the memory"] += 1
            print(f"  {_short(product.title, 60)} | not in the memory")
            continue
        first_seen, last_seen, bits = str(row[0]), str(row[1]), int(row[2] or 1)
        # Bit k of `seen_nights` is the k-th prepared night before the night it was last kept.
        start = nights.index(last_seen) if last_seen in nights else 0
        window = min(SEEN_NIGHTS_KEPT, len(nights) - start)
        run = 0
        while run < window and bits >> run & 1:
            run += 1
        since = nights[start + max(run, 1) - 1]
        gap = 0
        while run + gap < window and not bits >> (run + gap) & 1:
            gap += 1
        nights_word = "night" if gap == 1 else "nights"
        if first_seen >= since:
            what = "new"
            said = f"kept since {since}, first kept then"
        elif run >= window:
            what = "kept every night the memory's window holds"
            said = f"kept since {since} or before, first kept {first_seen}"
        elif run + gap < window:
            what = f"back after {gap} {nights_word} not kept"
            said = f"kept since {since}, first kept {first_seen}, not kept the {gap} {nights_word} before"
        else:
            what = f"back after {gap} {nights_word} or more not kept"
            said = f"kept since {since}, first kept {first_seen}, not kept the {gap} {nights_word} before or more"
        if last_seen != nights[0]:
            said += f" (last kept {last_seen})"
        tally[f"kept since {since}, {what}"] += 1
        print(f"  {_short(product.title, 60)} | {said}")
    print("  in all: " + "; ".join(f"{name} {count:,}" for name, count in sorted(tally.items())))


FIND_FIELDS = ("google_product_category", "product_type", "merchant_category", "category_name",
               "merchant_product_category_path")


def find_look(prepared: Any, phrases: Sequence[str], *, most: int = 20) -> None:
    """The products a card can show whose title holds every word of one of `phrases` (`--find`, the daily
    task of 13/12, when the quality meter found a men's eau de toilette among the cards of "watches"):
    each one's price, shop and title, the shelves its feed gives it, and the kinds the preparation read it
    as, which decide what it is found by. Never a link or an id."""
    products = getattr(prepared, "products", ()) or ()
    kinds = getattr(prepared, "kinds", ()) or ()
    fields_all = getattr(prepared, "search_fields", ()) or ()
    # With the AI's categories (`--shelves`), each one's AI line and the day it was answered, and the kinds
    # this code reads, its own words' and those the kinds' lists leave it (the daily task of 22/12: two
    # Toshiba drives read as storage drives by the night, doubtful when read again).
    from picwise_providers.search_selection import _product_search_fields, kinds_read

    try:
        from picwise_providers import ai_shelves

        table = ai_shelves.answers()
    except Exception:  # a look only
        ai_shelves, table = None, {}
    configured = str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip() if ai_shelves else ""
    for phrase in phrases:
        words = [word for word in phrase.lower().split() if word]
        if not words:
            continue
        found = [(index, product) for index, product in enumerate(products)
                 if all(word in str(product.title).lower() for word in words)]
        print()
        print(f"the products whose title holds \"{phrase}\": {len(found):,}")
        keys = {}
        if table:
            for index, product in found[:most]:
                raw = product.raw if isinstance(product.raw, Mapping) else {}
                keys[index] = ai_shelves.key_of(product.title, product.brand, raw)
        days = answer_days(Path(configured) if configured else None, set(keys.values())) if keys else {}
        for index, product in found[:most]:
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            its_kinds = sorted(kinds[index]) if index < len(kinds) else []
            shelves = "; ".join(f"{name}={_short(raw.get(name), 160)}" for name in FIND_FIELDS
                                if str(raw.get(name) or "").strip())
            print(f"  £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 80)}")
            print(f"    its category: {_short(product.category_text, 90) or '-'}; {shelves or 'no shelf field'}")
            print(f"    its brand: {_short(product.brand, 60) or '-'}; read as: {', '.join(its_kinds) or 'no kind'}")
            fields = fields_all[index] if index < len(fields_all) and fields_all[index] else _product_search_fields(product)
            try:
                own, checked, _key = kinds_read(product, fields)
                again = (f"read again: its own words {', '.join(sorted(own)) or 'no kind'}; "
                         f"with the kinds' lists {', '.join(sorted(checked)) or 'no kind'}")
            except Exception:  # a look only
                again = "read again: could not be read"
            if index in keys:
                line = " ".join(str(ai_shelves.line_of(product.title, product.brand, raw, table, keys[index]) or "").split())
                day = f" (answered {days[keys[index]]})" if days.get(keys[index]) else ""
                again += f"; its AI line: {line or 'none'}{day}"
            print(f"    {again}")
        if len(found) > most:
            print(f"  and {len(found) - most:,} more")


# A row's fields never printed by the kind look: links, pictures, ids and codes (the log is public).
_UNPRINTED_WORDS = frozenset({"id", "ids", "link", "links", "url", "urls", "image", "images", "thumb", "gtin", "ean",
                              "mpn", "upc", "isbn", "sku", "code", "codes", "token", "key", "deep"})
_LINK_RE = None


def other_fields(raw: Mapping[str, Any], *, width: int = 50) -> str:
    """A row's own fields besides its title, category, shelves and shop, each short, for the kind look:
    never a link, a picture, an id or a code, and a link inside a value is said as "(link)"."""
    import re

    global _LINK_RE
    if _LINK_RE is None:
        _LINK_RE = re.compile(r"(?:https?://|www\.)\S+", flags=re.IGNORECASE)
    told = set(FIND_FIELDS) | {"merchant_name", "product_name", "title", "price", "search_price", "currency"}
    said = []
    for name in sorted(raw):
        words = set(re.split(r"[^a-z0-9]+", str(name).lower()))
        if name in told or str(name).lower().startswith("aw_") or words & _UNPRINTED_WORDS:
            continue
        value = _short(_LINK_RE.sub("(link)", str(raw.get(name) or "")), width)
        if value:
            said.append(f"{name}={value}")
    return "; ".join(said)


def kind_look(prepared: Any, kind_ids: Sequence[str], *, most: int = 15, groups: int = 12) -> None:
    """What a kind holds (`--kind`, the daily task of 14/12, when the quality meter's cards of 13/12 showed
    motorcycle tyres among "car tyres", a fax modem and a VoIP adapter among "router", a laptop's display
    panel among "tv", hiking shoes among "boots"): how many products a card can show the preparation read
    as each kind named, by the category their feed gives them, by each shelf field of theirs, by the AI's
    category line when its answers are read (`--shelves`), by shop, and the cheapest, each with its
    category, shelves, AI line, its row's other fields and every kind it was read as. Where a wrong product
    of a kind comes from, and what could tell it apart, not only what it is. Never a link or an id."""
    from picwise_providers import ai_shelves
    from picwise_providers.decision_labels import parse_price_amount

    table = ai_shelves.answers() if str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip() else {}

    def ai_line(product: Any, raw: Mapping[str, Any]) -> str:
        if not table:
            return ""
        key = ai_shelves.key_of(product.title, product.brand, raw)
        return " ".join(str(ai_shelves.line_of(product.title, product.brand, raw, table, key) or "").split())

    products = getattr(prepared, "products", ()) or ()
    kinds = getattr(prepared, "kinds", ()) or ()
    for kind_id in kind_ids:
        held = [index for index, its in enumerate(kinds) if index < len(products) and kind_id in its]
        print()
        print(f"the products read as \"{kind_id}\": {len(held):,}")
        if not held:
            continue
        by_category: Counter = Counter()
        by_field: dict[str, Counter] = defaultdict(Counter)
        by_line: Counter = Counter()
        by_shop: Counter = Counter()
        for index in held:
            product = products[index]
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            by_category[_short(product.category_text, 200) or "-"] += 1
            for name in FIND_FIELDS[1:]:
                value = _short(raw.get(name), 90)
                if value:
                    by_field[name][value] += 1
            if table:
                by_line[_short(ai_line(product, raw), 200) or "no line or no answer"] += 1
            by_shop[" ".join(str(raw.get("merchant_name") or "?").split())] += 1
        print("  by its category: " + "; ".join(f"{name} {count:,}" for name, count in by_category.most_common(groups)))
        for name in FIND_FIELDS[1:]:
            if by_field[name]:
                print(f"  by {name}: " + "; ".join(f"{value} {count:,}" for value, count in by_field[name].most_common(groups)))
        if by_line:
            print("  by the AI's line: " + "; ".join(f"{name} {count:,}" for name, count in by_line.most_common(groups)))
        print("  by shop: " + "; ".join(f"{name} {count:,}" for name, count in by_shop.most_common(groups)))

        def amount(index: int) -> float:
            value = parse_price_amount(products[index].price_text)
            return float(value) if value is not None else float("inf")

        print(f"  its {min(most, len(held))} cheapest:")
        for index in sorted(held, key=amount)[:most]:
            product = products[index]
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            shelves = "; ".join(f"{name}={_short(raw.get(name), 60)}" for name in FIND_FIELDS[1:]
                                if str(raw.get(name) or "").strip())
            print(f"  £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 80)}")
            print(f"    its category: {_short(product.category_text, 90) or '-'}; {shelves or 'no shelf field'}")
            if table:
                print(f"    the AI's line: {ai_line(product, raw) or 'no line or no answer'}")
            print(f"    its other fields: {other_fields(raw) or '-'}")
            print(f"    read as: {', '.join(sorted(kinds[index]))}")


def kinds_again_look(prepared: Any, *, examples: int = 6, pairs: int = 60, kinds_listed: int = 40,
                     lost_ways: int = 60) -> None:
    """The kinds the code on the runner reads for each product a card can show, against the kinds the
    night's preparation read with the code on the server (`--kinds-again`, the daily task of 14/12: a
    change of the kind reader measured on the server's own catalogue before it is put to the owner):
    how many products change, by their kinds before and after, with the cheapest examples of each; and
    per kind, the products it gains and loses; and, past the commonest ways, every other way a product
    loses a kind it was read as, with its cheapest (the daily task of 16/12: the risky changes are the few,
    not the many). Read with the AI's categories when given (`--shelves`),
    as the preparation reads them; an answer the AI gave after the preparation can change a product too.
    Nothing is asked of any AI. Never a link or an id."""
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.search_selection import _product_search_fields, kinds_read

    products = getattr(prepared, "products", ()) or ()
    kinds = getattr(prepared, "kinds", ()) or ()
    fields_all = getattr(prepared, "search_fields", ()) or ()
    moved: Counter = Counter()
    samples: dict[tuple[str, str], list[int]] = defaultdict(list)
    gained: Counter = Counter()
    lost: Counter = Counter()
    unread = 0

    def amount(index: int) -> float:
        value = parse_price_amount(products[index].price_text)
        return float(value) if value is not None else float("inf")

    for index, product in enumerate(products):
        if index >= len(kinds):
            break
        fields = fields_all[index] if index < len(fields_all) and fields_all[index] else _product_search_fields(product)
        try:
            now = kinds_read(product, fields)[1]
        except Exception:  # a look only: a product it cannot read again is counted
            unread += 1
            continue
        before = kinds[index]
        if now == before:
            continue
        pair = (", ".join(sorted(before)) or "no kind", ", ".join(sorted(now)) or "no kind")
        moved[pair] += 1
        samples[pair].append(index)
        for kind in now - before:
            gained[kind] += 1
        for kind in before - now:
            lost[kind] += 1
    print()
    print(f"the kinds read again by this code: {sum(moved.values()):,} of {len(products):,} products change"
          + (f"; {unread:,} could not be read again" if unread else ""))
    for (before, after), count in moved.most_common(pairs):
        print(f"  {before} -> {after}: {count:,}")
        for index in sorted(samples[(before, after)], key=amount)[:examples]:
            product = products[index]
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            print(f"    £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 70)} | "
                  f"{_short(product.category_text, 90) or '-'}")
    if len(moved) > pairs:
        rest = moved.most_common()[pairs:]
        print(f"  and {len(rest):,} more ways, {sum(count for _pair, count in rest):,} products")
        losing = [(pair, count) for pair, count in rest if _loses_a_kind(*pair)]
        if losing:
            print(f"  of those, the ways a product loses a kind it was read as ({len(losing):,} ways, "
                  f"{sum(count for _pair, count in losing):,} products), each with its cheapest:")
            for (before, after), count in losing[:lost_ways]:
                print(f"    {before} -> {after}: {count:,}")
                for index in sorted(samples[(before, after)], key=amount)[:2]:
                    product = products[index]
                    raw = product.raw if isinstance(product.raw, Mapping) else {}
                    print(f"      £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 70)} | "
                          f"{_short(product.category_text, 90) or '-'}")
            if len(losing) > lost_ways:
                print(f"    and {len(losing) - lost_ways:,} more")
    if gained or lost:
        names = sorted(set(gained) | set(lost), key=lambda kind: -(gained[kind] + lost[kind]))[:kinds_listed]
        print("  per kind, gained and lost: " + "; ".join(f"{kind} +{gained[kind]:,} -{lost[kind]:,}" for kind in names))


# The names a kinds' look gives what is no kind of product: a product losing only one of these loses no kind.
_NO_KIND_NAMES = frozenset({"__uncertain_kind__", "__accessory__", "no kind"})


def _loses_a_kind(before: str, after: str) -> bool:
    """Does a way of `kinds_again_look` ("t_shirt -> __uncertain_kind__") take from a product a kind it
    was read as? Gaining a narrower kind ("shirt -> polo_shirt, shirt") or leaving doubt does not."""
    gone = set(before.split(", ")) - set(after.split(", "))
    return any(kind not in _NO_KIND_NAMES for kind in gone)


def exact_lines_look(prepared: Any, *, kinds_listed: int = 40, examples: int = 2) -> None:
    """The products read as a kind whose AI line is on that kind's list only by a line the kinds' check
    added (`exact` in `data/kind_lines/google_lines_by_kind.json`), not by a line the AI chose: the
    daily task of 16/12 found odd lines among them (Google's "Gardening" on face cream's, "Beds & Bed
    Frames" on bicycle helmets', "Televisions" on desk phones'). By kind and line, with the cheapest.
    Read-only; nothing is asked of any AI. Never a link or an id."""
    from picwise_providers import ai_shelves
    from picwise_providers.decision_labels import parse_price_amount

    table = ai_shelves.answers() if str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip() else {}
    print()
    if not table:
        print("the kinds passing by a line the check added: no answers of the AI could be read")
        return
    lists = ai_shelves.kind_lists()
    own = {kind: tuple(entry for entry in allowed if not entry[1]) for kind, allowed in lists.items()}
    added = {kind: tuple(entry for entry in allowed if entry[1]) for kind, allowed in lists.items()}
    products = getattr(prepared, "products", ()) or ()
    kinds = getattr(prepared, "kinds", ()) or ()
    by_kind: Counter = Counter()
    by_line: dict[str, Counter] = defaultdict(Counter)
    samples: dict[tuple[str, str], list[int]] = defaultdict(list)
    on_added = 0

    def amount(index: int) -> float:
        value = parse_price_amount(products[index].price_text)
        return float(value) if value is not None else float("inf")

    for index, product in enumerate(products):
        if index >= len(kinds):
            break
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        line = " ".join(str(ai_shelves.line_of(product.title, product.brand, raw, table) or "").split())
        if not line or ai_shelves.is_slip(line):
            continue
        for kind in kinds[index]:
            if str(kind).startswith("__") or kind not in added or not added[kind]:
                continue
            if ai_shelves.on_list(line, added[kind]) and not ai_shelves.on_list(line, own.get(kind, ())):
                on_added += 1
                by_kind[kind] += 1
                by_line[kind][line] += 1
                samples[(kind, line)].append(index)
    print(f"the kinds passing by a line the check added, not one the AI chose: {on_added:,} product-kinds, "
          f"{len(by_kind):,} kinds")
    for kind, count in by_kind.most_common(kinds_listed):
        print(f"  {kind}: {count:,}")
        for line, many in by_line[kind].most_common(4):
            print(f"    {_short(line, 100)}: {many:,}")
            for index in sorted(samples[(kind, line)], key=amount)[:examples]:
                product = products[index]
                raw = product.raw if isinstance(product.raw, Mapping) else {}
                print(f"      £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 70)}")


# The words of a title counted for a line's products read as no kind (`unread_lines_look`): a name the
# lexicon lacks shows among the commonest ("eau", "toilette", "parfum"); these say nothing of a kind.
_TITLE_WORD_RE = re.compile(r"[a-z]{3,}")
_COMMON_WORDS = frozenset(
    """
    the and for with from new set pack size small medium large mens men women womens ladies kids girls boys
    black white grey gray blue red green pink purple yellow orange brown silver gold navy beige cream
    """.split()
)


def unread_lines_look(
    prepared: Any, *, again: bool = False, listed: int = 30, detailed: int = 12, examples: int = 4
) -> None:
    """The products on a kind's own lines that the night read as no kind (`--unread-lines`, the daily task
    of 15/12): for each kind with a list (`data/kind_lines/google_lines_by_kind.json`, as the preparation
    reads it, `ai_shelves.kind_lists`), the products a card can show whose AI line is on that list, and how
    many of them the night read as the kind, as another kind, as an accessory, and as no kind or doubtful;
    the kinds with the most read as no kind first, and for the first of them their cheapest such, each with
    its category, the AI's line and how it was read. Then the same by the AI's line, which the kinds' lists
    share (Google's "Shirts & Tops" is on seven), the lines with the most read as no kind first, each with
    the kinds whose list holds it, the words its unread titles use most (where a name the lexicon lacks
    shows: "eau", "toilette", "parfum" on "Perfume & Cologne") and its cheapest such. With `again`, each
    product's kinds are read again by the code on the runner (as `--kinds-again`) and the same counted
    after: what a change of the reader gives each kind. Nothing is asked of any AI. Never a link or an id."""
    from picwise_nlu.concept_understanding import ACCESSORY_MARKER
    from picwise_providers import ai_shelves
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.search_selection import _product_search_fields, kinds_read

    table = ai_shelves.answers() if str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip() else {}
    print()
    if not table:
        print("the products on a kind's own lines: no answers of the AI could be read")
        return
    lists = ai_shelves.kind_lists()
    products = getattr(prepared, "products", ()) or ()
    kinds = getattr(prepared, "kinds", ()) or ()
    fields_all = getattr(prepared, "search_fields", ()) or ()
    kinds_of_line: dict[str, tuple[str, ...]] = {}
    lines: dict[int, str] = {}
    # Per kind: on its lines, read as it, as another kind, as an accessory, as no kind; before and after.
    counts = {when: {name: Counter() for name in ("on", "it", "other", "accessory", "none")}
              for when in ("night", "again")}
    unread_at: dict[str, list[int]] = defaultdict(list)
    on_line: Counter = Counter()
    unread_line: dict[str, list[int]] = defaultdict(list)
    # The same by the kinds read again (`again`): what this code still leaves unread, line by line.
    unread_line_again: dict[str, list[int]] = defaultdict(list)
    again_kinds: dict[int, frozenset[str]] = {}
    unread_products = {"night": 0, "again": 0}

    def unread(its: frozenset[str]) -> bool:
        return not {kind for kind in its if not str(kind).startswith("__")} and ACCESSORY_MARKER not in its
    line_words: dict[str, Counter] = defaultdict(Counter)
    line_words_again: dict[str, Counter] = defaultdict(Counter)

    def tally(when: str, index: int, held: tuple[str, ...], its: frozenset[str]) -> None:
        real = {kind for kind in its if not str(kind).startswith("__")}
        for kind in held:
            counts[when]["on"][kind] += 1
            if kind in its:
                counts[when]["it"][kind] += 1
            elif real:
                counts[when]["other"][kind] += 1
            elif ACCESSORY_MARKER in its:
                counts[when]["accessory"][kind] += 1
            else:
                counts[when]["none"][kind] += 1
                if when == "night":
                    unread_at[kind].append(index)

    for index, product in enumerate(products):
        if index >= len(kinds):
            break
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        key = ai_shelves.key_of(product.title, product.brand, raw)
        line = " ".join(str(ai_shelves.line_of(product.title, product.brand, raw, table, key) or "").split())
        if not line or ai_shelves.is_slip(line):
            continue
        held = kinds_of_line.get(line)
        if held is None:
            held = tuple(sorted(kind for kind, allowed in lists.items() if ai_shelves.on_list(line, allowed)))
            kinds_of_line[line] = held
        if not held:
            continue
        lines[index] = line
        its = frozenset(kinds[index])
        tally("night", index, held, its)
        on_line[line] += 1
        if unread(its):
            unread_products["night"] += 1
            unread_line[line].append(index)
            line_words[line].update(set(_TITLE_WORD_RE.findall(str(product.title).lower())) - _COMMON_WORDS)
        if again:
            fields = (fields_all[index] if index < len(fields_all) and fields_all[index]
                      else _product_search_fields(product))
            try:
                now = frozenset(kinds_read(product, fields)[1])
            except Exception:  # a look only: a product it cannot read again keeps the night's kinds
                now = frozenset(kinds[index])
            tally("again", index, held, now)
            if unread(now):
                unread_products["again"] += 1
                unread_line_again[line].append(index)
                again_kinds[index] = now
                line_words_again[line].update(set(_TITLE_WORD_RE.findall(str(product.title).lower())) - _COMMON_WORDS)

    night = counts["night"]
    print(f"the products on a kind's own lines (the AI's line on its list) that the night read as no kind or "
          f"doubtful, which no search for the kind shows: {len(products):,} products a card can show, "
          f"{len(lines):,} on some kind's lines, {len(night['on']):,} kinds")
    print(f"  of those on some kind's lines, read as no kind or doubtful: {unread_products['night']:,} the night"
          + (f", {unread_products['again']:,} read again" if again else ""))

    def row(when: str, kind: str) -> str:
        told = counts[when]
        return (f"{told['none'][kind]:,} of {told['on'][kind]:,}; read as it {told['it'][kind]:,}, as another kind "
                f"{told['other'][kind]:,}, as an accessory {told['accessory'][kind]:,}")

    ranked = [kind for kind, count in night["none"].most_common() if count][:listed]
    for kind in ranked:
        print(f"  {kind}: {row('night', kind)}" + (f" | read again: {row('again', kind)}" if again else ""))
    if not ranked:
        print("  none")
    if again:
        moved = sorted(
            (kind for kind in counts["again"]["on"] if counts["again"]["it"][kind] != night["it"][kind]),
            key=lambda kind: -abs(counts["again"]["it"][kind] - night["it"][kind]),
        )[:listed]
        if moved:
            print("  read as the kind, the night -> read again: " + "; ".join(
                f"{kind} {night['it'][kind]:,} -> {counts['again']['it'][kind]:,}" for kind in moved))

    def amount(index: int) -> float:
        value = parse_price_amount(products[index].price_text)
        return float(value) if value is not None else float("inf")

    def told(index: int, with_line: bool = True) -> str:
        product = products[index]
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        return (f"£{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 70)} | "
                f"{_short(product.category_text, 70) or '-'} | "
                + (f"the AI's line: {_short(lines.get(index), 90)} | " if with_line else "")
                + f"{', '.join(sorted(kinds[index])) or 'no kind'}")

    for kind in ranked[:detailed]:
        found = unread_at[kind]
        print(f"  {kind}, its {min(examples, len(found))} cheapest on its lines read as no kind or doubtful:")
        for index in sorted(found, key=amount)[:examples]:
            print(f"    {told(index)}")
    by_line = sorted((line for line in unread_line if unread_line[line]),
                     key=lambda line: (-len(unread_line[line]), line))
    print(f"  by the AI's line, the most read as no kind or doubtful first ({len(by_line):,} lines):")
    for line in by_line[:listed]:
        held = kinds_of_line.get(line, ())
        print(f"    {_short(line, 110)}: {len(unread_line[line]):,} of {on_line[line]:,}; on the lists of "
              + ", ".join(held[:6]) + (f" and {len(held) - 6} more" if len(held) > 6 else ""))
    for line in by_line[:detailed]:
        words = "; ".join(f"{word} {count:,}" for word, count in line_words[line].most_common(10))
        print(f"  {_short(line, 110)}: its unread titles' commonest words: {words or '-'}")
        ordered = sorted(unread_line[line], key=amount)
        # The cheapest, then as many spread over the rest by price: the cheapest are often one shop's.
        step = max(1, (len(ordered) - examples) // max(1, examples))
        shown = ordered[:examples] + ordered[examples::step][:examples]
        for index in shown:
            print(f"    {told(index, with_line=False)}")
    if not again:
        return
    # What the code on the runner still leaves unread, by line: the next gaps to read (the daily task of 16/12).
    by_line_again = sorted((line for line in unread_line_again if unread_line_again[line]),
                           key=lambda line: (-len(unread_line_again[line]), line))
    print(f"  by the AI's line, read again by this code, the most still read as no kind or doubtful first "
          f"({len(by_line_again):,} lines):")
    for line in by_line_again[:listed]:
        print(f"    {_short(line, 110)}: {len(unread_line_again[line]):,} of {on_line[line]:,} "
              f"(the night {len(unread_line.get(line, ())):,})")
    for line in by_line_again[:detailed]:
        words = "; ".join(f"{word} {count:,}" for word, count in line_words_again[line].most_common(10))
        print(f"  {_short(line, 110)}, read again: its unread titles' commonest words: {words or '-'}")
        ordered = sorted(unread_line_again[line], key=amount)
        step = max(1, (len(ordered) - examples) // max(1, examples))
        for index in ordered[:examples] + ordered[examples::step][:examples]:
            product = products[index]
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            print(f"    £{product.price_text} {raw.get('merchant_name') or '?'}: {_short(product.title, 70)} | "
                  f"{_short(product.category_text, 70) or '-'} | {', '.join(sorted(again_kinds[index])) or 'no kind'}")


def searches_again_look(catalogue: Path, queries: Sequence[str], *, shown: int = 12) -> None:
    """Searches answered on the copy as the site answers them (`--search`, the daily task of 14/12), first
    with the kinds the night's preparation read, then with each product's kinds read again by the code on
    the runner: each search's kind, how many it finds, and its first cards before and after, each with its
    price, title, shop and how it came (by its kind, its words, as doubtful or as another kind); a card
    only before is marked "-", only after "+". The copy's gone photos, offers and families are not read,
    so the cards can differ a little from the site's, the same before and after. Never a link or an id."""
    from dataclasses import replace

    import look_itself
    from picwise_providers import state
    from picwise_providers.search_selection import kinds_read, product_kind_key

    prepared = look_itself._load(catalogue, gone="", offers="", families="")
    if prepared is None:
        print("the searches again: the copy is not a prepared catalogue")
        return
    index = {str(product.provider_product_id): place for place, product in enumerate(prepared.products)}
    before = {query: look_itself.searched(query, shown) for query in queries}
    again: list[frozenset[str]] = []
    for product, fields, kinds in zip(prepared.products, prepared.search_fields, prepared.kinds):
        try:
            again.append(kinds_read(product, fields)[1])
        except Exception:  # a look only: a product it cannot read again keeps its kinds
            again.append(kinds)
    now = replace(prepared, kinds=tuple(again))
    state._PREPARED_STATE["prepared"] = now
    state.remember_product_kinds({
        product_kind_key(product, fields): kinds for product, fields, kinds in zip(now.products, now.search_fields, now.kinds)
    })
    after = {query: look_itself.searched(query, shown) for query in queries}

    def card(place: int, kinds: Sequence[frozenset[str]], kind: str, mark: str) -> str:
        product = prepared.products[place]
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        return (f"    {mark} £{product.price_text} {_short(product.title, 60)} | {raw.get('merchant_name') or '?'}"
                f" | {look_itself.way_of(kinds[place], kind)}")

    print()
    print(f"the searches on the copy, before (the night's kinds) and after (the kinds read again), first {shown} cards:")
    for query in queries:
        old, new = before[query], after[query]
        old_cards = [index[one] for one in old["cards"] if one in index]
        new_cards = [index[one] for one in new["cards"] if one in index]
        print(f"  \"{query}\": read as {old['kind'] or 'no kind'} -> {new['kind'] or 'no kind'}; found {old['total']:,} -> "
              f"{new['total']:,}" + (f"; error {old['error'] or new['error']}" if old["error"] or new["error"] else ""))
        print("   before:")
        for place in old_cards:
            print(card(place, prepared.kinds, old["kind"], " " if place in new_cards else "-"))
        print("   after:")
        for place in new_cards:
            print(card(place, now.kinds, new["kind"], " " if place in old_cards else "+"))


def ledger_look(products: Sequence[Any], ledger_path: Path, *, shop_named: str = "", night: str = "") -> None:
    """What the checks' ledger (`--ledger`, copied from the server) holds of the products a card can
    show: how many it knows, with the site's price read and when, by shop those with none; and, for
    the shop named, its cheapest with each one's state, nights, the site's price read and its tie,
    the feed's price at its pass. Counts, shops, titles, prices and nights only."""
    from datetime import date, timedelta

    from picwise_checks import ledger as checks_ledger
    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name

    try:
        book = checks_ledger.load(ledger_path)
    except (OSError, ValueError, EOFError) as error:
        print(f"the checks' ledger could not be read: {type(error).__name__}")
        return
    recent: frozenset[str] = frozenset()
    if night:
        day = date.fromisoformat(night)
        recent = frozenset((day - timedelta(days=step)).isoformat() for step in range(3))
    known = with_price = read_lately = 0
    none_read: Counter = Counter()
    mine: list[tuple[int, str, Any]] = []
    for product in products:
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        shop = " ".join(str(extract_merchant_name(raw) or "").split()) or "(no shop named)"
        entry = book.products.get(product_key(product))
        if entry is not None:
            known += 1
            if str(entry.site_price or "").strip():
                with_price += 1
                read_lately += str(entry.price_on or "") in recent
            else:
                none_read[shop] += 1
        if shop_named and shop == shop_named:
            amount = parse_price_amount(product.price_text)
            mine.append((int(round(amount * 100)) if amount is not None else -1, _short(product.title, 60), entry))
    print()
    print(f"the checks' ledger: {len(book.products):,} products; of the {len(products):,} products a card can show, "
          f"in it {known:,}; the site's price read {with_price:,}"
          + (f" (on {night} or the 2 nights before {read_lately:,})" if night else "")
          + f"; none read {known - with_price:,}")
    if none_read:
        print("  none read, by shop: " + ", ".join(f"{shop} {count:,}" for shop, count in none_read.most_common(10)))
    if shop_named:
        print(f"{shop_named}, its {EXAMPLES * 2} cheapest in the ledger (its state, asked, passed, cut, the site's "
              "price read and its night, the tie, the feed's price at its pass):")
        for pence, title, entry in sorted(mine, key=lambda row: (row[0], row[1]))[: EXAMPLES * 2]:
            if entry is None:
                said = "not in the ledger"
            else:
                said = (f"{entry.state or '-'}; asked {entry.asked or '-'}; passed {entry.passed_on or '-'}; "
                        f"cut {entry.cut_on or '-'}" + (f" ({entry.reason})" if entry.reason else "")
                        + f"; the site's price {entry.site_price or 'none read'}"
                        + (f" ({entry.price_on})" if entry.price_on else "")
                        + f"; tie {entry.tie or '-'}; the feed's price at its pass {entry.feed_price or '-'}")
            print(f"  {_pounds(pence if pence >= 0 else None)}: {title} | {said}")


def left_look(db: sqlite3.Connection | None, ledger_path: Path | None, decisions_path: Path | None,
              shop_named: str, *, examples: int = 6) -> None:
    """The products of the shop named kept the night before and not tonight (`--left`, the daily task
    of 17/12, when MyBeauty.Boutique went from 1,430 products on the site to 96, its feed the same):
    for each, what the checks' ledger holds of it (its state, the reason of a cut, the stock its own
    site was read at, when it was asked, passed or cut, the site's price read against the feed's)
    and what the night's decisions said; counts by each, with examples. Counts, titles, prices and
    nights only, never a link or an id."""
    import gzip

    if db is None:
        print("the products that left: no memory to read")
        return
    nights = [row[0] for row in db.execute("SELECT night FROM nights ORDER BY night")]
    if len(nights) < 2:
        print("the products that left: fewer than two nights in the memory")
        return
    last, before = nights[-1], nights[-2]
    rows = [(str(key), str(title)) for key, title in db.execute(
        "SELECT key, title FROM products WHERE shop = ? AND last_seen = ?", (shop_named, before))]
    print()
    print(f"{shop_named}, kept on {before} and not on {last}: {len(rows):,}")
    if not rows:
        return
    book = None
    if ledger_path is not None and ledger_path.is_file():
        from picwise_checks import ledger as checks_ledger

        try:
            book = checks_ledger.load(ledger_path)
        except (OSError, ValueError, EOFError) as error:
            print(f"the checks' ledger could not be read: {type(error).__name__}")
    decided: dict[str, Any] = {}
    if decisions_path is not None and decisions_path.is_file():
        try:
            with gzip.open(decisions_path, "rt", encoding="utf-8") as handle:
                decided = json.load(handle)
        except (OSError, EOFError, ValueError) as error:
            print(f"the night's decisions could not be read: {type(error).__name__}")
    sets = {name: frozenset(decided.get(name) or ()) for name in ("enter", "returning", "passed")}
    wait = decided.get("wait") or {}
    cut = decided.get("cut") or {}

    def ratio_of(entry: Any) -> str:
        try:
            site, feed = float(str(entry.site_price).split()[0]), float(str(entry.feed_price).split()[0])
        except (AttributeError, ValueError, IndexError):
            return "no prices to compare"
        if feed <= 0:
            return "no prices to compare"
        share = site / feed
        return ("the site's price under half the feed's" if share < 0.5 else
                "the site's price 50-90% of the feed's" if share < 0.9 else
                "the site's price within 10% of the feed's" if share <= 1.1 else "the site's price over the feed's")

    tallies: dict[str, Counter] = {name: Counter() for name in
                                   ("state", "reason", "stock", "asked", "decided", "prices")}
    samples: dict[str, list[str]] = defaultdict(list)
    for key, title in rows:
        entry = book.products.get(key) if book is not None else None
        if entry is None:
            state = "not in the ledger"
        else:
            state = str(entry.state or "-")
            tallies["reason"][str(entry.reason or "-")] += 1
            tallies["stock"][f"{entry.stock or '-'} ({entry.stock_on or 'never'})"] += 1
            tallies["asked"][str(entry.asked or "never")] += 1
            tallies["prices"][ratio_of(entry)] += 1
        tallies["state"][state] += 1
        said = [name for name in ("enter", "returning", "passed") if key in sets[name]]
        if key in wait:
            said.append(f"wait ({wait[key]})")
        if key in cut:
            said.append(f"cut ({cut[key]})")
        tallies["decided"][", ".join(said) or "in none"] += 1
        if len(samples[state]) < examples:
            if entry is None:
                samples[state].append(_short(title, 60))
            else:
                samples[state].append(
                    f"{_short(title, 60)} | asked {entry.asked or '-'}; passed {entry.passed_on or '-'}; "
                    f"cut {entry.cut_on or '-'}" + (f" ({entry.reason})" if entry.reason else "")
                    + f"; stock {entry.stock or '-'} ({entry.stock_on or '-'}); the site's price "
                    f"{entry.site_price or 'none read'}; the feed's at its pass {entry.feed_price or '-'}")
    for name, label in (("state", "by its state in the ledger"), ("reason", "by the reason of a cut"),
                        ("stock", "by the stock its site was read at"), ("asked", "by the night it was asked"),
                        ("prices", "by the site's price against the feed's"),
                        ("decided", "by the night's decisions")):
        if tallies[name]:
            print(f"  {label}: " + "; ".join(f"{value} {count:,}" for value, count in tallies[name].most_common(8)))
    for state, lines in samples.items():
        print(f"  {state}, for example:")
        for line in lines:
            print(f"    {line}")


def note_shop_look(note_path: Path | None, shop_named: str, *, most: int = 60) -> None:
    """Every place the night's public note (`--note`) names the shop given (`--note-shop`, the daily
    task of 17/12, MyBeauty.Boutique's 1,341 products gone from the site though they passed): the
    path to it and what stands beside it, numbers and short words only; a value that holds a link is
    never printed."""
    import re

    print()
    if note_path is None or not note_path.is_file():
        print(f"the night's note naming {shop_named}: no note to read")
        return
    try:
        note = json.loads(note_path.read_text(encoding="utf-8"))
    except ValueError:
        print("the night's note could not be read")
        return
    link = re.compile(r"https?://|www\.", flags=re.IGNORECASE)
    found: list[str] = []

    def plain(value: Any) -> str:
        if isinstance(value, (int, float, bool)) or value is None:
            return str(value)
        if isinstance(value, str):
            return "(a link)" if link.search(value) else _short(value, 60)
        if isinstance(value, Mapping):
            return "{" + ", ".join(f"{key}: {plain(item)}" for key, item in list(value.items())[:12]) + "}"
        if isinstance(value, (list, tuple)):
            return "[" + ", ".join(plain(item) for item in list(value)[:8]) + (", ..." if len(value) > 8 else "") + "]"
        return type(value).__name__

    def walk(value: Any, path: str) -> None:
        if len(found) >= most:
            return
        if isinstance(value, Mapping):
            if shop_named in value:
                found.append(f"{path}[{shop_named}] = {plain(value[shop_named])}")
            if any(item == shop_named for item in value.values() if isinstance(item, str)):
                found.append(f"{path} = {plain(value)}")
                return
            for key, item in value.items():
                if key != shop_named:
                    walk(item, f"{path}.{key}" if path else str(key))
        elif isinstance(value, (list, tuple)):
            for place, item in enumerate(value):
                if isinstance(item, str) and item == shop_named:
                    found.append(f"{path}[{place}] = {shop_named}")
                else:
                    walk(item, f"{path}[{place}]")

    walk(note, "")
    print(f"the night's note naming {shop_named}: {len(found):,} places" + (" (the first ones)" if len(found) >= most else ""))
    for line in found:
        print(f"  {line}")


def note_path_look(note_path: Path | None, dotted: str) -> None:
    """What the night's public note (`--note`) holds at one place (`--note-path`, a dotted path such as
    "checks.applied.shops_out"): its keys and short values, a link never printed (the daily task of
    17/12, which shop was out that the night before was not)."""
    import re

    print()
    if note_path is None or not note_path.is_file():
        print(f"the night's note at {dotted}: no note to read")
        return
    try:
        value: Any = json.loads(note_path.read_text(encoding="utf-8"))
    except ValueError:
        print("the night's note could not be read")
        return
    for part in [piece for piece in dotted.split(".") if piece]:
        value = value.get(part) if isinstance(value, Mapping) else None
    link = re.compile(r"https?://|www\.", flags=re.IGNORECASE)

    def plain(item: Any) -> str:
        text = json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item
        return "(a link)" if link.search(text) else _short(text, 120)

    if isinstance(value, Mapping):
        print(f"the night's note at {dotted}: {len(value):,} entries")
        for key, item in sorted(value.items()):
            print(f"  {_short(key, 60)}: {plain(item)}")
    elif isinstance(value, (list, tuple)):
        print(f"the night's note at {dotted}: {len(value):,} entries")
        for item in value[:80]:
            print(f"  {plain(item)}")
    else:
        print(f"the night's note at {dotted}: {plain(value)}")


def returning_look(prepared: Any, decisions_path: Path, *, examples: int = 8) -> None:
    """The products the night's decisions name as back within 7 nights of their cut (`--returning`, the
    daily task of 26/12; question (7) of 25/12, `checks_applied.returning_needs_category`): how many,
    how many of them tonight's catalogue holds, and of those the state of their category in the AI's
    answers copied beside it (`--shelves`): a line, none, or not asked yet; by shop, with the cheapest.
    The answers are those of the copy's hour, so a product the AI answered after the preparation reads
    as answered. Counts, titles, shops and prices only, never a link or an id."""
    import gzip

    from picwise_providers import ai_shelves
    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.decision_labels import parse_price_amount

    print()
    try:
        with gzip.open(decisions_path, "rt", encoding="utf-8") as handle:
            decided = json.load(handle)
    except (OSError, EOFError, ValueError) as error:
        print(f"back within 7 nights of their cut: the night's decisions could not be read ({type(error).__name__})")
        return
    returning = frozenset(decided.get("returning") or ())
    products = getattr(prepared, "products", ()) or ()
    answered = bool(str(os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV) or "").strip()) and bool(ai_shelves.answers())
    by_state: Counter = Counter()
    by_shop: dict[str, Counter] = defaultdict(Counter)
    samples: dict[str, list[Any]] = defaultdict(list)
    held = 0
    for product in products:
        if product_key(product) not in returning:
            continue
        held += 1
        raw = product.raw if isinstance(product.raw, Mapping) else {}
        state = ai_shelves.category_state(product.title, product.brand, raw) if answered else ""
        state = state or "no answers to read"
        by_state[state] += 1
        by_shop[str(raw.get("merchant_name") or "?")][state] += 1
        samples[state].append(product)
    print(f"back within 7 nights of their cut (the night {decided.get('night') or '?'}): {len(returning):,} named, "
          f"{held:,} in tonight's catalogue; their category now: "
          + ("; ".join(f"{state} {count:,}" for state, count in by_state.most_common()) or "none"))
    for shop, counts in sorted(by_shop.items(), key=lambda item: -sum(item[1].values()))[:20]:
        print(f"  {shop}: " + ", ".join(f"{state} {count:,}" for state, count in counts.most_common()))

    def amount(product: Any) -> float:
        value = parse_price_amount(product.price_text)
        return float(value) if value is not None else float("inf")

    for state, found in samples.items():
        if state == "line":
            continue
        print(f"  {state}, the cheapest:")
        for product in sorted(found, key=amount)[:examples]:
            raw = product.raw if isinstance(product.raw, Mapping) else {}
            print(f"    £{product.price_text} {_short(product.title, 70)} | {raw.get('merchant_name') or '?'}")


def narrower_look(catalogue: Path, queries: Sequence[str] = (), *, cards: int = 3) -> None:
    """Every narrower kind of the lexicon searched by its first name on the copy, with the switch of a
    narrower kind with no product off and on (`--narrower`, the daily task of 26/12; question (8) of
    25/12, `picwise_providers.narrower_none`): how many each way finds, the word it could not match, the
    search the page offers first, and, for each search that changes, its first cards no longer shown.
    Then the searches given (`--search`) off and on, only those that differ (none should). The copy's
    gone photos, offers and families are not read, the same off and on. Never a link or an id."""
    import look_itself
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_providers import narrower_none
    from picwise_search import resolve_live_search

    prepared = look_itself._load(catalogue, gone="", offers="", families="")
    print()
    if prepared is None:
        print("a narrower kind with no product: the copy is not a prepared catalogue")
        return
    switch = narrower_none.read_switch()
    concepts = get_product_concepts_by_id()
    previous = os.environ.get(narrower_none.SWITCH_ENV)

    def answer(query: str, word: str) -> Any:
        os.environ[narrower_none.SWITCH_ENV] = word
        try:
            return resolve_live_search(query, shown=12)
        except Exception as error:  # a look only
            return error

    def told(resolution: Any) -> str:
        if isinstance(resolution, Exception):
            return f"error {type(resolution).__name__}"
        total = int(getattr(resolution, "provider_feed_total_count", 0) or 0)
        unmatched = tuple(getattr(resolution, "provider_feed_unmatched_query_terms", ()) or ())
        first = str(getattr(resolution, "provider_feed_try_first", "") or "")
        return (f"{total:,}" + (f", could not match: {', '.join(unmatched)}" if unmatched else "")
                + (f", try first \"{first}\"" if first else ""))

    def first_cards(resolution: Any) -> list[str]:
        if isinstance(resolution, Exception):
            return []
        rows = list(getattr(resolution, "provider_feed_selected_products", ()) or ())
        return [f"£{row.get('price') or row.get('price_text') or '?'} {_short(row.get('title'), 60)} | "
                f"{row.get('merchant_name') or '?'}" for row in rows[:cards]]

    print(f"a narrower kind with no product, the switch off and on (its file: {'on' if switch.on else 'off'}; "
          f"answered by their broader kind either way: {', '.join(sorted(switch.keep_broader)) or 'none'}):")
    tallies: Counter = Counter()
    left_out = 0
    try:
        for kind, concept in sorted(concepts.items()):
            if not concept.broader:
                continue
            query = concept.primary_english
            off, on = answer(query, "off"), answer(query, "on")
            off_total = 0 if isinstance(off, Exception) else int(off.provider_feed_total_count or 0)
            on_total = 0 if isinstance(on, Exception) else int(on.provider_feed_total_count or 0)
            fell_back = not isinstance(off, Exception) and bool(tuple(off.provider_feed_unmatched_query_terms or ()))
            if isinstance(off, Exception) or isinstance(on, Exception):
                state = "error"
            elif off_total and not fell_back:
                state = "products of its own"
            elif not off_total:
                state = "none either way"
            elif kind in switch.keep_broader:
                state = "answered by its broader kind, kept so"
            elif on_total == 0:
                state = "answered by its broader kind, none with the switch on"
                left_out += off_total
            else:
                state = "answered by its broader kind, the same with the switch on (not as built)"
            tallies[state] += 1
            print(f"  \"{query}\" ({kind} < {concept.broader[0]}): {state}; off {told(off)}; on {told(on)}")
            if state.startswith("answered by its broader kind"):
                for line in first_cards(off):
                    print(f"      off: {line}")
        print("  in all: " + "; ".join(f"{state} {count}" for state, count in tallies.most_common())
              + f"; products no longer shown on their searches {left_out:,}")
        differ = []
        for query in queries:
            off, on = answer(query, "off"), answer(query, "on")
            if told(off) != told(on) or first_cards(off) != first_cards(on):
                differ.append((query, told(off), told(on)))
        if queries:
            print(f"  the {len(queries)} searches given, off and on: {len(differ)} differ")
            for query, before, after in differ:
                print(f"    \"{query}\": off {before}; on {after}")
    finally:
        if previous is None:
            os.environ.pop(narrower_none.SWITCH_ENV, None)
        else:
            os.environ[narrower_none.SWITCH_ENV] = previous


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("catalogue")
    parser.add_argument("--memory", default="")
    parser.add_argument("--shop", default="")
    parser.add_argument("--note", default="")
    parser.add_argument("--shelves", default="")
    parser.add_argument("--ledger", default="")
    parser.add_argument("--decisions", default="")
    parser.add_argument("--find", action="append", default=[])
    parser.add_argument("--kind", action="append", default=[])
    parser.add_argument("--kinds-again", action="store_true")
    parser.add_argument("--search", action="append", default=[])
    parser.add_argument("--unread-lines", action="store_true")
    parser.add_argument("--exact-lines", action="store_true")
    parser.add_argument("--left", default="")
    parser.add_argument("--note-shop", default="")
    parser.add_argument("--note-path", action="append", default=[])
    parser.add_argument("--narrower", action="store_true")
    parser.add_argument("--returning", action="store_true")
    parser.add_argument("--unread-detail", type=int, default=12)
    args = parser.parse_args(list(argv))
    if args.shelves:
        # The answers are read through the file the preparation reads them by (`ai_shelves`).
        os.environ["PICWISE_AI_SHELVES_FILE"] = str(Path(args.shelves).resolve())
    _ready()
    try:
        from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure

        prepared = read_prepared_catalogue_to_measure(Path(args.catalogue))
        if prepared is None:
            print("no prepared catalogue could be read")
            return 0
        db = None
        if args.memory and Path(args.memory).is_file():
            db = sqlite3.connect(f"file:{Path(args.memory).resolve()}?mode=ro", uri=True)
        try:
            look(prepared.products, prepared.prepared_at, db, shop_named=args.shop)
            if args.shop:
                note = None
                if args.note and Path(args.note).is_file():
                    try:
                        note = json.loads(Path(args.note).read_text(encoding="utf-8"))
                    except ValueError:
                        print("the night's note could not be read")
                shop_story(db, prepared.products, args.shop, note)
            night = prepared.prepared_at.date().isoformat() if hasattr(prepared.prepared_at, "date") else ""
            left_out: list[Any] = []
            if args.shelves:
                left_out = categories_look(prepared.products, shop_named=args.shop, night=night)
            if args.decisions and Path(args.decisions).is_file():
                decisions_look(left_out, Path(args.decisions))
            memory_nights_look(left_out, db)
            if args.ledger and Path(args.ledger).is_file():
                ledger_look(prepared.products, Path(args.ledger), shop_named=args.shop, night=night)
            for dotted in args.note_path:
                note_path_look(Path(args.note) if args.note else None, dotted)
            if args.note_shop:
                note_shop_look(Path(args.note) if args.note else None, args.note_shop)
            if args.left:
                left_look(db, Path(args.ledger) if args.ledger else None,
                          Path(args.decisions) if args.decisions else None, args.left)
            if args.find:
                find_look(prepared, args.find)
            if args.kind:
                kind_look(prepared, args.kind)
            if args.kinds_again:
                kinds_again_look(prepared)
            if args.exact_lines:
                exact_lines_look(prepared)
            if args.unread_lines:
                unread_lines_look(prepared, again=args.kinds_again, listed=max(30, args.unread_detail),
                                  detailed=args.unread_detail)
            if args.returning and args.decisions and Path(args.decisions).is_file():
                returning_look(prepared, Path(args.decisions))
            if args.narrower:
                narrower_look(Path(args.catalogue), args.search)
            elif args.search:
                searches_again_look(Path(args.catalogue), args.search)
        finally:
            if db is not None:
                db.close()
    except Exception as error:  # a look only: what it could not read is said, nothing fails
        print(f"the look could not be finished: {type(error).__name__}: {_short(error, 120)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
