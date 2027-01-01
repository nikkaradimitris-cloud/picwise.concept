"""The store's pages other than the home page (`docs/PICWISE_HOME_STORE_SPEC.md`, section 7;
task H4): behind the home page's switch, each only once its part is built. The four that say how PicWise
works are open to Google since the categories' pages (owner, 2026-12-25), the departments' never.
"""
from __future__ import annotations

import html
import io
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (ROOT, ROOT / "src", HERE):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from api.index import app as wsgi_app  # noqa: E402
from picwise_surface import category_pages  # noqa: E402
from picwise_surface import home_store, home_store_facts, store_pages  # noqa: E402
from picwise_surface.home_store import Pick  # noqa: E402
from picwise_surface.home_store_facts import DepartmentsFacts, KindFacts  # noqa: E402


def setUpModule() -> None:
    # With no category's page open: a link to a kind that has one leads there (`test_picwise_category_pages`).
    category_pages.set_tree_for_tests(category_pages.NO_PAGES)


def tearDownModule() -> None:
    category_pages.set_tree_for_tests(None)


def _call(path: str, query: str = "") -> tuple[str, dict[str, str], str]:
    seen: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        seen["status"], seen["headers"] = status, dict(headers)

    body = b"".join(
        wsgi_app(
            {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": query, "wsgi.input": io.BytesIO(b""),
             "wsgi.url_scheme": "https"},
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


def _pick(query: str, name: str) -> Pick:
    return Pick(query=query, kind=name, link=f"See {name.lower()}", title=f"Fixture {name}", price="£20.00",
                shop="Fixture Shop", image="/assets/home/art/kettle.svg")


class _On:
    def setUp(self) -> None:
        home_store.set_home_store_on_for_tests(True)
        self.addCleanup(home_store.set_home_store_on_for_tests, None)
        home_store_facts.set_kind_facts_for_tests(None)
        self.addCleanup(home_store_facts.set_kind_facts_for_tests, None)


class TheDepartmentsFileTests(unittest.TestCase):
    def test_every_department_has_its_group_and_every_kind_its_words(self) -> None:
        departments = home_store.load_departments()
        listed = [d.slug for d in home_store.load_home_lists().departments]
        grouped = [slug for group in departments.groups for slug in group.departments]
        self.assertEqual(sorted(grouped), sorted(listed))
        self.assertEqual([g.gid for g in departments.groups], ["home-kitchen", "tech-tools", "fashion", "play-sport"])
        self.assertEqual(sorted(departments.kinds), sorted(listed))
        queries = [kind.query for kinds in departments.kinds.values() for kind in kinds]
        self.assertEqual(len(queries), len(set(queries)), "a kind in two departments")
        for kinds in departments.kinds.values():
            for kind in kinds:
                self.assertTrue(kind.name and kind.query, kind)
                if kind.drawing:
                    self.assertTrue((ROOT / "assets" / "home" / "art" / f"{kind.drawing}.svg").is_file(), kind)
        # Lighting and Perfume are one kind each: no page, their search instead (7.1).
        self.assertEqual(len(departments.kinds["lighting"]), 1)
        self.assertEqual(len(departments.kinds["perfume"]), 1)
        # Car tyres too, since the look of 2026-11-24: winter and summer tyres' search is the tyres'.
        self.assertEqual([kind.query for kind in departments.kinds["car-tyres"]], ["tyres"])
        # No kind whose search the look found to be another kind's own.
        kinds = {kind.kind for items in departments.kinds.values() for kind in items}
        self.assertFalse(kinds & {"robot_mower", "winter_tyres", "summer_tyres"})


class TheSwitchTests(unittest.TestCase):
    def test_off_no_page_of_the_store_answers(self) -> None:
        home_store.set_home_store_on_for_tests(False)
        self.addCleanup(home_store.set_home_store_on_for_tests, None)
        for path in ("/departments", "/department/kitchen"):
            self.assertTrue(_call(path)[0].startswith("404"), path)


class TheDepartmentsPageTests(_On, unittest.TestCase):
    def test_four_groups_every_department_once(self) -> None:
        status, headers, page = _call("/departments")
        self.assertTrue(status.startswith("200"))
        self.assertIn('<meta name="robots" content="noindex">', page)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        text = _text(page)
        for words in ("All departments", "From UK shops, in stock only.", "Home & kitchen", "Tech & tools", "Fashion",
                      "Play & sport"):
            self.assertIn(words, text)
        for anchor in ("home-kitchen", "tech-tools", "fashion", "play-sport"):
            self.assertIn(f'id="{anchor}"', page)
        self.assertEqual(_markup(page).count('class="pw-hs-dept"'), 13)
        links = _links(page)
        self.assertIn("/department/kitchen", links)
        self.assertIn("/search?q=light%20fitting", links)
        self.assertIn("/search?q=perfume", links)
        self.assertIn("/search?q=tyres", links)
        self.assertNotIn("/department/car-tyres", links)
        self.assertNotIn("/department/lighting", links)
        # Its header has the departments' row; the footer the owner's line, no "Cookies".
        self.assertIn('class="pw-hs-nav"', page)
        self.assertIn("No Cookie Policy", page)
        self.assertNotIn("/cookies", links)


class ADepartmentsPageTests(_On, unittest.TestCase):
    def test_without_tonight_s_facts_every_kind_and_no_number(self) -> None:
        status, _headers, page = _call("/department/kitchen")
        self.assertTrue(status.startswith("200"))
        self.assertIn('<meta name="robots" content="noindex">', page)
        text = _text(page)
        self.assertIn("DEPARTMENT Kitchen From UK shops, in stock only.", text)
        self.assertIn("All kinds in Kitchen", text)
        kinds = home_store.load_departments().kinds["kitchen"]
        self.assertEqual(_markup(page).count('class="pw-hs-row"'), len(kinds))
        self.assertNotIn("products from", text)
        self.assertNotIn("pw-hs-band", _markup(page))
        # Marked in the header's row.
        self.assertIn('<a class="is-on" aria-current="page" href="/department/kitchen">', page)

    def test_tonight_s_kinds_the_most_products_first_none_empty(self) -> None:
        facts = DepartmentsFacts(
            prepared_at=None,
            kinds={
                "toaster": KindFacts(count=55, low="£14.99", pick=_pick("toaster", "Toasters")),
                "kettle": KindFacts(count=89, low="£12.74", pick=_pick("kettle", "Kettles")),
                "juicer": KindFacts(count=1, low="£30.00", pick=None),
            },
        )
        home_store_facts.set_kind_facts_for_tests(facts)
        page = _call("/department/kitchen")[2]
        markup = _markup(page)
        self.assertEqual(markup.count('class="pw-hs-row"'), 3)
        text = _text(page)
        rows = text.split("All kinds in Kitchen", 1)[1]
        self.assertLess(rows.index("Kettles 89 products from £12.74"), rows.index("Toasters 55 products from £14.99"))
        self.assertLess(rows.index("Toasters"), rows.index("Juicers 1 product from £30.00"))
        self.assertNotIn("Microwaves", rows)
        # Tiles only for kinds with a drawing; the band with the two Recommended.
        self.assertEqual(markup.count('class="pw-hs-tile"'), 2)
        self.assertIn("pw-hs-band", markup)
        self.assertEqual(markup.count('class="pw-hs-pick"'), 2)
        for href in _links(page):
            self.assertTrue(href.startswith(("/", "#")), href)

    def test_a_department_of_one_kind_or_none_has_no_page(self) -> None:
        for path in ("/department/lighting", "/department/perfume", "/department/car-tyres", "/department/nothing",
                     "/department/kitchen/x"):
            self.assertTrue(_call(path)[0].startswith("404"), path)

    def test_never_presented_as_price_comparison(self) -> None:
        for path in ("/departments", "/department/kitchen"):
            self.assertNotRegex(_text(_call(path)[2]).lower(), r"compar")


import test_picwise_price_first as price_first  # noqa: E402


class TheKindFactsOnAFeedTests(price_first._PageMixin, unittest.TestCase):
    def test_count_lowest_price_and_recommended_are_the_search_s(self) -> None:
        self._serve(self._kettles([20, 30, 40, 50, 60, 70, 80, 90, 100]))
        departments = home_store.Departments(
            groups=(),
            kinds={"kitchen": (home_store.DeptKind(kind="kettle", name="Kettles", query="kettle", drawing="kettle"),
                               home_store.DeptKind(kind="snowshoe", name="Snowshoes", query="snowshoes", drawing=""))},
        )
        facts = home_store_facts.work_out_kind_facts(departments=departments, prepared_at=None)
        self.assertEqual(set(facts.kinds), {"kettle"})
        kettle = facts.kinds["kettle"]
        self.assertEqual(kettle.count, 9)
        self.assertEqual(kettle.low, "£20.00")
        self.assertIsNotNone(kettle.pick)
        self.assertEqual(kettle.pick.price, "£60.00")
        self.assertEqual(kettle.pick.link, "See kettles")

    def test_a_kind_answered_with_its_broader_kind_is_on_no_department(self) -> None:
        # A row "Robot vacuums" would count and price vacuum cleaners as robot vacuums.
        self._serve(
            [
                {
                    "pid": f"v{index}",
                    "title": f"Fixturon Drum Vacuum Cleaner {index}",
                    "type": "Vacuum Cleaners",
                    "category": "Home Appliances",
                    "price": f"{index * 10:.2f}",
                    "ean": price_first._ean(500000003000 + index),
                }
                for index in range(1, 6)
            ]
        )
        departments = home_store.Departments(
            groups=(),
            kinds={
                "home-appliances": (
                    home_store.DeptKind(kind="vacuum_cleaner", name="Vacuum cleaners", query="vacuum cleaner", drawing=""),
                    home_store.DeptKind(kind="robot_vacuum", name="Robot vacuums", query="robot vacuum", drawing=""),
                )
            },
        )
        facts = home_store_facts.work_out_kind_facts(departments=departments, prepared_at=None)
        self.assertEqual(set(facts.kinds), {"vacuum cleaner"})
        self.assertEqual(facts.kinds["vacuum cleaner"].count, 5)


class TheFourPagesTests(_On, unittest.TestCase):
    PAGES = {
        "/how-picwise-works": ("How PicWise works", ("1 Search", "2 See", "3 Decide", "How PicWise earns",
                                                      "the commission never changes the order")),
        "/how-we-choose": ("How we choose the Recommended", ("of 45 products, the 23rd", "Two safeguards",
                                                             "When there is no Recommended", "What never counts")),
        "/our-checks": ("Our checks", ("What is checked", "When a check fails", "What a check is not")),
        "/our-shops": ("Our shops", ("run a programme with Awin",)),
    }

    def setUp(self) -> None:
        super().setUp()
        home_store_facts.set_home_facts_for_tests(None)
        self.addCleanup(home_store_facts.set_home_facts_for_tests, None)

    def test_the_page_on_choosing_says_the_rule_as_it_is(self) -> None:
        """The barcode left the rule on the owner's word of 29 December 2026: the page that calls itself the whole rule says
        nothing of one while the switch is on."""
        switch = json.loads((ROOT / "data" / "recommended_switch.json").read_text(encoding="utf-8"))
        page = _call("/how-we-choose")[2]
        self.assertIs(switch["on"], True)
        self.assertNotRegex(page, r"(?i)barcode|\bEAN\b")
        self.assertIn("Two things sold as one, or a vintage piece, give their place to the nearest product that is neither.", page)

    def test_each_answers_with_its_words_and_its_own_address(self) -> None:
        for path, (title, words) in self.PAGES.items():
            status, headers, page = _call(path)
            self.assertTrue(status.startswith("200"), path)
            # Open to Google, each as the one page it is: what a reader of a category's page is
            # sent to for how the choices are made.
            self.assertNotIn('name="robots"', page)
            self.assertIn(f'<link rel="canonical" href="https://picwise.subby.cloud{path}">', page)
            self.assertEqual(page.count("<title>"), 1)
            self.assertRegex(page, r'<meta name="description" content="[^"]{60,200}">')
            text = _text(page)
            self.assertIn(f"ABOUT PICWISE {title}", text)
            for line in words:
                self.assertIn(line, text, path)
            self.assertIn("Last updated: 24 November 2026", text)
            self.assertNotRegex(text.lower(), r"compar")
            # The other pages' header: no departments' row (the specification, 7.4).
            self.assertNotIn('class="pw-hs-nav"', page)
            for href in _links(page):
                self.assertTrue(href.startswith(("/", "#")), href)

    def test_their_links_stand_on_lines_of_their_own(self) -> None:
        page = _call("/how-picwise-works")[2]
        for href in ("/how-we-choose", "/our-checks", "/affiliate-disclosure"):
            self.assertIn(f'<a class="pw-hs-link" href="{href}">', page)
        self.assertNotRegex(_markup(page), r"<p>[^<]*<a ")

    def test_our_shops_tonight_a_to_z_and_never_a_name_that_names_no_shop(self) -> None:
        page = _call("/our-shops")[2]
        self.assertIn("PicWise shows products from UK shops.", _text(page))
        self.assertNotIn("A to Z", _text(page))
        facts = home_store.HomeFacts(prepared_at=None, shop_names=("8wines UK", "Aosom UK", "aZengear", "Geepas"), shop_count=4)
        home_store_facts.set_home_facts_for_tests(facts)
        text = _text(_call("/our-shops")[2])
        self.assertIn("PicWise shows products from 4 UK shops tonight.", text)
        self.assertIn("A to Z 0\u20139 8wines UK A Aosom UK aZengear G Geepas", text)

    def test_the_footer_names_the_four_pages(self) -> None:
        links = _links(_call("/departments")[2])
        for href in ("/how-picwise-works", "/how-we-choose", "/our-checks", "/our-shops"):
            self.assertIn(href, links)


class TheShopsTests(unittest.TestCase):
    class _Product:
        def __init__(self, name: str) -> None:
            self.raw = {"merchant_name": name}

    def test_a_shop_awin_names_after_its_advertising_is_listed_by_its_own_name(self) -> None:
        # Left off the list and its count until 27/12/2026, when its own site was asked what it is called.
        products = [self._Product(n) for n in ("Geepas Partner Program", "Shopping Ads: Google & Bing", "Tooled Up",
                                               "Tooled Up")]
        names = home_store_facts.all_shop_names(products)
        self.assertEqual(names, ("Bennimarceau", "Geepas", "Tooled Up"))
        shops, count = home_store_facts.top_shops(products)
        self.assertIn("Bennimarceau", shops)
        self.assertEqual(count, 3)


import csv  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402

from fixture_support import fixture_description  # noqa: E402
from picwise_providers.awin_adapter import clear_awin_feed_parse_cache  # noqa: E402
from picwise_providers.product_offers import set_offers_document  # noqa: E402
from picwise_providers.state import clear_provider_feed_pipeline_cache  # noqa: E402
from picwise_surface.home_store import HomeFacts, OfferCard  # noqa: E402

_FEED_COLUMNS = price_first._COLUMNS + ("merchant_id",)


class TheOffersTests(_On, unittest.TestCase):
    """Two shops' kettles; one shop, "Geefix" (101), has "10% off kettles" and "15% off
    everything": a kettle shows the kind's offer, first by a card's rank."""

    def setUp(self) -> None:
        super().setUp()
        home_store_facts.set_home_facts_for_tests(None)
        self.addCleanup(home_store_facts.set_home_facts_for_tests, None)
        rows = []
        for index, price in enumerate((20, 30, 40, 50, 60, 70, 80, 90, 100)):
            shop, shop_id = ("Geefix", "101") if index % 2 == 0 else ("Other Store", "202")
            rows.append([f"k{index + 1}", f"Fixturon Electric Kettle {index + 1} 1.7L", "Fixturon", "Kettles",
                         "Kitchen Appliances", f"https://fixture.example.invalid/out/k{index + 1}",
                         f"https://fixture.example.invalid/img/k{index + 1}.jpg", f"{price:.2f}", "GBP", "1", shop,
                         fixture_description(), "local_test_fixture", price_first._ean(500000001000 + index), "", shop_id])
        path = Path(tempfile.mkdtemp()) / "feed.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(_FEED_COLUMNS)
            writer.writerows(rows)
        previous = os.environ.get("AWIN_FEED_FILE")
        os.environ["AWIN_FEED_FILE"] = str(path)
        clear_awin_feed_parse_cache()
        clear_provider_feed_pipeline_cache()

        def restore() -> None:
            if previous is None:
                os.environ.pop("AWIN_FEED_FILE", None)
            else:
                os.environ["AWIN_FEED_FILE"] = previous
            clear_awin_feed_parse_cache()
            clear_provider_feed_pipeline_cache()
            set_offers_document(None)

        self.addCleanup(restore)
        offer = {"id": 7, "type": "promotion", "title": "10% off kettles", "description": "", "terms": "Fixture terms.",
                 "start": "2026-01-01T00:00:00+00:00", "end": "2099-12-31T23:59:59+00:00", "regions_all": True}
        whole = dict(offer, id=8, title="15% off everything", terms="")
        set_offers_document({"shops": {"101": {"name": "Geefix", "joined": True, "offers": [offer, whole]}}})
        end = datetime(2099, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        self.card = OfferCard(shop="Geefix", offer_id="7", title="10% off kettles", end=end, products=5,
                              terms="Fixture terms.", scope="kind")
        self.whole = OfferCard(shop="Geefix", offer_id="8", title="15% off everything", end=end, products=0, scope="shop")
        home_store_facts.set_home_facts_for_tests(HomeFacts(prepared_at=None, offers=(self.card,),
                                                            all_offers=(self.card, self.whole)))

    def test_the_offers_page_every_offer_of_tonight_in_the_shop_s_words(self) -> None:
        status, _headers, page = _call("/offers")
        self.assertTrue(status.startswith("200"))
        self.assertIn('<meta name="robots" content="noindex">', page)
        text = _text(page)
        self.assertIn("SHOP OFFERS Offers from the shops In the shops' own words. Never a made-up discount.", text)
        self.assertIn("Geefix 10% off kettles until 31 Dec 2099 Offer terms Fixture terms. See the products", text)
        self.assertIn("15% off everything", text)
        self.assertIn("Offers are the shops' own, as they state them through Awin", text)
        self.assertIn("/offers/7", _links(page))

    def test_an_offer_s_products_one_shop_cheapest_first_no_recommended(self) -> None:
        status, _headers, page = _call("/search", "q=kettle&offer=7")
        self.assertTrue(status.startswith("200"))
        text = _text(page)
        self.assertIn("Results for: kettle, at Geefix, cheapest first", text)
        self.assertIn("Geefix's kettles only, so there is no Recommended here.", text)
        self.assertIn("See kettles from every shop", text)
        self.assertIn("OFFER AT GEEFIX 10% off kettles", text)
        markup = _markup(page)
        self.assertNotIn("pw-card-recommended", markup)
        self.assertNotIn("Recommended</", markup.split("pw-reference-frame", 1)[1].split("Results for", 1)[0])
        self.assertNotIn("Lowest price", text)
        self.assertNotRegex(text, r"Cheapest of|\d+(st|nd|rd|th) cheapest")
        self.assertNotIn("pw-pricebar", markup)
        self.assertIn("4 of 5", text)
        cards = re.findall(r'<article class="pw-card[^"]*" data-choice-id="([^"]+)"', markup)
        self.assertEqual(cards, ["k1", "k3", "k5", "k7"])
        self.assertTrue(any(href.startswith("/search?q=kettle&offer=7&shown=8") for href in _links(page)))
        # The offer's words once, above the cards: no card repeats them.
        self.assertEqual(text.count("10% off kettles"), 1)

    def test_tonight_s_kinds_of_an_offer_are_counted_by_their_searches(self) -> None:
        departments = home_store.Departments(
            groups=(), kinds={"kitchen": (home_store.DeptKind(kind="kettle", name="Kettles", query="kettle", drawing=""),)}
        )
        facts = home_store_facts.work_out_kind_facts(departments=departments, prepared_at=None)
        self.assertEqual(facts.offer_kinds["7"], (home_store_facts.OfferKind(query="kettle", count=5, low="£20.00"),))
        self.assertEqual(facts.kinds["kettle"].count, 9)

    def test_more_keeps_the_offer(self) -> None:
        page = _call("/search", "q=kettle&offer=7&shown=8")[2]
        cards = re.findall(r'<article class="pw-card[^"]*" data-choice-id="([^"]+)"', _markup(page))
        self.assertEqual(cards, ["k1", "k3", "k5", "k7", "k9"])
        self.assertIn("5 of 5", _text(page))

    def test_an_offer_not_of_tonight_leaves_the_search_as_ever(self) -> None:
        text = _text(_call("/search", "q=kettle&offer=999")[2])
        self.assertIn("Results for: kettle, cheapest first", text)
        self.assertNotIn("kettle, at Geefix", text)

    def test_an_offer_on_one_kind_leads_to_its_products(self) -> None:
        home_store_facts.set_kind_facts_for_tests(DepartmentsFacts(
            prepared_at=None, kinds={},
            offer_kinds={"7": (home_store_facts.OfferKind(query="kettle", count=5, low="£20.00"),),
                         "8": (home_store_facts.OfferKind(query="kettle", count=5, low="£20.00"),
                               home_store_facts.OfferKind(query="toaster", count=2, low="£15.00"))}))
        status, headers, _page = _call("/offers/7")
        self.assertTrue(status.startswith("302"))
        self.assertEqual(headers["Location"], "/search?q=kettle&offer=7")
        status, _headers, page = _call("/offers/8")
        self.assertTrue(status.startswith("200"))
        text = _text(page)
        self.assertIn("All offers Geefix OFFER AT GEEFIX 15% off everything", text)
        self.assertIn("Which kind are you looking for? Kettles 5 products from £20.00 Toasters 2 products from £15.00", text)
        self.assertIn("/search?q=toaster&offer=8", _links(page))
        self.assertTrue(_call("/offers/999")[0].startswith("404"))

    def test_off_no_offer_page_answers(self) -> None:
        home_store.set_home_store_on_for_tests(False)
        self.assertTrue(_call("/offers")[0].startswith("404"))
        self.assertTrue(_call("/offers/7")[0].startswith("404"))
        self.assertNotIn("kettle, at Geefix", _text(_call("/search", "q=kettle&offer=7")[2]))


class TheOtherPagesTests(price_first._PageMixin, unittest.TestCase):
    """Part F (7.4): the search's page and the info pages under the store's header."""

    def setUp(self) -> None:
        home_store.set_home_store_on_for_tests(True)
        self.addCleanup(home_store.set_home_store_on_for_tests, None)

    def test_a_search_under_the_store_s_header_its_cards_as_ever(self) -> None:
        self._serve(price_first._PageMixin._kettles(self, [20, 30, 40, 50, 60, 70, 80, 90, 100]))
        page = _call("/search", "q=kettle")[2]
        markup = _markup(page)
        self.assertIn('<main class="pw-reference-viewport pw-hs pw-hs-search">', markup)
        self.assertIn('class="pw-hs-head"', markup)
        self.assertNotIn('class="pw-hs-nav"', markup)
        self.assertNotIn('class="pw-topbar"', markup)
        self.assertEqual(markup.count('class="pw-search-input"'), 1)
        self.assertIn('name="q" value="kettle"', markup)
        self.assertIn('class="pw-hs-foot"', markup)
        self.assertIn("No Cookie Policy", markup)
        self.assertIn("pw-card-recommended", markup)
        self.assertEqual(markup.count('<article class="pw-card'), 4)
        self.assertIn('<meta name="robots" content="noindex">', page)
        # The two colours that read (5.12).
        self.assertIn(".pw-hs-search .pw-stock-listed,.pw-hs-search .pw-stock-verified{color:#187a44;}", page)

    def test_off_the_search_is_today_s_byte_for_byte(self) -> None:
        self._serve(price_first._PageMixin._kettles(self, [20, 30, 40, 50, 60, 70, 80, 90, 100]))
        on = _call("/search", "q=kettle")[2]
        home_store.set_home_store_on_for_tests(False)
        off = _call("/search", "q=kettle")[2]
        self.assertNotIn("pw-hs", off)
        self.assertIn('<header class="pw-topbar">', off)
        self.assertNotEqual(on, off)

    def test_the_info_pages_keep_their_words_and_their_head(self) -> None:
        for path in ("/about", "/contact", "/terms", "/privacy", "/cookies", "/affiliate-disclosure"):
            on = _call(path)[2]
            home_store.set_home_store_on_for_tests(False)
            off = _call(path)[2]
            home_store.set_home_store_on_for_tests(True)
            self.assertIn('class="pw-hs-head"', on, path)
            self.assertIn('class="pw-hs-foot"', on, path)
            self.assertNotIn('class="pw-hs-nav"', on, path)
            head_on, head_off = on.split("<style>")[0], off.split("<style>")[0]
            self.assertIn(off.split("<title>")[1].split("</title>")[0], head_on, path)
            for tag in re.findall(r'<link rel="canonical"[^>]*>|<meta name="description"[^>]*>', head_off):
                self.assertIn(tag, head_on, path)
            # Indexable as today: no "noindex" where today has none.
            self.assertEqual('name="robots"' in head_on, 'name="robots"' in head_off, path)
            article = _text(on).split("BACK TO TOP")[0]
            card = re.search(r'<section class="pw-card pw-legal">(.*)</section>\s*<footer', off, flags=re.S).group(1)
            words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", card)).split())
            self.assertIn(words, article, path)


class AMissingPageTests(_On, unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        # The site's own departments, open.
        category_pages.set_tree_for_tests(None)
        self.addCleanup(category_pages.set_tree_for_tests, category_pages.NO_PAGES)

    def test_it_is_dressed_as_the_others_and_leads_on(self) -> None:
        for path in ("/no-such-page", "/uk/no-such-kind/", "/department/no-such"):
            with self.subTest(path=path):
                status, headers, page = _call(path)
                self.assertEqual(status, "404 Not Found")
                self.assertIn("<title>Page not found — PicWise</title>", page)
                self.assertIn('name="robots" content="noindex', page)
                markup = _markup(page)
                self.assertIn("pw-search-input", markup)
                self.assertIn("The page you requested could not be found.", _text(page))
                self.assertIn("Browse by department", _text(page))
                self.assertIn('class="pw-kind-choice" href="/uk/furniture/"', markup)
                self.assertNotIn("pw-legal", markup)

    def test_a_file_a_scanner_asks_for_gets_the_small_page(self) -> None:
        for path in ("/wp-login.php", "/.env", "/uk/x.html"):
            status, _headers, page = _call(path)
            self.assertEqual(status, "404 Not Found", path)
            self.assertLess(len(page), 8000, path)


class TheKindFactsTests(unittest.TestCase):
    def test_link_words(self) -> None:
        self.assertEqual(home_store_facts._link_words("Kettles"), "See kettles")
        self.assertEqual(home_store_facts._link_words("TVs"), "See TVs")
        self.assertEqual(home_store_facts._link_words("PC cases"), "See PC cases")

    def test_a_search_that_fails_or_shows_nothing_leaves_its_kind_out(self) -> None:
        departments = home_store.Departments(
            groups=(), kinds={"kitchen": (home_store.DeptKind(kind="kettle", name="Kettles", query="kettle", drawing=""),
                                          home_store.DeptKind(kind="toaster", name="Toasters", query="toaster", drawing=""))}
        )

        def search(query: str):
            if query == "kettle":
                raise RuntimeError("fixture")
            return None

        facts = home_store_facts.work_out_kind_facts(departments=departments, search=search, prepared_at=None)
        self.assertEqual(facts.kinds, {})


if __name__ == "__main__":
    unittest.main()
