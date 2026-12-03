"""Task 6's look before its «ανέβασε» (`deployment/server/look_kind_itself.py`): the catalogue with the
answers to "is it the kind itself" read, on copies (the rules' 12.3; the owner's «Ναι και στα τρία»,
2026-12-03).

Pinned here, on the look at the quality's test catalogue and meter files (nothing is asked of any
AI and nothing leaves the machine): the answers kept are counted by reading; with them read, the
products that leave a kind are counted by the answer that took them and named, the cheapest
first, with the reading's own words; the 40 searches say their Recommended and the cards that
leave and come, before and after, with the meter's verdicts; every kind's first name is counted
before and after; nothing printed is a link or an id.
"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "deployment" / "server", ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import look_kind_itself  # noqa: E402
from test_picwise_look_quality import _answers, _catalogue, _meter  # noqa: E402


class LookKindItselfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        cls.catalogue = folder / "catalogue.json.gz"
        cls.prepared = _catalogue(cls.catalogue)
        _meter(folder / "meter")
        _answers(folder / "itself.jsonl.gz", cls.prepared)
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_kind_itself.main([str(cls.catalogue), "--meter", str(folder / "meter"),
                                                "--itself", str(folder / "itself.jsonl.gz")])
        cls.printed = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        from picwise_providers import state

        state._PREPARED_STATE.clear()
        state.remember_product_kinds({})
        cls.folder.cleanup()

    def test_it_ends_well_and_prints_no_link_or_id(self) -> None:
        self.assertEqual(self.status, 0, self.printed)
        self.assertNotIn("http", self.printed)
        self.assertNotIn("row-", self.printed)
        self.assertNotIn("failed", self.printed)

    def test_the_answers_kept(self) -> None:
        self.assertIn("questions kept 1; first readings 1 (accessory 1)", self.printed)
        self.assertIn("second readings 1 (accessory 1)", self.printed)

    def test_what_leaves_a_kind_by_answer_with_examples(self) -> None:
        self.assertIn("would leave a kind: 4 products (accessory 4); would come back: 0", self.printed)
        self.assertIn("kinds that change: 1; the 1 that change the most:", self.printed)
        self.assertIn("  drill: leave 4 (accessory 4), come back 0", self.printed)
        self.assertIn('leaves: 3.00 Fixturon Pilot Drill 1 for hole saws (Fictional Store One) ("a pilot drill bit")',
                      self.printed)
        # The cheapest three only.
        self.assertNotIn("leaves: 6.00 Fixturon Pilot Drill 4", self.printed)

    def test_an_example_is_one_a_title(self) -> None:
        from collections import Counter
        from types import SimpleNamespace

        products = [SimpleNamespace(title=title, price_text=price, raw={"merchant_name": "Fictional Store One"})
                    for title, price in (("Hose - 10m", "9.00"), ("Hose - 10m", "9.50"), ("Hose - 20m", "12.00"))]
        table = {"garden_hose": {"leave": Counter({"part": 3}), "come": 0, "left": [(9.0, 0), (9.5, 1), (12.0, 2)],
                                 "came": []}}
        lines = look_kind_itself.kinds_report(table, products, lambda place: "", {})
        self.assertEqual([line.strip() for line in lines if "leaves:" in line],
                         ["leaves: 9.00 Hose - 10m (Fictional Store One)", "leaves: 12.00 Hose - 20m (Fictional Store One)"])

    def test_the_40_searches_before_and_after(self) -> None:
        self.assertIn('"drill": 13 products -> 9; leave 4, come 1', self.printed)
        # The Recommended stays the same product: no line for it.
        self.assertNotIn("the Recommended:", self.printed)
        self.assertIn("leaves: 3.00 | Fixturon Pilot Drill 1 for hole saws | Fictional Store One | the meter: no", self.printed)
        self.assertIn("comes: 68.00 | Fixturon Cordless Drill 9 18V | Fictional Store One | the meter: yes", self.printed)
        self.assertIn("  before: right 8, wrong 4, cannot be told 0, never judged 6 (66.7% of those judged)", self.printed)
        self.assertIn("  after: right 9, wrong 0, cannot be told 0, never judged 6 (100.0% of those judged)", self.printed)

    def test_every_kind_before_and_after(self) -> None:
        self.assertIn("kinds whose first 12 cards change: 1", self.printed)
        self.assertIn("the wrong cards that leave, by kind: drill 4", self.printed)
        self.assertIn("the right cards that leave, by kind: none", self.printed)


if __name__ == "__main__":
    unittest.main()
