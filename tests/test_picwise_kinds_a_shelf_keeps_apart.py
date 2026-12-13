"""A shelf of the product's own category naming a kind the lexicon keeps apart, and hiking shoes.

The daily task of 2026-12-14: the quality meter's first 12 cards of "car tyres" held 8
motorcycle and scooter tyres (Tirendo UK, Tyres UK), the cheapest of the kind, and those of
"boots" two pairs of hiking shoes. The kind look on the server's catalogue (run 49177956636)
found every one of the 9,706 tyres typed "Tyres" by its shop and read as "tyres", which in
this lexicon are car tyres (its names "car tyres", «λάστιχα αυτοκινήτου"; the site covers
"car tyres"), though 761 of them sit on Google's shelf "Motor Vehicle Tires > Motorcycle
Tires": the first shelf naming a product decides a breadcrumb, so the narrower one was never
heard. And the lexicon named "hiking shoes" as hiking boots, a kind of boots.

Pinned here: a shelf naming a kind that its name makes a kind of the product's kind, which
the lexicon keeps apart from it, says what the product is, with a type or without one, its
title naming the family or nothing; the car tyres stay tyres; two such kinds named at once
change nothing; a search for motorcycle tyres reads its own kind and "car tyres" still reads
"tyres"; hiking shoes are shoes, not boots, and hiking boots are still boots. The titles are
written in the shops' shape; the categories are Google's.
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
from picwise_nlu.product_concepts import broader_concepts  # noqa: E402

TYRES = ("Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > "
         "Motor Vehicle Tires")
MOTORCYCLE = TYRES + " > Motorcycle Tires"
AUTOMOTIVE = TYRES + " > Automotive Tires"
OFF_ROAD = TYRES + " > Off-Road and All-Terrain Vehicle Tires"
SHOES = "Apparel & Accessories > Shoes"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class MotorcycleTyresTests(unittest.TestCase):
    def test_a_tyre_on_the_motorcycle_shelf_is_a_motorcycle_tyre(self) -> None:
        for product_type, title in (
            ("Tyres", "MEFO Sport TR-4 34G ( 2.00 -17 )"),
            ("Tyres", "Mitas MC20 Monsum ( 3.50-10 TL 51P Rear wheel, Front wheel )"),
            ("Tyres", "Touring Force-SC"),
            ("", "Fixturon Road Sport 120/70 ZR17 tyre"),
            ("", "Fixturon TR-4 ( 3.00 -16 )"),
            # A scooter's tyre names the scooter, another department's kind: context, not a
            # contradiction (on the server's catalogue 18 such were doubtful while the kind was
            # filed with the scooters, run 49179128351).
            ("Tyres", "Roadtec Scooter"),
            ("Tyres", "Pirelli Angel Scooter ( 100/80-10 TL 53L Rear wheel, Front wheel )"),
        ):
            with self.subTest(product_type=product_type, title=title):
                self.assertEqual(_kinds(product_type, MOTORCYCLE, title), {"motorcycle_tyres"})

    def test_the_car_tyres_stay_tyres(self) -> None:
        for category, title in (
            (AUTOMOTIVE, "Michelin Primacy 4 205/55 R16 91V"),
            (AUTOMOTIVE, "Kinergy Eco K425 sbl"),
            (TYRES, "B14"),
            (OFF_ROAD, "Fixturon All-Terrain T/A 265/70 R17"),
        ):
            with self.subTest(category=category, title=title):
                self.assertEqual(_kinds("Tyres", category, title), {"tyres"})

    def test_motorcycle_tyres_are_not_under_tyres(self) -> None:
        self.assertEqual(broader_concepts("motorcycle_tyres"), ("motorcycle_tyres",))

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (
            ("motorcycle tyres", "motorcycle_tyres"),
            ("motorbike tyres", "motorcycle_tyres"),
            ("motorcycle tyre 120/70 zr17", "motorcycle_tyres"),
            # In the UK a scooter's tyres are a motor scooter's, filed by Google with the motorcycles'.
            ("scooter tyres", "motorcycle_tyres"),
            ("car tyres", "tyres"),
            ("tyres", "tyres"),
            ("scooter", "scooter"),
            ("electric scooter", "e_scooter"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


class KindsAShelfKeepsApartTests(unittest.TestCase):
    def test_the_shelf_names_what_the_type_only_names_the_family_of(self) -> None:
        for product_type, category, title, kind in (
            ("Tablets", "Home & Garden > Household Supplies > Dishwashing Supplies > Dishwasher Tablets",
             "Fixturon Quantum 60 pack", "dishwasher_tablets"),
            ("Monitors", "Baby & Toddler > Baby Health > Baby Monitors", "Fixturon BM2000 Video Monitor", "baby_monitor"),
            ("Bags", "Sporting Goods > Athletics > Boxing & Martial Arts > Boxing Training Equipment > Punching Bags",
             "Fixturon 4ft Heavy Bag", "punching_bag"),
        ):
            with self.subTest(category=category):
                self.assertIn(kind, _kinds(product_type, category, title))

    def test_a_shelf_naming_the_kind_itself_changes_nothing(self) -> None:
        self.assertEqual(_kinds("", "Electronics > Video > Computer Monitors", "Fixturon 27 inch monitor"), {"monitor"})

    def test_two_such_kinds_named_at_once_change_nothing(self) -> None:
        # A breadcrumb naming two kinds kept apart from "bag": neither is chosen.
        category = "Sporting Goods > Sleeping Bags > Punching Bags"
        self.assertEqual(_kinds("Bags", category, "Fixturon Holdall"), _kinds("Bags", "Sporting Goods", "Fixturon Holdall"))


class HikingShoesTests(unittest.TestCase):
    def test_hiking_shoes_are_shoes_not_boots(self) -> None:
        kinds = _kinds("", SHOES, "adidas Men's Terrex AX4 GORE-TEX Hiking Shoes - Grey - Grey / 5.5")
        self.assertEqual(kinds, {"hiking_shoes", "shoes"})
        self.assertNotIn("boots", kinds)

    def test_hiking_boots_are_still_boots(self) -> None:
        self.assertEqual(_kinds("", SHOES, "Fixturon Moab 3 Mid Hiking Boots"), {"hiking_boots", "boots", "shoes"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        self.assertEqual(understand_product_query("hiking shoes").concept_id, "hiking_shoes")
        self.assertEqual(understand_product_query("hiking boots").concept_id, "hiking_boots")
        self.assertEqual(understand_product_query("boots").concept_id, "boots")


if __name__ == "__main__":
    unittest.main()
