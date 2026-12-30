"""A cross trainer, the machine, is a kind of its own; a "Trainer" on a shoes shelf is a trainer.

The daily task of 2026-12-16, the look of each kind's own lines read as no kind. Google's
"Shoes" line held 948 of its 6,324 products a card could show read as no kind or doubtful,
"trainer" among their titles' commonest words: the shops title a pair "Mb Kids Trainer - 4" or
"White Superbubble Fila Trainer - 3", the lexicon knew "trainers" only, and a noun of no known
kind read as another product's made the pair doubtful, so a search for "trainers" never showed
it. The singular "trainer" cannot simply join the names: a "Golf Swing Trainer" in the golf
aisle, a "Turbo Trainer" for a bicycle or a "Trainer Cup" for a baby is no shoe. So a lead's own
noun naming a narrower kind of the classified one in the other number is that narrower kind,
under that classification only (`_narrower_kind_the_lead_names`).

And "trainers" named elliptical machines too: Google's line "Elliptical Trainers", a type
"Cross Trainers" or a title "... Cross Trainer" read as athletic shoes. Cross trainers and
elliptical trainers are now a kind of their own, as treadmills and exercise bikes are; "sneaker"
joins "sneakers" (no other product is called so).

The titles are written in the shops' shape; the categories are the shops' and Google's.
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

from picwise_nlu.concept_understanding import (  # noqa: E402
    ACCESSORY_MARKER,
    JUNIOR_MARKER,
    UNCERTAIN_MARKER,
    annotate_product_concepts,
    understand_product_query,
)
from picwise_taxonomy.comparison_rules import comparison_rule  # noqa: E402

ELLIPTICALS = "Sporting Goods > Exercise & Fitness > Cardio > Cardio Machines > Elliptical Trainers"
SHOP_SHOES = "Clothing & Accessories > Shoes"
SHOES = "Apparel & Accessories > Shoes"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class CrossTrainerTests(unittest.TestCase):
    def test_an_elliptical_machine_is_a_cross_trainer_not_a_shoe(self) -> None:
        for product_type, category, title in (
            ("", ELLIPTICALS, "JLL CT300 Cross Trainer"),
            ("", ELLIPTICALS, "Reebok One GX40s Cross Trainers"),
            ("Cross Trainers", "", "JLL CT300 Cross Trainer"),
            ("Fitness Equipment", ELLIPTICALS, "JLL CT300 Elliptical Cross Trainer"),
            ("", "Sporting Goods > Exercise & Fitness > Cardio", "Body Sculpture BE-6600 Elliptical Cross Trainer"),
        ):
            with self.subTest(title=title, product_type=product_type):
                self.assertEqual(_kinds(product_type, category, title), {"elliptical_trainer"})

    def test_a_buyer_asking_for_a_cross_trainer_means_the_machine(self) -> None:
        for query in ("cross trainer", "cross trainers", "elliptical", "elliptical trainer", "elliptical cross trainer"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "elliptical_trainer")

    def test_elliptical_alone_names_no_feed_product(self) -> None:
        # A weak form: an "Elliptical Wall Mirror" is a mirror, a "JLL Elliptical Bike" an exercise bike.
        self.assertEqual(_kinds("", "Home & Garden > Decor > Mirrors", "Elliptical Wall Mirror 60cm"), {"mirror"})
        self.assertEqual(
            _kinds("", "Sporting Goods > Exercise & Fitness > Cardio > Cardio Machines > Exercise Bikes",
                   "JLL Elliptical Bike"),
            {"exercise_bike"},
        )

    def test_a_cross_trainer_is_judged_by_its_build_as_a_treadmill_is(self) -> None:
        self.assertEqual(comparison_rule("elliptical_trainer").comparison_class,
                         comparison_rule("treadmill").comparison_class)


class TrainersTests(unittest.TestCase):
    def test_a_trainer_on_a_shoes_shelf_is_a_trainer(self) -> None:
        for product_type, category, title in (
            ("", SHOP_SHOES, "Mb Kids Trainer - 4"),
            ("", SHOP_SHOES, "White Superbubble Fila Trainer - 3"),
            ("", SHOP_SHOES, "Stackhouse Spaghetti Kids Trainer - 12"),
            ("Shoes", "", "Kids Trainer"),
            ("", SHOES, "Converse Chuck Taylor Sneaker"),
        ):
            with self.subTest(title=title):
                # A child's by its name says so too, and answers who asks for one (27 December 2026).
                child = {JUNIOR_MARKER} if "Kids" in title else set()
                self.assertEqual(_kinds(product_type, category, title), {"athletic_shoes", "shoes"} | child)

    def test_the_other_number_of_any_narrower_kind_is_heard_under_its_broader_one(self) -> None:
        for title, kinds in (
            ("Birkenstock Arizona Sandal", {"sandals", "shoes"}),
            ("Ugg Classic Mini Boot", {"boots", "shoes"}),
            ("Havaianas Flip Flop", {"sandals", "shoes"}),
            ("Men's Hiking Boot", {"hiking_boots", "boots", "shoes"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", SHOES, title), kinds)

    def test_sliders_are_sandals_and_slides_name_nothing(self) -> None:
        # The look of 16/12: "sandals" found no product read as sandals and answered with boots and
        # sneakers; the shops title their slide sandals "Sliders" ("Blue BB Slider - 4" on a shoes shelf).
        self.assertEqual(_kinds("", SHOP_SHOES, "Blue BB Slider - 4"), {"sandals", "shoes"})
        self.assertEqual(_kinds("", SHOP_SHOES, "Pale Mauve Off-Court Women's Sliders - 3"), {"sandals", "shoes"})
        # "slides" name microscope slides and drawer runners as often: not a name.
        self.assertNotIn("sandals", _kinds("", "Business & Industrial > Science & Laboratory", "Microscope Slides 50 Pack"))
        self.assertNotIn("sandals", _kinds("", "Hardware > Hardware Accessories", "Soft Close Drawer Sliders 400mm"))

    def test_the_singular_trainer_names_no_kind_of_itself(self) -> None:
        self.assertNotIn("athletic_shoes", _kinds("", "Sporting Goods > Golf", "Golf Swing Trainer"))
        self.assertEqual(
            _kinds("", "Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories > Bicycle Trainers",
                   "Wahoo KICKR Snap Turbo Trainer"),
            {ACCESSORY_MARKER},
        )
        self.assertNotIn("athletic_shoes", _kinds("", "Baby & Toddler > Baby Feeding > Baby Bottles", "Nuby Trainer Cup"))

    def test_a_lead_with_no_noun_of_its_own_keeps_the_shelf(self) -> None:
        self.assertEqual(_kinds("", SHOP_SHOES, "Super Mario Classic - 36.5 / Blue / Multi-Colour / 212138-90H"), {"shoes"})

    def test_another_kinds_name_before_the_trainer_only_describes_it(self) -> None:
        # The lines still unread by the day's code (run 49690890000): a basketball's or a football's
        # name made these doubtful, the lead's own noun naming the shelf's narrower kind past it.
        self.assertEqual(_kinds("", SHOP_SHOES, "White Rissmo Low Basketball Trainer - 6"), {"athletic_shoes", "shoes"})
        self.assertEqual(_kinds("", SHOP_SHOES, "Kids Football Boot - 8"), {"football_boots", JUNIOR_MARKER})
        # A noun of another product, or the ball's own name at the lead's end, still says doubtful.
        self.assertEqual(_kinds("", SHOP_SHOES, "Football Boot Bag Black"), {UNCERTAIN_MARKER})
        self.assertEqual(_kinds("", SHOP_SHOES, "Basketball Hoop Mini"), {UNCERTAIN_MARKER})

    def test_a_buyer_asking_for_trainers_is_answered_with_trainers(self) -> None:
        for query in ("trainers", "trainer", "sneaker", "sneakers", "kids trainers"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "athletic_shoes")
        self.assertEqual(understand_product_query("running trainer").concept_id, "running_shoes")


if __name__ == "__main__":
    unittest.main()
