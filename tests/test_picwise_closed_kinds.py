"""The closed categories close completely (the owner, 2026-12-04 17:08 Athens, shown the closed
categories: «Ωραία να κλείσουν εντελώς αυτές»; `picwise_providers.category_scope`, the list's
`kinds`; `docs/PICWISE_CATEGORY_SWITCHES.md`, section 11).

The look of 4/12 found 557 products of kinds every line of which the list closes on the site,
filed by the category AI under other, open lines (saunas under "Exercise Bands", toner under
"Electronics > Video") or under a line kept open for one narrower line ("Health & Beauty >
Personal Care", open for perfume), and kept as their kind where the kinds' lists hold such a line
as the kind's own (`exact`). Pinned here:

- a kind is closed whole when every line the AI chose for it is closed (its check's lines alone
  do not open it); a product is of a closed kind when each of its narrowest kinds is (a backpack
  is a bag; a product read as a closed kind and an open one beside it stays);
- only with the list's switch and its `kinds` on; the repository's list has `kinds` on, by the
  owner's word, and closes sauna, toner, backpack, label printers..., not laptops, bags, printers
  or perfume;
- the night: those products leave the preparation before the cap counts products; the note
  counts them by kind and by shop; a failure keeps every product; the cut products the bot asks
  again are not of them;
- the search: no other product in a closed kind's place, none of its broader kind ("backpack"
  no handbags) and none found by its words, and the page says what PicWise covers; its own
  products are the preparation's to leave out;
- the look's workflow reads only.
Every shop, product and address is fictional.
"""
from __future__ import annotations

import csv
import dataclasses
import gzip
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "src"
SERVER = ROOT / "deployment" / "server"
for path in (HERE, ROOT, SRC, SERVER):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_providers import ai_shelves, category_scope, narrower_none  # noqa: E402
from picwise_providers.category_scope import levels_of  # noqa: E402


def _list(lines: list[tuple[str, bool]], *, on: bool = True, kinds: bool = True) -> category_scope.Switches:
    return category_scope._parse({"on": on, "kinds": kinds,
                                  "lines": [{"google": google, "name": google, "on": state} for google, state in lines]})


LIST = [("Home & Garden", True), ("Home & Garden > Pool & Spa", False), ("Sporting Goods", True),
        ("Electronics", True), ("Electronics > Electronics Accessories", False), ("Luggage & Bags", False),
        ("Apparel & Accessories", True)]


def _lists(own: dict[str, list[str]], exact: dict[str, list[str]] | None = None) -> dict:
    exact = exact or {}
    return {kind: tuple(sorted({(levels_of(line), False) for line in own.get(kind, ())}
                               | {(levels_of(line), True) for line in exact.get(kind, ())}))
            for kind in set(own) | set(exact)}


LISTS = _lists(
    {"sauna": ["Home & Garden > Pool & Spa > Saunas"],
     "laptop": ["Electronics > Computers > Laptops"],
     "phone_charger": ["Electronics > Electronics Accessories > Power > Power Adapters & Chargers"],
     "backpack": ["Luggage & Bags > Backpacks"],
     "bag": ["Apparel & Accessories > Handbags, Wallets & Cases > Handbags", "Luggage & Bags > Backpacks"]},
    {"sauna": ["Sporting Goods > Exercise & Fitness > Exercise Bands"],
     "laptop": ["Sporting Goods > Exercise & Fitness > Exercise Bands"]},
)


class TheRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        self.switches = _list(LIST)

    def test_a_kind_is_closed_when_every_line_the_ai_chose_for_it_is(self) -> None:
        self.assertTrue(category_scope.closed_kind(LISTS["sauna"], self.switches))
        self.assertFalse(category_scope.closed_kind(LISTS["laptop"], self.switches))
        # A line its check added alone opens nothing: the saunas found under "Exercise Bands".
        self.assertTrue(category_scope.closed_kind(LISTS["phone_charger"], self.switches))
        # A kind holds its narrower kinds' lines: a bag is open while handbags are.
        self.assertFalse(category_scope.closed_kind(LISTS["bag"], self.switches))
        # A kind with only its check's lines is read by them all.
        only_exact = _lists({}, {"rug": ["Home & Garden > Pool & Spa > Pool Covers"]})["rug"]
        self.assertTrue(category_scope.closed_kind(only_exact, self.switches))

    def test_only_with_the_lists_switch_and_its_kinds_on(self) -> None:
        self.assertEqual(category_scope.closed_kinds(self.switches, LISTS), frozenset({"sauna", "phone_charger", "backpack"}))
        self.assertEqual(category_scope.closed_kinds(_list(LIST, kinds=False), LISTS), frozenset())
        self.assertEqual(category_scope.closed_kinds(_list(LIST, on=False), LISTS), frozenset())
        # Worked out once for a list and the kinds' lists read.
        self.assertIs(category_scope.closed_kinds(self.switches, LISTS), category_scope.closed_kinds(self.switches, LISTS))

    def test_a_product_is_of_a_closed_kind_when_each_of_its_narrowest_kinds_is(self) -> None:
        closed = frozenset({"sauna", "backpack", "phone_charger"})
        self.assertTrue(category_scope.kinds_closed(frozenset({"sauna"}), closed))
        # A backpack is a bag: its narrowest kind decides.
        self.assertTrue(category_scope.kinds_closed(frozenset({"backpack", "bag"}), closed))
        self.assertFalse(category_scope.kinds_closed(frozenset({"bag"}), closed))
        # Read as a closed kind and an open one beside it: it stays.
        self.assertFalse(category_scope.kinds_closed(frozenset({"smartphone", "phone_charger"}), closed))
        # A doubtful product, or one with no kind, is not decided here.
        self.assertFalse(category_scope.kinds_closed(frozenset({"__uncertain_kind__"}), closed))
        self.assertFalse(category_scope.kinds_closed(frozenset(), closed))
        self.assertFalse(category_scope.kinds_closed(frozenset({"sauna"}), frozenset()))

    def test_a_search_reads_whether_its_kind_is_closed_and_a_failure_closes_nothing(self) -> None:
        with mock.patch.object(category_scope, "read_switches", return_value=self.switches), \
                mock.patch.object(ai_shelves, "kind_lists", return_value=LISTS):
            self.assertTrue(category_scope.kind_closed("backpack"))
            self.assertFalse(category_scope.kind_closed("bag"))
            self.assertFalse(category_scope.kind_closed(""))
        with mock.patch.object(category_scope, "read_switches", side_effect=OSError("disk")):
            self.assertFalse(category_scope.kind_closed("backpack"))

    def test_kinds_that_is_no_true_or_false_leaves_the_list_unread(self) -> None:
        with self.assertRaises(ValueError):
            category_scope._parse({"on": True, "kinds": "yes", "lines": [{"google": "Electronics", "on": True}]})
        self.assertFalse(category_scope._parse({"on": True, "lines": [{"google": "Electronics", "on": True}]}).kinds)


def _product(title: str, shop: str = "Fixture Store One") -> SimpleNamespace:
    return SimpleNamespace(title=title, brand="Fixturon", raw={"merchant_name": shop}, price_text="10.00")


class TheNightTests(unittest.TestCase):
    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        self.products = [_product("Garden Sauna", "Shop A"), _product("Notebook Laptop", "Shop A"),
                         _product("Travel Backpack", "Shop B"), _product("Leather Handbag", "Shop B"),
                         _product("Phone with charger", "Shop B"), _product("Odd thing")]
        self.kinds = [frozenset({"sauna"}), frozenset({"laptop"}), frozenset({"backpack", "bag"}), frozenset({"bag"}),
                      frozenset({"smartphone", "phone_charger"}), frozenset({"__uncertain_kind__"})]

    def test_the_products_of_a_closed_kind_leave_and_the_note_counts_them(self) -> None:
        keep = category_scope.settle_kinds(self.products, self.kinds, switches=_list(LIST), lists=LISTS,
                                           table={"k": "Electronics"})
        self.assertEqual(keep, [False, True, False, True, True, True])
        note = category_scope.last_note()["kinds"]
        self.assertTrue(note["applied"])
        self.assertEqual((note["closed_kinds"], note["closed"]), (3, 2))
        self.assertEqual(note["by_kind"], [{"kind": "backpack", "closed": 1}, {"kind": "sauna", "closed": 1}])
        self.assertEqual(note["by_shop"], [{"shop": "Shop A", "closed": 1}, {"shop": "Shop B", "closed": 1}])

    def test_with_the_kinds_off_nothing_leaves_and_the_note_counts_what_would(self) -> None:
        keep = category_scope.settle_kinds(self.products, self.kinds, switches=_list(LIST, kinds=False), lists=LISTS,
                                           table={"k": "Electronics"})
        self.assertIsNone(keep)
        note = category_scope.last_note()["kinds"]
        self.assertFalse(note["applied"])
        self.assertEqual(note["closed"], 2)
        self.assertIn("would close", note["why"])

    def test_nothing_is_decided_with_the_switch_off_or_without_the_ais_answers(self) -> None:
        self.assertIsNone(category_scope.settle_kinds(self.products, self.kinds, switches=_list(LIST, on=False),
                                                      lists=LISTS, table={"k": "x"}))
        self.assertIsNone(category_scope.settle_kinds(self.products, self.kinds, switches=_list(LIST), lists=LISTS,
                                                      table={}))
        self.assertIn("nothing is decided", category_scope.last_note()["kinds"]["why"])

    def test_a_failure_keeps_every_product_and_is_noted_without_its_text(self) -> None:
        with mock.patch.object(category_scope, "settle_kinds", side_effect=RuntimeError("https://x.example.invalid/p")):
            self.assertIsNone(category_scope.settle_kinds_or_keep(self.products, self.kinds))
        note = category_scope.last_note()["kinds"]
        self.assertFalse(note["applied"])
        self.assertIn("RuntimeError", note["error"])
        self.assertNotIn("http", note["error"])

    def test_the_cut_products_the_bot_asks_again_are_not_of_a_closed_kind(self) -> None:
        from picwise_providers import search_selection

        read = {"Garden Sauna": frozenset({"sauna"}), "Notebook Laptop": frozenset({"laptop"})}
        with mock.patch.object(category_scope, "read_switches", return_value=_list(LIST)), \
                mock.patch.object(ai_shelves, "kind_lists", return_value=LISTS), \
                mock.patch.object(ai_shelves, "answers", return_value={"k": "Electronics"}), \
                mock.patch.object(search_selection, "kinds_read",
                                  side_effect=lambda product, _fields: (frozenset(), read[product.title], "")), \
                mock.patch.object(search_selection, "_product_search_fields", return_value={}):
            kept = category_scope.passing(self.products[:2])
        self.assertEqual([product.title for product in kept], ["Notebook Laptop"])


class TheRepositorysListTests(unittest.TestCase):
    def setUp(self) -> None:
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)

    def test_its_kinds_are_on_by_the_owners_word(self) -> None:
        payload = json.loads(category_scope.SWITCHES_FILE.read_text(encoding="utf-8"))
        self.assertIs(payload["kinds"], True)
        self.assertIn("Ωραία να κλείσουν εντελώς αυτές", payload["kinds_why"])
        self.assertTrue(category_scope.read_switches().kinds)

    def test_which_kinds_it_closes_whole(self) -> None:
        closed = category_scope.closed_kinds()
        # The kinds the look of 4/12 found leaking, closed whole.
        for kind in ("sauna", "toner", "backpack", "label_printer", "photo_frame", "docking_station", "tap", "socks",
                     "phone_charger", "power_bank", "screen_protector", "shampoo", "suitcase", "cable"):
            with self.subTest(kind=kind):
                self.assertIn(kind, closed)
        # The kinds the owner keeps.
        for kind in ("laptop", "tv", "bag", "printer", "perfume", "kettle", "sofa", "smartphone", "boots", "drill",
                     "rug", "mirror", "curtains", "cushion"):
            with self.subTest(kind=kind):
                self.assertNotIn(kind, closed)


class TheSearchTests(unittest.TestCase):
    """"backpack" on a fixture feed of handbags: the closed kind answers nothing, and the page
    says what PicWise covers; with the list's kinds off, the search falls back to the bags."""

    def setUp(self) -> None:
        from fixture_support import fixture_description
        from picwise_providers.awin_adapter import clear_awin_feed_parse_cache
        from picwise_providers.state import clear_provider_feed_pipeline_cache
        from test_picwise_offers_first import _COLUMNS, _ean13

        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        self._previous = os.environ.get("AWIN_FEED_FILE")
        rows = [(f"h{index}", f"Fixturon Leather Tote Handbag {index}", "Handbags", f"{30 + 5 * index}.00")
                for index in range(1, 6)]
        path = Path(tempfile.mkdtemp()) / "feed.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(_COLUMNS)
            for number, (pid, title, category, price) in enumerate(rows, start=1):
                writer.writerow([pid, title, "Fixturon", "", category,
                                 f"https://fixture.example.invalid/out/{pid}", f"https://fixture.example.invalid/img/{pid}.jpg",
                                 price, "GBP", "1", "Fixture Store One", "1001", fixture_description(), "local_test_fixture",
                                 _ean13(f"70{number:010d}")])
        os.environ["AWIN_FEED_FILE"] = str(path)
        clear_awin_feed_parse_cache()
        clear_provider_feed_pipeline_cache()

        def restore() -> None:
            if self._previous is None:
                os.environ.pop("AWIN_FEED_FILE", None)
            else:
                os.environ["AWIN_FEED_FILE"] = self._previous
            clear_awin_feed_parse_cache()
            clear_provider_feed_pipeline_cache()

        self.addCleanup(restore)

    def _page(self, query: str) -> str:
        from api.index import app as wsgi_app

        return b"".join(wsgi_app(
            {"REQUEST_METHOD": "GET", "PATH_INFO": "/search", "QUERY_STRING": urlencode({"q": query, "shown": "12"}),
             "wsgi.input": io.BytesIO(b""), "wsgi.url_scheme": "https"},
            lambda _status, _headers: None,
        )).decode("utf-8")

    @staticmethod
    def _ids(page: str) -> list[str]:
        return re.findall(r'<article class="pw-card[^"]*" data-choice-id="[^"]*?(h\d+)"', page)

    def test_a_closed_kind_answers_no_product_and_no_broader_kind_in_its_place(self) -> None:
        self.assertTrue(self._ids(self._page("handbag")))
        page = self._page("backpack")
        self.assertEqual(self._ids(page), [])
        self.assertIn("PicWise covers", page)

    def test_with_the_lists_kinds_off_a_kind_of_no_product_is_the_other_switchs_question(self) -> None:
        # With no kind closed, a backpack is a narrower kind no product is of: the bags in its
        # place as before, or none since the owner's word of 2026-12-26 (`narrower_none`).
        off = dataclasses.replace(category_scope.read_switches(), kinds=False)
        with mock.patch.object(category_scope, "read_switches", return_value=off):
            with mock.patch.dict(os.environ, {narrower_none.SWITCH_ENV: "off"}):
                self.assertTrue(self._ids(self._page("backpack")))
            with mock.patch.dict(os.environ, {narrower_none.SWITCH_ENV: "on"}):
                page = self._page("backpack")
        self.assertEqual(self._ids(page), [])
        self.assertIn("No products found", page)


class ThePreparationTests(unittest.TestCase):
    """The kinds in the night's preparation (`state.prepare_feed_catalogue`), on the fixture feed of
    the prepared catalogue's tests: kettles and laptops; the laptops filed by the AI under an open,
    far-off line their kind's list keeps as its own, their kind's own line closed."""

    def setUp(self) -> None:
        from test_picwise_prepared_catalogue import _PreparedMixin

        self.mixin = type("Mixin", (_PreparedMixin, unittest.TestCase), {"runTest": lambda self: None})()
        self.mixin.setUp()
        self.addCleanup(self.mixin.doCleanups)
        category_scope.reset_for_tests()
        self.addCleanup(category_scope.reset_for_tests)
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        saved = {name: os.environ.get(name) for name in (ai_shelves.AI_SHELVES_FILE_ENV, ai_shelves.KIND_LINES_FILE_ENV)}

        def restore() -> None:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
            ai_shelves.reset()

        self.addCleanup(restore)

    def _prepare_with(self, *, kinds: bool):
        from picwise_providers.state import clear_provider_feed_pipeline_cache, prepare_feed_catalogue
        from test_picwise_prepared_catalogue import _feed_rows

        self.mixin._write_feed(_feed_rows())
        os.environ.pop(ai_shelves.AI_SHELVES_FILE_ENV, None)
        ai_shelves.reset()
        products = prepare_feed_catalogue().products
        answers = Path(self.folder.name) / "answers.jsonl.gz"
        with gzip.open(answers, "wt", encoding="utf-8") as handle:
            for product in products:
                laptop = "Laptop" in product.title
                line = ("Sporting Goods > Exercise & Fitness > Exercise Bands" if laptop
                        else "Home & Garden > Kitchen & Dining > Kitchen Appliances")
                handle.write(json.dumps({"k": ai_shelves.key_of(product.title, product.brand, product.raw),
                                         "line": line, "tries": 1}) + "\n")
        lines = Path(self.folder.name) / "kind_lines.json"
        lines.write_text(json.dumps({
            "kinds": {"laptop": ["Electronics > Computers > Laptops"],
                      "kettle": ["Home & Garden > Kitchen & Dining > Kitchen Appliances"]},
            "exact": {"laptop": ["Sporting Goods > Exercise & Fitness > Exercise Bands"]},
        }), encoding="utf-8")
        os.environ[ai_shelves.AI_SHELVES_FILE_ENV] = str(answers)
        os.environ[ai_shelves.KIND_LINES_FILE_ENV] = str(lines)
        ai_shelves.reset()
        clear_provider_feed_pipeline_cache()
        listed = Path(self.folder.name) / "list.json"
        listed.write_text(json.dumps({"on": True, "kinds": kinds, "lines": [
            {"google": google, "name": google, "on": state} for google, state in (
                ("Home & Garden", True), ("Sporting Goods", True), ("Electronics", True),
                ("Electronics > Computers", False))
        ]}), encoding="utf-8")
        with mock.patch.object(category_scope, "SWITCHES_FILE", listed):
            return products, prepare_feed_catalogue()

    def test_with_the_kinds_on_the_closed_kinds_products_leave_the_catalogue(self) -> None:
        before, prepared = self._prepare_with(kinds=True)
        laptops = [product for product in before if "Laptop" in product.title]
        self.assertTrue(laptops)
        self.assertFalse([product for product in prepared.products if "Laptop" in product.title])
        self.assertEqual(len(prepared.products), len(before) - len(laptops))
        self.assertFalse([kinds for kinds in prepared.kinds if "laptop" in kinds])
        note = category_scope.last_note()
        # The laptops' own line is open on the list: the lines close none of them.
        self.assertEqual(note["closed"], 0)
        self.assertEqual((note["kinds"]["applied"], note["kinds"]["closed"]), (True, len(laptops)))
        self.assertEqual(note["kinds"]["by_kind"], [{"kind": "laptop", "closed": len(laptops)}])

    def test_with_the_kinds_off_every_product_stays_and_the_note_counts(self) -> None:
        before, prepared = self._prepare_with(kinds=False)
        self.assertEqual(len(prepared.products), len(before))
        note = category_scope.last_note()["kinds"]
        self.assertFalse(note["applied"])
        self.assertEqual(note["closed"], len([product for product in before if "Laptop" in product.title]))

    def test_the_look_on_a_copy_of_the_site_as_it_is(self) -> None:
        import look_closed_kinds
        from contextlib import redirect_stdout
        from picwise_providers.prepared_catalogue import write_prepared_catalogue

        before, prepared = self._prepare_with(kinds=False)
        copy = Path(self.folder.name) / "catalogue.json.gz"
        write_prepared_catalogue(prepared, copy)
        meter = Path(self.folder.name) / "meter"
        meter.mkdir()
        laptops = len([product for product in before if "Laptop" in product.title])
        out = io.StringIO()
        listed = Path(self.folder.name) / "list.json"
        with mock.patch.object(category_scope, "SWITCHES_FILE", listed), \
                mock.patch.object(look_closed_kinds, "KIND_NAMES", 3), redirect_stdout(out):
            look_closed_kinds.main([str(copy), "--meter", str(meter),
                                    "--shelves", os.environ[ai_shelves.AI_SHELVES_FILE_ENV]])
        printed = out.getvalue()
        self.assertIn(f"products of them on the site now: {laptops:,} (laptop {laptops:,})", printed)
        self.assertIn("Sporting Goods > Exercise & Fitness > Exercise Bands [open, exact]", printed)
        self.assertIn(f"products {len(before):,} -> {len(before) - laptops:,}", printed)
        self.assertIn("kinds left with no product: 1 (laptop)", printed)
        self.assertIn(f'"laptop" (laptop): {laptops:,} products -> 0;', printed)
        self.assertIn("look 5: every kind's first name searched before and after (3 kinds)", printed)
        # No fixture product is filed at a line kept open for narrower lines alone.
        self.assertIn("products filed at a line kept open for narrower lines alone: 0", printed)
        self.assertNotIn("http", printed)


class TheHealthRunTests(unittest.TestCase):
    def test_the_line_of_the_kinds_closed_whole(self) -> None:
        from datetime import datetime, timezone

        import print_health

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        note = Path(folder.name) / "prepared.json"
        check = print_health.Health(datetime(2026, 12, 6, 8, 0, tzinfo=timezone.utc))
        categories = {"applied": True, "products": 1600000, "open": 900000, "closed": 500000, "undecided": 200000}
        with mock.patch.object(print_health, "PREPARED_NOTE", note):
            note.write_text(json.dumps({"categories": {**categories, "kinds": {
                "applied": True, "closed_kinds": 101, "closed": 557,
                "by_kind": [{"kind": "label_printer", "closed": 394}, {"kind": "sauna", "closed": 18}]}}}),
                encoding="utf-8")
            print_health.look_at_categories(check)
            note.write_text(json.dumps({"categories": {**categories, "kinds": {
                "applied": False, "error": "the kinds failed (RuntimeError): every product kept"}}}), encoding="utf-8")
            print_health.look_at_categories(check)
        self.assertEqual(check.lines[1], "categories, the kinds closed whole: 101 kinds; 557 products of them closed"
                                         " (label_printer 394, sauna 18)")
        self.assertEqual(check.lines[3], "categories, the kinds closed whole: nothing decided (the kinds failed"
                                         " (RuntimeError): every product kept)")
        self.assertEqual(check.over, [])


class TheLookTests(unittest.TestCase):
    def test_how_the_list_holds_a_line(self) -> None:
        import look_closed_kinds

        switches = _list([("Health & Beauty", True), ("Health & Beauty > Personal Care", True),
                          ("Health & Beauty > Personal Care > Cosmetics", True),
                          ("Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne", True),
                          ("Health & Beauty > Personal Care > Hair Care", False), ("Sporting Goods", True)])
        self.assertEqual(look_closed_kinds.line_kind(levels_of("Health & Beauty > Personal Care"), switches),
                         "open for a narrower line")
        self.assertEqual(look_closed_kinds.line_kind(levels_of("Sporting Goods > Exercise & Fitness"), switches), "open")
        self.assertEqual(look_closed_kinds.line_kind(levels_of("Health & Beauty > Personal Care > Hair Care"), switches),
                         "closed")
        self.assertTrue(look_closed_kinds.on_exact(levels_of("Sporting Goods > Exercise & Fitness > Exercise Bands"),
                                                   ["sauna"], LISTS))
        self.assertFalse(look_closed_kinds.on_exact(levels_of("Home & Garden > Pool & Spa > Saunas"), ["sauna"], LISTS))

    def test_the_workflow_runs_on_its_own_branch_reads_only_and_asks_no_ai(self) -> None:
        text = (ROOT / ".github" / "workflows" / "server-look-closed-kinds.yml").read_text(encoding="utf-8")
        self.assertIn("branches: [claude/look-closed-kinds-2026-12-05]", text)
        self.assertIn("permissions:\n  contents: read", text)
        self.assertIn('rm -rf ~/.ssh/deploy_key ~/.ssh/config "$RUNNER_TEMP/site"', text)
        self.assertNotIn("ANTHROPIC_API_KEY", text)
        self.assertNotIn("git push", text)
        self.assertNotIn("sudo tee", text)


if __name__ == "__main__":
    unittest.main()
