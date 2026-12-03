"""The site's pages and its certificate, read from outside every day
(`deployment/server/check_site_pages.py`, `.github/workflows/site-pages.yml`; the owner's «Ναι και
στα τρία», 2026-12-03, question 3).

Pinned here, with no network: the monthly check's pages are asked, then every link of the home
page to the site itself, each once, never a shop's link, another site, a mail or a phone; a page
that does not answer 200, answers empty, with an error page or not at all is a limit; a
certificate with fewer than 21 days left, or that cannot be read, is a limit; with none passed the
last line says "within every limit"; nothing printed is a shop's link or another site's address.
"""
from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deployment" / "server"))

import check_site_pages as pages  # noqa: E402

NOW = datetime(2026, 12, 3, 14, 0, tzinfo=timezone.utc)
HOME = """<html><body>
<a href="/search?q=laptop">Laptops</a>
<a href="https://picwise.subby.cloud/department/home#top">Home</a>
<a href="/department/home">Home again</a>
<a href="/out/feed/123?x=1">Buy at a shop</a>
<a href="https://shop.example.invalid/p/1">A shop</a>
<a href="mailto:hello@example.invalid">Mail</a>
<a href="tel:+440000">Phone</a>
<footer><a href="/about">About</a><a href="/sitemap-for-people">Every kind</a></footer>
</body></html>"""


def _site(answers: dict[str, tuple[int, bytes, str]]):
    asked: list[str] = []

    def get(url: str) -> tuple[int, bytes, str]:
        asked.append(url)
        path = url[len(pages.SITE):] or "/"
        if path == "/":
            return 200, HOME.encode(), ""
        return answers.get(path, (200, b"<html>a page</html>", ""))

    return get, asked


def _run(answers: dict[str, tuple[int, bytes, str]] | None = None, days: float | None = 60.0) -> tuple[str, list[str]]:
    get, asked = _site(answers or {})

    def certificate(host: str):
        if days is None:
            return None, "ConnectionRefusedError: refused"
        return NOW + timedelta(days=days), ""

    out = io.StringIO()
    with redirect_stdout(out):
        status = pages.main([], get=get, read_certificate=certificate, now=NOW, sleep=lambda seconds: None)
    assert status == 0
    return out.getvalue(), asked


class SitePagesTests(unittest.TestCase):
    def test_every_page_well_and_the_certificate_far(self) -> None:
        printed, asked = _run()
        self.assertIn("pages: 12 asked (9 of the monthly check, 3 more linked from the home page); all answered", printed)
        self.assertIn("certificate: its last day 2027-02-01 14:00 UTC, 60 days left", printed)
        self.assertTrue(printed.rstrip().endswith("within every limit"))
        paths = [url[len(pages.SITE):] for url in asked]
        self.assertEqual(paths[:9], list(pages.PAGES))
        self.assertEqual(paths[9:], ["/search?q=laptop", "/department/home", "/sitemap-for-people"])

    def test_never_a_shop_another_site_a_mail_or_a_phone(self) -> None:
        printed, asked = _run()
        self.assertFalse(any("/out/" in url or "example.invalid" in url or "mailto" in url or "tel:" in url for url in asked))
        self.assertNotIn("/out/", printed)
        self.assertNotIn("example.invalid", printed)

    def test_a_page_that_does_not_answer_well_is_a_limit(self) -> None:
        printed, _asked = _run({
            "/about": (500, b"", ""),
            "/terms": (200, b"   ", ""),
            "/privacy": (200, b"<h1>Internal Server Error</h1>", ""),
            "/contact": (0, b"", "TimeoutError"),
            "/department/home": (404, b"not here", ""),
        })
        for line in ("over the limit: the page /about answered 500",
                     "over the limit: the page /terms answered empty",
                     "over the limit: the page /privacy answered with an error page (Internal Server Error)",
                     "over the limit: the page /contact no answer (TimeoutError)",
                     "over the limit: the page /department/home answered 404"):
            self.assertIn(line, printed)
        self.assertIn("; 5 did not answer well", printed)
        self.assertNotIn("within every limit", printed)

    def test_a_certificate_near_its_end_or_unread_is_a_limit(self) -> None:
        printed, _asked = _run(days=10.5)
        self.assertIn("over the limit: the certificate ends in 10 days, fewer than 21: its renewal is failing", printed)
        printed, _asked = _run(days=None)
        self.assertIn("certificate: could not be read (ConnectionRefusedError: refused)", printed)
        self.assertIn("over the limit: the certificate could not be read", printed)

    def test_the_links_of_a_page(self) -> None:
        self.assertEqual(pages.site_links(HOME), ["/search?q=laptop", "/department/home", "/about", "/sitemap-for-people"])
        self.assertEqual(pages.site_links("<a href='/a'></a>" * 3 + "<a href='/b'>", most=1), ["/a"])
        self.assertEqual(pages.site_links(""), [])


if __name__ == "__main__":
    unittest.main()
