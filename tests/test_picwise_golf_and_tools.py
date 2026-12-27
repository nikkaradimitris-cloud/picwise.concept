"""Golf and tools: words that name one thing on their own aisle and another elsewhere ("Golf and tools, 2026-12-28" in
docs/PICWISE_DECISION_CONTRACT.md)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for folder in (HERE, ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query
from picwise_nlu.product_concepts import broader_concepts, get_product_concepts
from picwise_providers.contracts import ProviderProduct
from picwise_providers.product_condition import non_new_words_in_text
from picwise_providers.search_selection import select_provider_products_for_query
from picwise_search.general_words import general_search
from test_picwise_price_first import _ean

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
            ("Odyssey Golf Chipper - Hand:Right", "golf_chipper"),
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
            ("Sun Mountain Club Glider Meridian - Green/Black", "golf bags", "golf_travel_cover"),
            ("Brand Fusion 15ft Golf Ball Retriever", "golf accessory sets", "golf_ball_retriever"),
            ("Brand Fusion Mixed Bamboo Golf Tees Supersized Bulk Pack 69mm & 47mm", "golf tees", "golf_tees"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, f"{GOLF} > {shelf}"), {kind})

    def test_what_goes_with_golf_is_none_of_it(self) -> None:
        for title in (
            "Under Armour Drive Pro Hybrid Golf Hoodie - Black/White",
            "Brand Fusion Clikka Golf Ball Bag",
            "Callaway Clubhouse Golf Shag Bag",
            "Hillman Golf Deluxe Trolley Seat",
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
        # What a "Power Tools" says of a drill it still says, and a lamp on the shelf of work lights is one.
        self.assertEqual(kinds("DeWalt DCK2050 18v XR Cordless Brushless Combi Drill and Impact Driver", "hardware > tools", "Power Tools"), {"drill"})
        self.assertEqual(kinds("Lighthouse Elite Mini LED Pocket Clip Lamp", "hardware > tools > work lights", "DIY"), {"work_light"})
        self.assertEqual(kinds("Adidas Power Tube Level 1", "sporting goods > exercise & fitness > exercise bands", "Fitness Equipment"), {"resistance_band"})
        self.assertEqual(kinds("TheraBand Resistance Band Light - 3m", "sporting goods > exercise & fitness > exercise bands", "Fitness Equipment"), {"resistance_band"})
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


class AHomesTitlesTests(unittest.TestCase):
    """What else the shops sell and no kind named, 27 December 2026."""

    def test_a_kind_of_their_own(self) -> None:
        for title, shelf, kind in (
            ("Arlo Carved Door Cabinet in Solid Mango Wood", "furniture > cabinets & storage > storage cabinets & lockers", "storage_cabinet"),
            ("Memory Foam Topper with CoolMax Zip Cover - 1-inch", "furniture > beds & accessories > mattress pads", "mattress_topper"),
            ("Harry Potter Blue and Grey Hooded Bathrobe", "apparel & accessories > clothing > sleepwear & loungewear > robes", "dressing_gown"),
            ("1960s Vintage Trifari Gold Leaf Brooch", "apparel & accessories > jewelry > brooches & lapel pins", "brooch"),
            ("American Skull Lapel Pin Badge", "apparel & accessories > jewelry > brooches & lapel pins", "pin_badge"),
            ("Disney Dumbo Printed Scarf - Pink", "apparel & accessories > clothing accessories > scarves & shawls", "scarf"),
            ("NET1 Arena Basketball Hoop", "sporting goods > athletics > basketball > basketball hoops", "basketball_hoop"),
            ("Hillman 6ft x 4ft Aluminium Folding Football Goal", "sporting goods > athletics > soccer > soccer goals", "football_goal"),
            ("Air League Match Indoor Table Tennis Table Black", "sporting goods > indoor games > ping pong > ping pong tables", "game_table"),
            ("York 4 x 5kg Cast Iron 1\" Weight Plates", "sporting goods > exercise & fitness > weight lifting > free weights", "weight_plates"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf, ""), {kind})

    def test_a_cabinet_that_says_which_is_that_one(self) -> None:
        for title, shelf, kind in (
            ("Oak Sideboard Storage Cabinet with 3 Drawers", "buffets & sideboards", {"sideboard"}),
            ("Bookcase Storage Cabinet", "bookcases & standing shelves", {"bookcase", "shelving"}),
            ("Shoe Storage Cabinet", "storage cabinets & lockers", {"shoe_storage"}),
            ("TV Storage Cabinet Unit", "entertainment centers & tv stands", {"tv_stand"}),
            ("Tall Bathroom Storage Cabinet", "bathroom vanity units", {"bathroom_cabinet"}),
            ("Metal Filing Storage Cabinet", "filing cabinets", {"filing_cabinet"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, f"furniture > cabinets & storage > {shelf}", ""), kind)

    def test_their_searches(self) -> None:
        for query, kind, more in (
            ("storage cabinet", "storage_cabinet", ()),
            ("drinks cabinet", "storage_cabinet", ("drinks",)),
            ("tv cabinet", "tv_stand", ()),
            ("kitchen cabinet", "kitchen_unit", ()),
            ("mattress topper", "mattress_topper", ()),
            ("dressing gown", "dressing_gown", ()),
            ("scarf print dress", "dress", ("scarf", "print")),
            ("football goal", "football_goal", ()),
            ("ceiling fan with light", "ceiling_fan", ("light",)),
        ):
            with self.subTest(query=query):
                read = understand_product_query(query)
                self.assertEqual((read.concept_id, tuple(read.filters)), (kind, more))
        # Radiators are a kind since 2026-12-28 ("Everyday words"); what they are made of is still no iron.
        self.assertEqual(understand_product_query("cast iron radiator").concept_id, "radiator")
        for query in ("larder", "cake topper", "badge"):
            with self.subTest(query=query):
                self.assertIsNone(understand_product_query(query).concept_id)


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
            # The titles say "Loft:3Wood 15*" and "Loft:4Hybrid 20*"; "3 wood" alone had answered with every loft.
            ("taylormade 3 wood", "fairway_wood", ("taylormade", "3wood")),
            ("3 wood", "fairway_wood", ("3wood",)),
            ("callaway 4 hybrid", "golf_hybrid", ("callaway", "4hybrid")),
            ("5 iron", "golf_irons", ("5",)),
            ("7 iron golf club", "golf_irons", ("7",)),
            ("cart bag", "golf_bag", ("cart",)),
            ("stand bag", "golf_bag", ("stand",)),
            ("garmin golf gps watch", "watch", ("garmin", "golf")),
            ("titleist pro v1 balls", "golf_balls", ("titleist", "pro", "v1")),
            ("golf waterproof bag", "golf_bag", ("waterproof",)),
            ("golf stand bag", "golf_bag", ("stand",)),
            ("golf ball retriever", "golf_ball_retriever", ()),
            ("sand wedge", "golf_wedge", ("sand",)),
            ("putter grip", "golf_grip", ("putter",)),
            ("left handed golf clubs", "golf_club", ("left", "hand")),
            ("titleist pro v1", "golf_balls", ("titleist", "pro", "v1")),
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
            ("door wedge", "door"),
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
        for query in ("2026 planner", "harry potter", "range rover", "good vibes", "vince camuto", "planet", "mullet"):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query)[0], "")
        # One to write in, a kind of its own since 27 December 2026: neither a steel rule nor a laptop.
        for query in ("ruled notebook", "hardcover notebook"):
            self.assertEqual(self.reads(query)[0], "notebook")
        self.assertEqual(self.reads("vince camuto perfume")[0], "perfume")
        self.assertNotEqual(self.reads("microwave safe bowl")[0], "safe")
        # A name of two words typed as one is that name, and a plural asks for what the singular asks.
        self.assertEqual(self.reads("pillowcase")[0], "pillowcase")
        self.assertEqual(self.reads("harddisk"), ("storage_drive", ("hdd",)))
        self.assertEqual(self.reads("whisky glasses"), ("glassware", ("whisky",)))
        self.assertEqual(self.reads("dining benches"), self.reads("dining bench"))

    def test_golf_alone_and_golf_clubs_ask_which(self) -> None:
        self.assertIn("golf balls", general_search("golf").searches)
        self.assertEqual(general_search("Golf clubs").searches[0], "golf club set")
        self.assertIsNone(general_search("ladies golf clubs"))

    def test_a_golf_makers_name_alone_asks_what(self) -> None:
        self.assertEqual(general_search("Callaway").searches[0], "callaway golf driver")
        self.assertEqual(general_search("titleist golf").searches[0], "titleist golf balls")
        self.assertEqual(general_search("Scotty Cameron").searches, ("scotty cameron putter",))
        self.assertEqual(general_search("ping golf").searches[0], "ping golf driver")
        # Makers of other things too.
        for query in ("mizuno", "wilson", "cobra", "ping", "callaway golf bag"):
            self.assertIsNone(general_search(query), query)


def _golf(*rows: tuple[str, str]):
    """(title, Google's shelf of golf) rows as Discount Golf Store's, cheapest first."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"g{number}", title=title, brand="Fixturon", category_text="Golf",
            product_url=f"https://fixture.example.invalid/out/g{number}", image_url=f"https://fixture.example.invalid/img/g{number}.jpg",
            price_text=f"{20 + number}.00", availability_text="in stock", currency="GBP",
            raw={"merchant_name": "Fixture Golf", "product_type": "Golf", "google_product_category": f"Sporting Goods > Outdoor Recreation > Golf > {shelf}",
                 "ean": _ean(500000090000 + number)},
        )
        for number, (title, shelf) in enumerate(rows, start=1)
    )


CLUBS = _golf(
    ("Fixturon Kids Golf UL39 Sand Wedge - Left Hand", "Golf Clubs"),
    ("Fixturon Kids Golf UL42 Driver", "Golf Clubs"),
    ("Fixturon Junior Complete Golf Set (Ages 5-8)", "Golf Clubs"),
    ("Fixturon Opus Golf Wedge - Hand:Right-Loft:56.10, S-Grind", "Golf Clubs"),
    ("Fixturon Jaws Golf Wedge - Hand:Left-Loft:60.08", "Golf Clubs"),
    ("Fixturon Max Golf Driver - Hand:Right-Loft:10.5*", "Golf Clubs"),
    ("Fixturon Reva Women's Golf Driver - Hand:Right-Loft:12.0*-Flex:Ladies", "Golf Clubs"),
    ("Fixturon Tour Package Set - Hand:Right", "Golf Clubs"),
    ("Fixturon Tour Golf Balls - White Dozen", "Golf Balls"),
    ("Fixturon Rogue Golf Fairway Wood - Hand:Right-Loft:3Wood 15*-Flex:Stiff", "Golf Clubs"),
    ("Fixturon Rogue Golf Fairway Wood - Hand:Right-Loft:5Wood 18*-Flex:Stiff", "Golf Clubs"),
)


class GolfsAnswersTests(unittest.TestCase):
    def _found(self, query: str, *marks: str) -> None:
        with self.subTest(query=query):
            answer = select_provider_products_for_query(query, CLUBS, shown=12)
            titles = [product.title for product in answer.selected_products]
            self.assertEqual(len(titles), len(marks), titles)
            for mark in marks:
                self.assertTrue(any(mark in title for title in titles), f"{mark}: {titles}")

    def test_a_childs_club_answers_a_search_that_says_a_child(self) -> None:
        self._found("golf driver", "Max Golf Driver", "Reva")
        self._found("junior golf set", "Junior Complete")
        self._found("golf club set", "Tour Package Set")
        self._found("kids golf clubs", "Sand Wedge", "UL42 Driver", "Junior Complete")

    def test_whom_a_club_is_for(self) -> None:
        self._found("mens golf driver", "Max Golf Driver")
        self._found("ladies golf driver", "Reva")

    def test_a_wedge_by_its_loft(self) -> None:
        self._found("sand wedge", "56.10")
        self._found("lob wedge", "60.08")
        self._found("left handed golf wedge", "Jaws")

    def test_a_wood_by_its_number(self) -> None:
        self._found("3 wood", "Loft:3Wood")
        self._found("fixturon 5 wood", "Loft:5Wood")
        self._found("fairway wood", "Loft:3Wood", "Loft:5Wood")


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
