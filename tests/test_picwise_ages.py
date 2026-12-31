"""For whom, by their age, in a search (`picwise_search.ages`; 31 December 2026)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(ROOT / "src"), str(ROOT / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from picwise_search.ages import for_an_age, said_ages, suited_to_the_age, without_an_age  # noqa: E402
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
                self.assertEqual(without_an_age(normalize_understanding_text(query))[:2], (left, said))

    def test_what_is_made_for_the_grown_too_is_a_child_s(self) -> None:
        for query, left in (("bike for 6 year old", "kids bike"), ("coat for my 4 yr old", "kids coat"), ("trainers for 6 year old boy", "trainers for boy"),
                            ("bike for 14 year old", "bike"), ("gift for 18 year old boy", "gift for man"), ("gift for 10 year old boy", "gift for boy"), ("desk for 8 year old", "kids desk"), ("jigsaw puzzle for 8 year old", "jigsaw puzzle")):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query))[0], left)

    def test_what_says_no_age_is_left_as_it_is(self) -> None:
        for query in ("dress age 9-10", "school shoes age 5", "3 year old", "age 5", "kettle with 10 year guarantee", "new year old fashioned glass", "ice age 5 dvd",
                      "dragon age 2 xbox", "anti aging cream", "old mill", "stage 3 formula", "toys"):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query)), (normalize_understanding_text(query), "", None))

    def test_from_what_age_a_thing_is_by_its_shop_s_words(self) -> None:
        for text, ages in (
            ("Ages 3+", (3, None)), ("Suitable for ages 8+. Not suitable for children under 36 months.", (8, None)), ("Age: 3-6 years", (3, 6)),
            ("For children aged 5 to 7", (5, 7)), ("Suitable for children 6 years+", (6, None)), ("Recommended from 18 months+", (1, None)),
            ("Warning: not for children under 3 years", (3, None)), ("Over 80 years of history", None), ("With a 5 year guarantee", None), ("A soft bear", None),
            ("Made for over 10 years in Britain", None), ("LEGO for 10+ years old", (10, None)),
        ):
            with self.subTest(text=text):
                self.assertEqual(said_ages(text), ages)

    def test_what_says_that_it_suits_the_age_is_the_answer(self) -> None:
        thing = lambda title, text="": SimpleNamespace(title=title, raw={"description": text}, provider_key="feed", provider_product_id=title)  # noqa: E731
        shown = lambda *things: [{"provider_key": "feed", "provider_product_id": one.title} for one in things]  # noqa: E731
        small, older, silent = [thing(f"Bear {i}", "Ages 3+") for i in range(8)], [thing("Figure", "Ages 14+"), thing("Bricks", "Age: 9-12 years")], [thing("Ball")]
        with for_an_age(3) as asked:
            self.assertEqual(suited_to_the_age(small + older + silent), small)
            self.assertTrue(asked.said_by(shown(*small[:4])))
            self.assertFalse(asked.said_by(shown(*small[:3], *silent)) or asked.said_by([]))
            # Too few that say so: only what says it is for older children goes.
            self.assertEqual(suited_to_the_age(small[:2] + older + silent), small[:2] + silent)
        for years in (None, 40):
            with self.subTest(years=years), for_an_age(years):
                self.assertEqual(suited_to_the_age(small + older + silent), small + older + silent)
        with for_an_age(10):
            self.assertEqual(suited_to_the_age(older), older[1:])
        self.assertEqual(suited_to_the_age(older), older)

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
