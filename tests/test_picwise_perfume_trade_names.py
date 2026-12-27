"""The names the perfume trade gives its own products: eau de toilette, eau de parfum, parfum, cologne.

The daily task of 2026-12-15. The lexicon named perfume only "perfume", "perfumes" and
"fragrance", so a product titled "... Eau de Toilette 100ml" or "... Eau de Parfum Spray 50ml"
named no kind, and Google's shelf "Perfume & Cologne", the one line of the kind's list
(`data/kind_lines/google_lines_by_kind.json`), named none either: after a singular, "&"
shares the noun that follows, and "Cologne" was no name of any kind. Such products had no
kind, so a search for "perfume" never showed them; a search for "eau de toilette" was read as
no kind and found them by their words; and a men's eau de toilette its shop filed under
Google's "Watches" was read as a watch (the quality meter of 13/12, the cards of "watches").

Pinned here: under "Perfume & Cologne" a product is perfume, its title naming eau de toilette
or eau de parfum (with "Spray" after it, as the labels say) making it that narrower kind too,
so "perfume" finds both and "eau de parfum" only its own; eau de cologne is perfume; the aisle
rule still keeps a city's name in a puzzle and the home fragrances' shelf out ("fragrances",
the plural, stays no name: Google's "Home Fragrances" holds diffusers and candles); a
misfiled eau de toilette is no watch; "Aftershave" is left as it was (a balm or a fragrance).
The titles are written in the shops' shape; the categories are Google's.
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

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_nlu.product_concepts import broader_concepts  # noqa: E402

COSMETICS = "Health & Beauty > Personal Care > Cosmetics"
PERFUME_SHELF = COSMETICS + " > Perfume & Cologne"
BATH = COSMETICS + " > Bath & Body"
HOME_FRAGRANCES = "Home & Garden > Decor > Home Fragrances"
WATCHES = "Apparel & Accessories > Jewelry > Watches"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class PerfumeShelfTests(unittest.TestCase):
    def test_an_eau_de_toilette_is_perfume_and_its_own_narrower_kind(self) -> None:
        for product_type, title in (
            ("Cosmetics & Skincare", "Jacques Bogart One Man Show Eau De Toilette 100ml"),
            ("", "Calvin Klein CK One Eau de Toilette Spray 200ml"),
            ("", "Hugo Boss Bottled Eau de Toilette for Men 100ml"),
            ("", "Versace Eros Eau de Toilette 100ml Gift Set"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, PERFUME_SHELF, title), {"eau_de_toilette", "perfume"})

    def test_an_eau_de_parfum_is_perfume_and_its_own_narrower_kind(self) -> None:
        for product_type, title in (
            ("", "Chanel No 5 Eau de Parfum Spray 50ml"),
            ("Fragrance", "Dior Sauvage Eau de Parfum 100ml"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, PERFUME_SHELF, title), {"eau_de_parfum", "perfume"})

    def test_the_shelf_itself_says_perfume(self) -> None:
        # "EDP" says which perfume too (27 December 2026).
        self.assertEqual(_kinds("", PERFUME_SHELF, "Lattafa Khamrah 100ml EDP"), {"eau_de_parfum", "perfume"})
        for title in (
            "Chanel No 5 Parfum 7.5ml",
            "Calvin Klein Fragrances Gift Set",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", PERFUME_SHELF, title), {"perfume"})

    def test_an_eau_de_cologne_is_perfume(self) -> None:
        self.assertEqual(_kinds("", COSMETICS, "4711 Original Eau de Cologne 100ml"), {"perfume"})


class WhatStaysAsItWasTests(unittest.TestCase):
    def test_a_citys_name_on_another_aisle_is_no_perfume(self) -> None:
        self.assertNotIn(
            "perfume", _kinds("", "Toys & Games > Puzzles", "Cologne Cathedral 1000 Piece Jigsaw Puzzle")
        )

    def test_the_home_fragrances_are_no_perfume(self) -> None:
        for category, title in (
            (HOME_FRAGRANCES, "Lavender Reed Diffuser 100ml"),
            (HOME_FRAGRANCES + " > Candles", "Yankee Candle Large Jar"),
            (HOME_FRAGRANCES, "Linen Parfum Room Spray 250ml"),
        ):
            with self.subTest(title=title):
                self.assertNotIn("perfume", _kinds("", category, title))

    def test_an_eau_de_toilette_filed_under_watches_is_no_watch(self) -> None:
        kinds = _kinds("Cosmetics & Skincare", WATCHES, "Jacques Bogart One Man Show Eau De Toilette 100ml")
        self.assertNotIn("watch", kinds)

    def test_an_aftershave_balm_is_no_perfume(self) -> None:
        self.assertNotIn("perfume", _kinds("", BATH, "Nivea Men Aftershave Balm 100ml"))


class SearchTests(unittest.TestCase):
    def test_the_searches_read_their_own_kinds(self) -> None:
        for query, kind in (
            ("perfume", "perfume"),
            ("eau de toilette", "eau_de_toilette"),
            ("eau de parfum", "eau_de_parfum"),
            ("cologne", "perfume"),
            ("parfum", "perfume"),
        ):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_search_for_perfume_holds_both_narrower_kinds(self) -> None:
        for kind in ("eau_de_toilette", "eau_de_parfum"):
            with self.subTest(kind=kind):
                self.assertIn("perfume", broader_concepts(kind))


if __name__ == "__main__":
    unittest.main()
