"""What a maker is known for, for a search of its name alone when the shops have nothing of it (30 December 2026), and whose name the words
beside a thing are (31 December).

"Casio", "dyson", "timberland" and "tefal" ended on "No products found". Beside a thing the same names were answered with the thing and the note
"PicWise could not match: casio"; so is the name alone now, with the thing people want of it. Asked only when the search has found nothing: a
maker the shops have is answered with its own products (`brand_list`), and one whose thing they do not have either stays without an answer.

Only makers known in the UK for one thing before all others. Left out are the shops ("ikea", "argos"), and the names whose word is a thing or
another maker's line ("omega", "tiffany", "ninja", "shark", "wilson").

A name made of everyday words is another matter: "north face jacket", "river island dress" and "hugo boss t shirt" ended on "No products
found" where "canada goose jacket" showed the jackets, because "face", "island" and "boss" are words a jacket cannot explain (a "life jacket" is
no jacket, and must not be answered with one). They are the maker's (`maker_beside`): the thing is answered, and the note says whose name
was not matched. Again only when the search has found nothing.

A scent's house is known by its whole name (2 January 2027; `house_of_scents_beside`): "john galliano perfume" was answered with John Varvatos', "taylor swift
perfume" with Taylor of London's and "yves rocher perfume" with Yves Saint Laurent's, because one word of the name is in theirs and the other was left out.
Asked also when the search has found something.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple

from picwise_providers.brand_list import plain, slips
from picwise_providers.sellers_labels import houses_of_scents

_BY_THING: tuple[tuple[str, str], ...] = (
    ("watch", "casio, g shock, gshock, tissot, rolex, tag heuer, swatch, timex, rotary, sekonda, lorus, longines, breitling, tudor, daniel wellington, cluse, "
              "olivia burton, accurist, bulova, festina, patek philippe, audemars piguet, hublot, panerai, raymond weil, vostok"),
    ("smart watch", "garmin, amazfit, withings, suunto"),
    ("vacuum cleaner", "dyson, vax, henry, numatic, bissell, gtech, irobot, roomba, roborock, ecovacs, dreame"),
    ("coffee machine", "nespresso, gaggia, tassimo, dolce gusto, jura, lavazza, krups, de longhi, delonghi, sage appliances"),
    ("kettle", "russell hobbs, morphy richards, breville, smeg, dualit"),
    ("air fryer", "cosori"),
    ("pan", "tefal, le creuset, circulon, meyer, greenpan, hexclad, our place"),
    ("mixer", "kitchenaid, kenwood"),
    ("jacket", "north face, the north face, patagonia, barbour, canada goose, moncler, columbia, helly hansen, regatta, craghoppers, trespass, berghaus, rab, "
               "arcteryx, jack wolfskin, mountain warehouse, superdry, stone island, parajumpers, napapijri, belstaff, schott"),
    ("jeans", "levis, levi, levi's, levi strauss, wrangler, true religion"),
    ("polo shirt", "fred perry"),
    ("leggings", "gymshark, lululemon, sweaty betty, alo yoga"),
    ("shoes", "clarks, kickers, hotter, rieker, hush puppies, geox, kurt geiger, dune london, steve madden, loake, grenson, jimmy choos, louboutin, toms, start rite"),
    ("boots", "timberland, dr martens, doc martens, merrell, blundstone, red wing"),
    ("running shoes", "hoka, on running, brooks, salomon, altra"),
    ("trainers", "skechers, balenciaga, golden goose, veja, axel arigato"),
    ("handbag", "radley, kipling, mulberry, kate spade, longchamp, louis vuitton, hermes, fiorelli, strathberry, telfar, lulu guinness"),
    ("backpack", "herschel, eastpak, fjallraven, jansport"),
    ("water bottle", "chillys, chilly's, hydro flask, yeti, camelbak, stanley cup"),
    ("mattress", "emma, simba, silentnight, sealy, tempur, dormeo, otty, nectar, sleepeezee, hypnos, slumberland, rest assured, vispring, casper"),
    ("drill", "ryobi, hikoki, metabo, parkside, erbauer, hilti, mac allister"),
    ("chainsaw", "stihl, husqvarna"),
    ("lawn mower", "flymo, hayter, qualcast, mountfield, atco"),
    ("headphones", "bose, beats, beats by dre, jbl, sennheiser, skullcandy, soundcore, audio technica, bang and olufsen"),
    ("bluetooth speaker", "sonos, marshall, ultimate ears"),
    ("smart speaker", "google nest, google home, amazon echo, echo dot, echo show, alexa"),
    ("gaming headset", "steelseries, hyperx, turtle beach"),
    ("tv", "hisense, tcl, toshiba, panasonic"),
    ("smartphone", "oneplus, google pixel, motorola, nokia, oppo, huawei"),
    ("toys", "playmobil, sylvanian families, jellycat, squishmallow, squishmallows, nerf, scalextric, hornby, fisher price, vtech, melissa and doug, "
             "paw patrol, peppa pig, bluey, my little pony, polly pocket, transformers"),
    ("necklace", "monica vinader, missoma, swarovski, astrid and miyu, abbott lyon, mejuri"),
    ("charm bracelet", "pandora, thomas sabo"),
    ("perfume", "dior, chanel, jo malone, maison margiela, byredo, le labo, diptyque, penhaligons, maison francis kurkdjian, acqua di parma, "
                "estee lauder, elizabeth arden, molton brown, aesop, miu miu, derek lam, van cleef and arpels, jesus del pozo, eight and bob"),
    ("bicycle", "raleigh, specialized, trek, brompton, cannondale, ribble, boardman"),
    ("exercise bike", "peloton, wattbike"),
    ("treadmill", "nordictrack, bowflex"),
    ("rowing machine", "concept 2, concept2, hydrow, waterrower"),
    ("garden shed", "keter, rowlinson, yardmaster, biohort"),
    ("pizza oven", "ooni, gozney"),
    ("golf clubs", "pxg, honma, wilson staff, ben hogan golf, macgregor golf"),
)
_THING_OF = {name.strip(): thing for thing, names in _BY_THING for name in names.split(",")}
# A model's number says that thing too only of who makes nothing else: what is worn or carried, and the phones ("levis 501", "nokia 3310"). Who
# makes machines makes many, each by a number of its own: a "casio fx-83gtx" is a calculator, a "smeg fab28" a fridge, a "dyson hd08" a hair
# dryer. Of theirs only the numbers people know the thing by.
_NUMBERED = frozenset(
    {"watch", "jacket", "jeans", "polo shirt", "leggings", "shoes", "boots", "running shoes", "trainers", "handbag", "backpack", "smartphone"}
)
_NUMBERS_OF = {"dyson": re.compile(r"v\d+"), "casio": re.compile(r"(?:f|w|a|ae|la|ga|gw|dw|mtp)-?\d\w*")}
# Things themselves and no makers: what is asked beside them has to fit them, and any other is no answer ("echo dot charger").
_NO_MAKERS = frozenset({"google nest", "google home", "amazon echo", "echo dot", "echo show", "google pixel", "stanley cup"})

# Makers of many things, their names made of everyday words: known beside a thing, never alone.
_OF_MANY_THINGS = (
    "river island, ted baker, all saints, hugo boss, stone island, under armour, crew clothing, weird fish, jack wills, jack and jones, club monaco, "
    "french connection, tory burch, roman originals, yours clothing, mountain hardwear, palm angels, represent clothing, dare 2b, ma strum, rip curl, "
    "the couture club, sik silk, house of cb, never fully dressed, holland cooper, phase eight, gym king, broken planet, hey dude, base london, fly london, "
    "ray ban, le specs, osprey london, jean paul gaultier, sol de janeiro, victoria's secret, joseph joseph, george foreman, jamie oliver, mary berry, "
    "black and decker, happy plugs, cambridge audio, house of marley"
)
# Words of their own too: a "diesel heater", a "gap filler", a "mint velvet sofa" and a "sea salt grinder" are of no maker. A maker's only before
# what is worn or carried.
_BEFORE_WHAT_IS_WORN = (
    "diesel, gap, boss, fat face, white stuff, new look, free people, mint velvet, sea salt, off white, black diamond, snow peak, pull and bear, "
    "pretty little thing, little mistress, good for nothing, red or dead, on cloud, new rock, flight club, little life"
)
_WORN = frozenset(
    "jacket coat dress skirt jumper hoodie sweatshirt cardigan shirt top blouse polo jeans trousers chinos joggers shorts tracksuit suit blazer trainers shoes "
    "boots bag handbag backpack belt watch sunglasses cap hat scarf gloves socks underwear boxers perfume aftershave".split()
)
# People and houses whose scents are searched by their whole name, beside those of `sellers_labels` (none of whom every shop has). Names, not a rule: a rule
# that took the word beside a first name for a surname lost "yves laurent", "tom ombre leather" and "charlotte tillberry" (2 January 2027).
_MORE_HOUSES_OF_SCENTS = (
    "anne klein, david yurman, donna hay, georgina goodman, hannah montana, jennifer aniston, jessica mcclintock, jessica simpson, judith leiber, "
    "julien macdonald, karen millen, kylie jenner, mary kay, mary quant, michael buble, michael jordan, nicole farhi, nicole miller, paul mitchell, "
    "peter thomas roth, stella cadente, thomas kosmala, tommy bahama, victoria beckham"
)
# Asked of a scent alone: of anything else a word of the name may say whose it is ("michael jordan trainers" are Nike's Jordans).
_A_SCENT_RE = re.compile(r"\b(?:perfumes?|parfum|fragrances?|scents?|after ?shaves?|colognes?|edp|edt|toilette|body (?:mist|spray)s?)\b")
_SAID_WITH_IT = frozenset({"the", "and", "by", "from"})


def _plain(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower().replace("\u2019", "'"))


def _words_of(name: str) -> tuple[str, ...]:
    return tuple(word for word in map(_plain, name.split()) if word and word not in _SAID_WITH_IT)


# Each name with whether it is one only before what is worn, the longest first. Of the makers of one thing those of two words or more: beside a
# thing one word nobody knows ("casio watch") is left out and said already.
_NAMES = sorted(
    {
        **{_words_of(name): False for name in (*_THING_OF, *_OF_MANY_THINGS.split(",")) if len(_words_of(name)) > 1 and name not in _NO_MAKERS},
        **{_words_of(name): True for name in _BEFORE_WHAT_IS_WORN.split(",")},
    }.items(),
    key=lambda pair: (-len(pair[0]), pair[0]),
)


# A house that signs its scents with more than one name: "giorgio armani diamonds" and "stronger with you" are Emporio Armani's.
_LINES_OF = {"armani": ("Armani", frozenset({"giorgio", "emporio", "armani", "exchange"}))}
# A moisturiser without one.
_NO_SCENT_RE = re.compile(r"\b(?:fragrance|perfume|scent) ?free\b")
# Of a search for a scent, what says no more than that.
_OF_ANY_SCENT = frozenset(
    "perfume perfumes parfum fragrance fragrances scent scents cologne colognes eau de for by from the a an and of with in to on new best cheap cheapest buy".split()
)


# How a scent's title says whom it is for.
_FOR_WOMEN, _FOR_MEN = frozenset("woman women womens her hers she femme donna lady ladies".split()), frozenset("man men mens him his he homme uomo gentleman".split())
_SAID_AS = {**dict.fromkeys(_FOR_WOMEN, _FOR_WOMEN), **dict.fromkeys((*_FOR_MEN, "aftershave", "aftershaves"), _FOR_MEN | {"aftershave"})}


def other_words_of_a_scent(rest: str) -> list[str]:
    """What a search for a house's scent asks beside that, word by word: "aftershave 100ml", "body mist"; never "eau de parfum"."""
    words = re.sub(r"\bafter shave", "aftershave", re.sub(r"\b(\d+) (ml|oz)\b", r"\1\2", plain(rest)))
    return list(dict.fromkeys(word for word in words.split() if word not in _OF_ANY_SCENT))


def says_of_a_scent(title: str, word: str) -> bool:
    """Whether a scent's title says a word of a search, or whom it is for in another word ("Paul Smith Woman", for women)."""
    return not _SAID_AS.get(word, {word}).isdisjoint(plain(title).split())


class HouseOfScents(NamedTuple):
    """Whose scent a search asks for by the whole name: as it was typed, the rest of the search, the name's words (the house's and the typed ones), and the name
    as the house writes it."""

    typed: str
    rest: str
    words: frozenset[str]
    shown: str
    # The name of all the house's lines, and the words they are signed with: makers said by them are its own.
    goes_by: str
    kin: frozenset[str]


@lru_cache(maxsize=1)
def _houses_by_length() -> tuple[tuple[tuple[str, ...], str], ...]:
    """The names of two words or more, the longest first: of one word no part can be left out."""
    named = {**houses_of_scents(), **{plain(name): name.strip().title() for name in _MORE_HOUSES_OF_SCENTS.split(",")}}
    return tuple(sorted(((tuple(name.split()), shown) for name, shown in named.items() if " " in name), key=lambda pair: (-len(pair[0]), pair[0])))


def _is_said(typed: str, word: str, last: bool) -> bool:
    """A word of a name as people type it: itself, a last name's "'s", or a long one with one slip ("galiano")."""
    return typed == word or (last and typed == f"{word}s") or (len(word) >= 6 and typed[:1] == word[0] and slips(typed, word) == 1)


def house_of_scents_beside(search: str) -> HouseOfScents | None:
    """The house or the person whose scent a search asks for, by the whole name ("john galliano perfume"); None for any other search."""
    if not _A_SCENT_RE.search(plain(search)) or _NO_SCENT_RE.search(plain(search)):
        return None
    typed = str(search).split()
    # "Yves-Rocher" is two words, "&" none.
    parts = [(part, at) for at, word in enumerate(typed) for part in plain(word).split()]
    for name, shown in _houses_by_length():
        for first in range(len(parts) - len(name) + 1):
            held = parts[first : first + len(name)]
            if all(_is_said(part, word, place == len(name) - 1) for place, ((part, _at), word) in enumerate(zip(held, name))):
                start, end = held[0][1], held[-1][1] + 1
                rest = " ".join([*typed[:start], *typed[end:]])
                # "Paco Rabanne-perfume": the thing is in the name's own word.
                words = frozenset((*name, *(part for part, _at in held)))
                goes_by, lines = _LINES_OF.get(name[-1], (shown, frozenset()))
                named = HouseOfScents(" ".join(typed[start:end]).strip(" ,.;:!?\"()"), rest, words, shown, goes_by, words | lines)
                return named if _A_SCENT_RE.search(plain(rest)) else None
    return None


def _is_worn(words: list[str]) -> bool:
    return any(word in _WORN or word.removesuffix("s") in _WORN or word.removesuffix("es") in _WORN for word in words)


def known_for(search: str) -> str:
    """The thing a maker is known for, when the search is the maker's name and nothing more, or a model's number with it that says that
    thing ("dyson v15", "levis 501"; `_NUMBERED`, `_NUMBERS_OF`); "" for any other search. A model with a name of its own is not known here
    to be that thing ("dyson airwrap")."""
    words = str(search or "").lower().replace("\u2019", "'").split()
    numbers = [word for word in words if any(letter.isdigit() for letter in word)]
    maker = " ".join(word for word in words if word not in numbers)
    if not numbers or " ".join(words) in _THING_OF:
        return _THING_OF.get(" ".join(words), "")
    thing, known = _THING_OF.get(maker, ""), _NUMBERS_OF.get(maker)
    return thing if (all(map(known.fullmatch, numbers)) if known else thing in _NUMBERED) else ""


def maker_beside(search: str) -> tuple[str, str]:
    """A maker's name in a search that asks for something of its, and the rest of the search, both as they were typed: "The North Face
    jacket" is ("The North Face", "jacket"). ("", "") where no maker is named, or nothing else is asked."""
    typed = str(search or "").split()
    plain = [_plain(word) for word in typed]
    places = [at for at, word in enumerate(plain) if word and word not in _SAID_WITH_IT]
    for name, worn_only in _NAMES:
        for first in range(len(places) - len(name) + 1):
            held = places[first : first + len(name)]
            if tuple(plain[at] for at in held) != name:
                continue
            start, end = held[0], held[-1] + 1
            while start and plain[start - 1] in _SAID_WITH_IT:
                start -= 1
            rest = [*typed[:start], *typed[end:]]
            asked = [word for word in map(_plain, rest) if word]
            if not asked or (worn_only and not _is_worn(asked)):
                return "", ""
            # "The" is the name's own; "by" and "from" are nobody's.
            named = next(at for at in range(start, end) if plain[at] not in _SAID_WITH_IT - {"the"})
            return " ".join(typed[named:end]), " ".join(rest)
    return "", ""
