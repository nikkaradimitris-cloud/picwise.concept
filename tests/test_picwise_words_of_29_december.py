"""What the quality meter's wrong cards of a week, and a hundred plain searches asked of the live site, showed on 28 December 2026.

"Shoes" recommended a woman's golf shoes, "lego" a game for a PlayStation 4, "boots" golf boots, "office phone" a speaker for a table;
"womens coat" showed a menswear shop's coats and "mens polo shirt" 13 of 365. Invented names and shops' own forms of title.
"""
from __future__ import annotations

import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

import test_picwise_price_first as pf  # noqa: E402
from picwise_nlu.concept_understanding import GOLF_MARKER, UNCERTAIN_MARKER, annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_nlu.everyday_words import search_in_everyday_words  # noqa: E402
from picwise_nlu.game_words import game_kinds, search_for_a_game  # noqa: E402
from picwise_providers.shops_for import for_whom  # noqa: E402
from picwise_search import resolve_live_search  # noqa: E402

SHOES = "Apparel & Accessories > Shoes"
CLOTHES = "Apparel & Accessories > Clothing > "
TOYS = "Toys & Games > Toys > Building Toys > Construction Set Toys"
NETWORK = "Electronics > Networking > Network Cards & Adapters"
# title, brand, type, shelf, price, shop
ROWS = (
    ("Fixturon Michigan Coat Navy", "Fixturon", "Coats", CLOTHES + "Outerwear > Coats & Jackets", 59.99, "Santoro Milan"),
    ("Sampleworks Embroidered Daisy Coat - Grey / 10", "Sampleworks", "Coats", CLOTHES + "Outerwear > Coats & Jackets", 75, "Affiliates - Spoiled Brat"),
    ("Women's Quilted Coat Green", "Sampleworks", "Coats", CLOTHES + "Outerwear > Coats & Jackets", 95, "Fixture Store"),
    ("Tipped Polo Shirt In Dark Sapphire", "Fixturon", "Polo Shirts", CLOTHES + "Shirts & Tops", 35, "Original Penguin"),
    ("Women's Golf Polo Shirt In Pink", "Fixturon", "Polo Shirts", CLOTHES + "Shirts & Tops", 45, "Original Penguin"),
    ("Juno Fitted Iconic Polo - L", "Sampleworks", "Polo Shirts", CLOTHES + "Shirts & Tops", 20, "Fixture Store"),
    ("Sampleworks Boost Spikeless Golf Shoes - Future White", "Sampleworks", "Golf", SHOES, 89.95, "Fixture Golf"),
    ("Fixturon Stormy Golf Boots - Black - Size:10.5", "Fixturon", "Golf", SHOES, 109, "Fixture Golf"),
    ("Fixturon Pro Carbon - White 53104", "Fixturon", "Golf", SHOES, 129, "Fixture Golf"),
    ("Sampleworks Hound Tan boot", "Sampleworks", "Shoes", SHOES, 49.99, "Fixture Store"),
    ("Sampleworks Interun Sleek Trainer - 4", "Sampleworks", "Trainers", SHOES, 45, "Fixture Store"),
    ("LEGO The Fixture - PlayStation 4", "Fixture Games", "PS4 > adventure", "Toys & Games > Toys", 15.85, "Fixture Games"),
    ("LEGO 75300 Fixture Fighter Building Toy", "LEGO", "Creative & Construction", TOYS, 38.99, "Fixture Store"),
    ("LEGO Fixture Walker Set 30006", "LEGO", "Creative & Construction", TOYS, 9.99, "Fixture Store"),
    ("Fixture Fist 6 Platinum (PS3)", "", "Video Gaming", "Toys & Games > Games > Board Games", 11.99, "Fixture Store"),
    ("Fixture Friends | Card Scramble Board Game", "", "Games", "Toys & Games > Games > Board Games", 12.99, "Fixture Store"),
    ("Fixturon AC600 Wireless Dual Band USB WiFi Adapter", "Fixturon", "Network Cards", NETWORK, 15.99, "Fixture Office"),
    ("Fixturon Bowman T2U WLAN 600 Mbit/s", "Fixturon", "Network Cards", NETWORK, 16.99, "Fixture Office"),
    ("Fixturon Bluetooth 5.0 Nano USB Adapter", "Fixturon", "Network Cards", NETWORK, 17.99, "Fixture Office"),
    ("Fixturon Sync 40 USB-A USB-C Speakerphone", "Fixturon", "Speakerphones", "Electronics > Communications > Telephony > Conference Phones", 151.99, "Fixture Office"),
    ("Fixturon W73H IP phone Black 2 lines TFT", "Fixturon", "IP Phones", "Electronics > Communications > Telephony > Corded Phones", 88.99, "Fixture Office"),
    ("Sampleworks Hattie table lamp, beige", "Sampleworks", "", "Home & Garden > Lighting > Lamps", 28.9, "Fixture Lights"),
    ("Sampleworks 20W Slimline LED Floodlight in Black", "Sampleworks", "", "Home & Garden > Lighting > Flood & Spot Lights", 10.17, "Fixture Lights"),
    ("Fixturon 1.7L Cordless Glass Kettle", "Fixturon", "Kettles", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Electric Kettles", 24.99, "Fixture Home"),
)


def kinds(title: str, shelf: str, product_type: str = "") -> set[str]:
    return {kind for kind in annotate_product_concepts(product_type, shelf, title)}


class ASearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        feed = Path(cls.folder.name) / "feed.csv"
        with feed.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(pf._COLUMNS)
            for number, (title, brand, product_type, shelf, price, shop) in enumerate(ROWS):
                writer.writerow([
                    f"d{number}", title, brand, product_type, shelf, f"https://fixture.example.invalid/out/d{number}",
                    f"https://fixture.example.invalid/img/d{number}.jpg", f"{price:.2f}", "GBP", "1", shop, pf.fixture_description(),
                    "local_test_fixture", pf._ean(500000770000 + number), "",
                ])
        cls.environment = mock.patch.dict(os.environ, {"AWIN_FEED_FILE": str(feed)})
        cls.environment.start()
        pf.clear_awin_feed_parse_cache()
        pf.clear_provider_feed_pipeline_cache()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.environment.stop()
        pf.clear_awin_feed_parse_cache()
        pf.clear_provider_feed_pipeline_cache()
        cls.folder.cleanup()

    def titles(self, query: str) -> list[str]:
        answer = resolve_live_search(query, shown=100)
        return sorted(str(product["title"]) for product in (*answer.provider_feed_selected_products, *answer.provider_feed_more_products))

    def test_a_shop_for_men_alone_has_mens_things(self) -> None:
        self.assertEqual(self.titles("mens coat"), ["Fixturon Michigan Coat Navy"])
        self.assertEqual(self.titles("womens coat"), ["Sampleworks Embroidered Daisy Coat - Grey / 10", "Women's Quilted Coat Green"])
        self.assertEqual(self.titles("mens polo shirt"), ["Tipped Polo Shirt In Dark Sapphire"])
        self.assertEqual(self.titles("womens polo shirt"), ["Women's Golf Polo Shirt In Pink"])
        self.assertEqual(len(self.titles("polo shirt")), 3)

    def test_golf_shoes_are_asked_for(self) -> None:
        self.assertEqual(self.titles("shoes"), ["Sampleworks Hound Tan boot", "Sampleworks Interun Sleek Trainer - 4"])
        self.assertEqual(self.titles("boots"), ["Sampleworks Hound Tan boot"])
        self.assertEqual(self.titles("golf shoes"), ["Fixturon Stormy Golf Boots - Black - Size:10.5", "Sampleworks Boost Spikeless Golf Shoes - Future White"])
        # A maker that makes no other shoes here.
        self.assertEqual(self.titles("fixturon shoes"), ["Fixturon Pro Carbon - White 53104", "Fixturon Stormy Golf Boots - Black - Size:10.5"])

    def test_a_game_is_no_brick(self) -> None:
        self.assertEqual(self.titles("lego"), ["LEGO 75300 Fixture Fighter Building Toy", "LEGO Fixture Walker Set 30006"])
        self.assertEqual(self.titles("lego games"), ["LEGO The Fixture - PlayStation 4"])
        self.assertEqual(self.titles("ps3 games"), ["Fixture Fist 6 Platinum (PS3)"])
        self.assertEqual(self.titles("board game"), ["Fixture Friends | Card Scramble Board Game"])

    def test_what_joins_a_network(self) -> None:
        wireless = ["Fixturon AC600 Wireless Dual Band USB WiFi Adapter", "Fixturon Bowman T2U WLAN 600 Mbit/s"]
        for query in ("wifi adapter", "usb wifi adapter", "wifi dongle", "wireless network card"):
            with self.subTest(query=query):
                self.assertEqual(self.titles(query), wireless)
        self.assertEqual(self.titles("network card"), wireless)
        self.assertEqual(self.titles("usb bluetooth adapter"), ["Fixturon Bluetooth 5.0 Nano USB Adapter"])

    def test_a_word_of_a_new_kinds_name_only_describes_another(self) -> None:
        # "Stovetop" came in with "stovetop espresso maker", and "stovetop kettles" lost its 46 kettles.
        self.assertEqual(self.titles("stovetop kettles"), ["Fixturon 1.7L Cordless Glass Kettle"])

    def test_a_phone_has_a_handset_and_a_lamp_stands(self) -> None:
        self.assertEqual(self.titles("office phone"), ["Fixturon W73H IP phone Black 2 lines TFT"])
        self.assertEqual(self.titles("speakerphone"), ["Fixturon Sync 40 USB-A USB-C Speakerphone"])
        self.assertEqual(self.titles("lamp"), ["Sampleworks Hattie table lamp, beige"])
        # The page of all lighting asks for a light fitting.
        self.assertEqual(len(self.titles("light fitting")), 2)


class AProductTests(unittest.TestCase):
    def test_whom_a_shop_sells_to(self) -> None:
        self.assertEqual(for_whom("Santoro Milan", "Fixturon Loafer"), "men's")
        self.assertEqual(for_whom("Red Run", "Active Windbreaker"), "women's")
        for shop, title in (("Red Run", "Men\u2019s Crew Sweater"), ("Santoro Milan", "Boys Tweed Suit"), ("Fixture Store", "Loafer"), ("", "Loafer"),
                            ("Original Penguin", "Unisex Cap")):
            with self.subTest(shop=shop, title=title):
                self.assertEqual(for_whom(shop, title), "")

    def test_golfs_shoes_say_so(self) -> None:
        self.assertIn(GOLF_MARKER, kinds("Sampleworks Leather Golf Shoes - White", SHOES))
        self.assertIn(GOLF_MARKER, kinds("Fixturon Pro Carbon - White", SHOES, "Golf"))
        self.assertNotIn(GOLF_MARKER, kinds("Sampleworks Golf Polo Shirt", CLOTHES + "Shirts & Tops", "Golf"))
        self.assertNotIn(GOLF_MARKER, kinds("Sampleworks Sleek Trainer", SHOES))

    def test_a_machine_at_the_end_of_a_title_on_the_toys_shelf(self) -> None:
        for product_type, title, read in (
            ("PS4 > adventure", "LEGO Fixture Worlds - PlayStation 4", ("video_game", "ps4_game")),
            ("Video Gaming", "Fixture Fallout Edition (PS4) SEALED", ("video_game", "ps4_game")),
            ("Switch", "Fixtureopoly - Nintendo Switch 2 Edition", ("video_game", "switch_2_game")),
            ("Video Gaming", "Tree House - DIY FIXTURE Xbox One Edition", None),
            ("Creative & Construction", "LEGO 71374 (PS4)", None),
            ("Video Gaming", "Controller Skin (PS5)", None),
        ):
            with self.subTest(title=title):
                self.assertEqual(game_kinds(product_type, "Toys & Games > Toys", title), read)

    def test_two_things_on_one_shelf(self) -> None:
        jewels = "Clothing & Accessories > Jewellery & Watches > Charms & Pendants"
        coffee = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Coffee Makers & Espresso Machines"
        tools = "Hardware > Tools > Multifunction Power Tools"
        for title, shelf, product_type, read in (
            ("Fixture Birthstone Pendant Charm - Garnet - January", jewels, "", {"charm"}),
            ("Leo Constellation Pendant Charm Necklace", jewels, "", {"necklace"}),
            ("Sampleworks Bow Hoop Earrings - Charms Only (No Hoops)", "Apparel & Accessories > Jewelry > Earrings", "", {"charm"}),
            ("Fixturon Bluetooth 5.0 Nano USB Adapter", NETWORK, "Network Cards", {"bluetooth_adapter"}),
            ("Fixturon AC600 Dual Band Wi-Fi Bluetooth 4.2 USB Adapter", NETWORK, "Network Cards", {"network_card"}),
            ("Italian Espresso Moka Percolator Pot Coffee Maker 6 Cups", coffee, "", {"moka_pot"}),
            ("1.5L Automatic Drip Filter Coffee Machine", coffee, "", {"coffee_machine"}),
            ("Fixturon E540 Rotary Multi Tool and Engraver", tools, "Power Tools", {"multi_tool", "rotary_tool"}),
            ("Fixturon Premium 6 in 1 Multi-Tool", "Hardware > Tools > Putty Knives & Scrapers", "DIY", {UNCERTAIN_MARKER}),
            ("Sampleworks Horizontal Weight Plate Rack", "Sporting Goods > Exercise & Fitness > Weight Lifting > Weight Lifting Machines & Racks",
             "Fitness Equipment", {"weight_rack"}),
            ("Fixturon Professional Metal Foam Gun", "Hardware > Tools > Caulking Tools", "DIY", {"foam_gun"}),
            ("Fixturon Rove Dual Cell DECT B2 Base Station", "IP Phones", "IP Phones", {UNCERTAIN_MARKER}),
            ("Fixturon Theo Aquarium Water Heaters", "Home & Garden > Household Appliances > Water Heaters", "", {UNCERTAIN_MARKER}),
            ("Kolbolds Miniature Set | Dungeons and Dragons", "Toys & Games > Toys", "Toy Models", {"tabletop_miniature"}),
            ("Kids Fixture Wall Mounted Bookcase Grey Childrens Bedroom Storage", "Furniture > Shelving > Bookcases & Standing Shelves", "",
             {"bookcase", "shelving", "wall_shelf"}),
            ("Fixture Maya Shelf White Nursery Childrens Room Wall Storage Organiser", "Furniture > Shelving > Wall Shelves & Ledges", "",
             {"shelving", "wall_shelf"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf, product_type), read)

    def test_searches_as_people_type_them(self) -> None:
        for query, said in (
            ("dungeons & dragons", "tabletop miniatures"), ("usb wifi adapter", "wifi network card"), ("wireless headphones", "wireless headphones"),
            ("wireless hdmi adapter", "wireless hdmi adapter"), ("air conditioning", "air conditioner"), ("lego games", "lego video games"),
        ):
            with self.subTest(query=query):
                self.assertEqual(search_in_everyday_words(query), said)
        self.assertEqual(search_for_a_game("nintendo wii games"), "wii video games")
        self.assertEqual(search_for_a_game("ps5 games"), "ps5 games")
        for query, kind in (("headlamp", "head_torch"), ("percolator", "moka_pot"), ("football boots", "football_boots"), ("dumbbell rack", "weight_rack"),
                            ("floating shelves", "wall_shelf"), ("squat rack", "power_rack"), ("jump starter", "jump_starter")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


if __name__ == "__main__":
    unittest.main()
