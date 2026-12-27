from __future__ import annotations

import re

from .contracts import PROVIDER_ELIGIBILITY_STATUSES, ProviderEligibilityResult, ProviderProduct
from .normalization import derive_stable_provider_product_id, extract_merchant_name, is_valid_http_url

# Shops the owner left out, by the name their rows carry, read as `shop_key` reads it.
# So Divine sells adult products and the site has no rule for them (owner, 2026-10-26:
# «Θα κάνεις το 2 και το 3», the third being "So Divine out"); the Google spec wants
# none on Google's pages. PCHUB.UK's own feed priced most of its products at £3 from
# 2026-12-08 (233 of the 238 the site showed on 10/12: processors, graphics cards,
# motherboards), and its brake held the checks' cuts two nights running (owner,
# 2026-12-10, about 14:25 Athens, to the day's report: «Αφαίρεσε το κατάστημα είναι
# προβληματικό»). GamingKit's feed and its own pages say its prices without VAT, and only its
# basket adds it: two products of two kinds put in a basket on 2026-12-26 cost £33.77 and
# £219.75, their pages said £28.14 and £183.13; the 27 products it and Back to the Office
# both had, by their codes, stood at 0.81 of the other's price in the middle. No price of it is
# one a buyer pays (the general manager's work, owner, 2026-12-26, 14:45 Athens: «φτιάξε ό,τι
# θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»). 8wines sells wine alone, which the
# owner's list of categories closes ("Food, Beverages & Tobacco", off), and its feed files bottles on
# shelves of every kind ("... > Badminton > Shuttlecocks", "... > Flash Memory Cards"), so some stood
# among the pans and the puzzles (2026-12-27). So Divine and PCHUB.UK back only on his word;
# GamingKit once its own pages say the price its basket charges; 8wines if the owner opens drinks.
LEFT_OUT_SHOPS = frozenset({"so divine", "pchub.uk", "gamingkit", "8wines uk"})

# What a title may not say on a site that children use and Google's safe search reads: of the 2,776 T-shirts, jumpers and
# hoodies of one shop of slogans about half are obscene, and "Christmas jumper", "fishing" and "T-shirt" showed them
# (27 December 2026). The words are the coarse ones alone, each as no other product says it: a "bastard" file, a door's
# "knob", a "Pussy Willow" stem, NARS's "Orgasm" and "Sexy" perfumes stay.
_OBSCENE_RE = re.compile(
    r"(?<!\w)(?:f[u*][c*]?k(?:s|ing|er|ers|ed|off)?|f\*+k\w*|motherf\w+|(?:bull)?shit(?:s|ty|ter|show|faced|head)?|c[u*]nts?|cu n ts|wank(?:er|ers|ing)?|"
    r"(?<!moby )dick(?:s|mas|head)?(?! (?:tracy|turpin|whittington|smith))|cocks?(?! ?(?:tail|robin|crow))|tits?mas|(?<!blue )(?<!great )(?<!coal )(?<!tailed )tits|"
    r"puss(?:y|ay|ies)(?![\s-]?(?:willow|cat(?!\w)|foot|bow))|twats?|milfs?|porn ?hub|only ?fans|blow ?jobs?|arseholes?|assholes?|bitch(?:es|y)?|whores?|slut(?:s|ty)?|"
    r"vagine|vag inn|licking pussy|cumin cider|i['\u2019]?m cumin|cum world cup|full of seamen|fastest sperm|flicking (?:the )?bean|finger ?blasting|begg?in['\u2019]? for a peggin\w*|"
    r"master ?baiter|(?:clean|squirting) beaver|camel tow(?:e|ing)|balls deep|check out my balls|empty my sack|size of my sack|sack so big|santa came twice|"
    r"coming in your back door|touch my elf|smells like a foot|for the ho['\u2019]?s|scrum on my face|lick me|well hung|todger|horny(?! goat)|freeballing|"
    r"that['\u2019]?s what she said|jingle (?:my|his) bells|big package for you|dildos?|butt plugs?|cock rings?|masturbat\w*|bdsm)(?!\w)",
    flags=re.IGNORECASE,
)
# A supplement, a tincture or a ring that says it treats an illness: no shop may advertise one so in Britain, nor may a page
# that links to it.
_AN_ILLNESS_RE = re.compile(
    r"(?<!\w)(?:arthritis|rheumati\w+|respiratory disorders?|migraines?|diabet(?:es|ic)|hypertension|cancer|tumou?rs?|asthma|epilepsy|depression|"
    r"alzheimer\w*|impotence|infertility)(?!\w)",
    flags=re.IGNORECASE,
)
_SOLD_FOR_HEALTH_RE = re.compile(r"(?<!\w)(?:vitamins? & supplements|sleeping aids|snoring|magnetic|tincture|supplements?|herbal|homeopath\w*)(?!\w)", flags=re.IGNORECASE)
_TESTS_FOR_IT_RE = re.compile(r"(?<!\w)(?:test(?:s|ing|er)?|monitors?|meters?|kit|strips?|socks|book)(?!\w)", flags=re.IGNORECASE)


def title_not_shown(title: str, category: str) -> bool:
    """Is a product's title obscene, or one that says of a supplement that it treats an illness?"""
    title, category = str(title or ""), str(category or "")
    if _OBSCENE_RE.search(title):
        return True
    return bool(
        "health & beauty" in category.lower()
        and _AN_ILLNESS_RE.search(title)
        and _SOLD_FOR_HEALTH_RE.search(f"{title} {category}")
        and not _TESTS_FOR_IT_RE.search(title)
    )


def shop_key(raw: object) -> str:
    """A row's shop as the left-out list names it: its merchant name, spaces and case
    aside."""
    return " ".join(str(extract_merchant_name(raw) or "").split()).casefold()


def _category_mapping_state(category_text: str) -> tuple[str, tuple[str, ...]]:
    normalized = " ".join(str(category_text or "").split()).strip()
    if not normalized:
        return "pending", ("missing_category_text",)
    return "available", ("category_text_present",)


def evaluate_provider_product_eligibility(product: ProviderProduct) -> ProviderEligibilityResult:
    reason_codes: list[str] = []
    derived_id = derive_stable_provider_product_id(
        product_url=product.product_url,
        title=product.title,
        raw=product.raw,
    )

    if not str(product.provider_key or "").strip():
        reason_codes.append("missing_provider_key")
    if not str(product.title or "").strip():
        reason_codes.append("missing_title")
    if not str(product.product_url or "").strip():
        reason_codes.append("missing_product_url")
    elif not is_valid_http_url(product.product_url):
        reason_codes.append("invalid_product_url")
    if not str(product.provider_product_id or derived_id).strip():
        reason_codes.append("missing_provider_product_id")
    if shop_key(product.raw) in LEFT_OUT_SHOPS:
        reason_codes.append("shop_left_out")
    if title_not_shown(product.title, product.category_text):
        reason_codes.append("title_not_shown")

    category_state, category_reasons = _category_mapping_state(product.category_text)
    reason_codes.extend(category_reasons)

    if not str(product.image_url or "").strip():
        reason_codes.append("missing_image_url")
    if not str(product.price_text or "").strip():
        reason_codes.append("missing_price_text")
    if not str(product.availability_text or "").strip():
        reason_codes.append("missing_availability_text")

    blocking_codes = {
        "missing_provider_key",
        "missing_title",
        "missing_product_url",
        "invalid_product_url",
        "missing_provider_product_id",
        "shop_left_out",
        "title_not_shown",
    }
    if any(code in blocking_codes for code in reason_codes):
        status = "blocked"
    elif category_state == "pending" or any(
        code in reason_codes
        for code in ("missing_image_url", "missing_price_text", "missing_availability_text")
    ):
        status = "needs_review"
    else:
        status = "eligible"

    if status not in PROVIDER_ELIGIBILITY_STATUSES:
        status = "blocked"
        reason_codes.append("invalid_eligibility_resolution")

    return ProviderEligibilityResult(
        product=product,
        status=status,
        reason_codes=tuple(sorted(set(reason_codes))),
        derived_provider_product_id=derived_id,
    )
