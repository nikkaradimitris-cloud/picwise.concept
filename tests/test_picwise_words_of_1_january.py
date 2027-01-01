"""What every open page was found to hold that its own title calls another thing (the server's catalogue, 1 January 2027): of 84,533 products on
890 pages thirteen steel bottles among the soft toys, and a baby's comforter read as a duvet. Invented names in the shops' own forms of title.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tests")]

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from test_picwise_words_of_30_december import _Found, _shop  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
