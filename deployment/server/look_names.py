"""A prepared catalogue's products as this version of the code would name them: a tyre whose row says its
size in its description alone is named by it (`awin_adapter._named_by_its_size`). For the read-only looks:
the prepared file holds the names of the code that prepared it."""
from __future__ import annotations

import dataclasses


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
    return products, fields, places
