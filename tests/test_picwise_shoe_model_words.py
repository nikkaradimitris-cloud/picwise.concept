"""Indoor, Speed and Beauty are no product nouns: Google's shelves made them so by their "&".

The daily task of 2026-12-17, the kinds' own lines still unread with all the code (the price look's
`--unread-lines`, run 49933890950): on Google's "Shoes" the unread titles were shoes named by their
model, "Adidas Gazelle Indoor - 36 / ...", "Hoka Mafate Speed 2 - 40 / ...", "Puma Slipstream Lo
Beauty - 42.5 / ...". A lead that names no kind is the shelf's unless it ends in another product's
noun, and the taxonomy's product nouns are the last words of its shelves cut at "&": "Indoor &
Outdoor Plants", "Speed & Agility Ladders", "Health & Beauty" made "indoor", "speed" and "beauty"
nouns. "Star" (Throwing Stars) and "Run" (Dog Kennels & Runs) are real products, and stay.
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

from picwise_nlu.concept_understanding import _product_nouns, annotate_product_concepts  # noqa: E402

SHOES = "Clothing & Accessories > Shoes"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class ShoeModelWordsTests(unittest.TestCase):
    def test_a_model_ending_in_such_a_word_is_the_shelf_s_kind(self) -> None:
        # And trainers, by their maker (30 December 2026, `shoes_by_model`).
        self.assertEqual(_kinds(SHOES, "Adidas Gazelle Indoor - 36 / CBlack/FTWWHT/CBlack / IH2217"), {"shoes", "athletic_shoes"})
        self.assertEqual(_kinds(SHOES, "Hoka Mafate Speed 2 - 40 / MHMS / 1126851"), {"shoes", "athletic_shoes", "running_shoes"})
        self.assertEqual(_kinds(SHOES, "Puma Slipstream Lo Beauty - 42.5 / White/Gum / 385784-01"), {"shoes", "athletic_shoes"})

    def test_the_words_are_no_product_nouns_and_real_ones_stay(self) -> None:
        nouns = _product_nouns()
        if not nouns:
            self.skipTest("the taxonomy file is not here")
        for word in ("indoor", "speed", "beauty"):
            self.assertNotIn(word, nouns)
        for word in ("star", "run", "plants", "ladders"):
            self.assertIn(word, nouns)


if __name__ == "__main__":
    unittest.main()
