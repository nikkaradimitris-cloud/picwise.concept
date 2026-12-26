"""A price written in a search ("laptop under £300", `picwise_search.price_words`; 26 December 2026).

Found that day on 366 searches as shoppers write them: each of the 17 with a budget answered nothing, or a wrong thing
("trainers under £50" the shoe "Under Armour", "£500 laptop" laptops of £2,000 with a 500 in their names).
"""
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_search.price_words import asked  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _cards, _text  # noqa: E402
from test_picwise_price_bar import _bar, _heading, _kettles, _prices  # noqa: E402

# search: (its words, from, up to)
_READ = {
    "laptop under £300": ("laptop", None, 300),
    "laptops under 300": ("laptops", None, 300),
    "best laptop under £500 uk": ("best laptop uk", None, 500),
    "under £300 for a laptop": ("laptop", None, 300),
    "£500 laptop": ("laptop", None, 500),
    "laptop £1k": ("laptop", None, 1000),
    "laptop for £500": ("laptop", None, 500),
    "laptop 500 pounds": ("laptop", None, 500),
    "mattress under 200 pounds": ("mattress", None, 200),
    "gaming laptop under £1,200.50": ("gaming laptop", None, 1200.5),
    "laptop for gaming with a budget of £800": ("laptop for gaming", None, 800),
    "laptop max £600": ("laptop", None, 600),
    "watch £300 or less": ("watch", None, 300),
    "dining table less than £200": ("dining table", None, 200),
    "sofa cheaper than 400": ("sofa", None, 400),
    "sofa 3 seater under £600": ("sofa 3 seater", None, 600),
    "phone under £200 sim free": ("phone sim free", None, 200),
    "laptop under £400 with 16gb ram": ("laptop with 16gb ram", None, 400),
    "air fryer up to 5l under £60": ("air fryer up to 5l", None, 60),
    "205/55 r16 under £60": ("205/55 r16", None, 60),
    "under armour trainers under £60": ("under armour trainers", None, 60),
    "nike air max 90 under £100": ("nike air max 90", None, 100),
    "in ear headphones under £50": ("in ear headphones", None, 50),
    "on cloud trainers under £100": ("on cloud trainers", None, 100),
    "gifts for women under £30": ("gifts for women", None, 30),
    "watch over £500": ("watch", 500, None),
    "watch £1,000 or more": ("watch", 1000, None),
    "watch £100+": ("watch", 100, None),
    "from £50 trainers": ("trainers", 50, None),
    "laptop between £300 and £500": ("laptop", 300, 500),
    "laptop between 300 and 500": ("laptop", 300, 500),
    "£100-200 watch": ("watch", 100, 200),
    "watches from £100 to £200": ("watches", 100, 200),
    "watch price range £100 to £200": ("watch", 100, 200),
    "laptop £1-2k": ("laptop", 1000, 2000),
    "laptop around £400": ("laptop", 320, 480),
    "watch for around the £150 mark": ("watch", 120, 180),
    "weighted blanket under £40": ("weighted blanket", None, 40),
}

# Not a price: a model, a size, a power, an age, a weight, and money that is itself the thing.
_AS_TYPED = (
    "laptop", "", "nike air max 90", "under armour trainers", "desk under 100 cm", "desk under 100cm wide",
    "desk under 120 wide", "tv under 65 inch", "tv under 50", "tv up to 43 inch", 'monitor under 27"', "monitor up to 144hz",
    "drill up to 20v", "between 2 and 4 seater sofa", "mattress between 20 and 30 cm", "necklace 18 to 20 inch",
    "led bulb 60w to 100w", "perfume 50-100ml", "205/55r16 tyres", "curtains 90 x 90", "hp 250 g9 laptop", "300 laptop",
    "jumper for women over 50", "15 pound weighted blanket", "weighted blanket under 20 pounds", "dumbbells 20 pounds",
    "iphone 17 pro max 256", "£1 coin holder", "£50 gift card", "under £20", "£20", "budget laptop",
)


class PriceWordsTests(unittest.TestCase):
    def test_a_written_price_leaves_the_words(self) -> None:
        for query, (words, low, high) in _READ.items():
            with self.subTest(query=query):
                self.assertEqual(tuple(asked(query)), (words, low, high))

    def test_other_numbers_stay_words(self) -> None:
        for query in _AS_TYPED:
            with self.subTest(query=query):
                self.assertEqual(tuple(asked(query)), (query, None, None))

    def test_junk_is_read_at_once(self) -> None:
        for junk in ("9" * 400, "£" * 400, "under " * 66, "1-" * 200, "£1,000," * 50, "for at " * 50 + "£5", " " * 399 + "1", "a " * 190 + "£5"):
            begun = time.perf_counter()
            asked(junk)
            self.assertLess(time.perf_counter() - begun, 0.25, junk[:20])


class WrittenPriceTests(_FeedMixin, unittest.TestCase):
    """The page of a search with a price in it is the price bar's page at that price."""

    def setUp(self) -> None:
        self._serve(_kettles())

    def test_the_answer_ends_at_the_written_price(self) -> None:
        page = _call("/search", {"q": "kettle under £40"})
        self.assertEqual(_heading(page), "Results for: kettle, up to £40, cheapest first")
        self.assertEqual(_prices(page), [8.0, 9.0, 11.0, 12.0])
        self.assertIn('value="40"', _bar(page))
        self.assertNotIn("pw-gone-note\"", page)
        # The box holds the search without its price, as after the bar; "More" keeps the price.
        self.assertIn('name="q" value="kettle"', page)
        self.assertIn("/search?q=kettle&amp;max=40&amp;shown=8", page)
        # As with the bar, no Recommended (owner, 2026-11-12).
        self.assertFalse([card for card in _cards(page) if "pw-card-recommended" in card])

    def test_the_same_answer_as_the_bar_s(self) -> None:
        for written, chosen in (("kettle under £40", {"max": "40"}), ("kettle over £50", {"min": "50"}), ("£30 to £80 kettle", {"min": "30", "max": "80"})):
            with self.subTest(written=written):
                self.assertEqual(
                    [_text(card) for card in _cards(_call("/search", {"q": written}))],
                    [_text(card) for card in _cards(_call("/search", {"q": "kettle", **chosen}))],
                )

    def test_an_address_from_outside_reads_it_too(self) -> None:
        self.assertEqual(_heading(_call("/", {"q": "kettle under £40"})), "Results for: kettle, up to £40, cheapest first")

    def test_the_bar_moved_wins(self) -> None:
        page = _call("/search", {"q": "kettle under £40", "max": "60"})
        self.assertEqual(_heading(page), "Results for: kettle, up to £60, cheapest first")

    def test_a_price_no_product_stands_at_is_said(self) -> None:
        for query, note in (
            ("kettle under £5", "Nothing up to £5 today. The cheapest here is £8."),
            ("kettle over £500", "Nothing from £500 today. The dearest here is £120."),
            ("kettle £15 to £20", "Nothing from £15 to £20 today. The next price up is £34."),
        ):
            with self.subTest(query=query):
                page = _call("/search", {"q": query})
                self.assertIn('<p class="pw-gone-note" role="status">', page)
                self.assertIn(note, _text(page))
                self.assertLess(page.index('<p class="pw-gone-note"'), page.index('<div class="pw-results-head">'))
                self.assertEqual(len(_cards(page)), 1)
        # The bar's own ends are the answer's: it offers no price to say this of.
        self.assertNotIn("Nothing up to", _text(_call("/search", {"q": "kettle", "max": "5"})))


if __name__ == "__main__":
    unittest.main()
