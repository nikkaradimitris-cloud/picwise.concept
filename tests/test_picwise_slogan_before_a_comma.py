"""A slogan before a comma leaves the title's next part to name the product.

The daily task of 2026-12-16, the lines still unread by the day's code: Google's "Shirts & Tops"
held 1,762 of its 6,090 products unread, "funny" and "christmas" among their titles' commonest
words: the slogan t-shirts, "You Miss, You Drink Funny Christmas T-Shirt - Charcoal / 3XL". A title's
lead ends at its first comma, so the lead was "You Miss", naming nothing, and the whole title read
strictly ended in its sizes: no kind, never found by "t-shirt". When the whole title names nothing
so, the lead of what follows the first part is read the same way, before its sizes.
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

from picwise_nlu.concept_understanding import annotate_product_concepts  # noqa: E402

TOPS = "Clothing & Accessories > Clothing > Shirts & Tops"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class SloganTests(unittest.TestCase):
    def test_a_slogan_tee_is_a_t_shirt(self) -> None:
        for title in (
            "You Miss, You Drink Funny Christmas T-Shirt - Charcoal / 3XL",
            "Lick Me, Ice Cream Hen Do Tee - Navy / S",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(TOPS, title), {"t_shirt"})

    def test_what_the_whole_title_names_still_decides_first(self) -> None:
        self.assertEqual(_kinds("", "Brand X200, Wireless Gaming Mouse"), {"mouse"})
        self.assertEqual(_kinds("", "Lenovo ThinkPad E14, 16GB RAM, 512GB SSD, Laptop"), {"laptop"})
        self.assertEqual(_kinds("", "Black, Large, Laptop Bag"), {"laptop_bag", "bag"})

    def test_a_next_part_naming_its_kind_in_passing_says_nothing(self) -> None:
        self.assertEqual(_kinds("", "Outer Space | Card Game by Professor Puzzle Games"), set())


if __name__ == "__main__":
    unittest.main()
