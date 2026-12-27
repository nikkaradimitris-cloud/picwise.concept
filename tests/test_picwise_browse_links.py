"""Under a search's results, the page of its kind and the kinds within it (`picwise_surface.browse_links`, 28 December 2026)."""
from __future__ import annotations

import re
import sys
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_surface.browse_links import browse_html, page_of_search  # noqa: E402
from picwise_surface.category_pages import note_count, reset_counts_for_tests, set_tree_for_tests, tree_from  # noqa: E402
from test_picwise_design_2026_10_31 import _FeedMixin, _call, _ean13  # noqa: E402

_TREE = {
    "open": 1,
    "pages": [
        {"slug": "furniture", "name": "Furniture", "department": "furniture", "batch": 1},
        {"slug": "tables", "name": "Tables", "query": "table", "under": "furniture", "by": "type", "batch": 1},
        {"slug": "coffee-tables", "name": "Coffee tables", "query": "coffee table", "under": "tables", "by": "type", "batch": 1},
        {"slug": "side-tables", "name": "Side tables", "query": "side table", "under": "tables", "by": "type", "batch": 1},
        {"slug": "bar-tables", "name": "Bar tables", "query": "bar table", "under": "tables", "by": "type", "batch": 1},
        {"slug": "round-tables", "name": "Round tables", "query": "round table", "under": "tables", "by": "shape", "batch": 2},
        {"slug": "benches", "name": "Benches", "query": "bench", "under": "furniture", "by": "type", "batch": 1},
        {"slug": "computers", "name": "Computers & tech", "department": "computers", "batch": 1},
        {"slug": "tech-stands", "name": "Tech stands", "query": "tech stand", "under": "computers", "by": "type", "batch": 1},
    ],
}


def _links(html: str) -> list[tuple[str, str]]:
    nav = re.search(r'<nav class="pw-kind-choices pw-browse".*?</nav>', html, re.S)
    return [(unescape(words), href) for href, words in re.findall(r'href="([^"]*)">([^<]*)</a>', nav.group(0))] if nav else []


class BrowseLinksTests(_FeedMixin, unittest.TestCase):
    def setUp(self) -> None:
        set_tree_for_tests(tree_from(_TREE))
        reset_counts_for_tests()
        self.addCleanup(set_tree_for_tests, None)
        self.addCleanup(reset_counts_for_tests)

    def test_a_kind_leads_to_all_of_it_and_to_its_largest_parts(self) -> None:
        for slug, count in (("coffee-tables", 9), ("side-tables", 90), ("bar-tables", 2)):
            note_count(slug, count, "tonight")
        # The page with too few tonight is not linked, nor one of a batch not open.
        self.assertEqual(
            _links(browse_html("tables")),
            [("All tables", "/uk/tables/"), ("Side tables", "/uk/side-tables/"), ("Coffee tables", "/uk/coffee-tables/")],
        )

    def test_a_part_leads_to_itself_and_to_the_whole(self) -> None:
        links = _links(browse_html("table coffee"))
        self.assertEqual(links[:2], [("All coffee tables", "/uk/coffee-tables/"), ("All tables", "/uk/tables/")])
        self.assertNotIn(("Coffee tables", "/uk/coffee-tables/"), links)
        self.assertIn("Browse tables", browse_html("table coffee"))

    def test_a_search_with_no_page_of_its_own_leads_to_its_kind_s(self) -> None:
        self.assertEqual(page_of_search("extending farmhouse table", "table").slug, "tables")
        self.assertIsNone(page_of_search("extending farmhouse table"))
        self.assertEqual(browse_html("kettle", "kettle"), "")

    def test_a_department_by_each_of_its_names(self) -> None:
        self.assertEqual({page_of_search(words).slug for words in ("computers", "tech", "Computer")}, {"computers"})
        self.assertEqual(page_of_search("furniture").slug, "furniture")
        self.assertEqual(page_of_search("benches").slug, "benches")

    def test_it_stands_under_the_results_and_only_there(self) -> None:
        self._serve([{"pid": f"t{i}", "title": f"Fixturon Oak Coffee Table {i}", "type": "Coffee Tables", "price": f"{80 + i}.00",
                      "ean": _ean13(f"77{i:010d}")} for i in range(1, 8)])
        page = _call("/search", {"q": "oak coffee table"})
        self.assertNotEqual(_links(page), [])
        self.assertLess(page.index('class="pw-more-button"'), page.index("pw-kind-choices pw-browse"))
        self.assertEqual(_links(_call("/search", {"q": "zzz unknown thing"})), [])


if __name__ == "__main__":
    unittest.main()
