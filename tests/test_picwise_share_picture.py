"""What a link to a page of the site shows where it is shared (`picwise_surface.seo`, 27 December 2026)."""
from __future__ import annotations

import json
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_app.routes import _asset_response  # noqa: E402
from picwise_surface.seo import canonical_url, indexable_head_html  # noqa: E402


def _picture(head: str) -> str:
    address = re.search(r'<meta property="og:image" content="([^"]*)"', head).group(1)
    assert address.startswith(canonical_url("/"))
    return "/" + address.removeprefix(canonical_url("/"))


class SharePictureTests(unittest.TestCase):
    def test_every_department_with_pages_has_its_picture_and_the_site_its_own(self) -> None:
        tree = json.loads((ROOT / "data" / "category_pages.json").read_text(encoding="utf-8"))
        departments = [page["department"] for page in tree["pages"] if page.get("department") and not page.get("under")]
        self.assertGreaterEqual(len(departments), 7)
        # The price check is no department's, and has its own.
        found = {name: _picture(indexable_head_html("/uk/x/", title="x", description="x", department=name)) for name in ["", *departments, "price-check"]}
        self.assertEqual(len(set(found.values())), len(found))
        for name, path in found.items():
            with self.subTest(department=name):
                kind, body = _asset_response(path)
                self.assertEqual(kind, "image/png")
                self.assertEqual(struct.unpack(">II", body[16:24]), (1200, 630))
                # WhatsApp leaves out a heavy one.
                self.assertLess(len(body), 120_000)

    def test_a_page_of_no_department_shows_the_site_s(self) -> None:
        head = indexable_head_html("/privacy", title="Privacy", description="x", department="unknown")
        self.assertTrue(_picture(head).endswith("/share/site.png"))
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', head)
        self.assertIn('<meta property="og:image:width" content="1200">', head)


if __name__ == "__main__":
    unittest.main()
