"""A product's photo is asked for at the size a page shows it (`picwise_surface.photo_sizes`, 27 December 2026).

Every photo is an `.invalid` or a made-up address; none is asked for.
"""
from __future__ import annotations

import re
import sys
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_surface.browser_lists import HEAD_SCRIPT  # noqa: E402
from picwise_surface.photo_sizes import LARGE_WIDTH, at_width, card_photo, photo_attributes, small_photo  # noqa: E402
from picwise_surface.reference import _render_choice_card  # noqa: E402

SHOPIFY = "https://cdn.shopify.com/s/files/1/0000/0001/files/Fixture_Sofa.jpg?v=1700000001"
OF_A_SHOP = "https://shop.invalid/cdn/shop/products/lamp.png?v=17&width=1946"
AWIN = "https://images2.productserve.com/?w=200&h=200&bg=white&trim=5&t=letterbox&url=shop.invalid%2Fa.jpg&k=0000"
ANOTHER = "https://www.shop.invalid/media/drill.jpg"
STENCIL = "https://cdn11.bigcommerce.com/s-0a0a/images/stencil/1280x1280/products/12/34/lamp__56.78.jpg?c=2"
OF_A_PRODUCT = "https://cdn11.bigcommerce.com/s-0a0a/products/12/images/34/ring__56.78.1280.1280.jpg?c=2"


class AtWidthTests(unittest.TestCase):
    def test_shopify_s_server_gives_the_width_asked(self) -> None:
        self.assertEqual(at_width(SHOPIFY, 480), SHOPIFY + "&width=480")
        # A width the shop's own link asked for gives way; what else it says stays.
        self.assertEqual(at_width(OF_A_SHOP, 240), "https://shop.invalid/cdn/shop/products/lamp.png?v=17&width=240")

    def test_bigcommerce_s_server_gives_a_product_s_photo_at_the_size_asked(self) -> None:
        self.assertEqual(at_width(STENCIL, 480), STENCIL.replace("1280x1280", "480x480"))
        self.assertEqual(
            at_width(OF_A_PRODUCT, 480), "https://cdn11.bigcommerce.com/s-0a0a/images/stencil/480x480/products/12/34/ring__56.78.1280.1280.jpg?c=2"
        )

    def test_every_other_address_is_as_it_was(self) -> None:
        for url in (AWIN, ANOTHER, "https://cdn11.bigcommerce.com/s-0a0a/product_images/x/12.jpg", "https://cdn.shopify.com/s/files/a b.jpg", "http://cdn.shopify.com/s/files/a.jpg", "", "not a link", "https://[broken/cdn/shop/a.jpg"):
            with self.subTest(url=url):
                self.assertEqual(at_width(url, 480), url)


class SmallPhotoTests(unittest.TestCase):
    def test_a_recommended_s_photo_has_two_widths_and_says_how_wide_it_is_shown(self) -> None:
        said = unescape(small_photo(SHOPIFY, 120))
        self.assertEqual(said, f'src="{SHOPIFY}&width=400" srcset="{SHOPIFY}&width=240 240w, {SHOPIFY}&width=400 400w" sizes="120px"')

    def test_a_server_that_gives_one_size_keeps_it(self) -> None:
        for url in (AWIN, ANOTHER):
            with self.subTest(url=url):
                self.assertEqual(unescape(small_photo(url, 120)), f'src="{url}"')

    def test_an_address_cannot_leave_its_attribute(self) -> None:
        self.assertNotIn('" onload', small_photo('https://shop.invalid/a.jpg?" onload="x', 120))
        self.assertEqual(small_photo("", 120), 'src=""')


class CardPhotoTests(unittest.TestCase):
    def test_a_photo_on_shopify_s_server_has_the_widths_a_screen_may_need(self) -> None:
        photo = card_photo(SHOPIFY)
        self.assertEqual((photo.src, photo.large, photo.copy), (SHOPIFY + "&width=480", f"{SHOPIFY}&width={LARGE_WIDTH}", ""))
        widths = [int(re.fullmatch(r"\S+width=(\d+) (\d+)w", part).group(2)) for part in photo.srcset.split(", ")]
        self.assertEqual(widths, sorted(widths))
        self.assertLessEqual(widths[0], 96 * 2.7)
        self.assertGreaterEqual(widths[-1], 400 * 2)

    def test_awin_s_small_copy_gives_way_to_the_shop_s_own_there_and_waits(self) -> None:
        photo = card_photo(AWIN, SHOPIFY)
        self.assertEqual((photo.src, photo.copy), (SHOPIFY + "&width=480", AWIN))

    def test_a_light_photo_of_one_size_is_taken_by_a_screen_that_needs_more_than_the_copy(self) -> None:
        own = "https://www.tooled-up.com/artwork/prodzoom/fixture.jpg"
        photo = card_photo(AWIN, own)
        self.assertEqual((photo.src, photo.srcset, photo.large, photo.copy), (AWIN, f"{AWIN} 200w, {own} 1000w", own, AWIN))

    def test_a_photo_of_any_other_server_is_as_it_was(self) -> None:
        photo = card_photo(AWIN, ANOTHER)
        self.assertEqual((photo.src, photo.srcset, photo.large, photo.copy), (AWIN, "", ANOTHER, ""))
        self.assertEqual(photo_attributes(photo), f'src="{AWIN.replace("&", "&amp;")}"')


class CardTests(unittest.TestCase):
    def _card(self, image: str, own: str = "", extras: tuple[str, ...] = (), **kwargs: object) -> str:
        card = {"name": "Fixture sofa", "price": "£400.00", "image": image, "photo_at_full_size": own, "extra_images": list(extras),
                "recommended": False, "description": "", "cta": "View at Fixture Store", "href": "/out/feed?pid=x",
                "choice_id": "x", "shop": "Fixture Store"}
        return _render_choice_card(card, 1, **kwargs)

    def test_the_card_asks_for_a_small_photo_and_opens_a_large_one(self) -> None:
        html = self._card(AWIN, SHOPIFY, (SHOPIFY.replace("Sofa", "Back"), ANOTHER))
        img = re.search(r'<img class="pw-product-image" [^>]*>', html).group(0)
        self.assertIn(' sizes="(max-width:699px) 96px,(max-width:1099px) 46vw,290px"', img)
        self.assertEqual(unescape(re.search(r'data-copy="([^"]*)"', img).group(1)), AWIN)
        self.assertEqual(unescape(re.search(r'data-large="([^"]*)"', html).group(1)), f"{SHOPIFY}&width={LARGE_WIDTH}")
        extras = [unescape(url) for url in re.findall(r'<img class="pw-photo-extra" src="([^"]*)"', html)]
        self.assertEqual(extras, [f"{SHOPIFY.replace('Sofa', 'Back')}&width={LARGE_WIDTH}", ANOTHER])

    def test_a_product_alone_asks_for_a_wider_one(self) -> None:
        self.assertIn('sizes="(max-width:760px) 92vw,400px"', self._card(SHOPIFY, single=True))

    def test_a_card_keeps_awin_s_copy_for_a_photo_that_does_not_come(self) -> None:
        self.assertIn("getAttribute('data-copy')", HEAD_SCRIPT)
        self.assertLess(HEAD_SCRIPT.index("data-copy"), HEAD_SCRIPT.index("a.classList.add('pw-no-photo');},true)"))


if __name__ == "__main__":
    unittest.main()
