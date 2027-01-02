"""What 510 searches for tools, golf, games, kitchens and clothes found on the server's catalogue on 30 December 2026.

"1/2 inch socket set" found the three sets whose title leaves the inches out, "v neck jumper" roll necks, "polo neck jumper" nothing,
"cookware", "mole grips", "hacksaw", "56 degree wedge" and "push trolley" named no product though the shops sell them. Invented names in
the shops' own forms of title.
"""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from picwise_nlu.concept_understanding import annotate_product_concepts, normalize_spec_text, suggest_product_names, understand_product_query  # noqa: E402
from picwise_nlu.everyday_words import makers_in_full  # noqa: E402
from picwise_nlu.names_of_others import words_in_other_names  # noqa: E402
from picwise_nlu.typo_normalizer import normalize_greeklish_and_typos  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import (  # noqa: E402
    _is_titled_so, _numbers_of_a_line, build_search_catalogue, most_said_together, select_provider_products_for_query,
)
from test_picwise_price_first import _ean  # noqa: E402

TOOLS = "Hardware > Tools"
CLOTHES = "Apparel & Accessories > Clothing > Shirts & Tops"
GOLF = "Sporting Goods > Outdoor Recreation > Golf > Golf Clubs"
POTS = "Home & Garden > Kitchen & Dining > Cookware & Bakeware > Cookware"
LIGHTS = "Home & Garden > Lighting > Lighting Fixtures"


def _shop(rows: tuple[tuple[str, ...], ...]) -> tuple[ProviderProduct, ...]:
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"w{place}", title=row[0], brand="", category_text=row[1],
            product_url=f"https://fixture.example.invalid/out/w{place}", image_url=f"https://fixture.example.invalid/img/w{place}.jpg",
            price_text=f"{20 + place * 7}.00", availability_text="in stock", currency="GBP",
            raw={"merchant_name": "Fixture Store One", "product_type": "".join(row[2:]), "google_product_category": row[1], "ean": _ean(500000230000 + place)},
        )
        for place, row in enumerate(rows)
    )


class _Found(unittest.TestCase):
    def finds(self, products: tuple[ProviderProduct, ...], query: str, *words: str) -> None:
        """The answer holds the products whose title holds one of the words, and no other."""
        with self.subTest(query=query):
            answer = select_provider_products_for_query(query, products, shown=12)
            wanted = {product.title for product in products if any(word in product.title for word in words)}
            self.assertEqual({product.title for product in answer.selected_products}, wanted)


class AnInchsPartTests(_Found):
    SETS = _shop((
        ('Fixturon 39 Piece 1/2" Drive Socket Set', f"{TOOLS} > Socket Sets"),
        ("Sampleworks 6 Piece 1/2 Drive Zyklop Socket Set", f"{TOOLS} > Socket Sets"),
        ('Fixturon 27 Piece 1/4" Drive Socket Set', f"{TOOLS} > Socket Sets"),
        ('Sampleworks 1/2" Sq Drive Ratchet', f"{TOOLS} > Wrenches"),
        ('Fixturon 3/8" Drive Ratchet', f"{TOOLS} > Wrenches"),
    ))

    def test_a_fraction_of_an_inch_is_a_size_however_it_is_typed(self) -> None:
        for typed in ("1/2 inch socket set", '1/2" socket set', "1/2in socket set", "half inch socket set", "½ inch socket set"):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).filters, ("1/2inch",))
        self.assertEqual(understand_product_query("quarter inch ratchet").filters, ("1/4inch",))

    def test_the_drive_is_found_with_its_inches_or_without(self) -> None:
        self.finds(self.SETS, "1/2 inch socket set", "39 Piece", "6 Piece")
        self.finds(self.SETS, "1/2 inch drive socket set", "39 Piece", "6 Piece")
        self.finds(self.SETS, "1/2 drive socket set", "39 Piece", "6 Piece")
        self.finds(self.SETS, "1/2 socket set", "39 Piece", "6 Piece")
        self.finds(self.SETS, "3/8 ratchet", "3/8")
        self.finds(self.SETS, "half inch ratchet", "Sq Drive")

    def test_a_title_says_its_drive_in_one_way(self) -> None:
        for title, read in (
            ('39 piece 1/2" drive socket set', "39 piece 1/2inch drive socket set"),
            ("6 piece 1/2 drive bolt holding set", "6 piece 1/2inch drive bolt holding set"),
            ('ratchet 3/8" sq dr', "ratchet 3/8inch drive"),
            ('½" drive extension', "1/2inch drive extension"),
            # A zip, a price and a set of days are no inches; one inch is no fraction.
            ("mens 1/4 zip pullover", "mens 1/4 zip pullover"),
            ("24/7 drive bag", "24/7 drive bag"),
            ('7 piece 1/2" - 1" drive set', "7 piece 1/2inch - 1inch drive set"),
        ):
            with self.subTest(title=title):
                self.assertEqual(normalize_spec_text(title), read)

    def test_a_router_of_a_quarter_of_an_inch_cuts_wood(self) -> None:
        for typed in ("1/4 router", '1/2" router', "1/2 inch router"):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, "wood_router")
        self.assertEqual(understand_product_query("wifi router").concept_id, "router")

    def test_a_half_zip_stays_one(self) -> None:
        self.assertEqual(understand_product_query("half zip jumper").filters, ("half", "zip"))
        self.assertEqual(understand_product_query("1/4 zip pullover").concept_id, "quarter_zip")


class ANecklineTests(_Found):
    JUMPERS = _shop((
        ("Fixturon Sweetheart V Neck Sweater - Pink / M", CLOTHES), ("Sampleworks V-Neck Jumper Navy", CLOTHES),
        ("Fixturon Classic Roll Neck Sweater - XXL", CLOTHES), ("Sampleworks Polo Neck Jumper Black", CLOTHES),
        ("Fixturon Crew Neck Jumper In Grey", CLOTHES), ("Sampleworks Round Neck Jumper Green", CLOTHES),
    ))

    def test_a_neckline_is_asked_for_whole(self) -> None:
        self.finds(self.JUMPERS, "v neck jumper", "V Neck", "V-Neck")
        self.finds(self.JUMPERS, "v-neck jumper", "V Neck", "V-Neck")
        self.finds(self.JUMPERS, "crew neck jumper", "Crew Neck", "Round Neck")

    def test_a_polo_neck_is_a_roll_neck_and_no_polo_shirt(self) -> None:
        for typed in ("polo neck jumper", "roll neck jumper", "turtleneck jumper", "turtle neck jumper", "polo neck"):
            self.finds(self.JUMPERS, typed, "Roll Neck", "Polo Neck")
        self.assertEqual(understand_product_query("mens polo shirt").concept_id, "polo_shirt")

    def test_what_was_typed_is_what_is_said_back(self) -> None:
        reading = understand_product_query("turtle neck jumper")
        self.assertEqual(reading.filter_sources[reading.filters[0]], "turtle neck")


class OtherNamesTests(_Found):
    SHOP = _shop((
        ("Fixturon Curved Jaw Locking Pliers", f"{TOOLS} > Pliers"), ("Sampleworks Insulated Crimping Pliers", f"{TOOLS} > Pliers"),
        ("Fixturon Long Nose Pliers", f"{TOOLS} > Pliers"), ("Sampleworks Mini Hacksaw", f"{TOOLS} > Handsaws"),
        ("Fixturon Tenon Saw", f"{TOOLS} > Handsaws"), ("Sampleworks 18v Cordless Plunge Saw 165mm", f"{TOOLS} > Circular Saws"),
        ("Fixturon 18v Cordless Circular Saw 190mm", f"{TOOLS} > Circular Saws"),
        ("Sampleworks 18v Cordless Combi Drill and Impact Driver Kit", f"{TOOLS} > Drills"), ("Fixturon 18v Cordless Combi Drill", f"{TOOLS} > Drills"),
        ("Fixturon 5 Piece Non-Stick Cookware Set", POTS), ("Sampleworks Casserole Dish Stockpot with Lid 28cm", POTS), ("Fixturon Saucepan 20cm", POTS),
        ("Sampleworks Lado - LED mirror light 120 cm", LIGHTS, "Lighting"), ("Fixturon Ceiling Light", LIGHTS, "Lighting"),
        ("Fixturon Tour Golf Wedge - Hand:Right-Loft:56*-Bounce:10*", GOLF), ("Fixturon Tour Golf Wedge - Hand:Right-Loft:60*-Bounce:6*", GOLF),
        ("Sampleworks Max Golf Driver - Hand:Right-Loft:10.5*-Flex:Stiff", GOLF), ("Sampleworks Max Golf Driver - Hand:Right-Loft:9*-Flex:Stiff", GOLF),
        ("Fixturon Max Golf Driver - Hand:Left-Loft:12*-Flex:Regular", GOLF), ("Fixturon Storm Impact Hammer Drill", f"{TOOLS} > Drills"),
        ("Sampleworks Tour Golf Wedge - Hand:Left-Loft:52*-Bounce:12*", GOLF),
        ("Fixturon Womens Sundrop Visor - White", "Apparel & Accessories > Clothing Accessories > Hats"),
        ("Fixturon FF Push Trolley - GunMetal", "Sporting Goods > Outdoor Recreation > Golf"),
        ("Sampleworks FX5 Electric Golf Trolley", "Sporting Goods > Outdoor Recreation > Golf"),
    ))

    def test_a_thing_is_found_by_what_it_is_called(self) -> None:
        for query, *words in (
            ("mole grips", "Locking"), ("locking pliers", "Locking"), ("vise grips", "Locking"), ("crimping tool", "Crimping"), ("crimpers", "Crimping"),
            ("hacksaw", "Hacksaw"), ("plunge saw", "Plunge"), ("track saw", "Plunge"), ("skill saw", "Plunge Saw", "Circular Saw"),
            ("drill and impact driver set", "Impact Driver"), ("combi drill and impact driver", "Impact Driver"),
            ("cookware", "Cookware", "Casserole", "Saucepan"), ("pots and pans", "Cookware", "Casserole", "Saucepan"), ("casserole dish", "Casserole"),
            ("mirror light", "mirror light"), ("mirror lights", "mirror light"),
            ("56 degree wedge", "Loft:56"), ("60 degree wedge", "Loft:60"), ("10.5 degree driver", "Loft:10.5"),
            ("push trolley", "Push Trolley"), ("cookware set", "Cookware Set"), ("pots and pans set", "Cookware Set"),
            # What fits a hand is said of it: "Hand:Left".
            ("left handed golf driver", "Driver - Hand:Left"), ("left handed driver", "Driver - Hand:Left"), ("left handed wedge", "Wedge - Hand:Left"),
            ("56 degree wedge right handed", "Hand:Right-Loft:56"), ("wedge", "Golf Wedge"),
            ("visor", "Visor"), ("golf visor", "Visor"),
        ):
            self.finds(self.SHOP, query, *words)

    def test_the_names_that_say_another_thing_too_name_no_product_in_a_title(self) -> None:
        for title, shelf in (("Fixturon Shopping Push Trolley Bag", ""), ("Round Wall Mirror Light Oak Frame", "Home & Garden > Decor > Mirrors")):
            with self.subTest(title=title):
                self.assertTrue(annotate_product_concepts("", shelf, title).isdisjoint({"golf_trolley", "lamp"}))

    def test_a_key_box_is_no_safe(self) -> None:
        # The quality meter of 29 December: "safe" showed a box for keys first, the cheapest of them.
        safes = "Home & Garden > Business & Home Security > Security Safes"
        shop = _shop((("Fixturon Small Combination Key Box", safes, "Safes"), ("Fixturon Value Safe - Mini Black", safes, "Safes"), ("Sampleworks Fire Safe - Medium", safes, "Safes")))
        self.finds(shop, "safe", "Value Safe", "Fire Safe")
        self.finds(shop, "key safe", "Key Box")
        self.finds(shop, "key box", "Key Box")

    def test_a_doorbell_among_cameras_and_a_raincoat_among_jackets(self) -> None:
        cameras, coats = "Cameras & Optics > Cameras > Surveillance Cameras", "Apparel & Accessories > Clothing > Outerwear > Coats & Jackets"
        shop = _shop((
            ("Fixturon Smart Video Doorbell", cameras, "Security Cameras"), ("Fixturon Outdoor Security Camera 4K", cameras, "Security Cameras"),
            ("Sampleworks Rain Jacket - Green", coats, "Jackets"), ("Sampleworks Quilted Jacket - Navy", coats, "Jackets"),
        ))
        self.finds(shop, "video doorbell", "Doorbell")
        self.finds(shop, "security camera", "Security Camera")
        self.finds(shop, "rain jacket", "Rain Jacket")
        self.finds(shop, "raincoat", "Rain Jacket")
        self.finds(shop, "jacket", "Rain Jacket", "Quilted Jacket")

    def test_a_name_of_two_parts_asks_for_both(self) -> None:
        sets = f"{TOOLS} > Taps & Dies"
        shop = _shop((
            ("Fixturon 28 Piece Tap and Die Set Metric", sets), ("Sampleworks 9 Piece Split Die Set", sets), ("Sampleworks HSS Straight Flute Tap Set", sets),
        ))
        self.finds(shop, "tap and die set", "Tap and Die")

    def test_what_is_none_of_them_is_read_as_before(self) -> None:
        for query, kind in (
            ("impact driver", "impact_driver"), ("combi drill", "drill"), ("circular saw", "circular_saw"), ("saucepan", "cookware"), ("wall mirror", "mirror"),
            ("bow tie", "tie"), ("golf waterproofs", "jacket"), ("waterproof watch", "watch"), ("golf driver", "golf_driver"), ("plant pots", "flower_pot"), ("hat", "hat"),
            ("door wedge", "door"), ("left handed mouse", "mouse"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        # Shoes, as often as a golfer's: the word alone names neither.
        for query in ("womens wedges", "wedges", "left handed scissors"):
            with self.subTest(query=query):
                self.assertIsNone(understand_product_query(query).concept_id)


class AGameByItsNameTests(_Found):
    GAMES = "Electronics > Video Game Software"
    SHOP = _shop((
        ("F1 26 - PlayStation 5", GAMES, "PS5"), ("F1 25 - Xbox Series X", GAMES, "XBOX X"), ("Fixture Quest - PlayStation 5", GAMES, "PS5"),
        ("Fixturon Eagle F1 Asymmetric 235/40 R18", "Vehicles & Parts > Motor Vehicle Tires", "Tyres"),
        ("Fixture Friends Party Board Game", "Toys & Games > Games > Board Games", "Games"),
        ("Fixture Island Board Game", "Toys & Games > Games > Board Games", "Games"),
        ("The Party Drinking Game T-Shirt", "Apparel & Accessories > Clothing > Shirts & Tops", "T-shirts"),
    ))

    def test_a_games_name_with_the_word_game_after_it(self) -> None:
        self.finds(self.SHOP, "f1 game", "F1 26", "F1 25")
        self.finds(self.SHOP, "f1 games", "F1 26", "F1 25")

    def test_a_name_that_ends_with_a_thing_is_a_games_name(self) -> None:
        shop = _shop((
            ("Fixture Kart World - Nintendo Switch 2", self.GAMES, "Switch 2"), ("Fixture Quest - PlayStation 5", self.GAMES, "PS5"),
            ("Sampleworks Building World", "Toys & Games > Toys > Building Toys", "Toys"),
        ))
        self.finds(shop, "fixture kart world", "Fixture Kart World")

    def test_a_game_that_calls_itself_one_is_found_as_before(self) -> None:
        self.finds(self.SHOP, "party game", "Party Board Game")


class AWordSpeltRightTests(unittest.TestCase):
    def test_the_first_corrector_leaves_it_too(self) -> None:
        # On the live site "adidas handball spezial" looked for a handbag and found nothing, with six pairs in stock.
        for query in ("adidas handball spezial", "horse rug", "house number", "chain necklace", "poker chips", "powder brush", "clarinet reeds",
                      "chess board", "bloom"):
            with self.subTest(query=query):
                self.assertEqual(normalize_greeklish_and_typos(query), query)
        for typed, meant in (("powr bank", "power bank"), ("handbg", "handbag")):
            with self.subTest(query=typed):
                self.assertEqual(normalize_greeklish_and_typos(typed), meant)


class MakersAndNamesTests(unittest.TestCase):
    def test_a_makers_name_is_no_slip_of_a_thing(self) -> None:
        # Alone, "homebase" had been a safe, "berghaus" glassware, "helly hansen" heels, "silverline" a silver ring, "baccarat rouge" a bar cart.
        for query in ("homebase", "berghaus", "helly hansen", "haier", "belling", "silverline", "kettler", "baccarat rouge", "vans old skool", "taupe",
                      "bagless", "tulle", "miffy"):
            with self.subTest(query=query):
                self.assertIsNone(understand_product_query(query).concept_id)
        for query, kind in (("gola bag", "bag"), ("crocs trainers", "athletic_shoes"), ("tulle skirt", "skirt"), ("taupe sofa", "sofa"), ("futon", "sofa_bed")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_name_that_is_the_thing_itself(self) -> None:
        for query, kind in (("crock pot", "slow_cooker"), ("crockpot", "slow_cooker"), ("instant pot duo", "pressure_cooker"), ("arctic freezer 36", "pc_cooling"),
                            ("magna tiles", "building_blocks"), ("bathroom tiles", "tiles"), ("gaming mouse", "mouse")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        # No computer's mouse has a trap.
        self.assertIsNone(understand_product_query("mouse trap").concept_id)


class AWordOfSeveralThingsTests(unittest.TestCase):
    def test_the_kinds_of_the_products_it_is_in_are_told_with_their_names(self) -> None:
        shop = _shop((
            ("Fixturon Denim Unicorn", "Apparel & Accessories > Clothing > Outerwear > Coats & Jackets"),
            ("Testmark Magical Unicorn", "Toys & Games > Toys > Dolls, Playsets & Toy Figures > Stuffed Animals"),
        ))
        answer = select_provider_products_for_query("unicorn", shop, shown=12)
        self.assertEqual(answer.status, "ambiguous_product_family")
        self.assertEqual(set(answer.ambiguous_product_families), {"denim unicorn", "magical unicorn"})
        self.assertEqual(set(answer.ambiguous_kinds), {"jacket", "toy"})


class ShoesByTheirShortNamesTests(_Found):
    SHOES = "Apparel & Accessories > Shoes"

    def test_what_people_call_them_is_the_makers_model(self) -> None:
        # "gazelles" had found gazebos, "jordans", "air force ones" and "uggs" nothing; "air force 1" air grinders too.
        for typed, meant in (
            ("gazelles", "adidas gazelle"), ("adidas sambas", "adidas samba"), ("jordans", "nike air jordan"), ("jordan 4s", "nike air jordan 4"),
            ("air force ones", "nike air force 1"), ("af1", "nike air force 1"), ("nike airforce", "nike air force 1"), ("airmax 90", "nike air max 90"),
            ("dunks", "nike dunk"), ("converse chuck taylor", "converse chuck"), ("doc martens", "dr martens"), ("uggs", "ugg"),
            ("new balances", "new balance trainers"), ("birkenstocks", "birkenstock"),
            # A maker of disks by the two letters on them.
            ("wd red plus", "western digital red plus"), ("wd black 2tb", "western digital black 2tb"), ("WD", "western digital"), ("wd 4tb", "western digital 4tb"),
        ):
            with self.subTest(query=typed):
                self.assertEqual(makers_in_full(typed), meant)
        for same in ("adidas gazelle indoor", "samba football goal", "nike air max 97", "drill chucks", "air force compressor", "new balance trainers",
                     "martin guitar", "nike's trainers", "wd 40", "wd-40 spray"):
            with self.subTest(query=same):
                self.assertEqual(makers_in_full(same), same)

    def test_the_shoes_are_found(self) -> None:
        shop = _shop((
            ("Nike Air Force 1 '07 Low - 41 / White", self.SHOES), ("Adidas Gazelle Indoor - 36 / Black", self.SHOES), ("Nike Air Jordan 1 - 40 / Red", self.SHOES),
            ("Sampleworks Storm Force Straight Air Die Grinder", "Hardware > Tools > Grinders"), ("Fixturon Garden Gazebo 3x3m", "Home & Garden > Lawn & Garden > Gazebos"),
        ))
        for typed, title in (("air force 1s", "Air Force 1"), ("gazelles", "Gazelle"), ("jordans", "Jordan 1")):
            self.finds(shop, makers_in_full(typed), title)


class AWordInsideAnotherNameTests(_Found):
    def test_it_names_no_kind(self) -> None:
        # On the site "mickey mouse" had listed 237 computer mice, "cricket ball" and "dragon ball" footballs, "moschino toy" 1,230 toys.
        for query in ("mickey mouse", "minnie mouse", "peter pan", "cricket ball", "beach ball", "disco ball", "dragon ball figure", "stress ball",
                      "moschino toy", "la petite robe noire", "waffle iron", "teething ring"):
            with self.subTest(query=query):
                self.assertIsNone(understand_product_query(query).concept_id)

    def test_what_else_the_search_names_is_what_it_is_for(self) -> None:
        for query, kind in (("mickey mouse t shirt", "t_shirt"), ("tie dye hoodie", "hoodie"), ("iron man lego", "lego"), ("tap shoes", "shoes"), ("piano stool", "stool"),
                            ("ball pein hammer", "hammer"), ("cable knit jumper", "sweater"), ("cushion cut ring", "ring"), ("cast iron pan", "cookware"),
                            ("ring doorbell", "doorbell"), ("sds chisel", "chisel")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_the_thing_itself_is_found_as_before(self) -> None:
        for query, kind in (("wireless mouse", "mouse"), ("football", "football"), ("golf ball", "golf_balls"), ("silk tie", "tie"), ("usb cable", "charging_cable"),
                            ("seat cushion", "cushion"), ("steam iron", "iron"), ("frying pan", "frying_pan"), ("wedding ring", "ring"), ("silk robe", "dressing_gown"),
                            ("kitchen tap", "tap"), ("toy car", "toy"), ("piano", "musical_keyboard")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_what_stands_after_it_says_so_too(self) -> None:
        for query, word in (("tie dye hoodie", "tie"), ("cable knit jumper", "cable"), ("cushion cut ring", "cushion"), ("tap shoes", "tap"), ("ball gown", "ball"),
                            ("iron maiden t shirt", "iron"), ("mickey mouse mug", "mouse")):
            with self.subTest(query=query):
                self.assertEqual(words_in_other_names(tuple(query.split())), {word})
        self.assertFalse(words_in_other_names(("wireless", "mouse", "mat")))

    def test_no_question_is_asked_of_it(self) -> None:
        shop = _shop((
            ("Fixturon Plain T-Shirt", CLOTHES), ("Sampleworks Striped T-Shirt", CLOTHES),
            ("Testmark Wireless Mouse", "Electronics > Electronics Accessories > Computer Components > Input Devices > Mice & Trackballs"),
        ))
        answer = select_provider_products_for_query("mickey mouse t shirt", shop, shown=12)
        self.assertNotEqual(answer.status, "unsure_reading")
        self.assertFalse([product.title for product in answer.selected_products if "Wireless" in product.title])


class OneWordForTwoThingsTests(unittest.TestCase):
    def test_what_stands_beside_it_says_which(self) -> None:
        for query, kind in (
            ("rattan pendant", "lamp"), ("black glass pendant", "lamp"), ("kitchen island pendants", "lamp"), ("gold pendant", "necklace"), ("pendant", "necklace"),
            ("glass heart pendant", "necklace"), ("wooden pendant necklace", "necklace"),
            ("hallway console", "table"), ("oak console with drawers", "table"), ("console with drawers", "table"), ("console", "game_console"), ("ps5 slim console", "ps5_console"),
            ("white xbox console", "xbox_console"), ("mixing console", "audio_mixer"),
            ("double ottoman", "bed"), ("ottoman king size", "bed"), ("end lift ottoman", "bed"), ("ottoman", "footstool"), ("storage ottoman", "footstool"), ("ottoman bench", "bench"),
            ("driving iron", "golf_irons"), ("utility iron", "golf_irons"), ("steam iron", "iron"),
            ("sds", "drill"), ("sds plus", "drill"), ("sds plus bits", "drill_bits"), ("ssd", "storage_drive"), ("ssds", "storage_drive"),
            ("spiral flute tap", "tap_and_die"), ("metric tap", "tap_and_die"), ("cold water tap", "tap"),
            ("120mm fan", "pc_cooling"), ("noctua fans", "pc_cooling"), ("argb fan", "pc_cooling"), ("cpu fan", "pc_cooling"), ("pc cooling", "pc_cooling"), ("aio cooler", "pc_cooling"),
            ("ceiling fan", "ceiling_fan"), ("100mm fan", "fan"), ("120mm extractor fan", "extractor_fan"),
            ("outdoor camera", "security_camera"), ("garden camera", "security_camera"), ("wifi camera", "security_camera"), ("security camera", "security_camera"), ("doorbell camera", "doorbell"),
            ("dash camera", "dash_cam"), ("digital camera", "camera"), ("canon camera", "camera"), ("trail camera", "camera"),
            ("short throw", "projector"), ("mobile workstation", "laptop"), ("workstation", "desktop_pc"), ("training bench", "weight_bench"), ("adjustable bench", "weight_bench"), ("garden bench", "garden_furniture"),
            ("tennis table", "game_table"), ("ear rings", "earrings"), ("vegetable chopper", "food_processor"), ("supersoft", "golf_balls"), ("supersoft blanket", "blanket"),
            ("camera drone", "drone"), ("fan oven", "oven"), ("paintable downlight", "lamp"),
            ("dress shirt", "shirt"), ("shirt dress", "dress"), ("band t shirt", "t_shirt"), ("resistance band", "resistance_band"), ("battery light", "lamp"),
            ("battery fairy lights", "string_lights"), ("motion sensor light", "lamp"), ("motion sensor", "motion_sensor"), ("thermos", "water_bottle"),
            ("vacuum flask", "water_bottle"), ("cordless vacuum", "vacuum_cleaner"), ("walking pad", "treadmill"), ("egg boiler", None), ("water boiler", "water_heater"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_many_of_anything_is_no_food_processor(self) -> None:
        for query, kind in (("multi coloured", None), ("multi pack", None), ("multi", None), ("multi coloured rug", "rug"), ("multi gym", "multi_gym"), ("multi tool", "multi_tool")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


class AWordThatFindsOnlyOthersTests(_Found):
    GUNS = _shop((
        ("Fixturon Hot Air Heat Gun", f"{TOOLS} > Heat Guns"), ("Sampleworks 18v Cordless Nail Gun", f"{TOOLS} > Nail Guns"),
        ("Testmark Hand Staple Gun", f"{TOOLS} > Staple Guns"),
    ))

    def test_what_every_title_says_with_another_word_before_it_is_another_thing(self) -> None:
        # "Water gun" had listed 134 nail guns, heat guns and staple guns.
        self.finds(self.GUNS, "water gun", "no such title")
        self.finds(self.GUNS, "nail gun", "Nail")

    def test_a_maker_the_shops_do_not_have_leaves_the_others(self) -> None:
        # "Zorvex" is no word of English: the guns are what is left to show, and the page says what it left out.
        self.finds(self.GUNS, "zorvex gun", "Gun")

    def test_a_word_that_names_its_kind_only_alone_asks_nothing_beside_others(self) -> None:
        for query in ("car cover", "disco ball", "beach ball"):
            with self.subTest(query=query):
                self.assertEqual(suggest_product_names(query), ())
        self.assertNotIn("phone case", suggest_product_names("bbq cover"))
        self.assertIn("ring", suggest_product_names("gold rng"))


class ALineOfProductsTests(_Found):
    TYRES = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tires > Automotive Tires"

    def test_a_tyre_by_its_line_and_no_other_thing_that_ends_in_the_word(self) -> None:
        # "Michelin pilot sport 4", "goodyear eagle f1" and "yokohama ice guard" ended on "No products found" with some 400 of them in stock.
        shop = _shop((
            *((f"Testmark Pilot Sport 4 SUV ( 315/30 R2{i} 111Y XL )", self.TYRES, "Car tyres") for i in range(1, 4)),
            *((f"Sampleworks Eagle F1 ( 225/4{i} R17 94W )", self.TYRES, "Car tyres") for i in range(1, 4)),
            ("Fixturon Go Air Sport", "Electronics > Audio > Audio Components > Headphones & Headsets > Headphones"),
            ("Fixturon Wooden Eagle", "Home & Garden > Decor > Figurines"),
        ))
        for query, words in (("pilot sport", "Pilot Sport"), ("testmark pilot sport", "Pilot Sport"), ("testmark pilot sport 4", "Pilot Sport"),
                             ("sampleworks eagle", "Eagle F1"), ("sampleworks eagle f1", "Eagle F1"), ("wooden eagle", "Wooden Eagle"), ("go air sport", "Go Air")):
            self.finds(shop, query, words)

    def test_a_line_of_tools_asks_which_of_them(self) -> None:
        # "Draper expert" had shown one in seven of its products: those whose shop gives no type.
        wrenches, pliers = f"{TOOLS} > Wrenches", f"{TOOLS} > Pliers"
        shop = _shop((
            *((f"Fixturon Expert {n}mm Combination Spanner", wrenches, "Spanners") for n in range(8, 12)),
            *((f"Fixturon Expert {n}mm Side Cutter Pliers", pliers, "Pliers") for n in (140, 160, 180)),
            ("Fixturon Expert", wrenches), ("Sampleworks Rabbit Hutch", "Animals & Pet Supplies > Pet Supplies"),
            ("Sampleworks Rabbit Hutch Cover", "Animals & Pet Supplies > Pet Supplies"),
        ))
        answer = select_provider_products_for_query("fixturon expert", shop, shown=12)
        self.assertEqual((answer.status, set(answer.ambiguous_product_families)), ("ambiguous_product_family", {"spanner", "pliers"}))
        # The thing a word names is still what the search is for: the hutch, not its cover.
        hutches = select_provider_products_for_query("rabbit hutch", shop, shown=12).selected_products
        self.assertEqual([product.title for product in hutches], ["Sampleworks Rabbit Hutch"])


    def test_a_product_that_says_every_word_is_in_its_own_answer(self) -> None:
        # A golf shoe is no answer to "shoes", and "footjoy premiere series" had shown 799 shoes, none of them one.
        shoes = "Apparel & Accessories > Shoes"
        shop = _shop((
            *((f"Testmark Premiere Series Tarlow {i} Golf Shoes", shoes, "Golf Shoes") for i in range(1, 5)),
            *((f"Testmark Street Shoes {i}", shoes, "Shoes") for i in range(1, 5)),
        ))
        for query, words in (("testmark premiere series", "Premiere"), ("testmark premiere", "Premiere"), ("shoes", "Street")):
            answer = select_provider_products_for_query(query, shop, shown=12)
            with self.subTest(query=query):
                self.assertTrue(answer.selected_products)
                self.assertTrue(all(words in product.title for product in answer.selected_products), [product.title for product in answer.selected_products])

    def test_words_that_products_of_several_kinds_say_ask_which(self) -> None:
        # "Cushion cut" is a stone's shape, and no cushion; "cushion zorvex" leaves the reading unsure. The rings and earrings that say both words
        # are the answer to either.
        jewelry = "Apparel & Accessories > Jewelry"
        shop = _shop((
            *((f"Fixturon Cushion Cut Zorvex Ring {i}", f"{jewelry} > Rings", "Rings") for i in range(1, 4)),
            *((f"Fixturon Cushion Cut Zorvex Stud Earrings {i}", f"{jewelry} > Earrings", "Earrings") for i in range(1, 4)),
            ("Sampleworks Velvet Cushion", "Home & Garden > Decor > Throw Pillows", "Cushions"),
        ))
        for query, code in (("cushion cut", "ambiguous_product_family"), ("cushion zorvex", "unsure_reading_answered_by_words")):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, shop, shown=12)
                self.assertEqual((answer.status, set(answer.ambiguous_product_families)), ("ambiguous_product_family", {"ring", "earrings"}))
                self.assertIn(code, answer.reason_codes)
        self.finds(shop, "velvet cushion", "Velvet Cushion")

    def test_a_thing_the_vocabulary_does_not_know_is_found_on_its_shelf(self) -> None:
        # "Scorecard holder" and "theraband flexbar" ended on "No products found" with four of each in stock.
        golf = "Sporting Goods > Outdoor Recreation > Golf"
        shop = _shop((
            *((f"{maker} Scorecard Holder", golf, "Golf") for maker in ("Testmark", "Sampleworks", "Fixturon")),
            ("Testmark Zorvex Rope", golf, "Golf"), ("Sampleworks Zorvex Rope", golf, "Golf"),
            *((f"Fixturon Flexbar {colour} Resistance", "Sporting Goods > Exercise & Fitness", "Fitness Equipment") for colour in ("Light", "Medium", "Heavy", "Extra")),
        ))
        self.finds(shop, "scorecard holder", "Scorecard Holder")
        self.finds(shop, "fixturon flexbar", "Flexbar")
        # Two that say the words are too few to say what it is for: "lamb for bedroom" is no cat tree with "Lamb Fleece".
        self.finds(shop, "zorvex rope")
        # A thing named beside other words is not what a title says far from them, and a thing alone is not what only says it.
        jackets = _shop(tuple((f"Testmark Scorecard Pocket Zorvex {i} with Pencil Holder", golf, "Golf") for i in range(1, 5)))
        self.finds(jackets, "scorecard holder")
        self.finds(jackets, "holder")

    def test_a_maker_s_line_may_end_in_a_thing_s_name(self) -> None:
        # "Hp smart tank", "logitech mx master 3s": the maker is said, and what it calls so is meant, two products of it too; without the maker
        # the word is the thing.
        printers, tanks = "Electronics > Print, Copy, Scan & Fax > Printers, Copiers & Fax Machines", "Animals & Pet Supplies > Pet Supplies > Fish Supplies > Aquariums"
        shop = _shop((
            *((f"Zorvex Smart Tank 7{i}05 Wireless All-in-One Colour Printer", printers, "Printers") for i in range(1, 3)),
            *((f"Testmark {i}0L Fish Tank", tanks, "Tanks") for i in range(1, 4)),
        ))
        self.finds(shop, "zorvex smart tank", "Smart Tank")
        titles = [product.title for product in select_provider_products_for_query("smart tank", shop, shown=12).selected_products]
        self.assertFalse([title for title in titles if "Printer" in title])

    def test_a_thing_s_own_word_is_no_line(self) -> None:
        # "Blue light glasses" had shown lamps of blue glass, "gas mask" a lapel's badge, "golf cart" the bags for one, for a few hours of 30
        # December 2026: nothing that says all the words is what the last one names.
        lamps = "Home & Garden > Lighting > Lighting Fixtures"
        shop = _shop((
            *((f"Fixturon Pendant Light {i}, blue, glasses shade", lamps, "Pendant Lights") for i in range(1, 6)),
            *((f"Testmark Reading Glasses +{i}", "Health & Beauty > Personal Care > Vision Care > Eyeglasses", "Reading Glasses") for i in range(1, 4)),
        ))
        titles = [product.title for product in select_provider_products_for_query("blue light glasses", shop, shown=12).selected_products]
        self.assertFalse([title for title in titles if "Fixturon" in title])

    def test_the_number_of_a_line_is_read_right_after_its_word(self) -> None:
        # "Michelin pilot sport 4" showed the 3 and the 5 too, and said nothing of it: a digit alone is somewhere in every title.
        shop = _shop(tuple((f"Testmark Pilot Sport {number} ( 315/30 R2{i} 11{i}Y 4PR )", self.TYRES, "Car tyres") for number in (3, 4, 5) for i in (1, 2)))
        for query, titles, left in (("testmark pilot sport 4", "Sport 4", ()), ("pilot sport 5", "Sport 5", ()), ("pilot sport 6", "Pilot Sport", ("6",)), ("pilot sport", "Pilot Sport", ())):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, shop, shown=12)
                self.assertTrue(answer.selected_products)
                self.assertTrue(all(titles in product.title for product in answer.selected_products), [product.title for product in answer.selected_products])
                self.assertEqual(answer.unmatched_query_terms, left)

    def test_a_size_and_a_count_are_no_number_of_a_line(self) -> None:
        # "Stress ball 3 pack" lost what says "3 Pack" first, and "converse size 5" said that no 5 was matched beside a size 5.
        toys = "Toys & Games > Toys"
        shop = _shop((
            ("Fixturon 3 Pack Stress Ball Ada", toys, "Fidget Toys"), ("Fixturon Stress Ball 3 Pack", toys, "Fidget Toys"), ("Fixturon Stress Balls (3 Pack)", toys, "Fidget Toys"),
        ))
        answer = select_provider_products_for_query("stress ball 3 pack", shop, shown=12)
        self.assertEqual((len(answer.selected_products), answer.unmatched_query_terms), (3, ()))
        for query, numbers in (
            ("pilot sport 4", (("sport", "4"),)), ("jordan 4 retro", (("jordan", "4"),)), ("mario kart 8 game", (("kart", "8"),)), ("chanel no 5 perfume", (("no", "5"),)),
            ("converse size 5", ()), ("trainers uk 5", ()), ("boys coat age 5", ()), ("stress ball 3 pack", ()), ("ravensburger 4 in a box", ()), ("corner sofa 5 seater", ()),
            ("gifts for 2", ()), ("batteries pack of 4", ()), ("toy for 3 year old", ()),
        ):
            with self.subTest(query=query):
                self.assertEqual(_numbers_of_a_line(query), numbers)

    def test_a_title_that_calls_itself_so_is_that_thing(self) -> None:
        # "Stress ball" found nothing with five in stock, since a football is what "ball" names; a pair of earrings is no disco ball.
        toys, balls, earrings = "Toys & Games > Toys", "Sporting Goods > Athletics > Soccer > Soccer Balls", "Apparel & Accessories > Jewelry > Earrings"
        shop = _shop((
            *((f"Fixturon {hero} Stress Ball \u2013 Anxiety Fidget Toy", toys, "Fidget Toys") for hero in ("Spider", "Robot", "Dino")),
            ("Testmark Bao Bun Squishy - Stress Ball Fun Fidget Toy", toys, "Fidget Toys"),
            *((f"Testmark Training Ball {i}", balls, "Balls") for i in (3, 4, 5)),
            *((f"Sampleworks Pink Disco Ball Hoop Earrings {i}", earrings, "Earrings") for i in (1, 2)),
        ))
        titles = [product.title for product in select_provider_products_for_query("stress ball", shop, shown=12).selected_products]
        self.assertEqual(len(titles), 4)
        self.assertTrue(all("Stress Ball" in title for title in titles), titles)
        shown = select_provider_products_for_query("disco ball", shop, shown=12).selected_products
        self.assertFalse([product.title for product in shown if "Earrings" in product.title])

    def test_what_comes_with_a_thing_is_not_its_name(self) -> None:
        # "Remote controls" had listed 36 lamps that come with one (look 199): the name of a title's product is in its first part, before a "with".
        words = ("remote", "control")
        for title, called in (
            ("Fixturon Universal Remote Control", True), ("Fixturon Universal Remote Controls \u2013 Black", True), ("Testmark Remote Control for TV", True),
            ("Testmark Remote Control In White", True), ("Testmark Stress-Free Remote-Control, 4 buttons", True),
            ("Testmark Square LED Ceiling Light with Remote Control - 4 Lights", False), ("Testmark LED pendant light, silver, CCT, remote control", False),
            ("Testmark Lounger Chair With Headrest and Remote Control", False), ("Testmark Remote Control Holder", False), ("Testmark Fan - Remote Control", False),
        ):
            with self.subTest(title=title):
                self.assertEqual(_is_titled_so(title, words), called)
        lamps, fans = "Home & Garden > Lighting > Lighting Fixtures", "Home & Garden > Household Appliances > Climate Control Appliances > Fans"
        shop = _shop((
            *((f"Fixturon LED Ceiling Light {name} with Remote Control", lamps, "Ceiling Lights") for name in ("Ada", "Bo", "Cy")),
            *((f"Testmark Tower Fan {name} with Remote Control", fans, "Fans") for name in ("Dee", "Ed", "Flo")),
            ("Sampleworks Crane Control", f"{TOOLS} > Hoists"),
        ))
        shown = select_provider_products_for_query("remote control", shop, shown=12)
        self.assertFalse([product.title for product in shown.selected_products if "with" in product.title])

    def test_things_of_several_kinds_that_call_themselves_so_are_asked_as_before(self) -> None:
        # "Golf vest" found sixteen, and none once the titles' own name was enough: gilets, tops and a sweatshirt call themselves so (look 200).
        tops, gilets = "Apparel & Accessories > Clothing > Shirts & Tops", "Apparel & Accessories > Clothing > Outerwear > Vests"
        shop = _shop((
            *((f"Fixturon Storm Golf Vest {n} - Navy", tops, "Golf") for n in ("One", "Two", "Three")),
            *((f"Testmark Lightweight Golf Vest In {colour}", gilets, "Gilets") for colour in ("Black", "Grey", "Navy")),
            *((f"Sampleworks Fleece Vest {i}", gilets, "Gilets") for i in (1, 2)),
        ))
        answer = select_provider_products_for_query("golf vest", shop, shown=12)
        self.assertTrue(answer.selected_products or answer.ambiguous_product_families)
        self.assertFalse([product.title for product in answer.selected_products if "Fleece" in product.title])

    def test_the_kinds_of_a_name_with_a_number(self) -> None:
        # Of "super mario 3" the kinds were told as if every one of its things had the number.
        shoes, lamps, hats = "Apparel & Accessories > Shoes", LIGHTS, "Apparel & Accessories > Clothing Accessories > Hats"
        rows = [*((f"Zorvex Quest Table Lamp {name}", lamps, "Table Lamps") for name in ("Ada", "Bo", "Cy")),
                *((f"Zorvex Quest {name} Hat", hats, "Hats") for name in ("Bobble", "Bucket")), ("Zorvex Quest Runner", shoes, "Shoes")]
        asked = lambda more=(): select_provider_products_for_query("zorvex quest 3", _shop((*rows, *more)), shown=12)  # noqa: E731
        self.assertEqual((asked().ambiguous_product_families, asked().unmatched_query_terms), (("lamp", "hat", "shoes"), ("3",)))
        # Where some have it, theirs alone.
        named = asked((("Zorvex Quest 3 Trainers", shoes, "Shoes"), ("Zorvex Quest 3 Beanie Hat", hats, "Hats")))
        self.assertEqual((set(named.ambiguous_product_families), named.unmatched_query_terms), ({"hat", "shoes"}, ()))

    def test_a_number_only_another_thing_has_is_said_back(self) -> None:
        # "Level 2" is told of a hard drive's locks: the spirit levels, and the note that none is a 2.
        drives, levels = "Electronics > Electronics Accessories > Computer Components > Storage Devices > Hard Drives", f"{TOOLS} > Levels"
        shop = _shop((
            *((f"Testmark Vault {i}TB | Secure Hard Drive | Level 2 Certified", drives, "Hard Drives") for i in (1, 2, 4)),
            *((f"{maker} Spirit Level", levels, "Levels") for maker in ("Fixturon Pocket", "Sampleworks Magnetic", "Testmark Box")),
        ))
        answer = select_provider_products_for_query("level 2", shop, shown=12)
        self.assertEqual(len(answer.selected_products), 3)
        self.assertTrue(all("Spirit Level" in product.title for product in answer.selected_products))
        self.assertEqual(answer.unmatched_query_terms, ("2",))

    def test_a_maker_s_words_most_of_its_products_say_together(self) -> None:
        shop = _shop((
            *((f"Testmark Kinergy Eco {i} ( 205/55 R1{i} 91V )", self.TYRES, "Car tyres") for i in range(5, 8)),
            ("Testmark Ventus Prime ( 205/55 R16 91V )", self.TYRES, "Car tyres"), ("Fixturon Kinergy Zorv 4s2", self.TYRES, "Car tyres"),
        ))
        fields = build_search_catalogue(shop).new_fields
        for others, kept in ((("kinergy", "4s2"), ("kinergy",)), (("zorv",), ()), (("kinergy", "eco", "zorv"), ("kinergy", "eco")), (("prime", "kinergy"), ("kinergy",))):
            with self.subTest(others=others):
                self.assertEqual(most_said_together(("testmark",), others, fields), kept)
        self.assertIsNone(most_said_together(("sampleworks",), ("kinergy",), fields))
        # A number alone is in no lookup: the maker's titles are read for it, and a "205/55" has no 55 of its own.
        numbered = build_search_catalogue(_shop((("Testmark 327 SL Trainers 205/55", self.TYRES), ("Testmark Runner", self.TYRES)))).new_fields
        self.assertEqual([most_said_together(("testmark",), (number,), numbered) for number in ("327", "55", "91")], [("327",), (), ()])


class NamesThatAreSaidOtherwiseTests(unittest.TestCase):
    def test_a_name_alone_is_what_people_mean_by_it(self) -> None:
        self.assertEqual(understand_product_query("sun shades").concept_id, "parasol")
        self.assertEqual(understand_product_query("garden sun shade").concept_id, "parasol")
        # The makers of the holders for a controller are no cable, and a pram's shade is no parasol of a garden.
        for query in ("cable guys", "cable guys phone holder", "cable guys batman holder"):
            with self.subTest(query=query):
                self.assertNotEqual(understand_product_query(query).concept_id, "cable")
        self.assertEqual([understand_product_query(query).concept_id for query in ("cushion cut", "tie neck")], [None, None])
        # A utility knife by the names it has in Britain, in a title too; its blades are for it, and a kitchen's knife is another thing.
        for query in ("stanley knife", "retractable knife", "trimming knife", "box cutter"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "utility_knife")
        for title, kind in (("Stanley 99E Original Retractable Blade Knife", "utility_knife"), ("Draper Retractable Trimming Knife", "utility_knife"), ("Stanley Knife Blades (Pack of 10)", None),
                            ("Fixturon 5 Piece Kitchen Knife Set", "knife_set")):
            with self.subTest(title=title):
                self.assertEqual("utility_knife" in annotate_product_concepts("", "", title), kind == "utility_knife")
        # The blades asked for are the blades, and no knife whose title says that it has one.
        for query in ("stanley knife blades", "box cutter blades", "utility knife blade"):
            with self.subTest(query=query):
                self.assertIsNone(understand_product_query(query).concept_id)
        shop = _shop(tuple((title, TOOLS) for title in ("Stanley 99E Original Retractable Blade Knife", "Draper Retractable Trimming Knife", "Stanley Knife Blades (Pack of 10)",
                                                        "Fixturon Box Cutter Blades 100 Pack")))
        for query, title in (("stanley knife blades", "Stanley Knife Blades (Pack of 10)"), ("box cutter blades", "Fixturon Box Cutter Blades 100 Pack")):
            with self.subTest(query=query):
                self.assertIn(title, [product.title for product in select_provider_products_for_query(query, shop, shown=12).selected_products])
        self.assertEqual(understand_product_query("usb cable").concept_id, "charging_cable")
        # A lamp named by half; a coffee table and a mirror with lights in them are what they are.
        for query, kind in (("led ceiling", "lamp"), ("rechargeable table", "lamp"), ("under cabinet", "lamp"), ("solar garden", "lamp"),
                            ("led coffee table", "table"), ("led mirror", "mirror"), ("garden table", "garden_furniture")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        # A phone, a tablet and earphones by their model alone, as "iphone 16" was one already; what is made for them is as it was.
        for query, kind in (("galaxy a56", "smartphone"), ("samsung a16", "smartphone"), ("galaxy z flip 6", "smartphone"), ("pixel 9 pro", "smartphone"),
                            ("redmi note 13", "smartphone"), ("galaxy tab s9", "tablet"), ("galaxy buds 3", "headphones"),
                            ("galaxy s25 case", "phone_case"), ("pixel 9 case", "phone_case"), ("samsung galaxy", None), ("samsung s90", None), ("pixel art", None)):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertIn("game", understand_product_query("super mario").tokens)
        self.assertNotIn("game", understand_product_query("super mario hat").tokens)


class TwoLettersTests(unittest.TestCase):
    def test_they_are_no_slip_of_a_product_s_name(self) -> None:
        # "Rtx 5060 ti" had been asked "Did you mean: tie?", "tp link deco" "tap?".
        for query in ("rtx 5060 ti", "tp link deco", "brother hl l2400dw"):
            with self.subTest(query=query):
                self.assertEqual(suggest_product_names(query), ())
        # Typed right they are the name's own, and three letters may be a slip.
        self.assertEqual(suggest_product_names("tv brakcet", covering=("brakcet",)), ("tv bracket",))
        self.assertEqual(suggest_product_names("dsk"), ("desk",))


class ThreeLettersAlikeTests(unittest.TestCase):
    def test_a_number_of_the_romans_and_a_size_stay_as_typed(self) -> None:
        for same in ("black ops iii", "henry viii", "aaa batteries", "xxxl hoodie", "rocky iv"):
            with self.subTest(query=same):
                self.assertEqual(normalize_greeklish_and_typos(same), same)
        self.assertEqual(normalize_greeklish_and_typos("coffeee table"), "coffee table")


if __name__ == "__main__":
    unittest.main()
