"""From a search's results to the page of its kind: all of them, and the kinds within it (28 December 2026).

A search shows four products and "More"; the page of the same kind (`category_pages`) shows all of them by type, colour,
material, maker and price, with what they cost. Until now nothing on a search led there. Under the results of "grey sofa"
stand "All grey sofas" and "All sofas"; under those of "sofa" "All sofas" and its largest parts.

A page is found by the search's words, whatever their order and number ("sofas grey"), else by the kind the search was
read as ("l shaped sofa": sofas). Only pages that are open and have enough products tonight are linked.

A search that finds nothing leads on too, instead of ending there (31 December 2026): of a kind that no shop here has ("washing machine",
"tumble dryer"), to its department; any other, to them all. One in five of the first searches a newspaper's reader would make ends so.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from html import escape
from pathlib import Path

from picwise_nlu.product_concepts import get_product_concepts_by_id

from .category_pages import CategoryPage, CategoryTree, category_tree, is_open, known_count, open_children, page_path, stands

_PARTS = 5
_DEPARTMENTS = Path(__file__).resolve().parents[2] / "data" / "home_departments.json"
_TABLE: dict[str, object] = {"tree": None, "pages": {}}


def _one(word: str) -> str:
    if re.search(r"(?:ss|ch|sh|x)es$", word):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _key(words: str) -> tuple[str, ...]:
    """"Grey sofas", "sofa grey" and "grey sofa" are one search."""
    plain = re.findall(r"[a-z0-9.]+", str(words or "").casefold().replace("'", "").replace("\u2019", ""))
    return tuple(sorted({_one(word) for word in plain}))


def _pages_by_words(tree: CategoryTree) -> dict[tuple[str, ...], CategoryPage]:
    if _TABLE["tree"] is not tree:
        found: dict[tuple[str, ...], CategoryPage] = {}
        for page in tree.pages.values():
            if page.query and is_open(page, tree):
                found.setdefault(_key(page.query), page)
        for page in tree.pages.values():
            if not page.query and is_open(page, tree):
                # "Computers & tech": the department of "computers" and of "tech".
                for part in page.name.split(" & "):
                    found.setdefault(_key(part), page)
        _TABLE.update(tree=tree, pages=found)
    return _TABLE["pages"]  # type: ignore[return-value]


def page_of_search(query: str, concept_id: str = "") -> CategoryPage | None:
    """The open page of the products a search asks for, else of their kind, else None."""
    pages = _pages_by_words(category_tree())
    concept = get_product_concepts_by_id().get(str(concept_id or ""))
    for words in (query, *(concept.english[:1] if concept is not None else ())):
        page = pages.get(_key(words)) if _key(words) else None
        if page is not None and stands(page):
            return page
    return None


def browse_html(query: str, concept_id: str = "") -> str:
    """The links under a search's results, or "" when its kind has no page."""
    page = page_of_search(query, concept_id)
    if page is None:
        return ""
    links = [(f"All {page.said}", page)]
    parts = [part for part in open_children(page) if stands(part)]
    above = category_tree().pages.get(page.under) if page.under else None
    if not parts and above is not None:
        links.append((f"All {above.said}", above))
        parts = [part for part in open_children(above) if stands(part) and part is not page]
    links += _largest(parts)
    return _nav(f"Browse {(above if above is not None and len(links) > 1 and links[1][1] is above else page).said}", links)


@lru_cache(maxsize=1)
def _department_of_a_kind() -> dict[str, str]:
    listed = json.loads(_DEPARTMENTS.read_text(encoding="utf-8"))["kinds"]
    return {str(kind["kind"]): slug for slug, kinds in listed.items() for kind in kinds}


def browse_department_html(concept_id: str) -> str:
    """Where a search goes on whose kind none of the shops has: its department's page and the largest parts of it; "" when the kind is of
    no department with an open page."""
    tree = category_tree()
    page = tree.pages.get(tree.by_department.get(_department_of_a_kind().get(str(concept_id or ""), ""), ""))
    if page is None or not is_open(page, tree) or not stands(page):
        return ""
    return _nav(f"Browse {page.said}", [(f"All {page.said}", page), *_largest([part for part in open_children(page) if stands(part)])])


def browse_departments_html() -> str:
    """The open departments, for a search of which nothing is known."""
    tree = category_tree()
    pages = [tree.pages[slug] for slug in tree.by_department.values() if is_open(tree.pages[slug], tree)]
    return _nav("Browse by department", [(page.name, page) for page in pages]) if pages else ""


def _largest(parts: list[CategoryPage]) -> list[tuple[str, CategoryPage]]:
    return [(part.name, part) for part in sorted(parts, key=lambda part: -(known_count(part.slug) or 0))[:_PARTS]]


def _nav(heading: str, links: list[tuple[str, CategoryPage]]) -> str:
    chips = "".join(f'<a class="pw-kind-choice" href="{page_path(part)}">{escape(words)}</a>' for words, part in links)
    return (
        f'<nav class="pw-kind-choices pw-browse" aria-label="{escape(heading, quote=True)}">'
        f'<span class="pw-kind-choices-ask">{escape(heading)}</span>{chips}</nav>'
    )
