"""The categories' pages, open to Google (owner, 2026-12-25, 15:50: «βγάλε live σελίδες των
κατηγοριών ... η σελίδες είναι η υποδομή στο google φτιάξε με τα κριτήρια της google»;
docs/PICWISE_GOOGLE_PAGES_SPEC.md; `picwise_surface.category_pages`, `category_facts`, `category_view`).

Pinned here, through the deployed entry point:

- the tree: a page with no name, a slug already taken or no page above it is left out; a page of a
  batch not open is nowhere, neither served, linked nor in the sitemap;
- a page answers its own search: the same four cards in the same order, the same count, the
  Recommended in its place; every product in the list, cheapest first, 24 a page;
- what Google reads: one address with its slash, in small letters, page 1 without its number, each a
  301; a title and a description of the page's own figures; the path as `BreadcrumbList` and no data of
  a product; page 2 `noindex` with its own address, linked by plain links; a page number the list
  does not have, and a slug of no page, 404;
- a page with fewer than `KEEP_PRODUCTS` tonight, or with none, answers but says `noindex` and leaves the
  sitemap and the site's links;
- every link to a shop is `sponsored nofollow`, through `/out/`; nothing reads as a price comparison,
  nothing says "best";
- under each title of the list the two or three facts its shop's title says, and nothing it does not say;
  what the products cost by the fact they are chosen by, where most titles say it, and by their maker;
- a page of mattresses or of beds says each British size in feet and centimetres, linked to its own page, and a size's own
  page what the size is;
- a page of tyres says what the loads and speeds its own tyres carry mean, by the trade's own table; two shops of
  one company are said to be one company's, and not counted as two;
- the site's own tree (`data/category_pages.json`): every page's search is read as a kind, no two pages ask
  the same, no page's name says what only a visitor can judge.

Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import html
import io
import json
import re
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from api.index import app as wsgi_app  # noqa: E402
from picwise_nlu.concept_understanding import understand_product_query  # noqa: E402
from picwise_providers.price_history import AS_NOW, SAME, PriceNote, PriceRun  # noqa: E402
from picwise_surface import category_facts, category_pages, category_view, home_store, page_guides, seo  # noqa: E402
from picwise_surface.bed_sizes import said_of  # noqa: E402
from picwise_surface.category_pages import CategoryPage, tree_from  # noqa: E402
from picwise_surface.page_guides import GUIDES, guide_led_to, guide_of  # noqa: E402
from picwise_surface.page_styles import _PAGE_STYLES  # noqa: E402
from picwise_surface.price_notes import PRICE_NOTE_STYLES  # noqa: E402
from picwise_surface.title_facts import facts_of_title, groups_by_fact  # noqa: E402
from picwise_surface.tyre_marks import load_of, marks_of  # noqa: E402
from test_picwise_prepared_catalogue import _PreparedMixin  # noqa: E402
from test_picwise_price_first import _ean  # noqa: E402

_ORIGIN = "https://picwise.subby.cloud"
_SHOPS = ("Fixture Lamp House", "Fixture Lights Direct", "Fixture Home Store")
_TREE = {
    "open": 1,
    "pages": [
        {"slug": "lighting", "name": "Lighting", "query": "lamp", "say": "lights and lamps", "mass": True, "department": "lighting"},
        {"slug": "wall-lights", "name": "Wall lights", "query": "wall light", "under": "lighting", "by": "type"},
        {"slug": "table-lamps", "name": "Table lamps", "query": "table lamp", "under": "lighting", "by": "type"},
        {"slug": "brass-wall-lights", "name": "Brass wall lights", "query": "brass wall light", "under": "wall-lights", "by": "material"},
        {"slug": "chrome-wall-lights", "name": "Chrome wall lights", "query": "chrome wall light", "under": "wall-lights", "by": "material"},
        {"slug": "rattan-wall-lights", "name": "Rattan wall lights", "query": "rattan wall light", "under": "wall-lights", "by": "material"},
        {"slug": "black-wall-lights", "name": "Black wall lights", "query": "black wall light", "under": "wall-lights", "by": "colour", "batch": 2},
        {"slug": "furniture", "name": "Furniture", "department": "furniture"},
        {"slug": "kettles-page", "name": "Kettles", "query": "kettle", "under": "furniture", "by": "type"},
    ],
}


def _lamp(pid: str, title: str, price: float, shop: str, kind: str = "Wall Lights") -> list[str]:
    return [
        pid, title, title.split()[0], kind, "Home & Garden > Lighting",
        f"https://fixture.example.invalid/out/{pid}", f"https://fixture.example.invalid/img/{pid}.jpg",
        f"{price:.2f}", "GBP", "1", shop, "A fixture of the tests.", "local_test_fixture",
        _ean(500000060000 + int(re.sub(r"\D", "", pid))), "", "", f"https://fixture.example.invalid/thumb/{pid}.jpg", "3.95",
    ]


def _rows() -> list[list[str]]:
    rows = [
        _lamp(f"w{number}", f"Fixturon {name} Wall Light {number}", 20.0 + 3 * number, _SHOPS[number % 3])
        for number, name in enumerate(["Brass"] * 12 + ["Chrome"] * 3 + ["Black"] * 15 + ["Glass"] * 10, start=1)
    ]
    rows += [
        _lamp(f"t{number}", f"Testline Ceramic Table Lamp {number}", 30.0 + number, _SHOPS[number % 2], "Table Lamps")
        for number in range(101, 111)
    ]
    return rows


def _call(path: str, query: str = "", method: str = "GET") -> tuple[str, dict[str, str], str]:
    seen: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        seen["status"], seen["headers"] = status, dict(headers)

    body = b"".join(
        wsgi_app(
            {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "wsgi.input": io.BytesIO(b""),
             "wsgi.url_scheme": "https", "HTTP_HOST": "backup.example.invalid"},
            start_response,
        )
    ).decode("utf-8")
    return str(seen["status"]), seen["headers"], body  # type: ignore[return-value]


def _markup(page: str) -> str:
    page = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)
    return re.sub(r"<style\b.*?</style>", "", page, flags=re.S)


def _text(page: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", _markup(page).split("<body", 1)[1])).split())


def _links(page: str) -> list[str]:
    return [html.unescape(href) for href in re.findall(r'<a\b[^>]*\bhref="([^"]*)"', _markup(page))]


def _canonical(page: str) -> list[str]:
    return re.findall(r'<link rel="canonical" href="([^"]*)">', page)


def _card_titles(page: str) -> list[str]:
    return [html.unescape(title) for title in re.findall(r'<h2\b[^>]*class="pw-card-title">(.*?)</h2>', page, flags=re.S)]


class TreeTests(unittest.TestCase):
    def test_a_page_that_cannot_stand_is_left_out_with_all_under_it(self) -> None:
        tree = tree_from({
            "open": 2,
            "pages": [
                {"slug": "lamps", "name": "Lamps", "query": "lamp"},
                {"slug": "lamps", "name": "Lamps again", "query": "lamp"},
                {"slug": "no-name", "query": "lamp"},
                {"slug": "nowhere", "name": "Nowhere", "query": "lamp", "under": "missing"},
                {"slug": "deeper", "name": "Deeper", "query": "lamp", "under": "nowhere"},
                {"slug": "desk-lamps", "name": "Desk lamps", "query": "desk lamp", "under": "lamps", "batch": 2},
                "not a page",
            ],
        })
        self.assertEqual(list(tree.pages), ["lamps", "desk-lamps"])
        self.assertEqual(tree.children, {"lamps": ("desk-lamps",)})
        self.assertEqual(tree.pages["lamps"].name, "Lamps")
        self.assertEqual(tree_from(None).pages, {})
        self.assertEqual(tree_from({"open": "x", "pages": []}).open, 0)

    def test_a_page_is_never_open_before_the_one_it_is_reached_from(self) -> None:
        tree = tree_from({
            "open": 1,
            "pages": [
                {"slug": "lamps", "name": "Lamps", "query": "lamp", "batch": 2},
                {"slug": "desk-lamps", "name": "Desk lamps", "query": "desk lamp", "under": "lamps", "batch": 1},
            ],
        })
        self.assertEqual(tree.pages["desk-lamps"].batch, 2)
        self.assertFalse(category_pages.is_open(tree.pages["desk-lamps"], tree))

    def test_a_name_inside_a_sentence(self) -> None:
        for name, said in (("Brass wall lights", "brass wall lights"), ("LED ceiling lights", "LED ceiling lights"),
                           ("TV stands", "TV stands"), ("Tiffany table lamps", "Tiffany table lamps"),
                           ("2 seater sofas", "2 seater sofas")):
            self.assertEqual(category_pages.in_a_sentence(name), said)

    def test_a_missing_or_broken_file_leaves_the_site_without_the_pages(self) -> None:
        with mock.patch.dict("os.environ", {category_pages.TREE_ENV: "/no/such/file.json"}):
            self.assertEqual(category_pages.category_tree().pages, {})
            self.assertIsNone(category_pages.page_href_of("lamp"))
            self.assertEqual(_call("/uk/lighting/")[0], "404 Not Found")


class PriceRangeTests(unittest.TestCase):
    def test_the_ranges_have_round_edges_and_hold_every_product(self) -> None:
        prices = sorted([12.0, 14.5, 19.99, 22.0, 24.0, 31.0, 39.0, 45.0, 58.0, 72.0, 99.0, 140.0, 260.0])
        ranges = category_facts.price_ranges(prices)
        self.assertEqual(sum(item.count for item in ranges), len(prices))
        self.assertIsNone(ranges[0].low)
        self.assertIsNone(ranges[-1].high)
        for before, after in zip(ranges, ranges[1:]):
            self.assertEqual(before.high, after.low)
            self.assertIn(before.high, category_facts._EDGES)

    def test_too_few_or_all_at_one_price_have_none(self) -> None:
        self.assertEqual(category_facts.price_ranges([10.0] * 7), ())
        self.assertEqual(category_facts.price_ranges([10.0] * 40), ())


class _TreeMixin(_PreparedMixin):
    def setUp(self) -> None:
        super().setUp()
        category_pages.set_tree_for_tests(tree_from(_TREE))
        self.addCleanup(category_pages.set_tree_for_tests, None)
        category_pages.reset_counts_for_tests()
        self.addCleanup(category_pages.reset_counts_for_tests)
        category_facts.set_facts_for_tests(None)
        self.addCleanup(category_facts.set_facts_for_tests, None)
        home_store.set_home_store_on_for_tests(True)
        self.addCleanup(home_store.set_home_store_on_for_tests, None)
        self._write_feed(_rows())


class PageTests(_TreeMixin, unittest.TestCase):
    def test_it_answers_with_its_own_search(self) -> None:
        status, headers, page = _call("/uk/wall-lights/")
        self.assertEqual(status, "200 OK")
        search = _call("/search", "q=wall%20light")[2]
        self.assertEqual(_card_titles(page), _card_titles(search)[:4])
        self.assertEqual(len(_card_titles(page)), 4)
        self.assertEqual(page.count("pw-rec-badge"), search.count("pw-rec-badge"))
        text = _text(page)
        self.assertIn("40 wall lights listed in stock by 3 UK shops, from £23.00 to £140.00.", text)
        self.assertIn("4 of 40", text)
        self.assertIn("All 40 wall lights, cheapest first", text)
        # Of the kind alone: no table lamp in it.
        self.assertNotIn("Table Lamp", _markup(page).split("pw-gp-crumbs", 1)[1].split("More lighting")[0])

    def test_a_name_that_begins_with_a_number_does_not_follow_a_count(self) -> None:
        # "190 205/55 R16 tyres", read by eye on 26/12/2026 before the tyres' sizes were opened.
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                _TREE["pages"][0],
                {"slug": "2-light-wall-lights", "name": "2 light wall lights", "query": "wall light", "under": "lighting", "by": "type"},
            ],
        }))
        page = _call("/uk/2-light-wall-lights/")[2]
        text = _text(page)
        self.assertIn("40 listed in stock by 3 UK shops, from £23.00 to £140.00.", text)
        self.assertIn("2 light wall lights: all 40, cheapest first", text)
        self.assertNotIn("40 2 light", html.unescape(page))
        description = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', page).group(1))
        self.assertTrue(description.startswith("2 light wall lights: 40 listed in stock by 3 UK shops, from £23.00 to £140.00."))

    def test_the_facts_under_the_titles_and_what_each_memory_costs(self) -> None:
        rows = [
            _lamp(f"p{index}", f'Fixturon Book {index} 14" Laptop - Core i5, {memory}GB RAM, 512GB SSD', 200 + 10 * index + 20 * memory,
                  _SHOPS[index % 3], "Laptops")
            for index, memory in enumerate([8] * 5 + [16] * 6, start=1)
        ]
        for row in rows:
            row[4] = "Electronics > Computers > Laptops"
        self._write_feed(rows)
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "computers", "name": "Computers", "department": "computers"},
                {"slug": "laptops", "name": "Laptops", "query": "laptop", "under": "computers", "by": "type"},
                {"slug": "16gb-laptops", "name": "16GB laptops", "query": "16gb ram laptop", "under": "laptops", "by": "memory"},
            ],
        }))
        page = _call("/uk/laptops/")[2]
        self.assertIn('<span class="pw-gp-spec">14-inch screen · 8GB memory · 512GB SSD</span>', page)
        self.assertEqual(page.count('<span class="pw-gp-spec">'), 11)
        text = _text(page)
        self.assertIn("What laptops cost by memory", text)
        self.assertIn("Memory In stock From Middle price", text)
        # Five of 8GB from £370 to £410, six of 16GB from £580 to £630.
        self.assertIn("8GB 5 £370.00 £390", text)
        self.assertIn("16GB laptops 6 £580.00 £605", text)
        # The link says its page's whole name, the part the table does not show to a screen reader and to Google.
        self.assertIn('<td><a href="/uk/16gb-laptops/">16GB<span class="pw-ph-sr"> laptops</span></a></td>', page)
        # Its one page by memory is linked there: not listed again under a heading of its own.
        self.assertNotIn("Laptops by memory", text)
        self.assertIn("<td>8GB</td>", page)
        # All of one memory: nothing to tell apart.
        self.assertNotIn("cost by memory", _text(_call("/uk/16gb-laptops/")[2]))

    def test_what_the_products_cost_by_their_maker(self) -> None:
        rows = []
        for index, maker in enumerate(["Fixturon"] * 6 + ["TESTMARK"] * 5 + ["Samplex"] * 4 + ["Rarely"] * 2, start=1):
            rows.append(_lamp(f"m{index}", f"{maker} Opal Wall Light {index}", 20.0 + index, _SHOPS[index % 3]))
        self._write_feed(rows)
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "lighting", "name": "Lighting", "query": "lamp", "say": "lights and lamps", "mass": True, "department": "lighting"},
                {"slug": "wall-lights", "name": "Wall lights", "query": "wall light", "under": "lighting", "by": "type"},
                {"slug": "samplex-wall-lights", "name": "Samplex wall lights", "query": "samplex wall light", "under": "wall-lights", "by": "brand"},
            ],
        }))
        page = _call("/uk/wall-lights/")[2]
        text = _text(page)
        self.assertIn("What wall lights cost by maker Maker In stock From Middle price", text)
        # The lowest price to the penny, as its shop asks it; the middle one, £23.50, to the nearest pound.
        self.assertIn("Fixturon 6 £21.00 £24", text)
        self.assertIn("Testmark 5 £27.00 £29", text)
        self.assertIn("Samplex wall lights 4 £32.00 £34", text)
        self.assertIn('<td><a href="/uk/samplex-wall-lights/">Samplex<span class="pw-ph-sr"> wall lights</span></a></td>', page)
        # Two products say nothing of what a maker costs.
        self.assertNotIn("Rarely 2", text)
        # One maker's own page tells no makers apart.
        self.assertNotIn("cost by maker", _text(_call("/uk/samplex-wall-lights/")[2]))

    def test_a_makers_name_as_it_writes_itself(self) -> None:
        for written, shown in (
            ("HANKOOK", "Hankook"), ("BF Goodrich", "BFGoodrich"), ("Benq", "BenQ"), ("DELL", "Dell"), ("TP-LINK", "TP-Link"),
            ("TELTONIKA NETWORKS", "Teltonika Networks"), ("ADATA", "ADATA"), ("MSI", "MSI"), ("iiyama", "iiyama"), ("be quiet!", "be quiet!"),
            ("Geepas | For you. For life.", "Geepas"), ("POLY", "Poly"), ("Samsung UK", "Samsung"), ("GROOV-E", "groov-e"), ("CHERRY", "Cherry"),
        ):
            self.assertEqual(category_facts.maker_name(written), shown)

    def test_a_label_of_one_shop_alone_is_no_maker(self) -> None:
        # A shop with one label for all it sells ("Perfume Shop S" on 1,486 scents) says no maker; another shop's do.
        makers = [(maker, "Fixture Scents", 20.0 + number) for maker in ("Aa", "Bb", "Cc", "Dd") for number in range(6)]
        own = [("Scent House S", "Scent House", 5.0 + number) for number in range(9)]
        found = category_facts.makers_of(makers + own)
        self.assertEqual([group.name for group in found], ["Aa", "Bb", "Cc", "Dd"])
        # What a shop writes for want of a maker is none either, however many makers it has beside it.
        found = category_facts.makers_of(makers + [("Perfume Shop S", "Fixture Scents", 11.0)] * 9)
        self.assertEqual([group.name for group in found], ["Aa", "Bb", "Cc", "Dd"])
        # The same label at a second shop is a maker's.
        found = category_facts.makers_of(makers + own + [("Scent House S", "Fixture Scents", 9.0)])
        self.assertEqual(found[0].name, "Scent House S")

    def test_no_makers_among_furnitures_ranges(self) -> None:
        self._write_feed([
            _lamp(f"s{index}", f"{maker} Sofa {index}", 200.0 + index, _SHOPS[index % 3], "Sofas")
            for index, maker in enumerate(["Denver"] * 5 + ["Nebraska"] * 5 + ["Naples"] * 5, start=1)
        ])
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "furniture", "name": "Furniture", "department": "furniture"},
                {"slug": "sofas", "name": "Sofas", "query": "sofa", "under": "furniture", "by": "type"},
            ],
        }))
        text = _text(_call("/uk/sofas/")[2])
        self.assertIn("15 sofas listed in stock", text)
        self.assertNotIn("cost by maker", text)

    def test_a_shops_own_name_is_no_maker(self) -> None:
        rows = [("Fixture Lamp House", "Fixture Lamp House", 10.0 + number) for number in range(20)]
        rows += [(maker, "Fixture Lights Direct", 10.0 + number) for maker in ("Aa", "Bb", "Cc") for number in range(5)]
        self.assertEqual(category_facts.makers_of(rows), ())
        found = category_facts.makers_of(rows[12:])
        self.assertEqual([(group.name, group.count, group.low, group.middle) for group in found],
                         [("Aa", 5, 10.0, 12.0), ("Bb", 5, 10.0, 12.0), ("Cc", 5, 10.0, 12.0)])

    def test_a_page_of_tyres_says_what_their_marks_mean_and_whose_the_shops_are(self) -> None:
        marks = ["91V", "91H", "94W XL", "94V XL", "91V"] * 3
        rows = [
            _lamp(f"y{index}", f"Fixturon Road {index} ( 205/55 R16 {mark} )", 50.0 + index, ("Tyres UK", "Tirendo UK")[index % 2], "Car Tyres")
            for index, mark in enumerate(marks, start=1)
        ]
        for row in rows:
            row[4] = "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Wheel Systems > Motor Vehicle Tyres"
        self._write_feed(rows)
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [{"slug": "tyres", "name": "Tyres", "query": "tyres", "say": "car tyres", "department": "car-tyres"}],
        }))
        page = _call("/uk/tyres/")[2]
        text = _text(page)
        self.assertIn("What the marks on these tyres mean", text)
        # The example is the mark most of its tyres carry whole.
        self.assertIn("such as 91V: the most weight each tyre may carry, and the highest speed it is made for", text)
        self.assertIn("Load Up to, each tyre Tyres here 91 615 kg 9 94 670 kg 6", text)
        self.assertIn("Speed Up to Tyres here H 130 mph 3 V 149 mph 9 W 168 mph 3", text)
        # Two names, one company: said under the table, and not counted as two shops to compare.
        self.assertIn("These shops belong to one company, Delticom.", text)
        self.assertNotIn("2 UK shops", page)
        self.assertIn("<title>Tyres: 15 in stock from £51.00 — PicWise</title>", page)
        self.assertIn("15 car tyres listed in stock, from £51.00 to £65.00.", text)

    def test_the_sizes_of_mattresses_in_feet_and_centimetres(self) -> None:
        sizes = [("3ft Single", "90 x 190", 6), ("4ft6 Double", "135 x 190", 5), ("5ft King Size", "150 x 200", 4), ("European Double", "140 x 200", 4)]
        rows, number = [], 0
        for name, centimetres, many in sizes:
            for _ in range(many):
                number += 1
                # Two titles in three say the size by its name alone, as the shops' own do: no table of what each size costs.
                said = f"{name} ({centimetres} cm)" if number % 3 == 0 else name
                rows.append(_lamp(f"m{number}", f"Fixturon Mattress {number} - {said}", 60.0 + number, _SHOPS[number % 2], "Mattresses"))
                rows[-1][4] = "Home & Garden > Beds & Mattresses > Mattresses"
        self._write_feed(rows)
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "mattresses", "name": "Mattresses", "query": "mattress", "department": "furniture"},
                {"slug": "single-mattresses", "name": "Single (3ft) mattresses", "query": "single mattress", "under": "mattresses", "by": "size"},
                {"slug": "double-mattresses", "name": "Double (4ft6) mattresses", "query": "double mattress", "under": "mattresses", "by": "size"},
                {"slug": "king-size-mattresses", "name": "King size (5ft) mattresses", "query": "king size mattress", "under": "mattresses", "by": "size"},
                {"slug": "european-double-mattresses", "name": "European double mattresses (140 x 200 cm)", "query": "european double mattress", "under": "mattresses", "by": "size"},
                {"slug": "king-size-beds", "name": "King size (5ft) beds", "query": "king size bed", "under": "mattresses", "by": "type"},
            ],
        }))
        # A size's own page says what the size is; the European one that it is no British size.
        king = _text(_call("/uk/king-size-mattresses/")[2])
        self.assertIn("A king size mattress is 150 \u00d7 200 cm (5ft \u00d7 6ft 6in).", king)
        self.assertNotIn("UK mattress sizes", king)
        self.assertIn("A European double mattress is 140 \u00d7 200 cm, not a British size.", _text(_call("/uk/european-double-mattresses/")[2]))
        category_facts.set_facts_for_tests([category_facts.facts_of(category_pages.open_page(f"{size}-mattresses")) for size in ("king-size", "european-double")])
        page = _call("/uk/mattresses/")[2]
        text = _text(page)
        self.assertIn("UK mattress sizes in feet and centimetres Size Width \u00d7 length In stock Small single, 2ft 6in 75 \u00d7 190 cm Single, 3ft mattresses 90 \u00d7 190 cm", text)
        self.assertIn("King size, 5ft mattresses 150 \u00d7 200 cm 4 from \u00a372.00 Super king, 6ft 180 \u00d7 200 cm European double mattresses 140 \u00d7 200 cm 4 from \u00a376.00", text)
        self.assertIn("A European mattress does not fit a British frame of the same name.", text)
        # Every size is linked from the table once more than from the row of links at the top, and not in a list by size as well.
        self.assertNotIn("Mattresses by size", text)
        self.assertEqual(_links(page).count("/uk/king-size-mattresses/"), 2)

    def test_the_mattress_each_bed_takes(self) -> None:
        self.assertEqual(said_of("Super king size (6ft) beds"), "A super king bed takes a mattress of 180 \u00d7 200 cm (6ft \u00d7 6ft 6in).")
        self.assertEqual(said_of("Small double (4ft) mattresses"), "A small double mattress is 120 \u00d7 190 cm (4ft \u00d7 6ft 3in).")
        # A page that names no size, a size no bed has, and a size of something else: nothing.
        for name in ("Mattresses", "Double memory foam mattresses", "Curtains (7ft) mattresses", "Wardrobes (6ft)", "European mattresses (200 x 200 cm)"):
            self.assertEqual(said_of(name), "", name)

    def test_shops_of_one_company_among_others(self) -> None:
        shops = ("Starlight Beds", "The Sleep People", "Extreme Comfort", "Fixture Home Store")
        rows = [_lamp(f"b{index}", f"Fixturon Mattress {index}", 50.0 + index, shops[index % 4], "Mattresses") for index in range(1, 21)]
        for row in rows:
            row[4] = "Home & Garden > Beds & Mattresses > Mattresses"
        self._write_feed(rows)
        category_pages.set_tree_for_tests(tree_from({
            "open": 1, "pages": [{"slug": "mattresses", "name": "Mattresses", "query": "mattress", "department": "furniture"}],
        }))
        page = _call("/uk/mattresses/")[2]
        text = _text(page)
        # Four shops, two companies: said in the line at the top and under the shops' table, and the title counts no shops.
        self.assertIn("20 mattresses listed in stock by 4 UK shops of 2 companies, from \u00a351.00 to \u00a370.00.", text)
        self.assertIn("Extreme Comfort, Starlight Beds and The Sleep People belong to one company, The Sleep People.", text)
        self.assertIn("<title>Mattresses, cheapest first: 20 from \u00a351.00 \u2014 PicWise</title>", page)

    def test_one_shop_is_said_by_its_name(self) -> None:
        # The computers' pages once GamingKit was left out (27/12/2026): no table of shops to say whose they are.
        self._write_feed([_lamp(f"l{index}", f"Fixturon Wall Light {index}", 20.0 + index, "Fixture Home Store") for index in range(1, 13)])
        page = _call("/uk/wall-lights/")[2]
        self.assertIn("12 wall lights listed in stock by one UK shop, Fixture Home Store, from £21.00 to £32.00.", _text(page))
        self.assertIn("<title>Wall lights, cheapest first: 12 from £21.00 — PicWise</title>", page)
        self.assertNotIn("Where to buy wall lights", _text(page))

    def test_the_trades_table_of_loads(self) -> None:
        self.assertEqual([load_of(index) for index in (61, 62, 75, 91, 94, 100, 113, 126, 127)],
                         [None, 265, 387, 615, 670, 800, 1150, 1700, None])
        # A van's pair: the first is the tyre alone. A mark in no table, or on one tyre only, is not told.
        loads, speeds, example = marks_of(["A ( 215/65 R16C 109/107T )", "B ( 215/65 R16C 109/107T )", "C ( 215/65 R16 98H )", "D 120/70 ZR17 (58W)"])
        self.assertEqual([(mark.mark, mark.most, mark.count) for mark in loads], [("109", "1,030 kg", 2)])
        self.assertEqual([(mark.mark, mark.most, mark.count) for mark in speeds], [("T", "118 mph", 2)])
        self.assertEqual(example, "109T")

    def test_what_it_says_of_itself_to_google(self) -> None:
        _status, headers, page = _call("/uk/wall-lights/")
        self.assertIn("<title>Wall lights, cheapest first: 40 at 3 UK shops — PicWise</title>", page)
        self.assertEqual(_canonical(page), [f"{_ORIGIN}/uk/wall-lights/"])
        # Open to Google, its products' pictures at their full size beside the result.
        self.assertEqual(re.findall(r'<meta name="robots" content="([^"]*)">', page), ["max-image-preview:large"])
        self.assertNotIn("X-Robots-Tag", headers)
        description = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', page).group(1))
        self.assertTrue(description.startswith("40 wall lights listed in stock by 3 UK shops, from £23.00 to £140.00."))
        self.assertEqual(page.count("<h1"), 1)
        self.assertIn('<h1 class="pw-hs-h1">Wall lights</h1>', page)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.S)
        self.assertEqual(len(blocks), 1)
        data = json.loads(blocks[0])
        self.assertEqual(data["@type"], "BreadcrumbList")
        self.assertEqual(
            [(item["position"], item["name"], item["item"]) for item in data["itemListElement"]],
            [(1, "Home", f"{_ORIGIN}/"), (2, "Lighting", f"{_ORIGIN}/uk/lighting/"), (3, "Wall lights", f"{_ORIGIN}/uk/wall-lights/")],
        )
        # A visitor's browser keeps it for minutes, never a night.
        self.assertRegex(headers["Cache-Control"], r"max-age=\d{2,3}\b")

    def test_one_address(self) -> None:
        for path, query, to in (
            ("/uk/wall-lights", "", "/uk/wall-lights/"),
            ("/uk/Wall-Lights/", "", "/uk/wall-lights/"),
            ("/uk/wall-lights/", "page=1", "/uk/wall-lights/"),
            ("/uk/wall-lights", "page=2", "/uk/wall-lights/?page=2"),
            ("/uk/", "", "/"),
            ("/department/lighting", "", "/uk/lighting/"),
        ):
            status, headers, _body = _call(path, query)
            self.assertEqual((status, headers.get("Location")), ("301 Moved Permanently", to), path)
        for path, query in (("/uk/no-such-page/", ""), ("/uk/wall-lights/", "page=9"), ("/uk/wall-lights/", "page=x"),
                            ("/uk/wall-lights/brass/", ""), ("/uk/wall-lights/", "page=0")):
            self.assertEqual(_call(path, query)[0], "404 Not Found", (path, query))
        status, _headers, body = _call("/uk/wall-lights/", method="HEAD")
        self.assertEqual((status, body), ("200 OK", ""))

    def test_every_product_by_plain_links_page_after_page(self) -> None:
        first, second = _call("/uk/wall-lights/")[2], _call("/uk/wall-lights/", "page=2")[2]
        prices = []
        for page, count in ((first, 24), (second, 16)):
            block = _markup(page).split('id="all"', 1)[1].split("</section>", 1)[0]
            found = [float(price) for price in re.findall(r"<b>£([\d.]+)</b>", block)]
            self.assertEqual(len(found), count)
            prices += found
        self.assertEqual(prices, sorted(prices))
        self.assertIn("/uk/wall-lights/?page=2#all", _links(first))
        self.assertIn("/uk/wall-lights/#all", _links(second))
        # The second page is no page for Google: its own address, `noindex`, and its links followed.
        self.assertEqual(re.findall(r'<meta name="robots" content="([^"]*)">', second), ["noindex"])
        self.assertEqual(_canonical(second), [f"{_ORIGIN}/uk/wall-lights/?page=2"])
        self.assertIn("<h1 class=\"pw-hs-h1\">Wall lights, page 2</h1>", second)
        self.assertEqual(_card_titles(second), [])

    def test_its_parts_and_the_pages_beside_it(self) -> None:
        page = _call("/uk/wall-lights/")[2]
        # The first request counts its own; the parts are linked until they are known to have too few.
        links = _links(page)
        for href in ("/uk/lighting/", "/uk/brass-wall-lights/", "/uk/chrome-wall-lights/", "/uk/table-lamps/"):
            self.assertIn(href, links)
        self.assertIn("Wall lights by material", _text(page))
        self.assertNotIn("/uk/black-wall-lights/", links)
        category_facts.facts_of(category_pages.open_page("chrome-wall-lights"))
        category_facts.facts_of(category_pages.open_page("rattan-wall-lights"))
        links = _links(_call("/uk/wall-lights/")[2])
        self.assertIn("/uk/brass-wall-lights/", links)
        self.assertNotIn("/uk/chrome-wall-lights/", links)
        self.assertNotIn("/uk/rattan-wall-lights/", links)

    def test_a_batch_not_open_is_nowhere(self) -> None:
        self.assertEqual(_call("/uk/black-wall-lights/")[0], "404 Not Found")
        self.assertIsNone(category_pages.page_href_of("black wall light"))
        self.assertNotIn("/uk/black-wall-lights/", _call("/sitemap.xml")[2])
        opened = tree_from({**_TREE, "open": 2})
        category_pages.set_tree_for_tests(opened)
        self.assertEqual(_call("/uk/black-wall-lights/")[0], "200 OK")
        self.assertIn(f"<loc>{_ORIGIN}/uk/black-wall-lights/</loc>", _call("/sitemap.xml")[2])

    def test_few_products_stay_out_of_google_until_they_are_back(self) -> None:
        status, _headers, page = _call("/uk/chrome-wall-lights/")
        self.assertEqual(status, "200 OK")
        self.assertIn('<meta name="robots" content="noindex">', page)
        self.assertIn("3 chrome wall lights listed in stock by 3 UK shops", _text(page))
        status, _headers, page = _call("/uk/rattan-wall-lights/")
        self.assertEqual(status, "200 OK")
        self.assertIn('<meta name="robots" content="noindex">', page)
        # None says rattan: the search shows every wall light and says so, the page none of them.
        self.assertIn("No shop on PicWise lists rattan wall lights as in stock tonight.", _text(page))
        self.assertEqual(_card_titles(page), [])
        listed = _call("/sitemap.xml")[2]
        self.assertIn(f"<loc>{_ORIGIN}/uk/brass-wall-lights/</loc>", listed)
        self.assertNotIn("chrome-wall-lights", listed)
        self.assertNotIn("rattan-wall-lights", listed)
        self.assertIsNone(category_pages.page_href_of("chrome wall light"))

    def test_the_links_to_the_shops_and_the_words(self) -> None:
        page = _call("/uk/wall-lights/")[2]
        anchors = re.findall(r"<a\b[^>]*>", _markup(page))
        to_shops = [anchor for anchor in anchors if "/out/" in anchor]
        self.assertGreaterEqual(len(to_shops), 28)
        for anchor in to_shops:
            rel = re.search(r'rel="([^"]*)"', anchor).group(1).split()
            self.assertIn("nofollow", rel)
            self.assertIn("sponsored", rel)
        for href in _links(page):
            self.assertTrue(href.startswith(("/", "#")), href)
        text = _text(page).lower()
        self.assertNotRegex(text, r"compar|\bbest\b|\bcheapest in\b")
        for words in ("How much do wall lights cost?", "Where to buy wall lights", "How PicWise puts this page together",
                      "No shop can pay for a place here.", "PicWise earns a commission from some shops"):
            self.assertIn(words, _text(page))

    def test_a_joke_in_coarse_words_is_in_the_search_and_on_no_page(self) -> None:
        rows = _rows() + [
            _lamp("j901", "Fixturon Brass Wall Light Sh*t Happens", 9.0, _SHOPS[0]),
            _lamp("j902", "Fixturon Brass Wall Light Santa Sack", 9.5, "Bad Shirt Club"),
        ]
        self._write_feed(rows)
        page = _call("/uk/brass-wall-lights/")[2]
        self.assertIn("12 brass wall lights", _text(page))
        for joke in ("Sh*t", "Santa Sack", "Bad Shirt Club"):
            self.assertNotIn(joke, _text(page))
        # Its places and its Recommended are those of what it shows; the search finds all fourteen.
        self.assertIn("Cheapest of 12", _text(page))
        found = _text(_call("/search", "q=brass+wall+light&shown=16")[2])
        self.assertIn("of 14", found)

    def test_what_a_shopper_has_to_know_first(self) -> None:
        """A guide stands on its own page alone, once, on the first page of its list, with who says so."""
        page = _call("/uk/table-lamps/")[2]
        guide = guide_of("table-lamps")
        self.assertEqual(_markup(page).count('id="pw-gp-guide"'), 1)
        for words in (guide.heading, "60 W 800 lumens", f"{guide.then} From the Energy Saving Trust, read on 26 December 2026."):
            self.assertIn(words, _text(page))
        # The page under it says none of its words again: it leads to them.
        under = _markup(_call("/uk/brass-wall-lights/")[2])
        self.assertNotIn('id="pw-gp-guide"', under)
        self.assertEqual(under.count("#pw-gp-guide"), 1)
        # A table of words reads from the left, one of figures from the right.
        self.assertNotIn("pw-gp-words", _markup(page))
        self.assertIn('class="pw-gp-table pw-gp-guide pw-gp-words"', _markup(_call("/uk/wall-lights/")[2]))
        self.assertNotIn("pw-gp-guide", _markup(_call("/uk/wall-lights/", "page=2")[2]))

    def test_a_page_without_a_guide_leads_to_the_one_above_it(self) -> None:
        category_pages.set_tree_for_tests(None)
        draw = lambda slug: category_view._guide_html(category_pages.open_page(slug))  # noqa: E731
        said = draw("black-pendant-lights")
        self.assertEqual(re.findall(r'href="([^"]+)"', said), ["/uk/pendant-lights/#pw-gp-guide"])
        self.assertIn("Before you buy", said)
        self.assertIn("How high to hang a pendant light", said)
        # Two steps up: the page above it has none of its own.
        self.assertIn("/uk/sofas/#pw-gp-guide", draw("grey-3-seater-sofas"))
        self.assertIn('id="pw-gp-guide"', draw("pendant-lights"))
        self.assertNotIn("Before you buy", draw("pendant-lights"))
        # None above it has one.
        self.assertEqual(draw("vacuum-cleaners"), "")

    def test_an_answer_that_left_out_a_word_of_the_search_is_not_the_pages(self) -> None:
        facts = category_facts.work_out_page(category_pages.open_page("rattan-wall-lights"))
        self.assertEqual(facts.count, 0)
        self.assertIsNone(facts.first)

    def test_a_departments_page(self) -> None:
        status, _headers, page = _call("/uk/furniture/")
        self.assertEqual(status, "200 OK")
        self.assertIn("<title>Furniture from UK shops — PicWise</title>", page)
        self.assertIn("/uk/kettles-page/", _links(page))
        self.assertIn('aria-current="page"', page)
        self.assertEqual(_canonical(page), [f"{_ORIGIN}/uk/furniture/"])
        self.assertIn("One kind from UK shops, listed as in stock and updated every night.", _text(page))

    def test_a_departments_kinds_with_parts_first_and_the_rest_in_one_list(self) -> None:
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "lights-and-more", "name": "Lights", "department": "lighting"},
                {"slug": "table-lamps", "name": "Table lamps", "query": "table lamp", "under": "lights-and-more"},
                {"slug": "wall-lights", "name": "Wall lights", "query": "wall light", "under": "lights-and-more"},
                {"slug": "brass-wall-lights", "name": "Brass wall lights", "query": "brass wall light", "under": "wall-lights"},
            ],
        }))
        page = _call("/uk/lights-and-more/")[2]
        self.assertEqual(page.count('class="pw-gp-kind"'), 1)
        body = _markup(page).split("pw-gp-head", 1)[1]
        self.assertLess(body.index("See all wall lights"), body.index("More in Lights"))
        self.assertGreater(body.index('href="/uk/table-lamps/"'), body.index("More in Lights"))
        self.assertNotIn("See all table lamps", body)

    def test_a_department_most_of_whose_kinds_have_no_parts_lists_them_all_first(self) -> None:
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "lights-and-more", "name": "Lights", "department": "lighting"},
                {"slug": "wall-lights", "name": "Wall lights", "query": "wall light", "under": "lights-and-more"},
                {"slug": "brass-wall-lights", "name": "Brass wall lights", "query": "brass wall light", "under": "wall-lights"},
                {"slug": "table-lamps", "name": "Table lamps", "query": "table lamp", "under": "lights-and-more"},
                {"slug": "ceramic-table-lamps", "name": "Ceramic lamps", "query": "ceramic table lamp", "under": "lights-and-more"},
            ],
        }))
        body = _markup(_call("/uk/lights-and-more/")[2]).split("pw-gp-head", 1)[1]
        listed = body[body.index("All kinds in Lights"):body.index("See all wall lights")]
        for slug in ("wall-lights", "table-lamps", "ceramic-table-lamps"):
            self.assertIn(f'href="/uk/{slug}/"', listed)

    def test_a_hub_inside_a_department_keeps_its_own_order(self) -> None:
        # Golf inside the sports: the clubs first, however many more hats there are.
        category_pages.set_tree_for_tests(tree_from({
            "open": 1,
            "pages": [
                {"slug": "lights-and-more", "name": "Lights", "department": "lighting"},
                {"slug": "lamps-to-carry", "name": "Lamps to carry", "under": "lights-and-more", "by": "type"},
                {"slug": "table-lamps", "name": "Table lamps", "query": "table lamp", "under": "lamps-to-carry"},
                {"slug": "wall-lights", "name": "Wall lights", "query": "wall light", "under": "lamps-to-carry"},
            ],
        }))
        for slug in ("table-lamps", "wall-lights"):
            _call(f"/uk/{slug}/")
        self.assertGreater(category_pages.known_count("wall-lights"), category_pages.known_count("table-lamps"))
        status, _headers, page = _call("/uk/lamps-to-carry/")
        self.assertEqual(status, "200 OK")
        self.assertIn("<title>Lamps to carry: table lamps and wall lights from UK shops — PicWise</title>", page)
        self.assertEqual(_canonical(page), [f"{_ORIGIN}/uk/lamps-to-carry/"])
        body = _markup(page).split("pw-gp-head", 1)[1]
        listed = body[body.index("All kinds in lamps to carry"):]
        self.assertLess(listed.index('href="/uk/table-lamps/"'), listed.index('href="/uk/wall-lights/"'))
        description = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', page).group(1))
        self.assertIn("table lamps, wall lights and more", description)
        # The department above it leads to it, its kinds beside it.
        self.assertIn("/uk/lamps-to-carry/", _links(_call("/uk/lights-and-more/")[2]))

    def test_the_site_leads_to_the_open_pages(self) -> None:
        self.assertEqual(category_pages.page_href_of("Lamp"), "/uk/lighting/")
        self.assertEqual(category_pages.department_href_of("lighting"), "/uk/lighting/")
        self.assertIsNone(category_pages.department_href_of("tools"))
        links = _links(_call("/")[2])
        self.assertIn("/uk/lighting/", links)
        self.assertNotIn("/department/lighting", links)


def _light(colour: str) -> float:
    parts = [int(colour[place:place + 2], 16) / 255 for place in (1, 3, 5)]
    red, green, blue = (part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(words: str, behind: str) -> float:
    low, high = sorted((_light(words), _light(behind)))
    return (high + 0.05) / (low + 0.05)


class BesideTests(unittest.TestCase):
    """What a page leads to beside its own parts: its neighbours in the tree, not the same largest twelve under every page
    of a department (31 December 2026: 137 of 899 pages had no link but their parent's or one more)."""

    _SIZES = [f"{inch} inch tyres" for inch in range(13, 23)]
    _MAKERS = ["Avon", "Barum", "Cooper", "Dunlop", "Falken", "General", "Hankook", "Kumho"]

    def setUp(self) -> None:
        def page(name: str, under: str = "", by: str = "type", **more: object) -> dict[str, object]:
            slug = name.lower().replace(" ", "-")
            return {"slug": slug, "name": name, "query": slug.replace("-", " "), "under": under, "by": by, **more}

        category_pages.set_tree_for_tests(tree_from({"open": 1, "pages": [
            {"slug": "tyres", "name": "Tyres", "department": "tyres"},
            page("Winter tyres", "tyres"),
            *(page(name, "tyres", "size") for name in self._SIZES),
            *(page(f"{maker} tyres", "tyres", "brand") for maker in self._MAKERS),
            {"slug": "lighting", "name": "Lighting", "department": "lighting"},
            page("Wall lights", "lighting"), page("Table lamps", "lighting"), page("Floor lamps", "lighting"),
            page("Desk lamps", "lighting"), page("Spotlights", "lighting"),
            page("Black wall lights", "wall-lights", "colour"), page("White wall lights", "wall-lights", "colour"),
            page("Black table lamps", "table-lamps", "colour"), page("LED wall lights", "wall-lights"),
            page("LED table lamps", "table-lamps"), page("Black floor lamps", "floor-lamps", "colour", batch=2),
        ]}))
        self.addCleanup(category_pages.set_tree_for_tests, None)
        category_pages.reset_counts_for_tests()
        self.addCleanup(category_pages.reset_counts_for_tests)

    def _blocks(self, slug: str) -> dict[str, list[str]]:
        page = category_pages.open_page(slug)
        blocks = category_view._beside_html(page).split("</section>")[:-1]
        return {
            html.unescape(re.search(r"<h2[^>]*>(.*?)</h2>", block).group(1)): re.findall(r'<li><a href="/uk/([^"]+)/">', block)
            for block in blocks
        }

    def test_the_nearest_of_its_own_heading_come_first(self) -> None:
        shown = self._blocks("16-inch-tyres")["More tyres"]
        self.assertEqual(shown[:7], ["tyres", "13-inch-tyres", "14-inch-tyres", "15-inch-tyres", "17-inch-tyres", "18-inch-tyres", "19-inch-tyres"])
        # Then the rest of the sizes and, up to twelve, the other headings.
        self.assertEqual(shown[7:10], ["20-inch-tyres", "21-inch-tyres", "22-inch-tyres"])
        self.assertEqual(len(shown), 1 + category_view.BESIDE)

    def test_the_largest_fill_the_places_left(self) -> None:
        for number, slug in enumerate(category_pages.category_tree().pages, start=5):
            category_pages.note_count(slug, number, "tonight")
        category_pages.note_count("hankook-tyres", 900, "tonight")
        category_pages.note_count("kumho-tyres", 800, "tonight")
        shown = self._blocks("avon-tyres")["More tyres"]
        self.assertEqual(shown[:7], ["tyres", "barum-tyres", "cooper-tyres", "dunlop-tyres", "falken-tyres", "general-tyres", "hankook-tyres"])
        self.assertEqual(shown[7], "kumho-tyres")

    def test_every_page_is_led_to_by_several_of_those_beside_it(self) -> None:
        led: dict[str, int] = {}
        for page in category_pages.open_pages():
            if page.under == "tyres":
                for slug in self._blocks(page.slug)["More tyres"]:
                    led[slug] = led.get(slug, 0) + 1
        for page in category_pages.open_pages():
            if page.under == "tyres":
                self.assertGreaterEqual(led.get(page.slug, 0), 3, page.slug)

    def test_a_page_leads_to_those_that_say_the_same_of_another_kind(self) -> None:
        blocks = self._blocks("black-wall-lights")
        self.assertEqual(blocks["More wall lights"], ["wall-lights", "white-wall-lights", "led-wall-lights"])
        # Black floor lamps wait for their batch.
        self.assertEqual(blocks["More black lighting"], ["black-table-lamps"])
        # "More LED lighting" would do, "more with drawers furniture" not: a colour and a material alone are said so.
        self.assertEqual(self._blocks("led-wall-lights")["More like this"], ["led-table-lamps"])
        self.assertNotIn("More like this", self._blocks("white-wall-lights"))

    def test_where_few_stand_beside_it_those_beside_the_page_above(self) -> None:
        blocks = self._blocks("black-table-lamps")
        self.assertEqual(list(blocks), ["More table lamps", "More black lighting", "More lighting"])
        self.assertEqual(blocks["More lighting"], ["lighting", "wall-lights", "floor-lamps", "desk-lamps", "spotlights"])

    def test_one_with_too_few_products_is_not_led_to(self) -> None:
        category_pages.note_count("black-table-lamps", 2, "tonight")
        category_pages.note_count("15-inch-tyres", 1, "tonight")
        self.assertNotIn("More black lighting", self._blocks("black-wall-lights"))
        self.assertNotIn("15-inch-tyres", self._blocks("16-inch-tyres")["More tyres"])


class TwoFactsTests(unittest.TestCase):
    """A page of two facts stands under one of its two pages and is a part of the other too (31 December 2026)."""

    def setUp(self) -> None:
        def page(slug: str, under: str, by: str = "type", **more: object) -> dict[str, object]:
            name = slug.replace("-", " ").replace("led", "LED")
            return {"slug": slug, "name": name[:1].upper() + name[1:], "query": slug.replace("-", " "), "under": under, "by": by, **more}

        category_pages.set_tree_for_tests(tree_from({"open": 1, "pages": [
            {"slug": "lighting", "name": "Lighting", "department": "lighting"},
            page("wall-lights", "lighting"),
            page("outdoor-wall-lights", "wall-lights"), page("led-wall-lights", "wall-lights"),
            page("glass-wall-lights", "wall-lights", "material"), page("black-wall-lights", "wall-lights", "colour"),
            page("black-outdoor-wall-lights", "outdoor-wall-lights", "colour"),
            page("led-outdoor-wall-lights", "outdoor-wall-lights"),
            page("black-glass-wall-lights", "glass-wall-lights", "colour"),
            page("black-led-wall-lights", "led-wall-lights", "colour", batch=2),
            {"slug": "furniture", "name": "Furniture", "department": "furniture"},
            page("mattresses", "furniture"),
            page("memory-foam-mattresses", "mattresses", "material"), page("double-mattresses", "mattresses", "size"),
            page("double-memory-foam-mattresses", "double-mattresses", "material"),
        ]}))
        self.addCleanup(category_pages.set_tree_for_tests, None)
        category_pages.reset_counts_for_tests()
        self.addCleanup(category_pages.reset_counts_for_tests)

    def _parts(self, slug: str) -> list[tuple[str, str]]:
        return [(part.slug, part.by) for part in category_pages.open_parts(category_pages.open_page(slug))]

    def test_it_is_a_part_of_both(self) -> None:
        self.assertEqual(self._parts("outdoor-wall-lights"), [("black-outdoor-wall-lights", "colour"), ("led-outdoor-wall-lights", "type")])
        # Black LED wall lights wait for their batch.
        self.assertEqual(self._parts("black-wall-lights"), [("black-outdoor-wall-lights", "type"), ("black-glass-wall-lights", "material")])
        self.assertEqual(self._parts("led-wall-lights"), [("led-outdoor-wall-lights", "type")])
        self.assertEqual(self._parts("black-outdoor-wall-lights"), [])
        # Its own address, its path and its place in the lists are as they were.
        page = category_pages.open_page("black-outdoor-wall-lights")
        self.assertEqual((page.under, page.by), ("outdoor-wall-lights", "colour"))
        self.assertEqual([one.slug for one in category_pages.path_to(page)], ["lighting", "wall-lights", "outdoor-wall-lights", "black-outdoor-wall-lights"])

    def test_the_other_page_lists_it_under_the_heading_it_has_there(self) -> None:
        page = category_pages.open_page("black-wall-lights")
        drawn = category_view._parts_html(page, list(category_pages.open_parts(page)))
        self.assertEqual(re.findall(r"<h2[^>]*>(.*?)</h2>", drawn), ["Black wall lights by type", "Black wall lights by material"])
        self.assertEqual(re.findall(r'href="([^"]+)"', drawn), ["/uk/black-outdoor-wall-lights/", "/uk/black-glass-wall-lights/"])

    def test_the_table_of_what_each_size_costs_leads_to_it(self) -> None:
        page = category_pages.open_page("memory-foam-mattresses")
        self.assertEqual(category_view._part_of_group(page, "Double, 135 x 190 cm").slug, "double-memory-foam-mattresses")
        self.assertIsNone(category_view._part_of_group(page, "King size"))
        self.assertIsNone(category_view._part_of_group(category_pages.open_page("double-mattresses"), "Double"))

    def test_it_leads_back_to_both(self) -> None:
        drawn = category_view._beside_html(category_pages.open_page("black-outdoor-wall-lights"))
        block = drawn.split("More black wall lights</h2>", 1)[1].split("</section>", 1)[0]
        self.assertEqual(re.findall(r'href="([^"]+)"', block), ["/uk/black-wall-lights/", "/uk/black-glass-wall-lights/"])
        self.assertIn('More outdoor wall lights</h2><ul class="pw-gp-links"><li><a href="/uk/outdoor-wall-lights/">', drawn)


class ReadableTests(unittest.TestCase):
    """Google's own test of `/uk/winter-tyres/` (26/12/2026) gave 97 of 100 for reading: the grey of "The shop
    gives no description of this product." was 3.5 to 1 on its white card and the green of "Price down" 4.49 on
    its pale green, where small words need 4.5. A shade darker, on the search's page and on these."""

    def test_the_small_words_stand_out_from_what_is_behind_them(self) -> None:
        behind = re.search(r"\.pw-ph-down \.pw-ph-chip\{color:#[0-9a-f]{6};background:(#[0-9a-f]{6});\}", PRICE_NOTE_STYLES)
        cream = re.search(r"--hs-cream:(#[0-9a-f]{6})", home_store.HOME_STORE_STYLES)
        self.assertIsNotNone(behind)
        self.assertIsNotNone(cream)
        names = dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{3,6})", home_store.HOME_STORE_STYLES + _PAGE_STYLES))
        for part, background, sheet in (
            (".pw-card-note", "#ffffff", _PAGE_STYLES),
            (".pw-card-shop", "#ffffff", _PAGE_STYLES),
            (".pw-card-description", "#ffffff", _PAGE_STYLES),
            (".pw-stock-listed", "#ffffff", _PAGE_STYLES),
            (".pw-reference-disclaimer", cream.group(1), _PAGE_STYLES),
            (".pw-demo-note", cream.group(1), _PAGE_STYLES),
            (".pw-ph-same .pw-ph-pop", "#ffffff", PRICE_NOTE_STYLES),
            (".pw-ph-down .pw-ph-chip", behind.group(1), PRICE_NOTE_STYLES),
            (".pw-ph-down .pw-ph-pop", "#ffffff", PRICE_NOTE_STYLES),
            (".pw-gp-fall", "#ffffff", category_view.CATEGORY_STYLES),
            (".pw-gp-spec", "#ffffff", category_view.CATEGORY_STYLES),
            (".pw-gp .pw-counter", cream.group(1), category_view.CATEGORY_STYLES),
            (".pw-gp-note", cream.group(1), category_view.CATEGORY_STYLES),
        ):
            with self.subTest(part):
                colours = [
                    colour
                    for parts, colour in re.findall(r"([^{}]+)\{[^{}]*?(?<![\w-])color:([^;}]+)", sheet)
                    if part in (each.strip() for each in parts.split(","))
                ]
                self.assertTrue(colours)
                for colour in colours:
                    named = re.fullmatch(r"var\((--[\w-]+)(?:,[^)]*)?\)", colour)
                    self.assertGreaterEqual(_contrast(names[named.group(1)] if named else colour, background), 4.5)


class FactsUnderATitleTests(unittest.TestCase):
    """What tells one product of a page's list from the next, from its shop's own title (`title_facts`)."""

    def test_the_facts_of_real_titles(self) -> None:
        for kind, title, facts in (
            ("laptop", 'Fixturon 255 G10 15.6" Full HD Laptop - AMD Ryzen 5 7530U, 16GB RAM, 512GB SSD, Windows 11 Home',
             ("15.6-inch screen", "16GB memory", "512GB SSD")),
            ("laptop", 'Fixturon Book 16 G7 Intel Core Ultra 5 125U Laptop 40.6 cm (16") WUXGA 16 GB DDR5-SDRAM 1 TB SSD Wi-Fi 6E',
             ("16-inch screen", "16GB memory", "1TB SSD")),
            ("laptop", "Testmark Aspire Go 15 Intel Core 3 N355 8GB 512GB SSD 15.6 Inch Windows 11 Home Laptop",
             ("15.6-inch screen", "8GB memory", "512GB SSD")),
            ("tablet", "Testmark Tab A9+ 11 inch 128GB 8GB RAM WiFi Graphite", ("11-inch screen", "128GB storage", "8GB memory")),
            ("monitor", 'Testmark 23.8" Full HD 144Hz Gaming Monitor (24B36X)', ("23.8-inch screen", "Full HD", "144Hz")),
            ("television", 'Testmark 55" QE55S90F 4K OLED Smart TV', ("55-inch screen", "4K", "OLED")),
            ("ram_memory", "Testmark memory module 16 GB 1 x 16 GB DDR4 260-pin SO-DIMM", ("16GB", "DDR4", "for laptops")),
            ("storage_drive", 'Testmark Blue 3.5-Inch PC HDD internal hard drive 4 TB 5400 RPM 128 MB 3.5" Serial ATA', ("4TB", "SATA")),
            ("tyres", "Testmark Pilot Sport 4S ( 255/30 ZR19 (91Y) XL EV Suitable, with rim protection (MFS) )",
             ("255/30 R19", "load and speed 91Y")),
            ("tyres", "Testmark S1 Evo Z ( 295/40 ZR19 108Y XL 4PR ND0, with rim protection (MFS) SBL DOT2022 )", ("295/40 R19", "load and speed 108Y", "made in 2022")),
            ("mattress", 'Fixturon 7" Deep Hybrid Memory Foam & Spring Mattress. White - 5ft King Size Mattress (150cm by 200cm)',
             ("150 x 200 cm", "7 inches deep", "Hybrid")),
            ("mattress", '8" Deep Cool Touch Medium Firm All-foam Mattress - King (150cm by 200cm)', ("150 x 200 cm", "8 inches deep", "Medium firm")),
            ("mattress", "Fixturon Bamboo Mattress - King (200 x 150cm) / Firm", ("150 x 200 cm", "Firm")),
            ("mattress", "Fixturon | Memory Foam Mattress with a luxurious Soft Cool cover - 3ft Single (90cm x 190cm)", ("90 x 190 cm", "Memory foam")),
            ("eau_de_parfum", "Testmark Bloom Eau de Parfum 30ml Spray", ("30 ml",)),
            # Tools, golf and games, as their shops write them.
            ("drill", "Fixturon DHP482 18v LXT Cordless Combi Drill", ("18V",)),
            ("drill", "Fixturon CP108VDD 10.8v Cordless Combi Drill", ("10.8V",)),
            ("drill", "Fixturon TC-ID 650 E Hammer Drill", ()),
            ("angle_grinder", "Testmark T18S/AG115 18v Cordless Brushless Angle Grinder 115mm", ("115mm disc", "18V")),
            ("circular_saw", "Testmark CS1200 Circular Saw 165mm", ("165mm blade",)),
            ("impact_wrench", 'Fixturon 18v Cordless 1/2" Drive Impact Wrench', ("1/2-inch drive", "18V")),
            ("socket_set", 'Testmark 42 Piece 3/8" and 1/2" Drive Impact Socket Bit Set', ("42 pieces", "3/8 and 1/2-inch drive")),
            ("socket_set", "Testmark 7 Piece Combination Drive Torx Socket Set", ("7 pieces",)),
            ("welder", "Testmark 160Amp MMA Inverter Welder", ("160 amps",)),
            ("air_compressor", "Testmark Oil Free Air Compressor 6 Litre", ("6 litres",)),
            ("golf_driver", "Fixturon Elyte Golf Driver - Hand:Left-Loft:10.5*-Flex:Regular-Shaft:Testmark Black", ("10.5\u00b0 loft", "Regular flex", "Left-handed")),
            ("fairway_wood", "Fixturon HALO Women's Golf Hy-Wood - Loft:3+Wood 17*-Flex:Ladies", ("3+ wood, 17\u00b0", "Ladies flex")),
            ("golf_hybrid", "Fixturon CLK Golf Hybrid - Hand:Right-Loft:4Hybrid 22*-Flex:Stiff", ("4 hybrid, 22\u00b0", "Stiff flex", "Right-handed")),
            ("golf_wedge", "Fixturon CBX Full-Face Wedge - Hand:Left-Loft:56.10-Grind:C-Grind", ("56\u00b0 loft", "Left-handed")),
            ("golf_irons", "Fixturon Apex Golf Irons - Steel Shaft - Hand:Left-Set:5-PW", ("5-PW set", "Steel shaft", "Left-handed")),
            ("putter", 'Fixturon X1 Golf Putter - Hand:Left-Putter Length:34"', ("34 inches long", "Left-handed")),
            ("golf_bag", "Fixturon LTE Pencil Golf Stand Bag - Black/Blue", ("Stand bag",)),
            ("golf_glove", "Fixturon MX Golf Glove - White - Dexterity:Left Hand (To wear on LEFT hand)", ("For the left hand",)),
            ("video_game", "Fixturon Racing (Xbox download)", ("Xbox", "Download")),
            ("video_game", "Fixturon Racing - Xbox Series X", ("Xbox Series X|S",)),
            ("video_game", "Fixturon Racing - Switch 2", ("Nintendo Switch 2",)),
            ("switch_game", "Fixturon Racing (Download Code in Box) (Switch)", ("Code in the box",)),
            # What a shop's own letters mean is not guessed.
            ("switch_game", "Fixturon Racing - Nintendo Switch (CIB)", ()),
            # Nothing is said that the title does not say, and nothing of a kind with no facts here.
            ("laptop", "Testmark Notebook with charger", ()),
            ("storage_drive", "Testmark hard drive 256 GB, 8 GB cache", ()),
            ("sofa", "Fixturon 3 Seater Sofa - Grey", ()),
        ):
            with self.subTest(title):
                self.assertEqual(facts_of_title(title, kind), facts)

    def test_what_each_group_costs(self) -> None:
        rows = [(f"Fixturon Laptop {memory}GB RAM 256GB SSD", price) for memory, prices in
                ((8, (300, 200, 250, 500)), (16, (700, 600, 650, 800, 900)), (32, (1500, 1400, 1300, 1200)), (64, (3000,))) for price in prices]
        name, groups = groups_by_fact(rows, "laptop")
        self.assertEqual(name, "memory")
        # In the fact's own order; one product says nothing of what 64GB costs.
        self.assertEqual([(group.name, group.count, group.low, group.middle) for group in groups],
                         [("8GB", 4, 200, 275), ("16GB", 5, 600, 700), ("32GB", 4, 1200, 1350)])
        # Too few say it, or all say the same, or the kind has none.
        self.assertEqual(groups_by_fact(rows[:4], "laptop"), ("", ()))
        self.assertEqual(groups_by_fact(rows + [("Fixturon Laptop", 100.0)] * 20, "laptop"), ("", ()))
        self.assertEqual(groups_by_fact(rows, "sofa"), ("", ()))
        # A set with two drives is in neither's row.
        sets = [(f'Fixturon 10 Piece {drive}" Drive Socket Set', price) for drive in ("1/2", "1/4") for price in (20, 30, 40, 50)]
        name, groups = groups_by_fact(sets + [('Fixturon 80 Piece 1/4" and 1/2" Drive Socket Set', 90.0)], "socket_set")
        self.assertEqual((name, [(group.name, group.count) for group in groups]), ("drive", [("1/4-inch", 4), ("1/2-inch", 4)]))
        clubs = [(f"Fixturon Driver - Loft:{loft}*", price) for loft in ("9.0", "10.5", "12.0") for price in (200, 300, 400, 500)]
        self.assertEqual([group.name for group in groups_by_fact(clubs, "golf_driver")[1]], ["9\u00b0", "10.5\u00b0", "12\u00b0"])
        beds = [(f"Mattress ({size})", price) for size in ("90cm x 190cm", "150 x 200cm", "123 x 200cm") for price in (50, 60, 70, 80)]
        self.assertEqual([group.name for group in groups_by_fact(beds, "mattress")[1]], ["Single, 90 x 190 cm", "King, 150 x 200 cm"])


class TheSameThingsAMonthAgoTests(unittest.TestCase):
    """What a page's products that were listed a month ago cost together, then and tonight (2 January 2027)."""

    def test_only_what_was_listed_then(self) -> None:
        def both(then: int | None, amount: float, currency: str = "GBP") -> list[tuple[int, int]]:
            return category_facts._then_and_now(PriceNote(SAME, date(2027, 1, 2), currency, then_pence=then), currency, amount)

        self.assertEqual((both(5000, 40.0), both(599, 5.0), both(AS_NOW, 19.99)), ([(5000, 4000)], [(599, 500)], [(1999, 1999)]))
        self.assertEqual((both(None, 19.99), both(AS_NOW, 19.99, "EUR")), ([], []))

    def says(self, *pairs: tuple[int, int, int], count: int = 60, down: int = 0, up: int = 0) -> str:
        """The section's words, of products that cost `then` and `now` pence, so many of each (`pairs`)."""
        stood = [(then, now) for then, now, many in pairs for _ in range(many)]
        facts = category_facts.CategoryFacts(
            slug="wall-lights", prepared_at=None, count=count, noted=count, down=down, up=up, stood=len(stood),
            stood_then=sum(then for then, _now in stood), stood_now=sum(now for _then, now in stood),
            kept=sum(then == now for then, now in stood), cheaper=sum(now < then for then, now in stood),
            most=max(stood, key=lambda pair: abs(pair[1] - pair[0]), default=(0, 0)),
        )
        page = CategoryPage(slug="wall-lights", name="Wall lights", query="wall lights", under="lighting", by="type", batch=1, say="wall lights")
        with mock.patch.object(category_view, "_price_check_link", return_value=""):
            html_ = category_view._changes_html(page, facts)
        return " ".join(re.sub(r"<[^>]+>", " ", html_).split())

    title = "Price changes in the last 30 nights"
    rule = "A change is told against a price the shop had kept for 7 nights or more."
    week = "A month ago is the week that ended 30 nights ago, at each product's middle price of that week."

    def test_the_page_says_it_beside_what_moved(self) -> None:
        self.assertEqual(
            self.says((10000, 9000, 20), (10000, 10000, 20), down=4, up=5),
            f"{self.title} 4 of the 60 came down in price and 5 went up. PicWise knows what 40 of the 60 cost a month ago. "
            f"Taken together, they cost 5% less tonight than they did then. {self.rule} {self.week}",
        )
        self.assertIn("Taken together, they cost 2% more tonight than they did then.", self.says((10000, 10400, 20), (10000, 10000, 20), up=4))
        self.assertIn("Taken together, they cost about the same tonight.", self.says((10000, 9900, 10), (10000, 10000, 30), down=1))
        # Cheap things are counted as dear ones, whose change under £1 is told no arrow.
        self.assertIn("they cost 17% less tonight than they did then.", self.says((599, 500, 40)))

    def test_what_costs_the_same(self) -> None:
        # Nothing is said of how a change is told where none is.
        self.assertEqual(self.says((10000, 10000, 40)), f"{self.title} PicWise knows what 40 of the 60 cost a month ago. Each of those is at that price tonight. {self.week}")
        self.assertIn("what all 60 cost a month ago. Each is at that price tonight.", self.says((10000, 10000, 60)))
        # Three went up since and came back: the two sentences agree.
        self.assertIn("3 of the 40 came down in price. PicWise knows what all 40 cost a month ago. Each is at that price tonight.", self.says((8000, 8000, 40), count=40, down=3))

    def test_one_product_sets_no_figure(self) -> None:
        """A lamp from £1,499 to £149 beside 39 that never moved had read "50% less"."""
        said = self.says((149900, 14900, 1), (3500, 3500, 39), down=1)
        self.assertIn("cost a month ago. Tonight 39 of them cost the same and 1 less.", said)
        self.assertNotIn("%", said)
        self.assertIn("Tonight 13 of them cost the same, 1 less and 1 more.", self.says((2000, 2000, 13), (2000, 1000, 1), (2000, 9000, 1)))
        self.assertIn("Tonight 1 of them costs the same and 8 less.", self.says((2000, 2000, 1), (2000, 1900, 7), (90000, 10000, 1), count=20))
        # Two of them that moved as much are not one.
        self.assertIn("they cost 45% less tonight", self.says((149900, 14900, 2), (8000, 8000, 38)))

    def test_too_few_known_then_to_say_it(self) -> None:
        self.assertEqual(self.says((10000, 9000, 7), down=4, up=5), f"{self.title} 4 of the 60 came down in price and 5 went up. {self.rule}")
        self.assertEqual(self.says((10000, 10000, 12)), "")
        self.assertIn("knows what 15 of the 60", self.says((10000, 10000, 15)))
        # A few of hundreds are no answer (31 of 1,393 earrings had cost 26% more); a hundred that are a tenth of them are.
        self.assertEqual(self.says((2000, 2520, 31), count=1393), "")
        self.assertEqual(self.says((2000, 2000, 110), count=8490), "")
        self.assertIn("what 139 of the 1,131 cost", self.says((2000, 2000, 139), count=1131))


class SitemapTests(_TreeMixin, unittest.TestCase):
    def test_every_open_page_is_in_the_sitemap_and_open_to_google(self) -> None:
        body = _call("/sitemap.xml")[2]
        addresses = re.findall(r"<loc>(.*?)</loc>", body)
        self.assertEqual(len(addresses), len(set(addresses)))
        ours = [address for address in addresses if "/uk/" in address]
        self.assertEqual(
            ours, [_ORIGIN + category_pages.page_path(page) for page in category_pages.open_pages()]
        )
        self.assertEqual(addresses[: len(addresses) - len(ours)], [_ORIGIN + path for path in seo.INDEXABLE_PATHS + seo.METHOD_PATHS])

    def test_it_says_the_last_night_a_page_s_products_changed_where_it_knows(self) -> None:
        # Brass wall lights: one came on 24 December, the others stand at their price since the 1st.
        def note(_shop: object, product_id: str, *, currency: str = "") -> PriceNote:
            start = date(2026, 12, 24 if product_id == "w5" else 1)
            return PriceNote(SAME, date(2026, 12, 30), currency, nights=7, runs=(PriceRun(start, date(2026, 12, 30), 7, 2000, currency),))

        self._prepare()
        self._answer_from_prepared()
        _call("/search", "q=wall+light")
        self.assertNotIn("<lastmod>", _call("/sitemap.xml")[2])
        with mock.patch.object(category_facts, "notes_for_catalogue", return_value=SimpleNamespace(note=note)):
            for slug in ("brass-wall-lights", "table-lamps"):
                self.assertEqual(_call(f"/uk/{slug}/")[0], "200 OK")
            body = _call("/sitemap.xml")[2]
        self.assertIn(f"<url><loc>{_ORIGIN}/uk/brass-wall-lights/</loc><lastmod>2026-12-24</lastmod></url>", body)
        self.assertIn(f"<url><loc>{_ORIGIN}/uk/table-lamps/</loc><lastmod>2026-12-01</lastmod></url>", body)
        # A page not worked out yet, and one that has no products of its own, say no day.
        self.assertIn(f"<url><loc>{_ORIGIN}/uk/chrome-wall-lights/</loc></url>", body)
        self.assertIn(f"<url><loc>{_ORIGIN}/uk/furniture/</loc></url>", body)
        self.assertIn(f"<url><loc>{_ORIGIN}/about</loc></url>", body)

    def test_without_the_home_page_as_a_store_there_are_no_pages(self) -> None:
        home_store.set_home_store_on_for_tests(False)
        self.assertEqual(_call("/uk/wall-lights/")[0], "404 Not Found")
        self.assertNotIn("/uk/", _call("/sitemap.xml")[2])


class TheSitesOwnTreeTests(unittest.TestCase):
    """`data/category_pages.json`, written by hand from what the site's own search answered."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(category_pages.TREE_PATH.read_text(encoding="utf-8"))
        cls.tree = tree_from(cls.payload)

    def test_no_line_of_the_file_was_left_out(self) -> None:
        self.assertEqual(len(self.tree.pages), len(self.payload["pages"]))
        self.assertGreaterEqual(self.tree.open, 1)

    def test_addresses_and_names(self) -> None:
        names = [page.name for page in self.tree.pages.values()]
        self.assertEqual(len(names), len(set(names)))
        for page in self.tree.pages.values():
            self.assertRegex(page.slug, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertNotRegex(page.name.lower(), r"\b(?:best|cheap|cheapest|top|deals?|sale|compare|comparison)\b")
            if page.under:
                self.assertIn(page.by, category_view._GROUPS, page.slug)
            self.assertLessEqual(len(f"{page.name} from UK shops — PicWise"), 70, page.name)

    def test_a_page_that_moved_leads_to_the_one_that_holds_its_products(self) -> None:
        # White shoes and white trainers became one list of products once the trainers were read by their models (look 175, 30/12/2026).
        self.assertEqual(self.tree.moved.get("white-shoes"), "white-trainers")
        for old, new in self.payload["moved"].items():
            self.assertNotIn(old, self.tree.pages)
            self.assertLessEqual(self.tree.pages[new].batch, self.tree.open)
            path = f"{category_pages.PREFIX}{old}/"
            self.assertNotIn(path, category_pages.indexed_paths())
            status, headers = [], []
            b"".join(wsgi_app({"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "HTTP_HOST": "picwise.subby.cloud", "wsgi.input": io.BytesIO(b"")},
                              lambda said, sent, *_more: (status.append(said), headers.extend(sent))))
            self.assertEqual((status[0], dict(headers).get("Location")), ("301 Moved Permanently", f"{category_pages.PREFIX}{new}/"), old)

    def test_a_makers_name_and_a_model_keep_their_capital_inside_a_sentence(self) -> None:
        # "17 samsung tablets", "22 ryzen 7 laptops", read by eye on 26/12/2026.
        makers = {page.name.split()[0] for page in self.tree.pages.values() if page.by == "brand"}
        self.assertGreater(len(makers), 50)
        for page in self.tree.pages.values():
            first = page.name.split()[0]
            if first in makers or first in ("Arabian", "Bluetooth", "Core", "Nvidia", "Ryzen") or any(letter.isdigit() for letter in first):
                self.assertIn(first, page.say.split(), page.slug)
                self.assertEqual(page.said.split()[0], first, page.slug)

    def test_every_guide_is_on_an_open_page_and_says_who_says_so(self) -> None:
        for slug, guide in GUIDES.items():
            page = self.tree.pages[slug]
            self.assertTrue(page.query and page.batch <= self.tree.open, slug)
            for row in guide.rows:
                self.assertEqual(len(row), len(guide.head), (slug, row))
                self.assertTrue(all(row), (slug, row))
            words = " ".join([guide.heading, guide.says, guide.then, *guide.head, *(cell for row in guide.rows for cell in row)])
            # No price in a guide; what an insurer covers in a safe is none.
            self.assertNotRegex(words.replace("£", "") if slug == "safes" else words, r"(?i)\bbest\b|\bcompar|£|\u2014", slug)
            # Read somewhere, or worked out and said so.
            self.assertTrue(guide.read_at or guide.then.startswith("Worked out"), slug)
        self.assertEqual(len({guide.heading for guide in GUIDES.values()}), len(GUIDES))

    def test_the_guides_figures_that_are_worked_out(self) -> None:
        import math

        for screen, width in GUIDES["tv-stands"].rows:
            inches = float(screen.split()[0])
            self.assertEqual(width, f"{inches * 2.54 * 16 / math.hypot(16, 9):.0f} cm")
        for screen, size in GUIDES["monitors"].rows:
            wide, high = {"24": (16, 9), "27": (16, 9), "32": (16, 9), "34": (3440, 1440), "49": (32, 9)}[screen.split()[0]]
            scale = float(screen.split()[0]) * 2.54 / math.hypot(wide, high)
            self.assertEqual(size, f"{wide * scale:.0f} \u00d7 {high * scale:.0f} cm")
        for table, chandelier in GUIDES["chandeliers"].rows:
            width = int(table.split()[0])
            self.assertEqual(chandelier, f"{width / 2:.0f}\u2013{width * 2 / 3:.0f} cm")
        for ceiling, apart, wall in GUIDES["downlights"].rows:
            height = float(ceiling.split()[0])
            self.assertEqual((apart, wall), (f"{height / 2:.1f} m", f"{height * 25:.0f} cm"))
        for floor, *watts in GUIDES["heaters"].rows:
            self.assertEqual(watts, [f"{int(floor.split()[0]) * each:,} W" for each in (80, 100, 130)])
        for _room, each, whole in GUIDES["electric-radiators"].rows:
            self.assertEqual(whole, f"{int(each.split()[0]) * 12:,} W")
        for letter, around, across in GUIDES["rings"].rows:
            self.assertEqual(across, f"{float(around.split()[0]) / math.pi:.1f} mm", letter)
        for mattress, table in GUIDES["bedside-tables"].rows:
            top = int(mattress.split()[0])
            self.assertEqual(table, f"{top}\u2013{top + 5} cm")
        # A third to a half of a small picture, half of a middling one, half to two thirds of a large one.
        for picture, light in GUIDES["picture-lights"].rows:
            wide = int(picture.split()[0])
            low, high = (wide / 3, wide / 2) if wide <= 60 else (wide / 2, wide / 2) if wide < 90 else (wide / 2, wide * 2 / 3)
            self.assertEqual(light, f"{low:.0f}\u2013{high:.0f} cm" if low != high else f"{low:.0f} cm")
        for screen, near, _hd in GUIDES["tvs"].rows:
            metres = int(screen.split()[0]) * 0.0254
            self.assertEqual(near, f"{metres:.1f}\u2013{1.5 * metres:.1f} m")
        for bottle, sprays, _months in GUIDES["100ml-perfumes"].rows:
            millilitres = int(bottle.split()[0])
            self.assertEqual(sprays, f"{10 * millilitres:,}\u2013{15 * millilitres:,}")
        for trousers, belt, _letter in GUIDES["belts"].rows:
            inches = int(trousers[1:]) + 2
            self.assertEqual(belt, f"{inches} in, {inches * 2.54:.0f} cm")

        for _bed, mattress, room in GUIDES["beds"].rows:
            self.assertEqual(room, f"{int(mattress.split()[0]) + 2 * 60} cm")

        for drive, millimetres, _what in GUIDES["socket-sets"].rows:
            above, below = drive.split()[0].split("/")
            self.assertAlmostEqual(float(millimetres), 25.4 * int(above) / int(below), delta=0.051)

    def test_a_kinds_question_is_led_to_where_it_is_answered(self) -> None:
        for path, there in (
            (("furniture", "beds", "grey-ottoman-beds"), "beds"), (("fashion", "sweatshirts"), "hoodies"), (("fashion", "sweatshirts", "grey-sweatshirts"), "hoodies"),
            (("fashion", "polo-shirts", "black-polo-shirts"), "t-shirts"), (("fashion", "t-shirts", "mens-t-shirts"), "t-shirts"), (("tyres", "michelin-tyres"), "tyres"),
            # An armchair is not chosen by a dining table's height, nor a stud by a hoop's width.
            (("furniture", "chairs", "armchairs"), None), (("furniture", "chairs", "dining-chairs", "oak-dining-chairs"), "dining-chairs"),
            (("jewellery-and-watches", "earrings", "stud-earrings"), None), (("jewellery-and-watches", "earrings", "huggie-earrings"), "hoop-earrings"),
            (("furniture", "chairs", "accent-chairs"), "armchairs"), (("furniture", "chairs"), "armchairs"), (("furniture", "chairs", "metal-chairs"), "dining-chairs"),
            # The club for a shot says nothing of a ball; a golf shoe has a shoe's sizes.
            (("sports", "golf", "golf-irons"), "golf-club-sets"), (("sports", "golf", "golf-balls"), None), (("sports", "golf", "golf-bags", "ping-golf-bags"), None),
            (("sports", "golf", "golf-shoes", "mens-golf-shoes"), "shoes"), (("sports", "golf", "golf-drivers", "x"), "golf-drivers"),
            # A man's chest says nothing to a woman's T-shirt, a dress's sizes do; a bookcase tips as a chest of drawers does.
            (("fashion", "t-shirts", "womens-t-shirts"), "dresses"), (("furniture", "bookcases"), "chests-of-drawers"), (("furniture", "sideboards"), None),
            (("lighting", "ceiling-lights", "outdoor-ceiling-lights"), "outdoor-lights"), (("sports", "weight-plates", "olympic-weight-plates"), "barbells"), (("furniture",), None), ((), None),
        ):
            with self.subTest(path=path):
                self.assertEqual(guide_led_to(path), there)
        draw = lambda slug: category_view._guide_html(self.tree.pages[slug])  # noqa: E731
        self.assertIn('href="/uk/hoodies/#pw-gp-guide"', draw("grey-sweatshirts"))
        self.assertEqual(draw("sideboards"), "")

    def test_what_answers_another_kinds_question_is_open(self) -> None:
        for slug, there in page_guides._ANSWERED_AT.items():
            with self.subTest(slug=slug):
                self.assertIn(there, GUIDES)
                self.assertNotIn(slug, GUIDES)
                self.assertIn(slug, self.tree.pages)
                self.assertLessEqual(self.tree.pages[there].batch, self.tree.open)

    def test_a_departments_title_says_what_is_in_it(self) -> None:
        said = {page.slug: category_view.hub_title(page.name, [kind.said for kind in category_pages.open_children(page)])
                for page in category_pages.open_pages() if not page.query}
        self.assertEqual(said["furniture"], "Furniture: sofas, sofa beds, chairs and tables from UK shops — PicWise")
        self.assertEqual(said["golf"], "Golf equipment: golf club sets and golf drivers from UK shops — PicWise")
        self.assertEqual(category_view.hub_title("Garden", ["garden furniture"]), "Garden from UK shops — PicWise")
        for slug, title in said.items():
            self.assertLessEqual(len(title), 72, slug)
            self.assertIn(": ", title, slug)

    def test_a_departments_recommended_stand_in_whole_rows(self) -> None:
        # Owner, 2026-12-07: «να στοιχίζονται σωστά και να μην υπάρχουν μισές γραμμές». Eight left two cards alone in a second row.
        page = self.tree.pages["tools"]

        def drawn(count: int) -> int:
            kinds = {
                kind.query: SimpleNamespace(pick=home_store.Pick(
                    query=kind.query, kind=kind.name, link=f"See {kind.said}", title="A tool", price="£10.00", shop="Fixture Store",
                    image="https://fixture.example.invalid/img/1.jpg",
                ))
                for kind in category_pages.open_children(page)[:count]
            }
            with mock.patch.object(category_view, "current_kind_facts", return_value=SimpleNamespace(prepared_at=None, kinds=kinds)):
                return category_view.render_department_hub(page).count('<a class="pw-hs-pick"')

        self.assertEqual([drawn(count) for count in (0, 4, 6, 8, 11, 12, 20)], [0, 4, 6, 6, 6, 12, 12])

    def test_a_hub_inside_a_department_holds_its_kinds(self) -> None:
        # Golf has no products of its own, as a department has none; its page leads to the clubs, the bags and the mats.
        golf = self.tree.pages["golf"]
        self.assertEqual((golf.query, golf.under, golf.department), ("", "sports", ""))
        self.assertIn("golf-putting-mats", self.tree.children["golf"])
        self.assertNotIn("golf-putting-mats", self.tree.children["sports"])
        self.assertEqual({self.tree.pages[slug].batch for slug in ("tools", "golf", "video-games", "golf-putting-mats")}, {4})

    def test_what_is_not_counted_by_itself_says_what_is(self) -> None:
        # "How much does 16GB RAM cost?", "38 modules of 16GB RAM"; never "How much do 16GB RAM cost?".
        for page in self.tree.pages.values():
            if page.query and re.search(r"\b(?:RAM|furniture|shelving|lighting|perfume|parfum|toilette|jewellery)$", page.name, re.IGNORECASE):
                self.assertTrue(page.mass, page.slug)
                self.assertNotEqual(page.say, page.said, page.slug)

    def test_a_second_name_in_a_title_is_read_as_the_page_s_search(self) -> None:
        # "TV stands & units" answers "tv stand": true only while "tv unit" is the same kind to the search.
        named = {page.slug: page for page in self.tree.pages.values()}
        for slug, other in (("tv-stands", "tv unit"), ("footstools", "pouffe"), ("bedside-tables", "bedside cabinet"),
                            ("office-chairs", "desk chair"), ("bookcases", "bookshelf"), ("usb-flash-drives", "usb stick")):
            with self.subTest(slug=slug):
                self.assertIn(" & ", named[slug].name)
                self.assertNotIn("&", named[slug].say)
                self.assertEqual(understand_product_query(other).concept_id, understand_product_query(named[slug].query).concept_id)

    def test_every_departments_page_is_a_department_of_the_site(self) -> None:
        known = {item["slug"] for item in json.loads((ROOT / "data" / "home_store.json").read_text(encoding="utf-8"))["departments"]}
        for page in self.tree.pages.values():
            if page.department:
                self.assertIn(page.department, known)
            if not page.under:
                self.assertTrue(page.department, page.slug)
            if not page.query:
                # Golf, inside the sports, holds its kinds as a department does.
                self.assertTrue(page.department or len(self.tree.children.get(page.slug, ())) >= 4, page.slug)

    def test_every_search_is_read_and_no_two_ask_the_same(self) -> None:
        asked: dict[tuple, str] = {}
        for page in self.tree.pages.values():
            if not page.query:
                continue
            reading = understand_product_query(page.query)
            self.assertTrue(reading.understood, page.slug)
            self.assertEqual(reading.judgements, (), page.slug)
            self.assertEqual(reading.condition_request, (), page.slug)
            # "mens" and "men" ask the same; no page says one wording of another's search.
            key = (reading.concept_id, frozenset(reading.filters))
            self.assertNotIn(key, asked, f"{page.slug} asks what {asked.get(key)} asks")
            asked[key] = page.slug

    def test_a_part_asks_for_more_than_the_page_above_it(self) -> None:
        for page in self.tree.pages.values():
            above = self.tree.pages.get(page.under)
            if above is None or not above.query or not page.query:
                continue
            self.assertNotEqual(category_pages.query_key(page.query), category_pages.query_key(above.query))


class TwoTitlesTests(unittest.TestCase):
    """The site's own pages."""

    def setUp(self) -> None:
        category_pages.set_tree_for_tests(None)
        category_pages.reset_counts_for_tests()

    def test_half_of_the_pages_say_their_order_in_their_title(self) -> None:
        # A test of two titles from 31 December 2026: every other page by its address, the same one each night, and about as many of each batch.
        facts = SimpleNamespace(count=64, shops=("a", "b", "c", "d", "e", "f"), owned=False, low="£19.99")
        told = {page.slug: category_view.page_title(page, facts) for page in category_pages.open_pages() if page.query}
        ordered = [slug for slug, title in told.items() if ", cheapest first: 64 at 6 UK shops" in title]
        plain = [slug for slug, title in told.items() if ": 64 in stock at 6 UK shops" in title]
        self.assertEqual(set(ordered) & set(plain), set())
        self.assertGreater(min(len(ordered), len(plain)), 0.4 * len(told))
        for page in category_pages.open_pages():
            title = category_view.page_title(page, facts)
            self.assertLessEqual(len(title), 70, title)
            if ", cheapest first" in title:
                self.assertTrue(category_view.says_its_order(page))
        page = category_pages.category_tree().pages["winter-tyres"]
        self.assertEqual(category_view.page_title(page, facts), "Winter tyres, cheapest first: 64 at 6 UK shops — PicWise")
        # A list's second page is no search result: it keeps the plain one.
        self.assertEqual(category_view.page_title(page, facts, 2), "Winter tyres, page 2: 64 in stock at 6 UK shops — PicWise")


if __name__ == "__main__":
    unittest.main()
