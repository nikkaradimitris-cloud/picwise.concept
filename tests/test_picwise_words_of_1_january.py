"""What every open page was found to hold that its own title calls another thing (the server's catalogue, 1 January 2027): of 84,533 products on
890 pages thirteen steel bottles among the soft toys, and a baby's comforter read as a duvet. And what 11,744 searches, made of the shops' own
names, lists and everyday words, ended on nothing with, though the shops have the thing. Invented names in the shops' own forms of title.
"""
from __future__ import annotations

import sys
import unittest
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


class TheWordsOfAnUnsureSearchStandTogetherTests(_Found):
    """One word of the search says another thing than its kind: the answer is what the whole name names, or nothing. The live site had answered "pet bed"
    with a sofa bed at £830, "baby hat" with a lamp and "bath toys" with a perfume, each "the only product PicWise found for this search"."""

    SHOP = _shop((
        ("Testa Vintage Pet Friendly Bamboo Design Sofa Bed with Storage", "Furniture > Sofas", "Sofa Beds"), ("Testa Grey Double Bed Frame", "Furniture > Beds & Accessories > Beds & Bed Frames", "Beds"),
        ("Testa Dressing Table Desk Grey Gloss Modern Makeup Organiser", "Furniture > Tables", "Dressing Tables"), ("Testa Oak Desk", "Furniture > Office Furniture > Desks", "Desks"),
        ("Trestle Table Office Desk White Modern Workstation", "Furniture > Office Furniture > Desks", "Desks"), ("The Football Drinking Game T-Shirt - Charcoal / 3XL", "Apparel & Accessories > Clothing > Shirts & Tops", "T-Shirts"),
        ("Testa Football Size 5", "Sporting Goods > Athletics > Soccer > Soccer Balls", "Footballs"), ("1980s Vintage Testa Door Knocker Earrings", "Apparel & Accessories > Jewelry > Earrings", "Earrings"),
        ("Testa 2 Seater Garden Bench Natural Patio Furniture Outdoor", "Furniture > Outdoor Furniture > Outdoor Seating > Outdoor Benches", "Garden Furniture"), ("Testa Slatted Hallway Bench", "Furniture > Benches", "Benches"),
        ("Testa Rattan Garden Table", "Furniture > Outdoor Furniture > Outdoor Tables", "Garden Furniture"), ("Testa Oak Dining Table", "Furniture > Tables", "Dining Tables"),
        ("Testa Wall Mounted Wine And Glass Rack", "Home & Garden > Kitchen & Dining > Food Storage > Wine Racks", "Wine Racks"), ("Testa Wooden Kitchen Paper Towel Holder", "Home & Garden > Kitchen & Dining", "Paper Towel Holders"),
        ("Testa Sand and Water Table Kids Outdoor Play", "Toys & Games > Outdoor Play Equipment", "Sandpits"), ("Testa Basketball Hoop and Backboard Outdoor", "Sporting Goods", "Basketball Hoops"),
        ("Testa FX3 Electric Golf Trolley - XL Lithium Battery", "Sporting Goods > Outdoor Recreation > Golf", "Golf Trolleys"), ("Testa SureColor Large Format Printer (with stand)", "Electronics > Print, Copy, Scan & Fax > Printers", "Printers"),
        ("Testa AX3000 Wall Plate WiFi 6 Access Point", "Electronics > Networking > Wireless Access Points", "Access Points"), ("Testa Vintage Door Knocker Clip-On Earrings", "Apparel & Accessories > Jewelry > Earrings", "Earrings"),
        ("Testa Power Rack with Cable System", "Sporting Goods > Exercise & Fitness", "Power Racks"),
    ))

    def test_words_scattered_in_a_title_name_nothing(self) -> None:
        for query in ("pet bed", "desk organiser", "football games", "golf trolley battery", "printer stands", "power cables"):
            self.finds(self.SHOP, query)

    def test_nor_does_a_name_that_goes_before_another_things(self) -> None:
        for query in ("door knockers", "wall plates"):
            self.finds(self.SHOP, query)

    def test_the_whole_name_is_found_with_a_word_or_two_between(self) -> None:
        for query, word in (("wine racks", "Wine And Glass Rack"), ("paper towel holders", "Paper Towel"), ("water tables", "Water Table"), ("basketball backboards", "Backboard")):
            self.finds(self.SHOP, query, word)

    def test_what_stands_outdoors_is_the_gardens(self) -> None:
        for query in ("garden bench", "outdoor bench", "garden benches", "patio bench"):
            self.finds(self.SHOP, query, "Garden Bench")
        self.finds(self.SHOP, "outdoor table", "Garden Table")
        self.finds(self.SHOP, "bench", "Hallway Bench")

    def test_the_table_of_an_office_is_a_desk(self) -> None:
        self.finds(self.SHOP, "office table", "Oak Desk", "Office Desk")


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
