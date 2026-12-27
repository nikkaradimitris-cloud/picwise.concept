"""Polo shirts, joggers, track tops, gilets and tracksuits are kinds; "jumpers", "tees" and "cardigans" are names.

The daily task of 2026-12-16, the look of each kind's own lines read as no kind and its finds
on the server's catalogue of 15/12: Google's "Shirts & Tops" held 2,155 of its 6,022 products
read as no kind or doubtful, "polo" the commonest word of their titles (665 titles hold it, the
shops' "Peacoat Women's Heritage Pia American Polo - XS"); "Outfit Sets" 765 of 765 ("tracksuit"
in 715 titles); "Pants" 592 of 1,111 ("track pant" 184, "jogger" 148); "Coats & Jackets" 431 of
1,019 ("track top" 439 titles); "Vests" 151 of 152 (gilets). The lexicon had none of these kinds,
and a buyer was answered with another: "polo shirt" read as shirt showed shirts and no polo,
"track pants" read as trousers no track pant, "track jacket" read as jacket no track top. And it
listed "jumper", "tee" and "cardigan" in the singular alone, so "Funny Christmas Jumpers Pack"
and "Classic Tees" named nothing.

Pinned here: each new kind read from the shops' titles and shelves, and asked for by its
names; a polo shirt a kind of shirt, joggers of trousers, a track top, a gilet and a tracksuit kinds
of their own; a "Polo Neck Jumper" a jumper, a VW Polo's
brake pads brake pads; a "Baby Jogger" pushchair's brand no joggers when its title names the
pushchair. The titles are written in the shops' shape; the categories are the shops' and Google's.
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

from picwise_nlu.concept_understanding import RIDING_MARKER, annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_taxonomy.comparison_rules import comparison_rule  # noqa: E402

SHOP_TOPS = "Clothing & Accessories > Clothing > Shirts & Tops"
TOPS = "Apparel & Accessories > Clothing > Shirts & Tops"
ACTIVEWEAR = "Clothing & Accessories > Clothing > Activewear"
SHOP_TROUSERS = "Clothing & Accessories > Clothing > Trousers & Jeans"
OUTFITS = "Clothing & Accessories > Clothing > Outfit Sets"
SHOP_JACKETS = "Clothing & Accessories > Clothing > Outerwear > Coats & Jackets"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class NewKindsTests(unittest.TestCase):
    def test_a_polo_is_a_polo_shirt_and_a_shirt(self) -> None:
        for product_type, category, title in (
            ("", SHOP_TOPS, "Peacoat Women's Heritage Pia American Polo - XS"),
            ("", SHOP_TOPS, "White BB1 Classic Vintage Striped Polo - XS"),
            ("", SHOP_TOPS, "Albert Tennis Polo - S"),
            ("Shirts", "", "Men's Pique Polo Shirt"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, category, title), {"polo_shirt", "shirt"})

    def test_track_pants_and_joggers_are_joggers_and_trousers(self) -> None:
        for category, title in (
            (ACTIVEWEAR, "Navy Heritage Track Pant - S"),
            (SHOP_TROUSERS, "Fila Navy Lonny Drawstring Joggers - M"),
            (SHOP_TROUSERS, "Beige Tennis Advantage Track Pant - S"),
            (SHOP_TROUSERS, "Casa Country Club Jogger - M"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"joggers", "trousers"})

    def test_a_tracksuit_set_is_a_tracksuit(self) -> None:
        for title in (
            "Men's Fila Navy Nero 2 Velour Tracksuit Set - M / XXL",
            "Men's Oak Buff Tie Breaker Funnel Neck Tracksuit Set - XXL / 3XL",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", OUTFITS, title), {"tracksuit"})
        # Another set of clothes is a set of clothes since 2026-12-28 ("Everyday words").
        self.assertEqual(_kinds("", OUTFITS, "Women's Blue Monique Matching Set - XS / M"), {"co_ord"})

    def test_a_track_top_is_a_kind_of_its_own_not_a_jacket(self) -> None:
        # Sportswear, filed by shops under jackets, sweatshirts or activewear alike: a buyer asking for a
        # jacket (one of the quality meter's 40 searches) is not answered with track tops (the look of
        # 16/12 put five among the first twelve cards of "jacket" when they were jackets).
        for category, title in (
            (ACTIVEWEAR, "Irving Velour Track Top - M"),
            (SHOP_JACKETS, "Navy Pro Tennis Heritage Track Top - M"),
            (SHOP_JACKETS, "adidas Tiro Primeblue Track Jacket - Purple - Purple / XS"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"track_top"})

    def test_a_gilet_is_a_kind_of_its_own_not_a_jacket(self) -> None:
        # Sleeveless: a buyer asking for a jacket is not answered with gilets (the look of
        # 16/12 put a £21.99 puffer gilet among the first cards of "jacket" when it was one).
        for category, title in (
            ("Clothing & Accessories > Clothing > Outerwear > Gilets", "Milton Archive Puffa Gilet - M"),
            ("Apparel & Accessories > Clothing > Outerwear > Vests", "Women's Longline Hooded Puffer Gilet"),
            (SHOP_JACKETS, "Padded Gilet - M"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", category, title), {"gilet"})
        self.assertEqual(
            _kinds("", "Apparel & Accessories > Clothing > Activewear > Motorcycle Protective Clothing > "
                   "Motorcycle Jackets", "Venti Gilet Motorcycle Jacket Black Mens"),
            # For riding, so an answer to who asks for a motorcycle's (27 December 2026).
            {"jacket", RIDING_MARKER},
        )
        self.assertEqual(
            _kinds("", "Apparel & Accessories > Clothing > Outerwear > Coats & Jackets", "Men's Quilted Jacket"),
            {"jacket"},
        )

    def test_the_singular_pant_names_trousers(self) -> None:
        # The lines still unread by the day's code (16/12): "Raw Umber Lanz Corduroy Pocket Pant" no kind.
        self.assertEqual(_kinds("", SHOP_TROUSERS, "Raw Umber Lanz Corduroy Pocket Pant - L"), {"trousers"})
        self.assertEqual(_kinds("", ACTIVEWEAR, "Boys Lie Let Love Guide My Way Kimmy Jogger Pant - Pink / XS"),
                         {"joggers", "trousers"})
        self.assertEqual(_kinds("", "", "Corby Pant Press"), {"__uncertain_kind__"})

    def test_the_plurals_the_lexicon_lacked_name_their_kind(self) -> None:
        self.assertEqual(_kinds("", TOPS, "Funny Christmas Jumpers Pack"), {"sweater"})
        self.assertEqual(_kinds("", TOPS, "Wool Cardigans"), {"sweater"})
        self.assertEqual(_kinds("", TOPS, "Classic Tees"), {"t_shirt"})

    def test_a_polo_named_in_passing_is_no_polo_shirt(self) -> None:
        self.assertEqual(_kinds("", TOPS, "Ribbed Polo Neck Jumper"), {"sweater"})
        self.assertEqual(
            _kinds("", "Vehicles & Parts > Vehicle Parts & Accessories", "Brake Pads for VW Polo 2009-2017"),
            {"brake_pads"},
        )
        self.assertNotIn("polo_shirt", _kinds("", TOPS, "Polo Ralph Lauren Custom Fit Oxford Shirt"))
        # "Tennis" after a kind's name makes it a tennis thing ("Table Tennis Table"); not when the
        # lead goes on to name the kind's broader one: no accessory (doubtful, found by its words).
        self.assertNotEqual(_kinds("", ACTIVEWEAR, "Fila Polo Tennis Shirt"), {"__accessory__"})
        self.assertEqual(_kinds("", "Furniture > Tables", "Table Tennis Table"), {"__uncertain_kind__"})
        self.assertEqual(
            _kinds("", "Baby & Toddler > Baby Transport > Baby Strollers", "Baby Jogger City Mini GT2 Pushchair"),
            {"baby_stroller"},
        )

    def test_each_new_kind_is_chosen_by_size_and_style(self) -> None:
        for kind in ("polo_shirt", "joggers", "track_top", "gilet", "tracksuit"):
            with self.subTest(kind=kind):
                self.assertEqual(comparison_rule(kind).comparison_class, "fit")


class BuyersQueriesTests(unittest.TestCase):
    def test_a_buyer_is_answered_with_the_kind_named(self) -> None:
        for query, kind in (
            ("polo shirt", "polo_shirt"),
            ("polo", "polo_shirt"),
            ("polos", "polo_shirt"),
            ("track pants", "joggers"),
            ("joggers", "joggers"),
            ("jogging bottoms", "joggers"),
            ("tracksuit bottoms", "joggers"),
            ("tracksuit", "tracksuit"),
            ("track top", "track_top"),
            ("track jacket", "track_top"),
            ("gilet", "gilet"),
            ("body warmer", "gilet"),
            ("jumpers", "sweater"),
            ("polo neck", "sweater"),
            ("tees", "t_shirt"),
            ("jacket", "jacket"),
            ("shirt", "shirt"),
            ("trousers", "trousers"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)


if __name__ == "__main__":
    unittest.main()
