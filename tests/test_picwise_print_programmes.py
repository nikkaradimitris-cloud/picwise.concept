"""Which of the catalogue's shops PicWise's Awin account is joined to, and how fresh each
shop's feed is (`deployment/server/print_programmes.py`; task 3 of the work split by model,
21/11: «Awin's feed list and programmes (joined, last update)»; read from Awin, never by a
click). Pinned here: the shops are the advertisers of every copy of the feed; each is met
with its programme by its id, under PicWise's relationship to it, and with its feeds'
membership and last import; the site's products are counted by relationship; and no token,
key, account id or link reaches the printed lines.

Every value is invented: `.invalid` links, fictional keys, ids and names.
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("print_programmes", ROOT / "deployment" / "server" / "print_programmes.py")
programmes = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = programmes
_spec.loader.exec_module(programmes)

TOKEN = "tok-0f0f0f0f0f0f0f0f0f0f"
KEY = "feedkey0123456789abcdef"
PUBLISHER = "7654321"
FIRST = f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/fid/1,2/format/csv"
SECOND = f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/fid/9/format/csv/awin"


def _copy(path: Path, header: list[str], rows: list[list[str]], *, hours_ago: float = 0.0) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    when = time.time() - hours_ago * 3600
    os.utime(path, (when, when))


def _answers() -> dict[str, tuple[int, bytes]]:
    def listing(*rows: dict) -> tuple[int, bytes]:
        return 200, json.dumps(list(rows)).encode()

    api = programmes.PROGRAMMES_API
    feed_list = io.StringIO()
    writer = csv.writer(feed_list)
    writer.writerow(["Advertiser ID", "Advertiser Name", "Primary Region", "Membership Status", "Feed ID", "Feed Name",
                     "Language", "Vertical", "Last Imported", "Last Checked", "No of products", "URL"])
    writer.writerow(["101", "Kettle Shop", "GB", "active", "1", "Main", "en", "Home", "2026-11-21 03:10:00",
                     "2026-11-21 04:00:00", "900", f"https://feeds.example.invalid/x/apikey/{KEY}/fid/1"])
    writer.writerow(["202", "Tool Shop", "GB", "not joined", "9", "All", "en", "DIY", "2026-11-18 22:00:00",
                     "2026-11-21 04:00:00", "5000", f"https://feeds.example.invalid/x/apikey/{KEY}/fid/9"])
    return {
        programmes.ACCOUNTS_API: (200, json.dumps({"accounts": [{"accountId": PUBLISHER, "accountType": "publisher"}]}).encode()),
        api.format(publisher=PUBLISHER, relationship="joined"): listing({"id": 101, "name": "Kettle Shop", "status": "Active"}),
        api.format(publisher=PUBLISHER, relationship="pending"): listing(),
        api.format(publisher=PUBLISHER, relationship="notjoined"): listing({"id": 202, "name": "Tool Shop", "status": "Active",
                                                                            "linkStatus": "Offline"}),
        api.format(publisher=PUBLISHER, relationship="suspended"): listing(),
        api.format(publisher=PUBLISHER, relationship="rejected"): (401, b'{"error":"unauthorised"}'),
        programmes.FEED_LIST.format(key=KEY): (200, feed_list.getvalue().encode()),
    }


class ProgrammesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        cache = self.folder / "cache"
        cache.mkdir()
        _copy(cache / "picwise_awin_feed_a.bin", ["id", "title", "advertiser_id", "advertiser_name"],
              [["g1", "Kettle", "101", "Kettle Shop"], ["g2", "Lamp", "303", "Lamp Shop"]], hours_ago=0.1)
        _copy(cache / "picwise_awin_feed_b.bin", ["aw_product_id", "product_name", "merchant_id", "merchant_name"],
              [["a1", "Drill", "202", "Tool Shop"]])
        _copy(cache / "picwise_awin_feed_old.bin", ["aw_product_id", "merchant_id", "merchant_name"],
              [["o1", "404", "Gone Shop"]], hours_ago=200)
        note = {"balance": {"by_shop": [{"shop": "Tool Shop", "products": 600}, {"shop": "Kettle Shop", "products": 300},
                                        {"shop": "Lamp Shop", "products": 100}]}}
        (self.folder / "prepared.json").write_text(json.dumps(note), encoding="utf-8")
        self.asked: list[str] = []
        self.answers = _answers()

    def get(self, url: str, headers) -> tuple[int, bytes]:
        self.asked.append(url)
        return self.answers.get(url, (404, b""))

    def run_it(self, environ: dict) -> str:
        out = io.StringIO()
        with redirect_stdout(out):
            code = programmes.main(get=self.get, sleep=lambda seconds: None, environ=environ,
                                   cache_dir=str(self.folder / "cache"), note=str(self.folder / "prepared.json"),
                                   now=datetime(2026, 11, 21, 15, 0, tzinfo=timezone.utc))
        self.assertEqual(code, 0)
        return out.getvalue()

    def test_each_shop_with_its_relationship_its_feed_and_the_sites_products(self) -> None:
        text = self.run_it({"AWIN_API_TOKEN": TOKEN, "AWIN_FEED_URL": FIRST, "AWIN_FEED_URL_AWIN": SECOND})
        self.assertIn("the feed's copies: 2; advertisers in them: 3", text)
        self.assertIn("programmes, joined: 1 (Active 1)", text)
        self.assertIn("programmes, notjoined: 1 (Active 1)", text)
        self.assertIn("programmes, rejected: Awin answered 401", text)
        self.assertIn("the feed list: 2 feeds of 2 advertisers; membership: active 1, not joined 1", text)
        self.assertIn("the catalogue's shops: 3 advertisers in the feed's copies, 1,000 products on the site", text)
        self.assertIn("  notjoined: 1 shops, 600 products (60.0%); its links: Offline 1", text)
        self.assertIn("  joined: 1 shops, 300 products (30.0%); its links: - 1", text)
        self.assertIn("  in no list: 1 shops, 100 products (10.0%)", text)
        self.assertIn("shops whose newest feed Awin last imported over 7 days ago: 0, 0 products on the site", text)
        lines = [line for line in text.splitlines() if line.endswith(")") and "(" in line and line[:9].strip()[:1].isdigit()]
        self.assertEqual(len(lines), 3)
        self.assertIn("notjoined", lines[0])
        self.assertIn("not joined", lines[0])
        self.assertIn("2026-11-18 22:00:00", lines[0])
        self.assertTrue(lines[0].endswith("Tool Shop (202)"))
        self.assertIn("no feed listed", lines[2])
        # The old copy's advertiser is no shop of the catalogue.
        self.assertNotIn("Gone Shop", text)

    def test_no_token_key_account_or_link_is_printed(self) -> None:
        text = self.run_it({"AWIN_API_TOKEN": TOKEN, "AWIN_FEED_URL": FIRST, "AWIN_FEED_URL_AWIN": SECOND})
        for secret in (TOKEN, KEY, PUBLISHER, FIRST, SECOND, "feeds.example.invalid"):
            self.assertNotIn(secret, text)
        # The feed list asked with the key its links carry.
        self.assertIn(programmes.FEED_LIST.format(key=KEY), self.asked)

    def test_without_secrets_nothing_is_asked(self) -> None:
        text = self.run_it({})
        self.assertEqual(self.asked, [])
        self.assertIn("no Awin token", text)
        self.assertIn("the feed list not read", text.replace("no feed link with a key in the server's secrets: the feed list not read", "the feed list not read"))
        self.assertNotIn("the applications of", text)

    def test_the_applications_are_counted_after_the_programmes_and_a_list_not_given_is_said(self) -> None:
        text = self.run_it({"AWIN_API_TOKEN": TOKEN, "AWIN_FEED_URL": FIRST, "AWIN_FEED_URL_AWIN": SECOND})
        applied = len(programmes.applications(programmes.APPLIED_LINES))
        # None of the record's shops is in the invented lists; the rejected list answered 401.
        self.assertIn(f"the applications of 2026-12-09: {applied} shops; in no list {applied}", text)
        self.assertIn("  not whole: Awin did not give the list of rejected; a shop of it shows as in no list", text)
        lines = text.splitlines()
        self.assertLess(next(i for i, line in enumerate(lines) if line.startswith("programmes, rejected")),
                        next(i for i, line in enumerate(lines) if line.startswith("the applications of")))

    def test_each_application_under_the_list_awin_gives_it(self) -> None:
        applied = programmes.applications(
            "# a heading, passed over\n"
            "- Kitchen: Kettle Shop (101), Pans, Ltd (102), Ovens (UK) (103)\n"
            "- Garden: Seed Shop (201), Hose Shop (202)\n"
            "not a line of shops: Nowhere (999)\n")
        self.assertEqual(applied, {"101": ("Kettle Shop", "Kitchen"), "102": ("Pans, Ltd", "Kitchen"),
                                   "103": ("Ovens (UK)", "Kitchen"), "201": ("Seed Shop", "Garden"),
                                   "202": ("Hose Shop", "Garden")})
        listed = {"101": {"relationship": "joined"}, "103": {"relationship": "joined"},
                  "102": {"relationship": "pending"}, "201": {"relationship": "rejected"}}
        out: list[str] = []
        programmes.report_applications(applied, listed, programmes.RELATIONSHIPS, out.append, on="2026-12-09")
        self.assertEqual(out, [
            "the applications of 2026-12-09: 5 shops; joined 2, pending 1, rejected 1, in no list 1",
            "  joined: Kettle Shop (101, Kitchen); Ovens (UK) (103, Kitchen)",
            "  rejected: Seed Shop (201, Garden)",
            "  in no list: Hose Shop (202, Garden)",
            "  joined by department: Kitchen 2",
        ])

    def test_the_joined_shops_feeds_are_told_without_a_link_or_an_id(self) -> None:
        # 23/12: the question of adding the approved shops goes to the owner; what each brings.
        applied = programmes.applications("- Kitchen: Kettle Shop (101), Pan Shop (102)\n- Garden: Seed Shop (201)\n")
        listed = {"101": {"relationship": "joined"}, "102": {"relationship": "joined"},
                  "201": {"relationship": "pending"}}
        feeds = [
            {"Advertiser ID": "101", "Feed Name": "Small", "Language": "en", "Primary Region": "GB",
             "Membership Status": "active", "Feed ID": "77", "No of products": "40",
             "Last Imported": "2026-12-22 03:10:00", "URL": f"https://feeds.example.invalid/x/apikey/{KEY}/fid/77"},
            {"Advertiser ID": "101", "Feed Name": "Main", "Language": "en", "Primary Region": "GB",
             "Membership Status": "active", "Feed ID": "78", "No of products": "12,500",
             "Last Imported": "2026-12-22 04:00:00", "URL": f"https://feeds.example.invalid/x/apikey/{KEY}/fid/78"},
            {"Advertiser ID": "201", "Feed Name": "Seeds", "Language": "en", "Primary Region": "GB",
             "Membership Status": "not joined", "Feed ID": "90", "No of products": "300",
             "Last Imported": "2026-12-20 01:00:00", "URL": f"https://feeds.example.invalid/x/apikey/{KEY}/fid/90"},
        ]
        out: list[str] = []
        programmes.report_joined_feeds(applied, listed, feeds, out.append, on="2026-12-09")
        self.assertEqual(out, [
            "the applications of 2026-12-09, the joined shops' feeds in Awin's feed list: 2 joined, 1 with a feed listed",
            "  Kettle Shop (101, Kitchen): Main | en | GB | active | 12,500 products | last imported 2026-12-22 04:00:00; "
            "Small | en | GB | active | 40 products | last imported 2026-12-22 03:10:00",
            "  Pan Shop (102, Kitchen): no feed listed",
        ])
        text = "\n".join(out)
        for secret in (KEY, "feeds.example.invalid", "77", "78"):
            self.assertNotIn(secret, text)
        # No shop joined: nothing said.
        quiet: list[str] = []
        programmes.report_joined_feeds(applied, {"201": {"relationship": "pending"}}, feeds, quiet.append)
        self.assertEqual(quiet, [])

    def test_how_a_link_asks_is_told_without_the_link(self) -> None:
        # Whether the second link names its feeds one by one, so that a joined shop's feed can
        # be asked for beside them (25/12): the words and how many values, never a value.
        link = (f"https://feeds.example.invalid/datafeed/download/apikey/{KEY}/language/en/cid//fid/4711,4712,4713/"
                "columns/aw_deep_link,product_name,ean/format/csv/delimiter/%2C/compression/gzip/")
        self.assertEqual(
            programmes.link_shape(link),
            "language en; cid (0); fid (3); columns (3): aw_deep_link, product_name, ean; format csv; delimiter ,; compression gzip",
        )
        self.assertEqual(programmes.link_shape(SECOND), "fid (1); format csv; one word more")
        self.assertEqual(programmes.link_shape(f"https://feeds.example.invalid/f/apikey/{KEY}?fid=4711&columns=a"),
                         "asked too: columns, fid")
        self.assertEqual(programmes.link_shape(f"https://feeds.example.invalid/f?apikey={KEY}"), "no key in its path")
        self.assertEqual(programmes.link_shape(""), "not set")
        for told in (link, SECOND):
            for secret in (KEY, "4711", "feeds.example.invalid"):
                self.assertNotIn(secret, programmes.link_shape(told))

    def test_the_workflow_is_started_by_hand_and_only_reads(self) -> None:
        # The daily session starts it once a day on the work branch (10/12); it asks Awin only.
        workflow = (ROOT / ".github" / "workflows" / "server-programmes.yml").read_text(encoding="utf-8")
        self.assertIn("  workflow_dispatch:\n", workflow)
        self.assertIn("permissions:\n  contents: read\n", workflow)
        self.assertIn("-p ProtectSystem=strict", workflow)
        self.assertIn("< deployment/server/print_programmes.py", workflow)
        self.assertNotIn("ANTHROPIC", workflow)

    def test_the_applications_kept_here_are_the_records_own(self) -> None:
        # The server runs this file alone, so the record's lines are copied into it: the same
        # shops, ids and departments as docs/awin_applications_2026-12-09.md.
        record = (ROOT / "docs" / "awin_applications_2026-12-09.md").read_text(encoding="utf-8")
        kept = programmes.applications(programmes.APPLIED_LINES)
        self.assertEqual(kept, programmes.applications(record))
        # The record's list holds 151 shops (its result line says 150 sent).
        self.assertEqual(len(kept), 151)
        self.assertEqual(len({department for _, department in kept.values()}), 16)
        self.assertEqual(kept["61233"], ("Earfun, Inc", "Ηλεκτρονικά"))
        self.assertEqual(kept["77076"], ("Ooni (UK)", "Κουζίνα"))
        self.assertEqual(kept["124386"], ("Rotary (UK)", "Κοσμήματα και ρολόγια"))
        self.assertEqual(kept["38418"], ("Rocket Espresso", "Κουζίνα"))


if __name__ == "__main__":
    unittest.main()
