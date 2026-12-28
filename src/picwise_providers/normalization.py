from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping
from urllib.parse import parse_qs, unquote, urlsplit

from .broken_letters import with_letters_mended
from .contracts import ProviderProduct
from .decision_labels import parse_price_amount
from .product_condition import settled_condition
from .sellers_labels import maker_not_seller

_HTTP_URL_RE = re.compile(r"^https?://[a-z0-9.-]+\.[a-z]{2,}(?:[/?#].*)?$", flags=re.IGNORECASE)

_TITLE_KEYS = ("title", "product_name", "name", "product_title")
_BRAND_KEYS = ("brand", "manufacturer", "merchant_brand", "brand_name")
# `google_product_category` is the category column of a Google-format feed (Awin's
# "Enhanced" feeds; owner, 2026-10-20: PicWise reads Google-format feeds). Last, so an
# Awin-format row reads its category as before.
_CATEGORY_KEYS = (
    "category", "category_name", "product_category", "merchant_category", "google_product_category"
)
_URL_KEYS = ("product_url", "url", "deeplink", "aw_deep_link", "merchant_deep_link", "link")
_IMAGE_KEYS = ("image_url", "image", "aw_image_url", "merchant_image_url", "image_link")
# The shop's usual price: the first of these the row fills. Its sale price is read on its
# own (`sale_price_in_force`).
_PRICE_KEYS = ("price", "current_price", "search_price", "price_text")
# The shop's own sale price (owner, 2026-11-19: «Θα ήθελα να αποφύγουμε τους υπολογισμούς
# τιμής», then «Στην έκπτωση τραβά στην τιμή της έκπτωσης»). Google's format, the feed the
# server reads, gives a product on sale two prices: `price`, the shop's usual one, and
# `sale_price`, its price during the sale, with the sale's dates in
# `sale_price_effective_date` ("start/end", ISO 8601) where the shop gives them. The sale
# price is the shop's, never one PicWise works out.
_SALE_PRICE_KEY = "sale_price"
_SALE_DATES_KEY = "sale_price_effective_date"
# A sale ending within this long leaves the usual price: the catalogue is read once a
# night, and a price must not stand on the site after the shop has ended it.
SALE_MUST_LAST = timedelta(hours=24)
_AVAILABILITY_KEYS = ("availability", "in_stock", "stock_status", "availability_text")
_CURRENCY_KEYS = ("currency", "currency_code")
# A Google-format feed has no currency column: its price carries the currency, "39.99
# GBP" (Google's own form; "GBP 39.99" read too). Only a three-letter code standing
# apart from the amount is taken.
_PRICE_WITH_CODE_RE = re.compile(r"^(?:([A-Z]{3})\s+(\S+)|(\S+)\s+([A-Z]{3}))$")
_MERCHANT_KEYS = (
    "merchant_name",
    "merchant",
    "advertiser_name",
    "advertiser",
    "retailer_name",
    "retailer",
    "store_name",
    "store",
    "seller_name",
    "seller",
    "vendor",
)
_PRODUCT_ID_KEYS = (
    "provider_product_id",
    "product_id",
    "aw_product_id",
    "merchant_product_id",
    "sku",
    "id",
    "item_id",
)


def _first_non_empty(payload: Mapping[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = payload.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return ""


# A picture whose own name says that there is none: Awin's "noimage.gif", which it gives for a product its shop sent
# no picture of, and a shop's "Image-Coming-Soon-Placeholder.png". The live site drew "No image available" on
# them; the owner's rule is that a product with no photo is not shown (2026-11-01: «Όταν το προϊόν δεν φέρνει
# φωτογραφία δεν πρέπει να εμφανίζεται»). On the catalogue of 2026-12-26: 2,434 products of Awin's picture,
# all 1,597 of Natkina and all 814 of MOH among them, and 395 of GamingKit. Read by the name alone: a picture many
# products share is often their range's own.
_NO_PICTURE_RE = re.compile(
    r"^no[\s_-]*(?:image|img|photo|picture|pic)s?(?![a-z])"
    r"|(?:image|img|photo|picture)s?[\s_-]*(?:coming[\s_-]*soon|not[\s_-]*(?:available|found)|unavailable|pending)"
    r"|^(?:(?:image|img|photo|product|default)[\s_-]*)?placeholder(?![a-z])"
    r"|^(?:awaiting|missing|default)[\s_-]*(?:image|img|photo|picture)(?![a-z])"
    r"|^coming[\s_-]*soon",
    flags=re.IGNORECASE,
)


# Every row of the feed is asked, and almost none says so: what an address must hold to be read further.
_MAY_SAY_NONE = (
    "noimage", "no-image", "no_image", "no%20image", "noimg", "no-img", "no_img", "nophoto", "no-photo", "no_photo",
    "nopic", "no-pic", "no_pic", "placeholder", "soon", "available", "found", "pending", "awaiting", "missing", "default",
)


def is_no_picture(address: str) -> bool:
    """Whether a picture's own name says it is of no product ("noimage.gif"). Awin serves a shop's picture through
    its own address, with the shop's in `url`: the name read is the shop's."""
    text = str(address or "").strip()
    if not text:
        return True
    small = text.lower()
    if not any(words in small for words in _MAY_SAY_NONE):
        return False
    try:
        parts = urlsplit(text)
    except ValueError:
        return False
    inner = parse_qs(parts.query).get("url", [""])[0] if "url=" in parts.query else ""
    path = unquote(urlsplit(inner.partition(":")[2] or inner).path if inner else parts.path)
    return bool(_NO_PICTURE_RE.search(path.rstrip("/").rsplit("/", 1)[-1]))


def _picture_of(payload: Mapping[str, Any]) -> str:
    """The product's picture: the first of the feed's columns that is one."""
    for key in _IMAGE_KEYS:
        text = str(payload.get(key) or "").strip()
        if text and not is_no_picture(text):
            return text
    return ""


def _normalize_text(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


# A title its shop cut at a length of its own, in the middle of a code: "39.6 cm (15.6&q" says an inch
# sign, "Black &am" nothing yet. Small letters alone, and an inch sign only after a number: "B&Q" and
# "h&m" are names.
_CUT_INCHES_RE = re.compile(r"(?<=\d)&q(?:uo?)?$")
_CUT_CODE_RE = re.compile(r"(?:&#x?[0-9a-fA-F]{0,5}|\s&(?:am?|nbs?))$")


# How a shop packs it, written at a title's end as one of its choices: "... Bracelet M - 21cm (Most Popular)/No Gift
# Wrapping", "... Bracelet Gift Wrapped (Paper & Bow) +£1.50" (ANCHOR & CREW, each of its 731 products, 2026-12-26). It is no
# part of the product's name.
_WRAPPING_END_RE = re.compile(r"(?:\s*/\s*|\s+)(?:no\s+gift\s+wrap(?:ping|ped)?|gift\s+wrapped\b.*)$", re.IGNORECASE)
_MOST_POPULAR_RE = re.compile(r"\s*\(most popular\)(?=\s*(?:/|$))", re.IGNORECASE)


def readable_title(value: Any) -> str:
    """A title as a buyer reads it: the HTML codes a feed left in it read once ("22&quot;"
    is 22", "&amp;" is &), twice for a text encoded twice, then its spaces made single.
    Some shops' feeds carry their titles encoded (owner, 2026-11-24, «Ναι φτιάξε και τη μικρή
    διόρθωση»: PCHUB.UK 1,564 and GamingKit 1,577 titles of the catalogue read "22&quot;" on
    the card, since the page escapes the title again). A code cut in the middle at the title's end
    is read too: GamingKit's titles end at 70 letters, some with "(15.6&q" (2026-12-26, seen on
    the page of laptops). Without how the shop packs it (`_WRAPPING_END_RE`)."""
    text = _CUT_CODE_RE.sub("", str(value or "").rstrip())
    for _ in range(2):
        read = html.unescape(text)
        if read == text:
            break
        text = read
    text = _normalize_text(_CUT_CODE_RE.sub("", _CUT_INCHES_RE.sub('"', text.rstrip())))
    named = _MOST_POPULAR_RE.sub("", _WRAPPING_END_RE.sub("", text)).rstrip()
    return named if len(named.split()) >= 2 else text


# What a shop writes into a title of its sale, its delivery or its stock: "... Sofa Bed - In Stock / 225CM", "... Dark Oak Effect
# Free Delivery", "TreadmillSPECIAL OFFER", "Clearance - Diamond Ring" (240 titles on 28/12/2026). It is no part of the product's name,
# and on a card it reads as PicWise's own word for the price. "First 5 Orders" and "BF Sale" stay: they say what its price is.
_SALE_WORDS_RE = re.compile(
    r"(?<=\s-\s)in stock\s*/\s*"
    r"|\s+-\s+in stock\s*$"
    r"|^clearance\s+-\s+"
    r"|(?:\s*[|(-]\s*)?\s*(?:black friday (?:offer|deal|sale)|special offer|free (?:uk )?(?:delivery|shipping|postage))\)?\s*$",
    re.IGNORECASE,
)


def without_sale_words(title: str) -> str:
    """The title without its shop's words of a sale, a delivery or a stock."""
    named = _normalize_text(_SALE_WORDS_RE.sub("", title))
    return named if len(named.split()) >= 2 else title


def _split_currency(price_text: str) -> tuple[str, str]:
    """A price and the currency code written with it: "39.99 GBP" is ("39.99", "GBP"); a
    price without one stays as the feed wrote it, with ""."""
    match = _PRICE_WITH_CODE_RE.match(price_text)
    if match is None:
        return price_text, ""
    code_first, amount_after, amount_first, code_after = match.groups()
    if code_first:
        return amount_after, code_first
    return amount_first, code_after


def _sale_moment(text: str) -> datetime | None:
    """One end of a sale's dates as a moment ("2026-11-30T23:59-0800", "...Z", "+01:00"),
    or None when it cannot be read. A moment with no offset is read as UTC."""
    value = str(text or "").strip()
    if not value:
        return None
    if value[-1:] in ("Z", "z"):
        value = value[:-1] + "+00:00"
    value = re.sub(r"(T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?[+-]\d{2})(\d{2})$", r"\1:\2", value)
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


# Why a row's sale price is its price or not (`sale_price_reading`), counted in the
# night's note (owner, 2026-11-19: the first night read no sale price at all).
SALE_USED = "used"
SALE_PRICE_UNREAD = "price_unread"
SALE_NOT_LOWER = "not_lower"
SALE_OTHER_CURRENCY = "other_currency"
SALE_DATES_UNREAD = "dates_unread"
SALE_NOT_BEGUN = "not_begun"
SALE_ENDED = "ended"
SALE_ENDING = "ending_within_24h"


def sale_price_reading(payload: Mapping[str, Any], *, now: datetime | None = None) -> str:
    """Whether the row's sale price is the shop's price now, and if not, why: "" when the
    row gives no sale price, `SALE_USED` when it is the price, else the first reason that
    leaves the usual price (`sale_price_in_force` reads the rule; this only names it)."""
    if not isinstance(payload, Mapping):
        return ""
    sale_text = _normalize_text(payload.get(_SALE_PRICE_KEY))
    if not sale_text:
        return ""
    sale_amount, sale_code = _split_currency(sale_text)
    sale = parse_price_amount(sale_amount)
    if sale is None or sale <= 0:
        return SALE_PRICE_UNREAD
    usual_amount, usual_code = _split_currency(_first_non_empty(payload, _PRICE_KEYS))
    usual = parse_price_amount(usual_amount)
    if usual is not None:
        if sale >= usual:
            return SALE_NOT_LOWER
        if sale_code and usual_code and sale_code.upper() != usual_code.upper():
            return SALE_OTHER_CURRENCY
    dates = _normalize_text(payload.get(_SALE_DATES_KEY))
    if dates:
        ends = [part for part in dates.split("/") if part.strip()]
        if len(ends) != 2:
            return SALE_DATES_UNREAD
        start, end = _sale_moment(ends[0]), _sale_moment(ends[1])
        if start is None or end is None or end <= start:
            return SALE_DATES_UNREAD
        moment = now if now is not None else datetime.now(timezone.utc)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        if moment < start:
            return SALE_NOT_BEGUN
        if moment >= end:
            return SALE_ENDED
        if moment + SALE_MUST_LAST > end:
            return SALE_ENDING
    return SALE_USED


def sale_price_in_force(payload: Mapping[str, Any], *, now: datetime | None = None) -> str:
    """The row's sale price as the feed wrote it ("29.99 GBP") when it is the shop's price
    now, else "" (owner, 2026-11-19: «Στην έκπτωση τραβά στην τιμή της έκπτωσης»).

    The sale price counts only when it is lower than the shop's usual price, in the same
    currency, and live now by its dates (`sale_price_effective_date`), not ending within
    `SALE_MUST_LAST`. Dates that cannot be read leave the usual price: no price is shown
    that the shop may have ended. A row with no usual price PicWise can read takes a sale
    price live by its dates. Nothing here is worked out: the price is the shop's.
    """
    if sale_price_reading(payload, now=now) != SALE_USED:
        return ""
    return _normalize_text(payload.get(_SALE_PRICE_KEY))


def _price_and_currency(payload: Mapping[str, Any]) -> tuple[str, str]:
    """The row's price and currency: the shop's sale price when it is in force
    (`sale_price_in_force`), else its usual price. Without a currency column, a code
    written with the price is split off it, so a Google-format row reads as an Awin row
    does ("39.99", "GBP"); a price without one stays as the feed wrote it. A sale price
    written without a code is in the usual price's currency (the same row's)."""
    usual_text = _first_non_empty(payload, _PRICE_KEYS)
    sale_text = sale_price_in_force(payload)
    currency = _first_non_empty(payload, _CURRENCY_KEYS)
    if currency:
        return sale_text or usual_text, currency
    usual_amount, usual_code = _split_currency(usual_text)
    if not sale_text:
        return usual_amount, usual_code
    sale_amount, sale_code = _split_currency(sale_text)
    return sale_amount, sale_code or usual_code


def derive_stable_provider_product_id(*, product_url: str, title: str, raw: Mapping[str, Any]) -> str:
    explicit = _first_non_empty(raw, _PRODUCT_ID_KEYS)
    if explicit:
        return explicit
    seed = f"{product_url.strip().lower()}|{title.strip().lower()}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
    return f"derived_{digest}"


def extract_merchant_name(raw: Mapping[str, Any]) -> str:
    """Return the selling merchant named by the feed row, or "" when absent.

    A provider key such as "awin" identifies the affiliate network, not the shop.
    An Awin feed carries thousands of merchants, so the merchant must come from
    the row itself. Never substitute a guess: an empty result means the feed did
    not say, and the surface must present that as unknown.
    """
    if not isinstance(raw, Mapping):
        return ""
    # Read in place, not copied: the shop's name is read of every row several times a night, and a
    # row kept light (`eligible_store`) would be read back whole from disk to be copied.
    return _normalize_text(_first_non_empty(raw, _MERCHANT_KEYS))


def is_valid_http_url(value: str) -> bool:
    safe = str(value or "").strip()
    if not safe:
        return False
    return bool(_HTTP_URL_RE.match(safe))


# A shop's further photos of a product (owner, 2026-11-15: the photo grows at a tap, and
# «όποιος στέλνει επιπλέον φωτογραφίες ... εμφανίζουμε έως 4»): Google's format, the feed
# the server reads, lists them in `additional_image_link`, commas between them. (Awin's own
# format's `alternate_image` columns stay left out of the prepared catalogue,
# `prepared_catalogue.LEFT_OUT_COLUMNS`.) At most `MAX_EXTRA_IMAGES` beside the main
# photo, none twice.
_EXTRA_IMAGE_KEYS = ("additional_image_link",)
MAX_EXTRA_IMAGES = 3


def extra_image_urls(raw: Mapping[str, Any] | None, main_url: str = "") -> tuple[str, ...]:
    """The product's further photos the shop sends, at most `MAX_EXTRA_IMAGES`, each a
    web address and none the main photo's."""
    if not isinstance(raw, Mapping):
        return ()
    seen = {str(main_url or "").strip()}
    found: list[str] = []
    for key in _EXTRA_IMAGE_KEYS:
        value = raw.get(key)
        if isinstance(value, (list, tuple)):
            candidates = [str(item) for item in value]
        else:
            candidates = re.split(r",\s*(?=https?://)", str(value or ""))
        for candidate in candidates:
            url = candidate.strip()
            if not url or url in seen or any(char.isspace() for char in url) or not is_valid_http_url(url) or is_no_picture(url):
                continue
            seen.add(url)
            found.append(url)
            if len(found) >= MAX_EXTRA_IMAGES:
                return tuple(found)
    return tuple(found)


# The shop's own picture at its full size. Awin's format gives, beside the copy Awin serves 200 pixels wide
# (`aw_image_url`), the shop's own address of it.
_LARGE_IMAGE_KEY = "merchant_image_url"


def large_image_url(raw: Mapping[str, Any] | None, main_url: str = "") -> str:
    """The picture to show when the photo is opened large, when the card's own is a small copy of it: opened over a
    phone's width, 200 pixels are a blur (the photo's opening: owner, 2026-11-15, «η εικόνα να μεγαλώνει πολύ»). "" when
    the feed gives no other than the card's."""
    if not isinstance(raw, Mapping):
        return ""
    url = str(raw.get(_LARGE_IMAGE_KEY) or "").strip()
    if not url or url == str(main_url or "").strip() or any(char.isspace() for char in url):
        return ""
    # The site is served over https, where a browser loads no picture over http.
    if url[:7].lower() == "http://":
        url = "https://" + url[7:]
    return url if is_valid_http_url(url) and not is_no_picture(url) else ""


def normalize_feed_row_to_provider_product(
    row: Mapping[str, Any],
    *,
    provider_key: str,
) -> ProviderProduct | None:
    if not isinstance(row, Mapping):
        return None

    payload = dict(row)
    title_as_written = _first_non_empty(payload, _TITLE_KEYS)
    product_url = _first_non_empty(payload, _URL_KEYS)
    # An id worked out from the title takes it as the feed wrote it, so that no id moves.
    provider_product_id = derive_stable_provider_product_id(
        product_url=product_url,
        title=title_as_written,
        raw=payload,
    )
    title, brand = readable_title(title_as_written), _first_non_empty(payload, _BRAND_KEYS)
    mended = with_letters_mended(without_sale_words(title))
    maker = maker_not_seller(mended, brand)
    if mended != title or maker != brand:
        from .ai_shelves import AI_KEY_COLUMN, key_of

        # The answers given for it stay under the name and the brand the shop wrote.
        payload[AI_KEY_COLUMN] = key_of(title, brand, payload)
        title, brand = mended, maker
    price_text, currency = _price_and_currency(payload)
    # A description that says "Refurbished Yes" beside a column that says "new" on every row of its shop.
    condition = settled_condition(payload)
    if condition:
        payload["condition"] = condition

    return ProviderProduct(
        provider_key=str(provider_key or "").strip(),
        provider_product_id=provider_product_id,
        title=title,
        brand=brand,
        category_text=_first_non_empty(payload, _CATEGORY_KEYS),
        product_url=product_url,
        image_url=_picture_of(payload),
        price_text=price_text,
        availability_text=_first_non_empty(payload, _AVAILABILITY_KEYS),
        currency=currency,
        raw=payload,
    )
