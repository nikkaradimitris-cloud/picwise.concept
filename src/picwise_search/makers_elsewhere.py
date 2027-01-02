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
"""
from __future__ import annotations

import re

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
# People whose scents and cosmetics are searched by their first and last name, and whose first name begins another house's: "john galliano perfume" was
# answered with John Varvatos', "taylor swift perfume" with Taylor of London's, "yves rocher perfume" with Yves Saint Laurent's (1 January 2027). Names, not
# a rule: a rule that took the word beside a first name for a surname lost "yves laurent", "tom ombre leather" and "charlotte tillberry" (2 January).
_PEOPLE_OF_SCENTS = (
    "anna sui, anne klein, antonio puig, christina aguilera, david yurman, donna hay, elizabeth taylor, georgina goodman, hannah montana, "
    "jacques fath, jean patou, jeanne lanvin, jennifer aniston, jennifer lopez, jessica mcclintock, jessica simpson, john galliano, john richmond, judith leiber, "
    "julien macdonald, karen millen, kate moss, kate spade, katy perry, kim kardashian, kylie jenner, kylie minogue, laura ashley, laura mercier, mariah carey, "
    "mary kay, mary quant, michael buble, michael jordan, nicole farhi, nicole miller, paloma picasso, paul mitchell, peter thomas roth, robert piguet, "
    "sarah jessica parker, sean john, stella cadente, taylor swift, ted lapidus, thomas kosmala, tom tailor, tommy bahama, victoria beckham, vince camuto, yves rocher"
)
# Asked of a scent alone: of anything else a word of the name may say whose it is ("michael jordan trainers" are Nike's Jordans).
_A_SCENT = frozenset("perfume perfumes parfum fragrance fragrances scent scents aftershave aftershaves cologne colognes edp edt toilette".split())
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


_PEOPLE = sorted((_words_of(name) for name in _PEOPLE_OF_SCENTS.split(",")), key=lambda name: (-len(name), name))


def person_beside(search: str) -> tuple[str, str, tuple[str, ...]]:
    """Whose scent a search asks for, of those known by a first and last name that another house's begins with (`_PEOPLE_OF_SCENTS`): the name as typed,
    the rest of the search, and the name's words; ("", "", ()) for any other search, or one that asks for no scent."""
    typed = str(search or "").split()
    plain = [_plain(word) for word in typed]
    for name in _PEOPLE if _A_SCENT.intersection(plain) else ():
        for start in range(len(plain) - len(name) + 1):
            if tuple(plain[start : start + len(name)]) == name:
                return " ".join(typed[start : start + len(name)]), " ".join([*typed[:start], *typed[start + len(name) :]]), name
    return "", "", ()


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
