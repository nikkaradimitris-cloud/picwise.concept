"""A shop with more products than the site shows of a shop keeps only those of its main category
(`picwise_providers.shop_department`; the owner, 2026-12-05: «Εάν το κατάστημα διαθέτει
περισσότερα προϊόντα πρέπει να διαλέγουμε την κατηγορία που είναι ταξινομημένο σαν κατάστημα ...
για το αντικείμενο που φημίζεται περισσότερο το κατάστημα το οποίο προκύπτει από την ταξινόμηση
της google», then «Ναι» to its two readings: the main category is the top category of Google's
taxonomy holding the most of the shop's rows in the feed; a shop whose main category the list
closes leaves whole).

Pinned: a product's top category (the feed's shelf when it is Google's, British names read as
Google's, else the AI's line, else none); each shop's main category counted over every row, ties
by name; a shop with the most or fewer left as it is; a shop over it keeps its main category's
products alone, none when the list closes it, and nothing of a product of no category; the
products the bot is given again follow the same; the switch off changes nothing; and through the
night's preparation the feed read whole and in packages gives the same catalogue, with the rule.

Every row is local test data: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_providers import ai_shelves, category_scope, checks_applied, feed_packages, shop_department, state  # noqa: E402
from picwise_providers.awin_adapter import clear_awin_feed_parse_cache  # noqa: E402
from picwise_providers.contracts import ProviderFeedConfig, ProviderProduct  # noqa: E402
from picwise_providers.state import clear_provider_feed_pipeline_cache  # noqa: E402

_ENV = ("AWIN_FEED_FILE", "AWIN_FEED_URL", "AWIN_FEED_FILE_AWIN", "AWIN_FEED_URL_AWIN", "PICWISE_CHECKS_DECISIONS",
        "PICWISE_AI_SHELVES_FILE", "PICWISE_SHOP_CATALOGUES", feed_packages.PACKAGES_ENV)
_ELECTRONICS = "Electronics > Audio > Audio Components > Headphones"
_IRONING = "Home & Garden > Household Supplies > Laundry Supplies > Ironing Boards"
_PETS = "Animals & Pet Supplies > Pet Supplies > Dog Supplies > Dog Beds"


def _product(number: int, *, shop: str, category: str, price: str = "30.00", title: str = "") -> ProviderProduct:
    return ProviderProduct(
        provider_key="awin", provider_product_id=f"{shop[:3].lower()}-{number}", title=title or f"Item {number}",
        brand="Zentra", category_text=category, product_url=f"https://{shop.split()[0].lower()}.invalid/p/{number}",
        image_url=f"https://{shop.split()[0].lower()}.invalid/i/{number}.jpg", price_text=price,
        availability_text="in stock", currency="GBP", raw={"merchant_name": shop, "availability": "in stock"},
    )


def _switches(tmp: Path, *, closed: tuple[str, ...] = ()) -> category_scope.Switches:
    lines = [{"google": name, "name": name, "on": name not in closed}
             for name in ("Electronics", "Home & Garden", "Animals & Pet Supplies", "Apparel & Accessories")]
    path = tmp / "category_switches.json"
    path.write_text(json.dumps({"on": True, "lines": lines}), encoding="utf-8")
    return category_scope.read_switches(path)


def _switch_file(tmp: Path, *, on: bool = True, most: int = 3, also: dict | None = None) -> Path:
    path = tmp / "shop_cap_switch.json"
    path.write_text(json.dumps({"cap": True, "most": most, "asked": most * 2, "main_department": on,
                                **({"main_also": also} if also is not None else {})}), encoding="utf-8")
    return path


def _count(products) -> shop_department.DepartmentCount:
    count = shop_department.DepartmentCount(table={})
    for product in products:
        count.add(product)
    return count


class ProductCategoryTests(unittest.TestCase):
    def test_the_feeds_google_shelf_gives_its_top(self) -> None:
        self.assertEqual(shop_department.department_of(_product(1, shop="Volt", category=_ELECTRONICS)), "electronics")

    def test_british_names_are_read_as_googles(self) -> None:
        product = _product(1, shop="Volt", category="Clothing & Accessories > Jewellery > Rings")
        self.assertEqual(shop_department.department_of(product), "apparel & accessories")

    def test_a_shops_own_shelf_names_none_without_the_ais_line(self) -> None:
        self.assertEqual(shop_department.department_of(_product(1, shop="Volt", category="Gadgets > Fun")), "")

    def test_the_ais_line_where_the_feed_names_none_of_googles(self) -> None:
        product = _product(1, shop="Volt", category="Gadgets > Fun", title="Quiet headphones")
        key = ai_shelves.key_of(product.title, product.brand, product.raw)
        self.assertEqual(shop_department.department_of(product, {key: _ELECTRONICS}), "electronics")


class MainCategoryTests(unittest.TestCase):
    def test_the_category_with_the_most_rows_ties_by_name(self) -> None:
        rows = ([_product(n, shop="Volt", category=_ELECTRONICS) for n in range(3)]
                + [_product(10 + n, shop="Volt", category=_IRONING) for n in range(2)]
                + [_product(20 + n, shop="Even", category=_IRONING) for n in range(2)]
                + [_product(30 + n, shop="Even", category=_ELECTRONICS) for n in range(2)]
                + [_product(40, shop="Own", category="Gadgets")])
        mains = _count(rows).mains()
        self.assertEqual(mains, {"Volt": "electronics", "Even": "electronics"})


class MarginTests(unittest.TestCase):
    """Question (5) of 2026-12-25: a shop's main category changes only by a clear margin."""

    def setUp(self) -> None:
        shop_department.reset_for_tests()
        self.addCleanup(shop_department.reset_for_tests)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    ROWS = ([_product(n, shop="Volt", category=_ELECTRONICS) for n in range(6)]
            + [_product(10 + n, shop="Volt", category=_IRONING) for n in range(5)])

    def test_the_night_before_s_main_stands_until_another_passes_it_by_the_margin(self) -> None:
        count = _count(self.ROWS)
        before = {"Volt": "home & garden"}
        # 6 against 5 of 11 rows: one row is under a fifth of 11, over a twentieth.
        self.assertEqual(count.mains(before, 0.2), {"Volt": "home & garden"})
        self.assertEqual(count.held, {"Volt": ("home & garden", "electronics")})
        self.assertEqual(count.mains(before, 0.05), {"Volt": "electronics"})
        self.assertEqual(count.held, {})
        # Without a margin, or without a night before, the most rows decide, as built.
        self.assertEqual(count.mains(before, 0.0), {"Volt": "electronics"})
        self.assertEqual(count.mains({}, 0.2), {"Volt": "electronics"})
        # A main category of the night before with no row tonight gives way.
        self.assertEqual(count.mains({"Volt": "animals & pet supplies"}, 0.2), {"Volt": "electronics"})
        self.assertEqual(count.seconds({"Volt": "electronics"}), {"Volt": ("home & garden", 5)})

    def test_its_word_in_the_switch(self) -> None:
        self.assertEqual(shop_department.margin_of(), 0.05)  # 5% from 2026-12-27 (0 as built)
        path = self.folder / "shop_cap_switch.json"
        for value, share in ((0.1, 0.1), (0, 0.0), (1.5, 0.0), ("x", 0.0), (None, 0.0)):
            path.write_text(json.dumps({"cap": True, "main_department": True, "main_margin": value}), encoding="utf-8")
            self.assertEqual(shop_department.margin_of(path), share, value)
        self.assertEqual(shop_department.margin_of(self.folder / "none.json"), 0.0)

    def test_the_night_before_is_read_from_its_public_note(self) -> None:
        shop_department.set_previous({"checks": {"main_department": {"shops": [
            {"shop": "Volt", "main": "home & garden"}, {"shop": "", "main": "x"}, "junk"]}}})
        self.assertEqual(shop_department._PREVIOUS, {"Volt": "home & garden"})
        for note in (None, {}, {"checks": []}, {"checks": {"main_department": {"shops": "x"}}}):
            shop_department.set_previous(note)
            self.assertEqual(shop_department._PREVIOUS, {})

    def test_the_margin_held_and_the_second_category_are_in_the_note(self) -> None:
        shop_department.set_previous({"checks": {"main_department": {"shops": [{"shop": "Volt", "main": "home & garden"}]}}})
        switch = self.folder / "shop_cap_switch.json"
        switch.write_text(json.dumps({"cap": True, "most": 3, "asked": 6, "main_department": True, "main_margin": 0.2}),
                          encoding="utf-8")
        with patch.object(shop_department, "SWITCH_FILE", switch):
            shop_department.remember(_count(self.ROWS))
            keep = shop_department.settle(self.ROWS, most=3, switches=_switches(self.folder), table={})
        self.assertEqual(keep, [False] * 6 + [True] * 5)
        note = shop_department.last_note()
        self.assertEqual(note["margin"], 0.2)
        self.assertEqual(note["held_by_the_margin"], [{"shop": "Volt", "main": "home & garden",
                                                       "most_rows_tonight": "electronics"}])
        self.assertEqual((note["shops"][0]["main"], note["shops"][0]["second"], note["shops"][0]["second_rows"]),
                         ("home & garden", "electronics", 6))
        # As built (no margin): the most rows decide, and the note still names the second.
        shop_department.reset_for_tests()
        shop_department.set_previous({"checks": {"main_department": {"shops": [{"shop": "Volt", "main": "home & garden"}]}}})
        with patch.object(shop_department, "SWITCH_FILE", _switch_file(self.folder)):
            shop_department.remember(_count(self.ROWS))
            keep = shop_department.settle(self.ROWS, most=3, switches=_switches(self.folder), table={})
        self.assertEqual(keep, [True] * 6 + [False] * 5)
        note = shop_department.last_note()
        self.assertEqual((note["margin"], note["held_by_the_margin"]), (0.0, []))
        self.assertEqual((note["shops"][0]["second"], note["shops"][0]["second_rows"]), ("home & garden", 5))


class SettleTests(unittest.TestCase):
    def setUp(self) -> None:
        shop_department.reset_for_tests()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(shop_department.reset_for_tests)
        self.folder = Path(self.tmp.name)

    def _settle(self, products, rows=None, *, closed=(), on=True, most=3, also=None):
        shop_department.remember(_count(rows if rows is not None else products))
        with patch.object(shop_department, "SWITCH_FILE", _switch_file(self.folder, on=on, most=most, also=also)):
            return shop_department.settle(products, most=most, switches=_switches(self.folder, closed=closed), table={})

    def test_a_shop_with_the_most_or_fewer_is_left_as_it_is(self) -> None:
        products = [_product(1, shop="Volt", category=_ELECTRONICS), _product(2, shop="Volt", category=_IRONING),
                    _product(3, shop="Volt", category=_IRONING)]
        self.assertIsNone(self._settle(products))

    def test_a_shop_over_the_most_keeps_its_main_category_alone(self) -> None:
        products = ([_product(n, shop="Volt", category=_ELECTRONICS) for n in range(3)]
                    + [_product(10, shop="Volt", category=_IRONING), _product(11, shop="Volt", category="Gadgets")]
                    + [_product(20, shop="Small", category=_IRONING)])
        keep = self._settle(products)
        self.assertEqual(keep, [True, True, True, False, False, True])
        note = shop_department.last_note()
        self.assertEqual((note["shops_over"], note["cut"], note["shops_out"]), (1, 2, 0))
        self.assertEqual(note["shops"][0]["main"], "electronics")

    def test_the_main_category_is_counted_over_every_row_not_only_those_shown(self) -> None:
        shown = ([_product(n, shop="Volt", category=_IRONING) for n in range(3)]
                 + [_product(10, shop="Volt", category=_ELECTRONICS)])
        rows = shown + [_product(100 + n, shop="Volt", category=_ELECTRONICS) for n in range(5)]
        self.assertEqual(self._settle(shown, rows), [False, False, False, True])

    def test_a_shop_whose_main_category_the_list_closes_leaves_whole(self) -> None:
        products = ([_product(n, shop="Paws", category=_PETS) for n in range(3)]
                    + [_product(10, shop="Paws", category=_IRONING), _product(20, shop="Small", category=_PETS)])
        keep = self._settle(products, closed=("Animals & Pet Supplies",))
        self.assertEqual(keep, [False, False, False, False, True])
        self.assertEqual(shop_department.last_note()["shops_out"], 1)

    def test_a_shop_with_no_category_of_googles_is_left_as_it_is(self) -> None:
        products = [_product(n, shop="Own", category="Gadgets") for n in range(5)]
        self.assertIsNone(self._settle(products))
        self.assertEqual(shop_department.last_note()["no_main"], ["Own"])

    def test_a_store_of_one_thing_under_two_of_googles_lines_keeps_both_when_named(self) -> None:
        # Discount Golf Store: a few more clothes than clubs (26/12).
        clothes, clubs = "Apparel & Accessories > Clothing > Shirts & Tops", "Sporting Goods > Outdoor Recreation > Golf"
        products = ([_product(n, shop="Fairway", category=clothes) for n in range(4)]
                    + [_product(10 + n, shop="Fairway", category=clubs) for n in range(3)]
                    + [_product(20, shop="Fairway", category=_IRONING), _product(30, shop="Volt", category=clubs)])
        alone, both = [True] * 4 + [False] * 4 + [True], [True] * 7 + [False, True]
        self.assertEqual(self._settle(products), alone)
        self.assertNotIn("also", shop_department.last_note()["shops"][0])
        self.assertEqual(self._settle(products, also={"Fairway": ["Sporting Goods"]}), both)
        entry = shop_department.last_note()["shops"][0]
        self.assertEqual((entry["main"], entry["also"], entry["kept"]), ("apparel & accessories", ["sporting goods"], 7))
        with patch.object(ai_shelves, "answers", return_value={}):
            again = [_product(50, shop="Fairway", category=clubs), _product(51, shop="Fairway", category=_IRONING)]
            self.assertEqual([product.provider_product_id for product in shop_department.passing(again)], ["fai-50"])
        # Named for another shop, or written as no list: the rule as it is.
        self.assertEqual(self._settle(products, also={"Other": ["Sporting Goods"]}), alone)
        self.assertEqual(self._settle(products, also={"Fairway": "Sporting Goods"}), alone)

    def test_the_shops_named_with_another_category(self) -> None:
        self.assertEqual(shop_department.also_of(), {"Discount Golf Store": frozenset({"sporting goods"})})

    def test_a_closed_main_category_takes_the_shop_whole_whatever_is_named(self) -> None:
        products = ([_product(n, shop="Paws", category=_PETS) for n in range(4)] + [_product(10, shop="Paws", category=_ELECTRONICS)])
        self.assertEqual(self._settle(products, closed=("Animals & Pet Supplies",), also={"Paws": ["Electronics"]}), [False] * 5)
        self.assertEqual(shop_department.last_note()["shops_out"], 1)

    def test_the_switch_off_changes_nothing(self) -> None:
        products = ([_product(n, shop="Volt", category=_ELECTRONICS) for n in range(3)]
                    + [_product(10, shop="Volt", category=_IRONING)])
        self.assertIsNone(self._settle(products, on=False))

    def test_the_products_the_bot_is_given_again_follow_the_rule(self) -> None:
        products = ([_product(n, shop="Volt", category=_ELECTRONICS) for n in range(3)]
                    + [_product(10, shop="Volt", category=_IRONING)])
        self._settle(products)
        cut = [_product(50, shop="Volt", category=_IRONING), _product(51, shop="Volt", category=_ELECTRONICS),
               _product(52, shop="Other", category=_IRONING)]
        with patch.object(ai_shelves, "answers", return_value={}):
            self.assertEqual([product.provider_product_id for product in shop_department.passing(cut)],
                             ["vol-51", "oth-52"])


_HEAD = ("aw_product_id", "product_name", "brand_name", "merchant_category", "aw_deep_link", "aw_image_url",
         "search_price", "currency", "in_stock", "merchant_name", "merchant_id")


class ThroughThePreparationTests(unittest.TestCase):
    """The night's preparation, the rule on with a most of 3: the feed whole and in packages."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        saved = {name: os.environ.get(name) for name in _ENV}

        def restore() -> None:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.addCleanup(restore)
        for name in _ENV:
            os.environ.pop(name, None)
        rows = []
        for number in range(4):
            rows.append((f"v{number}", f"Volt Headphones {number}", "Zentra", _ELECTRONICS, f"https://volt.invalid/p/{number}",
                         f"https://volt.invalid/i/{number}.jpg", f"{20 + number}.00", "GBP", "1", "Volt", "201"))
        for number in range(2):
            rows.append((f"w{number}", f"Volt Ironing Board {number}", "Zentra", _IRONING, f"https://volt.invalid/q/{number}",
                         f"https://volt.invalid/j/{number}.jpg", f"{40 + number}.00", "GBP", "1", "Volt", "201"))
        for number in range(2):
            rows.append((f"s{number}", f"Small Ironing Board {number}", "Zentra", _IRONING, f"https://small.invalid/p/{number}",
                         f"https://small.invalid/i/{number}.jpg", f"{30 + number}.00", "GBP", "1", "Small", "202"))
        feed = self.folder / "feed.csv.gz"
        with gzip.open(feed, "wt", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(_HEAD)
            writer.writerows(rows)
        os.environ["AWIN_FEED_FILE"] = str(feed)
        self.switch = _switch_file(self.folder, on=True, most=3)

    def _prepare(self, packages: Path | None):
        clear_awin_feed_parse_cache()
        clear_provider_feed_pipeline_cache()
        state._CATALOGUE_CACHE.clear()
        ai_shelves.reset()
        checks_applied.reset_for_tests()
        shop_department.reset_for_tests()
        from picwise_providers import shop_cap

        with patch.object(shop_department, "SWITCH_FILE", self.switch), \
                patch.object(shop_cap, "SWITCH_FILE", self.switch), \
                patch.object(category_scope, "scope_on", return_value=False):
            prepared = state.prepare_feed_catalogue(ProviderFeedConfig(provider_key="awin", feed_file=os.environ["AWIN_FEED_FILE"]),
                                                    packages=packages)
        return prepared, shop_department.last_note()

    def test_whole_and_in_packages_the_same_catalogue_with_the_rule(self) -> None:
        whole, whole_note = self._prepare(None)
        packaged, packaged_note = self._prepare(self.folder / "packages")
        self.assertIsNotNone(whole)
        titles = [product.title for product in whole.products]
        self.assertEqual(titles, [product.title for product in packaged.products])
        self.assertEqual(whole.kinds, packaged.kinds)
        self.assertEqual(whole_note, packaged_note)
        # Volt (6 products, over 3) keeps its headphones alone; Small (2) keeps its ironing boards.
        self.assertFalse(any(title.startswith("Volt Ironing") for title in titles))
        self.assertTrue(any(title.startswith("Small Ironing") for title in titles))
        self.assertEqual(whole_note["cut"], 2)


if __name__ == "__main__":
    unittest.main()
