"""The price check: what the prices of UK shops did in the last 30 nights, at `/uk-price-check` (28 December 2026).

PicWise reads some 72,000 prices every night and keeps the last 30 of each (`price_history`), which no one else publishes:
how many came down and how many went up, by department; how many of the falls only bring back a price the product already
had in the same 30 nights; the largest real ones tonight. It is the page the posts of the price check lead to, for a
shopper before a sale and for whoever writes of one.

Every figure is counted by code from the catalogue this process answers from and its price notes, by the cards' own rule:
tonight's price against the last one its shop kept for 7 nights or more, £1 and 1% at least. The falls it names are the
categories' own (`category_facts`), so each is a product the site shows, one of its sizes. It is worked out once for each
catalogue, in the background after the pages' facts, and the page says the day. Fewer than `_ENOUGH` changes and there is
no page: figures of a few nights say nothing.
"""
from __future__ import annotations

import csv
import io
import json
import statistics
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

from picwise_providers.normalization import extract_merchant_name
from picwise_providers.price_history import DOWN, UP, PriceNote, notes_for_catalogue

from . import home_store as hs
from .category_facts import Listed, known_facts
from .category_pages import CategoryPage, department_href_of, open_pages, page_path, path_to
from .photo_sizes import at_width
from .seo import LARGE_PICTURE_META, PRICE_CHECK_FILE_PATH, PRICE_CHECK_PATH, SITE_NAME, canonical_url, declares_to_google, icon_links_html, indexable_head_html
from .shop_names import shop_display_name

_ENOUGH = 200
# A department stands in the table with so many products followed; a typical change is told of so many changes.
_OF_A_DEPARTMENT, _TYPICAL = 200, 10
_FALLS, _OF_A_SHOP, _OF_A_KIND = 24, 3, 2
_LEAST_POUNDS, _LEAST_PERCENT = 10.0, 5.0
# Shops named for the falls when so few made so large a part of them.
_FEW_SHOPS, _LARGE_PART = 3, 0.4
# A fall this large is as likely a shop's mistake as its sale: not named until its shop keeps it.
_TOO_GOOD = 70.0
_DEPARTMENTS = Path(__file__).resolve().parents[2] / "data" / "home_departments.json"
_NAMES = Path(__file__).resolve().parents[2] / "data" / "home_store.json"
# Black Friday's figures, counted once from the memory of prices and kept: the file says how; and the January sales' against
# them, counted again as January goes on.
_BLACK_FRIDAY = Path(__file__).resolve().parents[2] / "data" / "black_friday_2026.json"
_JANUARY = Path(__file__).resolve().parents[2] / "data" / "january_sales_2027.json"
# The higher prices the shops' pages cross out, against what the products cost on our nights: counted once too, and the page tells it only
# while the file is there.
_WAS = Path(__file__).resolve().parents[2] / "data" / "was_prices_2027.json"
_GUIDANCE = "https://www.businesscompanion.info/sites/default/files/Guidance-for-Traders-on-Pricing-Practices-Apr-2026.pdf"
# The sales are told as today's for so many nights after they were counted last, then as what they were.
_JANUARY_NIGHTS = 21


@dataclass(frozen=True)
class Movement:
    """What the prices of one department did. `fall` and `rise`: the middle change in percent, None of too few."""

    name: str
    products: int
    down: int
    up: int
    fall: float | None = None
    rise: float | None = None
    href: str = ""


@dataclass(frozen=True)
class Fall:
    """A product that costs less, and the category's page it was found on."""

    item: Listed
    percent: float
    page: CategoryPage | None = None


@dataclass(frozen=True)
class PriceCheck:
    prepared_at: datetime
    night: date
    products: int
    shops: int
    down: int
    up: int
    # Falls that only bring back a price the product had earlier in the same 30 nights.
    back: int
    departments: tuple[Movement, ...] = ()
    falls: tuple[Fall, ...] = ()
    # The shops most of the falls are of, with how many, when a few made a large part; and what part a few made of the rises.
    down_shops: tuple[tuple[str, int], ...] = ()
    up_part: float = 0.0


def _departments() -> tuple[dict[str, str], dict[str, str]]:
    """Each kind's department, and each department's name, as the home page has them."""
    kinds = json.loads(_DEPARTMENTS.read_text(encoding="utf-8"))["kinds"]
    names = json.loads(_NAMES.read_text(encoding="utf-8"))["departments"]
    return (
        {str(kind["kind"]): slug for slug, listed in kinds.items() for kind in listed},
        {str(item["slug"]): str(item["name"]) for item in names},
    )


def _pounds(pence: int) -> str:
    return f"£{pence / 100:,.2f}"


def _percent(note: PriceNote) -> float:
    now = note.runs[-1].pence
    before = now + note.change_pence if note.kind == DOWN else now - note.change_pence
    return 100 * note.change_pence / before if before > 0 else 0.0


def _brings_back(note: PriceNote) -> bool:
    """Whether a fallen price is one the product already had, or less, before it rose."""
    now = note.runs[-1].pence
    return any(run.pence <= now for run in note.runs[:-1])


def _of_a_few(shops: Mapping[str, int], whole: int) -> tuple[tuple[tuple[str, int], ...], float]:
    """The `_FEW_SHOPS` shops with the most changes, and their part of them all."""
    first = tuple(sorted(shops.items(), key=lambda pair: (-pair[1], pair[0].casefold()))[:_FEW_SHOPS])
    return first, (sum(count for _shop, count in first) / whole if whole else 0.0)


def _chosen(found: Iterable[tuple[CategoryPage, Listed]], brought_back: frozenset[str]) -> tuple[Fall, ...]:
    """The largest falls of the categories' own: a few of a shop and of a kind, none that only brings a price back."""
    rows = sorted(
        ((100 * item.fall_pence / (item.fall_pence + 100 * item.amount), page, item) for page, item in found if item.fall_pence > 0),
        key=lambda row: (-row[0], row[2].amount, row[2].product_id),
    )
    of_shop: dict[str, int] = {}
    of_kind: dict[str, int] = {}
    seen: set[str] = set()
    falls: list[Fall] = []
    for percent, page, item in rows:
        kind = path_to(page)[:2][-1]
        if (
            item.product_id in seen
            or item.product_id in brought_back
            or item.currency != "GBP"
            or item.amount < _LEAST_POUNDS
            or not _LEAST_PERCENT <= percent <= _TOO_GOOD
            or of_shop.get(item.shop, 0) >= _OF_A_SHOP
            or of_kind.get(kind.slug, 0) >= _OF_A_KIND
        ):
            continue
        seen.add(item.product_id)
        of_shop[item.shop], of_kind[kind.slug] = of_shop.get(item.shop, 0) + 1, of_kind.get(kind.slug, 0) + 1
        falls.append(Fall(item, percent, kind))
        if len(falls) == _FALLS:
            break
    return tuple(falls)


def work_out(
    products: Iterable[tuple[Any, frozenset[str]]],
    notes: Any,
    *,
    prepared_at: datetime,
    found: Iterable[tuple[CategoryPage, Listed]] = (),
) -> PriceCheck | None:
    """The night's price check of `products`, each with its kinds, and of the falls `found` on the categories' pages; None when
    too few prices moved."""
    department_of, names = _departments()
    counted: dict[str, list[int]] = {}
    changes: dict[tuple[str, str], list[float]] = {}
    shops: set[str] = set()
    by_shop: dict[str, dict[str, int]] = {DOWN: {}, UP: {}}
    brought_back: set[str] = set()
    followed = down = up = back = 0
    for product, kinds in products:
        shop = str(extract_merchant_name(product.raw) or "").strip()
        note = notes.note(shop, product.provider_product_id, currency=str(product.currency or ""))
        if note is None or str(product.currency or "GBP") != "GBP":
            continue
        followed += 1
        shops.add(shop)
        department = department_of.get(min((kind for kind in kinds if kind in department_of), default=""), "")
        line = counted.setdefault(department, [0, 0, 0])
        line[0] += 1
        if note.kind not in (DOWN, UP) or not note.runs:
            continue
        changes.setdefault((department, note.kind), []).append(_percent(note))
        name = shop_display_name(shop)
        by_shop[note.kind][name] = by_shop[note.kind].get(name, 0) + 1
        if note.kind == UP:
            up += 1
            line[2] += 1
            continue
        down += 1
        line[1] += 1
        if _brings_back(note):
            back += 1
            brought_back.add(str(product.provider_product_id))
    if down + up < _ENOUGH:
        return None

    def typical(department: str, way: str) -> float | None:
        moved = changes.get((department, way), [])
        return statistics.median(moved) if len(moved) >= _TYPICAL else None

    departments = tuple(
        Movement(names[slug], *line, typical(slug, DOWN), typical(slug, UP), department_href_of(slug) or "")
        for slug, line in sorted(counted.items(), key=lambda item: -item[1][0])
        if slug in names and line[0] >= _OF_A_DEPARTMENT
    )
    first, part = _of_a_few(by_shop[DOWN], down)
    return PriceCheck(
        prepared_at=prepared_at, night=notes.night, products=followed, shops=len(shops), down=down, up=up, back=back,
        departments=departments, falls=_chosen(found, frozenset(brought_back)),
        down_shops=first if part >= _LARGE_PART else (), up_part=_of_a_few(by_shop[UP], up)[1],
    )


# ---- tonight's, kept for the catalogue this process answers from ----
_KEPT: dict[str, Any] = {"when": None, "pages": 0, "check": None}


def _found() -> tuple[tuple[CategoryPage, Listed], ...]:
    """The falls of the categories' pages worked out so far, each with its page."""
    return tuple((page, item) for page in open_pages() if (facts := known_facts(page.slug)) is not None for item in facts.falls)


def refresh_price_check() -> None:
    """Work out the price check of the loaded catalogue, unless it is there; run after the pages' facts, and again when a
    visitor asked for it before they were all worked out."""
    from picwise_providers.product_photos import gone_photos, photo_is_gone
    from picwise_providers.state import _PREPARED_STATE, _is_fresh

    prepared = _PREPARED_STATE.get("prepared")
    if prepared is None or not _is_fresh(prepared):
        return
    found = _found()
    if _KEPT["when"] == prepared.prepared_at and _KEPT["pages"] >= len(found):
        return
    notes = notes_for_catalogue(prepared.prepared_at)
    if notes is None:
        # The night's notes come after its catalogue: the next look finds them.
        return
    gone = gone_photos()
    shown = (
        (product, kinds)
        for product, kinds, used in zip(prepared.products, prepared.kinds, prepared.non_new)
        if not used and not photo_is_gone(product, gone)
    )
    _KEPT.update(when=prepared.prepared_at, pages=len(found), check=work_out(shown, notes, prepared_at=prepared.prepared_at, found=found))


def current_price_check() -> PriceCheck | None:
    """Tonight's, or None while it is not worked out: what the footer and the sitemap ask before they name it."""
    from picwise_providers.state import loaded_prepared_at

    return _KEPT["check"] if _KEPT["when"] is not None and _KEPT["when"] == loaded_prepared_at() else None


def price_check_now() -> PriceCheck | None:
    """Tonight's for a visitor who asks before the background has worked it out: a second, once."""
    if current_price_check() is None:
        refresh_price_check()
    return current_price_check()


# A search for a sale and nothing else: the words found a shop's sofas named "BF Sale" (27 December 2026), and what fell
# is counted here. "Sale sofas" is a search for sofas.
_A_SALE = frozenset(
    f"{when}{what}"
    for when in ("", "january ", "new year ", "new years ", "boxing day ", "winter ", "christmas ", "black friday ", "today's ", "todays ", "best ")
    for what in ("sale", "sales", "deal", "deals", "offers", "discounts", "bargains")
) | {"clearance", "clearance sale", "special offers", "price drops", "price drop", "reduced", "reductions", "black friday", "boxing day", "cyber monday",
     "january sales uk", "uk sales", "uk deals", "on sale", "on offer"}


def asks_for_a_sale(query: str) -> bool:
    return " ".join(str(query or "").lower().replace("\u2019", "'").split()) in _A_SALE


# ---- the page ----
_TITLE = "UK price check: what shops\u2019 prices did in 30 nights"
_NIGHTS_NAME = "UK price check: the last 30 nights"
_JANUARY_QUESTION = "Are the January sales cheaper than Black Friday?"
_JANUARY_TITLE = f"{_JANUARY_QUESTION} UK price check"


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "0%"


def _bars_html(check: PriceCheck) -> str:
    most = max(check.down, check.up, 1)
    rows = "".join(
        f'<div class="pw-pc-bar"><b>{count:,}</b> <span>{words}</span>'
        f'<i class="pw-pc-{way}" style="width:{100 * count / most:.1f}%"></i></div>'
        for way, count, words in sorted((("down", check.down, "came down"), ("up", check.up, "went up")), key=lambda row: -row[1])
    )
    return f'<div class="pw-pc-bars">{rows}</div>'


def _few_shops_html(check: PriceCheck) -> str:
    """How much of the night a few shops made: a sale of one shop moves a whole department's figures."""
    if not check.down_shops:
        return ""
    named = [f"{shop} ({count:,})" for shop, count in check.down_shops]
    words = named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"
    part = sum(count for _shop, count in check.down_shops) / check.down
    more = f" Three shops made {check.up_part:.0%} of the rises too." if check.up_part >= _LARGE_PART else ""
    return (
        f'<p class="pw-gp-small">A few shops move these figures: {part:.0%} of the falls are at {escape(words)}.{more} '
        "Most prices did not move at all.</p>"
    )


@lru_cache(maxsize=1)
def _black_friday() -> Mapping[str, Any] | None:
    try:
        return json.loads(_BLACK_FRIDAY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=1)
def _january_sales() -> Mapping[str, Any] | None:
    try:
        return json.loads(_JANUARY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=1)
def _was_prices() -> Mapping[str, Any] | None:
    try:
        return json.loads(_WAS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _day(name: str, held: Mapping[str, Any]) -> str:
    told = date.fromisoformat(str(held[name]))
    return f"{told.day} {told:%B}"


def _split_html(whole: int, cheaper: int, dearer: int) -> str:
    """A whole in three parts: what cost less, the same and more."""
    parts = (("down", cheaper, "cost less"), ("same", whole - cheaper - dearer, "the same"), ("up", dearer, "cost more"))
    bar = "".join(f'<i class="pw-pc-{way}" style="flex:{count} 1 0"></i>' for way, count, _words in parts)
    said = "".join(f'<li><i class="pw-pc-{way}"></i>{_share(count, whole)} {words}</li>' for way, count, words in parts)
    return f'<div class="pw-pc-split" aria-hidden="true">{bar}</div><ul class="pw-pc-key">{said}</ul>'


def _of_one_shop(figures: Mapping[str, Any], name: str) -> str:
    """One shop's sale, or its new price list, is not what the market did: said when it made over half of a count."""
    many = int(figures.get(f"{name}_first_shop") or 0)
    return f", {many:,} of those {int(figures[name]):,} at one shop" if 2 * many > int(figures[name]) else ""


def _sales_are_on(figures: Mapping[str, Any] | None, night: date) -> bool:
    return bool(figures and figures.get("products")) and (night - date.fromisoformat(str(figures["now"]))).days <= _JANUARY_NIGHTS


def _january_answer_html(figures: Mapping[str, Any], cls: str = "") -> str:
    """The answer to January's question in one paragraph, and its three parts drawn."""
    whole, cheaper, dearer = int(figures["products"]), int(figures["cheaper"]), int(figures["dearer"])
    lead = "For most things, no." if whole - cheaper - dearer > whole / 2 else "For some things."
    return (
        f"<p{cls}>{lead} On {_day('now', figures)} we checked {whole:,} products in {int(figures['shops']):,} shops against their lowest price from Black "
        f"Friday to Cyber Monday. {_share(cheaper, whole)} cost less{_of_one_shop(figures, 'cheaper')}, and {_share(dearer, whole)} cost "
        f"more{_of_one_shop(figures, 'dearer')}. The rest cost the same.</p>"
        f"{_split_html(whole, cheaper, dearer)}"
    )


def _january_html(figures: Mapping[str, Any] | None, night: date, *, answered: bool = False) -> str:
    """Tonight's sales against Black Friday, the question of every January: figures of one count of the memory of prices, told
    with their day, by department, with what they leave out. `answered`: the page's head has the question and its answer already."""
    if not figures or not figures.get("products"):
        return ""
    on = _sales_are_on(figures, night)
    since = figures.get("since_christmas") or {}
    still = int(since.get("shops_still") or 0)
    began = (
        f"<p>Of the {int(since['shops']):,} shops followed since {_day('before_christmas', figures)}, a week before Christmas, "
        + (f"{still:,} had not changed a single price by then. " if still else "")
        + f"{int(since['shops_cheaper']):,} had lowered {'one' if still else 'a price by then'} and {int(since['shops_dearer']):,} had raised one.</p>"
        if since else ""
    )
    _of_kinds, names = _departments()

    def named(slug: str) -> str:
        """The department, a link to its page once it has one."""
        href = department_href_of(slug)
        return f'<a href="{escape(href, quote=True)}">{escape(names[slug])}</a>' if href else escape(names[slug])

    # How many shops of each trade moved a price: a sale is a shop's choice, and most made none.
    trades = "".join(
        f'<tr><th scope="row">{named(slug)}</th><td>{shops:,}</td><td>{lowered:,}</td><td>{raised:,}</td></tr>'
        for slug, shops, lowered, raised in since.get("trades") or ()
        if slug in names
    )
    if trades:
        began += (
            f'<table class="pw-gp-table pw-pc-table"><thead><tr><th scope="col">Shops, {_day("before_christmas", figures)} to {_day("now", figures)}</th><th scope="col">Followed</th>'
            f'<th scope="col">Lowered a price</th><th scope="col">Raised a price</th></tr></thead><tbody>{trades}</tbody></table>'
        )

    def cell(count: int, of_it: int) -> str:
        share = _share(count, of_it)
        return f"<td>{count:,}</td><td>{'&lt;1%' if count and share == '0%' else share}</td>"

    rows = "".join(
        f'<tr><th scope="row">{named(slug)}</th><td>{of_it:,}</td>{cell(less, of_it)}{cell(more, of_it)}</tr>'
        for slug, of_it, less, more in figures.get("departments") or ()
        if slug in names
    )
    table = (
        '<table class="pw-gp-table pw-pc-table"><thead><tr><th scope="col">Department</th><th scope="col">Followed</th>'
        '<th scope="col" colspan="2">Cost less</th><th scope="col" colspan="2">Cost more</th></tr></thead>'
        f"<tbody>{rows}</tbody></table>"
        if rows else ""
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-pc-january"><h2 class="pw-hs-h2" id="pw-pc-january">'
        + ("The January sales by department</h2>" if answered else f'{_JANUARY_QUESTION if on else _JANUARY_QUESTION.replace("Are", "Were", 1)}</h2>{_january_answer_html(figures)}')
        + f"{table}{began}"
        '<p class="pw-gp-small">Products listed on all those days, each counted once whatever its sizes. Car tyres have their line but are '
        "not in the total: their prices move every day. One shop\u2019s sale can make a department\u2019s figure. Codes typed at the till are not "
        "in it, and the largest chains are not among the shops PicWise reads.</p></section>"
    )


def _was_html(figures: Mapping[str, Any] | None) -> str:
    """The prices the shops' pages cross out, and whether the products ever cost them: one count, told with its day, what it leaves out and
    what it cannot see. No shop is named."""
    if not figures or not figures.get("products"):
        return ""
    whole, charged, never = int(figures["products"]), int(figures["charged"]), int(figures["never_dearer"])
    between = whole - charged - never
    _of_kinds, names = _departments()
    since, weeks = _day("from", figures), round((date.fromisoformat(str(figures["now"])) - date.fromisoformat(str(figures["from"]))).days / 7)
    lead = "Hardly ever" if charged < whole / 20 else "Mostly not" if charged < whole / 2 else "Mostly, yes"
    big, none = int(figures.get("shops_of_10") or 0), int(figures.get("shops_none_ever") or 0)
    by_shop = f" At {none:,} of the {big:,} shops with ten or more of them, not one had cost it." if none and big else ""
    parts = (("up", never, "never cost more than that night"), ("same", between, "had cost more, never the \u201cwas\u201d price"), ("down", charged, "had cost the \u201cwas\u201d price"))
    bar = "".join(f'<i class="pw-pc-{way}" style="flex:{count} 1 0"></i>' for way, count, _words in parts)
    said = "".join(f'<li><i class="pw-pc-{way}"></i>{_share(count, whole)} {words}</li>' for way, count, words in parts)

    def named(slug: str) -> str:
        href = department_href_of(slug)
        return f'<a href="{escape(href, quote=True)}">{escape(names[slug])}</a>' if href else escape(names[slug])

    rows = "".join(
        f'<tr><th scope="row">{named(slug)}</th><td>{of_it:,}</td><td>{at_it:,}</td><td>{never_of_it:,}</td><td>{claimed}%</td></tr>'
        for slug, of_it, _shops, at_it, _between, never_of_it, claimed in figures.get("departments") or ()
        if slug in names
    )
    table = (
        '<table class="pw-gp-table pw-pc-table"><thead><tr><th scope="col">Department</th><th scope="col">Shown as reduced</th>'
        '<th scope="col">Had cost the \u201cwas\u201d price</th><th scope="col">Never cost more</th><th scope="col">Typical saving claimed</th></tr></thead>'
        f"<tbody>{rows}</tbody></table>"
        if rows else ""
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-pc-was"><h2 class="pw-hs-h2" id="pw-pc-was">Did it really cost the \u201cwas\u201d price?</h2>'
        f"<p>{lead}, in the {weeks} weeks we could see. On {_day('now', figures)}, {int(figures['shops']):,} of the UK shops PicWise reads showed {whole:,} products, all followed since before Black "
        f"Friday, with a higher price crossed out beside the one to pay. Only {charged:,} of them had cost that much on any night since {since}, when we began to keep "
        f"prices.{by_shop} {never:,} had never cost more than they did that night. The typical saving claimed was {int(figures['claimed'])}%.</p>"
        f'<div class="pw-pc-split" aria-hidden="true">{bar}</div><ul class="pw-pc-key">{said}</ul>{table}'
        "<p>What a product cost last month says more than the price crossed out beside it. PicWise shows a fall only when it saw the higher price "
        f'itself. <a href="{escape(_GUIDANCE, quote=True)}" rel="noopener">Trading Standards\u2019 guidance</a> asks how long a product was on sale at the higher price '
        "before a shop compares with it.</p>"
        f'<p class="pw-gp-small">Each product is counted once whatever its sizes. The higher prices are read from each shop\u2019s own product data; a few pages of each '
        f'were opened to see that it does cross them out. A shop may have charged the higher price before {since}: this count cannot see that. '
        "Makers\u2019 recommended prices (RRP) are not in it. One shop can make most of a department\u2019s figure. The largest chains are not among the shops PicWise reads, and no shop is named.</p></section>"
    )


def _black_friday_html(figures: Mapping[str, Any] | None, *, told_since: bool = False) -> str:
    """What the same prices did over Black Friday: figures of one count, told with their days and what they leave out.
    `told_since`: the January sales above say what the prices did since then."""
    if not figures or not figures.get("products"):
        return ""
    whole, cheaper, dearer = int(figures["products"]), int(figures["cheaper"]), int(figures["dearer"])
    same = whole - cheaper - dearer

    def day(name: str, held: Mapping[str, Any] = figures) -> str:
        return _day(name, held)

    lead = "For most things, no." if same > whole / 2 else "For some things."
    # One shop's new price list is not what the market did; and a week before is late for the shops that began sooner.
    of_one = _of_one_shop(figures, "dearer")
    sooner = figures.get("sooner") or {}
    began = (
        f" Some had begun sooner: of the {int(sooner['shops']):,} shops followed since {day('from', sooner)}, {int(sooner['shops_cheaper']):,} had cut a price by Cyber Monday."
        if sooner else ""
    )
    since = (
        f"<p>Waiting cost little. On {day('now')}, {_share(int(figures['kept']), cheaper)} of the products that were cut still cost that or less, and "
        f"{_share(int(figures['now_same']), whole)} of all the products cost what they had on Black Friday.</p>"
        if not told_since else ""
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-pc-friday"><h2 class="pw-hs-h2" id="pw-pc-friday">Was Black Friday cheaper?</h2>'
        f"<p>{lead} We followed {whole:,} products in {figures['shops']:,} shops from {day('before')}. At their lowest price from Black Friday to "
        f"Cyber Monday, {_share(cheaper, whole)} cost less than a week earlier and {_share(dearer, whole)} cost more{of_one}. The rest did not change. "
        f"The typical cut was {figures['typical_fall']:.0f}%, and {figures['shops_cheaper']:,} of the {figures['shops']:,} shops made one.{began}</p>"
        f"{_split_html(whole, cheaper, dearer)}{since}"
        f'<p class="pw-gp-small">Products listed on all those days, each counted once whatever its sizes. Sales that began before {day("before")} and '
        "codes typed at the till are not in it. The largest chains are not among the shops PicWise reads.</p></section>"
    )


def _table_html(check: PriceCheck) -> str:
    def change(percent: float | None) -> str:
        return f"{percent:.0f}%" if percent is not None else "\u2013"

    def name(row: Movement) -> str:
        return f'<a href="{escape(row.href, quote=True)}">{escape(row.name)}</a>' if row.href else escape(row.name)

    rows = "".join(
        f"<tr><th scope=\"row\">{name(row)}</th><td>{row.products:,}</td><td>{row.down:,}</td><td>{change(row.fall)}</td>"
        f"<td>{row.up:,}</td><td>{change(row.rise)}</td></tr>"
        for row in check.departments
    )
    if not rows:
        return ""
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-pc-where"><h2 class="pw-hs-h2" id="pw-pc-where">Where prices moved</h2>'
        '<table class="pw-gp-table pw-pc-table"><thead><tr><th scope="col">Department</th><th scope="col">Followed</th>'
        '<th scope="col">Came down</th><th scope="col">Typical fall</th><th scope="col">Went up</th><th scope="col">Typical rise</th>'
        f"</tr></thead><tbody>{rows}</tbody></table>{_few_shops_html(check)}</section>"
    )


def _fall_html(fall: Fall) -> str:
    item = fall.item
    href = f"/out/feed?pid={quote(item.product_id, safe='')}&q={quote(item.title[:60], safe='')}&src=landing&rec=0"
    since = f" since {item.since.day} {item.since:%B}" if item.since is not None else ""
    before = _pounds(round(100 * item.amount) + item.fall_pence)
    more = f'<a class="pw-pc-more" href="{escape(page_path(fall.page), quote=True)}">All {escape(fall.page.say)}</a>' if fall.page is not None else ""
    return (
        f'<li class="pw-gp-item"><a href="{escape(href, quote=True)}" rel="nofollow sponsored noopener">'
        f'<span class="pw-gp-pic"><img src="{escape(at_width(item.image, 240), quote=True)}" alt="" width="80" height="80" loading="lazy" decoding="async"></span>'
        f"<h3>{escape(item.title)}</h3>"
        f'<span class="pw-gp-line"><b>{escape(item.price)}</b><span>at {escape(item.shop)}</span>'
        f'<span class="pw-gp-fall">was {escape(before)}, {fall.percent:.0f}% less{escape(since)}</span></span></a>{more}</li>'
    )


def _title_and_description(check: PriceCheck) -> tuple[str, str]:
    """What the page is called and what it holds, in its own figures: January's while its sales are on."""
    january = _january_sales()
    if _sales_are_on(january, check.night):
        whole = int(january["products"])
        return _JANUARY_TITLE, (
            f"On {_day('now', january)}, {_share(int(january['cheaper']), whole)} of {whole:,} products in {int(january['shops']):,} UK shops cost less than on "
            f"Black Friday and {_share(int(january['dearer']), whole)} cost more. What prices did in the last 30 nights, counted every night."
        )
    return _TITLE, (
        f"{check.down:,} prices came down and {check.up:,} went up among {check.products:,} products in {check.shops:,} UK shops, "
        f"{check.night.day} {check.night:%B %Y}. Counted every night."
    )


def price_check_row() -> list[tuple[str, str, str, date]]:
    """The page's place in the feed that tells search engines of the site's pages (`category_view.feed_rows`): its figures are new every night, and
    Google's reader, which takes the feed when its hub is told, had last read it on 28 December, before January's question was its title. None
    while it is not worked out."""
    check = current_price_check()
    if check is None:
        return []
    title, description = _title_and_description(check)
    return [(PRICE_CHECK_PATH, f"{title} — PicWise", description, check.night)]


_FILE_COLUMNS = ("measure", "counted", "from", "to", "department", "followed", "lower", "higher", "median_fall_percent", "median_rise_percent", "source")


def price_check_csv(check: PriceCheck) -> str:
    """The page's figures by department as a table: for whoever writes of them and would rather count than copy. The page's own counts
    under the page's own names, and on each row where it comes from; no shop and no product is named in it."""
    source = f"PicWise UK price check, {check.night.day} {check.night:%B %Y}, {canonical_url(PRICE_CHECK_PATH)}"
    rows: list[tuple[object, ...]] = []

    def add(measure: str, counted: str, start: object, end: object, name: str, followed: int, lower: int, higher: int, fall: float | None = None, rise: float | None = None) -> None:
        typical = ("" if percent is None else f"{percent:.0f}" for percent in (fall, rise))
        rows.append((measure, counted, start, end, name, followed, lower, higher, *typical, source))

    nights = ("Prices in the last 30 nights", "products", check.night - timedelta(days=29), check.night)
    for row in check.departments:
        add(*nights, row.name, row.products, row.down, row.up, row.fall, row.rise)
    add(*nights, "All products", check.products, check.down, check.up)
    january = _january_sales()
    if january and january.get("products"):
        _of_kinds, names = _departments()
        sales = ("January sales against the lowest price from Black Friday to Cyber Monday", "products", january["friday"], january["now"])
        for slug, followed, lower, higher in january.get("departments") or ():
            if slug in names:
                add(*sales, names[slug], followed, lower, higher)
        add(*sales, "All but car tyres", int(january["products"]), int(january["cheaper"]), int(january["dearer"]))
        since = january.get("since_christmas") or {}
        shops = ("Shops that changed a price since the week before Christmas", "shops", january["before_christmas"], january["now"])
        for slug, followed, lower, higher in since.get("trades") or ():
            if slug in names:
                add(*shops, names[slug], followed, lower, higher)
        if since:
            add(*shops, "All but car tyres", int(since["shops"]), int(since["shops_cheaper"]), int(since["shops_dearer"]))
    written = io.StringIO()
    table = csv.writer(written)
    table.writerow(_FILE_COLUMNS)
    table.writerows(rows)
    return written.getvalue()


def _said_to_google(check: PriceCheck, title: str, description: str) -> str:
    """The page and its table, as schema.org writes them: what the search of data sets reads (Google's guide to `Dataset`)."""
    page = {
        "@type": "WebPage", "name": title, "url": canonical_url(PRICE_CHECK_PATH), "description": description,
        "dateModified": check.prepared_at.isoformat(), "inLanguage": "en-GB",
    }
    table = {
        "@type": "Dataset", "name": "UK price check: what the prices of UK shops did, by department", "url": canonical_url(PRICE_CHECK_PATH),
        "description": (
            f"How many of the {check.products:,} products that PicWise follows in {check.shops:,} UK shops cost less or more tonight than the last price their "
            "shop kept for a week or more, by department, with the typical fall and rise in percent; and the January sales against the lowest price of the "
            "Black Friday weekend. Counted every night from the prices the shops list."
        ),
        "creator": {"@type": "Organization", "name": SITE_NAME, "url": canonical_url("/")},
        "dateModified": check.prepared_at.isoformat(), "isAccessibleForFree": True, "inLanguage": "en-GB", "spatialCoverage": "United Kingdom",
        "temporalCoverage": f"{check.night - timedelta(days=29)}/{check.night}",
        "variableMeasured": ["Products followed", "Prices that came down", "Prices that went up", "Median fall, percent", "Median rise, percent"],
        "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": canonical_url(PRICE_CHECK_FILE_PATH)},
    }
    said = json.dumps({"@context": "https://schema.org", "@graph": [page, table]}, ensure_ascii=False, separators=(",", ":"))
    return said.replace("<", "\\u003c")


def render_price_check(check: PriceCheck) -> str:
    """The page, of tonight's price check."""
    day = f"{check.night.day} {check.night:%B %Y}"
    lead = (
        f"Every night PicWise reads the prices of UK shops. Tonight {check.down:,} of the {check.products:,} products it follows in "
        f"{check.shops:,} shops cost less than the last price their shop kept for a week or more. {check.up:,} cost more."
    )
    falls = "".join(_fall_html(fall) for fall in check.falls)
    more = "more prices went up than came down" if check.up > check.down else "more prices came down than went up"
    january = _january_sales()
    asked = _sales_are_on(january, check.night)
    sales = _january_html(january, check.night, answered=asked)
    title, description = _title_and_description(check)
    if asked and january is not None:
        # While the sales are on, the page opens with their question and its answer, as its title does: who comes to it asks that.
        top = (
            f'<header class="pw-gp-head"><h1 class="pw-hs-h1">{_JANUARY_QUESTION}</h1>'
            + _january_answer_html(january, ' class="pw-gp-facts"')
            + f'<p class="pw-gp-note">Updated {escape(day)}.</p></header>{sales}'
            f'<section class="pw-gp-sec" aria-labelledby="pw-pc-nights"><h2 class="pw-hs-h2" id="pw-pc-nights">{_NIGHTS_NAME}</h2>'
            f"<p>{escape(lead)} In short, {more}.</p>{_bars_html(check)}</section>"
        )
    else:
        top = (
            f'<header class="pw-gp-head"><h1 class="pw-hs-h1">{_NIGHTS_NAME}</h1>'
            f'<p class="pw-gp-facts">{escape(lead)}</p><p class="pw-gp-note">Updated {escape(day)}. In short, {more}.</p></header>'
            f"{_bars_html(check)}{sales}"
        )
    main = (
        '<div class="pw-gp"><nav class="pw-gp-crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li>'
        '<li aria-current="page">UK price check</li></ol></nav>'
        f"{top}"
        '<section class="pw-gp-sec" aria-labelledby="pw-pc-real"><h2 class="pw-hs-h2" id="pw-pc-real">Is the fall real?</h2>'
        f"<p>{check.back:,} of the {check.down:,} falls ({_share(check.back, check.down)}) only bring back a price the product already had "
        "earlier in the same 30 nights: it went up first, then came down. Before you trust a sale tag, look at the weeks before it. "
        "On PicWise each product\u2019s card shows its own last 30 nights.</p></section>"
        f"{_was_html(_was_prices())}"
        f"{_table_html(check)}{_black_friday_html(_black_friday(), told_since=bool(sales))}"
        + (
            '<section class="pw-gp-sec" aria-labelledby="pw-pc-falls"><h2 class="pw-hs-h2" id="pw-pc-falls">The largest falls tonight</h2>'
            "<p>To a price the product did not have before in these 30 nights.</p>"
            f'<ul class="pw-gp-list">{falls}</ul>'
            '<p class="pw-gp-small">Prices and stock are as the shops list them; check them on the shop\u2019s site before you buy. PicWise earns '
            "a commission from some shops. It does not change what is counted or listed here.</p></section>"
            if falls
            else ""
        )
        + '<section class="pw-gp-sec" aria-labelledby="pw-pc-how"><h2 class="pw-hs-h2" id="pw-pc-how">How this is counted</h2><ul class="pw-pc-how">'
        "<li>Tonight\u2019s price against the last one its shop kept for 7 nights or more, so a price raised for a night or two and "
        "brought back does not count as a fall.</li>"
        "<li>Changes of at least £1 and 1%, in the last 30 nights.</li>"
        f"<li>\u201cTypical\u201d is the middle change of its department. In the list, no more than {_OF_A_SHOP} products of a shop and {_OF_A_KIND} of a "
        f"kind, none under £10, and no fall over {_TOO_GOOD:.0f}%: one that large is as likely a mistake as a sale.</li>"
        "<li>The shops are the ones PicWise reads, not every shop in the UK.</li></ul>"
        f"<p>You may quote these figures with a link to this page, as \u201cPicWise UK price check, {escape(day)}\u201d. They change every night. "
        f'<a href="{PRICE_CHECK_FILE_PATH}" download>The figures by department for a spreadsheet (CSV)</a></p></section></div>'
    )
    head = (
        f"{LARGE_PICTURE_META}<title>{escape(title)} — PicWise</title>"
        f'<meta name="description" content="{escape(description, quote=True)}">'
        f"{icon_links_html()}{indexable_head_html(PRICE_CHECK_PATH, title=title, description=description)}"
        f'<script type="application/ld+json">{_said_to_google(check, title, description)}</script>'
        if declares_to_google()
        else ""
    )
    return hs.render_store_page(title=f"{title} — PicWise", main_html=main, styles=_styles(), nav_row=True, head=head)


def _styles() -> str:
    from .category_view import CATEGORY_STYLES
    from .store_pages import STORE_PAGES_STYLES

    return STORE_PAGES_STYLES + CATEGORY_STYLES + PRICE_CHECK_STYLES


PRICE_CHECK_STYLES = (
    ".pw-pc-bars{margin:18px 0 8px;display:grid;gap:14px;max-width:760px;}"
    ".pw-pc-bar{font-size:16px;color:var(--hs-ink);}"
    ".pw-pc-bar b{font-size:30px;font-weight:800;letter-spacing:-.02em;margin-right:6px;}"
    ".pw-pc-bar i{display:block;height:18px;margin-top:6px;border-radius:0 6px 6px 0;}"
    ".pw-pc-down{background:#1d8a4e;}.pw-pc-up{background:#d98a00;}.pw-pc-same{background:#c3ccd8;}"
    ".pw-pc-split{display:flex;gap:2px;height:18px;margin:14px 0 8px;max-width:760px;}.pw-pc-split i{min-width:3px;}"
    ".pw-pc-split i:first-child{border-radius:6px 0 0 6px;}.pw-pc-split i:last-child{border-radius:0 6px 6px 0;}"
    ".pw-pc-key{list-style:none;display:flex;flex-wrap:wrap;gap:4px 18px;margin:0 0 14px;padding:0;font-size:14px;color:var(--hs-ink);}"
    ".pw-pc-key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px;}"
    ".pw-pc-table tbody th{height:48px;padding:0;border-top:1px solid var(--hs-line);font-size:14px;font-weight:600;color:var(--hs-ink);vertical-align:middle;}"
    ".pw-pc-table th+td,.pw-pc-table th+th{text-align:right;padding-left:8px;font-variant-numeric:tabular-nums;}"
    ".pw-pc-table thead th{white-space:normal;vertical-align:bottom;}"
    ".pw-gp-sec .pw-pc-bars{margin-left:0;margin-right:0;}"
    "@media (max-width:699px){.pw-pc-bars{margin-left:14px;margin-right:14px;}.pw-pc-table{font-size:13px;}.pw-pc-table thead th{font-size:11px;}}"
    ".pw-pc-table a{color:inherit;}"
    ".pw-gp-item a.pw-pc-more{display:block;border:0;padding:0;margin:-6px 0 12px 92px;min-height:0;font-size:14px;line-height:24px;color:var(--hs-acc);}"
    ".pw-gp-item a.pw-pc-more:hover{text-decoration:underline;}"
    ".pw-pc-how{padding-left:20px;line-height:1.55;}.pw-pc-how li{margin:6px 0;}"
)
