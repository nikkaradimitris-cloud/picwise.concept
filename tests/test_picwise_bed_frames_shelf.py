"""Google's "Beds & Bed Frames" names beds: the lexicon lacked "bed frames".

The daily task of 2026-12-16, the lines still unread by the day's code: Google's "Furniture > Beds
& Accessories > Beds & Bed Frames" held 223 of its 729 products a card could show doubtful or of no
kind. The lexicon knew "bed frame" in the singular only, so the shelf named nothing, the title
decided, read strictly, and "Karee Wooden Single Bed Frame Pine Bedroom Home Furniture" named its
bed only in passing. With "bed frames", the shelf names beds and the title agrees.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import annotate_product_concepts, understand_product_query  # noqa: E402

BEDS = "Furniture > Beds & Accessories > Beds & Bed Frames"


class BedFramesTests(unittest.TestCase):
    def test_a_bed_frame_on_googles_beds_shelf_is_a_bed(self) -> None:
        for title in (
            "Karee Wooden Single Bed Frame Pine Bedroom Home Furniture",
            "Kaycie Single Bed Frame Pine Easy Assembly Home Furniture",
            "Oak Bed Frames Double",
        ):
            with self.subTest(title=title):
                self.assertEqual(set(annotate_product_concepts("", BEDS, title)), {"bed"})

    def test_a_buyer_asking_for_bed_frames_means_beds(self) -> None:
        self.assertEqual(understand_product_query("bed frames").concept_id, "bed")


if __name__ == "__main__":
    unittest.main()
