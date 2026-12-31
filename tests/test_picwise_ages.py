"""For whom, by their age, in a search (`picwise_nlu.ages`; 31 December 2026)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(ROOT / "src"), str(ROOT / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from picwise_nlu.ages import without_an_age  # noqa: E402
from picwise_nlu.concept_understanding import normalize_understanding_text  # noqa: E402
from picwise_search.live_search_resolver import resolve_live_search  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards, _text  # noqa: E402
from test_picwise_several_kinds import _row  # noqa: E402


class AgesTests(_FeedMixin, unittest.TestCase):
    def test_the_age_is_set_aside_whole(self) -> None:
        for query, left, said in (
            ("toys for 3 year old", "toys", "3 year old"), ("Toys for 3-year-olds", "toys", "3 year olds"), ("3 year old toys", "toys", "3 year old"),
            ("toys for 5 year old boy", "toys for boy", "5 year old"), ("gifts for 3 year old girl", "gifts for girl", "3 year old"),
            ("gift for 40 year old man", "gift for man", "40 year old"), ("puzzle for 4 to 6 year olds", "puzzle", "4 to 6 year olds"),
            ("paw patrol 3 year old", "paw patrol", "3 year old"), ("lego age 5", "lego", "age 5"), ("lego ages 4 and up", "lego", "ages 4 and up"),
            ("toys for 18 month old", "toys", "18 month old"), ("toys for 3yo", "toys", "3yo"),
        ):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query)), (left, said))

    def test_what_is_made_for_the_grown_too_is_a_child_s(self) -> None:
        for query, left in (("bike for 6 year old", "kids bike"), ("coat for my 4 yr old", "kids coat"), ("trainers for 6 year old boy", "trainers for boy"),
                            ("bike for 14 year old", "bike"), ("desk for 8 year old", "kids desk"), ("jigsaw puzzle for 8 year old", "jigsaw puzzle")):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query))[0], left)

    def test_what_says_no_age_is_left_as_it_is(self) -> None:
        for query in ("dress age 9-10", "school shoes age 5", "3 year old", "age 5", "kettle with 10 year guarantee", "new year old fashioned glass", "ice age 5 dvd",
                      "dragon age 2 xbox", "anti aging cream", "old mill", "stage 3 formula", "toys"):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query)), (normalize_understanding_text(query), ""))

    def test_the_page_answers_and_says_the_age_back(self) -> None:
        self._serve([
            *({**_row(110 + i, f"Fixturon Table Lamp {name}", "Table Lamps", 9 + i), "brand": "Fixturon"} for i, name in enumerate(("Bear", "Fox", "Owl", "Hare", "Deer"))),
            {**_row(130, "Testmark Old Mill Table Lamp", "Table Lamps", 39), "brand": "Testmark"},
        ])
        plain = resolve_live_search("table lamp")
        for query in ("table lamp for 3 year old", "3 year old table lamp"):
            with self.subTest(query=query):
                found = resolve_live_search(query)
                self.assertTrue(found.provider_feed_selected_products)
                self.assertEqual(found.provider_feed_total_count, plain.provider_feed_total_count)
                self.assertEqual((found.provider_feed_unmatched_query_terms, found.display_query), (("3 year old",), query))
                page = _call("/search", {"q": query})
                self.assertIn("PicWise could not match: 3 year old", _text(page))
                self.assertTrue(_cards(page))


if __name__ == "__main__":
    unittest.main()
