"""What stood wrong among the first cards of what people type most, read by eye on the site's catalogue on 27 December 2026.

"PS5 controller" showed a flight stick at £170 while five PS5 pads were read as accessories; "teddy bear" a sweater and an
armchair while a hundred plush bears had no name; "nail gun" staple guns; "toaster" a kettle and toaster set for its
Recommended; "Christmas jumper" and "fishing" obscene slogans. Every product is a fixture: fictional brands and shops,
`.invalid` addresses.
"""
from __future__ import annotations

import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import annotate_product_concepts, sold_with_another, understand_product_query  # noqa: E402
from picwise_nlu.everyday_words import search_in_everyday_words  # noqa: E402
from picwise_providers.ai_shelves import kind_lists, on_list  # noqa: E402
from picwise_providers.eligibility import title_not_shown  # noqa: E402
from picwise_search import resolve_live_search  # noqa: E402
from picwise_search.plain_words import obscene  # noqa: E402
import test_picwise_price_first as price_first  # noqa: E402

TOOLS = "Hardware > Tools > Nailers & Staplers"
TOYS = "Toys & Games > Toys > Dolls, Playsets & Toy Figures"
PADS = "Electronics > Video-Game Console Accessories"
PING_PONG = "Sporting Goods > Indoor Games > Ping Pong > Ping Pong Tables"
KITCHEN = "Home & Garden > Kitchen & Dining > Kitchen Appliances"
WARDROBES = "Furniture > Cabinets & Storage > Cupboards & Wardrobes"
CLOTHES = "Clothing & Accessories > Clothing > Shirts & Tops"


def kinds(title: str, shelf: str, product_type: str = "") -> set[str]:
    return set(annotate_product_concepts(product_type, shelf, title))


class WhatATitleSaysTests(unittest.TestCase):
    def test_a_shelf_of_consoles_accessories_is_read_however_google_writes_it(self) -> None:
        title = "PlayStation 5 DualSense Wireless Controller - Cosmic Red"
        for shelf in (PADS, "Electronics > Video Game Console Accessories"):
            self.assertEqual(kinds(title, shelf), {"game_controller"}, shelf)
        self.assertIn("switch_console", kinds("Nintendo Switch Console OLED", "Electronics > Video-Game Consoles"))
        self.assertIn("ps5_game", kinds("Testmark Racing (PS5)", "Software > Video-Game Software"))

    def test_pads_wheels_and_sticks(self) -> None:
        shelf = "Gaming Controllers"
        self.assertEqual(kinds("Fixturon Sol 1 Flightstick Black USB", shelf, "gaming controllers"), {"game_controller", "flight_stick"})
        self.assertEqual(kinds("Fixturon T98 Black Steering wheel + Pedals PC", shelf, "gaming controllers"), {"game_controller", "racing_wheel"})
        self.assertEqual(kinds("Fixturon Gaming Controller USB Shifter add-on", shelf, "gaming controllers"), {"__accessory__"})

    def test_the_sport_is_no_accessory_of_a_table(self) -> None:
        self.assertEqual(kinds("Fixturon Foldaway Indoor Table Tennis Table Black", PING_PONG, "table tennis"), {"game_table"})
        self.assertNotIn("game_table", kinds("Fixturon Table Tennis Table Conversion Top - Blue", PING_PONG, "table tennis"))

    def test_soft_toys(self) -> None:
        soft = {"toy", "soft_toy"}
        self.assertEqual(kinds("Alex The Plush Alligator", "Plush Toys", "plush toys"), soft)
        # Google's shelf of stuffed animals is no pets' shelf.
        self.assertEqual(kinds("Fixturon Plush Teddy Bear", f"{TOYS} > Stuffed Animals", "gifts > christmas"), soft)
        self.assertEqual(kinds("Squishy Stretch Snake Toy", "Toys & Games > Toys > Activity Toys", "soft toys"), {"toy"})
        self.assertNotIn("soft_toy", kinds("Porcelain Tea Set - Teddy Bear Design", "Toys & Games > Toys > Pretend Play", "other toys"))
        self.assertIn("pet_toy", kinds("Plush Rabbit Stuffed Toy For Cats & Dogs", f"{TOYS} > Dolls", "pets"))

    def test_nails_and_staples(self) -> None:
        self.assertEqual(kinds("Fixturon Heavy Duty Staple Gun", TOOLS, "diy"), {"staple_gun"})
        self.assertEqual(kinds("Fixturon 2 In 1 Multi Tacker", TOOLS, "diy"), {"staple_gun"})
        self.assertEqual(kinds("Fixturon 18 Gauge Air Brad Nailer", TOOLS, "diy"), {"nail_gun"})
        for title in ("Fixturon Electric Nail and Staple Gun", "Fixturon AK70 Staple and Nail Gun", "Fixturon Stapler and 18 Gauge Brad Nailer"):
            self.assertEqual(kinds(title, TOOLS, "diy"), {"nail_gun", "staple_gun"}, title)

    def test_what_a_shelf_or_a_word_beside_it_had_misnamed(self) -> None:
        sets = "Furniture > Outdoor Furniture > Outdoor Furniture Sets"
        self.assertEqual(kinds("Palma Rattan Garden 9 Seater Lounge Set and Parasol Bundle", sets), {"garden_furniture"})
        self.assertEqual(kinds("Rattan Garden Table & Parasol Hole - Round / Black", "Furniture > Outdoor Furniture > Outdoor Tables"), {"garden_furniture"})
        self.assertNotIn("parasol", kinds("Fixturon Parasol Patio Heater 2 x 800W", "Home & Garden > Lawn & Garden > Outdoor Living > Porch Swings"))
        self.assertEqual(kinds("Bali Wooden Parasol 2.85m", "Home & Garden > Lawn & Garden > Outdoor Living > Outdoor Umbrellas & Sunshades"), {"parasol"})
        self.assertEqual(kinds("Oud Testmark | Eau De Parfum For Men 100ml", f"{KITCHEN} > Food Mixers & Blenders", "gifts"), {"perfume", "eau_de_parfum"})
        belts = "Sporting Goods > Exercise & Fitness > Weight Lifting > Weight Lifting Belts"
        self.assertEqual(kinds("Fixturon Deluxe Nylon Belt 4\u201d - L", belts, "fitness equipment"), {"weightlifting_belt"})
        self.assertEqual(kinds("Fixturon Brown Belt", "Apparel & Accessories > Clothing Accessories > Belts"), {"belt"})
        self.assertNotIn("face_cream", kinds("Fixturon Skin Lightening Cream - 15 gms", "Health & Beauty > Personal Care > Cosmetics > Skincare"))
        self.assertNotIn("bag", kinds("Christmas character gift bag - medium", "Arts & Entertainment > Party & Celebration > Gift Giving > Gift Wrapping > Gift Bags"))

    def test_hiking_trainers_and_pedals(self) -> None:
        title = "Testmark Mid Waterproof Hiking Trainers - Green / 4"
        self.assertIn("hiking_shoes", kinds(title, "Trainers", "trainers"))
        self.assertIn("hiking_shoes", kinds(title, "Clothing & Accessories > Shoes"))
        self.assertEqual(kinds("Fixturon Raceline Pedals III Black PC", "Gaming Controllers", "gaming controllers"), {"__accessory__"})
        self.assertEqual(kinds("Fixturon T.Flight Hotas One Black USB", "Gaming Controllers", "gaming controllers"), {"flight_stick"})
        # "EDT" is a tyre's mark of its maker too.
        tyres = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tires"
        self.assertEqual(kinds("Fixturon Eagle ( 285/45 R20 112W XL, SUV, EDT )", tyres, "tyres"), {"tyres"})

    def test_a_consoles_pad_is_kept_by_its_line_of_googles(self) -> None:
        line = "Electronics > Video Game Console Accessories > Home Game Console Accessories"
        self.assertTrue(on_list(line, kind_lists()["game_controller"]))

    def test_two_things_sold_as_one(self) -> None:
        for title, two in (
            ("1.7L Rapid-Boil Kettle & Four-Slice Toaster Set", True), ("Filter Coffee Machine & Capsule Coffee Grinder Bundle", True),
            ("High-Speed Jug Blender and Smoothie Maker", False), ("12kg Vinyl Dumbbell Set with Stand", False),
            ("7 Piece Combination Drive Socket Set", False), ("Four-Slice Toaster", False),
        ):
            self.assertIs(sold_with_another(title), two, title)


class TitlesTests(unittest.TestCase):
    def test_obscene_slogans(self) -> None:
        for title in ("F*ck Off Santa, I'm Broke Funny Christmas Jumper - Navy / L", "Christmas Jumper Wanker Funny Christmas Jumper - Royal / M",
                      "Master Baiter Funny Fishing Sweatshirt - Black / S"):
            self.assertTrue(obscene(title), title)

    def test_words_that_are_other_things(self) -> None:
        for title in ("Fixturon Bastard Cut Flat File", "Pussy Willow Stems", "Talbot Medium Shuttlecocks", "Blue Tits Cushion", "Peacock Blue Vase",
                      "Red Cocktail Dress", "Door Knob Brass", "I'm Not Short, I'm Just a Tall Elf Funny Christmas Jumper", "Moby Dick Hardback",
                      "Dick Tracy Print", "Sexy Men Eau de Toilette 100ml"):
            self.assertFalse(obscene(title), title)

    def test_what_says_of_itself_that_it_is_a_copy(self) -> None:
        self.assertTrue(title_not_shown("Mashup Ring Warriors Bootleg / Knockoff Austin", TOYS))
        self.assertFalse(title_not_shown("High Waist Bootleg Jeans", "Clothing & Accessories > Clothing > Trousers & Jeans"))

    def test_a_supplement_that_says_it_treats_an_illness(self) -> None:
        shelf = "Health & Beauty > Healthcare > Fitness & Nutrition > Vitamins & Supplements"
        self.assertTrue(title_not_shown("Organic Ashwagandha Tincture - ARTHRITIS, RESPIRATORY DISORDERS", shelf))
        self.assertFalse(title_not_shown("Glucosamine Chondroitin Joint Support", shelf))
        self.assertFalse(title_not_shown("Cancer Zodiac Pendant Necklace", "Clothing & Accessories > Jewellery & Watches > Necklaces"))
        self.assertFalse(title_not_shown("Glucose Testing Kit for Diabetes and Diabetic Monitoring", "Health & Beauty > Healthcare > Biometric Monitors"))


_ROWS = [
    ("PlayStation 5 DualSense Wireless Controller - Cosmic Red", "", PADS, 64.99),
    ("PlayStation 5 DualSense Wireless Controller - White", "", PADS, 59.99),
    ("Fixturon Xbox Wireless Controller", "gaming controllers", "Gaming Controllers", 54.99),
    ("Testmark GT-90 PC Gaming Controller", "gaming controllers", "Gaming Controllers", 20.99),
    ("Fixturon Sol 1 Flightstick Black USB", "gaming controllers", "Gaming Controllers", 169.99),
    ("Benny The Plush Blue Teddy Bear 30cm", "plush toys", "Plush Toys", 18.50),
    ("Lucy The Plush Cow 23cm", "plush toys", "Plush Toys", 16.00),
    ("Teddy Bear Graphic Snuggle Sweater", "", "Clothing & Accessories > Clothing > Shirts & Tops", 29.99),
    ("Pirates Set 1 | Sea Dogs x5 piece miniatures", "toys", f"{TOYS} > Action & Toy Figures", 13.99),
    ("Plush Rabbit Stuffed Toy For Cats & Dogs", "pets", f"{TOYS} > Dolls", 11.99),
    ("White 4-Slice Toaster 1750W", "", f"{KITCHEN} > Toasters", 22.99),
    ("Black 2-Slice Toaster", "", f"{KITCHEN} > Toasters", 14.99),
    ("Fixturon Electric Kettle & Four-Slice Toaster Set", "", f"{KITCHEN} > Toasters", 39.99),
    ("Testmark Kettle & Toaster Set Grey", "", f"{KITCHEN} > Toasters", 42.99),
    ("Copper 4-Slice Toaster Deluxe", "", f"{KITCHEN} > Toasters", 79.99),
    ("Alba 2 Door Wardrobe", "", WARDROBES, 378.99),
    ("Double Fabric Wardrobe Jute", "", WARDROBES, 50.00),
    ("Murcia 3 Door Wardrobe", "", WARDROBES, 150.00),
    ("4/6 Seater Glass Garden Table with Parasol Hole - Only 2Pcs Black Chairs", "", "Furniture > Outdoor Furniture > Outdoor Furniture Sets", 92.99),
    ("Luana Rectangular Garden Table", "", "Furniture > Outdoor Furniture > Outdoor Tables", 129.00),
    ("Swimming Cufflinks Gift Bag", "", "Apparel & Accessories > Jewelry > Cufflinks", 14.99),
    ("Fixturon POP! Vinyl Figure", "", f"{TOYS} > Action & Toy Figures", 11.99),
    ("Fixturon Ceiling Light with 3 Black Lampshades", "", "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures", 59.99),
    ("Fixturon Headset with Charge Stand", "headsets", "Headsets", 117.99),
    ("Fixturon BB03 downlight not dimmable, chrome", "", "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures", 26.90),
    ("Testmark LED Downlight 8W Dimmable", "", "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures", 18.08),
    ("Fixturon Cement Mixer with Wheels 650W", "", "Hardware > Tools > Cement Mixers", 250.00),
    ("Oh Deer Funny Christmas Jumper - Navy / L", "", CLOTHES, 29.99),
    ("Christmas Jumper Wanker Funny Christmas Jumper - Royal / M", "", CLOTHES, 27.99),
    ("Master Baiter Funny Fishing Sweatshirt - Black / S", "", CLOTHES, 25.99),
]


class FirstCardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        feed = Path(tempfile.mkdtemp()) / "feed.csv"
        with feed.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(price_first._COLUMNS)
            for number, (title, product_type, shelf, price) in enumerate(_ROWS):
                writer.writerow([
                    f"f{number}", title, title.split()[0], product_type, shelf, f"https://fixture.example.invalid/out/f{number}",
                    f"https://fixture.example.invalid/img/f{number}.jpg", f"{price:.2f}", "GBP", "1", "Fixture Store One",
                    price_first.fixture_description(), "local_test_fixture", price_first._ean(500000270000 + number), "",
                ])
        cls.before = os.environ.get("AWIN_FEED_FILE")
        os.environ["AWIN_FEED_FILE"] = str(feed)
        price_first.clear_awin_feed_parse_cache()
        price_first.clear_provider_feed_pipeline_cache()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.before is None:
            os.environ.pop("AWIN_FEED_FILE", None)
        else:
            os.environ["AWIN_FEED_FILE"] = cls.before
        price_first.clear_awin_feed_parse_cache()
        price_first.clear_provider_feed_pipeline_cache()

    def titles(self, query: str) -> list[str]:
        answer = resolve_live_search(query, shown=40)
        return [str(row.get("title")) for row in (*answer.provider_feed_selected_products, *(answer.provider_feed_more_products or ()))]

    def test_each_asks_for_what_it_names(self) -> None:
        pads = {"PlayStation 5 DualSense Wireless Controller - Cosmic Red", "PlayStation 5 DualSense Wireless Controller - White"}
        for query, wanted in (
            ("ps5 controller", pads),
            ("ps 5 pad", pads),
            ("xbox series x controller", {"Fixturon Xbox Wireless Controller"}),
            ("x box controller", {"Fixturon Xbox Wireless Controller"}),
            ("controller", pads | {"Fixturon Xbox Wireless Controller", "Testmark GT-90 PC Gaming Controller"}),
            ("joypad", pads | {"Fixturon Xbox Wireless Controller", "Testmark GT-90 PC Gaming Controller"}),
            ("joystick", {"Fixturon Sol 1 Flightstick Black USB"}),
            ("teddy bear", {"Benny The Plush Blue Teddy Bear 30cm"}),
            ("soft toys", {"Benny The Plush Blue Teddy Bear 30cm", "Lucy The Plush Cow 23cm"}),
            ("dog toys", {"Plush Rabbit Stuffed Toy For Cats & Dogs"}),
            ("double wardrobe", {"Alba 2 Door Wardrobe", "Double Fabric Wardrobe Jute"}),
            ("triple wardrobe", {"Murcia 3 Door Wardrobe"}),
            ("garden table", {"Luana Rectangular Garden Table"}),
            ("concrete mixer", {"Fixturon Cement Mixer with Wheels 650W"}),
            ("dimmable downlight", {"Testmark LED Downlight 8W Dimmable"}),
            ("downlight", {"Testmark LED Downlight 8W Dimmable", "Fixturon BB03 downlight not dimmable, chrome"}),
        ):
            self.assertEqual(set(self.titles(query)), wanted, query)

    def test_what_no_shop_has_is_not_answered_with_what_says_its_word(self) -> None:
        for query in ("swimming", "cricket", "fishing", "vinyl", "lampshade", "headphone stand", "cctv"):
            self.assertEqual(self.titles(query), [], query)

    def test_the_recommended_is_sold_by_itself(self) -> None:
        # The middle one by price of the five is the kettle and toaster set at £39.99.
        self.assertEqual(self.titles("toaster")[0], "White 4-Slice Toaster 1750W")
        # Where sets are what is asked for, one of them is.
        self.assertIn("Set", self.titles("kettle and toaster set")[0])

    def test_an_obscene_joke_answers_who_asks_for_one(self) -> None:
        self.assertEqual(self.titles("christmas jumper"), ["Oh Deer Funny Christmas Jumper - Navy / L"])
        self.assertEqual(self.titles("sweatshirt"), [])
        self.assertIn("Christmas Jumper Wanker Funny Christmas Jumper - Royal / M", self.titles("rude christmas jumper"))
        self.assertEqual(self.titles("master baiter sweatshirt"), ["Master Baiter Funny Fishing Sweatshirt - Black / S"])

    def test_names(self) -> None:
        for query, kind in (("plush toys", "soft_toy"), ("cat toy", "pet_toy"), ("staple gun", "staple_gun"), ("nail gun", "nail_gun"),
                            ("gym belt", "weightlifting_belt"), ("steering wheel", "racing_wheel"), ("security camera", "security_camera")):
            self.assertEqual(understand_product_query(query).concept_id, kind, query)
        self.assertEqual(search_in_everyday_words("sim racing pedals"), "racing wheel and pedals")
        self.assertEqual(search_in_everyday_words("10 x box files"), "10 x box files")


if __name__ == "__main__":
    unittest.main()
