"""A product's kind is read from its title past the brand it opens with.

The daily task of 2026-12-16, the lines still unread by the day's code: Google's "Mattresses" held
265 of its 1,941 products doubtful, Starlight Beds' among them: brand "Starlight Beds", titled
"Starlight Beds | Memory Foam Mattress with a luxurious Soft Cool cover". The "Beds" of the shop's
own name read as the product, a bed on the mattresses' shelf (made doubtful by the AI's line), so a
search for "mattress", one of the quality meter's 40, never showed it. The brand names who makes or
sells a product, not what it is; kept whole when it is itself a name of the lexicon (LEGO, Hoover).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import title_past_its_brand  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import _product_search_fields, kinds_read, product_kind_key  # noqa: E402


def _product(title: str, brand: str, category: str) -> ProviderProduct:
    return ProviderProduct("awin", "1", title, brand, category, "", "", "100.00", "in stock", "GBP",
                           {"merchant_category": category})


class TitlePastItsBrandTests(unittest.TestCase):
    def test_the_brand_a_title_opens_with_is_left_out(self) -> None:
        self.assertEqual(title_past_its_brand("Starlight Beds | Memory Foam Mattress with a cover", "Starlight Beds"),
                         "Memory Foam Mattress with a cover")
        self.assertEqual(title_past_its_brand("Bed Kingdom - Oslo Divan Bed Double", "Bed Kingdom"), "Oslo Divan Bed Double")

    def test_a_brand_naming_no_kind_is_kept(self) -> None:
        # The self-review of 2026-12-16 (run 49695439202): left out, it only moved the lead, and the
        # cap led with Mickey Mouse.
        self.assertEqual(title_past_its_brand("Disney - Mickey Mouse | Kids Mickey Face Baseball Cap", "Disney"),
                         "Disney - Mickey Mouse | Kids Mickey Face Baseball Cap")
        self.assertEqual(title_past_its_brand("Fila Navy Lonny Drawstring Joggers - M", "Fila"),
                         "Fila Navy Lonny Drawstring Joggers - M")
        # Nor when what follows it names no kind.
        self.assertEqual(title_past_its_brand("Starlight Beds | Gift Card", "Starlight Beds"), "Starlight Beds | Gift Card")

    def test_a_brand_that_names_its_kind_or_runs_on_is_kept(self) -> None:
        self.assertEqual(title_past_its_brand("LEGO Star Wars Millennium Falcon 75192", "LEGO"),
                         "LEGO Star Wars Millennium Falcon 75192")
        self.assertEqual(title_past_its_brand("Hoover H-Free 500 Cordless Vacuum", "Hoover"),
                         "Hoover H-Free 500 Cordless Vacuum")
        self.assertEqual(title_past_its_brand("Applewood Smoked Salt", "Apple"), "Applewood Smoked Salt")
        self.assertEqual(title_past_its_brand("Starlight Beds", "Starlight Beds"), "Starlight Beds")
        self.assertEqual(title_past_its_brand("Memory Foam Mattress", ""), "Memory Foam Mattress")

    def test_a_brand_a_name_of_the_lexicon_begins_in_is_kept(self) -> None:
        # The self-review of 2026-12-16: a brand that is the first word of a kind's name ("polo shirt",
        # "baby monitor") would leave the title naming a wider kind, or none.
        self.assertEqual(title_past_its_brand("Polo Shirt Navy - M", "Polo"), "Polo Shirt Navy - M")
        self.assertEqual(title_past_its_brand("Baby Monitor with Camera", "Baby"), "Baby Monitor with Camera")
        self.assertEqual(title_past_its_brand("Polo Ralph Lauren Custom Fit Polo Shirt", "Polo Ralph Lauren"),
                         "Custom Fit Polo Shirt")

    def test_a_shops_mattress_titled_with_its_name_is_a_mattress(self) -> None:
        product = _product("Starlight Beds | Memory Foam Mattress with a luxurious Soft Cool cover", "Starlight Beds",
                           "Furniture > Beds & Accessories > Mattresses")
        fields = _product_search_fields(product)
        self.assertEqual(product_kind_key(product, fields)[2], "Memory Foam Mattress with a luxurious Soft Cool cover")
        self.assertEqual(set(kinds_read(product, fields)[0]), {"mattress"})


if __name__ == "__main__":
    unittest.main()
