""""Me" and "Gia" in an English title are an English word and a name, not Greek's "with" and "for".

The daily task of 2026-12-16. The reader's purpose words, after which a title names what comes
with the product or what it is for, held Greek's in Latin letters as a buyer typing greeklish
writes them ("gia", "me", "xoris", "choris"). Read in the shops' English titles, they made
"Trust Me I'm A Doctor Funny T-Shirt" and "Kiss Me I'm Irish T-Shirt" accessories (the t-shirt
named after "with"), and "Gia Velvet Dress" one too, so a search for "t-shirt" or "dress" never
showed them. The owner closed Greek and greeklish on 2026-11-07 (`greek_search_on`); a Greek
site's feed would write "με" and "για" in Greek letters, which stay.

Pinned here: such English titles read as their product; "with" and "for" still cut a title; a
greeklish query with the Greek search on still reads "me" and "gia" as Greek.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import (  # noqa: E402
    ACCESSORY_MARKER,
    GREEK_SEARCH_ENV,
    annotate_product_concepts,
    understand_product_query,
)

TOPS = "Clothing & Accessories > Clothing > Shirts & Tops"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class EnglishTitlesTests(unittest.TestCase):
    def test_me_in_a_title_is_no_purpose_word(self) -> None:
        # A hoodie is a sweatshirt too (its broader kind since 23/12).
        for title, kinds in (
            ("Trust Me I'm A Doctor Funny T-Shirt - Navy / L", {"t_shirt"}),
            ("Kiss Me I'm Irish T-Shirt", {"t_shirt"}),
            ("Feed Me Tacos Funny T-Shirt", {"t_shirt"}),
            ("Don't Make Me Use My Teacher Voice Funny Hoodie", {"hoodie", "sweatshirt"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(TOPS, title), kinds)

    def test_gia_in_a_title_is_a_name(self) -> None:
        self.assertEqual(_kinds("Clothing & Accessories > Clothing > Dresses", "Gia Velvet Dress"), {"dress"})

    def test_with_and_for_still_cut_a_title(self) -> None:
        self.assertEqual(
            _kinds("Home & Garden", "Replacement Filter for Vacuum Cleaner"), {ACCESSORY_MARKER}
        )
        self.assertEqual(
            _kinds("Luggage & Bags", "Laptop Bag with Shoulder Strap"), {"laptop_bag", "bag"}
        )

    def test_an_english_query_with_me_is_read_as_english(self) -> None:
        self.assertEqual(understand_product_query("kiss me t shirt").concept_id, "t_shirt")


class GreekSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self._previous = os.environ.get(GREEK_SEARCH_ENV)
        os.environ[GREEK_SEARCH_ENV] = "on"

    def tearDown(self) -> None:
        if self._previous is None:
            os.environ.pop(GREEK_SEARCH_ENV, None)
        else:
            os.environ[GREEK_SEARCH_ENV] = self._previous

    def test_a_greeklish_query_still_reads_me_and_gia_as_greek(self) -> None:
        self.assertEqual(understand_product_query("plintirio me stegnotirio").concept_id, "washing_machine")
        self.assertEqual(understand_product_query("thiki gia kinito").concept_id, "phone_case")


if __name__ == "__main__":
    unittest.main()
