"""What each page tells Google about itself (the audit, 2026-11-10; owner, the same day:
«Ζητώ διόρθωση και βελτίωση ... τις προδιαγραφές google»).

The audit found, on the live site: no canonical address on any page, while the same
pages also answer on the backup's hostname; no sitemap (`/sitemap.xml` answered 404) and
none named in `robots.txt`; no icon (`/favicon.ico` answered 404); no structured data;
one title for every search and no heading on a search's page. Pinned here, through both
route tables (`picwise_surface.seo`, `docs/PICWISE_GOOGLE_PAGES_SPEC.md` section 2):

- the pages Google may index each say their one address, on the site's primary domain
  whatever host answered: the seven, the store's four of how PicWise works, and the
  categories' (tests/test_picwise_category_pages.py); a search's page says none and still
  carries `noindex`;
- the site declares itself to Google since 2026-12-26 (the owner, 2026-12-25, 15:50: «βγάλε live
  σελίδες των κατηγοριών ... η υποδομή στο google φτιάξε με τα κριτήρια της google»;
  `seo.DECLARE_TO_GOOGLE`): the sitemap lists those addresses and nothing else, `robots.txt`
  names it, and the home page says who publishes the site, as schema.org data, claiming no
  rating, no review and no search box; switched off, as from 2026-11-12 to that day («Δεν θέλω
  να δηλωθεί τίποτα στην google ακόμα»), `/sitemap.xml` answers as a page not found,
  `robots.txt` names no sitemap and the home page carries no structured data;
- every page carries the site's icon; the icon's files are the site's own and are served;
- a search's page is titled and headed by the search; the home page keeps its own title;
- the pages are English as written for the United Kingdom.

Nothing here speaks to Google: Search Console is the owner's own sign-in; its proof that the site is his is a
file of the site's root since 2026-12-26 (`seo.GOOGLE_PROOF_PATH`).
"""
from __future__ import annotations

import json
import os
import re
import sys
import unittest
from html import unescape
from unittest import mock
from urllib.error import HTTPError, URLError
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_surface import category_pages, home_store, seo  # noqa: E402
import test_picwise_google_protection as protection  # noqa: E402
from test_picwise_google_protection import _NOINDEX, _SEARCH_PAGES, _call_wsgi, _NoFeedMixin  # noqa: E402
from test_picwise_prepared_catalogue import _PreparedMixin, _feed_rows  # noqa: E402

_ORIGIN = "https://picwise.subby.cloud"
_INDEXABLE = ("/", "/about", "/terms", "/privacy", "/cookies", "/affiliate-disclosure", "/contact")
# The store's pages that say how PicWise works, each its own page since the categories' pages.
_METHOD = ("/how-picwise-works", "/how-we-choose", "/our-checks", "/our-shops")


def _canonical(body: str) -> list[str]:
    return re.findall(r'<link rel="canonical" href="([^"]*)">', body)


class OneAddressTests(_NoFeedMixin, unittest.TestCase):
    def test_each_page_google_may_index_says_its_one_address(self) -> None:
        self.assertEqual(seo.INDEXABLE_PATHS, _INDEXABLE)
        self.assertEqual(seo.METHOD_PATHS, _METHOD)
        for path in _INDEXABLE + _METHOD:
            with self.subTest(path=path):
                status, _headers, body = _call_wsgi(path)
                self.assertEqual(status, "200 OK")
                self.assertNotIn("noindex", body)
                # On the primary domain, though the request named another host.
                self.assertEqual(_canonical(body), [_ORIGIN + path])
                self.assertIn(f'<meta property="og:url" content="{_ORIGIN + path}">', body)
                title = unescape(re.search(r"<title>(.*?)</title>", body).group(1))
                self.assertIn(f'<meta property="og:title" content="{title}">', unescape(body))

    def test_a_searchs_page_says_no_address_and_stays_out_of_google(self) -> None:
        for path, query in _SEARCH_PAGES:
            with self.subTest(path=path, query=query):
                _status, _headers, body = _call_wsgi(path, query)
                self.assertIn(_NOINDEX, body)
                self.assertEqual(_canonical(body), [])
                self.assertNotIn("application/ld+json", body)
        _status, _headers, demo = _call_wsgi("/demo")
        self.assertEqual(_canonical(demo), [])
        status, _headers, missing = _call_wsgi("/no-such-page")
        self.assertEqual(status, "404 Not Found")
        self.assertEqual(_canonical(missing), [])

    def test_another_origin_is_named_without_changing_code(self) -> None:
        saved = os.environ.get(seo.CANONICAL_ORIGIN_ENV)
        self.addCleanup(
            lambda: os.environ.pop(seo.CANONICAL_ORIGIN_ENV, None)
            if saved is None
            else os.environ.__setitem__(seo.CANONICAL_ORIGIN_ENV, saved)
        )
        os.environ[seo.CANONICAL_ORIGIN_ENV] = "https://picwise.example/"
        self.assertEqual(seo.canonical_url("/about"), "https://picwise.example/about")
        # Only a plain https origin is taken: anything else leaves the primary domain.
        for wrong in ("http://picwise.example", "https://picwise.example/uk", 'https://x"><script>', "picwise.example"):
            os.environ[seo.CANONICAL_ORIGIN_ENV] = wrong
            self.assertEqual(seo.canonical_url("/about"), _ORIGIN + "/about")


class _NoCategoriesMixin:
    """The site without the categories' pages, which have tests of their own."""

    def setUp(self) -> None:
        super().setUp()
        category_pages.set_tree_for_tests(category_pages.NO_PAGES)
        self.addCleanup(category_pages.set_tree_for_tests, None)


class NothingDeclaredTests(_NoFeedMixin, unittest.TestCase):
    def test_nothing_is_declared_to_google_with_the_switch_off(self) -> None:
        # The way back: one line of `seo.py`.
        with mock.patch.object(seo, "DECLARE_TO_GOOGLE", False):
            status, _headers, body = _call_wsgi("/sitemap.xml")
            self.assertEqual(status, "404 Not Found")
            self.assertNotIn("<urlset", body)
            _status, _headers, robots = _call_wsgi("/robots.txt")
            self.assertNotIn("Sitemap", robots)
            _status, _headers, home = _call_wsgi("/")
            self.assertNotIn("application/ld+json", home)
            # What declares nothing stays: the home page's own address and the icon.
            self.assertEqual(_canonical(home), [_ORIGIN + "/"])
            self.assertIn('<link rel="icon" href="/assets/picwise/favicon.svg" type="image/svg+xml">', home)


class SitemapTests(_NoCategoriesMixin, _NoFeedMixin, unittest.TestCase):
    """The site declares itself to Google (owner, 2026-12-25, 15:50)."""

    def test_the_site_declares_itself(self) -> None:
        self.assertIs(seo.DECLARE_TO_GOOGLE, True)

    def test_the_sitemap_lists_the_pages_google_may_index_and_nothing_else(self) -> None:
        status, headers, body = _call_wsgi("/sitemap.xml")
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Content-Type"], "application/xml; charset=utf-8")
        self.assertTrue(body.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
        self.assertEqual(re.findall(r"<loc>(.*?)</loc>", body), [_ORIGIN + path for path in _INDEXABLE + _METHOD])
        self.assertNotIn("lastmod", body)
        self.assertNotIn("/search", body)
        # Each address it lists is a page that says that address of itself and is open to Google.
        for address in re.findall(r"<loc>(.*?)</loc>", body):
            status, _headers, page = _call_wsgi(address.removeprefix(_ORIGIN))
            self.assertEqual(status, "200 OK", address)
            self.assertEqual(_canonical(page), [address])
            self.assertNotIn("noindex", page, address)

    def test_the_file_bing_reads_and_what_it_is_told(self) -> None:
        # IndexNow: the key's file at the root, whole and alone; the open pages told in one call, each once.
        import importlib.util

        status, headers, body = _call_wsgi(seo.INDEXNOW_PATH)
        self.assertEqual(status, "200 OK")
        self.assertTrue(headers["Content-Type"].startswith("text/plain"))
        self.assertEqual(body, seo.INDEXNOW_KEY)
        self.assertRegex(seo.INDEXNOW_KEY, r"^[0-9a-f]{32}$")
        self.assertNotIn(seo.INDEXNOW_PATH, _call_wsgi("/sitemap.xml")[2])
        spec = importlib.util.spec_from_file_location("indexnow", ROOT / ".github" / "scripts" / "indexnow.py")
        indexnow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(indexnow)
        origin = seo.DEFAULT_CANONICAL_ORIGIN
        told = indexnow.addresses(f"<loc>{origin}/</loc><loc> {origin}/uk/tvs/ </loc><loc>{origin}/</loc><loc>https://other.example.invalid/x</loc>")
        self.assertEqual(told, [f"{origin}/", f"{origin}/uk/tvs/"])
        said = json.loads(indexnow.body(told))
        self.assertEqual(said, {"host": "picwise.subby.cloud", "key": seo.INDEXNOW_KEY, "keyLocation": origin + seo.INDEXNOW_PATH, "urlList": told})

    def test_pinterests_proof_is_on_the_home_page_alone(self) -> None:
        from picwise_surface.home_store import render_home_store_page

        shown = render_home_store_page(catalogue=None, indexable=True, trends=None)
        self.assertEqual(shown.split("</head>")[0].count(seo.PINTEREST_PROOF_HTML), 1)
        self.assertNotIn("domain_verify", render_home_store_page(catalogue=None, indexable=False, trends=None))

    def test_googles_proof_that_the_site_is_the_owners(self) -> None:
        # The file of his account's Search Console, whole and alone: Google reads it letter for letter, and again
        # from time to time; it is in no sitemap and on no page.
        self.assertEqual(seo.GOOGLE_PROOF_PATH, "/google3a978441923837e0.html")
        status, headers, body = _call_wsgi(seo.GOOGLE_PROOF_PATH)
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Content-Type"], "text/html; charset=utf-8")
        self.assertEqual(body, "google-site-verification: google3a978441923837e0.html")
        self.assertNotIn("google3a97", _call_wsgi("/sitemap.xml")[2] + _call_wsgi("/")[2])
        self.assertEqual(_call_wsgi("/google0000000000000000.html")[0], "404 Not Found")

    def test_robots_txt_names_the_sitemap(self) -> None:
        _status, _headers, body = _call_wsgi("/robots.txt")
        self.assertIn(f"Sitemap: {_ORIGIN}/sitemap.xml\n", body)
        self.assertNotIn("Disallow: /sitemap", body)
        self.assertNotIn("Disallow: /search\n", body)
        self.assertEqual([line for line in body.splitlines() if line.startswith("Disallow: /uk")], ["Disallow: /uk/*?page="])

    def test_robots_txt_keeps_google_off_the_price_bands_and_on_the_pages(self) -> None:
        # A price band's or a "More"'s address is the same products cut again, a list's later page says `noindex` and leads to shops alone;
        # what a search or a page is stays open, with a word of our own links too.
        _status, _headers, body = _call_wsgi("/robots.txt")
        rules = [line.split(": ", 1)[1] for line in body.splitlines() if line.startswith("Disallow: ")]

        def kept_off(address: str) -> bool:
            return any(re.match(re.escape(rule).replace(r"\*", ".*"), address) for rule in rules)

        for address in ("/search?q=sofa&min=100", "/search?q=sofa&max=99.99", "/search?q=sofa&min=100&max=199.99", "/search?q=hoodie&shown=8", "/searched?q=sofa", "/out/feed?id=1", "/uk/sofas/?page=2", "/uk/sofas/?page=14"):
            self.assertTrue(kept_off(address), address)
        for address in ("/", "/search?q=sofa", "/search?q=mini%20fridge", "/search?q=max%20factor", "/uk/sofas/", "/uk/sofas/?s=pin", "/uk-price-check", "/sitemap.xml", "/about"):
            self.assertFalse(kept_off(address), address)


class BatchListsTests(_NoFeedMixin, unittest.TestCase):
    """The site's own pages: `SitemapTests` reads a site with none."""

    def setUp(self) -> None:
        super().setUp()
        category_pages.reset_counts_for_tests()
        self.addCleanup(category_pages.reset_counts_for_tests)

    def test_each_batch_opened_since_google_was_given_the_sitemap_has_a_list_of_its_own(self) -> None:
        # 30 December 2026: Google had read the sitemap once, with 473 pages of 911, before batch 2 opened, and asks robots.txt every day.
        from picwise_surface.category_pages import batches_told, category_tree, open_pages, page_path

        batches = batches_told()
        self.assertEqual(batches, tuple(range(2, category_tree().open + 1)))
        robots, whole = _call_wsgi("/robots.txt")[2], _call_wsgi("/sitemap.xml")[2]
        for batch in batches:
            with self.subTest(batch=batch):
                self.assertIn(f"Sitemap: {_ORIGIN}/sitemap-{batch}.xml\n", robots)
                status, headers, body = _call_wsgi(f"/sitemap-{batch}.xml")
                self.assertEqual(status, "200 OK")
                self.assertEqual(headers["Content-Type"], "application/xml; charset=utf-8")
                listed = re.findall(r"<loc>([^<]+)</loc>", body)
                self.assertEqual(listed, [f"{_ORIGIN}{page_path(page)}" for page in open_pages() if page.batch == batch])
                self.assertTrue(set(listed) <= set(re.findall(r"<loc>([^<]+)</loc>", whole)))
        # What Google was given in the one it read, a batch not open yet, and no batch at all: no such list.
        for path in ("/sitemap-1.xml", f"/sitemap-{batches[-1] + 1}.xml", "/sitemap-0.xml", "/sitemap-buying.xml"):
            self.assertEqual(_call_wsgi(path)[0], "404 Not Found", path)
            self.assertNotIn(f"{path}\n", robots)

    def test_the_new_pages_are_a_feed_whose_hub_is_told(self) -> None:
        # Google takes an Atom feed as a sitemap, and is told of its changes through its hub (WebSub).
        import importlib.util
        from xml.etree import ElementTree

        from picwise_surface.category_pages import category_tree, open_pages, page_path, told_first

        tree, atom = category_tree(), "{http://www.w3.org/2005/Atom}"
        self.assertEqual(set(tree.opened), set(range(1, tree.open + 1)), "the day a batch opens is written with `open`")
        self.assertIn(f"Sitemap: {_ORIGIN}/new-pages.xml\n", _call_wsgi("/robots.txt")[2])
        status, headers, body = _call_wsgi("/new-pages.xml")
        self.assertEqual((status, headers["Content-Type"]), ("200 OK", "application/atom+xml; charset=utf-8"))
        feed = ElementTree.fromstring(body)
        links = {link.get("rel"): link.get("href") for link in feed.findall(f"{atom}link")}
        self.assertEqual(links, {"self": f"{_ORIGIN}/new-pages.xml", "hub": seo.WEBSUB_HUB, "alternate": f"{_ORIGIN}/"})
        entries = feed.findall(f"{atom}entry")
        told = [entry.findtext(f"{atom}id") for entry in entries]
        # The pages chosen to be told of first (`data/feed_first.json`), each an open one.
        self.assertGreaterEqual(len(told_first()), 20)
        self.assertEqual(sorted(told), sorted(f"{_ORIGIN}{page_path(page)}" for page in open_pages() if page.slug in told_first()))
        self.assertEqual(len(told), len(told_first()))
        # The batch opened last comes first, each page with its own address, a title and the day it opened.
        batch_of = {f"{_ORIGIN}{page_path(page)}": page.batch for page in open_pages()}
        self.assertEqual([batch_of[address] for address in told], sorted((batch_of[address] for address in told), reverse=True))
        for entry in (entries[0], entries[-1]):
            address = entry.findtext(f"{atom}id")
            self.assertEqual(entry.find(f"{atom}link").get("href"), address)
            self.assertTrue(entry.findtext(f"{atom}title") and entry.findtext(f"{atom}summary"))
            self.assertEqual(entry.findtext(f"{atom}updated"), f"{tree.opened[batch_of[address]].isoformat()}T00:00:00Z")
        self.assertEqual(feed.findtext(f"{atom}updated"), max(entry.findtext(f"{atom}updated") for entry in entries))
        spec = importlib.util.spec_from_file_location("websub", ROOT / ".github" / "scripts" / "websub.py")
        websub = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(websub)
        self.assertEqual(websub.body(), b"hub.mode=publish&hub.url=https%3A%2F%2Fpicwise.subby.cloud%2Fnew-pages.xml")
        # It waits until the feed's pages say their figures: for some minutes after a release they do not (31/12/2026).
        night = date(2026, 12, 31)
        check, home = ("/uk-price-check", "UK price check", "What 25,058 products did.", night), ("/", "PicWise", "Finds the product.", night)
        page = ("/uk/oak-tables/", "Oak tables: 88 at 7 UK shops", "88 oak tables, from \u00a349.99 to \u00a31,200.", night)
        bare = ("/uk/oak-tables/", "Oak tables from UK shops", "Oak tables, listed as in stock.", night)
        self.assertEqual(websub.held(seo.new_pages_xml([check, home, page])), (3, 1, True))
        self.assertTrue(websub.is_whole(seo.new_pages_xml([check, home, page])))
        self.assertFalse(websub.is_whole(seo.new_pages_xml([check, home, bare])))
        self.assertFalse(websub.is_whole(seo.new_pages_xml([home, page])))
        # A reading that failed while the site started again is one that is not whole, and is made again.
        for error in (HTTPError(websub.FEED, 502, "Bad Gateway", None, None), URLError("refused"), TimeoutError("timed out")):
            with self.subTest(error=str(error)), mock.patch.object(websub.urllib.request, "urlopen", side_effect=error), mock.patch("builtins.print"):
                self.assertEqual(websub.read_feed(), "")
        self.assertFalse(websub.is_whole(""))

    def test_a_feed_with_nothing_in_it_is_no_page(self) -> None:
        self.assertEqual(seo.new_pages_xml([]), "")
        self.assertNotIn("new-pages", seo.robots_txt())


class IconTests(_NoFeedMixin, unittest.TestCase):
    def test_every_page_carries_the_sites_icon(self) -> None:
        for path, query in (("/", ""), ("/search", "q=kettle"), ("/about", ""), ("/demo", ""), ("/no-such-page", "")):
            with self.subTest(path=path):
                _status, _headers, body = _call_wsgi(path, query)
                self.assertIn('<link rel="icon" href="/assets/picwise/favicon.svg" type="image/svg+xml">', body)
                self.assertIn('<link rel="apple-touch-icon" href="/assets/picwise/apple-touch-icon.png">', body)
                self.assertIn('<meta name="theme-color" content="#2f6fe4">', body)

    def test_the_icons_files_are_the_sites_own_and_are_served(self) -> None:
        for path, kind in (
            (seo.ICON_SVG_PATH, "image/svg+xml"),
            (seo.ICON_PNG_PATH, "image/png"),
            (seo.TOUCH_ICON_PATH, "image/png"),
            (seo.LARGE_ICON_PATH, "image/png"),
        ):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path.lstrip("/")).is_file())
                status, headers, _body = _call_wsgi_bytes(path)
                self.assertEqual(status, "200 OK")
                self.assertEqual(headers["Content-Type"], kind)
        # And by the address a reader asks that looks at no page's head.
        status, headers, icon = _call_wsgi_bytes("/favicon.ico")
        self.assertEqual((status, icon), ("200 OK", (ROOT / "assets/picwise/favicon.ico").read_bytes()))
        self.assertTrue(headers["Content-Type"].startswith("image/"))
        manifest = json.loads((ROOT / seo.MANIFEST_PATH.lstrip("/")).read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "PicWise")
        for icon in manifest["icons"]:
            self.assertTrue((ROOT / icon["src"].lstrip("/")).is_file(), icon["src"])
        # The logo's own shapes and colours (`reference._PAGE_STYLES`, `.pw-logo`).
        svg = (ROOT / seo.ICON_SVG_PATH.lstrip("/")).read_text(encoding="utf-8")
        for colour in ("#30a0ff", "#1f6cff"):
            self.assertIn(colour, svg)


def _call_wsgi_bytes(path: str) -> tuple[str, dict[str, str], bytes]:
    from api.index import app

    held: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        held["status"], held["headers"] = status, dict(headers)

    body = b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "HTTP_HOST": "localhost"}, start_response))
    return str(held["status"]), dict(held["headers"]), body  # type: ignore[arg-type]


class WhoPublishesTests(_NoFeedMixin, unittest.TestCase):
    def test_the_home_page_says_who_publishes_the_site_and_claims_nothing_else(self) -> None:
        _status, _headers, body = _call_wsgi("/")
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, flags=re.S)
        self.assertEqual(len(blocks), 1)
        data = json.loads(blocks[0])
        self.assertEqual(data["@context"], "https://schema.org")
        kinds = {item["@type"]: item for item in data["@graph"]}
        self.assertEqual(set(kinds), {"Organization", "WebSite"})
        self.assertEqual(kinds["Organization"]["name"], "PicWise")
        self.assertEqual(kinds["Organization"]["url"], _ORIGIN + "/")
        self.assertEqual(kinds["Organization"]["logo"], _ORIGIN + "/assets/picwise/icon-512.png")
        self.assertEqual(kinds["WebSite"]["inLanguage"], "en-GB")
        self.assertEqual(kinds["WebSite"]["publisher"], {"@id": kinds["Organization"]["@id"]})
        # No rating, no review, no offer, no search box: PicWise invents none.
        for word in ("Rating", "Review", "Offer", "SearchAction", "Product"):
            self.assertNotIn(word, blocks[0])

    def test_no_other_page_carries_such_data(self) -> None:
        for path in ("/about", "/terms", "/contact"):
            _status, _headers, body = _call_wsgi(path)
            self.assertNotIn("application/ld+json", body)


class TitleAndHeadingTests(_PreparedMixin, unittest.TestCase):
    def test_a_searchs_page_is_titled_and_headed_by_the_search(self) -> None:
        self._write_feed(_feed_rows())
        page = self._page("kettle")
        self.assertIn("<title>kettle — PicWise</title>", page)
        headings = re.findall(r"<h1[^>]*>(.*?)</h1>", page, flags=re.S)
        self.assertEqual(headings, ["Results for: kettle, cheapest first"])
        self.assertIn('<h1 class="pw-query-line">', page)

    def test_a_search_with_no_answer_has_its_title_and_no_empty_heading(self) -> None:
        self._write_feed(_feed_rows())
        page = self._page("dishwasher")
        self.assertIn("<title>dishwasher — PicWise</title>", page)
        self.assertNotIn("<h1", page)

    def test_a_searchs_words_are_written_safely_and_cut_when_long(self) -> None:
        self.assertEqual(seo.search_page_title("  power   bank 20000mah "), "power bank 20000mah — PicWise")
        self.assertEqual(seo.search_page_title(""), "")
        long = seo.search_page_title("kettle " * 30)
        self.assertLessEqual(len(long), 70 + len(" — PicWise"))
        self.assertTrue(long.endswith("… — PicWise"))
        self._write_feed(_feed_rows())
        page = self._page('</title><script>alert(1)</script>')
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt; — PicWise</title>", page)

    def test_the_home_page_keeps_its_own_title_and_heading(self) -> None:
        # This pins today's page of 2026-11-12, which since the owner's «ανέβασε» of 2026-11-24 is the home page with the store's switch off (the way back); the same guarantees on the store's pages: tests/test_picwise_home_store_live.py.
        home_store.set_home_store_on_for_tests(False)
        self.addCleanup(home_store.set_home_store_on_for_tests, None)
        self._write_feed(_feed_rows())
        page = self._page("")
        self.assertIn("<title>PicWise — Find the product you want in UK shops</title>", page)
        self.assertEqual(
            re.findall(r"<h1[^>]*>(.*?)</h1>", page, flags=re.S), ["Find the product you want in UK shops"]
        )


class LanguageTests(_NoFeedMixin, unittest.TestCase):
    def test_the_pages_are_english_as_written_for_the_united_kingdom(self) -> None:
        for path, query in (("/", ""), ("/search", "q=kettle"), ("/about", ""), ("/no-such-page", "")):
            with self.subTest(path=path):
                _status, _headers, body = _call_wsgi(path, query)
                self.assertIn('<html lang="en-GB">', body)


class LocalServerBasicsTests(protection.LocalServerTests):
    """The local server answers the same (`picwise_app.app`)."""

    # The protection tests of the class this borrows its server from run in their module.
    test_every_search_page_carries_noindex = None
    test_the_home_page_and_the_demo = None
    test_robots_txt_is_the_deployments = None
    test_json_routes_are_kept_out_of_the_index = None

    def test_the_sitemap_and_robots_are_the_deployments(self) -> None:
        for path in ("/sitemap.xml", "/robots.txt"):
            status, _headers, body = self._get(path)
            self.assertEqual(status, 200)
            self.assertEqual(body, _call_wsgi(path)[2])
        # With the site's declaration switched off, no sitemap on either.
        with mock.patch.object(seo, "DECLARE_TO_GOOGLE", False):
            status, _headers, body = self._get("/robots.txt")
            self.assertEqual((status, body), (200, _call_wsgi("/robots.txt")[2]))
            self.assertNotIn("Sitemap", body)
            with self.assertRaises(HTTPError) as missing:
                self._get("/sitemap.xml")
            self.assertEqual(missing.exception.code, 404)

    def test_the_home_page_says_its_address(self) -> None:
        _status, _headers, home = self._get("/")
        self.assertEqual(_canonical(home), [_ORIGIN + "/"])
        _status, _headers, search = self._get("/search?q=kettle")
        self.assertEqual(_canonical(search), [])
        self.assertIn("<title>kettle — PicWise</title>", search)


if __name__ == "__main__":
    unittest.main()
