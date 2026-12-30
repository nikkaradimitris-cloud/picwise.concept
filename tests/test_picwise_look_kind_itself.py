"""Task 6's look before its «ανέβασε» (`deployment/server/look_kind_itself.py`): the catalogue with the
answers to "is it the kind itself" read, on copies (the rules' 12.3; the owner's «Ναι και στα τρία»,
2026-12-03).

Pinned here, on the look at the quality's test catalogue and meter files (nothing is asked of any
AI and nothing leaves the machine): the answers kept are counted by reading; with them read, the
products that leave a kind are counted by the answer that took them and named, the cheapest
first, with the reading's own words; the 40 searches say their Recommended and the cards that
leave and come, before and after, with the meter's verdicts; every kind's first name is counted
before and after; nothing printed is a link or an id.

Part 5 (2026-12-04), the meter's model a test's own: with no budget it counts what it would ask
and asks nothing; with one, the cards the meter never judged, before or after, are sent in the
meter's own request, one search a call and twelve cards at most, stopped before the budget, a
failed call leaving its cards unjudged, no key no judging; both parts are counted again and the
cards judged now named; the workflow gives the key only with a budget, and none by default.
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
        self.assertIn(" 19 with a question, 0 taken out of a kind by the lists (the category AI's line off the kind's);",
                      self.printed)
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
        # The middle of the prices moves with the four wrong cards that leave, and the Recommended with it.
        self.assertIn("    the Recommended: 62.00 | Fixturon Cordless Drill 3 18V | Fictional Store One  ->  "
                      "64.00 | Fixturon Cordless Drill 5 18V | Fictional Store One\n", self.printed)
        self.assertIn("leaves: 3.00 | Fixturon Pilot Drill 1 for hole saws | Fictional Store One | the meter: no", self.printed)
        self.assertIn("comes: 68.00 | Fixturon Cordless Drill 9 18V | Fictional Store One | the meter: yes", self.printed)
        self.assertIn("  before: right 8, wrong 4, cannot be told 0, never judged 6 (66.7% of those judged)", self.printed)
        self.assertIn("  after: right 9, wrong 0, cannot be told 0, never judged 6 (100.0% of those judged)", self.printed)

    def test_every_kind_before_and_after(self) -> None:
        self.assertIn("kinds whose first 12 cards change: 1", self.printed)
        self.assertIn("the wrong cards that leave, by kind: drill 4", self.printed)
        self.assertIn("the right cards that leave, by kind: none", self.printed)

    def test_part_5_with_no_budget_counts_what_it_would_ask(self) -> None:
        # The six kettles, before and after alike, one search: one call; nothing asked.
        self.assertIn("  never judged: 6 cards of 1 searches, 1 calls\n", self.printed)
        self.assertIn("  not asked: no budget given (a count only)", self.printed)
        self.assertNotIn("\n  judged now ", self.printed)


class _Answer:
    def __init__(self, answer: dict | None, cost: float) -> None:
        self.answer, self.cost_usd = answer, cost


def _judge_fake(asked: list) -> object:
    """The meter's model as a test: "no" for the first kettle, "yes" for every other card; each
    request kept, as it was sent."""

    def ask(request: dict) -> _Answer:
        asked.append(request)
        lines = [line for line in request["messages"][0]["content"].splitlines() if line[:1].isdigit()]
        verdicts = []
        for line in lines:
            number, title = line.split(". ", 1)
            wrong = title.startswith("Fixturon Electric Kettle 1 ")
            verdicts.append({"n": int(number), "is": "no" if wrong else "yes",
                             "why": "A descaler, not a kettle" if wrong else "It is the thing"})
        return _Answer({"verdicts": verdicts}, 0.01)

    return ask


class LookKindItselfJudgedTests(unittest.TestCase):
    """Part 5 with a budget, the meter's model a test's: the cards never judged are judged by the
    meter's own request, counted again and named."""

    @classmethod
    def setUpClass(cls) -> None:
        import gzip
        import json

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        cls.catalogue = folder / "catalogue.json.gz"
        cls.prepared = _catalogue(cls.catalogue)
        _meter(folder / "meter")
        # The ninth cordless drill, the one that comes, never judged here; the meter's last day.
        verdicts = folder / "meter" / "verdicts.jsonl.gz"
        with gzip.open(verdicts, "rt", encoding="utf-8") as handle:
            kept = [line for line in handle if "Cordless Drill 9 " not in line]
        with gzip.open(verdicts, "wt", encoding="utf-8") as handle:
            handle.writelines(kept)
        (folder / "meter" / "day.json").write_text(json.dumps({"judged_today": 132, "cost_usd": 0.14}), encoding="utf-8")
        _answers(folder / "itself.jsonl.gz", cls.prepared)
        cls.asked: list = []
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_kind_itself.main([str(cls.catalogue), "--meter", str(folder / "meter"),
                                                "--itself", str(folder / "itself.jsonl.gz"), "--judge-budget", "1"],
                                               ask_fn=_judge_fake(cls.asked))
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

    def test_what_it_asks_and_what_it_cost(self) -> None:
        # The six kettles in one call; the ninth drill in another; the estimate by the meter's day.
        self.assertIn("  never judged: 7 cards of 2 searches, 2 calls; by the meter's last day (132 cards, $0.14)"
                      " about $0.01\n", self.printed)
        self.assertIn("  judged now 7 of 7 cards in 2 calls (0 failed); $0.0200 of the $1.00\n", self.printed)

    def test_each_call_is_the_meters_own_request(self) -> None:
        from picwise_ai import meter

        self.assertEqual(len(self.asked), 2)
        for request in self.asked:
            self.assertEqual(request["model"], meter.MODEL)
            self.assertEqual(request["system"][0]["text"], meter.SYSTEM_PROMPT)
            self.assertEqual(request["output_config"]["format"]["schema"], meter.SCHEMA)
        kettles = next(request for request in self.asked if "search: kettle" in request["messages"][0]["content"])
        self.assertIn(". Fixturon Electric Kettle 1 | shop: Fictional Store One | price: £20.00",
                      kettles["messages"][0]["content"])

    def test_both_parts_counted_again_with_every_card_judged(self) -> None:
        # Before: the cordless drills right, the pilot drills wrong, five kettles right, one wrong.
        # After: the pilot drills gone, the ninth drill come, judged right now.
        self.assertIn("  the 40 searches, with the cards judged now:\n"
                      "    before: right 13, wrong 5, cannot be told 0, never judged 0 (72.2% of those judged)\n"
                      "    after: right 14, wrong 1, cannot be told 0, never judged 0 (93.3% of those judged)\n",
                      self.printed)
        self.assertIn("  every kind's first name, with the cards judged now:\n"
                      "    before: right 13, wrong 5, cannot be told 0, never judged 0 (72.2% of those judged)\n",
                      self.printed)

    def test_the_cards_judged_now_are_named(self) -> None:
        self.assertIn('    "drill": comes: 68.00 | Fixturon Cordless Drill 9 18V | Fictional Store One | judged now: yes:'
                      " It is the thing", self.printed)
        # A kettle is in the first cards before and after: neither comes nor leaves.
        self.assertNotIn('"kettle": comes', self.printed)
        self.assertIn("    the wrong that leave (4), by kind: drill 4", self.printed)
        self.assertIn("    the right that come (1), by kind: drill 1", self.printed)
        self.assertIn("    the wrong that come (0), by kind: none", self.printed)
        self.assertIn("  every kind, the wrong cards judged now that come (0):", self.printed)


class LookJudgedStopsTests(unittest.TestCase):
    """Part 5 on its own, with two products of a test: it stops before its budget, says when there
    is no key, and a call that failed leaves its cards with no verdict."""

    def setUp(self) -> None:
        from types import SimpleNamespace

        from look_quality import NEVER_JUDGED, _norm, match

        self.products = [SimpleNamespace(title=f"Fixturon Thing {n}", price_text=f"{n}.00", currency="GBP",
                                         raw={"merchant_name": "Fictional Store One"}) for n in (1, 2)]
        self.by_q: dict = {}

        def verdict(query: str, place: int) -> str:
            item = match(self.by_q.get(_norm(query), []), self.products[place].title, "Fictional Store One")
            return item.verdict if item is not None else NEVER_JUDGED

        self.verdict = verdict

    def _run(self, budget: float, ask_fn) -> str:
        out = io.StringIO()
        with redirect_stdout(out):
            look_kind_itself.look_judged(
                searches=[("thing", [0], [1])], kinds=[], verdict=self.verdict,
                card=lambda place: self.products[place].title,
                card_of=lambda place: look_kind_itself.judge_card(self.products[place]), by_q=self.by_q,
                meter_folder=Path(tempfile.gettempdir()) / "no-meter-here", budget=budget, ask_fn=ask_fn)
        return out.getvalue()

    def test_it_stops_before_its_budget(self) -> None:
        asked: list = []
        printed = self._run(0.01, _judge_fake(asked))
        self.assertEqual(asked, [])
        self.assertIn("  judged now 0 of 2 cards in 0 calls (0 failed); $0.0000 of the $0.01; stopped at its limit of"
                      " $0.01\n", printed)
        self.assertIn("    after: right 0, wrong 0, cannot be told 0, never judged 1 (none judged)", printed)

    def test_no_key_no_judging(self) -> None:
        from unittest import mock

        with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": ""}):
            printed = self._run(1.0, None)
        self.assertIn("  no key in the environment: nothing is judged", printed)
        self.assertNotIn("\n  judged now ", printed)

    def test_a_failed_call_leaves_no_verdict(self) -> None:
        def broken(request: dict) -> _Answer:
            raise RuntimeError("the network")

        printed = self._run(1.0, broken)
        self.assertIn("  judged now 0 of 2 cards in 1 calls (1 failed); $0.0000 of the $1.00\n", printed)
        self.assertIn("    before: right 0, wrong 0, cannot be told 0, never judged 1", printed)

    def test_a_card_as_the_judge_sees_it(self) -> None:
        from types import SimpleNamespace

        card = look_kind_itself.judge_card(SimpleNamespace(title=" Fixturon  Kettle ", price_text="1234.5", currency="GBP",
                                                           raw={"merchant_name": "Fictional Store One"}))
        self.assertEqual(card, {"title": "Fixturon Kettle", "shop": "Fictional Store One", "price": "£1,234.50"})
        euro = look_kind_itself.judge_card(SimpleNamespace(title="Kettle", price_text="12", currency="EUR",
                                                           raw={"merchant_name": "Fictional Store One"}))
        self.assertEqual(euro["price"], "12.00 EUR")

    def test_a_card_that_moves_says_the_category_ais_line(self) -> None:
        import gzip
        import json
        from types import SimpleNamespace
        from unittest import mock

        from picwise_providers import ai_shelves

        product = SimpleNamespace(title="Fixturon Solid Shampoo Bar", brand="Fixturon",
                                  raw={"merchant_name": "Fictional Store One"})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shelves.jsonl.gz"
            with gzip.open(path, "wt", encoding="utf-8") as handle:
                handle.write(json.dumps({"k": ai_shelves.key_of(product.title, product.brand, product.raw),
                                         "line": "Health & Beauty > Personal Care"}) + "\n")
            self.addCleanup(ai_shelves.reset)
            with mock.patch.dict("os.environ", {ai_shelves.AI_SHELVES_FILE_ENV: str(path)}):
                ai_shelves.reset()
                self.assertEqual(look_kind_itself.ai_line_of(product), " | the AI's line: Health & Beauty > Personal Care")
                other = SimpleNamespace(title="Another Thing", brand="", raw={})
                self.assertEqual(look_kind_itself.ai_line_of(other), "")
            ai_shelves.reset()
            self.assertEqual(look_kind_itself.ai_line_of(product), "")

    def test_the_kinds_the_owners_list_closes_now_and_with_the_answers(self) -> None:
        import gzip
        import json
        from collections import Counter
        from types import SimpleNamespace
        from unittest import mock

        from picwise_providers import ai_shelves, category_scope

        def product(title: str, price: str) -> SimpleNamespace:
            return SimpleNamespace(title=title, brand="Fixturon", price_text=price,
                                   raw={"merchant_name": "Fictional Store One"})

        products = [product("Fixturon Solid Shampoo Bar", "10.00"), product("Fixturon Shampoo 2", "12.00"),
                    product("Fixturon Kettle", "20.00"), product("Fixturon Shampoo 3", "9.00")]
        before = (frozenset(), frozenset(), frozenset({"kettle"}), frozenset({"shampoo"}))
        after = (frozenset({"shampoo"}), frozenset({"shampoo"}), frozenset({"kettle"}), frozenset({"shampoo"}))
        table = {"shampoo": {"leave": Counter(), "come": 2, "left": [], "came": [(12.0, 1), (10.0, 0)]}}
        # Shampoo's own lines are closed; the one its check added alone is open, and does not count.
        lists = {"shampoo": ((("health & beauty", "personal care", "hair care"), False),
                             (("sporting goods", "equestrian"), True)),
                 "kettle": ((("home & garden", "kitchen & dining"), False),)}
        switches = category_scope._parse({"on": True, "lines": [
            {"google": "Health & Beauty", "on": True}, {"google": "Health & Beauty > Personal Care", "on": True},
            {"google": "Health & Beauty > Personal Care > Hair Care", "on": False},
            {"google": "Home & Garden", "on": True}, {"google": "Sporting Goods", "on": True}]})
        self.assertTrue(look_kind_itself.closed_kind(lists["shampoo"], switches))
        self.assertFalse(look_kind_itself.closed_kind(lists["kettle"], switches))
        # A kind with lines its check added alone is read by them.
        self.assertFalse(look_kind_itself.closed_kind(((("sporting goods",), True),), switches))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shelves.jsonl.gz"
            with gzip.open(path, "wt", encoding="utf-8") as handle:
                handle.write(json.dumps({"k": ai_shelves.key_of(products[0].title, products[0].brand, products[0].raw),
                                         "line": "Home & Garden > Lighting > Track Lighting"}) + "\n")
            self.addCleanup(ai_shelves.reset)
            with mock.patch.dict("os.environ", {ai_shelves.AI_SHELVES_FILE_ENV: str(path)}):
                ai_shelves.reset()
                lines = look_kind_itself.closed_kinds_report(table, products, before, after, lists=lists,
                                                             switches=switches)
        self.assertEqual(lines, [
            "the kinds the owner's list closes (every line the AI chose for the kind closed): 1; with products now 1",
            "products of a closed kind now: 1 (shampoo 1)",
            "with the answers read: 3; come back to a closed kind 2 (shampoo 2); leave one 0 (none)",
            "comes back  shampoo: 10.00 Fixturon Solid Shampoo Bar (Fictional Store One) | the AI's line: Home & Garden >"
            " Lighting > Track Lighting",
            "comes back  shampoo: 12.00 Fixturon Shampoo 2 (Fictional Store One)",
            "shown now  shampoo: 9.00 Fixturon Shampoo 3 (Fictional Store One)",
        ])
        # No list to read: nothing counted, and it says so.
        with mock.patch.object(category_scope, "read_switches", return_value=None):
            self.assertEqual(look_kind_itself.closed_kinds_report(table, products, before, after, lists=lists),
                             ["the kinds the owner's list closes: the list cannot be read, not counted"])
        # The repository's own list closes Hair Care.
        self.assertTrue(category_scope.read_switches().closing(("health & beauty", "personal care", "hair care")))

    def test_the_calls_hold_the_meters_twelve_at_most(self) -> None:
        calls = look_kind_itself.judge_calls({"a": list(range(25)), "b": [3]}, 12)
        self.assertEqual([(query, len(places)) for query, places in calls], [("a", 12), ("a", 12), ("a", 1), ("b", 1)])


class LookWorkflowTests(unittest.TestCase):
    workflow = (ROOT / ".github" / "workflows" / "server-look-kind-itself.yml").read_text(encoding="utf-8")

    def test_the_judge_has_the_key_only_with_a_budget_and_none_by_default(self) -> None:
        # Counted only, until a run is given its budget (back to '0' after it).
        self.assertIn("JUDGE_BUDGET: '0'", self.workflow)
        self.assertEqual(self.workflow.count("secrets.ANTHROPIC_API_KEY"), 1)
        self.assertIn("ANTHROPIC_API_KEY: ${{ env.JUDGE_BUDGET != '0' && secrets.ANTHROPIC_API_KEY || '' }}", self.workflow)
        self.assertIn('--judge-budget "$JUDGE_BUDGET"', self.workflow)
        self.assertIn("--require-hashes", self.workflow)
        # The meter's last day copied for the estimate; nothing put on the server, nothing uploaded.
        self.assertIn('"/srv/picwise/assist/meter/day.json meter/day.json"', self.workflow)
        self.assertNotIn("sudo mv", self.workflow)
        self.assertNotIn("upload-artifact", self.workflow)
        self.assertIn('rm -rf ~/.ssh/deploy_key ~/.ssh/config "$RUNNER_TEMP/site"', self.workflow)

if __name__ == "__main__":
    unittest.main()
