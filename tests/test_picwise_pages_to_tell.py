"""Which of our pages the feed that Google's hub is told of holds (`category_pages.pages_to_tell`; `tools/pages_to_tell.py`).

31 December 2026: Google's reader took the feed the minute its hub was told, read some forty of our pages that day, about half of them
from the feed and in no order, while 604 of the 900 waited. So the feed holds first those a search is most likely to find.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "src", ROOT / "tools"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import pages_to_tell  # noqa: E402
from picwise_surface import category_pages  # noqa: E402

_KINDS = [f"{colour} wall lights" for colour in ("Black", "White", "Gold", "Silver", "Grey", "Brass", "Chrome", "Glass", "LED", "Copper", "Blue", "Green",
                                                 "Red", "Pink", "Bronze", "Linen", "Rattan", "Crystal", "Marble", "Oak", "Outdoor", "Bathroom")]


def _tree() -> category_pages.CategoryTree:
    def page(name: str, under: str, **more: object) -> dict[str, object]:
        return {"slug": name.lower().replace(" ", "-"), "name": name, "query": name.lower(), "under": under, "by": "type", **more}

    return category_pages.tree_from({"open": 1, "opened": {"1": "2026-12-26"}, "pages": [
        {"slug": "lighting", "name": "Lighting", "department": "lighting"},
        page("Wall lights", "lighting"), *(page(name, "wall-lights") for name in _KINDS), page("Oak wall lights in a later batch", "wall-lights", batch=2),
        {"slug": "tyres", "name": "Tyres", "department": "tyres"}, page("Winter tyres", "tyres"), page("Winter van tyres", "winter-tyres"),
    ]})


class _Tree(unittest.TestCase):
    def setUp(self) -> None:
        category_pages.set_tree_for_tests(_tree())
        self.addCleanup(category_pages.set_tree_for_tests, None)
        category_pages.reset_counts_for_tests()
        self.addCleanup(category_pages.reset_counts_for_tests)


class TheFeedsPagesTests(_Tree):
    def _told(self, wanted: list[str] | None) -> list[str]:
        with mock.patch.object(category_pages, "told_first", return_value=frozenset(wanted or ())):
            return [page.slug for page, _day in category_pages.pages_to_tell()]

    def test_the_chosen_ones_alone(self) -> None:
        wanted = [name.lower().replace(" ", "-") for name in _KINDS]
        # One that is not open, or no page at all, is not told of.
        self.assertEqual(self._told([*wanted, "oak-wall-lights-in-a-later-batch", "no-such-page"]), wanted)

    def test_every_open_page_once_few_of_them_are_left(self) -> None:
        every = [page.slug for page, _day in category_pages.newest_first()]
        self.assertEqual(self._told(["black-wall-lights", "white-wall-lights"]), every)
        self.assertEqual(self._told(None), every)

    def test_one_with_too_few_products_tonight_is_not_told_of(self) -> None:
        category_pages.note_count("black-wall-lights", 1, "tonight")
        wanted = [name.lower().replace(" ", "-") for name in _KINDS]
        self.assertEqual(self._told(wanted), wanted[1:])

    def test_a_list_missing_or_broken_is_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "feed_first.json"
            self.assertEqual(category_pages.told_first(path), frozenset())
            for text in ("{", "[]", '{"slugs": 3}', "{}"):
                path.write_text(text, encoding="utf-8")
                self.assertEqual(category_pages.told_first(path), frozenset(), text)
            path.write_text('{"slugs": ["black-wall-lights"]}', encoding="utf-8")
            self.assertEqual(category_pages.told_first(path), frozenset({"black-wall-lights"}))


class TheListTests(_Tree):
    _ORDER = "\n".join((
        "G|2026-12-31|00:47|/uk/black-wall-lights/|200|new",
        "G|2026-12-31|00:50|/uk/white-wall-lights/|404|new",
        "G|2026-12-31|00:51|/new-pages.xml|200|new",
    ))
    _HEADS = "\n".join((
        "T|/uk/wall-lights/|Wall lights|11|1,625 wall lights listed in stock by 9 UK shops, from £15|max-image-preview:large|30",
        "T|/uk/black-wall-lights/|Black|5|461 black wall lights listed in stock by 4 UK shops, from £15|max-image-preview:large|30",
        "T|/uk/white-wall-lights/|White|5|360 white wall lights listed in stock by 4 UK shops, from £15|max-image-preview:large|30",
        "T|/uk/gold-wall-lights/|Gold|4|96 gold wall lights listed in stock by 6 UK shops, from £15|max-image-preview:large|30",
        "T|/uk/silver-wall-lights/|Silver|6|29 silver wall lights listed in stock by one UK shop, Fixture Lights, from £19|max-image-preview:large|30",
        "T|/uk/grey-wall-lights/|Grey|4|7 grey wall lights listed in stock by 3 UK shops, from £15|max-image-preview:large|30",
        "T|/uk/winter-van-tyres/|Winter van tyres|16|360 winter van tyres listed in stock by 2 UK shops, from £60|max-image-preview:large|30",
    ))

    def test_those_google_has_not_read_the_likeliest_first(self) -> None:
        read = pages_to_tell.read_by_google(self._ORDER)
        self.assertEqual(read, {"black-wall-lights"})
        counts = pages_to_tell.standing(self._HEADS)
        self.assertEqual((counts["wall-lights"], counts["silver-wall-lights"]), ((1625, 9), (29, 1)))
        # Not the wide word, not the one read, not one of seven products; more shops first, tyres last.
        self.assertEqual(pages_to_tell.ranked(read, counts), ["gold-wall-lights", "white-wall-lights", "silver-wall-lights", "winter-van-tyres"])

    def test_it_writes_the_file_the_site_reads(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            order, heads, first = (Path(folder) / name for name in ("order.log", "heads.log", "feed_first.json"))
            order.write_text(self._ORDER, encoding="utf-8")
            heads.write_text(self._HEADS, encoding="utf-8")
            first.write_text(json.dumps({"_about": "what it is", "slugs": []}), encoding="utf-8")
            with mock.patch.object(category_pages, "FIRST_PATH", first), redirect_stdout(io.StringIO()) as said:
                self.assertEqual(pages_to_tell.main([str(order), str(heads), "--most", "2", "--until", "2026-12-31"]), 0)
                self.assertEqual(category_pages.told_first(), frozenset({"gold-wall-lights", "white-wall-lights"}))
            self.assertIn("1 of our pages read by Google; 4 left", said.getvalue())
            held = json.loads(first.read_text(encoding="utf-8"))
            self.assertEqual((held["_about"], held["until"], held["read"], held["left"]), ("what it is", "2026-12-31", 1, 4))


class TheSitesOwnListTests(unittest.TestCase):
    def test_each_of_it_is_an_open_page_said_once(self) -> None:
        held = json.loads(category_pages.FIRST_PATH.read_text(encoding="utf-8"))
        slugs = held["slugs"]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertTrue(held["_about"] and held["until"])
        for slug in slugs:
            self.assertIsNotNone(category_pages.open_page(slug), slug)


if __name__ == "__main__":
    unittest.main()
