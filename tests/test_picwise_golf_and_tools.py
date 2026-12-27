"""Golf and tools: words that name one thing on their own aisle and another elsewhere ("Golf and tools, 2026-12-27" in
docs/PICWISE_DECISION_CONTRACT.md)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query
from picwise_nlu.product_concepts import broader_concepts, get_product_concepts
from picwise_providers.product_condition import non_new_words_in_text
from picwise_search.general_words import general_search

GOLF = "sporting goods > outdoor recreation > golf"


def kinds(title: str, category: str = f"{GOLF} > golf clubs", product_type: str = "Golf") -> set[str]:
    return {kind for kind in annotate_product_concepts(product_type, category, title) if not kind.startswith("__")}


class AGolfShopsTitlesTests(unittest.TestCase):
    """Titles as Discount Golf Store writes them, 27 December 2026: no kind read 3,090 of its 3,388 products."""

    def test_the_last_of_golfs_nouns_is_the_product(self) -> None:
        for title, kind in (
            ("Callaway Quantum Max Golf Driver - Hand:Right-Loft:10.5*-Flex:Regular", "golf_driver"),
            ("U.S Kids Golf UL39-s DV3 Fairway Driver - Left Hand", "golf_driver"),
            ("Cleveland HALO XL Women's Golf Hy-Wood - Hand:Right", "fairway_wood"),
            ("TaylorMade Qi35 Rescue - Hand:Right-Loft:4H", "golf_hybrid"),
            ("Titleist 620 CB Irons - Steel Shaft - Hand:Right-Set:4-PW (7 Irons)", "golf_irons"),
            ("Cobra Baffler Golf Hybrid Irons - Hand:Right", "golf_irons"),
            ("PING G Le4 Golf Hybrid/Irons Combo Set - Hand:Right", "golf_irons"),
            ("Callaway Opus SP+ Golf Wedge - Hand:Right-Loft:56*", "golf_wedge"),
            ("Odyssey Golf Chipper - Hand:Right", "golf_wedge"),
            ("Odyssey Ai-Dual Jailbird Mini DB 1/2 Ball Golf Putter - Hand:Right-Putter Length:34\"", "putter"),
            ("Wilson 1200 TPX Men's Steel Package Set - Hand:Right-Shaft:1\" Longer + Steel Irons", "golf_set"),
            ("U.S Kids Golf UL48-S 5 Club Stand Bag Set - Grey/Teal - Left Hand", "golf_set"),
            ("Titleist GTS2 Driver & Fairway Wood Golf Combo Set", "golf_set"),
            ("Ben Sayers M8 13 Piece Complete Golf Stand Bag Package Set - Graphite/Steel", "golf_set"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title), {kind, "golf_club"})

    def test_what_is_no_club(self) -> None:
        for title, shelf, kind in (
            ("NEW Titleist Pro V1x Golf Balls - High Numbers", "golf balls", "golf_balls"),
            ("Callaway Supersoft Double Dozen", "golf balls", "golf_balls"),
            ("Titleist Hybrid 14 Golf Stand Bag - Black/White", "golf bags", "golf_bag"),
            ("Callaway Fairway C HD Stand Bag - Black", "golf bags", "golf_bag"),
            ("Mizuno Onboarder", "golf bags", "golf_bag"),
            ("Titleist Players Sack Pack Golf Bag", "golf bags", "bag"),
            ("Powakaddy Twinline 5 Lite Push Cart - Black", "golf bag accessories > golf bag carts", "golf_trolley"),
            ("Longridge Ezeglide Compact + Trolley - Grey/Lime", "golf bag accessories > golf bag carts", "golf_trolley"),
            ("Ben Sayers Electric Trolley -18 Hole Lithium + Free Accessories", "golf bag accessories > golf bag carts", "golf_trolley"),
            ("FootJoy CabrettaSof Men's Golf Glove - Dexterity:Left Hand", "golf gloves", "golf_glove"),
            ("Titleist Jet Black Leather Headcover - Driver", "golf club parts & accessories > golf club headcovers", "golf_headcover"),
            ("Golf Pride Pro Only Cord 88CC Putter - Green", "golf club parts & accessories > golf club grips", "golf_grip"),
            ("Shot Scope H50 GPS Golf Rangefinder", "golf training aids", "golf_rangefinder"),
            ("Swing Caddie SC4 Pro Golf Simulator and Launch Monitor", "golf training aids", "golf_launch_monitor"),
            ("Ben Sayers Travel Cover", "golf bag accessories > golf bag covers & cases", "golf_travel_cover"),
            ("Brand Fusion 15ft Golf Ball Retriever", "golf accessory sets", "golf_ball_retriever"),
            ("Brand Fusion Mixed Bamboo Golf Tees Supersized Bulk Pack 69mm & 47mm", "golf tees", "golf_tees"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, f"{GOLF} > {shelf}"), {kind})

    def test_what_goes_with_golf_is_none_of_it(self) -> None:
        for title in (
            "Clicgear Golf Trolley Steering Knob",
            "Motocaddy Universal Umbrella Holder",
            "Clicgear Golf Bag Rain Cover - Black",
            "Powakaddy Compact Trolley Travel Bag",
            "Mizuno Tour Den Caddy",
            "Blue Tees MagHub - Navy",
            "PowaKaddy ThermaMitts Electric Golf Trolley Mitts",
        ):
            with self.subTest(title=title):
                self.assertFalse({kind for kind in kinds(title, f"{GOLF} > golf bag accessories") if kind.startswith("golf")})

    def test_a_golfers_clothes_are_clothes_and_a_car_is_no_golf(self) -> None:
        self.assertEqual(kinds("Adidas Ultimate365 Golf Polo Shirt - White - Size:M", "apparel & accessories > clothing > shirts & tops"),
                         {"polo_shirt", "shirt"})
        self.assertFalse(kinds("VW Golf Mk7 Boot Mat and Bag", "vehicles & parts > vehicle parts & accessories > golf", "Golf"))
        # Away from golf's aisle the words mean what they mean everywhere.
        self.assertEqual(kinds("Philips Azur Steam Iron 2600W", "home & garden > household appliances > laundry appliances > irons", ""), {"iron"})


class AToolShopsTitlesTests(unittest.TestCase):
    """Titles as My Tool Shed and Tooled Up write them."""

    def test_a_word_on_its_shelf(self) -> None:
        for title, shelf, kind in (
            ("Dormer E473 HSS-E-PM Green Ring Shark Spiral Flute Tap", "taps & dies", "tap_and_die"),
            ("Sealey 32 Piece Tap and Split Die Set Metric", "taps & dies", "tap_and_die"),
            ("Draper PR710D 1/4\" Trimming Router", "routing tools", "wood_router"),
            ("Makita DRT50 18v LXT Cordless Brushless Plunge Router and Trimmer Kit", "routing tools", "wood_router"),
            ("Bahco Hand Half Round File", "tool files", "hand_file"),
            ("Faithfull FSC No.7 Jointer Plane", "planes", "hand_plane"),
            ("Makita KP0800 Planer", "planers", "planer"),
            ("Elora 3/4\" Drive Push Through Ratchet", "socket drivers", "ratchet"),
            ("Draper Expert WPHT1 Waterproof LED Torch", "flashlights & headlamps > flashlights", "torch"),
            ("Bessey UK UniKlamp Clamp", "tool clamps & vises", "clamp"),
            ("Lindstrom 8150 Dia Cutting Nipper Micro Bevel", "cutters > nippers", "wire_cutters"),
            ("Black and Decker KS890ECN Scorpion Saw", "saws > reciprocating saws", "reciprocating_saw"),
            ("Makita 2704N Table Saw 260mm", "saws > table saws", "table_saw"),
            ("Makita UT1400 Paddle Mixer Drill", "handheld power mixers", "paddle_mixer"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, f"hardware > tools > {shelf}", "DIY"), {kind})
        self.assertEqual(
            kinds("Draper Rechargeable LED Headband Torch", "hardware > tools > flashlights & headlamps > headlamps", "DIY"), {"head_torch", "torch"}
        )

    def test_a_department_of_tools_says_no_kind(self) -> None:
        # Every tape measure of the two shops was doubtful: "Hand Tools" was read as a kind PicWise does not know.
        self.assertEqual(
            kinds("Stanley Tylon Pocket Tape Measure", "hardware > tools > measuring tools & sensors > tape measures", "Hand Tools"), {"tape_measure"}
        )
        self.assertEqual(
            kinds("Tecnifibre T-Fight Club 25 Junior Tennis Racket", "sporting goods > athletics > tennis > tennis racquets", "Tennis"), {"tennis_racket"}
        )

    def test_a_kitchens_tap_and_a_networks_router_stay(self) -> None:
        self.assertEqual(kinds("Fixturon Basin Tap", "hardware > plumbing > plumbing fixtures > faucets", ""), {"tap"})
        self.assertEqual(kinds("TP-Link AX1800 Wi-Fi 6 Router", "electronics > networking > bridges & routers > wireless routers", ""), {"router"})


class ASearchTests(unittest.TestCase):
    def reads(self, query: str) -> tuple[str, tuple[str, ...]]:
        reading = understand_product_query(query)
        return reading.concept_id or "", tuple(reading.filters)

    def test_golfs_word_beside_golf_or_its_maker(self) -> None:
        for query, kind, filters in (
            ("golf driver", "golf_driver", ()),
            ("taylormade driver", "golf_driver", ("taylormade",)),
            ("ping g430 irons", "golf_irons", ("ping", "g430")),
            ("cobra hybrid", "golf_hybrid", ("cobra",)),
            ("stiff shaft driver", "golf_driver", ("stiff", "shaft")),
            ("taylormade 3 wood", "fairway_wood", ("taylormade", "3")),
            ("titleist pro v1 balls", "golf_balls", ("titleist", "pro", "v1")),
            ("golf waterproof bag", "golf_bag", ("waterproof",)),
            ("golf stand bag", "golf_bag", ("stand",)),
            ("golf ball retriever", "golf_ball_retriever", ()),
            ("sand wedge", "golf_wedge", ()),
            ("left handed golf clubs", "golf_club", ("left", "handed")),
            ("golf travel bag", "golf_travel_cover", ()),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query), (kind, filters))

    def test_the_same_words_elsewhere(self) -> None:
        for query, kind in (
            ("irons", "iron"),
            ("impact driver", "impact_driver"),
            ("drill driver", "drill"),
            ("led driver", ""),
            ("door wedge", ""),
            ("wilson football", "football"),
            ("ping pong table", "game_table"),
            ("vw golf mk7 mats", ""),
            ("golf shoes", "shoes"),
            ("netgear router", "router"),
            ("bosch router", "wood_router"),
            ("plunge router", "wood_router"),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query)[0], kind)

    def test_ordinary_words_near_a_tools_name(self) -> None:
        for query in ("2026 planner", "harry potter", "range rover", "good vibes", "vince camuto", "ruled notebook", "hardcover notebook", "planet", "mullet"):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query)[0], "")
        self.assertEqual(self.reads("vince camuto perfume")[0], "perfume")
        self.assertNotEqual(self.reads("microwave safe bowl")[0], "safe")
        # A name of two words typed as one is that name, and a plural asks for what the singular asks.
        self.assertEqual(self.reads("pillowcase")[0], "bed_linen")
        self.assertEqual(self.reads("harddisk"), ("storage_drive", ("hdd",)))
        self.assertEqual(self.reads("whisky glasses"), ("glassware", ("whisky",)))
        self.assertEqual(self.reads("dining benches"), self.reads("dining bench"))

    def test_golf_alone_and_golf_clubs_ask_which(self) -> None:
        self.assertIn("golf balls", general_search("golf").searches)
        self.assertEqual(general_search("Golf clubs").searches[0], "golf club set")
        self.assertIsNone(general_search("ladies golf clubs"))


class TheVocabularyTests(unittest.TestCase):
    def test_every_club_is_a_golf_club_and_no_name_is_of_two_kinds(self) -> None:
        for kind in ("golf_driver", "fairway_wood", "golf_hybrid", "golf_irons", "golf_wedge", "putter", "golf_set"):
            self.assertIn("golf_club", broader_concepts(kind))
        owners: dict[str, str] = {}
        for concept in get_product_concepts():
            for name in concept.english:
                self.assertEqual(owners.setdefault(name, concept.concept_id), concept.concept_id, name)

    def test_a_ball_coated_again_is_not_new(self) -> None:
        self.assertTrue(non_new_words_in_text("TaylorMade TP5 'Reload' Refinished Golf Balls - White Dozen"))
        self.assertFalse(non_new_words_in_text("Titleist Pro V1 Golf Balls - Dozen"))


if __name__ == "__main__":
    unittest.main()
