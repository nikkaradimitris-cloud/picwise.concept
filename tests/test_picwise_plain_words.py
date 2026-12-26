"""What a page given to Google leaves out of its search's answer (`picwise_search.plain_words`): jokes in coarse words, by the
word or by the shop whose whole range they are; nothing with an innocent name. Where a page asks: `test_picwise_category_pages`."""
from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_search.plain_words import answering_a_page, coarse, for_a_page, not_for_a_page  # noqa: E402


class WordsTests(unittest.TestCase):
    def test_things_with_an_innocent_name_stay(self) -> None:
        for title in ("Cocktail glass set", "Dickies work trousers", "F. Dick butcher knife", "Brass stop cock 15mm", "Ball cock valve",
                      "Prickly pear candle", "Wire stripper", "Paint stripper", "Blue tits nest box", "Nude court heels", "Boob tube top",
                      "Bastard cut file 200mm", "Weed killer", "Shaggy rug", "Shiitake grow kit", "Scunthorpe United scarf",
                      "Unisex hoodie", "Fartlek running watch", "Peacock table lamp", "Essex sofa", "Bass guitar T-shirt"):
            self.assertFalse(coarse(title), title)

    def test_a_coarse_word_written_out_or_with_a_star(self) -> None:
        for title in ("F**k This mug", "Sh*t Happens tee", "Badass mum T-shirt", "Old Fart jumper", "Only Fans Funny T-Shirt",
                      "Bitching & Junkfood bikini", "Once the Fastest Sperm T-Shirt", "Bollocks to Christmas jumper"):
            self.assertTrue(coarse(title), title)

    def test_a_shop_of_jokes_is_on_no_page_whatever_its_title(self) -> None:
        self.assertTrue(not_for_a_page("Christmas Spirit Loading Jumper", " Bad  Shirt Club "))
        self.assertFalse(not_for_a_page("Christmas Spirit Loading Jumper", "Fixture Knitwear"))
        self.assertFalse(not_for_a_page("", ""))


class AskingTests(unittest.TestCase):
    def test_only_the_searches_made_for_a_page(self) -> None:
        self.assertFalse(answering_a_page())
        with for_a_page():
            self.assertTrue(answering_a_page())
            seen: list[bool] = []
            other = threading.Thread(target=lambda: seen.append(answering_a_page()))
            other.start()
            other.join()
            # A visitor's search on another thread at the same moment is not a page's.
            self.assertEqual(seen, [False])
        self.assertFalse(answering_a_page())
        with self.assertRaises(ValueError), for_a_page():
            raise ValueError
        self.assertFalse(answering_a_page())


if __name__ == "__main__":
    unittest.main()
