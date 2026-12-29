"""Whom a shop sells to, where its titles leave it out (28 December 2026).

"Mens polo shirt" listed 13 of 365 polo shirts and "mens shoes" none of Santoro Milan's 590: a shop for men alone never writes "men's"
over its things, and Awin's column for it stands empty in every feed (look 137: of 183 shops one fills it). "Womens coat" showed the
same shop's men's coats, since their titles say nobody.

Each shop here says of itself, on its own pages or in its Awin profile, that it sells to one of the two; read on 28 December 2026.
Santoro Milan alone is here for what it sells, no page of its own that says so having been found: suits, waistcoats, brogues and
belts, 27 of its 1,884 titles saying men and none women. A shop of both that writes "Men's" on the men's things alone, as Red Run
does since it began with them in 2025, is here for the rest. A title that says whom it is for always decides.
"""
from __future__ import annotations

import re

_FOR = {
    # Suits, waistcoats, brogues and belts of House of Cavani and Marc Darcy; and "Men's Polo Shirts", as the other calls its shelves.
    "men": ("Santoro Milan", "Original Penguin"),
    "women": ("Affiliates - Spoiled Brat", "Spoiled Brat", "Needs No Label", "Macian", "Red Run"),
}
_WHOM = {shop.lower(): whom for whom, shops in _FOR.items() for shop in shops}
_SAID = {"men": "men's", "women": "women's"}
# A title that says whom it is for, or that it is for both.
_SAYS_WHOM_RE = re.compile(
    r"(?<!\w)(?:men|mens|men's|gents|male|women|womens|women's|ladies|female|girls?|boys?(?! lie\b)|kids?|juniors?|children|childrens|children's|"
    r"baby(?! (?:blue|pink|tee))|babies|toddlers?|infants?|unisex)(?!\w)",
    flags=re.IGNORECASE,
)


def for_whom(shop: str, title: str) -> str:
    """"men's" or "women's" where the shop sells to them alone and the title says nobody; else ""."""
    whom = _WHOM.get(" ".join(str(shop or "").split()).lower())
    if whom is None or _SAYS_WHOM_RE.search(str(title or "").replace("\u2019", "'")):
        return ""
    return _SAID[whom]
