"""The second reading of the categories (owner, 2026-12-07 00:40 Athens, «Ναι να το φτιάξεις»): what
the AI's first reading (Claude Haiku 5.5) leaves at a broad line is asked again automatically by a
stronger model (Claude Sonnet 5.5); what goes to a closed line leaves.

Pinned here:
- a broad line: one the categories' list keeps open while it closes a line under it;
- the list judges a product on a broad line by the second reading's line, only with its `second`
  on, and only an answer about the product's own first line; "no line fits" leaves it as it is;
- the preparation names the products of a broad line the second reading has not answered, with
  their line, and none while the list's `second` is off;
- the morning asks them, and those its first reading has just put on a broad line, with the
  second request (the stronger model, more of the description), keeps each answer with the first
  line it was asked about, never asks a key twice about the same line, and notes it all;
- the request; the look's count and its cost worked out; the repository's list keeps it off.
Every shop and product is fictional.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src", ROOT / "deployment" / "server"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import scan_shelves  # noqa: E402
import second_shelves  # noqa: E402
import shelves_service  # noqa: E402
from picwise_ai import shelves  # noqa: E402
from picwise_ai.client import Asked  # noqa: E402
from picwise_providers import ai_shelves, category_scope, checks_applied  # noqa: E402

LINES = shelves.taxonomy_lines()
ELECTRONICS = "Electronics"
CABLES = "Electronics > Electronics Accessories > Cables"
AUDIO = "Electronics > Audio"
BULBS = "Home & Garden > Lighting > Light Bulbs"
LIGHTING = "Home & Garden > Lighting"
_ITEM_RE = re.compile(r"^(\d+)\. (.*?)(?: \| |$)")


def _write_list(path: Path, lines: list[tuple[str, bool]], *, second: bool = True) -> category_scope.Switches:
    path.write_text(json.dumps({
        "on": True, "second": second,
        "lines": [{"google": google, "name": google, "on": state} for google, state in lines],
    }), encoding="utf-8")
    switches = category_scope.read_switches(path)
    assert switches is not None
    return switches


LIST = [("Electronics", True), (CABLES, False), ("Home & Garden", True), ("Home & Garden > Lighting", True),
        ("Home & Garden > Lighting > Light Bulbs", False)]


def _product(key: str, title: str = "", price: str = "£10.00", shop: str = "Fixture Store One") -> SimpleNamespace:
    return SimpleNamespace(title=title or f"Fixture product {key}", brand="Fixturon", price_text=price,
                           raw={ai_shelves.AI_KEY_COLUMN: key, "merchant_name": shop, "description": "A fixture."})


class BroadLineTests(unittest.TestCase):
    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.switches = _write_list(Path(folder.name) / "list.json", LIST)

    def test_a_broad_line_is_one_kept_open_while_a_line_under_it_is_closed(self) -> None:
        general = self.switches.general
        self.assertTrue(general(category_scope.levels_of(ELECTRONICS)))
        self.assertTrue(general(category_scope.levels_of("Electronics > Electronics Accessories")))
        self.assertTrue(general(category_scope.levels_of(LIGHTING)))
        self.assertFalse(general(category_scope.levels_of(CABLES)))  # closed itself
        self.assertFalse(general(category_scope.levels_of(AUDIO)))  # nothing closed under it
        self.assertFalse(general(category_scope.levels_of("Furniture")))  # not on the list

    def test_the_repositorys_list_has_the_second_reading_on_by_his_word(self) -> None:
        # Off until his word: «Κάνε και τόν 2ο έλεγχο», 2026-12-08 02:21 Athens.
        switches = category_scope.read_switches(category_scope.SWITCHES_FILE)
        self.assertIsNotNone(switches)
        self.assertTrue(switches.second)
        self.assertIn("2026-12-08", json.loads(category_scope.SWITCHES_FILE.read_text(encoding="utf-8"))["second_by"])
        self.assertTrue(switches.general(category_scope.levels_of(ELECTRONICS)))


class JudgedTests(unittest.TestCase):
    """The list judges a product on a broad line by its second reading, with `second` on."""

    FIRST = {"k-cable": ELECTRONICS, "k-speaker": ELECTRONICS, "k-other": ELECTRONICS, "k-none": ELECTRONICS,
             "k-bulb": LIGHTING, "k-audio": AUDIO}

    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.on = _write_list(self.folder / "on.json", LIST)
        self.off = dataclasses.replace(self.on, second=False)
        self.second = {
            "k-cable": (ai_shelves.first_key(ELECTRONICS), CABLES),
            "k-speaker": (ai_shelves.first_key(ELECTRONICS), "Electronics > Audio > Audio Components > Speakers"),
            "k-other": (ai_shelves.first_key("Hardware"), CABLES),  # asked about another first line
            "k-none": (ai_shelves.first_key(ELECTRONICS), ""),  # no line fits
            "k-bulb": (ai_shelves.first_key(LIGHTING), BULBS),
            "k-audio": (ai_shelves.first_key(AUDIO), CABLES),  # its first line is no broad one
        }
        self.products = [_product(key) for key in self.FIRST]

    def settle(self, switches: category_scope.Switches) -> list[bool] | None:
        with mock.patch.object(ai_shelves, "second_answers", return_value=self.second):
            return category_scope.settle(self.products, switches=switches, table=self.FIRST)

    def test_off_the_first_reading_decides_as_before(self) -> None:
        self.assertIsNone(self.settle(self.off))
        self.assertEqual(category_scope.last_note()["second"]["judged"], 0)

    def test_on_what_goes_to_a_closed_line_leaves(self) -> None:
        keep = self.settle(self.on)
        self.assertEqual(dict(zip(self.FIRST, keep)), {
            "k-cable": False, "k-speaker": True, "k-other": True, "k-none": True, "k-bulb": False, "k-audio": True})
        note = category_scope.last_note()["second"]
        self.assertEqual((note["on"], note["answers"], note["judged"], note["closed"]), (True, 6, 3, 2))
        self.assertEqual({item["google"] for item in note["closed_by_line"]}, {CABLES, BULBS})

    def test_the_bots_cut_products_are_judged_the_same_way(self) -> None:
        with mock.patch.object(ai_shelves, "second_answers", return_value=self.second):
            self.assertTrue(category_scope.closes(self.products[0], switches=self.on, table=self.FIRST))
            self.assertFalse(category_scope.closes(self.products[1], switches=self.on, table=self.FIRST))
            self.assertFalse(category_scope.closes(self.products[0], switches=self.off, table=self.FIRST))

    def test_the_answers_file_beside_the_first_with_the_line_it_was_asked_about(self) -> None:
        first = self.folder / "answers.jsonl.gz"
        path = ai_shelves.second_path(first)
        self.assertEqual(path, self.folder / ai_shelves.SECOND_NAME)
        self.assertEqual(ai_shelves.SECOND_NAME, shelves_service.SECOND_ANSWERS_NAME)
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            for record in ({"k": "a", "first": "Electronics", "line": CABLES, "tries": 1},
                           {"k": "b", "first": "Electronics", "line": None, "tries": 2},
                           {"k": "c", "line": CABLES}):
                handle.write(json.dumps(record) + "\n")
        read = ai_shelves.read_second(path)
        self.assertEqual(read, {"a": ("electronics", CABLES)})
        self.assertEqual(ai_shelves.second_line_of("a", " electronics ", read), CABLES)
        self.assertIsNone(ai_shelves.second_line_of("a", "Hardware", read))
        self.assertIsNone(ai_shelves.second_line_of("b", "Electronics", read))


class NamedTests(unittest.TestCase):
    """The preparation names the products of a broad line the second reading has not answered."""

    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.on = _write_list(self.folder / "on.json", LIST)
        self.table = {"k-a": ELECTRONICS, "k-b": ELECTRONICS, "k-c": AUDIO, "k-d": CABLES}
        self.products = [_product("k-a"), _product("k-a"), _product("k-b"), _product("k-c"), _product("k-d")]

    def named(self, switches: category_scope.Switches, second: dict) -> list[dict]:
        with mock.patch.object(category_scope, "read_switches", return_value=switches), \
                mock.patch.object(ai_shelves, "answers", return_value=self.table), \
                mock.patch.object(ai_shelves, "second_answers", return_value=second):
            return checks_applied.second_items(self.products)

    def test_the_broad_ones_not_answered_with_their_line(self) -> None:
        items = self.named(self.on, {"k-b": (ai_shelves.first_key(ELECTRONICS), CABLES)})
        self.assertEqual([(item["k"], item["first"], item["products"]) for item in items], [("k-a", ELECTRONICS, 2)])
        self.assertEqual(items[0]["about"], "A fixture.")
        # Answered about another first line: named again.
        items = self.named(self.on, {"k-b": (ai_shelves.first_key("Hardware"), CABLES)})
        self.assertEqual({item["k"] for item in items}, {"k-a", "k-b"})

    def test_none_while_the_lists_second_is_off(self) -> None:
        self.assertEqual(self.named(dataclasses.replace(self.on, second=False), {}), [])

    def test_the_job_is_written_beside_the_first(self) -> None:
        written = checks_applied.write_shelf_job([{"k": "k-a", "products": 2, "first": ELECTRONICS}], self.folder,
                                                 name=checks_applied.SECOND_JOBS_NAME)
        self.assertEqual(written, {"keys": 1, "products": 2})
        self.assertEqual(checks_applied.SECOND_JOBS_NAME, shelves_service.SECOND_JOB_NAME)
        self.assertEqual(shelves_service.read_firsts(self.folder / checks_applied.SECOND_JOBS_NAME), {"k-a": ELECTRONICS})


def _answer(request: dict) -> tuple[Asked, str]:
    """The first model puts every product on "Electronics"; the second puts a cable on the cables'
    line and a bulb on the bulbs'."""
    second = request["model"] == shelves.SECOND_MODEL
    answers = []
    for text in request["messages"][0]["content"].splitlines()[1:]:
        match = _ITEM_RE.match(text)
        if not match:
            continue
        number, title = int(match.group(1)), match.group(2).lower()
        line = (CABLES if "cable" in title else BULBS if "bulb" in title else AUDIO) if second else ELECTRONICS
        answers.append({"n": number, "line": LINES.index(line) + 1, "name": line.split(" > ")[-1]})
    return Asked({"products": answers}, "end_turn", request["model"], 900, 300, 0, 40000,
                 0.02 if second else 0.004, 0.01, ""), ""


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class MorningTests(unittest.TestCase):
    """The morning asks the second reading after the first."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "jobs").mkdir()
        self.on = _write_list(self.dir / "list.json", LIST)
        self.requests: list[dict] = []

        def first_job(items: list[dict]) -> None:
            with gzip.open(self.dir / "jobs" / shelves_service.JOB_NAME, "wt", encoding="utf-8") as handle:
                for item in items:
                    handle.write(json.dumps(item) + "\n")

        def second_job(items: list[dict]) -> None:
            with gzip.open(self.dir / "jobs" / shelves_service.SECOND_JOB_NAME, "wt", encoding="utf-8") as handle:
                for item in items:
                    handle.write(json.dumps(item) + "\n")

        self.first_job, self.second_job = first_job, second_job
        base = {"brand": "Fixturon", "price": "9.99", "category": "", "about": "A fixture.", "shop": "Fixture Store One",
                "products": 1}
        first_job([dict(base, k="k-new-cable", title="Fixturon HDMI cable 2m")])
        second_job([dict(base, k="k-old-bulb", title="Fixturon LED bulb E27", first=LIGHTING),
                    dict(base, k="k-done", title="Fixturon cable", first=ELECTRONICS)])
        scan_shelves.write_answers(self.dir / shelves_service.SECOND_ANSWERS_NAME, {
            "k-done": {"k": "k-done", "line": CABLES, "tries": 1, "at": "2026-12-06", "first": ELECTRONICS,
                       "model": shelves.SECOND_MODEL}})

    def run_once(self, switches: category_scope.Switches | None = None, **limits) -> dict:
        clock = _Clock()

        def asking(request: dict) -> tuple[Asked, str]:
            self.requests.append(request)
            return _answer(request)

        return shelves_service.run(self.dir, ask_fn=asking, lines=LINES, today="2026-12-07", clock=clock,
                                   sleep=clock.sleep, workers=1, switches=switches or self.on, **limits)

    def test_the_named_and_the_mornings_broad_ones_asked_by_the_stronger_model(self) -> None:
        note = self.run_once()
        models = [request["model"] for request in self.requests]
        self.assertEqual(models, [shelves.MODEL, shelves.SECOND_MODEL])
        kept = scan_shelves.read_answers(self.dir / shelves_service.SECOND_ANSWERS_NAME)
        self.assertEqual({key: (record["line"], record.get("first"), record.get("model")) for key, record in kept.items()}, {
            "k-new-cable": (CABLES, ELECTRONICS, shelves.SECOND_MODEL),
            "k-old-bulb": (BULBS, LIGHTING, shelves.SECOND_MODEL),
            "k-done": (CABLES, ELECTRONICS, shelves.SECOND_MODEL),
        })
        second = note["second"]
        self.assertEqual((second["on"], second["named"], second["asked"], second["answered"], second["left"]),
                         (True, 3, 2, 2, 0))
        self.assertAlmostEqual(second["cost_usd"], 0.02)
        self.assertFalse((self.dir / "jobs" / shelves_service.SECOND_JOB_NAME).exists())
        self.assertEqual(json.loads((self.dir / shelves_service.NOTE_NAME).read_text())["second"]["asked"], 2)
        # The preparation reads the same file, each answer with its first line.
        read = ai_shelves.read_second(self.dir / shelves_service.SECOND_ANSWERS_NAME)
        self.assertEqual(ai_shelves.second_line_of("k-new-cable", ELECTRONICS, read), CABLES)

    def test_a_key_asked_about_another_first_line_is_asked_again(self) -> None:
        self.second_job([{"k": "k-done", "title": "Fixturon cable", "brand": "", "price": "", "category": "",
                          "about": "", "shop": "", "products": 1, "first": "Electronics > Electronics Accessories"}])
        (self.dir / "jobs" / shelves_service.JOB_NAME).unlink()
        note = self.run_once()
        self.assertEqual(note["second"]["asked"], 1)
        kept = scan_shelves.read_answers(self.dir / shelves_service.SECOND_ANSWERS_NAME)
        self.assertEqual(kept["k-done"]["first"], "Electronics > Electronics Accessories")

    def test_off_nothing_is_asked_by_the_second_model(self) -> None:
        note = self.run_once(dataclasses.replace(self.on, second=False))
        self.assertEqual(note["second"], {"on": False})
        self.assertEqual([request["model"] for request in self.requests], [shelves.MODEL])

    def test_its_own_brake(self) -> None:
        note = self.run_once(second_budget=0.001)
        self.assertIn("budget", note["second"]["stopped"])
        self.assertEqual(note["second"]["left"], 2)
        self.assertTrue((self.dir / "jobs" / shelves_service.SECOND_JOB_NAME).exists())


class RequestTests(unittest.TestCase):
    def test_the_second_request(self) -> None:
        about = "A word " * 100
        request = shelves.second_request_kwargs([{"title": "Fixturon LED bulb", "about": about}], LINES)
        self.assertEqual(request["model"], shelves.SECOND_MODEL)
        self.assertEqual(request["model"], "claude-sonnet-5-5")
        self.assertEqual(request["output_config"]["effort"], shelves.SECOND_EFFORT)
        self.assertIn(shelves.SECOND_NOTE.strip()[:40], request["system"][0]["text"])
        content = request["messages"][0]["content"]
        self.assertGreater(len(content), shelves.ABOUT_CHARS + 40)
        first = shelves.request_kwargs([{"title": "Fixturon LED bulb", "about": about}], LINES)
        self.assertEqual(first["model"], shelves.MODEL)
        self.assertNotIn(shelves.SECOND_NOTE.strip()[:40], first["system"][0]["text"])
        self.assertEqual(request["system"][1], first["system"][1])  # the same tree, cached


class LookTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.on = _write_list(Path(folder.name) / "list.json", LIST)

    def test_the_count_and_what_the_answers_would_do(self) -> None:
        products = [_product("a", "Fixturon HDMI cable"), _product("b", "Fixturon speaker"), _product("c"),
                    _product("d", "Fixturon LED bulb", price="£2.00")]
        keys = ["a", "b", "c", "d"]
        table = {"a": ELECTRONICS, "b": ELECTRONICS, "c": AUDIO, "d": LIGHTING}
        places = second_shelves.broad_products(products, keys, table, self.on, {})
        self.assertEqual(places, [0, 1, 3])
        second = {"a": ("electronics", CABLES), "b": ("electronics", AUDIO), "d": ("home & garden > lighting", BULBS)}
        self.assertEqual(second_shelves.broad_products(products, keys, table, self.on, second), [])
        said = second_shelves.what_they_do(places, products, keys, [frozenset()] * 4, table, second, self.on,
                                           lambda product: product.raw["merchant_name"])
        self.assertIn("left out (a closed line, or under its line's lowest price) 2", said[0])
        self.assertIn("on an open line (it stays) 1", said[0])
        self.assertIn(CABLES, said[1])

    def test_the_cost_worked_out(self) -> None:
        items = [{"title": f"Fixturon product {number}", "brand": "Fixturon", "about": "A fixture. " * 40}
                 for number in range(60)]
        guess = second_shelves.estimate(items, LINES, workers=4)
        self.assertEqual(guess["calls"], 2)
        self.assertGreater(guess["system_tokens"], 20000)
        self.assertGreater(guess["cost_usd"], 0.05)
        self.assertLess(guess["cost_usd"], 1.0)


class ThePreparationTests(unittest.TestCase):
    """The night's preparation (`state.prepare_feed_catalogue`) on the fixture feed of the prepared
    catalogue's tests: the laptops put on "Electronics" by the first reading, on the cables' line
    (closed) by the second."""

    def setUp(self) -> None:
        import os

        from test_picwise_prepared_catalogue import _PreparedMixin

        self.mixin = type("Mixin", (_PreparedMixin, unittest.TestCase), {"runTest": lambda self: None})()
        self.mixin.setUp()
        self.addCleanup(self.mixin.doCleanups)
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        before = os.environ.get(ai_shelves.AI_SHELVES_FILE_ENV)

        def restore() -> None:
            if before is None:
                os.environ.pop(ai_shelves.AI_SHELVES_FILE_ENV, None)
            else:
                os.environ[ai_shelves.AI_SHELVES_FILE_ENV] = before
            ai_shelves.reset()

        self.addCleanup(restore)

    def _prepare_with(self, *, second: bool):
        import os

        from picwise_providers.state import clear_provider_feed_pipeline_cache, prepare_feed_catalogue
        from test_picwise_prepared_catalogue import _feed_rows

        self.mixin._write_feed(_feed_rows())
        os.environ.pop(ai_shelves.AI_SHELVES_FILE_ENV, None)
        ai_shelves.reset()
        products = prepare_feed_catalogue().products
        answers = self.folder / "answers.jsonl.gz"
        seconds: list[dict] = []
        with gzip.open(answers, "wt", encoding="utf-8") as handle:
            for product in products:
                key = ai_shelves.key_of(product.title, product.brand, product.raw)
                laptop = "Laptop" in product.title
                handle.write(json.dumps({"k": key, "line": ELECTRONICS if laptop else
                                         "Home & Garden > Kitchen & Dining > Kitchen Appliances", "tries": 1}) + "\n")
                if laptop:
                    seconds.append({"k": key, "first": ELECTRONICS, "line": CABLES, "tries": 1,
                                    "model": shelves.SECOND_MODEL})
        scan_shelves.write_answers(ai_shelves.second_path(answers), {record["k"]: record for record in seconds})
        os.environ[ai_shelves.AI_SHELVES_FILE_ENV] = str(answers)
        ai_shelves.reset()
        clear_provider_feed_pipeline_cache()
        listed = self.folder / "list.json"
        _write_list(listed, [("Home & Garden", True), ("Electronics", True), (CABLES, False)], second=second)
        with mock.patch.object(category_scope, "SWITCHES_FILE", listed):
            return products, prepare_feed_catalogue()

    def test_on_the_laptops_go_to_the_closed_cables_and_leave(self) -> None:
        before, prepared = self._prepare_with(second=True)
        laptops = [product for product in before if "Laptop" in product.title]
        self.assertTrue(laptops)
        self.assertFalse([product for product in prepared.products if "Laptop" in product.title])
        self.assertEqual(len(prepared.products), len(before) - len(laptops))
        note = category_scope.last_note()["second"]
        self.assertEqual((note["on"], note["judged"], note["closed"]), (True, len(laptops), len(laptops)))

    def test_off_they_stay(self) -> None:
        before, prepared = self._prepare_with(second=False)
        self.assertEqual(len(prepared.products), len(before))
        self.assertEqual(category_scope.last_note()["second"]["judged"], 0)


class HealthTests(unittest.TestCase):
    """The morning's health run tells the second reading: its asking and what it closed."""

    def test_its_lines_and_its_brake(self) -> None:
        from datetime import datetime, timezone

        import print_health

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        night = Path(folder.name) / "night.json"
        note = Path(folder.name) / "prepared.json"
        check = print_health.Health(datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc))
        night.write_text(json.dumps({"night": "2026-12-08", "asked": 40, "answered": 40, "no_line_fits": 0, "refused": 0,
                                     "left": 0, "cost_usd": 0.01, "stopped": "",
                                     "second": {"on": True, "model": "claude-sonnet-5-5", "named": 12, "asked": 9,
                                                "answered": 8, "no_line_fits": 1, "refused": 1, "left": 0,
                                                "cost_usd": 0.05, "stopped": ""}}), encoding="utf-8")
        note.write_text(json.dumps({"categories": {
            "applied": True, "products": 1500000, "open": 900000, "closed": 400000, "undecided": 200000,
            "second": {"on": True, "answers": 1900, "judged": 1500, "closed": 210,
                       "closed_by_line": [{"google": CABLES, "closed": 120}, {"google": BULBS, "closed": 90}]},
        }}), encoding="utf-8")
        with mock.patch.object(print_health, "SHELVES_NOTE", night), mock.patch.object(print_health, "PREPARED_NOTE", note):
            print_health.look_at_shelves_night(check)
            print_health.look_at_categories(check)
        self.assertIn("checks, the AI's categories, the second reading (claude-sonnet-5-5): 9 asked of 12 named, "
                      "8 answered (1 no line fits), 1 refused, 0 left; $0.05", check.lines)
        self.assertIn(f"categories, the second reading: 1,500 products judged by it, 210 of them closed "
                      f"({CABLES} 120, {BULBS} 90); 1,900 answers kept", check.lines)
        self.assertEqual(check.over, [])
        night.write_text(json.dumps({"night": "2026-12-08", "asked": 0, "second": {
            "on": True, "named": 900, "asked": 900, "left": 800, "cost_usd": 1.99,
            "stopped": "the budget of $2.00 would be passed"}}), encoding="utf-8")
        with mock.patch.object(print_health, "SHELVES_NOTE", night):
            print_health.look_at_shelves_night(check)
        self.assertEqual(check.over, ["the second reading stopped at its night's brake of $2 "
                                      "(the budget of $2.00 would be passed)"])


if __name__ == "__main__":
    unittest.main()
