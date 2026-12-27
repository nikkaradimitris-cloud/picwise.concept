"""A word's letters as bits: how far apart two words are at least, told in one step.

Two parts of a search compare a word with tens of thousands of others, edit by edit: the offline index
(`picwise_search_memory.index_lookup`) and the reading of the category (`category_detector`). Nearly all of them have
nothing to do with it, and that is seen without counting edits: an edit puts right one letter that the one word has and
the other lacks, never two. So the letters the one has too many are never more than the edits between the two, and a word
with more of them than the limit is over it. (2026-12-27: nine tenths of a search's time went to those comparisons.)

Nothing is decided here: what these bits cannot rule out is compared as before, and every answer stays the same.
"""
from __future__ import annotations

from functools import lru_cache

# How many of one letter are told apart; a fifth is not counted, so it rules nothing out.
_TIMES = 4
_FIRST_BIT = {letter: 1 << (place * _TIMES) for place, letter in enumerate("abcdefghijklmnopqrstuvwxyz0123456789")}
# Whatever else a word is written with shares a few places: two such letters may pass for one, which rules nothing out.
_OTHERS = tuple(1 << ((len(_FIRST_BIT) + place) * _TIMES) for place in range(8))


def letter_bits(text: str) -> int:
    """The letters of `text`, four bits for each: the first of a letter sets its first bit, the second its second one."""
    bits = 0
    for letter in text:
        bit = _FIRST_BIT.get(letter) or _OTHERS[ord(letter) % len(_OTHERS)]
        for _time in range(_TIMES):
            if not bits & bit:
                bits |= bit
                break
            bit <<= 1
    return bits


def edits_at_least(first: int, second: int) -> int:
    """The edits between two words are never fewer than this, by their `letter_bits`."""
    return max((first & ~second).bit_count(), (second & ~first).bit_count())


@lru_cache(maxsize=8)
def words_by_length(words: tuple[str, ...]) -> dict[int, tuple[tuple[int, str, int], ...]]:
    """The words of a list by their length, each with its place in the list and its `letter_bits`."""
    found: dict[int, list[tuple[int, str, int]]] = {}
    for place, word in enumerate(words):
        found.setdefault(len(word), []).append((place, word, letter_bits(word)))
    return {length: tuple(rows) for length, rows in found.items()}


def words_within(word: str, words: tuple[str, ...], limit: int) -> list[str]:
    """The words of the list that may be within `limit` edits of `word`, in the list's order; all that are, and some more."""
    bits = letter_bits(word)
    by_length = words_by_length(words)
    found = [
        (place, other)
        for length in range(len(word) - limit, len(word) + limit + 1)
        for place, other, theirs in by_length.get(length, ())
        if (bits & ~theirs).bit_count() <= limit and (theirs & ~bits).bit_count() <= limit
    ]
    return [other for _place, other in sorted(found)]
