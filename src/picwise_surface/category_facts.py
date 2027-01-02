"""What a category's page says of tonight's products (`category_pages`): counted from its own
search's answer, the whole of it, never written by hand and never by an AI.

The strategy of 2026-11-27, agreed with the owner: what a page gives that no shop's page has is
our own figures, not texts. Of the products its search holds tonight, each at its shop's own
price: how many and of how many shops; the lowest, the middle and the highest price, and the
prices half of them lie between; how many fall in each range of prices; how many each shop
has and from what price; how many came down or went up in the last 30 nights, by the rule of the
cards' own price notes (`price_history`), and the largest falls; and the products themselves,
cheapest first, for the page's list.

The first four, with the Recommended, are the search's own first page, so that a page and a search
never disagree; only jokes in coarse words, which the search finds, no page names (`plain_words`). An answer that left out a word of the page's search ("brass" of "brass wall
light") is not the page's: it counts none.

Worked out once for each catalogue in each worker: by the thread that works the home page's facts
out (`home_store_facts.keep_home_facts_current`), after them, or by the first request for a page
the thread has not reached. The search is the site's, with no AI layer and nothing written to the
searches' log.
"""
from __future__ import annotations

import logging
import math
import re
import statistics
import threading
import time
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any, Callable, Iterable

from picwise_providers.brand_list import brand_key, is_placeholder, mend_letters, shown_name
from picwise_providers.decision_labels import parse_price_amount
from picwise_providers.price_history import DOWN, SAME, UP, WINDOW_NIGHTS, notes_for_catalogue
from picwise_providers.state import loaded_prepared_at
from picwise_search import resolve_live_search
from picwise_search.plain_words import for_a_page

from .category_pages import CategoryPage, note_count, open_pages, page_path, path_to
from .home_store_facts import answers_its_kind
from .reference import (
    _display_price,
    _feed_product_dict_complete,
    _provider_feed_product_blocks_ui,
    _title_without_size,
    provider_feed_cards_will_render,
)
from .shop_names import company_of, shop_display_name
from .title_facts import Group, facts_of_title, groups_by_fact
from .tyre_marks import Mark, marks_of

logger = logging.getLogger(__name__)

# Every product of an answer: more than any kind holds.
_WHOLE_ANSWER = 1_000_000
# How many products a page's list holds, cheapest first, and how many its largest falls name.
LISTED = 240
FALLS = 4
# The edges a range of prices may have, as a shopper reads them.
_EDGES = (
    5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250, 300, 400, 500, 600, 750, 1000, 1250, 1500, 2000,
    2500, 3000, 4000, 5000, 7500, 10000, 15000, 20000, 30000, 50000,
)
# Fewer products than this say nothing of what the kind costs.
MIN_FOR_PRICES = 8
# What a kind costs by its makers: when most of a page's products say theirs, for the makers with products enough to
# have a middle price, and only when there are three such to tell apart.
_SAY_THEIR_MAKER = 0.6
_OF_A_MAKER = 4
_MAKERS_LEAST = 3
MAKERS_SHOWN = 8
# A shop with this many products on a page, all of one maker nobody else there has, writes its own label for one.
_OWN_LABEL = 8
# The departments whose shops give a range's name for a maker ("Denver", "Nebraska"): theirs is not told.
_NO_MAKERS_IN = frozenset({"furniture"})
# Makers as they write themselves, where the shops' lists do not.
_SPELT = {
    "asrock": "ASRock", "asus": "ASUS", "benq": "BenQ", "bfgoodrich": "BFGoodrich", "bhs": "BHS", "dell": "Dell",
    "draytek": "DrayTek", "eero": "eero", "groove": "groov-e", "mikrotik": "MikroTik", "nvidia": "NVIDIA", "poly": "Poly",
    "sandisk": "SanDisk", "toa": "TOA", "tplink": "TP-Link", "viewsonic": "ViewSonic", "watchguard": "WatchGuard",
    # Tools, as Tooled Up's and My Tool Shed's lists write them, and golf, as Discount Golf Store's do ("Callaway Golf").
    "dewalt": "DeWalt", "expertbyfacom": "Expert by Facom",
    "bensayersgolf": "Ben Sayers", "bridgestonegolf": "Bridgestone", "callawaygolf": "Callaway", "clevelandgolf": "Cleveland",
    "clicgeargolf": "Clicgear", "cobragolf": "Cobra", "footjoygolf": "FootJoy", "mizunogolf": "Mizuno", "motocaddygolf": "Motocaddy",
    "odysseygolf": "Odyssey", "pinggolf": "PING", "powakaddygolf": "PowaKaddy", "pumagolf": "Puma", "srixongolf": "Srixon",
    "taylormadegolf": "TaylorMade", "titleistgolf": "Titleist", "wilsongolf": "Wilson", "yonexgolf": "Yonex",
}
# What a shop writes in the maker's place for want of one: InStock UK, on 1,486 scents of many makers.
_NO_MAKER = frozenset({"perfumeshops"})
# Written in capitals by their own makers too.
_IN_CAPITALS = frozenset({"adata", "ledvance", "logix"})


@dataclass(frozen=True)
class Listed:
    """A product of the page's list, as its shop lists it. `fall_pence` and `since`: how much less
    it costs than the price its shop had kept before, and from when; 0 for none."""

    product_id: str
    title: str
    price: str
    amount: float
    shop: str
    image: str
    fall_pence: int = 0
    since: date | None = None
    currency: str = "GBP"
    # What tells it from the next one, from its shop's title ("150 x 200 cm", "Firm"; `title_facts`).
    facts: tuple[str, ...] = ()


@dataclass(frozen=True)
class ShopLine:
    name: str
    count: int
    low: str


@dataclass(frozen=True)
class PriceRange:
    """How many products cost `low` or more and less than `high`; None at an open end."""

    low: int | None
    high: int | None
    count: int


@dataclass(frozen=True)
class CategoryFacts:
    slug: str
    prepared_at: datetime | None
    count: int = 0
    # The search's answer as its first page shows it, trimmed to it.
    first: Any = None
    shops: tuple[ShopLine, ...] = ()
    low: str = ""
    high: str = ""
    middle: float = 0.0
    lower: float = 0.0
    upper: float = 0.0
    ranges: tuple[PriceRange, ...] = ()
    down: int = 0
    up: int = 0
    noted: int = 0
    # Of its products, those whose price is known on the first of the last 30 nights too: how many, what they cost together then and now, in pence,
    # and how many of them have cost the same on all of them.
    stood: int = 0
    stood_then: int = 0
    stood_now: int = 0
    kept: int = 0
    falls: tuple[Listed, ...] = ()
    listed: tuple[Listed, ...] = ()
    # What the page's products cost by the fact its kind is chosen by ("memory": 8GB, 16GB, 32GB).
    grouped_by: str = ""
    groups: tuple[Group, ...] = ()
    # What they cost by their maker, the most products first.
    makers: tuple[Group, ...] = ()
    # Of a page of tyres, what the loads and the speeds its own tyres carry mean (`tyre_marks`).
    loads: tuple[Mark, ...] = ()
    speeds: tuple[Mark, ...] = ()
    # The mark most of them carry whole ("91V").
    mark: str = ""
    # The one company all the page's shops belong to, when it is one ("Delticom").
    company: str = ""
    # The companies with two or more of the page's shops, each with those shops' names.
    owned: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # Whether the night's price notes were there when this was worked out.
    with_notes: bool = False
    # The last night one of its products came or changed its price, as far as the memory of prices knows.
    changed: date | None = None

    @property
    def sellers(self) -> int:
        """How many companies the page's shops are: two shops of one company are one to compare with."""
        return len(self.shops) - sum(len(names) - 1 for _company, names in self.owned)


def price_ranges(prices: list[float]) -> tuple[PriceRange, ...]:
    """`prices` (cheapest first) in up to five ranges with round edges, each holding some: the
    edges nearest to where a fifth, two, three and four fifths of the prices lie."""
    if len(prices) < MIN_FOR_PRICES or prices[-1] <= prices[0]:
        return ()
    edges: list[int] = []
    for share in (0.2, 0.4, 0.6, 0.8):
        target = max(prices[int(share * (len(prices) - 1))], 0.01)
        edge = min(_EDGES, key=lambda value: abs(math.log(value / target)))
        if prices[0] < edge <= prices[-1] and edge not in edges:
            edges.append(edge)
    if not edges:
        return ()
    edges.sort()
    found = []
    for low, high in zip([None, *edges], [*edges, None]):
        count = sum(1 for price in prices if (low is None or price >= low) and (high is None or price < high))
        if count:
            found.append(PriceRange(low, high, count))
    return tuple(found) if len(found) > 1 else ()


def maker_name(written: str) -> str:
    """A maker's name for a table of them: its own spelling where the shops' lists have another, no strapline after a
    bar, and a name a shop shouts ("HANKOOK") with its first letter alone in capitals."""
    name = shown_name(written.partition("|")[0].strip() or written)
    key = brand_key(name)
    if key in _SPELT:
        return _SPELT[key]
    if key in _IN_CAPITALS or not name.isupper():
        return name
    return " ".join(word.capitalize() if len(re.sub(r"[^A-Z]", "", word)) > 4 else word for word in name.split())


def makers_of(rows: Iterable[tuple[str, str, float]]) -> tuple[Group, ...]:
    """(brand, shop, price) rows of a page by their maker, each written as most of its products write it, the most
    products first; () when too few say their maker or there is nothing to tell apart. A shop that gives its own
    name for a maker, or one label for all it sells, says none."""
    rows = [(brand_key(mend_letters(" ".join(str(brand or "").split()))), brand, shop, price) for brand, shop, price in rows]
    by_shop: dict[str, Counter] = {}
    shops_of: dict[str, set[str]] = {}
    for key, _brand, shop, _price in rows:
        by_shop.setdefault(shop, Counter())[key] += 1
        shops_of.setdefault(key, set()).add(shop)
    own = {
        key for shop, keys in by_shop.items() if len(keys) == 1 and keys.total() >= _OWN_LABEL
        for key in keys if shops_of[key] == {shop}
    }
    held: dict[str, list[float]] = {}
    forms: dict[str, Counter] = {}
    said = 0
    for key, brand, shop, price in rows:
        if is_placeholder(key) or key in _NO_MAKER or key == brand_key(shop) or key in own:
            continue
        said += 1
        held.setdefault(key, []).append(price)
        forms.setdefault(key, Counter())[maker_name(mend_letters(" ".join(str(brand).split())))] += 1
    if said < _SAY_THEIR_MAKER * len(rows):
        return ()
    found = [
        Group(min(forms[key].items(), key=lambda item: (-item[1], item[0]))[0], len(prices), min(prices), statistics.median(prices))
        for key, prices in held.items()
        if len(prices) >= _OF_A_MAKER
    ]
    if len(found) < _MAKERS_LEAST:
        return ()
    found.sort(key=lambda group: (-group.count, group.name.casefold()))
    return tuple(found[:MAKERS_SHOWN])


def _first_page(answer: Any) -> Any:
    """The answer as its first page shows it, and only what that page's cards read."""
    first = tuple(answer.provider_feed_selected_products)
    ids = {str(product.get("provider_product_id") or "").strip() for product in first}
    return replace(
        answer,
        provider_feed_more_products=(),
        provider_feed_price_ranks=tuple(row for row in answer.provider_feed_price_ranks if row[0] in ids),
        provider_feed_shop_counts=tuple(row for row in answer.provider_feed_shop_counts if row[0] in ids),
        provider_feed_variant_lists=tuple(row for row in answer.provider_feed_variant_lists if row[0] in ids),
        provider_feed_variant_marks=(),
        provider_feed_offers=tuple(row for row in answer.provider_feed_offers if row[0] in ids),
    )


def _answers_the_page(answer: Any) -> bool:
    """Whether the answer is the page's own products: cards to show, and every word of the page's
    search carried by all of them."""
    return bool(
        answer is not None
        and getattr(answer, "provider_feed_price_first", False)
        and provider_feed_cards_will_render(answer)
        and answers_its_kind(answer)
        and not tuple(getattr(answer, "provider_feed_partially_matched_terms", ()) or ())
    )


def _owned(shops: Iterable[ShopLine]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The companies with two or more of these shops, each with their names, the most shops first."""
    held: dict[str, list[str]] = {}
    for shop in shops:
        company = company_of(shop.name)
        if company:
            held.setdefault(company, []).append(shop.name)
    return tuple(sorted(((name, tuple(names)) for name, names in held.items() if len(names) > 1), key=lambda pair: -len(pair[1])))


def _then_and_now(note: Any, currency: str, amount: float) -> list[tuple[int, int]]:
    """What a product cost on the first of the last 30 nights and what it costs tonight, in pence, of its price history; nothing for one that was
    not listed then, or whose price of then its history does not keep (a change under the cards' £1 or 1%)."""
    if not note.runs or (currency or "GBP") != "GBP" or note.runs[0].start > note.night - timedelta(days=WINDOW_NIGHTS - 1):
        return []
    if note.kind == SAME:
        # The same price all along: its card's own.
        return [(round(100 * amount),) * 2]
    return [(note.runs[0].pence, note.runs[-1].pence)] if note.runs[0].pence > 0 else []


def work_out_page(
    page: CategoryPage,
    *,
    search: Callable[..., Any] = resolve_live_search,
    prepared_at: datetime | None = None,
    notes: Any = None,
) -> CategoryFacts:
    """A page's facts, by its search. `search` and `notes` are the site's own unless a test gives
    its own."""
    none = CategoryFacts(slug=page.slug, prepared_at=prepared_at, with_notes=notes is not None)
    if not page.query:
        return none
    with for_a_page():
        answer = search(page.query, shown=_WHOLE_ANSWER)
    if not _answers_the_page(answer):
        return none
    variants = dict(getattr(answer, "provider_feed_variant_lists", ()) or ())
    kind = str(getattr(answer, "understood_concept_id", "") or "")
    said: list[tuple[str, float]] = []
    made: list[tuple[str, str, float]] = []
    rows: list[Listed] = []
    down = up = noted = kept = 0
    stood: list[tuple[int, int]] = []
    changed: date | None = None
    for product in tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ()):
        if not _feed_product_dict_complete(product) or _provider_feed_product_blocks_ui(product):
            continue
        amount = parse_price_amount(str(product.get("price_text") or ""))
        if not amount or amount <= 0:
            continue
        product_id = str(product.get("provider_product_id") or "").strip()
        currency = str(product.get("currency") or "")
        note = notes.note(product.get("merchant_name"), product_id, currency=currency) if notes is not None else None
        fall, since = 0, None
        if note is not None:
            noted += 1
            down += note.kind == DOWN
            up += note.kind == UP
            if note.kind == DOWN:
                fall, since = int(note.change_pence), note.since
            both = _then_and_now(note, currency, amount)
            stood += both
            kept += bool(both) and note.kind == SAME
            if note.runs:
                # The night its price of today began: the night it came, for a product new to the shop's list.
                changed = max(changed or note.runs[-1].start, note.runs[-1].start)
        title = str(product.get("title") or "").strip()
        said.append((title, float(amount)))
        made.append((str(product.get("brand") or ""), str(product.get("merchant_name") or ""), float(amount)))
        rows.append(
            Listed(
                product_id=product_id,
                title=_title_without_size(title, variants.get(product_id)),
                facts=facts_of_title(title, kind),
                price=_display_price(product),
                amount=float(amount),
                shop=shop_display_name(str(product.get("merchant_name") or "")),
                image=str(product.get("image_url") or "").strip(),
                fall_pence=fall,
                since=since,
                currency=currency or "GBP",
            )
        )
    if not rows:
        return none
    # Cheapest first, equal prices in the search's own order; the Recommended in its place.
    rows.sort(key=lambda row: row.amount)
    prices = [row.amount for row in rows]
    by_shop: dict[str, list[Listed]] = {}
    for row in rows:
        if row.shop:
            by_shop.setdefault(row.shop, []).append(row)
    shops = tuple(
        ShopLine(name, len(items), items[0].price)
        for name, items in sorted(by_shop.items(), key=lambda pair: (-len(pair[1]), pair[0].casefold()))
    )
    lower, middle, upper = prices[0], statistics.median(prices), prices[-1]
    if len(prices) >= MIN_FOR_PRICES:
        lower, _median, upper = statistics.quantiles(prices, n=4, method="inclusive")
    falls = sorted(
        (row for row in rows if row.fall_pence > 0),
        key=lambda row: (-row.fall_pence / (row.fall_pence + 100 * row.amount), row.amount),
    )
    grouped_by, groups = groups_by_fact(said, kind)
    loads, speeds, mark = marks_of(title for title, _price in said) if kind in {"tyres", "motorcycle_tyres", "quad_tyres"} else ((), (), "")
    owned = _owned(shops)
    return CategoryFacts(
        slug=page.slug,
        prepared_at=prepared_at,
        grouped_by=grouped_by,
        groups=groups,
        makers=makers_of(made) if path_to(page)[0].department not in _NO_MAKERS_IN else (),
        loads=loads,
        speeds=speeds,
        mark=mark,
        company=owned[0][0] if owned and len(owned[0][1]) == len(shops) else "",
        owned=owned,
        count=max(int(getattr(answer, "provider_feed_total_count", 0) or 0), len(rows)),
        first=_first_page(answer),
        shops=shops,
        low=rows[0].price,
        high=rows[-1].price,
        middle=middle,
        lower=lower,
        upper=upper,
        ranges=price_ranges(prices),
        down=down,
        up=up,
        noted=noted,
        stood=len(stood),
        stood_then=sum(then for then, _now in stood),
        stood_now=sum(now for _then, now in stood),
        kept=kept,
        falls=tuple(falls[:FALLS]),
        listed=tuple(rows[:LISTED]),
        with_notes=notes is not None,
        changed=changed,
    )


# ---- what this process knows, for the catalogue it answers from ----
_FACTS: dict[str, CategoryFacts] = {}
_LOCK = threading.Lock()


def _notes(when: datetime | None) -> Any:
    try:
        return notes_for_catalogue(when)
    except Exception:  # a page without its prices' history is still the page
        logger.exception("a category's page could not read the price notes")
        return None


def _keep(facts: CategoryFacts) -> CategoryFacts:
    with _LOCK:
        if facts.prepared_at is not None and facts.prepared_at == loaded_prepared_at():
            for slug in [slug for slug, held in _FACTS.items() if held.prepared_at != facts.prepared_at]:
                del _FACTS[slug]
            _FACTS[facts.slug] = facts
        note_count(facts.slug, facts.count, facts.prepared_at)
    return facts


def known_facts(slug: str) -> CategoryFacts | None:
    """A page's facts of the catalogue this process answers from now, if worked out."""
    held = _FACTS.get(slug)
    return held if held is not None and held.prepared_at == loaded_prepared_at() else None


def last_changed() -> dict[str, date]:
    """By address, the last night the products of each page worked out so far changed: what the sitemap says as `lastmod`
    (the spec, section 2: only where it is known)."""
    found = ((page, known_facts(page.slug)) for page in open_pages())
    return {page_path(page): facts.changed for page, facts in found if facts is not None and facts.changed is not None}


def facts_of(page: CategoryPage) -> CategoryFacts:
    """A page's facts, worked out now unless they already are; again once the night's price notes
    are there, when they were not the first time."""
    when = loaded_prepared_at()
    held = known_facts(page.slug)
    notes = _notes(when)
    if held is not None and when is not None and (held.with_notes or notes is None):
        return held
    return _keep(work_out_page(page, prepared_at=when, notes=notes))


def refresh_category_facts(pages: Iterable[CategoryPage] | None = None, *, pause: float = 0.02) -> int:
    """Work out every open page's facts for the catalogue loaded now, a breath between two so that a
    visitor's request is never kept waiting; how many were worked out. Stops when the catalogue
    changes meanwhile: the next look starts again with the new one."""
    when = loaded_prepared_at()
    if when is None:
        return 0
    worked = 0
    for page in open_pages() if pages is None else tuple(pages):
        if loaded_prepared_at() != when:
            break
        held = known_facts(page.slug)
        if held is not None and (held.with_notes or _notes(when) is None):
            continue
        try:
            facts_of(page)
            worked += 1
        except Exception:  # one page that fails is worked out when it is asked for
            logger.exception("the facts of the page %r could not be worked out", page.slug)
        time.sleep(pause)
    return worked


def set_facts_for_tests(facts: Iterable[CategoryFacts] | None) -> None:
    with _LOCK:
        _FACTS.clear()
        for item in facts or ():
            _FACTS[item.slug] = item


def shops_counted(rows: Iterable[Listed]) -> Counter[str]:
    """How many of these products each shop has (the looks before a release)."""
    return Counter(row.shop for row in rows)
