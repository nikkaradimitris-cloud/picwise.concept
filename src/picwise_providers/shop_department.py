"""A shop with more products than the site shows of a shop keeps only those of its main category.

The owner, 2026-12-05 (16:21 to 16:31 Athens), with the most a shop shows lowered to 5,000:
«Εάν το κατάστημα διαθέτει περισσότερα προϊόντα πρέπει να διαλέγουμε την κατηγορία που είναι
ταξινομημένο σαν κατάστημα ... εάν είναι το αντικείμενό του κυρίως στα ηλεκτρονικά θα παίρνουμε
από κει προϊόντα ... και όχι τις σιδερώστρες ... για το αντικείμενο που φημίζεται περισσότερο το
κατάστημα το οποίο προκύπτει από την ταξινόμηση της google ... και ανάλογα τραβάμε προϊόντα με
τους κανόνες που ήδη έχουμε χτίσει», then «Ναι» to the two readings put to him:

1. A shop's main category is the top category of Google's taxonomy ("Electronics", "Home &
   Garden", "Hardware"...) that holds the most of its rows in the feed, every row counted,
   shown or not (`DepartmentCount`, over every row the night judges, whole or in packages).
2. A shop whose main category the categories' list closes (`category_scope`, its top line
   off: pet supplies, books...) leaves the site whole.

So, of a shop that has more products a card can show than the most a shop shows
(`shop_cap.shop_limits`, 5,000 from his word of the same day), only the products of its main
category go on to the rules already built (how many of a shop's products pass, the cap of a
category, the bot's candidates); the shops with fewer are left as they are. A product's
category is the top of its shelf in the feed when that is one of Google's (the form the cap
reads, `catalogue_balance._shelf_groups`, British names read as Google's), else the top of
the line the AI gave it (`ai_shelves`), else none, and a product with none is not of the
main category. A shop none of whose rows names one of Google's categories has no main
category: it is left as it is, and the night's note says so.

Behind its switch (`main_department` in `data/shop_cap_switch.json`, with the rule of how many
of a shop's products pass): false or missing, nothing changes. Counts and shops' names only
go in the note.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from . import ai_shelves, category_scope
from .catalogue_balance import OWN_CATEGORIES, _shelf_groups
from .catalogue_cap import shop_of
from .contracts import ProviderProduct

SWITCH_FILE = Path(__file__).resolve().parents[2] / "data" / "shop_cap_switch.json"
# How many shops the note names, the largest first.
LISTED = 60

# The main category of each shop, as the night counted them (`remember`): None before a night;
# and per shop, the rows of its main category and all its rows.
_MAINS: dict[str, str] | None = None
_SHARES: dict[str, tuple[int, int]] = {}
# The shops tonight's rule applied to (more products than the most), each with its main category
# and whether the list closes it (`settle`): what the bot is given again follows them (`passing`).
_APPLIED: dict[str, tuple[str, bool]] = {}
_LAST_NOTE: dict[str, Any] | None = None


def rule_on(path: Path | None = None) -> bool:
    """The switch: true when a shop over the most keeps only its main category (and the rule of
    how many of a shop's products pass is on, `cap`, which this rule completes)."""
    try:
        words = json.loads((path or SWITCH_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(words, dict) and words.get("cap") is True and words.get("main_department") is True


def _feed_department(product: ProviderProduct) -> str:
    department = _shelf_groups(product.category_text)[0]
    return "" if department == OWN_CATEGORIES else department


def department_of(product: ProviderProduct, table: Mapping[str, str] | None = None) -> str:
    """The top category of Google's taxonomy a product is in, lower case as the list reads its
    lines (`category_scope.levels_of`): its shelf in the feed when that is Google's, else the
    AI's line; "" when neither says."""
    found = _feed_department(product)
    if found:
        return found
    if table:
        levels = category_scope.product_levels(product, table)
        if levels:
            department = _shelf_groups(levels[0])[0]
            return "" if department == OWN_CATEGORIES else department
    return ""


class DepartmentCount:
    """Every row's top category, counted per shop, as the night judges the rows (whole or in
    packages: the same rows, so the same counts)."""

    def __init__(self, table: Mapping[str, str] | None = None) -> None:
        self.table = ai_shelves.answers() if table is None else table
        self.counts: dict[str, Counter] = defaultdict(Counter)
        self.rows: Counter = Counter()

    def add(self, product: ProviderProduct) -> None:
        shop = shop_of(product)
        self.rows[shop] += 1
        department = department_of(product, self.table)
        if department:
            self.counts[shop][department] += 1

    def add_all(self, products: Iterable[ProviderProduct]) -> None:
        for product in products:
            self.add(product)

    def mains(self) -> dict[str, str]:
        """Each shop's main category: the one with the most of its rows, ties by name; shops
        none of whose rows names one are left out."""
        found: dict[str, str] = {}
        for shop, counts in self.counts.items():
            if counts:
                found[shop] = min(counts.items(), key=lambda item: (-item[1], item[0]))[0]
        return found

    def shares(self) -> dict[str, tuple[int, int]]:
        """Per shop, the rows of its main category and all its rows."""
        mains = self.mains()
        return {shop: (self.counts[shop][main], self.rows[shop]) for shop, main in mains.items()}


def remember(count: DepartmentCount | None) -> None:
    """Tonight's main categories, counted over every row (`DepartmentCount`), for `settle`."""
    global _MAINS, _SHARES
    if count is None:
        _MAINS, _SHARES = None, {}
        return
    _MAINS = count.mains()
    _SHARES = count.shares()


def _closed(department: str, switches: Any) -> bool:
    if switches is None or not getattr(switches, "on", False):
        return False
    line = switches.by_levels.get((department,))
    return line is not None and not line.on


def settle(products: Sequence[ProviderProduct], *, most: int, switches: Any = None,
           table: Mapping[str, str] | None = None) -> list[bool] | None:
    """Which of `products` (those a card can show, the list's cuts made) stay: every product of a
    shop with `most` or fewer; of a shop with more, those of its main category, and none when the
    list closes that category. None when nothing is cut (the rule off, no night counted, no shop
    over the most). The note says what it did."""
    global _LAST_NOTE, _APPLIED
    _APPLIED = {}
    if not rule_on():
        _LAST_NOTE = {"applied": False, "why": "its switch is off"}
        return None
    if _MAINS is None:
        _LAST_NOTE = {"applied": False, "why": "the night's rows were not counted"}
        return None
    switches = category_scope.read_switches() if switches is None else switches
    table = ai_shelves.answers() if table is None else table
    sizes = Counter(shop_of(product) for product in products)
    over = sorted(shop for shop, size in sizes.items() if size > most)
    if not over:
        _LAST_NOTE = {"applied": True, "most": most, "shops_over": 0, "cut": 0}
        return None
    applied: dict[str, tuple[str, bool]] = {}
    unknown: list[str] = []
    for shop in over:
        main = _MAINS.get(shop)
        if not main:
            unknown.append(shop)
            continue
        applied[shop] = (main, _closed(main, switches))
    keep = [True] * len(products)
    cut: Counter = Counter()
    for place, product in enumerate(products):
        shop = shop_of(product)
        found = applied.get(shop)
        if found is None:
            continue
        main, closed = found
        if closed or department_of(product, table) != main:
            keep[place] = False
            cut[shop] += 1
    _APPLIED = applied
    shops = []
    for shop in sorted(applied, key=lambda name: (-sizes[name], name))[:LISTED]:
        main, closed = applied[shop]
        rows_main, rows_all = _SHARES.get(shop, (0, 0))
        shops.append({"shop": shop, "products": sizes[shop], "main": main, "closed": closed,
                      "main_rows": rows_main, "rows": rows_all, "kept": sizes[shop] - cut[shop]})
    _LAST_NOTE = {
        "applied": True,
        "most": most,
        "shops_over": len(over),
        "shops_out": sum(1 for _main, closed in applied.values() if closed),
        "cut": sum(cut.values()),
        "no_main": unknown[:LISTED],
        "shops": shops,
    }
    return keep if cut else None


def settle_or_keep(products: Sequence[ProviderProduct]) -> list[bool] | None:
    """`settle` with the most a shop shows from its switch; a failure keeps every product and is
    only noted (its kind, never its text): the rule never stops the night's preparation."""
    global _LAST_NOTE
    try:
        from .shop_cap import shop_limits

        return settle(products, most=shop_limits()[0])
    except Exception as error:
        _LAST_NOTE = {"applied": False, "error": f"the main category failed ({type(error).__name__}): every product kept"}
        return None


def passing(products: Iterable[ProviderProduct]) -> list[ProviderProduct]:
    """Of the products cut that the bot would ask again (`checks_applied.take_cut_products`), the
    ones tonight's rule lets through: not those of a shop it applied to outside its main category,
    nor any of a shop whose main category the list closes."""
    products = list(products)
    if not _APPLIED:
        return products
    try:
        table = ai_shelves.answers()
        kept = []
        for product in products:
            found = _APPLIED.get(shop_of(product))
            if found is not None and (found[1] or department_of(product, table) != found[0]):
                continue
            kept.append(product)
        return kept
    except Exception:
        return products


def last_note() -> dict[str, Any] | None:
    """What tonight's rule did, for the night's note (counts and shops' names)."""
    return _LAST_NOTE


def reset_for_tests() -> None:
    global _MAINS, _SHARES, _APPLIED, _LAST_NOTE
    _MAINS, _SHARES, _APPLIED, _LAST_NOTE = None, {}, {}, None
