"""The word typed right before a kind's name, read in the whole title (owner, 2026-12-26, 14:45 Athens: «φτιάξε
ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»).

An outside reader's remark on the king size mattresses led to it: "king size firm mattress" answered with 3
products and "firm king size mattress" with 16. Since 16/10 the word before the name was read only beside it, as
in "floor lamp"; and so "gucci perfume" was answered with all 2,431 scents, "PicWise could not match: gucci",
though the shops had 17 of Gucci's, "amd motherboard" with all 253 though 115 were AMD's, "chronograph watch"
with 47 of 233. Of 5,960 searches asked of the server's catalogue 1,301 changed, read one by one. Pinned here:

- the word is looked for anywhere in the product's own title; in its shop's type only beside the name, so that
  no table lamp of a "Floor & Table Lamps" shelf is a floor lamp;
- two orders of the same words answer alike;
- a word that says another thing elsewhere in a title is still read beside the name alone: a "Dark Coffee"
  dining table is no coffee table;
- "non-modular" is not modular, and "Cannon Floor Lamp" is a floor lamp all the same;
- a British king size bed, 150 x 200 cm, is not the European king, 160 x 200 cm: neither found by it nor shown
  on its card; the European is found by its own name;
- "firm" is not "medium firm", an "emerald cut" diamond no emerald, "long sleeves" no long dress.

Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from test_picwise_price_first import _ean  # noqa: E402


def _products(*rows: tuple[str, str]) -> tuple[ProviderProduct, ...]:
    """(title, type) rows, each its own product, cheapest first in the order written; its brand is not said."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"w{number}", title=title, brand="", category_text=kind,
            product_url=f"https://fixture.example.invalid/out/w{number}",
            image_url=f"https://fixture.example.invalid/img/w{number}.jpg", price_text=f"{20 + number}.00",
            availability_text="in stock", currency="GBP",
            raw={"merchant_name": f"Fixture Store {number}", "product_type": kind, "ean": _ean(500000090000 + number)},
        )
        for number, (title, kind) in enumerate(rows, start=1)
    )


def _found(query: str, products: tuple[ProviderProduct, ...]) -> tuple[list[str], tuple[str, ...]]:
    """The titles found, cheapest first, and the words that could not be matched."""
    answer = select_provider_products_for_query(query, products, shown=100)
    found = tuple(answer.selected_products) + tuple(answer.more_products or ())
    return (
        [str(product.title) for product in sorted(found, key=lambda product: float(product.price_text))],
        tuple(answer.unmatched_query_terms),
    )


class WordBeforeTheNameTests(unittest.TestCase):
    def _finds(self, query: str, products: tuple[ProviderProduct, ...], *titles: str) -> None:
        with self.subTest(query):
            self.assertEqual(_found(query, products), (list(titles), ()))

    def test_a_makers_name_the_feed_puts_only_in_the_title(self) -> None:
        scents = _products(
            ("Fixturon Bloom Eau de Parfum 30ml Spray", "Perfume"),
            ("Testmark Rose Eau de Toilette 50ml Spray", "Perfume"),
            ("Fixturon Homme Eau de Toilette 100ml Spray", "Perfume"),
        )
        self._finds("fixturon perfume", scents, scents[0].title, scents[2].title)

    def test_what_a_title_says_far_from_the_name(self) -> None:
        boards = _products(
            ("Fixturon ROG B550-F GAMING AMD B550 Socket AM4 ATX", "Motherboards"),
            ("Testmark H610M Intel H610 LGA 1700 micro ATX", "Motherboards"),
        )
        self._finds("amd motherboard", boards, boards[0].title)
        self._finds("intel motherboard", boards, boards[1].title)
        beds = _products(
            ("Fixturon Side Lift Double Ottoman Bed Grey | Underbed Storage", "Beds"),
            ("Fixturon Metal Double Bed Frame White", "Beds"),
        )
        self._finds("storage bed", beds, beds[0].title)

    def test_a_shared_shelf_gives_no_product_the_other_kind(self) -> None:
        lamps = _products(
            ("Fixturon Arc Floor Lamp 170cm", "Floor & Table Lamps"),
            ("Fixturon Bedside Lamp with Shade", "Floor & Table Lamps"),
            ("Black Cannon Floor Lamp With Hessian Shade", "Lamps"),
        )
        self._finds("floor lamp", lamps, lamps[0].title, lamps[2].title)
        # "Cannon " ends as "non " does; the lamp is black and stands on the floor all the same.
        self._finds("black floor lamp", lamps, lamps[2].title)

    def test_a_word_that_says_another_thing_elsewhere(self) -> None:
        tables = _products(
            ("Fixturon Dark Coffee 3m Dining Table", "Tables"),
            ("Fixturon Oak Coffee Table 90cm", "Tables"),
        )
        self._finds("coffee table", tables, tables[1].title)
        supplies = _products(
            ("Fixturon 550W PC Power Supply 80 Plus Bronze, Non-Modular", "PC Power Supplies"),
            ("Fixturon 750W PC Power Supply 80 Plus Gold, Fully Modular", "PC Power Supplies"),
        )
        self._finds("modular pc power supply", supplies, supplies[1].title)
        self._finds("non modular pc power supply", supplies, supplies[0].title)

    def test_what_follows_a_word_may_make_it_another(self) -> None:
        rings = _products(
            ("Fixturon Emerald Cut Diamond Engagement Ring", "Rings"),
            ("Fixturon Green Emerald Halo Ring", "Rings"),
        )
        self._finds("emerald ring", rings, rings[1].title)
        self._finds("emerald cut ring", rings, rings[0].title)
        dresses = _products(
            ("Fixturon Red Long Sleeve Midi Dress", "Dresses"),
            ("Fixturon Blue Long Dress", "Dresses"),
            ("Fixturon Brown Animal Printed Midi Dress", "Dresses"),
        )
        self._finds("long dress", dresses, dresses[1].title)
        self._finds("long sleeve dress", dresses, dresses[0].title)
        self._finds("animal print dress", dresses, dresses[2].title)


class BedSizeTests(unittest.TestCase):
    MATTRESSES = _products(
        ("Fixturon Bubble Foam Mattress - European King (160cm x 200cm)", "Mattresses"),
        ("Testmark Serenity 2500 Mattress - King / Firm", "Mattresses"),
        ("Fixturon Ortho Foam Mattress, Firm - 5ft King Size (150cm x 200cm)", "Mattresses"),
        ("Fixturon Cool Touch Medium Firm All-foam Mattress - King (150cm by 200cm)", "Mattresses"),
        ("Fixturon Bubble Foam Mattress - Super King (180cm x 200cm)", "Mattresses"),
        ("Fixturon Bubble Foam Mattress - European Double (140cm x 200cm)", "Mattresses"),
        ("Fixturon Bubble Foam Mattress - 4ft6 Double (135cm x 190cm)", "Mattresses"),
        ("Fixturon Bubble Foam Mattress - 4ft Small Double (120cm x 190cm)", "Mattresses"),
    )

    def _finds(self, query: str, *places: int) -> None:
        with self.subTest(query):
            self.assertEqual(_found(query, self.MATTRESSES), ([self.MATTRESSES[place].title for place in places], ()))

    def test_the_order_of_the_words_changes_nothing(self) -> None:
        for query in ("king size firm mattress", "firm king size mattress", "firm king mattress", "king firm mattress"):
            self._finds(query, 1, 2)
        for query in ("king size medium firm mattress", "medium firm king size mattress"):
            self._finds(query, 3)

    def test_a_british_size_is_no_european_one(self) -> None:
        self._finds("king size mattress", 1, 2, 3)
        self._finds("double mattress", 6)
        self._finds("small double mattress", 7)
        self._finds("super king mattress", 4)

    def test_a_european_size_by_its_own_name(self) -> None:
        for query in ("european king size mattress", "eu king size mattress", "euro king mattress"):
            self._finds(query, 0)
        self._finds("european double mattress", 5)

    def test_the_card_shows_the_size_asked_for(self) -> None:
        # One product in two sizes, the European one first and cheaper: the card had shown it, at its price.
        family = tuple(
            ProviderProduct(
                provider_key="awin", provider_product_id=f"f{number}", title=f"Fixturon Bubble Memory Foam Mattress - {size}",
                brand="Fixturon", category_text="Mattresses", product_url=f"https://fixture.example.invalid/out/f{number}",
                image_url="https://fixture.example.invalid/img/f.jpg", price_text=price, availability_text="in stock", currency="GBP",
                raw={"merchant_name": "Fixture Beds", "product_type": "Mattresses", "ean": _ean(500000095000 + number),
                     "parent_product_id": "family-1"},
            )
            for number, (size, price) in enumerate((
                ("European King (160cm x 200cm)", "64.99"), ("5ft King (150cm x 200cm)", "71.99"),
                ("4ft6 Double (135cm x 190cm)", "59.99"), ("3ft Single (90cm x 190cm)", "49.99"),
            ), start=1)
        )
        answer = select_provider_products_for_query("king size mattress", family, shown=100)
        self.assertEqual([product.provider_product_id for product in answer.selected_products], ["f2"])


if __name__ == "__main__":
    unittest.main()
