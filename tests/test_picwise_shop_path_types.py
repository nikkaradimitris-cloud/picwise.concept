"""A shop's type written as its shop software's paths of shelves, read at the narrowest shelf.

The daily task of 2026-12-15, the look of each kind's own lines read as no kind: GamingKit and
PCHUB.UK type their products by their shop's own paths of shelves, from the root, joined by
"/", several paths joined by ".", with HTML codes left in: "Default Category/Storage/Telecom
&amp; Navigation/Mobile &amp; Accessories/Mobile Phones". Read as one shelf such a type named
no kind PicWise knows, or listed one among unknown ones, and the type being the authority the
product was doubtful though Google's category and its title agreed: on the catalogue of 14/12,
188 of the 284 products on Google's "Mobile Phones", 301 of the 562 on "Hubs & Switches".

Pinned here, with the shops' own types and titles: the narrowest shelf of the deepest path is
the type ("Keyboards", "Mobile Phones", "Smartphones", "Hospitality TVs", "Switches"); the
first of the deepest when several are; an accessory's path is still an accessory; a type with
"/" that starts at no root ("Laptops/Notebooks", two names on one shelf) is read as before.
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

from picwise_nlu.concept_understanding import _shop_path_type, annotate_product_concepts  # noqa: E402

PHONES = "Electronics > Communications > Telephony > Mobile Phones"
KEYBOARDS = "Electronics > Electronics Accessories > Computer Components > Input Devices > Keyboards"
TVS = "Electronics > Video > Televisions"
SWITCHES = "Electronics > Networking > Hubs & Switches"
CASES = "Electronics > Communications > Telephony > Mobile Phone Accessories > Mobile Phone Cases"
TELECOM = "Default Category/Storage/Telecom &amp; Navigation/Mobile &amp; Accessories/"


class ShopPathTypeTests(unittest.TestCase):
    def test_the_narrowest_shelf_of_the_deepest_path(self) -> None:
        self.assertEqual(_shop_path_type(TELECOM + "Mobile Phones"), "Mobile Phones")
        self.assertEqual(
            _shop_path_type("Default Category/Peripherals/Keyboards.PCHub Root/Peripherals/Keyboards"), "Keyboards"
        )
        self.assertEqual(
            _shop_path_type("Default Category/Networking/Switches.Default Category/Personal Stock.PCHub Root/IT "
                            "Equipment &amp; Spares.PCHub Root/Networking/Switches"),
            "Switches",
        )

    def test_the_narrowest_shelf_naming_a_kind_from_the_narrowest_up(self) -> None:
        self.assertEqual(
            _shop_path_type("Default Category/Audio Visual/AV &amp; Accessories/Home Audio &amp; Speakers/Loudspeakers"),
            "Home Audio & Speakers",
        )
        self.assertEqual(_shop_path_type("Default Category/Monitor &amp; TV&#039;s/LED TV&#039;s"), "LED TVs")
        self.assertEqual(_shop_path_type("Default Category/Desktop PC&#039;s/Barebone PC&#039;s"), "Barebone PCs")
        self.assertEqual(_shop_path_type("Default Category/Desktop PC&#039;s/Refurbished Lines"), "Desktop PCs")

    def test_a_type_that_starts_at_no_root_is_as_it_was(self) -> None:
        for product_type in ("Laptops/Notebooks", "Jewellery > Rings", "Default Category", ""):
            with self.subTest(product_type=product_type):
                self.assertEqual(_shop_path_type(product_type), product_type)


class KindsTests(unittest.TestCase):
    def test_the_products_their_category_and_title_agree_on(self) -> None:
        for product_type, category, title, kinds in (
            (TELECOM + "Mobile Phones", PHONES, 'Nokia 3210 (2024) - 4G. VoLTE. 2.4". 2MP. 64MB/128MB Grunge Black',
             {"mobile_phone"}),
            (TELECOM + "Smartphones", PHONES,
             'Prestigio Grace B7 LTE 14.5 cm (5.7") Dual SIM Android 7.0 4G Micro-USB 1 GB 16 GB 2800 mAh Black',
             {"smartphone"}),
            ("Default Category/Peripherals/Keyboards.PCHub Root/Peripherals/Keyboards", KEYBOARDS,
             "Manhattan Keyboard UK USB Wired. Standard Qwerty layout. Black. Full Size", {"keyboard"}),
            ("Default Category/Audio Visual/AV &amp; Accessories/Televisions &amp; Accessories/Televisions/"
             "Hospitality TVs", TVS, 'LG 50UA751C hospitality TV 127 cm (50") 4K Ultra HD Smart TV Black',
             {"television"}),
            ("Default Category/Networking/Switches.PCHub Root/Networking/Switches", SWITCHES,
             "TP-Link LS1005G network switch Unmanaged Gigabit Ethernet (10/100/1000) Black", {"network_switch"}),
            ("Default Category/Monitor &amp; TV&#039;s/LED TV&#039;s", TVS,
             'Sony BRAVIA 8 Series 55" OLED 4K HDR Display with Google TV', {"television"}),
            ("Default Category/Audio Visual/AV &amp; Accessories/Home Audio &amp; Speakers/Loudspeakers",
             "Electronics > Audio > Audio Components > Speakers",
             "Vivolink Audiopack Subwoofer 6.5 40W + 2 x premium ceiling speakers (Limited Black)", {"speaker"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(set(annotate_product_concepts(product_type, category, title)), kinds)

    def test_an_accessorys_path_is_still_an_accessory(self) -> None:
        kinds = set(annotate_product_concepts(TELECOM + "Mobile Phone Cases", CASES,
                                              "Samsung Galaxy S24 Clear Case Transparent"))
        self.assertNotIn("smartphone", kinds)
        self.assertNotIn("mobile_phone", kinds)


if __name__ == "__main__":
    unittest.main()
