"""A light named for the way it shines is no downlight: "Uplight/Downlight Wall Light", "Downlight Lantern", "table lamp,
black, downlight" are a wall light, a lantern and a table lamp.

Read on the server's catalogue on 29 December 2026 (look 145): of the 222 answers of "downlight" 20 were so, and three of
the first four cards of "black downlight", the search of a page of the third batch, were outdoor wall lanterns
(`search_selection._NAME_YIELDS_TO`). Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import annotate_product_concepts  # noqa: E402
from picwise_providers import search_selection  # noqa: E402
from picwise_search import resolve_live_search  # noqa: E402
import test_picwise_price_first as price_first  # noqa: E402

CEILING = "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"
WALL = "Home & Garden > Lighting > Lighting Fixtures > Wall Light Fixtures"
LAMPS = "Home & Garden > Lighting > Lamps"

DOWNLIGHTS = {
    "Testmark LED Downlight 8W Dimmable White": (CEILING, 18.08),
    "Fixturon Fire Rated Downlight 5W Black": (CEILING, 12.50),
    "Testmark Tiltable Downlight GU10 Matt Black": (CEILING, 9.99),
}
NAMED_FOR_THEIR_LIGHT = {
    "Fixturon Malmo Uplight/Downlight Wall Light Lantern Black": (WALL, 16.37),
    "Testmark Downlight 4-Panel Lantern with Clear Glass in Black Outdoor Garden Wall": (WALL, 24.00),
    "Fixturon Xava outdoor wall light, downlight, black, GU10": (WALL, 21.00),
    "Testmark Pellini LED rechargeable table lamp, black, downlight, CCT": (LAMPS, 30.00),
    "Fixturon Leto Downlight with PIR sensor in Black Up and Down Light Outdoor": (WALL, 25.00),
    "Testmark Banny LED wall light, brass, width 31 cm, up/downlight": (WALL, 40.00),
    "Fixturon Kronn Wall light, up- and downlight, chrome": (WALL, 35.00),
}


class LightsNamedForTheirLightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        feed = Path(tempfile.mkdtemp()) / "feed.csv"
        with feed.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(price_first._COLUMNS)
            for number, (title, (shelf, price)) in enumerate({**DOWNLIGHTS, **NAMED_FOR_THEIR_LIGHT}.items()):
                writer.writerow([
                    f"d{number}", title, title.split()[0], "", shelf, f"https://fixture.example.invalid/out/d{number}",
                    f"https://fixture.example.invalid/img/d{number}.jpg", f"{price:.2f}", "GBP", "1", "Fixture Store One",
                    price_first.fixture_description(), "local_test_fixture", price_first._ean(500000290000 + number), "",
                ])
        cls.before = os.environ.get("AWIN_FEED_FILE")
        os.environ["AWIN_FEED_FILE"] = str(feed)
        price_first.clear_awin_feed_parse_cache()
        price_first.clear_provider_feed_pipeline_cache()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.before is None:
            os.environ.pop("AWIN_FEED_FILE", None)
        else:
            os.environ["AWIN_FEED_FILE"] = cls.before
        price_first.clear_awin_feed_parse_cache()
        price_first.clear_provider_feed_pipeline_cache()

    def titles(self, query: str) -> set[str]:
        answer = resolve_live_search(query, shown=40)
        return {str(row.get("title")) for row in (*answer.provider_feed_selected_products, *(answer.provider_feed_more_products or ()))}

    def test_each_is_a_light_fitting(self) -> None:
        for title, (shelf, _price) in {**DOWNLIGHTS, **NAMED_FOR_THEIR_LIGHT}.items():
            self.assertIn("lamp", annotate_product_concepts("", shelf, title), title)

    def test_a_downlight_is_one_whose_title_names_no_other_light(self) -> None:
        self.assertEqual(self.titles("downlight"), set(DOWNLIGHTS))
        self.assertEqual(self.titles("downlights"), set(DOWNLIGHTS))
        self.assertEqual(self.titles("black downlight"), {"Fixturon Fire Rated Downlight 5W Black", "Testmark Tiltable Downlight GU10 Matt Black"})

    def test_the_others_stay_what_their_titles_name(self) -> None:
        walls = self.titles("wall light")
        for title in ("Fixturon Malmo Uplight/Downlight Wall Light Lantern Black", "Fixturon Xava outdoor wall light, downlight, black, GU10",
                      "Testmark Banny LED wall light, brass, width 31 cm, up/downlight", "Fixturon Kronn Wall light, up- and downlight, chrome"):
            self.assertIn(title, walls)
        self.assertFalse(walls & set(DOWNLIGHTS))
        self.assertIn("Testmark Pellini LED rechargeable table lamp, black, downlight, CCT", self.titles("table lamp"))

    def test_a_search_that_names_the_other_light_too_lifts_it(self) -> None:
        self.assertIsNone(search_selection._yields_to("downlight", ("downlight", "wall")))
        self.assertIsNone(search_selection._yields_to("downlight", ("up", "downlight")))
        self.assertIsNotNone(search_selection._yields_to("downlight", ("black", "downlight")))
        self.assertIsNone(search_selection._yields_to("wall", ("wall",)))


if __name__ == "__main__":
    unittest.main()
