"""For whom, by their age, in a search (`picwise_search.ages`; 31 December 2026 and 1 January 2027)."""
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(ROOT / "src"), str(ROOT / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from picwise_nlu.concept_understanding import normalize_understanding_text  # noqa: E402
from picwise_search import several_kinds  # noqa: E402
from picwise_search.ages import fit_for_the_child, for_a_child, of_the_kind, said_ages, with_its_ages_in_words, without_an_age  # noqa: E402
from picwise_search.live_search_resolver import resolve_live_search  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards, _text  # noqa: E402
from test_picwise_several_kinds import _row  # noqa: E402


def _read(query: str):
    """A search's age as the site reads it: its marks in words first."""
    return without_an_age(normalize_understanding_text(with_its_ages_in_words(query)))


def _thing(title: str, text: str = "", shelf: str = "") -> SimpleNamespace:
    return SimpleNamespace(title=title, raw={"description": text}, provider_key="feed", provider_product_id=title, brand="", category_text=shelf)


class TheAgeOfASearchTests(unittest.TestCase):
    def test_the_age_is_set_aside_whole(self) -> None:
        for query, left, said in (
            ("toys for 3 year old", "toys", "3 year old"), ("Toys for 3-year-olds", "toys", "3 year olds"), ("3 year old toys", "toys", "3 year old"),
            ("toys for 5 year old boy", "toys", "5 year old"), ("gifts for 3 year old girl", "gifts for girl", "3 year old"),
            ("gift for 40 year old man", "gift for man", "40 year old"), ("puzzle for 4 to 6 year olds", "puzzle", "4 to 6 year olds"),
            ("paw patrol 3 year old", "paw patrol", "3 year old"), ("lego age 5", "lego", "age 5"), ("lego ages 4 and up", "lego", "ages 4 and up"),
            ("toys for 18 month old", "toys", "18 month old"), ("toys for 3yo", "toys", "3yo"), ("games for 6 year old", "kids games", "6 year old"),
            ("gifts for 5 year old", "gifts for kids", "5 year old"), ("gift for my 1 year old", "gift for baby", "1 year old"),
            ("toys for two year old", "toys", "2 year old"), ("toys for 1.5 year old", "toys", "18 month old"), ("toys for under 3 year olds", "toys", "under 3 year olds"),
            ("toys for 18-36 months", "toys", "18 36 months"), ("toys under 5s", "toys", "under 5s"), ("toys 3+ years", "toys", "ages 3 and up"),
            ("remote control car for 3 year old", "remote control car", "3 year old"), ("rocking horse for 1 year old", "rocking horse", "1 year old"),
            ("cat costume for 3 year old", "kids cat costume", "3 year old"), ("toy dog for 3 year old", "toy dog", "3 year old"), ("science kit age 8", "science kit", "age 8"),
            ("clothes for 3 year old", "kids clothes", "3 year old"), ("rugby for 5 year old", "rugby", "5 year old"),
        ):
            with self.subTest(query=query):
                self.assertEqual(_read(query)[:2], (left, said))

    def test_an_age_is_counted_in_months(self) -> None:
        for query, ages in (
            ("toys for 3 year old", (36, 47)), ("toys for 18 month old", (18, 18)), ("toys for 1.5 year old", (18, 18)), ("toys for 3-5 year olds", (36, 71)),
            ("toys for under 3 year olds", (0, 35)), ("toys for 18-36 months", (18, 36)), ("toys 18m+", (18, 18)), ("lego 8+", (96, 107)), ("toys for 0 year old", (0, 11)),
        ):
            with self.subTest(query=query):
                self.assertEqual(_read(query)[2:4], ages)

    def test_what_is_made_for_the_grown_too_is_a_child_s(self) -> None:
        for query, left in (("bike for 6 year old", "kids bike"), ("coat for my 4 yr old", "kids coat"), ("trainers for 6 year old boy", "trainers for boy"),
                            ("bike for 14 year old", "bike"), ("gift for 18 year old boy", "gift for man"), ("gift for 10 year old boy", "gift for boy"), ("desk for 8 year old", "kids desk"), ("jigsaw puzzle for 8 year old", "jigsaw puzzle")):
            with self.subTest(query=query):
                self.assertEqual(_read(query).query, left)

    def test_a_boy_or_a_girl_is_not_asked_of_a_toy(self) -> None:
        for query, left, whom in (
            ("toys for 5 year old boy", "toys", "boy"), ("doll for a 4 year old little girl", "doll", "girl"), ("toys for 5 year old boys and girls", "toys", ""),
            ("gifts for 5 year old boy", "gifts for boy", "boy"), ("trainers for 6 year old boy", "trainers for boy", ""), ("switch games for 8 year old girl", "switch games", "girl"),
            # A daughter of five is given no perfume.
            ("gifts for 5 year old daughter", "gifts for girl", "girl"), ("gift for my 6 year old son", "gift for boy", "boy"), ("toys for 7 year old nephew", "toys", "boy"),
        ):
            with self.subTest(query=query):
                self.assertEqual((_read(query).query, _read(query).whom), (left, whom))

    def test_a_plus_after_a_number_is_an_age_of_a_toy(self) -> None:
        for query, written in (("toys 3+", "toys ages 3 and up"), ("lego 8+", "lego ages 8 and up"), ("Toys (3+)", "Toys (ages 3 and up)"), ("board games ages 8+", "board games ages 8 and up"),
                               ("toys 18 months+", "toys ages 18 months and up")):
            with self.subTest(query=query):
                self.assertEqual(with_its_ages_in_words(query), written)
        for query in ("iphone 8+", "galaxy s9+", "board games for 2+", "board game 2+ players", "lego 500+ pieces", "24+ inch monitor", "3+", "toys", "a+", "c++ book", "one plus 12", "two seater sofa"):
            with self.subTest(query=query):
                self.assertEqual(with_its_ages_in_words(query), query)

    def test_what_says_no_age_is_left_as_it_is(self) -> None:
        for query in ("dress age 9-10", "school shoes age 5", "3 year old", "age 5", "kettle with 10 year guarantee", "new year old fashioned glass", "ice age 5 dvd",
                      "dragon age 2 xbox", "anti aging cream", "old mill", "stage 3 formula", "toys", "12 year old whisky", "10 year old tawny port", "bed for 10 year old dog",
                      "toys for 1 year old cat", "sofa under 5 years", "desk 2 years", "1 year anniversary gift", "10 year anniversary gift for wife", "12 month gift subscription",
                      "tyres for 5 year old car", "dog coat for 2 year old spaniel", "dog bed for 12 year old labrador", "cat bed for 12 year old", "collar for 1 year old french bulldog",
                      "football kit age 9-10", "school uniform age 7", "", "3+", "\U0001f381 for"):
            with self.subTest(query=query):
                self.assertEqual(without_an_age(normalize_understanding_text(query)), (normalize_understanding_text(query), "", None, None, ""))


class TheAgeAShopSaysTests(unittest.TestCase):
    def test_from_what_age_a_thing_is_by_its_shop_s_words(self) -> None:
        for text, ages in (
            ("Ages 3+", (36, None)), ("Suitable for ages 8+. Not suitable for children under 36 months.", (96, None)), ("Age: 3-6 years", (36, 83)),
            ("For children aged 5 to 7", (60, 95)), ("Suitable for children 6 years+", (72, None)), ("Recommended from 18 months+", (18, None)),
            ("Warning: not for children under 3 years", (36, None)), ("LEGO for 10+ years old", (120, None)), ("Not suitable for children under 10 months", (10, None)),
            ("Suitable for 36 months and over. Not suitable for children under three: small parts.", (36, None)), ("Suitable from birth", (0, None)),
            ("A soft bear, safe for use from birth", (0, None)), ("From birth onwards", (0, None)), ("Ages: from birth to 3 years", (0, 47)), ("For babies, newborn up to 18 months", (0, 18)),
            ("Not suitable for under 3s", (36, None)), ("Not suitable for children aged 0-3 years", (36, None)), ("Ages 10-99", (120, None)), ("Ages 8+, 2-4 players", (96, None)),
            ("age 6-12m", (6, 12)), ("12-36 months", (12, 36)), ("18m+ toy", (18, None)), ("for 3 Year Old Girls", (36, None)),
            ("Not recommended for children under 3, may contain small parts", (36, None)), ("age rating: 10+ dimensions", (120, None)), ("Recommended Age: 3-6 Package Content 1 x Swing", (36, 83)),
            ("Ages 3-6 Packaged in a box", (36, 83)), ("6 years+ including batteries", (72, None)), ("Suitable for children from 3 years official", (36, None)), ("Ages" + " " * 5000 + "8+", (96, None)),
        ):
            with self.subTest(text=text[:60]):
                self.assertEqual(said_ages(text), ages)

    def test_what_says_no_age(self) -> None:
        for text in ("Over 80 years of history", "With a 5 year guarantee", "A soft bear", "Made for over 10 years in Britain", "We have been making toys for over 15 years", "3 m cable",
                     "10 x 12 cm, 3 years of fun", "In stock in 3 to 5 days", "Made in 1995. Age old story", "2-10+ players", "Fun for all ages, 2-4 players", "Control distance: 10-15 m.",
                     # What lasts so long, or is for anyone under five, does not say that it suits a baby.
                     "Its spikes begin to develop right from birth. All dragons hatch from eggs", "Not suitable from birth", "This seat is not recommended for use from birth",
                     "Stays soft for up to 6 months", "Battery lasts for up to 2 years", "Perfect for children under 5 years", ""):
            with self.subTest(text=text):
                self.assertIsNone(said_ages(text))

    def test_what_it_costs_to_read_does_not_grow_with_a_shop_s_blanks(self) -> None:
        began = time.perf_counter()
        for text in ("Age" + " " * 20000 + "x", "age " * 4000, "not " * 4000, "3 " * 8000, "suitable " * 2000, "1-" * 8000):
            said_ages(text)
        self.assertLess(time.perf_counter() - began, 3)


class AChildSAnswerTests(unittest.TestCase):
    def _fit(self, query: str, things: list[SimpleNamespace], kind: str = "toys") -> list[SimpleNamespace]:
        with for_a_child(query, _read(query)), of_the_kind(kind):
            return fit_for_the_child(things)

    def test_what_says_that_it_suits_the_age_is_the_answer(self) -> None:
        shown = lambda *things: [{"provider_key": "feed", "provider_product_id": one.title} for one in things]  # noqa: E731
        small, older, silent = [_thing(f"Bear {i}", f"Bear {i}. Ages 3+") for i in range(4)], [_thing("Figure", "Ages 14+"), _thing("Bricks", "Age: 9-12 years")], [_thing("Ball")]
        with for_a_child("toys", _read("toys for 3 year old")) as asked, of_the_kind("toys"):
            self.assertEqual(fit_for_the_child(small + older + silent), small)
            self.assertTrue(asked.said_by(shown(*small)))
            self.assertFalse(asked.said_by(shown(*small[:3], *silent)) or asked.said_by([]))
            # Too few that say so: only what says it is for older children goes.
            self.assertEqual(fit_for_the_child(small[:2] + older + silent), small[:2] + silent)
        self.assertEqual(self._fit("toys for 10 year old", older), older[1:])
        # Where nearly all that say an age are for older children, what says none is no likelier for this one.
        boards = [_thing(f"Board {number}", "Ages 8+") for number in range(10)]
        self.assertEqual(self._fit("board games for 5 year old", [*boards, *small[:1], *silent], "board games"), small[:1])
        self.assertEqual(self._fit("board games for 5 year old", [*boards[:9], *small[:1], *silent], "board games"), [*small[:1], *silent])
        self.assertEqual(self._fit("board games for 5 year old", [*boards, *small[:3], *silent], "board games"), [*small[:3], *silent])
        # Bears from three are none the worse for a child of ten; and of a name alone the sets say nothing of the bears.
        bears = [_thing(f"Soft Bear {number}", "Ages 3+") for number in range(12)]
        self.assertEqual(self._fit("soft toys for 10 year old", [*bears, *silent], "soft toys"), [*bears, *silent])
        self.assertEqual(self._fit("harry potter for 5 year old", [*boards, *small[:1], *silent], "harry potter"), [*small[:1], *silent])
        # One bear in six colours is one.
        colours = [_thing(f"Bear {colour}", "A bear. Ages 3+") for colour in ("Red", "Blue", "Green", "Pink", "Grey", "White")]
        self.assertEqual(self._fit("toys for 3 year old", [*colours, *silent]), [*colours, *silent])
        # A console's game is called "Ages" and "1-7 Years": its age is its number.
        named, rated = [_thing("Rock of Ages 3"), _thing("Harry Potter Collection 1-7 Years")], [_thing("Farm", "PEGI 3"), _thing("War", "Rated PEGI 18.")]
        self.assertEqual(self._fit("harry potter video game for 6 year old", [*named, *rated], "harry potter video game"), [named[1], rated[0]])
        self.assertEqual(self._fit("rock of ages video game for 6 year old", [*named, *rated], "rock ages video game"), [named[0], rated[0]])
        # "Ps4 games for 8 year old" had opened with those of the grown: where no game is named, only what says its rating.
        self.assertEqual(self._fit("video games for 6 year old", [*named, *rated], "video games"), [rated[0]])
        self.assertEqual(self._fit("video games for 6 year old boy", [*named, *rated], "video games for boy"), [rated[0]])
        self.assertEqual(self._fit("video games for 1 year old", [*named, *rated, _thing("My First Gran Turismo")], "video games"), [])
        # A word that no title carries names nothing.
        horror = [_thing("Blood Night PS4"), _thing("Racing Kart PS4"), _thing("Farm PS4", "PEGI 3")]
        self.assertEqual(self._fit("racing ps4 games for 8 year old", horror, "racing ps4 games"), horror[1:])
        self.assertEqual(self._fit("fun ps4 games for 8 year old", horror, "fun ps4 games"), horror[2:])
        # And where the search is of no known kind, by what the product is.
        on_a_console = [_thing("Harry Potter Collection 1-7 Years - PlayStation 4", shelf="Video games"), _thing("My First Gran Turismo - PS5", "PEGI 3", "Video games")]
        bear = _thing("Harry Potter Soft Toy", "Ages 1+")
        self.assertEqual(self._fit("harry potter for 1 year old", [*on_a_console, bear], "harry potter"), [bear])
        # A rating keeps a game out however it is written; its maker's numbers say nothing.
        grown = [_thing("War One", "Age Rating: 18+"), _thing("War Two", "Suitable for ages 18 and over."), _thing("War Three (18+)"), _thing("War Four", "PEGI Rating - 18"), _thing("War Five", "<b>PEGI Rating:</b> 18"),
                 _thing("War Six", "PEGI (16)"), _thing("War Seven", "Rated 16")]
        racing = [_thing("Racing", "18+ tracks and 16+ hours of play"), _thing("Farm 3", "PEGI 3")]
        self.assertEqual(self._fit("racing video games for 8 year old", [*grown, *racing], "racing video games"), racing)
        # "Kids games" says no age, and what its shop keeps for the grown is none of them.
        party = [_thing("Party Cards", "For ages 17+"), _thing("Snap", "Ages 4+"), _thing("Farm Cards")]
        self.assertEqual(self._fit("kids card games", party, "card games"), party[1:])
        self.assertEqual(self._fit("girls night card games", party, "card games"), party)
        # Nor what is for the grown by its own words, whatever age its shop leaves unsaid.
        party = [_thing("Cards Against Humanity 90s Pack"), _thing("Word Cards", "A party game for horrible people."), _thing("Pong Cards", "Not suitable for children."), _thing("Bean Bag Chair for Adult"),
                 _thing("Men's Rugby Shirt"), _thing("Snap", "Not suitable for children under 3 years"), _thing("Puck Game for Adults & Kids"), _thing("Iron Man Cards"), _thing("Farm Cards", "Fun for adults and children")]
        self.assertEqual(self._fit("card games for 6 year old", party, "card games"), party[5:])
        self.assertEqual(self._fit("kids card games", party, "card games"), party[5:])
        self.assertEqual(self._fit("card games", party, "card games"), party)
        # Seven toys of one shop's text are seven.
        same = [_thing(f"Rollo {name} Toy", "Officially licensed. Ages 3+.") for name in ("Garage", "Castle", "Farm", "Train")]
        self.assertEqual(self._fit("toys for 3 year old", [*same, *silent]), same)
        # What is for the younger alone is no answer either.
        self.assertEqual(self._fit("toys for 8 year old", [_thing("Rattle", "Ages 1-3 years"), *silent]), silent)
        for query in ("toys", "gifts for 40 year old man"):
            with self.subTest(query=query):
                self.assertEqual(self._fit(query, small + older + silent), small + older + silent)
        self.assertEqual(fit_for_the_child(older), older)

    def test_a_toy_for_one_under_three_says_so(self) -> None:
        rattle, ring, figure, small, walker, bead = (
            _thing("Baby Rattle"), _thing("Stacking Rings", "From 12 months+"), _thing("Figure"), _thing("Car", "Not suitable for children under 3 years"),
            _thing("Walker", "Not suitable for children under 10 months"), _thing("My First Toy Bead Set", "Suitable for 36 months and over"),
        )
        things = [rattle, ring, figure, small, walker, bead]
        self.assertEqual(self._fit("toys for 1 year old", things), [rattle, ring, walker])
        self.assertEqual(self._fit("toys for 3 month old", things), [rattle])
        self.assertEqual(self._fit("toys for under 3 year olds", things), [rattle])
        self.assertEqual(self._fit("toys for 2 year old", [figure, small]), [])
        # A name is no age, and a warning none that it suits.
        self.assertEqual(self._fit("toys for 6 month old", [_thing("Baby Doll Toy with Hair Beads"), _thing("Slime", "Stays soft for up to 6 months"), _thing("Beads", "Not suitable for under 3s")]), [])
        # On a doll "newborn" is the doll; small parts are none for one so small, whatever else is said; and nobody's age is none.
        dolls = [_thing("Newborn Baby Doll with Dummy and Bottle"), _thing("Toddler Doll with Brush and Hair Clips"), _thing("My First Baby Doll"), _thing("Soft Baby Doll for Toddlers")]
        self.assertEqual(self._fit("doll for 1 year old", dolls, "doll"), dolls[2:])
        self.assertEqual(self._fit("doll for 6 month old", dolls, "doll"), [])
        told = [_thing("Robot Kit", "With tiny screws. Warranty 24 months+."), _thing("Bricks", "Our 2 year old loves it."), _thing("Figures", "They follow a T-Rex from birth to adulthood"),
                _thing("Beads", "Ages 1+. Contains small parts."), _thing("Bear", "Ages 1+. No small parts."), _thing("Cubes", "Battery life of 12 months+. 18 months+ warranty")]
        self.assertEqual(self._fit("toys for 2 year old", told), [told[4]])
        told = [_thing("Toddler Craft Set", "Contains small, detachable parts."), _thing("Newborn Baby Girl 14 inch with Dummy and Bottle"), _thing("Toddler Maze", "With tiny magnets inside.")]
        self.assertEqual(self._fit("toys for 2 year old", told), [])
        # What its shop says for one so small stays, beside a battery, a guarantee, a bag or a test.
        said = [_thing(f"Thing {number}", text) for number, text in enumerate((
            "Battery operated walker 18 months+", "Age: 18 months+ Battery type: AA", "Ages 2 years+ battery included", "A sensory experience for 6 months+", "Recommended age 1 year+ Warranty 1 year",
            "Suitable from birth. Remove all packaging before giving to a child: choking hazard.", "Ages 1+. Passed the small parts test", "Suitable from 12 months+. Drop the three small balls down the ramp",
            "Ages 1+. Designed without any loose or small parts", "For toddlers and kids aged 18 months and up", "Suitable for over 18 months",
        ))]
        self.assertEqual(self._fit("toys for 2 year old", said), said)
        # Of no known kind it is the same ("paw patrol 1 year old"); a blanket has no small parts; three is old enough for what says nothing.
        self.assertEqual(self._fit("paw patrol 1 year old", [figure, small, ring], "paw patrol"), [ring])
        self.assertEqual(self._fit("coat for 1 year old", [figure, small], "coat"), [figure])
        self.assertEqual(self._fit("toys for 3 year old", [rattle, figure, small]), [rattle, figure, small])
        # What is not played with is a small one's by its title: "gift for 1 year old" had said that its age was not matched, the second time it was asked.
        beds = [_thing(f"Toddler Bed {number}") for number in range(4)]
        self.assertEqual(self._fit("bed for 2 year old", [*beds, _thing("Single Bed"), _thing("Baby Blue Bed")], "bed"), beds)
        comforter = _thing("Ethel The Elephant - Baby Comforter")
        with for_a_child("gift for baby", _read("gift for 1 year old")) as asked, of_the_kind("baby comforter"):
            self.assertEqual(fit_for_the_child([comforter]), [comforter])
            self.assertTrue(asked.said_by([{"provider_key": "feed", "provider_product_id": comforter.title}]))

    def test_what_says_it_is_the_other_s_is_not_shown(self) -> None:
        ball, hers, both = _thing("Ball"), _thing("Craft Set for Girls"), _thing("Car for Boys and Girls")
        self.assertEqual(self._fit("toys for 5 year old boy", [ball, hers, both]), [ball, both])
        self.assertEqual(self._fit("toys for 5 year old girl", [ball, hers, both]), [ball, hers, both])

    def test_a_grown_up_s_bike_is_no_child_s(self) -> None:
        mountain, boys, balance, small, scooter = (
            _thing('Mountain Bike 27.5"'), _thing("Boys Bike"), _thing("Balance Bike"), _thing('Testmark Bike 20" Wheels Blue'), _thing("Testmark Bike", "Ages 3-7 years"),
        )
        # A frame's inches are no wheel's.
        grown = [_thing('Mens Mountain Bike 27.5 Wheel 18 inch Frame'), _thing('Hybrid Bike 18" Frame'), _thing("Folding Bike 16 inch"), _thing("Ladies Bike", "Ages 12+")]
        self.assertEqual(self._fit("kids bike", [*grown, boys], "bike"), [boys])
        for query in ("kids bike", "bike for 6 year old", "balance bike"):
            with self.subTest(query=query):
                self.assertEqual(self._fit(query, [mountain, boys, balance, small, scooter], "bike"), [boys, balance, small, scooter])
        self.assertEqual(self._fit("kids bike", [mountain, _thing("Electric Bike", "For riders aged 14+")], "bike"), [])
        self.assertEqual(self._fit("mountain bike", [mountain, boys], "bike"), [mountain, boys])


class TheSiteAnswersAChildTests(_FeedMixin, unittest.TestCase):
    def _rows(self, *things: tuple[str, str, str]) -> list[dict]:
        """A shop's rows: the title, the kind it is filed under, what the shop says of it."""
        return [{**_row(300 + i, title, kind, 9 + i), "brand": title.split()[0], "category": "Things", "description": text} for i, (title, kind, text) in enumerate(things)]

    def _titles(self, query: str) -> list[str]:
        found = resolve_live_search(query, shown=24)
        return sorted({str(product["title"]) for product in (*found.provider_feed_selected_products, *found.provider_feed_more_products)})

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

    def test_where_the_titles_say_the_age_they_are_the_answer(self) -> None:
        self._serve(self._rows(
            *((f"Testmark Rude Card Game {one} (18+)", "Card Games", "For adults.") for one in "ABC"), *((f"Fixturon Card Game Snap {one}", "Card Games", "Ages 4+") for one in "ABCDE"),
            *((f"Testmark Football Kit Red Age {age}", "Football Kits", "Shirt and shorts.") for age in ("2-3", "5-6", "9-10", "11-12")),
        ))
        self.assertEqual(self._titles("card games 18+"), [f"Testmark Rude Card Game {one} (18+)" for one in "ABC"])
        self.assertEqual(self._titles("football kit age 9-10"), ["Testmark Football Kit Red Age 9-10"])

    def test_a_grown_up_s_bike_is_not_shown_for_a_child(self) -> None:
        self._serve(self._rows(('Fixturon Mountain Bike 27.5"', "Bicycles", ""), ("Fixturon City Bike", "Bicycles", "")))
        for query in ("kids bike", "childrens bike", "balance bike", "bike for 6 year old"):
            with self.subTest(query=query):
                self.assertEqual(self._titles(query), [])
        self._serve(self._rows(('Fixturon Mountain Bike 27.5"', "Bicycles", ""), ('Fixturon Boys Bike 16"', "Bicycles", ""), ("Testmark Mini Glide Scooter", "Scooters", "Ages 3-7 years.")))
        for query, said in (("kids bike", ()), ("bike for 6 year old", ("6 year old",))):
            with self.subTest(query=query):
                self.assertEqual(self._titles(query), ['Fixturon Boys Bike 16"'])
                self.assertEqual(resolve_live_search(query).provider_feed_unmatched_query_terms, said)
        self.assertEqual(self._titles("kids scooter"), ["Testmark Mini Glide Scooter"])

    def test_one_visitor_s_age_changes_nobody_else_s_answer(self) -> None:
        """What is kept of a search for the next that asks it is kept for whom it was asked."""
        self._serve(self._rows(
            *((f"Paw Patrol Toy Vehicle {one}", "Toy Vehicles", "Ages 3+. Not suitable for children under 36 months.") for one in "ABCDEF"),
            *((f"Paw Patrol Pyjamas {one}", "Pyjamas", "Soft cotton.") for one in "ABCDE"), *((f"Testmark Board Game {one}", "Board Games", "Ages 8+") for one in "ABCDE"),
        ))
        with mock.patch("picwise_search.live_search_resolver.loaded_prepared_at", return_value="tonight"):
            several_kinds._KEPT.clear()
            before = {query: self._titles(query) for query in ("paw patrol", "kids games", "gifts for kids")}
            several_kinds._KEPT.clear()
            for query in ("paw patrol for 2 year old", "games for 1 year old", "gifts for 4 year old", "gifts for 1 year old"):
                resolve_live_search(query)
            self.assertEqual({query: self._titles(query) for query in before}, before)
            self.assertTrue(all(before.values()))
            several_kinds._KEPT.clear()
        self.assertFalse([title for title in self._titles("paw patrol for 2 year old") if "Vehicle" in title])

    def test_odd_ages_end_and_answer(self) -> None:
        self._serve(self._rows(*((f"Testmark Toy Car {one}", "Toys", "Ages 3+") for one in "ABCDE")))
        for query in ("0 year old", "99 year old toys", "toys for 3-5 year olds", "for ages", "year old", "toys 3+++", "toys for 3 year old for 4 year old", "3+ toys 3+ toys", "toys for " + "3 year old " * 30,
                      "\u03c0\u03b1\u03b9\u03c7\u03bd\u03af\u03b4\u03b9\u03b1 3 \u03b5\u03c4\u03ce\u03bd", "toys \U0001f381 3+", '"toys for 3 year old"', "toys for 1/2 year old", "toys for 3.5 year old"):
            with self.subTest(query=query[:50]):
                resolve_live_search(query)


if __name__ == "__main__":
    unittest.main()
