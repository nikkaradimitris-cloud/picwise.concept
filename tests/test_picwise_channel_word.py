"""The word of our own link passed on to Awin with a shop's button, behind its switch (28/12/2026).

The general manager's order, step 3, its second half (`docs/PICWISE_DAILY_WORK.md`): a button
pressed on the page one of our links led to (`?s=pin`) answers, with the switch on, with Awin's
address of the click carrying that word as Awin's click reference (`clickref=pin`), so that a
commission says which channel brought it. Pinned here: only a page of PicWise's own and only a word of
its channels count; any other page or word, an address that is not Awin's, or the switch off leaves the
shop's address exactly as the feed gives it; nothing of the visitor is passed on.

Every address is local test data.
"""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "deployment" / "server"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_app import channel_word  # noqa: E402
from picwise_surface import site_address  # noqa: E402

PRODUCT = "https://www.awin1.com/pclick.php?p=101&a=9&m=77"
LINK = "https://www.awin1.com/cread.php?awinmid=77&awinaffid=9&ued=https%3A%2F%2Fshop.example.invalid%2Fp%3Fid%3D5"
FIXTURE = ROOT / "tests" / "fixtures" / "provider_feed_local_test_fixture.csv"


class TheWordOfThePageTests(unittest.TestCase):
    def test_a_page_of_our_own_with_a_word_of_a_channel(self) -> None:
        own = "picwise.subby.cloud"
        self.assertEqual(channel_word.word_of_page("https://picwise.subby.cloud/uk/laptops/?s=pin", own), "pin")
        self.assertEqual(channel_word.word_of_page("https://picwise.subby.cloud/?s=IG&page=2", own), "ig")
        self.assertEqual(channel_word.word_of_page("https://picwise.subby.cloud/search?q=laptop&s=tt", own + ":443"), "tt")

    def test_any_other_page_or_word_gives_none(self) -> None:
        own = "picwise.subby.cloud"
        for referrer in (
            "https://picwise.subby.cloud/uk/laptops/",            # no word: the visitor moved on
            "https://picwise.subby.cloud/?s=07700900123",         # a word typed, of no channel
            "https://picwise.subby.cloud/?s=pin%20me",
            "https://www.pinterest.com/?s=pin",                   # another site's page
            "https://picwise.subby.cloud.example.invalid/?s=pin",  # a name that only begins as ours
            "not an address",
            "",
            None,
        ):
            with self.subTest(referrer=referrer):
                self.assertEqual(channel_word.word_of_page(referrer, own), "")
        self.assertEqual(channel_word.word_of_page("https://picwise.subby.cloud/?s=pin", ""), "")

    def test_the_channels_are_the_visits_counts_own(self) -> None:
        import count_searches

        self.assertEqual(channel_word.CHANNELS, count_searches.CHANNELS)


class TheClickReferenceTests(unittest.TestCase):
    def test_a_products_click_takes_the_word_at_its_end(self) -> None:
        self.assertEqual(channel_word.with_click_reference(PRODUCT, "pin"), PRODUCT + "&clickref=pin")

    def test_a_links_click_takes_it_before_its_destination(self) -> None:
        self.assertEqual(
            channel_word.with_click_reference(LINK, "ig"),
            "https://www.awin1.com/cread.php?awinmid=77&awinaffid=9&clickref=ig"
            "&ued=https%3A%2F%2Fshop.example.invalid%2Fp%3Fid%3D5",
        )

    def test_what_it_leaves_as_it_is(self) -> None:
        self.assertEqual(channel_word.with_click_reference(PRODUCT + "&clickref=feed", "pin"), PRODUCT + "&clickref=feed")
        self.assertEqual(channel_word.with_click_reference("https://shop.example.invalid/p/5", "pin"),
                         "https://shop.example.invalid/p/5")
        self.assertEqual(channel_word.with_click_reference("https://awin1.com.example.invalid/x?a=1", "pin"),
                         "https://awin1.com.example.invalid/x?a=1")
        self.assertEqual(channel_word.with_click_reference(PRODUCT, ""), PRODUCT)
        self.assertEqual(channel_word.with_click_reference(PRODUCT, "07700900123"), PRODUCT)

    def test_off_the_shops_address_as_the_feed_gives_it(self) -> None:
        page = "https://picwise.subby.cloud/uk/laptops/?s=pin"
        self.assertEqual(channel_word.passed_on(PRODUCT, page, "picwise.subby.cloud", on=False), PRODUCT)
        self.assertEqual(channel_word.passed_on(PRODUCT, page, "picwise.subby.cloud", on=True), PRODUCT + "&clickref=pin")


class TheSwitchFileTests(unittest.TestCase):
    def test_off_as_built(self) -> None:
        data = json.loads(channel_word.SWITCH_FILE.read_text(encoding="utf-8"))
        self.assertIs(data["on"], False)
        self.assertFalse(channel_word.channel_word_on())
        self.assertIn("«ανέβασε»", data["_about"])

    def test_a_file_that_cannot_be_read_is_off(self) -> None:
        self.assertFalse(channel_word.channel_word_on(ROOT / "data" / "no_such_switch.json"))

    def test_not_frozen_with_the_catalogue(self) -> None:
        from picwise_providers import prepared_catalogue

        self.assertNotIn("data/channel_word_switch.json", prepared_catalogue._FROZEN_FILES)
        self.assertFalse(any("picwise_app" in package for package in prepared_catalogue._FROZEN_PACKAGES))


def _press(referrer: str | None, host: str = site_address.host()) -> tuple[str, dict[str, str]]:
    from api.index import app

    holder: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        holder["status"] = status
        holder["headers"] = dict(headers)

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/out/feed", "QUERY_STRING": "pid=fx-laptop-4&q=laptop&src=landing&rec=1",
               "wsgi.input": io.BytesIO(b""), "CONTENT_LENGTH": "0", "SERVER_NAME": "localhost", "SERVER_PORT": "80",
               "wsgi.url_scheme": "https", "HTTP_HOST": host,
               "HTTP_USER_AGENT": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) Mobile/22B83 [Pinterest/iOS]"}
    if referrer is not None:
        environ["HTTP_REFERER"] = referrer
    b"".join(app(environ, start_response))
    return str(holder["status"]), holder["headers"]  # type: ignore[return-value]


class TheButtonTests(unittest.TestCase):
    """The shop's button itself: the address it answers with, the switch on and off."""

    def setUp(self) -> None:
        from picwise_app.app import PicwiseLocalApp
        from picwise_providers.awin_adapter import clear_awin_feed_parse_cache
        from picwise_providers.state import clear_provider_feed_pipeline_cache
        from picwise_search import search_warmup

        env = {key: value for key, value in os.environ.items()
               if not key.startswith(("AWIN_FEED_", "PICWISE_PREPARED", "PICWISE_SHOP_CATALOGUES"))}
        env["AWIN_FEED_FILE"] = str(FIXTURE)
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        for clear in (clear_awin_feed_parse_cache, clear_provider_feed_pipeline_cache):
            clear()
            self.addCleanup(clear)
        self.addCleanup(search_warmup._reset_search_warmup_for_tests)
        resolved = mock.patch.object(PicwiseLocalApp, "resolve_outbound_feed_redirect", return_value={
            "redirect_url": PRODUCT, "provider_key": "awin", "merchant_name": "Fixture Shop"})
        resolved.start()
        self.addCleanup(resolved.stop)
        recorded = mock.patch.object(PicwiseLocalApp, "record_feed_outbound_click")
        self.recorded = recorded.start()
        self.addCleanup(recorded.stop)

    def test_off_every_press_answers_with_the_shops_address(self) -> None:
        for referrer in (f"{site_address.origin()}/uk/laptops/?s=pin", f"{site_address.origin()}/search?q=laptop", None):
            with self.subTest(referrer=referrer):
                status, headers = _press(referrer)
                self.assertEqual(status, "302 Found")
                self.assertEqual(headers["Location"], PRODUCT)

    def test_on_a_press_on_the_page_a_post_led_to_carries_its_word(self) -> None:
        with mock.patch.object(channel_word, "channel_word_on", return_value=True):
            status, headers = _press(f"{site_address.origin()}/uk/laptops/?s=pin")
            self.assertEqual(status, "302 Found")
            self.assertEqual(headers["Location"], PRODUCT + "&clickref=pin")
            self.assertEqual(headers["Cache-Control"], "no-store")
            for referrer in (f"{site_address.origin()}/search?q=laptop", "https://www.pinterest.com/?s=pin",
                             f"{site_address.origin()}/?s=07700900123", None):
                with self.subTest(referrer=referrer):
                    self.assertEqual(_press(referrer)[1]["Location"], PRODUCT)
        # What is recorded of the click is the shop's address, as before: the word is no record of anyone.
        for call in self.recorded.call_args_list:
            self.assertEqual(call.kwargs["redirect_url"], PRODUCT)


if __name__ == "__main__":
    unittest.main()
