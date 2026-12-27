"""What a page given to Google leaves out of its search's answer, and what a search shows only to who asks for it: jokes in
coarse words.

Two of the shops print rude jokes on clothes, and a few products of others carry a coarse word. Of the 2,776 T-shirts, jumpers
and hoodies of the larger one 1,444 are obscene, and on 27 December "Christmas jumper", "T-shirt" and "fishing" showed them: a
search shows them when it asks for such ("stag do T-shirt", "rude T-shirt") or says such a word itself (`for_the_search`), and
the milder ones to all. A page of the categories is read by Google, by a child looking for a football shirt and by whoever a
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
from functools import lru_cache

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


# The obscene ones, by the word or by the whole joke, each as no other product says it: a door's knob, a "Pussy Willow" stem,
# NARS's "Orgasm" and "Sexy" perfumes stay.
_OBSCENE = re.compile(
    r"(?<!\w)(?:f[u*][c*]?k(?:s|ing|er|ers|ed|off)?|f\*+k\w*|motherf\w+|(?:bull)?shit(?:s|ty|ter|show|faced|head)?|c[u*]nts?|cu n ts|wank(?:er|ers|ing)?|"
    r"(?<!moby )dick(?:s|mas|head)?(?! (?:tracy|turpin|whittington|smith))|cocks?(?! ?(?:tail|robin|crow))|tits?mas|(?<!blue )(?<!great )(?<!coal )(?<!tailed )tits|"
    r"puss(?:y|ay|ies)(?![\s-]?(?:willow|cat(?!\w)|foot|bow))|twats?|milfs?|porn ?hub|only ?fans|blow ?jobs?|arseholes?|assholes?|bitch(?:es|y)?|whores?|slut(?:s|ty)?|"
    r"vagine|vag inn|licking pussy|cumin cider|i['\u2019]?m cumin|cum world cup|full of seamen|fastest sperm|flicking (?:the )?bean|finger ?blasting|begg?in['\u2019]? for a peggin\w*|"
    r"master ?baiter|(?:clean|squirting) beaver|camel tow(?:e|ing)|balls deep|check out my balls|empty my sack|size of my sack|sack so big|santa came twice|"
    r"coming in your back door|touch my elf|smells like a foot|for the ho['\u2019]?s|scrum on my face|lick me|well hung|todger|horny(?! goat)|freeballing|"
    r"that['\u2019]?s what she said|jingle (?:my|his) bells|big package for you|dildos?|butt plugs?|cock rings?|masturbat\w*|bdsm)(?!\w)",
    re.IGNORECASE,
)
_ASKS_FOR_JOKES = re.compile(r"\b(?:stag|hen (?:do|party|night|weekend)|rude|naughty|offensive|swear(?:ing|y)?|adult humou?r|banter)\b", re.IGNORECASE)
_ASKED_FOR: ContextVar[bool] = ContextVar("picwise_search_asks_for_jokes", default=False)


@lru_cache(maxsize=131072)
def obscene(title: str) -> bool:
    """Whether a product's title is a joke that a search shows only to who asks for it."""
    return bool(_OBSCENE.search(title or ""))


@contextmanager
def for_the_search(query: str) -> Iterator[None]:
    """The answers made inside are a visitor's search: with its obscene products when it asks for such."""
    token = _ASKED_FOR.set(bool(_ASKS_FOR_JOKES.search(query or "") or _OBSCENE.search(query or "") or _COARSE.search(query or "")))
    try:
        yield
    finally:
        _ASKED_FOR.reset(token)


def hidden_unless_asked(title: str) -> bool:
    return not _ASKED_FOR.get() and obscene(title)


def coarse(title: str) -> bool:
    """Whether a product's title says a word a page does not repeat."""
    return bool(_COARSE.search(title or ""))


def not_for_a_page(title: str, shop: str) -> bool:
    return " ".join((shop or "").lower().split()) in SHOPS_OF_JOKES or coarse(title) or obscene(title)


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
