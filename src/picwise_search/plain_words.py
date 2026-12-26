"""What a page given to Google leaves out of its search's answer: jokes in coarse words.

Two of the shops print rude jokes on clothes, and a few products of others carry a coarse word. A shopper who searches the site
finds them all, as before. A page of the categories is read by Google, by a child looking for a football shirt and by whoever a
link was sent to: it names none of them, and its numbers count none (the general manager's decision of 2026-12-26, on the owner's
«φτιάξε ό,τι θεωρείς ... ότι στέκει και είναι σωστό»; the look of that evening, run 51996750394, found them on 39 of 200 pages of
clothes).

The page asks its search inside `for_a_page()`; the answer is then made without them before anything is counted, so that its
Recommended, its order and its places are those of what it shows.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_FOR_A_PAGE: ContextVar[bool] = ContextVar("picwise_answer_for_a_page", default=False)

# Shops whose whole range is such jokes, by the name their feed gives.
SHOPS_OF_JOKES = frozenset({"bad shirt club", "mr farts"})
# Whole words only, and none that names a real thing too: a cocktail glass, Dickies, F. Dick knives, a stop cock, a boob tube, a
# prickly pear, a bastard file, blue tits, a wire stripper, shiitake and nude heels stay.
_COARSE = re.compile(
    r"\b(?:f+u+c+k\w*|f[*#@!.\-]{1,3}c?k\w*|sh+i+t+(?:s|y|ty|e|heads?|faced|show|ting|ter)?|sh[*!1]t\w*|c+u+n+ts?|c[*!]nts?"
    r"|(?<!stop )(?<!ball )cocks?|cocksuck\w*|dickheads?|d[*!1]cks?|penis(?:es)?|vaginas?|puss(?:y|ies)"
    r"|(?<!blue )(?<!great )(?<!coal )tits|titties|boobs?(?! tube)|boobies|arses?|arseholes?|assholes?|(?:smart|bad|dumb) ?ass"
    r"|bitch\w*|b[*!]tch\w*|bastards?(?! (?:file|cut))|wank\w*|sluts?|slutty|whores?|milfs?|dilfs?|orgasms?|blow ?jobs?|bollocks?"
    r"|twats?|pricks?|porn\w*|horny|piss(?:ed|ing|er|es)?|farts?|farting|masturbat\w*|sperm|only ?fans|shag(?:ged|ging|ger)"
    r"|cannabis|cocaine)\b",
    re.IGNORECASE,
)


def coarse(title: str) -> bool:
    """Whether a product's title says a word a page does not repeat."""
    return bool(_COARSE.search(title or ""))


def not_for_a_page(title: str, shop: str) -> bool:
    return " ".join((shop or "").lower().split()) in SHOPS_OF_JOKES or coarse(title)


def answering_a_page() -> bool:
    return _FOR_A_PAGE.get()


@contextmanager
def for_a_page() -> Iterator[None]:
    """The searches made inside answer a page: without the products `not_for_a_page` names."""
    token = _FOR_A_PAGE.set(True)
    try:
        yield
    finally:
        _FOR_A_PAGE.reset(token)
