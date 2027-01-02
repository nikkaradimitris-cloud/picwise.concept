from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
from array import array
from collections.abc import Callable, Iterable, Sequence
from collections import Counter
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from picwise_nlu import normalize_query
from picwise_nlu.game_words import GAMES_KINDS, on_the_toys_shelf, with_both_names
from picwise_nlu.concept_understanding import (
    ACCESSORY_MARKER,
    CAMPING_MARKER,
    CATEGORY_FIELD_SEPARATOR,
    GOLF_MARKER,
    JUNIOR_MARKER,
    PET_MARKER,
    RIDING_MARKER,
    UNCERTAIN_MARKER,
    ConceptReading,
    annotate_product_concepts,
    names_a_tyre,
    normalize_spec_text,
    tyre_size,
    with_tyre_size,
    KindWordReading,
    read_kind_word,
    product_text_names_concept,
    kinds_named_by_word,
    another_name_of,
    is_known_english_word,
    query_allows_context,
    read_condition_request,
    sold_with_another,
    strip_accents_if_needed,
    suggest_product_names,
    title_past_its_brand,
    kinds_worn,
    understand_product_query,
    words_after_product_name,
)
from picwise_nlu.names_of_others import words_in_other_names
from picwise_nlu.product_concepts import broader_concepts, get_product_concepts_by_id, get_qualifiers
from picwise_nlu.product_nouns import names_a_thing
from picwise_nlu.sizes import carats_said, sides_said
from picwise_taxonomy.comparison_rules import comparison_rule

from .answer_only import answer_only
from . import narrower_none
from .ai_shelves import checked_kinds, key_of
from .shop_words import learned_kind
from .shops_for import for_whom
from .brand_list import (
    FIRST_NAMES, GOES_BY_A_FIRST_NAME, OWN_SHARE, SEVERAL_KINDS, BrandAnswer, a_slip_of_any, brand_key, is_a_surname, is_of_a_scent, is_placeholder, mend_letters,
    plain, spoken,
)
from .catalogue_balance import _narrowest_kind
from .contracts import FeedAvailabilityContext, OfferHealth, ProviderProduct
from .normalization import extract_merchant_name, extra_image_urls, large_image_url
from .decision_labels import parse_price_amount
from .product_description import has_sufficient_description
from .product_specs import read_product_specs
from .product_offers import offers_covering
from .product_variants import (
    page_key,
    sizes_apart_key,
    title_words,
    variant_key,
    words_close,
)
from .variant_families import families_of
from .variant_names import (
    TITLES_READ,
    merged_variants,
    names_a_colour,
    shop_option_values,
    variant_label,
    variant_values,
)
from .product_identity import same_product_key
from .own_names import CARRIED, NO_LEATHER, NOT_OF_IT, OF_LEATHER, TONES_OF_A_COLOUR, own_names, own_names_of_two
from .title_colours import COLOURS, first_colours, maker_with_a_colour, without_the_colours_it_comes_in
from .product_condition import (
    non_new_condition,
    product_text_for_condition,
    stated_condition,
)
from .offer_health import (
    build_feed_availability_context,
    evaluate_product_eligibility,
    evaluate_recommendation_confidence,
)

_TITLE_WEIGHT = 100
_PRODUCT_TYPE_WEIGHT = 55
_CATEGORY_WEIGHT = 40
_BRAND_WEIGHT = 35
_KEYWORD_WEIGHT = 20
_DESCRIPTION_WEIGHT = 5
_PHRASE_IN_TITLE_BONUS = 150
_ALL_TOKENS_IN_TITLE_BONUS = 80
_PRODUCT_TYPE_IN_TITLE_BONUS = 60
_COMPLETE_PRODUCT_BONUS = 25
_NOT_ACCESSORY_BONUS = 40
_ACCESSORY_PENALTY = 220
_STRONG_MATCH_MIN_SCORE = 280
_PRODUCT_TYPE_ALIGN_BONUS = 130
_PRODUCT_TYPE_CONFLICT_PENALTY = 320
_DESCRIPTION_MAX_LEN = 500
_MIN_TOKEN_LEN = 2

_ACCESSORY_TERMS = frozenset(
    {
        "accessories",
        "accessory",
        "bag",
        "bags",
        "filter",
        "filters",
        "cloth",
        "mop",
        "replacement",
        "spare",
        "parts",
        "kit",
        "tool kit",
        "nozzle",
        "filament",
        "adapter",
        "docking station",
        "lens",
        "cable",
        "battery",
        "sensor",
        "cover",
        "case",
        "stand",
        "bracket",
        "brush",
        "brushes",
        "mount",
    }
)
_ACCESSORY_FOR_PRODUCT_PENALTY = 260
_ACCESSORY_PACK_PREFIX_RE = re.compile(r"^\d+\s*(?:pcs|pc|pack|pieces?)\b", flags=re.IGNORECASE)

_DEDUPE_PUNCT_RE = re.compile(r"[^\w\s]+", flags=re.UNICODE)

_WEAK_PRODUCT_TYPE_VALUES = frozenset(
    {
        "not categorized",
        "uncategorized",
        "other",
        "general",
        "misc",
        "miscellaneous",
    }
)

_GENERIC_CATEGORY_VALUES = frozenset(
    {
        "computers",
        "computer",
        "electronics",
        "electronic",
        "general",
        "other",
        "misc",
        "miscellaneous",
        "default",
        "uncategorized",
        "not categorized",
    }
)

_QUERY_INTENT_ALLOWED_PRODUCT_TYPES: dict[str, tuple[str, ...]] = {
    "laptop": ("laptops",),
    "mouse": ("mice",),
    "monitor": ("computer monitors",),
    "headphones": ("headphones & headsets",),
    "headset": ("headphones & headsets",),
    "webcam": ("webcams",),
    "webcams": ("webcams",),
    "keyboard": ("keyboards",),
    "keyboards": ("keyboards",),
    "printer": (
        "multifunction printers",
        "laser printers",
        "inkjet printers",
        "label printers",
        "large format printers",
        "photo printers",
        "dot matrix printers",
        "plastic card printers",
        "3d printers",
    ),
    "printers": (
        "multifunction printers",
        "laser printers",
        "inkjet printers",
        "label printers",
        "large format printers",
        "photo printers",
        "dot matrix printers",
        "plastic card printers",
        "3d printers",
    ),
    "toner": ("toner cartridges",),
    "hub": ("hubs", "usb hubs", "docking stations"),
    "docking": ("laptop docks & port replicators",),
}

_QUERY_PHRASE_ALLOWED_PRODUCT_TYPES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("docking station", ("laptop docks & port replicators",)),
    ("ink cartridge", ("ink cartridges",)),
    ("toner cartridge", ("toner cartridges",)),
    ("hp toner", ("toner cartridges",)),
    ("computer monitor", ("computer monitors",)),
    ("wireless keyboard", ("keyboards",)),
    ("27 inch monitor", ("computer monitors",)),
    ("office chair", ("office & computer chairs",)),
)


# Grammatical connectives carry no product signal. They are dropped from the required
# token set so a phrase like "power bank for iphone" is not held to the word "for".
_CONNECTIVE_TOKENS = frozenset(
    {
        "a",
        "an",
        "and",
        "as",
        "at",
        "by",
        "for",
        "from",
        "in",
        "into",
        "my",
        "of",
        "on",
        "or",
        "per",
        "the",
        "to",
        "with",
        "without",
        "gia",
        "kai",
        "me",
        "se",
    }
)


# Of a reading's own words, "without" is kept: what follows it is what the thing is not to have (`_NOT_SO`).
_SAYS_NOTHING = _CONNECTIVE_TOKENS - {"without"}
# Where what stands at home anyway stands: "home lights" are lights, where a "home shirt" is a club's.
_OF_A_HOUSE = frozenset(
    {
        "home_appliances_laundry_climate", "kitchen_cooking_household", "furniture_living_storage_smart_home", "computers_office_peripherals",
        "audio_video_gaming_cameras",
    }
)


def _wishes(reading: ConceptReading, concept_id: str) -> tuple[str, ...]:
    """What a search for a kind asks of it, without the words that say nothing. "Home" alone says nothing of what stands at home anyway; beside
    another wish it is kept, for it may be of a name ("google home smart speaker", "home sweet home doormat")."""
    wishes = tuple(term for term in reading.filters if term not in _SAYS_NOTHING)
    if wishes != ("home",) or concept_id in GAMES_KINDS:
        return wishes
    kind = get_product_concepts_by_id().get(concept_id)
    return () if kind is not None and kind.mega_category_id in _OF_A_HOUSE else wishes


_MAX_RELAXABLE_TOKENS = 8


@dataclass(frozen=True)
class QueryTokenPlan:
    """The most specific reading of a query that this inventory can actually answer.

    A buyer's words are not all filters. "power bank for iphone" names a product and a
    need; "comfortable office chair" names a product and a preference. Requiring every
    word returned nothing whenever one of them did not appear in the feed text, so the
    buyer who described their need got less than the one who typed a bare noun. That
    inverts the promise the concept makes.

    Requiring none of them is equally wrong: "power bank" would then be answerable by a
    power drill. So the plan searches for the LARGEST set of the buyer's words that at
    least `max_products` products all satisfy, and reports the rest as words PicWise
    could not act on. The inventory decides which words are filters, not a hand-written
    list of qualifiers.

    Consequences worth knowing:

    - With enough matching stock nothing is dropped: four 20000mAh power banks means
      "20000mah" stays a filter.
    - Where stock cannot satisfy every word, the buyer gets the four closest choices
      plus an explicit note about the part that could not be matched, instead of a blank
      page.
    - `unmatched` is never silently discarded; the surface states it.
    """

    required: tuple[str, ...]
    unmatchable: tuple[str, ...]
    connectives: tuple[str, ...]
    ambiguous_product_families: tuple[str, ...] = field(default_factory=tuple)


def _query_token_candidates(tokens: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(token for token in tokens if token not in _CONNECTIVE_TOKENS)


def resolve_query_token_plan(
    tokens: tuple[str, ...],
    products: tuple[ProviderProduct, ...],
    *,
    max_products: int = 4,
    product_fields: tuple[dict[str, str], ...] | None = None,
) -> QueryTokenPlan:
    """Pick the largest subset of the query's words that `max_products` products satisfy.

    `product_fields` lets the caller hand over field text it has already built. Deriving
    it again here would double the per-query string work over the whole feed, which the
    PROJECT_RULES section 9 render budget cannot absorb on a real feed.
    """
    connectives = tuple(token for token in tokens if token in _CONNECTIVE_TOKENS)
    candidates = _query_token_candidates(tokens)
    if not candidates:
        return QueryTokenPlan(required=tuple(), unmatchable=tuple(), connectives=connectives)

    # Words past the cap stay required: the subset search is exponential in the number
    # of relaxable words, and queries this long are not the case worth relaxing for.
    relaxable = candidates[:_MAX_RELAXABLE_TOKENS]
    always_required = candidates[_MAX_RELAXABLE_TOKENS:]

    # One pass over the inventory: which of the relaxable words does each product match?
    # Support is counted in distinct products, not offers: four merchants selling one
    # phone are one product, and must not let a reading look like it fills four choices.
    support: dict[int, set[str]] = {}
    families: dict[int, set[str]] = {}
    field_rows = product_fields or tuple(
        _product_search_fields(product) for product in products
    )
    support_by_family: dict[tuple[int, str], set[str]] = {}
    for row_index, fields in enumerate(field_rows):
        # One joined text per product: this pass only asks whether a word appears at
        # all, so checking six fields separately multiplies the work over the feed for
        # no extra information.
        haystack = " ".join(value for value in fields.values() if value)
        mask = 0
        for index, token in enumerate(relaxable):
            if token and token in haystack:
                mask |= 1 << index
        if always_required and not all(
            token in haystack for token in always_required
        ):
            continue
        if not mask:
            # A product carrying none of the relaxable words supports no reading; every
            # count below asks about a non-empty subset of them.
            continue
        identity = (
            _product_identity_key(products[row_index]) if row_index < len(products) else ""
        ) or f"row:{row_index}"
        support.setdefault(mask, set()).add(identity)
        family = fields["product_type"] or fields["category"] or ""
        if family:
            families.setdefault(mask, set()).add(family)
        support_by_family.setdefault((mask, family), set()).add(identity)

    safe_max = max(1, int(max_products))

    def _distinct_up_to(groups: list[set[str]], limit: int) -> int:
        # Only thresholds are ever asked ("at least four?", "any?"), so stop counting
        # once the answer is known instead of building the union over a whole feed.
        seen: set[str] = set()
        for group in groups:
            for identity in group:
                seen.add(identity)
                if len(seen) >= limit:
                    return len(seen)
        return len(seen)

    def satisfying(subset_mask: int, limit: int = safe_max) -> int:
        return _distinct_up_to(
            [ids for mask, ids in support.items() if mask & subset_mask == subset_mask],
            limit,
        )

    def families_for(subset_mask: int) -> set[str]:
        return {
            family
            for mask, names in families.items()
            if mask & subset_mask == subset_mask
            for family in names
        }

    def satisfying_within(subset_mask: int, allowed_families: set[str]) -> int:
        return _distinct_up_to(
            [
                ids
                for (mask, family), ids in support_by_family.items()
                if mask & subset_mask == subset_mask and family in allowed_families
            ],
            safe_max,
        )

    full_mask = (1 << len(relaxable)) - 1

    def plan_for(mask: int, *, ambiguous: tuple[str, ...] = tuple()) -> QueryTokenPlan:
        return QueryTokenPlan(
            required=tuple(
                token for index, token in enumerate(relaxable) if mask & (1 << index)
            )
            + always_required,
            unmatchable=tuple(
                token for index, token in enumerate(relaxable) if not mask & (1 << index)
            ),
            connectives=connectives,
            ambiguous_product_families=ambiguous,
        )

    if satisfying(full_mask) >= safe_max:
        return plan_for(full_mask)

    # The fullest reading, even when it matches too few products, names the product
    # family the buyer asked about. "laptop bag" matches one bag: relaxing to "laptop"
    # would answer with laptops, which is not what was asked. So when the full reading
    # matches anything at all, relaxation may only add more of that same family.
    anchor_families = families_for(full_mask) if satisfying(full_mask, 1) > 0 else set()

    def support_for(subset_mask: int) -> int:
        if anchor_families:
            return satisfying_within(subset_mask, anchor_families)
        return satisfying(subset_mask)

    # Relax to the most specific reading the inventory can answer with a full set.
    best_size = 0
    best_masks: list[int] = []
    for subset_mask in range(full_mask, 0, -1):
        if subset_mask & full_mask != subset_mask:
            continue
        if support_for(subset_mask) < safe_max:
            continue
        size = bin(subset_mask).count("1")
        if size > best_size:
            best_size, best_masks = size, [subset_mask]
        elif size == best_size:
            best_masks.append(subset_mask)
    if not best_masks:
        return plan_for(full_mask)

    if len(best_masks) > 1:
        # Equally specific readings. If they point at different product families the
        # query is genuinely ambiguous after relaxation -- answering it would mean
        # guessing which product the buyer meant, and showing car batteries to someone
        # who asked about a smartphone is worse than showing nothing. Report the
        # ambiguity instead of picking one.
        families = [families_for(mask) for mask in best_masks]
        shared = set.intersection(*families) if families else set()
        if not shared:
            ambiguous = tuple(
                sorted({name for family in families for name in family})
            )[:8]
            return plan_for(full_mask, ambiguous=ambiguous)

    best_masks.sort(key=lambda mask: (-support_for(mask), mask))
    return plan_for(best_masks[0])


@dataclass(frozen=True)
class ProviderProductSelectionResult:
    status: str
    matched_count: int = 0
    strong_matched_count: int = 0
    selected_products: tuple[ProviderProduct, ...] = field(default_factory=tuple)
    reason_codes: tuple[str, ...] = field(default_factory=tuple)
    unmatched_query_terms: tuple[str, ...] = field(default_factory=tuple)
    ambiguous_product_families: tuple[str, ...] = field(default_factory=tuple)
    # The kinds of the products an ambiguous word is in, the largest first, where its families are other words' ("midnight bloom").
    ambiguous_kinds: tuple[str, ...] = field(default_factory=tuple)
    required_query_terms: tuple[str, ...] = field(default_factory=tuple)
    # Set when the product the buyer means was understood as a concept. Every selected
    # product is then an instance of that concept, whatever words the feed uses for it.
    understood_concept: str = ""
    # What the buyer asked for, restated in the feed's words: "πλυντηριο 8 κιλα" is
    # "washing machine 8kg". Recommendation scoring reads this, not the raw query.
    effective_query: str = ""
    # The filters (specs, preferences, brands) the selection required every product to
    # carry. Unlike `required_query_terms` it excludes the product name itself, which
    # concept membership already guarantees.
    required_filter_terms: tuple[str, ...] = field(default_factory=tuple)
    # Filters some but not all of the selected products carry, as (buyer's words,
    # how many of the selected carry it). Stated as "2 of 4" rather than "not matched".
    partially_matched_terms: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    # The buyer's own words asking for a non-new item, when they asked. Empty means
    # they did not, and then nothing the feed calls non-new was a candidate at all.
    condition_request: tuple[str, ...] = field(default_factory=tuple)
    # A second four, for the kinds of product where there is no "best" and the buyer
    # is choosing by taste or by fit. Owner instruction (2026-10-12): those get a "see
    # more" button. Empty for every other kind, and empty when the feed has no second
    # four to give -- the button is only offered when there is something behind it.
    more_products: tuple[ProviderProduct, ...] = field(default_factory=tuple)
    # The feed availability context the selection judged card eligibility against. The
    # exported card fields and the recommendation must read the same one.
    feed_availability_context: FeedAvailabilityContext | None = None
    # Price first (owner, 2026-10-15 and 2026-10-16). When set, `selected_products` is
    # the first page (the Recommended, then the cheapest) and `more_products` the
    # products "More" has opened after it, in the order shown; `total_count` is how
    # many products the whole answer holds, for the counter "4 of 45".
    price_first: bool = False
    total_count: int = 0
    # The Recommended, chosen over the whole answer, or "" when there is none.
    recommended_product_id: str = ""
    # Why there is a Recommended or not: "recommended", "no_product_code" (no product
    # of the answer carries an EAN/GTIN), "too_few_products" (no middle to take) or
    # "price_chosen" (a price chosen on the price bar: none, owner, 2026-11-12).
    recommendation_status: str = ""
    # First-page products that are the cheap end of the answer: priced at or below the
    # Recommended or, when there is none, at or below the middle price.
    cheapest_product_ids: tuple[str, ...] = field(default_factory=tuple)
    # (product id, shops) for shown products sold by more than one shop: the card
    # says "Sold by N shops" ("Lowest price of N shops" until 2026-12-06).
    shop_counts: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    # (product id, place in the whole answer by price) for shown products: 1 is the
    # cheapest, and products at one price share a place.
    price_ranks: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    # (product id, ((kind, values), ...)) for shown products whose shop lists them in
    # variants: the card names them ("Colours at the shop: Black, White"; owner,
    # 2026-11-19, `variant_names.variant_values`).
    variant_lists: tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...] = field(default_factory=tuple)
    # (product id, ((variant, price, shop), ...)) for shown products with a variant
    # another shop sells cheaper (owner's rule 3): "Green is £18.00 at Shop A".
    variant_marks: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...] = field(default_factory=tuple)
    # The products the AI layer reads for this answer, with their prices, in the usual
    # order (`candidates_signature`); "" for an answer that is not price first.
    candidates_signature: str = ""
    # The products whose own words showed the AI they fit the buyer's need, put first
    # (owner, 2026-11-06), in the order shown; empty when no answer of the AI is applied.
    fitting_product_ids: tuple[str, ...] = field(default_factory=tuple)
    # The Recommended was chosen among those products ("Mid-priced of those that fit").
    recommended_among_fitting: bool = False
    # The price bar (owner, 2026-11-12: a bar from the lowest price to the highest, its
    # knob raising the price an answer starts from, so a search for a tablet can pass the
    # cases and a smartwatch its straps): the whole answer's lowest and highest price and
    # how many of its products fall in each step between them (`_price_bar`), worked out
    # before any price is chosen; the price chosen, or None; and how many products the
    # whole answer holds before it (`total_count` counts those from that price).
    price_low: float = 0.0
    price_high: float = 0.0
    price_bins: tuple[int, ...] = field(default_factory=tuple)
    price_from: float | None = None
    # The price the bar ends at, when the buyer chose one (owner, 2026-11-15), or None.
    price_to: float | None = None
    answer_count: int = 0
    # A narrower kind with no product, shown none with its switch on (`narrower_none`): the
    # search the page offers to try first, its broader kind's name ("vacuum cleaner"); ""
    # for every other answer.
    try_first: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "try_first": self.try_first,
            "price_first": self.price_first,
            "price_low": self.price_low,
            "price_high": self.price_high,
            "price_bins": list(self.price_bins),
            "price_from": self.price_from,
            "price_to": self.price_to,
            "answer_count": self.answer_count,
            "candidates_signature": self.candidates_signature,
            "fitting_product_ids": list(self.fitting_product_ids),
            "recommended_among_fitting": self.recommended_among_fitting,
            "total_count": self.total_count,
            "recommended_product_id": self.recommended_product_id,
            "recommendation_status": self.recommendation_status,
            "cheapest_product_ids": list(self.cheapest_product_ids),
            "shop_counts": [list(row) for row in self.shop_counts],
            "price_ranks": [list(row) for row in self.price_ranks],
            "variant_lists": [
                [product_id, [[kind, list(values)] for kind, values in kinds]]
                for product_id, kinds in self.variant_lists
            ],
            "variant_marks": [
                [product_id, [list(mark) for mark in marks]] for product_id, marks in self.variant_marks
            ],
            "partially_matched_terms": [list(row) for row in self.partially_matched_terms],
            "understood_concept": self.understood_concept,
            "effective_query": self.effective_query,
            "required_filter_terms": list(self.required_filter_terms),
            "status": self.status,
            "matched_count": self.matched_count,
            "strong_matched_count": self.strong_matched_count,
            "selected_count": len(self.selected_products),
            "more_count": len(self.more_products),
            "reason_codes": list(self.reason_codes),
            "unmatched_query_terms": list(self.unmatched_query_terms),
            "condition_request": list(self.condition_request),
            "ambiguous_product_families": list(self.ambiguous_product_families),
            "required_query_terms": list(self.required_query_terms),
            "selected_products": [
                provider_product_to_backend_dict(
                    product, feed_ctx=self.feed_availability_context
                )
                for product in self.selected_products
            ],
        }


def mask_provider_product_url(url: str) -> str:
    parsed = urlparse(str(url or "").strip())
    if not parsed.scheme or not parsed.netloc:
        return "<invalid-url>"
    path = parsed.path or "/"
    if len(path) > 24:
        path = f"{path[:20]}...{path[-1]}"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def _category_evidence_for_product(product: ProviderProduct) -> dict[str, str]:
    raw = product.raw if isinstance(product.raw, dict) else {}
    evidence: dict[str, str] = {}
    for key in (
        "merchant_product_category_path",
        "merchant_category",
        "category_name",
        "merchant_product_second_category",
        "merchant_product_third_category",
    ):
        value = str(raw.get(key) or "").strip()
        if value:
            evidence[key] = value
    category_text = str(product.category_text or "").strip()
    if category_text:
        evidence["category_text"] = category_text
    return evidence


def _feed_condition(raw: dict[str, Any]) -> str:
    """The item condition as the feed row states it ("new", "refurbished"), or ""."""
    return stated_condition(raw)


def product_non_new_condition(product: ProviderProduct) -> str:
    """What the feed said to call this product not new, or "".

    Owner decision (2026-10-10): a refurbished or used product is shown only to a buyer
    who asked for that condition. This is the gate that decision runs through, and the
    cards read the same module, so a hidden product and a disclosed one are judged by
    one rule.
    """
    raw = product.raw if isinstance(product.raw, dict) else {}
    stated = _feed_condition(raw)
    if stated:
        # The column spoke; of the product's own text only the title is read, for the one its
        # shop grades there; the rest is not even built: this runs once per product.
        return non_new_condition(condition=stated, title=str(product.title or ""))
    return non_new_condition(
        text=product_text_for_condition(
            (product.title, raw.get("product_type"), product.category_text)
        )
    )


def _verified_purchasable_from_offer_health(offer_health: OfferHealth) -> bool:
    purch = offer_health.purchasability
    return (
        purch.purchasability_state == "purchasable"
        and purch.verification_confidence in {"high", "strong", "verified"}
    )


def provider_product_to_backend_dict(
    product: ProviderProduct,
    *,
    feed_ctx: FeedAvailabilityContext | None = None,
) -> dict[str, Any]:
    """Export one product's card fields.

    `feed_ctx` must be the context the selection used. Without it the product is judged
    against itself alone, where no column can vary, so availability reads as `weak` even
    for a feed whose stock column is informative.
    """
    if feed_ctx is None:
        feed_ctx = build_feed_availability_context((product,))
    product_eligibility = evaluate_product_eligibility(product, feed_ctx=feed_ctx)
    offer_health = product_eligibility.offer_health
    raw = product.raw if isinstance(product.raw, dict) else {}
    brand = str(product.brand or "").strip()
    currency = str(product.currency or "").strip()
    product_type = str(raw.get("product_type") or "").strip()
    payload: dict[str, Any] = {
        "provider_key": str(product.provider_key or "").strip(),
        "provider_product_id": str(product.provider_product_id or "").strip(),
        "title": str(product.title or "").strip(),
        "price_text": str(product.price_text or "").strip(),
        "availability_text": str(product.availability_text or "").strip(),
        "image_url": str(product.image_url or "").strip(),
        # The shop's further photos, shown when the photo is opened (owner, 2026-11-15).
        "extra_image_urls": list(extra_image_urls(raw, str(product.image_url or ""))),
        # The same photo at the shop's own size, for when it is opened; "" when the card's is that.
        "large_image_url": large_image_url(raw, str(product.image_url or "")),
        "product_url": str(product.product_url or "").strip(),
        "product_url_masked": mask_provider_product_url(product.product_url),
        "card_eligible": product_eligibility.card_eligible,
        "card_eligibility_reason_codes": list(product_eligibility.reason_codes),
        "recommendation_confidence_ceiling": product_eligibility.recommendation_confidence_ceiling,
        "recommendation_confidence": product_eligibility.recommendation_confidence_ceiling,
        "brand": brand or None,
        "currency": currency or None,
        "merchant_name": extract_merchant_name(raw) or None,
        "condition": _feed_condition(raw) or None,
        # Whether the shop sent a description; a card without one says so (owner,
        # 2026-10-18), since it is shown all the same.
        "has_description": has_sufficient_description(raw, title=product.title),
        "verified_purchasable": False,
    }
    if product_type:
        payload["product_type"] = product_type
        payload["product_type_evidence"] = product_type
    category_evidence = _category_evidence_for_product(product)
    if category_evidence:
        payload["category_evidence"] = category_evidence
    if offer_health is not None:
        payload.update(offer_health.to_dict())
        payload["verified_purchasable"] = _verified_purchasable_from_offer_health(offer_health)
        if offer_health.purchasability.purchasability_state == "purchasability_unknown":
            payload["verified_purchasable"] = False
    return payload


def _tokenize_query(query: str) -> tuple[str, ...]:
    normalized = normalize_query(str(query or ""))
    if not normalized:
        return tuple()
    return tuple(
        token
        for token in normalized.split()
        if len(token) >= _MIN_TOKEN_LEN
    )


# What a digit alone measures or counts, by the word before it or the one after: no number of a line. "Converse size 5", "stress ball 3 pack",
# "ravensburger 4 in a box".
_BEFORE_A_SIZE = frozenset("size sizes age ages aged uk eu us".split())
_AFTER_A_COUNT = frozenset(
    """
    pack packs pk pcs pc piece pieces pair pairs set sets litre litres liter liters l ml inch inches in ft feet foot cm mm m metre metres meter meters
    kg g lb lbs oz tog seater seaters seat seats person people man door doors drawer drawers tier tiers shelf shelves burner burners way gang step steps
    panel panels slot slots slice slices port ports zone zones speed speeds hob hobs year years yr yrs month months hour hours day days week weeks x
    """.split()
)


def _numbers_of_a_line(query: str) -> tuple[tuple[str, str], ...]:
    """The digits alone of a search, each with the word it stands right after: the 4 of "pilot sport 4" and of "jordan 4". The words of a search
    are cut without them (`_tokenize_query`), for a digit is somewhere in every title; right after its word it says which of the line, unless it
    is a size or a count (`_BEFORE_A_SIZE`, `_AFTER_A_COUNT`) or follows a word that only joins ("gifts for 2")."""
    words = normalize_query(str(query or "")).split()
    return tuple(
        (before, word) for before, word, after in zip(words, words[1:], [*words[2:], ""])
        if len(word) == 1 and word.isdigit() and len(before) >= _MIN_TOKEN_LEN and not before.isdigit()
        and before not in _BEFORE_A_SIZE and before not in _CONNECTIVE_TOKENS and after not in _AFTER_A_COUNT
    )


def _is_condition_request_token(token: str, condition_words: set[str]) -> bool:
    """Was this feed-facing token read as (part of) a request for a non-new item?

    The understanding layer splits on hyphens, the feed-facing normalisation keeps
    them, so "pre-owned" arrives as one token for two read words.
    """
    if not condition_words:
        return False
    words = strip_accents_if_needed(token.lower()).replace("-", " ").replace("/", " ").split()
    return bool(words) and all(word in condition_words for word in words)


def _normalize_dedupe_title(title: str) -> str:
    collapsed = " ".join(str(title or "").split()).strip().lower()
    if not collapsed:
        return ""
    return _DEDUPE_PUNCT_RE.sub(" ", collapsed)


def _is_generic_category(value: str) -> bool:
    collapsed = " ".join(str(value or "").split()).strip().lower()
    return collapsed in _GENERIC_CATEGORY_VALUES


def _is_weak_product_type(value: str) -> bool:
    collapsed = " ".join(str(value or "").split()).strip().lower()
    return not collapsed or collapsed in _WEAK_PRODUCT_TYPE_VALUES


def _resolve_allowed_product_types(
    normalized_query: str,
    tokens: tuple[str, ...],
) -> tuple[str, ...]:
    allowed: list[str] = []
    normalized = str(normalized_query or "").strip().lower()
    for phrase, product_types in _QUERY_PHRASE_ALLOWED_PRODUCT_TYPES:
        if phrase in normalized:
            allowed.extend(product_types)
    for token in tokens:
        mapped = _QUERY_INTENT_ALLOWED_PRODUCT_TYPES.get(token)
        if mapped:
            allowed.extend(mapped)
    return tuple(dict.fromkeys(product_type.lower() for product_type in allowed))


def _product_type_matches_allowed(
    normalized_type: str,
    allowed_product_types: tuple[str, ...],
) -> bool:
    if not normalized_type:
        return False
    if normalized_type in allowed_product_types:
        return True
    return any(allowed == normalized_type for allowed in allowed_product_types)


def _product_type_names_the_whole_query(
    normalized_type: str,
    tokens: tuple[str, ...],
) -> bool:
    """True when the feed's own product type contains every query token.

    The intent map keys on single tokens, so a token can be mapped to the wrong
    product type when surrounding words change which product is meant: "monitor"
    maps to computer monitors, which made "blood pressure monitor" and "baby
    monitor" collide with their own correct feed type and take the conflict
    penalty. When the feed's own categorisation already names the whole query, the
    feed is the better authority and the mapped hint must not override it.

    Only multi-token queries qualify. A single token matching a broader type is
    exactly the accessory case the penalty exists for -- "laptop" must not be
    satisfied by "Laptop Cases & Bags" -- so single-token queries are left to the
    existing rules.
    """
    if len(tokens) < 2 or not normalized_type:
        return False
    # Substring, not whole word: feed product types are plural ("Blood Pressure
    # Monitors") while queries are singular ("blood pressure monitor"). Requiring
    # every token keeps this tight enough.
    return all(_token_matches_field(token, normalized_type) for token in tokens)


def _product_type_alignment_adjustment(
    product_type: str,
    *,
    allowed_product_types: tuple[str, ...],
    query_seeks_accessory: bool,
    tokens: tuple[str, ...] = (),
) -> int:
    normalized_type = " ".join(str(product_type or "").split()).strip().lower()
    if _is_weak_product_type(normalized_type):
        return 0
    if not allowed_product_types:
        return 0
    if _product_type_matches_allowed(normalized_type, allowed_product_types):
        return _PRODUCT_TYPE_ALIGN_BONUS
    if _product_type_names_the_whole_query(normalized_type, tokens):
        return _PRODUCT_TYPE_ALIGN_BONUS
    if query_seeks_accessory:
        return 0
    return -_PRODUCT_TYPE_CONFLICT_PENALTY


def _build_secondary_category_text(raw: dict[str, Any], product: ProviderProduct) -> str:
    parts: list[str] = []
    for key in (
        "merchant_product_category_path",
        "merchant_product_second_category",
        "merchant_product_third_category",
    ):
        value = str(raw.get(key) or "").strip()
        if value:
            parts.append(value)

    for key in ("merchant_category", "category_name"):
        value = str(raw.get(key) or "").strip()
        if value and not _is_generic_category(value):
            parts.append(value)

    category_text = str(product.category_text or "").strip()
    if category_text and not _is_generic_category(category_text):
        parts.append(category_text)

    # Each field is its own breadcrumb. Joined with a bare space, the last shelf of one
    # ran into the first of the next ("console tables home & garden") and the kind
    # reader could not read either shelf.
    return CATEGORY_FIELD_SEPARATOR.join(part.strip().lower() for part in parts if part.strip())


def _product_search_fields(product: ProviderProduct) -> dict[str, str]:
    raw = product.raw if isinstance(product.raw, dict) else {}
    product_type = str(raw.get("product_type") or "").strip()
    description = str(raw.get("description") or "").strip()
    if len(description) > _DESCRIPTION_MAX_LEN:
        description = ""

    # Accents are stripped and "<number> <unit>" is fused ("8 kg" -> "8kg") so feed
    # text meets the query in the same form the query normalisation produces.
    title = normalize_spec_text(strip_accents_if_needed(str(product.title or "").strip().lower()))
    category = strip_accents_if_needed(_build_secondary_category_text(raw, product))
    if names_a_tyre(product_type, category):
        title = with_tyre_size(title)
    title = with_both_names(title)
    return {
        "title": title,
        "product_type": strip_accents_if_needed(product_type.lower()),
        "category": category,
        "brand": strip_accents_if_needed(str(product.brand or "").strip().lower()),
        "keywords": normalize_spec_text(strip_accents_if_needed(str(raw.get("keywords") or "").strip().lower())),
        "description": strip_accents_if_needed(description.lower()),
        # Whom its shop sells to, where the title says nobody (`shops_for`).
        "for_whom": for_whom(extract_merchant_name(raw), title),
    }


def _token_matches_field(token: str, field_text: str) -> bool:
    if not token or not field_text:
        return False
    return token in field_text


def _word_in_text(word: str, text: str) -> bool:
    if not word or not text:
        return False
    pattern = rf"\b{re.escape(word)}\b"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _accessory_term_pattern(term: str) -> re.Pattern[str]:
    # Whole words, with the plural: "cable" and "cables", "battery" and "batteries" --
    # but not "stand" inside "standard" or "kit" inside "kitchen", which put a real
    # power bank or stand mixer in the accessory penalty.
    stem = re.escape(term)
    plural = f"{re.escape(term[:-1])}ies|" if term.endswith("y") else ""
    return re.compile(rf"\b(?:{plural}{stem}(?:s|es)?)\b")


_ACCESSORY_TERM_PATTERNS = tuple(
    _accessory_term_pattern(term) for term in sorted(_ACCESSORY_TERMS)
)
# What follows these in a title is what comes in the box: "Power Bank with USB-C Cable"
# is a power bank, not a cable.
_INCLUDED_ITEMS_RE = re.compile(r"\s(?:with|incl\.?|including|plus|\+)\s")


def _accessory_terms_in(text: str) -> int:
    return sum(1 for pattern in _ACCESSORY_TERM_PATTERNS if pattern.search(text))


def _query_seeks_accessory(tokens: tuple[str, ...], normalized_query: str) -> bool:
    if any(token in _ACCESSORY_TERMS for token in tokens):
        return True
    normalized = str(normalized_query or "").strip().lower()
    return _accessory_terms_in(normalized) > 0


def _title_accessory_penalty(
    title: str,
    *,
    normalized_query: str,
    query_seeks_accessory: bool,
    concept_id: str = "",
) -> int:
    """How far a title reads as an accessory rather than the product searched for.

    `concept_id` is the kind of product the candidate is already verified to be. When
    the title names that kind with no accessory or part word after the name, an
    accessory word before the name is its type ("Filter Coffee Machine", "Battery Lawn
    Mower") and is not counted.
    """
    if query_seeks_accessory or not title:
        return 0
    main_product_text = _INCLUDED_ITEMS_RE.split(title, maxsplit=1)[0]
    accessory_terms = _accessory_terms_in(main_product_text)
    if accessory_terms and concept_id:
        after_name = words_after_product_name(main_product_text, concept_id)
        if after_name is not None and not _accessory_terms_in(after_name):
            # Every accessory word stands before the name or inside it: it is the type.
            accessory_terms = 0
    penalty = _ACCESSORY_PENALTY * accessory_terms
    if _ACCESSORY_PACK_PREFIX_RE.search(title):
        penalty += _ACCESSORY_PENALTY
    if normalized_query and normalized_query in title and " for " in title:
        for_index = title.find(" for ")
        phrase_index = title.find(normalized_query)
        if phrase_index > for_index:
            penalty += _ACCESSORY_FOR_PRODUCT_PENALTY
    return penalty


def _product_completeness_bonus(product: ProviderProduct) -> int:
    bonus = 0
    if str(product.image_url or "").strip():
        bonus += 8
    if str(product.product_url or "").strip():
        bonus += 6
    if str(product.price_text or "").strip():
        bonus += 6
    if str(product.availability_text or "").strip():
        bonus += 5
    return bonus if bonus == 25 else 0


def _score_product_for_tokens(
    product: ProviderProduct,
    tokens: tuple[str, ...],
    *,
    normalized_query: str,
    query_seeks_accessory: bool,
    scoring_tokens: tuple[str, ...] | None = None,
    fields: dict[str, str] | None = None,
    concept_verified: bool = False,
    concept_id: str = "",
) -> tuple[int, int, int, str, str] | None:
    """Rank one product. `tokens` must all match; `scoring_tokens` only add points.

    The two differ when a query carries words this inventory cannot be filtered by:
    those words no longer exclude a product, but a product that does mention them still
    scores higher, so the closest answer to the buyer's actual phrasing wins.
    `concept_id` names the kind a concept-verified product was verified as.
    """
    if fields is None:
        fields = _product_search_fields(product)
    score_tokens = scoring_tokens or tokens
    allowed_product_types = _resolve_allowed_product_types(normalized_query, score_tokens)
    matched_tokens = 0
    matched_token_set: set[str] = set()
    score = 0
    title_matches = 0
    category_matches = 0

    for token in score_tokens:
        token_matched = False
        if _token_matches_field(token, fields["title"]):
            score += _TITLE_WEIGHT
            title_matches += 1
            token_matched = True
        if fields["product_type"] and _token_matches_field(token, fields["product_type"]):
            score += _PRODUCT_TYPE_WEIGHT
            category_matches += 1
            token_matched = True
        if _token_matches_field(token, fields["category"]):
            score += _CATEGORY_WEIGHT
            category_matches += 1
            token_matched = True
        if fields["brand"] and _token_matches_field(token, fields["brand"]):
            score += _BRAND_WEIGHT
            token_matched = True
        if _token_matches_field(token, fields["keywords"]):
            score += _KEYWORD_WEIGHT
            token_matched = True
        if fields["description"] and _token_matches_field(token, fields["description"]):
            score += _DESCRIPTION_WEIGHT
            token_matched = True
        if token_matched:
            matched_tokens += 1
            matched_token_set.add(token)

    # Every required word must match. Words this inventory cannot be filtered by are
    # not in `tokens`, so they add points above but never exclude.
    if any(token not in matched_token_set for token in tokens):
        return None

    normalized = str(normalized_query or "").strip().lower()
    if normalized and normalized in fields["title"]:
        score += _PHRASE_IN_TITLE_BONUS
    if tokens and title_matches >= len(tokens):
        score += _ALL_TOKENS_IN_TITLE_BONUS
    if category_matches > 0:
        score += _CATEGORY_WEIGHT // 2
    if tokens and _word_in_text(tokens[-1], fields["title"]):
        score += _PRODUCT_TYPE_IN_TITLE_BONUS

    raw = product.raw if isinstance(product.raw, dict) else {}
    product_type = str(raw.get("product_type") or "").strip()
    type_alignment = _product_type_alignment_adjustment(
        product_type,
        allowed_product_types=allowed_product_types,
        query_seeks_accessory=query_seeks_accessory,
        tokens=tokens,
    )
    if concept_verified:
        # The product is already known to be the kind the buyer asked for. The
        # word-level type hints exist to establish exactly that, and on a feed that
        # names its types in Greek they would reject every correct product.
        type_alignment = max(type_alignment, 0)
    elif (
        allowed_product_types
        and product_type
        and not _is_weak_product_type(product_type)
        and type_alignment < 0
    ):
        return None
    score += type_alignment

    accessory_penalty = _title_accessory_penalty(
        fields["title"],
        normalized_query=normalized,
        query_seeks_accessory=query_seeks_accessory,
        concept_id=concept_id if concept_verified else "",
    )
    score -= accessory_penalty
    if accessory_penalty == 0 and not query_seeks_accessory:
        score += _NOT_ACCESSORY_BONUS
    score += _product_completeness_bonus(product)

    return (
        matched_tokens,
        score,
        title_matches,
        str(product.title or "").strip().lower(),
        str(product.provider_product_id or "").strip(),
    )


_GTIN_KEYS = ("gtin", "product_gtin", "ean", "upc", "isbn", "gtin13", "gtin12", "gtin14", "gtin8")
_MPN_KEYS = ("mpn", "manufacturer_part_number")
_GTIN_LENGTHS = frozenset({8, 12, 13, 14})


def _raw_value_any_case(raw: dict[str, Any], keys: tuple[str, ...]) -> str:
    # Feed headers vary in case ("product_GTIN", "EAN"); try the spellings directly
    # rather than lowering every column of every row on the request path.
    for key in keys:
        for spelling in (key, key.upper(), key.replace("gtin", "GTIN")):
            value = " ".join(str(raw.get(spelling) or "").split())
            if value:
                return value
    return ""


def _product_identity_key(product: ProviderProduct) -> str:
    """Which product this offer is for, independent of the merchant selling it.

    A GTIN (EAN, UPC, ISBN) names one product worldwide; brand plus manufacturer part
    number does when there is no GTIN. Without either the offer has no identity beyond
    its own id, and "" is returned. GTINs are padded to 14 digits, so the UPC-12 and
    EAN-13 forms of one code agree.
    """
    raw = product.raw if isinstance(product.raw, dict) else {}
    gtin = re.sub(r"\D", "", _raw_value_any_case(raw, _GTIN_KEYS))
    if len(gtin) in _GTIN_LENGTHS and gtin.strip("0"):
        return f"gtin:{gtin.zfill(14)}"
    mpn = _raw_value_any_case(raw, _MPN_KEYS).lower()
    brand = " ".join(str(product.brand or "").split()).lower()
    if mpn and brand:
        return f"mpn:{brand}|{mpn}"
    return ""


def _is_cheaper_offer(candidate: ProviderProduct, current: ProviderProduct) -> bool:
    if str(candidate.currency or "").strip().upper() != str(current.currency or "").strip().upper():
        return False
    candidate_price = parse_price_amount(candidate.price_text)
    current_price = parse_price_amount(current.price_text)
    if candidate_price is None or current_price is None:
        return False
    return candidate_price < current_price


def _dedupe_selected_products(
    ranked_products: list[tuple[tuple[int, int, int, str, str], ProviderProduct]],
) -> list[ProviderProduct]:
    """Distinct products in rank order, one offer each (see `_dedupe_ranked_products`)."""
    return [shown for _ranking, _ranked, shown in _dedupe_ranked_products(ranked_products)]


def _dedupe_ranked_products(
    ranked_products: list[tuple[tuple[int, int, int, str, str], ProviderProduct]],
) -> list[tuple[tuple[int, int, int, str, str], ProviderProduct, ProviderProduct]]:
    """Distinct products in rank order, one offer each, as (ranking, ranked offer, shown offer).

    Offers of the same product (same GTIN, or brand and part number) collapse into one
    choice: four merchants selling one phone were shown as four "different" choices,
    ranked lowest to highest price, while different phones were pushed out. The offer
    kept is the lowest price in the same currency, placed where the product first
    ranks; a tie keeps the better-ranked offer. The product keeps the ranking of that
    best-ranked offer.
    """
    identities = {id(product): _product_identity_key(product) for _, product in ranked_products}
    best_offer: dict[str, ProviderProduct] = {}
    for _, product in ranked_products:
        identity = identities[id(product)]
        if not identity:
            continue
        current = best_offer.get(identity)
        if current is None or _is_cheaper_offer(product, current):
            best_offer[identity] = product

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    seen_identities: set[str] = set()
    selected: list[tuple[tuple[int, int, int, str, str], ProviderProduct, ProviderProduct]] = []

    for ranking, ranked_product in ranked_products:
        product = ranked_product
        identity = identities[id(ranked_product)]
        if identity:
            if identity in seen_identities:
                continue
            seen_identities.add(identity)
            product = best_offer[identity]
        product_id = str(product.provider_product_id or "").strip()
        dedupe_title = _normalize_dedupe_title(product.title)
        if product_id and product_id in seen_ids:
            continue
        if dedupe_title and dedupe_title in seen_titles:
            continue
        if product_id:
            seen_ids.add(product_id)
        if dedupe_title:
            seen_titles.add(dedupe_title)
        selected.append((ranking, ranked_product, product))

    return selected


def _token_in_substantive_fields(token: str, fields: dict[str, str]) -> bool:
    return bool(
        _token_matches_field(token, fields["title"])
        or (fields["product_type"] and _token_matches_field(token, fields["product_type"]))
        or _token_matches_field(token, fields["category"])
        or (fields["brand"] and _token_matches_field(token, fields["brand"]))
    )


def _merchant_text_evidence(fields: dict[str, str], tokens: tuple[str, ...]) -> tuple[int, int]:
    """Score points, and matched words, that come only from merchant free text.

    The keywords and description fields are marketing text each merchant fills in its
    own way. A word found there makes no difference to what the product is, so two
    products that differ only by it are substantially equivalent. Mirrors the keyword
    and description weights of `_score_product_for_tokens`.
    """
    points = 0
    free_text_only = 0
    for token in tokens:
        in_keywords = _token_matches_field(token, fields["keywords"])
        in_description = bool(fields["description"]) and _token_matches_field(
            token, fields["description"]
        )
        if in_keywords:
            points += _KEYWORD_WEIGHT
        if in_description:
            points += _DESCRIPTION_WEIGHT
        if (in_keywords or in_description) and not _token_in_substantive_fields(token, fields):
            free_text_only += 1
    return points, free_text_only


def _substantive_relevance(
    ranking: tuple[int, int, int, str, str],
    fields: dict[str, str],
    tokens: tuple[str, ...],
) -> tuple[int, int, int]:
    """(score, title matches, matched words) without the merchant free-text evidence."""
    matched_tokens, score, title_matches, _title_key, _product_id = ranking
    points, free_text_only = _merchant_text_evidence(fields, tokens)
    return (score - points, title_matches, matched_tokens - free_text_only)


def _spread_across_price(group: list[ProviderProduct], slots: int) -> list[ProviderProduct]:
    """Pick `slots` products from equivalent ones, spread across their price range.

    Owner decision (2026-10-08): when the ranking leaves more than four substantially
    equivalent products, the four shown are the cheapest, the dearest and two in
    between, so a buyer sees the range rather than four neighbours. Restated by the
    owner on 2026-10-12 as four **different** price zones, cheapest first.

    That restatement is a correction, and it was earned by measurement. Spreading over
    evenly spaced **positions** of the price-sorted group gives four different prices
    only when the prices are themselves spread: on the real feed, "phone case" showed
    27.00, 27.00, 27.00 and 55.00, and "backpack" 34.95, 35.95, 35.95, 35.95. Four
    cards at one price are not a decision. So the spread is taken over the group's
    **distinct prices**: one zone per price, evenly spaced zones, endpoints included,
    and the best-ranked product of each chosen zone represents it.

    Where a group holds fewer distinct prices than there are slots, every zone shows
    and the spare slots go to the next best-ranked products, because the contract owes
    four choices and a zone that does not exist cannot be invented -- the real feed has
    43 backpacks at two prices. Prices that cannot be compared (missing, or in
    different currencies) give no range to spread across, so the group keeps its rank
    order.
    """
    if slots <= 0 or not group:
        return []
    prices = [parse_price_amount(product.price_text) for product in group]
    currencies = {str(product.currency or "").strip().upper() for product in group}
    if any(price is None for price in prices) or len(currencies) > 1:
        return group[:slots]
    # One zone per distinct price, each keeping the group's rank order inside it, so
    # the product representing a zone is the best-matching one at that price.
    zones: dict[float, list[int]] = {}
    for index, price in enumerate(prices):
        zones.setdefault(float(price), []).append(index)
    distinct = sorted(zones)
    if len(distinct) <= slots:
        chosen = [zones[price][0] for price in distinct]
        taken = set(chosen)
        spare = sorted(
            index for price in distinct for index in zones[price] if index not in taken
        )
        chosen.extend(spare[: slots - len(chosen)])
        chosen.sort(key=lambda index: (prices[index], index))
        return [group[index] for index in chosen]
    last = len(distinct) - 1
    if slots == 1:
        # The middle zone, rounded the same way as every other pick.
        return [group[zones[distinct[int(last / 2 + 0.5)]][0]]]
    picked = [distinct[int(step * last / (slots - 1) + 0.5)] for step in range(slots)]
    return [group[zones[price][0]] for price in picked]


def is_strong_feed_opportunity_selection(
    selection: ProviderProductSelectionResult,
    *,
    max_products: int = 4,
) -> bool:
    safe_max = max(1, int(max_products))
    if selection.status != "selected":
        return False
    if selection.price_first:
        # Fewer than four are shown as they are (owner, 2026-10-16). A search PicWise
        # did not understand is strong when the kind test passed and every one of its
        # words is carried: "inc cartridge epson" leaves "inc" out and stays weak.
        return bool(selection.selected_products) and (
            selection.strong_matched_count >= selection.total_count > 0
        )
    if len(selection.selected_products) < safe_max:
        return False
    return selection.strong_matched_count >= safe_max


# Kinds already read by the code that prepared the feed (`prepared_catalogue.py`),
# keyed as `annotate_product_concepts` is: reading 40,000 products takes seconds.
_PREPARED_KINDS: dict[tuple[str, str, str], frozenset[str]] = {}


def remember_product_kinds(
    kinds: dict[tuple[str, str, str], frozenset[str]], *, keep_indexes: bool = False
) -> None:
    """Take the kinds a prepared feed was read as, in place of any taken before.

    In one step: a search running meanwhile reads the kinds taken before or these, never
    part of each. The kind indexes built until now are dropped with the kinds they were
    built from, unless `keep_indexes`: for the server's own change of catalogue
    (`state.refresh_prepared_catalogue`), where a product's kinds are the same in both
    (the same code read them) and the catalogue being left still answers."""
    global _PREPARED_KINDS
    _PREPARED_KINDS = dict(kinds)
    if not keep_indexes:
        _KIND_INDEXES.clear()


def product_kind_key(product: ProviderProduct, fields: dict[str, str]) -> tuple[str, str, str]:
    raw = product.raw if isinstance(product.raw, dict) else {}
    # The title without the brand it opens with (`title_past_its_brand`, 2026-12-16): "Starlight Beds |
    # Memory Foam Mattress" is a mattress, whatever its shop's name says.
    title = title_past_its_brand(str(product.title or ""), str(product.brand or ""))
    return (str(raw.get("product_type") or ""), fields["category"], title)


def _product_concepts(product: ProviderProduct, fields: dict[str, str]) -> frozenset[str]:
    key = product_kind_key(product, fields)
    known = _PREPARED_KINDS.get(key)
    if known is not None:
        return known
    return kinds_read(product, fields)[1]


def kinds_read(product: ProviderProduct, fields: dict[str, str]) -> tuple[frozenset[str], frozenset[str], str]:
    """A product's kinds as its own words and the kinds' lists read them: its own kinds
    (its type, shelf and title: `kinds_before_the_kind_lists`); the kinds the lists leave it
    (`ai_shelves.checked_kinds`, rule 2; owner, 2026-11-20 19:00: each kind kept only when the
    AI's line for the product is on the kind's own list of Google's lines, where the
    preparation has the AI's answers; else unchanged); and the key its questions to the AI
    are kept by (`ai_shelves.key_of`), "" for a product with no kind of its own, which has
    none. The question "is it the kind itself" reads all three (`kind_itself`)."""
    raw = product.raw if isinstance(product.raw, dict) else {}
    kinds = kinds_before_the_kind_lists(product, fields)
    if not any(not kind.startswith("__") for kind in kinds):
        return kinds, kinds, ""
    title, brand = str(product.title or ""), str(product.brand or "")
    key = key_of(title, brand, raw)
    if kinds <= GAMES_KINDS and on_the_toys_shelf(*product_kind_key(product, fields)):
        # "LEGO Worlds - PlayStation 4" was the Recommended of "lego": the machine it ends with says more than the AI's shelf of toys.
        return kinds, kinds, key
    return kinds, checked_kinds(kinds, title=title, brand=brand, raw=raw, key=key), key


def kinds_before_the_kind_lists(product: ProviderProduct, fields: dict[str, str]) -> frozenset[str]:
    """The kinds a product's type, shelf and title give, before the kinds' lists of
    Google's lines read the AI's line (`ai_shelves.checked_kinds`): the measure after says
    what those lists took away."""
    key = product_kind_key(product, fields)
    # A shop's own type learned by review (`shop_words`, 2026-11-12) names the kind.
    raw = product.raw if isinstance(product.raw, dict) else {}
    learned = learned_kind(raw, key[0])
    return frozenset({learned}) if learned else annotate_product_concepts(*key)


def _unannotated_product_names_concept(
    fields: dict[str, str], feed_terms: tuple[str, ...], concept_id: str
) -> bool:
    """A product whose feed text names no known kind can still be the thing asked for.

    It qualifies only if its own title or product type **names** that kind, read the
    same way the annotation reads a kind: carrying the word somewhere is not enough,
    or a "TV Show Theme Blanket" joins the televisions.
    """
    if not feed_terms:
        return False
    text = " ".join(part for part in (fields["title"], fields["product_type"]) if part)
    if not all(_word_in_text(term, text) for term in feed_terms):
        return False
    return product_text_names_concept(text, concept_id)


@dataclass(frozen=True)
class _KindIndex:
    """Where the products of each kind are in a catalogue a search reads (`_kind_index`)."""

    # How many products the catalogue holds: every place is below it.
    size: int
    # Per kind (and marker) a product was read as, the places of those products.
    by_kind: dict[str, array]
    # The places of the products no kind was read for, and, per whole word of their
    # title and type, the places of those of them carrying it.
    no_kind: array
    no_kind_words: dict[str, array]


# Per catalogue a search reads (its tuple of search fields), its kind index. Two for a
# catalogue: the new products, and all of them for a condition; and as many again while
# the server changes catalogue (`_keep_at_most`).
_KIND_INDEXES: dict[int, tuple[tuple[dict[str, str], ...], _KindIndex]] = {}
_KIND_INDEXES_LOCK = threading.Lock()
_INDEXES_KEPT = 4


def _keep_at_most(registry: dict[int, Any], kept: int = _INDEXES_KEPT) -> None:
    """Make room for one more entry of a per-catalogue registry: the oldest go first."""
    while len(registry) >= kept:
        registry.pop(next(iter(registry)), None)
# "İ" and "ı" match "i" in a pattern read without regard to case, and case folding keeps
# them apart: folded here, so that the index never misses a word such a pattern finds.
_DOTLESS_I = str.maketrans({"İ": "i", "ı": "i"})


def _index_words(text: str) -> set[str]:
    """The whole words of a text as the kind index keeps and looks them up."""
    return set(re.findall(r"\w+", text.translate(_DOTLESS_I).casefold()))


def _kind_index_word(word: str) -> bool:
    """Is the word kept for the products with no kind? Not a number alone, nor a single
    letter: a name made only of those is read in every such product, as before."""
    return len(word) >= 2 and not word.isdigit()


def _kind_index(
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    kinds: tuple[frozenset[str], ...] | None = None,
) -> _KindIndex:
    """The kind index of a catalogue a search reads, built once for it and kept with it.
    `kinds`, when given, are the products' kinds, in order (a prepared feed carries
    them); without them each is read (`_product_concepts`).

    The audit of 2026-11-10 measured a search for a kind reading every product of the
    catalogue to find the kind's own (`members_for`): 0.85 to 1.2 s on the live site's
    242,817 products, 0.07 s on 108. With the index a search reads the kind's products
    and, of those with no kind, only the ones whose title or type carries every word of
    the kind's name; each is then judged exactly as before, so the answer is the same.
    """
    entry = _KIND_INDEXES.get(id(eligible_fields))
    if entry is not None and entry[0] is eligible_fields:
        return entry[1]
    with _KIND_INDEXES_LOCK:
        entry = _KIND_INDEXES.get(id(eligible_fields))
        if entry is not None and entry[0] is eligible_fields:
            return entry[1]
        by_kind: dict[str, array] = {}
        no_kind = array("I")
        no_kind_words: dict[str, array] = {}
        for place, (product, fields) in enumerate(zip(eligible, eligible_fields)):
            concepts = kinds[place] if kinds is not None else _product_concepts(product, fields)
            if concepts:
                for concept in concepts:
                    row = by_kind.get(concept)
                    if row is None:
                        row = by_kind[concept] = array("I")
                    row.append(place)
                continue
            no_kind.append(place)
            # The text `_unannotated_product_names_concept` reads.
            text = " ".join(part for part in (fields["title"], fields["product_type"]) if part)
            for word in _index_words(text):
                if not _kind_index_word(word):
                    continue
                row = no_kind_words.get(word)
                if row is None:
                    row = no_kind_words[word] = array("I")
                row.append(place)
        index = _KindIndex(
            size=len(eligible_fields), by_kind=by_kind, no_kind=no_kind, no_kind_words=no_kind_words
        )
        _keep_at_most(_KIND_INDEXES)
        _KIND_INDEXES[id(eligible_fields)] = (eligible_fields, index)
        return index


def forget_search_indexes(*catalogue_fields: tuple[dict[str, str], ...]) -> None:
    """Drop what was built for catalogues no search reads any more: their word lookups,
    kind indexes, brands' places and brand names, each of which holds its catalogue's
    texts."""
    for fields in catalogue_fields:
        for registry in (_WORD_LOOKUPS, _KIND_INDEXES, _BRAND_PLACES):
            entry = registry.get(id(fields))
            if entry is not None and entry[0] is fields:
                registry.pop(id(fields), None)
        if _BRAND_NAMES[0] is fields:
            _BRAND_NAMES[0], _BRAND_NAMES[1] = None, frozenset()


def warm_kind_index(
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    kinds: tuple[frozenset[str], ...] | None = None,
) -> None:
    """Build a catalogue's kind index in the background, so that no search waits for it."""
    threading.Thread(
        target=_kind_index, args=(eligible, eligible_fields, kinds), name="picwise-kind-index", daemon=True
    ).start()


def _no_kind_places_naming(index: _KindIndex, feed_terms: tuple[str, ...]) -> Iterable[int]:
    """The places of the products with no kind whose title or type may carry every name
    of `feed_terms` as `_word_in_text` reads it: each word of a name it finds is a whole
    word of that text, so a product carrying none of some word cannot match. Every such
    product when no word can be looked up."""
    rows: list[array] = []
    for term in feed_terms:
        for word in _index_words(term):
            if not _kind_index_word(word):
                continue
            row = index.no_kind_words.get(word)
            if row is None:
                return ()
            rows.append(row)
    if not rows:
        return index.no_kind
    rows.sort(key=len)
    places = set(rows[0])
    for row in rows[1:]:
        places.intersection_update(row)
        if not places:
            return ()
    return sorted(places)


def _kind_member_places(index: _KindIndex, concept_id: str, feed_terms: tuple[str, ...]) -> Iterable[int]:
    """The places, in feed order, of the products that may answer a search for a kind:
    those read as it, and those with no kind that may name it by their own words."""
    of_kind = index.by_kind.get(concept_id) or ()
    named = _no_kind_places_naming(index, feed_terms) if feed_terms else ()
    if not named:
        return of_kind
    if not of_kind:
        return named
    # No product is in both: one has a kind, the other none.
    return sorted([*of_kind, *named])


_FURNITURE_MEGA_CATEGORY = "furniture_living_storage_smart_home"
# Markers of whom or what use a product is made for, which a search asks for by its words.
_FOR_WHOM_MARKERS = frozenset({RIDING_MARKER, JUNIOR_MARKER, GOLF_MARKER})
# Narrower kinds that the plain name of their broader one does not mean: "fan" asks for what cools a person, and 620 of its 970
# answers moved a building's air out, for up to £8,226. They answer their own name, a maker's and a word of theirs alone.
# "Controller" and "PS5 controller" opened with a flight stick at £170.
_NOT_MEANT_BY: dict[str, frozenset[str]] = {
    "fan": frozenset({"ventilation_fan"}),
    "game_controller": frozenset({"racing_wheel", "flight_stick"}),
    # What is talked to across a table, and a single board on a wall: "office phone" recommended the one, "shelving unit" opened with the other.
    "desk_phone": frozenset({"speakerphone"}),
    "shelving": frozenset({"wall_shelf"}),
    "multi_tool": frozenset({"rotary_tool"}),
    # A hand on a handle turns a bolt by its flats: "spanner" recommended a torque wrench, among 76 of them and 67 for pipes (1 January 2027).
    "spanner": frozenset({"torque_wrench", "pipe_wrench", "strap_wrench", "oil_filter_wrench", "basin_wrench", "tap_wrench", "wheel_wrench", "cordless_ratchet"}),
    "ratchet": frozenset({"cordless_ratchet"}),
    "mattress": frozenset({"caravan_mattress"}),
    "desktop_pc": frozenset({"barebone_pc"}),
    # Lain on, not sat at: "chair" recommended one.
    "chair": frozenset({"chaise_longue"}),
}
# Kinds apart that a plain word may still mean by a maker's name, a model or a size: "heidenau tyres" are a motorcycle's, "18x8.50-8 tyre" a mower's.
# They answer as what is set apart does, when none of the kind itself does: never by a word any tyre is asked for with ("front tyres", "tyres 17").
_MAY_BE_MEANT: dict[str, tuple[str, ...]] = {"tyres": ("motorcycle_tyres", "quad_tyres")}
# "18x8.50-8", "200x50", "4.00-18", and a rim no car has.
_A_SIZE_OF_THEIRS_RE = re.compile(r"(?<![\d./])(?:\d{2,3}x\d|\d\.\d{2}(?!\d)|(?:[4-9]|1[01])inch(?!\w))")
# A model's name in letters and figures: "S22", "TT100", "M6029".
_A_MODEL_S_NAME_RE = re.compile(r"(?!\d+inch)(?=\w*[a-z])(?=\w*\d)\w{2,}")
_ASKED_OF_ANY_TYRE = frozenset(
    """
    front rear back wheel wheels rain wet dry snow mud ice racing race track touring tour sport sports sporty street road roads town city country trail
    day days off-road offroad grip long distance life budget premium quality best good cheap part worn used new fitted fitting fit local near delivered
    delivery
    tread tube tubeless tubed trailer caravan van vans truck trucks lorry car cars
    golf polo mini smart beetle land rover range defender ranger transit transporter jeep electric hybrid
    """.split()
)
# Where on its machine a tyre goes, which is no name of one.
_WHERE_A_TYRE_GOES = frozenset("front rear back wheel wheels and or".split())


def _of_another_by_name(
    filters: tuple[str, ...], rows: list[tuple[ProviderProduct, dict[str, str]]]
) -> list[tuple[ProviderProduct, dict[str, str]]]:
    """Of what is of another kind (`_MAY_BE_MEANT`) what a search may mean by its words: any, by a size or a name no tyre at large is asked for with
    ("battlax", "s22"); by ordinary words only what says them together, as a model's name does ("Road 6", "City Grip", "TKC 80")."""
    if not rows or _A_SIZE_OF_THEIRS_RE.search(" ".join(filters)) or any(
        term not in _ASKED_OF_ANY_TYRE and term not in _DESCRIBING_WORDS and (len(term) > 3 and term.isalpha() or _A_MODEL_S_NAME_RE.fullmatch(term))
        for term in filters
    ):
        return rows
    words = [word for term in filters if not term.endswith("inch") for word in term.split() if word not in _WHERE_A_TYRE_GOES]
    if len(words) < 2 or not any(word.isalpha() for word in words):
        return []
    together = re.compile(rf"(?<!\w){'[ -]?'.join(map(re.escape, words))}(?!\w)")
    return [row for row in rows if together.search(row[1].get("title", ""))]


# A name of the broader kind that means every one of them, typed alone: each of those is a wrench, and none is a spanner.
_MEANS_EVERY_ONE: dict[str, frozenset[str]] = {"spanner": frozenset({"wrench", "wrenches"})}


def _context_allows_member(
    concepts: frozenset[str], concept_id: str, query_tokens: tuple[str, ...]
) -> bool:
    """May a product of this kind answer this search, given the context it carries?

    A pet product answers a search that names a pet ("dog bed") or a kind that is for
    pets ("cat litter"), never a plain "bed" or "sofa" or "toy". A camping product
    answers furniture searches only when the buyer says camping: "bed" is not answered
    with a camping cot. A child's golf club answers a search that says a child, and a jacket for riding a motorcycle
    one that says so. Owner rule of 2026-10-16: the kind asked for, and only that.
    """
    if not concepts.isdisjoint(_NOT_MEANT_BY.get(concept_id, frozenset())) and not (
        query_tokens and _MEANS_EVERY_ONE.get(concept_id, frozenset()).issuperset(query_tokens)
    ):
        return False
    if PET_MARKER in concepts:
        pet_kind = bool({"pet", "dog", "cat"} & set(concept_id.split("_")))
        if not pet_kind and not query_allows_context(query_tokens, PET_MARKER):
            return False
    if CAMPING_MARKER in concepts:
        concept = get_product_concepts_by_id().get(concept_id)
        if (
            concept is not None
            and concept.mega_category_id == _FURNITURE_MEGA_CATEGORY
            and not query_allows_context(query_tokens, CAMPING_MARKER)
        ):
            return False
    if any(marker in concepts and not query_allows_context(query_tokens, marker) for marker in (RIDING_MARKER, GOLF_MARKER)):
        return False
    return JUNIOR_MARKER not in concepts or query_allows_context(query_tokens, JUNIOR_MARKER)


# --------------------------------------------------------------------------------------
# Price first: the owner's plan of 2026-10-15, settled on 2026-10-16
# (docs/picwise_price_first_plan_2026-10-15.md). Built for the searches whose product
# was understood on 2026-10-16, and for the others, answered by their words, on
# 2026-10-17 (part 3b).
# --------------------------------------------------------------------------------------

# The Recommended is the middle product by price. With fewer products there is no
# middle: of two, the "middle" is the cheaper one, and "mid-priced" would be false.
# The owner's own example, £100, £150 and £200, recommends £150.
_RECOMMENDED_MIN_PRODUCTS = 3
# A dearest product costing at least twice the next dearest does not count towards the
# middle, and again for the next one (owner, 2026-10-16). It stays in the list.
_EXTREME_PRICE_FACTOR = 2.0
# The AI layer reads at most this many products of a complex search's answer, in the
# page's order (`docs/PICWISE_AI_LAYER_SPEC.md`, 4.2; `picwise_ai.complex_search`).
AI_CANDIDATES = 30
# The subset search over the buyer's words is exponential in their number.
_MAX_RELAXABLE_FILTERS = 8
_BARE_NUMBER_RE = re.compile(r"^\d+$")
_A_SIZE_WORN_RE = re.compile(r"^\d{1,3}(?:\.5)?$")
# Short forms a buyer types for the word a feed title writes in full.
_FILTER_WORD_ALIASES = {
    "mic": ("microphone",),
    "mics": ("microphones",),
    # A mattress of pockets is "pocket sprung" in a search and "pocket spring" in most titles.
    "sprung": ("spring", "springs"),
    # A micro SD card is a "microSDHC" or "Micro SDXC" one in most titles.
    "microsd": ("micro", "microsdhc", "microsdxc"),
    "pouffe": ("pouf", "poufs", "pouffes"),
    # A "Stilson Pipe Wrench", as half the shops write his name; what a lorry's cab has is a "truck mattress", a camper's a motorhome's.
    "stillson": ("stilson",),
    "lorry": ("truck",),
    "campervan": ("motorhome", "camper van"),
    # A bar stool is a "barstool" in a title, a sun lounger a "sunlounger".
    "bar": ("barstool", "barstools"),
    "lounger": ("sunlounger", "sunloungers"),
    # A laptop's memory is a "SO-DIMM" in most titles.
    "sodimm": ("so-dimm", "so dimm", "sodimms"),
    # What the shops of computers write for a buyer's word: a "Wi-Fi" router, an "M.2" disk, a "LaserJet",
    # a "bar code reader", an "Ultra HD" screen.
    "wifi": ("wi-fi", "wi fi"),
    "m2": ("m.2",),
    "ssd": ("ssds", "solid state", "solid-state"),
    "laser": ("laserjet",),
    "inkjet": ("ink-jet", "officejet", "deskjet"),
    "barcode": ("bar code", "bar-code"),
    "4k": ("uhd", "ultra hd"),
    "uhd": ("4k", "ultra hd"),
    "touchscreen": ("touch screen", "touch-screen", "touch"),
    "motorbike": ("motorcycle",),
    "motorcycle": ("motorbike",),
    "hdd": ("hard drive", "hard disk"),
    # "Fake leather sofa": faux in a title.
    "fake": ("faux", "artificial", "imitation"),
    "ultrawide": ("ultra-wide", "ultra wide"),
    # "Left handed driver": a golf club's title says "Hand:Left", a pair of scissors "Left Hand".
    "handed": ("hand",),
    # An anklet is an "ankle bracelet" in a title, and the other way round.
    "anklet": ("ankle",),
    # The shape of a letter, asked for as one word.
    **{f"{letter}shaped": (f"{letter} shaped", f"{letter}-shaped", f"{letter} shape", f"{letter}-shape") for letter in "acdhjlsuvw"},
    # The letters of a label (`sizes._LETTERS_TYPED`) as the titles write them; the single ones in `_letter_said`.
    "xs": ("x-small", "x small", "extra small", "extra-small"),
    "xl": ("x-large", "x large", "extra large", "extra-large", "xlarge"),
    "xxl": ("2xl", "xx-large", "xx large", "2x-large"),
    "3xl": ("xxxl", "xxx-large", "3x-large"),
    # A neckline, asked for as one word (`concept_understanding._NECKLINES`), as the titles write it.
    "vneck": ("v neck", "v-neck", "v necked", "v-necked"),
    "crewneck": ("crew neck", "crew-neck", "round neck", "round-neck", "roundneck"),
    "rollneck": ("roll neck", "roll-neck", "polo neck", "polo-neck", "turtle neck", "turtle-neck", "turtleneck"),
    "funnelneck": ("funnel neck", "funnel-neck"),
    "scoopneck": ("scoop neck", "scoop-neck"),
    "highneck": ("high neck", "high-neck"),
    "boatneck": ("boat neck", "boat-neck"),
    "cowlneck": ("cowl neck", "cowl-neck"),
    "squareneck": ("square neck", "square-neck"),
    "halterneck": ("halter neck", "halter-neck"),
    "gray": ("grey",),
    "grey": ("gray",),
    # An "animal print" dress is an "Animal Printed" one in a title.
    "print": ("printed",),
    "printed": ("print",),
    # The 160 x 200 cm bed is an "EU king" in a search and a "European King" in the titles.
    "eu": ("european",),
    "euro": ("european",),
    # A child's things by the other names the shops give a child ("boys" and "girls" are a maker's and a song's too).
    "kids": ("childrens", "children's", "children", "child's", "kid's", "junior", "juniors", "youth", "toddler", "toddlers"),
    "childrens": ("children's", "children", "child's", "kids", "kid's", "junior", "juniors", "youth", "toddler", "toddlers"),
} | {typed: (said,) for typed, said in (pair.split() for pair in ("colour color", "color colour"))}
# Whom a thing is made for, as a buyer types it and as the titles say it: "mens watch" missed "Men's
# Watch" and "Gents Watch" and answered with every watch, a ladies' one second (found on 2026-12-26 with
# the categories' pages). What a buyer may type : what a title says ("Men's" is read by "men"; "man" and
# "lady" are looked for only as typed, "Iron Man" being no men's T-shirt).
_AUDIENCES = (
    ("men mens men's man mans man's gents gent's gent gentlemen gentlemens gentlemen's male", "men mens gents gentlemen gentleman male unisex"),
    ("women womens women's woman womans woman's ladies ladys lady lady's female", "women womens ladies female unisex"),
    ("kids kid kid's children childrens children's child childs child's", "kids kid children childrens junior juniors"),
    ("junior juniors junior's youth youths", "junior juniors youth youths kids kid children childrens"),
    ("boys boy boy's", "boys boy"),
    ("girls girl girl's", "girls girl"),
    ("toddler toddlers toddler's infant infants", "toddler toddlers infant infants"),
)
_AUDIENCE_FORMS = {typed: tuple(said.split()) for typing, said in _AUDIENCES for typed in typing.split()}
# The words that ask for a child's: of what is worn, only what says it is a child's answers them (`_for_whom_asked`).
_ASK_FOR_A_CHILDS = frozenset(typed for typing, _said in _AUDIENCES[2:] for typed in typing.split())
# The kinds made for women or for men unless a title says otherwise: "womens dress" is every dress that
# is no girl's, though one title in twenty says so.
_KINDS_FOR = {
    "women": frozenset({"dress", "skirt", "handbag", "leggings", "jumpsuit", "makeup", "nail_polish", "epilator",
                        "necklace", "earrings", "ring", "bracelet"}),
    # A golf club says "Women's", "Ladies" or "Junior", and nothing when it is a man's.
    "men": frozenset({"suit", "waistcoat", "cufflinks", "electric_shaver", "golf_club", "golf_driver", "fairway_wood", "golf_hybrid",
                      "golf_irons", "golf_wedge", "golf_chipper", "putter", "golf_set", "golf_glove"}),
}
_A_CHILD = r"boys?(?!\s+lie\b)|girls?|kids?|juniors?|children|childrens|baby(?!\s+(?:blue|pink|blades?))|toddlers?|infants?|dolls?|dogs?|pets?"
_SAYS_ANOTHER = {
    # What only the other wears says it too: "mens swimwear" had a bikini second.
    "women": rf"men|mens|gents|gentlemen|male|homme|uomo|swim\s?(?:shorts?|trunks?)|{_A_CHILD}",
    "men": rf"women|womens|ladies|female|femme|donna|bikinis?|tankinis?|swimsuits?|camis?|camisoles?|bras?|bralettes?|night(?:ie|dress|gown)s?|{_A_CHILD}",
    "boys": r"girls?",
    "girls": r"boys?",
}
# A perfume says it in words of its own, "Pour Femme", "Hugo Man", "Potion For Him": of 3,120 perfumes 56 said women or
# ladies, some 190 more a word that says the same (the catalogue of 26 December 2026).
_PERFUMES = frozenset({"perfume", "eau_de_parfum", "eau_de_toilette"})
_PERFUME_IS_FOR = {
    "women": r"femme|woman|donna|lady|miss|girl|for\s+her",
    "men": r"homme|man|uomo|for\s+him|bad\s+boy|mr\.?\s+burberry|aftershaves?|after[\s-]shaves?",
}


def _made_for(word: str, kind: str) -> str:
    """The rest of an audience word's pattern for a kind made for it: a text that says no other; and
    for a perfume, the words a perfume says it by."""
    for audience, said in _PERFUME_IS_FOR.items():
        if kind in _PERFUMES and audience in _AUDIENCE_FORMS.get(word, ()):
            return rf"|(?<!\w)(?:{said})(?!\w)"
    for audience, kinds in _KINDS_FOR.items():
        if kind in kinds and audience in _AUDIENCE_FORMS.get(word, ()):
            return rf"|\A(?!.*(?<!\w)(?:{_SAYS_ANOTHER[audience]})(?!\w))"
    for child, other in (("boys", "girls?"), ("girls", "boys?")):
        if child in _AUDIENCE_FORMS.get(word, ()):
            # What is for children is for a boy, unless its title says a girl's alone.
            return rf"|\A(?!.*(?<!\w){other}(?!\w)).*(?<!\w)(?:kids?|child|children|childrens|juniors?|youths?)(?!\w)"
    return ""
# Two words that say one thing together, read side by side: "small double" is a size of its own
# (4 ft), "rose gold" a metal, "semi flush" a way to hang a light.
# A computer's memory and disk, as a title says them after their number.
_MEMORY_RE = re.compile(r"^\d+(?:\.\d+)?(?:gb|tb)$")
_WIFI_RE = re.compile(r"^[4-8]e?$")
# Makers' lines told apart by a number after their name.
_LINES_BY_NUMBER = frozenset({"ryzen", "ultra"})
# A number that is not the tail of another: "8tb" is no "1.8TB", "5g" no "2.5G".
_NO_DECIMALS_TAIL = r"(?<!\d\.)"
_MEMORY_SAID = {
    "ram": r"ram|memory|(?:lp)?ddr\d\w*",
    "memory": r"ram|memory|(?:lp)?ddr\d\w*",
    "ssd": r"ssd|nvme|solid state(?: drive)?|storage",
    "storage": r"storage|ssd|nvme|hdd|emmc|ufs|rom|flash",
    "hdd": r"hdd|hard drive|storage",
}
# The kinds whose own number it is.
_MEMORY_KINDS = frozenset({"ram_memory", "storage_drive", "memory_card", "usb_flash_drive"})
# What only some titles of a kind say in the search's words and the rest in the names of their makers'
# lines: a winter tyre is an "UltraGrip", a "Blizzak" or an "Alpin", an all-season one a "CrossClimate" or
# a "Quatrac", a run flat one an "SSR" or a "ZP". "Winter tyres" answered with all 5,945 car tyres (found
# on 2026-12-26 with the categories' pages). Read from the names of the 9,581 tyres of the catalogue,
# maker by maker. "Summer" is said by one maker's alone: a tyre whose name says neither of the others.
_WINTER_LINES = (
    r"winter|wintrac|wintersaf|wintech|snow|snovanis|(?<!\w)ice(?!\w)|i\*(?:cept|pike|ce)(?!\w)|ice\s?(?:contact|guard)|x-ice|"
    r"alpin(?!\w)|krisalp|transalp|blizzak|ultra\s?grip|viking\s?contact|hakkapeliitta|observe|arctic|nord-trac|"
    r"(?<!\w)polaris|(?:speed|master|van)-grip|sottozero|(?<!\w)nordic|kristall|(?<!\w)frigo|eskimo|winspike|winguard|(?<!\w)(?:mw\d\d|wy01|w\.drive)(?!\w)"
)
_ALL_SEASON_LINES = (
    r"all[\s-]*seasons?|(?:4|four|cross|multi)[\s-]*seasons?|seasonproof|crossclimate|weather\s?control|all[\s-]weather|quadraxer|quatrac|"
    r"quartaris|(?<!\w)celsius|(?:kinergy|solus|portran|transpro|activan|bluearth|geolandar cv)[\s-]*4s|flexclimate|(?<!\w)vector 4|"
    r"econodrive as|(?:vantra|ion) st as\d?|(?<!\w)a/s(?!\w)|fourtech|multicontrol|navigator|(?<!\w)mh22(?!\w)"
)
_ALL_TERRAIN_LINES = (
    r"(?:all|trail)[\s-]?terrain|(?<!\w)a/t|(?<!metric )(?<!\w)(?:x-|ma-)?at(?:[\s-]?\d{1,3}\w{0,2})?(?!\w)|(?<!\w)atr(?!\w)"
)
_MUD_LINES = r"mud[\s-]?(?:terrain|star)|(?<!\w)m/t|(?<!\w)(?:ma-)?mt(?:[\s-]?\d{1,3}\w{0,2})?(?!\w)|bighorn"
# A garden's table and chairs are sold as a set of many names; a table alone says none of them, nor is it what
# a set comes "with".
_GARDEN_SET_NAMES = (
    r"(?:dining|bistro|patio|furniture|table|seater|piece)\s+(?:[\w-]+\s+){0,2}sets?(?!\w)|"
    r"tables?\s*(?:and|&|\+)\s*(?:\d+\s+)?(?:[\w-]+\s+)?chairs?|chairs?\s*(?:and|&|\+)\s*tables?"
)
# A dining set is a dining, kitchen or bar table sold with what one sits on: "Dining Table & 4 Black Chairs", "Compact
# Folding Dining Set"; a "Coffee Table Set" is none.
_DINING_SET_NAMES = (
    r"\A(?!.*(?<!\w)(?:coffee|dressing|side|lamp|nest|console)(?!\w))(?=.*(?<!\w)(?:dining|kitchen|breakfast|bar)(?!\w))"
    r".*(?:(?<!\w)(?:dining|kitchen|breakfast)\s+(?:[\w-]+\s+){0,2}sets?(?!\w)"
    r"|tables?\s*(?:and|&|\+|with)\s*(?:\d+\s+)?(?:[\w-]+\s+){0,3}(?:chairs?|stools?|bench(?:es)?)(?!\w))"
)
_LINES_OF_A_KIND = {
    # A wedge by its loft, which every title says and only a child's by its name ("Loft:56.10, S-Grind").
    ("golf_wedge", "sand"): r"(?<!\w)sand(?!\w)|loft\W{0,3}5[4-8](?!\d)",
    ("golf_wedge", "lob"): r"(?<!\w)lob(?!\w)|loft\W{0,3}(?:59|6\d)(?!\d)",
    ("golf_wedge", "gap"): r"(?<!\w)(?:gap|approach)(?!\w)|loft\W{0,3}(?:49|5[0-3])(?!\d)",
    ("golf_wedge", "pitching"): r"(?<!\w)pitching(?!\w)|loft\W{0,3}4[4-8](?!\d)",
    ("table", "dining-set"): _DINING_SET_NAMES,
    ("garden_furniture", "table-and-chairs"): _GARDEN_SET_NAMES,
    ("garden_furniture", "table"): (
        # "Garden Table with Parasol Hole - Only 2Pcs Black Chairs" is the two chairs.
        r"\A(?!.*(?<!\w)(?:sets?|bistro|only \d+ ?pcs)(?!\w))(?:(?!(?<!\w)(?:with|for)(?!\w)).)*(?<!\w)tables?(?!\w)"
    ),
    ("garden_furniture", "bistro"): r"bistro\s+(?:[\w-]+\s+)?(?:sets?|tables?|chairs?)(?!\w)",
    # A wardrobe is single, double or triple by its doors, which is how its shops write it.
    ("wardrobe", "single"): r"(?<!\w)(?:single(?!\w)|(?:1|one)[\s-]?doors?(?!\w))",
    ("wardrobe", "double"): r"(?<!\w)(?:double(?!\w)|(?:2|two)[\s-]?doors?(?!\w))",
    ("wardrobe", "triple"): r"(?<!\w)(?:triple(?!\w)|(?:3|three)[\s-]?doors?(?!\w))",
    ("network_card", "wifi"): r"(?<!\w)wi[\s-]?fi(?!\w)|wlan|wireless|802\.11",
    ("tyres", "winter"): _WINTER_LINES,
    ("tyres", "all-season"): _ALL_SEASON_LINES,
    ("tyres", "all-weather"): _ALL_SEASON_LINES,
    ("tyres", "4-season"): _ALL_SEASON_LINES,
    ("tyres", "four-season"): _ALL_SEASON_LINES,
    ("tyres", "summer"): rf"\A(?=.*summer)|\A(?!.*(?:{_WINTER_LINES}|{_ALL_SEASON_LINES}))",
    ("tyres", "all-terrain"): _ALL_TERRAIN_LINES,
    ("tyres", "mud-terrain"): _MUD_LINES,
    ("tyres", "mud"): _MUD_LINES,
    ("tyres", "off-road"): rf"{_ALL_TERRAIN_LINES}|{_MUD_LINES}",
    ("tyres", "run-flat"): r"run[\s-]?flat|(?<!\w)(?:rft|zps?|ssr|rof|emt|hrs|xrp|driveguard)(?!\w)",
    # A "document scanner" is any that reads no bar codes, few titles saying the word.
    ("scanner", "document"): (
        r"document|\A(?!.*(?:bar[\s-]?code|(?<!\w)[12]d(?!\w)|(?<!\w)(?:ls|ds|li)\d{4}|datalogic|honeywell|zebra|(?<!\w)handheld))"
    ),
    # A van tyre's size ends in C ("195/75 R16C") or its load is said twice ("107/105R").
    ("tyres", "van"): r"(?<!\w)van(?!\w)|\dr\d{2}c(?!\w)|(?<![\w/])\d{2,3}/\d{2,3}\s?[npqrsth](?!\w)",
}
_WORD_PAIRS = frozenset(
    tuple(pair.split())
    for pair in """
    small double|small single|super king|semi flush|rose gold|white gold|yellow gold|antique brass|stainless steel
    |faux leather|memory foam|reflex foam|open coil|solid wood|solid oak|stained glass|smoked glass|high back
    |dark grey|light grey|high sleeper|mid sleeper|medium firm|extra firm|living room|dining room
    |new balance|new era|new look|new rock
    |flat feet|wide feet|bad back|back pain|neck pain|knee pain|hard floors|pet hair|sensitive skin|sensitive ears|side sleeper|side sleepers
    |front sleeper|front sleepers|heavy person|heavy people
    |european king|european double|european single|euro king|euro double|euro single|eu king|eu double|eu single
    """.replace("\n", "").split("|")
    if len(pair.split()) == 2
) | TONES_OF_A_COLOUR
# Of these, the pairs whose words are read apart where no product of the kind says them together: "solid
# oak table" is then one that says both, and "dark grey" a grey one, the page naming what it could not
# match. A size, a metal or "high back" is itself or nothing.
_PAIRS_READ_APART = frozenset(
    tuple(pair.split())
    for pair in """
    semi flush|antique brass|stainless steel|faux leather|memory foam|reflex foam|open coil|solid wood|solid oak
    |stained glass|smoked glass|dark grey|light grey|extra firm
    """.replace("\n", "").split("|")
    if len(pair.split()) == 2
) | TONES_OF_A_COLOUR
# Of leather, the words that say it is, and those that ask for what is none.
_REAL = frozenset({"real", "genuine"})
_FAUX = frozenset("faux fake vegan pu pvc imitation synthetic artificial bonded eco effect look".split())
# The bed sizes whose name another size's holds: a "double" is no "small double", a "king" no
# "super king", unless the search says so. Nor is it the European one, 10 cm wider: "king size
# mattress" opened with a 160 x 200 cm one, though its shop had the 150 x 200 cm one of a British bed
# (found on 2026-12-26). And a "firm" mattress is no "medium firm" one.
_NOT_AFTER = {
    "double": ("small", "european", "euro", "eu"),
    "single": ("small", "european", "euro", "eu"),
    "king": ("super", "european", "euro", "eu"),
    "firm": ("medium",),
}
# The white a light gives is none of its own: "LED Downlight 12W Cool White in Black" was the Recommended of "White downlights" (1 January 2027).
# "Soft white" and "natural white" are a shade's or a base's own.
_WHITE_LIGHT = ("cool", "warm", "daylight", "day", "neutral")
# Of these the light is all there is to be white.
_LIGHT_ALONE = frozenset({"strip", "strips", "tape", "rope", "string", "fairy", "bulb", "bulbs"})
_GIVE_LIGHT = frozenset({"lamp", "ceiling_fan", "torch", "head_torch", "work_light"})
_BED_SIZES = frozenset({"single", "double", "king", "queen", "twin"})
# What a title says right after a word and so says another thing with it: the "emerald cut" of a
# diamond is no emerald, a dress of "long sleeves" no long dress, a mattress with a "soft quilted
# cover" no soft one. Asked together, they are read together ("long sleeve dress"). By word: what
# follows it, and the kinds it is read so for (all, when none are named).
_NOT_THEN: dict[str, tuple[str, frozenset[str]]] = {
    # And so is its name before another stone: "Emerald Lab-Grown Blue Sapphire Line Bracelet", the Recommended of "Emerald bracelets".
    "emerald": (
        r"cuts?|(?:(?:lab[\s-]?grown|natural)[\s-]+)?(?:(?:sky|royal|light|deep|blue|pink|yellow)[\s-]+)*(?:sapphires?|rub(?:y|ies)|topaz|tanzanites?|amethysts?"
        r"|aquamarines?|morganites?|moissanites?)",
        frozenset(),
    ),
    "long": ("sleeves?|sleeved", frozenset({"dress", "skirt", "jumpsuit", "coat"})),
    "short": ("sleeves?|sleeved", frozenset({"dress", "skirt", "jumpsuit", "coat"})),
    "soft": ("quilted|cool|touch|finish|covers?|knit|sprung", frozenset({"mattress"})),
    "medium": ("firm|soft", frozenset({"mattress"})),
    "black": ("friday", frozenset()),
    # "Rattan Pendant Light for Dining Room, Reading Corner & Bedroom", 15 of the 43 of the page "Reading lamps", and its Recommended.
    "reading": ("corners?|nooks?|rooms?|areas?|spaces?|chairs?", frozenset({"lamp"})),
    # "Boys Lie" is a women's label: its cap was the Recommended of "boys hat" (the live site, 28 December 2026).
    **{word: ("lie", frozenset()) for word in _ASK_FOR_A_CHILDS},
    **NOT_OF_IT,
}
# A name of a kind that a title may say of another of the kind, for the way it shines: an "Uplight/Downlight Wall
# Light", a "Downlight Lantern", a "table lamp, black, downlight" is a wall light, a lantern, a table lamp, never a downlight.
# Of the 222 answers of "downlight" 20 were so, three of the first four of "black downlight" (look 145, 29 December 2026). So a
# product whose own title names one of these is none of that name, unless the search names it too ("downlight wall light"):
# by name, what a title says, and the search's words that name one of them.
_NAME_YIELDS_TO: dict[str, tuple[str, frozenset[str]]] = {
    "downlight": (
        r"wall[\s-]+(?:lights?|lamps?|lanterns?)|lanterns?|table[\s-]+lamps?|floor[\s-]+lamps?|step[\s-]+lights?|uplights?"
        r"|up[\s-]*(?:and|&|/)?[\s-]*down[\s-]*lights?",
        frozenset({"wall", "lantern", "lanterns", "table", "floor", "step", "uplight", "uplights", "up"}),
    ),
}
# Where a search's words are looked for: the fields that name this one product. The
# keywords and description are marketing text each merchant writes its own way, and a
# shop's shelf is shared by many products and joins kinds together ("Floor & Table
# Lamps", "Kitchen & Dining", "Garden Furniture Sets"): measured on the third real feed
# (2026-10-16), "floor lamp" listed table lamps from that shelf, "dining table" bar
# tables, and "rattan garden furniture set" single chairs. The kind itself is still
# read from the shelf; only the search's further words are not.
_FILTER_FIELDS = ("title", "product_type", "brand", "for_whom")
# Where the word naming a sub-kind is read with the name it qualifies ("floor lamp").
_KIND_PHRASE_FIELDS = ("title", "product_type")
# Where what a product is not is read (`_FilterUnit.unless`): its own title.
_TITLE_ALONE = ("title",)
_BRAND_ALONE = ("brand",)
# Whom the shop sells to, where the title says nobody (`shops_for`).
_ITS_SHOP_S = ("for_whom",)
_SCOPES = (_FILTER_FIELDS, _KIND_PHRASE_FIELDS, _TITLE_ALONE, _BRAND_ALONE, _ITS_SHOP_S)
# The kinds whose titles say a model and a size, hardly ever their own name: a word typed before the name
# is one of the title's ("suv tyres", "studded tyres"), never the name of a part of the kind. So with games, whose
# titles are their names ("dark souls ps5", "call of duty xbox").
_NAMED_BY_A_MODEL = frozenset({"tyres", "motorcycle_tyres", "quad_tyres", *GAMES_KINDS})


@dataclass(frozen=True)
class _FilterUnit:
    """One thing a search asks of every product: a word, or a count with its noun."""

    # The buyer's own words, as the page quotes them.
    display: str
    # The feed-language filters it stands for.
    terms: tuple[str, ...]
    pattern: re.Pattern[str]
    # A spec ("1.7l"), a count with its noun ("3 seater") or a preference the lexicon
    # knows ("wireless", "grey", "kids"): something a product either is or is not.
    # Any other word may be the buyer's own phrasing ("pc", "zoom", "home").
    known: bool = False
    # Which text it is read in: the fields that say what a product is, or only its
    # title and type, for a word naming a sub-kind with the kind's name.
    fields: tuple[str, ...] = _FILTER_FIELDS
    # Whether it says which of the kind is meant ("dressing" of "small dressing table", "table" of
    # "rechargeable table lamp", "chandelier"): the last a search that asks too much gives up.
    names: bool = False
    # What a title says of a product that is not one, whatever its type says: a "Small Double Bed" on
    # the "Double Beds" shelf is no double, unless its title says double beside it too.
    unless: re.Pattern[str] | None = None
    # Whether a product matching it carries one of the forms of its words: not so for the lines of a
    # kind (`_LINES_OF_A_KIND`), nor for a dress whose title says no one it is for (`_made_for`).
    by_words: bool = True
    # The word beside the kind's name, in the product's title or its shop's type ("Floor Lamps"): a
    # product that says it so carries it too.
    beside: re.Pattern[str] | None = None
    # For a colour (`title_colours.COLOURS`), all the words of the search: a maker's name says no colour of what it makes, unless
    # the search names the maker.
    a_colour_among: frozenset[str] = frozenset()
    # Of what is worn, the first colour a title names (`title_colours.first_colours`).
    first_colour: bool = False
    # Another name of the kind which, when the product's own title says it, the product is in place of this one
    # (`_NAME_YIELDS_TO`): a "Downlight Lantern" is a lantern.
    yields_to: re.Pattern[str] | None = None
    # All the words of the search, for a word that a maker's longer name does not say of what it makes (`_said_of_no_maker`).
    no_makers: frozenset[str] = frozenset()


# Words that say what a product has or is made of, never which kind of it it is: they
# are read anywhere in what identifies the product, not as a sub-kind with the kind's
# name ("bluetooth earbuds" are earbuds that are Bluetooth, wherever the title says so).
# The lexicon's preference words (`get_qualifiers`) are the same in the buyer's Greek.
# From 2026-12-26 with the finishes, cloths, woods, colours and shapes a title says anywhere: "Wall
# light, brass" was no "brass wall light", nor "3 Seater Sofa in Navy" a "navy sofa".
_PROPERTY_WORDS = frozenset(
    """
    bluetooth usb led solar rechargeable foldable folding adjustable outdoor indoor
    wooden wood glass metal steel stainless velvet fabric rattan wicker plastic bamboo
    oak pine marble wifi hdmi rgb automatic manual mini small tall round square
    brass antique chrome copper nickel bronze crystal ceramic concrete acrylic mirrored
    linen boucle chenille corduroy tweed suede cotton walnut mahogany teak acacia mango
    navy beige cream brown charcoal olive ivory burgundy teal turquoise mustard khaki anthracite
    oval rectangular curved extending extendable swivel upholstered dimmable
    single double king queen
    inkjet thermal mono colour color nvme sata pcie sas external internal optical vertical wired corded
    touchscreen ultrawide 4k uhd qhd oled qled ips rugged handheld flatbed barcode strap dual sim esim
    """.split()
)


# Words whose place decides what they say: "extra", "super" or "light" anywhere in a title is a size, a
# colour or a lamp, "coffee" a colour of wood, a "table" what a lamp hangs over, "beds" a shop's name; so
# before a kind's name they are read only beside it.
_READ_BESIDE_ONLY = frozenset(
    """
    bed beds big clear coffee dark duty extra fast giant hard heavy high huge latest light little long low
    new set short strong super table thick thin tiny warm wide xl xs xxl
    """.split()
)


_LETTERS_OF_A_LABEL = frozenset({"xs", "xl", "xxl"})


@lru_cache(maxsize=1)
def _qualifier_feed_words() -> frozenset[str]:
    return frozenset(
        word
        for qualifier in get_qualifiers()
        if qualifier.english
        for word in qualifier.english.split()
    ) | _PROPERTY_WORDS | frozenset(_AUDIENCE_FORMS)


@dataclass(frozen=True)
class _PricedProduct:
    """One product of a price-first answer, at the cheapest offer PicWise has for it."""

    product: ProviderProduct
    price: float
    # `same_product_key`: a GTIN key, a brand and MPN key, or "".
    key: str
    shops: int
    # All its offers, cheapest first, when it has more than one: its shop's titles name
    # its variants at the shop for the cards shown (`_variant_titles`; owner, 2026-11-19).
    offers: Sequence[ProviderProduct] = ()
    # Its variants another shop sells cheaper, each a card of its own: (the variant, the
    # price, the shop), marked on its card (owner's rule 3, `_cheaper_elsewhere`).
    marks: tuple[tuple[str, str, str], ...] = ()


_FRACTION_ALONE_RE = re.compile(r"^\d{1,2}/(?:2|4|8|16|32|64)$")


def _word_forms(word: str) -> tuple[str, ...]:
    """A filter word with its singular or plural, so "burners" finds "4 Burner Gas BBQ"."""
    if _FRACTION_ALONE_RE.match(word):
        # "3/8 ratchet": the inches a title gives, 3/8".
        return (f"{word}inch", word)
    if len(word) < 3 or any(char.isdigit() for char in word):
        return (word, *_FILTER_WORD_ALIASES.get(word, ()))
    if word in _AUDIENCE_FORMS:
        return tuple(sorted({word, *_AUDIENCE_FORMS[word]}, key=lambda form: (-len(form), form)))
    forms = {word, *_FILTER_WORD_ALIASES.get(word, ())}
    if word.endswith("ies"):
        forms.add(word[:-3] + "y")
    elif word.endswith("es"):
        forms.update({word[:-2], word[:-1]})
    elif word.endswith("s") and not word.endswith("ss"):
        forms.add(word[:-1])
    elif word.endswith("y"):
        forms.update({word + "s", word[:-1] + "ies"})
    else:
        forms.update({word + "s", word + "es"})
    return tuple(sorted(forms, key=lambda form: (-len(form), form)))


# A screen is asked for in whole inches and sold in tenths: "15 inch laptop" found 2 laptops of the 37 with 15.6", "24 inch
# monitor" none of the 57 with 23.8" (26 December 2026). A laptop's, a tablet's and a phone's go by the whole number they
# start with ("17 inch" is 17.3"), a monitor's and a television's by the nearest (26.5" is sold as 27"). A size typed with
# its tenths is that size.
_WHOLE_INCHES_RE = re.compile(r"^(\d{1,3})inch$")
_SCREENS_BY_WHOLE_INCHES = frozenset({"laptop", "tablet", "smartphone", "mobile_phone", "e_reader"})
_SCREENS_BY_NEAREST_INCH = frozenset({"monitor", "television"})


def _screen_of(word: str, kind: str) -> str:
    """The sizes a title may give for a screen of so many inches, as a pattern, or ""."""
    size = _WHOLE_INCHES_RE.match(word)
    if size is None:
        return ""
    inches = int(size.group(1))
    if kind in _SCREENS_BY_WHOLE_INCHES:
        return rf"{inches}(?:\.\d+)?-?inch"
    if kind in _SCREENS_BY_NEAREST_INCH:
        return rf"(?:{inches}(?:\.[0-4]\d*)?|{inches - 1}\.[5-9]\d*)-?inch"
    return ""


# The words that describe and are counted too: "3 light pendant", a "2 set".
_DESCRIBE_AND_ARE_COUNTED = frozenset({"light", "set", "bundle", "twin", "double", "single"})
# What a number is of, and a title seldom says: "180 tall bookcase" is one of 180cm, a "56 degree wedge" a "Loft:56*".
_SAID_OF_A_SIZE = frozenset(
    "deep high tall wide long drop length width height depth diameter waist leg chest collar degree degrees".split()
)


def _never_counted(word: str) -> bool:
    """Is the word after a number none that it counts: a colour, a cloth, a shape, whom the thing is for?"""
    return (
        word in COLOURS or word in _AUDIENCE_FORMS or word in _SAID_OF_A_SIZE
        or word in _DESCRIBING_WORDS and word not in _DESCRIBE_AND_ARE_COUNTED
    )


# What hangs is so wide and so long, and no other way round.
_HUNG = frozenset({"curtains"})
_BED_KINDS = frozenset({"bed", "mattress", "mattress_topper"})
# What the shops sell in sets, where a number of the search says how many: "4 grey dining chairs", "6 wine glasses".
_SOLD_IN_SETS = frozenset({
    "chair", "stool", "bedside_table", "glassware", "dinnerware", "mug", "bowl", "cushion", "pillow", "towels", "candle", "flower_pot",
})
# The parts of one thing, which a number before them counts whatever the kind: a "2 drawer bedside table", a "3 light ceiling light".
_COUNTED_PARTS = frozenset(
    """
    seater seaters seat seats person people man door doors drawer drawers piece pieces pack packs pcs tier tiers shelf shelves burner burners
    light lights lamp lamps way gang step steps panel panels slot slots slice slices port ports zone zones speed speeds hole holes ring rings
    string strings blade blades cup cups place places month months year years pound pounds bit bits key keys button buttons player players
    game games set sets pair pairs hob hobs head heads arm arms leg legs plug plugs socket sockets tone tones
    """.split()
)
_TYRES = frozenset({"tyres", "motorcycle_tyres", "quad_tyres"})
_MOST_IN_A_SET = 24
# The units a buyer leaves out: "60 cooker hood", "55 tv", "16 kettlebell", "sauvage 100".
_UNITS_LEFT_OUT = "cm|mm|inch|kg|g|ml|l|ct|w|v|gb|tb|hz|tog"


_IN_FIGURES = {
    "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "twelve": "12",
}
_IN_WORDS = {figure: name for name, figure in _IN_FIGURES.items()}


def _in_words_too(number: str) -> str:
    """A count as a title may write it: "2 Seater" and "Two Seater"."""
    return rf"(?:{number}|{_IN_WORDS[number]})" if number in _IN_WORDS else number


_A_SIZE_OF_TWO_FIGURES_RE = re.compile(r"^\d{2,4}$")
_SIDES_OF_A_BODY = {"waist": "w", "leg": "l", "chest": "c", "collar": ""}
_WITH_A_WAIST = frozenset({"jeans", "trousers", "shorts", "leggings", "joggers"})
_WAIST_AND_LEG_RE = re.compile(r"^w?(\d{2})[/x]l?(\d{2})$")


def _size_of_a_side(number: str, said: str) -> str:
    """How a title gives a size typed with what it is of: "180 tall" is 180cm, whatever the title says of it; "32 waist" is the waist's
    of `Waist:32"-Leg Length:34"`, or the one size a title gives."""
    size = rf"(?<!\w){_NO_DECIMALS_TAIL}{number}(?:cm|mm|inch|ft|m)?(?!\w)(?!\.\d)"
    if said not in _SIDES_OF_A_BODY:
        return size
    letter = rf"|(?<!\w){_SIDES_OF_A_BODY[said]}{number}(?!\w)" if _SIDES_OF_A_BODY[said] else ""
    # "Width:36"-Length:34"" on trousers is the waist and the leg.
    named = rf"(?<!\w)(?:{ {'waist': 'waist|width', 'leg': 'leg|length|inseam'}.get(said, said)})(?: length| size)?\W{{0,2}}"
    return rf"{named}{number}(?:inch)?(?!\w){letter}|\A(?!.*{named}\d).*{size}"


# The one letter of a label: "Size:L", "- M", "Sand/S", at the end of a title or before its next part.
_LETTER_OF = {"small": "s", "medium": "m", "large": "l"}
_ALSO_BY_THE_LETTER = frozenset({"motorcycle_suit", "moto_helmet", "helmet", "bicycle_helmet"})


def _letter_said(word: str, kind: str) -> str:
    """The ways a title of what is worn may say its size, small, medium or large, as a pattern, or "" of any other word or kind."""
    if word not in _LETTER_OF or not (kind in kinds_worn() or kind in _ALSO_BY_THE_LETTER):
        return ""
    return rf"{word}|(?:size\W{{0,2}}|(?<=[-/\s])\s?){_LETTER_OF[word]}(?=\s*(?:$|[-/|,)]))"


def _counts(word: str, kind: str) -> bool:
    """Is the word how many of a kind sold in sets are asked for: a number, or a "pair" of them?"""
    if kind not in _SOLD_IN_SETS and not (kind == "lamp" and word == "pair"):
        return False
    return word == "pair" or bool(_BARE_NUMBER_RE.match(word)) and 2 <= int(word) <= _MOST_IN_A_SET


def _so_many(figure: str, kind_names: str) -> str:
    """The ways a title says that so many come together: "Set of 4", "4 x", "4 Pack", "2 Grey Velvet Dining Chairs", "Pair of Bar Stools"."""
    number = _in_words_too(figure)
    many = "|".join(name for name in kind_names.split("|") if name.endswith("s"))
    ways = [
        rf"(?:sets?|packs?|pairs?|box|case|bundle)\s+of\s+{number}", rf"{number}\s?x", rf"x\s?{number}",
        rf"{number}[\s-]?(?:packs?|pk|pcs?|pieces?|set)",
    ]
    if figure == "2":
        ways += [r"pairs?(?:\s+of)?", r"twin\s+pack"]
    if many:
        ways.append(rf"{number}(?:\s+(?!drawers?|doors?|tier|way|light|seater)[a-z'-]+){{0,4}}\s+(?:{many})")
    return "|".join(ways)


def _number_said(word: str, kind: str, kind_names: str) -> str:
    """The ways a title may say a number typed by itself, as a pattern, or "" of one that is looked for as typed.

    A set by how many it holds (`_so_many`): the 2 of a "2 Drawer Bedside Table" is no pair of them, and a "pair of" them is a set of 2. A
    size with the unit left out: "55 tv" is 55", "60 cooker hood" 60cm; of what is worn, inches alone (a 40mm belt is no size 40)."""
    if _counts(word, kind):
        return _so_many("2" if word == "pair" else word, kind_names)
    if not kind or not _BARE_NUMBER_RE.match(word) or kind in _TYRES:
        return ""
    screen = _screen_of(f"{word}inch", kind) if 5 <= int(word) <= 120 else ""
    if screen:
        return rf"{screen}|{word}"
    if len(word) < 2:
        return ""
    return rf"{word}(?:{'inch' if kind in kinds_worn() else _UNITS_LEFT_OUT})?"


def _part_counted(reading: ConceptReading) -> tuple[str, str]:
    """The number right before a kind's name that begins with a part it counts, and the part: "3 drawer chest"; or two empty ones."""
    tokens, head = list(reading.tokens), list(reading.concept_words)
    if len(head) < 2 or head[0] not in _COUNTED_PARTS:
        return "", ""
    for at in range(1, len(tokens)):
        if tokens[at : at + len(head)] == head and (_BARE_NUMBER_RE.match(tokens[at - 1]) or tokens[at - 1] in _IN_FIGURES):
            return tokens[at - 1], head[0]
    return "", ""


def _a_size_before_a_name(terms: tuple[str, ...], reading: ConceptReading) -> bool:
    """Is it a number with the word right before the kind's name, which may be of the name: "24 mountain bike" is a mountain bike of 24"?"""
    if len(terms) != 2 or not _BARE_NUMBER_RE.match(terms[0]) or terms[1] in _COUNTED_PARTS or not reading.concept_words:
        return False
    tokens, head = list(reading.tokens), list(reading.concept_words)
    return any(tokens[at : at + len(head)] == head and tokens[at - 1] == terms[1] for at in range(1, len(tokens)))


def _numbers_apart(
    reading: ConceptReading, filters: tuple[str, ...], eligible_fields: tuple[dict[str, str], ...]
) -> frozenset[tuple[str, str]]:
    """The numbers of a search with the word after each in its filters, where the number says nothing of it: the kind's name stood
    between them ("55 tv black", "size 9 trainers white"), the word is of that name ("24 mountain bike") or a maker's ("55 samsung tv")."""
    after = {*reading.words_after_name, *reading.need_words}
    return frozenset(
        (word, following)
        for word, following in zip(filters, filters[1:])
        if _BARE_NUMBER_RE.match(word) and following.isalpha() and (
            following in after and word not in after
            or following in reading.name_words
            or following not in _COUNTED_PARTS and following in _catalogue_brand_names(eligible_fields)
        )
    )


def _kind_name_pattern(concept_id: str) -> str:
    """The names of a kind as one alternation, each with its plural."""
    concept = get_product_concepts_by_id().get(concept_id)
    names = concept.english if concept is not None else ()
    alternatives: set[str] = set()
    for name in names:
        words = name.split()
        if not words:
            continue
        for last in _word_forms(words[-1]):
            alternatives.add(r"[\s-]+".join(re.escape(word) for word in words[:-1] + [last]))
    return "|".join(sorted(alternatives, key=lambda form: (-len(form), form)))


def _kind_modifier(reading: ConceptReading, brand_words: frozenset[str]) -> str:
    """The word naming a sub-kind: typed right before the product's name, and neither
    a brand, a number, a spec nor a preference the lexicon knows ("floor lamp",
    "dining table", "standing desk"), or "" when there is none."""
    tokens = list(reading.tokens)
    head = list(reading.concept_words)
    if not head or reading.concept_id in _NAMED_BY_A_MODEL:
        return ""
    start = next(
        (index for index in range(len(tokens)) if tokens[index : index + len(head)] == head),
        -1,
    )
    if start <= 0:
        return ""
    word = tokens[start - 1]
    if (
        word not in reading.filters
        or reading.filter_sources.get(word, word) != word
        or any(char.isdigit() for char in word)
        or word in brand_words
        or word in _qualifier_feed_words()
        or word in {spec.token for spec in reading.specs}
    ):
        return ""
    if start >= 2 and _BARE_NUMBER_RE.match(tokens[start - 2]) and (
        word in _COUNTED_PARTS or not _counts(tokens[start - 2], reading.concept_id or "")
    ):
        # "3 seater sofa": the word is the noun of a count, read with its number; in "4 dining chairs" the chairs are counted.
        return ""
    return word


def _unless(word: str, kind: str = "") -> re.Pattern[str] | None:
    for audience, said in _SAYS_ANOTHER.items():
        if audience in _AUDIENCE_FORMS.get(word, ()):
            # "Ted Baker aftershave" had "Original Woman" in it: a perfume says whose it is in words of its own.
            if kind in _PERFUMES and audience in _PERFUME_IS_FOR:
                said = f"{said}|{_PERFUME_IS_FOR['men' if audience == 'women' else 'women']}"
            # A shop's "Womens Shorts" shelf holds "Mens Black Training Shorts" too: the title decides.
            return re.compile(rf"(?<!\w)(?:{said})(?!\w)", flags=re.IGNORECASE)
    if word not in _NOT_AFTER:
        return None
    return re.compile(rf"(?<!\w)(?:{'|'.join(_NOT_AFTER[word])})[\s-]+{word}(?!\w)", flags=re.IGNORECASE)


def _yields_to(word: str, filters: tuple[str, ...]) -> re.Pattern[str] | None:
    """The other names of the kind a product's title may say, by which it is not one of `word` (`_NAME_YIELDS_TO`); None
    for a word that yields to none, or when the search names one of them itself."""
    said, named = _NAME_YIELDS_TO.get(word, ("", frozenset()))
    if not said or named & set(filters):
        return None
    return re.compile(rf"(?<!\w)(?:{said})(?!\w)", flags=re.IGNORECASE)


def _line_of_a_kind(kind: str, word: str, following: str) -> tuple[str, int]:
    """The pattern of a kind's lines a search's word names (`_LINES_OF_A_KIND`), "winter", or two words
    side by side, "all season" and "run flat", and how many of its words it takes."""
    if not kind:
        return "", 0
    both = _LINES_OF_A_KIND.get((kind, f"{word}-{following.rstrip('s')}")) if following else None
    if both:
        return both, 2
    return _LINES_OF_A_KIND.get((kind, word), ""), 1


_PACK_WORDS = frozenset({"set", "sets", "pack", "packs"})
_COUNTED_WITH_ITS_COLOUR = frozenset({"chair", "chairs", "stool", "stools", "bench", "benches"})
_SEATS = frozenset({"seater", "seaters", "seat", "seats", "person"})
_SEAT_SETS = frozenset({"table", "garden_furniture"})


def _pack_pattern(number: str, kind_names: str) -> re.Pattern[str]:
    """How a title says that so many come together: "Set of 4", "(4 Pack)", "4 x", "x4", "4 Dining
    Chairs", "4pcs"; and of two, "Pair of Dining Chairs"."""
    pair = r"|pairs?\s+of(?!\w)" if number == "2" else ""
    number = _in_words_too(number)
    many = rf"|{number}[\s-]+(?:\w+[\s-]+){{0,2}}(?:{kind_names})(?!\w)" if kind_names else ""
    return re.compile(
        rf"(?<!\w)(?:(?:sets?|packs?|bundles?)\s+of\s+{number}(?!\w){pair}"
        rf"|{number}[\s-]*(?:x|pcs?|pieces?|packs?|sets?)(?!\w)|x\s*{number}(?!\w){many})",
        flags=re.IGNORECASE,
    )


# "Non", "not", "no" and "without" before a word of the search say that the product is not so, or has none.
_NOT_SO = frozenset({"non", "not", "no", "without"})
# A child under three, as a search says it and as a title does: what is small is not for it (a miniature stood first for "toys for
# 1 year old", look 121 of 27 December 2026), so only a toy that says it is for the smallest answers.
_UNDER_THREE_ASKED_RE = re.compile(
    r"(?<!\w)(?:(?:1|2|one|two) years?|\d{1,2} months?|toddlers?|infants?|newborns?|bab(?:y|ies))(?!\w)", flags=re.IGNORECASE
)
_FOR_THE_SMALLEST_RE = re.compile(
    r"(?<!\w)(?:for (?:a |your |the )?bab(?:y|ies)|baby'?s? (?:toys?|rattles?|gym|walkers?|teethers?|sensory|activity|comforters?|play)|toddlers?|"
    r"infants?|newborns?|nursery|my first|(?:0|3|6|9|10|12|18|24)\s*(?:m|months?)\+?|(?:1|2|one|two)\s*\+?\s*years?|ages?\s*[012]\+?)(?!\w)",
    flags=re.IGNORECASE,
)


def _for_whom_asked(
    units: tuple[_FilterUnit, ...],
    members: list[tuple[ProviderProduct, dict[str, str]]],
    haystacks: list[dict[tuple[str, ...], str]],
    concept_id: str,
    tokens: tuple[str, ...],
) -> tuple[list[tuple[ProviderProduct, dict[str, str]]], list[dict[tuple[str, ...], str]]]:
    """The products of a search without those whose title says they are for somebody else, or the opposite of what is asked.

    "Womens winter coat" had shown a man's puffer coat and "mens gilet" a lady's, none having every word: a title that says the other
    is never the answer, one that says nobody may be. What a child wears says so: "kids jacket" with none for a child is none, not
    the grown-ups'; and a toy for a child under three says so too."""
    concept = get_product_concepts_by_id().get(concept_id)
    worn = concept_id == "belt" or concept_id in kinds_worn()
    tests: list[Callable[[dict[tuple[str, ...], str]], bool]] = []
    for unit in units:
        word = unit.terms[0]
        if worn and word in _ASK_FOR_A_CHILDS and len(unit.terms) == 1:
            tests.append(lambda haystack, unit=unit: _carries(unit, haystack))
        elif unit.unless is not None and (word in _AUDIENCE_FORMS or word in _NOT_SO):
            tests.append(
                lambda haystack, unit=unit: not unit.unless.search(f"{haystack.get(_TITLE_ALONE, '')} {haystack.get(_ITS_SHOP_S, '')}")
                or bool(unit.pattern.search(haystack.get(_TITLE_ALONE, "")))
            )
    if concept is not None and "toy" in (concept_id, *concept.broader) and _UNDER_THREE_ASKED_RE.search(" ".join(tokens)):
        tests.append(lambda haystack: bool(_FOR_THE_SMALLEST_RE.search(haystack.get(_TITLE_ALONE, ""))))
    if not tests:
        return members, haystacks
    kept = [(row, haystack) for row, haystack in zip(members, haystacks) if all(test(haystack) for test in tests)]
    return [row for row, _haystack_kept in kept], [haystack for _row, haystack in kept]


# A colour that is one by itself, and the family people type after it: "navy blue jumper" is "Jumper - Navy" in a shop's title,
# "olive green" is olive (the live site, 28 December 2026: "could not match: blue", under 28 navy jumpers).
_OF_THE_FAMILY = {
    "navy": frozenset({"blue"}),
    "teal": frozenset({"blue", "green"}),
    "turquoise": frozenset({"blue", "green"}),
    "charcoal": frozenset({"grey", "gray", "black"}),
    "anthracite": frozenset({"grey", "gray", "black"}),
    "olive": frozenset({"green"}),
    "khaki": frozenset({"green"}),
    "mint": frozenset({"green"}),
    "burgundy": frozenset({"red"}),
    "mustard": frozenset({"yellow"}),
    "lilac": frozenset({"purple"}),
    "ivory": frozenset({"white"}),
    "cream": frozenset({"white"}),
}


def _one_colour(filters: tuple[str, ...], sources: dict[str, str]) -> tuple[tuple[str, ...], dict[str, str]]:
    """The filters without the family typed after a colour of its own name, which the page then quotes with it: "navy blue"."""
    kept: list[str] = []
    said = sources
    for word in filters:
        if kept and word in _OF_THE_FAMILY.get(kept[-1], ()):
            said = {**said, kept[-1]: f"{said.get(kept[-1], kept[-1])} {said.get(word, word)}"}
            continue
        kept.append(word)
    return (tuple(kept), said) if len(kept) < len(filters) else (filters, sources)


def _filter_units(
    filters: tuple[str, ...],
    sources: dict[str, str],
    *,
    spec_values: frozenset[str] = frozenset(),
    modifier: str = "",
    kind_names: str = "",
    name_words: tuple[str, ...] = (),
    apart: frozenset[tuple[str, str]] = frozenset(),
    kind: str = "",
    colours_in_turn: bool = False,
    part_counted: tuple[str, str] = ("", ""),
    named_as: tuple[str, ...] = (),
) -> tuple[_FilterUnit, ...]:
    """The search's filters as whole words, each found in a product's text or not.

    Price first lists every product that carries the filters, so a filter decides what
    is in the answer and not only its order, and readings loose enough for a ranking
    are not loose enough for that:
    - a filter is matched as a whole word, with its singular or plural: "set" is not
      found in "settee", nor "light" in "lightweight";
    - a count is read with the noun after it: "3 seater", "4 burners". The "3" alone is
      found in any dimension and narrows nothing. "4+1 Burner" counts as 4 burners;
    - a number counts no colour, cloth or person: "size 9 white trainers" and "55 black tv" are a size and a colour
      (`_never_counted`), nor what stands on the other side of the kind's name (`apart`);
    - the word typed right before the kind's name (`modifier`, from `_kind_modifier`) is read
      anywhere in the product's own title, or with the kind's name after it in its shop's type:
      "floor lamp" is not a table lamp on a "Floor & Table Lamps" shelf. Until 2026-12-26 it was
      read only beside the name, and "gucci perfume", "amd motherboard" and "chronograph watch" missed
      the shops' "Gucci Bloom Eau de Parfum", "B650 AMD Socket AM5 ATX" and "Chronograph Men's Watch";
    - "set" followed by "of" is the size of a pack: "set of 4 dining chairs" (its "of" is no
      filter) are the chairs sold four together, however the title says it;
    - two words that say one thing (`_WORD_PAIRS`) are read side by side, but for those in `apart`; and "navy blue" is navy;
    - with `colours_in_turn`, a colour is the first of those the title names.
    """
    filters, sources = _one_colour(filters, sources)
    units: list[_FilterUnit] = []
    index = 0
    while index < len(filters):
        word = filters[index]
        following = filters[index + 1] if index + 1 < len(filters) else ""
        if word in _PACK_WORDS and _BARE_NUMBER_RE.match(following):
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} of {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=_pack_pattern(following, kind_names),
                    known=True,
                    fields=_TITLE_ALONE,
                )
            )
            index += 2
            continue
        line, taken = _line_of_a_kind(kind, word, following)
        if line:
            units.append(
                _FilterUnit(
                    display=" ".join(sources.get(part, part) for part in (word, following)[:taken]),
                    terms=(word, following)[:taken],
                    pattern=re.compile(line, flags=re.IGNORECASE | re.DOTALL),
                    known=True,
                    fields=_TITLE_ALONE,
                    names=word in name_words,
                    by_words=False,
                )
            )
            index += taken
            continue
        # Of trousers "32x34" is a waist and a leg, below.
        sides = "" if kind in _WITH_A_WAIST else sides_said(word, one_way=kind in _HUNG, of_a_bed=kind in _BED_KINDS)
        if sides:
            # "135x190 mattress": the two sides however the title writes them, "135cm by 190cm".
            units.append(
                _FilterUnit(
                    display=sources.get(word, word),
                    terms=(word,),
                    pattern=re.compile(sides, flags=re.IGNORECASE | re.DOTALL),
                    known=True,
                    by_words=False,
                )
            )
            index += 1
            continue
        if word in _NOT_SO and following.isalpha() and len(following) > 2:
            # "non dimmable downlights", "not dimmable": a title says it of itself; the word alone is its opposite.
            said = "|".join(re.escape(form) for form in _word_forms(following))
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(
                        rf"(?<!\w)(?:non|not|no|without|excluding|excl\.?)[\s-]*(?:an?\s+|the\s+)?(?:{said})(?:e?d)?(?!\w)|(?<!\w)(?:{said})[\s-]?(?:free|less)(?!\w)"
                        rf"|(?<!\w)(?:{said})\s+(?:not\s+included|excluded|sold\s+separately)(?!\w)"
                        # A bed that says nothing of a mattress has none; a freezer that says nothing of frost may well have it.
                        + (rf"|\A(?!.*(?<!\w)(?:{said})(?!\w))" if word == "without" else ""),
                        flags=re.IGNORECASE | re.DOTALL,
                    ),
                    known=True,
                    fields=_TITLE_ALONE,
                    unless=re.compile(
                        rf"(?<!\w)(?<!\bnon[\s-])(?<!\bnot\s)(?<!\bno\s)(?<!\bwithout\s)(?<!\bexcluding\s)(?:{said})(?!\w)(?![\s-]?(?:free|less)(?!\w))",
                        flags=re.IGNORECASE,
                    ),
                    by_words=False,
                )
            )
            index += 2
            continue
        if word == "wifi" and _WIFI_RE.match(following):
            # "wifi 6 router": the standard, "Wi-Fi 6 (802.11ax)" and "WiFi 6E" in a title.
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(rf"(?<!\w)wi[\s-]?fi[\s-]*{following}e?(?!\w)", flags=re.IGNORECASE),
                    known=True,
                )
            )
            index += 2
            continue
        if kind not in _MEMORY_KINDS and following in _MEMORY_SAID and _MEMORY_RE.match(word):
            # "16gb ram", "512gb ssd": the number and what it counts, a word or two between at most
            # ("16GB DDR5 RAM", "512 GB PCIe NVMe SSD").
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(
                        rf"(?<!\w){re.escape(word)}(?:\s+[\w.-]+){{0,2}}?\s+(?:{_MEMORY_SAID[following]})(?!\w)", flags=re.IGNORECASE
                    ),
                    known=True,
                )
            )
            index += 2
            continue
        if word in _LINES_BY_NUMBER and _BARE_NUMBER_RE.match(following):
            # "ryzen 7 laptop": the number beside the line's name, "Ryzen™ 7 7730U", not the 7 of "3.7 GHz".
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(
                        rf"(?<!\w){word}\W{{0,3}}(?:(?:ai|pro)\W{{1,3}})?{following}(?![\w.])", flags=re.IGNORECASE
                    ),
                    known=True,
                )
            )
            index += 2
            continue
        real = following == "leather" and word in _REAL
        if real or word == "leather" and ("leather",) not in apart and _FAUX.isdisjoint(filters) and (kind in kinds_worn() or kind in CARRIED):
            # "Real leather sofa", and "leather shoes" or a "leather belt": faux leather is none, whatever stands beside the word. A plain
            # "leather bed" asks for no more than the shops of furniture mean by it: 20 of the 24 are faux and say so, the other four day
            # beds of £9,600 and more (30 December 2026).
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}" if real else sources.get(word, word),
                    terms=(word, following) if real else (word,),
                    pattern=re.compile(OF_LEATHER, flags=re.IGNORECASE | re.DOTALL),
                    known=True,
                )
            )
            index += 2 if real else 1
            continue
        if (word, following) not in apart and (word in _FAUX and following == "leather" or word == "leather" and following in {"effect", "look"}):
            # "Vegan leather bag", "fake leather sofa": what shops call faux, PU or leather look.
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=("faux", "leather"),
                    pattern=re.compile(rf"(?<!\w)(?:{NO_LEATHER})(?!\w)", flags=re.IGNORECASE),
                    known=True,
                )
            )
            index += 2
            continue
        if (word, following) in _WORD_PAIRS and (word, following) not in apart:
            # "small double": the two side by side, as one thing.
            first, second = ("|".join(re.escape(form) for form in _word_forms(part)) for part in (word, following))
            own = own_names_of_two(word, following, kind, kinds_worn())
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(
                        rf"(?<!\w)(?:{first})[\s-]*(?:{second})(?!\w)" + (rf"|(?<!\w)(?:{own})(?!\w)" if own else ""), flags=re.IGNORECASE
                    ),
                    known=True,
                    names=word in name_words and following in name_words,
                    # "Dark blue" is a colour as "navy" is: of its maker's name and of its title's first colour.
                    fields=_KIND_PHRASE_FIELDS if following in COLOURS else _FILTER_FIELDS,
                    a_colour_among=frozenset(filters) if following in COLOURS else frozenset(),
                    first_colour=colours_in_turn and following in COLOURS,
                )
            )
            index += 2
            continue
        if _FRACTION_ALONE_RE.match(word) and following in {"inch", "inches"}:
            # "1/2 inch ratchet" asked by its words: the size as every title says it, 1/2".
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(rf"(?<!\w){word}inch(?!\w)", flags=re.IGNORECASE),
                    known=True,
                )
            )
            index += 2
            continue
        if word in {"pair", "pairs"} and kind in kinds_worn():
            # "Pair of trainers": how trainers come.
            index += 1
            continue
        if word == "size" and index and filters[index - 1] in _BED_SIZES:
            # "King size bed": most titles say "5ft King", without the word.
            index += 1
            continue
        if word == "size" and _A_SIZE_WORN_RE.match(following):
            # "Size 9 trainers": "- 9", "UK 9" and "Size:9 UK" are that size too, and it is asked for as a spec is.
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(rf"(?<!\w){_NO_DECIMALS_TAIL}{re.escape(following)}(?!\w)(?!\.\d)", flags=re.IGNORECASE),
                    known=True,
                )
            )
            index += 2
            continue
        both = _WAIST_AND_LEG_RE.match(word) if kind in _WITH_A_WAIST else None
        if both or kind and word in _SIDES_OF_A_BODY and _A_SIZE_OF_TWO_FIGURES_RE.match(following):
            # "32/34 jeans", "waist 32 leg 34": each side by the size a title gives it.
            sides_asked = (("waist", both.group(1)), ("leg", both.group(2))) if both else ((word, following),)
            for said, size in sides_asked:
                units.append(
                    _FilterUnit(
                        display=f"{said} {size}",
                        terms=(said, size),
                        pattern=re.compile(_size_of_a_side(size, said), flags=re.IGNORECASE | re.DOTALL),
                        known=True,
                        fields=_TITLE_ALONE,
                    )
                )
            index += 1 if both else 2
            continue
        if kind and _A_SIZE_OF_TWO_FIGURES_RE.match(word) and following in _SAID_OF_A_SIZE and (word, following) not in apart:
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {sources.get(following, following)}",
                    terms=(word, following),
                    pattern=re.compile(_size_of_a_side(word, following), flags=re.IGNORECASE | re.DOTALL),
                    known=True,
                    fields=_TITLE_ALONE,
                )
            )
            index += 2
            continue
        if part_counted[0] and word == part_counted[0]:
            # "3 drawer chest", where the drawers are of the kind's own name: 3 drawers, not a 3 anywhere.
            part = "|".join(re.escape(form) for form in _word_forms(part_counted[1]))
            units.append(
                _FilterUnit(
                    display=f"{sources.get(word, word)} {part_counted[1]}",
                    terms=(word, part_counted[1]),
                    pattern=re.compile(
                        rf"(?<!\w){_NO_DECIMALS_TAIL}{_in_words_too(_IN_FIGURES.get(word, word))}[\s-]*(?:{part})(?!\w)", flags=re.IGNORECASE
                    ),
                    known=True,
                )
            )
            index += 1
            continue
        # "Two seater sofa", "four dining chairs": how many, in figures; a title writes it either way.
        typed = word
        if word in _IN_FIGURES and (following in _COUNTED_PARTS or _counts(_IN_FIGURES[word], kind)):
            word = _IN_FIGURES[word]
        if (
            _BARE_NUMBER_RE.match(word) and following.isalpha()
            and (typed, following) not in apart and not _never_counted(following)
            and (following in _COUNTED_PARTS or not _counts(word, kind))
        ):
            noun = "|".join(re.escape(form) for form in _word_forms(following))
            # What comes with a table is counted with its colour and cloth: "& 4 Velvet Grey Chairs".
            between = r"[\s-]+(?:[a-z]+[\s-]+){0,3}" if following in _COUNTED_WITH_ITS_COLOUR else r"[\s-]*"
            # A table for six is sold "+ 6 Chairs" too, and "Seats 6"; one of "4 - 6 Seater" is for four as well.
            seats = (
                rf"|(?<!\w){word}\s+(?:[a-z-]+\s+){{0,5}}(?:chairs|stools)(?!\w)|(?<!\w)seats?\s+(?:up\s+to\s+)?{word}(?!\w)"
                rf"|(?<!\w){word}\s*(?:-|–|to|/)\s*\d{{1,2}}[\s-]*(?:{noun})(?!\w)"
                if following in _SEATS and kind in _SEAT_SETS else ""
            )
            units.append(
                _FilterUnit(
                    display=f"{sources.get(typed, typed)} {sources.get(following, following)}",
                    terms=(typed, following),
                    pattern=re.compile(
                        rf"(?<!\w){_NO_DECIMALS_TAIL}{_in_words_too(word)}(?:\s*\+\s*\d+)?{between}(?:{noun})(?!\w){seats}", flags=re.IGNORECASE
                    ),
                    known=True,
                    by_words=not seats,
                )
            )
            index += 2
            continue
        number = _number_said(word, kind, kind_names) or carats_said(word) or _letter_said(word, kind)
        forms = _screen_of(word, kind) or number or "|".join(re.escape(form) for form in _word_forms(word))
        # A "non-modular" power supply is no modular one, unless the search says "non" itself; nor does a
        # "Double Bed | No Mattress" come with one ("double bed and mattress"), nor is a downlight "not dimmable" a dimmable one.
        not_non = "" if "non" in filters else r"(?<!\bnon[\s-])"
        if not {"no", "not", "without"} & set(filters):
            not_non += r"(?<!\bno\s)(?<!\bnot\s)(?<!\bwithout\s)(?<!\bexcluding\s)"
        # "Emerald cut", "long sleeve": another thing, unless the search says them together.
        then, of_kinds = _NOT_THEN.get(word, ("", frozenset()))
        if then and (re.fullmatch(then, following) or (of_kinds and kind not in of_kinds)):
            then = ""
        not_then = rf"(?![\s-]+(?:{then})(?!\w))" if then else ""
        # "Set of 2" is how many come in the pack, not a set of furniture: "patio set"
        # once answered with a pair of folding chairs.
        not_a_count = r"(?!\s+of\b)" if word in {"set", "sets"} else ""
        # A "double" is no "small double".
        # Nor is the white of a light a white lamp, unless the search says which white ("warm white wall light").
        the_lights = word == "white" and kind in _GIVE_LIGHT and not (_LIGHT_ALONE | set(_WHITE_LIGHT)) & set(filters)
        white_light = _WHITE_LIGHT if the_lights and _LIGHT_ALONE.isdisjoint(named_as) else ()
        other_size = "".join(rf"(?<!{before}[\s-])" for before in (*_NOT_AFTER.get(word, ()), *white_light))
        # "Oak" for "wooden", "navy" for "blue".
        own = own_names(word, kind, filters, kinds_worn())
        by_its_own_name = rf"|(?<!\w){not_non}(?:{own})(?!\w)" if own else ""
        if word == modifier and kind_names:
            # "floor lamp": the word with the kind's name after it, one word between
            # at most ("Floor Standing Lamp"), in the product's own title or type; or anywhere in its
            # own title ("Gucci Bloom Eau de Parfum"), where the word can say nothing else.
            beside = re.compile(
                rf"(?<!\w){not_non}{other_size}(?:{forms}){not_then}(?:[\s-]+\w+)?[\s-]+(?:{kind_names})(?!\w)",
                flags=re.IGNORECASE,
            )
            # An "XL hoodie" is a "Hoodie - XL": of what is worn it is its size, wherever the title says it.
            alone = word in _READ_BESIDE_ONLY and not (word in _LETTERS_OF_A_LABEL and kind in kinds_worn())
            units.append(
                _FilterUnit(
                    display=sources.get(word, word),
                    terms=(word,),
                    pattern=beside if alone else re.compile(
                        rf"(?<!\w){not_non}{other_size}(?:{forms})(?!\w){not_then}{by_its_own_name}", flags=re.IGNORECASE
                    ),
                    by_words=not by_its_own_name,
                    fields=_KIND_PHRASE_FIELDS if alone else _TITLE_ALONE,
                    beside=None if alone else beside,
                    names=word not in _DESCRIBING_WORDS,
                    yields_to=_yields_to(word, filters),
                )
            )
            index += 1
            continue
        made_for = _made_for(word, kind)
        whole = _NO_DECIMALS_TAIL if word[:1].isdigit() else ""
        units.append(
            _FilterUnit(
                display=sources.get(word, word),
                terms=(word,),
                pattern=re.compile(
                    rf"(?<!\w){not_non}{whole}{other_size}(?:{forms})(?!\w){not_a_count}{not_then}{made_for}{by_its_own_name}",
                    flags=re.IGNORECASE | re.DOTALL,
                ),
                by_words=not made_for and not number and not own,
                known=word in spec_values or word in name_words or word in _qualifier_feed_words()
                or _counts(word, kind) or bool(number and _screen_of(f"{word}inch", kind)),
                names=word in name_words,
                unless=_unless(word, kind),
                # A shop's "Boys' Clothes" hold grown-ups' caps too: of what is worn, the title says that it is a child's. And how many come
                # together: not "4 legs" before a shelf of "Dining Chairs".
                fields=_TITLE_ALONE if word in _ASK_FOR_A_CHILDS and kind in kinds_worn() or _counts(word, kind) or _letter_said(word, kind)
                else _KIND_PHRASE_FIELDS if word in COLOURS else _FILTER_FIELDS,
                a_colour_among=frozenset(filters) if word in COLOURS else frozenset(),
                first_colour=colours_in_turn and word in COLOURS,
                yields_to=_yields_to(word, filters),
            )
        )
        index += 1
    return tuple(units)


def _carries(unit: _FilterUnit, texts: dict[str, str]) -> bool:
    if unit.yields_to is not None and unit.yields_to.search(texts.get(_TITLE_ALONE, "")):
        return False
    text = texts.get(unit.fields, "")
    if unit.a_colour_among:
        title = texts.get(_TITLE_ALONE, "")
        own = without_the_colours_it_comes_in(title)
        if own != title and text.startswith(title):
            text = own + text[len(title) :]
        maker = maker_with_a_colour(texts.get(_BRAND_ALONE, ""))
        if maker is not None:
            words, name = maker
            if words <= unit.a_colour_among:
                return bool(unit.pattern.search(texts.get(_FILTER_FIELDS, "")))
            text = name.sub(" ", text)
        if unit.first_colour:
            text = first_colours(text)
    found = unit.pattern.search(text)
    if found and unit.no_makers:
        maker = texts.get(_BRAND_ALONE, "")
        if " " in maker and unit.pattern.search(maker) and len(unit.no_makers.intersection(maker.split())) < 2:
            found = unit.pattern.search(text.replace(maker, " "))
    if not found:
        return unit.beside is not None and bool(unit.beside.search(texts.get(_KIND_PHRASE_FIELDS, "")))
    if unit.unless is None:
        return True
    title = texts.get(_TITLE_ALONE, "")
    return not unit.unless.search(title) or bool(unit.pattern.search(title))


def _haystack(fields: dict[str, str]) -> dict[tuple[str, ...], str]:
    """A product's text as a filter reads it: the fields that say what it is, and its own
    title and type (`_FilterUnit.fields`)."""
    return {
        scope: " ".join(fields[name] for name in scope if fields.get(name))
        for scope in _SCOPES
    }


_WORD_RE = re.compile(r"\w+")


def _looked_up(word: str) -> bool:
    """Is the word kept in the word lookup? Not a number alone, nor a word of one or two
    letters ("tv", "7l"): many and short, they would cost the lookup memory and narrow
    little. A unit with such a form is read in every product, as before."""
    return len(word) >= 3 and not word.isdigit()


# Per catalogue a search reads (its tuple of search fields), each whole word of the
# products' titles, types and brands with the places of the products carrying it
# (`_word_lookup`). Two for a catalogue: the new products, and all of them for a
# condition; and as many again while the server changes catalogue (`_keep_at_most`).
_WORD_LOOKUPS: dict[int, tuple[tuple[dict[str, str], ...], dict[str, array]]] = {}
_WORD_LOOKUPS_LOCK = threading.Lock()


def _word_lookup(eligible_fields: tuple[dict[str, str], ...]) -> dict[str, array]:
    """Each whole word of the products' titles, types and brands (`_FILTER_FIELDS`), case
    folded, with the places in `eligible_fields` of the products carrying it: built once
    for a catalogue and kept with it, so that a search for words reads only the products
    carrying them. The debugging's server measure (2026-11-08) found a search with a word
    the kind could not explain taking 8 to 9 s on 597,270 products, every product's text
    read on every search; and the site's four workers each hold their own copy, so the
    lookup keeps places (4 bytes each), not texts."""
    entry = _WORD_LOOKUPS.get(id(eligible_fields))
    if entry is not None and entry[0] is eligible_fields:
        return entry[1]
    with _WORD_LOOKUPS_LOCK:
        entry = _WORD_LOOKUPS.get(id(eligible_fields))
        if entry is not None and entry[0] is eligible_fields:
            return entry[1]
        lookup: dict[str, array] = {}
        for place, fields in enumerate(eligible_fields):
            words: set[str] = set()
            for name in _FILTER_FIELDS:
                text = fields.get(name)
                if text:
                    words.update(_WORD_RE.findall(text.casefold()))
            for word in words:
                if not _looked_up(word):
                    continue
                row = lookup.get(word)
                if row is None:
                    row = lookup[word] = array("I")
                row.append(place)
        _keep_at_most(_WORD_LOOKUPS)
        _WORD_LOOKUPS[id(eligible_fields)] = (eligible_fields, lookup)
        return lookup


def _unit_words(unit: _FilterUnit) -> tuple[str, ...] | None:
    """The words, one of which a product's text must carry as a whole word for `unit` to
    match it: each of its word's forms (`_word_forms`), by the longest part of the form.
    None when the unit can match inside a word, a count fused to its noun ("3seater"), or
    a form's part is not kept in the lookup (`_looked_up`).
    """
    if len(unit.terms) != 1 or not unit.by_words:
        return None
    words: list[str] = []
    for form in _word_forms(unit.terms[0]):
        parts = _WORD_RE.findall(form.casefold())
        if not parts:
            return None
        word = max(parts, key=len)
        if not _looked_up(word):
            return None
        words.append(word)
    return tuple(dict.fromkeys(words))


def warm_word_lookup(eligible_fields: tuple[dict[str, str], ...]) -> None:
    """Build a catalogue's word lookup in the background, so that no search waits for it
    (a few seconds for 600,000 products, once a day for each of the site's workers)."""
    threading.Thread(
        target=_word_lookup, args=(eligible_fields,), name="picwise-word-lookup", daemon=True
    ).start()


def _places_carrying(
    units: Iterable[_FilterUnit], eligible_fields: tuple[dict[str, str], ...]
) -> list[int] | None:
    """The places in `eligible_fields`, in feed order, of the products whose text may
    carry every unit, by the catalogue's word lookup: a product left out carries none of
    some unit's words, so cannot match it; each one kept is then read as before. None
    when no unit can be looked up (every product may)."""
    lookup = _word_lookup(eligible_fields)
    found_rows = []
    for unit in units:
        words = _unit_words(unit)
        if words is not None:
            found_rows.append([row for row in (lookup.get(word) for word in words) if row])
    if not found_rows:
        return None
    found_rows.sort(key=lambda rows: sum(len(row) for row in rows))
    places: set[int] | None = None
    for rows in found_rows:
        here: set[int] = set()
        for row in rows:
            if places is None:
                here.update(row)
            else:
                here.update(place for place in row if place in places)
        places = here
        if not places:
            return []
    return sorted(places or ())


def _carrying_every(
    units: tuple[_FilterUnit, ...], eligible_fields: tuple[dict[str, str], ...]
) -> list[int]:
    """The places in `eligible_fields` of the products carrying every unit."""
    places = _places_carrying(units, eligible_fields)
    candidates = range(len(eligible_fields)) if places is None else places
    return [
        place
        for place in candidates
        if all(_carries(unit, _haystack(eligible_fields[place])) for unit in units)
    ]


def most_said_together(
    maker: tuple[str, ...], others: tuple[str, ...], eligible_fields: tuple[dict[str, str], ...]
) -> tuple[str, ...] | None:
    """Of the other words of a search that names a maker, those most of its products say together: of "hankook kinergy 4s2" "kinergy", of
    "footjoy pro sl" "pro", of "dell xps" none; None when the maker has no product here. Of as many words the ones more products say, then
    those typed first; by the catalogue's word lookup, and the maker's titles for a number."""
    lookup = _word_lookup(eligible_fields)
    said_by = lambda word: {place for form in _word_forms(word) for place in lookup.get(form, ())}  # noqa: E731
    of_the_maker = said_by(maker[0])
    for word in maker[1:]:
        of_the_maker &= said_by(word)
    if not of_the_maker:
        return None
    others = others[:_MAX_RELAXABLE_FILTERS]
    masks: Counter[int] = Counter()

    def of_these(word: str) -> set[int]:
        if not word.isdigit():
            return said_by(word) & of_the_maker
        # The lookup holds no number alone ("new balance 327"): the maker's titles are read.
        alone = re.compile(rf"(?<![\w.,/]){word}(?![\w.,/])")
        return {place for place in of_the_maker if alone.search(eligible_fields[place]["title"])}

    rows = [of_these(word) for word in others]
    for place in of_the_maker:
        masks[sum(1 << index for index, row in enumerate(rows) if place in row)] += 1
    best = max(
        masks,
        key=lambda mask: (
            bin(mask).count("1"),
            sum(count for other, count in masks.items() if other & mask == mask),
            sum(1 << (len(others) - 1 - index) for index in range(len(others)) if mask & (1 << index)),
        ),
    )
    return tuple(word for index, word in enumerate(others) if best & (1 << index))


def _honoured_filter_units(
    units: tuple[_FilterUnit, ...], haystacks: list[dict[tuple[str, ...], str]], *, page_size: int
) -> tuple[tuple[_FilterUnit, ...], tuple[_FilterUnit, ...]]:
    """Which filters the answer requires, and which it had to drop, as (kept, dropped).

    Every filter is required while at least one product carries them all: fewer and
    right beats more and wrong (owner, 2026-10-16), and "2 of 2" is shown as it is.

    When no product carries them all, the search is partly unanswerable, and the set of
    words kept must still be a reading of it:
    - specs, counts, the preferences the lexicon knows (`_FilterUnit.known`) and the word that says
      which of the kind is meant are kept while one product carries them: "power bank 20000mah for
      iphone" is answered with the one 20000mAh power bank, though none says iPhone;
    - any other word is kept only if a full page of products carries it with them (all
      the products, if fewer). One product that happens to carry it is no reading of
      the search: "web cam for zoom calls" once answered with the one webcam whose
      title mentions a digital zoom.
    Of the sets that qualify, the one keeping the words that say which of the kind is meant
    (`_FilterUnit.names`: no "outdoor chandelier" is answered with the outdoor lamps, nor a "small
    dressing table" with the small side tables; the pages of 2026-12-26), then the one with the
    most known filters, then the most filters, then the one more products carry, then the one
    keeping the words typed first. The page names every dropped filter.
    """
    relaxable = units[:_MAX_RELAXABLE_FILTERS]
    beyond = units[_MAX_RELAXABLE_FILTERS:]
    if not relaxable:
        return (), beyond
    masks: dict[int, int] = {}
    for haystack in haystacks:
        mask = 0
        for index, unit in enumerate(relaxable):
            if _carries(unit, haystack):
                mask |= 1 << index
        masks[mask] = masks.get(mask, 0) + 1
    full = (1 << len(relaxable)) - 1
    if masks.get(full):
        return relaxable, beyond
    enough = max(1, min(page_size, len(haystacks)))
    known_mask = sum(1 << index for index, unit in enumerate(relaxable) if unit.known)
    # Whom a grown-up's thing is for is given up before what it is: no product here says it is the other's (`_for_whom_asked`), so
    # "mens christmas jumper" is fifty Christmas jumpers that say nobody's, not two of a man's of any season (look 116).
    whom_mask = sum(
        1 << index for index, unit in enumerate(relaxable)
        if unit.unless is not None and unit.terms[0] in _AUDIENCE_FORMS and unit.terms[0] not in _ASK_FOR_A_CHILDS
    )
    names_mask = sum(1 << index for index, unit in enumerate(relaxable) if unit.names)
    best: tuple[tuple[int, ...], int] | None = None
    for subset in range(full, 0, -1):
        support = sum(count for mask, count in masks.items() if mask & subset == subset)
        if support < (1 if subset & ~(known_mask | names_mask) == 0 else enough):
            continue
        # Keeping an earlier word ranks higher: bit i of the typed order is worth more
        # the earlier the word was typed.
        typed_first = sum(
            1 << (len(relaxable) - 1 - index)
            for index in range(len(relaxable))
            if subset & (1 << index)
        )
        rank = (
            bin(subset & names_mask).count("1"),
            bin(subset & known_mask & ~whom_mask).count("1"),
            bin(subset & ~whom_mask).count("1"),
            bin(subset & whom_mask).count("1"),
            support,
            typed_first,
        )
        if best is None or rank > best[0]:
            best = (rank, subset)
    kept_mask = best[1] if best else 0
    kept = tuple(unit for index, unit in enumerate(relaxable) if kept_mask & (1 << index))
    dropped = tuple(
        unit for index, unit in enumerate(relaxable) if not kept_mask & (1 << index)
    ) + beyond
    return kept, dropped


def _merchant_identity(product: ProviderProduct) -> str:
    """The shop selling this offer, as the feed names it, or "" when it does not say."""
    raw = product.raw if isinstance(product.raw, dict) else {}
    merchant = extract_merchant_name(raw) or str(raw.get("merchant_id") or "").strip()
    return merchant.lower()


@answer_only
def _join_variants(
    groups: dict[str, list[ProviderProduct]], shop_of: Callable[[ProviderProduct], str] | None = None
) -> dict[str, list[ProviderProduct]]:
    """`_variant_members`, each product's offers: those of all its members, cheapest
    member first."""
    members = _variant_members(groups, shop_of)
    if all(len(joined) == 1 for joined in members.values()):
        return groups
    return {root: [offer for member in joined for offer in groups[member]] for root, joined in members.items()}


@answer_only
def _variant_members(
    groups: dict[str, list[ProviderProduct]], shop_of: Callable[[ProviderProduct], str] | None = None
) -> dict[str, list[str]]:
    """One card per product: its sizes and colours are chosen at the shop (owner,
    2026-11-19: «βλέπει τα νούμερα και τα χρώματα στο κατάστημα και όχι σε μας»).

    `groups` are the answer's products, each its offers cheapest first, in price order.
    Two are one product when an offer of each is a row of one shop with the same product
    page (`product_variants.page_key`: the size or colour is chosen on it) and their
    titles differ as a size or colour makes them differ (`titles_close`); when Google's
    columns tie them (`variant_key`, rare in the feed); when, each on a page of its own,
    one shop and brand list them with the same own words and only sizes or amounts apart
    ("S" and "2XL", "500GB" and "1TB": `sizes_apart_key`); or when the AI
    put them in one family, a colour or a number apart (`variant_families.families_of`;
    owner, 2026-11-19: «εκεί εμπλέκεται και το σύστημα ai»). The product keeps the place,
    the price and the card of its cheapest; its offers are all of theirs, so "Lowest price
    of N shops" counts every shop selling it in any size or colour. Returned: each
    product's members (the keys of `groups`), the cheapest first, in price order.
    """
    families = families_of()
    shop_of = shop_of or _merchant_identity
    order = list(groups)
    rank = {group: index for index, group in enumerate(order)}
    parent: dict[str, str] = {}

    def root(group: str) -> str:
        while group in parent:
            group = parent[group]
        return group

    # Per tie, the groups met with it so far: each later one is joined to the first of
    # them its title allows (a size apart, not a list page's other product).
    holders: dict[str, list[str]] = {}
    words: dict[str, frozenset[str]] = {}

    def words_of(group: str) -> frozenset[str]:
        found = words.get(group)
        if found is None:
            found = words[group] = title_words(str(groups[group][0].title or ""))
        return found

    for group in order:
        for offer in groups[group]:
            raw = offer.raw if isinstance(offer.raw, dict) else {}
            title = str(offer.title or "")
            brand = str(offer.brand or "")
            shop = shop_of(offer).strip()
            size = tyre_size(title) if "/" in title else ""
            family = families.get(f"{shop}\x1f{str(offer.provider_product_id or '').strip()}") if families else None
            # Google's columns are filled on almost no row: read only where they are.
            columns = (
                variant_key(raw, title=title, brand=brand)
                if raw.get("item_group_id") or raw.get("color") or raw.get("size")
                else ""
            )
            offer_words: frozenset[str] | None = None
            for tie, by in (
                (page_key(raw), "page"),
                (columns, "columns"),
                (sizes_apart_key(shop=shop, brand=brand, title=title), "words"),
                (f"family\x1f{family}" if family else "", "ai"),
            ):
                if not tie:
                    continue
                if size:
                    # A tyre of another size is another product, at its own price: never a choice
                    # made at the shop (2026-12-26).
                    tie = f"{tie}\x1f{size}"
                met = holders.setdefault(tie, [])
                other = None
                for held in met:
                    if root(held) == root(group) or by != "page":
                        other = held
                        break
                    if offer_words is None:
                        offer_words = words_of(group) if offer is groups[group][0] else title_words(title)
                    if words_close(words_of(held), offer_words):
                        other = held
                        break
                if other is None:
                    if len(met) < 40:
                        met.append(group)
                    continue
                kept, joined = sorted((root(other), root(group)), key=rank.__getitem__)
                if kept != joined:
                    parent[joined] = kept
    joined: dict[str, list[str]] = {}
    for group in order:
        joined.setdefault(root(group), []).append(group)
    return joined


def _price_text(amount: float, currency: str) -> str:
    sign = {"GBP": "\u00a3", "EUR": "\u20ac", "USD": "$"}.get(currency.upper(), "")
    return f"{sign}{amount:,.2f}" if sign else f"{amount:,.2f} {currency}".strip()


@answer_only
def _cheaper_elsewhere(
    members: list[str],
    groups: dict[str, list[ProviderProduct]],
    prices: dict[int, float],
    shop_of: Callable[[ProviderProduct], str],
) -> tuple[list[ProviderProduct], list[list[ProviderProduct]], list[tuple[str, str, str]]]:
    """The owner's rule 3 (2026-11-19): «Όταν ένα κατάστημα έχει όλες τις παραλλαγές ... και
    ταυτόχρονα υπάρχει άλλο κατάστημα που έχει μόνο μία παραλλαγή αλλά αυτή είναι
    φθηνότερη τότε δείχνουμε στην κάρτα που διαθέτει τις παραλλαγές ... πράσινο
    φθηνότερο στο (α) κατάστημα, το α κατάστημα βγαίνει πιο πάνω στην αναζήτηση με το
    πράσινο εφόσον έχει μόνο το πράσινο».

    A product's members are its variants, each the offers of one shop or of several with
    one barcode. The shop with the most variants is the card's; another shop selling one
    of them alone, cheaper than the card's shop sells it, is a card of its own (cheaper,
    so higher), and is named in the marks (the card said "Green is £18.00 at Shop A" until
    2026-12-06, when the owner took off every sentence that names another shop's price;
    the marks are still returned, unused by the page). Returned: the card's offers, the
    other cards' offers, and the marks (the variant, the price, the shop).
    Another shop's variant at the card shop's price or dearer stays in the card, as one
    product sold by several shops ("Sold by N shops"; "Lowest price of N shops" until
    2026-12-06); a shop with variants of its own stays too."""
    offers = [offer for member in members for offer in groups[member]]
    if len(members) < 2:
        return offers, [], []
    variants: dict[str, set[str]] = {}
    for member in members:
        for offer in groups[member]:
            variants.setdefault(shop_of(offer), set()).add(member)
    if len(variants) < 2:
        return offers, [], []
    first_seen = {shop: index for index, shop in enumerate(shop_of(offer) for offer in offers)}
    main = max(variants, key=lambda shop: (len(variants[shop]), -first_seen[shop]))
    if len(variants[main]) < 2 or not main:
        return offers, [], []
    own_titles = tuple(dict.fromkeys(str(offer.title or "") for offer in offers if shop_of(offer) == main))
    split: set[int] = set()
    cards: list[list[ProviderProduct]] = []
    marks: list[tuple[str, str, str]] = []
    for shop, held in variants.items():
        if shop == main or len(held) != 1 or not shop:
            continue
        member = next(iter(held))
        theirs = [offer for offer in groups[member] if shop_of(offer) == shop]
        ours = [offer for offer in groups[member] if shop_of(offer) == main]
        if not theirs or not ours or prices[id(theirs[0])] >= prices[id(ours[0])]:
            continue
        # The variant, cheaper at another shop: a card of its own, every shop selling it.
        cards.append(list(groups[member]))
        split.update(id(offer) for offer in theirs)
        label = variant_label(own_titles, str(ours[0].title or ""))
        if label:
            marks.append(
                (
                    label,
                    _price_text(prices[id(theirs[0])], str(theirs[0].currency or "")),
                    extract_merchant_name(theirs[0].raw if isinstance(theirs[0].raw, dict) else {})
                    or shop,
                )
            )
    if not split:
        return offers, [], []
    kept = [offer for offer in offers if id(offer) not in split]

    def order(offer: ProviderProduct) -> tuple[float, str, str]:
        return (prices[id(offer)], _normalize_dedupe_title(offer.title), str(offer.provider_product_id))

    # Each card's offers cheapest first: its card is its cheapest.
    return sorted(kept, key=order), [sorted(card, key=order) for card in cards], marks


@answer_only
def _variant_titles(entry: _PricedProduct) -> tuple[str, ...]:
    """The titles of the shop's listings of a product shown, its own first: another
    shop's listings of it are the same variant, under that shop's words."""
    own_shop = _merchant_identity(entry.product)
    titles = dict.fromkeys(
        str(offer.title or "") for offer in entry.offers if _merchant_identity(offer) == own_shop
    )
    return tuple(titles)[:TITLES_READ]


@answer_only
def _own_offers(entry: _PricedProduct) -> list[ProviderProduct]:
    """The card's shop's listings of a product shown, its own first."""
    own_shop = _merchant_identity(entry.product)
    return [offer for offer in (entry.offers or (entry.product,)) if _merchant_identity(offer) == own_shop]


@answer_only
def _shop_options(entry: _PricedProduct) -> list[str]:
    """What the shop's own pages name in stock of a product shown, by listing
    (`checks_applied.OPTIONS_COLUMN`; owner, 2026-11-24)."""
    return [
        str((offer.raw if isinstance(offer.raw, dict) else {}).get("shop_options") or "")
        for offer in _own_offers(entry)[:TITLES_READ]
    ]


_PRICE_FROM_WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


@answer_only
def _price_from(entry: _PricedProduct) -> str | None:
    """None when the card's shop sells the product shown at one price; else the words that
    tell the card's listing (the cheapest) apart from its dearer ones, sizes aside ("Vintage
    Indigo"), "" when none do. The card then reads "From £32.50 (Vintage Indigo)" (owner,
    2026-11-24, of Fila's hoodie at £32.50 in one colour and £65 in the others: «Από £32,50
    και το χρώμα»). Four words at most, and only when they name a colour
    (`variant_names.names_a_colour`; the owner, the same day, of "From £34.99 (Bedroom)":
    «Ναι»): else only "From"."""
    own = _own_offers(entry)
    if len(own) < 2:
        return None
    priced = [(parse_price_amount(offer.price_text), offer) for offer in own]
    amounts = [amount for amount, _offer in priced if amount is not None]
    if not amounts or max(amounts) - min(amounts) < 0.01:
        return None
    cheapest = min(amounts)
    dearer_words = {
        word.lower()
        for amount, offer in priced
        if amount is not None and amount > cheapest + 0.005
        for word in _PRICE_FROM_WORD_RE.findall(str(offer.title or ""))
    }
    words = []
    for word in _PRICE_FROM_WORD_RE.findall(str(entry.product.title or "")):
        if word.lower() in dearer_words or not title_words(word) or word in words:
            continue
        words.append(word)
    named = " ".join(words)
    return named if len(words) <= 4 and names_a_colour(named) else ""


@answer_only
def _price_first_products(products: list[ProviderProduct]) -> list[_PricedProduct]:
    """The answer's products, each once at its cheapest offer, cheapest first.

    - Prices in different currencies cannot be sorted against each other (owner,
      2026-10-11), so the answer keeps the currency most of its products are priced in.
    - Offers of one product (`same_product_key`) are joined into one, at the cheapest
      offer, and the number of shops selling it is kept for the card (owner rule 5,
      2026-10-16). Every offer here is listed as in stock: card eligibility has
      already removed the rest, so the cheapest kept is the cheapest in stock.
    - A product in sizes and colours is one card, at its cheapest: the visitor chooses
      them at the shop (`_join_variants`; owner, 2026-11-19).
    - The same shop listing one title at one price twice is one card: nothing on the
      page could tell the two apart. Offers whose shop the feed does not name count as
      one shop here.
    - Equal prices are ordered by title, then id, so the order is the same every time.
    """
    from picwise_search.ages import fit_for_the_child

    # "Toys for 3 year old", "kids bike": of a brand alone and of a kind the same.
    products = fit_for_the_child(products)
    priced: list[tuple[ProviderProduct, float, str]] = []
    for product in products:
        price = parse_price_amount(product.price_text)
        if price is None:
            continue
        priced.append((product, price, str(product.currency or "").strip().upper()))
    if not priced:
        return []
    by_currency: dict[str, int] = {}
    for _product, _price, currency in priced:
        by_currency[currency] = by_currency.get(currency, 0) + 1
    if len(by_currency) > 1:
        # The first currency seen wins a tie, so the choice does not depend on hashing.
        kept_currency = max(by_currency, key=lambda currency: by_currency[currency])
        priced = [row for row in priced if row[2] == kept_currency]

    def order_key(row: tuple[ProviderProduct, float, str]) -> tuple[float, str, str]:
        product, price, _currency = row
        return (price, _normalize_dedupe_title(product.title), str(product.provider_product_id))

    priced.sort(key=order_key)
    groups: dict[str, list[ProviderProduct]] = {}
    for product, _price, _currency in priced:
        raw = product.raw if isinstance(product.raw, dict) else {}
        key = same_product_key(raw, brand=str(product.brand or ""))
        group = key or f"offer:{product.provider_product_id}:{id(product)}"
        groups.setdefault(group, []).append(product)
    shops: dict[int, str] = {}

    def shop_of(product: ProviderProduct) -> str:
        found = shops.get(id(product))
        if found is None:
            found = shops[id(product)] = _merchant_identity(product)
        return found

    members = _variant_members(groups, shop_of)
    prices = {id(product): price for product, price, _currency in priced}
    # Each card: its key, its offers (cheapest first) and the marks of its variants
    # cheaper at another shop (rule 3, `_cheaper_elsewhere`).
    cards: list[tuple[str, list[ProviderProduct], list[tuple[str, str, str]]]] = []
    for root, joined in members.items():
        if len(joined) == 1:
            cards.append((root, groups[root], []))
            continue
        offers, others, marks = _cheaper_elsewhere(joined, groups, prices, shop_of)
        cards.append((root, offers, marks))
        cards.extend((f"apart:{root}:{index}", other, []) for index, other in enumerate(others))
    if any(key.startswith("apart:") for key, _offers, _marks in cards):
        # A variant cheaper elsewhere goes before the card that marks it.
        cards.sort(
            key=lambda card: (
                prices[id(card[1][0])],
                _normalize_dedupe_title(card[1][0].title),
                str(card[1][0].provider_product_id),
            )
        )

    ordered: list[_PricedProduct] = []
    seen_cards: set[tuple[str, float, str]] = set()
    seen_ids: set[str] = set()
    # Cards are in price order, and the first offer of each is its cheapest.
    for group, offers, marks in cards:
        if not offers:
            continue
        cheapest = offers[0]
        price = prices[id(cheapest)]
        product_id = str(cheapest.provider_product_id or "").strip()
        card = (
            _normalize_dedupe_title(cheapest.title),
            price,
            shop_of(cheapest),
        )
        if card in seen_cards or (product_id and product_id in seen_ids):
            continue
        seen_cards.add(card)
        if product_id:
            seen_ids.add(product_id)
        ordered.append(
            _PricedProduct(
                product=cheapest,
                price=price,
                key="" if group.startswith(("offer:", "apart:")) else group,
                # The shops the feed names for its offers; an unnamed one is not counted
                # as another shop: "Sold by 2 shops" must not rest on a guess.
                shops=max(1, len({shop_of(offer) for offer in offers} - {""})),
                offers=offers if len(offers) > 1 else (),
                marks=tuple(marks),
            )
        )
    return ordered


def candidates_signature(products: Iterable[tuple[str, float]]) -> str:
    """One digest of the products the AI layer reads for an answer, as (product id,
    price) in the page's order: its answer is kept under it, and applied only to the very
    products it read, at the prices it read (`docs/PICWISE_AI_LAYER_SPEC.md`, 4.7)."""
    digest = hashlib.sha256()
    for product_id, price in products:
        digest.update(f"{str(product_id).strip()}\t{float(price):.2f}\n".encode("utf-8"))
    return digest.hexdigest()[:32]


@answer_only
def _fitting_first(
    ordered: list[_PricedProduct], fitting: frozenset[str]
) -> tuple[list[_PricedProduct], _PricedProduct | None, str]:
    """The answer with the products that fit the buyer's need first (owner, 2026-11-06:
    «...πρέπει να κατατάσσονται και πρώτα»; the Decision Contract, "The products that fit
    a complex search first"): the Recommended chosen among them by its own rules (the
    middle one in price with an EAN/GTIN, on offer or not, from 2026-11-15; none with fewer
    than three), then the others that fit, then the rest, each part in the usual order
    (cheapest first, each product at its price after its offer: owner, 2026-11-15).
    Returns the order, the Recommended and its status."""
    fits = [entry for entry in ordered if _entry_id(entry) in fitting]
    others = [entry for entry in ordered if _entry_id(entry) not in fitting]
    index, status = _median_recommendation(fits)
    recommended: _PricedProduct | None = fits[index] if index is not None else None

    def cheapest_first(entries: list[_PricedProduct]) -> list[_PricedProduct]:
        # Price order, each at its price after its offer (owner, 2026-11-15).
        return [entry for entry in entries if entry is not recommended]

    order = ([recommended] if recommended is not None else []) + cheapest_first(fits) + cheapest_first(others)
    return order, recommended, status


def _entry_id(entry: _PricedProduct) -> str:
    return str(entry.product.provider_product_id or "").strip()


def _counted_products(ordered: list[_PricedProduct]) -> int:
    """How many products of the answer, cheapest first, count towards its middle price.

    A dearest product costing at least twice the next dearest does not count, and again
    for the next one (owner, 2026-10-16). It stays in the list.
    """
    counted = len(ordered)
    while counted >= 2 and ordered[counted - 1].price >= _EXTREME_PRICE_FACTOR * ordered[counted - 2].price:
        counted -= 1
    return counted


def _middle_price(ordered: list[_PricedProduct]) -> float | None:
    """The middle price of the answer: of 45 products the 23rd's, of an even number the
    cheaper middle one's, extreme top prices left out (`_counted_products`)."""
    counted = _counted_products(ordered)
    return ordered[(counted - 1) // 2].price if counted else None


@answer_only
def _median_recommendation(ordered: list[_PricedProduct]) -> tuple[int | None, str]:
    """Which product of the answer is the Recommended, as (index, status).

    Owner rules of 2026-10-15 and 2026-10-16:
    - the middle product by price over the whole answer: of 45, the 23rd; of an even
      number, the cheaper of the two middle ones;
    - before the middle is found, a dearest product costing at least twice the next
      dearest does not count, and again for the next one. It stays in the list;
    - since his «Να επιτρέψεις τα προϊόντα χωρίς barcode» (29 December 2026, `data/recommended_switch.json` on) the middle
      product is the Recommended with or without an EAN/GTIN; of two at the same price, the one that carries it;
    - until then, and with the switch off, it must carry one, so that "not cheaper elsewhere on PicWise" can be known: if
      the middle product has none, the nearest to it in price that has one, the cheaper of two equally near; with none in
      the middle half, there is no Recommended, and the cheapest are shown;
    - a set of two things ("Kettle & Four-Slice Toaster Set") or a vintage piece of its year gives its place to the
      nearest product that is neither, where at least one in three is not (`_stands_apart`, 27 December 2026).

    The card says "Mid-priced for this category", so whichever it is stands between the cheapest and the dearest that
    count, in the middle half of the prices (28 December 2026): looking for a code alone, "white desk" recommended one of
    £1,116, thirteen times the middle, and within that half "shelves" still one of £522.95 of a middle £130 and "office
    chair" one of £177.99 of £110 (30 December 2026), which is why the code no longer moves it.
    """
    counted = _counted_products(ordered)
    if counted < _RECOMMENDED_MIN_PRODUCTS:
        return None, "too_few_products"
    middle_price = ordered[(counted - 1) // 2].price
    lowest, highest = ordered[0].price, ordered[counted - 1].price
    if not lowest < middle_price < highest:
        # One price for all, or the middle at an end: no product is mid-priced.
        return None, "too_few_products"
    edge = counted // 4
    may_be = [
        (abs(entry.price - middle_price), entry.price, not entry.key.startswith("gtin:"), index)
        for index, entry in enumerate(ordered[edge : counted - edge], start=edge)
        if lowest < entry.price < highest
    ]
    if not _recommended_without_code():
        may_be = [rank for rank in may_be if ordered[rank[-1]].key.startswith("gtin:")]
    if not may_be:
        return None, "no_product_code"
    best = min(may_be)[-1]
    if _stands_apart(ordered[best].product.title):
        ordinary = [rank for rank in may_be if not _stands_apart(ordered[rank[-1]].product.title)]
        if ordinary and 3 * len(ordinary) >= len(may_be):
            return min(ordinary)[-1], "recommended"
    return best, "recommended"


# The owner's word on a Recommended without a barcode; read once. For a measure on a copy of the catalogue, never set on
# the server: "on" or "off" in place of the file's `on`.
_RECOMMENDED_SWITCH = Path(__file__).resolve().parents[2] / "data" / "recommended_switch.json"
_RECOMMENDED_WITHOUT_CODE: list[bool] = []


@answer_only
def _recommended_without_code() -> bool:
    asked = os.environ.get("PICWISE_RECOMMENDED_WITHOUT_CODE", "")
    if asked:
        return asked == "on"
    if not _RECOMMENDED_WITHOUT_CODE:
        try:
            held = json.loads(_RECOMMENDED_SWITCH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            held = {}
        _RECOMMENDED_WITHOUT_CODE.append(isinstance(held, dict) and held.get("on") is True)
    return _RECOMMENDED_WITHOUT_CODE[0]


# "1997 Vintage Chanel Logo Clip-On Earrings", "2007 Chanel Logo Belt": worn before, as their shop says by the year.
_OF_ITS_YEAR_RE = re.compile(r"\A\W*(?:19[3-9]\d|20[01]\d)s?\s", flags=re.IGNORECASE)


def _stands_apart(title: str) -> bool:
    """Is a product no first example of its kind: two things sold as one ("toaster" had a kettle and toaster set for its
    Recommended), or a piece of 1997 ("earrings", £975)?"""
    return bool(_OF_ITS_YEAR_RE.match(str(title or ""))) or sold_with_another(str(title or ""))


# How a product made for another brand's says so ("Compatible ... Canon", "Replacement
# Filter", "Suitable for"): with these, a brand's name in a title is no word of its own.
_FOR_A_BRAND = r"compatible|compatibility|replacement|replacements|fits|to\s+fit|suitable\s+for"


def _brand_members(
    brand: BrandAnswer,
    words: tuple[str, ...],
    members: list[tuple[ProviderProduct, dict[str, str]]],
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
) -> list[tuple[ProviderProduct, dict[str, str]]] | None:
    """The kind's products of a brand a search names with the kind (the Decision Contract,
    "The catalogue's brands", point 5; owner, 2026-11-20: «Μόνο της Canon», after the measure
    found "canon ink cartridge" opening with other brands' compatibles naming Canon): those
    whose brand is the brand, written however, or one of the brands whose names begin with
    it; and those whose feed gives none, or a placeholder, when their title begins with its
    name. None, the search then read as before (the brand's words carried anywhere), when
    the brand sells none of the kind, or its own are fewer than `OWN_SHARE` of its own and
    the others carrying its name as a word of their own, not as made for it: the words are
    then the others' ("rose gold ring", "oxford shoes")."""
    places = _brand_places(eligible, eligible_fields)
    owned = {id(eligible[place]) for key in brand.keys for place in places.get(key, ())}
    unbranded = {id(eligible[place]) for place in places.get("", ())}
    name = spoken(brand.name)
    units = _filter_units(words, {})
    for_it = re.compile(
        rf"\b(?:{_FOR_A_BRAND}|for\s+(?:use\s+with\s+|the\s+)?{re.escape(words[0])})\b", flags=re.IGNORECASE
    )
    others = 0
    own: list[tuple[ProviderProduct, dict[str, str]]] = []
    for product, fields in members:
        if id(product) in owned or (
            id(product) in unbranded and (plain(product.title) + " ").startswith(name + " ")
        ):
            own.append((product, fields))
        elif all(_carries(unit, _haystack(fields)) for unit in units) and not for_it.search(fields["title"]):
            # Another brand's product naming it, not as made for it: the name is a word of
            # its own there ("Rose Gold Ring", "Oxford Shoes"). One made for the brand
            # ("Compatible ... for Canon") is what the rule leaves out, and counts for none.
            others += 1
    if not own or len(own) < OWN_SHARE * (len(own) + others):
        return None
    return own


@answer_only
def _none_of_the_narrower_kind(
    reading: ConceptReading,
    concept_id: str,
    broader_id: str,
    *,
    safe_max: int,
    shown: int,
    condition_request: tuple[str, ...],
) -> ProviderProductSelectionResult:
    """The answer to a search for a narrower kind of which the catalogue holds no product,
    with its switch on (`narrower_none`): no product, as for a kind with none, and its
    broader kind's name as the search to try first."""
    filters = _wishes(reading, concept_id)
    feed_terms = tuple(reading.feed_terms)
    empty = _price_first_result(
        [],
        (),
        (),
        [],
        [],
        safe_max=safe_max,
        shown=shown,
        understood_concept=concept_id,
        effective_query=" ".join(dict.fromkeys(feed_terms + filters)),
        name_terms=feed_terms,
        condition_request=condition_request,
        also_unmatched=(),
        reason_code="product_concept_understood",
    )
    broader = get_product_concepts_by_id().get(broader_id)
    return replace(empty, try_first=str(broader.primary_english or "") if broader is not None else "")


# Where a title stops naming its product: "Wicker Moses Basket with Stand", "Velvet Cushion - Red", "Cushions/Covers".
_TITLE_NAMES_UNTIL_RE = re.compile(r"\s(?:with|for|in|by|from)\s|\s[-\u2013\u2014|]\s|[,(|/]", flags=re.IGNORECASE)


def _called_so_by_their_shop(
    reading: ConceptReading, eligible: tuple[ProviderProduct, ...], eligible_fields: tuple[dict[str, str], ...]
) -> list[tuple[ProviderProduct, dict[str, str]]]:
    """Where no product is of a kind that the search calls by a name no title is trusted with ("keyring", "door", "throw"):
    those no kind was read for, or that were read as something's accessory ("Leather Watch Box"), whose shop calls them so.

    The name alone: Google's shelf and the title are both of the kind's names ("Personalised Keyring" on "Keychains"; no "CO2
    Generator" among a gardener's things for "generator", no pergola on "Trellises, Arbors & Pergolas" for "trellis"). A name of
    two words that the title ends with ("Leather Watch Box for Men"), or other words of the search, all of them in the title, say
    which thing is meant: "door wedge", "moses basket", "leather watch strap"."""
    concept = get_product_concepts_by_id().get(str(reading.concept_id))
    words = list(reading.concept_words)
    if concept is None or not words or " ".join(words) not in concept.weak:
        return []
    of_the_name = {form for word in (*words, *reading.name_words) for form in _word_forms(word)}
    others = [
        re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, _word_forms(term)))})(?!\w)", flags=re.IGNORECASE)
        for term in reading.filters
        if term not in _CONNECTIVE_TOKENS and term not in of_the_name
    ]
    typed = r"[\s-]+".join([*map(re.escape, words[:-1]), rf"(?:{'|'.join(map(re.escape, _word_forms(words[-1])))})"])
    typed_anywhere = re.compile(rf"(?<!\w)(?:{typed})(?!\w)", flags=re.IGNORECASE)
    any_name = _kind_name_pattern(concept.concept_id)
    a_shelf, in_a_title = re.compile(any_name, flags=re.IGNORECASE), re.compile(rf"(?<!\w)(?:{any_name})(?!\w)", flags=re.IGNORECASE)
    named_last = re.compile(
        rf"(?<!\w)(?:{any_name})(?:\s+(?:\S*\d\S*|single|double|king|super|size|small|medium|large|set|pack))*\Z", flags=re.IGNORECASE
    )
    typed_last = re.compile(rf"(?<!\w)(?:{typed})(?:\s+(?:\S*\d\S*|set|pack))*\Z", flags=re.IGNORECASE)
    index = _kind_index(eligible, eligible_fields)
    places = []
    for held, an_accessory in ((index.no_kind, False), (index.by_kind.get(ACCESSORY_MARKER) or (), True)):
        for place in held:
            product = eligible[place]
            title = " ".join(str(product.title or "").split())
            if not all(word.search(title) for word in others):
                continue
            what_it_is = _TITLE_NAMES_UNTIL_RE.split(title, maxsplit=1)[0]
            called = (bool(others) and typed_anywhere.search(title)) or (len(words) > 1 and typed_last.search(what_it_is))
            if not called and in_a_title.search(title):
                shelf = [part.strip() for part in re.split(r"[&,]|\sand\s", str(product.category_text or "").rsplit(">", 1)[-1]) if part.strip()]
                # "Wine & Liquor Cabinets" are cabinets, "Tile & Shingle Cutters" cutters: a name in the singular is the last one's.
                called = any(a_shelf.fullmatch(part) for part in shelf if part is shelf[-1] or part.endswith("s") or " " not in shelf[-1])
            if called and (not an_accessory or named_last.search(what_it_is)):
                places.append(place)
    return [(eligible[place], eligible_fields[place]) for place in sorted(places)]


# A piece of furniture a shop files among the house's and calls the garden's: "Teak Outdoor Dining Table" under "Dining Tables". It stays a table
# ("folding table"), and is the answer to "outdoor table" too.
_PIECES = {"chair": "chair", "chairs": "chair", "table": "table", "tables": "table", "sofa": "sofa", "sofas": "sofa", "bench": "bench", "benches": "bench"}
_OUTDOORS_RE = re.compile(r"(?<!\w)(?:garden|outdoors?|patio)(?!\w)", flags=re.IGNORECASE)
# A step of a shop's own list says so when it names a piece of furniture too ("Wooden Garden Benches", "Outdoor Coffee Tables") or nothing else
# ("Garden & Outdoor"). Under "Home & Garden" stand the office's chairs and the living room's sofas, under "Sports & Outdoors" the camper's.
_A_STEP_OUTDOORS_RE = re.compile(
    r"(?=.*(?<!\w)(?:garden|outdoors?|patio)(?!\w))(?!.*(?<!\w)(?:home|house|household|indoors?)(?!\w))"
    r"(?:.*(?<!\w)(?:tables?|chairs?|sofas?|bench(?:es)?|furniture|seats?|seating|dining)(?!\w)|(?:\W|(?<!\w)(?:garden|outdoors?|patio|living|and)(?!\w))*\Z)",
    flags=re.IGNORECASE,
)
_A_GARDEN_SET_RE = re.compile(_GARDEN_SET_NAMES, flags=re.IGNORECASE)
# A child's by its title or its shop's list; no "Kid Friendly" sofa, no "La-Z-Boy", no bench "for Adults and Kids".
_A_CHILDS_RE = re.compile(
    r"\A(?!.*(?<!\w)adults?(?!\w)).*(?<!\w)(?<!z-)(?<!lazy )(?:kids?|child|children|childrens|boys?|girls?|juniors?|toddlers?|infants?|nursery|dolls?)(?![\w-])(?!\s+friendly)",
    flags=re.IGNORECASE | re.DOTALL,
)


def _stands_outdoors(fields: dict[str, str]) -> bool:
    """Does a title, or a step of the shop's own list, say garden, outdoor or patio of a piece of furniture?"""
    if _OUTDOORS_RE.search(fields.get("title") or ""):
        return True
    listed = str(fields.get("product_type") or "")
    return _OUTDOORS_RE.search(listed) is not None and any(_A_STEP_OUTDOORS_RE.match(step) for step in re.split(r"[>/|]", listed))


def _the_gardens_pieces(
    reading: ConceptReading,
    held: list[tuple[ProviderProduct, dict[str, str]]],
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
) -> list[tuple[ProviderProduct, dict[str, str]]]:
    """Of a search of the garden's that names a piece ("outdoor coffee table"): the garden's furniture that is one, and the house's tables whose
    title or shop's list says they stand outdoors. Of one that names a set ("garden table and chairs"): the garden's furniture, and the sets the
    shops file among the house's. Of any other ("garden furniture"), or where none is such a piece: the furniture as it is held. Of the house's,
    a camper's or a child's only where the search says so."""
    named = {_PIECES[word]: None for word in reading.concept_words if word in _PIECES}
    if not named or reading.concept_words[-1] not in _PIECES:
        return held

    def says(row: tuple[ProviderProduct, dict[str, str]], words: re.Pattern[str]) -> bool:
        return words.search(f"{row[1].get('title') or ''} {row[1].get('product_type') or ''}") is not None

    a_set, for_a_child = len(named) > 1, not _ASK_FOR_A_CHILDS.isdisjoint(reading.tokens)
    called_so = _A_GARDEN_SET_RE if a_set else re.compile(rf"(?<!\w){next(iter(named))}(?:e?s)?(?!\w)", flags=re.IGNORECASE)
    already = {id(product) for product, _fields in held}
    index = _kind_index(eligible, eligible_fields)
    of_the_house = []
    for place in sorted({place for kind in named for place in _kind_member_places(index, kind, (kind,))}):
        row = (eligible[place], eligible_fields[place])
        if id(row[0]) in already or not _stands_outdoors(row[1]) or (a_set and not says(row, called_so)) or (not for_a_child and says(row, _A_CHILDS_RE)):
            continue
        concepts = _product_concepts(*row)
        its_kind = next((kind for kind in named if kind in concepts), None)
        if its_kind is not None and not concepts & {ACCESSORY_MARKER, UNCERTAIN_MARKER} and _context_allows_member(concepts, its_kind, reading.tokens):
            of_the_house.append(row)
    return [*(row for row in held if a_set or says(row, called_so)), *of_the_house] or held


def _select_products_for_concept(
    reading: ConceptReading,
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    *,
    safe_max: int,
    condition_request: tuple[str, ...] = (),
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
    brand: BrandAnswer | None = None,
    brand_words: tuple[str, ...] = (),
) -> ProviderProductSelectionResult:
    """Every instance of the concept the buyer means that carries their filters, cheapest first.

    With a brand named before the kind ("canon ink cartridge"), only the brand's products
    (`_brand_members`; owner, 2026-11-20: «Μόνο της Canon»).

    The product name is not a text filter here: every candidate is already an instance
    of the concept, established from its feed type by `annotate_product_concepts`. That
    is what lets "πλυντηριο", "plintirio" and "washing machine" reach the same products,
    and what stops a relaxed filter from ever changing the kind of product answered.

    The answer is ordered by price (owner, 2026-10-15). The first page holds the
    Recommended (`_median_recommendation`) and then the cheapest; "More" opens the next
    cheapest, four at a time, as often as asked. `shown` is how many products the page
    holds, a multiple of `safe_max`.
    """

    # What is for riding a motorcycle or for a child, or of a narrower kind that its name does not mean (`_NOT_MEANT_BY`), which the
    # search does not ask for. It answers only when nothing else does:
    # no other product of the kind, of the maker it names, or with all of its words ("ridewell jacket", "leather trousers").
    set_apart: list[tuple[ProviderProduct, dict[str, str]]] = []
    # What is of a kind apart that its words may still mean (`_MAY_BE_MEANT`).
    of_another: list[tuple[ProviderProduct, dict[str, str]]] = []

    def members_for(concept_id: str) -> list[tuple[ProviderProduct, dict[str, str]]]:
        rows = []
        set_apart.clear()
        # Only the products that may be members are read (`_kind_index`), each judged
        # as when every product was.
        index = _kind_index(eligible, eligible_fields)
        for place in _kind_member_places(index, concept_id, reading.feed_terms):
            product, fields = eligible[place], eligible_fields[place]
            concepts = _product_concepts(product, fields)
            if concept_id in concepts:
                if _context_allows_member(concepts, concept_id, reading.tokens):
                    rows.append((product, fields))
                elif _context_allows_member(concepts - _FOR_WHOM_MARKERS - _NOT_MEANT_BY.get(concept_id, frozenset()), concept_id, reading.tokens):
                    set_apart.append((product, fields))
            elif not concepts and _unannotated_product_names_concept(
                fields, reading.feed_terms, concept_id
            ):
                rows.append((product, fields))
        of_another[:] = [(eligible[place], eligible_fields[place]) for other in _MAY_BE_MEANT.get(concept_id, ()) for place in index.by_kind.get(other) or ()]
        return rows

    from . import category_scope

    concept_id = str(reading.concept_id)
    unmatched_name_words: tuple[str, ...] = tuple()
    # A kind the owner's category list closes whole (`category_scope.kind_closed`; owner,
    # 2026-12-04: «Ωραία να κλείσουν εντελώς αυτές»): the night's preparation leaves out its
    # products (`category_scope.settle_kinds`), and no other product is put in its place, none
    # of its broader kind ("backpack" is no search for bags) and none found by its words.
    closed = category_scope.kind_closed(concept_id)
    members = members_for(concept_id) or list(set_apart)
    if concept_id == "garden_furniture":
        members = _the_gardens_pieces(reading, members, eligible, eligible_fields)
    if not members and not closed:
        members = _called_so_by_their_shop(reading, eligible, eligible_fields)
    if (not members and reading.fallback_concept_id and not closed
            and not category_scope.kind_closed(reading.fallback_concept_id)):
        # None of the narrower kind ("σκούπα ρομπότ"): answer with the broader kind it
        # belongs to and say which word of the name could not be honoured. One product
        # of the narrower kind is answer enough: fewer and right (owner, 2026-10-16).
        broader_members = members_for(reading.fallback_concept_id) or list(set_apart)
        if broader_members and narrower_none.shows_none(concept_id):
            # With its switch on, none of it either, as a kind with none shows; its broader
            # kind is the first search the page offers to try (question (8) of 2026-12-25,
            # `narrower_none`).
            return _none_of_the_narrower_kind(
                reading,
                concept_id,
                str(reading.fallback_concept_id),
                safe_max=safe_max,
                shown=shown,
                condition_request=condition_request,
            )
        if broader_members:
            members = broader_members
            concept_id = reading.fallback_concept_id
            unmatched_name_words = reading.fallback_unmatched

    filters = _wishes(reading, concept_id)
    feed_terms = tuple(reading.feed_terms)
    effective_query = " ".join(dict.fromkeys(feed_terms + filters))

    # Owner decision (2026-10-10): products that are not new appear only when asked
    # for. When they are, the answer is the products in that condition; when the feed
    # has none, it is the new ones, and the page says the condition was not matched.
    condition_unmatched: tuple[str, ...] = tuple()
    if condition_request:
        asked_for = [row for row in members if product_non_new_condition(row[0])]
        if asked_for:
            members = asked_for
        else:
            condition_unmatched = (condition_request[0],)

    if brand is not None and brand_words:
        # "Vent axia fan" asks for the maker's fans, which move a building's air.
        not_meant = _NOT_MEANT_BY.get(concept_id, frozenset())
        range_of = [*members, *(row for row in set_apart if not not_meant.isdisjoint(_product_concepts(*row)))] if not_meant else members
        own = _brand_members(brand, brand_words, range_of, eligible, eligible_fields)
        if own is None and (set_apart or of_another):
            own = _brand_members(brand, brand_words, [*set_apart, *of_another], eligible, eligible_fields)
        if own is not None:
            members = own
            # Of what is set apart its own alone: "hoka black trainers" was answered with another maker's riding shoes (30 December 2026).
            set_apart = _brand_members(brand, brand_words, set_apart, eligible, eligible_fields) or []
            of_another = _brand_members(brand, brand_words, of_another, eligible, eligible_fields) or []
            named = set(brand_words)
            filters = tuple(term for term in filters if term not in named)
    brand_words = frozenset(
        word for _product, fields in members for word in fields.get("brand", "").split()
    )
    modifier, kind_names = _kind_modifier(reading, brand_words), _kind_name_pattern(concept_id)

    numbers_apart = _numbers_apart(reading, filters, eligible_fields)

    # What is worn is of the first colour its title names, where the search says one colour.
    in_turn = concept_id in kinds_worn() and len(COLOURS.intersection(_one_colour(filters, {})[0])) == 1

    asked, of_no_maker, of_nobody = frozenset(reading.tokens), frozenset(), frozenset()

    def units_of(apart: frozenset[tuple[str, str]] = frozenset(), *, in_turn: bool = in_turn) -> tuple[_FilterUnit, ...]:
        made = _filter_units(
            filters,
            reading.filter_sources,
            spec_values=frozenset(spec.token for spec in reading.specs),
            modifier=modifier,
            kind_names=kind_names,
            # The words of a name that says which of the kind is meant, asked for as a spec is.
            name_words=tuple(reading.name_words),
            apart=apart | numbers_apart,
            part_counted=_part_counted(reading),
            kind=concept_id,
            colours_in_turn=in_turn,
            named_as=tuple(reading.concept_words),
        )
        return tuple(
            replace(unit, no_makers=asked) if len(unit.terms) == 1 and unit.terms[0] in of_no_maker
            else replace(unit, pattern=_NOBODY_RE, beside=None, no_makers=asked) if len(unit.terms) == 1 and unit.terms[0] in of_nobody else unit
            for unit in made
        )

    units = units_of()
    haystacks = [_haystack(fields) for _product, fields in members]
    of_no_maker, of_nobody = _said_of_no_maker(concept_id, units, haystacks, tuple(reading.tokens))
    if of_no_maker or of_nobody:
        units = units_of()
    if not _ASK_FOR_A_CHILDS.isdisjoint(filters):
        # What the night's reading marked as a child's says so, in whatever words of its own: "Boys Blue Baseball Cap" is a "kids hat".
        haystacks = [
            {**haystack, **{scope: f"{haystack.get(scope, '')} kids" for scope in (_FILTER_FIELDS, _TITLE_ALONE)}}
            if JUNIOR_MARKER in _product_concepts(*row) else haystack
            for row, haystack in zip(members, haystacks)
        ]
    if in_turn and not any(all(_carries(unit, haystack) for unit in units) for haystack in haystacks):
        # None with every word has the colour first: those that have it second, where they answer more.
        anywhere = units_of(in_turn=False)
        if any(all(_carries(unit, haystack) for unit in anywhere) for haystack in haystacks) or not any(
            _carries(unit, haystack) for unit in units if unit.first_colour for haystack in haystacks
        ):
            in_turn, units = False, anywhere
    of_another = _of_another_by_name(filters, of_another)
    if (set_apart or of_another) and units and not any(all(_carries(unit, haystack) for unit in units) for haystack in haystacks):
        held = {id(product) for product, _fields in members}
        for row in (*set_apart, *of_another):
            haystack = _haystack(row[1])
            if id(row[0]) not in held and all(_carries(unit, haystack) for unit in units):
                members, haystacks = [*members, row], [*haystacks, haystack]
    faux_too: frozenset[tuple[str, ...]] = frozenset()
    if any(unit.terms == ("leather",) for unit in units) and not any(all(_carries(unit, haystack) for unit in units) for haystack in haystacks):
        # None of leather has all the words: what the shops call faux leather, where it has them.
        said = units_of(frozenset({("leather",)}), in_turn=in_turn)
        if any(all(_carries(unit, haystack) for unit in said) for haystack in haystacks):
            units, faux_too = said, frozenset({("leather",)})
    members, haystacks = _for_whom_asked(units, members, haystacks, concept_id, tuple(reading.tokens))
    nowhere = faux_too | frozenset(
        unit.terms
        for unit in units
        if (unit.terms in _PAIRS_READ_APART or _a_size_before_a_name(unit.terms, reading))
        and not any(_carries(unit, haystack) for haystack in haystacks)
    )
    if nowhere:
        units = units_of(nowhere, in_turn=in_turn)
    # Owner, 2026-11-07: a word the kind cannot explain ("laptop bgs", "tv stand") means
    # the search is not for the kind: never its products (`_unexplained_words`).
    unexplained = _unexplained_words(reading, concept_id, units, haystacks, eligible_fields)
    if unexplained:
        # For a closed kind, none found by its words in its place: the question alone.
        by_words = None if closed else _doubtful_products_by_words(
            reading,
            concept_id,
            filters,
            eligible,
            eligible_fields,
            safe_max=safe_max,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            condition_request=condition_request,
        )
        if by_words is not None:
            return by_words
        return _unsure_reading_selection(
            reading,
            unexplained,
            eligible,
            eligible_fields,
            safe_max=safe_max,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            condition_request=condition_request,
        )
    kept, dropped, ordered = _price_first_answer(members, haystacks, units, page_size=safe_max)
    # Owner, 2026-11-05 (the decision contract, "The main kind only", point 7): a word of
    # the search no product of the kind carries ("vitamin tablets", "life jacket") may be
    # what the products set aside as doubtful are, and those are found by their words.
    if not closed and any(not any(_carries(unit, haystack) for haystack in haystacks) for unit in units):
        by_words = _doubtful_products_by_words(
            reading,
            concept_id,
            filters,
            eligible,
            eligible_fields,
            safe_max=safe_max,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            condition_request=condition_request,
        )
        if by_words is not None:
            return by_words
    return _price_first_result(
        ordered,
        kept,
        dropped,
        members,
        haystacks,
        safe_max=safe_max,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        understood_concept=concept_id,
        effective_query=effective_query,
        name_terms=feed_terms,
        condition_request=condition_request,
        also_unmatched=tuple(reading.judgements) + tuple(unmatched_name_words) + condition_unmatched,
        reason_code="product_concept_understood",
        fitting_for=fitting_for,
    )


# Owner, 2026-11-07 (the debugging): «Ναι σε όλα», to "Did you mean ...?" rather than a
# guess. Words that describe a product, never rename it, wherever they stand in a search:
# "kettle chrome", "small washing machine", "sofa navy".
_DESCRIBING_WORDS = frozenset(
    """
    black white grey gray silver gold red blue green yellow orange pink purple brown beige
    cream navy teal ivory charcoal khaki olive burgundy turquoise lilac mint coral mustard
    multicolour multicolor clear transparent matt matte gloss glossy metallic
    wood wooden oak pine walnut bamboo metal steel stainless chrome aluminium aluminum brass
    copper glass ceramic plastic leather faux fabric cotton linen wool velvet silk polyester
    rubber marble stone granite mesh
    small medium large big little mini tiny compact slim thin thick wide narrow tall long
    short huge giant double single twin king queen super extra xl xxl xs
    basic basics modern vintage retro classic rustic industrial contemporary luxury premium deluxe
    professional heavy duty lightweight light strong powerful fast silent quiet soft hard
    warm round square rectangular oval folding foldable adjustable portable outdoor indoor
    new latest set
    wedding guest party prom evening cocktail everyday occasion casual formal smart summer winter spring autumn
    cosy cozy comfy comfortable stylish elegant trendy cute pretty beautiful fancy fashionable designer
    denim fleece knitted thermal zip cropped sleeveless scented rose slate dark plain satin lace striped padded quilted lined
    stretch gym yoga running training workout sport sports ladies womens mens childrens boys girls toddler christmas xmas vertical
    hybrid wedge bundle off musical magnetic bubble picnic laundry breakfast acoustic artificial school
    stovetop tabletop floating rotary foam solid retractable snap
    tan nude camel taupe sage rust peach lavender fuchsia maroon mauve emerald bronze ecru terracotta
    """.split()
)
# What describes one kind, typed before its name, and is another thing's name too: a "mallet putter" is no hammer and a "pencil skirt" writes
# nothing. With 215 putters in stock the covers made for "mallet putters" were the answer, and "knee high boots", "sun hat" and "soldering iron
# kit" found nothing (1 January 2027). A wider kind's words are its narrower kinds' too. After the name they are another thing ("putter shaft").
_SAID_OF_A_KIND = {
    kind: frozenset(words.split())
    for kind, words in (
        ("putter", "mallet blade blades centre center shaft shafted face balanced toe hang counterbalanced"),
        ("golf_irons", "blade blades cavity back muscle forged game improvement players"),
        ("skirt", "pencil skater tulip"),
        ("boots", "platform knee thigh high calf ankle"),
        ("shoes", "platform court"),
        ("hat", "sun bobble"),
        ("clamp", "quick grip"),
        ("tyres", " ".join(sorted(_ASKED_OF_ANY_TYRE))),
        # A child's bed in the shape of one.
        ("mattress", "truck car race tractor"),
    )
}
_SAID_AFTER_A_KIND = {"soldering_iron": frozenset({"kit", "kits"})}
# Whose a thing is, or how it stands, though it stands in a kind's name too: "quad helmet", "lorry clock", "swivel lamp" ("quad tyres", "lorry
# mattress", "swivel wrench"). A "quad bike" is no bicycle.
_SAID_OF_ANY_KIND = frozenset("quad quads atv atvs utv lorry lorries boat boats static swivel".split())
# Words of a size or a count: "shoes size 9", "batteries pack of 4".
_MEASURE_WORDS = frozenset(
    "size sizes pack packs pcs piece pieces pair pairs count litre litres liter liters ml inch inches".split()
)
# What a thing is for, with its "for" left out: where it goes, whose it is, what ails them, what they do with it. None of these words is the
# name of a thing, so "mattress bad back" and "wardrobe small bedroom" ask for a mattress and a wardrobe, where a "sofa leg" is a leg.
_A_NEED_SAID_SHORT = frozenset(
    """
    bedroom living room lounge hall hallway landing kitchen bathroom toilet conservatory garage alcove nursery loft attic porch utility caravan
    motorhome campervan boat space spaces flat apartment studio home
    beginner beginners student students senior seniors elderly teenager teenagers teen teens adult adults girlfriend boyfriend wife husband mum
    mother dad father nan grandma grandad sister brother friend friends
    bad back neck pain hip knee knees shoulder shoulders foot feet sensitive ears skin sleeper sleepers side front
    work working uni university college video photo photos editing drawing typing reading commuting walking hiking swimming cycling snow ski
    skiing beach holiday holidays travel travelling camping fishing sleeping concrete masonry brick induction floors carpets stairs hair pets
    boil bagel bagels lasting person people
    """.split()
)
# Of these, what may stand before the name too without making another thing of it: a room ("bedroom lamp"; a "work bench" is no bench),
# and what is worn for something ("snow boots").
_ROOMS = frozenset("bedroom living room lounge hall hallway landing kitchen bathroom conservatory garage nursery loft attic porch utility caravan motorhome campervan flat apartment studio home".split())
_WORN_FOR = frozenset("work walking hiking cycling snow ski skiing beach holiday holidays travel fishing camping uni".split())
# Shops a search may name after the thing, whose names say nothing else: "sofa john lewis" had answered with nothing, taken for the name of
# another product. The page says that it could not match them.
_OTHER_SHOPS = frozenset(
    """
    argos ikea john lewis amazon ebay currys dunelm dfs screwfix toolstation wickes homebase wilko aldi lidl tesco asda sainsburys sainsbury's
    morrisons superdrug halfords asos primark matalan debenhams harrods selfridges wayfair sofology scs costco etsy temu shein aliexpress
    hobbycraft smyths littlewoods next zara jd direct
    """.split()
)
# Words that say nothing of what a maker makes where they stand in its longer name: "basic tops" showed the two of "Basic Pleasure Mode". Of others
# the maker's name speaks as the title does: "Bosch Professional", "Long Tall Sally", "Bathroom Origins".
_SAYS_NOTHING_OF_A_MAKER = frozenset({"basic", "basics"})
# What no title says: the first name of somebody none of whose things are here.
_NOBODY_RE = re.compile(r"(?!)")


def _said_of_no_maker(
    concept_id: str, units: tuple[_FilterUnit, ...], haystacks: list[dict[tuple[str, ...], str]], tokens: tuple[str, ...]
) -> tuple[frozenset[str], frozenset[str]]:
    """The words of a search that one word of a maker's longer name does not answer for: "basic", and in a search for a scent the first name of
    somebody else (1 January 2027), unless the word beside it is a slip of a name the maker goes on with ("christian diro"): where that word is a
    maker himself ("jeanne lanvin" is Lanvin's Jeanne, no Jeanne Arthes); and, apart, where it is found nowhere, so that the first name is nobody's
    here: "john galliano perfume" showed John Varvatos', "taylor swift perfume" Taylor of London's."""
    alone = {unit.terms[0]: unit for unit in units if len(unit.terms) == 1 and unit.terms[0].isalpha() and not unit.a_colour_among}
    told, nobodys = {word for word in alone if word in _SAYS_NOTHING_OF_A_MAKER}, set()
    if not is_of_a_scent(concept_id):
        return frozenset(told), frozenset()
    makers: list[list[str]] | None = None
    for first, second in zip(tokens, tokens[1:]):
        for name, other in ((first, second), (second, first)):
            if name not in alone or other not in alone or name not in FIRST_NAMES or name in GOES_BY_A_FIRST_NAME or not is_a_surname(other):
                continue
            if makers is None:
                makers = [brand.split() for brand in {haystack.get(_BRAND_ALONE, "") for haystack in haystacks}]
            if a_slip_of_any(other, {part for maker in makers if name in maker for part in maker if part != name}):
                continue
            if [other] in makers:
                told.add(name)
            elif not any(_carries(alone[other], haystack) for haystack in haystacks):
                nobodys.add(name)
    return frozenset(told), frozenset(nobodys)


_BRAND_NAMES: list[object] = [None, frozenset()]


def _catalogue_brand_names(eligible_fields: tuple[dict[str, str], ...]) -> frozenset[str]:
    """The brands of the catalogue a search reads, each as its whole name, kept where
    three products or more carry it: "bosch" in "bosch washing machine" asks for a brand,
    never for another kind. Worked out once for each catalogue."""
    if _BRAND_NAMES[0] is eligible_fields:
        return _BRAND_NAMES[1]  # type: ignore[return-value]
    counts = Counter(" ".join(str(fields.get("brand") or "").split()) for fields in eligible_fields)
    names = frozenset(name for name, count in counts.items() if name and count >= 3)
    _BRAND_NAMES[0], _BRAND_NAMES[1] = eligible_fields, names
    return names


def _unexplained_words(
    reading: ConceptReading,
    concept_id: str,
    units: tuple[_FilterUnit, ...],
    haystacks: list[dict[tuple[str, ...], str]],
    eligible_fields: tuple[dict[str, str], ...],
) -> tuple[str, ...]:
    """The words of a search for a kind that say it means another thing, which no product
    of the kind carries (owner, 2026-11-07: «Ναι σε όλα», to "Did you mean ...?" rather
    than a guess; the debugging found "laptop bgs" answered with laptops, "tv stand" with
    televisions, "coffee grinder" with angle grinders).

    A word explains itself when the kind's products carry it, or it is a preference, a
    spec, a number, a size, a word that describes (`_DESCRIBING_WORDS`), a brand of the
    catalogue, or what the product is for (after "for", "with"). Of the rest:
    - one after the kind's name renames it: English puts the noun that names the product
      last ("tv stand", "table saw", "laptop bgs");
    - one before it is a need, as "quiet" or "comfortable" are, unless it is a word of
      another kind's name ("coffee grinder", "garden chair") or, with the kind's name,
      close to another kind's name ("gme table" for game table, "pant pot" for plant
      pot): a word the vocabulary does not hold is not taken for a slip on its own.
    """
    if concept_id in GAMES_KINDS:
        # What stands before "ps5 games" is a game's name or what it is about, and may be any word: "football games ps5".
        return ()
    after = set(reading.words_after_name)
    needs = set(reading.need_words)
    named = set(reading.product_words)
    related = set(broader_concepts(concept_id)) | {
        kind for kind in get_product_concepts_by_id() if concept_id in broader_concepts(kind)
    }
    brands: frozenset[str] | None = None
    of_others = words_in_other_names(tuple(reading.tokens))
    found: list[str] = []
    for unit in units:
        if unit.known or unit.no_makers or any(_carries(unit, haystack) for haystack in haystacks):
            continue
        if of_others.intersection(unit.terms):
            continue
        if any(char.isdigit() for term in unit.terms for char in term):
            continue
        word = unit.terms[-1]
        if word in needs or word not in named or word in _MEASURE_WORDS or word in _DESCRIBING_WORDS or word in _OTHER_SHOPS:
            continue
        if word in _ROOMS and (word, concept_id) != ("garage", "door") and not (word == "home" and concept_id in kinds_worn()):
            continue  # A club's "home shirt" is no shirt for the house.
        if word in _SAID_OF_ANY_KIND and word not in after and "bicycle" not in related | {concept_id}:
            continue
        of_a_kind = _SAID_AFTER_A_KIND if word in after else _SAID_OF_A_KIND
        if any(set(" ".join(unit.terms).split()) <= of_a_kind.get(kind, frozenset()) for kind in broader_concepts(concept_id)):
            continue
        if word in _WORN_FOR and concept_id in kinds_worn() and concept_id != "costume":
            continue  # "Snow boots", "work shirt"; a "swimming costume" is no fancy dress.
        if word in after and (word in _A_NEED_SAID_SHORT or word in ("pet", "dog", "cat") and "hair" in after):
            continue  # "Vacuum pet hair": what it has to pick up. Before the name it may name another thing: "work bench", "hair crimper".
        if brands is None:
            brands = _catalogue_brand_names(eligible_fields)
        if unit.display in brands or word in brands:
            continue
        if word in after:
            found.append(unit.display)
        elif kinds_named_by_word(word) - related or suggest_product_names(
            " ".join(reading.product_words), covering=(word,)
        ):
            found.append(unit.display)
    return tuple(found)


# How many words may stand between two of a name's in a title: "Wine and Glass Rack", "Basketball Hoop and Backboard", never "Pet Friendly Bamboo
# Design Sofa Bed"; and none across a dash, a bracket or a "with" ("Golf Trolley - XL Lithium Battery", "Printer (with stand)").
_BETWEEN_TWO_WORDS = 2
# After a "for" more: "Battery for Makita DHP482 Cordless Drill".
_AFTER_FOR = 7
_A_NAME_ENDS_RE = re.compile(r"\s[-\u2013\u2014+|]\s|[;:()\[\]\u2013\u2014]|(?<![\w-])(?:with|without|in|on|to|from|by)(?![\w-])", flags=re.IGNORECASE)
# The same name said the other way round: "Battery for Makita Drill" is a drill battery.
_IS_FOR_RE = re.compile(r"(?<![\w-])(?:for|of)(?![\w-])", flags=re.IGNORECASE)
# Another word of the same name right after one: "Bed Pet" of "Bed Pet Friendly", "Toy Bath" of "Toy Bath & Shower Gel"; not "Server Blade 2U",
# "Server Blade - Black", "Server Blade with Fan".
_THE_NAME_GOES_ON_RE = re.compile(r"(?:-|\s+(?:(?:&|\+|and)\s+)?(?!(?:with|without|in|on|to|from|by|for)(?![\w-])))[^\W\d_]{2}", flags=re.IGNORECASE)


def _says_the_name(
    name: tuple[_FilterUnit, ...], kind: frozenset[str], asked: tuple[_FilterUnit, ...], units: tuple[_FilterUnit, ...], text: str, of_another_kind: bool
) -> bool:
    """Does a text say these words as one name: in the order they were typed, side by side or the last of them "for" the first? The search's
    other words (`units`) may stand between: "Garden Kneeler and Seat Bench" is a "garden kneeler bench". Each word no product of the kind
    explained (`asked`) has to stand by its neighbours; the kind's own need not stand together ("patio furniture covers" are "Furniture Covers").
    `of_another_kind` says that the product is known to be another thing than the one the search was read as."""

    def near(before: re.Match[str], after: re.Match[str]) -> tuple[bool, list[str]]:
        """Are the two of one name, and the words between them, the search's own left out."""
        between = text[before.end() : after.start()]
        if before.end() > after.start() or _A_NAME_ENDS_RE.search(between):
            return False, []
        for unit in units:
            between = unit.pattern.sub(" ", between)
        return True, _WORD_RE.findall(between)

    def as_typed(first: re.Match[str], second: re.Match[str]) -> bool:
        # A model's code, and whom it is for, are no words of the name: "Rain V2 Men's Over Suit".
        together, between = near(first, second)
        return together and len(
            [word for word in between if len(word) > 1 and word.isalpha() and word.lower() not in _AUDIENCE_FORMS and word != "and"]
        ) <= _BETWEEN_TWO_WORDS

    def turned_round(first: re.Match[str], second: re.Match[str], first_is_the_kind: bool, second_is_the_kind: bool) -> bool:
        together, between = near(second, first)
        words = [word for word in between if word != "and"]
        if not together:
            return False
        if _IS_FOR_RE.search(text[second.end() : first.start()]):
            return len(words) <= _AFTER_FOR
        # Two words that only describe may change places ("Tree Bench Circular Garden Seat"). The kind's own comes first where the other ends the
        # name, "Server Blade 2U" for a "blade server"; a "Sofa Bed Pet Friendly" is no "pet bed", and a "Cable Jumper", known to be a jumper, no
        # "jumper cable".
        if not first_is_the_kind and not second_is_the_kind:
            return len(words) <= 1
        return not words and ("and" in between or (not first_is_the_kind and not of_another_kind and _THE_NAME_GOES_ON_RE.match(text, first.end()) is None))

    said = [list(unit.pattern.finditer(text)) for unit in name]
    of_the_kind = [not kind.isdisjoint(unit.terms) for unit in name]
    return all(
        any(as_typed(one, other) or turned_round(one, other, of_the_kind[at], of_the_kind[at + 1]) for one in said[at] for other in said[at + 1])
        for at in range(len(said) - 1)
        if name[at] in asked or name[at + 1] in asked
    )


# The kinds of toy that have a name of their own.
_TOYS = frozenset(
    "toy soft_toy doll dolls_house building_blocks lego playset playhouse play_tent sandpit train_set rc_car ride_on_car jigsaw_puzzle board_game card_game".split()
)


def _a_guess(by_words: ProviderProductSelectionResult, units: tuple[_FilterUnit, ...], reading: ConceptReading, unexplained: tuple[str, ...]) -> bool:
    """Is this answer of a few products only a guess: does not one of them say the name of the search, its kind's word with the words no
    product of the kind explained, as a name?

    All the words somewhere in a title name nothing: "pet bed" was answered with a sofa bed at £830 ("Pet Friendly Bamboo Design Sofa Bed"),
    "baby hat" with a lamp, "bath toys" with a perfume ("Toy Boy Gift Set ... Bath & Shower Gel") and "desk organiser" with a dressing table,
    each "the only product PicWise found" (1 January 2027). The other words of the search, a colour or a size, may stand anywhere; a maker's are
    its brand, and what it makes is then no other known thing ("hugo boss jeans" was a perfume, "Hugo Jeans"); and what a thing is without ("bed no
    mattress") is no part of its name."""
    if by_words.matched_count > len(by_words.selected_products) or "no" in reading.product_words:
        return False
    kind = frozenset({*reading.concept_words, *reading.feed_terms})
    name = tuple(unit for unit in units if unit.display in unexplained or not kind.isdisjoint(unit.terms))
    asked = tuple(unit for unit in units if unit.display in unexplained)
    if len(name) < 2 or not asked:
        return False
    the_same = {reading.concept_id, *broader_concepts(reading.concept_id or "")}
    if the_same & {"garden_furniture", *_PIECES.values()}:
        # A garden's chair is a chair: "Reclining Garden Chair Zero Gravity".
        the_same |= {"garden_furniture", *_PIECES.values()}
    for product in by_words.selected_products:
        fields = _product_search_fields(product)
        title, brand = fields.get("title") or "", fields.get("brand") or ""
        kinds = {kind for kind in _product_concepts(product, fields) if not kind.startswith("__")}
        of_another_kind = bool(kinds) and kinds.isdisjoint(the_same)
        if reading.concept_id == "toy" and not kinds.isdisjoint(_TOYS):
            # It is a toy, and says the word: the building set "Goat Boat" among "toy boats".
            return False
        if all(unit.pattern.search(brand) for unit in asked):
            if not of_another_kind or not set(brand.split()) <= set(reading.tokens):
                return False
            continue
        if any(_says_the_name(name, kind, asked, units, text, of_another_kind) for text in (title, *str(fields.get("product_type") or "").split(">"))):
            return False
    return True


def _unsure_reading_selection(
    reading: ConceptReading,
    unexplained: tuple[str, ...],
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    *,
    safe_max: int,
    shown: int,
    min_price: float | None = None,
    max_price: float | None = None,
    condition_request: tuple[str, ...],
) -> ProviderProductSelectionResult:
    """What a search is answered with when its reading of a kind left words it cannot
    explain: the products that are what all its words name ("tv stand": the stands
    carrying "tv"), as a search for words is answered; else nothing, and the page asks
    "Did you mean ...?" (`live_search_resolver`), never the kind's products."""
    filters = tuple(token for token in reading.product_words if token not in _CONNECTIVE_TOKENS)
    spec_values = frozenset(spec.token for spec in reading.specs) | frozenset(
        token for token in filters if any(char.isdigit() for char in token)
    )
    units = _filter_units(filters, {}, spec_values=spec_values)
    # No product carrying every word: the words search could only drop one, and its answer
    # would not be taken (below), so it is not run ("bth rugs" took 9 s on the server).
    if units and not _carrying_every(units, eligible_fields):
        return ProviderProductSelectionResult(
            status="unsure_reading",
            reason_codes=("unsure_reading",),
            unmatched_query_terms=unexplained,
            condition_request=condition_request,
        )
    by_words = _select_products_by_words(
        reading,
        tuple(reading.product_words),
        eligible,
        eligible_fields,
        safe_max=safe_max,
        condition_request=condition_request,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
    )
    # Whether it is a guess is asked of the whole answer, before the prices the visitor asked for leave some of it out.
    whole = by_words if min_price is None and max_price is None else _select_products_by_words(
        reading, tuple(reading.product_words), eligible, eligible_fields, safe_max=safe_max, condition_request=condition_request, shown=shown
    )
    # Every word, or no answer: a words answer that had to drop one of them is a guess.
    # The debugging's server measure (2026-11-07) found "fire pots" answered with pen
    # pots and "desk lam" with a horse feed, "fire" and "desk" dropped (`_price_first_result`
    # counts no product strong when a word was dropped).
    if (
        by_words.status == "selected"
        and by_words.selected_products
        and by_words.strong_matched_count == by_words.matched_count
        and not _a_guess(whole, units, reading, unexplained)
    ):
        return replace(
            by_words,
            reason_codes=tuple(by_words.reason_codes) + ("unsure_reading_answered_by_words",),
        )
    if by_words.status == "ambiguous_product_family":
        # Products of several kinds say every word ("cushion cut": rings, earrings, necklaces): the page shows the first kind and names the others.
        return replace(by_words, reason_codes=tuple(by_words.reason_codes) + ("unsure_reading_answered_by_words",))
    return ProviderProductSelectionResult(
        status="unsure_reading",
        reason_codes=("unsure_reading",),
        unmatched_query_terms=unexplained,
        condition_request=condition_request,
    )


def _doubtful_products_by_words(
    reading: ConceptReading,
    concept_id: str,
    filters: tuple[str, ...],
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    *,
    safe_max: int,
    shown: int,
    min_price: float | None = None,
    max_price: float | None = None,
    condition_request: tuple[str, ...],
) -> ProviderProductSelectionResult | None:
    """The products whose kind is doubtful that carry every word of a search for a kind,
    when some of its words are carried by none of the kind's products (owner, 2026-11-05;
    the decision contract, "The main kind only", point 7).

    A doubtful product is never found by its kind, so "tablet" lists tablets only; it is
    found by its words: "vitamin tablets" lists the vitamin tablets a pharmacy files under
    "Vitamins & Supplements", which carry "vitamin" and a name of the kind in their own
    title or type. Each word is read as the kind's filters are, as a whole word with its
    plural, and the kind's name as any of its names ("mice" for "mouse"). The page names
    no kind for them. None when no doubtful product carries every word: the answer is
    then the kind's products, and the page says which word it could not match.
    """
    kind_names = _kind_name_pattern(concept_id)
    if not kind_names or not filters:
        return None
    filter_units = _filter_units(
        filters,
        reading.filter_sources,
        spec_values=frozenset(spec.token for spec in reading.specs),
    )
    # Only a product that may carry every filter word is read (`_places_carrying`): the
    # members below must carry them all.
    places = _places_carrying(filter_units, eligible_fields)
    pairs = (
        zip(eligible, eligible_fields)
        if places is None
        else ((eligible[place], eligible_fields[place]) for place in places)
    )
    rows = [
        (product, fields)
        for product, fields in pairs
        if UNCERTAIN_MARKER in _product_concepts(product, fields)
    ]
    if not rows:
        return None
    units = filter_units + (
        _FilterUnit(
            display=" ".join(reading.concept_words) or concept_id.replace("_", " "),
            terms=tuple(reading.feed_terms) or (concept_id,),
            pattern=re.compile(rf"(?<!\w)(?:{kind_names})(?!\w)", flags=re.IGNORECASE),
            fields=_KIND_PHRASE_FIELDS,
        ),
    )
    members: list[tuple[ProviderProduct, dict[str, str]]] = []
    haystacks: list[dict[tuple[str, ...], str]] = []
    for product, fields in rows:
        haystack = _haystack(fields)
        if all(_carries(unit, haystack) for unit in units):
            members.append((product, fields))
            haystacks.append(haystack)
    if not members:
        return None
    condition_unmatched: tuple[str, ...] = tuple()
    if condition_request:
        asked_for = [index for index, (product, _fields) in enumerate(members) if product_non_new_condition(product)]
        if asked_for:
            members = [members[index] for index in asked_for]
            haystacks = [haystacks[index] for index in asked_for]
        else:
            condition_unmatched = (condition_request[0],)
    kept, dropped, ordered = _price_first_answer(members, haystacks, units, page_size=safe_max)
    return _price_first_result(
        ordered,
        kept,
        dropped,
        members,
        haystacks,
        safe_max=safe_max,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        understood_concept="",
        effective_query=" ".join(dict.fromkeys(tuple(reading.feed_terms) + filters)),
        name_terms=tuple(),
        condition_request=condition_request,
        also_unmatched=condition_unmatched,
        reason_code="product_named_by_words",
        strong_only_if_whole=True,
    )


@answer_only
def _price_first_answer(
    members: list[tuple[ProviderProduct, dict[str, str]]],
    haystacks: list[dict[tuple[str, ...], str]],
    units: tuple[_FilterUnit, ...],
    *,
    page_size: int,
) -> tuple[tuple[_FilterUnit, ...], tuple[_FilterUnit, ...], list[_PricedProduct]]:
    """The words the answer requires and drops, and its products cheapest first."""
    from picwise_search.plain_words import answering_a_page, hidden_unless_asked, not_for_a_page

    kept, dropped = _honoured_filter_units(units, haystacks, page_size=page_size)
    carrying = [
        product
        for (product, _fields), haystack in zip(members, haystacks)
        if all(_carries(unit, haystack) for unit in kept)
    ]
    if not answering_a_page():
        carrying = [product for product in carrying if not hidden_unless_asked(product.title)]
    else:
        # A page given to Google is of its search's answer without jokes in coarse words.
        carrying = [
            product for product in carrying
            if not not_for_a_page(product.title, extract_merchant_name(product.raw if isinstance(product.raw, dict) else {}))
        ]
    return kept, dropped, _without_far_dearer(_price_first_products(carrying))


# A product priced far above the rest of its answer is left out of it (owner, 2026-11-24, of
# GamingKit's iiyama 24" monitor at £1,281,010.87, its feed's price, which ran the bar of
# "monitor" to a million: «Ναι» to hiding a product whose price is far above every other of
# its kind). Far: at least `FAR_DEARER` times the next dearest, in an answer of `FAR_ANSWER`
# products or more. Measured on the live site that day, the 200 searches of the home page and
# its departments (179 with a bar): twenty times in answers of twenty took out only that monitor
# and an ASUS motherboard at the same price (ten times would also take out real products, a
# handmade £880 knife and a £3,504 dinner service); the owner set forty («40 φορές ... είναι
# okay»: shoes of £5,000 exist), which still takes out both.
FAR_DEARER = 40.0
FAR_ANSWER = 20
FAR_LEFT_OUT_MOST = 3


@answer_only
def _without_far_dearer(ordered: list[_PricedProduct]) -> list[_PricedProduct]:
    """`ordered` (cheapest first) without its dearest products priced `FAR_DEARER` times the
    next dearest or more, `FAR_LEFT_OUT_MOST` at most."""
    kept = list(ordered)
    for _ in range(FAR_LEFT_OUT_MOST):
        if len(kept) < FAR_ANSWER:
            break
        dearest = max(range(len(kept)), key=lambda index: kept[index].price)
        others = [entry.price for index, entry in enumerate(kept) if index != dearest]
        if not others or kept[dearest].price < FAR_DEARER * max(others) or max(others) <= 0:
            break
        del kept[dearest]
    return kept


# The price bar's steps (owner, 2026-11-12): how many products of an answer fall in each.
PRICE_BAR_STEPS = 24


@answer_only
def _price_bar(prices: list[float]) -> tuple[float, float, tuple[int, ...]]:
    """An answer's lowest and highest price, and how many of its products fall in each
    of `PRICE_BAR_STEPS` steps between them. The steps are of equal ratios, each price
    the same multiple of the one before (£2, £4, £8 ...), so that a £2 strap and a £400
    watch both have room on one bar; none when every price is the same."""
    if not prices:
        return 0.0, 0.0, ()
    low, high = min(prices), max(prices)
    if high <= low or high <= 0:
        return low, high, ()
    base = max(low, 0.01)
    span = math.log(high / base)
    steps = [0] * PRICE_BAR_STEPS
    for price in prices:
        place = 0.0 if price <= base else math.log(price / base) / span
        steps[min(int(place * PRICE_BAR_STEPS), PRICE_BAR_STEPS - 1)] += 1
    return low, high, tuple(steps)


@answer_only
def _price_first_result(
    ordered: list[_PricedProduct],
    kept: tuple[_FilterUnit, ...],
    dropped: tuple[_FilterUnit, ...],
    members: list[tuple[ProviderProduct, dict[str, str]]],
    haystacks: list[dict[tuple[str, ...], str]],
    *,
    safe_max: int,
    shown: int,
    min_price: float | None = None,
    max_price: float | None = None,
    understood_concept: str,
    effective_query: str,
    name_terms: tuple[str, ...],
    condition_request: tuple[str, ...],
    also_unmatched: tuple[str, ...],
    reason_code: str,
    strong_only_if_whole: bool = False,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
    no_recommended: str = "",
) -> ProviderProductSelectionResult:
    """One price-first answer as the page shows it.

    `no_recommended`, when given, is why the answer has no Recommended whatever its
    prices: a brand's products of several kinds (`brand_list.SEVERAL_KINDS`; owner,
    2026-11-20: «Χωρίς Recommended μέχρι να διαλέξει είδος»).

    The first page holds the Recommended (`_median_recommendation`) and then the
    cheapest; "More" opens the next cheapest, four at a time, as often as asked.
    `shown` is how many products the page holds, a multiple of `safe_max`. With
    `strong_only_if_whole`, the answer counts as a strong match only when it carries
    every word of the search: a search PicWise did not understand is shown on its own
    strength (`is_strong_feed_opportunity_selection`), and a dropped word weakens it.

    `fitting_for`, given the signature of the products the AI layer reads
    (`candidates_signature`), returns the ids of those of them the AI read as fitting
    the buyer's need, from its stored answer, or nothing: those then come first
    (`_fitting_first`). Without it, or with nothing back, the order is the usual one.

    `min_price` is the price the buyer chose on the price bar (owner, 2026-11-12): the
    products below it leave the answer before anything else is worked out, so the
    products on offer, the order, "More" and the counter are those of the products from
    that price, and there is no Recommended (owner, the same day: from £90 it had
    recommended a product of £890, the middle of the prices). A price above the dearest
    product is taken as the dearest's, so an answer never empties. The bar itself is the
    whole answer's, worked out before (`_price_bar`). `max_price`, the price the bar ends
    at, takes the products above it out the same way (owner, 2026-11-15).
    """
    answer_count = len(ordered)
    # Every product stands at the shop's own price, its sale price where the shop gives
    # one (`normalization.sale_price_in_force`): PicWise works out no price (owner,
    # 2026-11-19: «Θα ήθελα να αποφύγουμε τους υπολογισμούς τιμής»; from 2026-11-15 to
    # 2026-11-19 a product stood at its price after an offer that surely applied). A
    # shop's offer is only labelled on its card.
    covered = offers_covering(entry.product for entry in ordered)
    price_low, price_high, price_bins = _price_bar([entry.price for entry in ordered])
    price_from: float | None = None
    if min_price is not None and ordered and float(min_price) > price_low:
        price_from = min(float(min_price), price_high)
        ordered = [entry for entry in ordered if entry.price >= price_from]
    # The price the bar ends at (owner, 2026-11-15: «Ο χρήστης μπορεί να διαλέξει στο
    # φίλτρο τιμής από έως»): the products above it leave the answer too. A price under
    # the cheapest product left is taken as that one's, so an answer never empties.
    price_to: float | None = None
    if max_price is not None and ordered and float(max_price) < price_high:
        price_to = max(float(max_price), min(entry.price for entry in ordered))
        ordered = [entry for entry in ordered if entry.price <= price_to]
    # The Recommended is the middle product in price, each product at the shop's own
    # price, on offer or not (owner, 2026-11-15: «Το προτεινόμενο πρέπει να εξακολουθεί να
    # δείχνει τι μέση τιμή»; from 2026-11-01 it had been a product on offer whenever there
    # was one). After it, every product cheapest first: a product on offer never comes
    # before a cheaper one (owner, 2026-11-15: «Οι προσφορές δεν πρέπει να βγαίνουν πάνω
    # από το φθηνότερο προϊόν»).
    # With a price chosen on the price bar there is no Recommended (owner, 2026-11-12:
    # «Το recommendit πρέπει να ακιρονετε όταν χρησιμοποιεί φίλτρο...σε άλλη περίπτωση δείχνει την μέση τιμή παράδειγμα ο Χρίστης επιλέγει από 90 ευρώ και αυτό προτείνει 890»).
    if price_from is not None or price_to is not None:
        recommended, recommendation_status = None, "price_chosen"
    elif no_recommended:
        recommended, recommendation_status = None, no_recommended
    else:
        recommended_index, recommendation_status = _median_recommendation(ordered)
        recommended = ordered[recommended_index] if recommended_index is not None else None
    rest = [entry for entry in ordered if entry is not recommended]
    on_offer = {id(entry) for entry in rest if id(entry.product) in covered}
    display_order = ([recommended] if recommended is not None else []) + rest
    # The products the AI layer reads, in this usual order, and its stored answer for them.
    signature = candidates_signature(
        (_entry_id(entry), entry.price) for entry in display_order[:AI_CANDIDATES]
    ) if display_order else ""
    fitting: frozenset[str] = frozenset()
    if fitting_for is not None and signature:
        try:
            given = fitting_for(signature) or ()
        except Exception:  # a stored answer that cannot be read changes nothing
            given = ()
        read = {_entry_id(entry) for entry in display_order[:AI_CANDIDATES]}
        fitting = frozenset(str(product_id).strip() for product_id in given) & read
    recommended_among_fitting = False
    if fitting:
        display_order, recommended, recommendation_status = _fitting_first(ordered, fitting)
        recommended_among_fitting = recommended is not None
        rest = [entry for entry in ordered if entry is not recommended]
        on_offer = {id(entry) for entry in rest if id(entry.product) in covered}
    page_size = max(safe_max, -(-max(int(shown or 0), safe_max) // safe_max) * safe_max)
    first_page = display_order[:safe_max]
    opened = display_order[safe_max:page_size]

    # "Lowest price" is for the cheap end of the answer: first-page products priced at
    # or below the Recommended or, with none, at or below the middle price (owner,
    # 2026-10-16 and 2026-10-17). Of three standing desks, the £630.99 one is not the
    # lowest price, though it is on the page.
    # Products put first because they fit are priced anywhere: the cheap end is then the
    # whole answer's, measured against its middle price.
    lowest_price_ceiling = (
        recommended.price if recommended is not None and not fitting else _middle_price(ordered)
    )
    # A product on offer is labelled with its offer, not "Lowest price".
    cheapest_ids = tuple(
        str(entry.product.provider_product_id or "").strip()
        for entry in first_page
        if entry is not recommended
        and id(entry) not in on_offer
        and lowest_price_ceiling is not None
        and entry.price <= lowest_price_ceiling
    )
    shop_counts = tuple(
        (str(entry.product.provider_product_id or "").strip(), entry.shops)
        for entry in first_page + opened
        if entry.shops > 1
    )
    first_place: dict[float, int] = {}
    for place, entry in enumerate(ordered, start=1):
        first_place.setdefault(entry.price, place)
    price_ranks = tuple(
        (str(entry.product.provider_product_id or "").strip(), first_place[entry.price])
        for entry in first_page + opened
    )
    # The variants at the shop of each product shown (owner, 2026-11-19, rules 1 and 2),
    # read from its listings' titles; none when they do not read as variants.
    # With them, what the shop's own pages name in stock (owner, 2026-11-24: «τα νούμερα και
    # τα χρώματα να εμφανίζονται συγκεντρωτικά και στη δική μας κάρτα», «Μόνο τα
    # διαθέσιμα»), and whether its listings differ in price ("From £32.50 (Vintage Indigo)").
    from picwise_checks.page_options import price_words

    variant_lists = tuple(
        (str(entry.product.provider_product_id or "").strip(), kinds)
        for entry in first_page + opened
        for from_pages in (shop_option_values(_shop_options(entry)),)
        for kinds in (
            merged_variants(variant_values(_variant_titles(entry)) if entry.offers else (), from_pages)
            + price_words(_price_from(entry), from_pages),
        )
        if kinds
    )
    variant_marks = tuple(
        (str(entry.product.provider_product_id or "").strip(), entry.marks)
        for entry in first_page + opened
        if entry.marks
    )

    # A filter dropped for the whole answer may still be carried by part of it. Say
    # how many rather than calling it unmatched, and nothing when every product of the
    # answer carries it after all: "Only some match: retro (1 of 1)" would be false.
    fully_unmatched: list[str] = []
    partial: list[tuple[str, int]] = []
    texts = {
        id(product): haystack for (product, _fields), haystack in zip(members, haystacks)
    }
    for unit in dropped:
        count = sum(1 for entry in ordered if _carries(unit, texts.get(id(entry.product), {})))
        if ordered and count == len(ordered):
            continue
        if count:
            partial.append((unit.display, count))
        else:
            fully_unmatched.append(unit.display)
    unmatched = tuple(dict.fromkeys(tuple(fully_unmatched) + also_unmatched))
    required = tuple(term for unit in kept for term in unit.terms)
    common = dict(
        understood_concept=understood_concept,
        effective_query=effective_query,
        required_filter_terms=required,
        required_query_terms=name_terms + required,
        unmatched_query_terms=unmatched,
        partially_matched_terms=tuple(partial),
        condition_request=condition_request,
        price_first=True,
        total_count=len(ordered),
        price_low=price_low,
        price_high=price_high,
        price_bins=price_bins,
        price_from=price_from,
        price_to=price_to,
        answer_count=answer_count,
    )
    if not ordered:
        return ProviderProductSelectionResult(
            status="insufficient_relevant_products",
            matched_count=0,
            strong_matched_count=0,
            selected_products=tuple(),
            reason_codes=("insufficient_relevant_products", reason_code),
            **common,
        )
    return ProviderProductSelectionResult(
        status="selected",
        # Every one is the kind asked for and carries every required filter, which is
        # what "strong" means for a token match.
        matched_count=len(ordered),
        strong_matched_count=0 if strong_only_if_whole and dropped else len(ordered),
        selected_products=tuple(entry.product for entry in first_page),
        more_products=tuple(entry.product for entry in opened),
        reason_codes=("provider_feed_products_selected", reason_code, "price_first"),
        recommended_product_id=(
            str(recommended.product.provider_product_id or "").strip() if recommended else ""
        ),
        recommendation_status=recommendation_status,
        cheapest_product_ids=cheapest_ids,
        shop_counts=shop_counts,
        price_ranks=price_ranks,
        variant_lists=variant_lists,
        variant_marks=variant_marks,
        candidates_signature=signature,
        fitting_product_ids=tuple(_entry_id(entry) for entry in display_order if _entry_id(entry) in fitting),
        recommended_among_fitting=recommended_among_fitting,
        **common,
    )


# Part 3b (2026-10-17): price first for a search whose product the lexicon does not know.
# The words that end the name of the product a search asks for ("lamp for bedroom").
_PURPOSE_TOKENS = frozenset({"for", "with", "without", "gia", "me", "xoris", "choris"})
# The share of the products carrying every word of such a search that must be of one
# known kind for the search to be answered as that kind: "lenovo thinkpad 16gb ram"
# names no kind PicWise knows, and the 59 products carrying its words are laptops.
_DOMINANT_KIND_SHARE = 2 / 3
_KIND_MARKERS = frozenset({ACCESSORY_MARKER, UNCERTAIN_MARKER, PET_MARKER, CAMPING_MARKER, JUNIOR_MARKER, RIDING_MARKER, GOLF_MARKER})
# A second kind holding this share of the answer to a one-word search makes it name
# several kinds (`_head_names_several_kinds`).
_AMBIGUOUS_FAMILY_SHARE = 0.1
# How many kinds an ambiguous search names on the page.
_AMBIGUOUS_FAMILIES_SHOWN = 8


def _search_head_word(
    tokens: tuple[str, ...],
    units: tuple[_FilterUnit, ...],
    members: list[tuple[ProviderProduct, dict[str, str]]],
    carriers_of: Callable[[_FilterUnit], list[int]],
) -> _FilterUnit | None:
    """The word that names the product a search asks for, as the unit that matches it.

    The last word before "for", "with" or "without" that is a word, and not a number, a
    spec, a count's noun ("3 seater"), a preference the lexicon knows or a brand: "dog
    crate", "lamb for bedroom", "inc cartridge epson". A word is read as a brand when
    most of the products carrying it carry it in their brand. `carriers_of` gives the
    members carrying a unit.
    """
    cut = next((i for i, token in enumerate(tokens) if token in _PURPOSE_TOKENS), len(tokens))
    for index in range(cut - 1, -1, -1):
        word = tokens[index]
        if (
            len(word) < 3
            or not word.isalpha()
            or word in _CONNECTIVE_TOKENS
            or word in _qualifier_feed_words()
            or (index >= 1 and _BARE_NUMBER_RE.match(tokens[index - 1]))
        ):
            continue
        unit = next((unit for unit in units if unit.terms == (word,)), None)
        if unit is None:
            continue
        carriers = carriers_of(unit)
        in_brand = sum(1 for i in carriers if word in members[i][1].get("brand", "").split())
        if carriers and in_brand * 2 >= len(carriers):
            continue
        return unit
    return None


def _kind_name(concept_id: str) -> str:
    concept = get_product_concepts_by_id().get(concept_id)
    return concept.english[0] if concept is not None and concept.english else concept_id


def _known_kind_counts(rows: list[tuple[ProviderProduct, dict[str, str]]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for product, fields in rows:
        for concept_id in _product_concepts(product, fields) - _KIND_MARKERS:
            counts[concept_id] = counts.get(concept_id, 0) + 1
    return counts


# A search's last word names what it is for only where one in so many of the products that say every word of it is that thing.
_A_LINE = 4
# A tyre's title says its maker, its line and its size, and nothing else: "pilot sport", "ice guard".
_TOLD_BY_THEIR_LINE = frozenset({"tyres", "motorcycle_tyres", "quad_tyres"})


# What a shop adds to a maker's name: "New Balance Golf", "The North Face".
_ADDED_TO_A_NAME = frozenset({"the", "golf", "uk", "ltd", "limited", "official"})


def _maker_is_said(product: ProviderProduct, tokens: tuple[str, ...]) -> bool:
    """Whether a search says the product's maker: its brand's words, or the word its title begins with where that is no common one, as a shop
    may give no brand, or its own name for one."""
    said = frozenset(tokens)
    maker = frozenset(normalize_spec_text(str(product.brand or "").lower()).split())
    if maker and (maker - _ADDED_TO_A_NAME or maker) <= said:
        return True
    first = (normalize_spec_text(str(product.title or "").lower()).split() or [""])[0]
    return first in said and len(first) > 1 and not is_known_english_word(first) and not first.isdigit()


# Where the name of a title's product ends: "Spider-Man Stress Ball \u2013 Fidget Toy", "Golf Vest - Navy", "Ceiling Light, white, remote control".
_A_NAME_S_END_RE = re.compile(r"\s[-\u2013\u2014]\s|[\u2013\u2014|,:;(\[]|-\s")
_COMES_WITH_RE = re.compile(r"(?<!\w)(?:with|for|incl|includes|including)(?!\w)", re.IGNORECASE)


def _is_titled_so(title: str, words: tuple[str, ...]) -> bool:
    """Whether a title calls its product by the last two words of a search, at the end of its first part: "Spider-Man Stress Ball \u2013 Marvel
    Fidget Toy" is a stress ball, "Pink Disco Ball Hoop Earrings" no disco ball and a "Golf Cart Bag - Black" no golf cart. What comes with
    the product, or is told of it after its name, is not its name: a "LED Ceiling Light with Remote Control" is no remote control."""
    if len(words) < 2:
        return False
    before, last = ("|".join(map(re.escape, _word_forms(word))) for word in words[-2:])
    name = _A_NAME_S_END_RE.split(title, maxsplit=1)[0]
    said = re.search(rf"(?<!\w)(?:{before})[\s-]+(?:{last})(?!\w)(?:\s*\Z|\s+(?:in|with|for)\s)", name, re.IGNORECASE)
    return said is not None and not _COMES_WITH_RE.search(name[: said.start()])


def _is_of_a_line(word: str, concept_id: str) -> bool:
    """Whether the last word of a search is surely said of the products that say it whole, though other products are named by it: a tyre's line,
    or what the products are called themselves ("exercise equipment mats"). "Expert" and "eagle", which name no thing, may be so; "glasses",
    "mask" and "cart" are not, and lamps of blue glass, a badge of a gas mask and a cart's bag are none."""
    if concept_id in _TOLD_BY_THEIR_LINE:
        return not (word.endswith("s") and names_a_thing(word))
    names = [name for kind in broader_concepts(concept_id) for name in get_product_concepts_by_id()[kind].english] if concept_id else []
    return not {form for name in names for form in _word_forms(name.split()[-1])}.isdisjoint(_word_forms(word))


def _dominant_known_kind(rows: list[tuple[ProviderProduct, dict[str, str]]]) -> str:
    """The one known kind most of these products are, or "" when there is none."""
    counts = _known_kind_counts(rows)
    if not counts:
        return ""
    # A broader kind counts every product of its narrower ones; of equal counts the
    # narrower kind is the reading ("laptop" before "computer").
    best = max(counts, key=lambda concept_id: (counts[concept_id], len(broader_concepts(concept_id)), concept_id))
    if counts[best] >= _DOMINANT_KIND_SHARE * len(rows):
        return best
    # A game's name is on its lamp, its case and its passes too: "mario kart" asks for the game, where half of what a
    # card could show under that name is one.
    known = sum(1 for product, fields in rows if any(not kind.startswith("__") for kind in _product_concepts(product, fields)))
    return "video_game" if counts.get("video_game", 0) * 2 >= max(known, 1) else ""


def _families_of(rows: list[tuple[ProviderProduct, dict[str, str]]]) -> tuple[str, ...]:
    """The kinds a set of products falls into, largest first, as the page names them:
    the broadest known kind of each, or its product type."""
    counts: dict[str, int] = {}
    for product, fields in rows:
        kinds = _product_concepts(product, fields) - _KIND_MARKERS
        if kinds:
            name = _kind_name(min(broader_concepts(kind)[-1] for kind in kinds))
        else:
            name = _product_family(product).split(">")[-1].strip()
        if name:
            counts[name] = counts.get(name, 0) + 1
    return tuple(sorted(counts, key=lambda name: (-counts[name], name)))[:_AMBIGUOUS_FAMILIES_SHOWN]


# Fewer products than these that say a search's words do not say what it is for: "lamb for bedroom" is no cat tree with "Lamb Fleece".
_A_SHELF_FROM = 3


def _on_one_shelf(rows: list[tuple[int, ProviderProduct, dict[str, str]]], words: tuple[str, ...]) -> list[int]:
    """The places of the products that say every word of a search, where most of them lie on one shelf of a kind the vocabulary does not
    know: "scorecard holder" and "theraband flexbar" name them as "lenovo thinkpad" names laptops, and had ended on "No products found".
    Accessories and products nobody is sure of are not counted; none where the most are of a known kind, or fewer than three. Where the last
    word names a thing, only the titles that say it right after the word before it count: a holder of scorecards, no jacket with a holder."""
    if names_a_thing(words[-1] if words else ""):
        if len(words) < 2:
            return []
        said = re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, _word_forms(words[-2])))})[ -]+(?:{'|'.join(map(re.escape, _word_forms(words[-1])))})(?!\w)")
        rows = [row for row in rows if said.search(normalize_spec_text(str(row[1].title or "").lower()))]
    shelves: dict[int, str] = {}
    for place, product, fields in rows:
        kinds = _product_concepts(product, fields)
        if not kinds & {ACCESSORY_MARKER, UNCERTAIN_MARKER}:
            shelves[place] = "" if kinds - _KIND_MARKERS else _product_family(product).split(">")[-1].strip()
    if not shelves:
        return []
    shelf, count = Counter(shelves.values()).most_common(1)[0]
    if not shelf or count < _A_SHELF_FROM or count < _DOMINANT_KIND_SHARE * len(shelves):
        return []
    return [place for place, on in shelves.items() if on == shelf]


def _shelf_family(product: ProviderProduct, fields: dict[str, str]) -> str:
    """Where a product is kept: its product type, else its shop's department (the first
    crumb of its first category path), else ""."""
    raw = product.raw if isinstance(product.raw, dict) else {}
    product_type = " ".join(str(raw.get("product_type") or "").split(">")[-1].lower().split())
    if product_type:
        return f"type:{product_type}"
    category = fields.get("category", "")
    first_path = category.split(CATEGORY_FIELD_SEPARATOR)[0] if category else ""
    department = " ".join(first_path.split(">")[0].split())
    return f"department:{department}" if department else ""


def _head_names_several_kinds(
    head: _FilterUnit,
    kept: tuple[_FilterUnit, ...],
    ordered: list[_PricedProduct],
    readings: dict[int, KindWordReading],
    index_of: dict[int, int],
    members: list[tuple[ProviderProduct, dict[str, str]]],
) -> tuple[str, ...]:
    """The kinds a one-word search names, when it names several, else ().

    Measured on the third real feed (2026-10-17): "switch" is a network switch (416), a
    KVM switch (76) or a video switch (19), and price order opened with a £11.99 HDMI
    switch; "tree" is a Christmas tree, a cat tree or a topiary tree; "machine" a coffee,
    binding or stepper machine. PicWise asks which, rather than list them together.
    Products kept apart -- by their product type, or by the shop department they are
    sold in -- are different kinds, and the search is read as naming several when a
    second one holds a tenth of the answer. "gazebo", "hutch", "hammock" and "crate"
    each sit in one department and are answered. A search that says which ("dog
    crate", "network switch") is not read this way; one whose other word no product
    carries ("cofefe machine") is, because the answer is then the head word's alone.
    """
    if any(unit is not head and not unit.known for unit in kept) or not ordered:
        return tuple()
    families: dict[str, int] = {}
    modifiers: dict[str, int] = {}
    for entry in ordered:
        index = index_of.get(id(entry.product))
        if index is None:
            continue
        product, fields = members[index]
        family = _shelf_family(product, fields)
        if family:
            families[family] = families.get(family, 0) + 1
        modifier = readings[index].modifier
        if (
            modifier
            and modifier.isalpha()
            and modifier not in _CONNECTIVE_TOKENS
            and modifier not in fields.get("brand", "").split()
            and modifier not in _qualifier_feed_words()
        ):
            modifiers[modifier] = modifiers.get(modifier, 0) + 1
    large = [family for family, count in families.items() if count >= _AMBIGUOUS_FAMILY_SHARE * len(ordered)]
    if len(large) < 2:
        return tuple()
    word = head.terms[0]
    named = [f"{modifier} {word}" for modifier in sorted(modifiers, key=lambda m: (-modifiers[m], m))]
    if len(named) < 2:
        named = [family.split(":", 1)[1] for family in sorted(large, key=lambda f: (-families[f], f))]
    return tuple(named[:_AMBIGUOUS_FAMILIES_SHOWN])


def _ambiguous_selection(
    families: tuple[str, ...],
    dropped: tuple[_FilterUnit, ...],
    condition_request: tuple[str, ...],
    kinds: tuple[str, ...] = (),
) -> ProviderProductSelectionResult:
    return ProviderProductSelectionResult(
        status="ambiguous_product_family",
        ambiguous_kinds=kinds or families,
        matched_count=0,
        strong_matched_count=0,
        selected_products=tuple(),
        reason_codes=("ambiguous_product_family",),
        unmatched_query_terms=tuple(unit.display for unit in dropped),
        ambiguous_product_families=families,
        condition_request=condition_request,
    )


@lru_cache(maxsize=1024)
def _kinds_told_by_a_word_before(word: str) -> frozenset[str]:
    """The kinds named by this word and another before it, never by it alone: of "gun" the nail gun, the heat gun and the staple gun."""
    return frozenset(
        kind
        for kind, concept in get_product_concepts_by_id().items()
        if any(name.endswith(f" {word}") for name in concept.english) and word not in concept.english
    )


def _others_of_the_same_word(
    head: _FilterUnit, dropped: tuple[_FilterUnit, ...], members: list[tuple[ProviderProduct, dict[str, str]]]
) -> bool:
    """Is what the search's last word finds another thing each time, told by the word before it that the search has not?

    "Water gun" listed 134 nail guns, heat guns and staple guns, "walking pad" knee pads, with "water" and "walking" left out (look 187, 30
    December 2026). Only for a word spelt right that names something: a maker the shops do not have ("noctua cooler") or a word that
    describes leaves the others their place."""
    if not any(
        is_known_english_word(term) and term not in _DESCRIBING_WORDS and term not in _MEASURE_WORDS and term not in _ROOMS
        for unit in dropped
        if unit is not head
        for term in unit.terms
    ):
        return False
    others = frozenset(kind for form in _word_forms(head.terms[0]) for kind in _kinds_told_by_a_word_before(form))
    return bool(members) and bool(others) and all(_product_concepts(product, fields) & others for product, fields in members)


def _select_products_by_words(
    reading: ConceptReading,
    tokens: tuple[str, ...],
    eligible: tuple[ProviderProduct, ...],
    eligible_fields: tuple[dict[str, str], ...],
    *,
    safe_max: int,
    condition_request: tuple[str, ...] = (),
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    numbers: tuple[tuple[str, str], ...] = (),
) -> ProviderProductSelectionResult:
    """Price first for a search whose product PicWise did not understand (part 3b).

    The answer is every product carrying the search's words, cheapest first, read as
    an understood search reads its filters (`_filter_units`). The kind is tested as
    strictly, because price order puts look-alikes first:
    - the word naming the product (`_search_head_word`) must be what the product is
      (`read_kind_word`): "rabbit hutch" lists hutches, not the £14.99 hutch cover. A
      word that is no product's own noun in the feed names no product there: "lamb
      for bedroom" lists nothing, rather than a cat tree with "Lamb Fleece";
    - when no product is that, or the search names no product, and most products
      carrying all its words are one known kind, the answer is that kind:
      "lenovo thinkpad 16gb ram" lists the ThinkPads carrying it;
    - a search that names several kinds is not guessed at: "machine" and "samsung"
      ask which product is meant.
    """
    members = list(zip(eligible, eligible_fields))
    # The place in `eligible_fields` of each member, when they are not all of them.
    member_places: list[int] | None = None
    condition_unmatched: tuple[str, ...] = tuple()
    if condition_request:
        asked_for = [place for place, product in enumerate(eligible) if product_non_new_condition(product)]
        if asked_for:
            member_places = asked_for
            members = [members[place] for place in asked_for]
        else:
            condition_unmatched = (condition_request[0],)
    filters = tuple(token for token in tokens if token not in _CONNECTIVE_TOKENS)
    spec_values = frozenset(spec.token for spec in reading.specs) | frozenset(
        token for token in filters if any(char.isdigit() for char in token)
    )
    units = _filter_units(filters, {}, spec_values=spec_values)
    # Each member's text is read only when a word of the search may be in it: the
    # catalogue's word lookup gives the members that may carry a set of words
    # (`_places_carrying`), and each of them is then read as before.
    position_of = (
        None if member_places is None else {place: position for position, place in enumerate(member_places)}
    )
    texts: dict[int, dict[tuple[str, ...], str]] = {}

    def haystack_at(position: int) -> dict[tuple[str, ...], str]:
        text = texts.get(position)
        if text is None:
            text = texts[position] = _haystack(members[position][1])
        return text

    def may_carry(wanted: tuple[_FilterUnit, ...]) -> Iterable[int]:
        places = _places_carrying(wanted, eligible_fields)
        if places is None:
            return range(len(members))
        if position_of is None:
            return places
        return [position_of[place] for place in places if place in position_of]

    carrier_lists: dict[int, list[int]] = {}

    def carriers_of(unit: _FilterUnit) -> list[int]:
        carriers = carrier_lists.get(id(unit))
        if carriers is None:
            carriers = carrier_lists[id(unit)] = [
                position for position in may_carry((unit,)) if _carries(unit, haystack_at(position))
            ]
        return carriers

    head = _search_head_word(tokens, units, members, carriers_of)
    readings: dict[int, KindWordReading] = {}
    if head is not None:
        forms = _word_forms(head.terms[0])
        for i in carriers_of(head):
            product = members[i][0]
            raw = product.raw if isinstance(product.raw, dict) else {}
            kind_reading = read_kind_word(
                str(raw.get("product_type") or ""), str(product.title or ""), forms
            )
            if kind_reading.names:
                readings[i] = kind_reading
        if not any(kind_reading.as_noun for kind_reading in readings.values()):
            readings = {}
    understood_concept = ""
    chosen: list[int] = []
    if head is not None and head.terms[0] in {"game", "games"} and len(units) > 1:
        rest = tuple(unit for unit in units if unit is not head)
        if not any(all(_carries(unit, haystack_at(i)) for unit in rest) for i in readings):
            # "F1 game": no game's title calls itself one. The video games whose names hold the rest, before the question
            # which of every game in the shops is meant.
            chosen = [
                i
                for i in may_carry(rest)
                if all(_carries(unit, haystack_at(i)) for unit in rest)
                and _product_concepts(*members[i]) & GAMES_KINDS
                and not _product_concepts(*members[i]) & {ACCESSORY_MARKER, UNCERTAIN_MARKER}
            ]
            if chosen:
                readings, units, understood_concept = {}, rest, "video_game"
    whole_at = [i for i in may_carry(units) if all(_carries(unit, haystack_at(i)) for unit in units)] if units else []
    carrying_all = [members[i] for i in whole_at]
    concept_id = understood_concept or _dominant_known_kind(carrying_all)
    if concept_id in GAMES_KINDS:
        # "WWE 2K26": the word a game's name begins with is no kind of product, whatever shelf its shop keeps it on; nor the one it
        # ends with, where one machine alone has it ("mario kart world").
        readings = {}
    elif readings and len(units) > 1 and carrying_all:
        # "Michelin pilot sport", "goodyear eagle", "yokohama ice guard": a pair of headphones called "... Sport" is what the last word
        # names, but the products that say all the words are tyres, 150 of them, and the page had said that nothing was found. "Draper
        # expert" and "stanley fatmax" showed one in seven of theirs, those whose shop gives no type: a line of tools is no thing either.
        # "Hp smart tank", "logitech mx master 3s": a maker's line may end in a thing's name, and be of two products.
        named = sum(_is_titled_so(str(product.title or ""), filters) for product, _fields in carrying_all)
        sure = (
            _is_of_a_line(head.terms[0], concept_id)
            or 2 * sum(_maker_is_said(product, tokens) for product, _fields in carrying_all) > len(carrying_all)
            # Of several kinds the word before is asked of the thing: a "golf vest" may be a gilet, a top or a sweatshirt.
            or (named > 1 and 3 * named >= len(carrying_all) and bool(concept_id or _on_one_shelf([(i, *members[i]) for i in whole_at], filters)))
        )
        if sure or not names_a_thing(head.terms[0]):
            whole = sum(1 for i in readings if all(_carries(unit, haystack_at(i)) for unit in units))
            enough = len(carrying_all) >= _A_LINE
            if (concept_id and not whole and (sure or enough)) or (enough and whole * _A_LINE < len(carrying_all)):
                readings = {}
    chosen = chosen or sorted(readings)
    if not chosen and not concept_id:
        chosen = _on_one_shelf([(i, *members[i]) for i in whole_at], filters)
    numbered = tuple(
        _FilterUnit(
            display=number,
            terms=(number,),
            pattern=re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, _word_forms(before)))})[\s-]*{number}(?![\w.,/])", flags=re.IGNORECASE),
            known=True,
            fields=_TITLE_ALONE,
            by_words=False,
        )
        for before, number in numbers
    )
    if not chosen:
        if not concept_id:
            # The kinds of those that have the number too, where some do; else of them all, and the number said to be in none.
            with_number = [members[i] for i in whole_at if all(_carries(unit, haystack_at(i)) for unit in numbered)] if numbered else []
            families = _families_of(with_number or carrying_all)
            if len(families) > 1:
                return _ambiguous_selection(families, () if with_number else numbered, condition_request)
        else:
            understood_concept = concept_id
            # A shoe for golf is no answer to "shoes", but it is to its own name with its maker's: "footjoy premiere series" had shown 799 shoes,
            # none of them one. Without the maker what it is for still counts: a lamp with a sensor is no answer to "sensors".
            said_whole = frozenset(i for i in whole_at if _maker_is_said(members[i][0], tokens))
            chosen = [
                i
                for i, (product, fields) in enumerate(members)
                if concept_id in (concepts := _product_concepts(product, fields))
                and not concepts & {ACCESSORY_MARKER, UNCERTAIN_MARKER}
                and (i in said_whole or _context_allows_member(concepts - _NOT_MEANT_BY.get(concept_id, frozenset()), concept_id, tokens))
            ]
    answer_members = [members[i] for i in chosen]
    answer_haystacks = [haystack_at(i) for i in chosen]
    if numbered and any(all(_carries(unit, haystack) for unit in units + numbered) for haystack in answer_haystacks):
        units += numbered
    else:
        # None of the answer's titles has the number after its word: the line without it, and the note that says so. Another thing's title
        # that has it says nothing: "level 2" is told of a hard drive's locks, and the answer is spirit levels.
        condition_unmatched += tuple(number for _before, number in numbers)
    kept, dropped, ordered = _price_first_answer(
        answer_members, answer_haystacks, units, page_size=safe_max
    )
    if head is not None and readings and _others_of_the_same_word(head, dropped, [members[i] for i in chosen]):
        chosen, readings, answer_members, answer_haystacks = [], {}, [], []
        kept, dropped, ordered = _price_first_answer([], [], units, page_size=safe_max)
    if head is not None and readings:
        index_of = {id(members[i][0]): i for i in chosen}
        families = _head_names_several_kinds(head, kept, ordered, readings, index_of, members)
        if families:
            return _ambiguous_selection(families, dropped, condition_request, _families_of([members[i] for i in chosen]))
    return _price_first_result(
        ordered,
        kept,
        dropped,
        answer_members,
        answer_haystacks,
        safe_max=safe_max,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        understood_concept=understood_concept,
        effective_query=" ".join(dict.fromkeys(filters)),
        name_terms=tuple(),
        condition_request=condition_request,
        also_unmatched=condition_unmatched,
        reason_code="product_named_by_words",
        strong_only_if_whole=True,
    )


@dataclass(frozen=True)
class SearchCatalogue:
    """The products a search reads, judged once (step 5 of the price-first plan).

    Whether a product can be shown on a card and whether the feed calls it not new do
    not depend on the search, and judging every product again on every search was
    about 4 of the 5 seconds a search took on the third feed. Each product's search
    fields are kept with it, read-only.
    """

    # Card-eligible products, in feed order, new or not: a search that asks for a
    # condition reads these.
    products: tuple[ProviderProduct, ...]
    fields: tuple[dict[str, str], ...]
    # The new ones among them: every other search reads only these.
    new_products: tuple[ProviderProduct, ...]
    new_fields: tuple[dict[str, str], ...]


def build_search_catalogue(
    products: tuple[ProviderProduct, ...],
    *,
    feed_ctx: FeedAvailabilityContext | None = None,
    card_eligible: tuple[bool, ...] | None = None,
    non_new: tuple[str, ...] | None = None,
    fields: tuple[dict[str, str], ...] | None = None,
) -> SearchCatalogue:
    """Judge each product once: can a card show it, and is it new.

    `card_eligible`, when given, is that judgement already made for each product, in
    order, against `feed_ctx`: the feed pipeline makes it as it loads the feed.
    `non_new` and `fields`, when given, are `product_non_new_condition` and
    `_product_search_fields` of each product, in order: a prepared feed carries them.
    """
    if card_eligible is None:
        if feed_ctx is None:
            feed_ctx = build_feed_availability_context(products)
        card_eligible = tuple(
            evaluate_product_eligibility(product, feed_ctx=feed_ctx).card_eligible
            for product in products
        )
    eligible = tuple(product for product, shown in zip(products, card_eligible) if shown)
    if non_new is None:
        conditions = tuple(product_non_new_condition(product) for product in eligible)
    else:
        conditions = tuple(condition for condition, shown in zip(non_new, card_eligible) if shown)
    if fields is None:
        eligible_fields = tuple(_product_search_fields(product) for product in eligible)
    else:
        eligible_fields = tuple(row for row, shown in zip(fields, card_eligible) if shown)
    new_rows = tuple(
        (product, product_fields)
        for product, product_fields, condition in zip(eligible, eligible_fields, conditions)
        if not condition
    )
    return SearchCatalogue(
        products=eligible,
        fields=eligible_fields,
        new_products=tuple(product for product, _fields in new_rows),
        new_fields=tuple(product_fields for _product, product_fields in new_rows),
    )


# Said of an answer found by another name of what was typed: its kind is the answer's, not the one the typed name was read as.
ANSWERED_BY_ANOTHER_NAME = "answered_by_another_name"


def select_provider_products_for_query(
    query: str,
    products: tuple[ProviderProduct, ...],
    *,
    max_products: int = 4,
    reading: ConceptReading | None = None,
    feed_ctx: FeedAvailabilityContext | None = None,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    catalogue: SearchCatalogue | None = None,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
    brand: BrandAnswer | None = None,
    brand_words: tuple[str, ...] = (),
) -> ProviderProductSelectionResult:
    """The products to show for one search.

    `brand`, with the words of its name in the search (`brand_list.BrandReader.named`), is
    the brand a search for a kind names: its products only (`_select_products_for_concept`).

    `shown` is how many products of a price-first answer the page holds: the first
    page, plus every four "More" has opened. 0 means the first page only.
    `catalogue` is `products` already judged (`build_search_catalogue`); without it they
    are judged here. `fitting_for` puts first the products the AI layer read as fitting
    a complex search (`_price_first_result`); only an answer for an understood kind takes
    it, since the AI is never asked about an answer found by its words.
    """
    safe_max = max(1, int(max_products))
    if reading is None:
        reading = understand_product_query(str(query or ""))
    # Words asking for a non-new item are a condition request, not words to match
    # against feed text: a merchant who sells new goods still writes "new" and "used"
    # in its copy. They are dropped from the words the inventory is filtered by, and
    # the condition itself is read from the feed's own column by `_non_new_condition`.
    # The reading was taken on the raw query and this runs on the canonicalised one,
    # which typo correction may have rewritten, so both are read and the words of
    # either count: a request must never end up as a filter because the two spellings
    # disagree.
    condition_request = tuple(
        dict.fromkeys(
            reading.condition_request + read_condition_request(str(query or "")).words
        )
    )
    condition_words = {word for phrase in condition_request for word in phrase.split()}
    tokens = tuple(
        token
        for token in _tokenize_query(query)
        if not _is_condition_request_token(token, condition_words)
    )
    if not tokens and not reading.understood:
        return ProviderProductSelectionResult(
            status="no_query_tokens",
            matched_count=0,
            strong_matched_count=0,
            selected_products=tuple(),
            reason_codes=("empty_query",),
        )

    if catalogue is None:
        catalogue = build_search_catalogue(products, feed_ctx=feed_ctx)
    # Owner decision (2026-10-10): a product the feed calls refurbished, used or
    # otherwise not new is not a candidate at all unless the buyer asked for that
    # condition. Dropped here, before any ranking, so it cannot be shown, counted,
    # recommended or reported as a match.
    if condition_request:
        eligible, eligible_fields = catalogue.products, catalogue.fields
    else:
        eligible, eligible_fields = catalogue.new_products, catalogue.new_fields

    if reading.understood:
        answer = _select_products_for_concept(
            reading,
            eligible,
            eligible_fields,
            safe_max=safe_max,
            condition_request=condition_request,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            fitting_for=fitting_for,
            brand=brand,
            brand_words=brand_words,
        )
    else:
        answer = _select_products_by_words(
            reading,
            tokens,
            eligible,
            eligible_fields,
            safe_max=safe_max,
            condition_request=condition_request,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            numbers=_numbers_of_a_line(query),
        )
    typed, other = another_name_of(reading.query)
    if not other:
        return answer
    called_so = re.compile(r"(?<!\w)" + r"[\s-]*".join(rf"{re.escape(word.removesuffix('s'))}(?:'?s)?" for word in re.split(r"[\s-]+", typed)) + r"(?!\w)", flags=re.IGNORECASE)

    def wanting(given: ProviderProductSelectionResult) -> int:
        """How far an answer is from what was typed: 0 for products that say every word, then a guess by words, then the words none says."""
        if not given.selected_products:
            return 99
        a_guess = "unsure_reading_answered_by_words" in given.reason_codes and not all(called_so.search(product.title or "") for product in given.selected_products)
        return len(given.unmatched_query_terms) or a_guess

    if not wanting(answer):
        return answer
    # "Needle nose pliers" where no title says so: the long nose ones, as the shops call them; and the answer as typed where the other name
    # brings none nearer ("round office table", of which there is neither a round table nor a round desk).
    named_otherwise = select_provider_products_for_query(
        other,
        products,
        max_products=max_products,
        feed_ctx=feed_ctx,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        catalogue=catalogue,
        fitting_for=fitting_for,
        brand=brand,
        brand_words=brand_words,
    )
    if wanting(named_otherwise) >= wanting(answer):
        return answer
    return replace(named_otherwise, reason_codes=(*named_otherwise.reason_codes, ANSWERED_BY_ANOTHER_NAME))


# Per catalogue a search reads (its tuple of search fields), the places of each brand's
# products by the brand's key (`brand_list.brand_key`, its letters mended), built once and
# kept with it, as the word lookup is.
_BRAND_PLACES: dict[int, tuple[tuple[dict[str, str], ...], dict[str, array]]] = {}
_BRAND_PLACES_LOCK = threading.Lock()


def _brand_places(
    eligible: tuple[ProviderProduct, ...], eligible_fields: tuple[dict[str, str], ...]
) -> dict[str, array]:
    """Each brand's products in a catalogue a search reads, by their places, the brand
    however its products write it: "Black & Decker" and "Black and Decker" together; those
    whose feed gives no brand, or a placeholder, under ""."""
    entry = _BRAND_PLACES.get(id(eligible_fields))
    if entry is not None and entry[0] is eligible_fields:
        return entry[1]
    with _BRAND_PLACES_LOCK:
        entry = _BRAND_PLACES.get(id(eligible_fields))
        if entry is not None and entry[0] is eligible_fields:
            return entry[1]
        keys: dict[str, str] = {}
        places: dict[str, array] = {}
        for place, product in enumerate(eligible):
            written = " ".join(str(product.brand or "").split())
            key = keys.get(written)
            if key is None:
                key = brand_key(mend_letters(written))
                # A feed's placeholder ("Generic") is no brand: with none, under "".
                key = keys[written] = "" if is_placeholder(key) else key
            row = places.get(key)
            if row is None:
                row = places[key] = array("I")
            row.append(place)
        _keep_at_most(_BRAND_PLACES)
        _BRAND_PLACES[id(eligible_fields)] = (eligible_fields, places)
        return places


def select_provider_products_for_brand(
    answer: BrandAnswer,
    products: tuple[ProviderProduct, ...],
    *,
    max_products: int = 4,
    feed_ctx: FeedAvailabilityContext | None = None,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    catalogue: SearchCatalogue | None = None,
) -> ProviderProductSelectionResult:
    """The products of a search that names a brand alone (the Decision Contract, "The
    catalogue's brands", point 3; owner, 2026-11-20: «Ερώτηση + προϊόντα»).

    The brand's new products whose narrowest kind is one of its own (`BrandAnswer.own_kinds`),
    accessories and doubtful kinds aside, cheapest first, each at the shop's own price, as
    every answer is. Of one kind, with a Recommended, as a search for the brand and the kind
    answers; of several, none (`brand_list.SEVERAL_KINDS`): the page asks which kind above
    them. With no kind of its own, its products as they are, and no Recommended either.
    """
    safe_max = max(1, int(max_products))
    if catalogue is None:
        catalogue = build_search_catalogue(products, feed_ctx=feed_ctx)
    eligible, eligible_fields = catalogue.new_products, catalogue.new_fields
    places = _brand_places(eligible, eligible_fields)
    own = {kind for kind, _count in answer.own_kinds}
    # With the other kinds of the same broader one: "azzaro" is its two eaux de parfum too, beside its three eaux de toilette.
    wide = {broader for kind in own for broader in broader_concepts(kind)}
    every: list[tuple[ProviderProduct, dict[str, str]]] = []
    of_own_kinds: list[tuple[ProviderProduct, dict[str, str]]] = []
    narrowest: set[str] = set()
    for key in answer.keys:
        for place in places.get(key, ()):
            product, fields = eligible[place], eligible_fields[place]
            every.append((product, fields))
            if not own:
                continue
            concepts = _product_concepts(product, fields)
            if concepts & {ACCESSORY_MARKER, UNCERTAIN_MARKER}:
                continue
            if not wide.isdisjoint(concepts):
                of_own_kinds.append((product, fields))
                narrowest.add(_narrowest_kind(concepts))
    members = of_own_kinds if own else every
    broadest = {broader_concepts(kind)[-1] for kind in own}
    if len(own) == 1 and narrowest <= own:
        one_kind = next(iter(own))
    else:
        # A house of scents sells one kind, whatever the strength on its bottles.
        one_kind = next(iter(broadest)) if len(own) == 1 or broadest == {"perfume"} else ""
    return _price_first_result(
        _price_first_products([product for product, _fields in members]),
        tuple(),
        tuple(),
        members,
        [{} for _member in members],
        safe_max=safe_max,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        understood_concept=one_kind,
        effective_query=answer.search_name,
        name_terms=tuple(),
        condition_request=tuple(),
        also_unmatched=tuple(),
        reason_code="brand_alone",
        no_recommended="" if one_kind else SEVERAL_KINDS,
    )


def _product_family(product: ProviderProduct) -> str:
    raw = product.raw if isinstance(product.raw, dict) else {}
    return " ".join(str(raw.get("product_type") or product.category_text or "").lower().split())


@dataclass(frozen=True)
class ProviderFeedRecommendationDecision:
    decision_status: str
    recommended_product_id: str | None = None
    recommendation_reason_codes: tuple[str, ...] = field(default_factory=tuple)
    recommendation_confidence: str = "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_status": self.decision_status,
            "recommended_product_id": self.recommended_product_id,
            "recommendation_reason_codes": list(self.recommendation_reason_codes),
            "recommendation_confidence": self.recommendation_confidence,
        }


def _comparable_tie_break_prices(
    products: tuple[ProviderProduct, ...],
) -> dict[str, float | None]:
    """Prices the tie-break may compare, read exactly as the choice labels read them.

    The tie-break once had its own parser: "1.099,00" became 1.099, so the recommendation
    went to a fridge its own card called "3rd lowest price". It also compared 95 GBP with
    100 EUR while the labels on the same page refused to. Prices in different currencies
    are not comparable, so none are compared.
    """
    amounts = {
        str(product.provider_product_id or ""): parse_price_amount(product.price_text)
        for product in products
    }
    currencies = {
        str(product.currency or "").strip().upper()
        for product in products
        if amounts[str(product.provider_product_id or "")] is not None
    }
    if len(currencies) > 1:
        return {key: None for key in amounts}
    return amounts


def _comparable_ranking_property(
    products: tuple[ProviderProduct, ...],
    concept_id: str,
) -> tuple[str, dict[int, float]]:
    """The one specification these products can be ranked on, and each one's value.

    Owner's rule, from 2026-10-11 onward: the recommendation must not rest on price.
    Where the feed states a specification whose direction no buyer would dispute --
    storage, battery, runtime -- that specification decides instead, and price falls
    back to being the last resort it was always meant to be.

    Three conditions, all of them about not overclaiming:

    - The **kind of product** must have a ranking criterion at all
      (`picwise_taxonomy.comparison_rules`). More watts is not a better amplifier and
      more metres is not a better cable, so those kinds never reach here.
    - **At least two** of the four must state the same property. One product stating
      its battery is not a comparison, it is a fact about one product.
    - Every value is read from what the feed **stated as a property**
      (`picwise_providers.product_specs`), never from a number loose in marketing
      prose.

    Returns ("", {}) when the four cannot be compared this way, which is the normal
    case on a feed without specifications, and then nothing here changes the order.
    """
    criteria = comparison_rule(concept_id).ranking_criteria if concept_id else tuple()
    if not criteria:
        return "", {}
    stated: dict[str, dict[int, float]] = {}
    for product in products:
        raw = product.raw if isinstance(product.raw, dict) else {}
        for spec in read_product_specs(raw, title=product.title):
            if spec.property_id in criteria and spec.ranks:
                stated.setdefault(spec.property_id, {})[id(product)] = spec.value
    # The property the most of them state; ties fall to the order the kind lists its
    # criteria in, so the same property is chosen for every query of that kind.
    best = ""
    for property_id in criteria:
        values = stated.get(property_id) or {}
        if len(values) >= 2 and len(values) > len(stated.get(best) or {}):
            best = property_id
    return (best, stated[best]) if best else ("", {})


def _deciding_reason_code(
    sorted_keys: list[tuple[Any, ...]],
    choice_count: int,
    *,
    ranking_property: str = "",
) -> str:
    """What actually separated the recommended choice from the runner-up.

    Shown first on the recommended card, because it is the answer to "why this one?".
    The other reasons describe the winner but are usually just as true of the rest.
    """
    if len(sorted_keys) == 1 and choice_count > 1:
        # The other choices did not carry every word the recommendation was scored on.
        return "closer_search_match"
    if len(sorted_keys) < 2:
        return ""
    winner, runner_up = sorted_keys[0], sorted_keys[1]
    if winner[:2] != runner_up[:2]:
        return "closer_search_match"
    # The specification comes before the price, which is the whole point of reading it.
    if ranking_property and winner[2] != runner_up[2]:
        return f"better_{ranking_property}"
    if winner[3] == -1 and winner[3:5] < runner_up[3:5]:
        return "price_tie_breaker"
    # Same match, same specification, same or incomparable price: only the title order
    # is left, which is no fact about the products. Say so rather than dress it up.
    return "tie_on_search_match_and_price"


def _recommendation_reason_codes_for_product(
    product: ProviderProduct,
    tokens: tuple[str, ...],
    *,
    normalized_query: str,
    query_seeks_accessory: bool,
    score: int,
    title_matches: int,
    price_used_as_tie_breaker: bool,
    concept_id: str = "",
) -> tuple[str, ...]:
    fields = _product_search_fields(product)
    reasons: list[str] = []

    if score >= _STRONG_MATCH_MIN_SCORE:
        reasons.append("strong_query_title_fit")
    if tokens and title_matches == len(tokens):
        reasons.append("all_query_tokens_in_title")
    normalized = str(normalized_query or "").strip().lower()
    if normalized and normalized in fields["title"]:
        reasons.append("query_phrase_in_title")
    if tokens and _word_in_text(tokens[-1], fields["title"]):
        reasons.append("product_type_phrase_in_title")
    if any(_token_matches_field(token, fields["product_type"]) for token in tokens):
        reasons.append("product_type_alignment")
    elif any(_token_matches_field(token, fields["category"]) for token in tokens):
        reasons.append("category_alignment")
    accessory_penalty = _title_accessory_penalty(
        fields["title"],
        normalized_query=normalized,
        query_seeks_accessory=query_seeks_accessory,
        concept_id=concept_id,
    )
    if accessory_penalty == 0 and not query_seeks_accessory:
        reasons.append("main_product_not_accessory")
    if _product_completeness_bonus(product) == _COMPLETE_PRODUCT_BONUS:
        reasons.append("complete_product_fields")
    if price_used_as_tie_breaker:
        reasons.append("price_tie_breaker")

    return tuple(dict.fromkeys(reasons))


def decide_recommended_provider_product(
    query: str,
    selected_products: tuple[ProviderProduct, ...],
    *,
    required_tokens: tuple[str, ...] | None = None,
    concept_verified: bool = False,
    concept_id: str = "",
    condition_requested: bool = False,
    feed_ctx: FeedAvailabilityContext | None = None,
) -> ProviderFeedRecommendationDecision:
    """Pick the recommended product from the four already selected.

    `required_tokens` is the reading the selection settled on. It must be passed when
    the query was relaxed, otherwise this re-scores against words the selection already
    established the inventory cannot be filtered by, finds nothing, and reports no
    recommendation for four products that are sitting right there. `concept_id` is the
    kind the selection verified the four as, so they are scored as they were chosen.
    `condition_requested` says the buyer asked for a non-new item: where the four are
    mixed because the feed had too few, the recommendation must come from the ones
    that are the condition asked for, or PicWise would answer a question nobody asked.
    """
    if not selected_products:
        return ProviderFeedRecommendationDecision(
            decision_status="no_selection",
            recommendation_reason_codes=("no_feed_selection",),
        )
    if len(selected_products) != 4:
        return ProviderFeedRecommendationDecision(
            decision_status="insufficient_selected_products",
            recommendation_reason_codes=("insufficient_selected_products",),
        )

    normalized_query = normalize_query(str(query or ""))
    tokens = _tokenize_query(query)
    if not tokens:
        return ProviderFeedRecommendationDecision(
            decision_status="no_selection",
            recommendation_reason_codes=("empty_query",),
        )

    query_seeks_accessory = _query_seeks_accessory(tokens, normalized_query)
    if concept_verified:
        # The selection already established the kind of product; only its filters,
        # possibly none, are required here.
        filter_tokens = tuple(required_tokens or ())
    else:
        filter_tokens = tuple(required_tokens) if required_tokens else tokens
    candidates: list[tuple[tuple[Any, ...], ProviderProduct]] = []
    full_scores: dict[int, int] = {}
    tie_break_prices = _comparable_tie_break_prices(selected_products)
    # The specification these four can be ranked on, when the kind has one and at
    # least two of them state it. Empty on a feed without specifications, and then
    # the order below is exactly what it was.
    ranking_property, ranking_values = _comparable_ranking_property(
        selected_products, concept_id if concept_verified else ""
    )

    for product in selected_products:
        ranking = _score_product_for_tokens(
            product,
            filter_tokens,
            normalized_query=normalized_query,
            query_seeks_accessory=query_seeks_accessory,
            scoring_tokens=tokens,
            concept_verified=concept_verified,
            concept_id=concept_id,
        )
        if ranking is None:
            continue
        _matched_tokens, score, title_matches, title_key, product_id = ranking
        full_scores[id(product)] = score
        # The same equivalence the four were chosen by: a word that appears only in
        # merchant free text does not make one choice match the search more closely.
        substantive_score, _titles, _matched = _substantive_relevance(
            ranking, _product_search_fields(product), tokens
        )
        price_value = tie_break_prices.get(str(product.provider_product_id or ""))
        has_price = 1 if price_value is not None else 0
        # A product that does not state the property cannot win on it, and is not
        # penalised by it either: it simply sorts below the ones that did, and the
        # card says how many of the four stated theirs.
        spec_value = ranking_values.get(id(product))
        sort_key = (
            -substantive_score,
            -title_matches,
            -spec_value if spec_value is not None else float("inf"),
            -has_price,
            price_value if price_value is not None else float("inf"),
            title_key,
            product_id,
        )
        candidates.append((sort_key, product))

    if not candidates:
        return ProviderFeedRecommendationDecision(
            decision_status="insufficient_selected_products",
            recommendation_reason_codes=("insufficient_selected_products",),
        )

    narrowed_by_condition = False
    if condition_requested:
        asked_for = [row for row in candidates if product_non_new_condition(row[1])]
        if asked_for and len(asked_for) < len(candidates):
            candidates = asked_for
            narrowed_by_condition = True

    candidates.sort(key=lambda row: row[0])
    winner_key, winner_product = candidates[0]
    winner_id = str(winner_product.provider_product_id or "").strip()
    winner_score = full_scores[id(winner_product)]
    winner_title_matches = -winner_key[1]

    deciding_reason = _deciding_reason_code(
        [row[0] for row in candidates],
        # Among the condition asked for, what separated this one from the others of
        # that condition. The condition itself is stated as its own reason below.
        len(candidates) if narrowed_by_condition else len(selected_products),
        ranking_property=ranking_property,
    )

    reason_codes = _recommendation_reason_codes_for_product(
        winner_product,
        tokens,
        normalized_query=normalized_query,
        query_seeks_accessory=query_seeks_accessory,
        score=winner_score,
        title_matches=winner_title_matches,
        price_used_as_tie_breaker=deciding_reason == "price_tie_breaker",
        concept_id=concept_id if concept_verified else "",
    )
    if concept_verified:
        reason_codes = ("product_concept_match",) + tuple(reason_codes)
    if deciding_reason:
        reason_codes = (deciding_reason,) + tuple(
            code for code in reason_codes if code != deciding_reason
        )
    if narrowed_by_condition:
        # What actually kept the new products out: the condition the buyer asked for.
        reason_codes = ("requested_condition_match",) + tuple(
            code for code in reason_codes if code != "requested_condition_match"
        )
    if not reason_codes:
        reason_codes = ("provider_feed_recommendation_selected",)

    if feed_ctx is None:
        feed_ctx = build_feed_availability_context(selected_products)
    winner_eligibility = evaluate_product_eligibility(
        winner_product,
        feed_ctx=feed_ctx,
    )
    if winner_eligibility.offer_health is None:
        recommendation_confidence = "unknown"
    else:
        recommendation_confidence = evaluate_recommendation_confidence(
            card_eligible=winner_eligibility.card_eligible,
            offer_health=winner_eligibility.offer_health,
            has_strong_feed_evidence=winner_eligibility.recommendation_confidence_ceiling
            in {"strong", "limited"},
        )
        if (
            winner_eligibility.offer_health.purchasability.purchasability_state
            == "purchasability_unknown"
            and recommendation_confidence == "strong"
        ):
            recommendation_confidence = "limited"

    return ProviderFeedRecommendationDecision(
        decision_status="recommended",
        recommended_product_id=winner_id or None,
        recommendation_reason_codes=reason_codes,
        recommendation_confidence=recommendation_confidence,
    )
