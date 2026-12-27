"""A type naming who a product is for and a department of clothes ("Men's Tops") names no kind.

The daily task of 2026-12-16, the lines still unread by the day's code: MoreThisWay types its
t-shirts "Men's Tops". The type was the authority and named no kind PicWise knows, and "tops"
shares no word with a t-shirt's names, so a "WWE Undertaker Thank You Taker Logo T-Shirt - Small
Black" on Google's "Shirts & Tops" was doubtful, and a search for "t shirt" never showed it. Who a
product is for ("Men's", "Womens", "Girls'") and a shop's department of clothes ("Tops",
"Bottoms") say no kind, as "Clothing" and "Lighting" do not: the title then says which.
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

from picwise_nlu.concept_understanding import (  # noqa: E402
    UNCERTAIN_MARKER,
    _type_is_informative,
    annotate_product_concepts,
)

SHIRTS_AND_TOPS = "Apparel & Accessories > Clothing > Shirts & Tops"
SHOES = "Apparel & Accessories > Shoes"


class AudienceAndTopsTypesTests(unittest.TestCase):
    def test_a_type_of_an_audience_and_tops_names_no_kind(self) -> None:
        for product_type in ("Men's Tops", "Women's Tops", "Womens Tops", "Ladies Tops", "Kids' Tops", "Tops",
                             "Womens", "Men's Bottoms"):
            with self.subTest(product_type=product_type):
                self.assertFalse(_type_is_informative(product_type))
        for product_type in ("Tank Tops", "Table Tops", "Men's Shoes", "Women's Jeans"):
            with self.subTest(product_type=product_type):
                self.assertTrue(_type_is_informative(product_type))

    def test_morethisways_t_shirts_typed_mens_tops_are_t_shirts(self) -> None:
        for title in (
            "WWE Undertaker Thank You Taker Logo T-Shirt - Small Black",
            "WWE Official WrestleMania 33 Event [Large] T-Shirt",
        ):
            with self.subTest(title=title):
                self.assertEqual(set(annotate_product_concepts("Men's Tops", SHIRTS_AND_TOPS, title)), {"t_shirt"})
        # A hoodie is a sweatshirt too (its broader kind since 23/12).
        self.assertEqual(set(annotate_product_concepts("Men's Tops", SHIRTS_AND_TOPS, "Logo Hoodie Black")), {"hoodie", "sweatshirt"})

    def test_a_type_naming_a_kind_keeps_it_and_a_top_is_a_top(self) -> None:
        self.assertEqual(set(annotate_product_concepts("Men's Shoes", SHOES, "Leather Chelsea Boots")), {"boots", "shoes"})
        # Tank tops are a kind of their own from 2026-12-22, tops and crop tops from 2026-12-28 ("Everyday words").
        self.assertEqual(set(annotate_product_concepts("Women's Tops", SHIRTS_AND_TOPS, "Green Tennis Essentials Top - S")), {"top"})
        self.assertEqual(set(annotate_product_concepts("Tank Tops", SHIRTS_AND_TOPS, "Black Tank Top")), {"tank_top", "top"})
        self.assertEqual(set(annotate_product_concepts("Crop Tops", SHIRTS_AND_TOPS, "Black Crop Top")), {"crop_top", "top"})
        self.assertEqual(set(annotate_product_concepts("Bibs", SHIRTS_AND_TOPS, "Black Training Bibs")), {UNCERTAIN_MARKER})


if __name__ == "__main__":
    unittest.main()
