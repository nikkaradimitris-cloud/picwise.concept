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

from picwise_search.ages import for_an_age, said_ages, suited_to_the_age, with_its_ages_in_words, without_an_age  # noqa: E402
from picwise_nlu.concept_understanding import normalize_understanding_text  # noqa: E402
from picwise_search.live_search_resolver import resolve_live_search  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards, _text  # noqa: E402
from test_picwise_several_kinds import _row  # noqa: E402


class AgesTests(_FeedMixin, unittest.TestCase):
    def test_the_age_is_set_aside_whole(self) -> None:
        for query, left, said in (
            ("toys for 3 year old", "toys", "3 year old"), ("Toys for 3-year-olds", "toys", "3 year olds"), ("3 year old toys", "toys", "3 year old"),
            ("toys for 5 year old boy", "toys", "5 year old"), ("gifts for 3 year old girl", "gifts for girl", "3 year old"),
            ("gift for 40 year old man", "gift for man", "40 year old"), ("puzzle for 4 to 6 year olds", "puzzle", "4 to 6 year olds"),
            ("paw patrol 3 year old", "paw patrol", "3 year old"), ("lego age 5", "lego", "age 5"), ("lego ages 4 and up", "lego", "ages 4 and up"),
            ("toys for 18 month old", "toys", "18 month old"), ("toys for 3yo", "toys", "3yo"), ("games for 6 year old", "kids games", "6 year old"),
            ("gifts for 5 year old", "gifts for kids", "5 year old"), ("gift for my 1 year old", "gift for baby", "1 year old"),
        ):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query))[:2], (left, said))

    def test_a_boy_or_a_girl_is_not_asked_of_a_toy(self) -> None:
        for query, left, whom, played_with in (
            ("toys for 5 year old boy", "toys", "boy", True), ("doll for a 4 year old little girl", "doll", "girl", True), ("toys for 5 year old boys and girls", "toys", "", True),
            ("gifts for 5 year old boy", "gifts for boy", "boy", True), ("trainers for 6 year old boy", "trainers for boy", "", False),
            ("switch games for 8 year old girl", "switch games", "girl", True), ("bike for 6 year old", "kids bike", "", False),
        ):
            with self.subTest(query=query):
                found = without_an_age(normalize_understanding_text(query))
                self.assertEqual((found.query, found.whom, found.played_with), (left, whom, played_with))

    def test_a_plus_after_a_number_is_an_age_of_a_toy(self) -> None:
        for query, written in (("toys 3+", "toys ages 3 and up"), ("lego 8+", "lego ages 8 and up"), ("Toys (3+)", "Toys (ages 3 and up)"), ("board games ages 8+", "board games ages 8 and up")):
            with self.subTest(query=query):
                self.assertEqual(with_its_ages_in_words(query), written)
                self.assertTrue(without_an_age(normalize_understanding_text(with_its_ages_in_words(query))).years)
        for query in ("iphone 8+", "galaxy s9+", "board games for 2+", "board game 2+ players", "lego 500+ pieces", "24+ inch monitor", "3+", "toys", "a+", "c++ book"):
            with self.subTest(query=query):
                self.assertEqual(with_its_ages_in_words(query), query)

    def test_what_is_made_for_the_grown_too_is_a_child_s(self) -> None:
        for query, left in (("bike for 6 year old", "kids bike"), ("coat for my 4 yr old", "kids coat"), ("trainers for 6 year old boy", "trainers for boy"),
                            ("bike for 14 year old", "bike"), ("gift for 18 year old boy", "gift for man"), ("gift for 10 year old boy", "gift for boy"), ("desk for 8 year old", "kids desk"), ("jigsaw puzzle for 8 year old", "jigsaw puzzle")):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query))[0], left)

    def test_what_says_no_age_is_left_as_it_is(self) -> None:
        for query in ("dress age 9-10", "school shoes age 5", "3 year old", "age 5", "kettle with 10 year guarantee", "new year old fashioned glass", "ice age 5 dvd",
                      "dragon age 2 xbox", "anti aging cream", "old mill", "stage 3 formula", "toys"):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query)), (normalize_understanding_text(query), "", None, "", False))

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

    def test_a_toy_for_one_under_three_says_so(self) -> None:
        thing = lambda title, text="": SimpleNamespace(title=title, raw={"description": text}, provider_key="feed", provider_product_id=title)  # noqa: E731
        rattle, ring, figure, small = thing("Baby Rattle"), thing("Stacking Rings", "From 12 months+"), thing("Figure"), thing("Car", "Not suitable for children under 3 years")
        with for_an_age(1, played_with=True):
            self.assertEqual(suited_to_the_age([rattle, ring, figure, small]), [rattle, ring])
            self.assertEqual(suited_to_the_age([figure, small]), [])
        # A blanket has no small parts, and three is old enough for what says nothing.
        with for_an_age(1):
            self.assertEqual(suited_to_the_age([thing("Blanket"), small]), [thing("Blanket")])
        with for_an_age(3, played_with=True):
            self.assertEqual(suited_to_the_age([rattle, figure, small]), [rattle, figure, small])

    def test_what_says_it_is_the_other_s_is_not_shown(self) -> None:
        thing = lambda title: SimpleNamespace(title=title, raw={}, provider_key="feed", provider_product_id=title)  # noqa: E731
        ball, hers, both = thing("Ball"), thing("Craft Set for Girls"), thing("Car for Boys and Girls")
        with for_an_age(5, "boy", True):
            self.assertEqual(suited_to_the_age([ball, hers, both]), [ball, both])
        with for_an_age(5, "girl", True):
            self.assertEqual(suited_to_the_age([ball, hers, both]), [ball, hers, both])

    def test_a_grown_up_s_bike_is_no_child_s(self) -> None:
        bike = lambda number, title, price: {**_row(number, title, "Bicycles", price), "brand": "Fixturon"}  # noqa: E731
        self._serve([bike(210, 'Fixturon Mountain Bike 27.5"', 190), bike(211, "Fixturon City Bike", 260)])
        self.assertEqual(resolve_live_search("mountain bike").provider_feed_total_count, 1)
        for query in ("kids bike", "childrens bike", "balance bike", "bike for 6 year old"):
            with self.subTest(query=query):
                self.assertFalse(resolve_live_search(query).provider_feed_selected_products)
        self._serve([bike(210, 'Fixturon Mountain Bike 27.5"', 190), bike(212, 'Fixturon Kids Bike 16"', 90)])
        for query in ("kids bike", "bike for 6 year old"):
            with self.subTest(query=query):
                self.assertEqual([product["title"] for product in resolve_live_search(query).provider_feed_selected_products], ['Fixturon Kids Bike 16"'])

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
