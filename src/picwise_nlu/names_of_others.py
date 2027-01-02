"""A kind's word inside another thing's name (30 December 2026).

"Mickey mouse" listed 237 computer mice, "cricket ball" and "disco ball" footballs, "dragon ball" footballs too with the figures and the
games in stock, "peter pan" frying pans, "teething ring" engagement rings, "moschino toy" (a perfume) 1,230 toys. Every pair of words side by
side in the shops' own titles was typed as a search (look 183, 7,369 pairs) and some 340 phrases as shoppers type them (look 184): these are
the ones whose word names no kind. The word is left to the titles then: what says "dragon ball" is shown, and where nothing does the page says
so. Only a search is read so; the titles have rules of their own.
"""
from __future__ import annotations

# The word a kind is named by: the words that stand right before it, and those right after it, when it names no kind.
_BEFORE: dict[str, frozenset[str]] = {
    form: frozenset(before.split())
    for word, before in {
        "mouse": "mickey minnie mighty danger",
        "boiler": "egg",
        "spade": "kate jack",
        "pan": "peter",
        "ball": "beach bowling cricket disco glitter mirror snow christmas crystal stress dragon hedgehog massage dog cat hamster trailer tow bouncy "
                "juggling hockey squash snooker pool padel paddle pickle rounders tennis bath foot fidget squishy magic wrecking eight fire ice "
                "soft play sensory spiky lacrosse baseball softball",
        "iron": "cast wrought waffle branding grappling tyre tire",
        "ring": "teething elden towel curtain napkin rubber swim swimming",
        "cushion": "pin whoopee",
        "toy": "moschino",
        "robe": "petite",
        "tie": "wire",
        "voile": "cotton silk",
        "blind": "colour color double",
    }.items()
    for form in (word, f"{word}s")
}
_AFTER: dict[str, frozenset[str]] = {
    word: frozenset(after.split())
    for word, after in {
        "ball": "gown gowns pein joint joints bearing bearings valve valves pit pits pool pump pumps chair chairs end point park",
        "balls": "pein gown pit pump",
        "iron": "man maiden",
        "tie": "dye dyed front neck waist back backs up side breaker shoulder clip clips pin pins bar rack racks",
        "cable": "knit knitted car cars",
        "cushion": "cut",
        "robe": "noire",
        "ring": "fit main toss camera cameras cam cams doorbell doorbells security alarm",
        "tap": "shoe shoes dance dancing",
        "piano": "bench benches stool stools lamp lamps light lights black",
    }.items()
}


# Two words that are one name: the makers of the holders for a game's controller, a stone's shape, and the neck of a blouse or a dress.
_WHOLE = frozenset({("cable", "guys"), ("cable", "guy"), ("cushion", "cut"), ("tie", "neck"), ("blind", "rivet"), ("blind", "rivets"), ("blind", "spot"), ("blind", "date"), ("blind", "box"), ("blind", "boxes"), ("blind", "nut"), ("blind", "nuts"),
                    *(("voile", thing) for thing in ("fabric", "kaftan", "dress", "shirt", "scarf", "top", "blouse"))})


def names_another_thing(words: tuple[str, ...], start: int, end: int) -> bool:
    """Do the words from `start` to `end` of a search, a kind's own name of one word, stand inside another thing's name?

    Only by the word before it: one after it renames it already ("ball pump", "tie clip"; `search_selection._unexplained_words`), but where
    the two are one name (`_WHOLE`)."""
    if end - start != 1:
        return False
    # The name of a drill's grip, and no more than one solid state drive.
    if words[start] == "sds" or words[start : start + 2] in _WHOLE:
        return True
    return start > 0 and words[start - 1] in _BEFORE.get(words[start], ())


def words_in_other_names(words: tuple[str, ...]) -> frozenset[str]:
    """The words of a search that stand so, by the word before them or after: no question is asked of them ("mickey mouse t shirt" had asked
    "Did you mean: mouse?", "tie dye hoodie" "Did you mean: tie?")."""
    return frozenset(
        word
        for place, word in enumerate(words)
        if names_another_thing(words, place, place + 1) or (place + 1 < len(words) and words[place + 1] in _AFTER.get(word, ()))
    )
