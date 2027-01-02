"""A search whose words fit several kinds shows the largest one's products and asks which is meant, with a link to each of
the others; so does a search for a gift (`picwise_search.several_kinds`; 26 December 2026).

Until then "samsung galaxy", "rtx 5070" and "gifts for men" were answered with a sentence and no product.
Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import random
import re
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import understand_product_query  # noqa: E402
from picwise_providers.state import nearest_of_a_maker  # noqa: E402
from picwise_search import general_words, live_search_resolver, makers_elsewhere  # noqa: E402
from picwise_search.general_words import general_search  # noqa: E402
from picwise_search.live_search_resolver import LiveSearchResolution, resolve_live_search  # noqa: E402
from picwise_search.several_kinds import _is_offered, _left_out_no_word, asks_between, gift_searches, largest_kind_first, searches_of_kinds  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards, _ean13, _kettles, _text  # noqa: E402


def _row(number: int, title: str, kind: str, price: float) -> dict[str, str]:
    return {"pid": f"s{number}", "title": title, "type": kind, "price": f"{price:.2f}", "brand": title.split()[0],
            "ean": _ean13(f"52{number:010d}"), "shop": f"Fixture Store {number % 3}"}


_STOCK = [
    *(_row(i, f"Fixturon Force Zetta 5070 Model {i} Graphics Card 12GB", "Graphics Cards", 500 + 10 * i) for i in range(1, 7)),
    *(_row(10 + i, f"Testmark Raider {i} 16\" Laptop - Zetta 5070, 32GB RAM", "Laptops", 1500 + 10 * i) for i in range(1, 4)),
    *(_row(20 + i, f"Testmark Tower {i} Desktop PC Zetta 5070", "Desktop PCs", 1800 + 10 * i) for i in range(1, 3)),
    *(_row(30 + i, f"Fixturon Men's Chronograph Watch {i}", "Watches", 80 + 10 * i) for i in range(1, 6)),
    *(_row(40 + i, f"Testmark Men's Rope Bracelet {i}", "Bracelets", 15 + i) for i in range(1, 4)),
    *(_row(50 + i, f"Fixturon Heart Necklace for Women {i}", "Necklaces", 25 + i) for i in range(1, 4)),
]


def _choices(page: str) -> list[str]:
    nav = re.search(r'<nav class="pw-kind-choices".*?</nav>', page, re.S)
    return re.findall(r'<a class="pw-kind-choice" href="[^"]*">([^<]*)</a>', nav.group(0)) if nav else []


class SeveralKindsTests(_FeedMixin, unittest.TestCase):
    def setUp(self) -> None:
        self._serve(_STOCK)

    def test_the_largest_kind_s_products_and_the_others_to_choose(self) -> None:
        page = _call("/search", {"q": "zetta 5070"})
        cards = [_text(card) for card in _cards(page)]
        self.assertEqual(len(cards), 4)
        self.assertTrue(all("Graphics Card" in card for card in cards), cards)
        self.assertEqual(_choices(page), ["zetta 5070 graphics cards", "zetta 5070 laptops", "zetta 5070 desktop pcs"])
        heading = _text(re.search(r'<h1 class="pw-query-line">(.*?)</h1>', page, re.S).group(1))
        # What is shown is said: as what the search was read.
        self.assertIn("Results for: zetta 5070, cheapest first", heading)
        self.assertIn("Understood as: zetta 5070 graphics card", heading)
        self.assertNotIn("is not sure which product", _text(page))
        # "More" asks the same search, answered the same way.
        self.assertIn("/search?q=zetta%205070&amp;shown=8", page)

    def test_a_product_the_shops_have_none_of_is_not_a_kind_that_has_one_in_it(self) -> None:
        # On 26 December "usb c hub" was answered with a monitor that has a hub in it. The vocabulary knows a usb hub as
        # a product of its own; it knows no "zetta 5070".
        asked_between = resolve_live_search("nothing of this name")
        answers = {"zetta 5070 laptop": resolve_live_search("zetta 5070 laptop")}

        def one(text: str, **_kwargs: object) -> LiveSearchResolution:
            known = ("index_status_matched",) if text == "usb hub" else ("index_status_no_match",)
            between = replace(asked_between, provider_feed_ambiguous_product_families=("laptop", "network card"), reason_codes=known)
            return answers["zetta 5070 laptop"] if "laptop" in text else between

        with patch("picwise_search.live_search_resolver._resolve_one_search", side_effect=one):
            hub, model = resolve_live_search("usb hub"), resolve_live_search("zetta 5070")
        self.assertEqual((hub.provider_feed_selected_products, hub.provider_feed_ambiguous_product_families), ((), ()))
        self.assertEqual(model.understood_concept_name, "zetta 5070 laptop")

    def test_names_that_find_nothing_give_way_to_the_kinds_the_word_is_in(self) -> None:
        # "unicorn" asked between "denim unicorn" and "magical unicorn" on a page with nothing on it (the live site, 30 December 2026).
        nothing, laptop = resolve_live_search("nothing of this name"), resolve_live_search("zetta 5070 laptop")

        def one(text: str, **_kwargs: object) -> LiveSearchResolution:
            if text == "zetta 5070 laptop":
                return laptop
            asked = text == "zetta 5070"
            return replace(nothing, reason_codes=(), provider_feed_unmatched_query_terms=(),
                           provider_feed_ambiguous_product_families=("denim zetta 5070", "magical zetta 5070") if asked else (),
                           provider_feed_ambiguous_kinds=("laptop", "desktop pc") if asked else ())

        with patch("picwise_search.live_search_resolver._resolve_one_search", side_effect=one):
            found = resolve_live_search("zetta 5070")
        self.assertEqual(found.understood_concept_name, "zetta 5070 laptop")
        self.assertTrue(found.provider_feed_selected_products)

    def test_which_of_the_kinds_comes_first(self) -> None:
        # "Super mario" opened with one pair of shoes, a row for each of its seventy sizes, before twelve games.
        self._serve([
            *({**_row(110 + i, f"Meadow Quest Trainers - Blue - Size {36 + i}", "Trainers", 60), "brand": "Fixturon", "shop": "Fixture Store 1"} for i in range(9)),
            *({**_row(120 + i, f"Meadow Quest Watch {name}", "Watches", 40 + i), "brand": "Testmark"} for i, name in enumerate(("Ada", "Bo", "Cy", "Di", "Ed"))),
            *({**_row(130 + i, f"{maker} Laptop {i} - Zorvex Core Q5, 16GB RAM", "Laptops", 900 + i), "brand": maker} for i, maker in enumerate(("Testmark", "Sampleworks", "Fixturon", "Testmark"))),
            *({**_row(140 + i, f"Zorvex Core Q5 {n}00 Processor", "Processors", 200 + i), "brand": "Zorvex"} for i, n in enumerate((12, 13))),
            *({**_row(150 + i, f"Meadow Print Dress {name}", "Dresses", 30 + i), "brand": "Fixturon"} for i, name in enumerate(("Ada", "Bo", "Cy"))),
            *({**_row(160 + i, f"Meadow Print Mug {name}", "Mugs", 5 + i), "brand": "Testmark"} for i, name in enumerate(("Di", "Ed"))),
        ])
        found = resolve_live_search("meadow quest")
        self.assertEqual(found.kind_choices, ("meadow quest watches", "meadow quest trainers"))
        self.assertIn("Watch", str(found.provider_feed_selected_products[0].get("title")))
        # A processor is of the maker the search opens with, before the more laptops that have one.
        self.assertEqual(resolve_live_search("zorvex core q5").kind_choices, ("zorvex core q5 processors", "zorvex core q5 laptops"))
        # The rest keep the shops' order.
        self.assertEqual(resolve_live_search("meadow print").kind_choices, ("meadow print dresses", "meadow print mug"))

    def test_a_number_that_none_of_a_name_s_things_has_is_said_back(self) -> None:
        # "Super mario 3" was 456 hats, one of them Mario's and a few of them in packs of three (look 202, 31 December 2026).
        self._serve([
            *({**_row(110 + i, f"Zorvex Quest Watch {name}", "Watches", 40 + i), "brand": "Fixturon"} for i, name in enumerate(("Ada", "Bo", "Cy", "Di", "Ed"))),
            *({**_row(120 + i, f"Zorvex Quest Laptop {name}", "Laptops", 900 + i), "brand": "Testmark"} for i, name in enumerate(("Fay", "Gus", "Hal"))),
            {**_row(130, "Zorvex Quest Rope Bracelet", "Bracelets", 9), "brand": "Sampleworks"},
            *({**_row(140 + i, f"Meadow Bracelet {name}", "Bracelets", 10 + i), "brand": "Sampleworks"} for i, name in enumerate(("3 Pack", "Ivy", "Jet", "Kit", "Lou"))),
        ])
        with_it, without = resolve_live_search("zorvex quest 3"), resolve_live_search("zorvex quest")
        titles = [str(product.get("title")) for product in with_it.provider_feed_selected_products]
        self.assertTrue(titles and all("Zorvex Quest Watch" in title for title in titles), titles)
        self.assertEqual((with_it.provider_feed_unmatched_query_terms, without.provider_feed_unmatched_query_terms), (("3",), ()))
        self.assertEqual((with_it.display_query, with_it.kind_choices), ("zorvex quest 3", without.kind_choices))
        self.assertIn("zorvex quest laptops", with_it.kind_choices)
        page = _call("/search", {"q": "zorvex quest 3"})
        self.assertIn("PicWise could not match: 3", _text(page))
        # However the number is typed: with a sign on it, it stayed in the search that was to be without it, which asked itself again without end.
        for query in ("zorvex quest 3+", "zorvex quest 3!", "zorvex quest 3,", "zorvex quest (3)", "zorvex quest #3", '"zorvex quest 3"', "\u201czorvex quest 3\u201d"):
            with self.subTest(query=query):
                typed = resolve_live_search(query)
                self.assertEqual([product.get("title") for product in typed.provider_feed_selected_products][:1], titles[:1])
                self.assertEqual((typed.display_query, typed.kind_choices), (query, without.kind_choices))
        for query in ("zorvex quest-3", "zorvex quest 3/5", "zorvex quest 3 3", "zorvex quest 3 - 5 years", "zorvex 3+ quest 5!", "3+ zorvex quest", "3", "3+", "zorvex 3rd quest", '"', '""', '"3"', '3" zorvex quest 5"'):
            with self.subTest(query=query):
                self.assertIsNotNone(resolve_live_search(query))
        # Words in quotes are the words, and the page says them back as they were typed; the inches keep their mark.
        quoted = resolve_live_search('"zorvex quest"')
        self.assertEqual((quoted.raw_query, quoted.kind_choices, len(quoted.provider_feed_selected_products)), ('"zorvex quest"', without.kind_choices, len(without.provider_feed_selected_products)))
        for typed, read in (('"oak table"', "oak table"), ('24" x 36" frame', '24" x 36" frame'), ('55" tv', '55" tv'), ('"55" tv', '55 tv'), ('sofa "corner" grey', "sofa corner grey")):
            with self.subTest(typed=typed):
                self.assertEqual(live_search_resolver._IN_QUOTES_RE.sub(r"\1", typed), read)
        # The bracelets, of which one is of that name and another has the number, are none of the kinds offered for the two together.
        hats = resolve_live_search("zorvex quest 3 bracelet")
        self.assertTrue(hats.provider_feed_partially_matched_terms or hats.provider_feed_unmatched_query_terms)
        told = lambda total, *terms: SimpleNamespace(provider_feed_total_count=total, provider_feed_partially_matched_terms=terms)  # noqa: E731
        self.assertFalse(_left_out_no_word("super mario 3", told(456, ("super mario", 1), ("3", 2))))
        self.assertTrue(_left_out_no_word("golf vest", told(16, ("vest", 3))))
        # Of fleece is the kind's own name, not the search.
        self.assertTrue(_left_out_no_word("golf vest", told(16, ("fleece", 1))))
        self.assertTrue(_left_out_no_word("golf vest", told(16)))

    def test_whatever_is_typed_a_search_ends(self) -> None:
        # "Zorvex quest 3+" asked itself again without end: a search runs a few others at most, whatever stands in it.
        self._serve([
            *({**_row(110 + i, f"Zorvex Quest Watch {name}", "Watches", 40 + i), "brand": "Fixturon"} for i, name in enumerate(("Ada", "Bo", "Cy", "Di", "Ed"))),
            *({**_row(120 + i, f"Zorvex Quest Laptop {name}", "Laptops", 900 + i), "brand": "Testmark"} for i, name in enumerate(("Fay", "Gus", "Hal"))),
            *({**_row(140 + i, f"Meadow Bracelet {name}", "Bracelets", 10 + i), "brand": "Sampleworks"} for i, name in enumerate(("3 Pack", "Ivy", "Jet", "Kit", "Lou"))),
        ])
        words = ("zorvex", "quest", "zorvex quest", "meadow", "watch", "fixturon", "north face", "jacket", "size", "pack", "for", "of", "gift")
        numbers = ("3", "3+", "(3)", "#3", "3,", '"3"', "3-5", "x2", "2024!", "\u00bd", "\uff13", "3 3")
        signs = ("", "", "", "", "!", "&", "+", "-", '"', "'", "(", ")", "<b>", "%", "\u201c", "\u2019", "\\", "\u200b", "\U0001f600")
        pick = random.Random(31)
        with patch.object(live_search_resolver, "_resolve_one_search", side_effect=live_search_resolver._resolve_one_search) as asked:
            for _ in range(300):
                parts = [pick.choice(numbers if pick.random() < 0.35 else words) for _ in range(pick.randint(1, 5))]
                query = " ".join(pick.choice(signs) + part + pick.choice(signs) for part in parts)
                asked.reset_mock()
                with self.subTest(query=query):
                    self.assertIsNotNone(resolve_live_search(query))
                    self.assertLessEqual(asked.call_count, 12)

    def test_a_maker_the_shops_have_nothing_of_shows_the_thing_it_is_known_for(self) -> None:
        # "Casio" and "dyson" ended on "No products found", while "casio watch" showed the watches with the note of what was not matched.
        self._serve(_kettles())
        page = _call("/search", {"q": "russell hobbs"})
        cards = [_text(card) for card in _cards(page)]
        self.assertEqual(len(cards), 4)
        self.assertTrue(all("Kettle" in card for card in cards), cards)
        self.assertIn("PicWise could not match: russell hobbs", _text(page))
        self.assertIn("/search?q=russell%20hobbs&amp;shown=8", page)
        # A number of one that makes many machines says none of them; of one that makes jeans, the jeans.
        self.assertFalse(resolve_live_search("russell hobbs 20445").provider_feed_selected_products)
        for query, thing in (("levis 501", "jeans"), ("nokia 3310", "smartphone"), ("dyson v15", "vacuum cleaner"), ("dyson hd08", ""), ("casio f-91w", "watch"),
                             ("casio fx-83gtx", ""), ("smeg fab28", ""), ("toshiba 2tb", ""), ("concept 2", "rowing machine"), ("dyson airwrap", ""), ("501", "")):
            with self.subTest(query=query):
                self.assertEqual(makers_elsewhere.known_for(query), thing)
        # What is asked beside a thing of a maker's has to fit it: no other's charger is shown for it.
        for query in ("echo dot charger", "google nest wall mount", "google pixel case", "stanley cup lid"):
            with self.subTest(query=query):
                self.assertEqual(makers_elsewhere.maker_beside(query), ("", ""))
        # A maker the shops have, one whose thing they have none of, and a name with more beside it are answered as before.
        self.assertTrue(all("Fixturon" in _text(card) for card in _cards(_call("/search", {"q": "fixturon"}))))
        for query in ("dyson", "zorvex", "russell hobbs stand"):
            with self.subTest(query=query):
                self.assertFalse(resolve_live_search(query).provider_feed_selected_products)

    def test_a_maker_s_name_of_everyday_words_is_its_own_beside_a_thing(self) -> None:
        # "North face jacket" and "hugo boss t shirt" ended on "No products found": a "face" and a "boss" are words a jacket cannot explain.
        self._serve([*_kettles(), *_STOCK])
        for query, thing, said in (
            ("north face kettle", "Kettle", "north face"),
            ("Kettle by Ted Baker", "Kettle", "ted baker"),
            ("the north face mens watch", "Watch", "the north face"),
            ("hugo boss mens watch", "Watch", "hugo boss"),
            ("diesel mens watch", "Watch", "diesel"),
        ):
            with self.subTest(query=query):
                page = _call("/search", {"q": query})
                cards = [_text(card) for card in _cards(page)]
                self.assertEqual(len(cards), 4)
                self.assertTrue(all(thing in card for card in cards), cards)
                self.assertIn(f"PicWise could not match: {said}", _text(page))
        # A word of its own is no maker's before what is not worn, and a word that is no maker's is as unexplained as it was.
        for query in ("diesel kettle", "gap kettle", "face kettle", "island mens watch", "north face wardrobe"):
            with self.subTest(query=query):
                self.assertFalse(resolve_live_search(query).provider_feed_selected_products)

    def test_a_gift_set_of_a_house_that_has_none_is_its_perfume(self) -> None:
        # "Gucci gift set" ended on "No products found" beside sixteen of its perfumes and 172 gift sets of other houses (1 January 2027).
        self._serve([
            *({**_row(310 + i, f"Fixturon {name} Eau de Parfum {size}ml Spray", "Perfume", 40 + i), "brand": "Fixturon"} for i, (name, size) in enumerate((("Ada", 30), ("Bo", 50), ("Cy", 75), ("Di", 100)))),
            *({**_row(320 + i, f"Sampleworks {name} Gift Set 50ml EDT + 100ml Shower Gel", "Perfume Gift Sets", 30 + i), "brand": "Sampleworks"} for i, name in enumerate(("Ed", "Fay", "Gus"))),
            *_kettles(),
        ])
        for query, word in (("fixturon gift set", "Fixturon"), ("Fixturon Gift Sets", "Fixturon"), ("sampleworks gift set", "Sampleworks")):
            with self.subTest(query=query):
                found = resolve_live_search(query)
                titles = [str(product.get("title")) for product in found.provider_feed_selected_products]
                self.assertTrue(titles and all(word in title for title in titles), titles)
                self.assertEqual(found.display_query, query)
        self.assertIn("could not match: gift", _text(_call("/search", {"q": "fixturon gift set"})))
        # A perfume's own name is no house: "tea gift set" was answered with a Green Tea, "candy gift set" with a Candy.
        for query in ("zorvex gift set", "kettle gift set", "ada gift set", "bo gift sets"):
            with self.subTest(query=query):
                self.assertFalse(any("Eau de" in str(product.get("title")) for product in resolve_live_search(query).provider_feed_selected_products))

    def test_what_a_knife_is_called_by_names_no_other_thing(self) -> None:
        # "Snap off knife" and "retractable knife" are utility knives since this branch, and "snap on drill" had lost its 146 drills to it (look 206).
        self._serve(_kettles())
        for query, word in (("snap on kettle", "snap"), ("retractable kettle", "retractable")):
            with self.subTest(query=query):
                found = resolve_live_search(query)
                self.assertEqual((len(found.provider_feed_selected_products), found.provider_feed_unmatched_query_terms), (4, (word,)))

    def test_whose_name_is_in_a_search_and_what_is_asked_of_it(self) -> None:
        for search, found in (
            ("The North Face jacket", ("The North Face", "jacket")),
            ("dress by ted baker", ("ted baker", "dress")),
            ("Jack & Jones jeans", ("Jack & Jones", "jeans")),
            ("victorias secret perfume", ("victorias secret", "perfume")),
            ("diesel jeans", ("diesel", "jeans")),
            ("diesel heater", ("", "")),
            ("sea salt grinder", ("", "")),
            ("life jacket", ("", "")),
            ("casio watch", ("", "")),
            ("river island", ("", "")),
            ("", ("", "")),
        ):
            with self.subTest(search=search):
                self.assertEqual(makers_elsewhere.maker_beside(search), found)

    def test_a_maker_with_a_model_the_shops_do_not_have_shows_what_is_nearest_of_it(self) -> None:
        # "Dell xps" and "hankook kinergy 4s2" ended on an empty page with 40 and 90 of their makers' products in stock (30 December 2026).
        self._serve([*_STOCK, *(_row(60 + i, f"Meadow Rope Bracelet {i}", "Bracelets", 12 + i) for i in range(1, 4)),
                     *({**_row(65 + i, f"Laura Zorvex Bracelet {i}", "Bracelets", 12 + i), "brand": "Laura Zorvex"} for i in range(1, 4)),
                     *({**_row(70 + i, f"Quagmark Rope Bracelet {i}", "Bracelets", 12 + i), "brand": "Quagmark Golf"} for i in range(1, 4))])
        page = _call("/search", {"q": "fixturon xps"})
        cards = [_text(card) for card in _cards(page)]
        self.assertEqual(len(cards), 4)
        self.assertTrue(all("Fixturon" in card for card in cards), cards)
        self.assertIn("PicWise could not match: xps", _text(page))
        self.assertIn("/search?q=fixturon%20xps&amp;shown=8", page)
        self.assertEqual(nearest_of_a_maker("fixturon chronograph xps"), ("fixturon chronograph", ("fixturon",), ("xps",)))
        self.assertEqual(nearest_of_a_maker("fixturon jpx 923"), ("fixturon", ("fixturon",), ("jpx", "923")))
        # A search that some product says whole, that names no maker, or that is a phrase with a maker's name in it, is answered as before; and
        # so is one that asks for a thing of its own with a maker's name before it: "shark costume" is no vacuum cleaner. A person's first name
        # is no maker ("laura ashley" is not Laura Biagiotti); the beginning of another's name is.
        self.assertEqual(nearest_of_a_maker("quagmark xps"), ("quagmark", ("quagmark",), ("xps",)))
        for query in ("zorv xps", "fixturon chronograph", "fixturon", "fixturon ever after", "laura ashley", "union fixturon", "fixturon chronograph 3", "testmark 5070"):
            with self.subTest(query=query):
                self.assertIsNone(nearest_of_a_maker(query))
        for query in ("meadow flower", "fixturon costume"):
            with self.subTest(query=query):
                self.assertFalse(resolve_live_search(query).provider_feed_selected_products)

    def test_a_model_that_makes_the_kind_unsure_shows_the_maker_s_own_of_it(self) -> None:
        # "Nike blazer mid" ended on an empty page: a blazer is a jacket too, and no shop had that pair.
        self._serve([*_STOCK, *(_row(70 + i, f"Zorvex Runner 9{i} Trainers", "Trainers", 60 + i) for i in range(1, 5))])
        found = resolve_live_search("zorvex blazer mid trainers")
        self.assertEqual({str(card["title"]).split()[0] for card in found.provider_feed_selected_products}, {"Zorvex"})
        self.assertEqual(found.provider_feed_unmatched_query_terms, ("blazer", "mid"))

    def test_what_a_thing_is_printed_with_is_no_thing_of_its_own(self) -> None:
        # "Leopard print" and "acacia wood" ended on an empty page: Google's list of products has prints and wood.
        self._serve([
            *(_row(i, f"Fixturon Leopard Print Midi Dress {i}", "Dresses", 40 + i) for i in range(1, 5)),
            *(_row(10 + i, f"Testmark Leopard Print Scarf {i}", "Scarves", 15 + i) for i in range(1, 4)),
        ])
        found = resolve_live_search("leopard print")
        self.assertEqual(len(found.provider_feed_selected_products), 4)
        self.assertEqual(asks_between("acacia wood", ("table", "sideboard"), ()), ("table", "sideboard"))
        self.assertEqual(asks_between("wine rack", ("cabinet", "sideboard"), ()), ())

    def test_every_maker_s_thing_is_a_kind_and_no_maker_s_name_is_one(self) -> None:
        for name, thing in makers_elsewhere._THING_OF.items():
            with self.subTest(maker=name):
                self.assertTrue(understand_product_query(thing).understood)
                self.assertFalse(understand_product_query(name).exact)
        self.assertEqual((makers_elsewhere.known_for("Levi\u2019s"), makers_elsewhere.known_for("  Le  Creuset ")), ("jeans", "pan"))
        self.assertEqual((makers_elsewhere.known_for("ikea"), makers_elsewhere.known_for("casio watch"), makers_elsewhere.known_for("")), ("", "", ""))
        # A model's number says no other thing of the maker; a model's name may.
        self.assertEqual([makers_elsewhere.known_for(search) for search in ("Dyson V15", "levi's 501", "casio f91w", "concept 2", "dyson airwrap", "v15", "501")],
                         ["vacuum cleaner", "jeans", "watch", "rowing machine", "", "", ""])

    def test_a_thing_of_its_own_is_not_what_has_a_place_for_one(self) -> None:
        table = replace(resolve_live_search("zetta 5070 laptop"), provider_feed_total_count=1)
        many = replace(table, provider_feed_total_count=120)
        self.assertFalse(_is_offered("umbrella garden furniture", "umbrella", table))
        self.assertFalse(_is_offered("guitar video game", "guitar", table))
        self.assertTrue(_is_offered("pearl earrings", "pearl", many))
        for text, query in (("samsung galaxy tablet", "samsung galaxy"), ("dior bracelet", "dior"), ("christmas toy", "christmas")):
            with self.subTest(query=query):
                self.assertTrue(_is_offered(text, query, table))

    def test_what_the_page_asks_between_when_it_offers_none(self) -> None:
        self.assertEqual(asks_between("rack", ("grill rack", "storage rack"), ()), ("grill rack", "storage rack"))
        # A word no product has; a thing of its own.
        self.assertEqual(asks_between("roof box", ("ec box", "f box"), ("roof",)), ())
        self.assertEqual(asks_between("umbrella", ("garden furniture", "lamp"), ()), ())
        self.assertEqual(asks_between("samsung galaxy", ("tablet",), ()), ("tablet",))
        between = replace(resolve_live_search("nothing of this name"), provider_feed_ambiguous_product_families=("garden furniture", "lamp"),
                          reason_codes=(), provider_feed_unmatched_query_terms=())
        with patch("picwise_search.live_search_resolver._resolve_one_search", return_value=between):
            self.assertEqual(resolve_live_search("umbrella").provider_feed_ambiguous_product_families, ())

    def test_a_choice_s_search_is_answered(self) -> None:
        for choice, word in (("zetta 5070 laptop", "Laptop"), ("zetta 5070 desktop pc", "Desktop PC")):
            with self.subTest(choice=choice):
                cards = [_text(card) for card in _cards(_call("/search", {"q": choice}))]
                self.assertTrue(cards and all(word in card for card in cards), cards)

    def test_a_search_that_says_which_is_as_it_was(self) -> None:
        page = _call("/search", {"q": "zetta 5070 graphics card"})
        self.assertEqual(_choices(page), [])
        self.assertEqual(len(_cards(page)), 4)

    def test_a_gift_is_what_people_give(self) -> None:
        page = _call("/search", {"q": "gifts for men"})
        self.assertTrue(all("Men&#x27;s Chronograph Watch" in card or "Men's Chronograph Watch" in _text(card) for card in _cards(page)))
        self.assertEqual(_choices(page), ["mens watch", "mens bracelet"])
        self.assertIn("What kind of gifts for men?", _text(page))
        hers = _call("/search", {"q": "birthday gift for mum"})
        self.assertIn("Heart Necklace", _text(_cards(hers)[0]))

    def test_a_gift_at_a_price_keeps_it_in_its_choices(self) -> None:
        page = _call("/search", {"q": "gifts for him under £95"})
        self.assertEqual(_choices(page), ["mens watch under £95", "mens bracelet under £95"])

    def test_which_searches_ask_for_a_gift(self) -> None:
        for query in ("gifts for men", "christmas gifts for dad", "best gift ideas for him", "Father's Day present"):
            with self.subTest(query=query):
                self.assertIn("mens watch", gift_searches(query))
        for query in ("gift for her", "valentines gifts for my wife", "mother's day gifts"):
            with self.subTest(query=query):
                self.assertIn("necklace for women", gift_searches(query))
        self.assertEqual(gift_searches("gifts for kids")[0], "toys")
        self.assertEqual(gift_searches("secret santa gifts")[0], "perfume gift set")
        for query in ("golf gifts for men", "personalised gift for dad", "perfume gift set", "gift card", "watch", ""):
            with self.subTest(query=query):
                self.assertEqual(gift_searches(query), ())

    def test_a_kind_s_name_that_says_the_search_already(self) -> None:
        self.assertEqual(searches_of_kinds("switch", ("network switch", "kvm switch")), ("network switch", "kvm switch"))
        self.assertEqual(searches_of_kinds("samsung galaxy", ("smartphone", "tablet")), ("samsung galaxy smartphone", "samsung galaxy tablet"))
        # A shelf's path is no name, and one kind is one choice.
        self.assertEqual(
            searches_of_kinds("dior", ("bracelet", "bracelets", "home/tv &amp; audio/mounts", "shirts &amp; tops")),
            ("dior bracelet", "dior shirts & tops"),
        )

    def test_a_general_word_is_what_people_look_for_by_it(self) -> None:
        self._serve([
            *(_row(i, f"Fixturon Toaster {i} 2 Slice", "Toasters", 20 + i) for i in range(1, 6)),
            *(_row(20 + i, f"Testmark Kettle Model {i} 1.7L", "Kettles", 30 + i) for i in range(1, 8)),
        ])
        page = _call("/search", {"q": "Kitchen"})
        self.assertTrue(all("Kettle" in _text(card) for card in _cards(page)))
        self.assertEqual(_choices(page), ["kettle", "toaster"])
        # A place has no kinds: the question is another.
        self.assertIn("What are you looking for?", _text(page))
        self.assertIn("Understood as: kettle", _text(page))
        self.assertEqual(_choices(_call("/search", {"q": "kitchen appliances under £33"})), ["kettle under £33", "toaster under £33"])

    def test_a_general_word_the_shops_have_nothing_of_says_so(self) -> None:
        page = _text(_call("/search", {"q": "pet supplies"}))
        self.assertIn("No products found for \u201cpet supplies\u201d", page)
        self.assertNotIn("not sure which product", page)

    def test_what_a_word_offers_is_worked_out_once_for_each_catalogue(self) -> None:
        asked: list[str] = []

        def resolve(text: str) -> LiveSearchResolution:
            asked.append(text)
            return resolve_live_search("zetta 5070 laptop" if text != "bed" else "nothing of this name")

        def answer(catalogue: str | None) -> LiveSearchResolution:
            asked.clear()
            return largest_kind_first("home things", resolve, searches=("bed", "sofa", "lamp"), meant=True, catalogue=catalogue)

        first = answer("26 December")
        self.assertEqual((asked, first.kind_choices), (["bed", "sofa", "lamp"], ("sofa", "lamp")))
        again = answer("26 December")
        self.assertEqual((asked, again.kind_choices, again.understood_concept_name), (["sofa"], ("sofa", "lamp"), "sofa"))
        self.assertEqual(again.provider_feed_selected_products, first.provider_feed_selected_products)
        answer("27 December")
        self.assertEqual(asked, ["bed", "sofa", "lamp"])
        answer(None)
        self.assertEqual(asked, ["bed", "sofa", "lamp"])

    def test_an_answer_by_another_name_carries_its_own_kinds_links(self) -> None:
        # "Office table" showed the desks and, under them, "Browse tables: dining tables, coffee tables"; "router tool" the network's.
        self._serve([
            {**_row(330, "Fixturon White Office Desk 120cm", "Desks", 90), "category": "Furniture > Office Furniture > Desks"}, {**_row(331, "Fixturon Oak Dining Table", "Dining Tables", 190), "category": "Furniture > Tables"}, *_kettles(),
        ])
        found = resolve_live_search("office table")
        self.assertEqual(([product.get("title") for product in found.provider_feed_selected_products], found.understood_concept_id), (["Fixturon White Office Desk 120cm"], "desk"))
        self.assertEqual(resolve_live_search("dining table").understood_concept_id, "table")

    def test_another_name_of_a_general_word_finds_what_is_kept(self) -> None:
        asked: list[str] = []

        def resolve(text: str) -> LiveSearchResolution:
            asked.append(text)
            return resolve_live_search("zetta 5070 laptop")

        for name in ("indoor things", "household things"):
            asked.clear()
            answer = largest_kind_first(name, resolve, searches=("sofa", "lamp"), meant=True, catalogue="28 December")
            self.assertEqual((answer.raw_query, answer.kind_choices), (name, ("sofa", "lamp")))
        self.assertEqual(asked, ["sofa"])

    def test_the_general_words_are_kept_ready_once_for_each_catalogue(self) -> None:
        asked: list[str] = []
        when = ["27 December"]
        with patch.dict(live_search_resolver._READY, {"when": None}), patch.object(
            live_search_resolver, "loaded_prepared_at", side_effect=lambda: when[0]
        ), patch.object(live_search_resolver, "resolve_live_search", side_effect=lambda words, **_more: asked.append(words)):
            count = live_search_resolver.keep_general_words_ready(pause=0)
            self.assertEqual(count, len(asked))
            for words in ("furniture", "clothes", "gift for her"):
                self.assertIn(words, asked)
            self.assertEqual(live_search_resolver.keep_general_words_ready(pause=0), 0)
            when[0] = "28 December"
            self.assertEqual(live_search_resolver.keep_general_words_ready(pause=0), count)
            when[0] = None
            self.assertEqual(live_search_resolver.keep_general_words_ready(pause=0), 0)
        for words in general_words.one_name_of_each():
            self.assertIsNotNone(general_search(words), words)

    def test_only_a_whole_search_is_a_general_word(self) -> None:
        for query in ("furniture", "Clothes", "men's clothes", "home & garden", "living  room", "storage", "home security", "PC parts", "gym clothes",
                      "coats & jackets", "women's activewear", "golf clothes", "kitchen storage"):
            with self.subTest(query=query):
                self.assertIsNotNone(general_search(query))
        for query in ("garden chair", "office chair", "leather furniture", "tools 2000", "tv", "", "mens", "storage box", "adidas sportswear", "shoe storage"):
            with self.subTest(query=query):
                self.assertIsNone(general_search(query))

    def test_a_phone_is_first_a_smartphone_and_a_mobile_phone_the_basic_one(self) -> None:
        for query in ("phone", "phones", "Phone"):
            self.assertEqual(general_search(query).searches[:2], ("smartphone", "mobile phone"))
        for query in ("mobile phone", "phone case", "doro phone"):
            self.assertIsNone(general_search(query), query)


if __name__ == "__main__":
    unittest.main()
