"""A type whose narrowest shelf is the weak name Google's shelf names its kind by agrees with that shelf.

The daily task of 2026-12-16, the lines still unread by the day's code: Google's "Jewelry > Rings" held
1,051 of its 2,186 products unread; Natkina's among them, typed "Jewellery > Rings" and titled "Good
Eye Azure Sentinel Ring - Yellow Gold Plated Silver / 48". The mend of 15/12 lets that Google shelf name
rings by its weak form "rings" when nothing else names a kind; but a type is the authority, and
"Jewellery > Rings" named no kind by a full name, so the ring was doubtful. A type whose narrowest
shelf is that same weak name now agrees with the shelf; the title's lead still decides as against a
shelf ("Ring Sizer Tool" stays doubtful); without Google's shelf, nothing changes.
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

from picwise_nlu.concept_understanding import UNCERTAIN_MARKER, annotate_product_concepts  # noqa: E402

RINGS = "Apparel & Accessories > Jewelry > Rings"
TYPE = "Jewellery > Rings"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class TypeNamingTheShelfsWeakKindTests(unittest.TestCase):
    def test_a_ring_typed_by_the_weak_name_on_googles_rings_is_a_ring(self) -> None:
        for title in (
            "Good Eye Azure Sentinel Ring - Yellow Gold Plated Silver / 48",
            "Multicolor Chameleon Ring - White Silver / Multi / 60",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(TYPE, RINGS, title), {"ring"})

    def test_a_type_that_says_only_jewellery_leaves_it_to_googles_shelf(self) -> None:
        # Stattics types all it sells so: "mens rings" found one of its 78 (2026-12-26).
        self.assertEqual(_kinds("Men's Jewellery", RINGS, "Crest Ring Larvikite"), {"ring"})
        self.assertEqual(_kinds("Men's Jewellery", RINGS, "Ring Sizer Tool"), {UNCERTAIN_MARKER})
        self.assertNotIn("ring", _kinds("Men's Jewellery", "Apparel & Accessories > Jewelry", "Square Ear Cuff"))

    def test_the_title_still_decides_and_the_shelf_is_needed(self) -> None:
        self.assertEqual(_kinds(TYPE, RINGS, "Ring Sizer Tool"), {UNCERTAIN_MARKER})
        self.assertEqual(_kinds(TYPE, "", "Good Eye Azure Sentinel Ring"), {UNCERTAIN_MARKER})
        self.assertEqual(
            _kinds("Hardware > Rings", "Hardware > Plumbing > Plumbing Fittings & Supports > Gaskets & O-Rings",
                   "Rubber O-Ring Set"),
            {UNCERTAIN_MARKER},
        )


if __name__ == "__main__":
    unittest.main()
