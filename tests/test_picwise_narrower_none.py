"""A narrower kind with no product shows none, behind its switch (question (8) of 2026-12-25;
`picwise_providers.narrower_none`; `docs/PICWISE_DAILY_WORK.md`, "The general manager's
order", step 2).

Pinned here:

- the switch's file: off as built; a kind answered by its broader kind either way is named with
  why (none now: the tyres' seasons are no kinds since 2026-12-26); not frozen with the
  catalogue, and read only when a search answers;
- off: a search for a narrower kind with no product is answered as before, with its broader
  kind's products and "PicWise could not match: robot" (the owner's 2026-10-16);
- on: no product, "No products found", and the broader kind the first of the two searches to
  try; a narrower kind with one product shows that one; a kind the file keeps, and a broader
  kind with no product either, are answered as without the switch.

Every row of a feed here is fictional, served with `.invalid` addresses.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "src"
for path in (HERE, ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import test_picwise_price_first as price_first  # noqa: E402
from picwise_nlu.concept_understanding import understand_product_query  # noqa: E402
from picwise_nlu.product_concepts import get_product_concepts_by_id  # noqa: E402
from picwise_providers import narrower_none, prepared_catalogue, search_selection  # noqa: E402
from picwise_providers.narrower_none import SWITCH_ENV, Switch  # noqa: E402
from picwise_search import resolve_live_search  # noqa: E402


def _visible_text(page: str) -> str:
    page = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)
    page = re.sub(r"<style\b.*?</style>", "", page, flags=re.S)
    body = page.split("<body", 1)[1]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


def _try_links(page: str) -> list[str]:
    """The searches the empty page offers to try, in order."""
    found = re.search(r'<section class="pw-empty-state">(.*?)</section>', page, flags=re.S)
    if found is None:
        return []
    return [unquote(html.unescape(href)) for href in re.findall(r'href="/search\?q=([^"]*)"', found.group(1))]


def _vacuums(name: str, prices: list[int], start: int) -> list[dict[str, str]]:
    return [
        {
            "pid": f"v{start + index}",
            "title": f"Fixturon {name} {start + index}",
            "type": "Vacuum Cleaners",
            "category": "Home Appliances",
            "price": f"{price:.2f}",
            "ean": price_first._ean(500000003000 + start + index),
        }
        for index, price in enumerate(prices)
    ]


class _Switched:
    """Each test reads the switch afresh, and leaves the environment as it found it."""

    def setUp(self) -> None:
        narrower_none.forget()
        self.addCleanup(narrower_none.forget)
        previous = os.environ.pop(SWITCH_ENV, None)

        def restore() -> None:
            os.environ.pop(SWITCH_ENV, None)
            if previous is not None:
                os.environ[SWITCH_ENV] = previous

        self.addCleanup(restore)

    def _switch_file(self, data: dict) -> None:
        path = Path(tempfile.mkdtemp()) / "narrower_none_switch.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        previous = narrower_none.SWITCH_FILE
        narrower_none.SWITCH_FILE = path
        narrower_none.forget()

        def restore() -> None:
            narrower_none.SWITCH_FILE = previous
            narrower_none.forget()

        self.addCleanup(restore)


class TheSwitchFileTests(_Switched, unittest.TestCase):
    def test_on_by_the_owners_word(self) -> None:
        self.assertTrue(narrower_none.read_switch().on)
        self.assertTrue(narrower_none.current_switch().on)
        self.assertTrue(narrower_none.shows_none("robot_vacuum"))

    def test_a_kind_kept_is_a_narrower_kind_with_its_why(self) -> None:
        data = json.loads(narrower_none.SWITCH_FILE.read_text(encoding="utf-8"))
        concepts = get_product_concepts_by_id()
        for kind, why in data["keep_broader"].items():
            self.assertTrue(concepts[kind].broader, kind)
            self.assertTrue(why, kind)
        # The tyres' seasons are no kinds: their searches are answered by the tyres themselves.
        self.assertNotIn("winter_tyres", concepts)
        self.assertEqual(understand_product_query("winter tyres").concept_id, "tyres")
        switch = Switch(on=True, keep_broader=frozenset({"robot_vacuum"}))
        self.assertFalse(narrower_none.shows_none("robot_vacuum", switch=switch))
        self.assertTrue(narrower_none.shows_none("play_tent", switch=switch))
        self.assertFalse(narrower_none.shows_none("", switch=switch))

    def test_turning_it_prepares_nothing_again(self) -> None:
        # Not frozen with the catalogue, and read only when a search answers: the
        # preparation that called it would be frozen whole (`answer_only`).
        self.assertNotIn("data/narrower_none_switch.json", prepared_catalogue._FROZEN_FILES)
        for function in (
            narrower_none.current_switch,
            narrower_none.shows_none,
            search_selection._none_of_the_narrower_kind,
        ):
            self.assertTrue(getattr(function, "__answer_only__", False), function.__name__)

    def test_a_file_that_cannot_be_read_is_off(self) -> None:
        self.assertEqual(narrower_none.read_switch(Path(tempfile.mkdtemp()) / "none.json"), Switch())
        broken = Path(tempfile.mkdtemp()) / "broken.json"
        broken.write_text("[on]", encoding="utf-8")
        self.assertEqual(narrower_none.read_switch(broken), Switch())

    def test_the_environment_s_word_stands_in_for_on_alone(self) -> None:
        os.environ[SWITCH_ENV] = "on"
        self.assertTrue(narrower_none.current_switch().on)
        self.assertTrue(narrower_none.shows_none("robot_vacuum"))
        os.environ[SWITCH_ENV] = "off"
        self.assertFalse(narrower_none.current_switch().on)
        # Any other word leaves the file's own.
        os.environ[SWITCH_ENV] = "maybe"
        self.assertTrue(narrower_none.current_switch().on)


class TheSearchTests(_Switched, price_first._PageMixin, unittest.TestCase):
    DRUMS = _vacuums("Drum Vacuum Cleaner", [20, 30, 40, 50, 60], 1)

    def test_off_a_narrower_kind_with_none_is_answered_by_its_broader_kind_as_before(self) -> None:
        self._serve(self.DRUMS)
        os.environ[SWITCH_ENV] = "off"
        page = self._page("robot vacuum")
        self.assertIn("Drum Vacuum Cleaner", page)
        self.assertIn("PicWise could not match: robot", _visible_text(page))
        resolution = resolve_live_search("robot vacuum")
        self.assertEqual(resolution.provider_feed_try_first, "")
        self.assertEqual(resolution.provider_feed_total_count, 5)

    def test_on_none_of_it_and_its_broader_kind_the_first_search_to_try(self) -> None:
        self._serve(self.DRUMS)
        os.environ[SWITCH_ENV] = "on"
        page = self._page("robot vacuum")
        text = _visible_text(page)
        self.assertNotIn("Drum Vacuum Cleaner", page)
        self.assertNotIn("could not match", text)
        self.assertIn("No products found for \u201crobot vacuum\u201d.", text)
        self.assertEqual(_try_links(page), ["vacuum cleaner", "laptop"])
        self.assertIn("for example vacuum cleaner or laptop", text)
        resolution = resolve_live_search("robot vacuum")
        self.assertEqual(resolution.provider_feed_try_first, "vacuum cleaner")
        self.assertEqual(resolution.provider_feed_total_count, 0)
        self.assertEqual(resolution.provider_feed_selected_products, ())
        self.assertEqual(resolution.to_dict().get("provider_feed_try_first"), "vacuum cleaner")
        # Its broader kind's own search is as it was.
        self.assertIn("Drum Vacuum Cleaner", self._page("vacuum cleaner"))

    def test_on_one_product_of_the_narrower_kind_is_shown(self) -> None:
        self._serve(self.DRUMS + _vacuums("Robot Vacuum Cleaner", [150], 11))
        os.environ[SWITCH_ENV] = "on"
        page = self._page("robot vacuum")
        self.assertIn("Fixturon Robot Vacuum Cleaner 11", page)
        self.assertNotIn("Drum Vacuum Cleaner", page)
        self.assertEqual(resolve_live_search("robot vacuum").provider_feed_try_first, "")

    def test_on_a_kind_the_file_keeps_is_answered_by_its_broader_kind(self) -> None:
        self._switch_file({"on": True, "keep_broader": {"robot_vacuum": "a test"}})
        self._serve(self.DRUMS)
        page = self._page("robot vacuum")
        self.assertIn("Drum Vacuum Cleaner", page)
        self.assertIn("PicWise could not match: robot", _visible_text(page))

    def test_on_a_broader_kind_with_none_either_leads_to_its_department(self) -> None:
        self._serve(price_first._PageMixin._kettles(self, [20, 30, 40]))
        os.environ[SWITCH_ENV] = "on"
        page = self._page("robot vacuum")
        self.assertIn("No products found for \u201crobot vacuum\u201d. PicWise has none in stock from its UK shops today.", _visible_text(page))
        self.assertEqual(_try_links(page), [])
        self.assertIn('href="/uk/home-appliances/"', page)
        self.assertEqual(resolve_live_search("robot vacuum").provider_feed_try_first, "")

    def test_the_file_turned_on_does_what_the_environment_s_word_does(self) -> None:
        self._switch_file({"on": True, "keep_broader": {}})
        self._serve(self.DRUMS)
        page = self._page("robot vacuum")
        self.assertNotIn("Drum Vacuum Cleaner", page)
        self.assertEqual(_try_links(page), ["vacuum cleaner", "laptop"])


if __name__ == "__main__":
    unittest.main()
