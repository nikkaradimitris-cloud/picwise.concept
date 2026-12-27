"""Google's "Jewelry > Rings" names rings, though "ring" alone is a weak form.

The daily task of 2026-12-15. "ring" and "rings" are weak forms of the lexicon's ring: read
from a buyer's words, never trusted to say what a feed product is (an O-ring, a key ring, a
ring light), so a ring was a ring only when its title said "gold ring", "silver ring" or
"engagement ring". On the server's catalogue of 14/12, of the 2,218 products a card could show
on Google's line "Apparel & Accessories > Jewelry > Rings", the night read 327 as rings; an
"Eternity Ring" or a "Heart Ring" named no kind, and a search for "ring" never showed it.

Pinned here: the narrowest shelf of the first category field, a weak form alone, in an aisle
that holds its kind's department and no other (jewellery holds jewellery only), names the kind
when neither the type, nor the category, nor the title names one; the title's lead still
decides as against a shelf (a ring box or a ring cleaner is no ring); a ring its shop files
under "Body Jewellery" stays no ring; a key ring, a ring light, an O-ring and a pendant stay as
they were; the titles of rings described past "with" or naming a ring only after "for" read as
before. The titles are written in the shops' shape; the categories are Google's.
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
    ACCESSORY_MARKER,
    UNCERTAIN_MARKER,
    annotate_product_concepts,
    understand_product_query,
)

RINGS = "Apparel & Accessories > Jewelry > Rings"
RINGS_BRITISH = "Clothing & Accessories > Jewellery & Watches > Rings"
BODY_JEWELLERY = "Clothing & Accessories > Jewellery & Watches > Body Jewellery"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class RingsShelfTests(unittest.TestCase):
    def test_a_ring_its_title_calls_only_a_ring_is_a_ring(self) -> None:
        for category, title in (
            (RINGS, "18ct White Gold Diamond Eternity Ring"),
            (RINGS, "Sterling Silver Heart Ring"),
            (RINGS, "9ct Gold Plated Wedding Band Ring 4mm"),
            (RINGS_BRITISH, "Colourful Multi Gemstone Eternity Ring - UK M"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"ring"})

    def test_a_title_naming_another_jewel_on_the_rings_shelf_is_that_jewel(self) -> None:
        self.assertEqual(_kinds("", RINGS, "Diamond Stud Earrings"), {"earrings"})
        self.assertEqual(_kinds("", RINGS, "Gold Chain Necklace"), {"necklace"})

    def test_the_titles_lead_still_decides_as_against_a_shelf(self) -> None:
        for title in ("Ring Box Velvet", "Ring Cleaner Solution 100ml", "Ring Sizer Tool"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", RINGS, title), {UNCERTAIN_MARKER})

    def test_the_rings_described_past_with_or_named_after_for_read_as_before(self) -> None:
        self.assertEqual(
            _kinds("", RINGS, "Oval Cut With Hidden Halo With Split Shank Diamond Engagement Ring"), {"ring"}
        )
        self.assertEqual(_kinds("", RINGS, "Fixturon Lab Grown With Halo For Engagement Ring"), {ACCESSORY_MARKER})


class WhatStaysAsItWasTests(unittest.TestCase):
    def test_a_ring_filed_under_body_jewellery_is_no_ring(self) -> None:
        self.assertNotIn(
            "ring", _kinds("", BODY_JEWELLERY, "316L Surgical Steel Double CZ Jewelled Hinged Septum Clicker Ring")
        )

    def test_other_rings_elsewhere_are_no_rings(self) -> None:
        for category, title in (
            ("Apparel & Accessories > Handbags, Wallets & Cases > Keychains", "Leather Key Ring"),
            ("Electronics > Video", "10 inch LED Ring Light"),
            ("Hardware > Plumbing", "O-Ring Seal Kit 225pcs"),
            ("Home & Garden > Kitchen & Dining > Tableware", "Napkin Rings Set of 4"),
        ):
            with self.subTest(title=title):
                self.assertNotIn("ring", _kinds("", category, title))

    def test_a_list_or_a_shelf_without_its_aisle_names_nothing(self) -> None:
        # The shelf of charms and pendants by itself names nothing; with a pendant in the title it is a necklace (27 December 2026).
        shelf = "Apparel & Accessories > Jewelry > Charms & Pendants"
        self.assertNotIn("necklace", _kinds("", shelf, "Sterling Silver Heart"))
        self.assertIn("necklace", _kinds("", shelf, "Sterling Silver Heart Pendant"))
        self.assertNotIn("ring", _kinds("", "Jewelry > Rings", "Silver Thumb Cover"))
        # A shelf of rings and a title that ends in "ring" say the same (27 December 2026).
        self.assertIn("ring", _kinds("", "Jewelry > Rings", "Silver Thumb Ring"))

    def test_a_search_for_ring_still_reads_rings(self) -> None:
        for query in ("ring", "rings", "eternity ring"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "ring")


if __name__ == "__main__":
    unittest.main()
