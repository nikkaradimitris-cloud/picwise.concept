"""The first card's photo is asked for first (docs/PICWISE_AUDIT_FIXES.md, section 4, A.1).

A card is seen only once its photo has loaded (PROJECT_RULES.md section 2), so the first
card of a page waits on its photo. `fetchpriority="high"` asks the browser for that photo
before the page's others. Pinned here: one photo of a page carries it, the first card's,
on a page of four, on a page "More" drew with eight and on the one product's own layout;
the first row's photos still load at once and the others as the page is scrolled to
them, each decoded apart from the page.

Every row is written with fictional brands and `.invalid` URLs, served through
api/index.py, the deployed entry point (the rows and helpers of the design's tests).
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import test_picwise_design_2026_10_31 as design  # noqa: E402

from picwise_surface import category_pages, category_view, home_store, store_pages  # noqa: E402

_IMAGE = re.compile(r'<img class="pw-product-image" [^>]+>')


def _images(page: str) -> list[str]:
    """Each card's photo, in the order of the cards."""
    images = []
    for card in design._cards(page):
        found = _IMAGE.search(card)
        if found is None:
            raise AssertionError("a card without its photo")
        images.append(found.group(0))
    return images


class FirstPhotoPriorityTests(design._FeedMixin, unittest.TestCase):
    def test_on_a_page_of_four_only_the_first_cards_photo_is_asked_for_first(self) -> None:
        self._serve(design._kettles())
        page = design._call("/search", {"q": "kettle"})
        images = _images(page)
        self.assertEqual(len(images), 4)
        self.assertIn('fetchpriority="high"', images[0])
        for image in images[1:]:
            self.assertNotIn("fetchpriority", image)
        self.assertEqual(page.count("fetchpriority"), 1)

    def test_a_page_more_drew_still_marks_only_the_first_card(self) -> None:
        self._serve(design._kettles())
        page = design._call("/search", {"q": "kettle", "shown": "8"})
        images = _images(page)
        self.assertEqual(len(images), 8)
        self.assertIn('fetchpriority="high"', images[0])
        self.assertEqual(page.count("fetchpriority"), 1)

    def test_the_first_row_loads_at_once_and_the_rest_as_scrolled_to(self) -> None:
        self._serve(design._kettles())
        images = _images(design._call("/search", {"q": "kettle", "shown": "8"}))
        for image in images[:4]:
            self.assertIn('loading="eager"', image)
        for image in images[4:]:
            self.assertIn('loading="lazy"', image)
        for image in images:
            self.assertIn('decoding="async"', image)
            self.assertIn('width="400" height="400"', image)

    def test_the_one_products_own_layout_asks_for_its_photo_first(self) -> None:
        self._serve(design._kettles()[:1])
        page = design._call("/search", {"q": "kettle"})
        images = _images(page)
        self.assertEqual(len(images), 1)
        self.assertIn('fetchpriority="high"', images[0])
        self.assertEqual(page.count("fetchpriority"), 1)


class TheFirstScreensPicturesTests(unittest.TestCase):
    """The home page's first banner and a department's first tiles (2 January 2027: on a phone Google's Lighthouse found the
    largest thing of a department's page waiting to be scrolled to)."""

    def _pictures(self, page: str, holder: str) -> list[str]:
        return re.findall(rf'<span class="{holder}[^"]*"[^>]*>(.*?)</span>', page, re.S)

    def test_a_department_s_first_four_tiles_come_at_once_and_its_first_ground_before_all(self) -> None:
        tree = category_pages.tree_from(json.loads(category_pages.TREE_PATH.read_text(encoding="utf-8")))
        most = 0
        for department in (page for page in tree.pages.values() if page.department):
            page = category_view.render_department_hub(department)
            tiles = self._pictures(page, "pw-hs-tile-pic")
            most = max(most, len(tiles))
            with self.subTest(department=department.slug):
                self.assertEqual([tile.count("<img ") for tile in tiles], [2] * len(tiles))
                self.assertEqual([tile.count('loading="lazy"') for tile in tiles], [0 if index < home_store.TILES_AT_ONCE else 2 for index in range(len(tiles))])
                self.assertEqual([tile.count('fetchpriority="high"') for tile in tiles], [1 if index == 0 else 0 for index in range(len(tiles))])
                self.assertEqual(page.count('fetchpriority="high"'), min(1, len(tiles)))
        self.assertGreater(most, 1)

    def test_a_page_of_more_tiles_leaves_the_rest_until_they_are_scrolled_to(self) -> None:
        # The department with the most drawings, on the older address, `/department/...`.
        kinds = home_store.load_departments().kinds
        slug = max(kinds, key=lambda each: sum(bool(kind.drawing) for kind in kinds[each]))
        page = store_pages.render_department_page(slug, facts=None)
        tiles = self._pictures(page, "pw-hs-tile-pic")
        self.assertGreater(len(tiles), home_store.TILES_AT_ONCE)
        self.assertEqual([tile.count('loading="lazy"') for tile in tiles], [0 if index < home_store.TILES_AT_ONCE else 2 for index in range(len(tiles))])
        self.assertEqual(page.count('fetchpriority="high"'), 1)

    def test_the_home_page_asks_for_its_first_banner_s_ground_before_all(self) -> None:
        page = home_store.render_home_store_page(catalogue=None, indexable=True, trends=None, parts=home_store.PARTS_BUILT)
        glows = self._pictures(page, "pw-hs-banner-glow")
        self.assertGreater(len(glows), 1)
        self.assertEqual([glow.count('fetchpriority="high"') for glow in glows], [1] + [0] * (len(glows) - 1))
        self.assertEqual([glow.count('loading="lazy"') for glow in glows], [0] + [1] * (len(glows) - 1))


if __name__ == "__main__":
    unittest.main()
