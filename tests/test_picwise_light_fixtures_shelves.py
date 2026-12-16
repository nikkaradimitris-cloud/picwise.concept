"""Google's "Ceiling Light Fixtures" and "Wall Light Fixtures" name lights: the lexicon lacked "light fixtures".

The daily task of 2026-12-16, the lines still unread by the day's code: Google's "Home & Garden >
Lighting > Lighting Fixtures > Ceiling Light Fixtures" held 1,507 of its 2,277 products doubtful,
"Wall Light Fixtures" 312 of 873, "Lighting Fixtures" 124 of 177. The lexicon knew the British
"light fitting" but not the American "light fixture" Google's lines use, so in "Ceiling Light
Fixtures" the lamp's name "ceiling light" was followed by another noun and the shelf named nothing;
the title decided, read strictly, and Simply LED's "Firstlight Sphere 15cm Flush Ceiling Light
Traditional Style with Opal Glass" named its light only in passing. With "light fixtures" and
"lighting fixtures", every light-fixture line of Google's names lamps, and the title agrees.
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

FIXTURES = "Home & Garden > Lighting > Lighting Fixtures"
CEILING = FIXTURES + " > Ceiling Light Fixtures"


class LightFixturesTests(unittest.TestCase):
    def test_googles_light_fixture_lines_name_lamps(self) -> None:
        for category in (
            FIXTURES,
            CEILING,
            FIXTURES + " > Wall Light Fixtures",
            FIXTURES + " > Cabinet Light Fixtures",
            "Home & Garden > Lighting > Track Lighting > Track Lighting Fixtures",
        ):
            with self.subTest(category=category):
                self.assertEqual(set(annotate_product_concepts("", category, "Item 12")), {"lamp"})

    def test_a_ceiling_light_described_after_its_name_is_a_lamp(self) -> None:
        for product_type, title in (
            ("Lighting", "Firstlight Sphere 15cm Flush Ceiling Light Traditional Style with Opal Glass"),
            ("Lighting", "Firstlight Max Ceiling Light Resin Anti-Corrosion in Black Outdoor IP65"),
            ("", "Boho Bamboo Pendant Ceiling Light Handwoven Pinecone Design"),
        ):
            with self.subTest(title=title):
                self.assertEqual(set(annotate_product_concepts(product_type, CEILING, title)), {"lamp"})

    def test_a_shade_on_the_ceiling_lights_shelf_stays_doubtful(self) -> None:
        # The lead names the light only to say what the shade is for.
        self.assertEqual(
            set(annotate_product_concepts("", CEILING, "Rattan Pendant Light Shade Natural")),
            {"__uncertain_kind__"},
        )

    def test_a_search_for_light_fixtures_means_lamps(self) -> None:
        self.assertEqual(understand_product_query("light fixtures").concept_id, "lamp")


if __name__ == "__main__":
    unittest.main()
