"""A shoe that its title names by its maker and model alone (30 December 2026, look 172 of the server's catalogue)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import JUNIOR_MARKER, annotate_product_concepts  # noqa: E402

SHOES = "Apparel & Accessories > Shoes"


def _kinds(title: str, shelf: str = SHOES) -> set[str]:
    return {kind for kind in annotate_product_concepts("", shelf, title) if not kind.startswith("__")}


class ShoesByModelTests(unittest.TestCase):
    def read(self, kinds: set[str], *titles: str) -> None:
        for title in titles:
            with self.subTest(title=title):
                self.assertEqual(_kinds(title), {"shoes", *kinds})

    def test_the_sports_makers_shoes_are_trainers(self) -> None:
        self.read(
            {"athletic_shoes"}, "Nike Dunk Low - 42 / Navy Blue/Beige/White / FV8106-181", "Nike Air Max 90 - 42 / White/Brown/Black / DM0029-105",
            "Adidas Samba OG - 39 / OWhite/Cougrn/Hazgrn / JI3906", "New Balance 990 - 40 / Navy Blue/Black / M990JJ4", "Converse Chuck 70's - 41.5 / Black/White / 571387C",
            "Vans Old Skool Ward - 40 / Dark Green/Marshmallow / 721278", "Air Max 270 React - 35 / Black/Metallic Silver/White",
            "adidas Unisex Ultra Boost DNA Beyonce Ivy Park Shoes - Black - Black / 3.5", "Onitsuka Tiger Mexico 66 Slip-ON - 22 / CZ0186-002 / Green",
        )

    def test_those_made_for_running_are_running_shoes(self) -> None:
        self.read(
            {"athletic_shoes", "running_shoes"}, "Hoka Clifton 8 - BDSD / 40 / 1121375", "Saucony Triumph 20 - FOG/MINERAL / 44 / S20759-15",
            "New Balance FuelCell Rebel V4 - Grey/Matter / 38.5 / WRCELVD4", "Nike Air Zoom Pegasus 40 - 41 / White",
        )

    def test_another_shoe_of_theirs_is_none(self) -> None:
        self.read(set(), "Hoka Hopara - 36.5 / WHWH / 1123112", "Puma Lead Cat 2 - 42 / Black", "Mens Nike Mercurial Vapor FG - 9", "Fila Black Echappe Athletic Pump - 4",
                  "ADIDAS S2G Spikeless Golf Shoes - White", "Archetti Black Loafer", "Super Mario Classic - 36.5 / Blue / Multi-Colour / 212138-90H")
        self.assertNotIn("athletic_shoes", _kinds("adidas Originals Trefoil Hoodie - Grey", "Apparel & Accessories > Clothing"))

    def test_a_small_european_size_is_a_childs(self) -> None:
        for title, childs in (
            ("New Balance 9060 - 22 / PV9060EB / Beige", True), ("Nike SB Dunk Low - 22 / DH9756-001 / Silver", True), ("Hoka Clifton 8 - BDSD / 33.5 / 1121375", True),
            ("New Balance 990 - 40 / Navy Blue/Black / M990JJ4", False), ("Nike Air Max 90 - 35.5 / White / DM0029-105", False), ("Fila White Tennis 88 Trainer - 9", False),
        ):
            with self.subTest(title=title):
                self.assertEqual(JUNIOR_MARKER in annotate_product_concepts("", SHOES, title), childs)
        self.assertNotIn(JUNIOR_MARKER, annotate_product_concepts("", "Apparel & Accessories > Clothing > Trousers & Jeans", "Fixturon Slim Jeans - 32 / 34 / Blue"))

    def test_the_makers_of_boots(self) -> None:
        self.read({"boots"}, "UGG Ultra Mini - 35 / 1116109 / Brown", "Dr. Martens Jadon - Black / 35 / 5265001", "Dr. Martens 2976 - Black / 35 / 11853001")
        self.read({"slippers"}, "UGG Tasman - Brown / 35 / 1122553")


if __name__ == "__main__":
    unittest.main()
