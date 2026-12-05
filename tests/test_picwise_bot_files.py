"""Each bot of its own reads its shops' rows from a file the night's preparation wrote for it, not
the whole catalogue (`picwise_checks.bot_rows.write_bot_files`; the packages' plan; owner,
2026-12-05: «να χωρέσουνε τουλάχιστον 600 καταστήματα»: a bot read about 7 KB a product the site
shows to make its rows, past the 1.8 GB a bot may hold with the catalogue of 600 shops and more).

Pinned: through the night's tool, on the fixtures of the feed in packages (the checks' decisions,
the AI's categories, a shop's own catalogue, shops over the most a shop shows), each bot's rows read
from its file are what it reads of the catalogue itself, in every part (its rows, the shown ones,
their kinds, the shared ids, the orders of 19.4, the dearer ones, the candidates, every shop's bot,
the counts, the first cards); a file of another catalogue (the catalogue written again) is not read;
a bot of its own that is not on has no file; the files of a night with no bot of its own are removed.

Every row is local test data: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src", ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import test_picwise_feed_packages as fixtures  # noqa: E402
from picwise_checks import bot_rows  # noqa: E402
from picwise_checks.ledger import CANDIDATES_NAME  # noqa: E402
from picwise_providers import feed_packages, shop_cap, shop_department  # noqa: E402

_PARTS = ("rows", "shown", "parts", "shared_ids", "orders", "dearer", "candidates", "bot_of", "counts", "first_cards")


class BotFilesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = fixtures.FeedInPackagesTests("test_the_same_with_the_checks_a_shops_catalogue_and_the_categorys_cut")
        self.case.setUp()
        self.addCleanup(lambda: [cleanup[0](*cleanup[1], **cleanup[2]) for cleanup in self.case._cleanups[::-1]])
        saved = {name: os.environ.get(name) for name in fixtures._ENV + ("PICWISE_FEED_LIGHT",)}

        def restore() -> None:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.addCleanup(restore)
        self.folder = self.case.folder
        self.case._decisions()
        self.case._answers(none=5, line=40)
        self.case._catalogues()
        self.switch = self.folder / "shop_cap_switch.json"
        self.switch.write_text(json.dumps({"cap": True, "most": 20, "asked": 40, "main_department": True}))
        self.out = self.folder / "out"
        self.out.mkdir()
        self.candidates = Path(os.environ["PICWISE_CHECKS_DECISIONS"]).parent / CANDIDATES_NAME

    def _prepare(self, bots: list[int]) -> None:
        clones = self.folder / "checks_clones.json"
        clones.write_text(json.dumps({"clones": 8, "bots": bots}))
        fixtures._fresh()
        shop_department.reset_for_tests()
        os.environ[feed_packages.PACKAGES_ENV] = str(self.folder / "packages")
        os.environ["PICWISE_FEED_LIGHT"] = "yes"
        import prepare_catalogue as tool

        with patch.object(feed_packages, "PACKAGE_ROWS", 23), patch.object(shop_cap, "SWITCH_FILE", self.switch), \
                patch.object(shop_department, "SWITCH_FILE", self.switch), patch.object(bot_rows, "SWITCH_FILE", clones):
            self.assertEqual(tool.main(["--feed-file", str(self.case.first_path), "--out", str(self.out / "catalogue.json.gz"),
                                        "--static-dir", str(self.out)]), 0)

    def _parts(self, found: bot_rows.BotRows) -> dict:
        return {name: getattr(found, name) for name in _PARTS}

    def test_each_bots_file_gives_what_it_reads_of_the_catalogue(self) -> None:
        self._prepare(list(range(1, 9)))
        catalogue = self.out / "catalogue.json.gz"
        note = json.loads((self.out / "prepared.json").read_text())["checks"]["bot_files"]
        self.assertTrue(note["written"], note)
        self.assertEqual(sorted(note["bots"]), [str(number) for number in range(1, 9)])
        shops = 0
        for number in range(1, 9):
            path = bot_rows.bot_file(self.candidates, number=number, clones=8)
            self.assertTrue(path.exists(), number)
            from_file = bot_rows._from_bot_file(catalogue, self.candidates, clones=8, number=number)
            self.assertIsNotNone(from_file, number)
            with patch.object(bot_rows, "_from_bot_file", return_value=None):
                from_catalogue = bot_rows.read_bot_rows(catalogue, self.candidates, order=True, clones=8, chosen=(number,))
            self.assertEqual(self._parts(from_file), self._parts(from_catalogue), number)
            self.assertEqual(self._parts(bot_rows.read_bot_rows(catalogue, self.candidates, order=True, clones=8,
                                                                chosen=(number,))), self._parts(from_catalogue))
            shops += len(from_file.shops)
        self.assertGreater(shops, 1)

    def test_a_file_of_another_catalogue_is_not_read(self) -> None:
        self._prepare(list(range(1, 9)))
        catalogue = self.out / "catalogue.json.gz"
        later = time.time() + 5
        os.utime(catalogue, (later, later))
        self.assertIsNone(bot_rows._from_bot_file(catalogue, self.candidates, clones=8, number=1))

    def test_only_the_bots_of_their_own_have_files(self) -> None:
        self._prepare([2, 5])
        folder = self.candidates.parent / bot_rows.BOTS_FOLDER
        self.assertEqual(sorted(path.name for path in folder.glob("bot-*.json.gz")),
                         ["bot-2-of-8.json.gz", "bot-5-of-8.json.gz"])
        self._prepare([])
        self.assertEqual(list(folder.glob("bot-*.json.gz")), [])


if __name__ == "__main__":
    unittest.main()
