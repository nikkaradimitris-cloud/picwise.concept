"""What the pages of a plain kind are made of (the server's catalogue, 1 January 2027): of the 346 products of the page "Spanners" 76 were torque
wrenches and 67 were for pipes, and it recommended a torque wrench; LED ceiling panels stood among the chairs. Invented makers in the shops' own
forms of title.
"""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from picwise_providers.title_colours import without_the_colours_it_comes_in  # noqa: E402
from picwise_search.live_search_resolver import resolve_live_search  # noqa: E402
from picwise_search.makers_elsewhere import house_of_scents_beside, other_words_of_a_scent, says_of_a_scent  # noqa: E402
from picwise_surface.title_facts import LEADING, facts_of_title  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _text  # noqa: E402
from test_picwise_several_kinds import _row  # noqa: E402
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
        for title, kinds in (
            # A ratchet with a motor is a wrench to its shop too ("makita ratchet wrench"), and no answer to "spanner".
            ('Testa 12v Cordless Brushless 1/4" Drive Long Ratchet Wrench', {"cordless_ratchet", "ratchet", "spanner"}), ('Testa Air Ratchet Wrench 1/2" Drive', {"cordless_ratchet", "ratchet", "spanner"}),
            ("Testa 12v Cordless Ratchet", {"cordless_ratchet", "ratchet", "spanner"}), ('Testa 18v Brushless Cordless 3/8" Ratchet', {"cordless_ratchet", "ratchet", "spanner"}),
            ('Testa 18v Cordless Brushless 1/2" Compact High Torque Wrench', {"impact_wrench"}), ("Testa 18V-200 18v Cordless Brushless Impact Driver / Wrench", {"impact_driver"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title), kinds)
        # A torque wrench without its head.
        self.assertEqual(_kinds("Testa Pro 200 Adjustable Dual Scale Torque Handle 16mm Spigot 40-200Nm"), {"spanner", "torque_wrench"})
        for title in ("Testa HT3 Torque Multiplier", "Testa 40v Max Cordless Brushless Shear Wrench"):
            with self.subTest(title=title):
                self.assertFalse({kind for kind in _kinds(title) if not kind.startswith("__")})

    def test_a_spanner_is_answered_with_spanners(self) -> None:
        for query in ("spanner", "spanners"):
            self.holds(query, "Combination Spanner", "Adjustable Spanner", "Adjustable Wrench", "Ratchet Spanner")
        self.finds(self.SHOP, "adjustable wrench", "Adjustable Spanner", "Adjustable Wrench")
        self.finds(self.SHOP, "ratchet", "Ratchet Handle")

    def test_each_by_its_own_name(self) -> None:
        for query, kind, name in (
            ("torque wrench", "torque_wrench", "Torque Wrench"), ("torque wrenches", "torque_wrench", "Torque Wrench"), ("pipe wrench", "pipe_wrench", "Pipe Wrench"), ("stillsons", "pipe_wrench", "Stillson"),
            ("strap wrench", "strap_wrench", "Strap Wrench"), ("chain wrench", "strap_wrench", "Chain Wrench"), ("oil filter wrench", "oil_filter_wrench", "Oil Filter Wrench"),
            ("basin wrench", "basin_wrench", "Basin Wrench"), ("tap wrench", "tap_wrench", "Tap Wrench"), ("wheel brace", "wheel_wrench", "Lug Wrench"), ("cordless ratchet", "cordless_ratchet", "Cordless"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
            self.finds(self.SHOP, query, name)

    def test_braces_hold_trousers_up(self) -> None:
        shop = _shop((*((title, WRENCHES, "DIY") for title in ("Testa Chrome Plated 4 Way Wheel Brace", "Testb Extending Wheel Wrench")), ("Testa Slim Fit Trousers", "Apparel & Accessories > Clothing > Pants", "Trousers")))
        for query in ("braces", "trouser braces"):
            with self.subTest(query=query):
                self.assertEqual(select_provider_products_for_query(query, shop, shown=12).selected_products, ())
        self.finds(shop, "wheel brace", "Wheel")
        self.assertEqual(understand_product_query("knee braces").concept_id, "joint_support")
        self.assertEqual(_kinds("Testa Mens Navy Y-Back Braces", "Apparel & Accessories > Clothing Accessories > Suspenders", "Braces"), {"trouser_braces"})

    def test_what_it_is_for_changes_no_name(self) -> None:
        for query, kind in (
            ("torque wrench for wheel nuts", "torque_wrench"), ("impact wrench for wheel nuts", "impact_wrench"), ("wheel nut torque wrench", "torque_wrench"), ("wrench for wheel nuts", "wheel_wrench"),
            ("stand for tv", "tv_stand"), ("dining table for garden", "garden_furniture"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_ratchet_with_a_motor_by_its_own_words(self) -> None:
        shop = _shop(tuple((title, WRENCHES, "DIY") for title in (
            "Testa 12v Cordless Ratchet", 'Testb 18v Brushless Cordless 3/8" Ratchet', 'Testc 18v Cordless 3/8" Drive Ratchet Wrench', 'Testa 3/8" Air Ratchet', 'Testd 1/2" Drive Ratchet Handle', "Teste 8 Piece Ratchet Spanner Set",
        )))
        self.finds(shop, "cordless ratchet", "Cordless")
        self.finds(shop, "air ratchet", "Air")
        self.finds(shop, "ratchet", "Handle")
        self.finds(shop, "18v ratchet wrench", "18v")
        self.finds(shop, "spanner", "Spanner")
        # What a hand is kept from is no battery.
        self.assertEqual(_kinds('Testa 1/2" VDE Insulated Ratchet 1000V'), {"ratchet"})
        self.assertEqual(_kinds("Testa 1000V Insulated Ratchet Spanner 13mm"), {"spanner"})

    def test_whose_it_is_ends_no_search(self) -> None:
        shop = _shop((("Testa Full Face Motorcycle Helmet", "Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Safety & Security > Motorcycle Protective Gear > Motorcycle Helmets", "Helmets"),
                      ("Testb Leather Work Gloves", "Apparel & Accessories > Clothing Accessories > Gloves & Mittens", "Gloves")))
        self.finds(shop, "quad helmet", "Helmet")
        self.finds(shop, "lorry gloves", "Gloves")
        others = _shop((
            ("Testa Mountain Bike 27.5in", "Sporting Goods > Outdoor Recreation > Cycling > Bicycles", "Bikes"), ("Testb Round Wall Mirror", "Home & Garden > Decor > Mirrors", "Mirrors"),
            ("Testc Oak Table Lamp", "Home & Garden > Lighting > Lamps", "Lamps"), ("Testd Cement Mixer 120L Electric", "Hardware > Tools > Masonry Tools > Cement Mixers", "Cement mixers"),
        ))
        for query, word in (("lorry mirror", "Mirror"), ("boat mirror", "Mirror"), ("swivel lamp", "Lamp"), ("mountain bike", "Bike")):
            self.finds(others, query, word)
        # Another thing altogether: none of these is shown in its place.
        for query in ("quad bike", "kids quad bike", "cement mixer lorry", "cement mixer truck"):
            self.finds(others, query)
        self.assertEqual(understand_product_query("static bike").concept_id, "exercise_bike")

    def test_a_wrench_is_any_of_them(self) -> None:
        for query in ("wrench", "wrenches"):
            self.holds(query, "Wrench", "Spanner")

    def test_the_drive_is_the_torque_wrenchs_fact(self) -> None:
        self.assertEqual(facts_of_title('Testa 1/2" Drive Torque Wrench', "torque_wrench"), ("1/2-inch drive",))
        self.assertIn("torque_wrench", LEADING)
        self.assertNotIn("spanner", LEADING)


class OnAnotherThingsShelfTests(_Found):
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

    def test_a_computer_without_its_memory(self) -> None:
        shelf = "Electronics > Computers > Desktop Computers"
        self.assertEqual(_kinds("Testa 90AR00M2 PC/workstation barebone Black N150 3.6 GHz", shelf, "PCs"), {"desktop_pc", "barebone_pc"})
        self.assertEqual(_kinds("Testa OptiPlex 7020 Tower Desktop PC - Core i5, 16GB, 512GB SSD", shelf, "PCs"), {"desktop_pc"})
        shop = _shop((("Testa DeskMini B760 Barebone Compact Mini PC", shelf, "PCs"), ("Testb OptiPlex 7020 Tower Desktop PC - Core i5, 16GB, 512GB SSD", shelf, "PCs"), ("Testc Neo Mini PC - Core i5, 16GB, 512GB SSD", shelf, "PCs")))
        for query, words in (("desktop pc", ("OptiPlex", "Neo")), ("mini pc", ("Neo",)), ("barebone pc", ("Barebone",))):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, shop, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, {product.title for product in shop if any(word in product.title for word in words)})

    def test_what_else_a_shop_files_there(self) -> None:
        puzzles, garden = "Toys & Games > Puzzles > Jigsaw Puzzles", "Furniture > Outdoor Furniture"
        self.assertNotIn("jigsaw_puzzle", _kinds("Testa Weekend of Champions - Night Two (DVD)", puzzles, "Jigsaw Puzzles"))
        self.assertIn("board_game", _kinds("Four In a Row | Connect 4 Game", puzzles, "Jigsaw Puzzles"))
        self.assertIn("jigsaw_puzzle", _kinds("Testa 1000 Piece Jigsaw Puzzle", puzzles, "Jigsaw Puzzles"))
        self.assertNotIn("garden_furniture", _kinds("4ft PP Garden Storage Deck Box Large Outdoor Grey/Black", garden, "Garden Furniture"))
        self.assertIn("garden_furniture", _kinds("Testa Garden Bench with Garden Storage Box", garden, "Garden Furniture"))

    def test_a_quads_tyre_is_no_cars(self) -> None:
        shelf = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tyres"
        for title in ("Testa M301 Bighorn 3.0 26x9.00 D14 47M", "Testa C 9209 All Trak ( 25x10.00-12 TL 38J Rear wheel )", "Testa Mud-Terrain T/A KM 3 30x10.00 R14 81M", "Testa K3211 18x8.50 D8 29J"):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title, shelf, "Tyres"), {"quad_tyres"})
        for title in ("Testa Open Country M/T 31x10.50 R15 109P", "Testa MT-764 Bighorn rwl 27x8.50 R14 95Q", "Testa Van CW-25 ( 145 R12C 86/84N )", "Testa EcoContact 6 205/55 R16 91V"):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title, shelf, "Tyres"), {"tyres"})
        # A scooter's, by the wheel it is for.
        self.assertEqual(_kinds("Testa S1 ( 100/90-10 TT/TL 56J Rear wheel, Front wheel )", "Vehicles & Parts", "Tyres"), {"motorcycle_tyres"})
        self.assertEqual(_kinds("Testa SportContact 5 P ( 225/35 ZR19 88Y XL RO2, Rear wheel, with kerbing rib )", shelf, "Tyres"), {"tyres"})
        for title in ("Testa Extra Traction 7.50x16 Land Rover Tyre", "Testb Mud 235/85x16 120S 4x4 Tyre", "Testc Mud Terrain 35x12.50x17 121Q", "Testd Comfort 205/55x16 91V"):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title, shelf, "Tyres"), {"tyres"})
        # A size, a model or a maker of theirs still finds them, when no car's tyre has it.
        shop = _shop(tuple((title, shelf, "Tyres") for title in ("Testa Turf ( 18x8.50-8 4PR TL )", "Testb Roadtour ( 180/55 ZR17 TL (73W) Rear wheel )", "Testc EcoContact 205/55 R16 91V", "Testd Solus 155/65 R14 75T")))
        self.finds(shop, "tyres", "Testc", "Testd")
        self.finds(shop, "18x8.50-8 tyre", "Testa")
        self.finds(shop, "roadtour tyres", "Testb")
        # Never by a word that any tyre is asked for with, nor by a rim whose inches were left out.
        for query in ("front tyres", "rain tyres", "wheels and tyres", "touring tyres", "lorry tyres", "golf tyres", "vw golf tyres"):
            self.finds(shop, query, "Testc", "Testd")
        for query in ("tyres 16", "size 16 tyres", "r16 tyres"):
            self.finds(shop, query, "Testc")
        for query, filters in (("winter tyres 17", ("17inch", "winter")), ("set of 4 tyres", ("set", "4")), ("motorcycle tyres 17", ("17",))):
            with self.subTest(query=query):
                self.assertEqual(sorted(understand_product_query(query).filters), sorted(filters))
        # Nor by what is for a tyre, half of a model's name, or a wheel that is no car's.
        for typed, filters in (
            ("12 volt tyre inflator", ("12v", "inflator")), ("tyre inflator 12 volt", ("12v", "inflator")), ("12 bar tyre pressure gauge", ("12", "bar", "gauge", "pressure")),
            ("tyre repair kit 12 piece", ("12", "kit", "piece", "repair")), ("testa ns-20 tyres", ("20", "ns", "testa")), ("testa mt-21 tyre", ("21", "mt", "testa")),
            ("4.00-18 tyre", ("18", "4.00")), ("25x10-12 tyres", ("12", "25x10")), ("4x4 tyres 16", ("16inch", "4x4")), ("bmx tyre 20", ("20", "bmx")), ("bicycle tyre 20", ("20", "bicycle")), ("pushchair tyre 12", ("12", "pushchair")),
            ("22 reg kia tyres", ("22", "kia", "reg")), ("fiat 500 tyres 16", ("16inch", "500", "fiat")), ("kia 17 tyres", ("17inch", "kia")), ("tyre size 17", ("17inch",)),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(sorted(understand_product_query(typed).filters), sorted(filters))
        self.assertEqual(understand_product_query("quad bike tyres").concept_id, "quad_tyres")
        self.assertEqual(understand_product_query("mud terrain tyres").concept_id, "tyres")

    def test_a_model_only_motorcycles_have(self) -> None:
        shelf = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tyres"
        shop = _shop(tuple((title, shelf, "Tyres") for title in (
            "Testa Turanza ( 205/55 R16 91V )", "Testa Potenza ( 225/45 R17 91Y )", "Testa Road Comfort 5 ( 205/55 R16 91V )",
            "Testa S22 ( 120/70 ZR17 TL 58W M/C, Front wheel )", "Testa BT-46 ( 110/90-18 TL 61V M/C, Rear wheel )", "Testa TKC 80 Twinduro ( 150/70 B17 TL 69Q M/C, Rear wheel )",
            "Testa Road 6 ( 180/55 ZR17 TL 73W M/C, Rear wheel )", "Testa City Grip 2 ( 120/70-12 TL 58S M/C, Front wheel )", "Testa MC20 ( 100/80-10 TL 53L Rear wheel, Front wheel )",
            "Testa Offroad ( 200x50 TT, Scooter )",
        )))
        for query, word in (
            ("s22 tyres", "S22"), ("bt-46 tyres", "BT-46"), ("tkc 80 tyres", "TKC 80"), ("road 6 tyres", "Road 6"), ("city grip tyres", "City Grip"), ("200x50 tyre", "200x50"),
            ("tyres 10 inch", "MC20"),
        ):
            self.finds(shop, query, word)
        # Ordinary words that stand in such a title, but not together.
        for query in ("front tyres", "city tyres", "track day tyres", "front wheel tyres"):
            self.finds(shop, query, "Turanza", "Potenza", "Comfort")
        self.finds(shop, "road tyres", "Comfort")
        # Who makes no car, and what no car does.
        for query in ("yamaha tyres", "ducati tyres", "harley davidson tyres", "motocross tyres", "trials tyres", "moped tyres"):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, shop, shown=12)
                self.assertEqual({product.title for product in (*answer.selected_products, *answer.more_products)}, {product.title for product in shop[3:]})
        for query, kind in (("honda tyres", "tyres"), ("triumph tyres", "tyres"), ("yamaha quad tyres", "quad_tyres")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


class WhatIsSaidOfARoomTests(_Found):
    def test_a_chaise_is_lain_on(self) -> None:
        shop = _shop(tuple((title, "Furniture > Chairs", "Chairs") for title in (
            "Testa Corduroy Chaise Lounge with Natural Wooden Frame", "Testa Grey Velvet Left Arm Chaise Longue", "Testa Velvet Accent Chair", "Testa Oak Chair", "Testb Linen Armchair",
        )))
        self.finds(shop, "chair", "Accent Chair", "Oak Chair", "Armchair")
        self.finds(shop, "chaise longue", "Chaise")
        self.assertIn("chaise_longue", _kinds("Luxury Bespoke Chaise", "Furniture > Chairs > Chaises", ""))
        self.finds(shop, "chaise lounge", "Chaise")
        for query, words in (("blue chaise longue", ("Navy",)), ("grey chaise longue", ("Charcoal", "Grey")), ("fabric chaise longue", ("Velvet", "Linen", "Boucle"))):
            self.finds(_shop(tuple((title, "Furniture > Chairs", "Chairs") for title in (
                "Testa Navy Velvet Chaise Longue", "Testb Charcoal Boucle Chaise Longue", "Testc Grey Linen Chaise Longue", "Testd Black Faux Leather Chaise Longue",
            ))), query, *words)
        self.assertEqual(_kinds("L-Shaped Sofa and Chaise Lounge Set with Wooden Legs - Blue", "Furniture > Furniture Sets > Living Room Furniture Sets", ""), {"sofa"})

    def test_a_cabinet_among_the_sideboards(self) -> None:
        shelf = "Furniture > Cabinets & Storage > Buffets & Sideboards"
        self.assertIn("storage_cabinet", _kinds("Testa Grey and Champagne Finish 2 Door Tall Cabinet", shelf, "Sideboards"))
        self.assertIn("display_cabinet", _kinds("Testa Stone Finish Cabinet with Glazed Doors", shelf, "Sideboards"))
        for title in ("Testa 3 Door 3 Drawer Sideboard Black Storage Cabinet Living Room", "Testa Black Mango Wood 1 Door and 4 Drawer Cabinet"):
            with self.subTest(title=title):
                self.assertIn("sideboard", _kinds(title, shelf, "Sideboards"))

    def test_a_corner_to_read_in_is_no_lamp_to_read_by(self) -> None:
        shop = _shop(tuple((title, "Home & Garden > Lighting > Lamps", "Lighting") for title in (
            "Testa Woven Rattan Pendant Light for Dining Room, Reading Corner & Bedroom", "Testa Brass Reading Lamp", "Testa LED Reading Light Black", "Testa Floor Lamp with Reading Arm",
        )))
        self.finds(shop, "reading lamp", "Reading Lamp", "Reading Light", "Reading Arm")

    def test_a_mattress_for_a_caravan_or_cut_to_a_shape(self) -> None:
        shop = _shop(tuple((title, "Furniture > Beds & Accessories > Mattresses", "Mattresses") for title in (
            'Cut Out Gradual Curve Corner - Any Size up to Super King | 6FT (183cm) Wide / 10 - 7" Reflex Foam', "Testa Caravan, Boat & Motorhome Memory Foam Mattress - 2ft / 5ft",
            "Standard Rectangle Truck Mattress with Black Hard Wearing Cover - Any Size up to 75cm Wide", "Testa Memory Foam Mattress - 6ft Super King Mattress (180cm by 200cm)",
            "Testb Reflex Foam Mattress - 4ft6 Double Mattress (135cm x 190cm)",
        )))
        self.finds(shop, "mattress", "Testa Memory", "Testb")
        self.finds(shop, "super king mattress", "Testa Memory")
        self.finds(shop, "memory foam mattress", "Testa Memory")
        self.finds(shop, "caravan mattress", "Caravan")
        self.finds(shop, "truck mattress", "Truck")
        self.finds(shop, "lorry mattress", "Truck")
        for title, kind in (
            ("Testa Kids Fire Truck Bed Mattress Single 90 x 190cm", "mattress"), ("Testb Bunk Bed Mattress Single 3ft - Ideal for Bunks, Caravans and Guest Beds", "mattress"),
            ("Testa Caravan Mattress Topper 4ft Memory Foam", "mattress_topper"),
            ("Testa Static Caravan Mattress Topper 2ft6", "mattress_topper"), ("Testa Motorhome Mattress Topper", "mattress_topper"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(title, "Furniture > Beds & Accessories > Mattresses", ""), {kind})

    def test_a_mattress_is_a_beds(self) -> None:
        shop = _shop(tuple((title, "Furniture > Beds & Accessories > Mattresses", "") for title in (
            "Testa Memory Foam Mattress - 4ft6 Double", "Testb Reflex Foam Double Mattress (135cm x 190cm)", "Testc Starlight Beds Sprung Mattress - Double", "Testd Pocket Mattress - Single 3ft",
            "Testa Cot Bed Mattress 140 x 70cm", "Testb Folding Sofa Bed Mattress",
        )))
        self.finds(shop, "double bed mattress", "Double")
        self.finds(shop, "single bed mattress", "Single")
        self.finds(shop, "cot bed mattress", "Cot")
        self.finds(shop, "sofa bed mattress", "Sofa")
        for typed, filters in (("bed mattress", ()), ("king size bed mattress", ("king", "size")), ("bunk bed mattress", ("bunk",)), ("4ft6 bed mattress", ("4ft6",)), ("cot bed mattress", ("bed", "cot"))):
            with self.subTest(typed=typed):
                self.assertEqual(tuple(sorted(understand_product_query(typed).filters)), filters)
        self.assertEqual(understand_product_query("double bed with mattress").concept_id, "bed")


class AMakersLongerNameTests(unittest.TestCase):
    """One word of a maker's name of several words, which says nothing of what the search asks for."""

    def not_matched(self, query: str, shop: tuple, *words: str) -> None:
        with self.subTest(query=query):
            self.assertEqual(select_provider_products_for_query(query, shop, shown=12).unmatched_query_terms, words)

    def test_what_stands_at_home_anyway(self) -> None:
        lights = tuple(replace(product, brand=maker) for product, maker in zip(
            _shop(tuple((title, "Home & Garden > Lighting > Lighting Fixtures", "Lighting") for title in ("Testa Brass Pendant Light", "Testb Glass Pendant Light", "Testc Home Office Pendant Light"))),
            ("Living and Testome", "Testb", "Testc"),
        ))
        answer = select_provider_products_for_query("home lights", lights, shown=12)
        self.assertEqual((answer.total_count, answer.unmatched_query_terms), (3, ()))
        # Beside another wish it may be of a name; and of what may have it printed it is the word printed.
        speakers = _shop(tuple((title, "Electronics > Audio > Audio Components > Speakers", "Smart Speakers") for title in ("Testle Nest Smart Speaker", "Testle Home Smart Speaker")))
        self.assertEqual([product.title for product in select_provider_products_for_query("testle home smart speaker", speakers, shown=12).selected_products], ["Testle Home Smart Speaker"])
        mugs = _shop(tuple((title, "Home & Garden > Kitchen & Dining > Tableware > Drinkware > Mugs", "Mugs") for title in ("Testa Striped Mug", "Testb Home Mug")))
        self.assertEqual([product.title for product in select_provider_products_for_query("home mug", mugs, shown=12).selected_products], ["Testb Home Mug"])
        # A club's "home shirt" is one of two; with no club's shirt in stock no other shirt is one.
        self.assertIn("home", understand_product_query("liverpool home shirt").filters)
        shirts = _shop((("Testa Liverpool Away Shirt 2026", "Apparel & Accessories > Clothing > Shirts & Tops", "Shirts"), ("Testa Liverpool Home Shirt 2026", "Apparel & Accessories > Clothing > Shirts & Tops", "Shirts")))
        self.assertEqual([product.title for product in select_provider_products_for_query("liverpool home shirt", shirts, shown=12).selected_products], ["Testa Liverpool Home Shirt 2026"])
        golf = _shop((("Testb Festive Print Shirt", "Apparel & Accessories > Clothing > Shirts & Tops", "Shirts"), ("Testc Golf Shirt Navy", "Apparel & Accessories > Clothing > Shirts & Tops", "Shirts")))
        self.assertEqual(select_provider_products_for_query("liverpool home shirt", golf, shown=12).selected_products, ())

    def test_a_word_that_describes(self) -> None:
        tops = tuple(replace(product, brand=maker) for product, maker in zip(
            _shop(tuple((title, "Apparel & Accessories > Clothing > Shirts & Tops", "Womens > Tops") for title in ("Sleeveless Top Navy 10", "Ribbed Top White 12", "Cropped Top Black 8", "Halter Top Red 10"))),
            ("Basic Testure Mode", "Long Tall Testy", "Testa", "Testb"),
        ))
        self.not_matched("basic tops", tops, "basic")
        self.not_matched("basic testure mode tops", tops)
        self.not_matched("testa tops", tops)
        # Of other words a maker's name speaks as the title does: its tops are for who is tall.
        answer = select_provider_products_for_query("tall tops", tops, shown=12)
        self.assertEqual(([product.title for product in answer.selected_products], answer.unmatched_query_terms), (["Ribbed Top White 12"], ()))


class SomebodysScentTests(_FeedMixin, unittest.TestCase):
    """A scent's house is known by its whole name: "john galliano perfume" was answered with another house whose name begins with the first word."""

    def setUp(self) -> None:
        scent = "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne"
        self._serve([
            {**_row(600 + 10 * place + turn, f"{maker} {name} No {turn} Eau de Parfum {size}ml", "Perfume", 20 + 7 * place + turn), "brand": maker, "category": scent}
            for place, (maker, name) in enumerate((
                ("John Testavo", "Artisan"), ("Taylor of Testdon", "Chantilly"), ("Yves Testaint Laurent", "Libre"), ("Jeanne Testhes", "Boum"), ("Lanvin", "Jeanne"),
                ("Testa", "Eclat"), ("Beckham", "Instinct"), ("Jean Paul Testier", "Le Beau"), ("Paul Smith", "Woman"), ("Emporio Armani", "Diamonds"),
                ("Giorgio Armani", "Si"),
            ))
            # Of two houses two bottles, and none of 100 ml: the nearest of a maker knows only those with three products.
            for turn, size in enumerate((30, 50, 100) if maker not in {"Paul Smith", "Giorgio Armani"} else (30, 50))
        ])

    def found(self, query: str, **limits: float) -> tuple[set[str], tuple[str, ...]]:
        answer = resolve_live_search(query, shown=40, **limits)
        self.assertEqual(answer.raw_query, query)
        return {str(product["brand"]) for product in (*answer.provider_feed_selected_products, *answer.provider_feed_more_products)}, answer.provider_feed_unmatched_query_terms

    def test_the_whole_name_is_whose_it_is(self) -> None:
        # Two of them the site's list of houses knows, one the list of people, and one begins with no house's first word.
        for query, name in (
            ("john galliano perfume", "john galliano"), ("taylor swift perfume", "taylor swift"), ("sean john perfume", "sean john"), ("anne klein perfume", "anne klein"),
            ("john galiano perfume", "john galiano"), ("John Galliano\u2019s perfume", "john galliano\u2019s"), ("yves-rocher perfume", "yves-rocher"),
            ("yves rocher after shave", "yves rocher"), ("taylor swift, perfume", "taylor swift"), ("jean louis scherrer perfume", "jean louis scherrer"),
        ):
            with self.subTest(query=query):
                makers, left_out = self.found(query)
                # Every house there is, or, of an aftershave, every one but Paul Smith's "Woman".
                self.assertEqual((len(makers), left_out[:1]), (10 if "after" in query else 11, (name,)))

    def test_its_own_whatever_else_is_asked(self) -> None:
        # Both words are said of Lanvin's Jeanne, and the house is Lanvin.
        self.assertEqual(self.found("jeanne lanvin perfume"), ({"Lanvin"}, ()))
        for query in ("jeanne lanvin perfume for women", "jeanne lanvin perfume 75ml", "jeanne lanvin rumeur perfume"):
            with self.subTest(query=query):
                makers, left_out = self.found(query)
                self.assertEqual(makers, {"Lanvin"})
                self.assertFalse({"jeanne", "lanvin"}.intersection(left_out))
        # Of a house in the shops, what none of its own says is noted, a gift set and a size among them.
        for query, left_out in (
            ("paul smith aftershave", ("aftershave",)), ("paul smith after shave 100ml", ("aftershave", "100ml")), ("paul smith body mist", ("body", "mist")),
            ("paul smith aftershave 100 ml", ("aftershave", "100ml")), ("paul smith perfume for women 30ml", ()), ("paul smith perfume 50ml rose", ("rose",)), ("paul smith eau de parfum", ()), ("paul smith perfume sample", ("sample",)), ("paul smith perfume gift set", ("gift", "set")),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.found(query), ({"Paul Smith"}, left_out))
        self.assertEqual(resolve_live_search("paul smith perfume 50ml rose", shown=40).provider_feed_selected_count, 1)
        # Of one the shops have nothing of, and nothing of what is asked beside it: the scents there are.
        makers, left_out = self.found("taylor swift perfume sample")
        self.assertEqual((len(makers), left_out), (11, ("taylor swift", "sample")))
        # One house with more than one name.
        self.assertEqual(self.found("giorgio armani diamonds perfume")[0], {"Emporio Armani"})
        self.assertEqual(self.found("giorgio armani diamonds sparkling perfume 100ml")[0], {"Emporio Armani"})
        # A house the shops name more shortly.
        self.assertEqual(self.found("victoria beckham perfume")[0], {"Beckham"})
        self.assertEqual(self.found("pierre balmain perfume")[1], ("pierre balmain",))
        # Nothing of it at this price is not that the shops have none of it.
        for limits in ({"max_price": 5}, {"min_price": 30, "max_price": 40}):
            self.assertNotIn("jeanne lanvin", self.found("jeanne lanvin rumeur perfume", **limits)[1], limits)

    def test_every_other_search_is_read_as_before(self) -> None:
        # A house by a part of its name, by its first word with a scent we do not have, or with a slip (an independent reader's, 2 January 2027).
        for query, maker in (("yves laurent perfume", "Yves Testaint Laurent"), ("john testavo perfume", "John Testavo"), ("taylor perfume", "Taylor of Testdon")):
            with self.subTest(query=query):
                self.assertEqual(self.found(query), ({maker}, ()))
        for query, left_out in (("john fever perfume", ("fever",)), ("taylor of testdom perfume", ())):
            with self.subTest(query=query):
                self.assertEqual(self.found(query)[1], left_out)

    def test_the_name_in_a_search(self) -> None:
        # Of what is no scent it says nothing new: Michael Jordan's trainers are Nike's Jordans.
        for query in ("michael jordan trainers", "kate spade bag", "perfume", "taylor perfume", "john galliano", ""):
            self.assertIsNone(house_of_scents_beside(query), query)
        house = house_of_scents_beside("Michael Jordan aftershave for men")
        self.assertEqual((house.typed, house.rest, house.shown), ("Michael Jordan", "aftershave for men", "Michael Jordan"))
        house = house_of_scents_beside("perfume by pierre balmain 50ml")
        self.assertEqual((house.typed, house.rest, house.shown), ("pierre balmain", "perfume by 50ml", "Balmain"))
        # "Fragrance free" asks for no fragrance, and a soap by its scent is a soap.
        for query in ("elizabeth arden fragrance free moisturiser", "molton brown fragrance-free hand wash"):
            self.assertIsNone(house_of_scents_beside(query), query)
        self.assertNotIn("Giorgio Armani", self.found("giorgio armani scent candle")[0])
        self.assertEqual(other_words_of_a_scent("eau de parfum for women 100 ml and after shave"), ["women", "100ml", "aftershave"])
        for title, word, said in (("Paul Smith Woman Eau de Parfum 30ml", "women", True), ("Kenneth Cole Black For Men", "aftershave", True), ("Paul Smith Woman", "aftershave", False), ("Cole Mankind", "men", False)):
            self.assertEqual(says_of_a_scent(title, word), said, (title, word))
        # The longest name first, and a slip in a long word alone ("anna sue" is not Anna Sui).
        self.assertEqual(house_of_scents_beside("giorgio beverly hills perfume").shown, "Giorgio Beverly Hills")
        self.assertIsNone(house_of_scents_beside("anna sue perfume"))


class AGuessIsNoAnswerTests(_FeedMixin, unittest.TestCase):
    """A thing PicWise knows no kind of, whose last word alone is found: nothing, as for "dog collars" and "pencil case", whether or not the older
    list of things knows its words (2 January 2027)."""

    def test_the_words_of_a_known_thing_do_not_make_a_guess_an_answer(self) -> None:
        self._serve([
            {**_row(400 + i, title, "Sanding Pads", 5 + i), "category": "Hardware > Hardware Accessories"}
            for i, title in enumerate(("Testa Hand Double Sided Sanding Pad", "Testb Hand Sanding Pad", "Testa Hand Sanding Pad Large", "Testd Sanding Pad 115mm", "Testc Brake Pad Thickness Gauge"))
        ])
        found = resolve_live_search("heating pads")
        self.assertEqual((found.provider_feed_selection_status, tuple(found.provider_feed_selected_products), found.provider_feed_unmatched_query_terms), ("selected", (), ("heating",)))
        self.assertIn("No products found", _text(_call("/search", {"q": "heating pads"})))
        # Every word carried, they are the answer.
        self.assertEqual(len(resolve_live_search("sanding pads").provider_feed_selected_products), 4)


class WhatColourItIsTests(_Found):
    def test_the_white_of_a_light(self) -> None:
        shop = _shop(tuple((title, "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures", "Lighting") for title in (
            "Testa Bude LED Downlight 12W Cool White in Black Outdoor", "Testb LED Downlight 12W Warm White in White", "Testc Downlight White GU10", "Testd LED Downlight 6W Warm White with Opal Glass in Chrome",
        )))
        self.finds(shop, "white downlight", "Testb", "Testc")
        self.finds(shop, "black downlight", "Testa")
        # A strip has no other white than its light's, and a shade may be a soft one.
        strips = _shop(tuple((title, "Home & Garden > Lighting > Lighting Fixtures", "") for title in ("Testa LED Strip Light Cool White 5m 12V", "Testb LED Strip Light Warm White 5m 12V", "Testc RGB LED Strip Light 5m")))
        self.finds(strips, "white led strip lights", "White")
        lamps = _shop(tuple((title, "Home & Garden > Lighting > Lamps", "Lighting") for title in ("Testa Soft White Ceramic Table Lamp", "Testb Natural White Linen Table Lamp", "Testc Black Metal Table Lamp")))
        self.finds(lamps, "white table lamp", "White")
        # Said in the search, it is the light's.
        self.finds(shop, "warm white downlight", "Testb", "Testd")

    def test_the_one_of_the_colours_it_comes_in(self) -> None:
        shop = _shop(tuple((title, "Furniture > Sofas", "Sofas") for title in (
            "Testa Naples 3 Seater Sofa \u2013 Mocha, Grey & Beige Living Room Seating - Grey", "Testa Naples 3 Seater Sofa \u2013 Mocha, Grey & Beige Living Room Seating - Beige",
            "Testa Montana Sofa \u2013 Beige & Grey Left & Right Hand Living Room Seating - Beige / Left Hand Corner", "Testb Grey and Beige Patchwork Sofa",
        )))
        self.finds(shop, "grey sofa", "Seating - Grey", "Patchwork")
        self.finds(shop, "beige sofa", "Seating - Beige", "Patchwork")
        for title, left in (
            ("naples sofa \u2013 mocha, grey & beige living room seating - grey", "naples sofa \u2013 living room seating - grey"),
            ("moscow sofabed \u2013 dark teal, sage green, beige & grey sofa - dark teal / left hand", "moscow sofabed \u2013 sofa - dark teal / left hand"),
            # Of two colours at once, or of none at its end: as it is.
            ("grey and beige patchwork sofa", None), ("trainers - core black / cloud white - 8", None), ("black & white striped top - 12", None), ("oak & black table - 2 seater", None),
            ("black & white checked rug 120x170cm - black", None), ("navy & gold velvet dining chair - gold legs", None), ("sofa \u2013 grey & beige fabric - gold legs", None),
            ("rug \u2013 red and white - blue", None), ("checked rug - black & white - black", None),
            ("gaming desk - black, white - black", "gaming desk - - black"),
        ):
            with self.subTest(title=title):
                self.assertEqual(without_the_colours_it_comes_in(title), title if left is None else left)

    def test_an_emerald_cut_of_another_stone(self) -> None:
        shop = _shop(tuple((title, "Apparel & Accessories > Jewelry > Bracelets", "Bracelets") for title in (
            "Emerald Lab-Grown Blue Sapphire Bezel-Set Line Bracelet In Gold", "Green Emerald & Diamond Tennis Bracelet 9K Gold", "Emerald Diamond Halo Bracelet", "Emerald Natural Sky Blue Topaz Line Bracelet In Gold",
        )))
        self.finds(shop, "emerald bracelet", "Green Emerald", "Emerald Diamond")
        self.finds(shop, "sapphire bracelet", "Sapphire")


if __name__ == "__main__":
    unittest.main()
