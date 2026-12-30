"""A prepared catalogue's products as this version of the code would name them: a tyre whose row says its
size in its description alone is named by it (`awin_adapter._named_by_its_size`). For the read-only looks:
the prepared file holds the names of the code that prepared it."""
from __future__ import annotations

import dataclasses
import re


def as_this_code_names(products, fields):
    """The products and their search fields, the tyres' names and fields as this code makes them, and
    the places changed; as given when the code names none."""
    try:
        from picwise_providers.awin_adapter import _named_by_its_size
        from picwise_providers.search_selection import _product_search_fields
    except ImportError:
        return products, fields, []
    products, fields, places = list(products), list(fields), []
    for place, product in enumerate(products):
        shelf = str(product.category_text or "")
        if "tires" not in shelf.lower() and "tyre" not in str((product.raw or {}).get("product_type") or "").lower():
            continue
        named = _named_by_its_size(product, product.raw or {}, shelf if "tires" in shelf.lower() else "Motor Vehicle Tires")
        if named:
            product = dataclasses.replace(product, title=named)
        products[place] = product
        fields[place] = _product_search_fields(product)
        places.append(place)
    try:
        from picwise_providers.normalization import without_sale_words
        from picwise_providers.sellers_labels import maker_not_seller
    except ImportError:
        return products, fields, places
    # A shop's words of its sale out of the title, and the maker in place of a seller's label (28/12/2026).
    for place, product in enumerate(products):
        title = without_sale_words(product.title)
        brand = maker_not_seller(title, product.brand)
        if title != product.title or brand != product.brand:
            products[place] = product = dataclasses.replace(product, title=title, brand=brand)
            fields[place] = _product_search_fields(product)
            places.append(place)
    # A size in parts of an inch or in feet, and a printer's hyphen, which this code may write otherwise than the one that prepared
    # the file (30/12/2026).
    for place, product in enumerate(products):
        if re.search(r"\d/\d|[½¼¾⅛⅜⅝⅞]|\d[\s-]?(?:ft|foot|feet|cts?|carats?|karats?|k|metres?|meters?|mtrs?)(?![a-z])|\d['’′]|[\u2010\u2011\u2012\u2212\u00ad]", product.title or "", re.IGNORECASE):
            fields[place] = _product_search_fields(product)
    # Whom a shop sells to, where its titles leave it out: a field the prepared file in place may not hold yet (28/12/2026).
    try:
        from picwise_providers.search_selection import extract_merchant_name
        from picwise_providers.shops_for import for_whom
    except ImportError:
        return products, fields, places
    told = 0
    for place, product in enumerate(products):
        whom = for_whom(extract_merchant_name(product.raw), product.title)
        if whom and fields[place].get("for_whom") != whom:
            fields[place] = {**fields[place], "for_whom": whom}
            told += 1
    print(f"{told} products told whom they are for by their shop")
    return products, fields, places


def as_this_code_prepares(products, kinds, non_new):
    """The brands, and the titles' own words, as this code would work them out of these products."""
    from picwise_providers.brand_list import build_brand_list

    new = [(product, held) for product, held, condition in zip(products, kinds, non_new) if not condition]
    new_products, new_kinds = [product for product, _held in new], [held for _product, held in new]
    made = {"brands": build_brand_list(new_products, new_kinds)}
    try:
        from picwise_providers.own_words import own_words
    except ImportError:
        return made
    made["own_words"] = own_words(new_products, new_kinds)
    print(f"{len(made['own_words'])} words of its own titles are read as written: {' '.join(made['own_words'])}")
    return made
