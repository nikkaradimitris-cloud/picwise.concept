"""Rugs, mirrors, curtains, blinds and cushions read for what they are, before their lines of the categories' list open (2 January 2027).

Their lines had been closed since 22 November with all the decor, so nobody had looked at how they answer: "blinds" was another word for
curtains, a title of one blind ("Blackout Roller Blind") was no kind at all, and every cushion of a shop of garden cushions stood on Google's
shelf "Chair & Sofa Cushions" as an accessory of the chair.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_nlu.concept_understanding import UNCERTAIN_MARKER, annotate_product_concepts, understand_product_query  # noqa: E402

_DECOR = "Home & Garden > Decor > "
_CUSHIONS, _PILLOWS = _DECOR + "Chair & Sofa Cushions", _DECOR + "Throw Pillows"
_BLINDS, _CURTAINS = (_DECOR + "Window Treatments > " + shelf for shelf in ("Window Blinds & Shades", "Curtains & Drapes"))


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class TitlesTests(unittest.TestCase):
    def test_a_cushion_for_a_chair_is_a_cushion(self) -> None:
        for title in (
            "Garden Bench Cushion 120cm", "Waterproof Garden Chair Seat Pads with Ties Set of 4", "Rattan Garden Furniture Replacement Cushions Set",
            "Replacement Cushion for 2 Seater Rattan Sofa", "Sun Lounger Cushion Pad Navy", "Outdoor Seat Cushion 45 x 45 cm Grey",
        ):
            self.assertEqual(_kinds(_CUSHIONS, title), {"cushion"}, title)
        for title in ("Kids Floor Cushion Animal", "Velvet Cushion 45x45 Mustard", "Feather Filled Throw Pillow 18x18"):
            self.assertEqual(_kinds(_PILLOWS, title), {"cushion"}, title)

    def test_a_cover_is_no_cushion_that_one_looks_for(self) -> None:
        for category, title in (
            (_PILLOWS, "Orleans Red & Grey Cushion Cover 43x43cm"), ("Home & Garden", "Water-Resistant Decorative Scatter Cushion Covers Outdoor Printed"), (_PILLOWS, "Leopard Throw Pillow Cover 18x18"),
            ("Home & Garden", "Garden Decorative Cushion Covers Water Resistant Cushions Cover Printed Pillows"),
        ):
            self.assertEqual(_kinds(category, title), {"cushion", "cushion_cover"}, title)
        self.assertEqual(_kinds(_PILLOWS, "Waterproof Garden Cushion with Removable Cover"), {"cushion"})
        self.assertEqual(understand_product_query("cushion covers").concept_id, "cushion_cover")
        self.assertEqual(understand_product_query("cushions").concept_id, "cushion")

    def test_what_keeps_or_holds_one_is_none(self) -> None:
        for category, title in (
            (_CUSHIONS, "Garden Cushion Storage Bag"), (_CUSHIONS, "Kneeling Pad Garden Foam"), (_CURTAINS, "Curtain Tie Backs Gold"), (_BLINDS, "Blind Chain Connector"),
        ):
            self.assertFalse(_kinds(category, title) & {"cushion", "curtains", "window_blind"}, title)

    def test_a_blind_is_no_curtain(self) -> None:
        for title in (
            "Blackout Roller Blind 120cm Grey", "Day & Night Zebra Roller Blind 60 x 150cm", "Aluminium Venetian Window Blind 90cm Silver", "Perfect Fit Blind White", "Bamboo Roll Up Shade 90cm",
        ):
            self.assertEqual(_kinds(_BLINDS, title), {"window_blind"}, title)
        for title in ("Thermal Blackout Eyelet Curtains Pair 66x54", "Velvet Eyelet Curtains 66x54 Navy", "Voile Panel White 140 x 245"):
            self.assertEqual(_kinds(_CURTAINS, title), {"curtains"}, title)

    def test_what_the_shops_file_with_them_and_is_another_thing(self) -> None:
        # The cheapest cards of "mirror", "curtains", "rug" and "pillow" on the night's catalogue with their lines open.
        lighting, rugs = "Home & Garden > Lighting", _DECOR + "Rugs"
        for category, title, kinds in (
            (lighting, "Müller-Licht Müller Light LED globe E27 9 W 927 half mirror", {"light_bulb"}), (lighting, "Paulmann LED E27 6.5 W G125 ring mirror black", {"light_bulb"}),
            ("Mirrors", "HOMCOM Free Standing Mirror Jewelry Cabinet with LED Lights, Jewellery Organiser", {"jewellery_box"}),
            ("Curtains", "Elba Tie Back Damson", set()), ("Curtains", '3 Pass Black Out Lining 46 x 69" White', set()),
            ("Curtains", "Blackout Curtains with Tie Backs 66x72", {"curtains"}),
            (rugs, "Fleece Antislip Underlay Utility Rug - 60 x 120 cm", {UNCERTAIN_MARKER}), (rugs, "Random Recycled All Wool Picnic Rug - 150x183cm", {UNCERTAIN_MARKER}),
            ("Home & Garden > Linens & Bedding > Bedding > Pillows", "Pillow Mist, Lavender", {UNCERTAIN_MARKER}),
            ("Home & Garden", "Water Resistant Outdoor Scatter Cushions Garden Furniture Decorative Pillows - Black / Pack of 1", {"cushion"}),
            (_PILLOWS, "The Pillow Drop Aspen Needlepoint Cushion", {"cushion"}), ("Home & Garden > Linens & Bedding > Bedding > Pillows", "Duck Feather Pillow Pair", {"pillow", "bedding"}),
            ("", "Mischief Candles Just Want to Stay in Bed with My Dog Candle", {"candle"}),
        ):
            self.assertEqual(_kinds(category, title), kinds, title)

    def test_the_rest_of_the_house_is_as_it_was(self) -> None:
        for category, title, kind in (
            (_DECOR + "Rugs", "Persian Style Hallway Runner 60x230", "rug"), (_DECOR + "Mirrors", "Arched Leaner Full Length Mirror Black 180cm", "mirror"),
            (_DECOR + "Mirrors", "LED Bathroom Mirror Cabinet", "bathroom_cabinet"), (_DECOR + "Mirrors", "Dressing Table with Mirror", "table"),
        ):
            self.assertIn(kind, _kinds(category, title), title)
        self.assertNotIn("mirror", _kinds(_DECOR + "Mirrors", "5 Slot Floating Unit with Mirror"))
        self.assertEqual(_kinds("Hardware > Hardware Fasteners > Rivets", "Blind Rivets 4mm 100 pack") & {"window_blind", "curtains"}, set())


class BeddingTests(unittest.TestCase):
    """What lies on a bed and hangs in a bathroom, by the shelf Google keeps it on."""

    def test_each_by_its_shelf_and_its_name(self) -> None:
        bedding, towels = "Home & Garden > Linens & Bedding > Bedding > ", "Home & Garden > Linens & Bedding > Towels"
        for category, title, kind in (
            (bedding + "Quilts & Comforters", "Duck Feather & Down Duvet 13.5 Tog King Size", "duvet"), (bedding + "Quilts & Comforters", "Kids Coverless Quilt 4 Tog Dinosaur", "duvet"),
            (bedding + "Quilts & Comforters", "Quilted Bedspread Floral 240x260", "bedspread"), (bedding + "Pillows", "Hollowfibre Bounce Back Pillows Pack of 4", "pillow"),
            (bedding + "Bed Sheets", "Egyptian Cotton Fitted Sheet Double White", "bed_linen"), (bedding + "Duvet Covers", "Easy Care Duvet Cover Set King Grey", "bed_linen"),
            (bedding + "Mattress Protectors", "Waterproof Terry Mattress Protector Single", "mattress_protector"),
            (bedding + "Mattress Protectors", "Memory Foam Mattress Topper 5cm Double", "mattress_topper"),
            (bedding + "Blankets", "Teddy Fleece Throw 130 x 180cm Blush", "blanket"), (bedding + "Blankets", "Dreamland Heated Underblanket King", "blanket"),
            (towels, "Bath Towel 500gsm Charcoal", "towels"), (towels + " > Bath Towels & Washcloths", "6 Piece Towel Bale Navy", "towels"),
        ):
            self.assertIn(kind, _kinds(category, title), title)
        self.assertEqual(_kinds(bedding + "Pillows", "Bolster Pillow Cover") & {"pillow", "cushion"}, set())
        self.assertEqual(_kinds(bedding + "Duvet Covers", "Duchess Duvet Set - Cream / Super King"), {"bed_linen", "bedding"})
        self.assertEqual(_kinds("Sporting Goods > Outdoor Recreation > Golf > Golf Towels", "Bushnell Tri-Fold Golf Towel - Black"), {"golf_towel", "towels"})
        self.assertEqual(understand_product_query("golf towels").concept_id, "golf_towel")
        self.assertEqual(tuple(understand_product_query("silk pillowcase").filters), ("silk",))


class SearchesTests(unittest.TestCase):
    def test_blinds_and_curtains_are_asked_apart(self) -> None:
        for query, kind, asked in (
            ("blinds", "window_blind", ()), ("kitchen blind", "window_blind", ("kitchen",)), ("roller blind", "window_blind", ("roller",)),
            ("venetian blinds", "window_blind", ("venetian",)), ("blackout blinds", "window_blind", ("blackout",)), ("curtains", "curtains", ()),
            ("net curtains", "curtains", ("net",)), ("voile curtains", "curtains", ("voile",)), ("shower curtain", "shower_curtain", ()), ("air curtain", "air_curtain", ()),
        ):
            read = understand_product_query(query)
            self.assertEqual((read.concept_id, tuple(read.filters)), (kind, asked), query)

    def test_a_cloth_is_no_curtain(self) -> None:
        # A necklace is made of it: "Silver, Stone and Cotton Voile SKINNY Necklace".
        self.assertIsNone(understand_product_query("cotton voile").concept_id)
        self.assertEqual(understand_product_query("voile panels").concept_id, "curtains")

    def test_a_rivet_and_a_mirror_for_the_blind_spot_are_no_blinds(self) -> None:
        self.assertIsNone(understand_product_query("blind rivets").concept_id)
        self.assertEqual(understand_product_query("blind spot mirror").concept_id, "mirror")


if __name__ == "__main__":
    unittest.main()
