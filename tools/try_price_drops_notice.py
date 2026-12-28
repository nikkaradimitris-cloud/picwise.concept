"""Try the price-drop notice in a real browser, on the site's own search page, and draw its picture (step 6).

    python3 tools/try_price_drops_notice.py OUT_DIR [--query laptop]

The site is served locally from the local test feed (`tests/fixtures/provider_feed_local_test_fixture.csv`), the
notice's switch turned on for this run only (`picwise_surface.price_drops.price_drops_on`, patched; the file stays off).
In Chromium, at a phone's width: the hearts of the first two cards are pressed, as a visitor would; the night's list is
then given with a lower price for the first of them only (£1 and 1% under, at least, by the cards' measure); the page is
opened again and the Favourites panel opened. Prints what the page says and what was asked of the server; draws
`price_drops_notice.png` in OUT_DIR, the picture to show the owner before the switch is turned on. Local data only:
nothing is asked of the live site or of any shop.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

FIXTURE = ROOT / "tests" / "fixtures" / "provider_feed_local_test_fixture.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--query", default="laptop")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in [key for key in os.environ if key.startswith(("AWIN_FEED_", "PICWISE_PREPARED", "PICWISE_SHOP_CATALOGUES"))]:
        os.environ.pop(name)
    os.environ["AWIN_FEED_FILE"] = str(FIXTURE)

    from api.index import app
    from picwise_surface import price_drops

    asked: list[str] = []
    drops: dict[str, list[int]] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            path, _sep, query = self.path.partition("?")
            if path == price_drops.PATH:
                asked.append(f"{path} cookie={self.headers.get('Cookie')!r}")
                body = json.dumps({"format": price_drops.FORMAT, "version": price_drops.VERSION, "night": "2026-12-28",
                                   "currency": "GBP", "drops": drops}).encode()
                self._send("200 OK", "application/json", body)
                return
            holder: dict[str, object] = {}

            def start_response(status: str, headers: list[tuple[str, str]]) -> None:
                holder.update(status=status, headers=headers)

            environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": query, "wsgi.input": io.BytesIO(b""),
                       "CONTENT_LENGTH": "0", "SERVER_NAME": "localhost", "SERVER_PORT": "80", "wsgi.url_scheme": "http",
                       "HTTP_USER_AGENT": str(self.headers.get("User-Agent") or "")}
            with mock.patch.object(price_drops, "price_drops_on", return_value=True):
                body = b"".join(app(environ, start_response))
            content_type = dict(holder.get("headers") or []).get("Content-Type", "text/html; charset=utf-8")
            self._send(str(holder.get("status") or "200 OK"), content_type, body)

        def _send(self, status: str, content_type: str, body: bytes) -> None:
            self.send_response(int(status.split()[0]))
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_address[1]}/search?q={args.query}"
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 430, "height": 900}, device_scale_factor=2)
        # The test feed's photos are at an address that does not exist: each is given a plain grey square, so that the
        # cards show (a card whose photo fails is never seen).
        page.route("https://fixture.example.invalid/**", lambda route: route.fulfill(
            status=200, content_type="image/svg+xml",
            body='<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400"><rect width="400" height="400" fill="#e6e9ef"/></svg>'))
        page.goto(address)
        hearts = page.locator(".pw-fav")
        hearts.first.wait_for(timeout=15000)
        pressed = []
        for index in range(min(2, hearts.count())):
            heart = hearts.nth(index)
            pressed.append((heart.get_attribute("data-fav-id"), heart.get_attribute("data-fav-price")))
            heart.click()
        first_id, first_price = pressed[0]
        pence = round(float(str(first_price).replace(",", "").split()[0].lstrip("\u00a3")) * 100)
        drops[str(first_id)] = [pence - max(100, pence // 10), 2]
        page.evaluate("try{localStorage.removeItem('picwise.price-drops.v1')}catch(e){}")
        page.goto(address)
        page.wait_for_function("(document.getElementById('pw-favourites-count')||{}).textContent.indexOf('\u25bc')===0",
                               timeout=10000)
        count = page.inner_text("#pw-favourites-count")
        page.click("#pw-favourites-button")
        page.wait_for_selector("#pw-favourites-panel:not([hidden])")
        panel = page.inner_text("#pw-favourites-body")
        page.screenshot(path=str(args.out / "price_drops_notice.png"))
        browser.close()
    server.shutdown()
    print("pressed:", pressed)
    print("the list gave:", drops)
    print("asked of the server:", asked)
    print("the button's count:", count)
    print("the panel:", panel.replace("\n", " | "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
