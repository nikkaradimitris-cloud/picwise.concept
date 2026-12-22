"""A lead's own last noun names the product when another kind's name before it only describes it.

The daily task of 2026-12-16, the lines still unread by the day's code: on Google's "Shirts & Tops",
which names no kind of itself ("Tops" names none), a "Wax Yellow Vernazza Football Collar Tee - M"
was doubtful: its lead named a football first, then the t-shirt, and the strict reading takes a kind
named first and not at the lead's end as named in passing. When the lead's own last noun names a
kind the shelf's aisle may hold, that kind is the product: 132 more t-shirts on the catalogue of
15/12 (run 49702034381), none losing a kind. Not without a shelf, not when the last noun names the
first kind again, and not when a count or a size stands right before it, as a laptop's parts do.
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

SHIRTS_AND_TOPS = "Clothing & Accessories > Clothing > Shirts & Tops"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class LeadTailKindTests(unittest.TestCase):
    def test_the_lead_s_last_noun_is_the_product(self) -> None:
        self.assertEqual(_kinds(SHIRTS_AND_TOPS, "Wax Yellow Vernazza Football Collar Tee - M"), {"t_shirt"})
        self.assertEqual(_kinds(SHIRTS_AND_TOPS, "Champion Polo Neck Bookstore Spellout Logo Sweatshirt - Navy - Navy / S"),
                         {"sweatshirt"})

    def test_without_a_shelf_it_stays_doubtful(self) -> None:
        self.assertEqual(_kinds("", "Wax Yellow Vernazza Football Collar Tee - M"), {UNCERTAIN_MARKER})

    def test_a_count_or_size_before_the_last_noun_lists_parts(self) -> None:
        self.assertEqual(_kinds("Electronics > Computers", "HP Laptop Intel Celeron 64GB SSD"), {UNCERTAIN_MARKER})

    def test_a_last_noun_of_no_kind_or_another_aisle_says_nothing(self) -> None:
        self.assertEqual(_kinds("Furniture > Sofas", "Sofa Arm Tray Walnut"), {UNCERTAIN_MARKER})
        self.assertEqual(_kinds("Home & Garden > Lighting > Lamps", "Rattan Pendant Light Shade Natural"), {UNCERTAIN_MARKER})
        self.assertEqual(_kinds("Sporting Goods > Team Sports > Basketball", "Basketball Shorts Mens"), {UNCERTAIN_MARKER})


if __name__ == "__main__":
    unittest.main()
