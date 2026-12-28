"""What the live site's own answers showed on 28 December 2026: a colour of two words, a maker's name that says "boys", the word a
search gives up first, and two kinds no shop here sells."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_picwise_whom_it_is_for as whom  # noqa: E402
from picwise_nlu.concept_understanding import understand_product_query  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402

KNITS = "Apparel & Accessories > Clothing > Shirts & Tops > Sweaters"
HATS = "Apparel & Accessories > Clothing Accessories > Hats"
SOFAS = "Furniture > Sofas"


class WordsOf28DecemberTests(unittest.TestCase):
    def asked(self, query: str, *rows: tuple[str, str]) -> tuple[set[str], tuple[str, ...]]:
        found = select_provider_products_for_query(query, whom.products(*rows), shown=24)
        return {product.title for product in found.selected_products}, tuple(found.unmatched_query_terms)

    def test_navy_blue_is_navy(self) -> None:
        rows = (("Fixturon Wool Jumper - Navy", KNITS), ("Fixturon Crew Jumper Navy Blue", KNITS), ("Fixturon Sky Blue Jumper", KNITS), ("Fixturon Grey Jumper", KNITS))
        for query in ("navy blue jumper", "navy jumper"):
            with self.subTest(query=query):
                self.assertEqual(self.asked(query, *rows), ({"Fixturon Wool Jumper - Navy", "Fixturon Crew Jumper Navy Blue"}, ()))
        self.assertEqual(self.asked("blue jumper", *rows)[0], {"Fixturon Crew Jumper Navy Blue", "Fixturon Sky Blue Jumper"})
        sofas = (("Fixturon Velvet Sofa Olive", SOFAS), ("Fixturon Velvet Sofa Green", SOFAS), ("Fixturon Linen Sofa Charcoal", SOFAS), ("Fixturon Linen Sofa Grey", SOFAS))
        self.assertEqual(self.asked("olive green sofa", *sofas), ({"Fixturon Velvet Sofa Olive"}, ()))
        self.assertEqual(self.asked("charcoal grey sofa", *sofas), ({"Fixturon Linen Sofa Charcoal"}, ()))
        # Two colours that are two stay two.
        self.assertEqual(self.asked("black white sofa", *sofas, ("Fixturon Sofa Black and White", SOFAS))[0], {"Fixturon Sofa Black and White"})

    def test_whom_it_is_for_is_given_up_before_what_it_is(self) -> None:
        rows = (
            ("Fixturon Snowman Christmas Jumper - Navy", KNITS), ("Fixturon Reindeer Christmas Jumper", KNITS), ("Fixturon Pudding Christmas Jumper", KNITS),
            ("Fixturon Bauble Christmas Jumper", KNITS), ("Fixturon Womens Christmas Jumper", KNITS), ("Fixturon Mens Cable Jumper", KNITS), ("Fixturon Mens Wool Jumper", KNITS),
        )
        shown, unmatched = self.asked("mens christmas jumper", *rows)
        self.assertEqual(shown, {title for title, _shelf in rows[:4]})
        self.assertEqual(unmatched, ("mens",))
        # One that says both is the answer, alone.
        self.assertEqual(self.asked("mens christmas jumper", *rows, ("Fixturon Mens Christmas Jumper Red", KNITS)), ({"Fixturon Mens Christmas Jumper Red"}, ()))

    def test_a_makers_name_says_not_whom(self) -> None:
        rows = (("Boys Lie Black Beanie Hat", HATS), ("Fixturon Boys Cap Red", HATS), ("Fixturon Kids Bucket Hat", HATS))
        for query in ("boys hat", "kids hat", "childrens hat"):
            with self.subTest(query=query):
                self.assertEqual(self.asked(query, *rows)[0], {"Fixturon Boys Cap Red", "Fixturon Kids Bucket Hat"})
        self.assertIn("Boys Lie Black Beanie Hat", self.asked("beanie hat", *rows)[0])

    def test_what_no_shop_here_has_is_not_another_things(self) -> None:
        self.assertEqual(understand_product_query("school shoes").concept_id, "school_shoes")
        self.assertEqual(understand_product_query("under bed storage").concept_id, "underbed_storage")
        self.assertEqual(self.asked("school shoes", ("Fixturon Women's Sliders", whom.BOOTS), ("Fixturon Suede Shoes", whom.BOOTS))[0], set())
        bed = ("Fixturon Metal Day Bed with Under Bed Storage", "Furniture > Beds & Accessories > Beds & Bed Frames")
        self.assertEqual(self.asked("under bed storage", bed)[0], set())
        self.assertEqual(self.asked("day bed with under bed storage", bed)[0], {bed[0]})


if __name__ == "__main__":
    unittest.main()
