"""What the marks on a page's tyres say: of "205/55 R16 91V", 91 is up to 615 kg on each tyre and V up to 149 mph.

A shopper for a size meets the same tyre as 91V, 94W XL and 91H at different prices, and no shop's list says what
the difference is. A page of tyres says it once, for the marks its own tyres carry tonight, with how many of them
carry each (owner, 2026-12-26: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»).

The two tables are the trade's own, the same for every maker (UNECE Regulation 30; read on 2026-12-26 as the
Northern Territory Government prints the loads, nt.gov.au "Tyre load and speed rating", and Kwik Fit the speeds in
miles an hour). A mark that is in neither is not told.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

_FROM = 62
# The kilograms of load indexes 62 to 126, in order.
_KILOGRAMS = (
    265, 272, 280, 290, 300, 307, 315, 325, 335, 345, 355, 365, 375, 387, 400, 412, 425, 437, 450, 462, 475, 487, 500, 515,
    530, 545, 560, 580, 600, 615, 630, 650, 670, 690, 710, 730, 750, 775, 800, 825, 850, 875, 900, 925, 950, 975, 1000,
    1030, 1060, 1090, 1120, 1150, 1180, 1215, 1250, 1285, 1320, 1360, 1400, 1450, 1500, 1550, 1600, 1650, 1700,
)
_MILES = {"Q": 99, "R": 106, "S": 112, "T": 118, "U": 124, "H": 130, "V": 149, "W": 168, "Y": 186}
# After the size: "91V", "104/102R" (alone and in pairs, as on a van: the first is the tyre alone), "94W XL".
_MARK = re.compile(r"R\s?\d{2}C?\s*\(?\s*(\d{2,3})(?:/\d{2,3})?\s?([A-Z])(?![A-Za-z\d])")
SHOWN = 6
_LEAST = 2


@dataclass(frozen=True)
class Mark:
    mark: str
    most: str
    count: int


def load_of(index: int) -> int | None:
    """The kilograms a tyre of this load index may carry, or None outside the table."""
    return _KILOGRAMS[index - _FROM] if _FROM <= index < _FROM + len(_KILOGRAMS) else None


def marks_of(titles: Iterable[str]) -> tuple[tuple[Mark, ...], tuple[Mark, ...], str]:
    """The loads and the speeds the titles' tyres carry, the commonest `SHOWN` of each, lightest and slowest first; and
    the commonest whole mark of those shown ("91V"), for the page's example."""
    loads: Counter[int] = Counter()
    speeds: Counter[str] = Counter()
    whole: Counter[tuple[int, str]] = Counter()
    for title in titles:
        found = _MARK.search(title)
        if found is None:
            continue
        load, speed = int(found.group(1)), found.group(2)
        loads[load] += 1
        speeds[speed] += 1
        whole[(load, speed)] += 1
    kept_loads = [index for index, many in loads.most_common() if many >= _LEAST and load_of(index)][:SHOWN]
    kept_speeds = [letter for letter, many in speeds.most_common() if many >= _LEAST and letter in _MILES][:SHOWN]
    example = next((f"{load}{speed}" for (load, speed), _many in whole.most_common() if load in kept_loads and speed in kept_speeds), "")
    return (
        tuple(Mark(str(index), f"{load_of(index):,} kg", loads[index]) for index in sorted(kept_loads)),
        tuple(Mark(letter, f"{_MILES[letter]} mph", speeds[letter]) for letter in sorted(kept_speeds, key=_MILES.get)),
        example,
    )
