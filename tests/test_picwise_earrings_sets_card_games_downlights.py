"""Ear studs are earrings; card games are a kind; a downlight is a light fitting; jewellery sets not yet.

The daily task of 2026-12-16, the look of each kind's own lines read as no kind and its finds on
the server's catalogue of 15/12: Google's "Earrings" held 499 of its 2,564 products unread ("stud",
"ear", "cartilage" among their titles' words: "Statement Twisted Ear Studs" doubtful on its shop's
earrings shelf); "ear studs" and "stud earrings" now name earrings, the singulars not, which name
an earring's backs and butterflies too; "Jewelry Sets" 152 of
155 ("Rainbow Crystal Baroque Pearl Jewellery Set" no kind); "Card Games" 142 of 142 ("UNO Wild Card
Game" no kind); 93 titles hold "downlight", the lamp's names knowing ceiling and wall lights only.

Pinned here: each read so, and asked for so; a piercing's flatback stud or a septum clicker ring
stays no kind of an earring; a graphics card's "Card Game Bundle" names no card game. Jewellery sets
were made a kind and taken back the same morning: Google's "Jewelry Sets" line holds one-piece
convertible necklaces its shop files there.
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
from picwise_taxonomy.comparison_rules import comparison_rule  # noqa: E402

EARRINGS = "Clothing & Accessories > Jewellery & Watches > Earrings"
BODY = "Clothing & Accessories > Jewellery & Watches > Body Jewellery"
SETS = "Clothing & Accessories > Jewellery & Watches > Jewellery Sets"
CARD_GAMES = "Toys & Games > Games > Card Games"
CEILING = "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"


def _kinds(category: str, title: str, product_type: str = "") -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class EarringsTests(unittest.TestCase):
    def test_ear_studs_are_earrings(self) -> None:
        for category, title in (
            (EARRINGS, "Statement Twisted Ear Studs"),
            (EARRINGS, "Shell Stud with Natural Keshi Pearl Drop Earrings"),
            (BODY, "Rose Gold Cartilage Ear Studs"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(category, title), {"earrings"})

    def test_the_singular_names_an_earrings_part_and_stays_out(self) -> None:
        # "earring" and "ear stud" name the backs and the butterflies too ("LOX Locking Earring
        # Backs", owner, 2026-10-27): a lead naming no kind ends in "Backs", an accessory.
        self.assertEqual(
            _kinds(EARRINGS, "Fixturon Silicone Earring Backs (100 Pairs)", "Earrings"), {"__accessory__"}
        )
        # A piece for a piercing since 2026-12-28 ("Everyday words"), and still no pair of earrings.
        self.assertEqual(_kinds(BODY, "925 Sterling Silver Snowflake Cartilage Ear Stud"), {"body_jewellery"})

    def test_a_piercing_named_otherwise_is_no_earring(self) -> None:
        self.assertNotIn(
            "earrings", _kinds(BODY, "G23 Titanium Crescent Moon with Dangling North Star Threadless Flatback Stud")
        )
        self.assertNotIn("earrings", _kinds(BODY, "316L Surgical Steel Double CZ Jewelled Hinged Septum Clicker Ring"))


class JewellerySetsAndCardGamesTests(unittest.TestCase):
    def test_a_card_game_is_a_card_game(self) -> None:
        for category, title in (
            (CARD_GAMES, "UNO Wild Card Game – Family Party Game with Customisable Wild Cards"),
            (CARD_GAMES, "Five Crowns | PlayMonster Card Game"),
            ("Toys & Games", "UNO | Lilo & Stitch Card Game"),
            (CARD_GAMES, "How Well Do You Know Me?"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(category, title), {"card_game"})

    def test_a_graphics_cards_game_bundle_is_no_card_game(self) -> None:
        self.assertNotIn(
            "card_game",
            _kinds("Electronics > Electronics Accessories > Computer Components > Video Cards",
                   "MSI GeForce RTX 4060 Graphics Card Game Bundle"),
        )

    def test_a_card_game_is_chosen_by_taste(self) -> None:
        self.assertEqual(comparison_rule("card_game").comparison_class, "fit")

    def test_a_necklace_worn_as_a_bracelet_is_no_set(self) -> None:
        # Tried on 16/12 and taken back: Google's "Jewelry Sets" line, naming the kind, made ANCHOR &
        # CREW's "... SKINNY Necklace x Wrap Bracelet" (one piece its shop files there) ten of the
        # first twelve cards of "jewellery set" (run 49679004153). From 2026-12-28 a set is one that says so.
        kinds = _kinds("Apparel & Accessories > Jewelry > Jewelry Sets",
                       "Grey Jasper Luke Silver, Stone and Cotton Voile SKINNY Necklace x Wrap Bracelet")
        self.assertEqual({kind for kind in kinds if not kind.startswith("__")}, {"necklace"})
        self.assertEqual(_kinds("Apparel & Accessories > Jewelry > Jewelry Sets", "Sampleworks Pearl Necklace & Earrings Set"), {"jewellery_set"})


class DownlightsTests(unittest.TestCase):
    def test_a_downlight_is_a_light_fitting(self) -> None:
        for category, title, product_type in (
            (CEILING, "Phoebe LED Downlight 18W Dimmable Plato Tri-Colour CCT 90° White IP54", ""),
            (CEILING, "Phoebe LED Firesafe Fixed Downlight 4W/6W/8W Dimmable CCT Multi-Watt", "Lighting"),
            ("Home & Garden > Lighting", "New Orleans Outdoor Downlight", ""),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(category, title, product_type), {"lamp"})


class BuyersQueriesTests(unittest.TestCase):
    def test_a_buyer_is_answered_with_the_kind_named(self) -> None:
        for query, kind in (
            ("ear studs", "earrings"),
            ("stud earrings", "earrings"),
            ("card game", "card_game"),
            ("card games", "card_game"),
            ("downlights", "lamp"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


if __name__ == "__main__":
    unittest.main()
