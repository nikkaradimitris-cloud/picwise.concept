"""A shelf of the product's own category naming a kind the lexicon keeps apart; hiking shoes; kinds a name of another hid.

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


class KindsANameOfAnotherHidTests(unittest.TestCase):
    """The quality meter's week to 13/12 (run 49181101945, 307 wrong cards of 2,236): rice and slow cookers
    among "cooker" (Geepas), bench and die grinders among "angle grinder" (Tooled Up), cafetieres among
    "coffee machine" (InStock UK), basketballs among "football" (Workout For Less, whose name the lexicon
    gave the footballs). Each product named whole is its own kind, not the one its last word names."""

    def test_each_product_is_its_own_kind(self) -> None:
        kitchen = "Home & Garden > Kitchen & Dining > Kitchen Appliances"
        tools = "Hardware > Tools > Grinders"
        for category, title, kind in (
            (kitchen + " > Food Cookers & Steamers > Rice Cookers", "0.6L White Non-Stick Electric Rice Cooker With Cup", "rice_cooker"),
            (kitchen, "3.5L Black and Gold Matte Slow Cooker With 3 Heat Settings", "slow_cooker"),
            (kitchen + " > Coffee Makers & Espresso Machines", "Akeala Matte Black Finish Cafetiere 350ml", "cafetiere"),
            (tools, "Draper SFAG Storm Force Straight Air Die Grinder", "die_grinder"),
            (tools, "Einhell TC-BG 150 Bench Grinder 150mm", "bench_grinder"),
            ("Sporting Goods > Athletics > Basketball > Basketballs", "Molten BG1600 Indoor & Outdoor Basketball", "basketball"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {kind})

    def test_the_kinds_they_were_taken_for_keep_theirs(self) -> None:
        self.assertEqual(_kinds("", "Hardware > Tools > Grinders", "Fixturon GA4530R 115mm Angle Grinder"), {"angle_grinder"})
        self.assertEqual(_kinds("", "Hardware > Tools > Grinders", "Fixturon 115mm Grinder"), {"angle_grinder"})
        self.assertEqual(_kinds("", "Sporting Goods > Athletics > Soccer > Soccer Balls", "Fixturon Delta Football Size 5"),
                         {"football"})
        self.assertEqual(
            _kinds("", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Coffee Makers & Espresso Machines",
                   "Fixturon Magnifica Bean to Cup Coffee Machine"), {"coffee_machine"})

    def test_a_cookers_shelf_naming_rice_cookers_decides(self) -> None:
        self.assertEqual(_kinds("Cookers", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Rice Cookers", "Fixturon RC-10"),
                         {"rice_cooker"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("rice cooker", "rice_cooker"), ("slow cooker", "slow_cooker"), ("cooker", "cooker"),
                            ("pressure cooker", "pressure_cooker"), ("cafetiere", "cafetiere"), ("french press", "cafetiere"),
                            ("coffee machine", "coffee_machine"), ("bench grinder", "bench_grinder"),
                            ("die grinder", "die_grinder"), ("angle grinder", "angle_grinder"), ("grinder", "angle_grinder"),
                            ("basketball", "basketball"), ("football", "football")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


class NetworkKindsTheLexiconLackedTests(unittest.TestCase):
    """The meter's cards of "router" (13/12): GamingKit's network transceiver modules and a mobile hotspot,
    filed by the shop under Google's routers and modems. Each is its own kind; the routers keep theirs; a
    radio's "transceiver" names no network module. (The console and serial servers among "server" stay
    servers: the owner took "Console Servers" as servers, 2026-10-26, `test_picwise_kinds_from_the_shops_types`.)"""

    ROUTERS = "Electronics > Networking > Bridges & Routers > Wireless Routers"

    def test_each_is_its_own_kind(self) -> None:
        for product_type, category, title, kind in (
            ("Default Category/Networking/Transceiver Modules", "Electronics > Networking > Bridges & Routers",
             "Lanview MO-GLC-FE-100FX network transceiver module Fiber optic 155 Mbi", "transceiver_module"),
            ("Default Category/Networking/Transceiver Modules", self.ROUTERS,
             "PLANET MGB-SX2 network transceiver module Fiber optic 1000 Mbit/s SFP", "transceiver_module"),
            ("Default Category/Networking/Wireless Networking/Cellular Network Devices", "Electronics > Networking > Modems",
             "D-Link 4G LTE AX300 Wi-Fi 6 Mobile Hotspot", "mobile_hotspot"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {kind})

    def test_the_routers_and_the_servers_keep_theirs(self) -> None:
        self.assertEqual(_kinds("Default Category/Networking/Networking/Network Service Equipment/wireless routers",
                                self.ROUTERS, "Fixturon TD-W9960 wireless router Single-band (2.4 GHz) White"), {"router"})
        self.assertEqual(_kinds("", "Electronics > Computers > Servers", "Fixturon PowerEdge T150 Tower Server Xeon"), {"server"})
        self.assertEqual(_kinds("", "Electronics > Computers > Servers", "Fixturon SN3001 console server RS-232"), {"server"})

    def test_a_radio_transceiver_is_no_network_module(self) -> None:
        self.assertNotIn("transceiver_module", _kinds("", "Electronics > Communications > Radios", "Fixturon FT-891 HF Transceiver"))

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("router", "router"), ("transceiver", "transceiver_module"), ("sfp module", "transceiver_module"),
                            ("mobile hotspot", "mobile_hotspot"), ("mifi", "mobile_hotspot"), ("server", "server"),
                            ("rack server", "server"), ("console server", "server")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)



class NetworkBridgesTests(unittest.TestCase):
    """The meter's card of "router" (the 7 days to 20/12): GamingKit's "Ubiquiti UISP Wave Pico Network bridge",
    filed on Google's bare "Bridges & Routers": its title's "Network bridge" named no kind, so the shelf's word
    "Routers" made it a router (and so Axis's C8110 bridge); the shop's other bridges, on Google's "Network
    Bridges", had no kind. A network bridge is its own kind; the routers on the same shelf keep theirs; a
    "bridge/repeater" that names itself a network repeater is no bridge."""

    BRIDGES_AND_ROUTERS = "Electronics > Networking > Bridges & Routers"
    TYPE = "Default Category/Networking/Bridges &amp; Repeaters"

    def test_each_bridge_is_a_network_bridge(self) -> None:
        for product_type, category, title in (
            (self.TYPE, self.BRIDGES_AND_ROUTERS, "Ubiquiti UISP Wave Pico Network bridge 800 Mbit/s White"),
            (self.TYPE, self.BRIDGES_AND_ROUTERS, "Axis C8110 Network bridge Black"),
            (self.TYPE, self.BRIDGES_AND_ROUTERS + " > Network Bridges", "Ubiquiti LiteBeam AC Network bridge 450 Mbit/s White"),
            (self.TYPE, "Electronics > Networking", "TP-Link Beam Bridge 5 UR KIT Network bridge 867 Mbit/s White"),
            ("", self.BRIDGES_AND_ROUTERS + " > Network Bridges", "TP-Link Omada 5GHz 867Mbps Indoor/Outdoor Wireless Bridge"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {"network_bridge"})

    def test_the_routers_on_the_same_shelf_keep_theirs(self) -> None:
        self.assertEqual(_kinds("", self.BRIDGES_AND_ROUTERS, "Fixturon 888EA wired router Fast Ethernet Black"), {"router"})
        self.assertEqual(_kinds("Default Category/Networking/Networking/Network Service Equipment/wireless routers",
                                self.BRIDGES_AND_ROUTERS + " > Wireless Routers",
                                "Fixturon TD-W9960 wireless router Single-band (2.4 GHz) White"), {"router"})

    def test_a_network_repeater_is_no_bridge(self) -> None:
        self.assertNotIn("network_bridge", _kinds(self.TYPE, "Electronics > Networking > Repeaters & Transceivers",
                                                  "Mikrotik GPER bridge/repeater Network repeater Black"))

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("network bridge", "network_bridge"), ("wireless bridge", "network_bridge"),
                            ("network bridges", "network_bridge"), ("router", "router"), ("network switch", "network_switch")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertIsNone(understand_product_query("bridge").concept_id)


class SandwichToastersTests(unittest.TestCase):
    """The quality meter's day of 22/12, the package's first (run 51194297733): Geepas's "750W 2-Slice
    Toastie Maker Non-Stick Sandwich Toaster" among the first cards of "toaster", judged another
    appliance. The lexicon named "sandwich maker" and "sandwich toaster" as toasters (and «τοστιέρα»,
    which is the sandwich toaster, as «φρυγανιέρα»), though Google's taxonomy keeps "Sandwich Makers"
    and "Toasters" apart under "Toasters & Grills". A sandwich toaster is a kind of its own, as the
    rice cookers of 14/12 are; its shelf names it; the toasters keep theirs."""

    APPLIANCES = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Toasters & Grills"

    def test_each_sandwich_toaster_is_its_own_kind(self) -> None:
        for product_type, category, title in (
            ("", self.APPLIANCES + " > Sandwich Makers", "750W 2-Slice Toastie Maker Non-Stick Sandwich Toaster"),
            # Filed by its shop on the toasters' shelf: its own name still says what it is.
            ("", self.APPLIANCES + " > Toasters", "750W 2-Slice Toastie Maker Non-Stick Sandwich Toaster"),
            ("", self.APPLIANCES + " > Sandwich Makers", "Fixturon Deep Fill Sandwich Maker"),
            ("", self.APPLIANCES + " > Sandwich Makers", "Fixturon Ultracompact Sandwich Press"),
            ("", self.APPLIANCES + " > Sandwich Makers", "Fixturon Panini Press"),
            # The shelf names the kind when the title names none.
            ("", self.APPLIANCES + " > Sandwich Makers", "Fixturon VST041"),
            ("Sandwich Makers", "", "Fixturon VST041"),
        ):
            with self.subTest(title=title, category=category):
                self.assertEqual(_kinds(product_type, category, title), {"sandwich_toaster"})

    def test_the_toasters_keep_theirs(self) -> None:
        for category, title in (
            (self.APPLIANCES + " > Toasters", "Geepas 2 Slice Bread Toaster 750W"),
            (self.APPLIANCES, "Fixturon Inspire 4 Slice Toaster Black"),
            (self.APPLIANCES + " > Toasters", "Fixturon Toaster with sandwich cage"),
            (self.APPLIANCES + " > Toasters", "Fixturon Express"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"toaster"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("toaster", "toaster"), ("toasters", "toaster"), ("4 slice toaster", "toaster"),
                            ("sandwich toaster", "sandwich_toaster"), ("sandwich maker", "sandwich_toaster"),
                            ("toastie maker", "sandwich_toaster"), ("sandwich press", "sandwich_toaster"),
                            ("panini press", "sandwich_toaster"), ("citrus press", "juicer")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_no_broader_kind_joins_them(self) -> None:
        # Kept apart as the rice cookers are: a search for a toaster is never answered with them.
        self.assertNotIn("toaster", broader_concepts("sandwich_toaster"))
        self.assertNotIn("sandwich_toaster", broader_concepts("toaster"))


class NumericKeypadsAndSignageTests(unittest.TestCase):
    """The quality meter's day of 22/12 (run 51194297733): Back to the Office's "Genius ... NumPad 1000
    2.4GHz Wireless Numeric Keypad" among the first cards of "keyboard" (its shop's own shelf and type
    "Keyboards"), and GamingKit's "Hikvision DS-D6022FN-B Signage Display Digital signage flat panel"
    among those of "tv" (its shop files its signage panels on Google's "Televisions" or "Computer
    Monitors", typed "Monitor & TV's/Public Displays"). Google's taxonomy keeps "Numeric Keypads" apart
    from "Keyboards", and "Digital Signs" (Business & Industrial > Signage) apart from televisions; the
    lexicon had neither kind, so their titles named nothing and their shelves decided. Each is a kind of
    its own now. "Public displays", the trade's name for signage panels, is one of its names, so the
    shop's type says what its panels are. A keypad its shop types and shelves as a keyboard is
    doubtful, found by its words, never by a kind; keyboards with a keypad and televisions keep theirs."""

    INPUT = "Electronics > Electronics Accessories > Computer Components > Input Devices"
    TV = "Electronics > Video > Televisions"
    MONITORS = "Electronics > Video > Computer Monitors"
    PUBLIC = "Default Category/Monitor &amp; TV&#039;s/Public Displays"

    def test_a_numeric_keypad_is_its_own_kind(self) -> None:
        for product_type, category, title in (
            ("Default Category/Peripherals/Input Devices/numeric keypads", self.INPUT + " > Numeric Keypads",
             "R-Go Tools Numeric keypad R-Go Numpad Break. ergonomic numeric keypad"),
            ("Default Category/Peripherals/Input Devices/numeric keypads", self.INPUT + " > Numeric Keypads",
             "3Dconnexion Numpad Pro numeric keypad Bluetooth/USB/RF Wireless Black"),
            ("", "Keyboards", "Genius Computer Technology NumPad 1000 2.4GHz Wireless Numeric Keypad Portable"),
            ("", self.INPUT + " > Numeric Keypads", "Fixturon NK-20"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {"numeric_keypad"})

    def test_a_keypad_its_shop_types_and_shelves_as_a_keyboard_is_no_keyboard(self) -> None:
        kinds = _kinds("Keyboards", "Keyboards",
                       "Genius Computer Technology NumPad 1000 2.4GHz Wireless Numeric Keypad Portable")
        self.assertNotIn("keyboard", kinds)

    def test_keyboards_with_a_keypad_keep_theirs(self) -> None:
        for title in ("Logitech K120 Keyboard", "Fixturon Keyboard with Numeric Keypad",
                      "Full Size Keyboard with Number Pad UK Layout"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.INPUT + " > Keyboards", title), {"keyboard"})

    def test_a_signage_panel_is_digital_signage_not_a_television_or_monitor(self) -> None:
        # GamingKit types them "Monitor & TV's/Public Displays": "Public Displays", the trade's name
        # for them, is the narrowest shelf of the type and names the kind, so the type says what
        # they are, its own title naming the kind or nothing.
        for category, title in (
            (self.TV, "Hikvision DS-D6022FN-B Signage Display Digital signage flat panel 54.6\" LCD"),
            (self.TV, "Sony FW-75BZ40L Signage Display Digital signage flat panel 190.5 cm (75\")"),
            (self.MONITORS, "Philips 32BDL3650Q Digital signage flat panel 81.3 cm (32\") LCD Wi-Fi"),
            (self.TV, "Fixturon 55UH5N-E 55\" 4K UHD Display"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(self.PUBLIC, category, title), {"digital_signage"})
        self.assertEqual(_kinds("", "", "Fixturon 55\" Digital Signage Display 4K"), {"digital_signage"})
        self.assertEqual(_kinds("", "Business & Industrial > Signage > Digital Signs", "Fixturon DS-55"),
                         {"digital_signage"})

    def test_the_same_shops_televisions_and_monitors_keep_theirs(self) -> None:
        self.assertEqual(_kinds("Default Category/Monitor &amp; TV&#039;s/Televisions", self.TV,
                                "Fixturon 55\" QE55Q60D QLED 4K Smart TV"), {"television"})
        self.assertEqual(_kinds("Default Category/Monitor &amp; TV&#039;s/Monitors", self.MONITORS,
                                "Fixturon 24 Monitor P2425H"), {"monitor"})

    def test_televisions_and_monitors_keep_theirs(self) -> None:
        self.assertEqual(_kinds("", self.TV, "Fixturon 55\" QLED 4K Smart TV"), {"television"})
        self.assertEqual(_kinds("", self.MONITORS, "Fixturon 24 Monitor P2425H"), {"monitor"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("keyboard", "keyboard"), ("numeric keypad", "numeric_keypad"), ("numpad", "numeric_keypad"),
                            ("keyboard with numeric keypad", "keyboard"), ("tv", "television"),
                            ("monitor", "monitor"), ("digital signage", "digital_signage"),
                            ("signage display", "digital_signage")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_no_broader_kind_joins_them(self) -> None:
        self.assertNotIn("keyboard", broader_concepts("numeric_keypad"))
        self.assertNotIn("television", broader_concepts("digital_signage"))
        self.assertNotIn("monitor", broader_concepts("digital_signage"))



class BuildingBlocksAndLegoTests(unittest.TestCase):
    """The quality meter's day of 22/12 (run 51194297733): MoreThisWay's "6 In 1 Train Model Assembled
    Building Blocks" and "6-in-1 Fire Brigade Truck Building Blocks Set", sets of no brand, among the
    first cards of "lego", the two cheapest of its 15. The lexicon named "building blocks" as LEGO, a
    brand. Building blocks are the kind now, LEGO a narrower kind of it, read where its name stands
    in the title: a search for LEGO lists LEGO's sets only; one for building blocks lists every set,
    LEGO's among them."""

    BLOCKS = "Toys & Games > Toys > Building Toys > Interlocking Blocks"

    def test_a_set_of_no_brand_is_building_blocks_not_lego(self) -> None:
        for title in ("6 In 1 Train Model Assembled Building Blocks",
                      "6-in-1 Fire Brigade Truck Building Blocks Set – 142 Pcs - Creative Play"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.BLOCKS, title), {"building_blocks"})

    def test_a_lego_set_is_lego_and_building_blocks(self) -> None:
        for title in ("LEGO Star Wars: Clone Walker Set 30006", "LEGO 76387 Harry Potter TM Hogwarts: Fluffy Encounter",
                      "LEGO Constraction Star Wars Finn Building Set"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.BLOCKS, title), {"lego", "building_blocks"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("lego", "lego"), ("lego star wars", "lego"), ("building blocks", "building_blocks"),
                            ("building bricks", "building_blocks")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(broader_concepts("lego"), ("lego", "building_blocks"))
        self.assertEqual(broader_concepts("building_blocks"), ("building_blocks",))


class SweatshirtsPlatesMedicineBallsAndIndoorGrillsTests(unittest.TestCase):
    """The quality meter's 7 days to 22/12 (run 51194297733): crew-neck sweatshirts among the first
    cards of "hoodie" (Spoiled Brat, Viaduct Clothing: the lexicon named "sweatshirt" as a hoodie),
    Cheap Furniture Warehouse's "Pro Fitness Olympic Rubber Weight Plates" among those of "barbell"
    (the lexicon named weight plates as barbells; Google's taxonomy files the bars under "Weight
    Bars", the plates under "Free Weights"), a Reebok medicine ball among those of "football" (Google:
    "Medicine Balls", a line of its own), Geepas's electric teppanyaki table-top grills among those of
    "bbq" ("grill" names a barbecue; Google keeps "Electric Griddles & Grills" apart from "Outdoor
    Grills"). A sweatshirt is a kind now, a hoodie a narrower kind of it; weight plates, medicine balls
    and indoor electric grills kinds of their own."""

    TOPS = "Apparel & Accessories > Clothing > Shirts & Tops"
    WEIGHTS = "Sporting Goods > Exercise & Fitness > Weight Lifting"
    KITCHEN = "Home & Garden > Kitchen & Dining > Kitchen Appliances"

    def test_a_sweatshirt_is_no_hoodie_and_a_hoodie_is_a_sweatshirt(self) -> None:
        self.assertEqual(_kinds("", self.TOPS, "Aftershock London Brown Weekend Cotton Sweatshirt - M"), {"sweatshirt"})
        self.assertEqual(_kinds("", self.TOPS, "Reebok Classics Crew Neck Sweatshirt - Midnight Pine - Green / XS"),
                         {"sweatshirt"})
        self.assertEqual(_kinds("", self.TOPS, "Brakeburn - Borg Lined Zip Through Hoodie - UK - XL"), {"hoodie", "sweatshirt"})
        self.assertEqual(_kinds("", self.TOPS, "Fixturon Club Fleece Hooded Sweatshirt"), {"hoodie", "sweatshirt"})

    def test_weight_plates_are_no_barbell(self) -> None:
        self.assertEqual(_kinds("", self.WEIGHTS + " > Free Weights",
                                "Pro Fitness Olympic Rubber Weight Plates 2 x 10kg Home Gym Strength"), {"weight_plates"})
        self.assertEqual(_kinds("", self.WEIGHTS + " > Free Weight Accessories > Weight Bars", "Fixturon 7ft Olympic Barbell"),
                         {"barbell"})
        # A barbell sold with its plates is a barbell set.
        self.assertEqual(_kinds("", self.WEIGHTS + " > Free Weights", "Fixturon 20kg Barbell Set with Plates"), {"barbell"})

    def test_a_medicine_ball_is_no_football(self) -> None:
        self.assertEqual(_kinds("", "Sporting Goods > Exercise & Fitness > Medicine Balls", "Reebok 3kg Medicine Ball"),
                         {"medicine_ball"})
        self.assertEqual(_kinds("", "", "Reebok 3kg Medicine Ball"), {"medicine_ball"})
        self.assertEqual(_kinds("", "Sporting Goods > Athletics > Soccer > Soccer Balls", "Fixturon Delta Football Size 5"),
                         {"football"})

    def test_an_indoor_electric_grill_is_no_barbecue(self) -> None:
        for title in ("Electric Teppanyaki Table Top Grill Non-Stick Griddle",
                      "XL Electric Teppanyaki Table Top Grill Hot Plate Griddle", "Fixturon Health Grill 1200W"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.KITCHEN + " > Electric Griddles & Grills", title), {"electric_grill"})
        # An outdoor electric barbecue stays a barbecue; so do the gas and charcoal ones.
        self.assertEqual(_kinds("", self.KITCHEN + " > Outdoor Grills", "Fixturon Pulse 2000 Electric Grill"), {"grill"})
        self.assertEqual(_kinds("", self.KITCHEN + " > Outdoor Grills", "Fixturon Spirit E-325 Gas BBQ"), {"grill"})
        self.assertEqual(_kinds("", "", "Charcoal Grill with Lid"), {"grill"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("hoodie", "hoodie"), ("sweatshirt", "sweatshirt"), ("hooded sweatshirt", "hoodie"),
                            ("barbell", "barbell"), ("weight plates", "weight_plates"), ("medicine ball", "medicine_ball"),
                            ("football", "football"), ("bbq", "grill"), ("grill", "grill"), ("health grill", "electric_grill"),
                            ("teppanyaki grill", "electric_grill")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(broader_concepts("hoodie"), ("hoodie", "sweatshirt"))
        self.assertNotIn("barbell", broader_concepts("weight_plates"))
        self.assertNotIn("grill", broader_concepts("electric_grill"))


class FryingPansAndWoksTests(unittest.TestCase):
    """The quality meter's 7 days to 22/12 (run 51194297733): Geepas's saucepans, casserole and wok among
    the first cards of "frying pan", which the lexicon named as cookware, every pan and pot. Google's
    taxonomy keeps "Skillets & Frying Pans" and "Woks" apart from "Saucepans" and "Casserole Dishes".
    Frying pans and woks are narrower kinds of cookware now, as robot vacuums are of vacuum cleaners: a
    search for a frying pan lists frying pans; one for a pan, a saucepan or cookware every pan and pot.
    Saucepans stay cookware: a saucepan kind made "... Saucepan Induction Cooking Pot" doubtful."""

    COOKWARE = "Home & Garden > Kitchen & Dining > Cookware & Bakeware > Cookware"

    def test_a_frying_pan_and_a_wok_are_their_own_kinds_and_cookware(self) -> None:
        for category, title, kinds in (
            (self.COOKWARE + " > Skillets & Frying Pans", "26cm Granite Coated Induction Non-Stick Frying Pan",
             {"frying_pan", "cookware"}),
            (self.COOKWARE + " > Skillets & Frying Pans", "24cm Grey Die-Cast Aluminium Skillet with Durable Coating",
             {"frying_pan", "cookware"}),
            (self.COOKWARE, "Fixturon 24cm Fry Pan", {"frying_pan", "cookware"}),
            (self.COOKWARE + " > Skillets & Frying Pans", "Fixturon Classic 28cm", {"frying_pan", "cookware"}),
            (self.COOKWARE, "Premium 28cm Non-Stick Induction Wok Pan with Glass Lid", {"wok", "cookware"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), kinds)

    def test_saucepans_and_casseroles_stay_cookware_alone(self) -> None:
        for title in ("16cm Aluminium Non-Stick Black Granite Saucepan",
                      "Non-Stick Casserole Dish Cooking Pot with Lid (24cm-32cm)",
                      "Non-Stick Saucepan Induction Cooking Pot with Lid 20 Cm"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.COOKWARE, title), {"cookware"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("frying pan", "frying_pan"), ("fry pan", "frying_pan"), ("skillet", "frying_pan"),
                            ("wok", "wok"), ("pan", "cookware"), ("saucepan", "cookware"), ("cookware set", "cookware")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(broader_concepts("frying_pan"), ("frying_pan", "cookware"))
        self.assertEqual(broader_concepts("wok"), ("wok", "cookware"))


class ModemsTests(unittest.TestCase):
    """The quality meter's card of "router" on 22/12 and 23/12: GamingKit's "D-Link DWM-222 4G LTE USB
    Adapter/Dongle", filed on Google's "Modems", which the lexicon named as routers ("modem" a name of
    router), and a cellular modem before it. Google's taxonomy keeps "Modems" apart from "Bridges &
    Routers". A modem is its own kind now; a modem router is a router, by its own name; a mobile hotspot
    and a modem's accessories keep theirs. Left as it is: a router filed on "Modems" whose title's lead
    ends before its name, at a "+" ("... 4G+ Cat6 ... Router"), reads as a modem; on the catalogue of 23/12
    no such product (its two "4G+" routers are filed on "Wireless Routers"). A "+" closing a word, tried the
    same day, made six desktop PCs doubtful ("Copilot+ PC ... 512 GB SSD"): taken back."""

    MODEMS = "Electronics > Networking > Modems"
    ROUTERS = "Electronics > Networking > Bridges & Routers > Wireless Routers"
    CELLULAR = "Default Category/Networking/Wireless Networking/Cellular Network Devices"

    def test_each_modem_is_a_modem(self) -> None:
        for product_type, category, title in (
            (self.CELLULAR, self.MODEMS, "D-Link DWM-222 4G LTE USB Adapter/Dongle"),
            (self.CELLULAR, self.MODEMS, "Fixturon TRM240 cellular modem"),
            ("", self.MODEMS, "Fixturon LM1200 4G LTE Modem"),
            ("", self.MODEMS, "Fixturon Vigor 130 VDSL2 Modem"),
            ("", "", "Fixturon USB 4G LTE Modem with SIM slot"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {"modem"})

    def test_the_routers_keep_theirs_on_either_shelf(self) -> None:
        for category, title in (
            (self.ROUTERS, "Fixturon Vigor 2865 VDSL2 Modem Router"),
            (self.ROUTERS, "Fixturon TD-W9960 wireless router Single-band (2.4 GHz) White"),
            (self.MODEMS, "Fixturon VMG8825 VDSL2 modem router"),
            (self.MODEMS, "Fixturon DSL-2750B Wireless N 300 Modem Router"),
            (self.MODEMS, "Fixturon RUT241 4G LTE Industrial Router"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"router"})

    def test_a_hotspot_and_a_modems_accessories_keep_theirs(self) -> None:
        self.assertEqual(_kinds(self.CELLULAR, self.MODEMS, "D-Link 4G LTE AX300 Wi-Fi 6 Mobile Hotspot"), {"mobile_hotspot"})
        self.assertNotIn("modem", _kinds("", "Electronics > Networking > Modem Accessories", "Fixturon 4G LTE Antenna for Modem"))
        self.assertNotIn("modem", _kinds("", "", "Fixturon ADSL Modem Filter"))

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("modem", "modem"), ("modems", "modem"), ("4g modem", "modem"), ("usb modem", "modem"),
                            ("router", "router"), ("wifi router", "router"), ("modem router", "router"),
                            ("modem routers", "router"), ("mobile hotspot", "mobile_hotspot")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(broader_concepts("modem"), ("modem",))
        self.assertEqual(broader_concepts("router"), ("router",))



class IpCordlessAndCordedPhonesTests(unittest.TestCase):
    """The quality meter's 7 days to 24/12: GamingKit's DECT phones and handsets, a Konftel DECT base and a BT twin cordless
    phone among the first cards of "ip phone", which the lexicon named, with "cordless phone", "dect phone", "desk phone" and
    "landline phone", as one kind of desk phones. Google's taxonomy keeps "Cordless Phones" apart from "Corded Phones" and
    "Conference Phones". IP phones and cordless phones are narrower kinds of desk phones now, as frying pans are of cookware:
    a search for an IP phone lists IP phones, one for a cordless or a DECT phone cordless phones, one for a desk, landline,
    office or conference phone every one. Tried the same day and taken back: "corded phone(s)" a desk phone's name read
    Motorola's "CT50 CORDED PHONE" as one, but Google's "Corded Phones" then named GamingKit's port blocker filed on it a
    desk phone, a wrong card among the cheapest of "desk phone"; "phones" alone names a mobile phone, so those stay
    doubtful, as before."""

    CORDLESS = "Electronics > Communications > Telephony > Cordless Phones"
    CORDED = "Electronics > Communications > Telephony > Corded Phones"
    CONFERENCE = "Electronics > Communications > Telephony > Conference Phones"
    OTHER = "Default Category/PC Components/Other"

    def test_each_dect_phone_is_a_cordless_phone_and_a_desk_phone(self) -> None:
        for title in ("Motorola EPP DECT SINGLE E201", "Yealink BTH58 DECT telephone handset Grey",
                      "ATL Berkshire 400 DECT telephone Grey", "Fixturon A170 DECT phone",
                      "BT BT3960 TWIN Cordless Phone with Answering Machine ( Hands Free Function)"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.CORDLESS, title), {"cordless_phone", "desk_phone"})

    def test_each_ip_phone_is_an_ip_phone_and_a_desk_phone(self) -> None:
        for title in ("Yealink SIP-T31P IP phone Grey LCD", "Fixturon D785 IP phone Black 12 lines TFT",
                      "HP Poly VVX 250 4-Line IP Phone and PoE-enabled"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", self.CORDED, title), {"ip_phone", "desk_phone"})

    def test_a_desk_or_a_conference_phone_is_a_desk_phone(self) -> None:
        for category, title in ((self.CORDED, "Fixturon VOIP Corded Desk Phone D345"),
                                (self.CONFERENCE, "Fixturon CP965 conference phone")):
            with self.subTest(title=title):
                self.assertEqual(_kinds(self.OTHER, category, title), {"desk_phone"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (("ip phone", "ip_phone"), ("voip phone", "ip_phone"), ("sip phone", "ip_phone"),
                            ("cordless phone", "cordless_phone"), ("dect phone", "cordless_phone"),
                            ("desk phone", "desk_phone"), ("landline phone", "desk_phone"), ("office phone", "desk_phone"),
                            ("conference phone", "desk_phone"), ("mobile phone", "mobile_phone")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(broader_concepts("ip_phone"), ("ip_phone", "desk_phone"))
        self.assertEqual(broader_concepts("cordless_phone"), ("cordless_phone", "desk_phone"))

class TillCardAndLargeFormatPrintersTests(unittest.TestCase):
    """The home page's "One honest pick" for a printer on 25/12 was a till's receipt printer, the middle
    price of 225 "printers", of which the shops' own types and titles say 11 are POS printers, 14 large
    format ones and about as many print plastic ID cards (run 51786410035): the lexicon knew the label
    printer apart and none of these. A search for a printer is for one that prints documents. Google files
    them all on one line, and a shop's type can be as wide ("Mobile Printers"), so the title tells them:
    one of them named in it, or "direct thermal" or "thermal transfer", which print labels and tickets and
    no document (the card the home page showed after the kinds of their own: "CUSTOM D4 302-K 203 x 203
    DPI Wired Direct thermal / Thermal transfer"). A bare "thermal printer" stays a printer (a till's, a
    label's or a sheet's), as a photo printer does."""

    LINE = "Electronics > Print, Copy, Scan & Fax > Printers, Copiers & Fax Machines"
    PATH = "Default Category/Peripherals/Printers &amp; Accessories/"
    OTHER = "Default Category/PC Components/Other"

    def test_each_by_the_shops_words(self) -> None:
        for product_type, category, title, kind in (
            ("POS Printers", "POS Printers", "Fixturon TM-P80II (121): Mobile Receipt, Autocutter, Bluetooth, USB-C", "receipt_printer"),
            ("POS Printers", "POS Printers", "Fixturon TM-T20IV, Thermal POS receipt printer, USB+Serial+Ethernet", "receipt_printer"),
            ("POS Printers", "POS Printers", "Fixturon D4 thermal ticket printer", "receipt_printer"),
            ("Large Format Printers", "Large Format Printers", "Fixturon TM-600 large format printer Wi-Fi Inkjet", "large_format_printer"),
            ("Large Format Printers", "Large Format Printers", "Fixturon T250 24-in Printer", "large_format_printer"),
            (self.PATH + "Plastic Card Printers", self.LINE, "Fixturon ZC300 plastic card printer Thermal transfer Colour", "card_printer"),
            (self.OTHER, self.LINE, "Fixturon 300 ID Card Printer with Smart Card Encoding (Dual-Sided)", "card_printer"),
            (self.PATH + "Mobile Printers", self.LINE, "Fixturon D4 302-K 203 x 203 DPI Wired Direct thermal / Thermal transfer", "label_printer"),
            (self.OTHER, self.LINE, "Fixturon T8306 Thermal Transfer Printer (6in wide. 300dpi)", "label_printer"),
            (self.PATH + "Mobile Printers", self.LINE, "Fixturon SRP-350V 180 x 180 DPI Wired Direct thermal POS printer", "receipt_printer"),
            (self.PATH + "Mobile Printers", self.LINE, "Fixturon TM-T70II (032) 180 x 180 DPI Wired Thermal POS printer", "receipt_printer"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {kind})

    def test_a_document_or_photo_printer_keeps_its_kind(self) -> None:
        for product_type, category, title in (
            ("Multifunction Printers", "Multifunction Printers", "Fixturon Home XP-4205"),
            ("Laser Printers", "Laser Printers", "Fixturon HL-L2445DW"),
            ("Inkjet Printers", "Inkjet Printers", "Fixturon MG2551S Inkjet Printer"),
            (self.PATH + "Laser Printers", self.LINE, "Fixturon LaserJet M209dw Printer"),
            (self.PATH + "Photo Printers", self.LINE, "Fixturon SQUARE Link - White photo printer Thermal 800 x 800 DPI"),
            (self.PATH + "Photo Printers", self.LINE, "Fixturon Dock photo printer Dye-sublimation/Thermal transfer 300 x 300 DPI"),
            (self.PATH + "Mobile Printers", self.LINE, "Fixturon TR150 Colour Inkjet Printer A4 Wi-Fi"),
            (self.OTHER, self.LINE, "Fixturon TP-230 Thermal Printer - Grey"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {"printer"})
        self.assertEqual(_kinds("Label Printers", "Label Printers", "Fixturon QL-820 label printer"), {"label_printer"})

    def test_the_dots_alone_say_no_document_and_not_which(self) -> None:
        for title, kinds in (
            ("Fixturon TSP143III 203 x 203 DPI Wired & Wireless", {"__uncertain_kind__"}),
            ("Fixturon TM88 180 x 180 DPI Wired", {"__uncertain_kind__"}),
            ("Fixturon HL-L8230CDW laser printer Colour 600 x 600 DPI A4", {"printer"}),
            ("Fixturon CP1500 photo printer Dye-sublimation 300 x 300 DPI", {"printer"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(self.PATH + "Mobile Printers", self.LINE, title), kinds)

    def test_their_parts_are_none_of_them(self) -> None:
        line = "Electronics > Print, Copy, Scan & Fax > Printer, Copier & Fax Machine Accessories"
        for title in ("Fixturon Receipt Printer Paper Roll 80mm", "Power supply for POS printer"):
            with self.subTest(title=title):
                self.assertFalse(_kinds("Printer Accessories", line, title) & {"printer", "receipt_printer"})

    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (
            ("printer", "printer"), ("laser printer", "printer"), ("photo printer", "printer"), ("thermal printer", "printer"),
            ("receipt printer", "receipt_printer"), ("pos printers", "receipt_printer"), ("ticket printer", "receipt_printer"),
            ("id card printer", "card_printer"), ("plastic card printer", "card_printer"),
            ("large format printer", "large_format_printer"), ("wide format printers", "large_format_printer"),
            ("label printer", "label_printer"), ("card reader", "card_reader"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        for kind in ("receipt_printer", "card_printer", "large_format_printer"):
            self.assertEqual(broader_concepts(kind), (kind,))


if __name__ == "__main__":
    unittest.main()
