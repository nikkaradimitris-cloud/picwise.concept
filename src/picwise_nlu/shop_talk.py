"""The words of asking and of buying in a search, which say nothing of the thing that is wanted.

"Sofa next day delivery", "which drill should i buy", "sofa clearance" and "tv price comparison" were read as things a sofa, a drill or a
television has to be called, and what stood after the name ("delivery", "comparison") took it for the name of something else: the search
answered with nothing (30 December 2026). What asks is set aside, as "best" and "cheap" are (`product_concepts`); what is asked of the
buying, a delivery or a payment, is set aside and said back, since no title tells it.
"""
from __future__ import annotations

import re

# "I want a new kettle", but "i want a new balance shoe": a maker's name.
_THE = r"(?: (?:a|an|the|some|my|good|new(?! (?:balance|era|look|rock)(?!\w))))*"
_ASKED_FIRST_RE = re.compile(
    # "Hi, i need a sofa"; a "hi vis vest" says none of it.
    r"\A(?:(?:hi|hello)(?= (?:i|im|we|can|could|please|where|what|which|looking|show|do|is)(?!\w)) )?(?:(?:please|can you|could you|help me"
    r"|where (?:can|do|should|could) (?:i|we|you) (?:buy|get|find|order)|where to (?:buy|get|find)"
    r"|(?:what is|whats|what's|what are|which is|which are) (?:the )?(?:best|cheapest)|how much (?:is|are|does|do)"
    r"|(?:i|we|im|i'm)(?: am| are| m)? (?:need|want|after|looking for|searching for|would like)|need (?=(?:a|an|some|new) )|want (?=(?:a|an|some|new) )"
    r"|looking for|searching for|show me|find me|get me|prices? of|cost of|order(?! of(?!\w))|shop for|compare)"
    rf"(?: to (?:buy|find|get))?{_THE} )+(?=\S)"
)
_WHICH_SHOULD_I_RE = re.compile(r"\A(?:which|what)(?! size) (.+?) (?:should|do|can|could) (?:i|we) (?:buy|get|choose|need|want)\Z")
_ASKED_LAST_RE = re.compile(
    r"(?: (?:near me|near by|nearby|for sale|to buy|should i buy|price comparison|comparisons?|compared|in stock|available now|in the uk|in uk"
    r"|in england|in london|ideas|inspiration|buying guide|only|for (?:the |my )?(?:home|house)(?: use)?|for (?:domestic|personal|everyday|daily|general) use))+\Z"
)
# "Best laptop 2026", "top 10 headphones": of the list that is looked for, not of the thing.
_OF_A_LIST_RE = re.compile(r"\Atop \d{1,3} (?=[a-z])|(?<=\w) 20[2-4]\d\Z(?<!diary 20\d\d)(?<!calendar 20\d\d)(?<!planner 20\d\d)")
_A_SALE = (
    r"(?:january|new years?|boxing day|black friday|cyber monday|cyber week|christmas|xmas|summer|spring|autumn|winter|easter|mid season"
    r"|end of (?:season|line)|bank holiday|flash|closing down|clearance)"
)
_OF_A_SALE_RE = re.compile(
    rf"(?<!\w)(?:(?:in (?:the )?)?{_A_SALE} (?:sales?|deals?|offers?|bargains?|discounts?|clearance)|special (?:offers?|deals?|prices?)|(?:on )?(?:clearance|offers?|sales)"
    r"|sales? now on|price drops?|(?:voucher|discount|promo) codes?|black friday|cyber monday|cyber week|boxing day)(?!\w)"
)
# What a shopper asks of the shop: no title says it, so the page says it could not be matched.
_OF_THE_BUYING_RE = re.compile(
    r"(?<!\w)(?:with )?(?:(?:free|next day|same day|fast|quick|express|home|saturday|sunday)(?: uk)? (?:delivery|shipping|postage|returns?)|click and collect"
    r"|buy now pay later|pay (?:later|monthly|weekly)|monthly payments?|klarna|clearpay|interest free (?:credit|finance)?|(?:on|0) (?:finance|credit)"
    r"|finance(?=\Z))(?!\w)"
)
_SAYS_A_THING_RE = re.compile(r"[^\W\d_]{2}")


def without_shop_talk(query: str) -> tuple[str, tuple[str, ...]]:
    """A normalised search without the words of asking and of buying, and what it asked of the buying, as typed; the search itself
    where nothing else is left of it ("free delivery")."""
    asked_of_the_buying: list[str] = []

    def said_back(match: re.Match[str]) -> str:
        asked_of_the_buying.append(match.group(0).strip().removeprefix("with "))
        return " "

    left = _OF_THE_BUYING_RE.sub(said_back, query)
    left = " ".join(_OF_A_SALE_RE.sub(" ", left).split())
    left = _ASKED_LAST_RE.sub("", _WHICH_SHOULD_I_RE.sub(r"\1", left))
    if re.search(r"(?<!\w)(?:best|top)(?!\w)", left):
        left = _OF_A_LIST_RE.sub("", left)
    left = _ASKED_FIRST_RE.sub("", left)
    if not _SAYS_A_THING_RE.search(left):
        return query, ()
    return left, tuple(asked_of_the_buying)


def asks_of_the_buying(words: str) -> bool:
    """Is it something asked of the shop, a delivery or a payment, which no product tells?"""
    return _OF_THE_BUYING_RE.fullmatch(words.strip().lower()) is not None
