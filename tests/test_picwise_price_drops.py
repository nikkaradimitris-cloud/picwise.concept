"""The night's lower prices, one public list for the visitor's own browser, behind its switch (28/12/2026).

Step 6 of the general manager's order (`docs/PICWISE_PRICE_DROP_NOTICE_SPEC.md`): the favourites stay in the browser,
so the server gives everyone the same list and the browser finds its own favourites in it. Pinned here: a product is in
the list only when the price its card shows stands lower than on some night of the window by the cards' own measure
(£1 and 1%); an id two shops share, a price in another currency and a price the card does not show are never in it; the
list holds ids and numbers only; off, the address is like any unknown one.

Every product and price is local test data.
"""
from __future__ import annotations

import io
import json
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_providers.price_history import DOWN, SAME, UP, WATCH, PriceNote, PriceRun  # noqa: E402
from picwise_surface import price_drops  # noqa: E402

NIGHT = date(2026, 12, 27)


def _run(start_ago: int, end_ago: int, pence: int) -> PriceRun:
    return PriceRun(NIGHT - timedelta(days=start_ago), NIGHT - timedelta(days=end_ago), start_ago - end_ago + 1, pence, "GBP")


def _note(kind: str, *runs: PriceRun) -> PriceNote:
    return PriceNote(kind=kind, night=NIGHT, currency="GBP", runs=tuple(runs))


class TheFallTests(unittest.TestCase):
    def test_a_price_that_came_down_and_stands_there(self) -> None:
        note = _note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999))
        self.assertEqual(price_drops.nights_since_lower(note, 8999), 5)

    def test_a_price_watched_that_stands_lower_than_a_night_before(self) -> None:
        note = _note(WATCH, _run(4, 2, 5000), _run(1, 0, 4500))
        self.assertEqual(price_drops.nights_since_lower(note, 4500), 1)

    def test_what_is_no_fall(self) -> None:
        for note, now in (
            (_note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999)), 9500),  # not the price the card shows
            (_note(SAME, _run(9, 0, 0)), 0),                             # the same price
            (_note(UP, _run(20, 6, 8000), _run(5, 0, 9000)), 9000),      # a rise
            (_note(DOWN, _run(20, 6, 1000), _run(5, 0, 950)), 950),      # under £1
            (_note(DOWN, _run(20, 6, 200000), _run(5, 0, 199850)), 199850),  # under 1%
            (_note(DOWN, _run(20, 6, 10000), _run(5, 1, 8999)), 8999),   # not shown tonight
            (_note(DOWN, _run(5, 0, 8999)), 8999),                       # nothing to compare with
            (None, 8999),
            (_note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999)), None),
        ):
            with self.subTest(note=note and note.kind, now=now):
                self.assertIsNone(price_drops.nights_since_lower(note, now))

    def test_a_fall_that_brings_back_a_price_is_in_the_list(self) -> None:
        # The browser compares with the price a favourite was saved at: only who saved it during the rise is told.
        note = _note(DOWN, _run(25, 9, 7000), _run(8, 3, 9000), _run(2, 0, 7000))
        self.assertEqual(price_drops.nights_since_lower(note, 7000), 2)


class _Notes:
    def __init__(self, notes: dict[tuple[str, str], PriceNote]) -> None:
        self.notes = notes
        self.night = NIGHT

    def note(self, shop: object, product_id: object, *, currency: str = "") -> PriceNote | None:
        return self.notes.get((str(shop), str(product_id)))


def _product(pid: str, price: str, shop: str = "Fixture Shop", currency: str = "GBP") -> SimpleNamespace:
    return SimpleNamespace(provider_product_id=pid, price_text=price, currency=currency, raw={"merchant_name": shop})


class TheListTests(unittest.TestCase):
    def test_only_ids_and_numbers_of_the_products_that_stand_lower(self) -> None:
        fell = _note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999))
        notes = _Notes({
            ("Fixture Shop", "p-1"): fell,
            ("Fixture Shop", "p-2"): _note(SAME, _run(9, 0, 0)),
            ("Fixture Shop", "p-3"): fell,
            ("Other Shop", "p-3"): fell,
            ("Fixture Shop", "p-4"): fell,
        })
        products = [
            _product("p-1", "89.99"),
            _product("p-2", "10.00"),
            _product("p-3", "89.99"),
            _product("p-3", "89.99", shop="Other Shop"),   # an id two shops share: neither
            _product("p-4", "89.99", currency="EUR"),      # not pounds
            _product("", "89.99"),
        ]
        drops = price_drops.work_out(products, notes)
        self.assertEqual(drops, {"p-1": [8999, 5]})
        body = price_drops.list_body(drops, night=NIGHT.isoformat(), prepared_at=datetime(2026, 12, 27, 5, 3, tzinfo=timezone.utc))
        data = json.loads(body)
        self.assertEqual(data["drops"], {"p-1": [8999, 5]})
        self.assertEqual((data["format"], data["version"], data["currency"], data["night"]),
                         ("picwise-price-drops", 1, "GBP", "2026-12-27"))
        self.assertNotIn(b"Fixture", body)
        self.assertNotIn(b"Shop", body)


class TonightsListTests(unittest.TestCase):
    def test_none_while_no_catalogue_is_loaded(self) -> None:
        from picwise_providers.state import _PREPARED_STATE

        price_drops._reset_for_tests()
        self.addCleanup(price_drops._reset_for_tests)
        with mock.patch.dict(_PREPARED_STATE, {}, clear=True):
            self.assertIsNone(price_drops.tonights_body())

    def test_worked_out_once_for_a_nights_catalogue(self) -> None:
        from picwise_providers import state

        price_drops._reset_for_tests()
        self.addCleanup(price_drops._reset_for_tests)
        prepared_at = datetime(2026, 12, 27, 5, 3, tzinfo=timezone.utc)
        prepared = SimpleNamespace(prepared_at=prepared_at, products=(_product("p-1", "89.99"), _product("p-2", "89.99")),
                                   non_new=("", "refurbished"))
        notes = _Notes({("Fixture Shop", "p-1"): _note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999)),
                        ("Fixture Shop", "p-2"): _note(DOWN, _run(20, 6, 10000), _run(5, 0, 8999))})
        asked = []

        def notes_for(when):
            asked.append(when)
            return notes

        with mock.patch.dict(state._PREPARED_STATE, {"prepared": prepared}, clear=True), \
                mock.patch.object(state, "_is_fresh", return_value=True), \
                mock.patch.object(price_drops, "notes_for_catalogue", notes_for), \
                mock.patch("picwise_providers.product_photos.gone_photos", return_value=frozenset()):
            first = price_drops.tonights_body()
            second = price_drops.tonights_body()
        self.assertIs(first, second)
        self.assertEqual(asked, [prepared_at])
        # A product that is not new is not shown, so not in the list.
        self.assertEqual(json.loads(first)["drops"], {"p-1": [8999, 5]})


class TheSwitchFileTests(unittest.TestCase):
    def test_on_with_its_sentence_in_the_two_pages(self) -> None:
        # On only on the owner's word, and with the sentence of the privacy and the cookie page.
        from picwise_surface.legal import render_cookies_page, render_privacy_page

        self.assertTrue(price_drops.price_drops_on())
        for page in (render_privacy_page(), render_cookies_page()):
            self.assertIn("your browser asks PicWise once a day for the list of tonight\u2019s lower prices, the same list for everyone", page)
            self.assertIn("which products you keep is never sent", page)

    def test_a_file_that_cannot_be_read_is_off(self) -> None:
        self.assertFalse(price_drops.price_drops_on(ROOT / "data" / "no_such_switch.json"))

    def test_not_frozen_with_the_catalogue(self) -> None:
        from picwise_providers import prepared_catalogue

        self.assertNotIn("data/price_drops_switch.json", prepared_catalogue._FROZEN_FILES)


def _ask(path: str) -> tuple[str, dict[str, str], bytes]:
    from api.index import app

    holder: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        holder["status"] = status
        holder["headers"] = dict(headers)

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "wsgi.input": io.BytesIO(b""),
               "CONTENT_LENGTH": "0", "SERVER_NAME": "localhost", "SERVER_PORT": "80", "wsgi.url_scheme": "https",
               "HTTP_USER_AGENT": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X)"}
    body = b"".join(app(environ, start_response))
    return str(holder["status"]), holder["headers"], body  # type: ignore[return-value]


class TheAddressTests(unittest.TestCase):
    def test_off_like_any_unknown_address(self) -> None:
        with mock.patch.object(price_drops, "price_drops_on", return_value=False), \
                mock.patch.object(price_drops, "tonights_body", side_effect=AssertionError("asked while off")):
            status, _headers, body = _ask(price_drops.PATH)
        self.assertTrue(status.startswith("404"))
        self.assertNotIn(b"drops", body)

    def test_on_the_same_list_for_everyone_kept_out_of_google(self) -> None:
        with mock.patch.object(price_drops, "price_drops_on", return_value=True), \
                mock.patch.object(price_drops, "tonights_body", return_value=b'{"drops":{"p-1":[8999,5]}}'):
            status, headers, body = _ask(price_drops.PATH)
        self.assertEqual(status, "200 OK")
        self.assertEqual(body, b'{"drops":{"p-1":[8999,5]}}')
        self.assertTrue(headers["Content-Type"].startswith("application/json"))
        self.assertEqual(headers["Cache-Control"], "public, max-age=3600")
        self.assertEqual(headers["X-Robots-Tag"], "noindex")

    def test_on_before_the_night_is_there(self) -> None:
        with mock.patch.object(price_drops, "price_drops_on", return_value=True), \
                mock.patch.object(price_drops, "tonights_body", return_value=None):
            status, headers, _body = _ask(price_drops.PATH)
        self.assertTrue(status.startswith("503"))
        self.assertEqual(headers["Cache-Control"], "no-store")


class TheBrowsersPartTests(unittest.TestCase):
    """The favourites' side: the one script that asks for the list is in a page only while the switch is on, and asks
    for nothing but the list; the favourites' own script still asks for nothing."""

    def test_off_no_list_named_and_no_script_that_asks(self) -> None:
        from picwise_surface import browser_lists as lists

        with mock.patch.object(price_drops, "price_drops_on", return_value=False):
            html = lists.header_buttons_html()
        self.assertNotIn("data-drops", html)
        self.assertNotIn(lists.PRICE_DROPS_SCRIPT, html)
        self.assertNotIn("<script>", html)

    def test_on_the_button_names_the_list_and_its_script_follows(self) -> None:
        from picwise_surface import browser_lists as lists

        with mock.patch.object(price_drops, "price_drops_on", return_value=True):
            html = lists.header_buttons_html()
        self.assertIn(f'data-drops="{price_drops.PATH}"', html)
        self.assertTrue(html.endswith(f"<script>{lists.PRICE_DROPS_SCRIPT}</script>"))

    def test_the_script_asks_for_the_list_alone_naming_no_favourite(self) -> None:
        from picwise_surface.browser_lists import FAVOURITES_STORAGE_KEY, PRICE_DROPS_SCRIPT, PRICE_DROPS_STORAGE_KEY

        self.assertEqual(PRICE_DROPS_SCRIPT.count("fetch("), 1)
        self.assertIn('window.fetch(at,{credentials:"omit"})', PRICE_DROPS_SCRIPT)
        self.assertIn(r"if(!/^\/[a-z0-9-]+\.json$/.test(at)", PRICE_DROPS_SCRIPT)
        for request in ("XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "document.cookie", ".submit(",
                        "innerHTML", "insertAdjacentHTML"):
            self.assertNotIn(request, PRICE_DROPS_SCRIPT)
        self.assertIn(f'"{FAVOURITES_STORAGE_KEY}"', PRICE_DROPS_SCRIPT)
        self.assertIn(f'"{PRICE_DROPS_STORAGE_KEY}"', PRICE_DROPS_SCRIPT)
        # Only the favourites' prices are kept of the list.
        self.assertIn("ids.forEach(function(id){", PRICE_DROPS_SCRIPT)

    def test_the_favourites_script_still_asks_for_nothing_and_draws_by_the_cards_measure(self) -> None:
        from picwise_surface.browser_lists import BROWSER_LISTS_SCRIPT, PRICE_DROPS_STORAGE_KEY

        for request in ("fetch(", "XMLHttpRequest", "sendBeacon"):
            self.assertNotIn(request, BROWSER_LISTS_SCRIPT)
        self.assertIn(f'"{PRICE_DROPS_STORAGE_KEY}"', BROWSER_LISTS_SCRIPT)
        self.assertIn("return fall>=100&&fall*100>=saved?now:null;", BROWSER_LISTS_SCRIPT)
        self.assertIn('document.addEventListener("pw-drops",refresh);', BROWSER_LISTS_SCRIPT)
        self.assertIn("forget(DKEY);refresh();", BROWSER_LISTS_SCRIPT)

    def test_both_scripts_parse(self) -> None:
        import shutil
        import subprocess
        import tempfile

        from picwise_surface.browser_lists import BROWSER_LISTS_SCRIPT, PRICE_DROPS_SCRIPT

        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        for script in (BROWSER_LISTS_SCRIPT, PRICE_DROPS_SCRIPT):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as handle:
                handle.write(script)
            done = subprocess.run([node, "--check", handle.name], capture_output=True, text=True)
            Path(handle.name).unlink()
            self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
