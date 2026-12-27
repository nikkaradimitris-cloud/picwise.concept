"""A title whose letters a shop's file broke is shown with them mended, and keeps the AI's answers.

Finediam's rings stood on the cards as "Engagement Ring â€” 9K/18K Gold & Platinum" (the look of the searches of 2026-12-27).
Every row is local test data: a fictional brand, `.invalid` URLs.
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

from picwise_providers.ai_shelves import AI_KEY_COLUMN, key_of  # noqa: E402
from picwise_providers.broken_letters import with_letters_mended  # noqa: E402
from picwise_providers.normalization import normalize_feed_row_to_provider_product  # noqa: E402


def _row(title: str) -> dict[str, str]:
    return {
        "title": title, "brand": "Sampleworks", "price": "100.00 GBP", "availability": "in stock",
        "link": "https://fixture.example.invalid/p/1", "image_link": "https://fixture.example.invalid/i/1.jpg",
        "google_product_category": "Apparel & Accessories > Jewelry > Rings",
    }


class BrokenLettersTests(unittest.TestCase):
    def test_letters_read_as_windows_are_read_again(self) -> None:
        for broken, whole in (
            ("Round Diamond Engagement Ring â€” 9K/18K Gold", "Round Diamond Engagement Ring — 9K/18K Gold"),
            ("0.50â€“5.00 Carat Princess Cut", "0.50–5.00 Carat Princess Cut"),
            ("Solitaire Ring with PavÃ© Setting", "Solitaire Ring with Pavé Setting"),
            # Broken three times, written small between.
            ("Double Row PavÃƒÂ£Ã‚Â© Half Eternity Ring", "Double Row Pavé Half Eternity Ring"),
            ("Womenâ€™s Top", "Women’s Top"), ("Aquarium Heater 20Â°C", "Aquarium Heater 20°C"),
            # Broken three times, letters lost on the way.
            ("Bar Earrings | 4 \u00c3\u00c6\u2019\u00e2\u20ac\u00e2\u20ac 2mm | 9K White Gold", "Bar Earrings | 4 × 2mm | 9K White Gold"),
            # Beside a letter that Windows has not.
            ("Starlight Bedsâ„¢ ★ Mattress", "Starlight Beds™ ★ Mattress"),
        ):
            with self.subTest(broken=broken):
                self.assertEqual(with_letters_mended(broken), whole)

    def test_whole_letters_stay(self) -> None:
        for title in (
            "NESCAFÉ® Gold Blend", "Crème Brûlée Set", "Näve Trimes LED downlight, Ø 11.5 cm", "Kärcher K4", "Ålesund Lamp", "SÃO Paulo Tee",
            "Pokémon – 5 Pack", "château blanket", "Wok 30cm", "Τηγάνι 28 εκ.",
        ):
            with self.subTest(title=title):
                self.assertEqual(with_letters_mended(title), title)

    def test_a_product_shows_them_mended_and_keeps_its_answers(self) -> None:
        broken = "Artisan Diamond Engagement Ring â€” 9K/18K Gold"
        asked = key_of(broken, "Sampleworks", _row(broken))
        product = normalize_feed_row_to_provider_product(_row(broken), provider_key="awin")
        self.assertEqual(product.title, "Artisan Diamond Engagement Ring — 9K/18K Gold")
        self.assertEqual(key_of(product.title, product.brand, product.raw), asked)
        whole = normalize_feed_row_to_provider_product(_row("Artisan Diamond Engagement Ring"), provider_key="awin")
        self.assertNotIn(AI_KEY_COLUMN, whole.raw)
        # The same product, whether its shop mends its file or not.
        self.assertEqual(
            normalize_feed_row_to_provider_product(_row(broken), provider_key="awin").provider_product_id, product.provider_product_id
        )


if __name__ == "__main__":
    unittest.main()
