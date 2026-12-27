"""A shop's name as a buyer knows it, on its card and the card's button (owner, 2026-11-13,
to the list of what waited in the design: «Τι περιμένεις?»).

Awin gives a shop's name as its affiliate programme is called: the button read "View at
Geepas Partner Program". Only the words that name a programme come off, never a word of the
shop's own name, and nothing is added:

- "Geepas Partner Program" reads "Geepas"; "Watch Enclave Affiliate Programme" "Watch
  Enclave"; "MONÉ UK Affiliate Programme" "MONÉ UK"; "Atenai London Affiliation
  Marketing" "Atenai London";
- "Affiliates - Spoiled Brat" reads "Spoiled Brat";
- "MonsterPiercing -Quality Piercing Jewellery", a strapline after a dash written against
  it, reads "MonsterPiercing";
- "Greenera (UK)" reads "Greenera", "SafeFort (UK)" "SafeFort".

A name these would leave empty is kept as Awin gives it. Of the 75 shops of 12/11 these
were the eight.

Some of Awin's names are not the shop's at all (`_OWN_NAMES`): 4,997 products of 26/12 said
"View at Shopping Ads: Google & Bing", and the button opened Bennimarceau. There the card says
what the shop's own site calls itself, read on its own pages (each shop's asked on 2026-12-26,
from the server: `og:site_name` and the end of its pages' titles, `shop_price_look.py --names`
on `claude/look-shop-prices`).
"""
from __future__ import annotations

import html
import re

_PROGRAMME_PREFIX = re.compile(r"^(?:affiliates?|affiliate\s+program(?:me)?)\s*[-–:]\s*", re.IGNORECASE)
_PROGRAMME_SUFFIX = re.compile(
    r"\s+(?:partner|affiliate|affiliates|affiliation)\s+(?:program|programme|marketing)\s*$",
    re.IGNORECASE,
)
# A strapline after a dash written against it ("MonsterPiercing -Quality ..."); a dash
# with a space on both sides may be part of a name, and is kept.
_STRAPLINE = re.compile(r"\s+-(?=\S).*$")
_COUNTRY_IN_BRACKETS = re.compile(r"\s*\((?:uk|gb)\)\s*$", re.IGNORECASE)


# What a shop's own site calls itself, where Awin's name for its programme is another's, a description or stuffed
# with words to be found by. By Awin's name, in small letters.
_OWN_NAMES = {
    "shopping ads: google & bing": "Bennimarceau",
    "harfi": "Sophelia & Co",
    "spacelift creators": "Dalby UK",
    "tyres uk": "Tyres.net",
    "opulensi perfumes lattafa sapil anfar": "Opulensi",
    "bare kind bamboo socks": "Bare Kind",
    "bluebells flora florist": "Bluebells Flora",
    "boogie bounce fitness rebounders": "Boogie Bounce",
    "happy days factory flowers": "Happy Days Factory",
}

# Shops of one company, which a buyer who compares them should know. By the name as `shop_display_name` writes it, in
# small letters; both read on 2026-12-26.
# - Awin's "Tyres UK" (programme 12715) is Tyres.net, and Delticom's own site names Tyres.net and Tirendo as its own
#   (delti.com/en/company/e-commerce).
# - The National Bed Federation's list of its members names Extreme Comfort, Starlight Beds and The Foam People as
#   brands of The Sleep People (bedadvice.co.uk/nbf-members/the-sleep-people; The Sleep People says the same of itself
#   on OnBuy): one maker of mattresses in Ossett, in four shops of ours.
# - Tooled Up and My Tool Shed answer from one address, 78 Suez Road, Enfield (Tooled Up Limited's at Companies House,
#   05110647; My Tool Shed's on Trustpilot, where buyers call the two sister companies). Read on 2026-12-27.
_COMPANIES = {
    "tyres.net": "Delticom", "tirendo uk": "Delticom", "tirendo": "Delticom",
    "the sleep people": "The Sleep People", "starlight beds": "The Sleep People",
    "the foam people": "The Sleep People", "extreme comfort": "The Sleep People",
    "tooled up": "Tooled Up", "my tool shed": "Tooled Up",
}


def company_of(shown_name: str) -> str:
    """The company a shop belongs to together with another shop of ours, or ""."""
    return _COMPANIES.get(" ".join(str(shown_name or "").split()).casefold(), "")


def shop_display_name(name: str) -> str:
    """The shop's name without the words of its affiliate programme (see above)."""
    original = " ".join(str(name or "").split()).strip()
    own = _OWN_NAMES.get(html.unescape(original).casefold())
    if own:
        return own
    shown = _PROGRAMME_PREFIX.sub("", original)
    shown = _PROGRAMME_SUFFIX.sub("", shown)
    shown = _STRAPLINE.sub("", shown)
    shown = _COUNTRY_IN_BRACKETS.sub("", shown).strip()
    return shown or original
