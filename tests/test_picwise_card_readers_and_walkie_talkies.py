"""Card readers and walkie-talkies are kinds of their own: GamingKit filed them under TVs and phones.

The daily task of 2026-12-17, the quality meter's wrong cards of the 7 days to 16/12: "tv" showed a
"Sonnet SxS PRO X card reader" (GamingKit's line "Televisions"), "ip phone" a pair of kids'
walkie-talkies ("Telephony" lines). The lexicon had no name for either, so the shelf decided. A card
reader's own names are longer than a memory card's ("SD Card Reader" is no SD card); a memory card
with an adapter stays a memory card.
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

from picwise_nlu.concept_understanding import UNCERTAIN_MARKER, annotate_product_concepts  # noqa: E402


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class CardReaderTests(unittest.TestCase):
    def test_a_card_reader_is_a_card_reader_not_a_memory_card(self) -> None:
        self.assertEqual(_kinds("Electronics > Electronics Accessories > Computer Components > Storage Devices > "
                                "Memory Card Readers", "Anker USB-C SD Card Reader"), {"card_reader"})
        self.assertEqual(_kinds("Electronics > Electronics Accessories > Computer Components",
                                "Transcend USB 3.0 Card Reader Black"), {"card_reader"})

    def test_a_card_reader_filed_under_televisions_is_no_television(self) -> None:
        self.assertEqual(_kinds("Electronics > Video > Televisions", "Sonnet SxS PRO X card reader Thunderbolt 3 Black"),
                         {UNCERTAIN_MARKER})

    def test_a_memory_card_stays_a_memory_card(self) -> None:
        self.assertEqual(_kinds("Electronics > Electronics Accessories > Memory > Flash Memory > Memory Cards",
                                "SanDisk 128GB Extreme microSD Card with SD Adapter"), {"memory_card"})


class WalkieTalkieTests(unittest.TestCase):
    def test_a_walkie_talkie_is_its_own_kind(self) -> None:
        self.assertEqual(_kinds("Electronics > Communications > Radio Communications > Two-Way Radios",
                                "Motorola Talkabout T42 Walkie Talkie Twin Pack"), {"walkie_talkie"})

    def test_walkie_talkies_filed_under_phones_are_no_phones(self) -> None:
        kinds = _kinds("Electronics > Communications > Telephony > Corded Phones",
                       "groov-e GVWT10DI Cuties Kids’ Walkie-Talkies Twin Pack. Up to 500m Range")
        self.assertFalse(kinds & {"mobile_phone", "desk_phone", "smartphone"})


if __name__ == "__main__":
    unittest.main()
