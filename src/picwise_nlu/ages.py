"""For whom, by their age, in a search: "toys for 3 year old", "lego age 5", "gifts for 40 year old woman" (31 December 2026).

A title hardly ever says an age, and its words were asked of the titles one by one: "3 year old toys" showed one figure, of "The Great Old One",
"paw patrol 3 year old" asked "Did you mean: pan?", "gifts for 3 year old girl" found nothing. The age is set aside whole and said back, as a
delivery is (`shop_talk`). A child's says too that a thing made for both is wanted in its child's kind: "bike for 6 year old" had shown a
mountain bike of 27 inches and an electric one. Of clothes and shoes "age 5" is a size and stays (`sizes`).
"""
from __future__ import annotations

import re

from .concept_understanding import kinds_worn, understand_product_query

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


def without_an_age(query: str) -> tuple[str, str]:
    """A normalised search without the age it is for, and that age as it was typed ("3 year old"); the search itself and "" where it says none,
    where the age is a size, or where nothing else is asked."""
    found = _AN_AGE_RE.search(query)
    if found is None:
        return query, ""
    before, after = query[: found.start()].strip(), query[found.end() :].strip()
    # "Toys for 5 year old boy": for the boy still.
    left = " ".join(part for part in (before, "for" if found[1] and after else "", after) if part)
    if not re.search(r"[^\W\d_]{2}", left):
        return query, ""
    said = found[2]
    concept = understand_product_query(left).concept_id
    if concept in kinds_worn() and re.match(r"age", said):
        return query, ""
    number = int(re.search(r"\d{1,2}", said)[0])
    years = number // 12 if re.search(r"(?<![a-z])(?:months?|mths?|mth)", said) else number
    if years <= _A_CHILD_UNTIL and (concept in kinds_worn() or concept in _FOR_BOTH) and not _A_CHILD_S & set(left.split()):
        left = f"kids {left}"
    return left, said
