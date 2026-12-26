"""A product whose picture says that there is none is not shown (owner, 2026-11-01: «Όταν το προϊόν δεν φέρνει
φωτογραφία δεν πρέπει να εμφανίζεται»; 2026-12-26, 14:45: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει
και είναι σωστό»).

The live site drew "No image available" on "black onyx ring" on 2026-12-26: Awin gives its own `noimage.gif` for a
product its shop sent no picture of, and it loads, so the night's look for photos that are gone never found it. 2,434
products of the catalogue were such, every one of two jewellers', and 395 more a shop's own "coming soon". Pinned here:

- such a picture is no picture: another column's is taken, and with none the product is not shown;
- it is told by the picture's own name, also inside the address Awin serves a shop's pictures through; a picture whose
  name only looks like it is kept.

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

import test_picwise_price_first as price_first  # noqa: E402
from picwise_providers.eligibility import evaluate_provider_product_eligibility  # noqa: E402
from picwise_providers.normalization import (  # noqa: E402
    extra_image_urls,
    is_no_picture,
    normalize_feed_row_to_provider_product,
)

AWINS = "https://images2.example.invalid/noimage.gif"
THROUGH_AWIN = (
    "https://images2.example.invalid/?w=200&h=200&bg=white&trim=5&t=letterbox&url=ssl%3A{}&feedId=1&k=0a1b"
)


class NoPictureTests(unittest.TestCase):
    def test_a_name_that_says_there_is_none(self) -> None:
        for address in (
            "", AWINS,
            "https://shop.example.invalid/uploads/Image-Coming-Soon-Placeholder-1200.png",
            THROUGH_AWIN.format("shop.example.invalid%2Fuploads%2FImage-Coming-Soon-Placeholder-1200.png"),
            "https://shop.example.invalid/no-image-large.png?v=1", "https://shop.example.invalid/no_photo.jpg",
            "https://shop.example.invalid/image-not-available.png", "https://shop.example.invalid/placeholder.png",
            "https://shop.example.invalid/product-placeholder_600x.png",
        ):
            self.assertTrue(is_no_picture(address), address)

    def test_a_picture_is_kept(self) -> None:
        for address in (
            THROUGH_AWIN.format("shop.example.invalid%2Fimages%2Fsofa-grey.jpg"),
            "https://shop.example.invalid/no-7-chair.jpg", "https://shop.example.invalid/silver-place-holder.jpg",
            "https://shop.example.invalid/noimage/red.jpg", "https://shop.example.invalid/image/photo-frame.jpg",
            "https://shop.example.invalid/pictures/coming-home-candle.jpg", "https://shop.example.invalid/no-photoshop-tee.jpg",
            "https://shop.example.invalid/default/kettle.jpg", "https://shop.example.invalid/available-in-red.jpg",
        ):
            self.assertFalse(is_no_picture(address), address)

    def _product(self, **pictures: str):
        row = {
            "aw_product_id": "1", "product_name": "Fixturon Onyx Ring", "aw_deep_link": "https://shop.example.invalid/p/1",
            "merchant_category": "Rings", "search_price": "20.00", "currency": "GBP", "in_stock": "1",
            "merchant_name": "Fixture Jewels", **pictures,
        }
        return normalize_feed_row_to_provider_product(row, provider_key="awin")

    def test_another_columns_picture_is_taken(self) -> None:
        product = self._product(aw_image_url=AWINS, merchant_image_url="https://shop.example.invalid/onyx.jpg")
        self.assertEqual(product.image_url, "https://shop.example.invalid/onyx.jpg")
        # The feed's first picture stays first when it is one.
        product = self._product(aw_image_url="https://a.example.invalid/onyx.jpg", merchant_image_url="https://b.example.invalid/onyx.jpg")
        self.assertEqual(product.image_url, "https://a.example.invalid/onyx.jpg")

    def test_with_none_the_product_is_not_ready_to_be_shown(self) -> None:
        product = self._product(aw_image_url=AWINS, merchant_image_url="")
        self.assertEqual(product.image_url, "")
        judged = evaluate_provider_product_eligibility(product)
        self.assertNotEqual(judged.status, "eligible")
        self.assertIn("missing_image_url", judged.reason_codes)

    def test_nor_is_one_of_the_further_photos(self) -> None:
        raw = {"additional_image_link": f"https://shop.example.invalid/side.jpg, {AWINS}, https://shop.example.invalid/back.jpg"}
        self.assertEqual(extra_image_urls(raw), ("https://shop.example.invalid/side.jpg", "https://shop.example.invalid/back.jpg"))


class OnThePageTests(price_first._PageMixin, unittest.TestCase):
    def test_a_search_shows_only_what_has_a_picture(self) -> None:
        rows = [
            {"pid": f"r{number}", "title": f"Fixturon Glass Kettle {number}", "price": f"{20 + number}.00",
             "ean": price_first._ean(500000097000 + number), **({"image": AWINS} if number % 2 else {})}
            for number in range(1, 7)
        ]
        self._serve(rows)
        page = self._page("kettle")
        self.assertNotIn("noimage", page)
        self.assertEqual([number for number in range(1, 7) if f"Fixturon Glass Kettle {number}<" in page], [2, 4, 6])


if __name__ == "__main__":
    unittest.main()
