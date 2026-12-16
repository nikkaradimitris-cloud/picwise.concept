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

    def test_a_divan_is_a_bed_and_a_spotlight_filed_with_the_beds_a_light(self) -> None:
        # With the shelf naming beds, a "Standard Divan Base" (a base of another product, read so)
        # and a "Wall Spotlight" a shop files there would have been doubtful and a bed (run 49682865955):
        # "divan" and "spotlight" are names now.
        self.assertEqual(
            set(annotate_product_concepts("", BEDS, "Standard Divan Base | Choose your Draws and Headboard - 2ft6 Small")),
            {"bed"},
        )
        self.assertEqual(
            set(annotate_product_concepts("", BEDS, "Firstlight Clifton LED Wall Spotlight 3W with USB Port")), {"lamp"}
        )

    def test_a_bed_ending_in_design_is_a_bed(self) -> None:
        # The self-review of 2026-12-16 (run 49695439202): with the shelf naming beds, "Design" read as
        # another product's noun (it comes in only by Google's "Graphic Design & Illustration Software").
        self.assertEqual(
            set(annotate_product_concepts(
                "", BEDS, "Heathdon Small Double End Lift Ottoman Bed Grey Spacious Storage Bed Design")),
            {"bed"},
        )

    def test_a_bed_side_table_spelled_apart_is_a_bedside_table(self) -> None:
        # The self-review of 2026-12-16: Dream Interiors' "Monte Carlo Aged Gold Bed Side Table" on
        # Google's "Nightstands" read as a bed, the first kind its lead named.
        self.assertEqual(
            set(annotate_product_concepts("", "Furniture > Tables > Nightstands", "Monte Carlo Aged Gold Bed Side Table")),
            {"bedside_table"},
        )
        self.assertEqual(understand_product_query("bed side table").concept_id, "bedside_table")

    def test_a_buyer_asking_for_bed_frames_or_divans_means_beds(self) -> None:
        for query in ("bed frames", "divan", "divan bed"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "bed")
        self.assertEqual(understand_product_query("spotlights").concept_id, "lamp")


if __name__ == "__main__":
    unittest.main()
