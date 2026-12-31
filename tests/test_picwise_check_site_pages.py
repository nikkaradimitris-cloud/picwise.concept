"""The site's pages and its certificate, read from outside every day
(`deployment/server/check_site_pages.py`, `.github/workflows/site-pages.yml`; the owner's «Ναι και
στα τρία», 2026-12-03, question 3).

Pinned here, with no network: the monthly check's pages are asked, then every link of the home
page to the site itself, each once, never a shop's link, another site, a mail or a phone; a page
that does not answer 200, answers empty, with an error page or not at all is a limit; the pages the
sitemap names, some a day and others each day, answer, name their own address and do not say
`noindex` (2026-12-26); a certificate with fewer than 21 days left, or that cannot be read, is a limit; with none passed the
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
<a href="THE_SITE/department/home#top">Home</a>
<a href="/department/home">Home again</a>
<a href="/out/feed/123?x=1">Buy at a shop</a>
<a href="https://shop.example.invalid/p/1">A shop</a>
<a href="mailto:hello@example.invalid">Mail</a>
<a href="tel:+440000">Phone</a>
<footer><a href="/about">About</a><a href="/sitemap-for-people">Every kind</a></footer>
</body></html>""".replace("THE_SITE", pages.SITE)


GIVEN = [f"/uk/kind-{number}/" for number in range(100)]
SITEMAP = ("<urlset>" + "".join(f"<url><loc>{pages.SITE}{path}</loc></url>" for path in GIVEN) + "</urlset>").encode()


def _given(path: str, head: str = "") -> bytes:
    return f'<html><head>{head or f"""<link rel="canonical" href="{pages.SITE}{path}">"""}</head>a page</html>'.encode()


def _site(answers: dict[str, tuple[int, bytes, str]]):
    asked: list[str] = []

    def get(url: str) -> tuple[int, bytes, str]:
        asked.append(url)
        path = url[len(pages.SITE):] or "/"
        if path == "/":
            return 200, HOME.encode(), ""
        if path == pages.SITEMAP:
            return answers.get(path, (200, SITEMAP, ""))
        return answers.get(path, (200, _given(path) if path in GIVEN else b"<html>a page</html>", ""))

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
        self.assertEqual(paths[9:12], ["/search?q=laptop", "/department/home", "/sitemap-for-people"])
        self.assertEqual(paths[12], "/sitemap.xml")
        self.assertIn("given to Google: 100 pages in the sitemap, 60 asked; all as they should be", printed)
        self.assertEqual(len(set(paths[13:])), 60)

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

    def test_the_pages_given_to_google(self) -> None:
        self.assertEqual(pages.of_the_day(GIVEN, 200, 5), GIVEN)
        first, second = pages.of_the_day(GIVEN, 50, 5), pages.of_the_day(GIVEN, 50, 6)
        self.assertEqual(sorted(set(first) | set(second)), sorted(GIVEN))
        noindex = '<meta name="robots" content="noindex, follow">'
        printed, _asked = _run({
            path: (200, _given(path, noindex if place == 0 else f'<link rel="canonical" href="{pages.SITE}/uk/another/">'), "")
            for place, path in enumerate(pages.of_the_day(GIVEN, 60, NOW.toordinal())[:2])
        } | {pages.of_the_day(GIVEN, 60, NOW.toordinal())[2]: (500, b"", "")})
        self.assertIn("given to Google: 100 pages in the sitemap, 60 asked; 3 not", printed)
        for words in ("is in the sitemap and says noindex", "names another address as its own", "answered 500"):
            self.assertIn(words, printed)
        self.assertIn("over the limit: the page given to Google", printed)
        printed, _asked = _run({"/sitemap.xml": (404, b"not here", "")})
        self.assertIn("over the limit: the sitemap names no page", printed)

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
