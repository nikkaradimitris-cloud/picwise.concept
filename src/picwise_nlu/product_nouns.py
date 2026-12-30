"""The words things are named by, from the names of Google's list of products (30 December 2026; `several_kinds` had them alone before).

"Umbrella", "hub" and "glasses" are things of their own: a garden table with a hole for an umbrella is none, and a pendant lamp of blue glass
is no answer to "blue light glasses". "Galaxy", "rtx", "eagle" and "fatmax" name none.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

_GOOGLE_S_LIST = Path(__file__).resolve().parents[2] / "data" / "taxonomy_sources" / "google" / "taxonomy.en-US.txt"


def words_of(text: str) -> tuple[str, ...]:
    return tuple(word[:-1] if len(word) > 3 and word.endswith("s") else word for word in re.findall(r"[^\W_]+", str(text or "").lower()))


@lru_cache(maxsize=1)
def product_nouns() -> frozenset[str]:
    """The last word of each name in Google's list, as `words_of` tells it: "umbrella", "hub", "guitar"; no "galaxy", "rtx" or "christmas"."""
    try:
        lines = _GOOGLE_S_LIST.read_text(encoding="utf-8").splitlines()
    except OSError:
        return frozenset()
    parts = (part for line in lines if line[:1] != "#" for part in re.split(r"\s*(?:&|,|/)\s*", line.rsplit(" > ", 1)[-1]))
    return frozenset(words[-1] for words in map(words_of, parts) if words)


@lru_cache(maxsize=1)
def _one_of_each() -> frozenset[str]:
    """The same words with the singular each stands for: "knife" of "knive", "battery" of "batterie", "box" of "boxe"."""
    forms = set(product_nouns())
    for word in product_nouns():
        if word.endswith("ie"):
            forms.add(word[:-2] + "y")
        elif word.endswith("ve"):
            forms |= {word[:-2] + "f", word[:-2] + "fe"}
        elif re.search(r"(?:x|ch|sh|ss)e\Z", word):
            forms.add(word[:-1])
    return frozenset(forms)


def names_a_thing(text: str) -> bool:
    """Whether a word of the text is one that things are named by: "costume", "knife", "glasses"; not "xps", "packout" or "eagle"."""
    return any(word in _one_of_each() for word in (*words_of(text), *re.findall(r"[^\W_]+", str(text or "").lower())))
