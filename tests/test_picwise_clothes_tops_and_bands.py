"""Three gaps the deployed package still left unread, mended by cause (the daily task of 2026-12-22).

The price look's `--unread-lines` on the server's catalogue of 21/12 09:23 UTC, the first prepared
with the package of 21/12: of the 73,923 products a card could show on some kind's own lines of
Google's, 7,059 were read as no kind or doubtful, so no search for their kind showed them.

- MoreThisWay types some t-shirts "Boys' Clothes": "clothes" was no department word, as "clothing"
  is, so the type was the authority and named no kind, and a "WWE William Regal ... Youth T-Shirt"
  on Google's "Shirts & Tops" was doubtful.
- "I'm Not an Elf, I'm Just Short Funny Christmas Jumper - Red / 3XL" on "Shirts & Tops": the
  slogan's comma ended the lead, and the next part's jumper was checked against the shelf, which
  shares no word with "jumper"; "Tops" is a shop's department of clothes, which holds jumpers and
  sweatshirts as it holds shirts. The same shop's jumpers with no comma were jumpers.
- Natkina's "Rainbow Eternity Heart Band" on Google's "Rings", typed "Jewellery > Rings": the lead's
  noun "band" named another product (a watch band, a resistance band), so the ring was doubtful.
  "Eternity band" and "wedding band" are rings' own names.
- ANCHOR & CREW titles its tops "... Organic Cotton Sweatshirt Heather Black/S": a colour right
  after a product's name describes it, as "black" does, but the reader knew "heather", "forest",
  "navy" or "brown" as no colour, so the sweatshirt was named in passing, doubtful.
- Names the lexicon lacked: RED RUN's "Flared Legging: Muse" (only "leggings" was a name); Santoro
  Milan's waistcoats on Google's "Vests", typed "waistcoat" (172 titles, no kind: a gilet is a body
  warmer, not a suit's waistcoat); FILA Tennis's "Marleen Tennis Tank Top" (86 titles, no kind:
  "top" alone names too much, "tank top" and "vest top" one garment).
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
    JUNIOR_MARKER,
    UNCERTAIN_MARKER,
    annotate_product_concepts,
    understand_product_query,
)

TOPS = "Clothing & Accessories > Clothing > Shirts & Tops"
GOOGLE_TOPS = "Apparel & Accessories > Clothing > Shirts & Tops"
RINGS = "Apparel & Accessories > Jewelry > Rings"
CEILING_LIGHTS = "Home & Garden > Lighting > Lighting Fixtures > Ceiling Light Fixtures"


def _kinds(product_type: str, category: str, title: str) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class ClothesIsADepartmentTests(unittest.TestCase):
    def test_a_type_of_who_it_is_for_and_clothes_names_no_kind(self) -> None:
        for product_type in ("Boys' Clothes", "Girls' Clothes", "Baby Clothes", "Clothes"):
            with self.subTest(product_type=product_type):
                self.assertEqual(
                    _kinds(product_type, GOOGLE_TOPS, 'WWE William Regal "Keep Calm" Special Edition Youth T-Shirt'),
                    # A child's by its name, so an answer to who asks for one (27 December 2026).
                    {"t_shirt", JUNIOR_MARKER},
                )

    def test_the_shelf_and_title_then_decide_whatever_the_department(self) -> None:
        # Lightsin UK types some lights "Baby Clothes": the type says where, the shelf and title what.
        self.assertEqual(_kinds("Baby Clothes", CEILING_LIGHTS, "Modern Glass Pendant Light 3 Lights"), {"lamp"})

    def test_a_kind_named_with_clothes_is_still_that_kind(self) -> None:
        self.assertEqual(_kinds("Clothes Airers", "", "3-Tier Indoor Foldable Heated Clothes Airer"), {"clothes_airer"})

    def test_a_type_that_goes_on_past_the_department_still_names_something(self) -> None:
        self.assertEqual(_kinds("Thermal Clothes", GOOGLE_TOPS, "Thermal Neck Warmer"), {UNCERTAIN_MARKER})
        # A base layer since 2026-12-28 ("Everyday words"): the shelf and the title agree.
        self.assertEqual(_kinds("Thermal Clothes", GOOGLE_TOPS, "Thermal Base Layer Top"), {"base_layer"})


class ATopsShelfHoldsJumpersTests(unittest.TestCase):
    def test_a_slogan_jumper_or_sweatshirt_after_a_comma_is_that_kind(self) -> None:
        # A hoodie is a sweatshirt too (its broader kind since 23/12).
        for title, kinds in (
            ("I'm Not an Elf, I'm Just Short Funny Christmas Jumper - Red / 3XL", {"sweater"}),
            ("Sleigh My Name, Funny Christmas Hoodie - Navy / L", {"hoodie", "sweatshirt"}),
            ("Elf Yourself, Christmas Sweatshirt - Red / M", {"sweatshirt"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", TOPS, title), kinds)

    def test_the_same_jumper_with_no_comma_was_one_already(self) -> None:
        self.assertEqual(
            _kinds("", TOPS, "You Should See the Size of My Sack! Funny Christmas Jumper - Navy / L"), {"sweater"}
        )

    def test_a_slogan_tee_stays_a_t_shirt(self) -> None:
        self.assertEqual(_kinds("", TOPS, "You Miss, You Drink Funny Christmas T-Shirt - Charcoal / 3XL"), {"t_shirt"})

    def test_tops_hold_no_kind_of_another_department(self) -> None:
        for title in ("Shine Bright, Silver Necklace - Silver", "Run Fast, Running Shoes - Black / 9"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", TOPS, title), {UNCERTAIN_MARKER})

    def test_a_shelf_listing_no_department_still_says_no(self) -> None:
        self.assertEqual(
            _kinds(
                "",
                "garden & outdoor > garden buildings > garden bridges",
                "Sampleworks 8 ft Wooden Garden Bridge, Waterproof Bike Tent w/ Zipper Door",
            ),
            {UNCERTAIN_MARKER},
        )

    def test_the_shed_of_a_sheds_shelf_is_a_shed_whatever_its_title_adds(self) -> None:
        self.assertEqual(
            _kinds(
                "",
                "garden & outdoor > garden buildings > garden sheds",
                "Sampleworks 8 x 6.5 ft Outdoor Garden Storage Shed, Waterproof Bike Tent w/ Zipper Door",
            ),
            {"garden_shed"},
        )


class BandsAreRingsTests(unittest.TestCase):
    def test_natkinas_eternity_heart_band_is_a_ring(self) -> None:
        for title in (
            "Rainbow Eternity Heart Band - White Silver / Multi / 50",
            "Eternity Heart Band - Yellow Gold Plated Silver / Green / 58",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("Jewellery > Rings", RINGS, title), {"ring"})

    def test_a_wedding_or_eternity_band_is_a_ring_by_its_name(self) -> None:
        self.assertEqual(_kinds("", "", "Platinum Wedding Band 4mm Court Shape"), {"ring"})
        self.assertEqual(_kinds("", "", "18ct Gold Diamond Eternity Band"), {"ring"})
        self.assertEqual(understand_product_query("eternity band").concept_id, "ring")
        self.assertEqual(understand_product_query("wedding bands").concept_id, "ring")

    def test_a_band_named_a_ring_too_is_a_ring(self) -> None:
        # A ring's one-word name right after its other name names the same product.
        self.assertEqual(_kinds("", RINGS, "9ct Gold Plated Wedding Band Ring 4mm"), {"ring"})
        self.assertEqual(_kinds("", "", "9ct Gold Plated Wedding Band Ring 4mm"), {"ring"})

    def test_other_bands_stay_what_they_were(self) -> None:
        self.assertEqual(
            _kinds("", "Apparel & Accessories > Jewelry > Watch Accessories > Watch Bands", "Leather Watch Band 20mm Brown"),
            {ACCESSORY_MARKER},
        )
        self.assertEqual(_kinds("", "", "Fitness Resistance Band"), {"resistance_band"})



class AColourAfterTheNameTests(unittest.TestCase):
    def test_anchor_and_crews_sweatshirts_are_sweatshirts(self) -> None:
        for title in (
            "Octopus Another Good Day Organic Cotton Sweatshirt Heather Black/S",
            "Octopus Another Good Day Organic Cotton Sweatshirt Forest Green/XL",
        ):
            with self.subTest(title=title):
                self.assertEqual(_kinds("Men's Tops", GOOGLE_TOPS, title), {"sweatshirt"})

    def test_a_natural_colour_after_the_name(self) -> None:
        # The daily task of 23/12: four sizes of five were doubtful.
        for size in ("S", "M", "L", "XL", "2XL"):
            with self.subTest(size=size):
                self.assertEqual(
                    _kinds("", GOOGLE_TOPS, f"Palm Tree Slow Sundays Running Club Cotton Blend Hoodie Natural/{size}"),
                    {"hoodie", "sweatshirt"})

    def test_a_plain_colour_after_the_name(self) -> None:
        self.assertEqual(_kinds("", GOOGLE_TOPS, "Classic Hoodie Navy"), {"hoodie", "sweatshirt"})
        self.assertEqual(_kinds("", "", "Leather Sofa Brown 3 Seater"), {"sofa"})

    def test_a_word_that_is_also_a_product_still_names_it_in_passing(self) -> None:
        for title in ("Pizza Oven Stone 30cm", "BBQ Grill Charcoal 5kg", "Truck Bed Tailgate Extender"):
            with self.subTest(title=title):
                self.assertEqual(_kinds("", "", title), {UNCERTAIN_MARKER})



class NamesTheLexiconLackedTests(unittest.TestCase):
    VESTS = "Apparel & Accessories > Clothing > Outerwear > Vests"
    ACTIVEWEAR = "Clothing & Accessories > Clothing > Activewear"

    def test_a_legging_is_leggings(self) -> None:
        self.assertEqual(_kinds("", self.ACTIVEWEAR, "Flared Legging: Muse - XXS / Regular"), {"leggings"})
        self.assertEqual(understand_product_query("legging").concept_id, "leggings")

    def test_a_waistcoat_is_a_kind_of_its_own(self) -> None:
        self.assertEqual(_kinds("waistcoat", self.VESTS, "Marc Darcy Dion Blue tweed Waistcoat."), {"waistcoat"})
        self.assertEqual(_kinds("", self.VESTS, "Padded Gilet Black"), {"gilet"})
        self.assertEqual(understand_product_query("waistcoats").concept_id, "waistcoat")

    def test_a_suit_with_its_waistcoat_stays_a_suit(self) -> None:
        self.assertEqual(
            _kinds("suits", "Apparel & Accessories > Clothing > Suits", "Marc Darcy 3 Piece Suit Jacket Waistcoat Trousers"),
            {"suit"},
        )

    def test_a_tank_top_or_vest_top_is_a_kind_of_its_own(self) -> None:
        # And a top, its broader kind since 2026-12-28.
        self.assertEqual(_kinds("", self.ACTIVEWEAR, "White Marleen Tennis Tank Top - S"), {"tank_top", "top"})
        self.assertEqual(_kinds("", GOOGLE_TOPS, "Ladies Vest Top White Cotton"), {"tank_top", "top"})
        self.assertEqual(understand_product_query("tank tops").concept_id, "tank_top")

    def test_a_tanks_top_is_no_tank_top(self) -> None:
        self.assertEqual(_kinds("", "", "Fish Tank Top Cover 60cm"), {ACCESSORY_MARKER})
        self.assertIsNone(understand_product_query("vest").concept_id)


if __name__ == "__main__":
    unittest.main()
