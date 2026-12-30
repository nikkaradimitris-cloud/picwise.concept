"""The words of asking and of buying in a search (30 December 2026): "sofa next day delivery", "which drill should i buy"."""
from __future__ import annotations

import csv
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from api.index import app as wsgi_app  # noqa: E402
from picwise_nlu.shop_talk import asks_of_the_buying, without_shop_talk  # noqa: E402
from picwise_providers.awin_adapter import clear_awin_feed_parse_cache  # noqa: E402
from picwise_providers.state import clear_provider_feed_pipeline_cache  # noqa: E402
from tests.test_picwise_brands import HEADER, _rows  # noqa: E402


class WithoutShopTalkTests(unittest.TestCase):
    def test_what_asks_is_set_aside(self) -> None:
        for typed, wanted in (
            ("which drill should i buy", "drill"), ("what is the best drill", "drill"), ("where can i buy a cheap sofa", "cheap sofa"),
            ("i need a new kettle", "kettle"), ("i am looking for a desk", "desk"), ("show me grey sofas", "grey sofas"), ("how much is a washing machine", "washing machine"),
            ("tv price comparison", "tv"), ("sofa beds for sale near me", "sofa beds"), ("price of iphone 17", "iphone 17"), ("order perfume online", "perfume online"), ("bed frame only", "bed frame"),
            ("best drill for home use", "best drill"), ("best laptop 2026", "best laptop"), ("top 10 headphones", "headphones"), ("washing machine for the home", "washing machine"),
            ("i want a new balance trainer", "new balance trainer"), ("hi i need a sofa", "sofa"), ("hello where can i buy a drill", "drill"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(without_shop_talk(typed), (wanted, ()))

    def test_a_sale_is_none_of_the_things(self) -> None:
        for typed, wanted in (
            ("january sales sofa", "sofa"), ("sofa clearance", "sofa"), ("boxing day sale tv", "tv"), ("black friday tv deals", "tv deals"), ("special offers perfume", "perfume"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(without_shop_talk(typed), (wanted, ()))

    def test_what_is_asked_of_the_buying_is_said_back(self) -> None:
        for typed, wanted, asked in (
            ("sofa next day delivery", "sofa", "next day delivery"), ("sofa with free delivery", "sofa", "free delivery"),
            ("sofa buy now pay later", "sofa", "buy now pay later"), ("interest free credit bed", "bed", "interest free credit"),
        ):
            with self.subTest(typed=typed):
                self.assertEqual(without_shop_talk(typed), (wanted, (asked,)))
                self.assertTrue(asks_of_the_buying(asked))

    def test_a_things_own_words_stay(self) -> None:
        for typed in (
            "need for speed ps5", "order of the phoenix", "after eight mints", "free delivery", "clearance", "sale", "credit card holder", "what size tv do i need",
            "christmas jumper", "summer dress", "boxing gloves", "delivery box", "new balance trainers", "finance book", "hi vis vest", "hi hats", "calendar 2027", "2026 diary", "home gym", "crop top 10",
        ):
            with self.subTest(typed=typed):
                self.assertEqual(without_shop_talk(typed), (typed, ()))
        self.assertFalse(asks_of_the_buying("black"))


class ShopTalkOnThePageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="")
        with handle:
            writer = csv.writer(handle)
            writer.writerow(HEADER)
            writer.writerows(_rows())
        cls.feed = handle.name
        cls.previous = {key: os.environ.pop(key, None) for key in ("AWIN_FEED_FILE", "AWIN_FEED_URL")}
        os.environ["AWIN_FEED_FILE"] = cls.feed
        clear_awin_feed_parse_cache()
        clear_provider_feed_pipeline_cache()

    @classmethod
    def tearDownClass(cls) -> None:
        os.environ.pop("AWIN_FEED_FILE", None)
        for key, value in cls.previous.items():
            if value is not None:
                os.environ[key] = value
        os.unlink(cls.feed)
        clear_awin_feed_parse_cache()
        clear_provider_feed_pipeline_cache()

    def _get(self, query: str) -> str:
        captured: dict[str, object] = {}
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/search", "QUERY_STRING": f"q={quote(query)}", "wsgi.input": io.BytesIO(b""), "wsgi.url_scheme": "https"}
        body = b"".join(wsgi_app(environ, lambda status, headers: captured.update(status=status)))
        self.assertEqual(captured["status"], "200 OK")
        return body.decode("utf-8")

    @staticmethod
    def _titles(page: str) -> list[str]:
        return re.findall(r'<h2 title="[^"]*" class="pw-card-title">([^<]*)</h2>', page)

    def test_a_question_finds_what_its_thing_finds(self) -> None:
        kettles = self._titles(self._get("kettle"))
        self.assertTrue(kettles)
        for typed in ("which kettle should i buy", "kettle clearance", "i need a new kettle", "Where can I buy a kettle?", "kettle price comparison"):
            with self.subTest(typed=typed):
                page = self._get(typed)
                self.assertEqual(self._titles(page), kettles)
                self.assertNotIn("could not match", page)

    def test_a_delivery_is_said_back(self) -> None:
        page = self._get("kettle next day delivery")
        self.assertEqual(self._titles(page), self._titles(self._get("kettle")))
        self.assertIn("next day delivery", page.split("could not match", 1)[1][:200])
        # What was typed is what the page quotes.
        self.assertIn("kettle next day delivery", page)


if __name__ == "__main__":
    unittest.main()
