"""The price check page (`picwise_surface.price_check`, 28 December 2026): counted by the cards' own rule, told with its day.

Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_providers.price_history import DOWN, SAME, UP, PriceNote, PriceRun  # noqa: E402
from picwise_surface import price_check, seo  # noqa: E402
from picwise_surface.category_facts import Listed  # noqa: E402
from picwise_surface.category_pages import open_page  # noqa: E402
from picwise_surface.price_check import render_price_check, work_out  # noqa: E402
from api.index import app  # noqa: E402

NIGHT = date(2026, 12, 28)
WHEN = datetime(2026, 12, 28, 4, 30, tzinfo=timezone.utc)


def _runs(*prices: tuple[int, int]) -> tuple[PriceRun, ...]:
    """Runs of (nights, pence), oldest first, the last ending tonight."""
    found, end = [], NIGHT
    for nights, pence in reversed(prices):
        found.append(PriceRun(end - timedelta(days=nights - 1), end, nights, pence, "GBP"))
        end -= timedelta(days=nights)
    return tuple(reversed(found))


def _note(*prices: tuple[int, int]) -> PriceNote:
    runs = _runs(*prices)
    if len(runs) == 1:
        return PriceNote(SAME, NIGHT, "GBP", nights=runs[0].nights, runs=runs)
    change = runs[-1].pence - runs[-2].pence
    return PriceNote(DOWN if change < 0 else UP, NIGHT, "GBP", change_pence=abs(change), since=runs[-1].start, runs=runs)


class _Notes:
    night = NIGHT

    def __init__(self, notes: dict[str, PriceNote]) -> None:
        self.notes = notes

    def note(self, shop: object, product_id: object, *, currency: str = "") -> PriceNote | None:
        return self.notes.get(str(product_id))


def _product(number: int, *, shop: str = "Fixture Store", kind: str = "sofa", pence: int = 10000, title: str = "") -> tuple[SimpleNamespace, frozenset[str]]:
    return (
        SimpleNamespace(provider_product_id=f"p{number}", title=title or f"Fixturon {kind} {number}", price_text=f"{pence / 100:.2f}", currency="GBP",
                        image_url="https://fixture.example.invalid/a.jpg", raw={"merchant_name": shop}),
        frozenset({kind}),
    )


def _check(*more: tuple[tuple[SimpleNamespace, frozenset[str]], PriceNote], found: tuple = ()):
    """300 sofas: 120 fell from £200 to £150, 90 rose from £100 to £110, the rest stood; and `more`."""
    products, notes = [], {}
    for number in range(300):
        note = _note((10, 20000), (5, 15000)) if number < 120 else _note((20, 10000), (3, 11000)) if number < 210 else _note((30, 9000))
        product = _product(number, shop=f"Fixture Store {number % 40}", pence=note.runs[-1].pence)
        products.append(product)
        notes[product[0].provider_product_id] = note
    for product, note in more:
        products.append(product)
        notes[product[0].provider_product_id] = note
    return work_out(products, _Notes(notes), prepared_at=WHEN, found=found)


def _listed(number: int, title: str, now: float, before: float, *, shop: str = "One Shop", page: str = "sofas") -> tuple[object, Listed]:
    """A fall as a category's page holds it, with its page."""
    return open_page(page), Listed(
        product_id=f"p{number}", title=title, price=f"£{now:,.2f}", amount=now, shop=shop, image="https://fixture.example.invalid/a.jpg",
        fall_pence=round(100 * (before - now)), since=date(2026, 12, 24),
    )


class CountingTests(unittest.TestCase):
    def test_what_came_down_and_what_went_up(self) -> None:
        check = _check()
        self.assertEqual((check.products, check.down, check.up, check.back, check.shops), (300, 120, 90, 0, 40))
        sofas = check.departments[0]
        self.assertEqual((sofas.name, sofas.products, sofas.down, sofas.up, sofas.fall, sofas.rise), ("Furniture", 300, 120, 90, 25.0, 10.0))

    def test_a_price_that_rose_first_is_counted_as_brought_back_and_not_listed(self) -> None:
        rose_first = _note((9, 8000), (8, 16000), (4, 8000))
        found = (_listed(900, "Rose First Sofa", 80, 160), _listed(0, "Fixturon sofa 0", 150, 200))
        check = _check((_product(900, pence=8000, title="Rose First Sofa"), rose_first), found=found)
        self.assertEqual((check.down, check.back), (121, 1))
        self.assertEqual([fall.item.title for fall in check.falls], ["Fixturon sofa 0"])

    def test_the_list_holds_the_largest_a_few_of_a_shop_and_of_a_kind_and_none_too_good(self) -> None:
        found = (
            _listed(901, "Half Price Sofa", 60, 120),
            _listed(901, "Half Price Sofa", 60, 120, page="2-seater-sofas"),
            _listed(902, "Too Good Sofa", 10, 900),
            _listed(903, "Under Ten Pounds", 9, 15),
            _listed(904, "A Third Off Sofa", 60, 90),
            _listed(905, "Third Of Its Kind", 60, 80),
            _listed(906, "A Table", 60, 70, page="coffee-tables"),
            _listed(907, "Fourth Of Its Shop", 60, 65, page="office-chairs"),
        )
        check = _check(found=found)
        self.assertEqual([fall.item.title for fall in check.falls], ["Half Price Sofa", "A Third Off Sofa", "A Table"])
        self.assertEqual([fall.page.slug for fall in check.falls], ["sofas", "sofas", "tables"])

    def test_a_few_shops_that_made_most_of_the_falls_are_named(self) -> None:
        self.assertEqual(_check().down_shops, ())
        sale = [(_product(1000 + i, shop="Large Sale Store", pence=9000), _note((9, 12000), (4, 9000))) for i in range(200)]
        check = _check(*sale)
        self.assertEqual(check.down_shops[0], ("Large Sale Store", 200))
        page = " ".join(unescape(re.sub(r"<[^>]+>", " ", render_price_check(check))).split())
        self.assertIn("A few shops move these figures: 64% of the falls are at Large Sale Store (200), Fixture Store 0 (3) and Fixture Store 1 (3).", page)

    def test_too_few_changes_make_no_page(self) -> None:
        products = [_product(number) for number in range(400)]
        self.assertIsNone(work_out(products, _Notes({p.provider_product_id: _note((30, 10000)) for p, _kinds in products}), prepared_at=WHEN))


class KeepingTests(unittest.TestCase):
    """Worked out once for a catalogue, and again when it was asked for before the categories' falls were all there."""

    def test_again_only_with_more_falls_found(self) -> None:
        prepared = SimpleNamespace(prepared_at=WHEN, products=(), kinds=(), non_new=())
        asked: list[int] = []
        found: list[object] = []
        with patch.dict(price_check._KEPT, {"when": None, "pages": 0, "check": None}), patch.dict(
            "picwise_providers.state._PREPARED_STATE", {"prepared": prepared}
        ), patch("picwise_providers.state._is_fresh", return_value=True), patch.object(
            price_check, "notes_for_catalogue", return_value=_Notes({})
        ), patch.object(price_check, "_found", side_effect=lambda: tuple(found)), patch.object(
            price_check, "work_out", side_effect=lambda *_args, found, **_more: asked.append(len(found))
        ):
            price_check.refresh_price_check()
            price_check.refresh_price_check()
            found.extend([object(), object()])
            price_check.refresh_price_check()
            price_check.refresh_price_check()
        self.assertEqual(asked, [0, 2])


class PageTests(unittest.TestCase):
    def setUp(self) -> None:
        rose_first = [(_product(800 + i, pence=8000), _note((9, 8000), (8, 16000), (4, 8000))) for i in range(30)]
        self.html = render_price_check(_check(*rose_first, found=(_listed(0, "Fixturon sofa 0", 150, 200), _listed(1, "Fixturon sofa 1", 150, 200))))
        self.words = " ".join(unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|svg)\b.*?</\1>", " ", self.html, flags=re.S))).split())

    def test_every_figure_is_said_with_its_day(self) -> None:
        self.assertIn("150 of the 330 products it follows in 41 shops cost less than the last price their shop kept for a week or more. 90 cost more.", self.words)
        self.assertIn("Updated 28 December 2026", self.words)
        self.assertIn("30 of the 150 falls (20%) only bring back a price", self.words)
        self.assertIn("Furniture 330 150 25% 90 10%", self.words.replace("  ", " "))
        self.assertIn("was £200.00, 25% less since 24 December", self.words)

    def test_its_links_to_shops_are_marked_and_say_who_earns(self) -> None:
        for link in re.findall(r'<a href="/out/feed[^>]*>', self.html):
            self.assertIn('rel="nofollow sponsored noopener"', link)
        self.assertIn("PicWise earns a commission from some shops", self.words)

    def test_it_leads_to_the_pages_of_the_kinds(self) -> None:
        self.assertIn('<a class="pw-pc-more" href="/uk/sofas/">All sofas</a>', self.html)
        self.assertIn('<th scope="row"><a href="/uk/furniture/">Furniture</a></th>', self.html)

    def test_black_fridays_figures_are_one_count_told_with_its_days(self) -> None:
        self.assertIn("Was Black Friday cheaper?", self.words)
        figures = {"before": "2026-11-20", "friday": "2026-11-27", "until": "2026-11-30", "now": "2026-12-27", "products": 1000, "shops": 40,
                   "cheaper": 40, "dearer": 30, "shops_cheaper": 9, "shops_dearer": 5, "typical_fall": 6.6, "kept": 30,
                   "now_cheaper": 60, "now_same": 910, "now_dearer": 30}
        words = " ".join(unescape(re.sub(r"<[^>]+>", " ", price_check._black_friday_html(figures))).split())
        self.assertIn("We followed 1,000 products in 40 shops from 20 November. At their lowest price from Black Friday to Cyber Monday, 4% cost less "
                      "than a week earlier and 3% cost more.", words)
        self.assertIn("The typical cut was 7%, and 9 of the 40 shops made one.", words)
        self.assertNotIn("at one shop", words)
        # One shop's new price list is not told as what the market did, nor a week before as the day every sale began.
        figures.update(dearer_first_shop=25, sooner={"from": "2026-11-13", "shops": 30, "shops_cheaper": 14})
        words = " ".join(unescape(re.sub(r"<[^>]+>", " ", price_check._black_friday_html(figures))).split())
        self.assertIn("4% cost less than a week earlier and 3% cost more, 25 of those 30 at one shop. The rest did not change.", words)
        self.assertIn("Some had begun sooner: of the 30 shops followed since 13 November, 14 had cut a price by Cyber Monday.", words)
        self.assertIn("4% cost less 93% the same 3% cost more", words)
        self.assertIn("On 27 December, 75% of the products that were cut still cost that or less, and 91% of all the products cost what they had on Black Friday.", words)
        self.assertIn("The largest chains are not among the shops PicWise reads.", words)
        self.assertEqual(price_check._black_friday_html(None), "")

    def test_the_kept_figures_add_up(self) -> None:
        kept = price_check._black_friday()
        self.assertEqual(kept["now_cheaper"] + kept["now_same"] + kept["now_dearer"], kept["products"])
        self.assertLessEqual(kept["kept"], kept["cheaper"])
        self.assertLessEqual(kept["shops_cheaper"], kept["shops"])
        self.assertLessEqual(kept["dearer_first_shop"], kept["dearer"])
        self.assertLessEqual(kept["sooner"]["shops_cheaper"], kept["sooner"]["shops"])

    def test_the_january_sales_are_one_count_told_with_its_day(self) -> None:
        self.assertIn("Are the January sales cheaper than Black Friday?", self.words)
        figures = {"friday": "2026-11-27", "until": "2026-11-30", "before_christmas": "2026-12-18", "now": "2026-12-29", "products": 1000, "shops": 40,
                   "cheaper": 50, "cheaper_first_shop": 30, "dearer": 20, "dearer_first_shop": 10,
                   "since_christmas": {"shops": 45, "shops_cheaper": 12, "shops_dearer": 7},
                   "departments": [["furniture", 600, 45, 3], ["car-tyres", 300, 90, 120], ["fashion", 400, 1, 0], ["no-such", 9, 1, 1]]}
        told = lambda night: " ".join(unescape(re.sub(r"<[^>]+>", " ", price_check._january_html(figures, night))).split())  # noqa: E731
        words = told(date(2026, 12, 30))
        self.assertIn("For most things, no. On 29 December we checked 1,000 products in 40 shops against their lowest price from Black Friday to Cyber "
                      "Monday. 5% cost less, 30 of those 50 at one shop, and 2% cost more. The rest cost the same.", words)
        self.assertIn("5% cost less 93% the same 2% cost more", words)
        self.assertIn("Of the 45 shops followed since 18 December, a week before Christmas, 12 had lowered a price by then and 7 had raised one.", words)
        # A department's own line, a share under one in two hundred said as such; no line of a department the site has not.
        self.assertIn("Furniture 600 45 8% 3 <1% Car tyres 300 90 30% 120 40% Fashion & shoes 400 1 <1% 0 0%", words)
        self.assertNotIn("no-such", words)
        self.assertIn("The largest chains are not among the shops PicWise reads.".lower(), words.lower())
        # How many shops stood still, and how many of each trade moved a price, where they were counted.
        figures["since_christmas"].update(shops_still=30, trades=[["toys-games", 15, 0, 0], ["furniture", 17, 2, 3], ["no-such", 1, 1, 1]])
        words = told(date(2026, 12, 30))
        self.assertIn("a week before Christmas, 30 had not changed a single price by then. 12 had lowered one and 7 had raised one.", words)
        self.assertIn("Shops, 18 December to 29 December Followed Lowered a price Raised a price Toys & games 15 0 0 Furniture 17 2 3", words)
        # Three weeks after they were counted last they are told as what they were.
        self.assertTrue(told(date(2027, 1, 19)).startswith("Are the January sales cheaper"))
        self.assertTrue(told(date(2027, 1, 20)).startswith("Were the January sales cheaper"))
        self.assertEqual(price_check._january_html(None, date(2026, 12, 30)), "")

    def test_the_page_opens_with_the_seasons_question_while_it_is_one(self) -> None:
        def read(night: date) -> tuple[list[str], str]:
            page = render_price_check(replace(_check(), night=night)).split("</style>", 1)[1]
            page = page[page.index('<header class="pw-gp-head">'):]
            headings = [unescape(re.sub(r"<[^>]+>", "", found)) for found in re.findall(r"<h[12]\b[^>]*>(.*?)</h[12]>", page, re.S)]
            head = page.split("</header>", 1)[0]
            return headings, " ".join(unescape(re.sub(r"<[^>]+>", " ", head)).split())

        counted = date.fromisoformat(price_check._january_sales()["now"])
        headings, head = read(counted)
        # Its answer is right under it, once; the thirty nights come after it, whole.
        self.assertEqual(headings[:3], ["Are the January sales cheaper than Black Friday?", "The January sales by department", "UK price check: the last 30 nights"])
        self.assertRegex(head, r"^Are the January sales cheaper than Black Friday\? For (most|some) things.* cost less .* the same .* cost more Updated ")
        self.assertEqual(self.html.count("against their lowest price from Black Friday to Cyber Monday"), 1)
        self.assertEqual(self.html.count('class="pw-pc-bars"'), 1)
        headings, head = read(counted + timedelta(days=60))
        self.assertEqual(headings[:2], ["UK price check: the last 30 nights", "Were the January sales cheaper than Black Friday?"])
        self.assertIn("cost less than the last price their shop kept", head)

    def test_the_title_asks_the_seasons_question_while_it_is_one(self) -> None:
        def head(night: date) -> tuple[str, str]:
            page = render_price_check(replace(_check(), night=night))
            return (re.search(r"<title>(.*?)</title>", page).group(1), unescape(re.search(r'<meta name="description" content="([^"]*)"', page).group(1)))

        kept = price_check._january_sales()
        counted = date.fromisoformat(kept["now"])
        title, says = head(counted)
        self.assertEqual(title, "Are the January sales cheaper than Black Friday? UK price check — PicWise")
        self.assertIn(f"of {kept['products']:,} products in {kept['shops']:,} UK shops cost less than on Black Friday", says)
        self.assertLess(len(says), 200)
        title, says = head(counted + timedelta(days=60))
        self.assertEqual(title, "UK price check: what shops\u2019 prices did in 30 nights — PicWise")
        self.assertIn("120 prices came down and 90 went up", says)
        # What the prices did since Black Friday is told once: above, not again under Black Friday's own figures.
        self.assertNotIn("Waiting cost little", self.words)

    def test_the_was_prices_are_one_count_told_with_what_it_cannot_see(self) -> None:
        told = lambda held: " ".join(unescape(re.sub(r"<[^>]+>", " ", price_check._was_html(held))).split())  # noqa: E731
        held = {"from": "2026-11-12", "seen_by": "2026-11-26", "now": "2026-12-31", "products": 1000, "shops": 12, "shops_seen": 10, "charged": 20, "charged_most_of_one": 15,
                "between": 80, "never_dearer": 900, "shops_of_10": 9, "shops_none_ever": 6}
        words = told(held)
        for said in ("Did it really cost the \u201cwas\u201d price? Hardly ever, on the nights we saw it. On 31 December, 12 of the UK shops PicWise reads gave a higher price beside the one to "
                     "pay for 1,000 products, all followed since before Black Friday.", "20 of them, one in 50, had cost that much on any of those nights. One shop accounts for 15 of them.",
                     "At 6 of the 9 shops with ten or more of these products, not one had.", "900 had not cost more on any of them than they did on 31 December.",
                     "90% not dearer on any night we saw it", "2% at the \u201cwas\u201d price on some night", "from the first night we saw it, 12 November to 26 November: a shop may have charged the "
                     "higher price before that, and this count cannot see it.", "at 10 of the shops a few pages were opened and show it crossed out", "This count names no shop."):
            with self.subTest(said=said):
                self.assertIn(said, words)
        # A letter leads straight to it: the address is given out, so it stays.
        self.assertIn('id="was-prices"', price_check._was_html(held))
        # No line for a department, where one shop may hold most of it, and no link to one.
        self.assertNotIn("<table", price_check._was_html(held))
        self.assertNotIn("<a ", price_check._was_html(held))
        self.assertNotIn("accounts for", told({**held, "charged_most_of_one": 9}))
        for charged, lead in ((60, "Seldom"), (300, "Mostly not"), (700, "Mostly, yes")):
            with self.subTest(charged=charged):
                self.assertIn(f"{lead}, on the nights we saw it.", told({**held, "charged": charged, "never_dearer": 1000 - charged}))
        self.assertIn("0 of them had cost", told({**held, "charged": 0, "charged_most_of_one": 0, "never_dearer": 920}))
        self.assertEqual((price_check._was_html(None), price_check._was_html({"products": 0})), ("", ""))

    def test_the_kept_was_prices_add_up(self) -> None:
        kept = price_check._was_prices()
        self.assertEqual(kept["products"], kept["charged"] + kept["between"] + kept["never_dearer"])
        self.assertLessEqual(kept["charged_most_of_one"], kept["charged"])
        self.assertLessEqual(kept["shops_none_ever"], kept["shops_of_10"])
        self.assertLessEqual(kept["shops_of_10"], kept["shops"])
        self.assertLessEqual(kept["shops_seen"], kept["shops"])
        self.assertLess(date.fromisoformat(kept["from"]), date.fromisoformat(kept["seen_by"]))
        self.assertLess(date.fromisoformat(kept["seen_by"]), date.fromisoformat(kept["now"]))

    def test_the_kept_january_figures_add_up(self) -> None:
        kept = price_check._january_sales()
        self.assertLessEqual(kept["cheaper"] + kept["dearer"], kept["products"])
        self.assertLessEqual(kept["cheaper_first_shop"], kept["cheaper"])
        self.assertLessEqual(kept["dearer_first_shop"], kept["dearer"])
        since = kept["since_christmas"]
        self.assertLessEqual(max(since["shops_cheaper"], since["shops_dearer"]), since["shops"])
        self.assertLessEqual(since["shops_still"] + max(since["shops_cheaper"], since["shops_dearer"]), since["shops"])
        self.assertGreaterEqual(since["shops_still"] + since["shops_cheaper"] + since["shops_dearer"], since["shops"])
        _kinds, names = price_check._departments()
        for slug, shops, lowered, raised in since["trades"]:
            self.assertIn(slug, names)
            self.assertLessEqual(max(lowered, raised), shops)
            self.assertLessEqual(shops, since["shops"])
        for slug, whole, less, more in kept["departments"]:
            self.assertIn(slug, names)
            self.assertLessEqual(less + more, whole)
        # The total leaves the tyres out; the products of no department are in it and in no line.
        lines = {slug: whole for slug, whole, _less, _more in kept["departments"]}
        self.assertLessEqual(sum(lines.values()) - lines[kept["apart"]], kept["products"])

    def test_it_promises_nothing(self) -> None:
        for word in ("best", "cheapest in the uk", "hurry", "deal", "comparison"):
            with self.subTest(word=word):
                self.assertNotRegex(self.words.lower().split("picwise is")[0], rf"\b{word}\b")


class FileTests(unittest.TestCase):
    """The figures by department as a file (31/12/2026): what is on the page, for whoever would rather count than copy."""

    def _rows(self, january: object = None) -> list[dict[str, str]]:
        with patch.object(price_check, "_january_sales", return_value=january):
            return list(csv.DictReader(io.StringIO(price_check.price_check_csv(_check()))))

    def test_it_holds_the_pages_own_counts(self) -> None:
        rows = self._rows()
        self.assertEqual([row["department"] for row in rows], ["Furniture", "All products"])
        first = {name: rows[0][name] for name in ("measure", "counted", "from", "to", "followed", "lower", "higher", "median_fall_percent", "median_rise_percent")}
        self.assertEqual(first, {"measure": "Prices in the last 30 nights", "counted": "products", "from": "2026-11-29", "to": "2026-12-28", "followed": "300",
                                 "lower": "120", "higher": "90", "median_fall_percent": "25", "median_rise_percent": "10"})
        self.assertEqual((rows[1]["followed"], rows[1]["lower"], rows[1]["higher"], rows[1]["median_fall_percent"]), ("300", "120", "90", ""))
        # Each row says where it comes from, so a table that was cut out of it still does.
        for row in rows:
            self.assertEqual(row["source"], f"PicWise UK price check, 28 December 2026, {seo.canonical_url('/uk-price-check')}")

    def test_the_sales_and_the_shops_with_them(self) -> None:
        january = json.loads(price_check._JANUARY.read_text(encoding="utf-8"))
        rows = self._rows(january)
        by = {(row["counted"], row["measure"].split()[0], row["department"]): row for row in rows}
        _slug, followed, lower, higher = next(row for row in january["departments"] if row[0] == "furniture")
        furniture = by["products", "January", "Furniture"]
        self.assertEqual((furniture["followed"], furniture["lower"], furniture["higher"], furniture["from"], furniture["to"]),
                         (str(followed), str(lower), str(higher), january["friday"], january["now"]))
        whole = by["products", "January", "All but car tyres"]
        self.assertEqual((whole["followed"], whole["lower"], whole["higher"]), tuple(str(january[name]) for name in ("products", "cheaper", "dearer")))
        # The table's lines, the tyres' apart, add up to the line under them.
        parts = [row for key, row in by.items() if key[:2] == ("products", "January") and key[2] not in ("All but car tyres", "Car tyres")]
        self.assertLessEqual(sum(int(row["lower"]) for row in parts), int(whole["lower"]))
        shops = by["shops", "Shops", "All but car tyres"]
        self.assertEqual((shops["followed"], shops["lower"], shops["from"]), (str(january["since_christmas"]["shops"]), str(january["since_christmas"]["shops_cheaper"]), january["before_christmas"]))

    def test_no_shop_and_no_product_is_named(self) -> None:
        text = price_check.price_check_csv(_check())
        self.assertNotIn("Fixture Store", text)
        self.assertNotIn("Fixturon", text)
        self.assertNotIn("\u00a3", text)

    def test_the_page_leads_to_it_and_says_it_to_the_search_of_data_sets(self) -> None:
        with patch.object(price_check, "declares_to_google", return_value=True):
            html = render_price_check(_check())
        self.assertIn('<a href="/uk-price-check.csv" download>The figures by department for a spreadsheet (CSV)</a>', html)
        said = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
        page, table = said["@graph"]
        self.assertEqual((page["@type"], table["@type"]), ("WebPage", "Dataset"))
        self.assertEqual(table["distribution"]["contentUrl"], seo.canonical_url("/uk-price-check.csv"))
        self.assertTrue(50 <= len(table["description"]) <= 5000)
        self.assertEqual(table["temporalCoverage"], "2026-11-29/2026-12-28")
        with patch.object(price_check, "declares_to_google", return_value=False):
            self.assertNotIn("ld+json", render_price_check(_check()))


class AddressTests(unittest.TestCase):
    """Its page, its line in the sitemap and its link in the footer: all three on the nights it is worked out, none on the others."""

    def _site(self, check: object) -> dict[str, tuple[str, str]]:
        found = {}
        with patch.dict(price_check._KEPT, {"when": WHEN if check else None, "check": check}), patch(
            "picwise_providers.state.loaded_prepared_at", return_value=WHEN
        ), patch("picwise_app.routes.home_store_on", return_value=True):
            for path in ("/uk-price-check", "/sitemap.xml", "/about", "/new-pages.xml"):
                said: list[str] = []
                body = b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "wsgi.url_scheme": "https",
                                     "SERVER_NAME": "localhost", "SERVER_PORT": "443", "wsgi.input": io.BytesIO(b"")},
                                    lambda status, headers, said=said: said.append(status)))
                found[path] = (said[0], body.decode("utf-8"))
        return found

    def test_a_night_with_its_figures(self) -> None:
        site = self._site(_check())
        self.assertEqual(site["/uk-price-check"][0], "200 OK")
        self.assertIn("UK price check: the last 30 nights", site["/uk-price-check"][1])
        self.assertIn("/uk-price-check</loc><lastmod>2026-12-28</lastmod>", site["/sitemap.xml"][1])
        self.assertIn('href="/uk-price-check"', site["/uk-price-check"][1])
        # First in the feed that search engines are told of, by the title and the words of the page, with the night of its figures.
        entry = re.search(r"<entry>(.*?)</entry>", site["/new-pages.xml"][1], re.S).group(1)
        self.assertIn("<id>https://picwise.subby.cloud/uk-price-check</id>", entry)
        self.assertIn("<updated>2026-12-28T00:00:00Z</updated>", entry)
        title = re.search(r"<title>(.*?)</title>", site["/uk-price-check"][1]).group(1)
        self.assertIn(f"<title>{title}</title>", entry)
        self.assertNotIn("/uk-price-check", self._site(None)["/new-pages.xml"][1])

    def test_the_home_page_is_second_in_the_feed_once_its_facts_are_worked_out(self) -> None:
        # It leads to every department: Google's reader, told of the feed, comes to it again.
        without = self._site(_check())["/new-pages.xml"][1]
        self.assertNotIn("<id>https://picwise.subby.cloud/</id>", without)
        with patch("picwise_surface.store_pages.current_home_facts", return_value=SimpleNamespace(prepared_at=WHEN)):
            site = self._site(_check())
        entries = re.findall(r"<entry>(.*?)</entry>", site["/new-pages.xml"][1], re.S)
        self.assertIn("<id>https://picwise.subby.cloud/uk-price-check</id>", entries[0])
        self.assertIn("<id>https://picwise.subby.cloud/</id>", entries[1])
        self.assertIn(f"<updated>{WHEN.date().isoformat()}T00:00:00Z</updated>", entries[1])
        self.assertIn("<title>PicWise", entries[1])
        # And in the sitemap with its night, which without its facts is not said.
        self.assertIn(f"<loc>https://picwise.subby.cloud/</loc><lastmod>{WHEN.date().isoformat()}</lastmod>", site["/sitemap.xml"][1])
        self.assertIn("<loc>https://picwise.subby.cloud/</loc></url>", self._site(_check())["/sitemap.xml"][1])

    def test_the_file_is_one_to_keep_and_no_page_of_googles(self) -> None:
        for check, method in ((_check(), "GET"), (_check(), "HEAD"), (None, "GET")):
            said: dict = {}
            with patch.dict(price_check._KEPT, {"when": WHEN if check else None, "check": check}), patch(
                "picwise_providers.state.loaded_prepared_at", return_value=WHEN
            ), patch("picwise_app.routes.home_store_on", return_value=True), patch("picwise_app.routes.price_check_now", return_value=check):
                body = b"".join(app({"REQUEST_METHOD": method, "PATH_INFO": "/uk-price-check.csv", "QUERY_STRING": "", "wsgi.url_scheme": "https",
                                     "SERVER_NAME": "localhost", "SERVER_PORT": "443", "wsgi.input": io.BytesIO(b"")},
                                    lambda status, headers, said=said: said.update(status=status, headers=dict(headers))))
            if check is None:
                self.assertEqual(said["status"], "404 Not Found")
                continue
            self.assertEqual((said["status"], said["headers"]["Content-Type"]), ("200 OK", "text/csv; charset=utf-8"))
            self.assertEqual(said["headers"]["Content-Disposition"], 'attachment; filename="picwise-uk-price-check-2026-12-28.csv"')
            self.assertIn("noindex", said["headers"]["X-Robots-Tag"])
            self.assertEqual(body.startswith(b"measure,counted,from,to,department,"), method == "GET")

    def test_a_search_for_the_sales_leads_here(self) -> None:
        for query, there in (("january sales", True), ("Boxing Day sale", True), ("deals", True), ("sofa sale", False), ("sale", True), ("sail", False)):
            for check in (_check(), None):
                said: list[tuple[str, dict[str, str]]] = []
                with patch.dict(price_check._KEPT, {"when": WHEN if check else None, "check": check}), patch(
                    "picwise_providers.state.loaded_prepared_at", return_value=WHEN
                ), patch("picwise_app.routes.home_store_on", return_value=True):
                    b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/search", "QUERY_STRING": "q=" + query.replace(" ", "+"), "wsgi.url_scheme": "https",
                                  "SERVER_NAME": "localhost", "SERVER_PORT": "443", "wsgi.input": io.BytesIO(b"")},
                                 lambda status, headers: said.append((status, dict(headers)))))
                leads = there and check is not None
                self.assertEqual(said[0][0], "302 Found" if leads else "200 OK", query)
                self.assertEqual(said[0][1].get("Location"), "/uk-price-check" if leads else None, query)

    def test_a_worker_that_has_not_come_to_it_works_it_out_for_the_search(self) -> None:
        said: list[tuple[str, dict[str, str]]] = []
        kept = {"when": None, "pages": 0, "check": None}
        with patch.dict(price_check._KEPT, kept), patch("picwise_providers.state.loaded_prepared_at", return_value=WHEN), patch(
            "picwise_app.routes.home_store_on", return_value=True
        ), patch.object(price_check, "refresh_price_check", side_effect=lambda: price_check._KEPT.update(when=WHEN, pages=0, check=_check())) as work:
            b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/search", "QUERY_STRING": "q=black+friday+deals", "wsgi.url_scheme": "https",
                          "SERVER_NAME": "localhost", "SERVER_PORT": "443", "wsgi.input": io.BytesIO(b"")},
                         lambda status, headers: said.append((status, dict(headers)))))
        self.assertEqual((said[0][0], said[0][1].get("Location"), work.call_count), ("302 Found", "/uk-price-check", 1))

    def test_a_night_without_them(self) -> None:
        site = self._site(None)
        self.assertEqual(site["/uk-price-check"][0], "404 Not Found")
        self.assertNotIn("uk-price-check", site["/sitemap.xml"][1])


if __name__ == "__main__":
    unittest.main()
