"""Whom a thing is for, what is not so, and what January's searches name (27 December 2026, looks 120 and 121 on the server)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402

CLOTHES = "Apparel & Accessories > Clothing > "
COATS = CLOTHES + "Outerwear > Coats & Jackets"
LIGHTS = "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"
TOYS = "Toys & Games > Toys > Dolls, Playsets & Toy Figures > Action & Toy Figures"
BOOTS = "Apparel & Accessories > Shoes"


def _ean(base: int) -> str:
    digits = f"{base:012d}"
    total = sum(int(digit) * (3 if index % 2 else 1) for index, digit in enumerate(digits))
    return digits + str((10 - total % 10) % 10)


def products(*rows: tuple[str, str]) -> tuple[ProviderProduct, ...]:
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"w{place}", title=title, brand="", category_text=shelf,
            product_url=f"https://fixture.example.invalid/out/w{place}", image_url=f"https://fixture.example.invalid/img/w{place}.jpg",
            price_text=f"{20 + place * 3}.00", availability_text="in stock", currency="GBP",
            raw={"merchant_name": "Fixture Store One", "product_type": "", "google_product_category": shelf, "ean": _ean(500000194000 + place)},
        )
        for place, (title, shelf) in enumerate(rows)
    )


class WhomItIsForTests(unittest.TestCase):
    def shown(self, query: str, held: tuple[ProviderProduct, ...]) -> set[str]:
        return {product.title for product in select_provider_products_for_query(query, held, shown=24).selected_products}

    def test_what_says_it_is_for_the_other_is_never_the_answer(self) -> None:
        held = products(("Fixturon Men's Puffer Coat - Ocean Wave", COATS), ("Fixturon Pink Faux Fur Coat", COATS), ("Fixturon Kids Duffle Coat", COATS))
        for query in ("womens winter coat", "ladies coat", "women's coat"):
            with self.subTest(query=query):
                self.assertEqual(self.shown(query, held), {"Fixturon Pink Faux Fur Coat"})
        self.assertEqual(self.shown("mens coat", held), {"Fixturon Men's Puffer Coat - Ocean Wave"})
        swim = products(("Fixturon Neon Bikini Bottom", CLOTHES + "Swimwear"), ("Fixturon Red Swim Short", CLOTHES + "Swimwear"))
        self.assertEqual(self.shown("mens swimwear", swim), {"Fixturon Red Swim Short"})
        self.assertEqual(self.shown("womens swimwear", swim), {"Fixturon Neon Bikini Bottom"})

    def test_only_for_the_other_is_none(self) -> None:
        held = products(*((f"Fixturon Women's Longline Gilet {size}", CLOTHES + "Outerwear > Vests") for size in ("Khaki", "Navy", "Black")))
        self.assertEqual(self.shown("mens gilet", held), set())
        self.assertEqual(len(self.shown("womens gilet", held)), 3)

    def test_what_a_child_wears_says_so(self) -> None:
        grown_ups = (("Fixturon Men's Football Jacket", COATS), ("Fixturon Puffer Jacket", COATS))
        for query in ("kids jacket", "boys jacket", "girls jacket", "toddler jacket"):
            with self.subTest(query=query):
                self.assertEqual(self.shown(query, products(*grown_ups)), set())
        held = products(*grown_ups, ("Fixturon Kids Denim Jacket", COATS), ("Fixturon Girls Jacket Red", COATS))
        self.assertEqual(self.shown("kids jacket", held), {"Fixturon Kids Denim Jacket", "Fixturon Girls Jacket Red"})
        self.assertEqual(self.shown("girls jacket", held), {"Fixturon Kids Denim Jacket", "Fixturon Girls Jacket Red"})
        self.assertEqual(self.shown("boys jacket", held), {"Fixturon Kids Denim Jacket"})
        # With another word that no child's has, the child's still, not the grown-ups' that have it.
        self.assertEqual(self.shown("kids puffer jacket", held), {"Fixturon Kids Denim Jacket", "Fixturon Girls Jacket Red"})

    def test_a_shop_s_shelf_for_boys_makes_no_childs_cap(self) -> None:
        hats = CLOTHES[:-3].replace("Clothing", "Clothing Accessories") + " > Hats"
        held = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"b{place}", title=title, brand="", category_text=hats,
                product_url=f"https://fixture.example.invalid/out/b{place}", image_url=f"https://fixture.example.invalid/img/b{place}.jpg",
                price_text=f"{9 + place}.00", availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Store One", "product_type": "Kids' Accessories", "google_product_category": hats,
                     "ean": _ean(500000195000 + place)},
            )
            for place, title in enumerate(("Fixturon Women's Rude Slogan Baseball Cap", "Fixturon Kids Dinosaur Baseball Cap"))
        )
        self.assertEqual(self.shown("girls hat", held), {"Fixturon Kids Dinosaur Baseball Cap"})

    def test_a_toy_for_the_smallest_says_so(self) -> None:
        held = products(("Fixturon Ettercap Miniature Figure", TOYS), ("Fixturon Red Skull Action Figure", TOYS), ("Fixturon Baby Rattle Toy 6m+", TOYS),
                        ("Fixturon Beanie Babies Plush Toy", TOYS))
        for query in ("toys for 1 year old", "toys for 18 months", "toys for toddlers"):
            with self.subTest(query=query):
                self.assertNotIn("Fixturon Ettercap Miniature Figure", self.shown(query, held))
                self.assertNotIn("Fixturon Red Skull Action Figure", self.shown(query, held))
                self.assertNotIn("Fixturon Beanie Babies Plush Toy", self.shown(query, held))


class NotSoTests(unittest.TestCase):
    def test_non_dimmable_is_no_dimmable(self) -> None:
        rows = [("Fixturon LED Downlight 18W Dimmable White", LIGHTS), ("Fixturon LED Downlight 6W Cool White", LIGHTS)]
        ask = WhomItIsForTests.shown
        for query in ("non dimmable downlights", "non-dimmable downlights", "not dimmable downlight"):
            with self.subTest(query=query):
                self.assertEqual(ask(self, query, products(*rows)), {rows[1][0]})  # type: ignore[arg-type]
                says_so = [*rows, ("Fixturon Round Downlight Non-Dimmable 4W", LIGHTS)]
                self.assertEqual(ask(self, query, products(*says_so)), {says_so[2][0]})  # type: ignore[arg-type]
        self.assertEqual(ask(self, "dimmable downlights", products(*rows)), {rows[0][0]})  # type: ignore[arg-type]


class JanuarysWordsTests(unittest.TestCase):
    def test_each_is_a_kind_of_its_own(self) -> None:
        for query, kind in (
            ("wellies", "wellingtons"), ("wellington boots", "wellingtons"), ("ski jacket", "ski_jacket"), ("ski trousers", "ski_trousers"),
            ("salopettes", "ski_trousers"), ("ski gloves", "ski_gloves"), ("ski boots", "ski_boots"), ("pillow cases", "pillowcase"),
            ("mules", "mules"), ("oxford shoes", "formal_shoes"), ("brogues", "formal_shoes"), ("kneeling chair", "kneeling_chair"),
            ("nursing chair", "nursing_chair"), ("locket", "locket"), ("bum bag", "waist_bag"), ("running belt", "waist_bag"),
            ("heart rate monitor", "heart_rate_monitor"), ("bike lights", "bike_light"), ("wall plugs", "wall_plug"), ("baby clothes", "baby_clothes"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_shop_s_own_wrong_type_makes_no_clothes_of_its_lamps(self) -> None:
        # A shop of lamps types 239 of them "Baby Clothes", the example its shop's builder came with.
        self.assertNotIn("baby_clothes", annotate_product_concepts("Baby Clothes", LIGHTS, "Fixturon Linen Pendant Light for Bedroom"))

    def test_what_only_has_the_word_is_not_it(self) -> None:
        held = products(
            ("Fixturon Blank Moscow Mule Mug", "Home & Garden > Kitchen & Dining > Tableware > Drinkware > Mugs"),
            ("Oxford Kickback Motorcycle Boots", BOOTS), ("Fixturon Tan Suede Chelsea Boots", BOOTS), ("Fixturon Brogue Derby Shoes", BOOTS),
        )
        for query, titles in (("mules", set()), ("oxford shoes", {"Fixturon Brogue Derby Shoes"}), ("wellies", set())):
            with self.subTest(query=query):
                self.assertEqual({product.title for product in select_provider_products_for_query(query, held, shown=8).selected_products}, titles)


if __name__ == "__main__":
    unittest.main()
