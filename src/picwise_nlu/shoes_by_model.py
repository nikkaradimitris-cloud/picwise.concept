"""A shoe that its title names by its maker and model alone, trainers above all (30 December 2026).

The sports makers' shoes are trainers, and their titles do not say so: "Nike Dunk Low - 42 / White", "New Balance 990 - 40 / Navy",
"Converse Chuck 70's". "Trainers" had answered with the 439 rows whose title says the word and none of some 4,700 that do not (look 172, the
server's catalogue), 2,706 of them Nike's. Read only of what a shop files with its shoes, and never where the title names another kind of
shoe, or a model that is one: a slide, a boot, a golfer's, a footballer's.
"""
from __future__ import annotations

import re

_MAKER_RE = re.compile(
    r"\A\W*(?:(?:mens|men's|womens|women's|unisex|ladies|kids|the)\W+)?"
    r"(?:nike|air (?:max|force|jordan)|jordan|adidas|new balance|hoka|moncler x hoka|converse|saucony|vans|puma|onitsuka tiger|asics|reebok|brooks|diadora"
    r"|karhu|skechers|salomon|veja|k-?swiss|le coq sportif|ellesse|under armour)(?!\w)",
    flags=re.IGNORECASE,
)
_ANOTHER_SHOE_RE = re.compile(
    r"(?<!\w)(?:boots?|booties?|sandals?|slides?|sliders?|slip-?pers?|clogs?|mules?|loafers?|pumps?|mary janes?|ballerinas?|heels?|heeled|platform sandal"
    r"|flip[- ]?flops?|golf|football|rugby|cricket|hockey|cycling|spikes?|spikeless|spiked|cleats?|studs|fg|sg|ag|hiking|walking|winter|laces?|insoles?|socks?"
    # The models that are one of these by their name.
    r"|adilette|hopara|lead ?cat|benassi|kawa|victori|asuna|offcourt|foam rnnr|calm|mercurial|phantom|tiempo|predator|copa|crazyfast|f50|terrex)(?!\w)",
    flags=re.IGNORECASE,
)
_FOR_RUNNING_RE = re.compile(
    r"(?<!\w)(?:pegasus|vaporfly|alphafly|invincible|zoom fly|clifton|bondi|mafate|speedgoat|rocket x|arahi|gaviota|triumph|kinvara|endorphin|fuelcell"
    r"|gel-?(?:kayano|nimbus|cumulus|pulse|contend)|novablast|ultra ?boost(?! dna)|adizero|adios|runfalcon|duramo|glycerin|adrenaline)(?!\w)",
    flags=re.IGNORECASE,
)


# Two makers of boots whose titles leave the word out too: "UGG Ultra Mini - 35 / Brown", "Dr. Martens Jadon - Black / 35".
_BOOTS_RE = re.compile(
    r"\A\W*(?:ugg\W+(?:classic|ultra mini|bailey|neumel|mini)|dr\.? ?martens\W+(?:1460|2976|jadon|sinclair|combs))(?!\w)", flags=re.IGNORECASE
)
_SLIPPERS_RE = re.compile(r"\A\W*ugg\W+(?:tasman|tazz|scuffette|coquette|disquette|ascot)(?!\w)", flags=re.IGNORECASE)


def shoe_by_its_model(title: str) -> frozenset[str]:
    """What a shoe is by its maker and model, besides a shoe: trainers, running shoes too, boots, slippers; empty for any other."""
    if _BOOTS_RE.match(title):
        return frozenset({"boots"})
    if _SLIPPERS_RE.match(title):
        return frozenset({"slippers"})
    if not _MAKER_RE.match(title) or _ANOTHER_SHOE_RE.search(title):
        return frozenset()
    return frozenset({"athletic_shoes", "running_shoes"}) if _FOR_RUNNING_RE.search(title) else frozenset({"athletic_shoes"})
