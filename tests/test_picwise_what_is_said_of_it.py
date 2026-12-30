"""What a search says of the thing it asks for, and what it says it is not to have (30 December 2026).

"Black iphone case" and "bathroom light black" named no product, "bed without mattress" asked for the beds with one, "a4 paper 500 sheets"
for bed linen and "u shaped sofa" for the L shaped ones. Invented names in the shops' own patterns.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import understand_product_query  # noqa: E402
from tests.test_picwise_words_of_30_december import _Found, _shop  # noqa: E402

CASES = "Electronics > Communications > Telephony > Mobile Phone Accessories > Mobile Phone Cases"
LIGHTS, BEDS = "Home & Garden > Lighting > Lighting Fixtures", "Furniture > Beds & Accessories > Beds & Bed Frames"
SOFAS, TABLES, CHAIRS = "Furniture > Sofas", "Furniture > Tables > Kitchen & Dining Room Tables", "Furniture > Office Furniture > Office Chairs"


class SaidOfItTests(_Found):
    SHOP = _shop((
        ("Fixturon Phone Case for iPhone 15 - Black", CASES, "Phone Cases"), ("Fixturon Phone Case for iPhone 15 - Red", CASES, "Phone Cases"),
        ("Sampleworks Bathroom Wall Light IP44 Black", LIGHTS, "Bathroom Lights"), ("Sampleworks Bathroom Wall Light Chrome", LIGHTS, "Bathroom Lights"),
        ("Fixturon L-Shaped Corner Sofa Grey", SOFAS, "Sofas"), ("Fixturon U Shaped Corner Sofa Grey", SOFAS, "Sofas"),
        ("Sampleworks Dining Table 6 Seater Oak", TABLES, "Dining Tables"), ("Sampleworks Dining Table Seats 4 White", TABLES, "Dining Tables"),
        ("Fixturon Round Dining Table & 2 Grey Velvet Brass Leg Chairs", TABLES, "Dining Tables"), ("Fixturon Extending Dining Table 8 - 10 Seater", TABLES, "Dining Tables"),
    ))

    def test_a_colour_after_a_name_is_no_other_thing(self) -> None:
        for typed in ("black iphone case", "iphone 15 case black"):
            self.finds(self.SHOP, typed, "15 - Black")
        self.finds(self.SHOP, "bathroom light black", "IP44 Black")
        self.finds(self.SHOP, "bathroom light ip44", "IP44")
        for typed in ("outdoor light switch", "black case", "black pencil case"):
            with self.subTest(typed=typed):
                self.assertIsNone(understand_product_query(typed).concept_id)
        self.assertEqual(understand_product_query("garden light solar panel").concept_id, "solar_panel")

    def test_sheets_that_are_counted_are_paper(self) -> None:
        for typed in ("a4 paper 500 sheets", "500 sheets a4 paper"):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, "printer_paper")
        self.assertEqual(understand_product_query("white sheets").concept_id, "bed_linen")

    def test_a_laptop_with_its_parts_is_a_laptop(self) -> None:
        for typed, kind in (
            ("16gb ram laptop i7 ssd", "laptop"), ("laptop i7 ssd", "laptop"), ("gaming pc rtx 4060 ssd", "desktop_pc"), ("laptop ssd", "storage_drive"),
            ("ssd for laptop", "storage_drive"), ("laptop ram 16gb", "ram_memory"), ("1000w router 1/2 inch", "wood_router"), ("wifi 6 router", "router"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, kind)

    def test_another_shops_name_is_no_other_thing(self) -> None:
        # It names no other product: the sofas, and the page says which words it could not match.
        self.finds(self.SHOP, "sofa john lewis", "Sofa")
        self.finds(self.SHOP, "dining table ikea", "Dining Table")

    def test_a_need_with_its_for_left_out(self) -> None:
        for typed in ("sofa small living room", "sofa bad back", "sofa heavy person", "sofa dog hair"):
            self.finds(self.SHOP, typed, "Sofa")
        for typed in ("sofa legs", "dining table slats"):
            self.finds(self.SHOP, typed)
        # Before the name a room is a need too, what is done there another thing: a "work bench" is no bench.
        self.finds(self.SHOP, "nursery sofa", "Sofa")
        for typed in ("work sofa", "hair sofa"):
            self.finds(self.SHOP, typed)

    def test_one_thing_by_two_names(self) -> None:
        for typed, kind in (
            ("loft bed", "high_sleeper"), ("chair bed", "sofa_bed"), ("sleeper chair", "sofa_bed"), ("pull out sofa", "sofa_bed"), ("sofa bed", "sofa_bed"),
            ("swimming costume", "swimwear"), ("board shorts", "swimwear"), ("work bench", None), ("office chair", "office_chair"), ("fancy dress costume", "costume"),
            ("credenza", "sideboard"), ("airer", "clothes_airer"), ("clothes horse", "clothes_airer"), ("rattle gun", "impact_wrench"), ("hedge cutter", "hedge_trimmer"),
            ("hose pipe", "garden_hose"), ("cot bed", "cot"), ("cot bed mattress", "mattress"), ("overcoat", "jacket"), ("boxer shorts", "underwear"), ("choker", "necklace"),
            ("gas cooker", "cooker"), ("anklet", "bracelet"), ("snapback", "hat"), ("turtle neck jumper", "sweater"), ("suspension trainer", None), ("wine cooler", "refrigerator"), ("high tops", "athletic_shoes"),
            ("standard lamp", "lamp"), ("wardrobe light", "lamp"), ("light oak wardrobe", "wardrobe"), ("lantern", "lamp"), ("candle lantern", "candle_holder"),
            ("flip flops", "sandals"), ("runners", "running_shoes"), ("combat trousers", "trousers"), ("occasional table", "table"),
            ("patio lights", "lamp"), ("patio table", "garden_furniture"), ("patio door", "door"), ("three piece suite", "sofa"), ("hall stand", "coat_stand"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, kind)

    def test_the_shape_of_a_letter(self) -> None:
        for typed in ("l shaped sofa", "l shape sofa", "l-shaped corner sofa"):
            self.finds(self.SHOP, typed, "L-Shaped")
        self.finds(self.SHOP, "u shaped sofa", "U Shaped")

    def test_a_table_for_so_many(self) -> None:
        for typed in ("dining table for 6", "dining table for six people", "dining table seats 6"):
            self.finds(self.SHOP, typed, "6 Seater")
        self.finds(self.SHOP, "dining table 4 seater", "Seats 4")
        self.finds(self.SHOP, "round table for 2", "& 2 Grey")
        for typed in ("8 seater dining table", "dining table for 10"):
            self.finds(self.SHOP, typed, "8 - 10")
        self.assertEqual(understand_product_query("changing table for 1 year old").filters, ("changing", "1", "year", "old"))


class TurnedRoundTests(unittest.TestCase):
    def test_a_kinds_name_turned_round_is_the_kind(self) -> None:
        for typed, kind in (
            ("boots walking", "hiking_boots"), ("black chair office", "office_chair"), ("fan bathroom", "extractor_fan"), ("jacket ski", "ski_jacket"),
            ("glasses reading", "reading_glasses"), ("bag golf", "golf_bag"), ("lamp desk", "lamp"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, kind)

    def test_other_pairs_stay_as_typed(self) -> None:
        for typed, kind in (("ram laptop", "laptop"), ("pot plant", "houseplant"), ("server rack", "server"), ("charm bracelet", "bracelet"), ("16gb ram pc", "desktop_pc")):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, kind)


class OneForAnotherTests(unittest.TestCase):
    def test_the_thing_is_what_is_asked_for_and_not_what_it_is_for(self) -> None:
        for typed, kind, filters in (
            ("stand for tv", "tv_stand", ()), ("rack for shoes", "shoe_storage", ("rack",)), ("strap for apple watch", "watch_strap", ("apple",)),
            ("black strap for my apple watch", "watch_strap", ("black", "apple")), ("lock for a bike", "bike_lock", ()), ("box for watches", "watch_box", ()),
            ("topper for mattress", "mattress_topper", ()), ("cartridge for hp printer", "ink_cartridge", ("hp",)), ("chair for desk", "office_chair", ()),
            ("shade for lamp", "lampshade", ()), ("frame for double bed", "bed", ("double",)),
        ):
            with self.subTest(typed=typed):
                reading = understand_product_query(typed)
                self.assertEqual((reading.concept_id, reading.filters), (kind, filters))

    def test_what_it_comes_in_says_nothing_of_it(self) -> None:
        for typed, kind in (("a bottle of perfume", "perfume"), ("roll of tape", "tape"), ("bunch of artificial flowers", "flowers"), ("pair of trainers", "athletic_shoes")):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).concept_id, kind)
        self.assertEqual(understand_product_query("a bottle of perfume").filters, ())
        shoes = _shop((("Fixturon Runner Trainers Black", "Apparel & Accessories > Shoes", "Trainers"), ("Sampleworks Trainers with a Spare Pair of Laces", "Apparel & Accessories > Shoes", "Trainers")))
        _Found.finds(self, shoes, "pair of trainers", "Trainers")

    def test_a_thing_named_by_itself_stays(self) -> None:
        for typed, kind, filters in (
            ("keyboard for ipad", "keyboard", ("ipad",)), ("case for iphone 15", "phone_case", ("iphone", "15")), ("lamp for bedroom", "lamp", ("bedroom",)),
            ("perfume for women", "perfume", ("women",)), ("hard drive for ps5", "storage_drive", ("ps5",)), ("sofa for small living room", "sofa", ("small", "living", "room")),
            ("pillow for bed", "pillow", ("bed",)), ("dress for wedding guest", "dress", ("wedding", "guest")),
        ):
            with self.subTest(typed=typed):
                reading = understand_product_query(typed)
                self.assertEqual((reading.concept_id, reading.filters), (kind, filters))


class AsItIsSpeltTests(unittest.TestCase):
    def test_two_words_typed_as_one(self) -> None:
        for typed, kind, filters in (
            ("diningtable", "table", ("dining",)), ("floorlamp", "lamp", ("floor",)), ("cornersofa grey", "sofa", ("corner", "grey")), ("bunkbeds", "bed", ("bunk",)),
            ("gamingchair", "chair", ("gaming",)), ("leatherjacket", "jacket", ("leather",)),
        ):
            with self.subTest(typed=typed):
                reading = understand_product_query(typed)
                self.assertEqual((reading.concept_id, reading.filters), (kind, filters))

    def test_a_word_of_its_own_stays_one(self) -> None:
        for typed in ("playstation", "starlight", "timberland", "understand", "homestead", "candlelight", "overcoat", "nightdress"):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).tokens, (typed,))

    def test_the_commonest_misspellings(self) -> None:
        for typed, kind, filters in (
            ("white draws", "chest_of_drawers", ("white",)), ("bycicle", "bicycle", ()), ("dril 18v", "drill", ("18v",)), ("red nail varnish", "nail_polish", ("red",)),
            ("bagpack", "backpack", ()), ("rugg", "rug", ()),
        ):
            with self.subTest(typed=typed):
                reading = understand_product_query(typed)
                self.assertEqual((reading.concept_id, reading.filters), (kind, filters))


class WithoutTests(_Found):
    SHOP = _shop((
        ("Fixturon Ottoman Bed Grey with Mattress", BEDS, "Beds"), ("Fixturon Ottoman Bed Grey - No Mattress", BEDS, "Beds"), ("Sampleworks Oak Bed", BEDS, "Beds"),
        ("Fixturon Mesh Office Chair with Arms", CHAIRS, "Office Chairs"), ("Sampleworks Armless Office Chair", CHAIRS, "Office Chairs"),
        ("Fixturon Plain Office Chair", CHAIRS, "Office Chairs"),
    ))

    def test_without_it_is_not_with_it(self) -> None:
        self.finds(self.SHOP, "bed without mattress", "No Mattress", "Oak Bed")
        self.finds(self.SHOP, "office chair without arms", "Armless", "Plain")
        self.finds(self.SHOP, "bed with mattress", "with Mattress")

    def test_no_is_asked_of_those_that_say_so(self) -> None:
        self.finds(self.SHOP, "bed no mattress", "No Mattress")
        for typed, filters in (("no show socks", ("no", "show")), ("no frost freezer", ("no", "frost"))):
            with self.subTest(typed=typed):
                self.assertEqual(understand_product_query(typed).filters, filters)


if __name__ == "__main__":
    unittest.main()
