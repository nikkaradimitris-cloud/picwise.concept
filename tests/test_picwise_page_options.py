"""What a card says of the sizes, colours and other choices a shop's own page names in stock
(`picwise_checks.page_options`; the owner, 2026-11-24: «τα νούμερα και τα χρώματα να εμφανίζονται συγκεντρωτικά και στη
δική μας κάρτα», «Μόνο τα διαθέσιμα»).

The cases are of the look of 2026-12-26 at one catalogue page of each Shopify shop: a shop writes among its options how it
delivers, its offers, a yes or a no, a pre-order; none of these is a choice of the product. Names are fictional.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_checks import page_options as P  # noqa: E402
from picwise_checks.page_reader import (  # noqa: E402
    options_in_stock, read_shopify_product, stock_of, with_prices_of_choices,
)
from picwise_providers import variant_names  # noqa: E402
from picwise_surface.reference import _price_from_words, _title_without_size, _variant_lines  # noqa: E402


def _lines(*options: tuple[str, list[str]], more: list | None = None) -> list[str]:
    written = json.dumps([list(option) for option in options] + (more or []))
    return _variant_lines(variant_names.merged_variants((), P.choices([written])))


class NamesTests(unittest.TestCase):
    def test_the_name_a_card_may_say(self) -> None:
        for written, said in (("Fixturon Navy Track Top With Print Cuff (Size)", "Size"), ("Choose your size", "Size"),
                              ("LOCK TYPE", "Lock type"), ("Framing Options", "Framing options"), ("Colour", "Colour"),
                              ("Size &amp; Fit", "Size & fit"), ("kW", "kW"),
                              ("Pattren", "Pattern"), ("Gun Capcity", "Gun capacity"),
                              # Not a choice of the product.
                              ("Title", ""), ("Delivery Options", ""), ("Order Option", ""), ("Offer", ""), ("Quantity", ""),
                              ("Quanlity", ""), ("Data Protection Option", ""), ("Gift Wrapping", ""), ("Style/UPC", ""),
                              ("Is the frame split in 2 parts?", "")):
            self.assertEqual(P.option_name(written), said, written)

    def test_the_names_of_the_kinds_are_the_card_s(self) -> None:
        self.assertEqual((P.COLOURS, P.SIZES, P.CAPACITIES, P.POWER),
                         (variant_names.COLOURS, variant_names.SIZES, variant_names.CAPACITIES, variant_names.POWER))


class ChoicesTests(unittest.TestCase):
    def test_a_way_of_delivery_an_offer_and_a_yes_are_no_choice(self) -> None:
        self.assertEqual(_lines(("Delivery Options", ["In Stock", "First 5 Orders", "Special Deal"])), [])
        self.assertEqual(_lines(("Chair Cover", ["Buy 2", "Buy 4 Save 5%", "Buy 6 Save 10%"])), [])
        self.assertEqual(_lines(("Upgrade to Cooling Foam", ["Yes", "No"]), ("Size", ["S", "M"])), ["Sizes at the shop: S, M"])
        self.assertEqual(_lines(("Colour", ["Rose (Pre-Order)", "Blue", "Orange"])), ["Colours at the shop: Blue, Orange"])

    def test_two_options_are_never_read_as_one(self) -> None:
        # One value each: neither is a choice, though the two together are two values.
        self.assertEqual(_lines(("Material", ["Beechwood"]), ("Fill Material", ["Horsehair"])), [])
        self.assertEqual(_lines(("Metal Colour", ["Gold", "Silver"]), ("Stone Colour", ["Red", "Blue"])),
                         ["Colours at the shop: Gold, Silver"])
        self.assertEqual(_lines(("Size", ["S", "XS"]), ("Length", ["Regular", "Petite 7/8"])),
                         ["Length at the shop: Regular, Petite 7/8", "Sizes at the shop: XS, S"])

    def test_a_size_is_kept_before_what_is_no_choice(self) -> None:
        # Shoes of one colour, each with its maker's code: the size left is what a buyer asks.
        self.assertEqual(_lines(("Color", ["Black/White"]), ("Style", ["CZ-404"]), ("Size", ["42"])), ["Size at the shop: 42"])
        self.assertEqual(_lines(("Style", ["A", "B"]), ("Glass", ["Clear", "Smoke"]), ("Colour", ["Gold", "Black"]),
                                ("Size", ["M", "L"])), ["Colours at the shop: Gold, Black", "Sizes at the shop: M, L"])
        self.assertEqual(_lines(("Size", ["ONE"])), [])
        self.assertEqual(_lines(("Size", ["One Size"])), [])

    def test_an_option_of_the_shop_s_own_keeps_its_name(self) -> None:
        self.assertEqual(_lines(("LOCK TYPE", ["ELECTRONIC LOCK", "KEY LOCK"])), ["Lock type at the shop: Electronic Lock, Key Lock"])
        self.assertEqual(_lines(("Storage", ["No Drawers", "2 Drawers"])), ["Storage at the shop: No Drawers, 2 Drawers"])
        self.assertEqual(_lines(("Storage", ["256GB", "128GB"])), ["Capacities at the shop: 256GB, 128GB"])
        self.assertEqual(_lines(("kW", ["5kW", "7.5kW"])), ["Power at the shop: 5kW, 7.5kW"])
        # Of a fabric a finish is its colour; of a film or a duvet a print is its own.
        self.assertEqual(_lines(("Pattern", ["Owls", "Rex"])), ["Pattern at the shop: Owls, Rex"])

    def test_sizes_in_their_order(self) -> None:
        for given, said in ((["XL", "Large", "XS", "Small"], "XS, Small, Large, XL"),
                            (["2X-Large", "Small", "X-Large", "Medium"], "Small, Medium, X-Large, 2X-Large"),
                            (["10", "8", "9.5"], "8, 9.5, 10"), (["Size 3", "Size 1"], "1, 3"),
                            (["2.25 kg", "300 g", "900 g"], "300 g, 900 g, 2.25 kg"),
                            (["UK 5 (IT 38)", "UK 3 (IT 36)"], "UK 3 (IT 36), UK 5 (IT 38)"),
                            (["King", "Single", "Small Double", "Super King", "Double"], "Single, Small Double, Double, King, Super King")):
            self.assertEqual(_lines(("Size", given)), [f"Sizes at the shop: {said}"], given)

    def test_a_mattress_s_sizes_without_what_every_one_repeats(self) -> None:
        self.assertEqual(
            _lines(("Mattress Size", ["3ft Single Mattress (90cm by 190cm)", "4ft6 Double Mattress (135cm by 190cm)",
                                      "5ft King Mattress Size Mattress (150cm by 200cm)"])),
            ["Sizes at the shop: 3ft Single, 4ft6 Double, 5ft King"])
        # Two that read alike without it keep it.
        self.assertEqual(_lines(("Size", ["King Bed", "King Mattress"])), ["Sizes at the shop: King Bed, King Mattress"])

    def test_a_line_has_room_for_two_lines_of_a_phone(self) -> None:
        colours = ["Yellow Gold Plated", "Rose Gold Plated Brass", "White Gold Plated Brass", "Black"]
        self.assertEqual(_lines(("Colour", colours)), ["Colours at the shop: Yellow Gold Plated, Rose Gold Plated Brass +2 more"])
        self.assertEqual(_lines(("Size", [str(size) for size in range(36, 47)])),
                         ["Sizes at the shop: 36, 37, 38, 39, 40, 41, 42, 43 +3 more"])
        self.assertEqual(_lines(("Size", ["39 Litres", "71 Litres", "96 Litres", "176 Litres", "213 Litres"])),
                         ["Sizes at the shop: 39 Litres, 71 Litres, 96 Litres +2 more"])
        # A value there is no room for: the choice is not told with its longest part cut.
        self.assertEqual(_lines(("Size", ["Birthday Balloon & Brilliant Blooms Bouquet", "Large " + "Bouquet " * 6])), [])

    def test_the_colour_pages_of_one_product_are_one_choice(self) -> None:
        pages = [json.dumps([["Colour", ["Navy"]], ["Size", ["M"]]]), json.dumps([["Colour", ["Black"]], ["Size", ["L", "S"]]]), "", "{"]
        self.assertEqual(P.choices(pages), (("colours", ("Navy", "Black")), ("sizes", ("S", "M", "L"))))

    def test_the_titles_options_stand_where_the_pages_name_none(self) -> None:
        titles = (("options", ("Snake Print", "Zebra Print")),)
        self.assertEqual(variant_names.merged_variants(titles, ()), titles)
        self.assertEqual(variant_names.merged_variants(titles, P.choices([json.dumps([["Print", ["Snake", "Zebra"]]])])),
                         (("option:Print", ("Snake", "Zebra")),))

    def test_the_titles_options_that_are_the_pages_sizes_are_said_once(self) -> None:
        # A perfume's card said "10ml Travel Spray, 30ml Extrait" as options and again as sizes (the live site, 2026-12-31).
        titles = (("options", ("10ml Travel Spray", "30ml Extrait", "50ml Extrait")),)
        pages = P.choices([json.dumps([["Size", ["5ml", "10ml Travel Spray", "30ml Extrait", "50ml Extrait"]]])])
        self.assertEqual([kind for kind, _values in variant_names.merged_variants(titles, pages)], ["sizes"])
        # One that is not among them is a choice of its own, and both are said.
        titles = (("options", ("10ml Travel Spray", "Gift Box")),)
        self.assertEqual([kind for kind, _values in variant_names.merged_variants(titles, pages)], ["options", "sizes"])


class PricesTests(unittest.TestCase):
    """A size named beside one price would be read as sold at it (a mattress at £80 that is £160 in King size)."""

    PRODUCT = {"title": "Fixturon Mattress", "options": [{"name": "Size"}], "variants": [
        {"id": 1, "price": "80.00", "available": True, "option1": "Single"},
        {"id": 2, "price": "160.00", "available": True, "option1": "King"},
        {"id": 3, "price": "60.00", "available": False, "option1": "Cot"}]}

    def _kinds(self, tied: int | None):
        read = read_shopify_product(self.PRODUCT, pence=False)
        written = with_prices_of_choices(options_in_stock(read), read, read.offers[tied] if tied is not None else None)
        pages = P.choices([written])
        return variant_names.merged_variants((), pages) + P.price_words(None, pages)

    def test_the_cheapest_of_them_reads_from(self) -> None:
        kinds = self._kinds(0)
        self.assertEqual((_price_from_words(kinds), _variant_lines(kinds)), ("", ["Sizes at the shop: Single, King"]))

    def test_another_says_that_they_differ(self) -> None:
        for tied in (1, None):
            kinds = self._kinds(tied)
            self.assertEqual((_price_from_words(kinds), _variant_lines(kinds)),
                             (None, ["Sizes at the shop, prices differ: Single, King"]))

    def test_one_price_says_nothing_more(self) -> None:
        product = {**self.PRODUCT, "variants": [{**variant, "price": "80.00"} for variant in self.PRODUCT["variants"]]}
        read = read_shopify_product(product, pence=False)
        written = with_prices_of_choices(options_in_stock(read), read, read.offers[0])
        self.assertEqual(written, '[["Size",["Single","King"]]]')

    def test_the_words_of_the_cheapest_listing_come_first(self) -> None:
        pages = P.choices(['[["Size",["S","M"]],["from"]]'])
        self.assertEqual(P.price_words("Vintage Indigo", pages), (("price_from", ("Vintage Indigo",)),))
        # The word is the card's own listing's, not another's of the card.
        self.assertEqual(P.price_words(None, P.choices(['[["Size",["S"]]]', '[["Size",["M"]],["from"]]'])), ())

    def test_a_title_loses_a_size_the_line_names(self) -> None:
        kinds = P.choices(['[["Size",["S","M"]]]'])
        self.assertEqual(_title_without_size("Fixturon Zip Hoodie - M", kinds), "Fixturon Zip Hoodie")


class PreOrderTests(unittest.TestCase):
    def test_a_variant_that_can_only_be_ordered_for_later_is_not_in_stock(self) -> None:
        """Rules 5.2. Shopify calls such a variant available; its words say that it is not here yet."""
        read = read_shopify_product({"title": "Fixturon Lamp", "options": ["Delivery Options"], "variants": [
            {"id": 1, "price": "50.00", "available": True, "option1": "Pre-Order - Standard"},
            {"id": 2, "price": "55.00", "available": True, "option1": "In Stock"},
            {"id": 3, "price": "55.00", "available": False, "option1": "Pre-Order"},
            {"id": 4, "price": "55.00", "available": True, "option1": "First 5 Orders"}]}, pence=False)
        self.assertEqual([offer.availability for offer in read.offers], ["preorder", "instock", "outofstock", "instock"])
        self.assertEqual([stock_of(offer.availability) for offer in read.offers], ["sold out", "in stock", "sold out", "in stock"])
        self.assertEqual(json.loads(options_in_stock(read)), [["Delivery Options", ["In Stock", "First 5 Orders"]]])
        for words in ("Reorder kit", "Order Point", "Preorganised"):
            self.assertFalse(P.pre_ordered(words), words)


if __name__ == "__main__":
    unittest.main()
