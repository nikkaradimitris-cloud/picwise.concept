"""For whom, by their age, in a search: "toys for 3 year old", "lego age 5", "gifts for 40 year old woman" (31 December 2026).

A title hardly ever says an age, and its words were asked of the titles one by one: "3 year old toys" showed one figure, of "The Great Old One",
"paw patrol 3 year old" asked "Did you mean: pan?", "gifts for 3 year old girl" found nothing. The age is set aside whole and said back, as a
delivery is (`shop_talk`). A child's says too that a thing made for both is wanted in its child's kind: "bike for 6 year old" had shown a
mountain bike of 27 inches and an electric one. Of clothes and shoes "age 5" is a size and stays (`sizes`).

One toy in seven says in its shop's own description from what age it is ("Ages 3+", "not suitable for children under 36 months"; look of 31
December). A child's age is asked of them (`suited_to_the_age`): where enough say that they suit it, those are the answer; else only what says it is
for older children is left out.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Any

from picwise_nlu.concept_understanding import kinds_worn, understand_product_query

_NUMBERS = r"\d{1,2}(?: (?:to |and |or )?\d{1,2})?"
_AND_OVER = r"(?: (?:and (?:over|up|above|older)|plus))?"
_YEARS_OLD = rf"{_NUMBERS} ?(?:(?:years?|yrs?|months?|mths?|mth) ?olds?|yo)"
# "Ice age 5" and "dragon age 2" are a film and a game.
_AGED = rf"(?:(?<!ice )(?<!dragon )(?<!stone )(?<!iron )(?<!bronze )(?<!golden )(?<!new )(?<!space )(?<!of )age|ages|aged) (?:of |from )?{_NUMBERS}(?: (?:years?|yrs?|months?|mths?))?"
_AN_AGE_RE = re.compile(rf"(?<!\w)(for )?(?:(?:a|an|my|our|the) )?((?:{_YEARS_OLD}|{_AGED}){_AND_OVER})(?!\w)")
# Made for the grown and for children alike, beside what is worn; a toy, a game or a puzzle is a child's as it is.
_FOR_BOTH = frozenset({"bicycle", "scooter", "helmet", "desk", "chair", "bed", "headphones", "golf_clubs", "life_jacket", "sleeping_bag", "bed_linen", "wardrobe"})
_A_CHILD_S = frozenset("kids kid children childrens child boy boys girl girls toddler toddlers baby babies junior juniors youth nursery".split())
_A_CHILD_UNTIL = 12


# A boy or a girl of such an age is given what a man or a woman is.
_GROWN_FROM = 16
_GROWN = {"boy": "man", "boys": "men", "girl": "woman", "girls": "women"}
_GIFT_RE = re.compile(r"(?<!\w)(?:gifts?|presents?)(?!\w)")


def without_an_age(query: str) -> tuple[str, str, int | None]:
    """A normalised search without the age it is for, that age as it was typed ("3 year old") and in years; the search itself, "" and None where
    it says none, where the age is a size, or where nothing else is asked."""
    found = _AN_AGE_RE.search(query)
    if found is None:
        return query, "", None
    before, after = query[: found.start()].strip(), query[found.end() :].strip()
    # "Toys for 5 year old boy": for the boy still.
    left = " ".join(part for part in (before, "for" if found[1] and after else "", after) if part)
    if not re.search(r"[^\W\d_]{2}", left):
        return query, "", None
    said = found[2]
    concept = understand_product_query(left).concept_id
    if concept in kinds_worn() and re.match(r"age", said):
        return query, "", None
    number = int(re.search(r"\d{1,2}", said)[0])
    years = number // 12 if re.search(r"(?<![a-z])(?:months?|mths?|mth)", said) else number
    if years <= _A_CHILD_UNTIL and (concept in kinds_worn() or concept in _FOR_BOTH) and not _A_CHILD_S & set(left.split()):
        left = f"kids {left}"
    elif years >= _GROWN_FROM and _GIFT_RE.search(left):
        left = " ".join(_GROWN.get(word, word) for word in left.split())
    return left, said, years


_NOT_OF_AN_AGE = r"(?! ?(?:warranty|guarantee|of|ago|in|experience))"
_FROM_AN_AGE = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bages?d?:?\s*(?:range|group)?:?\s*(?:from|for)?\s*(?P<from>\d{1,2})\s*(?:-|\u2013|to)\s*(?P<to>\d{1,2})(?!\d|\s?m)",
        r"\bages?d?:?\s*(?:range|group)?:?\s*(?:from|for)?\s*(?P<from>\d{1,2})\s*(?:\+|plus\b|and (?:up|over|above|older)|years?\b)",
        r"(?<![\w.])(?P<from>\d{1,2})\s?(?:-|\u2013|to)\s?(?P<to>\d{1,2})\s?(?:years?|yrs?)\b" + _NOT_OF_AN_AGE,
        r"(?<![\w.])(?P<from>\d{1,2})\s?\+\s?(?:years?|yrs?)\b" + _NOT_OF_AN_AGE,
        r"(?<![\w.])(?P<from>\d{1,2})\s?(?:years?|yrs?)\s?(?:\+|plus\b|and (?:up|over|above|older))",
        r"\b(?:over|from|above|children of|aged|at least)\s(?P<from>\d{1,2})\s?(?:years?|yrs?)\b" + _NOT_OF_AN_AGE,
        r"\b(?:under|below|younger than)\s(?P<from>\d{1,2})\s?(?:years?|yrs?)\b",
        r"\b(?:under|below)\s(?P<months>\d{2})\s?months?\b",
        r"(?<![\w.])(?P<months>\d{1,2})\s?(?:months?|m)\s?\+",
    )
)


@lru_cache(maxsize=8192)
def said_ages(text: str) -> tuple[int, int | None] | None:
    """From what age a thing is, and to what, by its shop's own words; None where they say none. Of two ages said the older one holds: "Ages 8+.
    Not suitable for children under 36 months"."""
    youngest, oldest = [], []
    for pattern in _FROM_AN_AGE:
        for found in pattern.finditer(text or ""):
            groups = found.groupdict()
            start = int(groups["months"]) // 12 if groups.get("months") else int(groups["from"])
            if start <= 18:
                youngest.append(start)
                if groups.get("to") and start < int(groups["to"]) <= 18:
                    oldest.append(int(groups["to"]))
    return (max(youngest), max(oldest) if oldest and max(oldest) > max(youngest) else None) if youngest else None


def _suits(said: tuple[int, int | None], years: int) -> bool:
    """A toy from 3 is for one of 3 to 8, no gift for one of 12."""
    start, end = said
    return start <= years <= (end if end is not None else 2 * start + 2)


# So many that say they suit it are an answer of their own.
_ENOUGH = 8


class _Asked:
    """A child's age that is asked for, and the products found to say that they suit it."""

    def __init__(self, years: int) -> None:
        self.years = years
        self.suited: set[tuple[str, str]] = set()

    def said_by(self, shown: list[dict[str, Any]]) -> bool:
        """Do the products a page shows all say so? Of the kinds tried for one search each has an answer of its own."""
        return bool(shown) and all((str(product.get("provider_key") or ""), str(product.get("provider_product_id") or "")) in self.suited for product in shown)


_FOR_AN_AGE: ContextVar[_Asked | None] = ContextVar("picwise_answer_for_an_age", default=None)


@contextmanager
def for_an_age(years: int | None) -> Iterator[_Asked | None]:
    """The answers made inside are for a child of so many years; what is given back knows then which products say that they suit it."""
    asked = _Asked(years) if years is not None and years <= _A_CHILD_UNTIL else None
    token = _FOR_AN_AGE.set(asked)
    try:
        yield asked
    finally:
        _FOR_AN_AGE.reset(token)


def suited_to_the_age(products: list[Any]) -> list[Any]:
    """The products of an answer that suit the child's age it is for (`for_an_age`); all of them where no age is asked."""
    asked = _FOR_AN_AGE.get()
    if asked is None or not products:
        return products
    said = [said_ages(f"{product.title}. {(product.raw if isinstance(product.raw, dict) else {}).get('description') or ''}") for product in products]
    suited = [product for product, ages in zip(products, said) if ages is not None and _suits(ages, asked.years)]
    if len(suited) >= _ENOUGH:
        asked.suited.update((str(product.provider_key or "").strip(), str(product.provider_product_id or "").strip()) for product in suited)
        return suited
    return [product for product, ages in zip(products, said) if ages is None or ages[0] <= asked.years]
