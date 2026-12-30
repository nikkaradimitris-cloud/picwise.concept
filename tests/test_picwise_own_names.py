"""An oak table is a wooden one, a velvet sofa a fabric one, a navy jumper a blue one; "real leather" is no faux (30 December 2026)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for entry in (str(REPO_ROOT), str(REPO_ROOT / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from picwise_providers.own_names import TONES_OF_A_COLOUR, own_names, own_names_of_two  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from tests.test_picwise_words_of_30_december import _shop  # noqa: E402

SOFAS = "Furniture > Sofas"
TABLES = "Furniture > Tables > Dining Tables"
JUMPERS = "Clothing > Jumpers"
CHAIRS = "Furniture > Chairs"
SHOES = "Apparel & Accessories > Shoes"


def _titles(products, search: str) -> list[str]:
    answer = select_provider_products_for_query(search, products, shown=12)
    return sorted(product.title for product in answer.selected_products) if answer.status == "selected" else []


class OwnNamesTests(unittest.TestCase):
    SOFAS = _shop(
        (
            ("Fixturon Sofa Blue", SOFAS, "Sofas"), ("Fixturon Sofa Navy", SOFAS, "Sofas"), ("Fixturon Sofa Sky Blue", SOFAS, "Sofas"),
            ("Fixturon Sofa Charcoal", SOFAS, "Sofas"), ("Fixturon Sofa Light Grey", SOFAS, "Sofas"), ("Fixturon Velvet Sofa Green", SOFAS, "Sofas"),
            ("Fixturon Fabric Sofa Red", SOFAS, "Sofas"), ("Fixturon Leather Sofa Tan", SOFAS, "Sofas"), ("Fixturon Faux Leather Sofa Black", SOFAS, "Sofas"),
            ("Fixturon Leather Look Sofa White", SOFAS, "Sofas"),
        )
    )
    TABLES = _shop(
        (
            ("Sampleworks Wooden Dining Table", TABLES, "Dining Tables"), ("Sampleworks Oak Dining Table", TABLES, "Dining Tables"),
            ("Sampleworks Solid Walnut Dining Table", TABLES, "Dining Tables"), ("Sampleworks Oak Effect Dining Table", TABLES, "Dining Tables"),
            ("Sampleworks Glass Dining Table with Oak Legs", TABLES, "Dining Tables"), ("Sampleworks Steel Dining Table", TABLES, "Dining Tables"),
        )
    )

    def found(self, products, search: str, *parts: str) -> None:
        with self.subTest(search=search):
            titles = _titles(products, search)
            self.assertEqual([title.split(" ", 1)[1] for title in titles], sorted(parts))

    def test_a_shade_is_its_colour(self) -> None:
        self.found(self.SOFAS, "blue sofa", "Sofa Blue", "Sofa Navy", "Sofa Sky Blue")
        self.found(self.SOFAS, "grey sofa", "Sofa Charcoal", "Sofa Light Grey")
        self.found(self.SOFAS, "brown sofa", "Leather Sofa Tan")
        self.found(self.SOFAS, "navy sofa", "Sofa Navy")

    def test_a_tone_asks_for_that_tone(self) -> None:
        self.found(self.SOFAS, "dark blue sofa", "Sofa Navy")
        self.found(self.SOFAS, "light blue sofa", "Sofa Sky Blue")
        self.found(self.SOFAS, "dark grey sofa", "Sofa Charcoal")
        self.found(self.SOFAS, "light grey sofa", "Sofa Light Grey")
        self.found(self.SOFAS, "sky blue sofa", "Sofa Sky Blue")

    def test_what_is_worn_is_of_its_first_colour(self) -> None:
        jumpers = _shop(
            (
                ("Fixturon Jumper - Navy / L", JUMPERS, "Jumpers"), ("Fixturon Jumper - White / Navy / L", JUMPERS, "Jumpers"),
                ("Fixturon Jumper - Blue / M", JUMPERS, "Jumpers"),
            )
        )
        self.found(jumpers, "blue jumper", "Jumper - Navy / L", "Jumper - Blue / M")
        self.found(jumpers, "dark blue jumper", "Jumper - Navy / L")

    def test_a_wood_is_wooden_and_what_looks_so_is_not(self) -> None:
        for search in ("wooden dining table", "wood dining table"):
            self.found(self.TABLES, search, "Wooden Dining Table", "Oak Dining Table", "Solid Walnut Dining Table")
        self.found(self.TABLES, "solid wood dining table", "Solid Walnut Dining Table")
        self.found(self.TABLES, "metal dining table", "Steel Dining Table")

    def test_what_only_its_legs_are_made_of(self) -> None:
        chairs = _shop(
            (
                ("Sampleworks Velvet Dining Chair - Metal Legs", CHAIRS, "Dining Chairs"), ("Sampleworks Grey Dining Chair with Oak Wood Legs", CHAIRS, "Dining Chairs"),
                ("Sampleworks Oak Dining Chair", CHAIRS, "Dining Chairs"), ("Sampleworks Wood Effect Dining Chair", CHAIRS, "Dining Chairs"),
                ("Sampleworks Metal Frame Dining Chair", CHAIRS, "Dining Chairs"),
            )
        )
        for search in ("wooden dining chair", "wood dining chair", "oak dining chair"):
            self.found(chairs, search, "Oak Dining Chair")
        self.found(chairs, "metal dining chair", "Metal Frame Dining Chair")
        self.found(chairs, "dining chair with metal legs", "Velvet Dining Chair - Metal Legs")
        self.found(chairs, "wood effect dining chair", "Wood Effect Dining Chair")

    def test_a_cloth_is_a_fabric(self) -> None:
        self.found(self.SOFAS, "fabric sofa", "Fabric Sofa Red", "Velvet Sofa Green")

    def test_real_leather_is_no_faux(self) -> None:
        for search in ("real leather sofa", "genuine leather sofa"):
            self.found(self.SOFAS, search, "Leather Sofa Tan")
        # A plain "leather sofa" asks for no more than the shops mean by the word, and each title says what it is.
        self.found(self.SOFAS, "leather sofa", "Leather Sofa Tan", "Faux Leather Sofa Black", "Leather Look Sofa White")
        for search in ("faux leather sofa", "fake leather sofa", "vegan leather sofa", "pu leather sofa", "leather look sofa"):
            self.found(self.SOFAS, search, "Faux Leather Sofa Black", "Leather Look Sofa White")

    def test_leather_that_is_worn_is_leather(self) -> None:
        rows = (("Fixturon Shoes Leather Black", SHOES, "Shoes"), ("Fixturon Shoes Faux Leather Black", SHOES, "Shoes"), ("Fixturon Shoes Faux Leather Red", SHOES, "Shoes"),
                ("Fixturon Shoes Canvas Red", SHOES, "Shoes"))
        shoes = _shop(rows)
        self.found(shoes, "leather shoes", "Shoes Leather Black")
        self.found(shoes, "black leather shoes", "Shoes Leather Black")
        # None of leather is red: the faux one is, and its title says what it is of.
        self.found(shoes, "red leather shoes", "Shoes Faux Leather Red")
        self.found(_shop(rows[1:]), "leather shoes", "Shoes Faux Leather Black", "Shoes Faux Leather Red")
        self.found(shoes, "faux leather shoes", "Shoes Faux Leather Black", "Shoes Faux Leather Red")

    def test_only_of_what_can_be_so(self) -> None:
        worn = frozenset({"sweater"})
        self.assertIn("navy", own_names("blue", "sweater", ("blue",), worn))
        for word, kind, search in (("grey", "grill", ("grey",)), ("wooden", "drill", ("wooden",)), ("blue", "sweater", ("light", "blue")), ("metal", "drill_bits", ("metal",))):
            self.assertEqual(own_names(word, kind, search, worn), "")
        self.assertEqual(own_names_of_two("dark", "grey", "grill", worn), "")
        self.assertIn(("dark", "blue"), TONES_OF_A_COLOUR)


if __name__ == "__main__":
    unittest.main()
