"""The site's address, said in one file, and what a name it had before answers (31/12/2026).

`data/site_address.json` is read by the site (each page's canonical address, the sitemap, the feed), by the server's own watch, by the
counts of the health run and by the look from outside. Pinned here: while the site has had no other name nothing is sent anywhere; once it
has, an old name sends each asker to the same page of the new one, with all that was asked, and nowhere else; what watches the old name and
what proves it ours stays; and the front door opens every name the file says, or a visitor would be sent to a door that is shut.
"""
from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT / "deployment" / "server", ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import check_site_pages  # noqa: E402
import count_searches  # noqa: E402
import watch_site  # noqa: E402
from api.index import app as wsgi_app  # noqa: E402
from picwise_surface import seo, site_address  # noqa: E402

NEW, OLD = "picwise.example", "old.picwise.example"


def _ask(host: str, path: str, query: str = "", method: str = "GET") -> tuple[str, dict[str, str], bytes]:
    answered: dict = {}

    def start(status: str, headers: list[tuple[str, str]]) -> None:
        answered.update(status=status, headers=dict(headers))

    body = b"".join(wsgi_app({"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "HTTP_HOST": host,
                              "wsgi.input": io.BytesIO(b""), "wsgi.url_scheme": "https"}, start))
    return answered["status"], answered["headers"], body


class _Moved(unittest.TestCase):
    """The site as it would be after a move from OLD to NEW."""

    told: object = {"host": NEW, "earlier": [OLD]}

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "site_address.json"
        self.file.write_text(self.told if isinstance(self.told, str) else json.dumps(self.told), encoding="utf-8")
        patched = mock.patch.object(site_address, "ADDRESS_FILE", self.file)
        patched.start()
        self.addCleanup(patched.stop)


class TheOneFileTests(unittest.TestCase):
    def test_all_that_says_the_address_reads_it_there(self) -> None:
        told = json.loads(site_address.ADDRESS_FILE.read_text(encoding="utf-8"))
        name = told["host"]
        self.assertEqual((site_address.host(), site_address.origin()), (name, f"https://{name}"))
        self.assertEqual((seo.canonical_origin(), seo.DEFAULT_CANONICAL_ORIGIN), (f"https://{name}",) * 2)
        self.assertEqual((check_site_pages.SITE, watch_site.DOMAIN), (f"https://{name}", name))
        self.assertEqual(count_searches.site_hosts(site_address.ADDRESS_FILE), (name, *told["earlier"]))
        self.assertIn("data/site_address.json", (ROOT / ".github" / "workflows" / "server-health.yml").read_text(encoding="utf-8"))

    def test_the_front_door_opens_every_name_it_says(self) -> None:
        door = (ROOT / "deployment" / "web" / "Caddyfile").read_text(encoding="utf-8")
        opened = {name.strip() for line in re.findall(r"^([a-z0-9][a-z0-9., -]*)\{", door, re.MULTILINE) for name in line.split(",")}
        self.assertLessEqual({site_address.host(), *site_address.earlier_hosts()}, opened)

    def test_the_watch_and_the_counts_say_the_first_name_when_they_cannot_read_it(self) -> None:
        missing = ROOT / "data" / "no_such_file.json"
        self.assertEqual(watch_site.site_host(missing), site_address.FIRST_HOST)
        self.assertEqual(count_searches.site_hosts(missing), (site_address.FIRST_HOST,))


class NoOtherNameYetTests(_Moved):
    told = {"host": NEW, "earlier": []}

    def test_nothing_is_sent_anywhere(self) -> None:
        for host in (NEW, OLD, "127.0.0.1:8016", ""):
            self.assertEqual(site_address.moved_to({"HTTP_HOST": host, "PATH_INFO": "/about"}), "")
            self.assertEqual(_ask(host, "/about")[0], "200 OK")


class UnreadableTests(_Moved):
    told = "{"

    def test_the_first_name_is_said_and_nobody_is_sent_on(self) -> None:
        self.assertEqual((site_address.host(), site_address.earlier_hosts()), (site_address.FIRST_HOST, ()))


class WrongNamesTests(_Moved):
    told = {"host": NEW, "earlier": [NEW, OLD, OLD, "https://picwise.example/", "", "one word"]}

    def test_a_name_is_never_sent_to_itself_nor_a_wrong_one_kept(self) -> None:
        self.assertEqual(site_address.earlier_hosts(), (OLD,))
        self.assertEqual(site_address.moved_to({"HTTP_HOST": NEW, "PATH_INFO": "/"}), "")


class AnOldNameTests(_Moved):
    def test_each_page_leads_to_the_same_page_of_the_new_name_with_all_that_was_asked(self) -> None:
        for path, query, leads in (
            ("/", "", "/"),
            ("/", "s=pin", "/?s=pin"),
            ("/uk/tyres/", "s=ig&page=2", "/uk/tyres/?s=ig&page=2"),
            ("/search", "q=gold%20ring&max=20", "/search?q=gold%20ring&max=20"),
            ("/robots.txt", "", "/robots.txt"),
            ("/sitemap.xml", "", "/sitemap.xml"),
            ("/no-such-page", "", "/no-such-page"),
            ("/uk/caf\u00c3\u00a9 bar/", "", "/uk/caf%C3%A9%20bar/"),
        ):
            for method in ("GET", "HEAD"):
                with self.subTest(path=path, query=query, method=method):
                    status, headers, body = _ask(OLD, path, query, method)
                    self.assertEqual((status, headers["Location"], body), ("301 Moved Permanently", f"https://{NEW}{leads}", b""))
                    self.assertEqual(headers["Cache-Control"], site_address.MOVED_CACHE_CONTROL)
                    self.assertIn("X-Content-Type-Options", headers)

    def test_nobody_is_sent_to_another_site(self) -> None:
        for path, query in (("//evil.example/x", ""), ("/\\evil.example", ""), ("/@evil.example", ""), ("/x", "a=1\r\nSet-Cookie: b=2")):
            leads = _ask(OLD, path, query)[1]["Location"]
            self.assertTrue(re.match(rf"https://{re.escape(NEW)}/[^/]", leads), leads)
            self.assertNotRegex(leads, r"[\r\n ]")

    def test_whatever_capitals_or_port_the_old_name_is_asked_with(self) -> None:
        for host in (OLD.upper(), f"{OLD}:443", f"{OLD}."):
            self.assertEqual(site_address.moved_to({"HTTP_HOST": host, "PATH_INFO": "/about"}), f"https://{NEW}/about")

    def test_a_page_left_open_may_send_its_search_to_the_name_that_is_coming(self) -> None:
        # A browser refuses a form that is sent on to a name its page did not allow: at a move the search box of every open page would have stopped.
        from picwise_app.app import CONTENT_SECURITY_POLICY, content_security_policy

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "site_address.json"
            for held, names in (({"host": "a.example", "coming": ["B.example ", "b.example", "no name", "b.example/evil"]}, ("b.example",)), ({"host": "a.example"}, ()), ([], ())):
                with self.subTest(held=held):
                    path.write_text(json.dumps(held), encoding="utf-8")
                    self.assertEqual(site_address.coming_hosts(path), names)
            self.assertEqual(site_address.coming_hosts(Path(folder) / "none.json"), ())
        self.assertIn("form-action 'self' https://b.example; ", content_security_policy(("b.example",)))
        # None is coming: what the live site says.
        self.assertEqual(site_address.coming_hosts(), ())
        self.assertIn("form-action 'self'; frame-ancestors 'none'", CONTENT_SECURITY_POLICY)

    def test_a_release_is_checked_under_the_name_the_site_has(self) -> None:
        script = (ROOT / "deployment" / "server" / "compare_with_vercel.py").read_text(encoding="utf-8")
        self.assertNotIn('"picwise.subby.cloud"', script)
        self.assertIn('"site_address.json"', script)

    def test_what_watches_the_old_name_and_what_proves_it_ours_stays(self) -> None:
        for path, query in (("/health", ""), ("/health", "day=31"), (seo.GOOGLE_PROOF_PATH, ""), (seo.INDEXNOW_PATH, "")):
            self.assertEqual(_ask(OLD, path, query)[0], "200 OK", path)
        self.assertEqual(site_address.moved_to({"HTTP_HOST": OLD, "PATH_INFO": "/prepared.json"}), "")

    def test_the_new_name_and_the_server_itself_answer_as_ever(self) -> None:
        for host in (NEW, "127.0.0.1:8016"):
            status, _headers, body = _ask(host, "/about")
            self.assertEqual(status, "200 OK")
            self.assertIn(f'<link rel="canonical" href="https://{NEW}/about">', body.decode("utf-8"))

    def test_the_visitors_words_are_not_sent_on(self) -> None:
        # The page's own report of a search is a POST: an open page of the old name goes on making it there.
        self.assertNotEqual(_ask(OLD, "/searched", method="POST")[0], "301 Moved Permanently")

    def test_a_press_that_comes_from_a_page_of_the_old_name_is_a_visitors(self) -> None:
        chrome = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
        press = {"HTTP_USER_AGENT": chrome, "HTTP_HOST": NEW}
        self.assertFalse(seo.only_calls_itself_a_browser({**press, "HTTP_REFERER": f"https://{OLD}/uk/tyres/"}))
        self.assertTrue(seo.only_calls_itself_a_browser({**press, "HTTP_REFERER": "https://other.example/"}))

    def test_the_visits_count_knows_both_names_for_the_sites_own(self) -> None:
        with mock.patch.object(count_searches, "OWN_HOSTS", count_searches.site_hosts(self.file)):
            for name in (NEW, OLD):
                self.assertEqual(count_searches.where_from("/", f"https://{name}/search?q=x"), "the site itself")
                self.assertEqual(count_searches.page_word(f"https://{name}/uk/laptops/?s=pin"), "our link pin")
            self.assertEqual(count_searches.where_from("/", "https://other.example/"), "another site")


if __name__ == "__main__":
    unittest.main()
