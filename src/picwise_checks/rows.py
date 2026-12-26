"""A product of the catalogue as the checks know it (`verdicts.Row`), and as the
preparation writes it for the bot (`candidates.json.gz`)."""
from __future__ import annotations

from typing import Any, Mapping

from .page_reader import amount, gtin14
from .verdicts import Row


def _feed_stock(text: str) -> str:
    word = " ".join(str(text or "").lower().replace("_", " ").split())
    if word in ("in stock", "instock", "available", "1", "yes", "true"):
        return "in stock"
    if word in ("out of stock", "outofstock", "sold out", "0", "no", "false"):
        return "sold out"
    return ""


def row_of(product: Any) -> Row:
    """What the checks know of one product of the catalogue (`picwise_providers`)."""
    from picwise_providers.catalogue_cap import shop_of
    from picwise_providers.catalogue_memory import product_key
    from picwise_providers.checks_applied import FEED_PRICE_COLUMN, PRICE_SOURCE_COLUMN, SHOP_SITE
    from picwise_providers.product_identity import MPN_KEYS, valid_gtin
    from picwise_providers.shop_catalogue import own_address, product_address_name

    raw = product.raw if isinstance(product.raw, Mapping) else {}
    # A product that shows its page's price is known by its feed's (rules 5.3.4): the page is read
    # again to be held against what the feed says, not against its own word of the night before.
    price = raw.get(FEED_PRICE_COLUMN) if raw.get(PRICE_SOURCE_COLUMN) == SHOP_SITE else ""
    address = own_address(product.product_url, raw)
    handle, variant = product_address_name(address) if address else ("", "")
    skus = {str(raw.get(name) or "").strip() for name in ("merchant_product_id", "sku", "id")}
    skus.add(str(product.provider_product_id or "").strip())
    return Row(
        key=product_key(product),
        shop=shop_of(product),
        product_id=str(product.provider_product_id or ""),
        address=address,
        title=" ".join(str(product.title or "").split()),
        price=amount(price or product.price_text),
        currency=str(product.currency or "").upper(),
        gtin=gtin14(valid_gtin(raw)),
        mpn=next((" ".join(str(raw.get(name)).split()) for name in MPN_KEYS if str(raw.get(name) or "").strip()), ""),
        skus=frozenset(skus - {""}),
        handle=handle,
        variant=variant,
        photo=" ".join(str(product.image_url or "").split()),
        feed_stock=_feed_stock(product.availability_text),
        advertiser=advertiser_of(raw),
    )


# The columns that give a shop's number at Awin: its advertiser id, in both of Awin's links
# (`picwise_providers.awin_adapter.shop_key`).
ADVERTISER_KEYS = ("advertiser_id", "merchant_id")


def advertiser_of(raw: Mapping[str, Any]) -> str:
    """The shop's number at Awin a feed row gives, "" when it gives none."""
    for name in ADVERTISER_KEYS:
        value = str(raw.get(name) or "").strip()
        if value:
            return value
    return ""


def row_record(row: Row) -> list[Any]:
    """A row as the preparation writes it for the bot (`candidates.json.gz`)."""
    return [row.key, row.shop, row.product_id, row.address, row.title, row.price, row.currency, row.gtin, row.mpn,
            sorted(row.skus), row.handle, row.variant, row.photo, row.feed_stock, row.advertiser]


def row_from_record(values: list[Any]) -> Row:
    """A row as `row_record` wrote it; one written before the shop's number at Awin was kept
    (14 values, until 26/11) reads with none."""
    (key, shop, product_id, address, title, price, currency, gtin, mpn, skus, handle, variant, photo,
     feed_stock) = values[:14]
    advertiser = str(values[14] or "") if len(values) > 14 else ""
    return Row(key=key, shop=shop, product_id=product_id, address=address, title=title, price=price,
               currency=currency, gtin=gtin, mpn=mpn, skus=frozenset(skus), handle=handle, variant=variant,
               photo=photo, feed_stock=feed_stock, advertiser=advertiser)
