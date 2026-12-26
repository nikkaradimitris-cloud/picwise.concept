"""What a bed's size is in centimetres: "King size (5ft)" is 150 × 200 cm, and a European king is not.

A shopper for a mattress is told "5ft", "king" and "150 x 200 cm" by three shops for the same thing, and a European
mattress of the same name does not fit a British frame. The pages of mattresses and of beds say each size once, in feet
and in centimetres, beside how many are in stock (owner, 2026-12-26: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι
στέκει και είναι σωστό»).

The sizes are the trade's own, the same at every shop: read on 2026-12-26 at Which? ("UK bed sizes: bed and mattress
size guide"), Dreams and Silentnight. A size is known by its page's own name, "(4ft6)" or "(140 x 200 cm)"; a page that
names none is told nothing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class BedSize:
    name: str
    wide: int
    long: int
    # The width as a British shop says it; none of a European size, which is sold by its centimetres.
    feet: str = ""

    @property
    def centimetres(self) -> str:
        return f"{self.wide} \u00d7 {self.long} cm"

    @property
    def length_in_feet(self) -> str:
        return {190: "6ft 3in", 200: "6ft 6in"}[self.long]


BRITISH = {
    "2ft6": BedSize("Small single", 75, 190, "2ft 6in"),
    "3ft": BedSize("Single", 90, 190, "3ft"),
    "4ft": BedSize("Small double", 120, 190, "4ft"),
    "4ft6": BedSize("Double", 135, 190, "4ft 6in"),
    "5ft": BedSize("King size", 150, 200, "5ft"),
    "6ft": BedSize("Super king", 180, 200, "6ft"),
}
EUROPEAN = {
    "90 x 200": BedSize("European single", 90, 200),
    "140 x 200": BedSize("European double", 140, 200),
    "160 x 200": BedSize("European king", 160, 200),
}
_FEET = re.compile(r"\((\dft6?)\)")
_CENTIMETRES = re.compile(r"\((\d{2,3} x \d{3}) cm\)")


def size_of(name: str) -> BedSize | None:
    """The size a page's name says: of "King size (5ft) mattresses" the British king size."""
    feet = _FEET.search(name)
    if feet:
        return BRITISH.get(feet.group(1))
    centimetres = _CENTIMETRES.search(name)
    return EUROPEAN.get(centimetres.group(1)) if centimetres else None


def said_of(name: str) -> str:
    """The sentence of a size's own page: "A king size mattress is 150 × 200 cm (5ft × 6ft 6in)."; of a page of beds,
    the mattress such a bed takes. Nothing of a page that names no size, or is of neither."""
    size = size_of(name)
    if size is None:
        return ""
    called = size.name if size.name.startswith("European") else size.name.lower()
    if "mattress" in name.lower():
        words = f"A {called} mattress is {size.centimetres}"
    elif re.search(r"\bbeds?\b", name, re.I):
        words = f"A {called} bed takes a mattress of {size.centimetres}"
    else:
        return ""
    return f"{words} ({size.feet} \u00d7 {size.length_in_feet})." if size.feet else f"{words}, not a British size."
