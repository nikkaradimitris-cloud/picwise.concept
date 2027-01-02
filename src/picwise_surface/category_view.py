"""How a category's page is drawn (`category_pages`, `category_facts`): the search's own four cards
first, then what PicWise knows of the whole kind, then every product of it by plain links.

The order is the specification's (docs/PICWISE_GOOGLE_PAGES_SPEC.md, sections 2, 3 and 8), read again
at Google's own pages on 2026-12-26 before it was built:

- the path from the home page down, as links and as `BreadcrumbList` data; no other data of a
  product on a list page (Google shows a product's data only for a page about one product);
- the heading, how many products of how many shops and at what prices, the day they were read;
- the parts of the kind, each a link to its own page;
- the four: the Recommended and the cheapest, the same cards as the search's;
- what the kind costs, which shops have it, whose price came down or went up: counted from
  tonight's products, written by this file's own sentences, no AI's words, never "best";
- the products, cheapest first, on numbered pages linked one after another; a page after the first
  has its own address and stays out of Google (`noindex`): it says nothing the first does not;
- how the four are chosen and that PicWise earns from some shops; the kinds beside this one.

A page with fewer products than `category_pages.KEEP_PRODUCTS` tonight says `noindex` until they are
back; its address never goes. Every link to a shop is `sponsored nofollow`, through `/out/`, which
crawlers stay off.
"""
from __future__ import annotations

import json
import math
import zlib
from datetime import date, datetime, timezone
from html import escape
from typing import Any, Iterable
from urllib.parse import quote

from . import home_store as hs
from .bed_sizes import BRITISH, said_of, size_of
from .category_facts import CategoryFacts, Listed, PriceRange, facts_of, known_facts, last_changed
from .category_pages import (
    KEEP_PRODUCTS,
    CategoryPage,
    category_tree,
    is_open,
    known_count,
    open_children,
    open_kin,
    open_parts,
    own_words,
    page_path,
    pages_to_tell,
    path_to,
    stands,
)
from .home_store_facts import current_kind_facts
from .photo_sizes import at_width
from .photo_viewer import PHOTO_VIEWER_SCRIPT, PHOTO_VIEWER_STYLES
from .price_notes import PRICE_NOTE_STYLES
from .reference import _PRICE_FIRST_DISCLOSURES, _build_price_first_cards, _render_choice_card
from .seo import LARGE_PICTURE_META, NOINDEX_META, PRICE_CHECK_PATH, SITE_NAME, canonical_url, icon_links_html, indexable_head_html
from .store_pages import STORE_PAGES_STYLES
from .title_facts import Group
from .page_guides import guide_led_to, guide_of, joined
from .tyre_marks import Mark

# How many products a page of the list holds.
PER_PAGE = 24
# The parts named above the cards, the most products first; the shops named in the table; the parts
# of one heading shown before the rest are folded.
TOP_PARTS = 10
SHOPS_NAMED = 8
PARTS_SHOWN = 9
BESIDE = 12
# Of these, how many are the ones next to it in the tree's own order (17 inch beside 16 and 18, shelving beside bookcases); the largest fill the
# rest. With the largest alone every page of a department led to the same twelve, and 137 of the 899 pages had no link but their parent's or one
# more (31 December 2026), while a reader of bookcases was shown sofas and beds.
NEAREST = 6
# A page with fewer beside it than this is also shown what stands beside the page above it.
FEW_BESIDE = 4
# The headings whose words are said before any thing: "black lighting", "oak furniture"; not "with drawers furniture".
_OF_A_THING = frozenset("colour material".split())
# The fewest sizes of a bed among a page's parts for the table of them: a page of beds or mattresses, not of one kind of them.
_SIZES = 3
# The drawings of a department's kinds, a row of the computer's width at a time.
TILES_IN_A_ROW = 4
# The Recommended of a department's kinds, two rows of the computer's width or one, never one and a half (owner, 2026-12-07: «να
# στοιχίζονται σωστά και να μην υπάρχουν μισές γραμμές»).
PICKS_IN_A_ROW = 6
# The page of video games, whose makers are named as their publishers.
_GAMES = "video-games"

# What a page's parts may be told apart by ("Wall lights by material"); any other word heads them "More
# wall lights".
_GROUPS = frozenset(
    "type colour material size shape firmness room season brand stone metal power processor memory storage speed console".split()
)

CATEGORY_STYLES = (
    ".pw-gp-crumbs{padding:8px 16px 4px;}"
    ".pw-gp-crumbs ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;font-size:13px;line-height:1.3;color:var(--hs-muted);}"
    ".pw-gp-crumbs li{display:inline-flex;align-items:center;min-height:32px;}"
    ".pw-gp-crumbs li+li::before{content:'\\203a';margin:0 8px;color:var(--hs-muted);}"
    ".pw-gp-crumbs a{display:inline-flex;align-items:center;min-height:32px;color:var(--hs-acc);font-weight:600;text-decoration:none;}"
    ".pw-gp-head{padding:0 16px;}"
    ".pw-gp-head .pw-hs-h1{margin:0;}"
    ".pw-gp-facts{margin:8px 0 0;font-size:16px;line-height:1.45;color:var(--hs-ink);}"
    ".pw-gp-note{margin:6px 0 0;font-size:13px;line-height:1.5;color:var(--hs-muted);}"
    ".pw-gp-chips{display:flex;gap:8px;overflow-x:auto;padding:12px 16px 2px;scrollbar-width:none;}"
    ".pw-gp-chips::-webkit-scrollbar{display:none;}"
    ".pw-gp-chip{flex:0 0 auto;display:inline-flex;align-items:center;gap:7px;height:48px;padding:0 16px;border-radius:999px;background:#fff;border:1px solid var(--hs-line);color:var(--hs-ink);font-size:14px;font-weight:600;text-decoration:none;white-space:nowrap;}"
    ".pw-gp-chip span{font-size:13px;font-weight:500;color:var(--hs-muted);}"
    ".pw-gp-cards{padding:14px 12px 0;}"
    ".pw-gp .pw-counter{color:var(--hs-muted);}"
    ".pw-gp-fall{color:#137a39;}"
    ".pw-gp-sec{margin-top:14px;padding:20px 16px 18px;background:#fff;}"
    ".pw-gp-sec .pw-hs-h2{margin:0;}"
    ".pw-gp-sec p{margin:10px 0 0;font-size:15px;line-height:1.55;color:#33425c;}"
    ".pw-gp-sec p.pw-gp-small{font-size:13px;color:var(--hs-muted);}"
    ".pw-gp-sec p a{color:var(--hs-acc);}"
    ".pw-gp-ranges{list-style:none;margin:12px 0 0;padding:0;}"
    ".pw-gp-ranges a{display:grid;grid-template-columns:132px minmax(0,1fr) 44px;align-items:center;gap:12px;min-height:48px;border-top:1px solid var(--hs-line);color:var(--hs-ink);text-decoration:none;font-size:14px;}"
    ".pw-gp-range-name{font-weight:600;}"
    ".pw-gp-range-bar{height:10px;border-radius:5px;background:var(--hs-cream);overflow:hidden;}"
    ".pw-gp-range-bar i{display:block;height:100%;border-radius:5px;background:var(--hs-blue);}"
    ".pw-gp-range-count{text-align:right;color:var(--hs-muted);font-variant-numeric:tabular-nums;}"
    ".pw-gp-table{width:100%;margin-top:12px;border-collapse:collapse;font-size:14px;color:var(--hs-ink);}"
    ".pw-gp-table th{padding:0 0 8px;text-align:left;font-size:12px;font-weight:700;color:var(--hs-muted);}"
    ".pw-gp-table td{height:48px;border-top:1px solid var(--hs-line);}"
    ".pw-gp-table td a{display:inline-flex;align-items:center;min-height:48px;color:var(--hs-acc);font-weight:600;text-decoration:none;}"
    ".pw-gp-table th+th,.pw-gp-table td+td{text-align:right;padding-left:12px;font-variant-numeric:tabular-nums;white-space:nowrap;}"
    # A guide's table (`page_guides`), with nothing to press in it; one of words reads from the left, as tall as its words.
    ".pw-gp-guide td{height:40px;}"
    ".pw-gp-words td{height:auto;padding:10px 0;vertical-align:top;line-height:1.4;}"
    ".pw-gp-words th+th,.pw-gp-words td+td{text-align:left;white-space:normal;padding-left:16px;}"
    ".pw-gp-parts+.pw-gp-parts{margin-top:22px;}"
    ".pw-gp-links{list-style:none;margin:8px 0 0;padding:0;}"
    ".pw-gp-links a{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;border-top:1px solid var(--hs-line);color:var(--hs-ink);text-decoration:none;font-size:15px;line-height:1.3;font-weight:600;}"
    ".pw-gp-links a span{flex:0 0 auto;font-size:13px;font-weight:500;color:var(--hs-muted);font-variant-numeric:tabular-nums;}"
    ".pw-gp-fold summary{display:flex;align-items:center;min-height:48px;border-top:1px solid var(--hs-line);cursor:pointer;color:var(--hs-acc);font-size:14px;font-weight:700;list-style:none;}"
    ".pw-gp-fold summary::-webkit-details-marker{display:none;}"
    ".pw-gp-fold[open] summary{display:none;}"
    ".pw-gp-fold .pw-gp-links{margin-top:0;}"
    ".pw-gp-list{list-style:none;margin:12px 0 0;padding:0;}"
    ".pw-gp-item a{display:grid;grid-template-columns:80px minmax(0,1fr);gap:4px 12px;align-items:center;padding:12px 0;border-top:1px solid var(--hs-line);color:var(--hs-ink);text-decoration:none;}"
    ".pw-gp-pic{grid-row:1 / span 3;width:80px;height:80px;border-radius:10px;border:1px solid #edf2fa;background:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden;}"
    ".pw-gp-pic img{display:block;width:100%;height:100%;object-fit:contain;}"
    ".pw-gp-item h3{margin:0;align-self:end;font-size:14px;line-height:1.35;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}"
    ".pw-gp-line{align-self:start;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;font-size:13px;color:var(--hs-muted);}"
    ".pw-gp-spec{font-size:13px;line-height:1.35;color:var(--hs-ink2);}"
    ".pw-gp-line b{font-size:17px;font-weight:800;color:var(--hs-ink);}"
    ".pw-gp-fall{font-weight:700;}"
    ".pw-gp-pager{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:18px;}"
    ".pw-gp-pager a,.pw-gp-pager span{display:inline-flex;align-items:center;justify-content:center;min-width:48px;height:48px;padding:0 14px;border-radius:999px;border:1px solid var(--hs-line);background:#fff;color:var(--hs-ink);font-size:15px;font-weight:700;text-decoration:none;}"
    ".pw-gp-pager .is-on{background:var(--hs-ink);border-color:var(--hs-ink);color:#fff;}"
    ".pw-gp-go{display:flex;flex-wrap:wrap;gap:0 24px;}"
    ".pw-gp-kind{margin-top:14px;padding:16px 16px 10px;background:#fff;}"
    ".pw-gp-kind .pw-hs-h2 a{color:var(--hs-ink);text-decoration:none;}"
    ".pw-gp-kind .pw-gp-chips{flex-wrap:wrap;overflow:visible;padding:12px 0 6px;}"
    ".pw-gp-kind .pw-gp-chip{background:var(--hs-cream);}"
    "@media (min-width:700px){"
    ".pw-gp-crumbs,.pw-gp-head{padding-left:0;padding-right:0;}"
    ".pw-gp-crumbs{padding-top:12px;}"
    ".pw-gp-chips{flex-wrap:wrap;overflow:visible;padding:16px 0 0;}"
    ".pw-gp-chip{height:40px;}"
    ".pw-gp-cards{padding:18px 0 0;}"
    ".pw-gp-sec,.pw-gp-kind{margin-top:20px;border-radius:20px;padding:24px 28px 22px;}"
    ".pw-gp-two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 20px;align-items:start;}"
    ".pw-gp-guide{max-width:560px;}.pw-gp-words{max-width:760px;}"
    ".pw-gp-links{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 32px;}"
    ".pw-gp-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 32px;}"
    "}"
    "@media (min-width:1000px){.pw-gp-links{grid-template-columns:repeat(3,minmax(0,1fr));}}"
)

# A product of the list whose photo does not load leaves the page, as a card does (PROJECT_RULES.md 2).
_LIST_SCRIPT = (
    '(function(){var gone=function(i){var r=i.closest?i.closest(".pw-gp-item"):null;if(r&&r.parentNode){r.parentNode.removeChild(r);}};'
    'var all=document.querySelectorAll(".pw-gp-pic img");for(var k=0;k<all.length;k++){'
    'if(all[k].complete&&all[k].naturalWidth===0&&all[k].loading!=="lazy"){gone(all[k]);continue;}'
    'all[k].addEventListener("error",function(e){gone(e.target);});}})();'
)


# ---- small words ----
def _whole(amount: float, *, up: bool = False) -> str:
    """A price in whole pounds, "£48", or to the penny under £10."""
    if amount < 10:
        return f"£{amount:,.2f}"
    return f"£{(math.ceil(amount) if up else math.floor(amount)):,}"


def _near(amount: float) -> str:
    """A middle price to the nearest pound, "£1,174" of £1,173.99, or to the penny under £10."""
    return f"£{amount:,.2f}" if amount < 10 else f"£{math.floor(amount + 0.5):,}"


def _day(when: datetime | None) -> str:
    moment = when.astimezone(timezone.utc) if when is not None else datetime.now(timezone.utc)
    return f"{moment.day} {moment:%B %Y}"


def _shops_words(count: int) -> str:
    return "one UK shop" if count == 1 else f"{count:,} UK shops"


def _range_name(item: PriceRange) -> str:
    if item.low is None:
        return f"Under £{item.high:,}"
    if item.high is None:
        return f"£{item.low:,} and over"
    return f"£{item.low:,} to £{item.high:,}"


def _range_href(query: str, item: PriceRange) -> str:
    """The page's search between the range's prices: its own `min` and `max`."""
    href = f"/search?q={quote(query, safe='')}"
    if item.low is not None:
        href += f"&min={item.low}"
    if item.high is not None:
        href += f"&max={item.high - 1}.99"
    return href


def _begins_with_a_number(page: CategoryPage) -> bool:
    """"205/55 R16 tyres", "2 door wardrobes": after a count two numbers would be read as one."""
    return page.say[:1].isdigit()


def facts_line(page: CategoryPage, facts: CategoryFacts) -> str:
    """"64 brass wall lights listed in stock by 6 UK shops, from £25.99 to £1,150."; under "205/55 R16
    tyres", whose name begins with a number, "190 listed in stock by 2 UK shops, ...\""""
    if facts.count == 1:
        return f"One product listed in stock tonight, at {facts.low}."
    prices = f"from {facts.low} to {facts.high}" if facts.low != facts.high else f"at {facts.low}"
    # Two shops of one company are not two shops to compare: the table of the shops says whose they are.
    shops = f" by {_shops_words(len(facts.shops))}" if facts.shops and not facts.company else ""
    if len(facts.shops) == 1:
        # One shop's products: said by its name, since the page has no table of shops to say it.
        shops += f", {facts.shops[0].name}"
    elif shops and facts.owned:
        shops += f" of {facts.sellers} companies"
    counted = f"{facts.count:,}" if _begins_with_a_number(page) else f"{facts.count:,} {page.say}"
    return f"{counted} listed in stock{shops}, {prices}."


def says_its_order(page: CategoryPage) -> bool:
    """Whether a page's title says that it is cheapest first: every other page, by its address, from 31 December 2026. The first searches that
    showed our pages were "cheap winter tyres", "winter tyres price" and "winter tyres sale" (Search Console, 29 and 30 December), and no title
    said a word of it. Which half is shown and pressed more is read by the end of January, and all take that one
    (docs/PICWISE_GOOGLE_PAGES_SPEC.md, section 0, "Two titles")."""
    return zlib.crc32(page.slug.encode("utf-8")) % 2 == 1


def page_title(page: CategoryPage, facts: CategoryFacts | None, number: int = 1) -> str:
    """The page's title for a browser and a search result: its own name first, then what makes it
    PicWise's; the count left out where the title would be cut."""
    name = page.name if number <= 1 else f"{page.name}, page {number}"
    if facts is not None and facts.count >= KEEP_PRODUCTS and facts.shops:
        where = f"from {facts.low}" if facts.owned or len(facts.shops) == 1 else f"at {len(facts.shops):,} UK shops"
        ordered = f"{name}, cheapest first: {facts.count:,} {where} — {SITE_NAME}"
        if number <= 1 and len(ordered) <= 70 and says_its_order(page):
            return ordered
        longer = f"{name}: {facts.count:,} in stock {where} — {SITE_NAME}"
        if len(longer) <= 70:
            return longer
    longer = f"{name} from UK shops — {SITE_NAME}"
    return longer if len(longer) <= 70 else f"{name} — {SITE_NAME}"


def page_description(page: CategoryPage, facts: CategoryFacts | None) -> str:
    """What the page holds, in its own figures, for Google to show under its title."""
    if facts is None or facts.count < 2:
        return f"{page.name} from UK shops, listed as in stock and updated every night."
    words = f"{page.name}: {facts_line(page, facts)}" if _begins_with_a_number(page) else facts_line(page, facts)
    if facts.ranges:
        words += f" Half cost between {_whole(facts.lower)} and {_whole(facts.upper, up=True)}."
    return f"{words} One mid-priced choice is Recommended, never by commission. Updated every night."


# ---- parts of the page ----
def _crumbs(page: CategoryPage) -> tuple[str, str]:
    """The path from the home page to this one: its links, and the same as schema.org data."""
    steps = [("Home", "/")] + [(step.name, page_path(step)) for step in path_to(page)]
    items = "".join(
        f'<li><a href="{escape(href, quote=True)}">{escape(name)}</a></li>'
        if index < len(steps) - 1
        else f'<li aria-current="page">{escape(name)}</li>'
        for index, (name, href) in enumerate(steps)
    )
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": index, "name": name, "item": canonical_url(href)}
            for index, (name, href) in enumerate(steps, start=1)
        ],
    }
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (
        f'<nav class="pw-gp-crumbs" aria-label="Breadcrumb"><ol>{items}</ol></nav>',
        f'<script type="application/ld+json">{text}</script>',
    )


def _shown_parts(pages: Iterable[CategoryPage]) -> list[CategoryPage]:
    """Pages to link to: with products enough tonight, as far as is known (`stands`)."""
    return [page for page in pages if stands(page)]


def _by_count(pages: Iterable[CategoryPage]) -> list[CategoryPage]:
    """The most products first, as far as they are counted; else in the tree's order."""
    return sorted(pages, key=lambda page: -(known_count(page.slug) or 0))


def _part_meta(page: CategoryPage) -> str:
    facts = known_facts(page.slug)
    return f"{facts.count:,} from {facts.low}" if facts is not None and facts.count and facts.low else ""


def _chips_html(pages: Iterable[CategoryPage], *, label: str) -> str:
    chips = "".join(
        f'<a class="pw-gp-chip" href="{page_path(page)}">{escape(page.name)}'
        + (f"<span>{known_count(page.slug):,}</span>" if known_count(page.slug) else "")
        + "</a>"
        for page in pages
    )
    return f'<nav class="pw-gp-chips" aria-label="{escape(label, quote=True)}">{chips}</nav>' if chips else ""


def _links_html(pages: Iterable[CategoryPage]) -> str:
    return "".join(
        f'<li><a href="{page_path(page)}">{escape(page.name)}'
        + (f"<span>{escape(_part_meta(page))}</span>" if _part_meta(page) else "")
        + "</a></li>"
        for page in pages
    )


def _sized_parts(parts: Iterable[CategoryPage]) -> dict[str, CategoryPage]:
    """The parts that are a bed's size, by its name ("King size", "European double"); none of a page with fewer than
    `_SIZES`, which is not one of beds or mattresses by size."""
    found: dict[str, CategoryPage] = {}
    for part in parts:
        size = size_of(part.name) if part.by == "size" else None
        if size is not None:
            found.setdefault(size.name, part)
    return found if len(found) >= _SIZES else {}


def _sizes_html(page: CategoryPage, parts: Iterable[CategoryPage], facts: CategoryFacts) -> str:
    """Every British size in feet and in centimetres, and the European ones the page has, each with its own page's
    products (`bed_sizes`); not under a table of what each size costs, which names them already."""
    sized = _sized_parts(parts)
    if not sized or any(by == "size" for by, _groups in _groups_of(page, facts)):
        return ""
    european = [size_of(part.name) for name, part in sized.items() if name.startswith("European")]
    rows = ""
    for size in [*BRITISH.values(), *sorted(european, key=lambda size: size.wide)]:
        part = sized.get(size.name)
        # "2ft 6in" is not cut at the end of a line.
        name = escape(f"{size.name}, {size.feet}".replace("ft ", "ft\u00a0") if size.feet else size.name)
        if part is not None:
            name = f'<a href="{page_path(part)}">{name}<span class="pw-ph-sr"> {escape(page.said)}</span></a>'
        rows += f"<tr><td>{name}</td><td>{size.centimetres}</td><td>{escape(_part_meta(part)) if part is not None else ''}</td></tr>"
    of_beds = "mattress" not in page.name.lower()
    heading = "UK bed sizes, and the mattress each takes" if of_beds else "UK mattress sizes in feet and centimetres"
    note = (
        "A frame is wider and longer than the mattress it holds: its shop\u2019s page says by how much."
        if of_beds
        else "A European mattress does not fit a British frame of the same name. Measure the frame first."
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-sizes">'
        f'<h2 class="pw-hs-h2" id="pw-gp-sizes">{heading}</h2>'
        f'<table class="pw-gp-table"><thead><tr><th scope="col">Size</th><th scope="col">{"Mattress" if of_beds else "Width \u00d7 length"}</th>'
        f'<th scope="col">In stock</th></tr></thead><tbody>{rows}</tbody></table><p class="pw-gp-small">{note}</p></section>'
    )


def _guide_html(page: CategoryPage) -> str:
    """What a shopper of this kind has to know first, when the page has a guide (`page_guides`), with who says so; else the way
    to that of the nearest page above it, by its question: the same words are not said again on every page under it."""
    guide = guide_of(page.slug)
    if guide is None:
        led_to = guide_led_to([one.slug for one in path_to(page)])
        above = category_tree().pages.get(led_to) if led_to else None
        return (
            '<section class="pw-gp-sec" aria-labelledby="pw-gp-first"><h2 class="pw-hs-h2" id="pw-gp-first">Before you buy</h2>'
            f'<div class="pw-gp-go">{hs._link(f"{page_path(above)}#pw-gp-guide", joined(guide_of(above.slug).heading))}</div></section>'
            if above is not None
            else ""
        )
    head = "".join(f'<th scope="col">{escape(name)}</th>' for name in guide.head)
    rows = "".join(f"<tr>{''.join(f'<td>{escape(joined(cell))}</td>' for cell in row)}</tr>" for row in guide.rows)
    said_by = f" From {guide.read_at}, read on {guide.read_on}." if guide.read_at else ""
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-guide">'
        f'<h2 class="pw-hs-h2" id="pw-gp-guide">{escape(joined(guide.heading))}</h2><p>{escape(joined(guide.says))}</p>'
        f'<table class="pw-gp-table pw-gp-guide{"" if guide.figures else " pw-gp-words"}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
        f'<p class="pw-gp-small">{escape(joined(guide.then))}{escape(said_by)}</p></section>'
    )


def _parts_html(page: CategoryPage, parts: list[CategoryPage], facts: CategoryFacts | None = None) -> str:
    """Every part of the page's kind, under its heading ("Wall lights by material"): how many
    products and from what price, the rest of a long heading folded, its links in the page. A heading
    whose every page the tables above link to ("Laptops by brand") is not said twice."""
    groups: dict[str, list[CategoryPage]] = {}
    for part in parts:
        groups.setdefault(part.by, []).append(part)
    linked = [_part_of_group(page, group.name) for _by, held in _groups_of(page, facts) for group in held] if facts else []
    above = {part.slug for part in linked if part is not None}
    if facts:
        above |= {part.slug for part in _sized_parts(parts).values()}
    blocks = ""
    for by, members in groups.items():
        if above.issuperset(part.slug for part in members):
            continue
        members = _by_count(members)
        title = f"{page.name} by {by}" if by in _GROUPS else f"More {page.said}"
        first, rest = members[:PARTS_SHOWN], members[PARTS_SHOWN:]
        if len(rest) == 1:
            first, rest = members, []
        blocks += (
            '<div class="pw-gp-parts">'
            f'<h2 class="pw-hs-h2">{escape(title)}</h2>'
            f'<ul class="pw-gp-links">{_links_html(first)}</ul>'
            + (
                f'<details class="pw-gp-fold"><summary>Show {len(rest)} more</summary>'
                f'<ul class="pw-gp-links">{_links_html(rest)}</ul></details>'
                if rest
                else ""
            )
            + "</div>"
        )
    return f'<section class="pw-gp-sec">{blocks}</section>' if blocks else ""


def _cost_html(page: CategoryPage, facts: CategoryFacts) -> str:
    if not facts.ranges:
        return ""
    name = page.said
    question = f"How much does {name} cost?" if page.mass else f"How much do {name} cost?"
    most = max(item.count for item in facts.ranges)
    rows = "".join(
        f'<li><a href="{escape(_range_href(page.query, item), quote=True)}" rel="nofollow">'
        f'<span class="pw-gp-range-name">{escape(_range_name(item))}</span>'
        f'<span class="pw-gp-range-bar" aria-hidden="true"><i style="width:{max(3, round(100 * item.count / most))}%"></i></span>'
        f'<span class="pw-gp-range-count">{item.count:,}</span></a></li>'
        for item in facts.ranges
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-cost">'
        f'<h2 class="pw-hs-h2" id="pw-gp-cost">{escape(question)}</h2>'
        f"<p>Half of the {facts.count:,} cost between {_whole(facts.lower)} and {_whole(facts.upper, up=True)}. "
        f"The middle price is {_near(facts.middle)}, the lowest {escape(facts.low)} and the highest {escape(facts.high)}.</p>"
        f'<ul class="pw-gp-ranges" aria-label="How many in each range of prices">{rows}</ul></section>'
    )


def _part_of_group(page: CategoryPage, name: str) -> CategoryPage | None:
    """The page of a group's products, when one of this page's parts is it: "Lenovo laptops" of "Lenovo", "27 inch
    monitors" of "27-inch"."""
    first = name.partition(",")[0].replace("-", " ").lower()
    for part in _shown_parts(open_parts(page)):
        rest = part.name.lower().removeprefix(first)
        if rest != part.name.lower() and rest[:1] in {" ", ""} and part.by in {"memory", "storage", "size", "brand"}:
            return part
    return None


def _groups_of(page: CategoryPage, facts: CategoryFacts) -> list[tuple[str, tuple[Group, ...]]]:
    """The page's tables of what it costs: by the fact its kind is chosen by, by maker."""
    found = [(facts.grouped_by, facts.groups)] if len(facts.groups) > 1 else []
    # A game's maker, in its shop's list, is who publishes it.
    maker = "publisher" if any(step.slug == _GAMES for step in path_to(page)) else "maker"
    return found + ([(maker, facts.makers)] if facts.makers else [])


def _groups_table(page: CategoryPage, groups: Iterable[Group], by: str, place: str) -> str:
    rows = ""
    for group in groups:
        part = _part_of_group(page, group.name)
        name = escape(group.name)
        if part is not None:
            # The rest of the page's name is said, not shown: "Lenovo laptops" to a screen reader and to Google.
            rest = part.name[len(group.name.partition(",")[0]):]
            name = f'<a href="{page_path(part)}">{name}<span class="pw-ph-sr">{escape(rest)}</span></a>'
        rows += f"<tr><td>{name}</td><td>{group.count:,}</td><td>£{group.low:,.2f}</td><td>{_near(group.middle)}</td></tr>"
    heading = f"What {page.said} {'costs' if page.mass else 'cost'} by {by}"
    return (
        f'<section class="pw-gp-sec" aria-labelledby="{place}">'
        f'<h2 class="pw-hs-h2" id="{place}">{escape(heading)}</h2>'
        f'<table class="pw-gp-table"><thead><tr><th scope="col">{escape(by.capitalize())}</th><th scope="col">In stock</th>'
        f'<th scope="col">From</th><th scope="col">Middle price</th></tr></thead><tbody>{rows}</tbody></table>'
        '<p class="pw-gp-small">Counted tonight from the shops\u2019 own lists. Half of each row cost less than its middle price, half more.</p></section>'
    )


def _groups_html(page: CategoryPage, facts: CategoryFacts) -> str:
    """What the page's products cost by the fact a shopper chooses them by and by their maker: how much 8GB, 16GB and
    32GB laptops are, and Lenovo's, HP's and Dell's, from tonight's own titles, makers and prices."""
    parts = [_groups_table(page, groups, by, f"pw-gp-by-{number}") for number, (by, groups) in enumerate(_groups_of(page, facts), start=1)]
    return f'<div class="pw-gp-two">{"".join(parts)}</div>' if len(parts) > 1 else "".join(parts)


def _marks_html(page: CategoryPage, facts: CategoryFacts) -> str:
    """What the load and speed marks of the page's own tyres mean (`tyre_marks`)."""
    if not facts.loads or not facts.speeds or not facts.mark:
        return ""

    def table(name: str, what: str, marks: Iterable[Mark]) -> str:
        rows = "".join(f"<tr><td>{mark.mark}</td><td>{mark.most}</td><td>{mark.count:,}</td></tr>" for mark in marks)
        return (
            f'<table class="pw-gp-table"><thead><tr><th scope="col">{name}</th><th scope="col">{what}</th>'
            f'<th scope="col">Tyres here</th></tr></thead><tbody>{rows}</tbody></table>'
        )

    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-marks">'
        '<h2 class="pw-hs-h2" id="pw-gp-marks">What the marks on these tyres mean</h2>'
        f"<p>After its size a tyre has a number and a letter, such as {facts.mark}: the most weight each tyre may carry, and the "
        "highest speed it is made for.</p>"
        f'<div class="pw-gp-two">{table("Load", "Up to, each tyre", facts.loads)}{table("Speed", "Up to", facts.speeds)}</div>'
        '<p class="pw-gp-small">Your vehicle\u2019s handbook says the size, load and speed it needs. XL is a tyre built to carry more '
        "than another of its size.</p></section>"
    )


def _shops_html(page: CategoryPage, facts: CategoryFacts) -> str:
    """Each shop of the page, how many it has and from what price, under the question it answers: the first search for which Google showed a page
    of ours on its first page twice was "where to buy winter tires" (places 9 and 8, 31 December and 1 January), over "Shops with winter tyres"."""
    if len(facts.shops) < 2:
        return ""
    named, rest = facts.shops[:SHOPS_NAMED], len(facts.shops) - SHOPS_NAMED
    rows = "".join(
        f"<tr><td>{escape(shop.name)}</td><td>{shop.count:,}</td><td>{escape(shop.low)}</td></tr>" for shop in named
    )
    more = f'<p class="pw-gp-small">And {rest} more {"shop" if rest == 1 else "shops"}.</p>' if rest > 0 else ""
    one = "".join(
        '<p class="pw-gp-small">'
        + escape("These shops" if facts.company else f"{', '.join(names[:-1])} and {names[-1]}")
        + f" belong to one company, {escape(company)}.</p>"
        for company, names in facts.owned
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-shops">'
        f'<h2 class="pw-hs-h2" id="pw-gp-shops">{escape(f"Where to buy {page.said}")}</h2>'
        '<table class="pw-gp-table"><thead><tr><th scope="col">Shop</th><th scope="col">Products</th>'
        f'<th scope="col">From</th></tr></thead><tbody>{rows}</tbody></table>{more}{one}</section>'
    )


def _money(pence: int, currency: str) -> str:
    from .price_notes import _money as money

    return money(pence, currency, whole=True)


def _fall_words(row: Listed) -> str:
    if row.fall_pence <= 0 or row.since is None:
        return ""
    return f"{_money(row.fall_pence, row.currency)} less since {row.since.day} {row.since:%b}"


def _item_html(row: Listed, query: str) -> str:
    fall = _fall_words(row)
    href = (
        f"/out/feed?pid={quote(row.product_id, safe='')}&q={quote(query, safe='')}&src=landing&rec=0"
    )
    return (
        f'<li class="pw-gp-item"><a href="{escape(href, quote=True)}" rel="nofollow sponsored noopener">'
        f'<span class="pw-gp-pic"><img src="{escape(at_width(row.image, 240), quote=True)}" alt="" width="80" height="80" loading="lazy" decoding="async"></span>'
        f"<h3>{escape(row.title)}</h3>"
        + (f'<span class="pw-gp-spec">{escape(" · ".join(row.facts))}</span>' if row.facts else "")
        + f'<span class="pw-gp-line"><b>{escape(row.price)}</b><span>at {escape(row.shop)}</span>'
        + (f'<span class="pw-gp-fall">{escape(fall)}</span>' if fall else "")
        + "</span></a></li>"
    )


# How many products whose price of a month ago is known it takes to say what they cost together now: so many, and a quarter of what the page holds, or a
# hundred that are a tenth of it (31 of 1,393 earrings had cost 26% more, by one shop's few).
_KNOWN_THEN, _KNOWN_THEN_OF_MANY, _KNOWN_PART, _KNOWN_PART_OF_MANY = 8, 100, 0.25, 0.1


def _change(then: int, now: int) -> float:
    return 100 * (now / then - 1) if then > 0 else 0.0


def _together_words(facts: CategoryFacts) -> str:
    """Would the same things have cost less a month ago: what the page's products cost together then and tonight, those whose price of then is known.
    Where not one of them costs anything else, that; where one alone makes most of the difference (a lamp from £1,499 to £149 beside 39 that never
    moved), how many cost the same, less and more."""
    least = max(_KNOWN_THEN, min(_KNOWN_THEN_OF_MANY, _KNOWN_PART * facts.count), _KNOWN_PART_OF_MANY * facts.count)
    if facts.stood < least or facts.stood_then <= 0:
        return ""
    every = facts.stood >= facts.count
    known = f"PicWise knows what {f'all {facts.stood:,}' if every else f'{facts.stood:,} of the {facts.count:,}'} cost a month ago."
    if facts.kept == facts.stood:
        # Some may have moved since and come back ("3 of the 40 came down in price"), or be among those whose price of then is not known.
        return f"{known} {'Each' if every else 'Each of those'} is at that price tonight."
    change = _change(facts.stood_then, facts.stood_now)
    without_the_most = _change(facts.stood_then - facts.most[0], facts.stood_now - facts.most[1])
    if abs(change - without_the_most) > max(1, abs(change) / 2):
        counts = [(facts.kept, "the same"), (facts.cheaper, "less"), (facts.stood - facts.kept - facts.cheaper, "more")]
        (first, how), *rest = [(count, words) for count, words in counts if count]
        told = [f"{first:,} of them cost{'s' if first == 1 else ''} {how}", *(f"{count:,} {words}" for count, words in rest)]
        return f"{known} Tonight {', '.join(told[:-1])}{' and ' if rest else ''}{told[-1]}."
    cost = "about the same tonight" if abs(change) < 0.5 else f"{abs(change):.0f}% {'less' if change < 0 else 'more'} tonight than they did then"
    return f"{known} Taken together, they cost {cost}."


def _changes_html(page: CategoryPage, facts: CategoryFacts) -> str:
    """Whose price moved in the last 30 nights, by the cards' own rule (`price_history`), and what the same things cost together then and now;
    told only when there is something of either to tell."""
    together = _together_words(facts)
    moved = bool(facts.noted and facts.down + facts.up)
    if not moved and not together:
        return ""
    down = f"{facts.down:,} of the {facts.count:,} came down in price" if facts.down else ""
    up = f"{facts.up:,} went up" if facts.up and facts.down else (f"{facts.up:,} of the {facts.count:,} went up in price" if facts.up else "")
    words = " and ".join(part for part in (down, up) if part) + "." if moved else ""
    falls = "".join(_item_html(row, page.query) for row in facts.falls)
    rules = [
        "A change is told against a price the shop had kept for 7 nights or more." if moved else "",
        "A month ago is the week that ended 30 nights ago, at each product's middle price of that week." if together else "",
    ]
    rule = " ".join(filter(None, rules))
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-changes">'
        '<h2 class="pw-hs-h2" id="pw-gp-changes">Price changes in the last 30 nights</h2>'
        f"<p>{escape(' '.join(part for part in (words, together) if part))}</p>"
        + (f'<ul class="pw-gp-list" aria-label="The largest falls">{falls}</ul>' if falls else "")
        + f'<p class="pw-gp-small">{rule}{_price_check_link()}</p></section>'
    )


def _price_check_link() -> str:
    """To what prices did in every department, on the nights it is worked out (`price_check`)."""
    from .price_check import current_price_check

    return f' <a href="{PRICE_CHECK_PATH}">What prices did across UK shops</a>' if current_price_check() is not None else ""


def pages_of_list(facts: CategoryFacts) -> int:
    return max(1, -(-len(facts.listed) // PER_PAGE))


def _list_html(page: CategoryPage, facts: CategoryFacts, number: int) -> str:
    start = (number - 1) * PER_PAGE
    rows = facts.listed[start:start + PER_PAGE]
    if not rows:
        return ""
    last = pages_of_list(facts)
    pager = ""
    if last > 1:
        address = page_path(page)
        links = []
        if number > 1:
            links.append(f'<a href="{address}{"" if number == 2 else f"?page={number - 1}"}#all" rel="prev">Previous</a>')
        for place in range(1, last + 1):
            if place == number:
                links.append(f'<span class="is-on" aria-current="page">{place}</span>')
            elif place in {1, last} or abs(place - number) <= 2:
                links.append(f'<a href="{address}{"" if place == 1 else f"?page={place}"}#all" aria-label="Page {place}">{place}</a>')
        if number < last:
            links.append(f'<a href="{address}?page={number + 1}#all" rel="next">Next</a>')
        pager = f'<nav class="pw-gp-pager" aria-label="Pages of the list">{"".join(links)}</nav>'
    left_out = ""
    if number == last and facts.count > len(facts.listed):
        left_out = (
            f'<p class="pw-gp-small">The {len(facts.listed):,} cheapest of the {facts.count:,} are listed here. '
            "For the rest, choose a range of prices above or a narrower kind.</p>"
        )
    heading = f"{page.name}: all {facts.count:,}" if _begins_with_a_number(page) else f"All {facts.count:,} {page.say}"
    return (
        '<section class="pw-gp-sec" aria-labelledby="all">'
        f'<h2 class="pw-hs-h2" id="all">{escape(heading)}, cheapest first</h2>'
        f'<ul class="pw-gp-list">{"".join(_item_html(row, page.query) for row in rows)}</ul>'
        f"{left_out}{pager}</section>"
    )


def _how_html(page: CategoryPage, facts: CategoryFacts) -> str:
    chosen = (
        "The Recommended is the one in the middle of the prices, so neither the cheapest nor the dearest decides it. "
        if facts.first is not None and str(facts.first.provider_feed_decision_status or "") == "recommended"
        else ""
    )
    links = (
        hs._link(hs.PART_ADDRESSES["how_we_choose"], "How we choose the Recommended")
        + hs._link(hs.PART_ADDRESSES["our_checks"], "Our checks")
        + hs._link("/affiliate-disclosure", "Affiliate disclosure")
    )
    return (
        '<section class="pw-gp-sec" aria-labelledby="pw-gp-how">'
        '<h2 class="pw-hs-h2" id="pw-gp-how">How PicWise puts this page together</h2>'
        f"<p>Every night PicWise reads its shops\u2019 own lists again and keeps the {escape(page.say)} they list as in stock, each at "
        f"the shop\u2019s own price, cheapest first. {chosen}"
        "No shop can pay for a place here. PicWise earns a commission from some shops when you buy after following a "
        "link, and it never changes the order.</p>"
        f'<div class="pw-gp-go">{links}</div></section>'
    )


def _beside(page: CategoryPage, above: CategoryPage) -> list[CategoryPage]:
    """The parts of `above` beside this one: the nearest to it in the tree's order under the same heading, in that order, then the
    largest, the same heading's first."""
    family = open_children(above)
    place = {other.slug: at for at, other in enumerate(family)}
    others = _shown_parts(other for other in family if other.slug != page.slug)
    same = [other for other in others if other.by == page.by]
    nearest = sorted(same, key=lambda other: abs(place[other.slug] - place.get(page.slug, 0)))[:NEAREST]
    near = {other.slug for other in nearest}
    largest = _by_count(same) + _by_count(other for other in others if other.by != page.by)
    return [*(other for other in same if other.slug in near), *(other for other in largest if other.slug not in near)][:BESIDE]


def _beside_html(page: CategoryPage) -> str:
    """The pages beside this one, under the name of the page above; then those that say the same of another kind ("More black
    lighting" under black wall lights); where both are few, also those beside the page above."""
    tree = category_tree()
    above = tree.pages.get(page.under)
    if above is None or not is_open(above, tree):
        return ""
    shown = _beside(page, above)
    alike = _by_count(_shown_parts(open_kin(page)))[:BESIDE]
    blocks = [(f"More {above.said}", [above, *shown])] if shown else []
    family = tree.pages.get(above.under)
    if family is not None:
        own = own_words(page.said, above.said)
        # The other page it is a part of comes first: black wall lights, of black outdoor wall lights.
        alike = [*(other for other in _shown_parts(open_children(family)) if (page.slug, above.by) in tree.also.get(other.slug, ())), *alike]
        if alike:
            blocks.append((f"More {own} {family.said}" if page.by in _OF_A_THING else "More like this", alike))
    return "".join(
        '<section class="pw-gp-sec">'
        f'<h2 class="pw-hs-h2">{escape(heading)}</h2>'
        f'<ul class="pw-gp-links">{_links_html(pages)}</ul></section>'
        for heading, pages in blocks
    ) + (_beside_html(above) if len(shown) + len(alike) < FEW_BESIDE else "")


def _cards_html(page: CategoryPage, facts: CategoryFacts) -> str:
    answer = facts.first
    # An offer that has ended since the night is no longer shown.
    now = datetime.now(timezone.utc)
    answer = _without_ended_offers(answer, now)
    cards = _build_price_first_cards(resolution=answer, source_page="landing")
    if not cards:
        return ""
    drawn = "".join(_render_choice_card(card, index) for index, card in enumerate(cards, start=1))
    more = (
        f'<nav class="pw-more" aria-label="More products"><p class="pw-counter">{len(cards)} of {facts.count:,}</p>'
        f'<a class="pw-more-button" href="#all">See all {facts.count:,}</a></nav>'
        if facts.count > len(cards)
        else ""
    )
    return f'<div class="pw-gp-cards"><section class="pw-grid" data-card-count="{len(cards)}">{drawn}</section>{more}</div>'


def _without_ended_offers(answer: Any, now: datetime) -> Any:
    from dataclasses import replace

    offers = tuple(getattr(answer, "provider_feed_offers", ()) or ())
    kept = []
    for product_id, offer in offers:
        try:
            end = datetime.fromisoformat(str((offer or {}).get("end") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if (end if end.tzinfo else end.replace(tzinfo=timezone.utc)) > now:
            kept.append((product_id, offer))
    return answer if len(kept) == len(offers) else replace(answer, provider_feed_offers=tuple(kept))


def _head(page: CategoryPage, facts: CategoryFacts | None, *, number: int, indexed: bool, data: str) -> str:
    title, description = page_title(page, facts, number), page_description(page, facts)
    address = page_path(page) + (f"?page={number}" if number > 1 else "")
    return (
        (LARGE_PICTURE_META if indexed else NOINDEX_META)
        + f"<title>{escape(title)}</title>"
        f'<meta name="description" content="{escape(description, quote=True)}">'
        f"{icon_links_html()}"
        f"{indexable_head_html(address, title=title, description=description, department=_department_of(page))}"
        f"{data}"
    )


def _department_of(page: CategoryPage) -> str:
    return path_to(page)[0].department


def render_list_page(page: CategoryPage, *, number: int = 1, facts: CategoryFacts | None = None) -> str | None:
    """A page of products, or None when its list has no such page number."""
    facts = facts_of(page) if facts is None else facts
    if number < 1 or number > (pages_of_list(facts) if facts.count else 1):
        return None
    crumbs, data = _crumbs(page)
    parts = _shown_parts(open_parts(page))
    name = page.name if number == 1 else f"{page.name}, page {number}"
    if not facts.count or facts.first is None:
        main = (
            f'{crumbs}<header class="pw-gp-head"><h1 class="pw-hs-h1">{escape(name)}</h1>'
            f'<p class="pw-gp-facts">No shop on PicWise lists {escape(page.say)} as in stock tonight. '
            "The lists are read again every night.</p></header>"
            f"{_parts_html(page, parts)}{_beside_html(page)}"
        )
        return _page_html(page, main, _head(page, None, number=number, indexed=False, data=data))
    status = str(facts.first.provider_feed_decision_status or "")
    note = _PRICE_FIRST_DISCLOSURES.get(status, "") if number == 1 else ""
    size = said_of(page.name) if number == 1 else ""
    head = (
        '<header class="pw-gp-head">'
        f'<h1 class="pw-hs-h1">{escape(name)}</h1>'
        f'<p class="pw-gp-facts">{escape(facts_line(page, facts))}{f" {escape(size)}" if size else ""}</p>'
        f'<p class="pw-gp-note">Updated {escape(_day(facts.prepared_at))}. {escape(note)}</p></header>'
    )
    if number > 1:
        main = f"{crumbs}{head}{_list_html(page, facts, number)}{_beside_html(page)}"
    else:
        two = _cost_html(page, facts), _shops_html(page, facts)
        pair = "".join(two)
        main = (
            f"{crumbs}{head}"
            f"{_chips_html(_by_count(parts)[:TOP_PARTS], label=f'Parts of {page.said}')}"
            f"{_cards_html(page, facts)}"
            + (f'<div class="pw-gp-two">{pair}</div>' if all(two) else pair)
            + _groups_html(page, facts)
            + _marks_html(page, facts)
            + _sizes_html(page, parts, facts)
            + _guide_html(page)
            + _parts_html(page, parts, facts)
            + _changes_html(page, facts)
            + _list_html(page, facts, 1)
            + _how_html(page, facts)
            + _beside_html(page)
        )
    indexed = number == 1 and facts.count >= KEEP_PRODUCTS
    return _page_html(page, main, _head(page, facts, number=number, indexed=indexed, data=data))


def _page_html(page: CategoryPage, main: str, head: str) -> str:
    return hs.render_store_page(
        title=page.name,
        main_html=f'<div class="pw-gp">{main}</div><script>{PHOTO_VIEWER_SCRIPT}</script><script>{_LIST_SCRIPT}</script>',
        styles=STORE_PAGES_STYLES + PRICE_NOTE_STYLES + PHOTO_VIEWER_STYLES + CATEGORY_STYLES,
        nav_row=True,
        current=_department_of(page),
        head=head,
    )


def department_line(count: int) -> str:
    kinds = "One kind" if count == 1 else f"{count} kinds"
    return f"{kinds} from UK shops, listed as in stock and updated every night."


def hub_title(name: str, kinds: list[str]) -> str:
    """A department's title with the first of its kinds in the tree's order, as many as it holds: "Garden from UK shops" said nothing of
    what is there. By the tree, not by tonight's counts, so that it does not change from one night to the next."""
    for many in (4, 3, 2):
        if len(kinds) >= many:
            title = f"{name}: {', '.join(kinds[:many - 1])} and {kinds[many - 1]} from UK shops — {SITE_NAME}"
            if len(title) <= 72:
                return title
    return f"{name} from UK shops — {SITE_NAME}"


def render_department_hub(page: CategoryPage) -> str:
    """A department's page: its kinds, each with its parts, and their Recommended. So is the page of golf, inside the
    sports: its kinds stand in the tree's order, the clubs first, not by how many hats there are."""
    crumbs, data = _crumbs(page)
    kinds = _shown_parts(open_children(page))
    ordered = _by_count(kinds) if page.department else kinds
    by_query = {kind.query: kind for items in hs.load_departments().kinds.values() for kind in items}
    pictured = [kind for kind in kinds if kind.query in by_query and by_query[kind.query].drawing]
    # Whole rows only: one drawing alone beside an empty half says less than the list under it.
    pictured = pictured[: len(pictured) - len(pictured) % TILES_IN_A_ROW]
    tiles = "".join(
        f'<a class="pw-hs-tile" href="{page_path(kind)}">'
        f'<span class="pw-hs-tile-pic pw-hs-sand">{hs.tile_picture(by_query[kind.query].drawing, index)}</span>'
        f'<span class="pw-hs-tile-name">{escape(kind.name)}</span>'
        + (f'<span class="pw-hs-tile-meta">{escape(_part_meta(kind))}</span>' if _part_meta(kind) else "")
        + "</a>"
        for index, kind in enumerate(pictured)
    )
    facts = current_kind_facts()
    picks = tuple(
        facts.kinds[kind.query].pick
        for kind in ordered
        if facts is not None and kind.query in facts.kinds and facts.kinds[kind.query].pick is not None
    )
    picks = picks[: PICKS_IN_A_ROW * min(2, len(picks) // PICKS_IN_A_ROW) or len(picks)]
    band = hs._band_html(hs.HomeFacts(prepared_at=facts.prepared_at, picks=picks), hs.PARTS_BUILT) if picks and facts else ""
    blocks, alone = [], []
    for kind in kinds:
        parts = _by_count(_shown_parts(open_children(kind)))[:TOP_PARTS]
        if not parts:
            alone.append(kind)
            continue
        meta = _part_meta(kind)
        blocks.append(
            '<section class="pw-gp-kind">'
            f'<h2 class="pw-hs-h2"><a href="{page_path(kind)}">{escape(kind.name)}</a></h2>'
            + (f'<p class="pw-hs-page-line">{escape(meta)}</p>' if meta else "")
            + _chips_html(parts, label=f"Parts of {kind.said}")
            + hs._link(page_path(kind), f"See all {kind.said}")
            + "</section>"
        )
    if alone:
        # A kind with no parts of its own is one line of a list, not a box with one link in it. Where most are
        # such, the list comes first and holds them all.
        most = len(alone) > len(blocks)
        shown = [kind for kind in ordered if most or kind in alone]
        rows = (
            f'<section class="pw-gp-sec"><h2 class="pw-hs-h2">{"All kinds in" if most else "More in"} {escape(page.name if page.department else page.said)}</h2>'
            f'<ul class="pw-gp-links">{_links_html(shown)}</ul></section>'
        )
        blocks.insert(0 if most else len(blocks), rows)
    title = hub_title(page.name, [kind.said for kind in kinds])
    named = ", ".join(kind.said for kind in ordered[:6])
    description = (
        f"{page.name} from UK shops: {named} and more, listed as in stock, each kind cheapest first with one mid-priced "
        "choice Recommended. Updated every night."
    )
    head = (
        f"{LARGE_PICTURE_META}<title>{escape(title)}</title>"
        f'<meta name="description" content="{escape(description, quote=True)}">'
        f"{icon_links_html()}{indexable_head_html(page_path(page), title=title, description=description, department=page.department)}{data}"
    )
    main = (
        f'{crumbs}<header class="pw-gp-head"><h1 class="pw-hs-h1">{escape(page.name)}</h1>'
        f'<p class="pw-gp-facts">{escape(department_line(len(kinds)))}</p></header>'
        + (f'<section class="pw-hs-kinds" aria-label="{escape(page.name, quote=True)}"><div class="pw-hs-grid">{tiles}</div></section>' if tiles else "")
        + band
        + "".join(blocks)
    )
    return _page_html(page, main, head)


def render_category_page(page: CategoryPage, *, number: int = 1) -> str | None:
    """An open page as a visitor asks for it, or None when it has no such page number."""
    if not page.query:
        return render_department_hub(page) if number == 1 else None
    return render_list_page(page, number=number)


def feed_rows() -> list[tuple[str, str, str, date]]:
    """The pages for the feed that tells search engines of them (`category_pages.pages_to_tell`, `seo.new_pages_xml`): address, title, what the
    page holds in its own figures, and the later of the day it opened and the night its products last changed."""
    changed = last_changed()
    rows = []
    for page, opened in pages_to_tell():
        path, facts = page_path(page), known_facts(page.slug)
        days = [day for day in (opened, changed.get(path)) if day is not None]
        if days:
            rows.append((path, page_title(page, facts), page_description(page, facts), max(days)))
    return rows
