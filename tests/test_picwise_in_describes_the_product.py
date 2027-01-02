"""What follows a spaced "in" in a title describes the product before it: "Wall Light in Anthracite".

The daily task of 2026-12-16. Simply LED's and Dream Interiors' lights are titled "Zink Muto Outdoor
Wall Light in Anthracite", "Zink Antar Downlight in Textured Black Outdoor Exterior Front Door Light";
their shelves ("Wall Light Fixtures") name no kind of themselves, so the title decides, read strictly,
and a lead whose kind stood before "in Anthracite" named it only in passing: doubtful, never found by
a search for the lights. "in" already ended a lead's own noun (`_LEAD_DESCRIPTION_WORDS`); now it ends
the lead the strict reading reads too, as "with" does.

Pinned here: such titles read as their product; "in" between figures ("2 in 1") or joined to its word
("Built-in", "In-Ear") cuts nothing; a name that holds "in" stays whole ("Bed in a Bag" is bedding,
never a bed).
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

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402

WALL = "Home & Garden > Lighting > Lighting Fixtures > Wall Light Fixtures"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class InTests(unittest.TestCase):
    def test_a_light_in_a_finish_is_a_light(self) -> None:
        for title in (
            "Zink Muto Outdoor Wall Light in Anthracite",
            "Zink Muto Outdoor Downlight in Anthracite",
            "Zink Antar Downlight in Textured Black Outdoor Exterior Front Door Light",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(WALL, title), {"lamp"})

    def test_in_between_figures_or_joined_to_its_word_cuts_nothing(self) -> None:
        self.assertEqual(_kinds("", "Lenovo 2 in 1 Laptop 14 inch"), {"laptop"})
        self.assertEqual(_kinds("", "Built-in Single Electric Oven"), {"oven"})
        self.assertEqual(_kinds("", "Made in England T-Shirt"), {"t_shirt"})

    def test_a_slogans_in_before_any_product_cuts_nothing(self) -> None:
        # The self-review of 2026-12-16 (run 49695439202, every way a product loses a kind): the
        # slogan's "in" cut these leads before their product, 27 t-shirts and jumpers made doubtful.
        shelf = "Clothing & Accessories > Clothing > Shirts & Tops"
        self.assertEqual(_kinds(shelf, "Balls Deep in Christmas Spirit Funny Christmas Jumper - Red / M"), {"sweater"})
        self.assertEqual(_kinds(shelf, "Balls Deep in Christmas Spirit Funny Christmas T-Shirt - Light Pink / M"),
                         {"t_shirt"})
        self.assertEqual(_kinds(shelf, "I'm In My Element Cu N Ts Rude T-Shirt - Sport Grey / XL"), {"t_shirt"})

    def test_a_name_holding_in_stays_whole(self) -> None:
        self.assertEqual(_kinds("", "Bed in a Bag Duvet Set King"), {"bedding", "bed_linen"})
        self.assertEqual(_kinds("Home & Garden", "Bed in a Bag Set"), {"bedding"})
        self.assertEqual(understand_product_query("bed in a bag").concept_id, "bedding")
        self.assertEqual(understand_product_query("bed").concept_id, "bed")


if __name__ == "__main__":
    unittest.main()
