"""What the live site's own answers showed on 28 December 2026: a colour of two words, a maker's name that says "boys", the word a
search gives up first, two kinds no shop here sells, a colour that turned a thing into another, lamps called lights, and a shop's
words of its sale in a title."""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_picwise_whom_it_is_for as whom  # noqa: E402
from picwise_nlu.concept_understanding import annotate_product_concepts, set_brand_names, understand_product_query  # noqa: E402
from picwise_nlu.everyday_words import makers_in_full, search_in_everyday_words  # noqa: E402
from picwise_providers.ai_shelves import AI_KEY_COLUMN, key_of  # noqa: E402
from picwise_providers.brand_list import BrandReader, build_brand_list  # noqa: E402
from picwise_providers.eligibility import title_not_shown  # noqa: E402
from picwise_providers.normalization import normalize_feed_row_to_provider_product, without_sale_words  # noqa: E402
from picwise_providers.own_words import own_words  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_brand, select_provider_products_for_query  # noqa: E402
from picwise_search.general_words import general_search  # noqa: E402
from picwise_search.several_kinds import asked_for_a_gift, gift_searches  # noqa: E402

KNITS = "Apparel & Accessories > Clothing > Shirts & Tops > Sweaters"
HATS = "Apparel & Accessories > Clothing Accessories > Hats"
SOFAS = "Furniture > Sofas"
PERFUMES = "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne"


class WordsOf28DecemberTests(unittest.TestCase):
    def asked(self, query: str, *rows: tuple[str, str]) -> tuple[set[str], tuple[str, ...]]:
        found = select_provider_products_for_query(query, whom.products(*rows), shown=24)
        return {product.title for product in found.selected_products}, tuple(found.unmatched_query_terms)

    def test_navy_blue_is_navy(self) -> None:
        rows = (("Fixturon Wool Jumper - Navy", KNITS), ("Fixturon Crew Jumper Navy Blue", KNITS), ("Fixturon Sky Blue Jumper", KNITS), ("Fixturon Grey Jumper", KNITS))
        for query in ("navy blue jumper", "navy jumper"):
            with self.subTest(query=query):
                self.assertEqual(self.asked(query, *rows), ({"Fixturon Wool Jumper - Navy", "Fixturon Crew Jumper Navy Blue"}, ()))
        # Navy is a blue, whether its title says so or not (30 December 2026, `own_names`).
        self.assertEqual(self.asked("blue jumper", *rows)[0], {"Fixturon Wool Jumper - Navy", "Fixturon Crew Jumper Navy Blue", "Fixturon Sky Blue Jumper"})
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
        # A drawer sold for under a bed is that, and no bed; a school's word says whose a bag is.
        frames = "Furniture > Beds & Accessories > Beds & Bed Frames"
        self.assertEqual(annotate_product_concepts("Kids Beds", frames, "Novara Kids Trundle Under Bed Storage Drawer Add On Pine"), {"underbed_storage"})
        for title in ("Ottoman Bed Frame with 4 Under Bed Storage Drawers", "Fixturon Bed with Underbed Storage Drawer White"):
            self.assertEqual(annotate_product_concepts("Beds", frames, title), {"bed"}, title)
        bags = (("Fixturon Kids Backpack Black", "Luggage & Bags > Backpacks"), ("Fixturon Canvas Tote Bag", "Apparel & Accessories > Handbags, Wallets & Cases > Handbags"))
        self.assertEqual(self.asked("school bag", *bags), ({title for title, _shelf in bags}, ("school",)))

    def test_a_colour_turns_no_thing_into_another(self) -> None:
        for query, kind, word in (
            ("navy bag", "bag", "navy"), ("teal towels", "towels", "teal"), ("copper bag", "bag", "copper"), ("pine cabinet", "storage_cabinet", "pine"),
            ("slim ring", "ring", "slim"), ("slim shorts", "shorts", "slim"), ("teen bag", "bag", "teen"), ("sturdy table", "table", "sturdy"),
            ("teak pot", "cookware", "teak"), ("rotating tray", "serving_tray", "rotating"), ("charcoal top", "top", "charcoal"), ("mustard top", "top", "mustard"),
        ):
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, reading.filters), (kind, (word,)))
        # What is typed for the thing itself is still read as it.
        for query, kind in (("message gun", "massager"), ("chief knife", "knife_set"), ("alley wheels", "alloy_wheels"), ("table top", "table")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_lamp_is_a_light_to_most(self) -> None:
        for query, word in (("table light", "table"), ("floor lights", "floor"), ("gold lights", "gold"), ("kids lights", "kids"), ("large light", "large"), ("modern lights", "modern")):
            with self.subTest(query=query):
                reading = understand_product_query(query)
                self.assertEqual((reading.concept_id, reading.filters), ("lamp", (word,)))
        for query, kind in (("light oak table", "table"), ("table light oak", "table"), ("string lights", "string_lights"), ("light grey sofa", "sofa"), ("grow light", "grow_light")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_a_shops_words_of_its_sale_are_no_name(self) -> None:
        for written, named in (
            ("Fixturon Corduroy Lounge - In Stock / Dark Green / 2 Units", "Fixturon Corduroy Lounge - Dark Green / 2 Units"),
            ("Fixturon Ring Pendant Light - In Stock", "Fixturon Ring Pendant Light"),
            # What says how its price is had stays.
            ("Fixturon Tiffany Lamp - First 5 Orders / Blue", "Fixturon Tiffany Lamp - First 5 Orders / Blue"),
            ("Fixturon Wardrobe in Dark Oak Effect Free Delivery", "Fixturon Wardrobe in Dark Oak Effect"), ("Fixturon Bed Frame | Free UK Delivery", "Fixturon Bed Frame"),
            ("Fixturon Spin Bike BLACK FRIDAY OFFER", "Fixturon Spin Bike"), ("Fixturon TreadmillSPECIAL OFFER", "Fixturon Treadmill"),
            ("Clearance - Fixturon Diamond Ring", "Fixturon Diamond Ring"), ("Fixturon Headcover And Tees Bundle Deal", "Fixturon Headcover And Tees Bundle Deal"),
            ("Free Delivery", "Free Delivery"),
        ):
            with self.subTest(written=written):
                self.assertEqual(without_sale_words(written), named)
        row = {"product_name": "Fixturon Wardrobe Oak Free Delivery", "search_price": "99.00", "aw_deep_link": "https://fixture.example.invalid/out/1", "aw_product_id": "1"}
        product = normalize_feed_row_to_provider_product(row, provider_key="local_test_fixture")
        self.assertEqual(product.title, "Fixturon Wardrobe Oak")
        # The answers asked for it stay under the name the shop wrote.
        self.assertEqual(product.raw[AI_KEY_COLUMN], key_of("Fixturon Wardrobe Oak Free Delivery", product.brand, row))

    def test_a_price_that_asks_for_a_review_is_not_shown(self) -> None:
        for title in ("Fixturon Pendant Light - Special Deal", "Fixturon Tiffany Lamp - Special Deal / Dragonfly - Blue", "Fixturon Lamp - 40cm / Special Deal"):
            self.assertTrue(title_not_shown(title, "Home & Garden > Lighting"), title)
        for title in ("Fixturon Pendant Light - In Stock", "Fixturon Lamp - First 5 Orders / Blue", "Fixturon Special Deal Golf Set", "Fixturon Headcover And Tees Bundle Deal"):
            self.assertFalse(title_not_shown(title, "Home & Garden > Lighting"), title)

    def test_beds_as_people_name_them(self) -> None:
        frames, parts = ("Furniture > Beds & Accessories > Beds & Bed Frames", "Furniture > Beds & Accessories > Bed & Bed Frame Accessories")
        rows = (
            ("Fixturon Midsleeper with Drawers - Nordic Wood", frames), ("Fixturon Mid Sleeper White Desk Childrens Bedroom", frames),
            ("Fixturon High Sleeper with Desk Black", frames), ("Fixturon Single Bed Frame Pine", frames), ("Fixturon Compact Folding Bed Single", frames),
            ("Fixturon Underbed Drawers (Set Of 2)", parts), ("Fixturon Replacement Bed Slats", parts),
        )
        for query, shown in (
            ("mid sleeper", rows[:2]), ("mid sleeper bed", rows[:2]), ("high sleeper", rows[2:3]), ("high sleeper with desk", rows[2:3]),
            ("z bed", rows[4:5]), ("folding bed", rows[4:5]), ("under bed drawers", rows[5:6]), ("underbed storage", rows[5:6]),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.asked(query, *rows), ({title for title, _shelf in shown}, ()))
        self.assertEqual(select_provider_products_for_query("bed", whom.products(*rows), shown=24).matched_count, 5)

    def test_a_sellers_label_is_no_maker(self) -> None:
        def row(title: str, brand: str):
            return {"product_name": title, "brand_name": brand, "search_price": "60.00", "aw_deep_link": "https://fixture.example.invalid/out/1", "aw_product_id": "1"}

        for title, brand, maker in (
            ("Lancôme Idôle Eau de Parfum 25ml Spray", "Perfume Shop S", "Lancôme"), ("Dolce & Gabbana Light Blue 50ml", "Perfume Shop S", "Dolce & Gabbana"),
            ("Giorgio Beverly Hills Red 90ml", "Perfume Shop S", "Giorgio Beverly Hills"), ("Thierry Mugler Alien 30ml", "Perfume Shop S", "Mugler"),
            ("Fixturon Scent 50ml", "Perfume Shop S", ""), ("Fixturon Funny Sweatshirt", "Printify", ""),
            # What a shop gives as the maker stays, a maker's own name with it.
            ("Lancôme Idôle Eau de Parfum 25ml Spray", "Fixturon", "Fixturon"), ("Fixturon Scent 50ml", "Lancome", "Lancome"), ("Lancôme Idôle 25ml", "", ""),
        ):
            with self.subTest(title=title, brand=brand):
                product = normalize_feed_row_to_provider_product(row(title, brand), provider_key="local_test_fixture")
                self.assertEqual(product.brand, maker)
                # The answers asked for it stay under the brand the shop wrote.
                self.assertEqual(key_of(product.title, product.brand, product.raw), key_of(title, brand, row(title, brand)))

    def test_skiing_things_are_ski_things(self) -> None:
        for query, kind in (("skiing gloves", "ski_gloves"), ("mens skiing jacket", "ski_jacket"), ("skiing trousers", "ski_trousers"), ("skiing boots", "ski_boots"), ("ski gloves", "ski_gloves")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_for_him_and_for_her_of_what_is_worn(self) -> None:
        for typed, read in (
            ("watch for him", "watch for men"), ("Slippers for Dad", "Slippers for men"), ("necklace for my girlfriend", "necklace for women"), ("perfume gift set for her", "perfume gift set for women"),
            ("gold watch for my wife", "gold watch for women"), ("t-shirt for boyfriend", "t-shirt for men"),
            # What says "dad" on it, a gift with no thing named and a scent's own name stay.
            ("mug for dad", "mug for dad"), ("gifts for her", "gifts for her"), ("burberry brit for her", "burberry brit for her"), ("rings for herbs", "rings for herbs"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(search_in_everyday_words(typed), read)
        watches = "Apparel & Accessories > Jewellery > Watches"
        rows = (("Fixturon Mens Chronograph Watch Black", watches), ("Fixturon Ladies Watch Rose Gold", watches), ("Fixturon Womens Bracelet Watch", watches))
        self.assertEqual(self.asked("watch for him", *rows), ({rows[0][0]}, ()))
        self.assertEqual(self.asked("watch for my wife", *rows), ({rows[1][0], rows[2][0]}, ()))

    def test_more_ways_to_ask_for_a_gift(self) -> None:
        for query, first in (
            ("valentines", "perfume gift set"), ("Valentine's Day", "perfume gift set"), ("anniversary gift", "perfume gift set"), ("galentines gift", "perfume gift set for women"),
            ("mothers day", "perfume gift set for women"), ("father's day", "aftershave gift set"), ("something for dad", "aftershave gift set"), ("18th birthday gift", "perfume gift set"),
            ("21st birthday present for her", "perfume gift set for women"), ("new baby gift", "baby comforter"), ("christening gift", "baby comforter"), ("housewarming gift", "table lamp"),
            ("wedding gift", "table lamp"), ("teacher gift", "mug"), ("leaving gift", "mug"), ("gift for a man who has everything", "aftershave gift set"), ("retirement gift", "perfume gift set"),
        ):
            with self.subTest(query=query):
                self.assertEqual(gift_searches(query)[:1], (first,))
        # A search that names a thing, a maker or no gift at all is its own.
        for query in ("wedding", "home", "baby", "friend", "christmas", "new year", "something for the weekend", "hugo boss gift", "personalised gift for dad", "golf gifts for men", "mothers ring"):
            with self.subTest(query=query):
                self.assertEqual(gift_searches(query), ())
        self.assertEqual((asked_for_a_gift("gifts for men"), asked_for_a_gift("valentines"), asked_for_a_gift("something for dad")), ("", "What are you looking for?", "What are you looking for?"))
        self.assertEqual(general_search("jewellery for my wife"), general_search("jewellery for women"))
        self.assertEqual(general_search("jewellery gifts for him").searches, general_search("mens jewellery").searches)
        self.assertEqual(general_search("clothes for dad"), general_search("clothes for men"))
        self.assertIsNone(general_search("jewellery box for her"))

    def test_a_house_of_scents_alone_shows_all_its_scents(self) -> None:
        titles = ("Azzaro Chrome Eau de Toilette 100ml", "Azzaro Wanted Eau de Toilette 50ml", "Azzaro Duo Women Eau de Toilette 30ml", "Azzaro Mademoiselle Eau de Parfum 50ml", "Azzaro The Most Eau de Parfum 100ml")
        held = tuple(replace(product, brand="Azzaro") for product in whom.products(*[(title, PERFUMES) for title in titles]))
        kinds = [annotate_product_concepts("", PERFUMES, title) for title in titles]
        reader = BrandReader(build_brand_list(held, kinds))
        found = select_provider_products_for_brand(reader.read("azzaro").alone, held, max_products=8, shown=24)
        self.assertEqual({product.title for product in found.selected_products}, set(titles))
        self.assertEqual(found.understood_concept, "perfume")

    def test_a_scent_for_the_other_is_never_the_answer(self) -> None:
        titles = ("Ted Baker Original Woman Eau de Toilette 100ml", "Ted Baker Cu Eau de Toilette 100ml", "Ted Baker X20 for Women Eau de Toilette 100ml", "Ted Baker Tonic For Him Eau de Toilette 75ml")
        rows = tuple((title, PERFUMES) for title in titles)
        self.assertEqual(self.asked("ted baker aftershave", *rows), ({titles[3]}, ()))
        self.assertEqual(self.asked("ted baker aftershave", *rows[:3]), ({titles[1]}, ("men",)))
        self.assertEqual(self.asked("womens ted baker perfume", *rows), ({titles[0], titles[2]}, ()))
        self.assertEqual(self.asked("womens ted baker perfume", rows[1], rows[3]), ({titles[1]}, ("womens",)))

    def test_a_word_of_our_own_titles_is_read_as_written(self) -> None:
        # A maker's line of our own invention, one slip from "tyres"; the first of them, "smock" for socks, is spelt right since 30 December 2026.
        dresses, socks = "Apparel & Accessories > Clothing > Dresses", "Apparel & Accessories > Clothing > Underwear & Socks > Socks"
        held = whom.products(*[(f"Fixturon Tirell Blue {size}", dresses) for size in (10, 12, 14)], *[(f"Fixturon Wool Socks {size}", socks) for size in (4, 6, 8)],
                             *[(f"Fixturon Armchiar Grey {size}cm", "") for size in (70, 80, 90)])
        kinds = [frozenset({"dress"})] * 3 + [frozenset({"socks"})] * 3 + [frozenset({"__uncertain_kind__"})] * 3
        self.assertEqual(understand_product_query("tirell").concept_id, "tyres")
        self.assertEqual(own_words(held, kinds), ("tirell",))
        # In two titles only, or on tyres, it is a slip.
        self.assertEqual(own_words(held[1:], kinds[1:]), ())
        self.assertEqual(own_words(held, [frozenset({"tyres"})] * 3 + kinds[3:]), ())
        reader = BrandReader((), ("tirell",))
        try:
            set_brand_names(*reader.reading_names())
            self.assertIsNone(understand_product_query("tirell").concept_id)
            self.assertEqual(understand_product_query("tirell dress").concept_id, "dress")
            self.assertEqual(understand_product_query("wool sockss").concept_id, "socks")
        finally:
            set_brand_names((), ())
        self.assertIsNone(understand_product_query("smock").concept_id)
        # A choker had been the first of them, read as a cooker; it is a name since 30 December 2026.
        self.assertEqual(understand_product_query("choker").concept_id, "necklace")

    def test_a_word_spelt_right_is_no_slip_of_another(self) -> None:
        for query, kind in (("male shoes", "shoes"), ("bloom lamp", "lamp"), ("two tone bag", "bag"), ("kenneth cole bag", "bag"), ("ed hardy hat", "hat"), ("poppy toy", "toy")):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, kind)

    def test_makers_by_their_short_names(self) -> None:
        for typed, full in (
            ("ysl perfume", "yves saint laurent perfume"), ("YSL", "yves saint laurent"), ("jpg le male", "jean paul gaultier le male"), ("jpg", "jean paul gaultier"),
            ("le male", "jean paul gaultier le male"), ("jean paul gaultier le male", "jean paul gaultier le male"), ("le male perfume", "jean paul gaultier le male perfume"),
            ("d&g perfume", "dolce gabbana perfume"), ("D & G", "dolce gabbana"), ("ck perfume", "calvin klein perfume"), ("tnf jacket", "the north face jacket"),
            ("one million", "1 million perfume"), ("paco rabanne one million", "paco rabanne 1 million perfume"), ("one million perfume", "1 million perfume"),
            # A file's format, a perfume's own name and a word that only begins so stay.
            ("convert jpg to png", "convert jpg to png"), ("ck one", "ck one"), ("lady million", "lady million"), ("dg7", "dg7"), ("d & d dice", "d & d dice"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(makers_in_full(typed), full)
        rows = tuple((title, PERFUMES) for title in ("Yves Saint Laurent Libre Eau de Parfum 50ml", "Paco Rabanne 1 Million Eau de Toilette 50ml", "Paco Rabanne Lady Million Eau de Parfum 30ml", "Viktor & Rolf Flowerbomb Eau de Parfum 50ml"))
        for query, title in (("ysl perfume", rows[0][0]), ("one million perfume", rows[1][0]), ("flowerbomb", rows[3][0]), ("flowerbomb perfume", rows[3][0])):
            with self.subTest(query=query):
                self.assertEqual(self.asked(query, *rows), ({title}, ()))

    def test_big_is_large_to_a_shop(self) -> None:
        for query, kind in (("big sofa", "sofa"), ("big wall clock", "wall_clock"), ("big lights", "lamp")):
            reading = understand_product_query(query)
            self.assertEqual((reading.concept_id, reading.filters), (kind, ("large",)), query)
        self.assertEqual(understand_product_query("big max golf trolley").filters, ("big", "max"))


if __name__ == "__main__":
    unittest.main()
