"""What the pages of a plain kind are made of (the server's catalogue, 1 January 2027): of the 346 products of the page "Spanners" 76 were torque
wrenches and 67 were for pipes, and it recommended a torque wrench; LED ceiling panels stood among the chairs. Invented makers in the shops' own
forms of title.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from picwise_surface.title_facts import LEADING, facts_of_title  # noqa: E402
from test_picwise_words_of_30_december import _Found, _shop  # noqa: E402

WRENCHES = "Hardware > Tools > Wrenches"


def _kinds(title: str, shelf: str = WRENCHES, shops: str = "DIY") -> frozenset[str]:
    return annotate_product_concepts(shops, shelf, title)


class AWrenchForAnotherPurposeTests(_Found):
    SHOP = _shop(tuple((title, WRENCHES, "DIY") for title in (
        "Testa Combination Spanner Metric", "Testb Combination Spanner Imperial", "Testa 12 Piece Combination Spanner Set", "Testb Adjustable Spanner", "Testc Adjustable Wrench",
        'Testa 1/2" Drive Torque Wrench', 'Testb 3/8" Drive Click Torque B1 Torque Wrench', "Testc Click Torque XP Preset Adjustable Torque Wrench",
        "Testa Stillson Pipe Wrench", "Testb Straight Pipe Wrench", "Testa Strap Wrench", "Testa Heavy Duty Chain Wrench", "Testa Oil Filter Wrench", "Testa Adjustable Basin Wrench",
        "Testa Bar Type Tap Wrench", "Testa 4 Way Car Wheel Nut Lug Wrench",
        'Testa 18v Cordless 3/8" Drive Ratchet Wrench', "Testa Reversible Ratchet Spanner", 'Testa 1/2" Drive Ratchet Handle', 'Testb 1/4" Drive Ratchet Handle',
    )))

    def holds(self, query: str, *words: str, but: tuple[str, ...] = ()) -> None:
        """The whole answer, first page and the rest."""
        with self.subTest(query=query):
            answer = select_provider_products_for_query(query, self.SHOP, shown=24)
            wanted = {product.title for product in self.SHOP if any(word in product.title for word in words) and not any(word in product.title for word in but)}
            self.assertEqual({product.title for product in (*answer.selected_products, *answer.more_products)}, wanted)

    def test_each_is_a_kind_of_its_own(self) -> None:
        for title, kind in (
            ('Testa 1/2" Drive Torque Wrench', "torque_wrench"), ("Testa Safe Torque A 1 Set 20 Piece 1/4\" Drive Torque Wrench Set", "torque_wrench"),
            ('Testa M12 12v Cordless Brushless 3/8" Drive Digital Torque Wrench', "torque_wrench"), ('Testa 6 Piece 1/2" Drive Ratchet and Torque Wrench Set in Module Tray', "torque_wrench"),
            ("Testa 361 Professional Stillson Pipe Wrench", "pipe_wrench"), ("Testa Swedish Pattern S Type Jaw Pipe Wrench 45 Degree Jaw", "pipe_wrench"), ("Testa Strap Wrench", "strap_wrench"),
            ("Testa Ratcheting Oil Filter Wrench", "oil_filter_wrench"), ("Testa 345V Adjustable Basin Wrench", "basin_wrench"), ("Testa Tap Wrench Bar Type", "tap_wrench"),
            ("Testa Chrome Plated 4 Way Wheel Brace", "wheel_wrench"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title), {"spanner", kind})
        # What turns a bolt by its flats stays a spanner alone, whatever else its title names.
        for title in ("Testa Combination Spanner Metric", "Testa Joker Self Setting Insert Spanner for X and XP Click Torque Wrenches", "Testa Extra Long Ring Ratchet Spanner", "Testa Adjustable Wrench"):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title), {"spanner"})

    def test_what_has_a_motor_is_no_spanner(self) -> None:
        for title, kind in (
            ('Testa 12v Cordless Brushless 1/4" Drive Long Ratchet Wrench', "cordless_ratchet"), ('Testa Air Ratchet Wrench 1/2" Drive', "cordless_ratchet"),
            ('Testa 18v Cordless Brushless 1/2" Compact High Torque Wrench', "impact_wrench"), ("Testa 18V-200 18v Cordless Brushless Impact Driver / Wrench", "impact_driver"),
        ):
            with self.subTest(title=title):
                self.assertIn(kind, _kinds(title))
                self.assertNotIn("spanner", _kinds(title))
        for title in ("Testa HT3 Torque Multiplier", "Testa Pro 200 Adjustable Dual Scale Torque Handle 16mm Spigot 40-200Nm", "Testa 40v Max Cordless Brushless Shear Wrench"):
            with self.subTest(title=title):
                self.assertFalse({kind for kind in _kinds(title) if not kind.startswith("__")})

    def test_a_spanner_is_answered_with_spanners(self) -> None:
        for query in ("spanner", "spanners"):
            self.holds(query, "Combination Spanner", "Adjustable Spanner", "Adjustable Wrench", "Ratchet Spanner")
        self.finds(self.SHOP, "adjustable wrench", "Adjustable Spanner", "Adjustable Wrench")
        self.finds(self.SHOP, "ratchet", "Ratchet Handle")

    def test_each_by_its_own_name(self) -> None:
        for query, kind, name in (
            ("torque wrench", "torque_wrench", "Torque Wrench"), ("torque wrenches", "torque_wrench", "Torque Wrench"), ("pipe wrench", "pipe_wrench", "Pipe Wrench"), ("stillsons", "pipe_wrench", "Pipe Wrench"),
            ("strap wrench", "strap_wrench", "Strap Wrench"), ("chain wrench", "strap_wrench", "Chain Wrench"), ("oil filter wrench", "oil_filter_wrench", "Oil Filter Wrench"),
            ("basin wrench", "basin_wrench", "Basin Wrench"), ("tap wrench", "tap_wrench", "Tap Wrench"), ("wheel brace", "wheel_wrench", "Lug Wrench"), ("cordless ratchet", "cordless_ratchet", "Cordless"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
            self.finds(self.SHOP, query, name)

    def test_a_wrench_is_any_of_them(self) -> None:
        for query in ("wrench", "wrenches"):
            self.holds(query, "Wrench", "Spanner", but=("Cordless",))

    def test_the_drive_is_the_torque_wrenchs_fact(self) -> None:
        self.assertEqual(facts_of_title('Testa 1/2" Drive Torque Wrench', "torque_wrench"), ("1/2-inch drive",))
        self.assertIn("torque_wrench", LEADING)
        self.assertNotIn("spanner", LEADING)


class OnAnotherThingsShelfTests(unittest.TestCase):
    def test_a_light_among_the_chairs(self) -> None:
        for shelf in ("Furniture > Chairs", "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"):
            with self.subTest(shelf=shelf):
                kinds = _kinds("Testa LED Arteson 600x600 Backlit Ceiling Panel 28W 3000K TP(a) UGR", shelf, "")
                self.assertIn("lamp", kinds)
                self.assertNotIn("chair", kinds)
        self.assertIn("chair", _kinds("Testa Panel Back Dining Chair", "Furniture > Chairs", ""))

    def test_a_stand_for_a_cars_door_is_no_heat_gun(self) -> None:
        self.assertNotIn("heat_gun", _kinds("Testa MK51 Door, Wing, Bonnet and Bumper Panel Stand", "Hardware > Tools > Heat Guns"))
        self.assertIn("heat_gun", _kinds("Testa 2000w Heat Gun with Stand", "Hardware > Tools > Heat Guns"))

    def test_a_racing_wheel_by_its_makers_name_of_it(self) -> None:
        shelf = "Electronics > Electronics Accessories > Computer Components > Input Devices > Game Controllers"
        for title in ("Testa G29 Driving Force", "Testa R5 Pro Racing Simulator", "Testa VelocityOne Race Wheel and Pedal System with Force Feedback", "Testa FSR V2 Formula Wheel"):
            with self.subTest(title=title):
                self.assertIn("racing_wheel", _kinds(title, shelf, "Game Controllers"))
        self.assertNotIn("racing_wheel", _kinds("Testa Wireless Game Controller Racing Green", shelf, "Game Controllers"))

    def test_what_else_a_shop_files_there(self) -> None:
        puzzles, garden = "Toys & Games > Puzzles > Jigsaw Puzzles", "Furniture > Outdoor Furniture"
        self.assertNotIn("jigsaw_puzzle", _kinds("Testa Weekend of Champions - Night Two (DVD)", puzzles, "Jigsaw Puzzles"))
        self.assertIn("board_game", _kinds("Four In a Row | Connect 4 Game", puzzles, "Jigsaw Puzzles"))
        self.assertIn("jigsaw_puzzle", _kinds("Testa 1000 Piece Jigsaw Puzzle", puzzles, "Jigsaw Puzzles"))
        self.assertNotIn("television", _kinds('Testa interactive whiteboard 165.1 cm (65") 3840 x 2160 pixels', "Electronics > Video > Televisions", "Televisions"))
        self.assertNotIn("garden_furniture", _kinds("4ft PP Garden Storage Deck Box Large Outdoor Grey/Black", garden, "Garden Furniture"))
        self.assertIn("garden_furniture", _kinds("Testa Garden Bench with Garden Storage Box", garden, "Garden Furniture"))


if __name__ == "__main__":
    unittest.main()
