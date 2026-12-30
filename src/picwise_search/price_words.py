"""A price written in a search: "laptop under £300", "£100 to £200 watch" (26 December 2026).

Shoppers write what they can spend in the search box. Until now those words were words to find: "laptop under £300"
answered nothing ("not under"), "trainers under £50" a shoe called "Under Armour", "£500 laptop" four laptops of £2,000
with a 500 in their names. Now the price leaves the words and narrows the answer as the price bar does
(docs/PICWISE_DECISION_CONTRACT.md, "The price bar"): "laptop under £300" is the search "laptop", up to £300.

A number is read as a price only when it surely is one:

- with a pound sign, or the word pounds, quid or GBP beside it ("pounds" of a dumbbell or a weighted blanket are weight);
- without any of them only after words a limit follows ("under 300", "less than 300", "between 300 and 500"), twenty or
  more, with nothing after it or a word that starts something else; never before a unit ("under 100 cm"), and never below
  a hundred for a thing with a screen ("tv under 50" is inches).

"Around £400" is a fifth below to a fifth above; a price alone ("£500 laptop") is the most the shopper will pay. The page
says the prices it read in its heading and on its bar, where they are changed with a finger.
"""
from __future__ import annotations

import re
from typing import NamedTuple


class Asked(NamedTuple):
    """A search without its price, and the price: from `low`, up to `high`; None where none was written."""

    words: str
    low: float | None
    high: float | None


_NUMBER = r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d{1,7}(?:\.\d{1,2})?"
_NAME = r"pounds?|quid|gbp"


def _amount(name: str, *, first_of_two: bool = False) -> str:
    """One amount: its sign before it, the number, "k" for thousands, its sign or its name after it. A number that a
    unit, an inch mark or more digits follow is not one; "-200" may follow only the first of two ("£100-200")."""
    follows = "" if first_of_two else r"-\d|"
    return (
        rf"(?:(?P<{name}sign>£|gbp\b)\s?)?(?<![\d.,/])(?P<{name}>{_NUMBER})(?P<{name}k>k)?"
        rf"(?:\s?(?P<{name}after>£|(?:{_NAME})\b))?(?![\w%\"”/]|[.,]\d|{follows}-?(?:inch|in|cm|mm|m|ft|kg|g|ml|l)\b)"
    )


_LESS = (
    r"under|below|beneath|less than|lower than|cheaper than|(?:no|not) more than|not over|no higher than|up ?to"
    r"|(?:a |my )?(?:max(?:imum)? )?budget(?: of| is| under| up to| max)?"
)
# These words limit other things too ("max 90" is a Nike shoe, "within 24 hours"): only beside a pound sign or its name.
_LESS_WITH_POUNDS = r"at most|max(?:imum)?(?: price)?(?: of)?|within|<=?|≤"
_MORE = (
    r"over|above|more than|from|at least|starting (?:at|from)|min(?:imum)?(?: price)?(?: of)?|(?:no|not) less than"
    r"|upwards of|>=?|≥"
)
_ABOUT = r"around|about|approx(?:imately)?\.?|roughly|circa|close to|near(?:ly)?|~"
_BEFORE = r"(?:for|costing|priced(?: at)?|at|worth|spend(?:ing)?|that costs?|which costs?)"

_RANGE = re.compile(
    rf"(?<!\w)(?:(?P<lead>between|from)\s+)?{_amount('a', first_of_two=True)}\s*(?P<join>-|–|—|to|and|till|until)\s*{_amount('b')}", re.I
)
_AT_MOST = re.compile(rf"(?<![\w£])(?:{_BEFORE}\s+)?(?P<word>{_LESS}|{_LESS_WITH_POUNDS})\s*{_amount('a')}", re.I)
_OR_LESS = re.compile(
    rf"(?<![\w£]){_amount('a')}\s*(?:(?:or|and|&)\s*(?:less|under|below|lower|cheaper)|max(?:imum)?|tops|budget|limit)\b", re.I
)
_AT_LEAST = re.compile(rf"(?<![\w£])(?:{_BEFORE}\s+)?(?:{_MORE})\s*{_amount('a')}", re.I)
_OR_MORE = re.compile(
    rf"(?<![\w£]){_amount('a')}\s*(?:(?:(?:or|and|&)\s*(?:more|over|above|up(?:wards)?)|plus|upwards)\b|\+)", re.I
)
_NEAR = re.compile(rf"(?<![\w£])(?:{_BEFORE}\s+)?(?:{_ABOUT})\s*(?:the\s+)?{_amount('a')}(?:\s+mark\b)?", re.I)
_PLAIN = re.compile(rf"(?<![\w£])(?P<before>{_BEFORE}\s+)?{_amount('a')}(?:\s+mark\b)?", re.I)

# A price without a pound sign or its name ends the search, or one of these starts what comes next.
_MAY_FOLLOW = re.compile(r"\s*(?:$|[,;.!?]|(?:uk|with|for|in|and|that|which|or|please|only|max|delivered)\b)", re.I)
_LOWEST_BARE = 20.0
_LOWEST_BARE_SCREEN = 100.0
_GIFTS = re.compile(r"\b(?:gifts?|presents?|stocking fillers?|secret santa)\b", re.I)
_SCREENS = re.compile(r"\b(?:tvs?|televisions?|monitors?|laptops?|notebooks?|chromebooks?|tablets?|screens?|displays?|projectors?|ipads?)\b", re.I)
_WEIGHED = re.compile(
    r"\b(?:dumb ?bells?|kettle ?bells?|bar ?bells?|weights?|weighted|plates?|blankets?|balls?|punch(?:ing)?|bags?|vests?)\b", re.I
)
_MONEY = re.compile(r"\s*(?:bank ?)?(?:coins?|notes?|vouchers?|gift ?cards?)\b", re.I)

# What is left where the price stood: "laptop with a [budget of £800]", "[under £300] for a laptop".
_LEFT_BEFORE = re.compile(
    r"(?:^|\s+)(?:for|at|priced?|prices|costing|costs?|with|an?|the|of|my|is|in|and|or|that|are|which|from|to|on|only|just"
    r"|spend(?:ing)?|worth|range|limit|[-–—,;:.&(+]+)$",
    re.I,
)
_LEFT_AFTER = re.compile(r"^(?:for|an?|the|of|worth|[-–—,;:.&)+]+)(?:\s+|$)", re.I)

_NEAR_SHARE = 0.2
_MOST = 1_000_000.0


def _pounds(found: re.Match[str], name: str) -> bool:
    """Whether the amount carries a pound sign or its name."""
    return bool(found.group(f"{name}sign") or found.group(f"{name}after"))


def _may_be_a_weight(query: str, found: re.Match[str], *names: str) -> bool:
    """Whether "pounds" is all that says money, and the search is for a thing sold by its weight."""
    signs = [found.group(f"{name}{part}") for name in names for part in ("sign", "after")]
    if any((sign or "").lower() in {"£", "quid", "gbp"} for sign in signs):
        return False
    return bool(_WEIGHED.search(query))


def _value(found: re.Match[str], name: str) -> float:
    return float(found.group(name).replace(",", "")) * (1000.0 if found.group(f"{name}k") else 1.0)


def _bare_is_a_price(query: str, found: re.Match[str], *values: float) -> bool:
    # A gift "under 10" is of ten pounds; a drill "under 10" may be of ten volts.
    lowest = _LOWEST_BARE_SCREEN if _SCREENS.search(query) else 5.0 if _GIFTS.search(query) else _LOWEST_BARE
    return min(values) >= lowest and bool(_MAY_FOLLOW.match(query, found.end()))


def _range(query: str) -> tuple[re.Match[str], float | None, float | None] | None:
    for found in _RANGE.finditer(query):
        first, last = _value(found, "a"), _value(found, "b")
        if found.group("bk") and not found.group("ak") and first < 100:
            first *= 1000.0  # "£1-2k"
        between = (found.group("lead") or "").lower() == "between"
        if found.group("join").lower() == "and" and not between:
            continue
        if _pounds(found, "a") or _pounds(found, "b"):
            if _may_be_a_weight(query, found, "a", "b"):
                continue
        elif not (between and _bare_is_a_price(query, found, first, last)):
            continue
        return found, min(first, last), max(first, last)
    return None


def _one(query: str) -> tuple[re.Match[str], float | None, float | None] | None:
    """The one amount written, with the words that say which end it is."""
    for pattern, end in (
        (_AT_MOST, "high"), (_OR_LESS, "high"), (_OR_MORE, "low"), (_NEAR, "near"), (_AT_LEAST, "low"), (_PLAIN, "high"),
    ):
        for found in pattern.finditer(query):
            value = _value(found, "a")
            if _pounds(found, "a"):
                if _may_be_a_weight(query, found, "a"):
                    continue
                if pattern is _PLAIN and _MONEY.match(query, found.end()):
                    continue
            elif pattern is not _AT_MOST or not re.fullmatch(_LESS, found.group("word"), re.I) or not _bare_is_a_price(query, found, value):
                continue
            if end == "near":
                return found, round(value * (1 - _NEAR_SHARE)), round(value * (1 + _NEAR_SHARE))
            return (found, value, None) if end == "low" else (found, None, value)
    return None


def _joined(before: str, after: str) -> str:
    """The search without its price, and without the words that only led to it."""
    before, after = before.strip(), after.strip()
    while (shorter := _LEFT_BEFORE.sub("", before)) != before:
        before = shorter.strip()
    if not before:
        while (shorter := _LEFT_AFTER.sub("", after)) != after:
            after = shorter.strip()
    return " ".join(re.sub(r"\s+([,;])(?=\s|$)", r"\1", f"{before} {after}").split())


def asked(query: object) -> Asked:
    """The search's words without the price written among them, and that price. A search without one, or of a price
    alone ("under £20"), stays as it was typed."""
    text = str(query or "")
    as_typed = Asked(text, None, None)
    if not re.search(r"\d", text) or len(text) > 400:
        return as_typed
    found = _range(text) or _one(text)
    if found is None:
        return as_typed
    where, low, high = found
    words = _joined(text[: where.start()], text[where.end() :])
    if not re.search(r"[^\W\d_]", words) or not all(0 < price <= _MOST for price in (low, high) if price is not None):
        return as_typed
    return Asked(words, low, high)
