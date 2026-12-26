"""Tyres found by their size, their season and their marks (found on 2026-12-26 with the categories' pages).

On the server's 8,878 tyres "205/55r16 tyres" found one in sixty, "205 55 16 tyres", the way most of the UK
types a size, none by its size, and "winter tyres" answered with all 5,945 car tyres. Tyres UK says a
tyre in three columns, its maker, its model and its size as the whole description: its cards were "Wintrac"
at a price, all the sizes of a model one product, and no size found them. Pinned here:

- a size is one thing however it is typed, and however a title writes it; three numbers that no tyre has,
  or that stand beside another product's name, are left as they are;
- a size alone asks for tyres, a motorcycle's for motorcycle tyres; its rim is read in inches too; a van
  tyre's by its "C" or by its load said twice;
- winter, all season, run flat, all terrain and mud are known by the makers' own names of their lines, and
  a word before "tyres" is a word of the title ("SUV tyres"), never of a part of the kind;
- a tyre of another size is another product, never a choice made at the shop;
- a row whose description is a tyre's size alone is named by its maker, its model and its size, the shop's
  own words, and the answers given for it stay under the name the shop wrote.

Every product is a fixture: fictional shops, `.invalid` addresses; the makers' names are the ones the rule
reads.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import (  # noqa: E402
    annotate_product_concepts,
    tyre_size,
    understand_product_query,
    with_tyre_size,
)
from picwise_providers.ai_shelves import AI_KEY_COLUMN, key_of  # noqa: E402
from picwise_providers.awin_adapter import _named_by_its_size, _with_aisle  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from test_picwise_price_first import _ean  # noqa: E402

CARS = (
    "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > "
    "Motor Vehicle Tires > Automotive Tires"
)
MOTORCYCLES = CARS.replace("Automotive Tires", "Motorcycle Tires")


def _tyres(*rows: tuple[str, str], shelf: str = CARS) -> tuple[ProviderProduct, ...]:
    """(title, brand) rows, each its own tyre on a page of its own, cheapest first in the order written."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"t{number}", title=title, brand=brand, category_text=shelf,
            product_url=f"https://fixture.example.invalid/out/t{number}",
            image_url=f"https://fixture.example.invalid/img/t{number}.jpg", price_text=f"{60 + number}.00",
            availability_text="in stock", currency="GBP",
            raw={
                "merchant_name": "Fixture Tyres", "product_type": "Tyres", "google_product_category": shelf,
                "merchant_deep_link": f"https://tyres.example.invalid/t/{number}", "ean": _ean(500000090000 + number),
            },
        )
        for number, (title, brand) in enumerate(rows, start=1)
    )


def _found(query: str, products: tuple[ProviderProduct, ...]) -> list[str]:
    """The titles of the answer's products, cheapest first."""
    answer = select_provider_products_for_query(query, products, shown=100)
    found = tuple(answer.selected_products) + tuple(answer.more_products or ())
    return [product.title for product in sorted(found, key=lambda product: float(product.price_text))]


class SizeTests(unittest.TestCase):
    STOCK = _tyres(
        ("Fixturon Road One ( 205/55 R16 91V )", "Fixturon"),
        ("Fixturon Road Two (205/55R16 94V XL)", "Fixturon"),
        ("Testmark Sport 205/55 ZR16 95Y", "Testmark"),
        ("Fixturon Road One ( 225/45 R17 94Y )", "Fixturon"),
        ("Testmark Load ( 195/75 R16C 107/105R 8PR )", "Testmark"),
        ("Testmark Load Two 195/75 R16 107/105R", "Testmark"),
    )
    ONE = ["Fixturon Road One ( 205/55 R16 91V )", "Fixturon Road Two (205/55R16 94V XL)", "Testmark Sport 205/55 ZR16 95Y"]

    def test_a_size_is_one_thing_however_it_is_typed(self) -> None:
        for query in (
            "205/55 r16 tyres", "205/55r16 tyres", "205/55 zr16 tyres", "205 55 16 tyres", "205 55 r16 tyres",
            "205-55-16 tyres", "tyres 205/55/16", "205 55 16", "205/55 R16", "car tyres 205 55 16",
        ):
            with self.subTest(query=query):
                self.assertEqual(_found(query, self.STOCK), self.ONE)

    def test_the_maker_and_the_load_narrow_it(self) -> None:
        self.assertEqual(_found("testmark 205 55 16", self.STOCK), ["Testmark Sport 205/55 ZR16 95Y"])
        self.assertEqual(_found("205/55 r16 91v", self.STOCK), ["Fixturon Road One ( 205/55 R16 91V )"])

    def test_the_rim_in_inches(self) -> None:
        self.assertEqual(_found("17 inch tyres", self.STOCK), ["Fixturon Road One ( 225/45 R17 94Y )"])
        self.assertEqual(len(_found("16 inch tyres", self.STOCK)), 5)
        self.assertEqual(len(_found("r16 tyres", self.STOCK)), 5)

    def test_a_van_tyre_by_its_letter_or_its_two_loads(self) -> None:
        vans = ["Testmark Load ( 195/75 R16C 107/105R 8PR )", "Testmark Load Two 195/75 R16 107/105R"]
        for query in ("van tyres", "195/75 r16c tyres", "195 75 16 van tyres", "195/75 r16"):
            with self.subTest(query=query):
                self.assertEqual(_found(query, self.STOCK), vans)

    def test_a_motorcycle_s_size_asks_for_motorcycle_tyres(self) -> None:
        stock = _tyres(("Fixturon Bend ( 120/70 ZR17 TL (58W) M/C )", "Fixturon"), ("Fixturon City ( 120/70-12 TL 51L )", "Fixturon"),
                       ("Fixturon Tour ( 130/80B17 TL 65H )", "Fixturon"), shelf=MOTORCYCLES)
        self.assertEqual(_found("120/70 zr17", stock), ["Fixturon Bend ( 120/70 ZR17 TL (58W) M/C )"])
        self.assertEqual(_found("tyres 120/70 r12", stock), ["Fixturon City ( 120/70-12 TL 51L )"])
        self.assertEqual(_found("motorcycle tyres 130/80 17", stock), ["Fixturon Tour ( 130/80B17 TL 65H )"])
        self.assertEqual(understand_product_query("120/70 zr17").concept_id, "motorcycle_tyres")

    def test_a_motorcycle_s_tyre_among_the_cars_is_a_motorcycle_s(self) -> None:
        shelf = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tires"
        for title in ("Fixturon M61 100/90 D19 57H", "Fixturon Roadster ( 120/70 ZR17 TL (58W) M/C, Front wheel )"):
            self.assertEqual(annotate_product_concepts("", shelf, title), frozenset({"motorcycle_tyres"}), title)
        self.assertEqual(annotate_product_concepts("Tyres", shelf, "Fixturon Angel Scooter 140/70 D13 61P"), frozenset({"motorcycle_tyres"}))
        for title in ("Fixturon Ventus 295/40 ZR19 108Y", "Fixturon Van ( 205/65 R16C 107/105T )"):
            self.assertEqual(annotate_product_concepts("", shelf, title), frozenset({"tyres"}), title)

    def test_numbers_that_are_no_tyre_s_are_left_alone(self) -> None:
        for query in ("dining table 200 100 75", "shelving unit 180 90 40", "rug 160 230", "monitor 27 144hz", "drill bit set 1/4"):
            with self.subTest(query=query):
                self.assertNotIn(understand_product_query(query).concept_id, {"tyres", "motorcycle_tyres"})
        self.assertEqual(understand_product_query("alloy wheels 205/55 r16").concept_id, "alloy_wheels")
        self.assertEqual(tyre_size("Set of 12 (100/50 14 pack)"), "")
        self.assertEqual(tyre_size("Fixturon 205/55 ZR16 (91W)"), "205/55r16")
        self.assertEqual(with_tyre_size("fixturon road"), "fixturon road")


class SeasonTests(unittest.TestCase):
    STOCK = _tyres(
        ("Goodyear UltraGrip Performance 3 205/55 R16 91H", "Goodyear"),
        ("Hankook Winter i*cept RS3 W462 205/55 R16 91T", "Hankook"),
        ("Yokohama Ice Guard IG65 ( 205/55 R16 94T )", "Yokohama"),
        ("Michelin CrossClimate 3 205/55 R16 94V", "Michelin"),
        ("Hankook Kinergy 4S² H750 205/55 R16 91V", "Hankook"),
        ("Michelin Pilot Sport 4S 225/45 ZR17 94Y", "Michelin"),
        ("Continental SportContact 6 SSR 225/45 R17 91Y", "Continental"),
    )

    def test_a_season_is_known_by_its_line(self) -> None:
        self.assertEqual(_found("winter tyres", self.STOCK), [
            "Goodyear UltraGrip Performance 3 205/55 R16 91H", "Hankook Winter i*cept RS3 W462 205/55 R16 91T",
            "Yokohama Ice Guard IG65 ( 205/55 R16 94T )",
        ])
        both = ["Michelin CrossClimate 3 205/55 R16 94V", "Hankook Kinergy 4S² H750 205/55 R16 91V"]
        for query in ("all season tyres", "all-season tyres", "all weather tyres", "4 season tyres", "all season 205 55 16", "205/55 r16 all season tyres"):
            with self.subTest(query=query):
                self.assertEqual(_found(query, self.STOCK), both)
        self.assertEqual(_found("summer tyres", self.STOCK),
                         ["Michelin Pilot Sport 4S 225/45 ZR17 94Y", "Continental SportContact 6 SSR 225/45 R17 91Y"])

    def test_a_season_of_a_size_and_of_a_maker(self) -> None:
        self.assertEqual(len(_found("205/55 r16 winter tyres", self.STOCK)), 3)
        self.assertEqual(_found("hankook winter tyres", self.STOCK), ["Hankook Winter i*cept RS3 W462 205/55 R16 91T"])

    def test_run_flat_by_the_makers_marks(self) -> None:
        for query in ("run flat tyres", "runflat tyres", "run flat tyres 225/45 r17"):
            with self.subTest(query=query):
                self.assertEqual(_found(query, self.STOCK), ["Continental SportContact 6 SSR 225/45 R17 91Y"])

    def test_the_ground_a_tyre_is_for(self) -> None:
        stock = _tyres(
            ("General Grabber AT3 235/65 R17 108H", "General"), ("Falken Wildpeak A/T AT3WA 235/65 R17 108H", "Falken"),
            ("BF Goodrich Mud-Terrain T/A KM 3 235/75 R15 104Q", "BF Goodrich"), ("Toyo Open Country M/T 235/85 R16 120P", "Toyo"),
            ("Goodyear Eagle F1 Asymmetric AT 3 255/50 R20 109Y", "Goodyear"), ("Hankook ION ST AS 235/60 R18 107T", "Hankook"),
            ("Maxxis Victra Sport 6 SUV 235/50 R19 103W", "Maxxis"),
        )
        self.assertEqual(_found("all terrain tyres", stock), ["General Grabber AT3 235/65 R17 108H", "Falken Wildpeak A/T AT3WA 235/65 R17 108H"])
        self.assertEqual(_found("mud terrain tyres", stock), ["BF Goodrich Mud-Terrain T/A KM 3 235/75 R15 104Q", "Toyo Open Country M/T 235/85 R16 120P"])
        self.assertEqual(len(_found("off road tyres", stock)), 4)
        self.assertEqual(_found("suv tyres", stock), ["Maxxis Victra Sport 6 SUV 235/50 R19 103W"])

    def test_every_tyre_is_still_a_tyre(self) -> None:
        self.assertEqual(len(_found("car tyres", self.STOCK)), len(self.STOCK))
        self.assertEqual(annotate_product_concepts("Tyres", CARS, "Yokohama Ice Guard IG65 ( 255/55 R19 111T )"), frozenset({"tyres"}))


class OneCardASizeTests(unittest.TestCase):
    def test_a_tyre_of_another_size_is_another_product(self) -> None:
        # One page for all the sizes, as a shop may have: still a card for each.
        stock = tuple(
            ProviderProduct(**{**product.__dict__, "raw": {**product.raw, "merchant_deep_link": "https://tyres.example.invalid/road-one"}})
            for product in _tyres(
                ("Fixturon Road One Plus 205/55 R16 91V", "Fixturon"), ("Fixturon Road One Plus 225/45 R17 94Y", "Fixturon"),
                ("Fixturon Road One Plus 195/65 R15 91H", "Fixturon"),
            )
        )
        self.assertEqual(len(_found("fixturon tyres", stock)), 3)


class NamedByTheSizeTests(unittest.TestCase):
    def _row(self, title: str, brand: str, description: str, category: str = "Tyres") -> ProviderProduct:
        raw = {
            "product_name": title, "brand_name": brand, "description": description, "merchant_category": category,
            "category_name": category, "merchant_name": "Fixture Tyres",
        }
        return ProviderProduct(
            provider_key="awin", provider_product_id="n1", title=title, brand=brand, category_text=category, product_url="",
            image_url="", price_text="80.00", availability_text="", currency="GBP", raw=raw,
        )

    def test_the_maker_the_model_and_the_size(self) -> None:
        for row, name in (
            (("Wintrac", "Vredestein", "205/55 R16 94H"), "Vredestein Wintrac 205/55 R16 94H"),
            (("Commander III Cruiser", "MICHELIN", "140/90 B16 77H"), "Michelin Commander III Cruiser 140/90 B16 77H"),
            (("Trepador", "Maxxis", "31x10.50 R15 109Q"), "Maxxis Trepador 31x10.50 R15 109Q"),
            (("Maxxis Mecotra 3", "Maxxis", "175/65 R14 82T"), "Maxxis Mecotra 3 175/65 R14 82T"),
        ):
            with self.subTest(name=name):
                self.assertEqual(_with_aisle(self._row(*row)).title, name)

    def test_any_other_row_keeps_its_name(self) -> None:
        for row in (
            ("Wintrac", "Vredestein", "A winter tyre for the wet."),
            ("Wintrac", "Vredestein", ""),
            ("Air Fryer", "Fixturon", "205/55 R16 94H", "Kitchen > Air Fryers"),
            ("Wintrac 205/55 R16 94H", "Vredestein", "205/55 R16 94H"),
        ):
            with self.subTest(row=row):
                self.assertEqual(_with_aisle(self._row(*row)).title, row[0])

    def test_on_a_broader_shelf_of_a_vehicle_s_parts_too(self) -> None:
        # The AI put 29 of Tyres UK's tyres on a shelf above the tyres' own (2026-12-26).
        row = self._row("Winguard SnowG 3", "Nexen", "185/55 R14 80T")
        wheels = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems"
        for shelf in (f"{wheels} > Motor Vehicle Tires > Automotive Tires", wheels, "Vehicles & Parts > Vehicle Parts & Accessories"):
            self.assertEqual(_named_by_its_size(row, row.raw, shelf), "Nexen Winguard SnowG 3 185/55 R14 80T", shelf)
        for shelf in (f"{wheels} > Motor Vehicle Rims & Wheels > Automotive Rims & Wheels", "Hardware > Tool Accessories", ""):
            self.assertEqual(_named_by_its_size(row, row.raw, shelf), "", shelf)

    def test_its_answers_stay_under_the_name_the_shop_wrote(self) -> None:
        before = self._row("Wintrac", "Vredestein", "205/55 R16 94H")
        key = key_of(before.title, before.brand, dict(before.raw))
        after = _with_aisle(before)
        self.assertEqual(after.raw[AI_KEY_COLUMN], key)
        self.assertEqual(key_of(after.title, after.brand, after.raw), key)


if __name__ == "__main__":
    unittest.main()
