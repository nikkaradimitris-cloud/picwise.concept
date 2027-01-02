from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field, replace
from collections.abc import Callable, Iterable
from typing import Any

from picwise_nlu import (
    adapt_local_nlu_intent_for_router,
    build_local_nlu_intent,
    detect_category,
    normalize_greeklish_and_typos,
    normalize_query,
)
from picwise_nlu.concept_understanding import (
    greek_search_on,
    is_greek_word,
    is_known_english_word,
    kinds_named_by_word,
    normalize_understanding_text,
    suggest_product_names,
    understand_product_query,
    well_spelt,
)
from picwise_nlu.everyday_words import makers_in_full
from picwise_nlu.names_of_others import words_in_other_names
from picwise_nlu.product_concepts import get_product_concepts_by_id
from picwise_nlu.product_nouns import names_a_thing
from picwise_nlu.shop_talk import without_shop_talk
from picwise_search_memory.canonical_registry import get_cached_canonical_vocabulary_registry
from picwise_search_memory.broad_query_suggestions import (
    BroadQuerySuggestion,
    build_broad_query_suggestions,
    is_unsafe_broad_query,
    should_offer_broad_query_suggestions,
)
from picwise_search_memory.index_lookup import lookup_offline_search_index

from picwise_providers.brand_list import spoken
from picwise_providers.product_offers import offers_covering
from picwise_providers.search_selection import (
    ANSWERED_BY_ANOTHER_NAME,
    is_strong_feed_opportunity_selection,
    provider_product_to_backend_dict,
)
from picwise_providers.state import (
    loaded_prepared_at,
    maker_named,
    nearest_of_a_maker,
    resolve_search_provider_feed_brand_selection,
    resolve_search_provider_feed_metadata,
    resolve_search_provider_feed_product_selection,
    resolve_search_provider_feed_recommendation_decision,
    search_brands,
    search_kind_choices,
)

from .ages import ForAnAge, for_a_child, is_in_a_child_s_size, of_the_kind, titles_say_it, with_its_ages_in_words, without_a_child_s_words, without_an_age
from .general_words import general_search, one_name_of_each
from .makers_elsewhere import house_of_scents_beside, known_for, maker_beside, other_words_of_a_scent, says_of_a_scent
from .plain_words import for_the_search
from .index_resolver_adapter import get_cached_offline_search_index, resolve_query_with_search_index
from .several_kinds import asked_for_a_gift, asks_between, gift_searches, largest_kind_first, searches_of_kinds


logger = logging.getLogger(__name__)

# Categories served by a manually connected provider instead of the provider feed.
# Amazon is no longer part of the product, so this is empty: every purchase-intent
# query, power banks included, now resolves through the same provider-feed engine as
# every other product type. The mapping is kept rather than deleted so a future
# manually connected provider has a place to register, and so the generic gates below
# keep their shape.
_CONNECTED_PROVIDER_BY_CATEGORY: dict[str, str] = {}

_CONNECTED_STATUSES = {
    "intent_resolved",
    "specific_product_resolved",
    "general_intent_resolved",
}

_INDEX_CATEGORY_OVERRIDE_MIN_CONFIDENCE = 0.84
_INDEX_CATEGORY_OVERRIDE_MIN_SCORE = 0.84
_HIGHLY_AMBIGUOUS_BROAD_SUGGESTION_COUNT = 5


def _vocabulary_registry():
    return get_cached_canonical_vocabulary_registry()


@dataclass(frozen=True)
class LiveSearchResolution:
    raw_query: str
    display_query: str
    normalized_query: str
    canonical_query: str
    canonical_category: str | None
    mega_category_id: str | None
    display_name: str | None
    lower_level_provider_category: str | None
    intent: str
    query_type: str
    confidence: float
    status: str
    needs_review: bool
    provider_key: str
    provider_status: str
    result_allowed: bool
    resolver_state: str
    reason_codes: tuple[str, ...]
    suggestions: tuple[BroadQuerySuggestion, ...] = field(default_factory=tuple)
    # The product concept understood from the query, when there was one.
    understood_concept_id: str | None = None
    understood_concept_name: str | None = None
    # True when understanding needed a typo correction rather than an exact (or
    # exact-by-sound) match. The page then states what it understood.
    understood_by_correction: bool = False
    # The brand a word of the search was read as, one slip from its name ("samsnug" as
    # Samsung; owner, 2026-11-20: «Διόρθωση όταν είναι σίγουρο»): the page says so.
    understood_brand_name: str = ""
    understood_specs: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    # Product names to ask about when nothing was understood ("dsk" -> desk).
    did_you_mean: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_status: str | None = None
    provider_feed_reason_codes: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_eligible_count: int = 0
    provider_feed_selection_status: str | None = None
    provider_feed_selection_reason_codes: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_unmatched_query_terms: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_partially_matched_terms: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    provider_feed_ambiguous_product_families: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_ambiguous_kinds: tuple[str, ...] = field(default_factory=tuple)
    # A narrower kind with no product, shown none with its switch on
    # (`picwise_providers.narrower_none`): its broader kind's name, the search the page
    # offers to try first ("vacuum cleaner"); "" for every other answer.
    provider_feed_try_first: str = ""
    provider_feed_matched_count: int = 0
    provider_feed_selected_count: int = 0
    provider_feed_selected_products: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    # A second four, for the kinds of product that carry no "best" and are chosen by
    # taste or fit. Empty for every other kind. See `picwise_taxonomy.comparison_rules`.
    provider_feed_more_products: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    provider_feed_decision_status: str | None = None
    provider_feed_recommended_product_id: str | None = None
    provider_feed_recommendation_reason_codes: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_recommendation_confidence: str | None = None
    # Price first (owner, 2026-10-15 and 2026-10-16): the products are listed cheapest
    # first, `provider_feed_selected_products` is the first page and
    # `provider_feed_more_products` what "More" has opened after it. `total_count` is
    # the whole answer, for the counter "4 of 45".
    provider_feed_price_first: bool = False
    provider_feed_total_count: int = 0
    # First-page products that are the cheap end of the answer ("Lowest price").
    provider_feed_cheapest_product_ids: tuple[str, ...] = field(default_factory=tuple)
    # (product id, shops) for shown products sold by more than one shop.
    provider_feed_shop_counts: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    # (product id, place in the whole answer by price, 1 = cheapest; equal prices share)
    provider_feed_price_ranks: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    # (product id, ((kind, values), ...)) for shown products listed in variants at their
    # shop: the card names them (owner, 2026-11-19; `picwise_providers.variant_names`).
    provider_feed_variant_lists: tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...] = field(
        default_factory=tuple
    )
    # (product id, ((variant, price, shop), ...)) for shown products with a variant another
    # shop sells cheaper, a card of its own (owner's rule 3, 2026-11-19).
    provider_feed_variant_marks: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...] = field(
        default_factory=tuple
    )
    # (product id, the current shop offer covering it) for shown products on offer, which
    # come right after the Recommended (owner, 2026-11-01; `picwise_providers.product_offers`).
    provider_feed_offers: tuple[tuple[str, dict[str, Any]], ...] = field(default_factory=tuple)
    # A search naming only a general kind ("cable"): the searches that narrow it, the
    # largest first, and the kind's English name for the question above the results
    # ("What kind of cable?"; owner, 2026-10-28/29). Empty for every other search.
    kind_choices: tuple[str, ...] = field(default_factory=tuple)
    kind_choices_name: str = ""
    # The products the AI layer reads for a price-first answer, with their prices, in the
    # usual order (`search_selection.candidates_signature`): its answer is kept under it.
    provider_feed_candidates_signature: str = ""
    # The products whose own words showed the AI they fit the buyer's need, put first
    # (owner, 2026-11-06), in the order shown, and whether the Recommended is one of them.
    provider_feed_fitting_product_ids: tuple[str, ...] = field(default_factory=tuple)
    provider_feed_recommended_among_fitting: bool = False
    # The price bar of a price-first answer (owner, 2026-11-12;
    # `search_selection.ProviderProductSelectionResult`): the whole answer's lowest and
    # highest price, how many of its products fall in each step between them, the price
    # the buyer chose ("from £150") or None, and how many products the whole answer holds
    # before that price (`provider_feed_total_count` counts those from it).
    provider_feed_price_low: float = 0.0
    provider_feed_price_high: float = 0.0
    provider_feed_price_bins: tuple[int, ...] = field(default_factory=tuple)
    provider_feed_price_from: float | None = None
    provider_feed_price_to: float | None = None
    provider_feed_answer_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "understood_concept_id": self.understood_concept_id,
            "understood_concept_name": self.understood_concept_name,
            "understood_by_correction": self.understood_by_correction,
            "understood_brand_name": self.understood_brand_name,
            "understood_specs": list(self.understood_specs),
            "did_you_mean": list(self.did_you_mean),
            "raw_query": self.raw_query,
            "display_query": self.display_query,
            "normalized_query": self.normalized_query,
            "canonical_query": self.canonical_query,
            "canonical_category": self.canonical_category,
            "mega_category_id": self.mega_category_id,
            "display_name": self.display_name,
            "lower_level_provider_category": self.lower_level_provider_category,
            "intent": self.intent,
            "query_type": self.query_type,
            "confidence": self.confidence,
            "status": self.status,
            "needs_review": self.needs_review,
            "provider_key": self.provider_key,
            "provider_status": self.provider_status,
            "result_allowed": self.result_allowed,
            "resolver_state": self.resolver_state,
            "reason_codes": list(self.reason_codes),
            "suggestions": [row.to_dict() for row in self.suggestions],
        }
        if self.kind_choices:
            payload["kind_choices"] = list(self.kind_choices)
            payload["kind_choices_name"] = self.kind_choices_name
        if self.provider_feed_status is not None:
            payload["provider_feed_status"] = self.provider_feed_status
            payload["provider_feed_reason_codes"] = list(self.provider_feed_reason_codes)
            payload["provider_feed_eligible_count"] = self.provider_feed_eligible_count
        if self.provider_feed_selection_status is not None:
            payload["provider_feed_selection_status"] = self.provider_feed_selection_status
            payload["provider_feed_selection_reason_codes"] = list(
                self.provider_feed_selection_reason_codes
            )
            payload["provider_feed_unmatched_query_terms"] = list(
                self.provider_feed_unmatched_query_terms
            )
            payload["provider_feed_partially_matched_terms"] = [
                list(row) for row in self.provider_feed_partially_matched_terms
            ]
            payload["provider_feed_ambiguous_product_families"] = list(
                self.provider_feed_ambiguous_product_families
            )
            if self.provider_feed_try_first:
                payload["provider_feed_try_first"] = self.provider_feed_try_first
            payload["provider_feed_matched_count"] = self.provider_feed_matched_count
            payload["provider_feed_selected_count"] = self.provider_feed_selected_count
            payload["provider_feed_selected_products"] = list(self.provider_feed_selected_products)
            payload["provider_feed_more_products"] = list(self.provider_feed_more_products)
            payload["provider_feed_price_first"] = self.provider_feed_price_first
            payload["provider_feed_total_count"] = self.provider_feed_total_count
            payload["provider_feed_cheapest_product_ids"] = list(
                self.provider_feed_cheapest_product_ids
            )
            payload["provider_feed_shop_counts"] = [
                list(row) for row in self.provider_feed_shop_counts
            ]
            payload["provider_feed_price_ranks"] = [
                list(row) for row in self.provider_feed_price_ranks
            ]
            payload["provider_feed_variant_lists"] = [
                [product_id, [[kind, list(values)] for kind, values in kinds]]
                for product_id, kinds in self.provider_feed_variant_lists
            ]
            payload["provider_feed_variant_marks"] = [
                [product_id, [list(mark) for mark in marks]]
                for product_id, marks in self.provider_feed_variant_marks
            ]
            payload["provider_feed_offers"] = [list(row) for row in self.provider_feed_offers]
            payload["provider_feed_candidates_signature"] = self.provider_feed_candidates_signature
            payload["provider_feed_fitting_product_ids"] = list(self.provider_feed_fitting_product_ids)
            payload["provider_feed_recommended_among_fitting"] = self.provider_feed_recommended_among_fitting
            if self.provider_feed_decision_status is not None:
                payload["provider_feed_decision_status"] = self.provider_feed_decision_status
                payload["provider_feed_recommended_product_id"] = self.provider_feed_recommended_product_id
                payload["provider_feed_recommendation_reason_codes"] = list(
                    self.provider_feed_recommendation_reason_codes
                )
                if self.provider_feed_recommendation_confidence is not None:
                    payload["provider_feed_recommendation_confidence"] = (
                        self.provider_feed_recommendation_confidence
                    )
        return payload


# "More" opens four products at a time, and the page holds every product opened so
# far. The cap bounds one page against a hand-typed URL: 100 presses of "More".
MAX_SHOWN_PRODUCTS = 400


def parse_shown_count(value: Any) -> int:
    """How many products the page should hold, from the `shown` URL parameter.

    Anything that is not a whole number in the digits 0-9 means the first page (0).
    The value comes from a typed address: "²" passes `str.isdigit` and breaks `int`,
    and Python refuses to read a number of more than 4,300 digits.
    """
    text = str(value or "").strip()
    if not text or not (text.isascii() and text.isdigit()):
        return 0
    digits = text.lstrip("0")
    if len(digits) > len(str(MAX_SHOWN_PRODUCTS)):
        return MAX_SHOWN_PRODUCTS
    return min(int(digits or "0"), MAX_SHOWN_PRODUCTS)


# The price bar's price, from the `min` URL parameter (owner, 2026-11-12), at most this.
MAX_MIN_PRICE = 1_000_000


def parse_min_price(value: Any) -> float | None:
    """The price the buyer chose on the price bar, from the `min` URL parameter, or None.

    Whole pounds or pounds and pence in the digits 0-9 ("150", "149.99"); anything else,
    nothing above zero, or more than `MAX_MIN_PRICE` means no price chosen. The value
    comes from a typed address, like `shown`.
    """
    text = str(value or "").strip()
    if not text or len(text) > 12 or not text.isascii():
        return None
    whole, _point, pence = text.partition(".")
    if not whole.isdigit() or (pence and not (pence.isdigit() and len(pence) <= 2)) or (_point and not pence):
        return None
    amount = float(text)
    if amount <= 0 or amount > MAX_MIN_PRICE:
        return None
    return amount


def _normalized_text(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


def is_empty_search_query(query: str) -> bool:
    return not _normalized_text(query)


def empty_landing_search_resolution(query: str = "") -> LiveSearchResolution:
    raw_query = str(query or "")
    return LiveSearchResolution(
        raw_query=raw_query,
        display_query=raw_query,
        normalized_query="",
        canonical_query="",
        canonical_category=None,
        mega_category_id=None,
        display_name=None,
        lower_level_provider_category=None,
        intent="unknown",
        query_type="unknown",
        confidence=0.0,
        status="invalid_intent",
        needs_review=True,
        provider_key="not_connected",
        provider_status="not_connected",
        result_allowed=False,
        resolver_state="blocked_or_unsafe",
        reason_codes=("empty_query",),
    )


# Owner, 2026-11-07: «Ναι σε όλα, κλείσε και τα δύο», to closing Greek and greeklish: the
# site is English, for the UK. A search with a word in Greek letters is answered by the
# note that PicWise searches in English, and nothing else is read from it.
SEARCH_IN_ENGLISH_REASON = "search_not_in_english"


def searches_in_greek_letters(query: str) -> bool:
    """Whether a search has a word in Greek letters while Greek is not read
    (`concept_understanding.greek_search_on`)."""
    if greek_search_on():
        return False
    return any(is_greek_word(word) for word in normalize_understanding_text(str(query or "")).split())


def search_in_english_resolution(query: str) -> LiveSearchResolution:
    """What a search in Greek letters is answered with: nothing understood, no product, and
    a reason the page reads to say that PicWise searches in English."""
    raw_query = str(query or "")
    return LiveSearchResolution(
        raw_query=raw_query,
        display_query=raw_query,
        normalized_query=normalize_query(raw_query),
        canonical_query="",
        canonical_category=None,
        mega_category_id=None,
        display_name=None,
        lower_level_provider_category=None,
        intent="unknown",
        query_type="unknown",
        confidence=0.0,
        status="insufficient_data",
        needs_review=False,
        provider_key="not_connected",
        provider_status="not_connected",
        result_allowed=False,
        resolver_state="not_understood",
        reason_codes=(SEARCH_IN_ENGLISH_REASON, "resolver_state_not_understood"),
    )


def _safe_confidence(value: Any) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.0
    if score < 0.0:
        return 0.0
    if score > 1.0:
        return 1.0
    return round(score, 2)


def _index_reason_codes_block_feed_opportunity(
    reason_codes: tuple[str, ...], *, kind_understood: bool = False
) -> bool:
    """Whether the index's reasons keep the feed unsearched. A word the index finds close
    to another ("shorts" and "short") is searched when it is a kind's own name, exactly;
    an unsafe or blocked one never is."""
    blocked_markers = ("unsafe", "blocked") if kind_understood else ("homograph", "unsafe", "blocked")
    for code in reason_codes:
        lowered = str(code).lower()
        if any(marker in lowered for marker in blocked_markers):
            return True
    return False


def _query_eligible_for_feed_opportunity_attempt(
    *,
    canonicalized_query: str,
    offer_broad_suggestions: bool,
    broad_suggestions: tuple[BroadQuerySuggestion, ...],
    blocked_or_unsafe: bool,
    index_reason_codes: tuple[str, ...],
    kind_understood: bool = False,
) -> bool:
    """Whether the feed is searched for a query no category resolved.

    A word with many of the vocabulary's suggestions, or one the index finds close to
    another word, is too ambiguous to search, unless the kinds' reading finds it to be a
    kind's own name, exactly ("chair", "bag", "jacket"; "shorts", which the index sets
    near "short"): the feed's products of that kind are the answer, and the catalogue
    asks which one is meant (`kind_choices`; owner, 2026-10-29: one logic for every
    general word)."""
    if blocked_or_unsafe:
        return False
    if is_unsafe_broad_query(canonicalized_query):
        return False
    if _index_reason_codes_block_feed_opportunity(index_reason_codes, kind_understood=kind_understood):
        return False
    if (
        offer_broad_suggestions
        and len(broad_suggestions) >= _HIGHLY_AMBIGUOUS_BROAD_SUGGESTION_COUNT
        and not kind_understood
    ):
        return False
    return True


# Words typed in quotes are the words: '"paw patrol"' had asked which kind was meant, where paw patrol shows the first one's. A mark after a number
# is its inches ('24" x 36" frame') and stays.
_IN_QUOTES_RE = re.compile(r"(?<!\S)[\"\u201c\u201d\u00ab](?=\S)([^\"\u201c\u201d\u00ab\u00bb]+)[\"\u201c\u201d\u00bb](?!\w)")


def resolve_live_search(
    query: str,
    *,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
) -> LiveSearchResolution:
    """Resolve one search (`_resolve_one_search`). One whose words fit several kinds, a search for a gift and one of a
    general word ("furniture") are answered with the first kind's products and the others to choose from
    (`several_kinds`, `general_words`)."""

    asked = str(query or "")
    full = makers_in_full(_IN_QUOTES_RE.sub(r"\1", asked))
    as_words = normalize_understanding_text(full)
    # "Which drill should i buy", "sofa next day delivery": the words of asking and of buying are none of the thing's.
    wanted, asked_of_the_buying = without_shop_talk(well_spelt(as_words))
    # "Toys for 3 year old", "toys 3+": the age, in words, before the marks are lost.
    with_its_age = with_its_ages_in_words(full)
    aged = without_an_age(wanted if with_its_age == full else without_shop_talk(well_spelt(normalize_understanding_text(with_its_age)))[0])
    if wanted != as_words:
        full = wanted

    def answer(text: str, age: ForAnAge | None = None) -> LiveSearchResolution:
        with for_the_search(text), for_a_child(text, age) as child:
            found = _resolve_live_search(text, shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for)
        if not found.provider_feed_selected_products:
            return found
        if child is not None and is_in_a_child_s_size(found.understood_concept_id):
            found = replace(found, provider_feed_unmatched_query_terms=without_a_child_s_words(found.provider_feed_unmatched_query_terms))
        said_back = (age.said,) if age is not None and not (child is not None and child.said_by(list(found.provider_feed_selected_products))) else ()
        if asked_of_the_buying or said_back:
            found = replace(
                found, provider_feed_unmatched_query_terms=(*found.provider_feed_unmatched_query_terms, *asked_of_the_buying, *said_back)
            )
        return found

    found = answer(full)
    if aged.said and not titles_say_it((product.get("title") for product in found.provider_feed_selected_products), aged):
        # No title says the age: it is left out, asked of what the shops' own descriptions say, and said back where they do not.
        full, found = aged.query, answer(aged.query, aged)
    # The page quotes what was typed: "ysl perfume", never the maker's name written out.
    return found if full == asked else replace(found, raw_query=asked, display_query=asked if found.display_query == full else found.display_query)


def _nearest_of_the_maker_named(query: str, resolution: LiveSearchResolution) -> tuple[str, tuple[str, ...]] | None:
    """The search to answer in place of one that names a maker, when nothing was found or the answer left the maker out, with the words it
    leaves out: the most of its words that the maker's products say (`nearest_of_a_maker`), or the maker's own of the thing it names, where
    the rest of its words made that thing unsure ("nike blazer mid": Nike's trainers). None for any other search, and where nothing but
    the maker's name is left and one of the words left out names a thing of its own."""
    left_out = tuple(dict.fromkeys(word for term in resolution.provider_feed_unmatched_query_terms for word in str(term).casefold().split()))
    if not left_out:
        return None
    reading = understand_product_query(query)
    if reading.non_retail or reading.condition_request:
        return None
    if reading.understood:
        concept = get_product_concepts_by_id().get(str(reading.concept_id))
        maker = maker_named(query) if resolution.provider_feed_selection_status == "unsure_reading" else ()
        left = tuple(word for word in left_out if word not in maker)
        # Only where the maker opens the search: a "union jack t shirt" is not of the maker Jack.
        opens = bool(maker) and " ".join(normalize_understanding_text(query).split()).startswith(" ".join(maker))
        return (f"{' '.join(maker)} {concept.english[0]}", left) if opens and left and concept is not None and concept.english else None
    # "Wilson tennis balls" is a name of its own, and Wilson's golf balls are not of it.
    nearest = None if words_in_other_names(tuple(reading.tokens)) else nearest_of_a_maker(query)
    if nearest is None:
        return None
    text, maker, left = nearest
    if resolution.provider_feed_selected_products and set(left_out).isdisjoint(maker):
        return None
    # "Shark costume" and "puma poster" ask for a costume and a poster: the maker's vacuum cleaners and trainers are no answer. Nor is a paint
    # brush to "general purpose cleaning cloths", with a maker called General.
    by_its_name_alone = len(text.split()) == len(maker) or all(map(is_known_english_word, maker))
    return None if by_its_name_alone and names_a_thing(" ".join(left)) else (text, left)


_A_GIFT_SET_RE = re.compile(r"\s+gift\s?sets?\s*\Z", flags=re.IGNORECASE)
# More than any house of scents has in the shops: all its titles are read for the words a search asks beside its name.
_ALL_OF_A_HOUSE = 400
_A_BOTTLE_S_SIZE_RE = re.compile(r"\d+(?:ml|oz)")
# The kinds that are scents: "elizabeth arden fragrance free moisturiser" is none.
_SCENTS = frozenset({"perfume", "body_mist", "eau_de_toilette", "eau_de_parfum"})


def _resolve_live_search(
    query: str,
    *,
    shown: int,
    min_price: float | None,
    max_price: float | None,
    fitting_for: Callable[[str], Iterable[str] | None] | None,
    _nearest: bool = True,
) -> LiveSearchResolution:
    raw_query = str(query or "")

    def resolve(text: str, reading: Callable[[str], Iterable[str] | None] | None = None) -> LiveSearchResolution:
        with of_the_kind(text):
            return _resolve_one_search(text, shown=shown, min_price=min_price, max_price=max_price, fitting_for=reading)

    def of_the_maker_s_own(answer: LiveSearchResolution) -> LiveSearchResolution | None:
        """The products of the maker the search names that are nearest to it, with the note of the words none of them says ("dell xps",
        "hankook kinergy 4s2", "puma suede classic"), in place of an empty page or of another maker's; None when there are none."""
        nearest = _nearest_of_the_maker_named(raw_query, answer) if _nearest else None
        if nearest is None:
            return None
        text, left = nearest
        found = _resolve_live_search(text, shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for, _nearest=False)
        if not found.provider_feed_selected_products:
            return None
        unmatched = tuple(dict.fromkeys((*left, *found.provider_feed_unmatched_query_terms)))
        return replace(found, raw_query=raw_query, display_query=raw_query, provider_feed_unmatched_query_terms=unmatched)

    def the_thing_of_a_maker(answer: LiveSearchResolution) -> LiveSearchResolution | None:
        """"North face jacket", of whom the shops have nothing and whose name is made of everyday words: the jackets there are, and the note
        that the maker was not matched. None where something was found, no such maker is named, or the thing is not there either."""
        maker, rest = ("", "") if answer.provider_feed_selected_products else maker_beside(raw_query)
        if not maker:
            return None
        found = _resolve_live_search(rest, shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for, _nearest=False)
        if not found.provider_feed_selected_products:
            return None
        unmatched = tuple(dict.fromkeys((maker.lower(), *found.provider_feed_unmatched_query_terms)))
        return replace(found, raw_query=raw_query, display_query=raw_query, provider_feed_unmatched_query_terms=unmatched)

    def of_the_house_of_scents_named(answer: LiveSearchResolution, *, last: bool = False) -> LiveSearchResolution | None:
        """"John Galliano perfume", answered with John Varvatos' because one word of the name is in his and the other was left out, or with nothing: what says
        the whole name ("jeanne lanvin perfume", Lanvin's Jeanne), else the house's own by the name it goes by, else the scents there are, with the note that the
        name was not matched; of every other word none of them says, a note too. None for any other search, where the whole name was matched, and where the makers
        of the answer are said by the name ("victoria beckham perfume", Beckham's). With nothing found and the house in the shops, the steps after this one look
        for the nearest of its own; where they find none either, its own are asked again (`last`)."""
        house = house_of_scents_beside(raw_query)
        reading = understand_product_query(raw_query) if house is not None else None
        if house is None or (reading.understood and reading.concept_id not in _SCENTS):
            return None

        def left_out(found: LiveSearchResolution) -> set[str]:
            terms = (*found.provider_feed_unmatched_query_terms, *(found.provider_feed_partially_matched_terms or ()))
            return {word for term in terms for word in spoken(term).split()}

        def says(found: LiveSearchResolution, words: Iterable[str]) -> bool:
            return bool(found.provider_feed_selected_products) and left_out(found).isdisjoint(words)

        def one(text: str, *, of_the_maker: bool = False) -> LiveSearchResolution:
            return _resolve_one_search(text, _of_the_maker=of_the_maker, shown=shown, fitting_for=fitting_for, min_price=min_price, max_price=max_price)

        def noted(found: LiveSearchResolution, *left: str) -> LiveSearchResolution | None:
            unmatched = tuple(dict.fromkeys((*left, *found.provider_feed_unmatched_query_terms)))
            return replace(found, raw_query=raw_query, display_query=raw_query, provider_feed_unmatched_query_terms=unmatched) if found.provider_feed_selected_products else None

        products = answer.provider_feed_selected_products
        makers = [set(spoken(product.get("brand")).split()) for product in products]
        if products and (says(answer, house.words) or all(words and words <= house.kin for words in makers)):
            return None
        whole = one(raw_query)
        if says(whole, house.words):
            return whole
        asked = other_words_of_a_scent(house.rest)

        def its_own(name: str) -> tuple[int, LiveSearchResolution | None] | None:
            """The scents of the house by one of its names, those that say the most of the other words, with the note of the words left out, after how many
            those are; with no scents where none is at the price asked. None where the shops have nothing of it at any price."""
            every = _resolve_one_search(f"{name} perfume", _of_the_maker=False, shown=_ALL_OF_A_HOUSE)
            if not says(every, spoken(name).split()):
                return None
            titles = [str(product.get("title") or "") for product in (*every.provider_feed_selected_products, *every.provider_feed_more_products)]
            said = [word for word in asked if any(says_of_a_scent(title, word) for title in titles)]
            # A scent of several sizes is one card, by the title of one of them: a size is asked for whether or not a title shows it.
            with_its_size = [word for word in asked if word in said or _A_BOTTLE_S_SIZE_RE.fullmatch(word)]
            for words in (with_its_size, said) if with_its_size != said else (said,):
                # By the maker's name, then by the titles: a house of one or two scents is no maker the first knows.
                for of_the_maker in (True, False) if words else ():
                    nearest = one(" ".join((name, "perfume", *words)), of_the_maker=of_the_maker)
                    if nearest.provider_feed_selected_products and not left_out(nearest):
                        return len(asked) - len(words), noted(nearest, *(word for word in asked if word not in words))
            return len(asked), noted(one(f"{name} perfume"), *asked)

        in_the_shops = [own for own in map(its_own, dict.fromkeys((house.shown, house.goes_by))) if own is not None]
        if in_the_shops:
            as_typed = set(spoken(house.shown).split()) == set(spoken(house.typed).split())
            at_the_price = [own for own in in_the_shops if own[1] is not None]
            return None if not at_the_price or (as_typed and not products and not last) else min(at_the_price, key=lambda own: own[0])[1]
        name = house.typed.lower()
        found = _resolve_live_search(house.rest, shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for, _nearest=False)
        return noted(found, name) or noted(one("aftershave" if "aftershave" in asked else "perfume"), name, *(word for word in asked if word != "aftershave"))

    def its_perfume_for_a_gift(answer: LiveSearchResolution) -> LiveSearchResolution | None:
        """"Gucci gift set", of which the shops have none: the gift sets of a house are of its perfume, so its perfumes, with the note that no
        set was matched; "womens gift set", the sets there are. None where something was found, or where none is a set and the words before do
        not name the maker of every one ("tea gift set" was answered with Elizabeth Arden's Green Tea)."""
        # Asked once: the search it makes ends in "gift set" too, and says "perfume".
        empty = not answer.provider_feed_selected_products and "perfume" not in raw_query.lower() and _A_GIFT_SET_RE.search(raw_query) is not None
        maker = _A_GIFT_SET_RE.sub("", raw_query) if empty else ""
        if not maker.strip():
            return None
        found = _resolve_live_search(f"{maker} perfume gift set", shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for, _nearest=_nearest)
        unmatched = {word for term in found.provider_feed_unmatched_query_terms for word in str(term).split()}
        named = set(spoken(maker).split())
        makers = [set(spoken(product.get("brand")).split()) for product in found.provider_feed_selected_products]
        of_the_house = unmatched <= {"gift", "set", "sets"} and all(words and (words <= named or named <= words) for words in makers)
        return replace(found, raw_query=raw_query, display_query=raw_query) if makers and (not unmatched or of_the_house) else None

    general = general_search(raw_query)
    meant = general.searches if general is not None else gift_searches(raw_query)
    resolution = None if meant else resolve(raw_query, fitting_for)
    families = () if resolution is None else resolution.provider_feed_ambiguous_product_families
    if resolution is not None and (resolution.provider_feed_selected_products or not families):
        thing = "" if resolution.provider_feed_selected_products else known_for(raw_query)
        beside = resolve(thing) if thing else None
        if beside is not None and beside.provider_feed_selected_products:
            # "Casio", of whom the shops have nothing: the watches there are, and the note that no word of Casio was matched.
            return replace(beside, raw_query=raw_query, display_query=raw_query, provider_feed_unmatched_query_terms=(raw_query,))
        return (
            of_the_house_of_scents_named(resolution) or of_the_maker_s_own(resolution) or the_thing_of_a_maker(resolution)
            or its_perfume_for_a_gift(resolution) or (not resolution.provider_feed_selected_products and of_the_house_of_scents_named(resolution, last=True)) or resolution
        )
    numbers = () if resolution is None else tuple(term for term in resolution.provider_feed_unmatched_query_terms if term.isdigit())
    if numbers and len(numbers) == len(resolution.provider_feed_unmatched_query_terms):
        # "Super mario 3": things of several kinds are called so and none has the number. The search without it, and the note that says so. The
        # number is known by what it is read as, "3" in "paw patrol 3+", "(3)" and "#3"; one that stays in the text is not asked of again, for
        # that would be the same search without end.
        words = raw_query.split()
        left = [word for word in words if normalize_query(word) not in numbers]
        rest = " ".join(left) if len(left) < len(words) else ""
        found = _resolve_live_search(rest, shown=shown, min_price=min_price, max_price=max_price, fitting_for=fitting_for, _nearest=_nearest) if rest else None
        if found is not None and found.provider_feed_selected_products:
            unmatched = tuple(dict.fromkeys((*numbers, *found.provider_feed_unmatched_query_terms)))
            return replace(found, raw_query=raw_query, display_query=raw_query, provider_feed_unmatched_query_terms=unmatched)
    if resolution is not None and "index_status_matched" in resolution.reason_codes:
        # The vocabulary knows it as a product of its own ("usb c hub") and the shops have none: a monitor with a hub in
        # it is no answer, and neither is a question between the kinds that have one.
        return replace(resolution, provider_feed_ambiguous_product_families=())
    largest = largest_kind_first(
        raw_query,
        resolve,
        searches=meant or searches_of_kinds(raw_query, families),
        meant=bool(meant),
        ask=general.ask if general is not None else asked_for_a_gift(raw_query) if meant else "",
        low=min_price,
        high=max_price,
        catalogue=loaded_prepared_at(),
    )
    if largest is None and resolution is not None and not resolution.provider_feed_unmatched_query_terms:
        # None of those names finds products of its own ("midnight bloom", "denim unicorn"): the kinds of the products the word is
        # in, "bloom perfume" and "bloom earrings", in place of a page with nothing on it.
        tried = searches_of_kinds(raw_query, families)
        by_kind = tuple(text for text in searches_of_kinds(raw_query, resolution.provider_feed_ambiguous_kinds) if text not in tried)
        if by_kind:
            largest = largest_kind_first(raw_query, resolve, searches=by_kind, low=min_price, high=max_price, catalogue=loaded_prepared_at())
    if largest is None and resolution is not None:
        # "Nike air max plus": the kinds were those that only the word "plus" is in, and the page had offered none of them.
        largest = of_the_maker_s_own(resolution) or its_perfume_for_a_gift(resolution)
    if largest is not None:
        return largest
    # Of a general word the kinds its letters matched say nothing: "pet supplies" had asked between office and power
    # supplies. The page says that no product was found, and what PicWise covers.
    if resolution is None:
        found = resolve(raw_query, fitting_for)
        if general is not None and found.provider_feed_selected_products:
            # The shops have nothing of what is meant, and the word's letters found what only says it: "swimming" a pair
            # of cufflinks, "cricket" a lapel's pin.
            found = replace(
                found,
                provider_feed_selected_products=(),
                provider_feed_more_products=(),
                provider_feed_selected_count=0,
                provider_feed_matched_count=0,
                provider_feed_total_count=0,
                provider_feed_recommended_product_id=None,
                provider_feed_cheapest_product_ids=(),
                provider_feed_selection_status="insufficient_relevant_products",
                provider_feed_unmatched_query_terms=(),
            )
        return replace(found, provider_feed_ambiguous_product_families=())
    return replace(
        resolution,
        provider_feed_ambiguous_product_families=asks_between(raw_query, families, resolution.provider_feed_unmatched_query_terms),
    )


# So many products that carry every word of a search say that none of them is a slip of a brand's name.
_NO_SLIP_FROM = 4


def _resolve_one_search(
    query: str,
    *,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
    _brand_read: bool = False,
    _of_the_maker: bool = True,
) -> LiveSearchResolution:
    """Resolve one search as it is written. `shown` is how many products of a price-first answer the
    page holds: 4, then 8, 12 and so on as "More" is pressed. 0 means the first page.
    `fitting_for` gives, for the signature of the products the AI layer reads, the ids of
    those its stored answer read as fitting a complex search, which then come first
    (owner, 2026-11-06; `search_selection._price_first_result`). `min_price` is the
    price the buyer chose on the price bar: the answer starts from it (owner,
    2026-11-12); `max_price` the price it ends at (owner, 2026-11-15)."""
    raw_query = str(query or "")
    if searches_in_greek_letters(raw_query):
        return search_in_english_resolution(raw_query)
    # The catalogue's brands, read first (the Decision Contract, "The catalogue's brands";
    # owner, 2026-11-20): their names are given to the reading below, which never corrects
    # them into a kind's; a word one slip from one brand's name alone is read as it, the
    # search answered as if so typed and the page saying so.
    brand_search = search_brands().read(raw_query)
    if brand_search.corrected and not _brand_read:
        # A word the products carry is no slip: once the lamps of "Linea Light" came in, "linear pendant light" showed two
        # of them and none of the linear pendants (27 December 2026).
        as_typed = _resolve_one_search(
            raw_query,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            fitting_for=fitting_for,
            _brand_read=True,
        )
        # Products of several kinds that say every word are found too: "super mario" had been read as Marvo, and ended on an empty page.
        # A digit alone that none of them has ("super mario 3") says nothing of how the words were spelt.
        found_whole = bool(as_typed.provider_feed_selected_products or as_typed.provider_feed_ambiguous_product_families) and all(
            len(term) == 1 and term.isdigit() for term in as_typed.provider_feed_unmatched_query_terms
        )
        if found_whole and int(as_typed.provider_feed_total_count or 0) >= _NO_SLIP_FROM:
            return as_typed
        corrected = _resolve_one_search(
            brand_search.corrected,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            fitting_for=fitting_for,
            _brand_read=True,
        )
        if found_whole and (not corrected.provider_feed_selected_products or corrected.provider_feed_unmatched_query_terms):
            # The brand has nothing that carries the rest of the search, and the word as typed has: "mario kart" found neither
            # of its two games, read as Marvo, a maker of keyboards (30 December 2026).
            return as_typed
        return replace(
            corrected,
            raw_query=raw_query,
            display_query=raw_query,
            understood_brand_name=brand_search.corrected_to,
            reason_codes=tuple(sorted(set(corrected.reason_codes) | {"brand_understood_by_correction"})),
        )
    display_query = raw_query
    normalized_query = normalize_query(raw_query)
    canonicalized_query = normalize_greeklish_and_typos(normalized_query)

    intent = build_local_nlu_intent(raw_query)
    # Which product the buyer means, however it was spelled: Greek, greeklish, the
    # wrong keyboard layout, or English with typos.
    concept_reading = understand_product_query(raw_query)
    adapter = adapt_local_nlu_intent_for_router(intent)
    category_probe = detect_category(canonicalized_query)
    index_result = resolve_query_with_search_index(canonicalized_query)
    raw_index_lookup = lookup_offline_search_index(canonicalized_query, get_cached_offline_search_index())
    broad_suggestions = build_broad_query_suggestions(_vocabulary_registry(), canonicalized_query)
    offer_broad_suggestions = should_offer_broad_query_suggestions(
        normalized_query=canonicalized_query,
        lookup_result=raw_index_lookup,
        suggestions=broad_suggestions,
    )

    canonical_category = intent.get("category") or category_probe.get("category")
    if not canonical_category and index_result.status == "matched" and index_result.canonical_term:
        canonical_category = str(index_result.canonical_term)

    index_high_confidence_category = (
        index_result.status in {"matched", "low_confidence"}
        and bool(index_result.mega_category_id)
        and index_result.confidence >= _INDEX_CATEGORY_OVERRIDE_MIN_CONFIDENCE
        and index_result.score >= _INDEX_CATEGORY_OVERRIDE_MIN_SCORE
    )
    if index_high_confidence_category:
        mega_category_id = index_result.mega_category_id
        if index_result.canonical_term:
            provider_category = category_probe.get("category") or intent.get("category")
            if provider_category in _CONNECTED_PROVIDER_BY_CATEGORY:
                canonical_category = str(provider_category)
            else:
                canonical_category = str(index_result.canonical_term)
    else:
        mega_category_id = (
            intent.get("mega_category_id")
            or category_probe.get("mega_category_id")
            or (index_result.mega_category_id if index_result.status == "matched" else None)
            or (
                canonical_category
                if canonical_category and canonical_category != "power_banks"
                else None
            )
        )
    lower_level_provider_category = category_probe.get("lower_level_provider_category")
    if canonical_category in _CONNECTED_PROVIDER_BY_CATEGORY:
        lower_level_provider_category = canonical_category
    query_type = str(intent.get("query_type") or "unknown")
    confidence = max(
        _safe_confidence(intent.get("confidence")),
        _safe_confidence(category_probe.get("confidence")),
        _safe_confidence(index_result.confidence),
    )
    status = str(intent.get("status") or "manual_review_required")
    needs_review = bool(intent.get("needs_review", True))
    is_ambiguous_or_invalid = status in {"ambiguous_needs_review", "invalid_intent"} or query_type == "ambiguous_query"
    if (
        status not in _CONNECTED_STATUSES
        and index_high_confidence_category
        and canonical_category not in _CONNECTED_PROVIDER_BY_CATEGORY
    ):
        status = "general_intent_resolved"
        needs_review = False

    intent_blocked = status == "invalid_intent" or any(
        marker in str(code).lower()
        for code in intent.get("reason_codes", [])
        for marker in ("unsafe", "blocked")
    )
    concept_understood = concept_reading.understood and not intent_blocked
    if concept_understood:
        # The product concept is understood even where the word-level NLU and the
        # English search index are not ("ψιγείο", "plintirio", "cygeio"). Its mega
        # category is the taxonomy category whose product rules apply.
        if not mega_category_id:
            mega_category_id = concept_reading.mega_category_id
        if not canonical_category:
            canonical_category = concept_reading.concept_id
        if status not in _CONNECTED_STATUSES:
            status = "general_intent_resolved"
        needs_review = False
        is_ambiguous_or_invalid = False
        # A query the index judges too broad ("charger": phone, laptop or car?) keeps
        # its suggestions, but the feed is searched for the kind it names, and the
        # catalogue asks which one is meant where it has several (`kind_choices`).

    # No per-category query rewriting: collapsing "power bank 20000mah for iphone" to
    # "power bank" existed only so the manual Amazon matcher would hit, and it threw away
    # the tokens the feed selection needs to tell the four choices apart.
    canonical_query = (
        index_result.canonical_term
        or canonicalized_query
        or normalized_query
        or _normalized_text(raw_query).lower()
    )

    provider_lookup_key = str(lower_level_provider_category or canonical_category or "")
    provider_key = _CONNECTED_PROVIDER_BY_CATEGORY.get(provider_lookup_key, "not_connected")
    provider_status = "connected" if provider_lookup_key in _CONNECTED_PROVIDER_BY_CATEGORY else "not_connected"

    connected_category_safe_gate = bool(
        provider_lookup_key in _CONNECTED_PROVIDER_BY_CATEGORY
        and provider_status == "connected"
        and _normalized_text(raw_query)
        and not is_ambiguous_or_invalid
        and confidence >= 0.2
    )
    if connected_category_safe_gate and status not in _CONNECTED_STATUSES:
        status = "general_intent_resolved"
        needs_review = False

    result_allowed = bool(
        provider_lookup_key in _CONNECTED_PROVIDER_BY_CATEGORY
        and provider_status == "connected"
        and status in _CONNECTED_STATUSES
        and confidence >= 0.2
    )

    resolver_state = "not_understood"
    blocked_or_unsafe = status == "invalid_intent" or any(
        marker in str(code).lower()
        for code in intent.get("reason_codes", [])
        for marker in ("unsafe", "blocked")
    )
    if result_allowed:
        resolver_state = "connected_provider_results"
    elif offer_broad_suggestions:
        resolver_state = "broad_query_suggestions"
        mega_category_id = None
        canonical_category = None
        needs_review = False
        status = "general_intent_resolved"
    elif blocked_or_unsafe:
        resolver_state = "blocked_or_unsafe"
    elif mega_category_id and provider_status != "connected":
        resolver_state = "understood_provider_not_connected"
    elif provider_lookup_key in _CONNECTED_PROVIDER_BY_CATEGORY and (needs_review or confidence < 0.2):
        resolver_state = "low_confidence_manual_review"
    elif not mega_category_id and not canonical_category:
        resolver_state = "not_understood"
    else:
        # Unsupported or weakly resolved categories remain safely un-understood.
        resolver_state = "not_understood"

    reason_codes: list[str] = [str(code) for code in intent.get("reason_codes", []) if str(code).strip()]
    reason_codes.extend(f"index_{code}" for code in index_result.reason_codes)
    reason_codes.append(f"index_status_{index_result.status}")
    if not _normalized_text(raw_query):
        reason_codes.append("empty_query")
    if not mega_category_id and not canonical_category:
        reason_codes.append("no_canonical_category")
    if mega_category_id and provider_status != "connected":
        reason_codes.append("provider_not_connected")
    if needs_review:
        reason_codes.append("manual_review_required")
    if provider_status == "connected":
        reason_codes.append("provider_connected")
    if offer_broad_suggestions:
        reason_codes.append("broad_query_suggestions")
    reason_codes.append(f"resolver_state_{resolver_state}")
    reason_codes.append(f"adapter_{adapter.get('adapter_decision', 'safe_review_only')}")

    provider_feed_status: str | None = None
    provider_feed_reason_codes: tuple[str, ...] = ()
    provider_feed_eligible_count = 0
    provider_feed_selection_status: str | None = None
    provider_feed_selection_reason_codes: tuple[str, ...] = ()
    provider_feed_unmatched_query_terms: tuple[str, ...] = ()
    provider_feed_partially_matched_terms: tuple[tuple[str, int], ...] = ()
    provider_feed_ambiguous_product_families: tuple[str, ...] = ()
    provider_feed_ambiguous_kinds: tuple[str, ...] = ()
    provider_feed_try_first = ""
    provider_feed_matched_count = 0
    provider_feed_selected_count = 0
    provider_feed_selected_products: tuple[dict[str, Any], ...] = ()
    provider_feed_more_products: tuple[dict[str, Any], ...] = ()
    provider_feed_decision_status: str | None = None
    provider_feed_recommended_product_id: str | None = None
    provider_feed_recommendation_reason_codes: tuple[str, ...] = ()
    provider_feed_recommendation_confidence: str | None = None
    provider_feed_price_first = False
    provider_feed_total_count = 0
    # A search for a kind answered with the doubtful products its words found ("vitamin
    # tablets"; the decision contract, "The main kind only", point 7): the page names no
    # kind for them. What the search was read as is still kept for the query log.
    answered_by_words = False
    answered_as = ""
    provider_feed_cheapest_product_ids: tuple[str, ...] = ()
    provider_feed_shop_counts: tuple[tuple[str, int], ...] = ()
    provider_feed_price_ranks: tuple[tuple[str, int], ...] = ()
    provider_feed_variant_lists: tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...] = ()
    provider_feed_variant_marks: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...] = ()
    provider_feed_price_low = 0.0
    provider_feed_price_high = 0.0
    provider_feed_price_bins: tuple[int, ...] = ()
    provider_feed_price_from: float | None = None
    provider_feed_price_to: float | None = None
    provider_feed_answer_count = 0
    provider_feed_offers: tuple[tuple[str, dict[str, Any]], ...] = ()
    provider_feed_candidates_signature = ""
    provider_feed_fitting_product_ids: tuple[str, ...] = ()
    provider_feed_recommended_among_fitting = False
    selection_query = canonicalized_query or normalized_query or raw_query
    # A search naming a brand alone (owner, 2026-11-20: «Ερώτηση + προϊόντα»): the brand's
    # products, whatever the older gates make of its name ("apple", "nike", "bosch" were
    # answered with nothing); the question above them is asked below.
    brand_selection = None
    if brand_search.alone is not None:
        found = resolve_search_provider_feed_brand_selection(
            brand_search.alone, shown=shown, min_price=min_price, max_price=max_price
        )
        if found.status == "selected" and found.selected_products:
            brand_selection = found
            reason_codes.append("brand_alone")
            # The brand is what the search names, never a kind a word of its name is
            # also ("luxe mattresses" is the brand Luxe Mattresses).
            concept_understood = False
            if resolver_state == "blocked_or_unsafe":
                resolver_state = "not_understood"
    standard_provider_feed_path = bool(
        mega_category_id
        and provider_lookup_key not in _CONNECTED_PROVIDER_BY_CATEGORY
        and not offer_broad_suggestions
        and resolver_state != "blocked_or_unsafe"
    )
    feed_opportunity_attempt = brand_selection is not None or _query_eligible_for_feed_opportunity_attempt(
        canonicalized_query=canonicalized_query,
        offer_broad_suggestions=offer_broad_suggestions,
        broad_suggestions=broad_suggestions,
        blocked_or_unsafe=blocked_or_unsafe,
        index_reason_codes=index_result.reason_codes,
        # Named exactly: a word read as a kind only by correcting it ("chain" as chair,
        # "protector" as projector, "tools" as toy) stays with the vocabulary's list.
        kind_understood=bool(concept_understood and concept_reading.concept_id and concept_reading.exact),
    )
    should_check_provider_feed = bool(
        provider_lookup_key not in _CONNECTED_PROVIDER_BY_CATEGORY
        and resolver_state != "blocked_or_unsafe"
        and (standard_provider_feed_path or feed_opportunity_attempt)
    )
    if should_check_provider_feed:
        feed_metadata = resolve_search_provider_feed_metadata(
            mega_category_id=str(mega_category_id) if mega_category_id else None,
            manual_provider_connected=provider_status == "connected",
            allow_without_mega_category=feed_opportunity_attempt,
        )
        if feed_metadata is not None:
            provider_feed_status = feed_metadata.provider_feed_status
            provider_feed_reason_codes = feed_metadata.provider_feed_reason_codes
            provider_feed_eligible_count = feed_metadata.provider_feed_eligible_count
            reason_codes.append(f"provider_feed_status_{provider_feed_status}")

            recognized_product_search = bool(
                mega_category_id
                and status in _CONNECTED_STATUSES
                and not is_ambiguous_or_invalid
            )
            feed_opportunity_search = bool(
                feed_opportunity_attempt
                and not recognized_product_search
                and provider_feed_status == "provider_feed_ready"
            )
            if (
                provider_feed_status == "provider_feed_ready"
                and (recognized_product_search or feed_opportunity_search)
            ):
                selection = brand_selection or resolve_search_provider_feed_product_selection(
                    query=selection_query,
                    reading=concept_reading,
                    shown=shown,
                    min_price=min_price,
                    max_price=max_price,
                    fitting_for=fitting_for,
                    # A brand named with the kind: its products only (owner, 2026-11-20:
                    # «Μόνο της Canon»).
                    brand=brand_search.named if _of_the_maker else None,
                    brand_words=brand_search.named_words if _of_the_maker else (),
                )
                # The vocabulary may know the words of a thing the search names no kind for; an answer found by the words alone with one of them
                # left out is a guess all the same: "heating pads" showed sanding pads, "car accessories" a wallet (2 January 2027).
                a_guess = bool(
                    not concept_understood and brand_selection is None and selection.price_first and not selection.understood_concept and selection.unmatched_query_terms
                )
                expose_selection = (
                    (recognized_product_search and not a_guess)
                    or brand_selection is not None
                    or is_strong_feed_opportunity_selection(selection)
                )
                # An ambiguous answer is reported too, so the page can ask which product
                # is meant ("switch": network, KVM or video switch); nothing is shown.
                report_feed_opportunity_selection = bool(
                    (feed_opportunity_search or a_guess)
                    and selection.status
                    in {"selected", "insufficient_relevant_products", "ambiguous_product_family"}
                )
                if expose_selection or report_feed_opportunity_selection:
                    provider_feed_selection_status = selection.status
                    provider_feed_selection_reason_codes = selection.reason_codes
                    provider_feed_unmatched_query_terms = selection.unmatched_query_terms
                    provider_feed_partially_matched_terms = selection.partially_matched_terms
                    provider_feed_ambiguous_product_families = (
                        selection.ambiguous_product_families
                    )
                    provider_feed_ambiguous_kinds = tuple(getattr(selection, "ambiguous_kinds", ()) or ())
                    provider_feed_try_first = str(getattr(selection, "try_first", "") or "")
                    provider_feed_matched_count = selection.matched_count
                    provider_feed_selected_count = len(selection.selected_products)
                    provider_feed_price_first = selection.price_first
                    provider_feed_total_count = selection.total_count
                    recommendation = resolve_search_provider_feed_recommendation_decision(
                        query=selection_query,
                        selection=selection,
                    )
                    provider_feed_recommendation_reason_codes = recommendation.recommendation_reason_codes
                    provider_feed_recommendation_confidence = recommendation.recommendation_confidence
                    products_exposed = bool(
                        expose_selection and selection.status == "selected"
                    )
                    answered_as = selection.understood_concept if products_exposed and ANSWERED_BY_ANOTHER_NAME in selection.reason_codes else ""
                    answered_by_words = bool(
                        products_exposed
                        and concept_understood
                        and selection.price_first
                        and not selection.understood_concept
                    )
                    if products_exposed:
                        provider_feed_selected_products = tuple(
                            provider_product_to_backend_dict(
                                product, feed_ctx=selection.feed_availability_context
                            )
                            for product in selection.selected_products
                        )
                        # What "More" opened rides with the first page: it is the
                        # same answer, so it is never exposed when the page is not.
                        provider_feed_more_products = tuple(
                            provider_product_to_backend_dict(
                                product, feed_ctx=selection.feed_availability_context
                            )
                            for product in selection.more_products
                        )
                        provider_feed_cheapest_product_ids = selection.cheapest_product_ids
                        provider_feed_shop_counts = selection.shop_counts
                        provider_feed_price_ranks = selection.price_ranks
                        provider_feed_variant_lists = selection.variant_lists
                        provider_feed_variant_marks = selection.variant_marks
                        provider_feed_price_low = selection.price_low
                        provider_feed_price_high = selection.price_high
                        provider_feed_price_bins = selection.price_bins
                        provider_feed_price_from = selection.price_from
                        provider_feed_price_to = selection.price_to
                        provider_feed_answer_count = selection.answer_count
                        provider_feed_candidates_signature = selection.candidates_signature
                        provider_feed_fitting_product_ids = selection.fitting_product_ids
                        provider_feed_recommended_among_fitting = selection.recommended_among_fitting
                        if selection.price_first:
                            shown_products = tuple(selection.selected_products) + tuple(selection.more_products)
                            covered = offers_covering(shown_products)
                            # The shop's offer as the shop states it; no price after it is
                            # worked out (owner, 2026-11-19: «Θα ήθελα να αποφύγουμε τους
                            # υπολογισμούς τιμής»).
                            provider_feed_offers = tuple(
                                (str(product.provider_product_id or "").strip(), covered[id(product)].to_dict())
                                for product in shown_products
                                if id(product) in covered
                            )
                    if recommendation.decision_status == "recommended" and not products_exposed:
                        # A weak feed-opportunity selection is reported but not exposed.
                        # Claiming "recommended" with zero exposed products contradicts
                        # itself and breaks the runtime truth rules, which forbid
                        # overclaiming a recommendation without the evidence behind it.
                        provider_feed_decision_status = (
                            "recommendation_withheld_weak_feed_opportunity"
                        )
                        provider_feed_recommendation_confidence = "unknown"
                        reason_codes.append("provider_feed_recommendation_withheld")
                    else:
                        provider_feed_decision_status = recommendation.decision_status
                        if recommendation.decision_status == "recommended":
                            provider_feed_recommended_product_id = (
                                recommendation.recommended_product_id
                            )
                    reason_codes.append(
                        f"provider_feed_selection_status_{provider_feed_selection_status}"
                    )
                    reason_codes.extend(
                        f"provider_feed_selection_{code}" for code in selection.reason_codes
                    )
                    reason_codes.append(
                        f"provider_feed_decision_status_{provider_feed_decision_status}"
                    )
                    reason_codes.extend(
                        f"provider_feed_recommendation_{code}"
                        for code in provider_feed_recommendation_reason_codes
                    )
                    if feed_opportunity_search and expose_selection:
                        reason_codes.append("provider_feed_opportunity_gate")

    unsure_reading = provider_feed_selection_status == "unsure_reading"
    if unsure_reading:
        # The reading of a kind left words the kind's products cannot explain ("laptop
        # bgs", "tv stand") and no product is what all the words name: the search is not
        # said to be understood, nothing is shown, and the page asks which product was
        # meant (owner, 2026-11-07: «Ναι σε όλα», "Did you mean ...?" rather than a guess).
        concept_understood = False
        resolver_state = "not_understood"
        result_allowed = False
        reason_codes.append("unsure_reading")
    if (
        not concept_understood
        and not provider_feed_selected_products
        and provider_feed_status == "provider_feed_ready"
        and resolver_state in {"connected_provider_results", "understood_provider_not_connected"}
    ):
        # With the shops' products connected, a search is said to be understood only
        # where the reading of its kind understood it, or where products are shown: an
        # older vocabulary's category alone ("psygeio", greeklish, closed on 2026-11-07)
        # shows nothing and understands nothing (owner, 2026-11-07: «Ναι σε όλα», to
        # "Did you mean ...?" rather than a guess).
        resolver_state = "not_understood"
        result_allowed = False
        reason_codes.append("resolver_state_not_understood_by_the_reading")

    did_you_mean: tuple[str, ...] = ()
    if (
        not concept_understood
        and not provider_feed_selected_products
        and resolver_state == "not_understood"
        and _normalized_text(raw_query)
    ):
        # Only when nothing else understood the search either: the index may have
        # recognised it ("cordless dril") where the concept lexicon did not. For a
        # reading unsure of its kind, the names that take in the words it left.
        # Nor a word inside another thing's name: "peter pan" is not asked "Did you mean: pan?".
        inside = {kind for word in words_in_other_names(tuple(concept_reading.tokens)) for kind in kinds_named_by_word(word)}
        did_you_mean = tuple(
            name
            for name in dict.fromkeys(
                brand_search.suggestions
                + suggest_product_names(
                    raw_query, covering=provider_feed_unmatched_query_terms if unsure_reading else ()
                )
            )
            if not inside or understand_product_query(name).concept_id not in inside
        )[:3]
    understood_concept_name = None
    kind_choices: tuple[str, ...] = ()
    kind_choices_name = ""
    if concept_understood and not answered_by_words:
        concept = get_product_concepts_by_id().get(str(concept_reading.concept_id))
        if concept is not None:
            greek_query = concept_reading.head_language == "el"
            understood_concept_name = (
                concept.greek[0] if greek_query and concept.greek else concept.primary_english
            )
            if (
                provider_feed_price_first
                and provider_feed_selected_products
                and not concept_reading.filters
                and not concept_reading.specs
            ):
                # The search names only the kind: offer what narrows it. The site is in
                # English (en-GB, en-US), and so are the choices, worked out from the
                # shops' English titles.
                kind_choices = tuple(
                    choice.text for choice in search_kind_choices().get(concept.concept_id, ())
                )
                kind_choices_name = concept.primary_english if kind_choices else ""
    if brand_selection is not None and provider_feed_selected_products:
        # The brand's kinds, when it has several: "What kind of Samsung product?"
        kind_choices = brand_search.alone.choices()
        kind_choices_name = f"{brand_search.alone.name} product" if kind_choices else ""
    return LiveSearchResolution(
        did_you_mean=did_you_mean,
        # "Office table", of which the shops have none and their desks are shown: the page's links are the desk's.
        understood_concept_id=answered_as or (concept_reading.concept_id if concept_understood else None),
        understood_concept_name=understood_concept_name,
        understood_by_correction=bool(concept_understood and not concept_reading.exact),
        understood_specs=tuple(
            {
                "value": spec.token,
                "unit": spec.unit,
                "spec_field": spec.spec_field or "not_applicable",
                "typed": spec.source,
            }
            for spec in (concept_reading.specs if concept_understood else ())
        ),
        raw_query=raw_query,
        display_query=display_query,
        normalized_query=normalized_query,
        canonical_query=canonical_query,
        canonical_category=str(canonical_category) if canonical_category else None,
        mega_category_id=str(mega_category_id) if mega_category_id else None,
        display_name=str(category_probe.get("display_name") or "") or None,
        lower_level_provider_category=str(lower_level_provider_category) if lower_level_provider_category else None,
        intent=str(canonical_category or "unknown"),
        query_type=query_type,
        confidence=confidence,
        status=status,
        needs_review=needs_review,
        provider_key=provider_key,
        provider_status=provider_status,
        result_allowed=result_allowed,
        resolver_state=resolver_state,
        reason_codes=tuple(sorted(set(reason_codes))),
        suggestions=broad_suggestions if offer_broad_suggestions else (),
        provider_feed_status=provider_feed_status,
        provider_feed_reason_codes=provider_feed_reason_codes,
        provider_feed_eligible_count=provider_feed_eligible_count,
        provider_feed_selection_status=provider_feed_selection_status,
        provider_feed_selection_reason_codes=provider_feed_selection_reason_codes,
        provider_feed_unmatched_query_terms=provider_feed_unmatched_query_terms,
        provider_feed_partially_matched_terms=provider_feed_partially_matched_terms,
        provider_feed_ambiguous_product_families=provider_feed_ambiguous_product_families,
        provider_feed_ambiguous_kinds=provider_feed_ambiguous_kinds,
        provider_feed_try_first=provider_feed_try_first,
        provider_feed_matched_count=provider_feed_matched_count,
        provider_feed_selected_count=provider_feed_selected_count,
        provider_feed_selected_products=provider_feed_selected_products,
        provider_feed_more_products=provider_feed_more_products,
        provider_feed_decision_status=provider_feed_decision_status,
        provider_feed_recommended_product_id=provider_feed_recommended_product_id,
        provider_feed_recommendation_reason_codes=provider_feed_recommendation_reason_codes,
        provider_feed_recommendation_confidence=provider_feed_recommendation_confidence,
        provider_feed_price_first=provider_feed_price_first,
        provider_feed_total_count=provider_feed_total_count,
        provider_feed_cheapest_product_ids=provider_feed_cheapest_product_ids,
        provider_feed_shop_counts=provider_feed_shop_counts,
        provider_feed_price_ranks=provider_feed_price_ranks,
        provider_feed_variant_lists=provider_feed_variant_lists,
        provider_feed_variant_marks=provider_feed_variant_marks,
        provider_feed_price_low=provider_feed_price_low,
        provider_feed_price_high=provider_feed_price_high,
        provider_feed_price_bins=provider_feed_price_bins,
        provider_feed_price_from=provider_feed_price_from,
        provider_feed_price_to=provider_feed_price_to,
        provider_feed_answer_count=provider_feed_answer_count,
        provider_feed_offers=provider_feed_offers,
        kind_choices=kind_choices,
        kind_choices_name=kind_choices_name,
        provider_feed_candidates_signature=provider_feed_candidates_signature,
        provider_feed_fitting_product_ids=provider_feed_fitting_product_ids,
        provider_feed_recommended_among_fitting=provider_feed_recommended_among_fitting,
    )


# ---- the general words, kept ready ----
_GIFTS = ("gift for her", "gift for him", "gift for kids", "gifts")
_READY: dict[str, Any] = {"when": None}


def keep_general_words_ready(*, pause: float = 0.05) -> int:
    """Ask once of each catalogue, in the background, what the general words and the gifts are answered with, so that the
    first visitor of the day who types "furniture" does not wait for six searches; how many were asked. It stops when the
    catalogue changes meanwhile: the next look starts again with the new one."""
    when = loaded_prepared_at()
    if when is None or _READY["when"] == when:
        return 0
    asked = 0
    for words in (*one_name_of_each(), *_GIFTS):
        if loaded_prepared_at() != when:
            return asked
        try:
            resolve_live_search(words, shown=4)
            asked += 1
        except Exception:  # one that fails is worked out when a visitor asks for it
            logger.exception("the general word %r could not be kept ready", words)
        time.sleep(pause)
    _READY["when"] = when
    return asked
