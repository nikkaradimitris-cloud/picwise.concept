"""A model line's "Air" or "Ultra" after a product's name says which model, as "Pro" and "Max" do.

The daily task of 2026-12-16: "Apple iPad Air" on Google's "Tablet Computers" shelf was doubtful,
its kind named before "Air" as if only in passing, where "Apple iPad Pro" was a tablet; an "Apple
MacBook Air" on "Laptops" alike, and Nike's "Air Max 90" on a shoes shelf. "Air" and "Ultra" join
the version words a title may end in (`_DESCRIPTOR_TAIL_WORDS`); "Air Purifier", "Air Fryer" and
"Air Compressor" are still names of their own kinds.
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

TABLETS = "Electronics > Computers > Tablet Computers"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class ModelLineWordsTests(unittest.TestCase):
    def test_a_model_lines_air_is_the_product(self) -> None:
        for category, title, kinds in (
            (TABLETS, "Apple iPad Air 11-inch (M3) Wi-Fi 128GB - Blue", {"tablet"}),
            (TABLETS, "Apple iPad Air", {"tablet"}),
            ("Electronics > Computers > Laptops", "Apple MacBook Air", {"laptop"}),
            ("Clothing & Accessories > Shoes", "Nike Air Max 90 - 39 / Summit White / Dark Teal Green", {"shoes", "athletic_shoes"}),
            ("Electronics > Communications > Telephony > Mobile Phones", "Samsung Galaxy S24 Ultra 256GB", {"smartphone"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(category, title), kinds)
        self.assertEqual(_kinds(TABLETS, "Apple iPad Pro 11-inch (M4)"), {"tablet"})

    def test_air_in_a_kinds_own_name_still_names_it(self) -> None:
        self.assertEqual(
            _kinds("Home & Garden > Household Appliances > Climate Control Appliances", "Dyson Pure Cool Air Purifier"),
            {"air_purifier"},
        )
        self.assertEqual(_kinds("", "Tower Air Fryer 4.3L"), {"air_fryer"})
        self.assertEqual(_kinds("Hardware > Tools", "Air Compressor 24L"), {"air_compressor"})


if __name__ == "__main__":
    unittest.main()
