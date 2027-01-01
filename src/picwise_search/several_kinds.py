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
from html import unescape
from typing import Any

from picwise_nlu.concept_understanding import understand_product_query
from picwise_nlu.product_nouns import product_nouns, words_of as _words

from .ages import child_asked_for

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
_FOR_A_BABY = frozenset("baby babies newborn newborns christening baptism".split())
# A day that is a day of gifts, asked for alone too: "valentines", "mothers day", "galentines ideas".
_FOR_A_LOVE = frozenset("valentine valentines anniversary romantic couple couples".split())
_FOR_A_HOME = frozenset("housewarming home wedding".split())
_FOR_SOMEBODY = frozenset("teacher teachers leaving thank friend friends colleague colleagues coworker boss host hostess".split())
# What else a search for a gift says, and says nothing of what the gift is.
_OF_AN_OCCASION = frozenset(
    "a an the my for to of and or in uk best good great nice perfect unusual unique cool cheap luxury small little ideas idea "
    "birthday christmas xmas day secret santa stocking filler fillers engagement galentine galentines shower retirement graduation "
    "new year mothers fathers easter you present presents family parents someone everyone anyone everything who has have last minute special lovely".split()
)
_GIVEN = {
    "her": ("perfume gift set for women", "necklace for women", "womens watch", "earrings for women", "womens bracelet", "handbag"),
    "him": ("aftershave gift set", "mens watch", "wallet", "mens bracelet", "mens necklace", "mens hoodie"),
    "child": ("toys", "board games", "jigsaw puzzles", "lego"),
    "baby": ("baby comforter", "soft toys", "baby clothes", "baby blanket"),
    "love": ("perfume gift set", "necklace for women", "mens watch", "womens watch", "earrings for women", "wallet"),
    "home": ("table lamp", "wine glasses", "coffee machine", "mirror", "rug", "mug"),
    "somebody": ("mug", "hip flask", "jewellery box", "jigsaw puzzles", "board games", "soft toys"),
    "anyone": ("perfume gift set", "necklace", "watch", "board games", "jigsaw puzzles", "wallet"),
}
_WHOM = (("her", _FOR_HER), ("him", _FOR_HIM), ("child", _FOR_A_CHILD))
_WHAT_FOR = (("baby", _FOR_A_BABY), ("home", _FOR_A_HOME), ("love", _FOR_A_LOVE), ("somebody", _FOR_SOMEBODY))
_SAID_OF_A_GIFT = _GIFT | _FOR_HER | _FOR_HIM | _FOR_A_CHILD | _FOR_A_BABY | _FOR_A_LOVE | _FOR_A_HOME | _FOR_SOMEBODY | _OF_AN_OCCASION


def _asks_for_a_gift(said: set[str]) -> bool:
    """Does the search say that it is for a gift: by the word, by a day of gifts alone, or by "something for dad"?"""
    if said & _GIFT:
        return True
    if "something" in said:
        return bool(said & (_FOR_HER | _FOR_HIM | _FOR_A_CHILD))
    return bool(said & {"valentine", "valentines", "galentine", "galentines"}) or ("day" in said and bool(said & {"mothers", "fathers"}))


def gift_searches(query: str) -> tuple[str, ...]:
    """What a search for a gift may mean, as searches; none for a search that says what the gift is ("golf gifts",
    "personalised gift for dad"), which is answered by its own words."""
    # An "18th birthday gift" is a birthday's.
    text = re.sub(r"(?<!\w)\d{1,3}(?:st|nd|rd|th)(?!\w)", " ", str(query or "").lower())
    said = set(re.findall(r"[a-z]+", text.replace("'", "").replace("\u2019", "")))
    if not _asks_for_a_gift(said) or not said <= _SAID_OF_A_GIFT | {"something"}:
        return ()
    whom = [whom for whom, names in _WHOM if said & names]
    if said & {"galentine", "galentines"}:
        whom = ["her"]
    if len(whom) == 1 and not said & _FOR_A_BABY:
        return _GIVEN[whom[0]]
    return _GIVEN[next((what for what, names in _WHAT_FOR if said & names), "anyone") if len(whom) != 2 else "anyone"]


def asked_for_a_gift(query: str) -> str:
    """What the page asks above a gift's choices: "What kind of gifts for men?" (""); of "valentines" or "something for dad",
    which are no kind, what is looked for."""
    return "" if _GIFT & set(re.findall(r"[a-z]+", str(query or "").lower())) else "What are you looking for?"


def names_of(families: Iterable[str]) -> tuple[str, ...]:
    """The kinds' names as a page may say them: a shop's path of shelves ("home/storage/phones") is none, and one kind is
    named once ("bracelet", "bracelets")."""
    found: dict[tuple[str, ...], str] = {}
    for family in families:
        name = " ".join(unescape(str(family or "")).split())
        if name and not re.search(r"[/>|]", name):
            found.setdefault(_words(name), name)
    return tuple(found.values())


def searches_of_kinds(query: str, families: Iterable[str]) -> tuple[str, ...]:
    """The search for each kind a search's words fit: "samsung galaxy" and "tablet" make "samsung galaxy tablet";
    "network switch" already says "switch"."""
    asked = " ".join(str(query or "").split())
    return tuple(name if set(_words(asked)) <= set(_words(name)) else f"{asked} {name}" for name in names_of(families))


# A name made of the word before the search's own that the search reads as no kind needs so many products to be offered:
# "kvm switch", 76 of them, is one; "silent bathroom", three extractor fans, is not.
_ENOUGH = 8


# What a thing is made of, printed with, cut or used for, though Google's list has it as a thing of its own too: "leopard print", "acacia
# wood", "cushion cut" and "wire stripping" had ended on an empty page with their dresses, sideboards, rings and pliers in stock (looks 192
# and 193, 30 December 2026). Only beside another word: "climbing" alone is no plant's arch.
_SAID_OF_THINGS = frozenset("print pattern wood leather living player cut neck link cooking cutting lifting stripping".split())


def _is_a_thing(asked: Sequence[str]) -> bool:
    """Whether the last word of a search names a thing of its own ("umbrella", "usb hub"), and not what is said of one ("leopard print")."""
    return bool(asked) and asked[-1] in product_nouns() and not (len(asked) > 1 and asked[-1] in _SAID_OF_THINGS)


def _is_offered(text: str, query: str, answer: Any) -> bool:
    """Whether a choice names something to look for: a kind ("coffee machine"), a part of the kind asked ("pendant light"
    of "light"), the search's own words with a kind's ("rtx 5070 laptop"), or a name enough products have. "Umbrella" is a
    thing of its own: a garden table with a hole for one is no umbrella, unless a shelf of them is sold by that word."""
    asked = " ".join(str(query or "").lower().split())
    enough = int(getattr(answer, "provider_feed_total_count", 0) or 0) >= _ENOUGH
    if not set(_words(asked)) <= set(_words(text)) or text.lower().startswith(f"{asked} "):
        return enough or not _is_a_thing(_words(asked))
    read = understand_product_query(text)
    if read.concept_id and (not read.filters or read.concept_id == understand_product_query(asked).concept_id):
        return True
    return not read.concept_id and enough


def asks_between(query: str, families: Iterable[str], unmatched: Sequence[str]) -> tuple[str, ...]:
    """The kinds the page names when it can offer none of them ("grill rack", "storage rack"); none where a word of the
    search is in no product ("roof box": "ec box", a fan), nor for a thing of its own ("umbrella": garden furniture)."""
    names, asked = names_of(families), _words(query)
    of_its_name = any(set(asked) <= set(_words(name)) for name in names)
    if unmatched or not asked or (_is_a_thing(asked) and not of_its_name):
        return ()
    return names


def _priced(text: str, low: float | None, high: float | None) -> str:
    """A choice with the price the search has, in words the search reads (`price_words`)."""
    pounds = lambda amount: f"£{float(amount):,.0f}" if float(amount).is_integer() else f"£{float(amount):,.2f}"  # noqa: E731
    if low is not None and high is not None:
        return f"{text} {pounds(low)} to {pounds(high)}"
    if high is not None:
        return f"{text} under {pounds(high)}"
    return f"{text} over {pounds(low)}" if low is not None else text


# Which searches have products, by the catalogue they were asked of: the same until the next one is loaded, and five or six
# searches to work out, up to a second. Only the words are kept; the products are asked for each time.
_KEPT: dict[tuple[Any, ...], tuple[str, ...]] = {}
_MOST_KEPT = 500


def _found(answer: Any) -> bool:
    return bool(answer.provider_feed_selected_products and answer.provider_feed_price_first and not answer.provider_feed_unmatched_query_terms)


def _left_out_no_word(query: str, answer: Any) -> bool:
    """Whether no word of the search is said by a few of its products alone, fewer than one in ten: "super mario 3 hat" was 456 hats, one of
    them Mario's, and the page of "super mario 3" (look 202, 31 December 2026). A word of the kind's own name may be: of the sixteen gilets
    of "golf vest fleece vest" one is of fleece."""
    asked, total = set(_words(query)), int(getattr(answer, "provider_feed_total_count", 0) or 0)
    return all(10 * count >= total or asked.isdisjoint(_words(word)) for word, count in getattr(answer, "provider_feed_partially_matched_terms", ()) or ())


def _is_the_maker_s(query: str, answer: Any) -> bool:
    """Whether the products an answer opens with are made by the maker a search opens with: of "intel core i5" the processors, and not the
    laptops with one."""
    asked = _words(query)
    makers = [_words(str(product.get("brand") or "")) for product in answer.provider_feed_selected_products]
    return len(asked) > 1 and 2 * sum(bool(maker) and asked[: len(maker)] == maker for maker in makers) > len(makers)


def _first_kind_first(query: str, held: list[tuple[str, Any]]) -> list[tuple[str, Any]]:
    """The kinds with their products, in the order they are offered: the maker's own first, then as the shops have rows of them. A kind of one
    product or two gives the first place to one of four times as many: one pair of shoes in seventy sizes had come before the twelve games
    of "super mario", one jumper before the seven scents of "bad boy" (31 December 2026)."""
    order = sorted(held, key=lambda pair: not _is_the_maker_s(query, pair[1]))
    many = lambda pair: int(getattr(pair[1], "provider_feed_total_count", 0) or 0)  # noqa: E731
    most = max(order, key=many, default=None)
    if most is not None and many(order[0]) <= 2 and many(most) >= 4 * many(order[0]):
        order.remove(most)
        order.insert(0, most)
    return order


def largest_kind_first(
    query: str,
    resolve: Callable[[str], Any],
    *,
    searches: Sequence[str],
    meant: bool = False,
    ask: str = "",
    low: float | None = None,
    high: float | None = None,
    catalogue: Any = None,
) -> Any | None:
    """The answer of the first of `searches` that has products, told as the search typed, with the rest that have some to
    choose from, under `ask` or "What kind of ...?"; None when none has. `meant`: the searches are what people look for
    by a word of their own, not the names the products gave (`_is_offered`). `catalogue`: which one is asked, when known."""
    # Searches that are meant are the same whatever name asked for them: "home furniture" finds what "furniture" kept.
    # What has something for a child of two is kept apart from what has something for anybody.
    key = (catalogue, "" if meant else query, tuple(searches), low, high, child_asked_for())
    offered = _KEPT.get(key) if catalogue is not None else None
    first = resolve(offered[0]) if offered else None
    if offered is None or (first is not None and not _found(first)):
        held: list[tuple[str, Any]] = []
        for text in searches[:_TRIED]:
            answer = resolve(text)
            if _found(answer) and (meant or (_left_out_no_word(query, answer) and _is_offered(text, query, answer))):
                held.append((text, answer))
            if len(held) == _OFFERED:
                break
        if not meant:
            held = _first_kind_first(query, held)
        offered, first = tuple(text for text, _answer in held), held[0][1] if held else None
        if catalogue is not None:
            if len(_KEPT) >= _MOST_KEPT:
                _KEPT.clear()
            _KEPT[key] = offered
    if first is None:
        return None
    several = len(offered) > 1
    return replace(
        first,
        raw_query=query,
        display_query=query,
        # The heading says what is shown: "Results for: samsung galaxy ... Understood as: samsung galaxy smartphone".
        understood_concept_name=offered[0],
        understood_by_correction=True,
        kind_choices=tuple(_priced(choice, low, high) for choice in offered) if several else (),
        kind_choices_name=(ask or query.strip()) if several else "",
        reason_codes=tuple(sorted(set(first.reason_codes) | {"largest_of_several_kinds"})),
    )
