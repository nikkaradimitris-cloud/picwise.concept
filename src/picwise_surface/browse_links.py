"""From a search's results to the page of its kind: all of them, and the kinds within it (28 December 2026).

A search shows four products and "More"; the page of the same kind (`category_pages`) shows all of them by type, colour,
material, maker and price, with what they cost. Until now nothing on a search led there. Under the results of "grey sofa"
stand "All grey sofas" and "All sofas"; under those of "sofa" "All sofas" and its largest parts.

A page is found by the search's words, whatever their order and number ("sofas grey"), else by the kind the search was
read as ("l shaped sofa": sofas). Only pages that are open and have enough products tonight are linked.
"""
from __future__ import annotations

import re
from html import escape

from picwise_nlu.product_concepts import get_product_concepts_by_id

from .category_pages import CategoryPage, CategoryTree, category_tree, is_open, known_count, open_children, page_path, stands

_PARTS = 5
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
    parts.sort(key=lambda part: -(known_count(part.slug) or 0))
    links += [(part.name, part) for part in parts[:_PARTS]]
    heading = f"Browse {(above if above is not None and len(links) > 1 and links[1][1] is above else page).said}"
    chips = "".join(f'<a class="pw-kind-choice" href="{page_path(part)}">{escape(words)}</a>' for words, part in links)
    return (
        f'<nav class="pw-kind-choices pw-browse" aria-label="{escape(heading, quote=True)}">'
        f'<span class="pw-kind-choices-ask">{escape(heading)}</span>{chips}</nav>'
    )
