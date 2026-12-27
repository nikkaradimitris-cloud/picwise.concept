"""What colour a title says its product is.

Two readings that a word alone gets wrong (2026-12-27, the searches of colours read on the server's catalogue):

- **A maker's name says no colour of what it makes.** "Red jacket" had answered with sixteen of Red Run's in navy, green and
  black, "green jacket" with Galvin Green's, "white jacket" with Off-White's black ones, "black drill" with Black & Decker's.
- **What is worn is of the first colour its title names.** A trainer titled "Cream White / Core Black / Gum" is a cream one with
  black in it, "Light Brown/University Red" a brown one: half of "red shoes" were white, brown or grey. A lamp in "black/gold" is
  read by both, as before, and so is a search of two colours ("black and white trainers").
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
    "caramel emerald jade lime volt titanium".split()
)
# Shades too, where they end a colour's name ("Wine Red" is red; "Shock Rose"), and words of other names before ("Stone Island").
_SHADES_AT_THE_END = _SHADES | frozenset("rose sand stone rust wine plum slate denim forest chalk sail honey sage neon carbon ice birch peach sky royal".split())
_PARTS_RE = re.compile(r"(\s+[-\u2013\u2014|]\s+|[()|,;])")
_JOINED_RE = re.compile(r"\s*-\s*")


def _names_a_colour(piece: str, *, most: int = 3) -> bool:
    words = re.findall(r"[^\W\d_]+", piece)
    return bool(words) and len(words) <= most and (words[0] in _SHADES or words[-1] in _SHADES_AT_THE_END)


def _ends_with_a_colour(piece: str) -> bool:
    """"Textile Motorcycle Jacket Grey", before "/Red"."""
    words = re.findall(r"[^\W\d_]+", piece)
    return bool(words) and words[-1] in _SHADES


def _first_of(part: str) -> str:
    """One part of a title, of its colours the first alone: "35 / black/metallic silver/white" is "35 / black"."""
    pieces, kept, found = part.split("/"), [], False
    for piece in pieces:
        if found and (_names_a_colour(piece, most=5) or not re.search(r"[^\W\d_]", piece)):
            # Another of its colours; a size or a code is dropped with them, no search asks a colour of it.
            continue
        if not found:
            # "white-mystic-dates-wolf grey": joined by lines, the first again. "Black t-shirt" is no such list.
            first, *others = _JOINED_RE.split(piece.strip())
            if _names_a_colour(first) and any(_names_a_colour(other) for other in others):
                piece = first
            found = _names_a_colour(piece) or _ends_with_a_colour(piece)
        kept.append(piece)
    return "/".join(kept)


@lru_cache(maxsize=16384)
def first_colours(text: str) -> str:
    """`text` (in small letters) without the colours that come second in its lists of colours; any other text as it is."""
    if "/" not in text and "-" not in text:
        return text
    return "".join(part if place % 2 else _first_of(part) for place, part in enumerate(_PARTS_RE.split(text)))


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
