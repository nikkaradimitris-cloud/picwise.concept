"""Words that name one product on their own aisle and another everywhere else (27 December 2026).

A golfer's driver turns no screws, irons press no shirts, a wedge holds no door open; a joiner's router joins no network
and a fitter's tap has no water. The first shop that pays and sells golf (Discount Golf Store, 3,388 products) and the
first that pays and sells tools (My Tool Shed, 4,474) came in on the night of the 27th: no kind read 3,090 of the first
and 1,082 of the second, and "putter", "golf balls", "golf clubs", "golf trolley" and "tape measure" found nothing at all.

Such a word is read as its aisle's only where the aisle is said:

- of a product, on a shelf of Google's or a type of the shop's that is that aisle: golf's by `golf_kind`, a tool's by
  `title_on_its_shelf`, which writes the word as the vocabulary names it ("router" on "Routing Tools": "wood router");
- of a search, beside the word "golf" or the name of a maker of golf's or of tools (`search_on_its_aisle`).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from functools import lru_cache

# --- Golf: a title -----------------------------------------------------------------------------------------------------

_GOLF_SHELF_RE = re.compile(r"(?:^|>)\s*golf\s*(?:>|$|\|)", flags=re.IGNORECASE)
_GOLF_TYPE_RE = re.compile(r"(?:^|>|/)\s*golf(?:\s+(?:equipment|clubs?|accessories|bags?|balls?))?\s*$", flags=re.IGNORECASE)
_A_CAR_RE = re.compile(r"^\s*(?:vehicles|car|automotive)\b", flags=re.IGNORECASE)

# What a golf shop's title names, each with the words that name it. English says the thing last ("Hybrid 14 Golf Stand
# Bag" is a bag, "Driver Headcover" a headcover), so the last one named is the product, the longest of those that end there.
_GOLF_NOUNS = tuple(
    (kind, re.compile(rf"(?<![\w']){words}(?![\w'])"))
    for kind, words in (
        ("golf_headcover", r"head ?covers?"),
        ("golf_grip", r"grips?"),
        ("golf_travel_cover", r"(?:(?:travel|flight) (?:covers?|bags?|cases?)|club gliders?)"),
        ("putter", r"putters?"),
        ("golf_driver", r"drivers?"),
        ("fairway_wood", r"(?:fairways?(?: woods?)?|(?:hy ?)?woods?)"),
        ("golf_hybrid", r"(?:hybrids?|rescues?)(?: clubs?)?"),
        ("golf_irons", r"irons?(?:(?: combo)? sets?)?"),
        ("golf_wedge", r"wedges?(?: sets?)?"),
        ("golf_chipper", r"chippers?"),
        ("golf_set", r"(?:package|clubs?|golf|piece|complete|carry|stand|bag|junior|combo) sets?"),
        ("golf_balls", r"balls?"),
        ("golf_bag", r"bags?"),
        ("golf_trolley", r"(?:trolleys?|push carts?)"),
        ("golf_glove", r"gloves?"),
        ("golf_rangefinder", r"range ?finders?"),
        ("golf_launch_monitor", r"(?:launch monitors?|simulators?)"),
        ("golf_mat", r"(?:putting|driving|hitting|chipping|practice|golf|start)(?: golf| drill)? mats?"),
        ("golf_net", r"(?:(?:practice|hitting|driving|cage) nets?|(?:practice|hitting) cages?)"),
        ("golf_tees", r"golf tees"),
        ("golf_ball_retriever", r"ball retrievers?"),
        ("golf_ball_marker", r"ball markers?"),
    )
)
# Makers whose name holds one of those words.
_GOLF_MAKERS_WITH_A_NOUN_RE = re.compile(r"(?<!\w)(?:blue tees|bag boy|golf pride)(?!\w)")
# What goes with golf's products and is none of them, after their name or anywhere in a title that names none: "Golf Ball
# Retriever", "Golf Bag Rain Cover", "Trolley Steering Knob", "Golf Den Caddie".
_GOES_WITH_GOLF_RE = re.compile(
    r"(?<!\w)(?:markers?|marking|retrievers?|holders?|knobs?|brush(?:es)?|covers?|towels?|clips?|cleaners?|batter(?:y|ies)|chargers?|"
    r"brackets?|hooks?|stations?|tools?|sticks?|spikes?|wrench(?:es)?|mitts?|umbrellas?|hoods?|capes?|pouch(?:es)?|trainers?|"
    r"gates?|cups?|mirrors?|shoes?|polos?|shirts?|pullovers?|jackets?|trousers?|shorts|hats?|caps?|visors?|socks?|belts?|"
    r"watch(?:es)?|speakers?|tags?|supertags?|spines?|spacers?|wheels?|cadd(?:y|ies?)|books?|weights?|pointers?|arch(?:es)?|"
    r"sleeves?|tripods?|sacks?|stands?|seats?|dispensers?|nets?|zip|maghub)(?!\w)"
)
# A bag that carries no clubs: a golfer's sack is a bag, a shag bag holds balls and is none.
_A_BAG_OF_ANOTHER_KIND_RE = re.compile(r"(?<!\w)(?:drawstring|shoe|duffel|duffle|boston|holdall|backpack|tote|sack)(?!\w)")
_NO_CLUBS_IN_IT_RE = re.compile(
    r"(?<!\w)(?:cool(?:er|ing)?|drinks?|valuables|accessory|range ?finder|locker|garment|tube|wash|toiletry|balls?|shag|practice|battery)(?!\w)"
)
_A_TROLLEY_S_RE = re.compile(r"(?<!\w)(?:trolleys?|motocaddy|powakaddy|clicgear)(?!\w)")
# The shelf's own kind, where the title names none of them and nothing that goes with them ("Mizuno Onboarder").
_GOLF_SHELVES = {
    "golf balls": "golf_balls",
    "golf bags": "golf_bag",
    "golf bag carts": "golf_trolley",
    "golf club grips": "golf_grip",
    "golf club headcovers": "golf_headcover",
    "golf clubs": "golf_club",
}
_CLUBS = frozenset({"putter", "golf_driver", "fairway_wood", "golf_hybrid", "golf_irons", "golf_wedge", "golf_chipper"})
# What `golf_kind` calls a thing of golf's that is none of its kinds.
GOES_WITH = "goes with"
_CROSSES_RE = re.compile(r"(?<!\w)(?:drivers?|fairways?)(?!\w)")


def is_golfs(product_type: str, category: str) -> bool:
    """Is a product on an aisle of golf: Google's "... > Golf > ..." or a shop's type "Golf" (a car's is not)."""
    if _A_CAR_RE.search(str(category or "")):
        return False
    return bool(_GOLF_SHELF_RE.search(str(category or "")) or _GOLF_TYPE_RE.search(str(product_type or "")))


def _last_of_golfs(text: str) -> tuple[int, str] | None:
    """Where the last of golf's nouns in a text ends, and its kind: the longest of those that end there."""
    named = [(match.end(), match.end() - match.start(), kind) for kind, words in _GOLF_NOUNS for match in words.finditer(text)]
    if not named:
        return None
    end, _size, kind = max(named)
    return end, kind


def golf_kind(product_type: str, category: str, lead: str, names_another: Callable[[str], bool] = lambda text: False) -> str | None:
    """The kind of golf's a product on golf's aisle is, from its title's own first part (`lead`, normalised, before
    its options); None when it is none of them (a polo shirt, a trolley's battery), and the general reading goes on.

    `names_another` says whether some words name a kind that is not golf's: a "Drive Pro Hybrid Golf Hoodie" is no
    hybrid, and a shelf alone says nothing of a title that names a polo shirt."""
    if not is_golfs(product_type, category):
        return None
    text = _GOLF_MAKERS_WITH_A_NOUN_RE.sub(" ", lead)
    # What an "and" joins comes with the thing before it: "Practice Cage and Large Deluxe Practice Mat Package".
    first = text.split(" and ", 1)[0]
    last = _last_of_golfs(first)
    if last is not None:
        text = first
    else:
        last = _last_of_golfs(text)
    shelf = " ".join(str(category or "").split(">")[-1].lower().split())
    if last is None and shelf == "golf ball markers" and re.search(r"(?<!\w)markers?\Z", text):
        # A "Dartboard Golf Poker Chip Marker": what is on it is no kind of its own.
        return "golf_ball_marker"
    if last is None:
        if names_another(text) or _GOES_WITH_GOLF_RE.search(text):
            return None
        return _GOLF_SHELVES.get(shelf)
    end, kind = last
    if kind in {"golf_headcover", "golf_ball_retriever", "golf_ball_marker"}:
        return kind
    if _GOES_WITH_GOLF_RE.search(text[end:]) or names_another(text[end:]):
        return None
    if kind in _CLUBS and _GOLF_SHELVES.get(shelf) in {"golf_grip", "golf_headcover"}:
        # "Golf Pride Pro Only Cord 88CC Putter", on the grips' shelf.
        return _GOLF_SHELVES[shelf]
    if kind == "golf_irons" and _CROSSES_RE.search(text) and "set" in text.split():
        return "golf_set"
    if kind == "golf_set" and re.search(r"(?<!\w)irons?(?!\w)", text) and "combo" in text.split() and not _CROSSES_RE.search(text):
        return "golf_irons"
    if kind == "golf_travel_cover" and _A_TROLLEY_S_RE.search(text):
        return None
    if kind == "golf_bag" and _A_BAG_OF_ANOTHER_KIND_RE.search(text):
        return "bag"
    if kind == "golf_bag" and _NO_CLUBS_IN_IT_RE.search(text):
        return GOES_WITH
    return kind


# --- Tools: a title -----------------------------------------------------------------------------------------------------

# A ratchet by itself, not the wrench, the strap or the screwdriver that has one.
_A_RATCHET = r"(?<!cordless )(?<!air )(?<!power )(?<!pneumatic )ratchets?(?! (?:handles?|wrench(?:es)?|spanners?|ring|combination|straps?|screwdrivers?|podger|adaptors?|socket))"
# On these shelves of Google's a title's own word says a tool that the vocabulary names with one word more.
_ON_ITS_SHELF = {
    "taps & dies": ((r"taps?(?= and (?:split )?dies?(?!\w))", "tap"), (r"(?<!thread )taps?(?! (?:and|wrench))", "thread tap")),
    "routing tools": ((r"(?<!wood )routers?(?! (?:and )?trimmers?)", "wood router"),),
    "tool files": ((r"(?<!hand )files?", "hand file"),),
    "planes": ((r"(?<!hand )planes?", "hand plane"),),
    "rulers": ((r"(?<!steel )rules?", "steel rule"),),
    "squares": ((r"(?<!try )squares?", "try square"),),
    "punches & awls": ((r"(?<!pin )punch(?:es)?(?! bags?)", "pin punch"),),
    "marking tools": ((r"(?<!pin )punch(?:es)?(?! bags?)", "pin punch"),),
    "flashlights": ((r"(?<!hand )(?<!head )torch(?:es)?", "hand torch"),),
    "headlamps": ((r"(?:head ?lights?|head ?lamps?|headband torch(?:es)?)", "head torch"),),
    "socket drivers": ((_A_RATCHET, "ratchet handle"),),
    "wrenches": ((_A_RATCHET, "ratchet handle"),),
    "handheld power drills": ((_A_RATCHET, "ratchet handle"),),
    "tool clamps & vises": ((r"(?<!g )(?<!screw )(?:k?clamps?|klamps?)", "g clamp"), (r"(?<!bench )vices?", "bench vice")),
    "sharpeners": ((r"(?<!blade )(?<!knife )sharpeners?", "blade sharpener"),),
    "work lights": ((r"(?<!work )(?<!inspection )lamps?", "work lamp"),),
    # A wall fan, a box fan, a roof mounted fan: what moves a room's air out of it.
    "ventilation fans": ((r"(?<!extractor )(?<!extract )(?<!extraction )(?<!exhaust )(?<!duct )(?<!axial )(?<!bathroom )(?<!shower )fans?(?! (?:motors?|speed|controllers?|switch(?:es)?|covers?|grilles?))", "ventilation fan"),),
}
_TOOLS_AISLE_RE = re.compile(r"(?:^|\|)\s*hardware\s*>\s*tools\s*>|(?:^|>)\s*fans\s*>\s*ventilation fans\s*$", flags=re.IGNORECASE)


@lru_cache(maxsize=1)
def _on_its_shelf() -> dict[str, tuple[tuple[re.Pattern[str], str], ...]]:
    return {
        shelf: tuple((re.compile(rf"(?<![\w-]){words}(?![\w-])", flags=re.IGNORECASE), said) for words, said in pairs)
        for shelf, pairs in _ON_ITS_SHELF.items()
    }


def title_on_its_shelf(title: str, category: str) -> str:
    """A tool's title, or a ventilation fan's, with the words its shelf gives a meaning of their own written as the vocabulary
    names them."""
    if not _TOOLS_AISLE_RE.search(str(category or "")):
        return title
    shelf = " ".join(str(category).split(">")[-1].lower().split())
    for words, said in _on_its_shelf().get(shelf, ()):
        title = words.sub(said, title)
    return title


# --- A search -----------------------------------------------------------------------------------------------------------

# Makers known for golf alone, and makers of other things too, whose clubs only are meant by a club's own word.
_MAKERS_OF_GOLF = (
    "taylormade", "taylor made", "callaway", "titleist", "srixon", "odyssey", "scotty cameron", "pxg", "macgregor", "ben sayers",
    "honma", "xxio", "tour edge", "us kids", "golf pride", "lamkin", "superstroke", "motocaddy", "powakaddy", "clicgear", "bagboy",
    "big max", "sun mountain", "footjoy", "ping",
)
_MAKERS_OF_CLUBS = ("cobra", "mizuno", "cleveland", "wilson", "wilson staff", "yonex")
_GOLF_MAKER_RE = re.compile(rf"(?<!\w)(?:{'|'.join(_MAKERS_OF_GOLF)})(?!\w)")
_CLUB_MAKER_RE = re.compile(rf"(?<!\w)(?:{'|'.join(_MAKERS_OF_GOLF + _MAKERS_OF_CLUBS)})(?!\w)")
_CLUB_WORD_RE = re.compile(r"(?<!\w)(drivers?|irons?|wedges?|hybrids?|rescues?|woods?)(?!\w)")
_GOLF_WORD_RE = re.compile(
    r"(?<!\w)(drivers?|irons?|wedges?|hybrids?|rescues?|woods?|balls?|bags?|trolleys?|gloves?|grips?|headcovers?|mats?|nets?|"
    r"sets?|clubs?)(?!\w)"
)
# Said whole, these are already the vocabulary's own.
_SAID_WHOLE_RE = re.compile(
    r"(?<!\w)(?:golf (?:clubs? )?(?:package )?sets?|(?:golf )?ball (?:retrievers?|markers?)|golf clubs?|(?:golf )?fairway woods?|golf (?:drivers?|irons?(?: sets?)?|wedges?|hybrids?|"
    r"rescues?(?: clubs?)?|woods?|balls?|(?:stand |cart |carry |travel |flight |trolley )?bags?|(?:push |pull |electric )?trolleys?|gloves?|"
    r"grips?|headcovers?|(?:putting |practice |chipping )?(?:mats?|nets?)|tees)|driver headcovers?|putter headcovers?|putter grips?|"
    r"(?:sand|lob|gap|pitching|approach|degree) wedges?|degree drivers?)(?!\w)"
)
# What only a club has beside a club's word: "stiff shaft driver", "graphite irons", "left handed wedge".
_SAID_OF_CLUBS_RE = re.compile(r"(?<!\w)(?:shafts?|graphite|loft|handicap|(?:left|right) handed)(?!\w)")
_THE_WORD_GOLF_RE = re.compile(r"(?<!\w)golf(?!\w)")
# "Golf mk7 mats", "vw golf boot mat", a gift set, table tennis: none of golf's.
_A_CAR_CALLED_GOLF_RE = re.compile(r"(?<!\w)(?:vw|volkswagen|gti|gtd|tdi|tsi|mk ?\d|car|boot|floor|alloys?|tyres?|wheels?|gifts?|ping pong)(?!\w)")
# A club asked for by its number, at the end of a search or before what only a club has.
_A_CLUB_BY_ITS_NUMBER_RE = re.compile(
    r"(?<!\w)([2-9]|11) ?(woods?|hybrids?|rescues?|irons?)(?= (?:golf )?clubs?\Z| (?:left|right|ladies|womens|mens)(?!\w)|\Z)"
)
# A ball asked for by its maker's line.
_A_LINE_OF_BALLS_RE = re.compile(
    r"(?<!\w)(?:pro v1x?|chrome (?:soft|tour)|tp5x?|ad333|callaway supersoft)(?!\w)|"
    # Alone, or in one of its colours: a "supersoft blanket" is a blanket.
    r"\A(?:(?:white|yellow|red|orange|pink|green|blue|matte?|golf) )*supersoft(?: (?:max|matte?|splatter|white|yellow|red|orange|pink|green|blue|\d+|pack|dozen))*\Z"
)
_MAKERS_OF_WOOD_ROUTERS_RE = re.compile(
    r"(?<!\w)(?:bosch|makita|dewalt|trend|milwaukee|ryobi|draper|einhell|hikoki|erbauer|evolution|stanley|black and decker|festool|"
    r"woodworking|joinery|worktop|laminate|palm|plunge|trim)(?!\w)"
)


def search_on_its_aisle(query: str) -> str:
    """A normalised search with golf's word written as the vocabulary names it: "taylormade driver", "golf waterproof bag",
    "ping irons" ask for a golf driver, a golf bag, golf irons; "bosch router" for a wood router."""
    if "router" in query and _MAKERS_OF_WOOD_ROUTERS_RE.search(query) and "wood router" not in query:
        return re.sub(r"(?<!\w)(?:(?:woodworking|joinery|wood working) )?router(s?)(?!\w)", r"wood router\1", query, count=1)
    if _A_CAR_CALLED_GOLF_RE.search(query):
        return query
    if _A_LINE_OF_BALLS_RE.search(query) and not re.search(r"(?<!\w)balls?(?!\w)", query):
        return f"{query} golf balls"
    numbered = _A_CLUB_BY_ITS_NUMBER_RE.search(query)
    if numbered:
        # "3 wood", "callaway 4 hybrid": the titles say "Loft:3Wood 15*", "Loft:4Hybrid 20*"; irons are sold together.
        number, club = numbered.group(1), numbered.group(2)[:4]
        said = {"wood": f"{number}wood fairway wood", "iron": f"{number} golf irons"}.get(club, f"{number}hybrid golf hybrid")
        after = re.sub(r"\A (?:golf )?clubs?(?!\w)", "", query[numbered.end():])
        return " ".join(f"{_THE_WORD_GOLF_RE.sub(' ', query[: numbered.start()])} {said} {after}".split())
    if _THE_WORD_GOLF_RE.search(query) or _GOLF_MAKER_RE.search(query):
        words = _GOLF_WORD_RE
    elif _CLUB_MAKER_RE.search(query) or _SAID_OF_CLUBS_RE.search(query):
        words = _CLUB_WORD_RE
    else:
        return query
    named = list(words.finditer(query))
    if not named and not _SAID_WHOLE_RE.search(query):
        return query
    # "Left handed golf clubs": the titles say "Hand:Left" and "Left Hand".
    query = re.sub(r"(?<!\w)(left|right) handed(?!\w)", r"\1 hand", query)
    if _SAID_WHOLE_RE.search(query):
        return query
    named = list(words.finditer(query))
    at = named[-1].start()
    before, after = (_THE_WORD_GOLF_RE.sub(" ", part) for part in (query[:at], query[at:]))
    return " ".join(f"{before} golf {after}".split())


# What a golfer looks for first of each maker, by its name alone ("callaway", "titleist golf"); a maker of other things
# too is asked so only with the word "golf".
_CLUBS_FIRST = ("golf driver", "golf irons", "putter", "golf balls", "golf bag", "golf wedge", "golf gloves")
_LOOKED_FOR_OF = {
    "titleist": ("golf balls", "golf driver", "golf bag", "golf irons", "golf gloves", "golf wedge"),
    "scotty cameron": ("putter",),
    "odyssey": ("putter", "putter headcover"),
    "motocaddy": ("golf trolley", "golf bag"),
    "powakaddy": ("golf trolley", "golf bag"),
    "clicgear": ("golf trolley", "golf bag"),
    "footjoy": ("golf gloves", "golf shoes", "golf polo", "golf jacket"),
    "golf pride": ("golf grips",),
    "lamkin": ("golf grips",),
    "superstroke": ("putter grip",),
}
_ASKED_ALONE = frozenset(
    {"taylormade", "callaway", "titleist", "srixon", "scotty cameron", "odyssey", "pxg", "ben sayers", "motocaddy", "powakaddy",
     "clicgear", "footjoy", "golf pride", "lamkin", "superstroke"}
)
_ASKED_WITH_GOLF = frozenset({"ping", "cobra", "mizuno", "cleveland", "wilson", "macgregor", "yonex"})


def golf_makers_searches(query: str) -> tuple[str, ...]:
    """What a search of a golf maker's name alone may mean, as searches; none for any other search."""
    words = " ".join(str(query or "").lower().split())
    maker = re.sub(r"\s+golf(?:\s+(?:equipment|gear))?$", "", words)
    if maker not in _ASKED_ALONE and not (maker in _ASKED_WITH_GOLF and maker != words):
        return ()
    return tuple(f"{maker} {name}" for name in _LOOKED_FOR_OF.get(maker, _CLUBS_FIRST))
