"""A "+" closing a word is part of it: "4G+", "ADSL2+", "HDR10+", "Tab A9+".

The daily task of 2026-12-24: a title's own lead ends where it starts to list what comes in
the box ("USB-C Headset +USB-C/A Adapter" is a headset), and a "+" ended it wherever it stood
but between two digits ("4+1 Burner Gas BBQ Grill"). So a standard's or a model's name that
ends in "+" ended the lead before the product's own name: "Archer MR600 4G+ Cat6 ... Router"
led only "Archer MR600 4G", which names no kind, and its shelf alone said what it was ("Tab
A9+ 11 inch Android Tablet" on a shelf of phones was a phone). A "+" glued to the word before
it, with a space or the end after it, now closes that word; a "+" before a word ("+BT700"),
spaced, or between two words glued on both sides ("Headset+Adapter") still lists what comes
with the product. The titles are written in the shops' shape with fictional brands; the
categories are Google's.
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

from picwise_nlu.concept_understanding import _title_lead, annotate_product_concepts  # noqa: E402

PHONES = "Electronics > Communications > Telephony > Mobile Phones"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class APlusClosingAWordTests(unittest.TestCase):
    def test_the_lead_reads_past_a_plus_that_closes_a_word(self) -> None:
        for title in (
            "Fixturon Archer MR600 4G+ Cat6 AC1200 Wireless Dual Band Gigabit Router",
            "Fixturon DSL-2750B ADSL2+ Wireless N 300 Modem Router",
            'Fixturon 65" QLED 4K HDR10+ Smart TV',
            "Testline Galaxy Tab A9+ 11 inch Android Tablet",
            "Sampleworks Pro+",
        ):
            with self.subTest(title=title):
                self.assertEqual(_title_lead(title), title)

    def test_a_plus_listing_what_comes_with_the_product_still_ends_it(self) -> None:
        for title, lead in (
            ("Testline Voyager 4310 USB-C Headset +BT700 Adapter", "Testline Voyager 4310 USB-C Headset "),
            ("Fixturon Shampoo + Conditioner Set", "Fixturon Shampoo "),
            ("Fixturon Headset+Adapter Bundle", "Fixturon Headset"),
            ("Fixturon Camera Bag+Strap", "Fixturon Camera Bag"),
        ):
            with self.subTest(title=title):
                self.assertEqual(_title_lead(title), lead)

    def test_between_two_digits_it_is_still_a_spec(self) -> None:
        self.assertEqual(_title_lead("Fixturon 4+1 Burner Gas BBQ Grill"), "Fixturon 4+1 Burner Gas BBQ Grill")
        self.assertEqual(_kinds("", "", "Fixturon 4+1 Burner Gas BBQ Grill"), {"grill"})

    def test_a_tablet_named_past_its_model_is_no_phone_on_a_shelf_of_phones(self) -> None:
        # Its lead named no kind, so the shelf of phones made it a phone; its own name now
        # contradicts the shelf, so it is doubtful, never a phone.
        self.assertNotIn("smartphone", _kinds("", PHONES, "Testline Galaxy Tab A9+ 11 inch Android Tablet"))
        self.assertEqual(_kinds("Tablets", "", "Testline Galaxy Tab A9+ 11 inch Android Tablet"), {"tablet"})

    def test_the_products_named_before_the_plus_keep_their_kinds(self) -> None:
        self.assertEqual(_kinds("Headphones & Headsets", "", "Testline Voyager 4310 USB-C Headset +BT700 Adapter"),
                         {"headphones"})
        self.assertEqual(_kinds("", "Electronics > Video > Televisions", 'Fixturon 65" QLED 4K HDR10+ Smart TV'),
                         {"television"})
        self.assertEqual(_kinds("", "Electronics > Networking > Bridges & Routers > Wireless Routers",
                                "Fixturon Archer MR600 4G+ Cat6 AC1200 Wireless Dual Band Gigabit Router"), {"router"})


if __name__ == "__main__":
    unittest.main()
