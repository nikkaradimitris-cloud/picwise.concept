"""Five kinds the quality meter found named by another's name, and the lexicon lacked.

The daily task of 2026-12-17, the meter's wrong cards of the 7 days to 16/12 (the quality look's
look 0, run 49928728782), read by cause on the server's catalogue of 16/12 (run 49930289149):
"suit" showed a romper suit and two motorcycle over suits first, "dress" a "Retro Fancy dress ...
T-Shirt" (MoreThisWay types such things "Fancy Dress"), "tumble dryer" only a heated clothes
dryer (an airer), "circular saw" a pruning saw filed under Google's circular saws, "sunglasses" a
pair of cufflinks filed under Google's sunglasses. Each one's own words name another product, which
the lexicon had no name for: a jumpsuit (romper, playsuit), a motorcycle suit (over suit), a
costume ("fancy dress", the British name; "costume" alone a weak form, as "costume jewellery" is
no costume), a clothes airer (heated or not), a pruning saw (a hand saw), cufflinks.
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
from picwise_nlu.product_concepts import get_product_concepts  # noqa: E402

MOTORCYCLE_SUITS = ("Apparel & Accessories > Clothing > Activewear > Motorcycle Protective Clothing > "
                    "Motorcycle Suits")
DRYERS = "Home & Garden > Household Appliances > Laundry Appliances > Dryers"
DRYING_RACKS = "Home & Garden > Household Supplies > Laundry Supplies > Drying Racks & Hangers"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class SuitsTests(unittest.TestCase):
    def test_a_romper_suit_is_a_jumpsuit_not_a_suit(self) -> None:
        self.assertEqual(_kinds("", "Clothing & Accessories > Clothing > One-Pieces > Bodysuits & Unitards",
                                "Happy Camp3r Blue Bows Active Romper Suit - Yellow / L"), {"jumpsuit"})

    def test_an_over_suit_is_a_motorcycle_suit_not_a_suit(self) -> None:
        self.assertEqual(_kinds("Motorsport", MOTORCYCLE_SUITS, "Venti Waterproof 1 Piece Over Suit"),
                         {"motorcycle_suit"})
        self.assertEqual(_kinds("Motorsport", MOTORCYCLE_SUITS, "Alpinestars Hurricane Rain V2 Men’s Over Suit – Black"),
                         {"motorcycle_suit"})

    def test_a_tailored_suit_stays_a_suit(self) -> None:
        self.assertEqual(_kinds("", "Apparel & Accessories > Clothing > Suits", "Harry Black Men's Three Piece Suit"),
                         {"suit"})


class FancyDressTests(unittest.TestCase):
    def test_fancy_dress_names_a_costume_never_a_dress(self) -> None:
        shirts = "Apparel & Accessories > Clothing > Shirts & Tops"
        self.assertNotIn("dress", _kinds("Fancy Dress", shirts,
                                         "DC Comics - Batman - Retro Fancy dress - Kids XL T-Shirt - Gift Set"))
        self.assertEqual(_kinds("Fancy Dress", "Apparel & Accessories > Costumes & Accessories > Costumes",
                                "Adult Pirate Fancy Dress Costume"), {"costume"})

    def test_a_dress_stays_a_dress(self) -> None:
        self.assertEqual(_kinds("", "Apparel & Accessories > Clothing > Dresses", "Red Floral Wrap Midi Dress - 10"),
                         {"dress"})

    def test_costume_alone_is_a_weak_form_costume_jewellery_is_jewellery(self) -> None:
        self.assertEqual(_kinds("", "Apparel & Accessories > Jewelry > Necklaces", "Gold Tone Costume Jewellery Necklace"),
                         {"necklace"})
        costume = next(concept for concept in get_product_concepts() if concept.concept_id == "costume")
        self.assertIn("costume", costume.weak)


class AirersTests(unittest.TestCase):
    def test_a_heated_clothes_dryer_is_an_airer_not_a_tumble_dryer(self) -> None:
        self.assertEqual(_kinds("", DRYERS, "230W Energy-Efficient Folding Heated Clothes Dryer"), {"clothes_airer"})
        self.assertEqual(_kinds("", DRYING_RACKS, "3-Tier Indoor Foldable Heated Clothes Airer Electric Dryer"),
                         {"clothes_airer"})

    def test_a_tumble_dryer_stays_a_tumble_dryer(self) -> None:
        self.assertEqual(_kinds("", DRYERS, "Beko 8kg Heat Pump Tumble Dryer White"), {"tumble_dryer"})


class SawsTests(unittest.TestCase):
    def test_a_pruning_saw_is_a_hand_saw(self) -> None:
        self.assertEqual(_kinds("Garden Tools", "Hardware > Tools > Saws > Hand Saws", "ARS GR-17 Folding Pruning Saw"),
                         {"hand_saw"})

    def test_a_pruning_saw_filed_under_circular_saws_is_no_circular_saw(self) -> None:
        kinds = _kinds("Garden Tools", "Hardware > Tools > Saws > Handheld Circular Saws",
                       "Bahco 396HP Folding Lock Pruning Saw")
        self.assertNotIn("circular_saw", kinds)
        self.assertEqual(kinds, {UNCERTAIN_MARKER})

    def test_a_circular_saw_stays_a_circular_saw(self) -> None:
        self.assertEqual(_kinds("", "Hardware > Tools > Saws > Handheld Circular Saws",
                                "Black and Decker CS1200 Circular Saw 165mm"), {"circular_saw"})


class CufflinksTests(unittest.TestCase):
    def test_cufflinks_typed_so_are_cufflinks_whatever_google_s_line(self) -> None:
        self.assertEqual(_kinds("Skull & Skeleton Cufflinks", "Apparel & Accessories > Clothing Accessories > Sunglasses",
                                "Skull & Crow Light Cufflinks"), {"cufflinks"})

    def test_sunglasses_stay_sunglasses(self) -> None:
        self.assertEqual(_kinds("", "Apparel & Accessories > Clothing Accessories > Sunglasses",
                                "Photochromic Polarized Sunglasses (His'n'Hers)"), {"sunglasses"})


if __name__ == "__main__":
    unittest.main()
