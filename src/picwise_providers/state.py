from __future__ import annotations

import logging
import os
import tempfile
import threading
import traceback
from collections.abc import Callable, Iterable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from picwise_nlu.concept_understanding import (
    ConceptReading,
    is_judgement_word,
    is_known_english_word,
    normalize_understanding_text,
    set_brand_names,
)

from .awin_adapter import (
    awin_feed_config_from_env,
    clear_awin_feed_parse_cache,
    feed_file_cache_key,
    load_awin_provider_feed,
)
from .contracts import (
    PROVIDER_FEED_STATUSES,
    FeedAvailabilityContext,
    ProviderEligibilityResult,
    ProviderFeedConfig,
    ProviderFeedStatus,
    ProviderGraphProjectionResult,
    ProviderParseResult,
    ProviderProduct,
    SearchProviderFeedMetadata,
)
from .brand_list import BrandAnswer, BrandReader, CatalogueBrand, build_brand_list
from .own_words import own_words
from .eligibility import evaluate_provider_product_eligibility
from .feed_intake import measure_feed_intake
from .graph_projection import project_provider_products_to_graph
from .kind_choices import KindChoice, build_kind_choices
from .offer_health import (
    build_feed_availability_context,
    evaluate_product_eligibility,
    offer_validity_reason_codes,
)
from .product_photos import gone_photos, gone_photos_key, photo_is_gone
from . import category_scope, kind_itself, shop_department
from .checks_applied import apply_checks
from .prepared_catalogue import (
    PreparedCatalogue,
    check_prepared_catalogue,
    prepared_catalogue_age_limit,
    prepared_catalogue_path,
)
from .normalization import extract_merchant_name
from .purchasability_cache import enrich_provider_products_with_cache, resolve_purchasability_cache
from .shop_catalogue import apply_shop_catalogues
from .suggestions import SearchSuggestion, build_search_suggestions
from .search_selection import (
    ProviderFeedRecommendationDecision,
    ProviderProductSelectionResult,
    SearchCatalogue,
    _product_concepts,
    _product_search_fields,
    _kind_index,
    _word_lookup,
    build_search_catalogue,
    decide_recommended_provider_product,
    forget_search_indexes,
    is_strong_feed_opportunity_selection,
    kinds_read,
    most_said_together,
    product_kind_key,
    product_non_new_condition,
    remember_product_kinds,
    select_provider_products_for_brand,
    select_provider_products_for_query,
    warm_kind_index,
    warm_word_lookup,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProviderFeedPipelineResult:
    feed_status: ProviderFeedStatus
    parse_result: ProviderParseResult | None = None
    eligibility_results: tuple[ProviderEligibilityResult, ...] = field(default_factory=tuple)
    graph_projection: ProviderGraphProjectionResult | None = None
    # Availability context over every row of the feed. Selection, the exported card
    # fields, the recommendation and the outbound redirect all judge availability
    # against this one population, so they cannot disagree about the same offer.
    availability_context: FeedAvailabilityContext | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "feed_status": self.feed_status.to_dict(),
            "parse_result_status": self.parse_result.status if self.parse_result else None,
            "eligibility_count": len(self.eligibility_results),
            "graph_offer_count": len(self.graph_projection.product_offers) if self.graph_projection else 0,
        }
        return payload


def _enrich_provider_eligibility_result(
    product: ProviderProduct,
    *,
    feed_ctx: Any,
) -> ProviderEligibilityResult:
    base = evaluate_provider_product_eligibility(product)
    product_eligibility = evaluate_product_eligibility(product, feed_ctx=feed_ctx)
    return ProviderEligibilityResult(
        product=base.product,
        status=base.status,
        reason_codes=base.reason_codes,
        derived_provider_product_id=base.derived_provider_product_id,
        product_eligibility=product_eligibility,
    )


def _aggregate_feed_status(
    *,
    provider_key: str,
    parse_result: ProviderParseResult,
    eligibility_results: tuple[ProviderEligibilityResult, ...],
) -> ProviderFeedStatus:
    return feed_status_from_counts(
        provider_key=provider_key,
        parse_result=parse_result,
        product_count=len(eligibility_results),
        eligible_count=sum(1 for row in eligibility_results if row.status == "eligible"),
        review_count=sum(1 for row in eligibility_results if row.status == "needs_review"),
        blocked_count=sum(1 for row in eligibility_results if row.status == "blocked"),
    )


def feed_status_from_counts(
    *,
    provider_key: str,
    parse_result: ProviderParseResult,
    product_count: int,
    eligible_count: int,
    review_count: int,
    blocked_count: int,
) -> ProviderFeedStatus:
    """`_aggregate_feed_status` from its counts (the feed judged in packages counts them
    package by package, `feed_packages`)."""
    if parse_result.status == "provider_feed_not_configured":
        return ProviderFeedStatus(
            status="provider_feed_not_configured",
            provider_key=provider_key,
            reason_codes=parse_result.reason_codes,
        )
    if parse_result.status == "provider_feed_parse_failed":
        return ProviderFeedStatus(
            status="provider_feed_parse_failed",
            provider_key=provider_key,
            reason_codes=parse_result.reason_codes,
        )
    if parse_result.status == "provider_feed_empty" or product_count == 0:
        return ProviderFeedStatus(
            status="provider_feed_empty",
            provider_key=provider_key,
            reason_codes=parse_result.reason_codes + ("normalized_product_count_zero",),
            product_count=product_count,
        )
    if eligible_count == 0 and review_count == 0:
        return ProviderFeedStatus(
            status="provider_feed_no_eligible_products",
            provider_key=provider_key,
            reason_codes=("all_products_blocked",),
            product_count=product_count,
            blocked_count=blocked_count,
        )
    if eligible_count > 0:
        final_status = "provider_feed_ready"
    else:
        final_status = "provider_feed_loaded"

    reason_codes = tuple(parse_result.reason_codes)
    if review_count:
        reason_codes = reason_codes + ("reviewable_products_present",)
    if blocked_count:
        reason_codes = reason_codes + ("blocked_products_present",)

    return ProviderFeedStatus(
        status=final_status,
        provider_key=provider_key,
        reason_codes=reason_codes,
        product_count=product_count,
        eligible_count=eligible_count,
        review_count=review_count,
        blocked_count=blocked_count,
    )


# Resolved-pipeline cache. One search render resolves the pipeline twice (once for
# feed metadata, once to load eligible products) and each pass sweeps every feed row,
# which on a real feed costs seconds against the PROJECT_RULES section 9 render
# budget. The pipeline result is a pure function of feed file content, mega category
# and whether the graph projection was built -- purchasability-cache enrichment is
# applied by callers afterwards, so it is not part of this key and cannot go stale
# here. Keyed on file identity (path, mtime, size); URL-configured feeds are not
# cached.
_PIPELINE_CACHE: dict[tuple[tuple[str, int, int], str, bool], ProviderFeedPipelineResult] = {}
_PIPELINE_CACHE_MAX_ENTRIES = 8


def clear_provider_feed_pipeline_cache() -> None:
    """Drop the resolved-pipeline cache. For tests and for forcing a re-resolve."""
    _PIPELINE_CACHE.clear()
    _PREPARED_STATE.clear()
    _KEEPER.pop("refused", None)
    remember_product_kinds({})


def resolve_provider_feed_pipeline(
    config: ProviderFeedConfig,
    *,
    mega_category_id: str = "",
    include_graph_projection: bool = True,
) -> ProviderFeedPipelineResult:
    """Resolve the provider feed pipeline.

    `include_graph_projection` exists for the request path: nothing in search,
    selection or redirect reads the graph projection, and building it over a real
    feed costs about a second, which the PROJECT_RULES section 9 render budget
    cannot absorb. The default stays True so external callers are unaffected.
    """
    file_key = feed_file_cache_key(config.feed_file)
    # Only the graph projection reads the mega category. Without it every mega category
    # shares one entry: each used to judge the whole feed again, seconds on a real feed.
    cache_mega_category_id = str(mega_category_id or "") if include_graph_projection else ""
    cache_key = (
        (file_key, cache_mega_category_id, bool(include_graph_projection))
        if file_key is not None
        else None
    )
    if cache_key is not None:
        cached = _PIPELINE_CACHE.get(cache_key)
        if cached is not None:
            return cached
    result = _resolve_provider_feed_pipeline_uncached(
        config,
        mega_category_id=mega_category_id,
        include_graph_projection=include_graph_projection,
    )
    if cache_key is not None and result.feed_status.status == "provider_feed_ready":
        if len(_PIPELINE_CACHE) >= _PIPELINE_CACHE_MAX_ENTRIES:
            _PIPELINE_CACHE.clear()
        _PIPELINE_CACHE[cache_key] = result
    return result


def _resolve_provider_feed_pipeline_uncached(
    config: ProviderFeedConfig,
    *,
    mega_category_id: str = "",
    include_graph_projection: bool = True,
) -> ProviderFeedPipelineResult:
    provider_key = str(config.provider_key or "").strip() or "unknown_provider"
    parse_result = load_awin_provider_feed(config)

    if parse_result.status in {
        "provider_feed_not_configured",
        "provider_feed_parse_failed",
        "provider_feed_empty",
    }:
        feed_status = _aggregate_feed_status(
            provider_key=provider_key,
            parse_result=parse_result,
            eligibility_results=tuple(),
        )
        return ProviderFeedPipelineResult(
            feed_status=feed_status,
            parse_result=parse_result,
        )

    # What the shops' own catalogues and the rows' barcodes say, before any row is
    # judged (`shop_catalogue.py`, owner, 2026-10-26).
    parse_result = replace(parse_result, products=apply_shop_catalogues(parse_result.products))
    # What the checks decided, behind their switch (`checks_applied.py`, owner, 2026-11-21).
    parse_result = replace(parse_result, products=apply_checks(parse_result.products))
    feed_availability_context = build_feed_availability_context(parse_result.products)
    eligibility_results = tuple(
        _enrich_provider_eligibility_result(product, feed_ctx=feed_availability_context)
        for product in parse_result.products
    )
    graph_projection = (
        project_provider_products_to_graph(
            eligibility_results,
            mega_category_id=mega_category_id,
        )
        if include_graph_projection
        else None
    )
    feed_status = _aggregate_feed_status(
        provider_key=provider_key,
        parse_result=parse_result,
        eligibility_results=eligibility_results,
    )
    return ProviderFeedPipelineResult(
        feed_status=feed_status,
        parse_result=parse_result,
        eligibility_results=eligibility_results,
        graph_projection=graph_projection,
        availability_context=feed_availability_context,
    )


def is_safe_no_card_feed_status(status: str) -> bool:
    return status in PROVIDER_FEED_STATUSES and status != "provider_feed_ready"


def load_eligible_provider_feed_products(
    feed_config: ProviderFeedConfig | None = None,
) -> tuple[ProviderProduct, ...]:
    products, _availability_context = _load_eligible_products_with_availability_context(
        feed_config
    )
    return products


def _load_eligible_products_with_availability_context(
    feed_config: ProviderFeedConfig | None = None,
) -> tuple[tuple[ProviderProduct, ...], FeedAvailabilityContext | None]:
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return tuple(), None
    products = tuple(
        row.product
        for row in pipeline.eligibility_results
        if row.status == "eligible"
    )
    return enrich_provider_products_with_cache(products), pipeline.availability_context


def _feed_eligible_products(pipeline: ProviderFeedPipelineResult) -> tuple[ProviderProduct, ...]:
    return tuple(row.product for row in pipeline.eligibility_results if row.status == "eligible")


def _search_catalogue(
    pipeline: ProviderFeedPipelineResult, *, leave_out_gone_photos: bool = True
) -> SearchCatalogue:
    """The products a search reads, judged once per feed load and list of gone photos:
    eligible in the feed, card-eligible, their photo not gone (`product_photos`), and
    which of them are new (`build_search_catalogue`).

    The preparation keeps the products whose photo is gone (`leave_out_gone_photos`
    False): the nightly photo check reads its photos from the prepared file, and asks
    again after a week whether a gone one has come back."""
    photos = gone_photos_key() if leave_out_gone_photos else ("every photo",)
    name = "search_catalogue" if leave_out_gone_photos else "search_catalogue_every_photo"
    cached = _CATALOGUE_CACHE.get(name)
    if cached is not None and cached[0] is pipeline and cached[1][0] == photos:
        return cached[1][1]

    def build(ready: ProviderFeedPipelineResult) -> SearchCatalogue:
        gone = gone_photos() if leave_out_gone_photos else frozenset()
        rows = tuple(
            row
            for row in ready.eligibility_results
            if row.status == "eligible" and not photo_is_gone(row.product, gone)
        )
        # The pipeline judged each row against the same availability context as it
        # loaded the feed; that judgement is reused rather than made a second time.
        judged = all(row.product_eligibility is not None for row in rows)
        return build_search_catalogue(
            tuple(row.product for row in rows),
            feed_ctx=ready.availability_context,
            card_eligible=(
                tuple(row.product_eligibility.card_eligible for row in rows) if judged else None
            ),
        )

    catalogue = build(pipeline)
    _CATALOGUE_CACHE[name] = (pipeline, (photos, catalogue))
    return catalogue


# The search catalogue, counts and suggestions of the pipeline last read, kept with it
# so they are worked out once per feed load. Keyed by the pipeline object itself.
_CATALOGUE_CACHE: dict[str, tuple[ProviderFeedPipelineResult, Any]] = {}


def _cached_for(pipeline: ProviderFeedPipelineResult, name: str, build):
    cached = _CATALOGUE_CACHE.get(name)
    if cached is not None and cached[0] is pipeline:
        return cached[1]
    value = build(pipeline)
    _CATALOGUE_CACHE[name] = (pipeline, value)
    return value


def _without_rows_never_shown(pipeline: ProviderFeedPipelineResult) -> ProviderFeedPipelineResult:
    """The pipeline with only its eligible rows' judgements, the rows a search catalogue is
    made of (`_search_catalogue`), in their order; the feed's parsed products and every other
    row's judgement let go, and the caches that held them (the parsed feed's, the pipeline's,
    the catalogue's) emptied, so that a preparation's later steps reuse their memory (owner,
    2026-11-25: «Να χειρίζονται σε πακέτα τα προϊόντα»). For the preparation only: a server
    answering searches keeps its pipeline whole and cached."""
    for key, value in list(_PIPELINE_CACHE.items()):
        if value is pipeline:
            del _PIPELINE_CACHE[key]
    for name, (cached_pipeline, _value) in list(_CATALOGUE_CACHE.items()):
        if cached_pipeline is pipeline:
            del _CATALOGUE_CACHE[name]
    clear_awin_feed_parse_cache()
    parse_result = pipeline.parse_result
    return replace(
        pipeline,
        parse_result=replace(parse_result, products=()) if parse_result is not None else None,
        eligibility_results=tuple(row for row in pipeline.eligibility_results if row.status == "eligible"),
    )

def _catalogue_counts(pipeline: ProviderFeedPipelineResult) -> tuple[int, int]:
    """The products a search looks through, the feed's eligible ones, and their shops.

    Read from the pipeline as loaded, without judging each product again: this runs
    when a page is drawn, and judging 40,000 products takes seconds.
    """
    products = [row.product for row in pipeline.eligibility_results if row.status == "eligible"]
    return len(products), len(_shops_of(products))


def _shops_of(products: Sequence[ProviderProduct]) -> set[str]:
    """The shops the products come from, each named once."""
    return {
        str(extract_merchant_name(product.raw if isinstance(product.raw, dict) else {}) or "").strip().lower()
        for product in products
    } - {""}


# The prepared feed this process read (`prepared_catalogue.py`), with the file identity
# it was read from, and its search catalogue for the day it was built on.
_PREPARED_STATE: dict[str, Any] = {}
# Held while a prepared file is read where a request may be reading it too, so that it
# is read once; never while a search runs.
_PREPARED_LOCK = threading.RLock()
# The keeper of the server's site (`keep_prepared_catalogue_loaded`): its thread, the
# process that started it, and the prepared file it refused last.
_KEEPER: dict[str, Any] = {}


def _keeper_on() -> bool:
    """Is this process's keeper at work? Then a request never loads a new prepared file
    or builds a new day's catalogue itself while it has one to answer from: the keeper
    does, off to the side. Not in a process forked from the one that started it, nor
    once its thread has ended: a request then loads as without a keeper."""
    thread = _KEEPER.get("thread")
    return thread is not None and thread.is_alive() and _KEEPER.get("pid") == os.getpid()


def prepare_feed_catalogue(
    feed_config: ProviderFeedConfig | None = None,
    *,
    now: datetime | None = None,
    cap: Callable[
        [tuple[ProviderProduct, ...], tuple[frozenset[str], ...], FeedAvailabilityContext],
        Sequence[bool] | None,
    ]
    | None = None,
    measure_intake: bool = False,
    packages: str | os.PathLike[str] | None = None,
) -> PreparedCatalogue | None:
    """`_prepare_feed_catalogue`, with the functions marked `@answer_only` it calls recorded
    (`answer_only.preparing`): a file whose preparation called one is frozen whole."""
    from .answer_only import preparing

    with preparing():
        return _prepare_feed_catalogue(feed_config, now=now, cap=cap, measure_intake=measure_intake, packages=packages)


def _prepare_feed_catalogue(
    feed_config: ProviderFeedConfig | None = None,
    *,
    now: datetime | None = None,
    cap: Callable[
        [tuple[ProviderProduct, ...], tuple[frozenset[str], ...], FeedAvailabilityContext],
        Sequence[bool] | None,
    ]
    | None = None,
    measure_intake: bool = False,
    packages: str | os.PathLike[str] | None = None,
) -> PreparedCatalogue | None:
    """The configured feed read and judged as a search reads it, ready to be written
    (`tools/prepare_catalogue.py`), or None when the feed cannot be read.

    `cap`, when given, says which of the products a card can show the search keeps, in
    their order (owner, 2026-11-08: the cap of 15% a category holds for the search too,
    `catalogue_cap`): the prepared catalogue, its suggestions and its choices then hold
    only those. None from it keeps every product.

    `measure_intake`: measure what each shop's feed brings in (`last_prepared_intake`) once
    every row is judged. Then the rows that can never be shown are let go before the search
    catalogue, the kinds and the cap are worked out (owner, 2026-11-25: «Να χειρίζονται σε
    πακέτα τα προϊόντα»; the measure of that day, `tools/measure_prepare_memory.py`: of the
    two links' 2,685,295 rows, 1,095,175 were never shown and stayed in memory to the end, the
    peak 13.85 GB). The catalogue is the same: the same rows, judged the same, in the same
    order; only the memory they held is free for the steps after.

    `packages`: a folder on disk (by default `feed_packages.PACKAGES_ENV`'s): the feed is then
    judged one package of rows at a time (`feed_packages`; owner, 2026-11-25: «Το αρχείο
    κατεβαίνει ολόκληρο και αποθηκεύεται στο σκληρό δίσκο»), never held whole, and gives the
    same pipeline the whole feed gives once its rows never shown are let go; where it cannot
    (`feed_packages.Fallback`), the whole feed is read as before. `last_packages` says which."""
    global _LAST_INTAKE, _LAST_PACKAGES, _LAST_LIGHT
    _LAST_INTAKE = None
    _LAST_PACKAGES = None
    _LAST_LIGHT = None
    config = feed_config or awin_feed_config_from_env()
    from .feed_packages import light_on, packages_folder

    # Every row's top category, per shop, as the rows are judged (whole or in packages: the same
    # rows): a shop over the most it shows keeps only its main category (`shop_department`; the
    # owner, 2026-12-05). Counted only while the rule's switch is on.
    shop_department.remember(None)
    departments = shop_department.DepartmentCount() if shop_department.rule_on() else None
    folder = packages if packages is not None else packages_folder()
    # Judged in packages, the products a card can show may wait for the caps on disk, a light copy
    # of each in memory (`eligible_store`; the packages' plan, step 3; owner, 2026-12-05).
    light = _LightKeeper(Path(folder)) if folder is not None and light_on() else None
    packaged = None
    try:
        packaged = (
            _judged_in_packages(config, folder, measure_intake=measure_intake,
                                see_row=departments.add if departments is not None else None,
                                keep_row=light.keep if light is not None else None)
            if folder is not None else None
        )
        if packaged is not None and light is not None:
            return _prepared_light(packaged, light, cap=cap, measure_intake=measure_intake, now=now,
                                   departments=departments)
    finally:
        if light is not None:
            if packaged is not None:
                _LAST_LIGHT = light.note()
            light.close()
    if packaged is not None:
        pipeline = packaged.pipeline
        if pipeline.feed_status.status != "provider_feed_ready" or pipeline.availability_context is None:
            return None
        eligible_count = len(pipeline.eligibility_results)
        if measure_intake:
            if packaged.intake_error is not None:
                traceback.clear_frames(packaged.intake_error.__traceback__)
            _LAST_INTAKE = (packaged.intake, packaged.intake_error)
        del packaged
    else:
        pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
        if pipeline.feed_status.status != "provider_feed_ready" or pipeline.availability_context is None:
            return None
        if departments is not None:
            # In a generator of its own: no row of the feed is left held by a name here.
            departments.add_all(row.product for row in pipeline.eligibility_results)
        eligible_count = _catalogue_counts(pipeline)[0]
        if measure_intake:
            try:
                _LAST_INTAKE = (_pipeline_intake(pipeline), None)
            except Exception as error:  # noted by the tool; the catalogue is prepared as before
                # Its lines are kept for the note (`_where`), not the rows its frames held.
                traceback.clear_frames(error.__traceback__)
                _LAST_INTAKE = (None, error)
            pipeline = _without_rows_never_shown(pipeline)
    catalogue = _search_catalogue(pipeline, leave_out_gone_photos=False)
    if measure_intake or folder is not None:
        # The eligible rows' judgements are in the catalogue now; the pipeline and its cache
        # go, and with them the judgements of the rows the catalogue left out.
        _CATALOGUE_CACHE.pop("search_catalogue_every_photo", None)
        pipeline = replace(pipeline, eligibility_results=())
    # The categories the site shows (`category_scope`, behind its switch; the owner, 22/11 and
    # 23/11; `docs/PICWISE_CATEGORY_SWITCHES.md`): a product whose category the list closes
    # leaves here, before anything counts products, so that the answers to the question "is it
    # the kind itself", how many of a shop's products pass, the cap of a category, the bot's
    # candidates and the AI's next questions see only what the list lets through.
    scope = category_scope.settle_or_keep(catalogue.products)
    if scope is not None:
        places = [place for place, kept in enumerate(scope) if kept]
        scoped = tuple(catalogue.products[place] for place in places)
        catalogue = build_search_catalogue(
            scoped,
            feed_ctx=pipeline.availability_context,
            card_eligible=tuple(True for _product in scoped),
            non_new=tuple(product_non_new_condition(product) for product in scoped),
            fields=tuple(catalogue.fields[place] for place in places),
        )
        del places, scoped
    # The answers to the question "is it the kind itself" (`kind_itself`, behind its switch;
    # `docs/PICWISE_KIND_ITSELF_RULES.md`): read here, where every product's own kinds and
    # the kinds the lists leave it are at hand, before the cap shares its places by kind.
    night = kind_itself.begin_night()
    if night is None:
        kinds = tuple(
            _product_concepts(product, fields) for product, fields in zip(catalogue.products, catalogue.fields)
        )
    else:
        from .catalogue_cap import row_key

        all_products, all_fields = catalogue.products, catalogue.fields
        kinds = kind_itself.settle_catalogue(
            night, len(all_products), lambda place: kinds_read(all_products[place], all_fields[place]),
            lambda place: row_key(all_products[place]),
        )
    # The kinds the list closes whole (`category_scope.settle_kinds`; the owner, 2026-12-04: «Ωραία
    # να κλείσουν εντελώς αυτές»): a product read as one leaves here too, whatever line the AI gave
    # it, before the cap counts products.
    # Each product stays as judged: the catalogue is cut, not judged again (the preparation stands
    # near its 30 minutes).
    shut = category_scope.settle_kinds_or_keep(catalogue.products, kinds)
    if shut is not None:
        places = [place for place, kept in enumerate(shut) if kept]
        gone = {id(catalogue.products[place]) for place, kept in enumerate(shut) if not kept}
        new_rows = [(product, fields) for product, fields in zip(catalogue.new_products, catalogue.new_fields)
                    if id(product) not in gone]
        catalogue = replace(
            catalogue,
            products=tuple(catalogue.products[place] for place in places),
            fields=tuple(catalogue.fields[place] for place in places),
            new_products=tuple(product for product, _fields in new_rows),
            new_fields=tuple(fields for _product, fields in new_rows),
        )
        kinds = tuple(kinds[place] for place in places)
        del places, gone, new_rows
    del shut
    # A shop over the most it shows keeps only its main category (`shop_department`; the owner,
    # 2026-12-05: «για το αντικείμενο που φημίζεται περισσότερο το κατάστημα»), and leaves whole
    # when the list closes that category: here, before the shops' rule, the cap of a category, the
    # bot's candidates and the AI's next questions count products.
    shop_department.remember(departments)
    del departments
    main = shop_department.settle_or_keep(catalogue.products)
    if main is not None:
        places = [place for place, kept in enumerate(main) if kept]
        gone = {id(catalogue.products[place]) for place, kept in enumerate(main) if not kept}
        new_rows = [(product, fields) for product, fields in zip(catalogue.new_products, catalogue.new_fields)
                    if id(product) not in gone]
        catalogue = replace(
            catalogue,
            products=tuple(catalogue.products[place] for place in places),
            fields=tuple(catalogue.fields[place] for place in places),
            new_products=tuple(product for product, _fields in new_rows),
            new_fields=tuple(fields for _product, fields in new_rows),
        )
        kinds = tuple(kinds[place] for place in places)
        del places, gone, new_rows
    del main
    if cap is not None:
        keep = cap(catalogue.products, kinds, pipeline.availability_context)
        if keep is not None and not all(keep):
            places = [place for place, kept in enumerate(keep) if kept]
            products = tuple(catalogue.products[place] for place in places)
            kinds = tuple(kinds[place] for place in places)
            catalogue = build_search_catalogue(
                products,
                feed_ctx=pipeline.availability_context,
                card_eligible=tuple(True for _product in products),
                non_new=tuple(product_non_new_condition(product) for product in products),
                fields=tuple(catalogue.fields[place] for place in places),
            )
    choices = _catalogue_kind_choices(catalogue, kinds)
    # The catalogue's brands, from the products a search reads (owner, 2026-11-20).
    brands = build_brand_list(catalogue.new_products, _new_kinds(catalogue, kinds))
    # The shops of the products the search keeps: a shop the cap left nothing of is not
    # one the search reads (the home page names them, owner, 2026-11-12).
    shop_count = len(_shops_of(catalogue.products))
    return PreparedCatalogue(
        prepared_at=now or datetime.now(timezone.utc),
        feed_status=pipeline.feed_status,
        availability_context=pipeline.availability_context,
        products=catalogue.products,
        non_new=tuple(product_non_new_condition(product) for product in catalogue.products),
        kinds=kinds,
        eligible_count=eligible_count,
        shop_count=shop_count,
        suggestions=build_search_suggestions(catalogue.new_products, choices=choices),
        search_fields=catalogue.fields,
        choices=choices,
        brands=brands,
        own_words=own_words(catalogue.new_products, _new_kinds(catalogue, kinds)),
    )


# How the last preparation judged the feed (`packages`): None when it was not asked to judge
# it in packages; else whether it did, and its packages, or why the whole feed was read.
_LAST_PACKAGES: dict[str, Any] | None = None
# What the light copies of the last preparation held (`_LightKeeper`): None when it kept none.
_LAST_LIGHT: dict[str, Any] | None = None


def last_light() -> dict[str, Any] | None:
    """What the products a card can show held on disk and in memory, the last preparation that
    kept them light (`eligible_store`): how many, the megabytes on disk, and how often a column
    left on disk was read back (by column), so that `eligible_store.HOT` can follow."""
    return _LAST_LIGHT


class _LightKeeper:
    """As a package is judged, each product a card can show written whole to disk with its search
    fields (`eligible_store`), and kept in memory as the night needs it until the caps: a light
    copy of the product, its condition, its kinds and (the question "is it the kind itself" on)
    its kinds as read before the lists. Worked out here on the whole product, as the catalogue
    of the whole feed works them out (`build_search_catalogue`, `_product_concepts`, `kinds_read`)."""

    def __init__(self, folder: Path) -> None:
        import shutil  # noqa: F401  (removed with the folder in `close`)

        from . import eligible_store

        folder.mkdir(parents=True, exist_ok=True)
        # A night stopped half-way (the server's memory, a restart) leaves its file behind: one more
        # than six hours old is no night's any more.
        _remove_stale(folder, "eligible-", hours=6)
        self.work = Path(tempfile.mkdtemp(prefix="eligible-", dir=folder))
        self.store = eligible_store.open_store(self.work)
        self.reads = bool(kind_itself.read_switch()[0])
        self._shared: dict[Any, Any] = {}

    def _one(self, value: Any) -> Any:
        return self._shared.setdefault(value, value)

    def keep(self, index: int, row: ProviderEligibilityResult, context: FeedAvailabilityContext) -> Any:
        product = row.product
        judged = row.product_eligibility
        card = judged.card_eligible if judged is not None else \
            evaluate_product_eligibility(product, feed_ctx=context).card_eligible
        if not card:
            return None
        fields = _product_search_fields(product)
        condition = product_non_new_condition(product)
        kinds = self._one(_product_concepts(product, fields))
        read = None
        if self.reads:
            own, checked, key = kinds_read(product, fields)
            read = (self._one(own), self._one(checked), key)
        place = self.store.put(row, fields)
        return (self.store.light(product, place), self._one(condition), kinds, read)

    def whole(self, products: Sequence[ProviderProduct]) -> tuple[list[ProviderProduct], list[dict[str, str]]]:
        """The whole products of light ones, and their search fields, read back."""
        from .eligible_store import LightRaw

        places = [product.raw._place for product in products]
        if not all(isinstance(product.raw, LightRaw) for product in products):
            raise RuntimeError("a product kept without its light copy")
        rows = self.store.take_whole(places)
        return [rows[place][0].product for place in places], [rows[place][1] for place in places]

    def note(self) -> dict[str, Any]:
        return self.store.note()

    def close(self) -> None:
        import shutil

        from . import eligible_store

        eligible_store.close_store()
        shutil.rmtree(self.work, ignore_errors=True)


def _remove_stale(folder: Path, prefix: str, *, hours: float) -> None:
    import shutil
    import time

    limit = time.time() - hours * 3600
    for path in folder.glob(prefix + "*"):
        try:
            if path.is_dir() and path.stat().st_mtime < limit:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            continue


def _prepared_light(packaged: Any, light: _LightKeeper, *, cap: Any, measure_intake: bool, now: datetime | None,
                    departments: Any) -> PreparedCatalogue | None:
    """`_prepare_feed_catalogue` from the feed judged in packages with the products a card can show
    kept light (`_LightKeeper`): the same steps on the light copies (the list's categories, the
    question "is it the kind itself", the kinds the list closes, a shop's main category, the caps),
    then the products the caps keep read back whole and the catalogue made of them: the same
    catalogue as the whole products give (`tests/test_picwise_eligible_store.py`)."""
    global _LAST_INTAKE
    pipeline = packaged.pipeline
    if pipeline.feed_status.status != "provider_feed_ready" or pipeline.availability_context is None:
        return None
    context = pipeline.availability_context
    feed_status = pipeline.feed_status
    eligible_count = feed_status.eligible_count
    if measure_intake:
        if packaged.intake_error is not None:
            traceback.clear_frames(packaged.intake_error.__traceback__)
        _LAST_INTAKE = (packaged.intake, packaged.intake_error)
    items = pipeline.eligibility_results
    del packaged, pipeline
    products = tuple(item[0] for item in items)
    conditions = tuple(item[1] for item in items)
    own_kinds = tuple(item[2] for item in items)
    reads = tuple(item[3] for item in items) if light.reads else None
    del items

    def keep_places(mask: Sequence[bool] | None) -> None:
        nonlocal products, conditions, own_kinds, reads, kinds
        if mask is None:
            return
        places = [place for place, kept in enumerate(mask) if kept]
        products = tuple(products[place] for place in places)
        conditions = tuple(conditions[place] for place in places)
        own_kinds = tuple(own_kinds[place] for place in places)
        if reads is not None:
            reads = tuple(reads[place] for place in places)
        if kinds is not None:
            kinds = tuple(kinds[place] for place in places)

    kinds: tuple[frozenset[str], ...] | None = None
    # The categories the site shows (`category_scope`), as `_prepare_feed_catalogue`.
    keep_places(category_scope.settle_or_keep(products))
    # The answers to the question "is it the kind itself" (`kind_itself`), as there.
    night = kind_itself.begin_night()
    if night is None:
        kinds = own_kinds
    else:
        from .catalogue_cap import row_key

        if reads is None:
            raise RuntimeError("the kinds as read before the lists were not kept")
        all_products, all_reads = products, reads
        kinds = kind_itself.settle_catalogue(night, len(all_products), lambda place: all_reads[place],
                                             lambda place: row_key(all_products[place]))
        del all_products, all_reads
    # The kinds the list closes whole, and a shop's main category, as there.
    keep_places(category_scope.settle_kinds_or_keep(products, kinds))
    shop_department.remember(departments)
    keep_places(shop_department.settle_or_keep(products))
    if cap is not None:
        keep = cap(products, kinds, context)
        if keep is not None and not all(keep):
            keep_places(keep)
    whole, fields = light.whole(products)
    del products, own_kinds, reads
    catalogue = build_search_catalogue(
        tuple(whole),
        feed_ctx=context,
        card_eligible=tuple(True for _product in whole),
        non_new=conditions,
        fields=tuple(fields),
    )
    del whole, fields
    choices = _catalogue_kind_choices(catalogue, kinds)
    brands = build_brand_list(catalogue.new_products, _new_kinds(catalogue, kinds))
    shop_count = len(_shops_of(catalogue.products))
    return PreparedCatalogue(
        prepared_at=now or datetime.now(timezone.utc),
        feed_status=feed_status,
        availability_context=context,
        products=catalogue.products,
        non_new=tuple(product_non_new_condition(product) for product in catalogue.products),
        kinds=kinds,
        eligible_count=eligible_count,
        shop_count=shop_count,
        suggestions=build_search_suggestions(catalogue.new_products, choices=choices),
        search_fields=catalogue.fields,
        choices=choices,
        brands=brands,
        own_words=own_words(catalogue.new_products, _new_kinds(catalogue, kinds)),
    )


def last_packages() -> dict[str, Any] | None:
    """How the last preparation judged the feed in packages (`_prepare_feed_catalogue`)."""
    return _LAST_PACKAGES


def _judged_in_packages(config: ProviderFeedConfig, folder: str | os.PathLike[str], *, measure_intake: bool,
                        see_row: Callable[[ProviderProduct], None] | None = None,
                        keep_row: Callable[..., Any] | None = None):
    """The feed judged in packages (`feed_packages.judge_in_packages`), or None when it
    cannot be, then said in `last_packages`. `see_row` is given every row as judged; `keep_row`,
    each eligible one, and what it gives is kept (`_LightKeeper.keep`)."""
    global _LAST_PACKAGES
    from .awin_adapter import second_feed_config_from_env
    from .feed_packages import Fallback, judge_in_packages

    try:
        packaged = judge_in_packages(
            config,
            folder=Path(folder),
            second=second_feed_config_from_env(),
            judge=_enrich_provider_eligibility_result,
            status_of=feed_status_from_counts,
            pipeline_of=ProviderFeedPipelineResult,
            measure_intake=measure_intake,
            read_kinds=lambda product: _product_concepts(product, _product_search_fields(product)),
            not_new=product_non_new_condition,
            see_row=see_row,
            keep_row=keep_row,
        )
    except Fallback as why:
        _LAST_PACKAGES = {"used": False, "why": str(why)}
        return None
    _LAST_PACKAGES = {"used": True, "rows": packaged.rows, "packages": packaged.packages,
                      "largest_package": packaged.largest_package, "disk_mb": round(packaged.disk_bytes / 1e6, 1)}
    return packaged


def _new_kinds(
    catalogue: SearchCatalogue, kinds: tuple[frozenset[str], ...] | None = None
) -> list[frozenset[str]]:
    """The kinds of the new products a search reads, in order. `kinds`, when given, are
    those of `catalogue.products`, in order; else each is read."""
    if kinds is None:
        return [
            _product_concepts(product, fields)
            for product, fields in zip(catalogue.new_products, catalogue.new_fields)
        ]
    kinds_of = {id(product): product_kinds for product, product_kinds in zip(catalogue.products, kinds)}
    return [kinds_of[id(product)] for product in catalogue.new_products]


def _catalogue_kind_choices(
    catalogue: SearchCatalogue, kinds: tuple[frozenset[str], ...] | None = None
) -> dict[str, tuple[KindChoice, ...]]:
    """The choices of every general kind, for the new products a search reads
    (`kind_choices.build_kind_choices`). `kinds`, when given, are those of
    `catalogue.products`, in order."""
    return build_kind_choices(catalogue.new_products, _new_kinds(catalogue, kinds), catalogue.new_fields)


def measure_configured_feed_intake(feed_config: ProviderFeedConfig | None = None) -> dict[str, Any] | None:
    """Per shop, what the configured feed brings in and why the rest is held back
    (`feed_intake`), for the build's public note; None when the feed cannot be read.
    Reads the feed as `prepare_feed_catalogue` did, from the same cache. A preparation
    asked to measure it (`measure_intake`) has measured it already and let the feed's
    rows go: `last_prepared_intake` gives that measure without reading the feed again."""
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return None
    return _pipeline_intake(pipeline)


# The intake the last preparation measured (`measure_intake`), before it let go of the rows
# that can never be shown: (the measure, None) or (None, the error it raised); None when it
# measured none. Read by `tools/prepare_catalogue.py` through `last_prepared_intake`.
_LAST_INTAKE: tuple[dict[str, Any] | None, BaseException | None] | None = None


def last_prepared_intake() -> tuple[dict[str, Any] | None, BaseException | None] | None:
    """What the last preparation measured of the feed's intake: (the measure, None), or
    (None, the error measuring it raised); None when it was not asked to measure it."""
    return _LAST_INTAKE


def _pipeline_intake(pipeline: ProviderFeedPipelineResult) -> dict[str, Any]:
    """The feed's intake (`measure_configured_feed_intake`) of a pipeline already read."""
    not_new = {
        id(row.product)
        for row in pipeline.eligibility_results
        if row.status == "eligible"
        and row.product_eligibility is not None
        and row.product_eligibility.card_eligible
        and product_non_new_condition(row.product)
    }
    return measure_feed_intake(
        pipeline.eligibility_results,
        not_new_products=not_new,
        read_kinds=lambda product: _product_concepts(product, _product_search_fields(product)),
    )


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _active_prepared_catalogue() -> PreparedCatalogue | None:
    """The prepared feed to read instead of the feed itself, when there is a fresh one.

    Not with a purchasability cache configured: a checked shop page can show a product
    the prepared file had no reason to keep, or hide one it kept.
    """
    path = prepared_catalogue_path()
    if path is None or resolve_purchasability_cache() is not None:
        return None
    file_key = feed_file_cache_key(str(path))
    if file_key is None:
        return None
    if _PREPARED_STATE.get("file_key") != file_key:
        kept = _PREPARED_STATE.get("prepared") if _keeper_on() else None
        if kept is None or not _is_fresh(kept):
            with _PREPARED_LOCK:
                # Unless another thread of this process read it while this one waited.
                if _PREPARED_STATE.get("file_key") != file_key:
                    check = check_prepared_catalogue(path)
                    _PREPARED_STATE.clear()
                    _PREPARED_STATE["file_key"] = file_key
                    _PREPARED_STATE["prepared"] = check.catalogue
                    _PREPARED_STATE["check"] = check
                    remember_product_kinds({})
        # Else the keeper is reading the new file: the one loaded answers until then.
    prepared = _PREPARED_STATE.get("prepared")
    # Older than the limit, the feed itself is read again until a new file comes.
    return prepared if prepared is not None and _is_fresh(prepared) else None


def _is_fresh(prepared: PreparedCatalogue) -> bool:
    return datetime.now(timezone.utc) - prepared.prepared_at <= prepared_catalogue_age_limit()


def prepared_catalogue_status() -> dict[str, Any]:
    """Whether this server answers from a prepared feed, for the readiness page.

    "in_use" with the time it was prepared; else why not: "not_present" (no file in
    this deployment, or none configured), "not_used" (a purchasability cache is
    configured), "too_old", "other_code", "other_format" or "unreadable", and in each of
    those the server reads the feed itself. Loads the file when this process has not.
    """
    path = prepared_catalogue_path()
    if path is None or feed_file_cache_key(str(path)) is None:
        return {"state": "not_present"}
    if resolve_purchasability_cache() is not None:
        return {"state": "not_used", "reason": "purchasability_cache_configured"}
    prepared = _active_prepared_catalogue()
    if prepared is not None:
        return {"state": "in_use", **_prepared_time(prepared.prepared_at)}
    check = _PREPARED_STATE.get("check")
    if check is None:
        return {"state": "not_present"}
    if check.state == "fresh":
        # Read fresh, and older than the limit since.
        return {"state": "too_old", **_prepared_time(check.prepared_at)}
    status: dict[str, Any] = {"state": check.state}
    if check.prepared_at is not None:
        status.update(_prepared_time(check.prepared_at))
    return status


def _prepared_time(prepared_at: datetime) -> dict[str, Any]:
    age = datetime.now(timezone.utc) - prepared_at
    return {
        "prepared_at": prepared_at.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "age_hours": round(age.total_seconds() / 3600, 1),
    }


def _prepared_search_catalogue(prepared: PreparedCatalogue) -> SearchCatalogue:
    """The prepared products a search reads today.

    Everything was judged when the file was written except what moves after it: an offer
    whose validity window has closed since then is left out, and so is a product whose
    photo the nightly check has found gone since (`product_photos`, owner, 2026-11-01).
    """
    today = _today()
    photos = gone_photos_key()
    cached = _PREPARED_STATE.get("catalogue")
    if cached is not None and (cached[0] == (today, photos) or _keeper_on()):
        # With a keeper, the catalogue of the day before, or of before the night's photo
        # check, answers for the seconds the keeper takes to build the new one.
        return cached[1]
    with _PREPARED_LOCK:
        cached = _PREPARED_STATE.get("catalogue")
        if cached is not None and cached[0] == (today, photos):
            return cached[1]
        catalogue, kinds, new_kinds = _build_prepared_search_catalogue(prepared, today)
        remember_product_kinds(kinds)
        _PREPARED_STATE["catalogue"] = ((today, photos), catalogue)
    # The search's indexes, built in the background: no search waits for them.
    warm_word_lookup(catalogue.new_fields)
    warm_kind_index(catalogue.new_products, catalogue.new_fields, new_kinds)
    return catalogue


def _build_prepared_search_catalogue(
    prepared: PreparedCatalogue, today: date
) -> tuple[SearchCatalogue, dict[tuple[str, str, str], frozenset[str]], tuple[frozenset[str], ...]]:
    """The prepared products a search reads on `today` with the photos gone now; their
    kinds as `remember_product_kinds` takes them; and the kinds of the new ones, in
    order, for their kind index."""
    gone = gone_photos()
    open_today = tuple(
        not offer_validity_reason_codes(product, today=today) and not photo_is_gone(product, gone)
        for product in prepared.products
    )
    catalogue = build_search_catalogue(
        prepared.products,
        feed_ctx=prepared.availability_context,
        card_eligible=open_today,
        non_new=prepared.non_new,
        fields=prepared.search_fields or None,
    )
    kinds_of = {id(product): kinds for product, kinds in zip(prepared.products, prepared.kinds)}
    kinds = {
        product_kind_key(product, fields): kinds_of[id(product)]
        for product, fields in zip(catalogue.products, catalogue.fields)
    }
    new_kinds = tuple(kinds_of[id(product)] for product in catalogue.new_products)
    return catalogue, kinds, new_kinds


@contextmanager
def _one_process_at_a_time():
    """Held by a keeper while it reads a new prepared file: the site's workers each
    keep their own copy, and reading it in all of them at once would hold every old
    copy, every new one and the files' text together. Without `fcntl`, or where the
    lock cannot be made, each reads as it comes."""
    handle = None
    try:
        import fcntl

        handle = open(os.path.join(tempfile.gettempdir(), "picwise-prepared-catalogue.lock"), "a+b")
        fcntl.flock(handle, fcntl.LOCK_EX)
    except (ImportError, OSError):
        if handle is not None:
            handle.close()
            handle = None
    try:
        yield
    finally:
        if handle is not None:
            handle.close()


def refresh_prepared_catalogue() -> str:
    """One look by the keeper: the prepared file and the day's catalogue this process
    answers from, brought up to date off to the side; what was done.

    - "loaded": nothing was loaded yet (a worker just started): the file is read as a
      request reads it, and the day's catalogue and its indexes built, before a visitor
      asks. The audit of 2026-11-10 measured the first request of each worker after the
      night's preparation waiting 5.4 to 5.7 s for the file, and its first search 3 s.
    - "changed": a new prepared file was read, its catalogue and indexes built, and put
      in the place of the one loaded in one step. Requests go on answering from the old
      one until that step.
    - "refused": the new file cannot stand in for the feed (written by other code, as
      during a deployment before this process is restarted; unreadable): the one loaded
      goes on answering while it is fresh, and the file is not read again.
    - "rebuilt": the day changed, or the photos found gone did: the day's catalogue was
      built again and put in place in one step.
    - "current" when there was nothing to do; "not_used" when no prepared file stands
      in for the feed here.
    """
    path = prepared_catalogue_path()
    if path is None or resolve_purchasability_cache() is not None:
        return "not_used"
    file_key = feed_file_cache_key(str(path))
    if file_key is None:
        return "not_used"
    if _PREPARED_STATE.get("file_key") != file_key and _KEEPER.get("refused") != file_key:
        loaded = _PREPARED_STATE.get("prepared")
        if loaded is None or not _is_fresh(loaded):
            # Nothing here answers yet, so there is no old copy to hold beside the new:
            # only the reading of the file is taken in turns.
            with _one_process_at_a_time():
                prepared = _active_prepared_catalogue()
            if prepared is None:
                return "refused"
            catalogue = _prepared_search_catalogue(prepared)
            _word_lookup(catalogue.new_fields)
            _kind_index(catalogue.new_products, catalogue.new_fields)
            return "loaded"
        with _one_process_at_a_time():
            check = check_prepared_catalogue(path)
            if check.catalogue is None:
                _KEEPER["refused"] = file_key
                return "refused"
            _put_in_place(check.catalogue, file_key=file_key, check=check)
        return "changed"
    prepared = _PREPARED_STATE.get("prepared")
    if prepared is None or not _is_fresh(prepared):
        return "current"
    cached = _PREPARED_STATE.get("catalogue")
    if cached is None or cached[0] != (_today(), gone_photos_key()):
        _put_in_place(prepared)
        return "rebuilt"
    return "current"


def _put_in_place(prepared: PreparedCatalogue, *, file_key: Any = None, check: Any = None) -> None:
    """Build `prepared`'s catalogue of today and its indexes off to the side, then put
    them in the place of what this process answers from, in one step. With `file_key`,
    `prepared` is a new file's; without, the one already loaded, for a new day or
    newly gone photos."""
    today, photos = _today(), gone_photos_key()
    catalogue, kinds, new_kinds = _build_prepared_search_catalogue(prepared, today)
    _word_lookup(catalogue.new_fields)
    _kind_index(catalogue.new_products, catalogue.new_fields, new_kinds)
    change: dict[str, Any] = {"catalogue": ((today, photos), catalogue)}
    if file_key is not None:
        change.update(
            file_key=file_key,
            prepared=prepared,
            check=check,
            by_id={str(product.provider_product_id or "").strip(): product for product in prepared.products},
            brands=(prepared, _prepared_brand_reader(prepared)),
        )
    with _PREPARED_LOCK:
        before = _PREPARED_STATE.get("catalogue")
        # A product's kinds are the same in both catalogues: the same code read them.
        remember_product_kinds(kinds, keep_indexes=True)
        # One step: a request reads all of the old or all of the new.
        _PREPARED_STATE.update(change)
    if before is not None and before[1] is not catalogue:
        forget_search_indexes(before[1].fields, before[1].new_fields)


# What a look of the keeper's builds: a catalogue read or built beside the one it replaces.
_BUILT = frozenset({"loaded", "changed", "rebuilt"})


def give_memory_back() -> bool:
    """Hand back to the server the memory a catalogue left behind (health check, 21/11:
    the site's three workers 5.8 GB fresh after the deployment of 20/11 21:20, 8.3 GB the
    next morning, the night's file and the new day's catalogue each built beside the
    one before; with the night's preparation, 14.3 GB, 22.5 GB of the server's 22.9).

    No catalogue stays referenced once replaced (pinned by the keeper's tests), but
    Python and the C library keep the pages it was freed from, so a worker's memory stays
    at the peak of holding both, about twice one. A full collection frees what only a
    cycle holds; then glibc's `malloc_trim(0)` returns the free pages of its heaps
    (measured on a model of the catalogue: 1,669 MB with both, 1,260 MB once the old was
    dropped, 914 MB after it; one alone 825 MB). Once a night and at the day's change, in
    the keeper's thread, never on a request. False where there is no glibc (a test on
    another system, a serverless host): nothing is done there."""
    import ctypes
    import ctypes.util
    import gc

    gc.collect()
    try:
        libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
        trim = libc.malloc_trim
    except (OSError, AttributeError):
        return False
    trim.argtypes = [ctypes.c_size_t]
    trim.restype = ctypes.c_int
    trim(0)
    return True


def keep_prepared_catalogue_loaded(
    *, every_seconds: float = 10.0, once_loaded: Callable[[], object] | None = None
) -> threading.Event | None:
    """Start this process's keeper: a thread that looks every few seconds
    (`refresh_prepared_catalogue`), so that no request loads the prepared file or builds
    a day's catalogue itself. For the server's site, whose workers live for days
    (`deployment/server/wsgi_server.py`); never on a serverless host, whose process is
    frozen between requests. `once_loaded` is called once, by the keeper's thread, when
    this process first has a catalogue to answer from: the site makes its first search
    there, so that no visitor's is. Returns the event that stops it, or None where no
    prepared file is configured or a keeper already runs here."""
    if prepared_catalogue_path() is None or _keeper_on():
        return None
    stop = threading.Event()

    def look() -> None:
        waiting = once_loaded
        while not stop.is_set():
            try:
                done = refresh_prepared_catalogue()
                if done in _BUILT:
                    # Here, once the look has returned: its frame no longer holds the
                    # catalogue left behind.
                    give_memory_back()
                if waiting is not None and _PREPARED_STATE.get("catalogue") is not None:
                    waiting, call = None, waiting
                    call()
            except Exception:  # the next look tries again; requests load as without a keeper
                logger.exception("the prepared catalogue's keeper could not refresh it")
            try:
                # The night's price notes, written beside the catalogue (`price_history`).
                from .price_history import refresh_price_notes

                refresh_price_notes()
            except Exception:  # the cards show no price note until the next look
                logger.exception("the prepared catalogue's keeper could not load the price notes")
            stop.wait(every_seconds)

    thread = threading.Thread(target=look, name="picwise-prepared-keeper", daemon=True)
    _KEEPER.update(thread=thread, pid=os.getpid())
    thread.start()
    return stop


def loaded_prepared_at() -> datetime | None:
    """When the prepared catalogue this process answers from was prepared, or None when
    it answers from none (the cards' price notes are told only beside the catalogue the
    same preparation wrote, `price_history.notes_for_catalogue`). It never loads one."""
    prepared = _PREPARED_STATE.get("prepared")
    return prepared.prepared_at if prepared is not None and _is_fresh(prepared) else None


def peek_search_catalogue_counts() -> tuple[int, int] | None:
    """(products, shops) a search reads, when this process has the feed loaded, else None.

    For the home page's first fact, "250,000+ products from 80 UK shops" (owner,
    2026-11-12). From a prepared catalogue, the products the search keeps after the cap
    and their shops, never the feed's products before it (the scanning screen had named
    about 735,000 while the search held about 251,000). It reads only the feed this
    process already holds, the one loaded last: it never loads one, and never reads the
    feed configuration either, which for a feed URL can start a download. A page drawn
    before the first search stays fast and names no number.
    """
    prepared = _PREPARED_STATE.get("prepared")
    if prepared is not None and _is_fresh(prepared):
        return len(prepared.products), prepared.shop_count
    try:
        entries = list(_PIPELINE_CACHE.items())
    except RuntimeError:
        # The search warm-up thread added a pipeline while this read: say no number.
        return None
    for (_file_key, mega_category_id, with_graph), pipeline in reversed(entries):
        if not mega_category_id and not with_graph and pipeline.feed_status.status == "provider_feed_ready":
            return _cached_for(pipeline, "counts", _catalogue_counts)
    return None


def search_suggestions(
    feed_config: ProviderFeedConfig | None = None,
) -> tuple[SearchSuggestion, ...]:
    """What the search box suggests for the connected catalogue (`suggestions.py`)."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        return prepared.suggestions
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return tuple()
    return _cached_for(
        pipeline,
        "suggestions",
        lambda ready: build_search_suggestions(
            _search_catalogue(ready).new_products, choices=search_kind_choices(feed_config)
        ),
    )


def search_kind_choices(
    feed_config: ProviderFeedConfig | None = None,
) -> dict[str, tuple[KindChoice, ...]]:
    """Per general kind, the choices a search for it offers (`kind_choices.py`): read
    from the prepared feed, or worked out once per feed load."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        return prepared.choices
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return {}
    return _cached_for(pipeline, "kind_choices", lambda ready: _catalogue_kind_choices(_search_catalogue(ready)))


def _prepared_brand_reader(prepared: PreparedCatalogue) -> BrandReader:
    """The brands of a prepared feed as a search reads them: those it carries, or, in a
    file written before it carried them, worked out from its new products."""
    brands: tuple[CatalogueBrand, ...] = prepared.brands
    if not brands and prepared.products:
        new = [
            (product, kinds)
            for product, kinds, condition in zip(prepared.products, prepared.kinds, prepared.non_new)
            if not condition
        ]
        brands = build_brand_list([product for product, _kinds in new], [kinds for _product, kinds in new])
    return BrandReader(brands, prepared.own_words)


# The brands' reader whose names the reading of a search was last given
# (`concept_understanding.set_brand_names`).
_READING_BRANDS: dict[str, Any] = {}


def _given_to_the_reading(reader: BrandReader) -> BrandReader:
    if _READING_BRANDS.get("reader") is not reader:
        single, several = reader.reading_names()
        set_brand_names(single, several)
        _READING_BRANDS["reader"] = reader
    return reader


def search_brands(feed_config: ProviderFeedConfig | None = None) -> BrandReader:
    """The catalogue's brands as a search reads them (`brand_list`): from the prepared
    feed, or worked out once per feed load; none without a feed. Their names are given to
    the reading of a search, which never corrects them (owner, 2026-11-20)."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        kept = _PREPARED_STATE.get("brands")
        if kept is None or kept[0] is not prepared:
            kept = (prepared, _prepared_brand_reader(prepared))
            _PREPARED_STATE["brands"] = kept
        return _given_to_the_reading(kept[1])
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return _given_to_the_reading(_NO_BRANDS)
    return _given_to_the_reading(
        _cached_for(
            pipeline,
            "brands",
            lambda ready: BrandReader(
                build_brand_list(_search_catalogue(ready).new_products, _new_kinds(_search_catalogue(ready)))
            ),
        )
    )


_NO_BRANDS = BrandReader(())


def resolve_search_provider_feed_brand_selection(
    answer: BrandAnswer,
    *,
    feed_config: ProviderFeedConfig | None = None,
    max_products: int = 4,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
) -> ProviderProductSelectionResult:
    """The products of a search naming a brand alone (`select_provider_products_for_brand`),
    from the catalogue a search reads."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        selection = select_provider_products_for_brand(
            answer,
            prepared.products,
            max_products=max_products,
            feed_ctx=prepared.availability_context,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            catalogue=_prepared_search_catalogue(prepared),
        )
        return replace(selection, feed_availability_context=prepared.availability_context)
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    if pipeline.feed_status.status != "provider_feed_ready":
        return ProviderProductSelectionResult(status="no_feed", reason_codes=("provider_feed_not_ready",))
    selection = select_provider_products_for_brand(
        answer,
        _feed_eligible_products(pipeline),
        max_products=max_products,
        feed_ctx=pipeline.availability_context,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        catalogue=_search_catalogue(pipeline),
    )
    if pipeline.availability_context is None:
        return selection
    return replace(selection, feed_availability_context=pipeline.availability_context)


def resolve_card_eligible_provider_feed_product_by_id(
    provider_product_id: str,
    *,
    feed_config: ProviderFeedConfig | None = None,
) -> ProviderProduct | None:
    """Find one card-eligible feed product by id, for outbound redirect resolution.

    Card eligibility is re-checked here rather than trusted from the rendered page:
    a product that became out of stock, discontinued or verified unbuyable since
    render must not be redirected to. Returns None when the id is unknown or the
    product is no longer eligible.
    """
    wanted = str(provider_product_id or "").strip()
    if not wanted:
        return None
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        index = _PREPARED_STATE.get("by_id")
        if index is None:
            index = {str(product.provider_product_id or "").strip(): product for product in prepared.products}
            _PREPARED_STATE["by_id"] = index
        match = index.get(wanted)
        if match is None or evaluate_provider_product_eligibility(match).status != "eligible":
            return None
        if not evaluate_product_eligibility(match, feed_ctx=prepared.availability_context).card_eligible:
            return None
        return match
    config = feed_config or awin_feed_config_from_env()
    # Resolve straight off the parsed feed rather than the full pipeline: this runs
    # on every outbound click, and the pipeline's per-product eligibility sweep and
    # graph projection would blow the PROJECT_RULES section 9 300ms budget. The
    # availability context is still built over the whole feed, because feed-wide
    # signals decide whether availability counts as weak.
    parse_result = load_awin_provider_feed(config)
    if parse_result.status != "provider_feed_loaded":
        return None
    products = enrich_provider_products_with_cache(parse_result.products)
    if not products:
        return None
    match = None
    for product in products:
        if str(product.provider_product_id or "").strip() == wanted:
            match = product
            break
    if match is None:
        return None
    if evaluate_provider_product_eligibility(match).status != "eligible":
        return None
    feed_ctx = build_feed_availability_context(products)
    if not evaluate_product_eligibility(match, feed_ctx=feed_ctx).card_eligible:
        return None
    return match


def maker_named(query: str) -> tuple[str, ...]:
    """The words of a search that are the whole name of a maker of the catalogue, the longest name first; () when none are. The first name of
    several ("christian", "laura") is no maker's: "laura ashley" is not Laura Biagiotti."""
    reader = search_brands()
    tokens = tuple(normalize_understanding_text(query).split())
    for size in range(min(len(tokens), 3), 0, -1):
        for start in range(len(tokens) - size + 1):
            if reader.named_whole(tokens[start : start + size]):
                return tokens[start : start + size]
    return ()


def nearest_of_a_maker(query: str) -> tuple[str, tuple[str, ...], tuple[str, ...]] | None:
    """A search that names a maker of the catalogue with words its products do not all say, as the search of the most of them that some product
    says together, with the maker's words and those left out: "hankook kinergy 4s2" is "hankook kinergy" without "4s2", "dell xps" is "dell"
    without "xps". None when it names no maker, when nothing is left out, and where none of its other words is the maker's and they are a
    phrase, or common words as the maker's own name is ("apple tree"): those name another thing."""
    maker = maker_named(query)
    tokens = tuple(normalize_understanding_text(query).split())
    # "Best" and "new" tell no product, and neither does a digit alone, which is in every title.
    others = tuple(word for word in tokens if word not in maker and len(word) > 1 and not is_judgement_word(word))
    if not maker or not others:
        return None
    prepared = _active_prepared_catalogue()
    if prepared is not None:
        fields = _prepared_search_catalogue(prepared).new_fields
    else:
        pipeline = resolve_provider_feed_pipeline(awin_feed_config_from_env(), include_graph_projection=False)
        if pipeline.feed_status.status != "provider_feed_ready":
            return None
        fields = _search_catalogue(pipeline).new_fields
    kept = most_said_together(maker, others, fields)
    if kept is None:
        return None
    left = tuple(word for word in others if word not in kept)
    if not left:
        return None
    if not kept:
        # A model stands after its maker's name ("union jack" is no Jack's), and two words or more without a number that none of the maker's
        # products says are a phrase: "guess how much i love you".
        opens = tuple(word for word in tokens if not is_judgement_word(word) or word in maker)[: len(maker)] == maker
        a_phrase = len(left) > 1 and not any(sign.isdigit() for word in left for sign in word)
        if not opens or a_phrase or all(is_known_english_word(word) for word in (*maker, *left)):
            return None
    return " ".join(word for word in tokens if word in maker or word in kept), maker, left


def resolve_search_provider_feed_product_selection(
    *,
    query: str,
    feed_config: ProviderFeedConfig | None = None,
    max_products: int = 4,
    reading: ConceptReading | None = None,
    shown: int = 0,
    min_price: float | None = None,
    max_price: float | None = None,
    fitting_for: Callable[[str], Iterable[str] | None] | None = None,
    brand: BrandAnswer | None = None,
    brand_words: tuple[str, ...] = (),
) -> ProviderProductSelectionResult:
    """The products of one search (`select_provider_products_for_query`); `brand` and
    `brand_words`, the brand it names with a kind (owner, 2026-11-20: «Μόνο της Canon»)."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        selection = select_provider_products_for_query(
            query,
            prepared.products,
            max_products=max_products,
            reading=reading,
            feed_ctx=prepared.availability_context,
            shown=shown,
            min_price=min_price,
            max_price=max_price,
            catalogue=_prepared_search_catalogue(prepared),
            fitting_for=fitting_for,
            brand=brand,
            brand_words=brand_words,
        )
        return replace(selection, feed_availability_context=prepared.availability_context)
    config = feed_config or awin_feed_config_from_env()
    pipeline = resolve_provider_feed_pipeline(config, include_graph_projection=False)
    catalogue = None
    if pipeline.feed_status.status != "provider_feed_ready":
        products, availability_context = tuple(), None
    else:
        products = _feed_eligible_products(pipeline)
        availability_context = pipeline.availability_context
        purchasability_cache = resolve_purchasability_cache()
        if purchasability_cache is None:
            catalogue = _search_catalogue(pipeline)
        else:
            # A checked shop page can change whether a product may be shown between
            # two searches, so these products are judged on every search.
            products = enrich_provider_products_with_cache(products, purchasability_cache)
    selection = select_provider_products_for_query(
        query,
        products,
        max_products=max_products,
        reading=reading,
        feed_ctx=availability_context,
        shown=shown,
        min_price=min_price,
        max_price=max_price,
        catalogue=catalogue,
        fitting_for=fitting_for,
        brand=brand,
        brand_words=brand_words,
    )
    if availability_context is None:
        return selection
    return replace(selection, feed_availability_context=availability_context)


def resolve_search_provider_feed_recommendation_decision(
    *,
    query: str,
    selection: ProviderProductSelectionResult,
) -> ProviderFeedRecommendationDecision:
    if selection.price_first:
        return _price_first_recommendation_decision(selection)
    if selection.status == "insufficient_relevant_products":
        return ProviderFeedRecommendationDecision(
            decision_status="insufficient_selected_products",
            recommendation_reason_codes=("insufficient_selected_products",),
        )
    if selection.status != "selected" or len(selection.selected_products) != 4:
        return ProviderFeedRecommendationDecision(
            decision_status="no_selection",
            recommendation_reason_codes=("no_feed_selection",),
        )
    if selection.understood_concept:
        return decide_recommended_provider_product(
            selection.effective_query or query,
            selection.selected_products,
            required_tokens=selection.required_filter_terms,
            concept_verified=True,
            concept_id=selection.understood_concept,
            condition_requested=bool(selection.condition_request),
            feed_ctx=selection.feed_availability_context,
        )
    return decide_recommended_provider_product(
        query,
        selection.selected_products,
        required_tokens=selection.required_query_terms or None,
        condition_requested=bool(selection.condition_request),
        feed_ctx=selection.feed_availability_context,
    )


# Price first (owner, 2026-10-15 and 2026-10-16). The selection already chose the
# Recommended over the whole answer, by price; nothing here scores the products again.
# The old step re-read the search's words from each of four cards, found none carrying
# all of them for "3 seater sofa grey", and left a page of four right products empty.
_PRICE_FIRST_NO_RECOMMENDATION = {
    "no_product_code": "no_recommendation_without_product_code",
    "too_few_products": "no_recommendation_too_few_products",
    # A price chosen on the price bar (owner, 2026-11-12).
    "price_chosen": "no_recommendation_price_chosen",
    # A brand's products of several kinds (owner, 2026-11-20: «Χωρίς Recommended μέχρι να
    # διαλέξει είδος»).
    "several_kinds": "no_recommendation_several_kinds",
}


def _price_first_recommendation_decision(
    selection: ProviderProductSelectionResult,
) -> ProviderFeedRecommendationDecision:
    if selection.status == "insufficient_relevant_products":
        return ProviderFeedRecommendationDecision(
            decision_status="insufficient_selected_products",
            recommendation_reason_codes=("insufficient_selected_products",),
        )
    if selection.status != "selected" or not selection.selected_products:
        return ProviderFeedRecommendationDecision(
            decision_status="no_selection",
            recommendation_reason_codes=("no_feed_selection",),
        )
    if selection.recommended_product_id:
        return ProviderFeedRecommendationDecision(
            decision_status="recommended",
            recommended_product_id=selection.recommended_product_id,
            recommendation_reason_codes=("price_first_mid_priced",),
            # Not a confidence judgement: the Recommended follows a stated price rule.
            recommendation_confidence="not_applicable",
        )
    status = _PRICE_FIRST_NO_RECOMMENDATION.get(
        selection.recommendation_status, "no_recommendation_too_few_products"
    )
    return ProviderFeedRecommendationDecision(
        decision_status=status,
        recommendation_reason_codes=(status,),
        recommendation_confidence="not_applicable",
    )


def resolve_search_provider_feed_selection_with_recommendation(
    *,
    query: str,
    feed_config: ProviderFeedConfig | None = None,
    max_products: int = 4,
) -> tuple[ProviderProductSelectionResult, ProviderFeedRecommendationDecision]:
    selection = resolve_search_provider_feed_product_selection(
        query=query,
        feed_config=feed_config,
        max_products=max_products,
    )
    decision = resolve_search_provider_feed_recommendation_decision(
        query=query,
        selection=selection,
    )
    return selection, decision


def resolve_search_provider_feed_metadata(
    *,
    mega_category_id: str | None,
    manual_provider_connected: bool,
    feed_config: ProviderFeedConfig | None = None,
    allow_without_mega_category: bool = False,
) -> SearchProviderFeedMetadata | None:
    if manual_provider_connected:
        return None

    if not _normalized_mega_category_id(mega_category_id) and not allow_without_mega_category:
        return None
    feed_status = resolve_provider_feed_status(feed_config)
    return SearchProviderFeedMetadata(
        provider_feed_status=feed_status.status,
        provider_feed_reason_codes=feed_status.reason_codes,
        provider_feed_eligible_count=feed_status.eligible_count,
    )


def _normalized_mega_category_id(value: str | None) -> str:
    return " ".join(str(value or "").split()).strip()


def resolve_provider_feed_status(feed_config: ProviderFeedConfig | None = None) -> ProviderFeedStatus:
    """The status of the feed this server answers from: the prepared feed when there is
    a fresh one, else the configured feed as loaded."""
    prepared = _active_prepared_catalogue() if feed_config is None else None
    if prepared is not None:
        return prepared.feed_status
    config = feed_config or awin_feed_config_from_env()
    # Only feed_status is read, so skip the graph projection.
    return resolve_provider_feed_pipeline(config, include_graph_projection=False).feed_status
