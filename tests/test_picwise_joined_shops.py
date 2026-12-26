"""The shops that say yes at Awin come in by themselves (`picwise_providers.joined_shops`;
owner, 2026-12-25: «θα βάλουμε κι άλλους μέσα δεν θα ξαναπώ ότι πρέπει να γίνει ναι»;
`docs/PICWISE_DAILY_WORK.md`, "The general manager's order", step 1).

Every shop, feed and link here is invented; `file://` links stand in for Awin's.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "src", ROOT / "deployment" / "bot", ROOT / "deployment" / "server"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_providers import awin_adapter, joined_shops as J  # noqa: E402
from picwise_providers.prepared_catalogue import _FROZEN_FILES  # noqa: E402

KEY = "0123456789abcdef0123456789abcdef"
FIRST = f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/language/en/fid/11,12/columns/id,title/format/csv/"
SECOND = f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/language/en/fid/21%2C22/bid/5/columns/aw_product_id/"
TODAY = date(2026, 12, 26)


def _row(feed: str, advertiser: str, name: str, products: str = "1,000", *, language: str = "English",
         region: str = "GB", imported: str = "2026-12-25 03:10:00") -> dict[str, str]:
    return {"Advertiser ID": advertiser, "Advertiser Name": name, "Primary Region": region, "Membership Status": "active",
            "Feed ID": feed, "Feed Name": "Datafeed", "Language": language, "Last Imported": imported,
            "No of products": products}


LINKED = [_row("11", "101", "Kettle Shop"), _row("12", "102", "Lamp Shop"), _row("21", "201", "Sofa Shop"),
          _row("22", "202", "Desk Shop")]


class TheLinkTests(unittest.TestCase):
    def test_the_feeds_a_link_names(self) -> None:
        self.assertEqual(J.feeds_of_link(FIRST), ("11", "12"))
        self.assertEqual(J.feeds_of_link(SECOND), ("21", "22"))
        self.assertEqual(J.feeds_of_link(f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/cid/97,98/"), ())
        self.assertEqual(J.feeds_of_link(""), ())

    def test_the_feeds_added_once_after_its_own_and_nothing_else_changed(self) -> None:
        longer = J.with_feeds(FIRST, ["31", "12", "31", "not a number", "32"])
        self.assertEqual(longer, FIRST.replace("/fid/11,12/", "/fid/11,12,31,32/"))
        self.assertEqual(J.with_feeds(SECOND, ["31"]), SECOND.replace("/fid/21%2C22/", "/fid/21,22,31/"))
        self.assertEqual(J.with_feeds(FIRST, []), FIRST)
        no_feeds = f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/cid/97,98/"
        self.assertEqual(J.with_feeds(no_feeds, ["31"]), no_feeds)


class TheNightsListTests(unittest.TestCase):
    def choose(self, joined, rows, **words):
        words.setdefault("today", TODAY)
        return J.choose_feeds(joined, LINKED + rows, [FIRST, SECOND], **words)

    def test_a_joined_shop_neither_link_carries_comes_in(self) -> None:
        choice = self.choose({"101", "201", "301"}, [_row("31", "301", "Golf Shop", "11,283"), _row("41", "401", "Tool Shop")])
        self.assertEqual([(feed.shop, feed.feed, feed.products, feed.since) for feed in choice.feeds],
                         [("Golf Shop", "31", 11283, "2026-12-26")])
        self.assertEqual(choice.new, choice.feeds)
        self.assertEqual(choice.out, ())

    def test_one_feed_a_shop_in_english_for_the_uk_the_largest(self) -> None:
        choice = self.choose({"301", "302"}, [
            _row("31", "301", "Golf Shop", "90,000", region="US"), _row("32", "301", "Golf Shop", "70,000", language="German"),
            _row("33", "301", "Golf Shop", "200"), _row("34", "301", "Golf Shop", "500"),
            _row("35", "302", "Paris Shop", "900", language="French", region="FR")])
        self.assertEqual([feed.feed for feed in choice.feeds], ["34"])
        self.assertEqual(choice.left_aside, (("Paris Shop", "no feed in English for the UK"),))

    def test_an_old_or_empty_feed_does_not_come_in(self) -> None:
        choice = self.choose({"301", "302", "303"}, [
            _row("31", "301", "Old Shop", imported="2026-12-18 23:59:00"), _row("32", "302", "Empty Shop", "0"),
            _row("33", "303", "Week Shop", imported="2026-12-19 00:01:00")])
        self.assertEqual([feed.shop for feed in choice.feeds], ["Week Shop"])
        self.assertEqual({name for name, _why in choice.left_aside}, {"Old Shop", "Empty Shop"})

    def test_a_shop_the_owner_left_out_never_comes(self) -> None:
        choice = self.choose({"301"}, [_row("31", "301", "PCHUB.UK")], left_out={"pchub.uk"})
        self.assertEqual(choice.feeds, ())
        self.assertEqual(choice.left_aside, (("PCHUB.UK", "left out by the owner"),))

    def test_a_few_new_shops_a_night_the_largest_first(self) -> None:
        rows = [_row(str(30 + n), str(300 + n), f"Shop {n}", str(n * 100)) for n in range(1, 7)]
        joined = {str(300 + n) for n in range(1, 7)}
        first = self.choose(joined, rows)
        self.assertEqual([feed.shop for feed in first.feeds], ["Shop 6", "Shop 5", "Shop 4"])
        self.assertEqual(first.waiting, ("Shop 3", "Shop 2", "Shop 1"))
        # The next night the first three are in the second link's copy: the list's own, not a link's.
        copies = {"101", "102", "201", "202", "304", "305", "306"}
        second = self.choose(joined, rows, before=first.feeds, in_copies=copies, today=date(2026, 12, 27))
        self.assertEqual({feed.shop for feed in second.feeds}, {f"Shop {n}" for n in range(1, 7)})
        self.assertEqual([feed.shop for feed in second.new], ["Shop 3", "Shop 2", "Shop 1"])
        self.assertEqual({feed.since for feed in second.feeds}, {"2026-12-26", "2026-12-27"})

    def test_a_shop_found_in_the_copies_is_a_links_whatever_the_link_says(self) -> None:
        # A link that names no feeds one by one: what it brought the night before is its own.
        choice = J.choose_feeds({"501", "301"}, [_row("51", "501", "Rug Shop"), _row("31", "301", "Golf Shop")],
                                [f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/cid/97/"],
                                in_copies={"501"}, today=TODAY)
        self.assertEqual([feed.shop for feed in choice.feeds], ["Golf Shop"])

    def test_a_shop_that_is_in_stays_with_its_feed_while_joined_and_listed(self) -> None:
        before = (J.JoinedFeed("31", "301", "Golf Shop", 900, "2026-12-01", "2026-12-02"),
                  J.JoinedFeed("32", "302", "Toy Shop", 50, "2026-12-01", "2026-12-02"),
                  J.JoinedFeed("33", "303", "Yarn Shop", 50, "2026-12-01", "2026-12-02"))
        choice = self.choose({"301", "303"}, [
            _row("31", "301", "Golf Shop", "850", imported="2026-12-01 01:00:00"), _row("39", "301", "Golf Shop", "9,000"),
            _row("32", "302", "Toy Shop"), _row("38", "303", "Yarn Shop", "60")], before=before)
        self.assertEqual([(feed.shop, feed.feed, feed.products, feed.since) for feed in choice.feeds],
                         [("Golf Shop", "31", 850, "2026-12-02"), ("Yarn Shop", "38", 60, "2026-12-02")])
        self.assertEqual([feed.shop for feed in choice.out], ["Toy Shop"])
        self.assertFalse(choice.kept_as_it_was)

    def test_many_gone_at_once_is_a_reading_gone_wrong(self) -> None:
        before = tuple(J.JoinedFeed(str(30 + n), str(300 + n), f"Shop {n}", 10, "2026-12-20", "2026-12-20") for n in range(1, 6))
        choice = self.choose(set(), [], before=before)
        self.assertTrue(choice.kept_as_it_was)
        self.assertEqual(choice.feeds, before)

    def test_a_shop_a_new_link_of_his_names_leaves_the_list_and_counts_as_no_loss(self) -> None:
        before = tuple(J.JoinedFeed(str(20 + n), str(200 + n), f"Shop {n}", 10, "2026-12-20", "2026-12-20") for n in (1, 2))
        many = before + tuple(J.JoinedFeed(str(10 + n), str(100 + n), f"Shop {n + 2}", 10, "2026-12-20", "2026-12-20") for n in (1, 2))
        choice = self.choose({"101", "102", "201", "202"}, [], before=many)
        self.assertEqual(choice.feeds, ())
        self.assertFalse(choice.kept_as_it_was)

    def test_the_line_of_the_log_names_shops_and_never_a_feeds_number(self) -> None:
        choice = self.choose({"301", "302"}, [_row("987654", "301", "Golf Shop", "11,283"),
                                              _row("987655", "302", "Old Shop", imported="2026-11-01")])
        line = J.say_choice(choice, on=True)
        self.assertIn("1 asked for beside the second link; new Golf Shop (11,283 products)", line)
        self.assertIn("Old Shop (its feed not imported in the last 7 days, or empty)", line)
        off = J.say_choice(J.only_told(choice), on=False)
        self.assertIn("0 asked for beside the second link; the switch is off, these would come: Golf Shop", off)
        self.assertNotIn("98765", line + off)


class TheFileAndTheSwitchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.feeds = (J.JoinedFeed("31", "301", "Golf Shop", 900, "2026-12-25", "2026-12-26"),
                      J.JoinedFeed("32", "302", "Toy Shop", 50, "2026-12-25", "2026-12-26"))

    def test_the_list_written_and_read_again(self) -> None:
        path = self.folder / J.LIST_NAME
        J.write_list(path, J.Choice(feeds=self.feeds, waiting=("Yarn Shop",)), now=datetime(2026, 12, 26, 3, 9, tzinfo=timezone.utc))
        self.assertEqual(J.read_list(path), self.feeds)
        self.assertEqual([item.name for item in self.folder.iterdir()], [J.LIST_NAME])
        path.write_text("{\"feeds\": [{\"feed\": 1}]}", encoding="utf-8")
        self.assertEqual(J.read_list(path), ())
        path.write_text("half a fi", encoding="utf-8")
        self.assertEqual(J.read_list(path), ())
        self.assertEqual(J.read_list(self.folder / "none.json"), ())
        self.assertEqual(J.read_list(None), ())

    def test_the_link_is_longer_only_with_the_switch_on_and_the_list_named(self) -> None:
        path = self.folder / J.LIST_NAME
        J.write_list(path, J.Choice(feeds=self.feeds))
        on, off = self.folder / "on.json", self.folder / "off.json"
        on.write_text('{"on": true}', encoding="utf-8")
        off.write_text('{"on": "true"}', encoding="utf-8")
        with mock.patch.dict(os.environ, {J.LIST_FILE_ENV: str(path)}):
            with mock.patch.object(J, "SWITCH_FILE", on):
                self.assertEqual(J.link_with_joined(FIRST), FIRST.replace("/fid/11,12/", "/fid/11,12,31,32/"))
            with mock.patch.object(J, "SWITCH_FILE", off):
                self.assertEqual(J.link_with_joined(FIRST), FIRST)
        with mock.patch.dict(os.environ), mock.patch.object(J, "SWITCH_FILE", on):
            os.environ.pop(J.LIST_FILE_ENV, None)
            self.assertEqual(J.link_with_joined(FIRST), FIRST)

    def test_the_switch_is_frozen_with_the_code_and_says_yes_or_no(self) -> None:
        self.assertIn("data/joined_shops_switch.json", _FROZEN_FILES)
        self.assertIsInstance(json.loads(J.SWITCH_FILE.read_text(encoding="utf-8"))["on"], bool)

    def test_the_preparation_is_told_where_the_recording_writes_it(self) -> None:
        service = (ROOT / "deployment" / "server" / "picwise-prepare.service").read_text(encoding="utf-8")
        named = re.search(rf"^Environment={J.LIST_FILE_ENV}=(\S+)$", service, re.MULTILINE)
        self.assertIsNotNone(named)
        self.assertEqual(named.group(1), f"/srv/picwise/shared/checks/{J.LIST_NAME}")


COLUMNS = ["aw_product_id", "product_name", "merchant_id", "merchant_name", "search_price", "currency", "aw_deep_link",
           "merchant_image_url", "in_stock", "merchant_category"]


def _feed(path: Path, shops: dict[str, tuple[str, int]]) -> None:
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(COLUMNS)
    for advertiser, (name, count) in shops.items():
        for number in range(count):
            writer.writerow([f"{advertiser}{number:04d}", f"{name} kettle {number}", advertiser, name, "19.99", "GBP",
                             f"https://shop.example.invalid/{advertiser}/{number}",
                             f"https://shop.example.invalid/{advertiser}/{number}.jpg", "1", "Kettles"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(text.getvalue().encode("utf-8")))


class TheDownloadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.cache = self.folder / "cache"
        for name, value in (("AWIN_FEED_CACHE_DIR", str(self.cache)),):
            patcher = mock.patch.dict(os.environ, {name: value})
            patcher.start()
            self.addCleanup(patcher.stop)
        awin_adapter._FAILED_FETCHES.clear()
        awin_adapter._REFUSED_JOINED.clear()
        awin_adapter._LAST_JOINED = None
        self.addCleanup(awin_adapter._FAILED_FETCHES.clear)
        self.addCleanup(awin_adapter._REFUSED_JOINED.clear)
        self.addCleanup(setattr, awin_adapter, "_LAST_JOINED", None)
        self.own = self.folder / "awin" / "fid" / "21,22" / "feed.csv"
        self.longer = self.folder / "awin" / "fid" / "21,22,31" / "feed.csv"
        _feed(self.own, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40)})
        self.link = self.own.as_uri()
        self.slept: list[float] = []

    def ask(self):
        return awin_adapter.materialize_feed_url(self.link, with_joined=J.with_feeds(self.link, ["31"]), sleep=self.slept.append)

    def shops(self, path: str) -> set[str]:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            return {row["merchant_id"] for row in csv.DictReader(handle)}

    def test_the_joined_shops_come_in_the_links_own_copy(self) -> None:
        _feed(self.longer, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40), "301": ("Golf Shop", 5)})
        path, errors = self.ask()
        self.assertEqual(errors, ())
        self.assertEqual(path, awin_adapter._feed_cache_path(self.link))
        self.assertEqual(self.shops(path), {"201", "202", "301"})
        # One copy for the bots to read (`picwise_awin_feed_*.bin`), and its mark beside it, which
        # tells nothing of the link.
        self.assertEqual([item.name for item in self.cache.glob("picwise_awin_feed_*.bin")], [Path(path).name])
        self.assertEqual({item.name for item in self.cache.iterdir()}, {Path(path).name, Path(path).name + ".asked"})
        self.assertRegex(Path(f"{path}.asked").read_text(encoding="ascii"), r"^[0-9a-f]{20}$")
        self.assertEqual(awin_adapter.last_joined(), "asked")
        self.assertEqual(self.slept, [])

    def test_a_fresh_copy_asked_without_them_is_asked_for_again_and_once(self) -> None:
        # A deployment of the evening of 25/12 would have left a copy under six hours old for the
        # night's preparation, which would have passed the shops over without a word.
        path, _errors = awin_adapter.materialize_feed_url(self.link)
        self.assertEqual(self.shops(path), {"201", "202"})
        _feed(self.longer, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40), "301": ("Golf Shop", 5)})
        self.assertEqual(self.shops(self.ask()[0]), {"201", "202", "301"})
        # Fresh now for the same list, and for whoever is given no list; asked again for another.
        self.longer.unlink()
        self.own.unlink()
        self.assertEqual(self.shops(self.ask()[0]), {"201", "202", "301"})
        self.assertEqual(self.shops(awin_adapter.materialize_feed_url(self.link)[0]), {"201", "202", "301"})
        other = self.folder / "awin" / "fid" / "21,22,31,32" / "feed.csv"
        _feed(other, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40), "301": ("Golf Shop", 5), "302": ("Toy Shop", 5)})
        again, _errors = awin_adapter.materialize_feed_url(self.link, with_joined=J.with_feeds(self.link, ["31", "32"]))
        self.assertEqual(self.shops(again), {"201", "202", "301", "302"})
        self.assertEqual(self.slept, [])

    def test_refused_while_the_copy_is_fresh_it_serves_and_is_not_asked_again(self) -> None:
        path, _errors = awin_adapter.materialize_feed_url(self.link)
        self.own.unlink()
        for _time in range(2):
            again, errors = self.ask()
            self.assertEqual((again, errors, self.shops(again)), (path, (), {"201", "202"}))
        self.assertEqual(self.slept, [awin_adapter._JOINED_RETRY_SECONDS])
        self.assertEqual(awin_adapter.last_joined(), "refused")

    def test_the_link_as_it_is_leaves_no_mark(self) -> None:
        _feed(self.longer, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40), "301": ("Golf Shop", 5)})
        path, _errors = self.ask()
        os.utime(path, (0, 0))
        awin_adapter.materialize_feed_url(self.link)
        self.assertEqual([item.name for item in self.cache.iterdir()], [Path(path).name])
        self.assertEqual(self.shops(path), {"201", "202"})

    def test_refused_twice_the_link_is_asked_as_he_gave_it(self) -> None:
        path, errors = self.ask()  # no such longer feed
        self.assertEqual(errors, ())
        self.assertEqual(self.shops(path), {"201", "202"})
        self.assertEqual(self.slept, [awin_adapter._JOINED_RETRY_SECONDS])
        self.assertEqual(awin_adapter.last_joined(), "refused")
        self.assertEqual([item.name for item in self.cache.iterdir()], [Path(path).name])

    def test_an_answer_that_is_no_feed_is_a_refusal(self) -> None:
        self.longer.parent.mkdir(parents=True)
        self.longer.write_text("One of the feeds is not available to you", encoding="utf-8")
        path, _errors = self.ask()
        self.assertEqual(self.shops(path), {"201", "202"})
        self.assertEqual(awin_adapter.last_joined(), "refused")

    def test_an_answer_far_smaller_than_the_copy_is_a_refusal(self) -> None:
        path, _errors = awin_adapter.materialize_feed_url(self.link)
        os.utime(path, (0, 0))
        _feed(self.longer, {"301": ("Golf Shop", 5)})
        again, _errors = self.ask()
        self.assertEqual(again, path)
        self.assertEqual(self.shops(path), {"201", "202"})
        self.assertEqual(awin_adapter.last_joined(), "refused")

    def test_an_answer_cut_short_is_a_refusal_and_leaves_nothing_behind(self) -> None:
        from http.client import IncompleteRead

        real, asked = awin_adapter.urlopen, []

        class CutShort:
            def __enter__(self):
                return self

            def __exit__(self, *_error) -> None:
                return None

            def read(self, _size: int) -> bytes:
                raise IncompleteRead(b"half a feed")

        def urlopen(url: str, timeout: float):
            asked.append(url)
            # The longer list's link alone: a temporary folder's name may hold a "31" of its own.
            return real(url, timeout=timeout) if url == self.link else CutShort()

        with mock.patch.object(awin_adapter, "urlopen", urlopen):
            path, errors = self.ask()
        self.assertEqual((errors, len(asked)), ((), 3))
        self.assertEqual(self.shops(path), {"201", "202"})
        self.assertEqual([item.name for item in self.cache.iterdir()], [Path(path).name])

    def test_both_refused_the_copy_of_before_serves(self) -> None:
        path, _errors = awin_adapter.materialize_feed_url(self.link)
        kept = Path(path).read_bytes()
        old = datetime.now().timestamp() - 7 * 3600
        os.utime(path, (old, old))
        self.own.unlink()
        again, errors = self.ask()
        self.assertEqual(again, path)
        self.assertIn("serving_previous_feed_copy", errors)
        self.assertEqual(Path(path).read_bytes(), kept)

    def test_the_preparation_asks_so_with_the_switch_on(self) -> None:
        _feed(self.longer, {"201": ("Sofa Shop", 40), "202": ("Desk Shop", 40), "301": ("Golf Shop", 5)})
        listed = self.folder / J.LIST_NAME
        J.write_list(listed, J.Choice(feeds=(J.JoinedFeed("31", "301", "Golf Shop", 5, "2026-12-25", "2026-12-26"),)))
        for on, shops in ((False, {"201", "202"}), (True, {"201", "202", "301"})):
            with self.subTest(on=on), mock.patch.dict(os.environ, {
                    J.LIST_FILE_ENV: str(listed), awin_adapter.SECOND_FEED_URL_ENV: self.link}):
                os.environ.pop(awin_adapter.SECOND_FEED_FILE_ENV, None)
                for copy in self.cache.glob("*"):
                    copy.unlink()
                with mock.patch.object(J, "joined_shops_on", return_value=on):
                    config = awin_adapter.second_feed_config_from_env()
                self.assertEqual(self.shops(config.feed_file), shops)


class TheRecordingTests(unittest.TestCase):
    def test_the_night_names_the_feeds_and_never_stops_for_them(self) -> None:
        import shop_checks_bot as bot

        folder = Path(tempfile.mkdtemp())
        said: list[str] = []
        seen = {"feed_rows": LINKED + [_row("31", "301", "Golf Shop", "11,283"), _row("32", "302", "PCHUB.UK")],
                "links": [FIRST, SECOND], "in_copies": {"101", "102", "201", "202"}, "joined": {"101", "201", "301", "302"}}
        with mock.patch.object(J, "joined_shops_on", return_value=True):
            note = bot.name_joined_feeds(seen, folder, night=TODAY, say=said.append)
        self.assertEqual([feed.shop for feed in J.read_list(folder / J.LIST_NAME)], ["Golf Shop"])
        self.assertEqual(note, {"on": True, "listed": 1, "new": ["Golf Shop"], "out": [], "waiting": 0, "kept_as_it_was": False})
        self.assertIn("Golf Shop (11,283 products)", said[-1])
        self.assertNotIn(KEY, " ".join(said))
        kept = (folder / J.LIST_NAME).read_bytes()
        self.assertEqual(bot.name_joined_feeds({}, folder, night=TODAY, say=said.append), {"why": "Awin's lists not read whole"})
        self.assertIn("the last list stands", said[-1])
        self.assertEqual(bot.name_joined_feeds({**seen, "joined": None}, folder, night=TODAY, say=said.append),
                         {"why": "not named (TypeError)"})
        self.assertIn("not named (TypeError); the last list stands", said[-1])
        self.assertEqual((folder / J.LIST_NAME).read_bytes(), kept)

    def test_with_the_switch_off_the_shops_are_told_and_none_is_listed(self) -> None:
        # So that the night it is turned on brings a few shops, not every shop at once.
        import shop_checks_bot as bot

        folder = Path(tempfile.mkdtemp())
        rows = LINKED + [_row(str(30 + n), str(300 + n), f"Shop {n}", str(n * 100)) for n in range(1, 7)]
        seen = {"feed_rows": rows, "links": [FIRST, SECOND], "in_copies": {"101", "102", "201", "202"},
                "joined": {str(300 + n) for n in range(1, 7)}}
        said: list[str] = []
        with mock.patch.object(J, "joined_shops_on", return_value=False):
            note = bot.name_joined_feeds(seen, folder, night=TODAY, say=said.append)
        self.assertEqual(J.read_list(folder / J.LIST_NAME), ())
        self.assertEqual((note["on"], note["listed"], note["new"], note["waiting"]), (False, 0, [], 6))
        self.assertIn("the switch is off, these would come: Shop 6, Shop 5, Shop 4, Shop 3, Shop 2, Shop 1", said[-1])
        with mock.patch.object(J, "joined_shops_on", return_value=True):
            note = bot.name_joined_feeds(seen, folder, night=date(2026, 12, 27), say=lambda line: None)
        self.assertEqual((note["listed"], note["new"], note["waiting"]), (3, ["Shop 6", "Shop 5", "Shop 4"], 3))

    def test_awins_reading_gives_it_what_it_needs_only_when_whole(self) -> None:
        import print_programmes as awin
        import shop_checks_bot as bot

        folder = Path(tempfile.mkdtemp())
        text = io.StringIO()
        csv.writer(text).writerows([["merchant_id", "merchant_name"], ["101", "Kettle Shop"]])
        (folder / "picwise_awin_feed_a.bin").write_bytes(gzip.compress(text.getvalue().encode("utf-8")))
        listing = io.StringIO()
        writer = csv.DictWriter(listing, fieldnames=list(LINKED[0]))
        writer.writeheader()
        writer.writerows(LINKED + [_row("31", "301", "Golf Shop")])
        environ = {"AWIN_API_TOKEN": "tok-0123456789ab", "AWIN_PUBLISHER_ID": "999111", "AWIN_FEED_URL": FIRST,
                   "AWIN_FEED_URL_AWIN": SECOND}

        def get(feeds_answer: int):
            def answer(url: str, headers) -> tuple[int, bytes]:
                if "/datafeed/list/" in url:
                    return feeds_answer, listing.getvalue().encode("utf-8")
                joined = [{"id": 101}, {"id": 301}] if "relationship=joined" in url else []
                return 200, json.dumps(joined).encode("utf-8")
            return answer

        for answers, whole in ((200, True), (500, False)):
            seen: dict = {}
            reading, _imports = bot.read_awin(environ, cache_dir=str(folder), say=lambda line: None, get=get(answers),
                                              sleep=lambda seconds: None, seen=seen)
            self.assertEqual(reading, {"Kettle Shop": ("joined", "")})
            self.assertEqual(bool(seen), whole)
            if whole:
                self.assertEqual((seen["joined"], seen["in_copies"]), ({"101", "301"}, {"101"}))
                self.assertEqual(len(seen["feed_rows"]), 5)
        self.assertTrue(awin.RELATIONSHIPS)


if __name__ == "__main__":
    unittest.main()
