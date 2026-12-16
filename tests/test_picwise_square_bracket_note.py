"""A square bracket in a title opens a note on the product, as a round one does.

The daily task of 2026-12-17, the kinds' own lines still unread with all the code (the price look's
`--unread-lines`, run 49933890950): MoreThisWay writes a t-shirt's size in square brackets,
"Sasha Banks T-Shirt [X-Large] Blue", "WWE Official WrestleMania 33 Event [Large] T-Shirt". The lead
ended only at a round bracket, a comma or a spaced dash, so such a lead ran on to "X-Large Blue" and
named its t-shirt only in passing: doubtful, never found by "t shirt", while "Logo T-Shirt - Small
Black" was a t-shirt.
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

from picwise_nlu.concept_understanding import _next_lead, _title_lead, annotate_product_concepts  # noqa: E402

SHIRTS = "Apparel & Accessories > Clothing > Shirts & Tops"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class SquareBracketTests(unittest.TestCase):
    def test_a_size_in_square_brackets_ends_the_lead(self) -> None:
        self.assertEqual(_title_lead("Logo T-Shirt [Small] Black"), "Logo T-Shirt ")
        self.assertEqual(_next_lead("Logo T-Shirt [Small] Black"), "Small] Black")

    def test_the_t_shirt_before_its_bracketed_size_is_a_t_shirt(self) -> None:
        self.assertEqual(_kinds(SHIRTS, "Sasha Banks T-Shirt [X-Large] Blue"), {"t_shirt"})
        self.assertEqual(_kinds(SHIRTS, "John Cena T-Shirt [X-Large] Blue"), {"t_shirt"})
        self.assertEqual(_kinds(SHIRTS, "Logo T-Shirt [Small] Black"), _kinds(SHIRTS, "Logo T-Shirt - Small Black"))

    def test_a_title_opening_with_a_bracket_reads_as_with_a_round_one(self) -> None:
        self.assertEqual(_kinds(SHIRTS, "[Pack of 2] Plain T-Shirt Black"), _kinds(SHIRTS, "(Pack of 2) Plain T-Shirt Black"))

    def test_a_product_named_before_a_bracketed_code_keeps_its_kind(self) -> None:
        self.assertEqual(_kinds("Electronics > Computers > Laptops", "Lenovo ThinkPad 13.3\" Laptop [21LB] - Intel 512GB SSD"),
                         {"laptop"})


if __name__ == "__main__":
    unittest.main()
