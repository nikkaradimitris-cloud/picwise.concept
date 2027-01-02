"""What colour a title says its product is.

Readings that a word alone gets wrong (2026-12-27, the searches of colours read on the server's catalogue):

- **A maker's name says no colour of what it makes.** "Red jacket" had answered with sixteen of Red Run's in navy, green and
  black, "green jacket" with Galvin Green's, "white jacket" with Off-White's black ones, "black drill" with Black & Decker's.
- **What is worn is of the first colour its title names.** A trainer titled "Cream White / Core Black / Gum" is a cream one with
  black in it, "Light Brown/University Red" a brown one: half of "red shoes" were white, brown or grey. A lamp in "black/gold" is
  read by both, as before, and so is a search of two colours ("black and white trainers").
- **A title may list the colours a thing comes in, and end with the one it is** (`without_the_colours_it_comes_in`).
"""
from __future__ import annotations

import re
from functools import lru_cache

# The colours a search says. Gold and silver are metals too, and a maker's name may say them of what it makes.
COLOURS = frozenset(
    "black white grey gray red blue green yellow orange pink purple brown beige cream navy teal ivory charcoal khaki olive burgundy "
    "turquoise lilac mint coral mustard violet".split()
)
# With these a title's list of colours is read; none of them is taken for the colour a search says.
_SHADES = COLOURS | frozenset(
    "gold silver bronze copper multi multicolor multicolour multicoloured multicolored camo camouflage nude bone tan camel indigo ink aqua "
    "cyan magenta fuchsia salmon crimson scarlet maroon oatmeal ecru alumina putty gum platinum graphite anthracite oyster taupe mocha "
    "caramel emerald jade lime volt titanium chocolate blush cobalt mauve".split()
)
# Shades too, where they end a colour's name ("Wine Red" is red; "Shock Rose"), and words of other names before ("Stone Island").
_SHADES_AT_THE_END = _SHADES | frozenset("rose sand stone rust wine plum slate denim forest chalk sail honey sage neon carbon ice birch peach sky royal".split())
_PARTS_RE = re.compile(r"(\s+[-\u2013\u2014|]\s+|[()|,;])")
_JOINED_RE = re.compile(r"\s*-\s*")
_LINES = frozenset({"-", "\u2013", "\u2014"})
_SIZE_WORDS = frozenset(
    "one size os xxs xs s m l xl xxl xxxl small medium large extra regular petite tall short long slim standard wide narrow uk us eu fits all most "
    "mens men's men womens women's women ladies unisex kids junior boys girls adult adults baby toddler left right hand pack set of pair "
    "sleeve sleeves sleeved sleeveless leg length width waist neck crew hooded zip with without fit fitted".split()
)


def _names_a_colour(piece: str, *, most: int = 3) -> bool:
    words = re.findall(r"[^\W\d_]+", piece)
    return bool(words) and len(words) <= most and (words[0] in _SHADES or words[-1] in _SHADES_AT_THE_END)


def _ends_with_a_colour(piece: str) -> bool:
    """"Textile Motorcycle Jacket Grey", before "/Red"."""
    words = re.findall(r"[^\W\d_]+", piece)
    return bool(words) and words[-1] in _SHADES


def _says_a_colour(piece: str) -> bool:
    """" Track Red-Fossil", after "Coconut Milk": a colour's name with a colour in it, wherever it stands."""
    words = re.findall(r"[^\W\d_]+", piece)
    return not words or (len(words) <= 5 and any(word in _SHADES for word in words))


def _is_a_size(piece: str) -> bool:
    """A size, a fit, a code or whom it is for, which stands before a colour: "36.5", "one size", "dd1391-004", "petite"."""
    words = piece.split()
    return any(character.isdigit() for character in piece) or all(word in _SIZE_WORDS for word in words) or "with" in words


def _first_of(part: str, *, after_the_name: bool) -> str:
    """One part of a title, of its colours the first alone: "35 / black/metallic silver/white" is "35 / black". After the
    product's name a list begins with the colour's own name, whatever it is: "36 / starfish / black / white" is no black shoe."""
    pieces, kept, found = part.split("/"), [], False
    for piece in pieces:
        if found and (_names_a_colour(piece, most=5) or _says_a_colour(piece)):
            # Another of its colours; a size or a code is dropped with them, no search asks a colour of it.
            continue
        if not found:
            # "white-mystic-dates-wolf grey": joined by lines, the first again. "Black t-shirt" is no such list.
            first, *others = _JOINED_RE.split(piece.strip())
            if _names_a_colour(first) and any(_names_a_colour(other) for other in others):
                piece = first
            found = _names_a_colour(piece) or _ends_with_a_colour(piece)
            if not found and after_the_name and len(piece.split()) <= 3 and not _is_a_size(piece.strip()):
                found = True
        kept.append(piece)
    return "/".join(kept)


@lru_cache(maxsize=16384)
def first_colours(text: str) -> str:
    """`text` (in small letters) without the colours that come second in its lists of colours; any other text as it is."""
    if "/" not in text and "-" not in text:
        return text
    split = _PARTS_RE.split(text)
    # A part after a line set apart by spaces: what the shop says of this one, after the product's name.
    return "".join(
        part if place % 2 else _first_of(part, after_the_name=place > 0 and split[place - 1].strip() in _LINES)
        for place, part in enumerate(split)
    )


_A_SHADE = rf"(?:[a-z]+ )?(?:{'|'.join(sorted(_SHADES, key=len, reverse=True))})"
# "Sofa \u2013 Mocha, Grey & Beige Living Room Seating": what a part of the title opens with, after the thing's name. "Navy & White Striped T-Shirt" is
# of two colours at once, and so is "black/white".
_COMES_IN_RE = re.compile(
    rf"(?P<before>\s[-\u2013\u2014|]\s+)(?P<list>{_A_SHADE}(?:\s*,\s*{_A_SHADE})*\s*(?:,|&|(?<=\s)and(?=\s))\s*{_A_SHADE})(?![\w-])"
)
_THE_LAST_PART_RE = re.compile(r"\A(.*\S)\s+[-\u2013\u2014|]\s+(\S.*)\Z", flags=re.DOTALL)
_SAID_OF_A_SHADE = frozenset("dark light deep pale bright soft warm off mid jet baby royal sky steel stone".split())


@lru_cache(maxsize=16384)
def without_the_colours_it_comes_in(title: str) -> str:
    """`title` (in small letters) without the list of the colours a thing comes in, when it ends with the one it is: "naples sofa \u2013 mocha, grey &
    beige living room seating - beige" is no grey sofa. One shop writes the 110 sofas and armchairs of its own so, each colour a product:
    "grey sofa" showed the beige one (1 January 2027). Any other title as it is."""
    if "&" not in title and "," not in title and " and " not in title:
        return title
    parts = _THE_LAST_PART_RE.match(title)
    if parts is None:
        return title
    own = re.findall(r"[a-z]+", parts[2].split("/")[0])
    # A colour and nothing else: "- gold legs" says what the legs are.
    if not own or not _SHADES.intersection(own) or not all(word in _SHADES or word in _SAID_OF_A_SHADE for word in own):
        return title
    listed = _COMES_IN_RE.search(parts[1])
    if listed is None:
        return title
    shades = _SHADES & set(re.findall(r"[a-z]+", listed["list"]))
    if not shades.intersection(own) or shades == {"black", "white"} and "," not in listed["list"]:
        # Black and white is how one thing looks: "Checked Rug - Black & White - Black"; "Desk - Black, White - Black" comes in both.
        return title
    return f"{title[: listed.start('list')]}{title[listed.end('list') :].lstrip()}"


@lru_cache(maxsize=8192)
def maker_with_a_colour(brand: str) -> tuple[frozenset[str], re.Pattern[str]] | None:
    """The words of a maker's name that has a colour in it, and the name as a title writes it ("Black & Decker", "BLACK+DECKER"),
    or its first two words; None for any other maker."""
    words = [word for word in re.findall(r"[^\W_]+", brand) if word not in {"and", "the"}]
    if COLOURS.isdisjoint(words):
        return None
    if len(words) > 2 and not COLOURS.isdisjoint(words[:2]):
        # "Blue Tees Golf" is "Blue Tees" in its titles.
        words = words[:2]
    return frozenset(words), re.compile(rf"(?<!\w){r'[\W_]+(?:and[\W_]+)?'.join(map(re.escape, words))}(?!\w)", flags=re.IGNORECASE)
