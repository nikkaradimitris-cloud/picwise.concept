"""A search answers with the part of a kind it names (found on 2026-12-26 while the categories' pages were
built; the owner, 2026-10-16: fewer and right beats more and wrong).

On the server's catalogue "wall light", "chandelier" and "pendant light" each answered with all 2,122
lamps, "armchair" with every chair, "torque wrench" with every spanner, "mens watch" with 13 watches of
1,983. Pinned here, on the product's own words and never on a shop's shelf:

- a kind's narrower name asks for its own word (`product_concepts.narrower_name_words`), and is the last
  word a search that asks too much gives up: an "outdoor chandelier" is a chandelier;
- two words that say one thing are read side by side ("small double", "rose gold"), some of them apart
  where no product says them together ("solid oak");
- a bed's size: a double is no small double, whatever its shelf says; "size" is no word to match;
- how many come together: "set of 4 dining chairs";
- whom it is for: "mens", "men's" and "gents" alike, "ladies" and "womens"; a dress is a woman's and a suit
  a man's unless its title says otherwise;
- the names of lights a buyer types ("bathroom lights"), read in a search and never in a feed, and not
  when they say what the next word is for ("bathroom light switch");
- the last of two names as long and as sure is the thing: a "mountain bike helmet" is a bike's helmet;
- the furniture kinds the lexicon lacked: sideboards, chests of drawers, TV stands, benches, footstools,
  stools, headboards, bean bags, the garden's sets by their names; "Light Grey" after a name is its
  colour, a chair with its footstool a chair;
- a title's own "mens" beats its shelf's "Womens".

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
from picwise_nlu.product_concepts import (  # noqa: E402
    _narrower_names,
    get_product_concepts_by_id,
    narrower_name_words,
)
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from test_picwise_price_first import _ean  # noqa: E402


def _products(*rows: tuple[str, str]) -> tuple[ProviderProduct, ...]:
    """(title, type) rows, each its own product, cheapest first in the order written."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"p{number}", title=title, brand="Fixturon", category_text=kind,
            product_url=f"https://fixture.example.invalid/out/p{number}",
            image_url=f"https://fixture.example.invalid/img/p{number}.jpg", price_text=f"{20 + number}.00",
            availability_text="in stock", currency="GBP",
            raw={"merchant_name": f"Fixture Store {number % 3}", "product_type": kind, "ean": _ean(500000070000 + number)},
        )
        for number, (title, kind) in enumerate(rows, start=1)
    )


class _AskMixin:
    def ask(self, query: str, products: tuple[ProviderProduct, ...]) -> tuple[list[str], tuple[str, ...]]:
        result = select_provider_products_for_query(query, products, shown=400)
        shown = tuple(result.selected_products) + tuple(result.more_products or ())
        return sorted(product.title for product in shown), result.unmatched_query_terms


LIGHTS = _products(
    ("Aria Glass Wall Light", "Wall Lights"),
    ("Aria Wall Light in Brass", "Wall Lights"),
    ("Outdoor Lantern Wall Light Black", "Wall Lights"),
    ("Bristol Bathroom Wall Light Chrome", "Wall Lights"),
    ("Cella Rattan Pendant Light", "Pendant Lights"),
    ("Cella 3-Light Pendant in Brass Pendant Light", "Pendant Lights"),
    ("Flint Brass Chandelier", "Chandeliers"),
    ("Orla Table Lamp Ceramic", "Table Lamps"),
    ("Tisa Floor Lamp", "Floor Lamps"),
    ("Recessed Downlight White", "Downlights"),
)


class NarrowerNameTests(_AskMixin, unittest.TestCase):
    def test_a_name_asks_for_its_own_word(self) -> None:
        self.assertEqual(self.ask("wall light", LIGHTS)[0], [
            "Aria Glass Wall Light", "Aria Wall Light in Brass", "Bristol Bathroom Wall Light Chrome",
            "Outdoor Lantern Wall Light Black",
        ])
        self.assertEqual(self.ask("chandeliers", LIGHTS), (["Flint Brass Chandelier"], ()))
        self.assertEqual(len(self.ask("lamp", LIGHTS)[0]), len(LIGHTS))

    def test_with_a_material_said_anywhere_in_the_title(self) -> None:
        self.assertEqual(self.ask("brass wall light", LIGHTS), (["Aria Wall Light in Brass"], ()))
        self.assertEqual(self.ask("brass pendant light", LIGHTS)[0], ["Cella 3-Light Pendant in Brass Pendant Light"])

    def test_the_name_is_the_last_word_given_up(self) -> None:
        self.assertEqual(self.ask("outdoor chandelier", LIGHTS), (["Flint Brass Chandelier"], ("outdoor",)))
        self.assertEqual(self.ask("outdoor floor lamp", LIGHTS), (["Tisa Floor Lamp"], ("outdoor",)))
        self.assertEqual(self.ask("rechargeable table lamp", LIGHTS), (["Orla Table Lamp Ceramic"], ("rechargeable",)))

    def test_the_words_of_a_name(self) -> None:
        self.assertEqual(narrower_name_words("lamp", "pendant lights"), ("pendant",))
        self.assertEqual(narrower_name_words("lamp", "lamps"), ())
        self.assertEqual(narrower_name_words("spanner", "wrench"), ())
        # A torque wrench has been a kind of its own since 1 January 2027: its name says no less of it.
        self.assertEqual(narrower_name_words("strap_wrench", "chain wrench"), ("chain",))
        # A letter off, as a search may type it.
        self.assertEqual(narrower_name_words("lamp", "chandelir"), ("chandelier",))
        self.assertEqual(narrower_name_words("kettle", "kettle"), ())

    def test_every_narrower_name_is_a_name_of_its_kind(self) -> None:
        for concept_id, names in _narrower_names().items():
            concept = get_product_concepts_by_id()[concept_id]
            known = {" ".join(understand_product_query(name).concept_words) for name in concept.english} | set(concept.english)
            for name, words in names.items():
                self.assertTrue(words, (concept_id, name))
                self.assertEqual(understand_product_query(name).concept_id, concept_id, name)
            self.assertTrue(known)


class TheGardensSetsTests(_AskMixin, unittest.TestCase):
    STOCK = _products(*((title, "Garden Furniture") for title in (
        "Parsons 90cm Square Wooden Garden Dining Table",
        "Fixturon Garden Table with Parasol Hole",
        "Baltimore 2 Seater Garden Bistro Set With Table And Chairs",
        "Kuta 2-Seater Rattan Bistro Set Grey Outdoor Chairs And Table",
        "Stockholm 8 Seater Rattan Garden Corner Dining Set",
        "Set of 6 Stacking Patio Dining Side Chairs for a Bistro",
        "Lucia 4 Seater Rattan Effect Garden Sofa Set",
        "Palma Rattan Cushion Storage Box for Grey Sofa Set",
    )))

    def test_a_table_alone_and_a_table_with_its_chairs(self) -> None:
        self.assertEqual(self.ask("garden table", self.STOCK), (
            ["Fixturon Garden Table with Parasol Hole", "Parsons 90cm Square Wooden Garden Dining Table"], ()))
        sets = ["Baltimore 2 Seater Garden Bistro Set With Table And Chairs", "Kuta 2-Seater Rattan Bistro Set Grey Outdoor Chairs And Table",
                "Stockholm 8 Seater Rattan Garden Corner Dining Set"]
        for query in ("garden table and chairs", "patio table and chairs"):
            self.assertEqual(self.ask(query, self.STOCK), (sets, ()), query)
        self.assertEqual(self.ask("bistro sets", self.STOCK), (sets[:2], ()))

    def test_a_box_for_a_set_s_cushions_is_no_set(self) -> None:
        self.assertEqual(self.ask("garden sofa set", self.STOCK), (["Lucia 4 Seater Rattan Effect Garden Sofa Set"], ()))


class LightsABuyerTypesTests(_AskMixin, unittest.TestCase):
    def test_by_room_and_place(self) -> None:
        self.assertEqual(self.ask("bathroom lights", LIGHTS), (["Bristol Bathroom Wall Light Chrome"], ()))
        for query in ("outdoor lights", "garden lights", "outdoor lighting"):
            self.assertEqual(self.ask(query, LIGHTS), (["Outdoor Lantern Wall Light Black"], ()), query)

    def test_not_when_they_say_what_the_next_word_is_for(self) -> None:
        for query, kind in (("bathroom light switch", None), ("led light bulb", "light_bulb"), ("outdoor lights black", "lamp"),
                            ("kitchen light shade", "lampshade"), ("led light for kitchen", "lamp")):
            self.assertEqual(understand_product_query(query).concept_id, kind, query)

    def test_never_read_in_a_feed(self) -> None:
        self.assertEqual(annotate_product_concepts("", "Electronics > Audio > Headphones", "Cat Ear Headset with LED Light"),
                         frozenset({"headphones"}))
        self.assertNotIn("lamp", annotate_product_concepts("", "Furniture > Cabinets & Storage > Kitchen Cabinets",
                                                           "Wall Unit Cabinet Carcass Cupboard Light Grey"))

    def test_recessed_is_no_word_for_second_hand(self) -> None:
        reading = understand_product_query("recessed downlights")
        self.assertEqual(reading.condition_request, ())
        self.assertIn("recessed", reading.filters)
        self.assertEqual(understand_product_query("renewed laptop").condition_request, ("renewed",))


class PairsSizesAndPacksTests(_AskMixin, unittest.TestCase):
    BEDS = _products(
        ("Karee Small Double Bed Frame Pine", "Double Beds"),
        ("Elara Double Bed Frame Oak", "Double Beds"),
        ("Platform Bed Small Double / Double Black", "Double Beds"),
        ("Marston King Bed Grey", "King Size Beds"),
        ("Sloan Super King Bed Dark Grey", "King Size Beds"),
        ("Testline 135cm Bed White", "Double Beds"),
    )

    def test_a_double_is_no_small_double_whatever_its_shelf_says(self) -> None:
        self.assertEqual(self.ask("double bed", self.BEDS)[0], [
            "Elara Double Bed Frame Oak", "Platform Bed Small Double / Double Black", "Testline 135cm Bed White",
        ])
        self.assertEqual(self.ask("small double bed", self.BEDS)[0], [
            "Karee Small Double Bed Frame Pine", "Platform Bed Small Double / Double Black",
        ])
        self.assertEqual(self.ask("king size bed", self.BEDS), (["Marston King Bed Grey"], ()))
        self.assertEqual(self.ask("super king size bed", self.BEDS), (["Sloan Super King Bed Dark Grey"], ()))

    def test_two_words_that_say_one_thing(self) -> None:
        tables = _products(
            ("Chestnut Oak Dining Table Solid Top", "Dining Tables"), ("Walnut Dining Table", "Dining Tables"),
            ("Glass Dining Table Dark Grey Legs", "Dining Tables"), ("Light Table Grey", "Dining Tables"),
        )
        # No title says "solid oak" side by side: the two words apart.
        self.assertEqual(self.ask("solid oak table", tables), (["Chestnut Oak Dining Table Solid Top"], ()))
        self.assertEqual(self.ask("dark grey table", tables), (["Glass Dining Table Dark Grey Legs"], ()))
        rings = _products(("Halo Ring Rose Gold", "Rings"), ("Rose Quartz Ring Yellow Gold", "Rings"))
        self.assertEqual(self.ask("rose gold ring", rings), (["Halo Ring Rose Gold"], ()))

    def test_how_many_come_together(self) -> None:
        chairs = _products(
            ("Set of 4 Dining Chairs Grey", "Dining Chairs"), ("Velvet Dining Chairs x4", "Dining Chairs"),
            ("Dining Chair Pack of 2", "Dining Chairs"), ("Dining Chair 4 Colours", "Dining Chairs"),
        )
        self.assertEqual(self.ask("set of 4 dining chairs", chairs),
                         (["Set of 4 Dining Chairs Grey", "Velvet Dining Chairs x4"], ()))


class AudienceTests(_AskMixin, unittest.TestCase):
    WATCHES = _products(
        ("Diver Watch for Men", "Watches"), ("Classic Men's Watch", "Watches"), ("Gents Leather Watch", "Watches"),
        ("Ladies Gold Watch", "Watches"), ("Women's Silver Watch", "Watches"), ("Unisex Digital Watch", "Watches"),
        ("Children's Watch Blue", "Watches"),
    )

    def test_whom_it_is_for_however_typed(self) -> None:
        men = ["Classic Men's Watch", "Diver Watch for Men", "Gents Leather Watch", "Unisex Digital Watch"]
        for query in ("mens watch", "men's watches", "watch for men", "gents watch"):
            self.assertEqual(self.ask(query, self.WATCHES), (men, ()), query)
        women = ["Ladies Gold Watch", "Unisex Digital Watch", "Women's Silver Watch"]
        for query in ("womens watch", "ladies watches", "women's watch"):
            self.assertEqual(self.ask(query, self.WATCHES), (women, ()), query)
        self.assertEqual(self.ask("kids watch", self.WATCHES), (["Children's Watch Blue"], ()))

    def test_a_kind_made_for_one_of_them(self) -> None:
        dresses = _products(("Floral Midi Dress", "Dresses"), ("Girls Party Dress", "Dresses"), ("Ladies Wrap Dress", "Dresses"))
        self.assertEqual(self.ask("womens dress", dresses), (["Floral Midi Dress", "Ladies Wrap Dress"], ()))
        suits = _products(("Kyoto Three Piece Suit", "Suits"), ("Women's Trouser Suit", "Suits"), ("Children's Tweed Suit", "Suits"))
        self.assertEqual(self.ask("mens suit", suits), (["Kyoto Three Piece Suit"], ()))
        self.assertEqual(self.ask("womens suit", suits), (["Women's Trouser Suit"], ()))

    def test_a_design_with_a_child_is_not_for_children(self) -> None:
        lamps = _products(("Mother & Child Floor Lamp", "Floor Lamps"), ("Kids Rocket Lamp", "Table Lamps"))
        self.assertEqual(self.ask("kids lamp", lamps), (["Kids Rocket Lamp"], ()))


    def test_a_title_s_own_audience_beats_its_shelf_s(self) -> None:
        shorts = _products(
            ("Fixturon Heat | Mens Black Training Shorts", "Womens Shorts"), ("Fixturon Bike Shorts Pink", "Womens Shorts"),
            ("Men's and Women's Running Shorts", "Mens Shorts"),
        )
        self.assertEqual(self.ask("womens shorts", shorts)[0], ["Fixturon Bike Shorts Pink", "Men's and Women's Running Shorts"])
        self.assertEqual(self.ask("mens shorts", shorts)[0], ["Fixturon Heat | Mens Black Training Shorts", "Men's and Women's Running Shorts"])


class TheLastNameTests(unittest.TestCase):
    def test_english_names_the_thing_last(self) -> None:
        for query, kind in (
            ("mountain bike helmet", "bicycle_helmet"), ("hammer drill bits", "drill_bits"), ("computer desk chair", "office_chair"),
            ("smart tv stand", "tv_stand"), ("video game console", "game_console"), ("permanent marker pen", "marker"),
            # A narrower kind is kept over its broader one.
            ("robotic vacuum cleaner", "robot_vacuum"),
        ):
            self.assertEqual(understand_product_query(query).concept_id, kind, query)


class NewFurnitureKindsTests(_AskMixin, unittest.TestCase):
    def test_what_a_search_asks_for(self) -> None:
        for query, kind in (
            ("white sideboard", "sideboard"), ("chest of drawers", "chest_of_drawers"), ("5 drawer chest", "chest_of_drawers"),
            ("oak tv unit", "tv_stand"), ("tv stand", "tv_stand"), ("dining bench", "bench"), ("weight bench", "weight_bench"),
            ("velvet footstool", "footstool"), ("pouffe", "footstool"), ("ottoman bed", "bed"), ("double headboard", "headboard"),
            ("kids bean bag", "bean_bag"), ("bean bag chair", "bean_bag"), ("armchair with footstool", "chair"), ("tv", "television"),
            ("bar stool", "stool"), ("velvet bar stools", "stool"), ("dressing table stool", "stool"), ("dressing table", "table"),
            ("garden dining set", "garden_furniture"), ("bistro set", "garden_furniture"), ("sun lounger", "garden_furniture"),
            ("garden table", "garden_furniture"), ("garden table and chairs", "garden_furniture"), ("dressing table with mirror", "table"),
        ):
            self.assertEqual(understand_product_query(query).concept_id, kind, query)

    def test_what_a_product_is(self) -> None:
        shelf = "Furniture > "
        for category, title, kind in (
            ("Cabinets & Storage > Buffets & Sideboards", "Textured Brass Trim Sideboard", "sideboard"),
            ("Cabinets & Storage > Dressers", "Brisbane 4 Drawer Chest Grey Storage Organiser", "chest_of_drawers"),
            ("Cabinets & Storage > Dressers", "Bali 6 Drawer Wide Chest - Grey Oak", "chest_of_drawers"),
            ("Entertainment Centers & TV Stands", "Squares 1 Drawer TV Unit Oak Effect", "tv_stand"),
            ("Benches > Storage & Entryway Benches", "Bournemouth Storage Bench Light Grey Hallway", "bench"),
            ("Foot Rests", "Letti Velvet Footstool Latte Compact Size", "footstool"),
            ("Beds & Accessories > Headboards & Footboards", "Skandi Double Headboard Light Grey", "headboard"),
            ("Chairs > Bean Bag Chairs", "Kids Bean Bag Chair with Footstool Indoor Beanbag Armchair", "bean_bag"),
            ("Chairs", "Linen Buttoned Rocking Chair & Footstool Set - Grey", "chair"),
            ("Beds & Accessories > Beds & Bed Frames", "Marston End Lift Storage Ottoman Bed Double Grey", "bed"),
            ("Tables > Bedside Tables", "Camberley 3 Drawer Graduated Bedside Chest Grey", "bedside_table"),
            ("Chairs > Table & Bar Stools", "Chicago Solid Wood Bar Stool Grey Breakfast Bar Chair", "stool"),
            ("Chairs > Table & Bar Stools", "Round Corduroy Stool with Rubber Wood Legs", "stool"),
            ("Chairs > Table & Bar Stools", "Modern Velvet Dressing Table Stool with Solid Wood Legs", "stool"),
            ("Chairs > Folding Chairs & Stools", "Round Corduroy Stool with Rubber Wood Legs", "stool"),
            ("Chairs > Kitchen & Dining Room Chairs", "Linen Vanity Stool Chair with Metal Legs", "chair"),
            ("Chairs > Kitchen & Dining Room Chairs", "Dining Chair for a Bar Stool Height Table", "chair"),
            ("Cabinets & Storage > Vanity Units > Bedroom Dressing Tables", "Curve 2 Drawer Dressing Table & Stool", "table"),
            ("Cabinets & Storage > Vanity Units > Bedroom Dressing Tables", "Malibu 1 Drawer Dressing Table & Mirror White", "table"),
            ("Outdoor Furniture > Outdoor Tables", "Luana Rectangular Garden Table Light Wood Parasol Hole", "garden_furniture"),
            ("Outdoor Furniture > Outdoor Furniture Sets", "Kuta 2-Seater Rattan Bistro Set Grey", "garden_furniture"),
        ):
            self.assertEqual(annotate_product_concepts("", shelf + category, title), frozenset({kind}), title)

    def test_a_light_colour_after_a_name_is_no_light(self) -> None:
        shelf = "Clothing & Accessories > Clothing > Shirts & Tops"
        self.assertIn("hoodie", annotate_product_concepts("Hoodies", shelf, "Fixturon Sports Hoodie Light Grey"))
        self.assertNotIn("mirror", annotate_product_concepts("", "Home & Garden > Lighting", "Bathroom Mirror Light Chrome"))

    def test_an_armchair_is_no_bean_bag(self) -> None:
        chairs = _products(
            ("Kids Bean Bag Chair Indoor Beanbag Armchair", "Bean Bag Chairs"), ("Velvet Armchair Green", "Armchairs"),
            ("Oak Dining Chair", "Dining Chairs"),
        )
        self.assertEqual(self.ask("armchair", chairs), (["Velvet Armchair Green"], ()))
        self.assertEqual(self.ask("chair", chairs)[0], ["Oak Dining Chair", "Velvet Armchair Green"])


if __name__ == "__main__":
    unittest.main()
