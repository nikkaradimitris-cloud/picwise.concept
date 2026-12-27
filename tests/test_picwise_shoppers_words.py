"""The words shoppers in the UK type for what the site sells (26 December 2026).

A look of 366 searches on the server's catalogue, and some 600 more read by the code alone, found what a kind's names
do not say:

- a screen is asked for in whole inches and sold in tenths: "15 inch laptop" found 2 of the 37 laptops of 15.6", "24
  inch monitor" none of the 57 of 23.8";
- "samsung phone" answered with flip phones, "not samsung" ("phone" by itself keeps the owner's rule of 2026-10-16);
- names parted in two: "book case" was a phone's case, "head phones" mobile phones, "dish washer" a washing machine;
- "dining table and chairs" was chairs, "coat rack" a coat, "shoe cabinet" shoes, "vanity desk" the Recommended desk;
- "home phone", "drawers", "running machine", "aftershave", "computer table" named no kind, or a wrong one;
- "necklace for women" found one necklace of 2,119, "womens perfume" 88 of the 250 that say so in words of their own.

Every product is a fixture: fictional brands and shops, `.invalid` addresses.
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

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from test_picwise_computer_words import _products  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards  # noqa: E402

# search: (the kind it asks for, the words its products must carry)
_READ = {
    # names shoppers part
    "book case": ("bookcase", ()), "head phones": ("headphones", ()), "ear phones": ("headphones", ()),
    "dish washer": ("dishwasher", ()), "lap top": ("laptop", ()), "side board": ("sideboard", ()),
    "arm chair": ("chair", ("armchair",)), "suit case": ("suitcase", ()), "wrist watch": ("watch", ()),
    "touch screen laptop": ("laptop", ("touchscreen",)),
    # one set, sold as the table and the bed
    "dining table and chairs": ("table", ("dining", "chairs")), "dining table & chairs": ("table", ("dining", "chairs")),
    "dining table and 4 chairs": ("table", ("dining", "4", "chairs")), "table and six chairs": ("table", ("6", "chairs")),
    "dining set": ("table", ("dining-set",)), "6 seater dining set": ("table", ("6", "seater", "dining-set")),
    "dining room table and chairs": ("table", ("dining", "chairs")),
    "double bed and mattress": ("bed", ("double", "mattress")), "desk and chair": ("desk", ("chair",)),
    "garden table and chairs": ("garden_furniture", ("table-and-chairs",)),
    "garden table and 6 chairs": ("garden_furniture", ("6", "seater", "table-and-chairs")),
    # phones and watches by their makers
    "samsung phone": ("smartphone", ("samsung",)), "motorola phone": ("smartphone", ("motorola",)),
    "sim free phone": ("smartphone", ()), "sim free samsung phone": ("smartphone", ("samsung",)),
    "iphone 17": ("smartphone", ("iphone", "17")), "phone": ("mobile_phone", ()), "doro phone": ("mobile_phone", ("doro",)),
    "samsung watch": ("smartwatch", ("samsung",)), "seiko watch": ("watch", ("seiko",)),
    "home phone": ("cordless_phone", ()), "landline": ("cordless_phone", ()),
    # other names of the same thing
    "drawers": ("chest_of_drawers", ()), "white drawers": ("chest_of_drawers", ("white",)),
    "computer table": ("desk", ()), "study table white": ("desk", ("white",)), "tv table": ("tv_stand", ()),
    "bed base": ("bed", ()), "armoire": ("wardrobe", ()), "computer": ("desktop_pc", ()),
    "all in one computer": ("desktop_pc", ("all", "one")), "chromebook": ("laptop", ("chromebook",)),
    "macbook air": ("laptop", ("macbook", "air")), "running machine": ("treadmill", ()), "spin bike": ("exercise_bike", ("spin",)),
    "micro sd": ("memory_card", ("microsd",)), "hdd 4tb": ("storage_drive", ("hdd", "4tb")),
    "aftershave": ("perfume", ("men",)), "tee shirt": ("t_shirt", ()), "steel toe cap boots": ("safety_shoes", ()),
    "makeup table": ("table", ("dressing",)), "coat rack": ("coat_stand", ()), "shoe cabinet": ("shoe_storage", ()),
    "projector screen": ("projector_screen", ()), "lights": ("lamp", ()), "lights for the bedroom": ("lamp", ("bedroom",)),
    "breakfast bar stools": ("stool", ("bar",)), "bedside drawers": ("bedside_table", ()), "chaise longue": ("chair", ("chaise",)),
    "jigsaw puzzles": ("jigsaw_puzzle", ()), "jigsaw": ("jigsaw", ()), "new balance trainers": ("athletic_shoes", ("new", "balance")),
    "weights": ("dumbbells", ()), "new laptop": ("laptop", ()), "pillow case": ("pillowcase", ()),
}
# Read as they were: words of other things, and of none.
_AS_BEFORE = {
    "light grey sofa": "sofa", "light oak desk": "desk", "christmas lights": "string_lights", "teddy bear": "soft_toy", "car pet hair remover": "",
    "telephoto lens": "", "bed with drawers": "bed", "wardrobe with drawers": "wardrobe", "phone case": "phone_case",
    "iphone case": "phone_case", "computer desk": "desk", "computer monitor": "monitor", "shoe storage bench": "bench",
    "chest freezer": "freezer", "closest": "",
}
_TITLES = {
    "139cm Modern Hollywood Vanity Desk with Lighted Mirror": "table",
    "Fixturon Indoor Spin Bike": "exercise_bike",
    "Fixturon Black Coat Stand": "coat_stand",
    "Fixturon Carved Shoe Cabinet": "shoe_storage",
    "Fixturon Grow Tent": "grow_tent",
    "4:3 Projector Screen with Manual Pull Down": "projector_screen",
    "Fixturon Cedar Wooden Gazebo 3.93m x 3.35m": "gazebo",
    "Fixturon Display Cabinet Walnut": "display_cabinet",
    "Testmark Friends 1000 Piece Jigsaw Puzzle": "jigsaw_puzzle",
}


class ShoppersWordsTests(unittest.TestCase):
    def test_what_shoppers_type_is_the_kind_they_mean(self) -> None:
        for query, (kind, words) in _READ.items():
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, tuple(reading.filters)), (kind, words))

    def test_other_searches_are_read_as_they_were(self) -> None:
        for query, kind in _AS_BEFORE.items():
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id or "", kind)

    def test_a_title_that_says_one_of_them(self) -> None:
        for title, kind in _TITLES.items():
            with self.subTest(title=title):
                self.assertIn(kind, annotate_product_concepts("", "", title))
        self.assertNotIn("gazebo", annotate_product_concepts("", "", "Gazebo Curtains for 2.73m x 2.73m Wooden Gazebo"))
        self.assertNotIn("greenhouse", annotate_product_concepts("", "", "Fixturon Grow Tent"))
        # A florist's bouquet its shop put on a shelf of vacuum cleaners.
        self.assertNotIn(
            "vacuum_cleaner", annotate_product_concepts("Flowers", "Home & Garden > Household Appliances > Vacuums", "Spray Cascade Luxe")
        )


SCREENS = _products(
    ("Fixturon Book 15.6\" Laptop - 8GB RAM", "Laptops"), ("Fixturon Book 15\" Laptop - 8GB RAM", "Laptops"),
    ("Fixturon Book 16\" Laptop - 8GB RAM", "Laptops"), ("Fixturon Big 17.3\" Laptop - 8GB RAM", "Laptops"),
    ("Testmark ProLite 23.8\" Full HD Monitor", "Computer Monitors"), ("Testmark 24\" Full HD Monitor", "Computer Monitors"),
    ("Testmark 24.5\" Full HD Monitor", "Computer Monitors"), ("Testmark Curve 31.5\" QHD Monitor", "Computer Monitors"),
    ("Fixturon Tab 11-inch Wi-Fi 256GB tablet", "Tablet Computers"), ("Fixturon Tab 12.9-inch Wi-Fi 256GB tablet", "Tablet Computers"),
)
FOR_WHOM = _products(
    ("Fixturon Bleu Pour Femme Eau de Parfum 50ml", "Perfume"), ("Fixturon Rosa Woman Eau de Parfum 50ml", "Perfume"),
    ("Testmark Potion For Him Eau de Toilette 50ml", "Perfume"), ("Testmark Uomo Eau de Toilette 50ml", "Perfume"),
    ("Testmark Cool Aftershave 75ml Splash", "Perfume"), ("Fixturon Night Eau de Parfum 50ml", "Perfume"),
    ("Fixturon Silver Heart Necklace", "Necklaces"), ("Fixturon Men's Curb Chain Necklace", "Necklaces"),
    ("Testmark Gold Bar Necklace", "Necklaces"),
)
SETS = _products(
    ("Fixturon Lido Dining Table & 4 Velvet Grey Chairs Kitchen Set", "Dining Sets"), ("Fixturon Lido Dining Table White", "Dining Tables"),
    ("Fixturon Kendal Dining Table & 2 White Chairs", "Dining Sets"), ("Testmark Pair of Dining Chairs Grey", "Dining Chairs"),
    ("Testmark Bronze Coffee Table Set", "Coffee Tables"),
)
BEDS = _products(
    ("Fixturon Double Bed Ivory | No Mattress", "Beds"), ("Fixturon Double Bed with Mattress", "Beds"), ("Testmark Double Bed Oak", "Beds"),
)
SHOES = _products(
    ("New Balance 574 Trainers Grey", "Trainers"), ("Fixturon Court Trainers White", "Trainers"),
)


def _titles(query: str, stock) -> list[str]:
    answer = select_provider_products_for_query(query, stock, shown=12)
    return sorted(product.title for product in answer.selected_products)


class ShoppersWordsInTheAnswerTests(unittest.TestCase):
    def _found(self, query: str, stock, *marks: str) -> None:
        with self.subTest(query=query):
            titles = _titles(query, stock)
            self.assertEqual(len(titles), len(marks), titles)
            for mark in marks:
                self.assertTrue(any(mark in title for title in titles), f"{mark}: {titles}")

    def test_a_screen_in_whole_inches(self) -> None:
        self._found("15 inch laptop", SCREENS, '15.6"', '15"')
        self._found("15.6 inch laptop", SCREENS, '15.6"')
        self._found("17 inch laptop", SCREENS, '17.3"')
        self._found("24 inch monitor", SCREENS, '23.8"', 'Testmark 24"')
        self._found("32 inch monitor", SCREENS, '31.5"')
        self._found("11 inch tablet", SCREENS, "11-inch")
        self._found("12 inch tablet", SCREENS, "12.9-inch")

    def test_whom_a_perfume_and_a_necklace_are_for(self) -> None:
        self._found("womens perfume", FOR_WHOM, "Pour Femme", "Rosa Woman")
        self._found("perfume for men", FOR_WHOM, "For Him", "Uomo", "Aftershave")
        self._found("aftershave", FOR_WHOM, "For Him", "Uomo", "Aftershave")
        self._found("necklace for women", FOR_WHOM, "Heart Necklace", "Bar Necklace")
        self._found("mens necklace", FOR_WHOM, "Men's Curb")

    def test_no_mattress_is_no_mattress(self) -> None:
        self._found("double bed and mattress", BEDS, "with Mattress")
        self._found("double bed", BEDS, "No Mattress", "with Mattress", "Oak")

    def test_a_maker_whose_name_says_new(self) -> None:
        self._found("new balance trainers", SHOES, "New Balance")
        self._found("new trainers", SHOES, "New Balance", "Court")

    def test_a_table_with_its_chairs(self) -> None:
        self._found("dining table and chairs", SETS, "4 Velvet Grey Chairs", "2 White Chairs")
        self._found("dining table with 4 chairs", SETS, "4 Velvet Grey Chairs")
        self._found("dining set", SETS, "4 Velvet Grey Chairs", "2 White Chairs")
        self._found("dining table", SETS, "4 Velvet Grey Chairs", "2 White Chairs", "Table White")


class LightsOnAShelfOfLightingTests(_FeedMixin, unittest.TestCase):
    def test_christmas_tree_lights_are_of_the_shelf_christmas_lighting(self) -> None:
        # None of 32 was found on 26 December 2026: their type ends in "Lighting".
        self._serve([
            {"pid": f"x{i}", "title": f"Festive {4 + i}ft Christmas Tree Glow-Worm Lights {i}000 LEDs", "type": "Christmas Lighting", "price": f"{20 + i}.00"}
            for i in range(1, 6)
        ] + [{"pid": f"p{i}", "title": f"Fixturon Pendant Light {i}", "type": "Pendant Lights", "price": f"{30 + i}.00"} for i in range(1, 9)])
        for query in ("christmas tree lights", "christmas lights", "fairy lights"):
            with self.subTest(query=query):
                cards = _cards(_call("/search", {"q": query}))
                self.assertEqual(len(cards), 4)
                self.assertTrue(all("Christmas Tree" in card for card in cards))


if __name__ == "__main__":
    unittest.main()
