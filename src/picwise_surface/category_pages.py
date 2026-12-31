"""The categories' pages, each at an address of its own, for a visitor and for Google.

The owner, 2026-12-25, 15:50: «βγάλε live σελίδες των κατηγοριών τα καταστήματα αλλάζουν
κατά καιρούς η σελίδες είναι η υποδομή στο google φτιάξε με τα κριτήρια της google το καλύτερο
δυνατό αποτέλεσμα που πρέπει να έχουμε για να κερδίσουμε το σεο στα χαμηλά λέξεις κλειδιά δες
πόσες υποκατηγορίες έχει φτιάξε τα [pages] και τμηματικά ανεβαζέτα». The specification is
docs/PICWISE_GOOGLE_PAGES_SPEC.md; this module holds which pages there are and where.

`data/category_pages.json` is the tree, written by hand: a department ("Furniture"), its
kinds ("Sofas"), a kind's parts ("3 seater sofas", "Grey 3 seater sofas"). Each page answers one
distinct set of products, that of its own search (`query`), so a page and a search never
disagree; never one wording among many (Google's guide of 2026-12-02: no separate page for
each variation of a search).

- An address never changes and is never used again for something else: the pages are what
  stays while the shops come and go. `/uk/<slug>/`, the page's own name.
- `open` is the last batch open: the pages of a later batch are nowhere, neither served nor
  linked. A batch goes up by changing that number (nothing of the catalogue is prepared again).
- A link of the site to a kind's search goes to the kind's page once it is open
  (`page_href_of`), so that every page is reached by plain links from the home page.

What a page knows of tonight's products is `category_facts`; how it is drawn, `category_view`.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

PREFIX = "/uk/"
TREE_PATH = Path(__file__).resolve().parents[2] / "data" / "category_pages.json"
TREE_ENV = "PICWISE_CATEGORY_PAGES_FILE"
# The pages the feed tells of first (`pages_to_tell`), written by `tools/pages_to_tell.py`; with fewer than this many of them left
# standing, it tells of every open page.
FIRST_PATH = TREE_PATH.with_name("feed_first.json")
FIRST_LEAST = 20
# A page stays with Google while it has this many products or more; under it the page says
# `noindex` and leaves the sitemap until they are back. It was opened from many more
# (the tree's `_about`), so that a shop leaving for a night does not take it out.
KEEP_PRODUCTS = 4


@dataclass(frozen=True)
class CategoryPage:
    """One page of the tree. `query` is the search it answers; "" for a department's page,
    which holds its kinds and no products of its own. `under` is the page above it, `by` the
    heading that page lists it under ("material"). `say` is how a sentence names its
    products after a number ("64 brass wall lights"), `mass` that its name takes "does", not
    "do" ("How much does garden furniture cost?")."""

    slug: str
    name: str
    query: str
    under: str
    by: str
    batch: int
    say: str
    mass: bool = False
    department: str = ""
    # Whether its first word is a maker's name, "Michelin tyres", and keeps its capital in a sentence: said in the
    # file, or by the heading it is listed under ("Tablets by brand").
    proper: bool = False

    @property
    def said(self) -> str:
        """The page's name inside a sentence."""
        return in_a_sentence(self.name, proper=self.proper)


@dataclass(frozen=True)
class CategoryTree:
    open: int
    pages: dict[str, CategoryPage]
    children: dict[str, tuple[str, ...]] = field(default_factory=dict)
    by_query: dict[str, str] = field(default_factory=dict)
    by_department: dict[str, str] = field(default_factory=dict)
    # The address of a page that is no more, and the page that holds its products now.
    moved: dict[str, str] = field(default_factory=dict)
    # The day each batch opened, where the file says it.
    opened: dict[int, date] = field(default_factory=dict)
    # The pages that say of another kind of the same family what a page says of its own, by its slug: black table lamps and black
    # ceiling lights of black wall lights, single mattresses of single beds.
    kin: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # The pages of two facts that stand under the other of the two, by the slug of the one they are also part of, each with the heading it
    # is listed under there: "Black outdoor wall lights", a page under outdoor wall lights, of black wall lights by type.
    also: dict[str, tuple[tuple[str, str], ...]] = field(default_factory=dict)


_EMPTY = CategoryTree(open=0, pages={})
_CACHE: dict[str, Any] = {"key": None, "tree": _EMPTY}
_FOR_TESTS: dict[str, Any] = {}

# A name whose first word keeps its capital inside a sentence.
_PROPER = frozenset("Arabian Bluetooth Chesterfield Core Edison European Japanese Murano Ryzen Scandinavian Tiffany".split())


def in_a_sentence(name: str, *, proper: bool = False) -> str:
    """"brass wall lights", "LED ceiling lights", "Tiffany table lamps", "T-shirts", "B650 motherboards", "TV stands and
    units"."""
    name = name.replace(" & ", " and ")
    first = name.split(" ", 1)[0]
    if proper or first in _PROPER or first[1:2] == "-" or any(letter.isupper() or letter.isdigit() for letter in first[1:]):
        return name
    return name[:1].lower() + name[1:]


def _text(value: Any) -> str:
    return " ".join(str(value or "").split())


def query_key(query: str) -> str:
    return _text(query).casefold()


def own_words(name: str, above: str) -> str:
    """What a page's name adds to the name of the page above it: "black" of "black wall lights" under "wall lights"."""
    left, own = above.casefold().split(), []
    for word in name.split():
        if word.casefold() in left:
            left.remove(word.casefold())
        else:
            own.append(word)
    return " ".join(own)


def _by_own_words(pages: dict[str, CategoryPage]) -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[tuple[str, str], ...]]]:
    """`CategoryTree.kin` and `CategoryTree.also`, by what each page's name adds to the one above it."""
    own = {page.slug: own_words(page.name, pages[page.under].name).casefold() for page in pages.values() if page.under}
    # The pages two steps under each page, by those words: under wall lights "black" are the black outdoor, the black LED, the black glass ones.
    alike: dict[tuple[str, str], list[str]] = {}
    for page in pages.values():
        if own.get(page.slug) and pages[page.under].under:
            alike.setdefault((pages[page.under].under, own[page.slug]), []).append(page.slug)
    kin = {slug: tuple(other for other in slugs if pages[other].under != pages[slug].under) for slugs in alike.values() for slug in slugs}
    also = {
        page.slug: tuple((other, pages[pages[other].under].by) for other in alike.get((page.under, own.get(page.slug, "")), ()) if pages[other].under != page.slug)
        for page in pages.values()
        if own.get(page.slug)
    }
    return {slug: others for slug, others in kin.items() if others}, {slug: others for slug, others in also.items() if others}


def tree_from(payload: Any) -> CategoryTree:
    """The tree of a file's content. A page without a name, with a slug already taken or
    under a page that is not there is left out, and so is all that is under it."""
    if not isinstance(payload, dict):
        return _EMPTY
    try:
        last = int(payload.get("open") or 0)
    except (TypeError, ValueError):
        last = 0
    pages: dict[str, CategoryPage] = {}
    children: dict[str, list[str]] = {}
    by_query: dict[str, str] = {}
    by_department: dict[str, str] = {}
    for item in payload.get("pages") or ():
        if not isinstance(item, dict):
            continue
        slug, name, under = _text(item.get("slug")), _text(item.get("name")), _text(item.get("under"))
        if not slug or not name or slug in pages or (under and under not in pages):
            continue
        try:
            batch = int(item.get("batch") or 0)
        except (TypeError, ValueError):
            batch = 0
        by = _text(item.get("by"))
        proper = item.get("proper") is True or by == "brand"
        page = CategoryPage(
            slug=slug,
            name=name,
            query=_text(item.get("query")),
            under=under,
            by=by,
            # A page is never open before the page it is reached from.
            batch=max(batch or 1, pages[under].batch if under else 1),
            say=_text(item.get("say")) or in_a_sentence(name, proper=proper),
            mass=item.get("mass") is True,
            department=_text(item.get("department")),
            proper=proper,
        )
        pages[slug] = page
        if under:
            children.setdefault(under, []).append(slug)
        if page.query:
            by_query.setdefault(query_key(page.query), slug)
        if page.department:
            by_department.setdefault(page.department, slug)
    moved = payload.get("moved")
    opened: dict[int, date] = {}
    for batch, day in (payload.get("opened") or {}).items() if isinstance(payload.get("opened"), dict) else ():
        try:
            opened[int(batch)] = date.fromisoformat(str(day))
        except ValueError:
            continue
    kin, also = _by_own_words(pages)
    return CategoryTree(
        open=last,
        pages=pages,
        children={slug: tuple(items) for slug, items in children.items()},
        by_query=by_query,
        by_department=by_department,
        moved={_text(old): _text(new) for old, new in moved.items() if _text(old) not in pages and _text(new) in pages} if isinstance(moved, dict) else {},
        opened=opened,
        kin=kin,
        also=also,
    )


def category_tree() -> CategoryTree:
    """The tree, read again only when its file changes; empty when it is missing or
    unreadable: then no page is served and every link leads to its search, as before them."""
    if "tree" in _FOR_TESTS:
        return _FOR_TESTS["tree"]
    path = Path(str(os.environ.get(TREE_ENV) or "").strip() or TREE_PATH)
    try:
        stat = path.stat()
        key = (str(path), stat.st_mtime_ns, stat.st_size)
    except OSError:
        return _EMPTY
    if _CACHE["key"] != key:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            payload = None
        _CACHE.update(key=key, tree=tree_from(payload))
    return _CACHE["tree"]


def set_tree_for_tests(tree: CategoryTree | None) -> None:
    """The tree a test gives; None leaves the site's own file again."""
    if tree is None:
        _FOR_TESTS.pop("tree", None)
    else:
        _FOR_TESTS["tree"] = tree


NO_PAGES = _EMPTY


def is_open(page: CategoryPage, tree: CategoryTree | None = None) -> bool:
    tree = tree if tree is not None else category_tree()
    return 1 <= page.batch <= tree.open


def open_page(slug: str) -> CategoryPage | None:
    """The page at this slug, once its batch is open; at the address of one that moved, the page it moved to (whose own address the
    site then sends to, 301)."""
    tree = category_tree()
    page = tree.pages.get(slug) or tree.pages.get(tree.moved.get(slug, ""))
    return page if page is not None and is_open(page, tree) else None


def open_pages() -> tuple[CategoryPage, ...]:
    """Every open page, a page before those under it."""
    tree = category_tree()
    return tuple(page for page in tree.pages.values() if is_open(page, tree))


def open_children(page: CategoryPage) -> tuple[CategoryPage, ...]:
    tree = category_tree()
    found = (tree.pages[slug] for slug in tree.children.get(page.slug, ()))
    return tuple(child for child in found if is_open(child, tree))


def open_parts(page: CategoryPage) -> tuple[CategoryPage, ...]:
    """The open pages under this one, its own first, then those of two facts that are also part of it (`CategoryTree.also`), each `by` the
    heading it is listed under here."""
    tree = category_tree()
    also = ((tree.pages[slug], by) for slug, by in tree.also.get(page.slug, ()))
    return (*open_children(page), *(replace(other, by=by) for other, by in also if is_open(other, tree)))


def open_kin(page: CategoryPage) -> tuple[CategoryPage, ...]:
    """The open pages that say of another kind what this one says of its own (`CategoryTree.kin`), in the tree's order."""
    tree = category_tree()
    found = (tree.pages[slug] for slug in tree.kin.get(page.slug, ()))
    return tuple(other for other in found if is_open(other, tree))


def path_to(page: CategoryPage) -> tuple[CategoryPage, ...]:
    """The pages from the department down to this one, itself last."""
    tree = category_tree()
    found = [page]
    while found[-1].under and len(found) < 10:
        above = tree.pages.get(found[-1].under)
        if above is None:
            break
        found.append(above)
    return tuple(reversed(found))


def page_path(page: CategoryPage | str) -> str:
    slug = page if isinstance(page, str) else page.slug
    return f"{PREFIX}{quote(slug, safe='-')}/"


# How many products each page's search holds tonight, by the page's slug, as far as this
# process has worked them out (`category_facts` writes it): a page known to have too few is
# not linked in place of a search, nor in the sitemap.
_COUNTS: dict[str, Any] = {"when": None, "counts": {}}


def note_count(slug: str, count: int, when: Any) -> None:
    if _COUNTS["when"] != when:
        _COUNTS.update(when=when, counts={})
    _COUNTS["counts"][slug] = int(count)


def known_count(slug: str) -> int | None:
    return _COUNTS["counts"].get(slug)


def reset_counts_for_tests() -> None:
    _COUNTS.update(when=None, counts={})


def stands(page: CategoryPage) -> bool:
    """Whether a page has enough tonight to be given to Google and linked from the site; a
    department's page always, and a page not counted yet: it was opened having many."""
    if not page.query:
        return True
    count = known_count(page.slug)
    return count is None or count >= KEEP_PRODUCTS


def page_href_of(query: str) -> str | None:
    """The address of the open page that answers this search, or None: the site's links to a
    kind lead there instead of the search, which Google is told not to index."""
    tree = category_tree()
    slug = tree.by_query.get(query_key(query))
    page = tree.pages.get(slug or "")
    if page is None or not is_open(page, tree) or not stands(page):
        return None
    return page_path(page)


def department_href_of(department: str) -> str | None:
    """The address of a department's open page (`data/home_store.json`'s slug), or None."""
    tree = category_tree()
    page = tree.pages.get(tree.by_department.get(department, ""))
    return page_path(page) if page is not None and is_open(page, tree) else None


def indexed_paths(pages: Iterable[CategoryPage] | None = None) -> tuple[str, ...]:
    """The addresses the sitemap lists: every open page with enough products tonight."""
    return tuple(page_path(page) for page in (open_pages() if pages is None else pages) if stands(page))


# The batches opened since Google read the sitemap: each has a list of its own, named in `robots.txt`. Google had read it once by 31 December
# 2026, on the 26th at 13:27 UTC, with 473 addresses (Search Console), so batch 2, opened the day after, was in no list it had read; and it asks
# `robots.txt` every day: an address it does not know there is a list it comes for, where the one it knows waits for its own day.
_TOLD_APART_FROM = 2


def batches_told() -> tuple[int, ...]:
    """The open batches with a list of their own, the first first."""
    return tuple(sorted({page.batch for page in open_pages() if page.batch >= _TOLD_APART_FROM}))


def indexed_paths_of(batch: int) -> tuple[str, ...]:
    """The addresses of one open batch's list; none for a batch that is not open or has no list."""
    return indexed_paths(page for page in open_pages() if page.batch == batch >= _TOLD_APART_FROM)


def newest_first() -> tuple[tuple[CategoryPage, date | None], ...]:
    """Every open page with enough products tonight and the day its batch opened, the batch opened last first (`seo.new_pages_xml`)."""
    tree = category_tree()
    pages = sorted((page for page in open_pages() if stands(page)), key=lambda page: -page.batch)
    return tuple((page, tree.opened.get(page.batch)) for page in pages)


def told_first(path: Path | None = None) -> frozenset[str]:
    """The slugs of `data/feed_first.json`; none when it is missing or cannot be read."""
    try:
        held = json.loads((path or FIRST_PATH).read_text(encoding="utf-8"))
        return frozenset(_text(slug) for slug in held["slugs"])
    except (OSError, ValueError, KeyError, TypeError):
        return frozenset()


def pages_to_tell() -> tuple[tuple[CategoryPage, date | None], ...]:
    """What the feed whose hub is told of our pages holds (`seo.new_pages_xml`): the ones search engines have not read that a search is
    most likely to find, since Google reads some forty of ours a day and takes about half of them from it; every open page, as
    `newest_first`, while few of those are left."""
    every, wanted = newest_first(), told_first()
    chosen = tuple(pair for pair in every if pair[0].slug in wanted)
    return chosen if len(chosen) >= FIRST_LEAST else every
