"""The ordinary words of clothes, lights, jewellery, beauty, rooms and gardens ("Everyday words, 2026-12-28" in
docs/PICWISE_DECISION_CONTRACT.md). The titles are written as the shops write theirs, 27 December 2026."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for folder in (HERE, ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_nlu.common_words import SPELT_RIGHT
from picwise_nlu.concept_understanding import (
    ACCESSORY_MARKER, CAMPING_MARKER, JUNIOR_MARKER, RIDING_MARKER, UNCERTAIN_MARKER, annotate_product_concepts, understand_product_query,
)
from picwise_nlu.everyday_words import kind_of_a_set, name_of, second_kind
from picwise_nlu.product_concepts import broader_concepts, get_product_concepts_by_id
from picwise_providers.ai_shelves import checked_kinds, key_of
from picwise_providers.brand_list import BrandAnswer, BrandReader, build_brand_list
from picwise_providers.contracts import ProviderProduct
from picwise_providers.search_selection import select_provider_products_for_query
from picwise_providers.title_colours import first_colours
from picwise_search.general_words import general_search
from test_picwise_price_first import _ean

CLOTHES = "Apparel & Accessories > Clothing > "
JEWELLERY = "Apparel & Accessories > Jewelry > "
LIGHTS = "Home & Garden > Lighting"
SCENTS = "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne"


def kinds(title: str, category: str, product_type: str = "") -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


def a(kind: str) -> set[str]:
    return set(broader_concepts(kind))


class ClothesTests(unittest.TestCase):
    def test_a_garment_is_read_by_the_noun_its_name_ends_with(self) -> None:
        for title, shelf, kind in (
            ("Navy Heritage Knit Short - UK L", "Activewear", "shorts"),
            ("Black Jersey Sequin Trouser - 8", "Pants", "trousers"),
            ("Popper Sweatpant - Yonder - XL / Regular", "Activewear", "joggers"),
            ("Black Baby Tank - M", "Shirts & Tops", "tank_top"),
            ("Green Animal Tiered Hem Top - 8", "Shirts & Tops", "top"),
            ("White Puff Sleeve Blouse - 16", "Shirts & Tops", "blouse"),
            ("Gym Desert Garden Crop Top - L / White", "Activewear", "crop_top"),
            ("White Long Line Bra Top - XS", "Activewear", "sports_bra"),
            ("Grey Marl 1/4 Zip With Yarn Dye Cuff - 3XL", "Shirts & Tops", "quarter_zip"),
            ("Training Tights - Grey - Grey / XS", "Activewear", "tights"),
            ("Tennis Unitard - S", "One-Pieces > Bodysuits & Unitards", "bodysuit"),
            ("Retro Jersey - Black - Black / S", "Activewear", "jersey"),
            ("Women\u2019s Denim Dungarees - Dark Wash", "One-Pieces > Overalls", "dungarees"),
            ("Satin PJ Shirt - Black / XS", "Sleepwear & Loungewear > Loungewear", "pyjamas"),
            ("Christmas Santa Jumper-MED", "Shirts & Tops", "sweater"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, CLOTHES + shelf), a(kind))

    def test_the_shops_own_type_does_not_stand_in_the_way(self) -> None:
        self.assertEqual(kinds("Milano Denim Blue Jeans", CLOTHES + "Pants", "suits"), a("jeans"))
        self.assertEqual(kinds("Skull & Bones Black Tee", CLOTHES + "Shirts & Tops", "shirt"), a("t_shirt"))
        self.assertEqual(kinds("Royal Waistcoat", CLOTHES + "Outerwear > Vests", "suit"), a("waistcoat"))

    def test_a_shade_after_the_name_is_a_colour(self) -> None:
        for title in ("Seeker Organic Cotton Hoodie Bottle Green/XS", "Landmark Cotton Blend Hoodie Sky Blue/3XL"):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, CLOTHES + "Shirts & Tops", "Men's Tops"), a("hoodie"))
        self.assertEqual(name_of("Landmark Cotton Blend Hoodie Burnt Orange/M"), "Landmark Cotton Blend Hoodie")

    def test_a_shop_that_types_its_slogans_by_the_garment(self) -> None:
        novelty = "Novelty T-Shirts"
        self.assertEqual(kinds("Suits Suck classic fit.", CLOTHES + "Shirts & Tops", novelty), a("t_shirt"))
        self.assertEqual(kinds("Water Polo - Drowning Horses male t-shirt.", CLOTHES + "Shirts & Tops", novelty), a("t_shirt"))
        self.assertEqual(kinds("London Real hoodie.", CLOTHES + "Shirts & Tops", novelty), a("hoodie"))

    def test_a_slogan_does_not_hide_the_garment_after_it(self) -> None:
        # Look 174 of 30 December 2026: 614 of one shop's T-shirts, jumpers and hoodies were accessories "for" something.
        for title, shelf, kind in (
            ("I Do It for the Ho's Funny Christmas T-Shirt - Black / S", "Shirts & Tops", "t_shirt"),
            ("I Have a Big Package for You Funny Christmas Jumper - Maroon / S", "Shirts & Tops", "sweater"),
            ("Beggin' For A Peggin Funny Camping Hoodie - S / Maroon", "Shirts & Tops", "hoodie"),
            ("Say Eye, Spell Map, Say Ness Funny T-Shirt - Royal / S", "Shirts & Tops", "t_shirt"),
            ("Parley Mission Kit Run for the Oceans Short - Green - Green / S", "Shorts", "shorts"),
            ("HUGO - San Peter Knit Polo Shirt - Light Pastel Green", "Shirts & Tops", "polo_shirt"),
            ("Black Velvet Lace Top With Tie Back - Black / 10", "Shirts & Tops", "top"),
            ("Black Mellor Textured Knit Vest with Tipping - XS", "Outerwear > Gilets", "sweater"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, CLOTHES + shelf), a(kind))
        # Its print, its line or whom it is for may come after it, and a shop may file it among the hats.
        for title, shelf, kind in (
            ("Men's Technical Runner Tee Dynamic - Light Grey - S", "Activewear", "t_shirt"),
            ("Champion Sweatshirt Small Script Logo Embroidery - Navy - Navy / XL", "Shirts & Tops", "sweatshirt"),
            ("EQT 90s Track Pants Mens - Black - Black / S", "Activewear", "joggers"),
            ("Acceptable At The Time DISCO! Heavy Organic Cotton Embroidered Hoodie Black/2XL", "", "hoodie"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, CLOTHES + shelf if shelf else CLOTHES[:-3] + " Accessories > Hats"), a(kind))
        self.assertEqual(kinds("Heavy Hoodie Beanie Hat Black", CLOTHES[:-3] + " Accessories > Hats"), a("hat"))
        for title in ("T-Shirt Dress Black", "Hoodie Blanket Grey", "T-Shirt Folder Board"):
            with self.subTest(title=title):
                self.assertTrue(kinds(title, "Apparel & Accessories > Clothing").isdisjoint({"t_shirt", "hoodie"}))
        # What is for a garment, or comes with one, is not it; and a bed for camping stays apart from beds.
        for title in ("Wooden Hanger for Dress Shirt", "Iron On Patches for a Denim Jacket", "Midi Dress with Crop Top", "Lint Roller for Jumpers",
                      "Fur Trim for Parka Coat", "Replacement Hood for a Long Winter Coat", "Gift Set for Dad - Mug & Shirt"):
            with self.subTest(title=title):
                self.assertTrue(kinds(title, CLOTHES + "Shirts & Tops").isdisjoint({"shirt", "jacket", "crop_top", "sweater"}))
        self.assertIn(CAMPING_MARKER, kinds("Folding Camping Bed", "Sporting Goods > Outdoor Recreation > Camping & Hiking > Camp Furniture > Camp Beds"))

    def test_a_set_of_clothes_is_a_set_whatever_piece_it_names(self) -> None:
        sets = CLOTHES + "Outfit Sets"
        self.assertEqual(kinds("Women\u2019s Black Matching Top & Shorts Set - XS / XS", sets), {"co_ord"})
        self.assertEqual(kinds("Men's 1/4 Zip With Dye Cuff Tracksuit Set - S / XL", sets), {"tracksuit"})
        self.assertIsNone(kind_of_a_set(sets, "Black Velour Hoodie"))
        self.assertIsNone(kind_of_a_set(CLOTHES + "Shorts", "Pack of 2 Shorts Set"))

    def test_shoes_called_blazer_are_shoes(self) -> None:
        self.assertEqual(kinds("Nike Blazer Mid 77 - 42 / White", "Apparel & Accessories > Shoes"), a("athletic_shoes"))
        self.assertEqual(kinds("Wool Blazer Navy", CLOTHES + "Outerwear > Coats & Jackets"), a("blazer"))
        self.assertEqual(understand_product_query("nike blazer").concept_id, "athletic_shoes")

    def test_sports_clothes_keep_their_kind_where_the_ai_files_them(self) -> None:
        title, brand, raw = "Navy Heritage Knit Short", "Sampleworks", {"product_type": ""}
        key = key_of(title, brand, raw)
        for kind in ("shorts", "trousers", "t_shirt", "shirt", "sweater"):
            with self.subTest(kind=kind):
                table = {key: "Apparel & Accessories > Clothing > Activewear"}
                self.assertEqual(checked_kinds(frozenset({kind}), title=title, brand=brand, raw=raw, table=table), {kind})


class LightsTests(unittest.TestCase):
    def test_a_light_named_by_how_it_hangs(self) -> None:
        for title in (
            "Empire 4Lt Flush - Chrome Metal & Clear Crystal", "Louisiana Pendant - Chrome Metal & Clear Lens",
            "Alex 183cm Outdoor Post - Silk Black Metal & Glass, IP44", "Andretti 2Lt Wall Light-Antique Brass & Ivory String Fabric",
            "Claw Touch Table Lamp- Chrome Metal, Acrylic & Frosted Glass", "Punch 5Lt Multi - Drop - Black Metal",
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, LIGHTS), {"lamp"})
        self.assertEqual(kinds("Sampleworks LED Garden Spike 5W Modern Style Cool White", LIGHTS + " > In-Ground Lights", "Lighting"), {"lamp"})

    def test_what_goes_with_a_light_is_none(self) -> None:
        for title in ("AeroTube Reflector 150mm (6\")", "300mm Paintable Ceiling Mount in White", "Dale Pendant Cord Set in Pewter"):
            with self.subTest(title=title):
                self.assertNotIn("lamp", kinds(title, LIGHTS + " > Lighting Fixtures", "Lighting"))

    def test_a_track_lights_kit_is_the_light_and_its_connector_none(self) -> None:
        shelf = LIGHTS + " > Track Lighting"
        self.assertEqual(kinds("Sampleworks Cayo 5 Head 2 x 0.8m Track Light Kit in White", shelf), {"lamp"})
        for title in ("Sampleworks Track Light Connector White", "Sampleworks Track Light Live End Black", "Sampleworks Track Lighting Rail 1m"):
            with self.subTest(title=title):
                self.assertNotIn("lamp", kinds(title, shelf))

    def test_string_lights_are_their_own_kind(self) -> None:
        shelf = LIGHTS + " > Light Ropes & Strings"
        for title in ("Festive 7ft Christmas Tree Compact Lights 1000 LEDs", "Lyyt 5 Metre Festoon Light (10 Lights)", "Festive Glow-Worm Lights LED 18.7m String Light"):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf, "Lighting"), {"string_lights"})
        for query, words in (("fairy lights", ()), ("christmas tree lights", ("christmas", "tree")), ("festoon lights", ("festoon",))):
            with self.subTest(query=query):
                self.assertIsNone(general_search(query))
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, tuple(reading.filters)), ("string_lights", words))

    def test_a_ceiling_fan_with_a_light_is_a_fan(self) -> None:
        title, shelf = "42-Inch Walnut Finish Ceiling Fan Light with Six Blades", LIGHTS + " > Lighting Fixtures > Ceiling Light Fixtures"
        self.assertEqual(kinds(title, shelf, "Ceiling Fan Lights"), a("ceiling_fan"))
        raw = {"product_type": "Ceiling Fan Lights"}
        table = {key_of(title, "", raw): shelf}
        self.assertEqual(checked_kinds(a("ceiling_fan"), title=title, brand="", raw=raw, table=table), a("ceiling_fan"))

    def test_a_ceiling_an_extractor_and_a_ventilation_fan_are_three_kinds_of_fan(self) -> None:
        """"Ceiling fan" held wall and ceiling extractor fans, and "fan" 620 that move a building's air, for up to £8,226."""
        fans, trade = "Home & Garden > Household Appliances > Climate Control Appliances > Fans", "Hardware > Heating, Ventilation & Air Conditioning"
        for title, shelf, kind in (
            ("Fixturon White Wall & Ceiling Extractor Fan - 100mm", fans + " > Ventilation Fans", "extractor_fan"),
            ("Fixturon CV2GIP dMEV Continuous Extract Fan", fans + " > Ventilation Fans", "extractor_fan"),
            ("Fixturon Silent Bathroom Extractor Fan 100mm 4 - Timer", fans + " > Ventilation Fans", "extractor_fan"),
            ("Fixturon K200M Centrifugal Duct Fan AC Motor - 200mm/8", fans + " > Ventilation Fans", "ventilation_fan"),
            ("Fixturon T-Series Range 6 Wall Fan", fans + " > Ventilation Fans", "ventilation_fan"),
            ("Fixturon Slim 125 EC Box Fan - 125mm", fans + " > Ventilation Fans", "ventilation_fan"),
            ("Fixturon Compact Plate Axial Fan Three Phase AC - 350mm", fans + " > Wall Mount Fans", "ventilation_fan"),
            ("Fixturon Clearflow Roof Fan Three Phase AC - 500mm", trade, "ventilation_fan"),
            ("Fixturon LED ceiling fan, white, quiet", fans + " > Ceiling Fans", "ceiling_fan"),
            ("Fixturon Fan with light, black, remote control", fans + " > Ceiling Fans", "ceiling_fan"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf), a(kind))
        for title, shelf in (("Fixturon 400mm Wall Fan (16 Inch)", " > Wall Mount Fans"), ("16-Inch 5-Blade Pedestal Fan - Black", " > Desk & Pedestal Fans")):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, fans + shelf), {"fan"})
        for query, kind, words in (
            ("extractor fan", "extractor_fan", ()), ("bathroom extractor fan", "extractor_fan", ("bathroom",)), ("bathroom fan", "extractor_fan", ("bathroom",)),
            ("inline duct fan", "ventilation_fan", ("inline", "duct")), ("roof fan", "ventilation_fan", ("roof",)),
            ("ceiling fan", "ceiling_fan", ()), ("ceiling fan with light", "ceiling_fan", ("light",)),
            ("fan", "fan", ()), ("kitchen extractor", "cooker_hood", ()), ("kitchen extractor fan", "cooker_hood", ()), ("case fan", "pc_cooling", ("fan",)),
        ):
            with self.subTest(query=query):
                read = understand_product_query(query)
                self.assertEqual((read.concept_id, tuple(read.filters)), (kind, words))


class JewelleryTests(unittest.TestCase):
    def test_each_piece_by_its_noun(self) -> None:
        for title, shelf, kind in (
            ("White Topaz Pebble Pendant", "Charms & Pendants", "necklace"),
            ("Alexandrite Ember Charm", "Charms & Pendants", "charm"),
            ("Amethyst Small Huggie Hoops", "Earrings", "earrings"),
            ("Diamond Cut Belcher Chain", "Necklaces", "necklace"),
            ("Azure Blue Conway 9ct Yellow Gold and Stingray Leather Bracelet Gift Wrapped (Paper & Bow) +\u00a31.50", "Watches", "bracelet"),
            ("Surgical Steel Jewelled Drop Internally Threaded Screw Fit Labret Stud - Silver", "Body Jewelry", "body_jewellery"),
        ):
            with self.subTest(title=title):
                shelf = shelf.replace("Body Jewelry", "Body Jewellery")
                self.assertEqual(kinds(title, JEWELLERY + shelf), a(kind))

    def test_a_set_of_jewellery(self) -> None:
        for title in ("Flower Necklace & Ring Set - Silver / Gold", "Hoop Earrings Bundle - Gold / Silver", "Birth Star Set Jewellery - Aries"):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, JEWELLERY + "Jewelry Sets"), {"jewellery_set"})

    def test_piercings_are_asked_for_by_where_they_go(self) -> None:
        for query, word in (("belly bar", "belly"), ("septum ring", "septum"), ("labret", "labret"), ("tongue bar", "tongue"), ("tragus earring", "tragus")):
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, tuple(reading.filters)), ("body_jewellery", (word,)))


class BeautyTests(unittest.TestCase):
    def test_edt_and_edp_say_which_perfume(self) -> None:
        self.assertEqual(kinds("Cool Water 75ml EDT Spray", SCENTS), a("eau_de_toilette"))
        self.assertEqual(kinds("Pour Femme Gift Set 50ml EDP + 50ml Body Lotion + Shower Gel", SCENTS), a("eau_de_parfum"))
        self.assertEqual(understand_product_query("sauvage edt").concept_id, "eau_de_toilette")
        self.assertEqual(understand_product_query("black opium edp 50ml").concept_id, "eau_de_parfum")

    def test_for_her_does_not_hide_the_perfume(self) -> None:
        self.assertEqual(kinds("Sample Jeans For Her Eau de Parfum 30ml Spray", SCENTS), a("eau_de_parfum"))

    def test_mists_soaps_and_creams(self) -> None:
        shelf = "Health & Beauty > Personal Care > Cosmetics > "
        for title, category, kind in (
            ("Lovely Sheer Body Mist 250ml Spray", shelf + "Bath & Body", "body_mist"),
            ("Oats & Honey Soap - Handmade", shelf + "Bath & Body > Bar Soap", "soap"),
            ("Retinol 4% Serum for Fine Lines (30ml)", shelf + "Skincare", "serum"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, category), a(kind))


class HomeAndGardenTests(unittest.TestCase):
    def test_things_with_no_name_until_now(self) -> None:
        for title, category, kind in (
            ("Sensi Bloom A & B", "Home & Garden > Lawn & Garden > Gardening > Fertilizers", "fertiliser"),
            ("HR-15 Humidifier & Digital Humidistat", "Home & Garden > Household Appliances > Climate Control Appliances > Humidifiers", "humidifier"),
            ("Tailored sofa cover for the Toast Sofa Bed", "Home & Garden > Decor > Slipcovers", "sofa_cover"),
            ("Vernon Upholstered Daybed in Oak", "Furniture", "bed"),
            ("Dual-Ply Knee Sleeves - 3XL", "Health & Beauty > Healthcare > Supports & Braces", "joint_support"),
            ("Brushed Gold Drinks Trolley", "Furniture > Carts & Islands", "drinks_trolley"),
            ("Heavy Duty Parasol Base 60L With Wheels", "Home & Garden > Lawn & Garden > Outdoor Living > Outdoor Umbrella & Sunshade Accessories > Outdoor Umbrella Bases", "parasol_base"),
            ("3-In-1 Mixer Grinder - Wet & Dry Grinding", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Food Mixers & Blenders", "mixer_grinder"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, category), a(kind))

    def test_a_printer_named_by_its_makers_line(self) -> None:
        shelf = "Electronics > Print, Copy, Scan & Fax > Printers, Photocopiers & Fax Machines"
        self.assertEqual(kinds("Epson WorkForce WF-7830DTWF", shelf), {"printer"})


class WhatIsLeftAloneTests(unittest.TestCase):
    def test_a_product_already_read_is_not_asked_about_again(self) -> None:
        self.assertEqual(kinds("Trampoline Cover 10ft", "Toys & Games > Outdoor Play Equipment > Trampoline Accessories"), {ACCESSORY_MARKER})
        self.assertEqual(kinds("Toner Collection Unit", "Electronics > Print, Copy, Scan & Fax > Toner & Inkjet Cartridges"), {UNCERTAIN_MARKER})

    def test_no_shelf_no_second_reading(self) -> None:
        self.assertIsNone(second_kind("", "", "Black Knit Short"))
        self.assertIsNone(second_kind("", "Home & Garden > Decor", "Table Top"))

    def test_an_accessory_is_asked_about_among_clothes_alone(self) -> None:
        self.assertIsNone(second_kind("", LIGHTS + " > Lamps", "Tripod Floor Lamp Base Only", an_accessory=True))
        self.assertEqual(second_kind("", CLOTHES + "Activewear", "Off White Polo Tennis T-Shirt - XS", an_accessory=True), "t_shirt")

    def test_every_kind_the_shelves_give_is_in_the_vocabulary(self) -> None:
        from picwise_nlu import everyday_words

        given = {kind for rules in everyday_words._ON_THE_SHELF.values() for _words, kind in rules}
        given |= {kind for _words, kind in (*everyday_words._CLOTHES, *everyday_words._TYPED_BY_GARMENT)}
        self.assertEqual(given - set(get_product_concepts_by_id()), set())


class WhatNoShopHasTests(unittest.TestCase):
    """Everyday things that another product's words had answered: a search for one says "No products found"."""

    def test_the_search_names_the_thing_itself(self) -> None:
        for query, kind in (
            ("reading glasses", "reading_glasses"), ("tea bags", "tea"), ("bird table", "bird_feeder"), ("coffee beans", "coffee"),
            ("3d printer", "printer_3d"), ("life jacket", "life_jacket"), ("curling iron", "hair_curler"), ("coffee grinder", "coffee_grinder"),
            ("baking tray", "bakeware"), ("train set", "train_set"), ("plug socket", "plug_socket"), ("air bed", "airbed"), ("heels", "heels"),
            ("cabinet handle", "cabinet_handle"), ("mobility scooter", "mobility_scooter"), ("bow tie", "tie"), ("vase", "vase"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_the_titles_that_hold_those_words_stay_what_they_are(self) -> None:
        for title, shelf, kind in (
            ("Glass Shade Metal Floor Lamp Brass Reading Light", LIGHTS + " > Lamps", "lamp"),
            ("Grey Jasper Coffee Bean Silver and Stone Bracelet", JEWELLERY + "Bracelets", "bracelet"),
            ("Firstlight Decanter 10cm Pendant Light Modern Style with Clear Glass", LIGHTS + " > Lighting Fixtures > Ceiling Light Fixtures", "lamp"),
            ("Polka Dot Tie Neck Blouse - 10", CLOTHES + "Shirts & Tops", "blouse"),
            ("Dual Radio 802.11ax Access Point", "Electronics > Networking > Wireless Access Points", "access_point"),
            ("Flat Bed Air Sander", "Hardware > Tools > Sanders", "sander"),
            ("Notebook 14 inch Core i5", "Electronics > Computers > Laptops", "laptop"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf), a(kind))

    def test_brass_is_no_bra_and_a_ring_box_no_ring(self) -> None:
        self.assertEqual(kinds("Fermo Side Table Brass", "Furniture > Tables > Accent Tables > End Tables"), a("table"))
        self.assertEqual(kinds("Ring Box Velvet", JEWELLERY + "Rings"), {UNCERTAIN_MARKER})
        # A name written as one word is still that name.
        self.assertEqual(kinds("Marina Wide-Leg Trackpant - XS", CLOTHES + "Activewear"), a("joggers"))
        self.assertEqual(kinds("Capri Sofabed U Shape Corner", "Furniture > Sofas"), a("sofa_bed"))


class ATopTests(unittest.TestCase):
    def test_a_top_is_worn_unless_another_thing_has_it(self) -> None:
        """"Top" alone had answered with whatever a title called so, up to £1,400."""
        for query, kind, words in (
            ("top", "top", ()), ("black top", "top", ("black",)), ("white lace top", "top", ("white", "lace")), ("girls top", "top", ("girls",)),
            ("halter top", "top", ("halter",)), ("running top", "top", ("running",)), ("long sleeve top", "top", ("long", "sleeve")), ("crop top", "crop_top", ()), ("vest top", "tank_top", ()),
            ("football top", "shirt", ("football",)), ("rugby top", "shirt", ("rugby",)),
            ("table top", "table", ()), ("top hat", "hat", ()), ("work top", None, ()), ("spinning top", None, ()), ("roof top tent", "tent", ("roof",)),
        ):
            with self.subTest(query=query):
                read = understand_product_query(query)
                self.assertEqual((read.concept_id, tuple(read.filters)), (kind, words))


class ASearchTests(unittest.TestCase):
    def test_a_word_spelt_right_is_no_slip_of_a_products(self) -> None:
        for word in ("leopard", "tiger", "hamper", "bunny", "collagen", "handbook", "bunting", "coast", "barber"):
            with self.subTest(word=word):
                self.assertFalse(understand_product_query(word).concept_id)
        self.assertGreater(len(SPELT_RIGHT), 800)
        self.assertEqual(understand_product_query("leopard print dress").concept_id, "dress")

    def test_the_slips_and_the_words_of_the_british_are_read(self) -> None:
        for query, kind in (
            ("chester draws", "chest_of_drawers"), ("chest of draws", "chest_of_drawers"), ("sandles", "sandals"), ("mens hoody", "hoodie"),
            ("slow coker", "slow_cooker"), ("lawn mover", "lawn_mower"), ("cordless hover", "vacuum_cleaner"), ("gold earnings", "earrings"),
            ("beside table", "bedside_table"), ("wellies", "wellingtons"), ("telly", "television"), ("trackies", "joggers"), ("quilt cover", "bed_linen"),
            ("1/4 zip mens", "quarter_zip"), ("half zip", "quarter_zip"), ("co-ord", "co_ord"), ("coord set", "co_ord"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        reading = understand_product_query("dinning table")
        self.assertEqual((reading.concept_id, tuple(reading.filters)), ("table", ("dining",)))

    def test_a_case_or_a_cover_is_a_phones_only_when_nothing_else_is_named(self) -> None:
        for query in ("case", "cover", "iphone 16 pro max case", "samsung a15 cover", "clear magsafe case"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "phone_case")
        for query, kind in (("pencil case", None), ("guitar case", None), ("car cover", None), ("cushion covers", "cushion_cover")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_the_british_name_of_a_thing(self) -> None:
        for query, kind, words in (
            ("electric fire", "heater", ("fireplace",)), ("hall table", "table", ("hallway",)), ("love seat", "sofa", ("2", "seater")),
            ("gold chain", "necklace", ("gold", "chain")), ("1000 piece jigsaw", "jigsaw_puzzle", ("1000", "piece")),
            ("ping pong table", "game_table", ("tennis",)), ("electrolyte tablets", "vitamins", ("electrolyte",)), ("android tablets", "tablet", ()),
            ("curling tongs", "hair_curler", ()), ("plumbers torch", "blow_torch", ()), ("fitted sheet", "bed_linen", ("fitted",)),
            ("kids slide", "playset", ("slide",)), ("garden umbrella", "parasol", ()),
            # Desktops until 27 December 2026.
            ("laptop computer", "laptop", ()), ("notebook laptop", "laptop", ()), ("tablet pc", "tablet", ()),
        ):
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, tuple(reading.filters)), (kind, words))

    def test_a_word_of_two_things_asks_which(self) -> None:
        self.assertEqual(general_search("jigsaw").searches[0], "jigsaw puzzle")
        self.assertIn("sliders", general_search("slides").searches)
        self.assertIsNone(general_search("cordless jigsaw"))

    def test_what_a_thing_is_made_of_asks_no_question(self) -> None:
        # No jacket is of denim, and "denim" is a word of dungarees' name: jackets, as before, and not "which product".
        shelf = "Apparel & Accessories > Clothing > Outerwear > Coats & Jackets"
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"j{place}", title=title, brand="", category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/j{place}", image_url=f"https://fixture.example.invalid/img/j{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000190000 + place)},
            )
            for place, title in enumerate(("Fixturon Puffer Jacket Navy", "Fixturon Quilted Jacket Red", "Fixturon Parka Coat Green"))
        )
        answer = select_provider_products_for_query("denim jacket", products, shown=12)
        self.assertEqual(len(answer.selected_products), 3)
        self.assertEqual(tuple(answer.unmatched_query_terms), ("denim",))

    def test_the_kinds_that_the_departments_look_set_apart(self) -> None:
        """Read by eye on 27 December 2026, beside the searches and the departments' lists of the release."""
        levels = "Hardware > Tools > Measuring Tools & Sensors > Levels > "
        kitchen = "Home & Garden > Kitchen & Dining > Kitchen Appliances"
        outdoors = "Home & Garden > Lawn & Garden > Outdoor Living > Outdoor Structures > Canopies & Gazebos"
        for title, shelf, kind in (
            # A laser level at \u00a375 was the Recommended of "spirit level".
            ("Fixturon Self Levelling Cross Line Laser Level", levels + "Laser Levels", "laser_level"),
            ("Fixturon Laser 3D 12 Lines", levels + "Laser Levels", "laser_level"),
            ("Fixturon Rotation Laser Level and Tripod Set", levels + "Laser Levels", "laser_level"),
            ("Fixturon Spirit Level 60cm", levels + "Bubble Levels", "spirit_level"),
            # What comes with a coffee machine does not name it.
            ("1450W Silver Slim Espresso Coffee Machine & Coffee Grinder Set", kitchen, "coffee_machine"),
            ("15 Bar Espresso Coffee Machine & Burr Coffee Grinder Set", kitchen, "coffee_machine"),
            ("Fixturon Electric Coffee Grinder", kitchen, "coffee_grinder"),
            ("Fixturon Heavy-Duty Wood Carport 6.03m x 3.36m", outdoors, "carport"),
            ("Fixturon 3m x 3m Pop Up Gazebo", outdoors, "gazebo"),
            ("Fixturon Tower Fan 32 inch", "Home & Garden > Household Appliances > Climate Control Appliances > Fans", "tower_fan"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf), a(kind))

    def test_a_search_for_a_narrower_fan_or_a_heated_propagator_is_answered_with_it_alone(self) -> None:
        fans = "Home & Garden > Household Appliances > Climate Control Appliances > Fans"
        beds = "Home & Garden > Lawn & Garden > Gardening"
        watches = "Apparel & Accessories > Jewelry > Watches"
        rows = (
            ("Fixturon Pedestal Fan 16 inch", fans), ("Fixturon LED Ceiling Fan Graphite", fans + " > Ceiling Fans"),
            ("Fixturon Silver Wall & Ceiling Extractor Fan - 100mm", fans + " > Ventilation Fans"),
            ("Fixturon Propagator Unheated", beds), ("Fixturon Heated Propagator", beds),
            ("Garmin Approach S70 47mm Golf GPS Watch", watches), ("Fixturon Mens Watch Blue Dial", watches),
        )
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"n{place}", title=title, brand="", category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/n{place}", image_url=f"https://fixture.example.invalid/img/n{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000191000 + place)},
            )
            for place, (title, shelf) in enumerate(rows)
        )
        for query, titles in (
            ("tower fan", set()), ("desk fan", set()), ("pedestal fan", {"Fixturon Pedestal Fan 16 inch"}),
            ("ceiling fan", {"Fixturon LED Ceiling Fan Graphite"}), ("extractor fan", {"Fixturon Silver Wall & Ceiling Extractor Fan - 100mm"}),
            # "Fan" asks for what cools a person; the extractor answers its own names and a word that no other fan carries.
            ("ventilation fan", {"Fixturon Silver Wall & Ceiling Extractor Fan - 100mm"}),
            ("fan", {"Fixturon Pedestal Fan 16 inch", "Fixturon LED Ceiling Fan Graphite"}),
            ("100mm fan", {"Fixturon Silver Wall & Ceiling Extractor Fan - 100mm"}),
            ("heated propagator", {"Fixturon Heated Propagator"}),
            # The one Garmin in the shops is a golfer's watch: "garmin watch" had come to show three smartwatches, "not garmin".
            ("garmin watch", {"Garmin Approach S70 47mm Golf GPS Watch"}),
        ):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, products, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, titles)

    def test_a_makers_fans_are_all_of_its_range(self) -> None:
        """"Fan" asks for what cools a person; "vent axia fan" for the maker's, which move a room's air out."""
        fans = "Home & Garden > Household Appliances > Climate Control Appliances > Fans"
        rows = (
            ("Fanvent ESC25012 Short Cased Axial Fan Single Phase 250mm", "Fanvent", fans + " > Ventilation Fans"),
            ("Fanvent T-Series Range 9 Wall Fan", "Fanvent", fans + " > Ventilation Fans"), ("Fanvent Oscillating Desk Fan", "Fanvent", fans),
            ("Fixturon Pedestal Fan 16 inch", "Fixturon", fans), ("Fixturon Inline Duct Fan 100mm", "Fixturon", fans + " > Ventilation Fans"),
        )
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"v{place}", title=title, brand=brand, category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/v{place}", image_url=f"https://fixture.example.invalid/img/v{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000196000 + place)},
            )
            for place, (title, brand, shelf) in enumerate(rows)
        )
        maker = BrandAnswer(name="Fanvent", keys=("fanvent",), products=3, kinds=(("fan", 3),))
        for query, named, places in (("fan", None, {2, 3}), ("fanvent fan", maker, {0, 1, 2}), ("fanvent", None, {0, 1, 2}), ("ventilation fan", None, {0, 1, 4})):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(
                    query, products, shown=12, brand=named, brand_words=("fanvent",) if named is not None else ()
                )
                self.assertEqual({product.title for product in answer.selected_products}, {rows[place][0] for place in places})

    def test_what_is_worn_on_a_motorcycle_is_shown_to_who_asks_for_it(self) -> None:
        """253 of the 429 answers to "jacket", and 70 of the 80 to "boots", were a motorcycle shop's armoured ones."""
        coats, shoes = CLOTHES + "Outerwear > Coats & Jackets", "Apparel & Accessories > Shoes"
        for title, shelf, kind, marked in (
            ("Fixturon Mesh Motorcycle Jacket Black Mens", coats, "jacket", True),
            ("Fixturon Titan Waterproof Motorcycle Boots Black", "Apparel & Accessories > Shoes", "boots", True),
            ("Fixturon Race H20 (Waterproof) Motorcycle Boots Black", shoes, "boots", True),
            ("Fixturon Black Leather Biker Jacket", coats, "jacket", False),
            # A maker of motorcycles makes ordinary clothes too, and its shop says whose they are after a bar.
            ("Fixturon Burnham T-Shirt Grey | Fixturon Motorcycle Clothing", CLOTHES + "Shirts & Tops", "t_shirt", False),
        ):
            with self.subTest(title=title):
                read = kinds(title, shelf, {"boots": "Boots", "jacket": "Jackets"}.get(kind, ""))
                self.assertIn(kind, read)
                self.assertEqual(RIDING_MARKER in read, marked)
        self.assertIn(RIDING_MARKER, kinds("Fixturon Aviator Boots Black", shoes, "Motorsport"))
        rows = (
            ("Fixturon Puffer Jacket Navy", coats), ("Fixturon Parka Coat Green Waterproof", coats), ("Fixturon Quilted Jacket Red", coats),
            ("Ridewell Mesh Motorcycle Jacket Black", coats), ("Ridewell Leather Motorcycle Jacket Brown", coats),
            ("Ridewell Waterproof Motorcycle Jacket", coats), ("Fixturon Winter Boots Brown", shoes), ("Ridewell Road Motorcycle Boots Black", shoes),
        )
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"r{place}", title=title, brand=title.split()[0], category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/r{place}", image_url=f"https://fixture.example.invalid/img/r{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000192000 + place)},
            )
            for place, (title, shelf) in enumerate(rows)
        )
        ordinary = {title for title, _shelf in rows[:3]}
        for query, titles in (
            ("jacket", ordinary), ("waterproof jacket", {"Fixturon Parka Coat Green Waterproof"}), ("boots", {"Fixturon Winter Boots Brown"}),
            ("motorcycle jacket", {title for title, _shelf in rows[3:6]}), ("motorbike jacket", {title for title, _shelf in rows[3:6]}),
            # Nothing else answers these: no other jacket is of leather, and the maker makes no other.
            ("leather jacket", {"Ridewell Leather Motorcycle Jacket Brown"}), ("ridewell jacket", {title for title, _shelf in rows[3:6]}),
            ("biker boots", {"Ridewell Road Motorcycle Boots Black"}),
        ):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, products, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, titles)

        # The maker asked for makes none in black: its own answer, never another maker's set apart ("hoka black trainers").
        kinds_held = [frozenset(annotate_product_concepts("", shelf, title)) for title, shelf in rows]
        search = BrandReader(build_brand_list(products, kinds_held)).read("fixturon black jacket")
        self.assertEqual(search.named_words, ("fixturon",))
        answer = select_provider_products_for_query("fixturon black jacket", products, shown=12, brand=search.named, brand_words=search.named_words)
        self.assertEqual({product.brand for product in answer.selected_products}, {"Fixturon"})

    def test_a_makers_name_says_no_colour(self) -> None:
        """"Red jacket" answered with sixteen of Red Run's in navy, green and black, and "green jacket" with Galvin Green's."""
        coats, drills = CLOTHES + "Outerwear > Coats & Jackets", "Hardware > Tools > Drills > Handheld Power Drills"
        rows = (
            ("Men's Sport Jacket - Core Navy", "Red Run", coats), ("Sport Jacket - Fire Red", "Red Run", coats),
            ("Galvin Green Adam Waterproof Golf Jacket - Navy", "Galvin Green", coats), ("Fixturon Quilted Jacket Green", "Fixturon", coats),
            ("Off-White Caravaggio Crown Jacket - Black", "Off-White", coats), ("Fixturon Down Jacket White", "Fixturon", coats),
            ("Black and Decker BCD700S 18v Cordless Combi Drill", "Black & Decker", drills), ("Fixturon Cordless Drill Black", "Fixturon", drills),
            ("BLACK+DECKER 18V Hammer Drill", "Black & Decker", drills),
            # A shop's words for a sale are no colour either.
            ("Fixturon Hammer Drill BLACK FRIDAY OFFER", "Fixturon", drills),
        )
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"c{place}", title=title, brand=brand, category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/c{place}", image_url=f"https://fixture.example.invalid/img/c{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000194000 + place)},
            )
            for place, (title, brand, shelf) in enumerate(rows)
        )
        titles = [title for title, _brand, _shelf in rows]
        for query, places in (
            ("red jacket", {1}), ("green jacket", {3}), ("white jacket", {5}), ("navy jacket", {0, 2}), ("black jacket", {4}), ("black drill", {7}),
            # The maker itself is still found by its name.
            ("red run jacket", {0, 1}), ("galvin green jacket", {2}), ("black and decker drill", {6, 8}),
        ):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, products, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, {titles[place] for place in places})

    def test_what_is_worn_is_of_the_first_colour_its_title_names(self) -> None:
        """Half of "red shoes" were white, brown or grey ones with red in them."""
        shoes, lights = "Apparel & Accessories > Shoes", "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"
        rows = (
            ("Fixturon LT Trainers - Cream White / Core Black / Gum - 4", shoes), ("Fixturon Air Trainers - 35 / Light Brown/University Red", shoes),
            ("Fixturon Club Trainers - Red - Red / 5", shoes), ("Fixturon Runner Trainers - Black / Safety Yellow - Black / 6", shoes),
            ("Fixturon Leather Trainers - White/Red - 7", shoes), ("Fixturon Court Trainers Black/White", shoes),
            ("Fixturon Track Trainers - Navy-Orange", shoes), ("Fixturon Pendant Light, white/gold", lights), ("Fixturon Pendant Light, black/white", lights),
        )
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"f{place}", title=title, brand="Fixturon", category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/f{place}", image_url=f"https://fixture.example.invalid/img/f{place}.jpg",
                price_text=f"{40 + place * 7}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000195000 + place)},
            )
            for place, (title, shelf) in enumerate(rows)
        )
        for query, places in (
            ("red trainers", {2}), ("white trainers", {0, 4}), ("black trainers", {3, 5}), ("navy trainers", {6}),
            # Two colours asked for, a colour that none has first, and one that only comes second with the search's other word.
            ("black and white trainers", {0, 5}), ("orange trainers", {6}), ("red leather trainers", {4}),
            # A lamp is of all its colours.
            ("white pendant light", {7, 8}),
        ):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, products, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, {rows[place][0] for place in places})
        for title, first in (
            ("air max 1 - 36.5 / white-mystic-dates-wolf grey / db5074", "air max 1 - 36.5 /white/ db5074"), ("jacket grey/red", "jacket grey"),
            ("black t-shirt", "black t-shirt"), ("off-white t-shirt", "off-white t-shirt"), ("cortez - fd0653-001 / grey", "cortez - fd0653-001 / grey"),
            ("island hoodie / black", "island hoodie / black"), ("tracksuit bottoms/joggers - black", "tracksuit bottoms/joggers - black"),
            # After the product's name a list begins with the colour's own name, whatever it is; a size, a code or a fit is none.
            ("jordan 1 - 36 / starfish / black / white / cz0775", "jordan 1 - 36 / starfish / cz0775"), ("hoodie - l / black", "hoodie - l / black"),
            ("jacket - night cargo / black / semi impact orange - green / s", "jacket - night cargo  - green / s"),
            ("star pro - 36 / 171327c / black/ black/white", "star pro - 36 / 171327c / black"), ("polo - short sleeve / navy", "polo - short sleeve / navy"),
        ):
            with self.subTest(title=title):
                self.assertEqual(first_colours(title), first)

    def test_a_childs_clothes_answer_a_search_that_says_a_child(self) -> None:
        hats, suits, tees = CLOTHES[:-3].replace("Clothing", "Clothing Accessories") + " > Hats", CLOTHES + "Suits", CLOTHES + "Shirts & Tops"
        for title, shelf, childs in (
            ("Boys Blue Mickey Mouse Baseball Cap", hats, True), ("Fixturon Dion Blue checked children's Tweed Suit", suits, True),
            ("Fixturon Classic Youth Tee - Black / M", tees, True), ("High Comfort Boys Jeans Brown", CLOTHES + "Pants", True),
            # A maker's name, a cut and a joke are no child's.
            ("Boys Lie Mami Pink Sweatpants - Pink / L", CLOTHES + "Pants", False), ("Fixturon Green Baby Tee - M", tees, False),
            ("Birthday Boy Funny Christmas T-Shirt - Navy", tees, False),
        ):
            with self.subTest(title=title):
                self.assertEqual(JUNIOR_MARKER in kinds(title, shelf), childs)
        rows = ("Boys Blue Mickey Mouse Baseball Cap", "Fixturon Straw Hat Beige", "Fixturon Wool Beanie Grey", "Fixturon Baseball Cap Navy",
                "Fixturon Children's Bobble Hat", "Fixturon Baseball Cap for Kids")
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"h{place}", title=title, brand="", category_text=hats,
                product_url=f"https://fixture.example.invalid/out/h{place}", image_url=f"https://fixture.example.invalid/img/h{place}.jpg",
                price_text=f"{10 + place * 3}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": hats, "ean": _ean(500000193000 + place)},
            )
            for place, title in enumerate(rows)
        )
        childs = {rows[0], *rows[4:]}
        for query, titles in (("hat", set(rows[1:4])), ("kids hat", childs), ("childrens hat", childs), ("boys hat", childs),
                              ("girls hat", set(rows[4:])), ("mickey mouse hat", {rows[0]})):
            with self.subTest(query=query):
                answer = select_provider_products_for_query(query, products, shown=12)
                self.assertEqual({product.title for product in answer.selected_products}, titles)

    def test_no_department_leads_to_a_word_of_two_things(self) -> None:
        """"Jigsaws" among the tools led to the puzzles, once "jigsaw" showed them first."""
        from picwise_surface.home_store import load_departments

        for department, items in load_departments().kinds.items():
            for item in items:
                with self.subTest(department=department, query=item.query):
                    self.assertIsNone(general_search(item.query))
        self.assertEqual(understand_product_query("jig saw").concept_id, "jigsaw")

    def test_a_vest_is_asked_about(self) -> None:
        found = general_search("vest")
        self.assertIsNotNone(found)
        self.assertIn("vest top", found.searches)


class ThingsNoShopHasTests(unittest.TestCase):
    """Things that another product's words had answered: "throw" a projector, "whisky" an eau de toilette (27 December 2026)."""

    def _found(self, query: str, *rows: tuple[str, str]) -> set[str]:
        products = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"t{place}", title=title, brand="", category_text=shelf,
                product_url=f"https://fixture.example.invalid/out/t{place}", image_url=f"https://fixture.example.invalid/img/t{place}.jpg",
                price_text=f"{12 + place * 5}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000194000 + place)},
            )
            for place, (title, shelf) in enumerate(rows)
        )
        return {product.title for product in select_provider_products_for_query(query, products, shown=12).selected_products}

    def test_a_thing_of_its_own_is_no_kind_of_another(self) -> None:
        for query, kind in (
            ("throws", "blanket"), ("fleece blanket", "blanket"), ("cushions", "cushion"), ("bulbs", "light_bulb"), ("tulip bulbs", "flower_bulbs"),
            ("clock", "wall_clock"), ("darts", "darts"), ("dart board", "dartboard"), ("guitar", "guitar"), ("guitar hero xbox 360", "video_game"),
            ("whisky", "drinks"), ("whisky glasses", "glassware"), ("sledge", "sledge"), ("sledge hammer", "hammer"), ("key rings", "key_ring"),
            ("napkin rings", "napkin_ring"), ("curtain rings", "curtain_rail"), ("ring doorbell", "doorbell"), ("cable ties", "cable_ties"),
            ("hair ties", "hair_accessories"), ("musical keyboard", "musical_keyboard"), ("dj mixer", "audio_mixer"), ("mixing desk", "audio_mixer"),
            ("wedding dress", "wedding_dress"), ("wedding guest dress", "dress"), ("coat hangers", "hanger"), ("bin bags", "bin_bags"),
            ("shower curtain", "shower_curtain"), ("shower screen", "shower_enclosure"), ("hard hat", "hard_hat"), ("plate", "dinnerware"),
            ("laundry basket", "laundry_basket"), ("picnic basket", "picnic_basket"), ("garden fork", "garden_fork"), ("snow shovel", "snow_shovel"),
            ("power supply", "power_supply"), ("doorbells", "doorbell"), ("kitchen island", "kitchen_island"), ("kitchen island lights", "lamp"),
            ("sliding door wardrobe", "wardrobe"), ("flower earrings", "earrings"), ("plant pot", "flower_pot"), ("tape measure", "tape_measure"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_the_words_of_another_product_answer_it_no_more(self) -> None:
        for query, title, shelf in (
            ("throw", "Fixturon ZH361 Standard throw projector 4000 ANSI lumens", "Electronics > Video > Projectors > Multimedia Projectors"),
            ("cushion", "Cushion Cut Lab Grown Diamond Engagement Ring", JEWELLERY + "Rings"),
            ("guitar", "Guitar Hero 5 - Game Only (Xbox 360)", "Software > Video Game Software"),
            ("whisky", "Fixturon Double Whisky Eau de Toilette 100ml Spray", SCENTS),
            ("clock", "Fixturon White Noise Sound Machine with Clock", "Health & Beauty > Personal Care > Sleeping Aids"),
            ("blankets", "Don't Worry, I Heard We're Getting Blankets for Christmas Funny T-Shirt - Red / XL", CLOTHES + "Shirts & Tops"),
            ("bin bags", "Fixturon Leather Tote Bag", "Apparel & Accessories > Handbags, Wallets & Cases > Handbags"),
        ):
            with self.subTest(query=query):
                self.assertEqual(self._found(query, (title, shelf)), set())

    def test_what_its_own_title_calls_so_is_found(self) -> None:
        rows = (
            ("Personalised Keyring", "Apparel & Accessories > Handbag & Wallet Accessories > Keychains"),
            ("Red Velvet Cushion 45cm", "Home & Garden > Decor > Throw Pillows"),
            ("Rubber Door Wedge", "Hardware > Building Materials > Door Hardware"),
            ("Wicker Moses Basket with Stand", "Baby & Toddler > Nursery"),
            ("Black Leather Watch Strap 20mm", "Apparel & Accessories > Jewelry > Watch Accessories"),
            ("Fixturon Sound Machine with Clock", "Health & Beauty > Personal Care > Sleeping Aids"),
            ("Leather Watch Box for Men 12 Slot", "Apparel & Accessories > Jewelry > Watch Accessories"),
            ("Fixturon 4KW LPG CO2 Generator", "Home & Garden > Lawn & Garden > Gardening"),
            ("Pretty Scented Roses & Freesias", "Arts & Entertainment > Party & Celebration > Gift Giving > Fresh Cut Flowers"),
        )
        for query, title in (("watch box", rows[6][0]), ("mens watch box", rows[6][0]), ("flowers", rows[8][0]), ("keyring", rows[0][0]), ("personalised keyring", rows[0][0]), ("red cushion", rows[1][0]), ("door wedge", rows[2][0]),
                             ("moses basket", rows[3][0]), ("leather watch strap", rows[4][0])):
            with self.subTest(query=query):
                self.assertEqual(self._found(query, *rows), {title})
        # A door is no wedge, a clock no machine that has one, a generator none of a gardener's gases; no keyring is a blue one.
        for query in ("door", "clock", "generator", "blue keyring"):
            with self.subTest(query=query):
                self.assertEqual(self._found(query, *rows), set())

    def test_a_shelf_alone_names_nothing_its_title_does_not(self) -> None:
        shelves = {
            "axe": ("Fixturon U.53T Separator", "Hardware > Tools > Axes"),
            "trellis": ("Fixturon Climbing Rose Obelisk", "Home & Garden > Lawn & Garden > Outdoor Living > Garden Arches, Trellises, Arbors & Pergolas"),
            # "Tile & Shingle Cutters" are cutters, for all that the shelf's first word is a tile.
            "tile": ("Fixturon Tile Scriber", "Hardware > Tools > Tile & Shingle Cutters"),
            # Drinks are of a category that his list closes: nothing is put in their place.
            "red wine": ("Fixturon Red Wine Face Mist 115ml", "Health & Beauty > Personal Care > Cosmetics > Skin Care > Toners & Astringents"),
        }
        for query, row in shelves.items():
            with self.subTest(query=query):
                self.assertEqual(self._found(query, row), set())

    def test_a_hot_plate_is_found_by_either_spelling(self) -> None:
        rows = (("Fixturon 1000W Single Hot Plate Single Ring Hob", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Cooktops"),
                ("Fixturon 2000W Single Electric Induction Cooker and Hot Plate", "Home & Garden > Kitchen & Dining > Kitchen Appliances"),
                ("Fixturon 60cm Integrated Electric Induction Hob", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Cooktops"))
        for query in ("hot plate", "hot plates", "hotplate", "hotplates"):
            with self.subTest(query=query):
                self.assertEqual(self._found(query, *rows), {rows[0][0], rows[1][0]})
        self.assertEqual(self._found("induction hob", *rows), {rows[1][0], rows[2][0]})

    def test_a_fleece_is_worn_as_one(self) -> None:
        shelf = CLOTHES + "Activewear"
        self.assertEqual(kinds("Sampleworks Midlayer Fleece - Wonder Blue - Blue / L", shelf), {"fleece", "jacket"})
        # One with a round neck is pulled over the head: no jacket (the quality meter, 28 December 2026).
        self.assertEqual(kinds("Sampleworks Essentials Crew Fleece - Purple - Purple / M", CLOTHES + "Shirts & Tops"), {"fleece", "sweatshirt"})
        self.assertEqual(kinds("Sampleworks Adventure Fleece Vest - Sonic Ink - Blue / S", shelf), {"gilet"})
        self.assertEqual(kinds("Sampleworks Vico Fleece Short - XL", shelf), {"shorts"})
        self.assertEqual(understand_product_query("fleece vest").concept_id, "gilet")

    def test_a_shelf_that_says_little_of_what_stands_on_it(self) -> None:
        for title, shelf, kind in (
            ("Sampleworks Legend Slate Coaster - No Work", "Arts & Entertainment > Party & Celebration > Gift Giving", "coaster"),
            ("Deadlift Shin Guards (5mm) - 2XL", "Health & Beauty > Healthcare > Supports & Braces", "shin_guards"),
            ("Knee Sleeves (7mm) - L", "Health & Beauty > Healthcare > Supports & Braces", "joint_support"),
            ("1.1L Dual Tank Spot Cleaner & Carpet Washer 400W",
             "Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Maintenance, Care & Decor > Vehicle Cleaning > Vehicle Carpet & Upholstery Cleaners",
             "carpet_cleaner"),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, shelf), {kind})
        self.assertNotIn("carpet_cleaner", kinds("Sampleworks Carpet Cleaner Spray 500ml", "Vehicles & Parts > Vehicle Cleaning > Vehicle Carpet & Upholstery Cleaners"))

    def test_a_table_sold_with_its_chairs_seats_as_many(self) -> None:
        sets = "Furniture > Furniture Sets > Kitchen & Dining Furniture Sets"
        rows = (("Fixturon Marble Effect Rectangle Dining Table + 6 Chairs - Chrome", sets), ("Fixturon Glass Dining Table & 4 Black Chairs", sets),
                ("Fixturon Oak 6 Seater Dining Table", "Furniture > Tables > Kitchen & Dining Room Tables"),
                ("Fixturon 6 Seater Dining Set Outdoor Furniture", "Furniture > Outdoor Furniture > Outdoor Furniture Sets"))
        self.assertEqual(self._found("6 seater dining set", *rows), {rows[0][0]})
        self.assertEqual(self._found("4 seater dining set", *rows), {rows[1][0]})
        self.assertEqual(self._found("6 seater dining table", *rows), {rows[0][0], rows[2][0]})
        self.assertEqual(self._found("6 seater garden dining set", *rows), {rows[3][0]})

    def test_a_sport_by_its_name_alone_shows_what_it_is_played_with(self) -> None:
        for query, first in (("squash", "squash racket"), ("badminton", "badminton racket"), ("tennis", "tennis racket"), ("yoga", "yoga mat")):
            with self.subTest(query=query):
                self.assertEqual(general_search(query).searches[0], first)
        self.assertIsNone(general_search("tennis racket"))

    def test_general_words_of_two_things_are_asked_about(self) -> None:
        for query, first in (("hand tools", "spanner"), ("power tools", "drill"), ("saw", "circular saw"), ("glasses", "drinking glasses"),
                             ("tool kit", "socket set"), ("chest", "chest of drawers"), ("heating", "electric heater")):
            with self.subTest(query=query):
                self.assertEqual(general_search(query).searches[0], first)

    def test_a_common_word_is_no_slip_of_a_new_name(self) -> None:
        for word in ("title", "brand", "wings", "flames", "larger", "peace", "frontier"):
            with self.subTest(word=word):
                self.assertIsNone(understand_product_query(word).concept_id)


if __name__ == "__main__":
    unittest.main()
