"""A size, a count and what stands beside them in a search (30 December 2026).

"135x190 mattress" found none of the 1,096 mattresses whose titles say "135cm by 190cm"; "size 9 white trainers" and "55 black tv"
were read as nine whites and fifty-five blacks, and lost both the size and the colour. Invented names in the shops' own patterns.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import normalize_spec_text, understand_product_query  # noqa: E402
from picwise_nlu.sizes import lengths_as_one, sides_said, size_as_one  # noqa: E402
from tests.test_picwise_words_of_30_december import _Found, _shop  # noqa: E402

SHOES, CHAIRS = "Apparel & Accessories > Shoes", "Furniture > Chairs > Kitchen & Dining Room Chairs"
TVS, HOODS = "Electronics > Video > Televisions", "Home & Garden > Kitchen & Dining > Kitchen Appliances > Range Hoods"
MATTRESSES, BEDS = "Furniture > Beds & Accessories > Mattresses", "Furniture > Beds & Accessories > Beds & Bed Frames"
RUGS, TABLES = "Home & Garden > Decor > Rugs", "Furniture > Tables > Nightstands"
SHEDS = "Home & Garden > Lawn & Garden > Outdoor Living > Outdoor Structures > Sheds, Garages & Carports"
BICYCLES = "Sporting Goods > Outdoor Recreation > Cycling > Bicycles"


class AsOneTests(unittest.TestCase):
    def test_a_size_typed_is_one_word(self) -> None:
        for typed, said in (
            ("135 x 190 mattress", "135x190 mattress"), ("135cm x 190cm mattress", "135x190cm mattress"),
            ("135 by 190 cm mattress", "135x190cm mattress"), ('66" x 54" curtains', "66x54inch curtains"),
            ("120 x 60 x 75cm desk", "120x60x75cm desk"), ("8ft x 6ft shed", "8x6ft shed"), ("6.5 x 4ft shed", "6.5x4ft shed"),
            ("4ft 6 mattress", "4ft6 mattress"), ("4 foot 6 bed", "4ft6 bed"), ("4ft 6in mattress", "4ft6 mattress"),
            ("4'6 mattress", "4ft6 mattress"), ("5 foot mattress", "5ft mattress"), ("6 ft christmas tree", "6ft christmas tree"),
            ("2 metre hdmi cable", "2m hdmi cable"), ("2 meter x 3 meter gazebo", "2x3m gazebo"), ("80 centimetre desk", "80cm desk"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(size_as_one(typed), said)

    def test_what_is_counted_is_no_size(self) -> None:
        for typed in (
            "2 x 4 seater sofas", "4ft 6 drawer chest", "6ft 2 seater sofa", "2 x 16gb ddr5", "5ft 10.5 tog duvet", "2 foot stools",
            "160 in grey", "ps5 x 2", "205/55 r16 tyres", "2 in 1 laptop", "headphones x 2 pack",
        ):
            with self.subTest(typed=typed):
                self.assertEqual(size_as_one(typed), typed)
        self.assertEqual(size_as_one("160 x 230 in grey rug"), "160x230 in grey rug")

    def test_the_letters_of_a_label(self) -> None:
        for typed, said in (
            ("size m golf polo", "medium golf polo"), ("golf polo size l", "golf polo large"), ("size s dress", "small dress"), ("size large t shirt", "large t shirt"),
            ("extra large hoodie", "xl hoodie"), ("x large hoodie", "xl hoodie"), ("size xl hoodie", "xl hoodie"), ("2xl t shirt", "xxl t shirt"),
            ("xxl t shirt", "xxl t shirt"), ("3 xl shirt", "3xl shirt"), ("xxxl shirt", "3xl shirt"), ("large rug", "large rug"), ("king size bed", "king size bed"),
            ("size 10 boots", "size 10 boots"), ("l shaped desk", "l shaped desk"), ("4 x large plant pots", "4 x large plant pots"), ("3 x small tables", "3 x small tables"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(size_as_one(typed), said)

    def test_a_title_says_its_feet_one_way(self) -> None:
        for title, said in (
            ("double 4ft 6in", "double 4ft6"), ("4'6\" double mattress", "4ft6 double mattress"), ("6 foot christmas tree", "6ft christmas tree"),
            ("6-ft tree", "6ft tree"), ("3ft 3 drawer bed", "3ft 3 drawer bed"), ("5'3\" x 7'7\"", "5ft3 x 7ft7"), ("2 foot rests", "2 foot rests"),
            ("hdmi cable 2 metre", "hdmi cable 2m"), ("1.5-meter lead", "1.5m lead"), ("light meter", "light meter"),
        ):
            with self.subTest(title=title):
                self.assertEqual(lengths_as_one(title), said)
        self.assertEqual(normalize_spec_text("V\u2011Neck Dress"), "V-Neck Dress")

    def test_the_sides_as_a_title_may_say_them(self) -> None:
        def said(word: str, title: str, **asked: bool) -> bool:
            return bool(re.search(sides_said(word, **asked), title, re.IGNORECASE | re.DOTALL))

        for title in ("135cm by 190cm", "135cm x 190cm", "135 x 190 cm", "190 x 135cm", "135x190x25cm", "135cm (W) x 190cm (L)", "W135 x L190cm", "135 \u00d7 190"):
            with self.subTest(title=title):
                self.assertTrue(said("135x190", title))
        for title in ("25 x 135 x 190", "1135 x 190", "135 x 1900", "35 x 190", "135.5 x 190"):
            with self.subTest(title=title):
                self.assertFalse(said("135x190", title))
        # Inches are no centimetres, and a curtain is so wide and so long.
        self.assertTrue(said("66x54inch", "66inch x 54inch", one_way=True))
        self.assertFalse(said("66x54inch", "66 x 54cm", one_way=True))
        self.assertFalse(said("66x54", "54 x 66", one_way=True))
        self.assertEqual(sides_said("kettle"), "")


class SidesTests(_Found):
    SHOP = _shop((
        ("Fixturon Memory Foam Mattress - Double - 4ft6 by 6ft3 (135cm by 190cm)", MATTRESSES, "Mattresses"),
        ("Fixturon Memory Foam Mattress - King - 5ft by 6ft6 (150cm by 200cm)", MATTRESSES, "Mattresses"),
        ("Sampleworks Pocket Mattress 135cm x 190cm", MATTRESSES, "Mattresses"), ("Sampleworks Coil Mattress 4ft 6in Double", MATTRESSES, "Mattresses"),
        ("Sampleworks Pocket Mattress - Small Double 4ft (120 x 190 cm)", MATTRESSES, "Mattresses"),
        ("Sampleworks EU Mattress 140cm x 200cm", MATTRESSES, "Mattresses"),
        ("Fixturon Ottoman Bed Grey - 4ft6 Double", BEDS, "Beds"), ("Fixturon Ottoman Bed Grey - 5ft King", BEDS, "Beds"),
        ("Fixturon Wooden Garden Shed 8ft x 6ft", SHEDS, "Sheds"), ("Sampleworks Metal Garden Shed 6 x 4ft", SHEDS, "Sheds"),
        ("Fixturon Shaggy Rug Grey 160x230cm", RUGS, "Rugs"), ("Sampleworks Flat Rug Grey 160cm x 230cm", RUGS, "Rugs"), ("Fixturon Shaggy Rug Blue 120 x 170 cm", RUGS, "Rugs"),
    ))

    def test_a_mattress_by_its_sides(self) -> None:
        for typed in ("135x190 mattress", "135 x 190 mattress", "135cm x 190cm mattress", "mattress 135 x 190 cm", "4ft6 mattress", "4 foot 6 mattress", "4'6 mattress"):
            self.finds(self.SHOP, typed, "135cm", "4ft 6in")
        for typed in ("150x200 mattress", "5 foot mattress"):
            self.finds(self.SHOP, typed, "150cm by 200cm")
        self.finds(self.SHOP, "120 x 190 mattress", "120 x 190")
        self.finds(self.SHOP, "4ft mattress", "120 x 190")
        self.finds(self.SHOP, "140x200 mattress", "140cm x 200cm")

    def test_beds_sheds_and_rugs(self) -> None:
        self.finds(self.SHOP, "5 foot bed", "5ft King")
        self.finds(self.SHOP, "8x6 shed", "8ft x 6ft")
        self.finds(self.SHOP, "6 x 4 shed", "6 x 4ft")
        for typed in ("160x230 rug", "160 x 230 grey rug", "grey rug 160 x 230 cm"):
            self.finds(self.SHOP, typed, "160x230cm", "160cm x 230cm")


class NumbersTests(_Found):
    SHOP = _shop((
        ("Fixturon Court Trainers White Size 9", SHOES, "Trainers"), ("Fixturon Court Trainers Black Size 9", SHOES, "Trainers"),
        ("Sampleworks Runner Trainers White Size 8", SHOES, "Trainers"), ("Sampleworks Runner Trainers Black UK 8.5", SHOES, "Trainers"),
        ('Fixturon 55" QLED TV Black', TVS, "TVs"), ('Fixturon 65" QLED TV Black', TVS, "TVs"), ('Sampleworks 55" LED TV White', TVS, "TVs"),
        ("Fixturon Cooker Hood 60cm Black", HOODS, "Cooker Hoods"), ("Fixturon Cooker Hood 90cm Black", HOODS, "Cooker Hoods"),
        ("Sampleworks Cooker Hood 60cm Steel", HOODS, "Cooker Hoods"),
        ('Fixturon Trail Mountain Bike 24" Blue', BICYCLES, "Mountain Bikes"), ('Fixturon Trail Mountain Bike 26" Blue', BICYCLES, "Mountain Bikes"),
    ))
    SETS = _shop((
        ("Fixturon Set of 4 Dining Chairs Grey", CHAIRS, "Dining Chairs"), ("Fixturon Set of 2 Dining Chairs Grey", CHAIRS, "Dining Chairs"),
        ("Sampleworks 4 Velvet Dining Chairs Green", CHAIRS, "Dining Chairs"), ("Sampleworks Dining Chair Grey 4 Legs", CHAIRS, "Dining Chairs"),
        ("Fixturon 2 Drawer Bedside Table White", TABLES, "Bedside Tables"), ("Fixturon Set of 2 Bedside Tables White", TABLES, "Bedside Tables"),
    ))

    def test_a_size_and_a_colour(self) -> None:
        for typed in ("size 9 white trainers", "size 9 trainers white", "white trainers size 9", "mens size 9 white trainers", "uk 9 white trainers"):
            self.finds(self.SHOP, typed, "White Size 9")
        self.finds(self.SHOP, "size 8.5 trainers", "UK 8.5")
        for typed in ("55 black tv", "55 tv black", "55 inch black tv"):
            self.finds(self.SHOP, typed, '55" QLED TV Black')

    def test_a_size_with_its_unit_left_out(self) -> None:
        self.finds(self.SHOP, "55 tv", '55"')
        self.finds(self.SHOP, "60 cooker hood", "60cm")
        self.finds(self.SHOP, "60 black cooker hood", "60cm Black")
        self.finds(self.SHOP, "24 mountain bike", '24"')

    def test_a_size_with_the_side_it_is_of(self) -> None:
        golf, trousers, rings = "Sporting Goods > Outdoor Recreation > Golf > Golf Clubs", "Apparel & Accessories > Clothing > Pants", "Apparel & Accessories > Jewelry > Rings"
        shop = _shop((
            ('Fixturon Tapered Golf Trousers - Navy - Waist:32"-Leg Length:34"', trousers, "Golf"), ('Fixturon Tapered Golf Trousers - Navy - Waist:34"-Leg Length:32"', trousers, "Golf"),
            ('Sampleworks Tapered Trousers - Grey - Width:36"-Length:32"', trousers, "Golf"), ('Sampleworks Chino Trousers - 32" / Pink', trousers, "Trousers"), ("Sampleworks Bookcase White 180cm", "Furniture > Shelving > Bookcases & Standing Shelves", "Bookcases"),
            ("Sampleworks Bookcase White 120cm", "Furniture > Shelving > Bookcases & Standing Shelves", "Bookcases"), ("Fixturon Tour Sand Wedge - Hand:Right-Loft:56*", golf),
            ("Fixturon Tour Sand Wedge - Hand:Right-Loft:54*", golf), ("Sampleworks Solitaire Ring 18K White Gold / 1.00 Carat", rings, "Rings"),
            ("Sampleworks Halo Ring 9ct Yellow Gold / 0.50 Carat", rings, "Rings"),
        ))
        self.finds(shop, "32 waist trousers", "Waist:32", '32" / Pink')
        self.finds(shop, "34 leg trousers", "Length:34")
        self.finds(shop, "36 waist trousers", "Width:36")
        for typed in ("waist 32 leg 34 trousers", "32/34 trousers", "trousers 32x34", "32 waist 34 leg trousers"):
            self.finds(shop, typed, "Waist:32")
        self.finds(shop, "180 tall bookcase", "180cm")
        self.finds(shop, "56 degree sand wedge", "Loft:56")
        for typed in ("18 carat gold ring", "18ct gold ring", "18k gold ring"):
            self.finds(shop, typed, "18K")
        self.finds(shop, "1 carat ring", "1.00 Carat")
        self.finds(shop, "0.5ct ring", "0.50 Carat")
        self.finds(shop, "9 carat gold ring", "9ct")

    def test_a_count_in_words(self) -> None:
        sofas, watches = "Furniture > Sofas", "Apparel & Accessories > Jewelry > Watches"
        shop = _shop((
            ("Fixturon 2 Seater Sofa Grey", sofas, "Sofas"), ("Sampleworks Two Seater Sofa Blue", sofas, "Sofas"), ("Fixturon 3 Seater Sofa Grey", sofas, "Sofas"),
            ("Fixturon Ladies Two-Tone Watch", watches, "Watches"), ("Fixturon Ladies Rose Gold Tone Watch", watches, "Watches"),
        ))
        for typed in ("two seater sofa", "2 seater sofa"):
            self.finds(shop, typed, "2 Seater", "Two Seater")
        for typed in ("two tone watch", "2 tone watch"):
            self.finds(shop, typed, "Two-Tone")

    def test_the_parts_of_the_kinds_own_name(self) -> None:
        chests = "Furniture > Cabinets & Storage > Dressers"
        shop = _shop((
            ("Fixturon Oak 3 Drawer Chest", chests, "Chests"), ("Sampleworks Chest of 3 Drawers White", chests, "Chests"),
            ("Fixturon Oak 5 Drawer Chest Model 3", chests, "Chests"), ("Sampleworks Three Drawer Chest Grey", chests, "Chests"),
        ))
        for typed in ("3 drawer chest", "three drawer chest"):
            self.finds(shop, typed, "3 Drawer Chest", "3 Drawers", "Three Drawer")

    def test_how_many_of_what_comes_in_sets(self) -> None:
        for typed in ("4 dining chairs", "set of 4 dining chairs"):
            self.assertEqual(understand_product_query(typed).concept_id, "chair")
        for typed in ("4 dining chairs", "four dining chairs"):
            self.finds(self.SETS, typed, "Set of 4", "4 Velvet")
        self.finds(self.SETS, "4 grey dining chairs", "Set of 4")
        self.finds(self.SETS, "4 dining chairs grey", "Set of 4")
        for typed in ("2 white bedside tables", "pair of white bedside tables", "two bedside tables", "bedside tables pair"):
            self.finds(self.SETS, typed, "Set of 2 Bedside")
        self.finds(self.SETS, "2 drawer bedside table", "2 Drawer")
        stools = _shop((("Fixturon Bar Stool Grey / Set of 2", CHAIRS, "Bar Stools"), ("Sampleworks Pair of Velvet Bar Stools Grey", CHAIRS, "Bar Stools"), ("Fixturon Bar Stool Grey", CHAIRS, "Bar Stools")))
        for typed in ("set of 2 bar stools", "2 bar stools", "pair of bar stools"):
            self.finds(stools, typed, "Set of 2", "Pair of")


class LettersTests(_Found):
    HOODIES = "Apparel & Accessories > Clothing > Activewear > Hoodies"
    SHOP = _shop((
        ("Fixturon Golf Polo Shirt - Navy - Size:L", "Apparel & Accessories > Clothing > Shirts & Tops", "Polo Shirts"),
        ("Sampleworks Golf Polo Shirt - White - Size:M", "Apparel & Accessories > Clothing > Shirts & Tops", "Polo Shirts"),
        ("Fixturon Plain Hoodie Black - XL", HOODIES, "Hoodies"), ("Sampleworks Zip Hoodie Black - M", HOODIES, "Hoodies"),
        ("Fixturon Zip Hoodie Grey / 2XL", HOODIES, "Hoodies"), ("Sampleworks Plain Hoodie Green X-Large", HOODIES, "Hoodies"),
        ("Sampleworks Running Club Hoodie Sand/M", HOODIES, "Men's Tops"), ("Fixturon M Series Hoodie Sand - S", HOODIES, "Hoodies"),
    ))

    def test_a_size_by_its_letter(self) -> None:
        self.finds(self.SHOP, "size l golf polo", "Size:L")
        self.finds(self.SHOP, "medium golf polo", "Size:M")
        self.finds(self.SHOP, "medium black hoodie", "Black - M")
        for typed in ("size m hoodie", "hoodie m", "m hoodie"):
            self.finds(self.SHOP, typed, "Black - M", "Sand/M")
        for query, filters in (("women s hoodie", ("women",)), ("levi s jeans", ("levi",)), ("h&m dress", ()), ("m&s dress", ()), ("dress m&s", ())):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).filters, filters)
        self.finds(self.SHOP, "small hoodie", "Sand - S")
        for typed in ("xl hoodie", "extra large hoodie", "size xl hoodie", "hoodie xl"):
            self.finds(self.SHOP, typed, "- XL", "X-Large")
        self.finds(self.SHOP, "xl black hoodie", "Black - XL")
        self.finds(self.SHOP, "xxl hoodie", "2XL")


if __name__ == "__main__":
    unittest.main()
