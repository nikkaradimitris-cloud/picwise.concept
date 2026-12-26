"""A search whose words fit several kinds: the largest kind's products, and the others to choose from (26 December 2026).

"Samsung galaxy" fits smartphones, tablets, laptops and earphones, "rtx 5070" graphics cards and the computers that have
one, "switch" a network, a KVM or a video switch. PicWise asks which, and does not list them together (17 October 2026,
`search_selection._head_names_several_kinds`); but it asked in a sentence, with nothing to press and no product. Now the
page shows the products of the largest of them, says as what the search was read, and asks above them with a link to each
of the others, as it does for a general kind ("What kind of cable?", the owner, 28 October 2026).

A gift is not a kind at all: "gifts for men" asked between "health & beauty" and "birthday gifts". It is answered the
same way, with searches for what people give, for her, for him, for a child or for anyone.

A choice is offered only when its search finds products and leaves none of its words out.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from typing import Any

# At most so many searches are tried for one page, about a tenth of a second each, and so many offered.
_TRIED = 7
_OFFERED = 5

_GIFT = frozenset("gift gifts present presents giftset".split())
_FOR_HER = frozenset(
    "her women womens woman ladies lady mum mums mother mothers mom wife girlfriend sister nan nana gran grandma daughter "
    "auntie aunt fiancee bridesmaid bridesmaids".split()
)
_FOR_HIM = frozenset("him men mens man gents dad dads father fathers husband boyfriend brother grandad granddad son uncle groomsmen".split())
_FOR_A_CHILD = frozenset("kids kid children childrens child boys boy girls girl toddler toddlers teenager teenagers teenage teen teens".split())
# What else a search for a gift says, and says nothing of what the gift is.
_OF_AN_OCCASION = frozenset(
    "a an the my for to of and or in uk best good great nice perfect unusual unique cool cheap luxury small little ideas idea "
    "birthday christmas xmas valentine valentines anniversary day secret santa stocking filler fillers wedding engagement "
    "new year mothers fathers easter thank you leaving housewarming present presents".split()
)
_GIVEN = {
    "her": ("necklace for women", "perfume gift set for women", "earrings for women", "womens watch", "womens bracelet", "handbag"),
    "him": ("mens watch", "aftershave gift set", "wallet", "mens bracelet", "mens necklace", "mens hoodie"),
    "child": ("toys", "board games", "jigsaw puzzles", "lego"),
    "anyone": ("perfume gift set", "necklace", "watch", "board games", "jigsaw puzzles", "wallet"),
}


def gift_searches(query: str) -> tuple[str, ...]:
    """What a search for a gift may mean, as searches; none for a search that says what the gift is ("golf gifts",
    "personalised gift for dad"), which is answered by its own words."""
    words = re.findall(r"[a-z]+", str(query or "").lower().replace("'", "").replace("\u2019", ""))
    if not _GIFT & set(words) or not set(words) <= _GIFT | _FOR_HER | _FOR_HIM | _FOR_A_CHILD | _OF_AN_OCCASION:
        return ()
    said = set(words)
    if said & {"mothers", "fathers"} and "day" in said:
        said -= {"day"}
    whom = [whom for whom, names in (("her", _FOR_HER), ("him", _FOR_HIM), ("child", _FOR_A_CHILD)) if said & names]
    return _GIVEN[whom[0] if len(whom) == 1 else "anyone"]


def _words(text: str) -> set[str]:
    return {word[:-1] if len(word) > 3 and word.endswith("s") else word for word in re.findall(r"[^\W_]+", text.lower())}


def searches_of_kinds(query: str, families: Iterable[str]) -> tuple[str, ...]:
    """The search for each kind a search's words fit: "samsung galaxy" and "tablet" make "samsung galaxy tablet";
    "network switch" already says "switch"."""
    asked = " ".join(str(query or "").split())
    found: list[str] = []
    for family in families:
        name = " ".join(str(family or "").split())
        if name:
            found.append(name if _words(asked) <= _words(name) else f"{asked} {name}")
    return tuple(dict.fromkeys(found))


def _priced(text: str, low: float | None, high: float | None) -> str:
    """A choice with the price the search has, in words the search reads (`price_words`)."""
    pounds = lambda amount: f"£{float(amount):,.0f}" if float(amount).is_integer() else f"£{float(amount):,.2f}"  # noqa: E731
    if low is not None and high is not None:
        return f"{text} {pounds(low)} to {pounds(high)}"
    if high is not None:
        return f"{text} under {pounds(high)}"
    return f"{text} over {pounds(low)}" if low is not None else text


def largest_kind_first(
    resolution: Any,
    query: str,
    resolve: Callable[[str], Any],
    *,
    searches: Sequence[str],
    low: float | None = None,
    high: float | None = None,
) -> Any:
    """`resolution`, a search answered with no products, or the answer of the first of `searches` that has some, told as
    the search typed, with the rest that have some to choose from."""
    held: list[tuple[str, Any]] = []
    for text in searches[:_TRIED]:
        answer = resolve(text)
        if answer.provider_feed_selected_products and answer.provider_feed_price_first and not answer.provider_feed_unmatched_query_terms:
            held.append((text, answer))
        if len(held) == _OFFERED:
            break
    if not held:
        return resolution
    text, first = held[0]
    return replace(
        first,
        raw_query=resolution.raw_query,
        display_query=resolution.display_query,
        # The heading says what is shown: "Results for: samsung galaxy ... Understood as: samsung galaxy smartphone".
        understood_concept_name=text,
        understood_by_correction=True,
        kind_choices=tuple(_priced(choice, low, high) for choice, _answer in held) if len(held) > 1 else (),
        kind_choices_name=str(resolution.display_query or query).strip() if len(held) > 1 else "",
        reason_codes=tuple(sorted(set(first.reason_codes) | {"largest_of_several_kinds"})),
    )
