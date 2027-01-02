"""A product's photo at the size a page shows it (27 December 2026).

A card's photo is 96 pixels wide on a phone and some 290 on a computer. Of the 77,943 products of 26 December 2026,
54,000 had theirs on Shopify's image server at the size the shop had left it there, 600 to 5,000 pixels wide: Fila's
weighed 686 KB each, and Google's Lighthouse counted up to 1.4 MB a page that nobody saw. That server gives the same
photo at any width asked, never larger than the shop's own: 8 to 60 KB at 600 pixels. So does BigCommerce's. A page asks
for the widths a screen may need (`srcset`), and the browser takes the one it does.

The other 23,000 cards had Awin's copy, 200 pixels wide, a blur on a computer. Where the shop's own is on such a server
(Dream Interiors, Santoro, Lightsin, Simply LED and others) the card takes it from there; where it is on a server that
gives one size only, but a light one that comes (`_ONE_SIZE`: Tooled Up's), a screen that needs more than the copy takes
it. The copy waits in reserve for a photo that does not come (`data-copy`, read by `browser_lists.HEAD_SCRIPT`), because
a card without its photo is not shown.

Every other server's photos are as they were.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit, urlunsplit

_WIDTHS = (200, 320, 480, 640, 960)
_CARD_WIDTH = 480
LARGE_WIDTH = 1280
# How wide a card's photo is on a screen (`page_styles`): beside its words on a phone, two and then four cards in a row.
_IN_A_ROW = "(max-width:699px) 96px,(max-width:1099px) 46vw,290px"
_ALONE = "(max-width:760px) 92vw,400px"

# Servers that give a photo at one size only, and its width: light, 40 to 75 KB, and given to a page of this site, 24 of
# 24 each, on 26 December 2026.
_ONE_SIZE = {
    "www.tooled-up.com": 1000,
    "image.delti.com": 500,
    "www.doctorblooms.co.uk": 370,
    "www.sportandleisureuk.com": 700,
    "api-uk.aljazeeraperfumes.com": 600,
}
_COPY_WIDTH = 200


def _shopify(parts: SplitResult, width: int) -> str:
    kept = [(name, value) for name, value in parse_qsl(parts.query, keep_blank_values=True) if name not in ("width", "height", "crop")]
    return urlunsplit(parts._replace(query=urlencode([*kept, ("width", str(width))])))


_STENCIL = re.compile(r"/images/stencil/[^/]+/")
_OF_A_PRODUCT = re.compile(r"/products/(\d+)/images/(\d+)/")


def _bigcommerce(parts: SplitResult, width: int) -> str:
    """BigCommerce's own size, "/images/stencil/480x480/products/..."; "" for a photo that is not a product's there."""
    path, found = _STENCIL.subn(f"/images/stencil/{width}x{width}/", parts.path, count=1)
    if not found:
        path, found = _OF_A_PRODUCT.subn(rf"/images/stencil/{width}x{width}/products/\1/\2/", parts.path, count=1)
    return urlunsplit(parts._replace(path=path)) if found else ""


def _parts(url: str) -> SplitResult | None:
    """An address on https, in one piece: a space in it would end it in a `srcset`."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    return parts if parts.scheme == "https" and parts.netloc and not re.search(r"\s", url) else None


def _given_at(url: str, width: int) -> str:
    """The photo at most `width` pixels wide from a server that gives it so, else ""."""
    parts = _parts(url)
    if parts is None:
        return ""
    host = parts.netloc.lower()
    if host == "cdn.shopify.com" or parts.path.startswith("/cdn/shop/"):
        return _shopify(parts, width)
    return _bigcommerce(parts, width) if host.endswith(".bigcommerce.com") else ""


def at_width(url: str, width: int) -> str:
    """The photo at most `width` pixels wide, where its server gives it so; else as it is."""
    url = str(url or "").strip()
    return _given_at(url, width) or url


def small_photo(url: str, shown: int) -> str:
    """The `src` of a photo shown `shown` pixels wide, and the two widths a screen may need: twice as many for most, three
    and a half times for the sharpest phones. One size for all weighed twice what a computer shows (the Recommended of
    /uk/furniture/, 2 January 2027: 124 of its 270 KB). A server that gives one size keeps it."""
    src = f'src="{escape(at_width(url, shown * 10 // 3), quote=True)}"'
    sizes = [(width, _given_at(str(url or "").strip(), width)) for width in (shown * 2, shown * 10 // 3)]
    if not all(given for _width, given in sizes):
        return src
    srcset = ", ".join(f"{given} {width}w" for width, given in sizes)
    return f'{src} srcset="{escape(srcset, quote=True)}" sizes="{shown}px"'


@dataclass(frozen=True)
class CardPhoto:
    """`src` and `srcset`, what the card shows; `large`, what a tap opens ("" when it is what the card shows); `copy`,
    what is shown if it does not come."""

    src: str
    srcset: str = ""
    large: str = ""
    copy: str = ""


def card_photo(url: str, own: str = "") -> CardPhoto:
    """The photo of a card whose feed gives `url`, and `own`, the shop's own, when `url` is a small copy of it."""
    url, own = str(url or "").strip(), str(own or "").strip()
    best = url if _given_at(url, _CARD_WIDTH) else own if _given_at(own, _CARD_WIDTH) else ""
    if best:
        return CardPhoto(
            src=at_width(best, _CARD_WIDTH),
            srcset=", ".join(f"{at_width(best, width)} {width}w" for width in _WIDTHS),
            large=at_width(best, LARGE_WIDTH),
            copy=url if best != url else "",
        )
    parts = _parts(own)
    width = _ONE_SIZE.get(parts.netloc.lower()) if parts is not None and _parts(url) is not None else None
    if width:
        return CardPhoto(src=url, srcset=f"{url} {_COPY_WIDTH}w, {own} {width}w", large=own, copy=url)
    return CardPhoto(src=url, large=own)


def photo_attributes(photo: CardPhoto, *, alone: bool = False) -> str:
    """The photo's `src` and, where its server gives several widths, what the browser needs to choose one."""
    words = f'src="{escape(photo.src, quote=True)}"'
    if photo.srcset:
        words += f' srcset="{escape(photo.srcset, quote=True)}" sizes="{_ALONE if alone else _IN_A_ROW}"'
    return words + (f' data-copy="{escape(photo.copy, quote=True)}"' if photo.copy else "")
