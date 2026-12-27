"""A type naming a department ("Fitness Equipment", "Lighting") leaves the title to say the kind; Google's "Video Game Software" names video games.

The daily task of 2026-12-15, the look of each kind's own lines read as no kind. Workout For
Less and Sport and Leisure UK type every product "Fitness Equipment"; "equipment" counted as a
noun for a whole kind, so the type was the authority and named none, and their dumbbells, on
Google's "Free Weights" and titled "... Dumbbells 2kg", were doubtful (173 of the 193 products a
card could show on that line). And Google's line "Software > Video Game Software", the video
games' one line, ends in "Software", no kind, so a game titled "Hades (Xbox Series X - Xbox One)"
named none: 85 of the 88 on that line.

Simply LED and Dream Interiors type every light "Lighting" the same way: their "... Flush Ceiling
Light 12W" and "... Small Wall Light" were doubtful (most of the 1,779 of 2,649 on Google's
"Ceiling Light Fixtures").

Pinned here: a type ending in "Equipment" or "Lighting" is no kind label, so the title decides (the aisle
rule as for any title); a type ending in a plural still is one ("Temperature & Humidity
Sensors"); Google's "Video Game Software" names video games, a title naming another product
still deciding against it (a charging stand an accessory). The titles are written in the shops'
shape; the categories are Google's. Since 2026-12-27 a game says its machine too, and one that
does is a game whatever its name holds: a LEGO game was doubtful (`game_words`,
`test_picwise_video_games.py`).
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

from picwise_nlu.concept_understanding import (  # noqa: E402
    ACCESSORY_MARKER,
    UNCERTAIN_MARKER,
    annotate_product_concepts,
    understand_product_query,
)

FREE_WEIGHTS = "Sporting Goods > Exercise & Fitness > Weight Lifting > Free Weights"
GAMES = "Software > Video Game Software"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class DepartmentTypeTests(unittest.TestCase):
    def test_a_fitness_equipment_type_leaves_the_title_to_say_the_kind(self) -> None:
        for category, title, kind in (
            (FREE_WEIGHTS, "Fitness Mad Neoprene Dumbbells 1kg", "dumbbells"),
            ("Sporting Goods > Exercise & Fitness > Medicine Balls", "York Neoprene Hex Dumbbells 2 x 1kg", "dumbbells"),
            ("Sporting Goods > Exercise & Fitness", "Body Sculpture Folding Treadmill", "treadmill"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("Fitness Equipment", category, title), {kind})

    def test_a_lighting_type_leaves_the_title_to_say_the_kind(self) -> None:
        ceiling = "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"
        for category, title, kind in (
            (ceiling, "Spa 164mm Tauri LED Flush Ceiling Light 12W with Opal Glass Tri-Colour", "lamp"),
            ("Home & Garden > Lighting > Lighting Fixtures > Wall Light Fixtures", "Aurelia Small Wall Light", "lamp"),
            ("Home & Garden > Lighting > Light Bulbs", "Philips 9W E27 LED Bulb Warm White", "light_bulb"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("Lighting", category, title), {kind})
        # A downlight named no kind until 2026-12-16; "downlight" is now a name of the light fittings.
        self.assertEqual(_kinds("Lighting", ceiling, "Phoebe LED Downlight 18W Dimmable"), {"lamp"})

    def test_a_type_ending_in_a_plural_is_still_the_authority(self) -> None:
        self.assertEqual(
            _kinds("Temperature & Humidity Sensors", "", "Fixturon Indoor Temperature Monitor"), {UNCERTAIN_MARKER}
        )


class VideoGamesTests(unittest.TestCase):
    def test_a_game_on_googles_video_game_line_is_a_video_game(self) -> None:
        for product_type, title, machines in (
            ("Video Gaming", "Guitar Hero 5 - Game Only (Xbox 360)", set()),
            ("Video Gaming", "Hades (Xbox Series X - Xbox One)", {"xbox_game", "xbox_series_game", "xbox_one_game"}),
            ("", "King's Bounty 2 | Day One Edition (Xbox One)", {"xbox_game", "xbox_one_game"}),
            ("", "A Game That Says No Machine", set()),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds(product_type, GAMES, title), {"video_game", *machines})

    def test_a_title_naming_another_product_still_decides(self) -> None:
        self.assertEqual(_kinds("Video Gaming", GAMES, "LEGO Harry Potter Castle"), {UNCERTAIN_MARKER})
        self.assertEqual(_kinds("", GAMES, "Xbox Series X Controller Charging Stand"), {ACCESSORY_MARKER})

    def test_a_search_for_video_games_reads_them(self) -> None:
        self.assertEqual(understand_product_query("video game").concept_id, "video_game")


if __name__ == "__main__":
    unittest.main()
