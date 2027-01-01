"""For whom, by their age, in a search: "toys for 3 year old", "lego 8+", "gifts for 40 year old woman" (1 January 2027).

A title hardly ever says an age, and its words were asked of the titles one by one: "3 year old toys" showed one figure, of "The Great Old One",
"paw patrol 3 year old" asked "Did you mean: pan?", "gifts for 3 year old girl" found nothing. So where the titles do not say it, the age is set
aside whole and said back, as a delivery is (`shop_talk`), and a child's is asked of what the shops' own descriptions say ("Ages 3+", "not
suitable for children under 36 months": one toy in seven). Ages are counted in months, for a toy from 10 months is none for a baby of three.

What holds of a child's answer (`fit_for_the_child`):
- where enough say that they suit the age, those are the answer; else what says it is for older children, or for younger ones alone, is left out;
- under three, of a toy or of what is of no known kind, only what says it is for one so small is shown, and nothing with small parts: one may be swallowed;
- no title asks for "boy" or "girl" of a toy; what says it is the other's is left out;
- what is made in a child's size beside the grown-ups' (a bike, a helmet) is a child's by its own words, or it is no answer to "kids bike".
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Any, NamedTuple

from picwise_nlu.concept_understanding import kinds_worn, understand_product_query
from picwise_nlu.product_concepts import get_product_concepts_by_id
from picwise_providers.product_description import DESCRIPTION_KEYS, product_description_text

_YEAR = 12
_A_CHILD_UNTIL = 13 * _YEAR - 1
# Under three a small part may be swallowed.
_SMALL_BEFORE = 3 * _YEAR
# A boy or a girl of such an age is given what a man or a woman is.
_GROWN_FROM = 16 * _YEAR

# --- the age a search says ---------------------------------------------------------------------------------------------------------------

_UNIT = r"(?:years?|yrs?|months?|mths?|mth)"
_NUMBERS = r"\d{1,2}(?: (?:to |and |or )?\d{1,2})?"
_AND_OVER = r"(?: (?:and (?:over|up|above|older)|plus))?"
_YEARS_OLD = rf"(?:(?:under|below|over|up to) )?{_NUMBERS} ?(?:{_UNIT} ?olds?|yo)"
# "Ice age 5" and "dragon age 2" are a film and a game.
_AGED = (
    r"(?:(?<!ice )(?<!dragon )(?<!stone )(?<!iron )(?<!bronze )(?<!golden )(?<!new )(?<!space )(?<!of )age|ages|aged) (?:of |from )?"
    rf"{_NUMBERS}(?: {_UNIT})?"
)
_AN_AGE_RE = re.compile(rf"(?<!\w)(for )?(?:(?:a|an|my|our|the|children|kids|child) )?((?:{_YEARS_OLD}|{_AGED}){_AND_OVER})(?!\w)")
# Of a toy alone: "toys for 18-36 months", "toys under 5s", "3 to 5 years puzzles".
_A_TOY_S_AGE_RE = re.compile(rf"(?<!\w)(for )?(?:(?:children|kids) )?((?:(?:under|below|up to) \d{{1,2}}(?: ?s| {_UNIT})|{_NUMBERS} {_UNIT}){_AND_OVER})(?!\w)")
_IN_WORDS = {word: number for number, word in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
_A_NUMBER_IN_WORDS_RE = re.compile(rf"(?<!\w)({'|'.join(_IN_WORDS)})(?=[ -](?:and a half )?(?:years?|yrs?|months?|mths?)[ -]?olds?(?!\w))", re.IGNORECASE)
_AND_A_HALF_RE = re.compile(r"(?<![\w.])(\d{1,2})(?:[.,]5|\u00bd| ?1/2| and a half)[ -]?(?:years?|yrs?)[ -]?(olds?)(?!\w)", re.IGNORECASE)
# The plus says that the number is an age, and is lost with the other marks once a search is read. "2+ players" is none.
_AND_UP_RE = re.compile(
    r"(?<![\w.])(?:ages? |aged )?(\d{1,2}) ?(months?|mths?|m)? ?\+(?: ?(months?|mths?|years?|yrs?)(?:[ -]?olds?)?)?"
    r"(?! ?(?:players?|people|persons?|pieces?|packs?|inch|cm|mm|in|litres?|[\d\"]))(?!\w)",
    re.IGNORECASE,
)
# What is itself so many years old: a drink, wherever it is named ("whisky 12 year old"); what stands right after the age, "for 10 year old dog",
# "5 year old car", "for 2 year old spaniel"; and whose the thing is, said before it: "dog coat for 2 year old". A "remote control car for 3 year old" is
# a child's, and so is a "cat costume for 3 year old".
_A_DRINK_RE = re.compile(r"(?<!\w)(?:whisk(?:y|ey|ies)|scotch|malts?|bourbon|rum|tawny|port|sherry|brandy|cognac|armagnac|wines?|cheddar|cheese|balsamic|vinegar)(?!\w)")
_OF_ITS_OWN_AGE_RE = re.compile(
    r"\A(?:dogs?|pupp(?:y|ies)|cats?|kittens?|pets?|horses?|pony|ponies|rabbits?|hamsters?|guinea pigs?|parrots?|budgies?|cars?|vans?|houses?|homes?|trees?|bonsai"
    r"|laptops?|computers?|phones?|iphones?|boilers?|mattress(?:es)?|sofas?"
    r"|(?:\w+ )?(?:labradors?|retrievers?|spaniels?|cockapoos?|cavapoos?|terriers?|collies?|poodles?|dachshunds?|pugs?|beagles?|bulldogs?|whippets?|greyhounds?"
    r"|hus(?:ky|kies)|german shepherds?|rottweilers?|chihuahuas?|dalmatians?))(?!\w)"
)
_AN_ANIMAL_FIRST_RE = re.compile(
    r"\A(?:dogs?|pupp(?:y|ies)|cats?|kittens?|pets?) (?!.*(?<!\w)(?:costumes?|onesies?|slippers|pyjamas|hats?|ears|masks?|backpacks?|rucksacks?|bags?|toys?|teddy"
    r"|plush|puzzles?|books?|games?|figures?)(?!\w))"
)
# "Football kit age 9-10" says a size, as what is worn does.
_A_KIT_RE = re.compile(
    r"(?<!\w)(?:uniforms?|onesies?|(?:football|rugby|cricket|netball|hockey|pe|sports?|school|gym|swim(?:ming)?|training|home|away|third|goalkeeper) (?:kits?|strips?))(?!\w)"
)
_AN_ANIMAL_S = re.compile(r"(?:\A|_)(?:pet|dog|cat|horse)(?:_|\Z)")

# What is played with hardly ever says "boy" or "girl" (6 titles of 1,338 toys), so those words are not asked of it.
_PLAYED_WITH = frozenset({"toy", "doll", "building_blocks", "board_game", "card_game", "jigsaw_puzzle", "playset", "playhouse", "trampoline", "ride_on_car", "video_game"})
# Made for the grown and for children alike, beside what is worn; a toy, a game or a puzzle is a child's as it is.
_FOR_BOTH = frozenset(
    {"bicycle", "e_bike", "scooter", "e_scooter", "helmet", "bicycle_helmet", "life_jacket", "golf_club", "golf_set", "desk", "chair", "bed", "wardrobe", "bed_linen",
     "sleeping_bag", "headphones"}
)
# General words whose answer is the grown-ups' (`general_words`): "clothes for 3 year old" had opened with men's jackets.
_OF_THE_GROWN_FIRST = frozenset({"clothes", "clothing", "outfit", "outfits", "fashion", "furniture", "bedroom furniture", "bedding", "jewellery"})
# Made in a child's size beside the grown-ups': a mountain bike of 27 inches stood under "kids bike".
_IN_A_CHILD_S_SIZE = frozenset({"bicycle", "e_bike", "scooter", "e_scooter", "helmet", "bicycle_helmet", "life_jacket"})
_A_CHILD_S = frozenset("kids kid children childrens child boy boys girl girls toddler toddlers baby babies junior juniors youth nursery".split())
# "Girls night in" and a "baby shower" are the grown-ups'.
_SURELY_A_CHILD_S = frozenset("kids kid children childrens child toddler toddlers junior juniors".split())
_A_BOY = "boy son grandson nephew brother lad"
_A_GIRL = "girl daughter granddaughter niece sister"
_WHOM = {**dict.fromkeys(_A_BOY.split(), "boy"), **dict.fromkeys(_A_GIRL.split(), "girl")}
_FOR_A_BOY_OR_A_GIRL_RE = re.compile(
    rf"(?<!\w)(?:for )?(?:(?:a|an|my|our|the) )?(?:(?:little|baby) )?(?:boys? (?:and|or) girls?|girls? (?:and|or) boys?|({'|'.join(_WHOM)})s?)(?!\w)"
)
_GROWN_UP = {"boy": "man", "boys": "men", "girl": "woman", "girls": "women"}
_GIFT_RE = re.compile(r"(?<!\w)(?:gifts?|presents?)(?!\w)")


class ForAnAge(NamedTuple):
    """A search without the age it is for: what is left of it, that age as it was typed ("3 year old") and in months, from the youngest to the
    oldest, and whether it is for a boy or a girl where no title would say so."""

    query: str
    said: str = ""
    youngest: int | None = None
    oldest: int | None = None
    whom: str = ""

    @property
    def is_a_child_s(self) -> bool:
        return self.youngest is not None and self.youngest <= _A_CHILD_UNTIL


def _is_played_with(concept: str | None) -> bool:
    kind = get_product_concepts_by_id().get(str(concept or ""))
    return kind is not None and bool(_PLAYED_WITH & {kind.concept_id, *kind.broader})


def with_its_ages_in_words(query: str) -> str:
    """A search as it was typed with the age in the words it is read by: "two year old" as "2 year old", "1.5 year old" as "18 month old", and "3+"
    of a toy or a game as "ages 3 and up"."""
    text = _A_NUMBER_IN_WORDS_RE.sub(lambda found: str(_IN_WORDS[found[1].lower()]), query)
    text = _AND_A_HALF_RE.sub(lambda found: f"{int(found[1]) * _YEAR + 6} month {found[2]}", text)
    found = _AND_UP_RE.search(text)
    if found is None:
        return text
    kind = understand_product_query(f"{text[: found.start()]} {text[found.end() :]}").concept_id
    months = bool(found[2] or (found[3] and found[3].lower().startswith("m")))
    # "Board games for 2+" are for so many players.
    if not _is_played_with(kind) or (kind in ("board_game", "card_game") and int(found[1]) < 5 and not months and "age" not in found[0].lower()):
        return text
    return f"{text[: found.start()]}ages {found[1]}{' months' if months else ''} and up{text[found.end() :]}"


def _months_of(said: str) -> tuple[int, int] | None:
    """An age as it was typed, from the youngest to the oldest in months: of "3 year old" 36 to 47, of "under 3s" 0 to 35."""
    numbers = [int(number) for number in re.findall(r"\d{1,2}", said)]
    each = 1 if re.search(r"(?<![a-z])(?:months?|mths?|mth)", said) else _YEAR
    first, last = numbers[0], numbers[-1] if numbers[-1] >= numbers[0] else numbers[0]
    if re.search(r"(?<!\w)(?:under|below|up to)(?!\w)", said):
        return (0, first * each - 1) if first else None
    return first * each, last * each + each - 1


def without_an_age(query: str) -> ForAnAge:
    """A normalised search without the age it is for; the search itself where it says none, where the age is a size, a drink's or an animal's, or
    where nothing else is asked."""
    found = _AN_AGE_RE.search(query) or _A_TOY_S_AGE_RE.search(query)
    if found is None or _A_DRINK_RE.search(query) or _OF_ITS_OWN_AGE_RE.match(query[found.end() :].strip()):
        return ForAnAge(query)
    before, after = query[: found.start()].strip(), query[found.end() :].strip()
    # "Toys for 5 year old boy": for the boy still.
    left = " ".join(part for part in (before, "for" if found[1] and after else "", after) if part)
    if not re.search(r"[^\W\d_]{2}", left):
        return ForAnAge(query)
    said, ages = found[2], _months_of(found[2])
    concept = understand_product_query(left).concept_id
    a_size = re.match(r"age", said) and (concept in kinds_worn() or _A_KIT_RE.search(left))
    an_animal_s = _AN_ANIMAL_S.search(str(concept or "")) or (
        _AN_ANIMAL_FIRST_RE.match(left) and not _A_CHILD_S & set(left.split()) and not _is_played_with(concept)
    )
    if ages is None or a_size or an_animal_s:
        return ForAnAge(query)
    youngest, oldest = ages
    a_gift = _GIFT_RE.search(left) is not None
    if found.re is _A_TOY_S_AGE_RE and not (_is_played_with(concept) or (a_gift and re.match(r"(?:under|below) ", said))):
        # "Kettle with 2 years guarantee", "10 year anniversary gift", "sofa 5 years": no one's age.
        return ForAnAge(query)
    whom = ""
    if youngest <= _A_CHILD_UNTIL:
        asked_for = _FOR_A_BOY_OR_A_GIRL_RE.search(left)
        nobody_s = " ".join(_FOR_A_BOY_OR_A_GIRL_RE.sub(" ", left).split()) if asked_for else left
        whom = _WHOM.get(asked_for[1] or "", "") if asked_for else ""
        if a_gift:
            # What is looked for as a child's gift, or a baby's, is written with the gifts (`several_kinds`): perfumes were the answer to "gifts for
            # 1 year old" and to "gifts for 5 year old daughter".
            if youngest < _SMALL_BEFORE:
                return ForAnAge(f"{nobody_s} for baby", said, youngest, oldest, whom)
            left = f"{nobody_s} for {whom}" if whom else left if _A_CHILD_S & set(left.split()) else f"{left} for kids"
        elif nobody_s in ("game", "games"):
            # Played at a table, before a console's.
            left = "kids games"
        elif asked_for and _is_played_with(understand_product_query(nobody_s).concept_id):
            left = nobody_s
        else:
            whom = ""
            if (concept in kinds_worn() or concept in _FOR_BOTH or left in _OF_THE_GROWN_FIRST) and not _A_CHILD_S & set(left.split()):
                left = f"kids {left}"
    elif youngest >= _GROWN_FROM and a_gift:
        left = " ".join(_GROWN_UP.get(word, word) for word in left.split())
    return ForAnAge(left, said, youngest, oldest, whom)


def titles_say_it(titles: Iterable[str], aged: ForAnAge) -> bool:
    """Do the titles a page shows all say the age a search asks for, as it asks for it ("Football Kit Age 9-10", "Rude Card Game (18+)", "12 Year
    Old Single Malt")? Of toys and gifts a page of them at least."""
    numbers = r"\s?(?:-|\u2013|/|to|and|\s)\s?".join(re.findall(r"\d{1,2}", aged.said))
    if not numbers:
        return False
    says = re.compile(
        rf"(?<![\d.]){numbers}\s?(?:\+|-?\s?(?:years?|yrs?|y|months?|mths?|m)(?!\w))|(?<!\w)ages?d?:?\s(?:from\s|for\s)?{numbers}(?!\d)", re.IGNORECASE
    )
    shown = [str(title or "") for title in titles]
    of_a_child = aged.is_a_child_s and (_GIFT_RE.search(aged.query) or _is_played_with(understand_product_query(aged.query).concept_id))
    enough = _ENOUGH if of_a_child else 1
    return len(shown) >= enough and all(says.search(title) for title in shown)


# --- the age a shop says -----------------------------------------------------------------------------------------------------------------

_N = r"(\d{1,2})"
_U = r"(years?|yrs?|months?|mths?)"
# "36m+" is an age, "3 m" a cable's length.
_UP = r"(?:\+|plus\b|(?:and|or|&) (?:up|over|above|older|upwards)\b|upwards\b)"
_NOT_OF_AN_AGE = r"(?! ?(?:warranty|guaranteed?|of|ago|in|experience|later)\b)"
# "2-4 players", "3 to 5 cm"; "Recommended Age: 3-6 Package Content" is no pack.
_NOT_A_COUNT = r"(?! ?(?:(?:players?|people|persons?|pieces?|pcs|packs?|cm|mm|m|inch(?:es)?|x|hours?|hrs?|minutes?|mins?|days?|weeks?)\b|\"|%))"
_NOT = r"\b(?:not|unsuitable|never|isn't|keep (?:away|out of reach)|choking hazard)\b[^.;!?]{0,70}?"
_NOT_FOR_THE_YOUNGER_RES = (
    re.compile(rf"{_NOT}\b(?:under|below|younger than|less than|up to)(?: the age of)? {_N}(?:'?s\b| ?{_U}\b|(?![\w.]))"),
    # "Not suitable for children aged 0-3 years": from three.
    re.compile(rf"{_NOT}(?<![\w.])\d{{1,2}}(?: ?(?:years?|yrs?|months?|mths?))? ?(?:-|to) ?{_N}(?: ?{_U}\b|(?![\w.]))"),
)
_A_RANGE_RES = (
    re.compile(rf"\bage[sd]?\b[^.;!?\d]{{0,25}}?{_N}(?: ?(?:{_U}|m)\b)? ?(?:-|to|and) ?{_N}(?: ?(years?|yrs?|months?|mths?|m)\b)?(?![\w%]){_NOT_A_COUNT}"),
    re.compile(rf"(?<![\w.]){_N} ?(?:{_U} )?(?:-|to) ?{_N} ?{_U}\b{_NOT_OF_AN_AGE}"),
)
_FROM_RES = (
    re.compile(rf"\bage[sd]?\b[^.;!?\d]{{0,25}}?{_N}(?: ?{_U}\b)?(?: ?{_UP}|(?! ?(?:-|to|and) ?\d)(?![\w%.]){_NOT_A_COUNT})"),
    re.compile(rf"(?<![\w.]){_N} ?{_U} ?(?:olds? ?)?{_UP}"),
    re.compile(rf"(?<![\w.]){_N} ?\+ ?{_U}\b"),
    re.compile(rf"(?<![\w.]){_N} ?(m) ?\+"),
    re.compile(
        r"\b(?:children|child|kids?|toddlers?|babies|little ones|suitable|recommended|perfect|ideal|designed)\b[^.;!?]{0,40}?\b(?:from|over|above|at least|of) "
        rf"{_N} ?{_U}\b{_NOT_OF_AN_AGE}"
    ),
    re.compile(rf"\bfrom {_N} ?(months?|mths?)\b"),
    re.compile(rf"(?<![\w.]){_N}[ -]?{_U}[ -]olds?\b"),
)
# A painted dragon's spikes "begin to develop right from birth": said of its story, no welcome.
_FROM_BIRTH_RE = re.compile(
    r"\b(?:suitable|safe|recommended|designed|ideal|perfect|used?|ages?|aged|gift)\b[^.;!?]{0,40}?\bfrom (?:birth|newborn)\b"
    r"|\bfrom (?:birth|newborn) ?(?:\+|up\b|onwards\b|and (?:up|over|above)\b)|\b(?:birth|newborn) ?\+|(?<![\w.])0 ?(?:m|months?) ?\+"
)
_BIRTH_TO_RE = re.compile(r"\b(?:birth|newborn) (?:up )?to(?= \d)")
# What lasts so long, and whose child is told of, is no age a thing is for: "warranty 24 months+", "our 2 year old loves it".
_SO_LITTLE = r"(?:[12] ?(?:years?|yrs?)|(?:[1-9]|[12]\d|3[0-5]) ?(?:months?|mths?))"
_NOBODY_S_AGE_RE = re.compile(
    rf"\b(?:warranty|guarantee(?:d for)?|battery life|shelf life|lasts?|subscription|membership)\b(?:(?!\bage)[^.;!?\d]){{0,20}}{_SO_LITTLE}\b ?\+?"
    rf"|(?<!age )(?<!ages )(?<!aged )(?<!age: )(?<!ages: )(?<![\w.]){_SO_LITTLE} ?\+? (?:\w+ )?(?:warranty|guarantee|battery life|shelf life)\b(?!:? ?\d)"
    r"|\b(?:our|my) (?:\w+ ){0,2}(?:[12][ -]?(?:years?|yrs?)|\d{1,2}[ -]?(?:months?|mths?))[ -]?olds?\b"
)
_NOT_FROM_BIRTH_RE = re.compile(rf"{_NOT}\bfrom (?:birth|newborn)\b")
_WORDS = {**_IN_WORDS, "fourteen": 14, "sixteen": 16, "eighteen": 18}
_A_NUMBER_SAID_RE = re.compile(rf"\b({'|'.join(_WORDS)})(?=[ -](?:years?|yrs?|months?|mths?)\b)")
_GROWN = 18 * _YEAR
# Long enough for any shop's text, and what it costs to read stays the same whatever a feed sends.
_MOST_READ = 8000


def _in_months(number: str, unit: str | None) -> int:
    return int(number) * (1 if unit and unit.startswith("m") else _YEAR)


@lru_cache(maxsize=16384)
def said_ages(text: str) -> tuple[int, int | None] | None:
    """From what age a thing is, and to what, in months, by its shop's own words; None where they say none. Of two ages said the older one holds:
    "Ages 8+. Not suitable for children under 36 months"."""
    said = " ".join(str(text or "")[:_MOST_READ].lower().replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'").split())
    said = _A_NUMBER_SAID_RE.sub(lambda found: str(_WORDS[found[1]]), said)
    said = _NOBODY_S_AGE_RE.sub(" . ", _BIRTH_TO_RE.sub("0 months to", said.replace("all ages", " ")))
    youngest, oldest = [], []
    for pattern in _NOT_FOR_THE_YOUNGER_RES:
        for found in pattern.finditer(said):
            youngest.append(_in_months(found[1], found[2]))
        said = pattern.sub(" . ", said)
    for pattern in _A_RANGE_RES:
        for found in pattern.finditer(said):
            unit = found[4] or found[2]
            first, last = _in_months(found[1], found[2] or found[4]), _in_months(found[3], unit)
            if first < last and first <= _GROWN:
                youngest.append(first)
                if last <= _GROWN:
                    # To six years is to the day before seven; "10-99" is from ten.
                    oldest.append(last + (_YEAR - 1 if not (unit and unit.startswith("m")) else 0))
        said = pattern.sub(" . ", said)
    for pattern in _FROM_RES:
        for found in pattern.finditer(said):
            first = _in_months(found[1], found[2])
            if first <= _GROWN:
                youngest.append(first)
    if _FROM_BIRTH_RE.search(_NOT_FROM_BIRTH_RE.sub(" . ", said)):
        youngest.append(0)
    if not youngest:
        return None
    first = max(youngest)
    return first, max(oldest) if oldest and max(oldest) > first else None


@lru_cache(maxsize=16384)
def _ages_in(title: str, *texts: str) -> tuple[int, int | None] | None:
    return said_ages(f"{title}. {product_description_text(dict(zip(DESCRIPTION_KEYS, texts)), title=title)}")


# A console's game says its age by its rating, however it is written ("PEGI 12", "PEGI Rating - 18", "Age Rating: 18+", "ages 18 and over"): a range, or a
# small number without its mark, is a name's ("LEGO Harry Potter Collection 1-7 Years", "Rock of Ages 3").
_ITS_RATING_RES = (
    re.compile(r"\bpegi\b\W{0,12}(?:(?:age|rat(?:ing|ed))\b\W{0,12}){0,2}(3|4|6|7|12|16|18)(?!\d)", re.IGNORECASE),
    re.compile(r"\b(?:ages?|aged|rat(?:ing|ed)|certificate)\b\W{0,12}(1[2-8])(?!\w)(?! ?(?:-|\u2013|to) ?\d)", re.IGNORECASE),
    re.compile(r"(?<![\w.])(1[2-8]) ?\+(?! ?(?!years?\b)[a-z]+s\b)", re.IGNORECASE),
)


@lru_cache(maxsize=16384)
def _rating_in(title: str, *texts: str) -> tuple[int, int | None] | None:
    said = f"{title}. {product_description_text(dict(zip(DESCRIPTION_KEYS, texts)), title=title)}"[:_MOST_READ]
    numbers = [int(number) for pattern in _ITS_RATING_RES for number in pattern.findall(said)]
    return (max(numbers) * _YEAR, _GROWN) if numbers else None


# What a shop must say of a toy that is none for one under three. "No small parts" and "passed the small parts test" are a welcome, and a bag that may choke
# is the packaging's.
_SMALL_PARTS_RE = re.compile(
    r"(?<!\w)(?:small|tiny),? (?:[\w-]+,? ){0,2}?parts?(?! (?:test|cylinder|regulation|requirement))(?!\w)|choking hazard", re.IGNORECASE
)
_NO_SMALL_PARTS_RE = re.compile(
    r"(?<!\w)(?:no|without|free (?:of|from)|zero|(?:not|n['\u2019]t) (?:contain|have|include)(?: any)?) (?:\w+ ){0,4}?(?:(?:small|tiny),? (?:[\w-]+,? ){0,2}?parts?|choking hazards?)"
    r"|\b(?:packag\w*|plastic bags?|poly ?bags?|wrapping)\b(?:(?!small)[^.;!?]){0,120}?choking hazard",
    re.IGNORECASE,
)
# And what may be small enough, where its shop says no age at all.
_SMALL_THINGS_RE = re.compile(r"(?<!\w)(?:small|tiny) (?:\w+ )?(?:pieces?|components?|beads?|magnets?|balls?|screws?|buttons?|batter(?:y|ies))(?!\w)|button cells?", re.IGNORECASE)


@lru_cache(maxsize=16384)
def _small_parts_in(title: str, *texts: str) -> bool:
    said = f"{title}. {product_description_text(dict(zip(DESCRIPTION_KEYS, texts)), title=title)}"[:_MOST_READ]
    if _SMALL_PARTS_RE.search(_NO_SMALL_PARTS_RE.sub(" ", said)):
        return True
    return _ages_in(title, *texts) is None and _SMALL_THINGS_RE.search(said) is not None


# What is for the grown by its own words, whatever age its shop leaves unsaid; "for Adults & Kids" is for both.
_TITLED_FOR_THE_GROWN_RE = re.compile(
    r"(?<!\w)(?:(?:wo)?men'?s|ladies|gents|adults?|over 18s?|18 ?\+(?! ?m)|drinking games?|beer pong|(?:hen|stag) (?:part(?:y|ies)|nights?|do)|nsfw|cards against humanity)(?!\w)",
    re.IGNORECASE,
)
_SAID_FOR_THE_GROWN_RE = re.compile(
    r"(?<!\w)(?:adults? only|(?:over|aged) 18s?(?! ?(?:m|months?|mths?)\b)|drinking games?|horrible people|not (?:suitable |intended |meant )?for (?:children|kids|minors)(?! (?:under|below|younger|less|aged|of|up|from|between|\d)))(?!\w)",
    re.IGNORECASE,
)


@lru_cache(maxsize=16384)
def _for_the_grown_in(title: str, *texts: str) -> bool:
    if _A_CHILD_S_RE.search(title):
        return False
    said = product_description_text(dict(zip(DESCRIPTION_KEYS, texts)), title=title)[:_MOST_READ]
    return _TITLED_FOR_THE_GROWN_RE.search(title) is not None or _SAID_FOR_THE_GROWN_RE.search(said) is not None


def _is_a_console_s(kind: str | None) -> bool:
    concept = get_product_concepts_by_id().get(str(kind or ""))
    return concept is not None and "video_game" in (concept.concept_id, *concept.broader)


def _is_a_game_of_a_console(product: Any) -> bool:
    """By the kinds the catalogue read of it: a search of no known kind ("harry potter for 3 year old") finds games among its toys."""
    from picwise_providers.search_selection import _product_concepts, _product_search_fields

    return any(_is_a_console_s(kind) for kind in _product_concepts(product, _product_search_fields(product)))


def _words_of(product: Any) -> tuple[str, ...]:
    raw = product.raw if isinstance(product.raw, dict) else {}
    return (str(product.title or ""), *(str(raw.get(key) or "") for key in DESCRIPTION_KEYS))


def _ages_of(product: Any) -> tuple[int, int | None] | None:
    return _ages_in(*_words_of(product))


# --- the answer of a child -----------------------------------------------------------------------------------------------------------------

# So many that say they suit it are an answer of their own: a page of them.
_ENOUGH = 4
# And where so many of one kind say that they are for older children, and fewer than one in five of them and of those that suit do suit: what says nothing
# is no likelier for this one. Of 26 board games one suits a child of five, and the 109 that say nothing had opened with an escape room.
_SAY_OLDER, _ONE_IN = 10, 5
_THE_OTHER = {"boy": re.compile(r"(?<!\w)girls?(?!\w)", re.IGNORECASE), "girl": re.compile(r"(?<!\w)boys?(?!\w)", re.IGNORECASE)}
_A_CHILD_S_RE = re.compile(rf"(?<!\w)(?:{'|'.join(sorted(_A_CHILD_S))}|children's|kid's|boy's|girl's)(?!\w)", re.IGNORECASE)
# A bicycle's own: a balance bike, and wheels of 12 to 20 inches; a frame of 18 inches is a tall man's.
_A_CHILD_S_BIKE_RE = re.compile(r"(?<!\w)balance(?!\w)|(?<![\d.])(?:1[2468]|20) ?(?:\"|''|inch(?:es)?(?!\w)|in(?!\w))(?! ?frame)", re.IGNORECASE)
_A_GROWN_UP_S_RE = re.compile(r"(?<!\w)(?:m[ae]n'?s?|wom[ae]n'?s?|ladies|gents|adults?|folding)(?!\w)", re.IGNORECASE)
_A_BABY_S_RE = re.compile(
    r"(?<!\w)(?:for (?:a |your |the )?bab(?:y|ies)|bab(?:y|ies)'?s? (?:toys?|rattles?|gyms?|teethers?|sensory|comforters?|play ?mats?)|newborns?|infants?|comforters?"
    r"|rattles?|teethers?)(?!\w)",
    re.IGNORECASE,
)
# Of what is not played with: "Toddler Bed", "Baby Comforter"; "Baby Blue" is a colour.
_A_SMALL_ONE_S_RE = re.compile(r"(?<!\w)(?:toddler|infant|newborn|nursery|baby|babie)'?s?(?!\w)(?! (?:blue|pink|grey|yellow|on board)(?!\w))", re.IGNORECASE)
# "Newborn Baby Doll with Dummy and Bottle", "Newborn Baby Girl 14 inch": on a doll these words are the doll's, unless it is "for babies".
_A_DOLL_RE = re.compile(r"(?<!\w)(?:dolls?|reborns?|(?:newborn|baby|toddler|infant) (?:baby )?(?:girl|boy|twin)s?|with (?:a )?(?:dummy|pacifier))(?!\w)", re.IGNORECASE)
_A_DOLL_S_WORDS_RE = re.compile(r"(?<!for )(?<!for a )(?<!for the )(?<!for your )(?<!\w)(?:newborn|toddler|infant|nursery|baby|babie)'?s?(?!\w)", re.IGNORECASE)


class _Asked:
    """A child that is asked for, its age where the search says it, and the products found to say that they suit it."""

    def __init__(self, aged: ForAnAge | None = None, words: frozenset[str] = frozenset()) -> None:
        self.youngest = aged.youngest if aged is not None and aged.is_a_child_s else None
        self.by_a_word = not words.isdisjoint(_SURELY_A_CHILD_S)
        self.whom = aged.whom if self.youngest is not None and aged is not None else ""
        self.suited: set[tuple[str, str]] = set()

    def is_the_other_s(self, title: str) -> bool:
        """A toy "for girls" is none for a boy; one "for boys and girls" is."""
        own = {"boy": "girl", "girl": "boy"}.get(self.whom)
        return own is not None and bool(_THE_OTHER[self.whom].search(title)) and not _THE_OTHER[own].search(title)

    def suits(self, ages: tuple[int, int | None] | None) -> bool:
        """A toy from 3 is for one of 3 to 8, no gift for one of 12; one of an older brother's is for nobody younger."""
        if ages is None or self.youngest is None:
            return False
        first, last = ages
        return first <= self.youngest and (self.youngest <= last if last is not None else self.youngest // _YEAR <= 2 * (first // _YEAR) + 2)

    def may_be_for(self, ages: tuple[int, int | None] | None) -> bool:
        """Of what says no age, or one that is not against it."""
        return ages is None or (ages[0] <= (self.youngest or 0) and (ages[1] is None or ages[1] >= (self.youngest or 0)))

    def said_by(self, shown: list[dict[str, Any]]) -> bool:
        """Do the products a page shows all say so? Of the kinds tried for one search each has an answer of its own."""
        return bool(shown) and all((str(product.get("provider_key") or ""), str(product.get("provider_product_id") or "")) in self.suited for product in shown)


_ASKED: ContextVar[_Asked | None] = ContextVar("picwise_child_asked_for", default=None)
# The kind a search names, and what it names beside it ("mario switch game").
_KIND: ContextVar[tuple[str | None, frozenset[str]]] = ContextVar("picwise_kind_asked_for", default=(None, frozenset()))


@contextmanager
def for_a_child(query: str, aged: ForAnAge | None = None) -> Iterator[_Asked | None]:
    """The answers made inside are for the child the search names, by its age or by a word ("kids bike"); what is given back knows then which
    products say that they suit it. None, and nothing changes, where no child is named."""
    words = frozenset(re.findall(r"[a-z]+", query.lower().replace("'", "")))
    asked = _Asked(aged, words) if (aged is not None and aged.is_a_child_s) or not words.isdisjoint(_A_CHILD_S | {"balance"}) else None
    token = _ASKED.set(asked)
    try:
        yield asked
    finally:
        _ASKED.reset(token)


@contextmanager
def of_the_kind(text: str) -> Iterator[None]:
    """The answer made inside is of the kind this one search names: what is made in a child's size and what is played with are told by it."""
    read = understand_product_query(text) if _ASKED.get() is not None else None
    token = _KIND.set((None, frozenset()) if read is None or read.concept_id is None else (read.concept_id, frozenset(read.filters) - _A_CHILD_S))
    try:
        yield
    finally:
        _KIND.reset(token)


def child_asked_for() -> tuple[Any, ...] | None:
    """Whom the answers are made for now, for what is kept of them (`several_kinds`): the kinds that have something for a child of two are not those
    that have something for anybody."""
    asked = _ASKED.get()
    return None if asked is None else (asked.youngest, asked.whom, asked.by_a_word)


def is_in_a_child_s_size(kind: str | None) -> bool:
    return kind in _IN_A_CHILD_S_SIZE


def without_a_child_s_words(unmatched: tuple[str, ...]) -> tuple[str, ...]:
    """What a page could not match without the child's word: a "Boys Bike" is matched by "kids"."""
    return tuple(term for term in unmatched if str(term).lower().replace("'", "") not in _A_CHILD_S)


def _is_a_child_s(product: Any, kind: str) -> bool:
    title = str(product.title or "")
    if _A_CHILD_S_RE.search(title):
        return True
    if _A_GROWN_UP_S_RE.search(title):
        return False
    if kind in ("bicycle", "e_bike") and _A_CHILD_S_BIKE_RE.search(title):
        return True
    ages = _ages_of(product)
    return ages is not None and ages[0] <= _A_CHILD_UNTIL


def fit_for_the_child(products: list[Any]) -> list[Any]:
    """The products of an answer that suit the child it is for (`for_a_child`); all of them where none is named."""
    asked = _ASKED.get()
    if asked is None or not products:
        return products
    kind, names = _KIND.get()
    if kind in _IN_A_CHILD_S_SIZE:
        products = [product for product in products if _is_a_child_s(product, str(kind))]
    played_with = kind is None or _is_played_with(kind)
    if asked.youngest is None and not (asked.by_a_word and played_with):
        return products
    products = [product for product in products if not asked.is_the_other_s(str(product.title or "")) and not _for_the_grown_in(*_words_of(product))]
    of_a_console = [_is_a_console_s(kind) or (kind is None and _is_a_game_of_a_console(product)) for product in products]
    said = [(_rating_in if its else _ages_in)(*_words_of(product)) for product, its in zip(products, of_a_console)]
    if asked.youngest is None:
        # "Kids games": none that says it is for the grown.
        return [product for product, ages in zip(products, said) if ages is None or ages[0] < _GROWN_FROM]
    small = asked.youngest < _SMALL_BEFORE and played_with
    suited = [
        product for product, ages, its in zip(products, said, of_a_console)
        # "My First Gran Turismo" is a console's game still.
        if (asked.suits(ages) or (asked.youngest < _SMALL_BEFORE and ages is None and not its and _is_titled_for_the_smallest(product, kind, asked.youngest)))
        and not (small and _small_parts_in(*_words_of(product)))
    ]
    asked.suited.update((str(product.provider_key or "").strip(), str(product.provider_product_id or "").strip()) for product in suited)
    if small or len({_what_it_is(product) for product in suited}) >= _ENOUGH:
        return suited
    older = sum(ages is not None and ages[0] > asked.youngest for ages in said)
    if kind is not None and played_with and older >= _SAY_OLDER and len(suited) * _ONE_IN < older + len(suited):
        return suited
    # Hardly any shop says a game's rating, and a page of "ps4 games for 8 year old" had opened with those of the grown: of the silent ones only what is
    # called by a name the search says ("mario switch game for 6 year old").
    named = re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, sorted(names)))})(?:'?s)?(?!\w)", re.IGNORECASE) if names else None
    its_kind_is_rated = _is_a_console_s(kind)
    return [
        product for product, ages in zip(products, said)
        if asked.may_be_for(ages) and (not its_kind_is_rated or ages is not None or (named is not None and named.search(str(product.title or ""))))
    ]


def _what_it_is(product: Any) -> tuple[str, ...]:
    """Two products of the same: one toy in six colours, each a row of its own with the same words, is one; seven toys of one maker's text are seven."""
    from picwise_providers.title_colours import COLOURS

    title, *texts = _words_of(product)
    return (*texts, *[word for word in re.findall(r"\w+", title.lower()) if word not in COLOURS][:3])


def _is_titled_for_the_smallest(product: Any, kind: str | None, youngest: int) -> bool:
    title = str(product.title or "")
    if kind == "doll" or _A_DOLL_RE.search(title):
        title = _A_DOLL_S_WORDS_RE.sub(" ", title)
    if kind is not None and not _is_played_with(kind):
        return _A_SMALL_ONE_S_RE.search(title) is not None
    return (_A_BABY_S_RE if youngest < _YEAR else _for_the_smallest()).search(title) is not None


def _for_the_smallest() -> re.Pattern[str]:
    from picwise_providers.search_selection import _FOR_THE_SMALLEST_RE

    return _FOR_THE_SMALLEST_RE
