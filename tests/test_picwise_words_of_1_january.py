"""What every open page was found to hold that its own title calls another thing (the server's catalogue, 1 January 2027): of 84,533 products on
890 pages thirteen steel bottles among the soft toys, and a baby's comforter read as a duvet. And what 11,744 searches, made of the shops' own
names, lists and everyday words, ended on nothing with, though the shops have the thing. Invented names in the shops' own forms of title.
"""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_nlu.shop_talk import without_shop_talk  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from picwise_search.general_words import general_search  # noqa: E402
from picwise_search.makers_elsewhere import known_for, maker_beside  # noqa: E402
from test_picwise_words_of_30_december import GOLF, _Found, _shop  # noqa: E402


class WhatAShopOfPlushToysFilesWithThemTests(_Found):
    def test_a_bottle_is_a_bottle(self) -> None:
        for title, kind in (
            ("Testa The Plush Bunny White Stainless Steel Water Bottle 23cm / 450ml", "water_bottle"), ("Cuddly Testmark Bear Hot Water Bottle", "hot_water_bottle"),
            ("Testa The Plush Elephant - Baby Comforter", "soft_toy"), ("Testa The Plush Brown Bear Keyring", "soft_toy"), ("Turtle Backpack Capybara Plush Toy - 22cm", "soft_toy"),
        ):
            with self.subTest(title=title):
                self.assertIn(kind, annotate_product_concepts("Plush Toys", "", title))
                self.assertEqual("soft_toy" in annotate_product_concepts("Plush Toys", "", title), kind == "soft_toy")
        self.assertNotIn("soft_toy", annotate_product_concepts("Plush Toys", "", "Testmark Silicone Water Bottle Bag with Charm Holes"))

    def test_a_babys_comforter_is_a_soft_toy(self) -> None:
        for query, kind in (
            ("baby comforter", "soft_toy"), ("comforter for baby", "soft_toy"), ("baby comforters", "soft_toy"), ("comforter", "duvet"), ("king size comforter", "duvet"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        products = _shop((
            ("Testa The Plush Elephant - Baby Comforter", "Toys & Games > Toys > Stuffed Animals", "Plush Toys"), ("Testmark King Size Duvet", "Home & Garden > Linens & Bedding > Bedding > Duvets"),
            ("Testa The Plush Bunny White Stainless Steel Water Bottle", "Toys & Games > Toys > Stuffed Animals", "Plush Toys"), ("Testa The Plush Fox 23cm", "Toys & Games > Toys > Stuffed Animals", "Plush Toys"),
        ))
        self.assertIn("soft_toy", annotate_product_concepts("Baby Comforters", "Baby & Toddler > Baby Health > Baby Soothers", "Testa Bunny Baby Comforter Grey"))
        # A duvet is no answer for a baby.
        self.finds(products, "comforter for baby", "Elephant")
        self.finds(products, "soft toys", "Elephant", "Fox")
        self.finds(products, "comforter", "Duvet")


PARTS = "Electronics > Electronics Accessories > Computer Components"


class WhatIsSaidOfAKindTests(_Found):
    """A word that says which of a kind, and is another thing's name too, stops no answer; the note says what was not matched."""

    SHOP = _shop((
        *((f"{maker} Golf Putter - Hand:Right", GOLF, "Golf > Putters") for maker in ("Testa Anser", "Testb Spider", "Testc Rossie")),
        ("Testa Swirl Mallet Putter Golf Headcover - Navy", "Sporting Goods > Outdoor Recreation > Golf > Golf Bag Accessories > Golf Club Headcovers", "Golf > Headcovers"),
        ("Testa Pleated Midi Skirt", "Apparel & Accessories > Clothing > Skirts", "Skirts"), ("Testb Denim Midi Skirt", "Apparel & Accessories > Clothing > Skirts", "Skirts"),
        ("Testa Suede Chelsea Boots", "Apparel & Accessories > Shoes", "Boots"), ("Testb Leather Chelsea Boots", "Apparel & Accessories > Shoes", "Boots"),
        ("Testa Straw Bucket Hat", "Apparel & Accessories > Clothing Accessories > Hats", "Hats"), ("Testa 40W Soldering Iron", "Hardware > Tools > Soldering Irons", "Soldering Irons"),
    ))

    def says(self, query: str, *unmatched: str) -> None:
        with self.subTest(query=query):
            self.assertEqual(select_provider_products_for_query(query, self.SHOP, shown=12).unmatched_query_terms, unmatched)

    def test_a_mallet_putter_is_a_putter_and_not_its_cover(self) -> None:
        for query in ("mallet putter", "mallet putters", "blade putter", "centre shaft putter"):
            self.finds(self.SHOP, query, "Golf Putter")
        self.says("mallet putter", "mallet")

    def test_the_cut_of_a_skirt_a_boot_or_a_hat(self) -> None:
        self.finds(self.SHOP, "pencil skirt", "Skirt")
        self.finds(self.SHOP, "knee high boots", "Boots")
        self.finds(self.SHOP, "platform boots", "Boots")
        self.finds(self.SHOP, "sun hat", "Hat")
        self.finds(self.SHOP, "soldering iron kit", "Soldering Iron")
        self.says("knee high boots", "knee", "high")

    def test_after_the_name_it_is_another_thing(self) -> None:
        self.finds(self.SHOP, "putter shaft")

    def test_a_colour_is_no_slip_of_the_keyboard(self) -> None:
        for colour in ("tan", "nude", "taupe", "rust", "fuchsia", "ecru"):
            self.finds(self.SHOP, f"{colour} boots", "Boots")
            self.says(f"{colour} boots", colour)


class TheShopsOwnNamesForItTests(_Found):
    SHOP = _shop((
        ("Testa Core i5 Processor", f"{PARTS} > Computer Processors", "Processors"), ("Testa 850W Modular PSU", f"{PARTS} > Computer Power Supplies", "Power Supplies"),
        ("Testa B650 Motherboard", f"{PARTS} > Motherboards", "Motherboards"), ("Testa RTX 4060 Graphics Card", f"{PARTS} > Graphics Cards", "Graphics Cards"),
        ("Testa T150 Tower Server", "Electronics > Computers > Computer Servers", "Servers"),
        ("Testa 128GB SDXC Memory Card", "Electronics > Electronics Accessories > Memory > Flash Memory > Flash Memory Cards", "Memory Cards"),
        ("Testa PST 700 Jigsaw", "Hardware > Tools > Saws > Jigsaws", "Jigsaws"), ('Testa 1/4" Router Trimmer', "Hardware > Tools > Routers", "Routers"),
        ("Testa AX1800 Wi-Fi 6 Router", "Electronics > Networking > Bridges & Routers > Wireless Routers", "Routers"),
        ("Testa Long Nose Pliers 200mm", "Hardware > Tools > Pliers", "Pliers"), ("Testa Combination Pliers 180mm", "Hardware > Tools > Pliers", "Pliers"),
    ))

    def test_a_part_of_a_computer_by_its_lists_name(self) -> None:
        for query, word in (
            ("computer processors", "Processor"), ("pc processor", "Processor"), ("computer power supplies", "PSU"), ("computer power supply", "PSU"), ("pc motherboard", "Motherboard"),
            ("computer graphics card", "Graphics Card"), ("pc graphics card", "Graphics Card"), ("computer servers", "Server"), ("flash memory cards", "Memory Card"),
        ):
            self.finds(self.SHOP, query, word)

    def test_a_tool_by_its_other_name(self) -> None:
        self.finds(self.SHOP, "needle nose pliers", "Long Nose")
        self.finds(self.SHOP, "jigsaw tool", "Jigsaw")
        self.finds(self.SHOP, "router tool", "Router Trimmer")
        self.finds(self.SHOP, "router", "Wi-Fi")

    def test_irons_as_a_golfer_tells_them(self) -> None:
        for query, kind in (
            ("game improvement irons", "golf_irons"), ("forged irons", "golf_irons"), ("blade irons", "golf_irons"), ("steam irons", "iron"), ("iron", "iron"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)
        self.assertEqual(understand_product_query("forged iron fence").concept_id, "fence")
        self.assertNotEqual(understand_product_query("hand forged iron").concept_id, "golf_irons")


class AnAnswerOfAFewThatNeverSayTheNameIsAGuessTests(_Found):
    """One word of the search says another thing than its kind, and every word is somewhere in a title: the live site had answered "pet bed" with a sofa bed
    at £830, "baby hat" with a lamp and "bath toys" with a perfume, each "the only product PicWise found for this search"."""

    SHOP = _shop((
        ("Testa Vintage Pet Friendly Bamboo Design Sofa Bed with Storage", "Furniture > Sofas", "Sofa Beds"), ("Testa Grey Double Bed Frame", "Furniture > Beds & Accessories > Beds & Bed Frames", "Beds"),
        ("Testa Dressing Table Desk Grey Gloss Modern Makeup Organiser", "Furniture > Tables", "Dressing Tables"), ("Testa Oak Desk", "Furniture > Office Furniture > Desks", "Desks"),
        ("Testa Wall Mounted Wine And Glass Rack", "Home & Garden > Kitchen & Dining > Food Storage > Wine Racks", "Wine Racks"), ("Testa Wine Rack 12 Bottle Black Metal", "Home & Garden > Kitchen & Dining", "Wine Racks"),
        ("Testa Wooden Kitchen Paper Towel Holder", "Home & Garden > Kitchen & Dining", "Paper Towel Holders"), ("Testa Heated Towel Rail White 1200 x 500mm", "Home & Garden > Bathroom Accessories", "Towel Rails"),
        ("Testa Sand and Water Table Kids Outdoor Play", "Toys & Games > Outdoor Play Equipment", "Sandpits"), ("Testa Basketball Hoop and Backboard Outdoor", "Sporting Goods", "Basketball Hoops"),
        ("Testa FX3 Electric Golf Trolley - XL Lithium Battery", "Sporting Goods > Outdoor Recreation > Golf", "Golf Trolleys"), ("Testa SureColor Large Format Printer (with stand)", "Electronics > Print, Copy, Scan & Fax > Printers", "Printers"),
        ("Testa 18V 5Ah Battery for Makita Drill", "Hardware > Tools > Tool Batteries", "Power Tool Batteries"), ("Testa Rack Mount Server Blade 2U", "Electronics > Computers > Computer Servers", "Servers"),
        ("Testa Merlot Red Wine 75cl", "Food, Beverages & Tobacco > Beverages > Alcoholic Beverages > Wine", "Wine"), ("Testa Cotton Bath Towel", "Home & Garden > Linens & Bedding > Towels", "Towels"),
    ))

    def test_words_scattered_in_a_title_name_nothing(self) -> None:
        for query in ("pet bed", "desk organiser", "golf trolley battery", "printer stands"):
            self.finds(self.SHOP, query)

    def test_the_name_may_have_a_word_or_two_between_and_the_rest_stands_anywhere(self) -> None:
        for query, *words in (
            ("wine racks", "Rack 12", "Glass Rack"), ("black wine rack", "Rack 12"), ("12 bottle wine rack", "Rack 12"), ("white towel rail", "Towel Rail"), ("paper towel holders", "Paper Towel"),
            ("water tables", "Water Table"), ("basketball backboards", "Backboard"),
        ):
            self.finds(self.SHOP, query, *words)

    def test_a_makers_perfume_is_no_pair_of_jeans(self) -> None:
        shop = tuple(replace(product, brand=" ".join(product.title.split()[:2])) for product in _shop((
            ("Diesel Testa Diesel Jeans Eau de Toilette 75ml", "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne", "Aftershave"),
            ("Testb Testb Blue Slim Jeans", "Apparel & Accessories > Clothing > Pants", "Jeans"), ("Testb Testb Black Slim Jeans", "Apparel & Accessories > Clothing > Pants", "Jeans"),
        )))
        self.finds(shop, "diesel testa jeans")
        # Of a product whose kind is not known, or is only wider, the maker's name says enough.
        for title, shelf, kind, query in (
            ("Diesel Quick Release Battery Pack", "Electronics", "Accessories", "diesel battery"), ("Diesel Testa Parkour Shoes for Running and Gym", "Apparel & Accessories > Shoes", "Shoes", "diesel testa running shoes"),
        ):
            one = tuple(replace(product, brand=" ".join(query.split()[:-1]).replace(" running", "")) for product in _shop(((title, shelf, kind),)))
            self.finds(one, query, title)

    def test_or_be_said_the_other_way_round(self) -> None:
        self.finds(self.SHOP, "drill battery", "Battery for")
        self.finds(self.SHOP, "blade server", "Server Blade")
        self.finds(_shop((("Testa Rack Mount Server Blade - Black", "Electronics > Computers > Computer Servers", "Servers"),)), "blade server", "Server Blade")
        self.finds(_shop((("Testa Tree Bench Circular Garden Seat", "Furniture > Benches", "Benches"),)), "garden tree bench", "Tree Bench")

        self.finds(_shop((("Testb Reclining Garden Chair Zero Gravity", "Furniture > Outdoor Furniture > Outdoor Seating > Sun Loungers", "Garden Chairs"),)), "zero gravity chair", "Zero Gravity")

    def test_a_code_and_whom_it_is_for_are_no_words_of_the_name(self) -> None:
        self.finds(_shop((("Testa Hurricane Rain V2 Men’s Over Suit – Black", "Vehicles & Parts", "Motorcycle Suits"),)), "rain suits", "Rain")

    def test_a_toy_that_says_the_word_is_one(self) -> None:
        boat = "LEGO 76208 Testmark The Goat Boat Buildable Set with Toy Ship"
        self.assertIn("lego", annotate_product_concepts("", "", boat))
        self.finds(_shop(((boat, "Toys & Games", "LEGO"),)), "toy boats", "Goat Boat")

    def test_a_name_of_the_shops_list_says_it_too(self) -> None:
        covers = "Home & Garden > Lawn & Garden > Outdoor Living > Outdoor Furniture Accessories > Outdoor Furniture Covers"
        self.finds(_shop((("Testb Garden Chair Cover Stacking", covers, "Furniture Covers"), ("Testb Garden Table Cover Round 120cm", covers, "Furniture Covers"))), "patio furniture covers", "Cover")

    def test_but_not_with_a_word_after_it_that_says_another_thing(self) -> None:
        for title, shelf, kind, query in (
            ("Testa Sofa Bed Grey Pet Friendly Fabric", "Furniture > Sofas", "Sofa Beds", "pet bed"), ("Testa Sofa Bed Pet Friendly", "Furniture > Sofas", "Sofa Beds", "pet bed"),
            ("Testa Toy Boy Bath & Shower Gel 200ml", "Health & Beauty > Personal Care > Cosmetics > Bath & Body", "Shower Gel", "bath toys"),
            ("Testa Toy Bath & Shower Gel 200ml", "Health & Beauty > Personal Care > Cosmetics > Bath & Body", "Shower Gel", "bath toys"),
            ("Testa Makeup Organiser Oak Desk Dressing Table", "Furniture > Tables", "Dressing Tables", "desk organiser"),
            # The thing asked for is the last word: a cable jumper is a jumper.
            ("Testa Carter Knitted Cable Jumper - Mid Marl Grey", "Apparel & Accessories > Clothing", "Jumpers", "jumper cables"),
        ):
            self.finds(_shop(((title, shelf, kind),)), query)

    def test_a_price_makes_no_guess_of_it(self) -> None:
        # Five scattered titles are a shelf of them and are shown; with a price that leaves three the three are.
        shop = _shop(tuple((f"Testa Pet Friendly Bamboo Design Sofa Bed {name}", "Furniture > Sofas", "Sofa Beds") for name in ("Ada", "Bea", "Cleo", "Dora", "Ella")))
        whole = select_provider_products_for_query("pet bed", shop)
        priced = select_provider_products_for_query("pet bed", shop, max_price=40)
        self.assertEqual((whole.matched_count, len(whole.selected_products), len(priced.selected_products)), (5, 4, 3))

    def test_a_typed_word_may_stand_between(self) -> None:
        shop = _shop((("Testa Garden Kneeler and Seat Bench Foldable", "Home & Garden > Lawn & Garden > Gardening", "Garden Kneelers"), ("Testa Hallway Bench Oak", "Furniture > Benches", "Benches")))
        self.finds(shop, "garden kneeler bench", "Kneeler")


class WhatStandsOutdoorsIsTheGardensTests(_Found):
    SHOP = _shop((
        ("Testa 2 Seater Garden Bench Natural Patio Furniture Outdoor", "Furniture > Outdoor Furniture > Outdoor Seating > Outdoor Benches", "Garden Furniture"), ("Testa Slatted Hallway Bench", "Furniture > Benches", "Benches"),
        ("Testa Cast Iron Garden Bench Black", "Furniture > Outdoor Furniture > Outdoor Seating > Outdoor Benches", "Garden Furniture"), ("Testa Outdoor Table Lamp Solar", "Home & Garden > Lighting > Lamps", "Table Lamps"),
        ("Testa Rattan Garden Table", "Furniture > Outdoor Furniture > Outdoor Tables", "Garden Furniture"), ("Testa Oak Dining Table", "Furniture > Tables", "Dining Tables"), ("Testa Outdoor Sofa Aluminium 2 Seater", "Furniture > Sofas", "Outdoor Sofas"),
    ))

    def test_a_bench_outdoors_is_no_hallways(self) -> None:
        for query in ("garden bench", "outdoor bench", "garden benches", "patio bench", "bench for the garden"):
            self.finds(self.SHOP, query, "Garden Bench")
        for query in ("garden cast iron bench", "garden black bench", "cast iron garden bench"):
            self.finds(self.SHOP, query, "Cast Iron")
        self.finds(self.SHOP, "bench", "Hallway Bench")
        self.finds(self.SHOP, "outdoor table", "Garden Table")

    def test_what_the_shops_call_outdoor_is_the_gardens_too(self) -> None:
        for query in ("outdoor sofa", "garden sofa", "outdoor sofas"):
            self.finds(self.SHOP, query, "Outdoor Sofa")
        # A lamp is a lamp; the living room's sofa is none that stands outdoors.
        self.finds(self.SHOP, "outdoor table lamp", "Table Lamp")

    def test_what_a_shop_files_among_the_houses_is_found_both_ways(self) -> None:
        # It keeps its kind, and a search of the garden's that names the piece finds it too: "folding table", "plastic chairs" and "teak bench"
        # had lost what was made the garden's alone.
        shop = _shop((
            ("Testa Teak Outdoor Dining Table 180cm", "Furniture > Tables > Kitchen & Dining Tables", "Dining Tables"), ("Testa Oak Dining Table", "Furniture > Tables > Kitchen & Dining Tables", "Dining Tables"),
            ("Testa Folding Outdoor Table Aluminium", "Furniture > Tables", "Tables"), ("Testa Plastic Stacking Garden Chairs Set of 4", "Furniture > Chairs", "Chairs"), ("Testa Velvet Dining Chair", "Furniture > Chairs", "Chairs"),
            ("Testa Rattan Outdoor Sofa 2 Seater", "Furniture > Sofas", "Sofas"), ("Testa Grey Fabric Sofa", "Furniture > Sofas", "Sofas"), ("Testa Metal Garden Bench", "Furniture > Outdoor Furniture > Outdoor Seating", "Garden Furniture"),
        ))
        for query, word in (
            ("outdoor dining table", "Teak"), ("outdoor folding table", "Folding"), ("garden plastic chairs", "Plastic"), ("outdoor sofa", "Rattan"), ("garden bench", "Bench"),
            ("folding table", "Folding"), ("plastic chairs", "Plastic"), ("teak dining table", "Teak"),
        ):
            self.finds(shop, query, word)
        for title, shelf, kind in (("Testa Outdoor Dining Table", "Furniture > Tables > Kitchen & Dining Tables", "table"), ("Outdoor Sofa 2 Seater", "Furniture > Sofas", "sofa")):
            self.assertIn(kind, annotate_product_concepts("", shelf, title))

    def test_a_piece_the_garden_has_none_of_is_answered_by_that_piece(self) -> None:
        shop = _shop((
            ("Testa Metal Garden Bench", "Furniture > Outdoor Furniture > Outdoor Seating", "Garden Furniture"), ("Testa Concrete Outdoor Table", "Furniture > Outdoor Furniture > Outdoor Tables", "Garden Furniture"),
            ("Testa Oak Coffee Table", "Furniture > Tables > Accent Tables", "Coffee Tables"),
        ))
        answer = select_provider_products_for_query("outdoor coffee table", shop)
        self.assertEqual([product.title for product in answer.selected_products], ["Testa Concrete Outdoor Table"])
        self.assertEqual(answer.unmatched_query_terms, ("coffee",))

    def test_a_garden_set_is_no_single_chair(self) -> None:
        shop = _shop((
            ("Testa Outdoor Rocking Chair Black", "Furniture > Chairs", "Chairs"), ("Testa Garden Table and 4 Chairs Acacia", "Furniture > Tables", "Tables"), ("Testa Kids Garden Table and Chairs Set", "Furniture > Tables", "Tables"),
            ("Testa Rattan Garden Sofa", "Furniture > Outdoor Furniture > Outdoor Seating", "Garden Furniture"),
        ))
        for query in ("garden table and chairs", "patio table and chairs", "outdoor table and chairs"):
            self.finds(shop, query, "Acacia")
        self.finds(shop, "kids garden table and chairs", "Kids")

    def test_the_houses_and_the_campers_are_none_of_it(self) -> None:
        # The shops' "Home & Garden" holds the office's chairs, and a camper's chair says "outdoor" in its title.
        house, camp = "Home & Garden > Furniture", "Sporting Goods > Outdoor Recreation > Camping & Hiking > Camp Furniture"
        shop = _shop((
            ("Testb Office Chair Mesh Black", "Furniture > Office Furniture > Office Chairs", f"{house} > Office Chairs"), ("Testb Velvet Dining Chair Grey", "Furniture > Chairs", f"{house} > Dining Chairs"),
            ("Testb Oak Dining Table", "Furniture > Tables", f"{house} > Dining Tables"), ("Testb Chesterfield Sofa", "Furniture > Sofas", f"{house} > Sofas"), ("Testb Slatted Bench", "Furniture > Benches", "Garden & Outdoor > Benches"),
            ("Testc Folding Camping Chair Outdoor with Cup Holder", camp, "Camping Chairs"), ("Testc Outdoor Camping Table Folding", camp, "Camping Tables"), ("Testc Kids Garden Chair Frog", "Furniture > Chairs", "Kids Chairs"),
            ("Testa Folding Garden Chair Green", "Furniture > Outdoor Furniture", "Garden Furniture"), ("Testa Rattan Garden Table Grey", "Furniture > Outdoor Furniture", "Garden Furniture"),
            ("Testa Rattan Garden Sofa Grey", "Furniture > Outdoor Furniture", "Garden Furniture"),
        ))
        for query, word in (
            ("garden chairs", "Testa Folding"), ("outdoor chairs", "Testa Folding"), ("garden table", "Testa Rattan Garden Table"), ("patio table", "Testa Rattan Garden Table"), ("garden sofa", "Testa Rattan Garden Sofa"),
            ("outdoor bench", "Slatted"), ("kids garden chair", "Frog"),
        ):
            self.finds(shop, query, word)

    def test_a_step_of_the_shops_list_says_it_where_the_title_does_not(self) -> None:
        for title, shelf, listed, query in (
            ("Testb Teak Slatted Coffee Table 100cm", "Furniture > Tables", "Outdoor Coffee Tables", "outdoor coffee table"), ("Testb Teak Bench 4ft", "Furniture > Benches", "Wooden Garden Benches", "garden bench"),
            ("Testb Teak Bench 4ft", "Furniture > Benches", "Garden Benches & Seats", "garden bench"), ("Testb Stacking Chair Grey", "Furniture > Chairs", "Garden & Outdoor > Chairs", "outdoor chairs"),
            # Said of a grown-up's: no child's piece.
            ("Testb Outdoor Dining Chair Kid Friendly Grey", "Furniture > Chairs", "Chairs", "outdoor dining chair"), ("Testb La-Z-Boy Outdoor Sofa Grey", "Furniture > Sofas", "Sofas", "outdoor sofa"),
            ("Testb Outdoor Sofa Pet Friendly Fabric Grey", "Furniture > Sofas", "Sofas", "outdoor sofa"), ("Testb Outdoor Bench for Adults and Kids", "Furniture > Benches", "Benches", "outdoor bench"),
        ):
            other = ("Testa Rattan Garden Hammock", "Furniture > Outdoor Furniture", "Garden Furniture")
            self.finds(_shop(((title, shelf, listed), other)), query, title)

    def test_its_make_and_shape_may_be_said_between(self) -> None:
        for query, words in (("outdoor folding chair", ("folding", "chair")), ("garden round table", ("round", "table")), ("garden 3 seater bench", ("3", "seater", "bench")), ("outdoor corner bench", ("corner", "bench"))):
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, reading.filters), ("garden_furniture", words))
        # Another thing's name between is no shape of a bench.
        for query in ("garden table with bench", "garden kneeler bench", "garden storage bench cushion"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).query, query)


class AnotherNameOnlyWhereNoneIsCalledSoTests(_Found):
    def test_a_table_for_an_office_and_a_desk(self) -> None:
        desks, tables = (("Testa Oak Desk", "Furniture > Office Furniture > Desks", "Desks"), ("Testb White Office Desk", "Furniture > Office Furniture > Desks", "Desks")), ("Testa Oak Dining Table", "Furniture > Tables", "Dining Tables")
        self.finds(_shop((*desks, tables)), "office table", "Desk")
        self.finds(_shop((*desks, tables, ("Testa White Office Table 120cm", "Furniture > Tables", "Office Tables"))), "office table", "Office Table")
        self.finds(_shop((*desks, tables, ("Testa Folding Office Table and Chair Set", "Furniture > Furniture Sets", "Furniture Sets"))), "office tables", "Office Table")

    def test_needle_nose_and_long_nose(self) -> None:
        long_ones, others = ("Testb Long Nose Pliers 200mm", "Hardware > Tools > Pliers", "Pliers"), ("Testb Combination Pliers 180mm", "Hardware > Tools > Pliers", "Pliers")
        self.finds(_shop((long_ones, others)), "needle nose pliers", "Long Nose")
        self.finds(_shop((long_ones, others, ("Testa Needle Nose Pliers 150mm", "Hardware > Tools > Pliers", "Pliers"))), "needle nose pliers", "Needle Nose")


class AnotherNameOfAWholeSearchTests(_Found):
    TOPS = "Apparel & Accessories > Clothing > Shirts & Tops"
    SHOP = _shop((
        ("Testa Cropped Roll Neck Top", TOPS, "Tops"), ("Testa Crew Neck Top", TOPS, "Tops"), ("Testa 12 Piece Tool Kit", "Hardware > Tools > Tool Sets", "Tool Kits"),
        ("Testa Navy Golf Polo", TOPS, "Golf Polo Shirts"), ("Testb Ladies Golf Polo Shirt", TOPS, "Golf Polo Shirts"),
    ))

    def test_it_is_looked_for_by_that_word(self) -> None:
        # "Turtle neck" was read as "roll neck" and then looked for by the words typed.
        for query in ("turtle neck", "Turtleneck", "roll neck"):
            self.finds(self.SHOP, query, "Roll Neck")
        for query in ("mechanics tool kit", "mechanic's tool set", "home tool kit"):
            self.finds(self.SHOP, query, "Tool Kit")
        self.finds(self.SHOP, "golf top", "Golf Polo")
        self.finds(self.SHOP, "ladies golf tops", "Ladies Golf Polo")

    def test_only_where_no_shop_says_the_one_typed(self) -> None:
        shop = (*self.SHOP, *_shop((
            ("Testc Turtle Neck Jumper Cream", "Apparel & Accessories > Clothing", "Jumpers"), ("Testc 150 Piece Mechanics Tool Kit", "Hardware > Tools > Tool Sets", "Tool Kits"), ("Testc Womens Golf Top Pink", self.TOPS, "Golf Tops"),
        )))
        self.finds(shop, "turtle neck", "Turtle Neck")
        self.finds(shop, "mechanics tool kit", "Mechanics")
        self.finds(shop, "golf top", "Golf Top")

    def test_nor_where_it_brings_nothing_nearer(self) -> None:
        shop = _shop((("Testa Boardroom Office Table 240cm Oak", "Furniture > Tables", "Office Tables"), ("Testa Office Desk White 120cm", "Furniture > Office Furniture > Desks", "Desks")))
        answer = select_provider_products_for_query("round office table", shop)
        self.assertEqual(([product.title for product in answer.selected_products], answer.unmatched_query_terms), (["Testa Boardroom Office Table 240cm Oak"], ("round",)))



class WhatIsAskedOfTheShopTests(unittest.TestCase):
    def test_a_special_deal_is_no_thing(self) -> None:
        for query, left in (("special prices on sofas", "on sofas"), ("tv special deals", "tv"), ("special price laptop", "laptop"), ("special occasion dresses", "special occasion dresses")):
            with self.subTest(query=query):
                self.assertEqual(without_shop_talk(query)[0], left)

    def test_scents_for_the_home_and_makers_of_perfume(self) -> None:
        self.assertIsNotNone(general_search("home fragrance"))
        self.assertEqual(general_search("home fragrances"), general_search("home fragrance"))
        self.assertEqual((known_for("miu miu"), known_for("van cleef and arpels")), ("perfume", "perfume"))
        self.assertEqual(maker_beside("derek lam perfume"), ("derek lam", "perfume"))


if __name__ == "__main__":
    unittest.main()
