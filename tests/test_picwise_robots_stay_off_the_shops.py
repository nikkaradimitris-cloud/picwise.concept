"""A robot that names itself is given no shop's address by the site's buttons (26/12/2026).

`robots.txt` has asked every robot to stay off `/out/` since 23/10. On 2026-12-26, hours after the
categories' pages opened to Google, Meta's `meta-externalagent` came all the same and asked 1,858 of the shops'
buttons in two hours: each was answered with the shop's address through Awin, where whoever follows it is
counted as a visitor's click. Pinned here: whoever names itself a robot, a link's preview or a tool is
refused, with no address and nothing recorded; a visitor is taken to the shop as before, whatever the
browser or the application the page is opened in, a phone of the maker "Cubot" too. And on 2026-12-30 a tool that
called itself Chrome pressed 47 buttons in an hour: a browser's name without what that browser tells is refused too.

Every row is local test data (the fixture feed of the local pipeline).
"""
from __future__ import annotations

import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_surface import site_address  # noqa: E402
from picwise_surface.seo import robots_txt, says_it_is_a_robot  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "provider_feed_local_test_fixture.csv"
_CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
ROBOTS = (
    f"{_CHROME} (compatible; meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler))",
    "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
    "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X) (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "Mozilla/5.0 (compatible; Bytespider; spider-feedback@example.invalid)",
    "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-Agent/1.0) Chrome/159.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/159.0.0.0 Safari/537.36",
    "Slackbot-LinkExpanding 1.0 (+https://api.slack.com/robots)",
    "WhatsApp/2.23.20.0 A",
    "curl/8.5.0",
    "python-requests/2.32.3",
    "Go-http-client/2.0",
)
VISITORS = (
    _CHROME,
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/22B83 Instagram 356.0.0.41.101",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 [FBAN/FBIOS;FBAV/489.0.0.37.103;FBDV/iPhone15,2]",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/22B83 [Pinterest/iOS]",
    "Mozilla/5.0 (Linux; Android 13; CUBOT X70) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:159.0) Gecko/20100101 Firefox/159.0",
    None,
)


# What a browser tells of a link pressed on a page of ours, and the page it leaves.
FROM_OURS = {"HTTP_SEC_FETCH_SITE": "same-origin", "HTTP_SEC_FETCH_MODE": "navigate", "HTTP_REFERER": f"{site_address.origin()}/uk/laptops/"}


def _call(path: str, query_string: str = "", agent: str | None = None, told: dict[str, str] | None = None) -> tuple[str, dict[str, str], str]:
    from api.index import app

    holder: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        holder["status"] = status
        holder["headers"] = dict(headers)

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": query_string,
               "wsgi.input": io.BytesIO(b""), "CONTENT_LENGTH": "0", "SERVER_NAME": "localhost",
               "SERVER_PORT": "80", "wsgi.url_scheme": "https"}
    if agent is not None:
        environ["HTTP_USER_AGENT"] = agent
    environ.update(told or {})
    body = b"".join(app(environ, start_response)).decode("utf-8")
    return str(holder["status"]), holder["headers"], body  # type: ignore[return-value]


class RobotsStayOffTheShopsTests(unittest.TestCase):
    BUTTON = "pid=fx-laptop-4&q=laptop&src=landing&rec=1"

    def setUp(self) -> None:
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

    def test_a_robot_that_says_so_is_given_no_shops_address(self) -> None:
        from picwise_app.app import PicwiseLocalApp

        with mock.patch.object(PicwiseLocalApp, "record_feed_outbound_click") as recorded, \
                mock.patch.object(PicwiseLocalApp, "resolve_outbound_feed_redirect") as resolved:
            for agent in ROBOTS:
                for query in (self.BUTTON, "pid=gone-long-ago&q=laptop&src=landing&rec=0", ""):
                    with self.subTest(agent=agent[:60], query=query[:12]):
                        status, headers, body = _call("/out/feed", query, agent)
                        self.assertEqual(status, "403 Forbidden")
                        self.assertNotIn("Location", headers)
                        self.assertNotIn("http", body)
                        self.assertEqual(headers["X-Robots-Tag"], "noindex, nofollow")
                        self.assertEqual(headers["Cache-Control"], "no-store")
            recorded.assert_not_called()
            resolved.assert_not_called()

    def test_a_visitor_is_taken_to_the_shop_as_before(self) -> None:
        addresses = set()
        for agent in VISITORS:
            with self.subTest(agent=str(agent)[:80]):
                status, headers, _body = _call("/out/feed", self.BUTTON, agent, FROM_OURS)
                self.assertEqual(status, "302 Found")
                addresses.add(headers["Location"])
        self.assertEqual(len(addresses), 1)
        self.assertNotIn("picwise", addresses.pop())

    def test_a_browser_s_name_alone_is_no_visitor(self) -> None:
        old_phone = "Mozilla/5.0 (iPhone; CPU iPhone OS 15_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6 Mobile/15E148 Safari/604.1"
        firefox = VISITORS[-2]
        for agent, told, refused in (
            (_CHROME, {}, True),
            (_CHROME, {"HTTP_REFERER": "https://example.invalid/list"}, True),
            (firefox, {}, True),
            (VISITORS[1], {}, True),
            # The page before it is ours, by its own name or by the one the visitor asked for; or it was typed, and the browser says so.
            (_CHROME, {"HTTP_REFERER": f"{site_address.origin()}/search?q=laptop"}, False),
            (_CHROME, {"HTTP_REFERER": "http://localhost:8000/search?q=laptop", "HTTP_HOST": "localhost:8000"}, False),
            (_CHROME, {"HTTP_SEC_FETCH_SITE": "none", "HTTP_SEC_FETCH_USER": "?1"}, False),
            # A browser from before they told it, and a maker's own application, which gives no version of a browser.
            (old_phone, {}, False),
            (VISITORS[2], {}, False),
        ):
            with self.subTest(agent=str(agent)[:60], told=told):
                status, headers, body = _call("/out/feed", self.BUTTON, agent, told)
                self.assertEqual(status, "403 Forbidden" if refused else "302 Found")
                self.assertEqual("Location" in headers, not refused)
                self.assertNotIn("http", body)

    def test_the_pages_stay_open_to_robots_and_the_buttons_are_asked_to_be_left(self) -> None:
        self.assertIn("Disallow: /out/", robots_txt().splitlines())
        for agent in (ROBOTS[0], ROBOTS[2], ROBOTS[3]):
            self.assertTrue(says_it_is_a_robot(agent))
            self.assertEqual(_call("/", "", agent)[0], "200 OK")


if __name__ == "__main__":
    unittest.main()
