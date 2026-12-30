"""A size in one writing, as a buyer types it and as a shop's title says it.

"135 x 190 mattress" and "135x190 mattress" found no mattress, though 1,096 of the 1,863 in the shops say their size
("135cm by 190cm", "135cm x 190cm"): the two numbers were looked for apart, and a number never stood alone in a title.
"5 foot bed", "4ft 6 mattress" and "8 x 6 shed" were lost the same way (30 December 2026). Two sides are one thing to
ask for, written `135x190` or `135x190cm`; feet and inches one, `4ft6`.
"""
from __future__ import annotations

import re

_NUMBER = r"\d{1,4}(?:[.,]\d{1,2})?"
_UNIT = r"(?: ?(?:cm|mm|m|ft|feet|foot|inches|inch)(?!\w)|(?:cm|mm|m|ft|feet|foot|inches|inch)(?= ?x ?\d)|in(?!\w)|in(?= ?x ?\d)|\"|''|')"
# What the number before it counts, no size: "2 x 4 seater sofas", "4ft 6 drawer chest", "king size 5ft 10 tog".
_COUNTED = r"(?:seater|seat|person|man|people|piece|pack|pc|pcs|door|drawer|tier|shelf|shelves|light|lamp|way|gang|burner|step|panel|poster|tog|led)"
_NOTHING_COUNTED = rf"(?![\w./]|,\d|[ -]{_COUNTED}s?(?!\w))"

_SIDES_TYPED_RE = re.compile(
    rf"(?<![\w.,/])({_NUMBER})({_UNIT})? ?(?:x|by) ?({_NUMBER})({_UNIT})?(?: ?(?:x|by) ?({_NUMBER})({_UNIT})?)?(?! ?x(?!\w)){_NOTHING_COUNTED}"
)
_INCHES_OF_A_FOOT = r"(1[01]|\d)(?!\d)"
_FEET_AND_INCHES_TYPED_RE = re.compile(
    rf"(?<![\w.,/])(\d{{1,2}}) ?(?:ft|foot|feet|') ?{_INCHES_OF_A_FOOT}(?: ?(?:inches|inch|ins?)(?!\w)|\"|'')?{_NOTHING_COUNTED}"
)
# "3 foot bed" is 3ft; two foot stools are not.
_OF_THE_FEET = r"(?:stool|rest|spa|bath|massager|pump|file|cream|mask|warmer|care|peel|scrub|switch|pedal|roller|soak|print)"
_FEET_TYPED_RE = re.compile(rf"(?<![\w.,/])(\d{{1,3}}(?:\.\d)?)[ -]?(?:ft|foot|feet)(?!\w)(?![ -]{_OF_THE_FEET}s?(?!\w))")

_FEET_AND_INCHES_SAID_RE = re.compile(
    rf"(?<![\w.,])(\d{{1,2}})\s?(?:ft|feet|foot|['’′])\.?\s?{_INCHES_OF_A_FOOT}(?:\s?(?:inches|inch|ins?)(?!\w)|[\"”″]|''|’’)?"
    rf"(?![\w]|[.,]\d|[\s-]{_COUNTED}s?(?!\w))",
    flags=re.IGNORECASE,
)
_FEET_SAID_RE = re.compile(
    rf"(?<![\w.,])(\d{{1,3}}(?:\.\d)?)[\s-]?(?:ft|foot|feet)(?!\w)(?![\s-]{_OF_THE_FEET}s?(?!\w))", flags=re.IGNORECASE
)

# "2 metre cable" is a cable of 2m.
_METRES_RE = re.compile(rf"(?<![\w.,/])({_NUMBER})[\s-]?(?:(centi|milli)?(?:metres?|meters?)|mtrs?)(?!\w)", flags=re.IGNORECASE)

_SIDES_RE = re.compile(rf"^({_NUMBER})x({_NUMBER})(?:x({_NUMBER}))?(cm|mm|m|ft|inch)?$")
_WRITTEN = {"feet": "ft", "foot": "ft", "'": "ft", "inches": "inch", "in": "inch", '"': "inch", "''": "inch"}
_SAID_AS = {"cm": r"cms?", "mm": r"mm", "m": r"m|metres?|meters?", "ft": r"ft|['’′]", "inch": r"inch|in|[\"”″]|''"}
_MARKED = r"(?:\s?\(?(?:w|l|h|d|width|length|height|depth|wide|long|high|deep|drop)\)?(?!\w))?"
# The sizes of a bed that a shop may say in feet alone ("Double 4ft6"), by their sides in centimetres.
_BEDS_IN_FEET = {
    ("75", "190"): "2ft6", ("90", "190"): "3ft", ("120", "190"): "4ft", ("135", "190"): "4ft6", ("150", "200"): "5ft", ("180", "200"): "6ft",
}
_SIDES_OF_A_BED = {feet: sides for sides, feet in _BEDS_IN_FEET.items()}


# The letters on a label, as they are typed: "size m golf polo" had lost its "m", "extra large hoodie" asked for a large one. A title says
# them its own way ("Size:L", "- M", "2XL"; `search_selection._FILTER_WORD_ALIASES`).
_LETTERS_TYPED = tuple(
    (re.compile(rf"(?<![\w.])(?:{typed})(?!\w)"), said)
    for typed, said in (
        (r"(?:size )?(?:xxx ?l(?:arge)?|3 ?xl(?:arge)?)", "3xl"), (r"(?:size )?(?:xx ?l(?:arge)?|2 ?xl(?:arge)?)", "xxl"),
        # Not of "4 x large plant pots".
        (r"(?:size )?(?:extra |(?<!\d )x )large|size xl", "xl"), (r"(?:size )?(?:extra |(?<!\d )x )small|size xs", "xs"),
        (r"size (?:l|large)", "large"), (r"size (?:m|medium)", "medium"), (r"size (?:s|small)", "small"),
    )
)


# A diamond's weight and gold's fineness: "0.50 Carat", "2.00 Ct", "18K White Gold" and "18 carat gold" are 0.50ct, 2.00ct and 18ct.
_CARATS_RE = re.compile(rf"(?<![\w.,])({_NUMBER})[\s-]?(?:carats?|karats?|cts?|kts?)(?!\w)", flags=re.IGNORECASE)
_GOLDS_CARATS_RE = re.compile(r"(?<![\w.,])(9|10|14|18|22|24) ?k(?=[\s/-](?:(?:9|10|14|18|22|24) ?k[\s/-])?(?:solid |yellow |white |rose )?gold(?!\w))", flags=re.IGNORECASE)


def _carats(text: str) -> str:
    return _GOLDS_CARATS_RE.sub(r"\1ct", _CARATS_RE.sub(r"\1ct", text))


def _metres(text: str) -> str:
    return _METRES_RE.sub(lambda match: f"{match.group(1)}{ {'centi': 'c', 'milli': 'm'}.get((match.group(2) or '').lower(), '')}m", text)


def size_as_one(query: str) -> str:
    """A normalised search with its size as one word: "135 x 190 cm mattress" is "135x190cm mattress", "4 foot 6 bed" "4ft6 bed", "size m
    polo" "medium polo"."""
    if "size" in query or "x" in query:
        for typed, said in _LETTERS_TYPED:
            query = typed.sub(said, query)
    if not any(char.isdigit() for char in query):
        return query

    def sides(match: re.Match[str]) -> str:
        first, unit_1, second, unit_2, third, unit_3 = match.groups()
        unit = (unit_3 or unit_2 or unit_1 or "").strip()
        numbers = "x".join(number.replace(",", ".") for number in (first, second, third) if number)
        return f"{numbers}{_WRITTEN.get(unit, unit)}"

    query = _SIDES_TYPED_RE.sub(sides, _carats(_metres(query)))
    query = _FEET_AND_INCHES_TYPED_RE.sub(r"\1ft\2", query)
    return _FEET_TYPED_RE.sub(r"\1ft", query)


def lengths_as_one(title: str) -> str:
    """A title with its feet, metres and carats written the same way: "4ft 6in" and 4'6" are "4ft6", "8 Foot" and "8-ft" "8ft", "2 Metre"
    "2m", "18K Gold" "18ct gold"."""
    if not any(char.isdigit() for char in title):
        return title
    return _carats(_metres(_FEET_SAID_RE.sub(r"\1ft", _FEET_AND_INCHES_SAID_RE.sub(r"\1ft\2", title))))


def _number_said(number: str) -> str:
    return re.escape(number) + ("0*" if "." in number else r"(?:\.0+)?")


def sides_said(word: str, *, one_way: bool = False, of_a_bed: bool = False) -> str:
    """The ways a title may say the sides a search asks for, as a pattern, or "" of a word that is no size of two sides.
    A title may leave the unit out, and say the longer side first, but for what hangs (`one_way`: 66 x 54 is no 54 x 66)."""
    match = _SIDES_RE.match(word)
    if match is None:
        if of_a_bed and word in _SIDES_OF_A_BED:
            wide, long = _SIDES_OF_A_BED[word]
            return rf"(?<![\w.]){word}(?!\w)|{sides_said(f'{wide}x{long}cm')}"
        return ""
    first, second, third, unit = match.groups()
    said = _SAID_AS[unit] if unit else "|".join(_SAID_AS.values())
    others = "|".join(form for name, form in _SAID_AS.items() if name != unit) if unit else ""
    by = r"\s?(?:x|×|\*|by)\s?(?:[wlhd]\s?)?"

    def sides(*numbers: str) -> str:
        return by.join(rf"{_number_said(number)}\s?(?:{said})?{_MARKED}" for number in numbers)

    ways = [sides(first, second, *((third,) if third else ()))]
    if not one_way and first != second:
        ways.append(sides(second, first, *((third,) if third else ())))
    # Not the last two of three sides, nor a number of more digits.
    pattern = rf"(?<![\d.,])(?<![x×])(?<![x×]\s)(?:{'|'.join(ways)})(?!\d)(?![.,]\d)"
    if others:
        pattern += rf"(?!\s?(?:{others})(?!\w))"
    feet = _BEDS_IN_FEET.get((first, second)) if of_a_bed and unit in (None, "cm") and not third else None
    if feet:
        # A bed told in feet alone, or by its width; where its centimetres are said they decide.
        pattern += rf"|\A(?!.*\d{{2,3}}(?:cm)?\s?(?:x|×|by)\s?\d{{3}}).*(?<![\w.])(?:{feet}|{first}cm)(?!\w)"
    return pattern


_A_WEIGHT_RE = re.compile(r"^(\d+)(?:\.(\d+))?ct$")


def carats_said(word: str) -> str:
    """The ways a title may write so many carats, as a pattern, or "" of a word that is none: "1ct" is "1.00ct" too, "0.5ct" ".50ct"."""
    match = _A_WEIGHT_RE.match(word)
    if match is None:
        return ""
    whole, part = match.group(1), (match.group(2) or "").rstrip("0")
    return rf"{'0?' if whole == '0' else whole}\.{part}0*ct" if part else rf"{whole}(?:\.0+)?ct"
