"""Understand which product a buyer means, however they spelled it.

The site is English, for the UK and the US: a query is read as English only (owner,
2026-11-07, «Ναι σε όλα, κλείσε και τα δύο», to closing Greek and greeklish). A word in
Greek letters names nothing, and a word in Latin letters is never read as greeklish or
as Greek typed with the English keyboard layout on: "pones" was read as «πάνες»
(nappies), "couches" as «κούκλες» (dolls), "skinny" as «σκηνή» (a tent). Everything
below stays, for a Greek site one day: with `PICWISE_GREEK_SEARCH=on`
(`greek_search_on`) a query is read in Greek, greeklish and English, as before.

Buyers in Greece type product searches in Greek without accents, with the wrong vowel
for a sound (ι for η, ο for ω, ε for αι), in greeklish under whatever transliteration
habit they have, with the English keyboard layout still on, or in English with a slipped
key. This module maps all of those onto one product concept from
`picwise_nlu.product_concepts`.

How a word is recognised:

1. **By sound.** Greek and greeklish are both reduced to one phonetic key in which every
   spelling of the same sound is the same letter: η, ι, υ, ει, οι -> i; ο, ω -> o;
   ε, αι -> e; ου -> u; μπ -> b; ντ -> d; γκ -> g. "πλυντήριο", "πλιντηριο",
   "plyntirio", "plintirio" and "plhntirio" all share a key.
2. **Wrong keyboard layout.** Latin text is also read as the Greek it would be if typed
   with the Greek layout on: "cygeio" -> "ψυγειο".
3. **By edit distance.** What is left -- a missing, swapped, doubled or neighbouring
   letter -- is absorbed by a Damerau-Levenshtein distance of 1 for short words and 2
   for long ones, found with a deletion index so it costs a few dictionary lookups
   rather than a scan of the lexicon.

How a query is read:

- the longest run of words naming a concept wins, so "φούρνος μικροκυμάτων" is a
  microwave, not an oven, and "μπαταρία αυτοκινήτου" is a car battery
- when a query names several products, the product being bought is the one before
  "για/for/with/με"; among the rest, Greek names the product first ("θήκη κινητού")
  and English last ("iphone case")
- what is not the product becomes a filter: a spec ("8 κιλά" -> 8kg), a preference
  translated to the feed's language ("ασύρματο" -> wireless), or a word such as a
  brand that is kept as typed. Judgements such as "φθηνό" are recognised but are never
  filters, because no feed field can confirm them.
- words that are not retail at all (a bank, a loan, insurance) are never fuzzily
  matched onto a product: "τράπεζα" is one letter from "τραπέζι" and must not become
  a table.
- a word asking for a non-new item ("μεταχειρισμένο", "metaxirismeno", "refurbished")
  is read as a condition request, not as a filter: the feed states a condition in its
  own column, so matching the word against feed text would answer the wrong question.

Product text is annotated with the same lexicon but by exact key only, since feed text
is spelled correctly and a fuzzy match there would invent concepts.
"""
from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .aisle_words import GOES_WITH, golf_kind, is_golfs, search_on_its_aisle, title_on_its_shelf
from .common_words import SPELT_RIGHT
from .everyday_words import kind_of_a_set, search_in_everyday_words, second_kind
from .game_words import game_kinds, search_for_a_game
from .english_number import english_other_number, english_word_in_other_number
from .misspelling_variants import english_layout_text_to_greek
from .names_of_others import names_another_thing
from .sizes import lengths_as_one, size_as_one
from .product_concepts import (
    broader_concepts,
    get_condition_request_words,
    get_english_judgement_words,
    get_product_concepts,
    get_product_concepts_by_id,
    get_qualifiers,
    narrower_name_words,
    spec_fields_for_mega_category,
)
from .product_concepts import _MEGA as _DEPARTMENT_BY_CODE
from .shoes_by_model import shoe_by_its_model

# A department's short name ("CO") by its id ("computers_office_peripherals").
_MEGA_CODES = {department: code for code, department in _DEPARTMENT_BY_CODE.items()}

# Owner, 2026-11-07: «Μήπως να αφαιρούσαμε τα ελληνικά και τα greeklish διότι το site
# είναι για αγγλία...», then «Ναι σε όλα, κλείσε και τα δύο». Off unless set: a query is
# read as English only. Read at each query, so a test may turn it on for itself.
GREEK_SEARCH_ENV = "PICWISE_GREEK_SEARCH"


def greek_search_on() -> bool:
    """Whether a query is read in Greek and greeklish too (`GREEK_SEARCH_ENV` "on")."""
    return str(os.environ.get(GREEK_SEARCH_ENV) or "").strip().lower() in {"1", "on", "true", "yes"}

# --------------------------------------------------------------------------------------
# Text normalisation and phonetic keys
# --------------------------------------------------------------------------------------

_NON_TOKEN_RE = re.compile(r"[^\w\s/.\"']+", flags=re.UNICODE)
_DOT_NOT_IN_NUMBER_RE = re.compile(r"(?<!\d)\.|\.(?!\d)")


def _strip_marks(text: str) -> str:
    if text.isascii():
        # Nothing to strip, and most feed text is ASCII: checked first, it saves
        # seconds when a large feed is read for the first time.
        return text
    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize(
        "NFC", "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    )


def strip_accents_if_needed(text: str) -> str:
    """Strip accents from text that has any; ASCII text is returned untouched."""
    return text if text.isascii() else _strip_marks(text)


# A fraction written as one sign, as shops print it and a phone's keyboard puts it: "½ inch", 3⅛".
_FRACTION_SIGNS = {"½": "1/2", "¼": "1/4", "¾": "3/4", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8", "⁄": "/"}
_FRACTION_SIGN_RE = re.compile(r"(?<=\d)(?=[½¼¾⅛⅜⅝⅞])|[½¼¾⅛⅜⅝⅞⁄]")


def _fractions_in_figures(text: str) -> str:
    """A text with "½" written "1/2", and "3½" written "3 1/2"."""
    if text.isascii():
        return text
    return _FRACTION_SIGN_RE.sub(lambda sign: _FRACTION_SIGNS.get(sign.group(0), " "), text)


def normalize_understanding_text(text: str) -> str:
    """Lowercase, strip accents, and split on everything but words, numbers and specs."""
    lowered = _strip_marks(_fractions_in_figures(str(text or ""))).lower()
    lowered = lowered.replace("_", " ").replace("-", " ").replace("&", " ")
    lowered = _NON_TOKEN_RE.sub(" ", lowered)
    lowered = _DOT_NOT_IN_NUMBER_RE.sub(" ", lowered)
    return " ".join(lowered.split())


def _is_greek_char(ch: str) -> bool:
    return "Ͱ" <= ch <= "Ͽ" or "ἀ" <= ch <= "῿"


def is_greek_word(word: str) -> bool:
    if word.isascii():
        return False
    letters = [ch for ch in word if ch.isalpha()]
    return bool(letters) and sum(_is_greek_char(ch) for ch in letters) * 2 >= len(letters)


def _collapse_doubles(text: str) -> str:
    output: list[str] = []
    for ch in text:
        if not output or output[-1] != ch or ch.isdigit():
            output.append(ch)
    return "".join(output)


_GREEK_DIGRAPH_KEYS = (
    ("ου", "u"),
    ("ει", "i"),
    ("οι", "i"),
    ("υι", "i"),
    ("αι", "e"),
    ("αυ", "av"),
    ("ευ", "ev"),
    ("ηυ", "iv"),
    ("μπ", "b"),
    ("ντ", "d"),
    ("γκ", "g"),
    ("γγ", "g"),
)
_GREEK_LETTER_KEYS = {
    "α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th",
    "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "ks", "ο": "o", "π": "p",
    "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "i", "φ": "f", "χ": "h", "ψ": "ps",
    "ω": "o",
}


@lru_cache(maxsize=65536)
def greek_key(word: str) -> str:
    """Phonetic key of a Greek word: every spelling of a sound maps to one letter."""
    source = _strip_marks(word).lower()
    output: list[str] = []
    index = 0
    while index < len(source):
        pair = source[index:index + 2]
        for digraph, key in _GREEK_DIGRAPH_KEYS:
            if pair == digraph:
                output.append(key)
                index += 2
                break
        else:
            ch = source[index]
            output.append(_GREEK_LETTER_KEYS.get(ch, ch))
            index += 1
    return _collapse_doubles("".join(output))


_LATIN_DIGRAPH_KEYS = (
    ("ou", "u"),
    ("ei", "i"),
    ("oi", "i"),
    ("yi", "i"),
    ("ai", "e"),
    ("au", "av"),
    ("af", "av"),
    ("ef", "ev"),
    ("eu", "ev"),
    ("mp", "b"),
    ("nt", "d"),
    ("gk", "g"),
    ("gg", "g"),
    ("ch", "h"),
    ("kh", "h"),
    ("th", "th"),
    ("ps", "ps"),
    ("ks", "ks"),
)
_LATIN_LETTER_KEYS = {"y": "i", "w": "o", "x": "h", "c": "k", "q": "k", "j": "i"}
_LATIN_VOWELS = frozenset("aeiouyw")


@lru_cache(maxsize=65536)
def greeklish_key(word: str) -> str:
    """Phonetic key of a greeklish word, in the same alphabet as `greek_key`."""
    source = str(word or "").lower()
    # Digits written for letters by shape, only between letters: "a8litika", "3iristiki".
    source = re.sub(r"(?<=[a-z])8|8(?=[a-z])", "th", source)
    source = re.sub(r"(?<=[a-z])3|3(?=[a-z])", "ks", source)
    output: list[str] = []
    index = 0
    while index < len(source):
        pair = source[index:index + 2]
        for digraph, key in _LATIN_DIGRAPH_KEYS:
            if pair == digraph:
                output.append(key)
                index += 2
                break
        else:
            ch = source[index]
            if ch == "h":
                # "h" is η when written by shape ("hlektriko") and χ when written by
                # sound ("rouhon"). Before a consonant or at the end it can only be η.
                following = source[index + 1:index + 2]
                output.append("i" if not following or following not in _LATIN_VOWELS else "h")
            else:
                output.append(_LATIN_LETTER_KEYS.get(ch, ch))
            index += 1
    return _collapse_doubles("".join(output))


@lru_cache(maxsize=65536)
def english_key(word: str) -> str:
    return _collapse_doubles(str(word or "").lower().replace("ph", "f"))


# --------------------------------------------------------------------------------------
# Fuzzy lookup
# --------------------------------------------------------------------------------------


def _max_distance(length: int) -> int:
    """How many typing mistakes a word of this many typed letters may carry."""
    if length <= 3:
        return 0
    if length <= 7:
        return 1
    return 2


def _indexed_distance(key_length: int) -> int:
    # Keys are shorter than the words typed (doubles collapse, digraphs merge), so a
    # key is indexed for the most mistakes any word that produces it may carry.
    if key_length >= 7:
        return 2
    if key_length >= 3:
        return 1
    return 0


def _deletes(word: str, distance: int) -> set[str]:
    results = {word}
    frontier = {word}
    for _ in range(distance):
        next_frontier: set[str] = set()
        for item in frontier:
            for index in range(len(item)):
                next_frontier.add(item[:index] + item[index + 1:])
        results |= next_frontier
        frontier = next_frontier
    return results


def damerau_levenshtein(left: str, right: str, limit: int) -> int:
    """Optimal string alignment distance, returning limit+1 as soon as it is exceeded."""
    if abs(len(left) - len(right)) > limit:
        return limit + 1
    previous_previous: list[int] = []
    previous = list(range(len(right) + 1))
    for i, lch in enumerate(left, start=1):
        current = [i] + [0] * len(right)
        row_min = current[0]
        for j, rch in enumerate(right, start=1):
            cost = 0 if lch == rch else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if (
                i > 1
                and j > 1
                and lch == right[j - 2]
                and left[i - 2] == rch
            ):
                value = min(value, previous_previous[j - 2] + 1)
            current[j] = value
            row_min = min(row_min, value)
        if row_min > limit:
            return limit + 1
        previous_previous, previous = previous, current
    return previous[-1]


class _FuzzyIndex:
    """Deletion index: a word within distance d shares a d-deletion with the query."""

    def __init__(self, words: set[str]) -> None:
        self.words = frozenset(words)
        self._by_delete: dict[str, set[str]] = {}
        for word in words:
            for variant in _deletes(word, _indexed_distance(len(word))):
                self._by_delete.setdefault(variant, set()).add(word)

    def lookup(self, key: str, limit: int) -> dict[str, int]:
        """Lexicon words within `limit` edits of `key`, with their distance."""
        if not key:
            return {}
        found: dict[str, int] = {}
        if key in self.words:
            found[key] = 0
        if limit <= 0:
            return found
        candidates: set[str] = set()
        for variant in _deletes(key, limit):
            candidates |= self._by_delete.get(variant, set())
        for candidate in candidates:
            if candidate in found or candidate[:1] != key[:1]:
                # A first letter is almost never the mistyped one, and requiring it
                # keeps fuzzy matching from jumping between unrelated words.
                continue
            word_limit = min(limit, _indexed_distance(len(candidate)))
            distance = damerau_levenshtein(key, candidate, word_limit)
            if distance <= word_limit:
                found[candidate] = distance
        return found


# --------------------------------------------------------------------------------------
# Lexicon index
# --------------------------------------------------------------------------------------

# Words that are never product filters: the buyer's grammar, not their request.
CONNECTIVE_WORDS = frozenset(
    {
        "a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "my", "of",
        "on", "or", "per", "the", "to", "with", "without",
        "για", "με", "και", "σε", "στο", "στη", "στην", "στον", "στα", "του", "της",
        "των", "το", "τα", "τη", "την", "τον", "η", "ο", "οι", "ενα", "ενας", "μια",
        "απο", "χωρις", "θελω", "ψαχνω",
        "gia", "me", "kai", "se", "sto", "sti", "stin", "tou", "tis", "ton", "to", "ta",
        "ena", "mia", "apo", "xoris", "choris", "thelo", "psaxno",
    }
)
# Connectives after which the words describe what the product is for, not the product.
# "w/" is how feed titles write "with": "Christmas Tree ... w/ LED Lights Pot Table Desk".
_PURPOSE_WORDS = frozenset({"for", "with", "without", "w/", "για", "με", "χωρις"})
# Greek's purpose words in Latin letters, as a buyer typing greeklish writes them: read only in a
# query while the Greek search is on (`greek_search_on`), never in an English title or query,
# where "me" and "Gia" are an English word and a name. The daily task of 2026-12-16: read in the
# shops' titles they made "Trust Me I'm A Doctor Funny T-Shirt", "Kiss Me I'm Irish T-Shirt" and
# "Gia Velvet Dress" accessories (the product named after "with"), so "t-shirt" and "dress" never
# showed them.
_GREEKLISH_PURPOSE_WORDS = frozenset({"gia", "me", "xoris", "choris"})


def _query_purpose_words(greek: bool) -> frozenset[str]:
    return _PURPOSE_WORDS | _GREEKLISH_PURPOSE_WORDS if greek else _PURPOSE_WORDS
# The purpose words that say what comes with the product, not what it is for: a title
# can describe its product past them ("3 Stone With Side Halo Diamond Engagement Ring").
# English only: the shops' titles are English (owner, 2026-10-29: «Η διορθώσεις πρέπει να
# αφορούν αγγλικό λεξιλόγιο»).
_WITH_WORDS = frozenset({"with", "w/"})

# Not retail product searches. Never fuzzily matched onto a product name.
_NON_RETAIL_WORDS = frozenset(
    {
        "δανειο", "δανεια", "τραπεζα", "τραπεζες", "ασφαλεια", "ασφαλειες",
        "ασφαλιση", "επιτοκιο", "καιρος", "καιρο", "λογιστικο", "λογισμικο",
        "loan", "loans", "bank", "banks", "insurance", "mortgage", "weather",
        "daneio", "trapeza", "asfaleia", "kairos",
    }
)

# Everyday words that are not products but are one typo away from one. They are only
# ever matched exactly, never corrected. Not exhaustive: a correction that does slip
# through is shown to the buyer ("results for ...") rather than applied silently.
_COMMON_WORDS = frozenset(
    """
    κρασι κρασια μπυρα νερο ψωμι φαγητο καφες καφε τσαι γαλα πιτσα σουβλακι μουσακα
    συνταγη συνταγες εστιατοριο ταβερνα ξενοδοχειο ξενοδοχεια ταξιδι ταξιδια διακοπες
    εισιτηρια εισιτηριο πτησεις πτηση παιδια παιδι μωρο μωρα γυναικα αντρας ανδρας
    οικογενεια φιλος φιλοι γιατρος γιατροι νοσοκομειο φαρμακειο σχολειο πανεπιστημιο
    μαθηματα μαθημα δουλεια εργασια εργασιες μισθος συνταξη εφορια ενοικιο σπιτι σπιτια
    διαμερισμα οικοπεδο καιρος ειδησεις ταινια ταινιες τραγουδι τραγουδια μουσικη
    ποδοσφαιρο μπασκετ αγωνας αγωνες κουρεμα μανικιουρ πιστωτικη χρεωστικη καρτα καρτες
    λογαριασμος λογαριασμοι ρευμα δημος δημαρχειο αστυνομια δικηγορος λογιστης
    krasi mpyra nero psomi fagito kafes paidia paidi moro douleia ergasia spiti kairos
    wine beer food pizza recipe hotel hotels flight flights ticket tickets news weather
    job jobs salary rent school doctor movie movies song songs football
    horse horses cow cows sheep goat goats bird birds house houses
    close closed closer closes closest teddy sheer telephoto tiltable propagation
    planner planners potter pottery planet planets planned champ champs cramp cramps mullet hardcover homespace
    tale tales scar scars ruled rudder safer shred vibe vibes vince brother brothers taper tapers trooper troopers scare scared larder larders roses robber robbers rooke
    """.split()
) | SPELT_RIGHT

# The products PicWise sells and the buyer would call their spec by a unit.
_UNIT_ALIASES = {
    "kg": ("kg", "kgs", "kilo", "kilos", "kila", "κιλα", "κιλο", "κιλων"),
    "l": ("l", "lt", "lt.", "ltr", "litre", "litres", "liter", "liters", "litra", "litro", "λιτρα", "λιτρο", "λιτρων"),
    "inch": ("inch", "inches", "\"", "''", "intses", "intsa", "ιντσες", "ιντσα", "ιντσων"),
    "mah": ("mah",),
    "ah": ("ah",),
    "wh": ("wh",),
    "w": ("w", "watt", "watts", "βατ"),
    "v": ("v", "volt", "volts", "βολτ"),
    "gb": ("gb", "giga"),
    "tb": ("tb",),
    "hz": ("hz",),
    "rpm": ("rpm", "στροφες"),
    "db": ("db",),
    "btu": ("btu",),
    "mm": ("mm",),
    "cm": ("cm", "εκ"),
    "mp": ("mp", "megapixel"),
}
_UNIT_BY_ALIAS = {alias: unit for unit, aliases in _UNIT_ALIASES.items() for alias in aliases}
# Units read only when written onto the number: "24in" is 24 inches, while the "in" of
# "2 in 1" is the word "in".
_FUSED_ONLY_UNIT_BY_ALIAS = {"in": "inch"}
# A fraction is a number too, and an inch's part is how sockets, ratchets and bits are asked for: "1/2 inch socket
# set" found 3 of the sets, those whose title leaves the inches out (30 December 2026).
_FRACTION = r"\d{1,2}/(?:2|4|8|16|32|64)"
_FUSED_SPEC_RE = re.compile(rf"^({_FRACTION}|\d+(?:[.,]\d+)?)([a-zα-ω\"']+)$")
_NUMBER_RE = re.compile(rf"^(?:{_FRACTION}|\d+(?:[.,]\d+)?)$")
# "Half inch drive": the fraction in words, before its inches only ("half zip" stays a half zip).
_FRACTIONS_IN_WORDS = {"half": "1/2", "quarter": "1/4"}

# Which spec field of the product rules a unit measures, by field-name fragment.
_UNIT_FIELD_HINTS = {
    "kg": ("_kg",),
    "l": ("liters", "_l"),
    "inch": ("inch", "laptop_size"),
    "mah": ("mah",),
    "ah": ("_ah",),
    "wh": ("_wh",),
    "w": ("watts", "wattage"),
    "v": ("voltage", "_v"),
    "gb": ("_gb",),
    "tb": ("storage",),
    "hz": ("_hz",),
    "rpm": ("rpm",),
    "db": ("_db",),
    "btu": ("btu",),
    "mm": ("_mm",),
    "cm": ("_cm",),
    "mp": ("camera",),
}


@dataclass(frozen=True)
class _Form:
    concept_id: str
    words: tuple[tuple[str, str], ...]  # (kind, key) per word; kind is "el" or "en"
    # A name that also reads as an ordinary word inside other products' names
    # ("cap", "ball", "screen"). Read from a query, ignored in feed text.
    weak: bool = False


def _word_identity(word: str) -> tuple[str, str]:
    if is_greek_word(word):
        return ("el", greek_key(word))
    return ("en", english_key(word))


class _Lexicon:
    def __init__(self) -> None:
        self.forms_by_first: dict[tuple[str, str], list[_Form]] = {}
        words: dict[str, set[str]] = {"el": set(), "en": set()}
        for concept in get_product_concepts():
            weak_forms = {normalize_understanding_text(form) for form in concept.weak}
            for text in concept.english + concept.greek:
                tokens = normalize_understanding_text(text).split()
                if not tokens:
                    continue
                identities = tuple(_word_identity(token) for token in tokens)
                weak = normalize_understanding_text(text) in weak_forms
                self._add(_Form(concept.concept_id, identities, weak), words)
                kinds = {kind for kind, _ in identities}
                if len(identities) > 1 and len(kinds) == 1:
                    # The same name typed without spaces: "πλυντηριορουχων", "harddisk" (keyed as the one word it is).
                    joined = ("en", english_key("".join(tokens))) if kinds == {"en"} else ("el", "".join(key for _, key in identities))
                    self._add(_Form(concept.concept_id, (joined,), weak), words)
        # Owner, 2026-11-07 (the debugging: «ζητάω μία μεγάλη γενική απασφαλμάτωση»):
        # every English name is read in both numbers, one rule for all, so "drill bit" is
        # drill bits and "boot" boots (`english_number`). A form only a query reads
        # (`_find_spans(query=True)`): a feed product is still classified by the names as
        # written, and a form that is a name already, of any kind, is left to it. A weak
        # name ("cover", "case", "ball", "screen") keeps its one number: an ordinary word
        # in many things' names, it would read "book covers" as phone cases.
        self.query_forms_by_first: dict[tuple[str, str], list[_Form]] = {}
        written = {
            normalize_understanding_text(text)
            for concept in get_product_concepts()
            for text in concept.english + concept.greek
        }
        other_number_tokens: set[str] = set()
        for concept in get_product_concepts():
            weak_forms = {normalize_understanding_text(form) for form in concept.weak}
            for text in concept.english:
                if normalize_understanding_text(text) in weak_forms:
                    continue
                other = normalize_understanding_text(english_other_number(normalize_understanding_text(text)) or "")
                if not other or other in written:
                    continue
                written.add(other)
                tokens = other.split()
                identities = tuple(_word_identity(token) for token in tokens)
                form = _Form(concept.concept_id, identities)
                self.query_forms_by_first.setdefault(identities[0], []).append(form)
                for kind, key in identities:
                    words[kind].add(key)
                other_number_tokens.update(tokens)
        self.fuzzy = {kind: _FuzzyIndex(keys) for kind, keys in words.items()}
        # English names as spelled, to tell an exact word from one that only shares
        # its key once doubled letters collapse ("bots" and "boots").
        spellings = {
            token
            for concept in get_product_concepts()
            for text in concept.english + concept.greek
            for token in normalize_understanding_text(text).split()
            if not is_greek_word(token)
        } | other_number_tokens
        # A name of several words typed as one ("pillowcase", "sofabed") is spelt right too.
        spellings |= {
            "".join(normalize_understanding_text(text).split()) for concept in get_product_concepts() for text in concept.english
        }
        # Each in its other number too: "iphones" is spelt right as "iphone" is.
        spellings |= {other for token in spellings for other in [english_word_in_other_number(token)] if other}
        self.english_spellings = frozenset(spellings)
        by_key: dict[str, set[str]] = {}
        for spelling in spellings:
            by_key.setdefault(english_key(spelling), set()).add(spelling)
        self.spellings_by_key = by_key
        # Words that judge or shop rather than name what is wanted ("best", "cheap"):
        # understood, never a filter, never corrected.
        self.english_judgements = frozenset(get_english_judgement_words())
        # Which kinds each English word belongs to, and which kinds each Greek key
        # belongs to: "patio" is a word of "patio furniture", not of «πάτοι».
        english_word_concepts: dict[str, set[str]] = {}
        greek_key_concepts: dict[str, set[str]] = {}
        for concept in get_product_concepts():
            for text in concept.english + concept.greek:
                for token in normalize_understanding_text(text).split():
                    if is_greek_word(token):
                        greek_key_concepts.setdefault(greek_key(token), set()).add(concept.concept_id)
                    else:
                        english_word_concepts.setdefault(token, set()).add(concept.concept_id)
        self.english_word_concepts = {word: frozenset(ids) for word, ids in english_word_concepts.items()}
        self.greek_key_concepts = {key: frozenset(ids) for key, ids in greek_key_concepts.items()}

        self.qualifiers: dict[str, str | None] = {}
        qualifier_keys: set[str] = set()
        for qualifier in get_qualifiers():
            for form in qualifier.greek:
                for token in [normalize_understanding_text(form)]:
                    identity = _word_identity(token) if " " not in token else ("", "")
                    if not identity[1]:
                        continue
                    self.qualifiers[identity[1]] = qualifier.english
                    qualifier_keys.add(identity[1])
        self.qualifier_fuzzy = _FuzzyIndex(qualifier_keys)
        # The preference words written in Latin letters ("inverter", "gaming"): the only
        # ones an English-only reading takes.
        self.english_qualifiers = {
            key: english for key, english in self.qualifiers.items()
            if key in {
                english_key(normalize_understanding_text(form))
                for qualifier in get_qualifiers()
                for form in qualifier.greek
                if " " not in normalize_understanding_text(form)
                and not is_greek_word(normalize_understanding_text(form))
            }
        }
        self.english_qualifier_fuzzy = _FuzzyIndex(set(self.english_qualifiers))
        # The feed's own language for the same preferences ("black", "wireless"), used
        # to tell a word that only describes a product from one that renames it.
        self.english_qualifier_words = frozenset(
            word
            for qualifier in get_qualifiers()
            if qualifier.english
            for word in normalize_understanding_text(qualifier.english).split()
        )

        # Words asking for a non-new item, by the same phonetic keys as everything
        # else, so "μεταχειρισμένο", "metaxirismeno" and "used" are all read. Phrases
        # ("second hand") are keyed word by word and looked up as a pair.
        condition = get_condition_request_words()
        self.condition_words: set[str] = set()
        self.condition_phrases: set[str] = set()
        for form in condition.english + condition.greek:
            keys = [_word_identity(token)[1] for token in normalize_understanding_text(form).split()]
            if not keys or not all(keys):
                continue
            if len(keys) == 1:
                self.condition_words.add(keys[0])
            else:
                self.condition_phrases.add(" ".join(keys))
        self.condition_fuzzy = _FuzzyIndex(self.condition_words)
        # The English words alone, for an English-only reading.
        self.english_condition_words: set[str] = set()
        self.english_condition_phrases: set[str] = set()
        for form in condition.english:
            keys = [english_key(token) for token in normalize_understanding_text(form).split()]
            if not keys or not all(keys):
                continue
            if len(keys) == 1:
                self.english_condition_words.add(keys[0])
            else:
                self.english_condition_phrases.add(" ".join(keys))
        self.english_condition_fuzzy = _FuzzyIndex(self.english_condition_words)

    def _add(self, form: _Form, words: dict[str, set[str]]) -> None:
        self.forms_by_first.setdefault(form.words[0], []).append(form)
        for kind, key in form.words:
            words[kind].add(key)


@lru_cache(maxsize=1)
def _lexicon() -> _Lexicon:
    return _Lexicon()


# --------------------------------------------------------------------------------------
# Reading a query
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Span:
    start: int
    end: int
    concept_id: str
    cost: float
    kind: str
    weak: bool = False
    # How many of its words were typed as the name writes them.
    exact_words: int = 0


@dataclass(frozen=True)
class SpecValue:
    token: str
    unit: str
    spec_field: str | None
    source: str


@dataclass(frozen=True)
class ConceptReading:
    """What PicWise understood from one query.

    `filters` are feed-facing words the inventory should be checked against, in the
    order the buyer gave them; `filter_sources` maps each back to what was typed so the
    page can quote the buyer's own words when a filter cannot be satisfied.
    `judgements` were understood but can never be confirmed from feed text.
    """

    query: str
    tokens: tuple[str, ...]
    concept_id: str | None = None
    mega_category_id: str | None = None
    concept_words: tuple[str, ...] = ()
    feed_terms: tuple[str, ...] = ()
    fallback_concept_id: str | None = None
    fallback_unmatched: tuple[str, ...] = ()
    filters: tuple[str, ...] = ()
    filter_sources: dict[str, str] = field(default_factory=dict)
    judgements: tuple[str, ...] = ()
    # The buyer's own words asking for a non-new item ("μεταχειρισμένο", "refurbished").
    # Never a filter: no feed text can be trusted to carry them, and the feed states a
    # condition in its own column. The selection reads them as a condition request.
    condition_request: tuple[str, ...] = ()
    specs: tuple[SpecValue, ...] = ()
    other_concepts: tuple[str, ...] = ()
    non_retail: bool = False
    exact: bool = False
    spec_fields: tuple[str, ...] = ()
    # "el" when the product was named in Greek or greeklish, "en" in English.
    head_language: str = ""
    # Owner, 2026-11-07 (the debugging, «Ναι σε όλα» to "Did you mean ...?" rather than a
    # guess): where each word the kind's name leaves stands. `need_words`: after a purpose
    # word, what the product is for ("for school"). `words_after_name`: between the name
    # and any purpose word, where English puts the noun that names the product ("tv
    # stand", "laptop bag"). `product_words`: every word before the purpose word but the
    # ones set aside, the words that name what is wanted.
    need_words: tuple[str, ...] = ()
    words_after_name: tuple[str, ...] = ()
    product_words: tuple[str, ...] = ()
    # The words the name itself asks a product to carry, when it names a part of the kind
    # ("pendant" of "pendant light"; `product_concepts.narrower_name_words`): among `filters` too.
    name_words: tuple[str, ...] = ()

    @property
    def understood(self) -> bool:
        return bool(self.concept_id) and not self.non_retail

    def to_dict(self) -> dict[str, object]:
        return {
            "concept_id": self.concept_id,
            "mega_category_id": self.mega_category_id,
            "concept_words": list(self.concept_words),
            "feed_terms": list(self.feed_terms),
            "filters": list(self.filters),
            "judgements": list(self.judgements),
            "condition_request": list(self.condition_request),
            "specs": [
                {"value": spec.token, "unit": spec.unit, "spec_field": spec.spec_field}
                for spec in self.specs
            ],
            "exact": self.exact,
            "non_retail": self.non_retail,
        }


def _spelling_is_near(token: str, key_word: str, limit: int) -> bool:
    """Whether some English spelling that makes this key is within a slip of the token.

    Keys collapse doubled letters, so two words a key apart may be spelt three letters
    apart. A key with no known spelling is taken as near."""
    spellings = _lexicon().spellings_by_key.get(key_word)
    if not spellings:
        return True
    return any(damerau_levenshtein(token, spelling, limit + 1) <= limit + 1 for spelling in spellings)


def _token_candidates(token: str, *, fuzzy: bool = True) -> dict[tuple[str, str], float]:
    """Every lexicon word this token could be, with a cost: lower is more certain."""
    lexicon = _lexicon()
    candidates: dict[tuple[str, str], float] = {}
    limit = _max_distance(len(token)) if fuzzy else 0

    def offer(kind: str, key: str, bias: float, exact_key_cost: float = 0.0) -> None:
        if not key:
            return
        for word, distance in lexicon.fuzzy[kind].lookup(key, limit).items():
            if distance and kind == "en" and not _spelling_is_near(token, word, limit):
                # The key hides doubled letters: "mirrrs" is "mirs", one letter from
                # "mics", but no spelling of "mics" is within a slip of "mirrrs".
                continue
            cost = (distance or exact_key_cost) + bias
            identity = (kind, word)
            if cost < candidates.get(identity, 99.0):
                candidates[identity] = cost

    if not any(ch.isalpha() for ch in token):
        return candidates
    greek = greek_search_on()
    if is_greek_word(token):
        if not greek:
            # The site is English: a word in Greek letters names nothing.
            return candidates
        offer("el", greek_key(token), 0.0)
        # English words written in Greek letters: "λαπτοπ", "πρίντερ".
        offer("en", greek_key(token), 0.2)
    else:
        # Sharing a key without sharing the spelling is a correction, not a match; so a word that is spelt right
        # is not corrected by it either: a "2026 planner" is no planer (27 December 2026).
        if fuzzy or token in lexicon.english_spellings:
            offer(
                "en",
                english_key(token),
                0.0,
                exact_key_cost=0.0 if token in lexicon.english_spellings else 0.5,
            )
        if fuzzy and len(token) >= 4 and token.startswith("p") and not token.startswith("ph"):
            # "pones" for "phones": "ph" is keyed as "f", so a dropped h changes the first
            # letter the index keeps; the h is one mistake.
            offer("en", english_key("ph" + token[1:]), 1.0)
        if not greek:
            # Never read as greeklish, nor as Greek typed on the English layout.
            return candidates
        offer("el", greeklish_key(token), 0.1)
        # Greeklish letters with two habits: x is χ to most people and ξ to some
        # ("exoteriki"); h is η by shape and χ by sound.
        if "x" in token:
            offer("el", greeklish_key(token.replace("x", "ks")), 0.15)
        if "h" in token:
            offer("el", greeklish_key(token.replace("h", "x")), 0.15)
        if len(token) >= 3:
            offer("el", greek_key(english_layout_text_to_greek(token)), 0.3)
        # English before greeklish (owner's build order, step 2, 2026-10-16): a word
        # PicWise knows as English is not read as the greeklish of a Greek name of
        # another kind. "patio" was read as «πάτοι» (insoles), so "patio heater"
        # answered with insoles; "scales" as «σκάλες» (ladders). A greeklish reading
        # that names the same kind stays: "consoles" and «κονσόλες».
        own_kinds = lexicon.english_word_concepts.get(token)
        if own_kinds:
            for identity in [identity for identity in candidates if identity[0] == "el"]:
                if not lexicon.greek_key_concepts.get(identity[1], frozenset()) & own_kinds:
                    del candidates[identity]
    return candidates


def _fuzzy_span_is_safe(words: tuple[str, ...], exact_words: int) -> bool:
    """Whether a reading that needed a typo correction is trustworthy enough to act on.

    Short words sit close to many other words: "κρασί" is one letter from "κράνη",
    "παιδιά" one from "πέδιλα". A correction is accepted when another word of the same
    name was typed correctly ("pawer bank"), or when the single word is long enough
    that a one-letter slip cannot turn it into a different ordinary word.
    """
    if len(words) > 1:
        return exact_words >= 1
    # Greek has many more short everyday words one letter from a product name than
    # the English product vocabulary does, so it needs a longer word to trust.
    return len(words[0]) >= (6 if is_greek_word(words[0]) else 5)


def _find_spans(
    tokens: tuple[str, ...],
    candidates: list[dict[tuple[str, str], float]],
    *,
    safe_only: bool = True,
    query: bool = False,
) -> list[_Span]:
    """The names found in the tokens. `query` adds the forms only a query reads, the
    names in their other number (`_Lexicon.query_forms_by_first`)."""
    lexicon = _lexicon()
    spans: list[_Span] = []
    for start in range(len(tokens)):
        for identity, first_cost in candidates[start].items():
            forms = lexicon.forms_by_first.get(identity, [])
            if query:
                forms = forms + lexicon.query_forms_by_first.get(identity, [])
            for form in forms:
                end = start + len(form.words)
                if end > len(tokens):
                    continue
                cost = first_cost
                exact_words = int(first_cost < 0.5)
                for offset, word in enumerate(form.words[1:], start=1):
                    word_cost = candidates[start + offset].get(word)
                    if word_cost is None:
                        break
                    cost += word_cost
                    exact_words += int(word_cost < 0.5)
                else:
                    if safe_only and cost >= 0.5 and not _fuzzy_span_is_safe(tokens[start:end], exact_words):
                        continue
                    spans.append(
                        _Span(start, end, form.concept_id, cost, identity[0], form.weak, exact_words)
                    )
    return spans


def _related(left: str, right: str) -> bool:
    return left in broader_concepts(right) or right in broader_concepts(left)


def _drop_uncertain_ties(spans: list[_Span]) -> list[_Span]:
    """A misspelling equally close to two unrelated products names neither.

    "καφειερα" is two edits from both "καφετιέρα" and "κάμερα". Picking one would be a
    guess presented as understanding, so neither reading is kept for that stretch of
    text. An exact match is never a tie of this kind.
    """
    best: dict[tuple[int, int], float] = {}
    for span in spans:
        position = (span.start, span.end)
        best[position] = min(best.get(position, 99.0), span.cost)
    uncertain: set[tuple[int, int]] = set()
    for position, cost in best.items():
        if cost < 0.5:
            continue
        tied = sorted(
            {span.concept_id for span in spans if (span.start, span.end) == position and span.cost - cost < 0.5}
        )
        if any(not _related(a, b) for i, a in enumerate(tied) for b in tied[i + 1:]):
            uncertain.add(position)
    return [span for span in spans if (span.start, span.end) not in uncertain]


def _choose_spans(spans: list[_Span], *, later: bool = False) -> list[_Span]:
    """The names a text holds, none over another: the longest, then the surest, then the first. In an
    English search (`later`) the last of two as long and as sure, English naming the thing last:
    a "smart tv stand" is a stand, a "mountain bike helmet" a bike's helmet. A narrower kind is not
    given up for its broader one: a "robotic vacuum cleaner" is a robot vacuum."""
    chosen: list[_Span] = []
    taken: set[int] = set()
    spans = _drop_uncertain_ties(spans)
    later = later and all(span.kind == "en" for span in spans)
    if later:
        spans = [
            span
            for span in spans
            if not any(
                other.start < span.end
                and span.start < other.end
                and other.end - other.start == span.end - span.start
                and other.cost <= span.cost
                and span.concept_id in broader_concepts(other.concept_id)[1:]
                for other in spans
            )
        ]
    for span in sorted(
        spans, key=lambda s: (-(s.end - s.start), s.cost, -s.start if later else s.start, s.concept_id)
    ):
        positions = set(range(span.start, span.end))
        if positions & taken:
            continue
        chosen.append(span)
        taken |= positions
    return sorted(chosen, key=lambda s: s.start)


# Kinds a product of another kind comes with, named after it: a "Rocking Chair & Footstool Set" is the
# chair, an "Armchair + Footstool" too, a "Dressing Table & Mirror" the table.
_COMES_WITH = {
    "footstool": frozenset({"chair", "office_chair", "sofa", "sofa_bed", "garden_furniture"}),
    "stool": frozenset({"table", "desk", "chair", "office_chair"}),
    "mirror": frozenset({"table", "desk", "wardrobe", "chest_of_drawers"}),
}
# The parts a computer is told by, each with its capacity before it: a "laptop 16gb ram 512gb ssd" and a
# "mini pc 32gb ram" are the laptop and the PC, though English names the product last; a "laptop ssd" is
# the drive, and so is a "1tb ssd" (2026-12-26).
_COMPUTERS = frozenset(
    {"laptop", "desktop_pc", "tablet", "smartphone", "mobile_phone", "server", "game_console", "graphics_card"}
)
_PARTS_WITH_A_CAPACITY = {"ram_memory": _COMPUTERS, "storage_drive": _COMPUTERS, "graphics_card": _COMPUTERS}
_CAPACITY_RE = re.compile(r"^\d+(?:[.,]\d+)?(?:gb|tb)$")
# What a search says of a computer and never of a disk or a memory: "laptop i7 ssd" is a laptop.
_OF_A_COMPUTER_RE = re.compile(r"^(?:i[3579]|ryzen|celeron|pentium|athlon|xeon|rtx|gtx|m[1-5])$")
# What "ram" may stand beside in a search and still name the memory itself, with the name of a brand
# ("corsair 16gb ram"). With any other word, a model's, the products that carry the words say what is
# meant: "elitebook 16gb ram" is the laptops.
_WORDS_OF_A_MEMORY_RE = re.compile(
    r"^(?:ddr\d?l?|ecc|[rul]r?dimm|registered|unbuffered|buffered|rgb|kit|mhz|\d+(?:mhz|mts?|pin)|cl\d+|pc\d\w*|\d+)$"
)


# A case or a cover alone is a phone's, and so is one of a phone's maker, model or make.
_A_CASE_OR_COVER = frozenset({("case",), ("cases",), ("cover",), ("covers",)})
_WORDS_OF_A_PHONE_RE = re.compile(
    r"(?:samsung|galaxy|apple|iphone|google|pixel|motorola|moto|oneplus|xiaomi|redmi|poco|oppo|realme|honor|huawei|sony|xperia|nokia|nothing|"
    r"android|5g|[a-z]{0,2}\d+[a-z]{0,2}|pro|max|plus|mini|ultra|note|fold|flip|edge|lite|se|xr|xs|magsafe|magnetic|clear|transparent|silicone|"
    r"leather|tpu|gel|shockproof|rugged|tough|wallet|slim|bumper|protective|hard|soft|back|book|glitter|cute|designer|mobile|cell|smart|"
    r"ipad|tablet|tab|airpods?|kindle|air)\Z"
)


# What may be said of anything and is no thing: a "bathroom light black" is a light, a "black iphone case" a phone's.
_SAID_OF_ANYTHING = frozenset(
    """
    black white grey gray silver gold golden red blue green yellow orange pink purple brown beige cream navy teal ivory charcoal khaki olive
    burgundy turquoise lilac mint coral mustard multicolour multicolor chrome brass copper nickel bronze pewter matt matte gloss brushed
    antique wooden oak walnut pine bamboo metal steel aluminium plastic ceramic marble rattan crystal modern vintage retro industrial rustic
    contemporary traditional large small medium mini big round square solar led dimmable waterproof rechargeable wireless cordless portable
    luxury mens womens ladies kids girls boys floral striped personalised
    """.split()
)
_A_RATING_RE = re.compile(r"ip\d{2}")


def _names_what_follows(span: _Span, tokens: tuple[str, ...], spec_positions: set[int]) -> bool:
    """Whether a name of several words that only a buyer's text is trusted with says what the word after
    it is for: an "outdoor light switch" is a switch, a "led light bulb" a bulb. English says the thing
    last and the word before it in the singular, so "outdoor lights black" are lights."""
    if not span.weak or span.end - span.start < 2 or span.end >= len(tokens) or tokens[span.end - 1].endswith("s"):
        return False
    place = span.end
    while place < len(tokens) and (tokens[place] in _SAID_OF_ANYTHING or _A_RATING_RE.fullmatch(tokens[place])):
        # "Garden light solar" ends there; a "garden light solar panel" is a panel.
        place += 1
    if place >= len(tokens):
        return False
    following = tokens[place]
    return not (
        place in spec_positions
        or following.isdigit()
        or following in CONNECTIVE_WORDS
        or following in _PURPOSE_WORDS
        or _is_exact_qualifier(following)
    )


def _pick_head(spans: list[_Span], tokens: tuple[str, ...], cut: int | None = None) -> _Span | None:
    if not spans:
        return None
    covered = {i for span in spans for i in range(span.start, span.end)}
    purpose_at = cut if cut is not None else next(
        (i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS and i not in covered),
        len(tokens),
    )
    before = [span for span in spans if span.start < purpose_at] or spans
    if len(before) == 1:
        return before[0]
    # A narrower concept beats the broader one it refines: "κράνος ... ποδηλάτου".
    for span in before:
        chain = set(broader_concepts(span.concept_id)[1:])
        if any(other.concept_id in chain for other in before if other is not span):
            return span
    if all(span.kind == "en" for span in before):
        last, seat = before[-1], before[-2]
        if seat.concept_id in _COMES_WITH.get(last.concept_id, ()):
            return seat
        for place in range(len(before) - 1, 0, -1):
            # From the last name back over the parts told by a capacity, to what they are part of.
            part, wholes = before[place], _PARTS_WITH_A_CAPACITY.get(before[place].concept_id, frozenset())
            if not wholes or not (
                any(_CAPACITY_RE.match(token) for token in tokens[max(0, part.start - 2) : part.start])
                or any(_OF_A_COMPUTER_RE.match(token) for token in tokens)
            ):
                break
            if before[place - 1].concept_id in wholes and before[place - 1].concept_id != part.concept_id:
                return before[place - 1]
        return last
    return before[0]


def _parse_specs(tokens: list[str]) -> tuple[list[tuple[int, int, str, str]], set[int]]:
    """Find specs: fused ("8kg"), spaced ("8 κιλα") and tyre sizes. Returns spans."""
    found: list[tuple[int, int, str, str]] = []
    used: set[int] = set()
    for index, token in enumerate(tokens):
        if index in used:
            continue
        fused = _FUSED_SPEC_RE.match(token)
        if fused and (
            fused.group(2) in _UNIT_BY_ALIAS or fused.group(2) in _FUSED_ONLY_UNIT_BY_ALIAS
        ):
            unit = _UNIT_BY_ALIAS.get(fused.group(2)) or _FUSED_ONLY_UNIT_BY_ALIAS[fused.group(2)]
            found.append((index, index + 1, f"{fused.group(1).replace(',', '.')}{unit}", unit))
            used.add(index)
            continue
        if _NUMBER_RE.match(token) and index + 1 < len(tokens):
            unit = _UNIT_BY_ALIAS.get(tokens[index + 1])
            if unit:
                found.append((index, index + 2, f"{token.replace(',', '.')}{unit}", unit))
                used.update({index, index + 1})
        elif token in _FRACTIONS_IN_WORDS and index + 1 < len(tokens) and _UNIT_BY_ALIAS.get(tokens[index + 1]) == "inch":
            found.append((index, index + 2, f"{_FRACTIONS_IN_WORDS[token]}inch", "inch"))
            used.update({index, index + 1})
    return found, used


# A neckline is two words, each of which alone says another thing: the "v" of "v neck jumper" was left out as a letter, so
# every jumper with a "neck" came back, and "polo neck" asked for polo shirts (30 December 2026). It is asked for as one
# word, which "V-Neck" and "Roll Neck" in a title answer (`search_selection._FILTER_WORD_ALIASES`). A polo neck and a
# turtleneck are the roll neck of the shops, a round neck the crew neck.
_NECKLINES = {
    "v": "vneck", "crew": "crewneck", "round": "crewneck", "roll": "rollneck", "polo": "rollneck", "turtle": "rollneck",
    "funnel": "funnelneck", "scoop": "scoopneck", "high": "highneck", "boat": "boatneck", "cowl": "cowlneck",
    "square": "squareneck", "halter": "halterneck",
}
_NECK_WORDS = frozenset({"neck", "necks", "necked", "neckline"})
_NECKLINE_WORDS = {
    f"{before}{neck}": said for before, said in _NECKLINES.items() for neck in ("neck", "necks")
}


_LETTER_SIZES = {"s": "small", "m": "medium", "l": "large"}


def _neckline_at(tokens: tuple[str, ...], index: int) -> tuple[str, int]:
    """The neckline typed at a place of the search and how many words it takes, or ("", 0)."""
    if tokens[index] in _NECKLINE_WORDS:
        return _NECKLINE_WORDS[tokens[index]], 1
    if tokens[index] in _NECKLINES and index + 1 < len(tokens) and tokens[index + 1] in _NECK_WORDS:
        return _NECKLINES[tokens[index]], 2
    return "", 0


def _spec_field_for(unit: str, spec_fields: tuple[str, ...]) -> str | None:
    for hint in _UNIT_FIELD_HINTS.get(unit, ()):
        for name in spec_fields:
            if hint in name:
                return name
    return None


def _qualifier_tables(token: str) -> tuple[dict[str, str | None], _FuzzyIndex, str] | None:
    """Where a token is looked up as a preference word, and by which key: Greek and
    greeklish by sound with the switch on (`greek_search_on`), else English words only."""
    lexicon = _lexicon()
    if greek_search_on():
        key = greek_key(token) if is_greek_word(token) else greeklish_key(token)
        return lexicon.qualifiers, lexicon.qualifier_fuzzy, key
    if is_greek_word(token):
        return None
    return lexicon.english_qualifiers, lexicon.english_qualifier_fuzzy, english_key(token)


def _is_exact_qualifier(token: str) -> bool:
    if token in _lexicon().english_judgements:
        return True
    tables = _qualifier_tables(token)
    return tables is not None and tables[2] in tables[0]


def _qualifier_for(token: str) -> tuple[bool, str | None]:
    """Is this a known preference word, and which feed word expresses it? None for a
    judgement, understood but never a filter («φθηνό»)."""
    tables = _qualifier_tables(token)
    if tables is None:
        return False, None
    qualifiers, fuzzy, key = tables
    if key in qualifiers:
        return True, qualifiers[key]
    if len(key) >= 5:
        matches = fuzzy.lookup(key, _max_distance(len(token)))
        if matches:
            best = min(matches, key=lambda word: (matches[word], word))
            return True, qualifiers[best]
    return False, None


@dataclass(frozen=True)
class ConditionRequest:
    """Which words of a query ask for an item that is not new, and where they are."""

    words: tuple[str, ...] = ()
    positions: frozenset[int] = frozenset()

    @property
    def wants_non_new(self) -> bool:
        return bool(self.words)


def _condition_keys_for_token(token: str) -> tuple[str, ...]:
    """The keys this typed word could be: Greek by sound, Latin as English or greeklish;
    with the switch off (`greek_search_on`), a Latin word as English only."""
    greek = greek_search_on()
    if is_greek_word(token):
        return (greek_key(token),) if greek else ()
    if not greek:
        return (english_key(token),)
    return tuple(dict.fromkeys((english_key(token), greeklish_key(token))))


def _condition_tables() -> tuple[set[str], set[str], _FuzzyIndex]:
    """The condition words, phrases and their fuzzy index: in every language with the
    switch on, else English only."""
    lexicon = _lexicon()
    if greek_search_on():
        return lexicon.condition_words, lexicon.condition_phrases, lexicon.condition_fuzzy
    return lexicon.english_condition_words, lexicon.english_condition_phrases, lexicon.english_condition_fuzzy


# English words a letter or two from "renewed" that a buyer writes for themselves: "recessed ceiling
# light" once asked for a second-hand one and lost the word (found on 2026-12-26 with the categories'
# pages; the only such words of the 60,000 most common ones that a product's name may hold).
_NO_CONDITION_WORDS = frozenset({"recessed", "reviewed", "renowned", "rendered"})


def _token_asks_for_non_new(token: str) -> bool:
    words, _phrases, fuzzy = _condition_tables()
    keys = _condition_keys_for_token(token)
    if any(key in words for key in keys):
        return True
    if token in _NO_CONDITION_WORDS:
        return False
    # Only long words are corrected, as with preference words: at four letters "used"
    # is one mistake away from ordinary words, and reading those as a request for a
    # second-hand item would hide every new product the buyer actually wanted.
    return any(
        len(key) >= 5 and fuzzy.lookup(key, _max_distance(len(token)))
        for key in keys
    )


def _pair_asks_for_non_new(first: str, second: str) -> bool:
    _words, phrases, _fuzzy = _condition_tables()
    return any(
        f"{left} {right}" in phrases
        for left in _condition_keys_for_token(first)
        for right in _condition_keys_for_token(second)
    )


def _read_condition_request(tokens: tuple[str, ...]) -> ConditionRequest:
    words: list[str] = []
    positions: set[int] = set()
    index = 0
    while index < len(tokens):
        if index + 1 < len(tokens) and _pair_asks_for_non_new(tokens[index], tokens[index + 1]):
            words.append(" ".join(tokens[index:index + 2]))
            positions.update({index, index + 1})
            index += 2
            continue
        if _token_asks_for_non_new(tokens[index]):
            words.append(tokens[index])
            positions.add(index)
        index += 1
    return ConditionRequest(words=tuple(dict.fromkeys(words)), positions=frozenset(positions))


def read_condition_request(query: str) -> ConditionRequest:
    """Read a query for a request for a non-new item, without reading anything else.

    The selection needs this for queries that name no known product too, where there
    is no concept reading to carry it.
    """
    return _read_condition_request_cached(query, greek_search_on())


@lru_cache(maxsize=4096)
def _read_condition_request_cached(query: str, greek: bool) -> ConditionRequest:
    # `greek` keys the cache: the reading differs with the switch.
    return _read_condition_request(tuple(normalize_understanding_text(query).split()))


def _words_of_concept(concept_id: str) -> set[tuple[str, str]]:
    concept = get_product_concepts_by_id()[concept_id]
    words: set[tuple[str, str]] = set()
    for text in concept.english + concept.greek:
        for token in normalize_understanding_text(text).split():
            words.add(_word_identity(token))
    return words


def understand_product_query(query: str) -> ConceptReading:
    """Read which product the buyer means and what else they asked for: in English only,
    unless the switch reads Greek and greeklish too (`greek_search_on`)."""
    return _understand_product_query(query, greek_search_on())


# The names of the catalogue's brands (`picwise_providers.brand_list`), which a query reads
# as written and never corrects into a kind's name (the Decision Contract, "The
# catalogue's brands", point 2; owner, 2026-11-20): measured on the server's catalogue,
# "razer" was read as a razor, "draper" as a diaper, "store" of "My Store" as a stove.
# The names of one word, and per first word the names of several, each as its words;
# set by the search when the catalogue it reads changes (`set_brand_names`).
_BRAND_NAMES: tuple[frozenset[str], dict[str, tuple[frozenset[str], ...]]] = (frozenset(), {})


def set_brand_names(single: Iterable[str], several: Iterable[Iterable[str]]) -> None:
    """The brands' names a query reads as written: those of one word, and those of
    several, each as its words. The readings kept are let go when the names change."""
    global _BRAND_NAMES
    by_first: dict[str, set[frozenset[str]]] = {}
    for name in several:
        words = tuple(str(word) for word in name if str(word))
        if len(words) > 1:
            by_first.setdefault(words[0], set()).add(frozenset(words))
    names = (
        frozenset(str(word) for word in single if str(word)),
        {first: tuple(sorted(sets, key=sorted)) for first, sets in by_first.items()},
    )
    if names == _BRAND_NAMES:
        return
    _BRAND_NAMES = names
    _understand_product_query.cache_clear()


def _brand_positions(tokens: tuple[str, ...]) -> frozenset[int]:
    """The places of the words of a brand's name in a query: a name of one word wherever
    it stands, a name of several when every word of it is in the query."""
    single, several = _BRAND_NAMES
    if not single and not several:
        return frozenset()
    present = set(tokens)
    places = {index for index, token in enumerate(tokens) if token in single}
    for token in present:
        for words in several.get(token, ()):
            if words <= present:
                places.update(index for index, other in enumerate(tokens) if other in words)
    return frozenset(places)


def is_judgement_word(token: str) -> bool:
    """Does the word judge or shop rather than name what is wanted ("best", "cheap",
    "uk")? Such a word is read and set aside."""
    return normalize_understanding_text(token) in _lexicon().english_judgements


def known_english_words() -> frozenset[str]:
    """Every word the search reads as spelt right: the kinds' names in both numbers, and
    the words of Google's product taxonomy and of the taxonomy packs."""
    return _lexicon().english_spellings | _known_english_words()


@lru_cache(maxsize=4096)
def _understand_product_query(query: str, greek: bool) -> ConceptReading:
    # `greek` keys the cache: the reading differs with the switch.
    typed = _BESIDE_AN_AMPERSAND_RE.sub(r"\1 and ", _M2_RE.sub("m2", str(query or "")))
    tokens = tuple(_search_with_tyre_size(_search_as_the_kinds_say_it(normalize_understanding_text(typed))).split())
    if not tokens:
        return ConceptReading(query=str(query or ""), tokens=tokens)

    condition = _read_condition_request(tokens)
    spec_spans, spec_positions = _parse_specs(list(tokens))
    non_retail_positions = {i for i, token in enumerate(tokens) if token in _NON_RETAIL_WORDS}
    brand_positions = _brand_positions(tokens)
    # Connectives and non-retail words are matched exactly only: they may be part of a
    # product name ("φριτέζα χωρίς λάδι", "power bank") but are never guessed at. So are
    # the words of a brand's name (owner, 2026-11-20): "razer" is read as written.
    candidates = [
        {}
        if i in spec_positions or i in condition.positions
        else _token_candidates(
            token,
            fuzzy=not (
                i in non_retail_positions
                or i in brand_positions
                or token in CONNECTIVE_WORDS
                or token in _COMMON_WORDS
                or _is_exact_qualifier(token)
                or is_known_english_word(token)
            ),
        )
        for i, token in enumerate(tokens)
    ]
    spans = _choose_spans(
        [
            span
            for span in _find_spans(tokens, candidates, query=True)
            if not _names_what_follows(span, tokens, spec_positions)
            # "Microwave safe bowl": said of the bowl, no safe.
            and not (span.concept_id == "safe" and span.start > 0 and tokens[span.start - 1] in _SAFE_FOR_WORDS)
            # "A4 paper 500 sheets": counted, they make no bed.
            and not (
                span.concept_id == "bed_linen" and tokens[span.start:span.end] == ("sheets",) and span.start > 0
                and tokens[span.start - 1].isdigit() and int(tokens[span.start - 1]) >= 20
            )
            # A "cast iron radiator" presses no clothes, "mickey mouse" is of no computer.
            and not names_another_thing(tokens, span.start, span.end)
            # "Stanley knife blades", "box cutter blades": what goes in the knife, and no knife whose title says that it has a blade.
            and not (span.concept_id == "utility_knife" and tokens[span.end:span.end + 1] in (("blade",), ("blades",)))
        ],
        later=True,
    )
    purpose_words = _query_purpose_words(greek)
    covered = {i for span in spans for i in range(span.start, span.end)}
    head = _pick_head(
        spans,
        tokens,
        next((i for i, token in enumerate(tokens) if token in purpose_words and i not in covered), len(tokens)),
    )

    if head is None:
        return ConceptReading(
            query=str(query or ""),
            tokens=tokens,
            condition_request=condition.words,
            non_retail=bool(non_retail_positions),
        )

    concept = get_product_concepts_by_id()[_kind_its_maker_says(head.concept_id, tokens)]
    spec_fields = spec_fields_for_mega_category(concept.mega_category_id)
    head_positions = set(range(head.start, head.end))
    purpose_at = next(
        (i for i, token in enumerate(tokens) if token in purpose_words and i not in head_positions),
        len(tokens),
    )
    need_words: list[str] = []
    words_after_name: list[str] = []

    filters: list[str] = []
    sources: dict[str, str] = {}
    judgements: list[str] = []
    specs: list[SpecValue] = []
    spec_start = {start: (end, value, unit) for start, end, value, unit in spec_spans}

    # A name that says which of the kind is meant ("chandelier", "step ladder") asks for its own
    # words, as a word typed beside the kind's name does.
    name_words = narrower_name_words(head.concept_id, " ".join(tokens[head.start:head.end])) if head.kind != "el" else ()

    index = 0
    while index < len(tokens):
        if index == head.start:
            for word in name_words:
                if word not in filters:
                    filters.append(word)
                    sources[word] = " ".join(tokens[head.start:head.end]) if word in _NECKLINE_WORDS else word
        if index in head_positions or index in condition.positions:
            index += 1
            continue
        if index in spec_start:
            end, value, unit = spec_start[index]
            source = " ".join(tokens[index:end])
            specs.append(SpecValue(value, unit, _spec_field_for(unit, spec_fields), source))
            filters.append(value)
            sources[value] = source
            index = end
            continue
        neckline, taken = _neckline_at(tokens, index)
        if neckline and head_positions.isdisjoint(range(index, index + taken)):
            if neckline not in filters:
                filters.append(neckline)
                sources[neckline] = " ".join(tokens[index : index + taken])
            index += taken
            continue
        token = tokens[index]
        index += 1
        if (
            token in {"uk", "eu"} and "size" not in filters and index < len(tokens) and re.fullmatch(r"\d{1,2}(?:\.5)?", tokens[index])
            and concept.concept_id in kinds_worn()
        ):
            # "UK 9 trainers": a size, as "size 9" is.
            filters.append("size")
            sources["size"] = token
            continue
        if (
            token in _LETTER_SIZES and index - 1 in (0, head.end) and concept.concept_id in kinds_worn()
            and not (index < len(tokens) and len(tokens[index]) == 1 and tokens[index].isalpha())
        ):
            # "Hoodie m", "m hoodie": the letter of a label, right beside the name; not one of a maker's ("h&m dress") nor lost
            # from a word ("women s dress").
            token = _LETTER_SIZES[token]
        if len(token) == 1 and token.isalpha() and index < len(tokens) and tokens[index] in {"shape", "shaped"}:
            # "L shaped sofa", "u shape": the letter says which shape.
            if f"{token}shaped" not in filters:
                filters.append(f"{token}shaped")
                sources[f"{token}shaped"] = f"{token} {tokens[index]}"
            index += 1
            continue
        if token == "without" and index < len(tokens) and tokens[index].isalpha() and len(tokens[index]) > 2 and "without" not in filters:
            # "Bed without mattress": the word after it is what the thing is not to have (`search_selection._NOT_SO`).
            filters.append(token)
            sources[token] = token
            continue
        if token in CONNECTIVE_WORDS or len(token) < 2 and not token.isdigit():
            continue
        if token in _lexicon().english_judgements and not (token == "new" and index < len(tokens) and tokens[index] in _MAKERS_NEW):
            # "best", "cheap", "deals", "uk": no feed text confirms them and price first
            # already lists the cheapest first, so they are read and set aside, and the
            # page does not say it "could not match" them (owner, 2026-11-07).
            continue
        is_qualifier, english = _qualifier_for(token)
        if is_qualifier:
            if english is None:
                judgements.append(token)
            else:
                for word in english.split():
                    if word not in filters:
                        filters.append(word)
                        sources[word] = token
            continue
        if token not in filters:
            filters.append(token)
            sources[token] = token
        position = index - 1
        if position > purpose_at:
            need_words.append(token)
        elif position >= head.end:
            words_after_name.append(token)

    unknown_words = [
        term
        for term in filters
        if sources.get(term) == term and term not in {spec.token for spec in specs} and term not in name_words
    ]
    if head.cost >= 0.5 and head.end - head.start == 1 and len(unknown_words) >= 2:
        # A corrected single word among several words PicWise does not know is more
        # likely an ordinary word than a misspelled product: "wedding cake topper" is
        # not a toner. Without the rest of the query making sense, do not guess.
        return ConceptReading(
            query=str(query or ""), tokens=tokens, condition_request=condition.words
        )

    if head.weak and tokens[head.start:head.end] == ("ram",) and any(
        not _WORDS_OF_A_MEMORY_RE.match(word)
        and word not in need_words
        and word not in {tokens[place] for place in brand_positions}
        for word in unknown_words
    ):
        return ConceptReading(query=str(query or ""), tokens=tokens, condition_request=condition.words)

    if head.concept_id == "phone_case" and tokens[head.start:head.end] in _A_CASE_OR_COVER and any(
        not _WORDS_OF_A_PHONE_RE.match(word)
        and not (word in _SAID_OF_ANYTHING and any(_WORDS_OF_A_PHONE_RE.match(other) for other in unknown_words))
        for word in unknown_words
    ):
        # "Pencil case", "quilt cover", "car cover": of a phone only when nothing says of what else. "Black iphone case" does not.
        return ConceptReading(query=str(query or ""), tokens=tokens, condition_request=condition.words)

    fallback = concept.broader[0] if concept.broader else None
    fallback_unmatched: tuple[str, ...] = ()
    if fallback:
        broader_words = _words_of_concept(fallback)
        fallback_unmatched = tuple(
            tokens[i]
            for i in range(head.start, head.end)
            if not any(word in broader_words for word in candidates[i])
        )

    return ConceptReading(
        query=str(query or ""),
        tokens=tokens,
        concept_id=concept.concept_id,
        mega_category_id=concept.mega_category_id,
        concept_words=tokens[head.start:head.end],
        feed_terms=tuple(normalize_understanding_text(concept.primary_english).split()),
        fallback_concept_id=fallback,
        fallback_unmatched=fallback_unmatched,
        filters=tuple(filters),
        filter_sources=sources,
        judgements=tuple(judgements),
        condition_request=condition.words,
        specs=tuple(specs),
        other_concepts=tuple(span.concept_id for span in spans if span is not head),
        non_retail=bool(non_retail_positions) and not spans,
        exact=head.cost < 0.5,
        spec_fields=spec_fields,
        head_language=head.kind,
        need_words=tuple(dict.fromkeys(need_words)),
        words_after_name=tuple(dict.fromkeys(words_after_name)),
        product_words=tuple(
            token
            for i, token in enumerate(tokens[:purpose_at])
            if i not in condition.positions
            and token not in CONNECTIVE_WORDS
            and token not in _lexicon().english_judgements
        ),
        name_words=name_words,
    )


def suggest_product_names(query: str, *, limit: int = 3, covering: tuple[str, ...] = ()) -> tuple[str, ...]:
    """Product names a query PicWise could not act on might have meant, to ask about.

    Used only to offer "Did you mean ...?" links when nothing was understood. A
    suggestion is a question to the buyer, never an answer, so it may use corrections
    too uncertain to act on -- a short word with a letter missing ("dsk"), or a word
    equally close to two products, in which case both are offered. Everyday and
    non-retail words are never turned into suggestions.
    """
    tokens = tuple(normalize_understanding_text(query).split())
    if not tokens or (not covering and understand_product_query(query).understood):
        return tuple()
    # With `covering`, asked of a search whose reading left those words unexplained
    # (`search_selection`): only names that take in one of them, so "laptop bgs" asks
    # about a laptop bag, not a laptop.
    covered = {normalize_understanding_text(word) for word in covering}
    if any(token in _NON_RETAIL_WORDS for token in tokens):
        # "car insurance" is not a misspelled car product.
        return tuple()
    lexicon = _lexicon()
    candidates: list[dict[tuple[str, str], float]] = []
    for token in tokens:
        if (
            token in CONNECTIVE_WORDS
            or token in _COMMON_WORDS
            or token in _NON_RETAIL_WORDS
            or not any(ch.isalpha() for ch in token)
        ):
            candidates.append({})
            continue
        found: dict[tuple[str, str], float] = {}
        # Two letters are a word of their own or a model's: "rtx 5060 ti" had been asked about a tie, "tp link deco" about a tap.
        limit_for_token = max(1, _max_distance(len(token))) if len(token) > 2 else 0
        if not greek_search_on():
            # English only: a word in Greek letters is asked about as nothing.
            readings = [] if is_greek_word(token) else [("en", english_key(token))]
        elif is_greek_word(token):
            readings = [("el", greek_key(token))]
        else:
            readings = [("en", english_key(token)), ("el", greeklish_key(token))]
        for kind, key in readings:
            for word, distance in lexicon.fuzzy[kind].lookup(key, limit_for_token).items():
                identity = (kind, word)
                found[identity] = min(found.get(identity, 99.0), float(distance))
        candidates.append(found)
    spans = sorted(
        (
            span
            for span in _find_spans(tokens, candidates, safe_only=False, query=True)
            # A word spelt right is asked about as another word only where a word typed
            # exactly makes the name with it ("laptop bad": laptop bag), never alone
            # ("chains" is no chair, "iphone" no "ip phone").
            if not (
                span.end - span.start == 1
                and span.cost >= 0.5
                and is_known_english_word(tokens[span.start])
            )
            # Nor a name none of whose words was typed, by words all spelt right: a "dog bed" is no doorbell,
            # a "cat tree" no car tyre.
            and not (span.exact_words == 0 and all(is_known_english_word(token) for token in tokens[span.start:span.end]))
            # Nor a word that names its kind only alone, typed right beside others: a "bbq cover" and a "car cover" are no phone case.
            and not (span.weak and span.cost < 0.5 and span.end - span.start == 1 and len(tokens) > 1)
            and (not covered or any(token in covered for token in tokens[span.start:span.end]))
        ),
        key=lambda span: (span.cost, -(span.end - span.start), span.concept_id),
    )
    if covered and any(span.end - span.start > 1 for span in spans):
        # A name of several words that joins an unexplained word to the words the
        # reading explained is the question: "laptop bgs" is a laptop bag, not a bag.
        spans = [span for span in spans if span.end - span.start > 1]
    by_id = get_product_concepts_by_id()
    names: list[str] = []
    for span in spans:
        concept = by_id[span.concept_id]
        name = concept.greek[0] if span.kind == "el" and concept.greek else concept.primary_english
        if name not in names:
            names.append(name)
        if len(names) >= limit:
            break
    return tuple(names)


# --------------------------------------------------------------------------------------
# Annotating product text
# --------------------------------------------------------------------------------------


def _exact_candidates(token: str) -> dict[tuple[str, str], float]:
    identity = _word_identity(token)
    lexicon = _lexicon()
    return {identity: 0.0} if identity[1] in lexicon.fuzzy[identity[0]].words else {}


def _concepts_in_text(text: str) -> list[_Span]:
    """The concepts a piece of **feed** text names, by exact key and strong names only.

    A weak name ("cap", "ball", "screen") is left out here: in feed text it is almost
    always part of something else ("Lens Cap", "Mirror Ball", "Carplay Screen"), and
    answering "καπέλο" with lens caps is the one thing PicWise must never do. A query
    still reads those names, where the buyer means the product.
    """
    return list(_read_concepts_in_text(text))


def _a_letter_short(span: _Span, tokens: tuple[str, ...]) -> bool:
    """A word of a feed's text read as a kind's name only because doubled letters are read as one: the "TE" of "Einhell
    TE-AG 115 Angle Grinder" is no "tee", and a "Side Table Brass" no pair of "bras". A longer word that is no word of
    English is still read so ("Trainners")."""
    word = tokens[span.start]
    if span.end - span.start != 1 or span.kind != "en" or word in _names_as_one_word(span.concept_id):
        return False
    return len(word) <= 2 or is_known_english_word(word)


@lru_cache(maxsize=None)
def _names_as_one_word(concept_id: str) -> frozenset[str]:
    """A kind's own names, each written as one word: "sofabed", "trackpant"."""
    concept = get_product_concepts_by_id()[concept_id]
    names = (normalize_understanding_text(name) for name in concept.english + concept.weak + concept.greek)
    return frozenset(name.replace(" ", "") for name in names)


# Reading a feed reads the same text many times over: a product's title by several
# rules, and a shop's category path and product type for each of its products.
@lru_cache(maxsize=131072)
def _read_concepts_in_text(text: str) -> tuple[_Span, ...]:
    tokens = tuple(normalize_understanding_text(text).split())
    if not tokens:
        return tuple()
    candidates = [_exact_candidates(token) for token in tokens]
    spans = [span for span in _find_spans(tokens, candidates) if not span.weak and not _a_letter_short(span, tokens)]
    spans = _choose_spans(spans)
    # The product in a title is named before what it is for: "charger for iphone".
    cut = next((i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS), len(tokens))
    return tuple([span for span in spans if span.start < cut] or spans)


_BREADCRUMB_SPLIT_RE = re.compile(r"\s*(?:>|\u2192|\|)\s*")

_PLURAL_AMPERSAND_RE = re.compile(r"(\w{2,}[^s\W]s)\s*&\s*", flags=re.IGNORECASE)

# A feed row can carry several categories -- the shop's own path, the network's
# taxonomy, a short category name -- and the search joins them with this. Each is its
# own breadcrumb.
CATEGORY_FIELD_SEPARATOR = " || "


def _category_heads(category: str, title: str) -> tuple[list[str], bool]:
    """The concepts a product's categories name, and whether they say "accessory of".

    Each category field is its own breadcrumb, and the first that says anything
    decides: the shop's own "Laundry > Tumble Dryers" over the network's "Bathroom
    Accessories", which a shop's export often fills with the nearest aisle it had.
    """
    for crumb in str(category or "").split(CATEGORY_FIELD_SEPARATOR.strip()):
        heads, accessory = _breadcrumb_heads(crumb, title)
        if heads or accessory:
            return heads, accessory
    return [], False


# Google's shelves whose own name, not their aisle's, says what stands on them: "Chairs > Table & Bar
# Stools" holds stools, a dressing table's among them, and "bar stool" answered with a fifth of them (2026-12-26).
# "Projector Accessories > Projection Screens" holds screens, which are bought by themselves.
_SHELVES_OF_THEIR_OWN = {
    "table & bar stools": "Bar Stools",
    "projection screens": "Projector Screens",
    # Google's names of tools and of sports where the shops and their buyers say another (27 December 2026).
    "taps & dies": "Taps and Dies",
    "routing tools": "Wood Routers",
    "tool files": "Hand Files",
    "planes": "Hand Planes",
    "planers": "Electric Planers",
    "rulers": "Steel Rules",
    "flashlights": "Hand Torches",
    "headlamps": "Head Torches",
    "nippers": "Wire Cutters",
    "masonry trowels": "Trowels",
    "security safes": "Security Safes",
    "exercise equipment mats": "Exercise Mats",
    "punching & training bags": "Punching Bags",
    "ping pong tables": "Table Tennis Tables",
    "table tennis tables": "Table Tennis Tables",
    "mattress pads": "Mattress Toppers",
    "storage cabinets & lockers": "Storage Cabinets",
    "robes": "Dressing Gowns",
    "desktop computer & server cases": "PC Cases",
    "room dividers": "Room Dividers",
    "swing sets & playsets": "Swing Sets",
    "playhouses": "Playhouses",
    "range hoods": "Cooker Hoods",
    # A shop files one piece there too ("Necklace x Wrap Bracelet"): the title says whether it is a set.
    "jewelry sets": "Jewellery",
    "jewellery sets": "Jewellery",
}


def _breadcrumb_heads(category: str, title: str) -> tuple[list[str], bool]:
    """The concepts one breadcrumb names, and whether it says "accessory of" instead.

    A category is usually a breadcrumb, from the widest aisle to the narrowest shelf:
    "Electronics > Cables > Monitor". The **first** shelf that names a product is the
    one to trust -- these are cables, kept under the monitors -- because a later step
    says what the thing is for as often as what it is. Any shelf that says accessories
    of a product decides for the whole crumb: "Cameras > Camera Accessories" is not a
    camera. A shelf must name its product as its head ("Surveillance Cameras"), not in
    passing ("Power banks and batteries"), and a shelf holding two kinds only counts
    when the product's own title says which of them it is. So does an aisle holding a
    kind together with something PicWise has no kind for, above a narrower shelf
    ("Jewellery & Watches > Body Jewellery"): its kind counts only when the title names
    it, and otherwise the narrower shelf decides. The narrowest shelf keeps its kind:
    "Skillets & Frying Pans" are cookware, though PicWise knows no skillet.
    """
    heads: list[str] = []
    segments = [segment for segment in _BREADCRUMB_SPLIT_RE.split(str(category or "")) if segment.strip()]
    segments = next(
        ([_SHELVES_OF_THEIR_OWN[name]] for name in (" ".join(segment.lower().split()) for segment in segments) if name in _SHELVES_OF_THEIR_OWN),
        segments,
    )
    for position, segment in enumerate(segments):
        # "Garden Planters & Stands" is a shelf of two things, planters and stands, not
        # planter stands: after a plural, "&" is a list, as "and" is. After a singular
        # it shares the noun that follows: "Camera & Optic Accessories" are accessories.
        head = _head_of_text(
            _PLURAL_AMPERSAND_RE.sub(r"\1 and ", segment),
            strict_tail=True,
            accessory_words=_CLASSIFICATION_ACCESSORY_WORDS,
        )
        if head is ACCESSORY_MARKER:
            return [], True
        if heads:
            # "Car & bike > Other car accessories": a shelf of accessories under a
            # product names things for it, not the product.
            words = normalize_understanding_text(segment).split()
            if (
                words
                and words[-1] in _CLASSIFICATION_ACCESSORY_WORDS
                and not _concepts_in_text(segment)
            ):
                return [], True
            continue
        shelf = {span.concept_id for span in _concepts_in_text(segment)}
        unrelated = [
            concept
            for concept in sorted(shelf)
            if not any(other != concept and _related(concept, other) for other in shelf)
        ]
        if len(unrelated) > 1:
            # A shelf of several kinds: "Fans & Heaters". Only the product's own title
            # can say which of them this one is.
            named_by_title = {span.concept_id for span in _concepts_in_text(title)}
            confirmed = [concept for concept in unrelated if concept in named_by_title]
            if len(confirmed) == 1:
                heads.append(confirmed[0])
            continue
        if head is not None:
            # None here means the shelf names a product only in passing ("Power banks
            # and batteries" holds both, and a coin cell is not a power bank).
            if (
                position < len(segments) - 1
                and _shelf_lists_an_unknown_kind(segment)
                and head not in {span.concept_id for span in _concepts_in_text(title)}
            ):
                # "Jewellery & Watches > Body Jewellery": the aisle holds jewellery as well
                # as watches, so its piercing aftercare oil is no watch. On the server's
                # feed of every Google-format shop (owner, 2026-10-25) 167,551 of 169,271
                # products read as watches had titles naming no watch.
                continue
            heads.append(head)
    return heads, False


@lru_cache(maxsize=1)
def _weak_name_kinds() -> dict[str, frozenset[str]]:
    """Per weak form of the lexicon (a name written "~ring"), the kinds it names."""
    found: dict[str, set[str]] = {}
    for concept in get_product_concepts():
        for name in concept.weak:
            found.setdefault(normalize_understanding_text(name), set()).add(concept.concept_id)
    return {name: frozenset(kinds) for name, kinds in found.items()}


def _weak_kind_its_aisle_holds_alone(segments: list[str], position: int) -> str | None:
    """The kind a shelf names by a weak form alone, in an aisle of Google's that holds that
    kind's department and no other (`_SUB_AISLE_HOLDS`: jewellery holds jewellery only, owner,
    2026-11-05). A weak form says nothing of a feed product elsewhere, an O-ring, a key ring or
    a ring light being no ring; but Google's "Jewelry > Rings" (the shops' "Jewellery & Watches
    > Rings") can hold nothing else. Measured by the daily task of 2026-12-15: of the 2,218
    products a card could show on that line, the night read 327 as rings, the ones whose titles
    said "silver ring" or "engagement ring"; an "Eternity Ring" or a "Heart Ring" named no kind,
    so a search for "ring" never showed it. The shelf's whole name must be the weak form: a list
    ("Charms & Pendants") still names nothing. None when it is not so. Read only when neither the
    type, nor the category, nor the title names a kind (`_weak_kind_of_the_shelf`)."""
    name = normalize_understanding_text(segments[position])
    kinds = _weak_name_kinds().get(name)
    if not kinds or len(kinds) != 1 or position < 1:
        return None
    kind = next(iter(kinds))
    concept = get_product_concepts_by_id().get(kind)
    if concept is None:
        return None
    path = tuple(_us_shelf_name(" ".join(segment.lower().split())) for segment in segments[: position + 1])
    held = _written_holds(path[:-1]) if path[0] in _AISLE_HOLDS else None
    if held is None or held.split() != [_MEGA_CODES.get(concept.mega_category_id, "")]:
        return None
    return kind


def _weak_kind_of_the_shelf(category: str) -> str | None:
    """The kind the narrowest shelf of the first category field that has one names by a weak
    form in an aisle that holds its department alone (`_weak_kind_its_aisle_holds_alone`): the
    shop's own field first, as the category is read, so a ring its shop files under "Body
    Jewellery" stays no ring whatever the next field says."""
    for crumb in str(category or "").split(CATEGORY_FIELD_SEPARATOR.strip()):
        segments = [segment for segment in _BREADCRUMB_SPLIT_RE.split(crumb) if segment.strip()]
        if segments:
            return _weak_kind_its_aisle_holds_alone(segments, len(segments) - 1)
    return None


def _type_names_the_weak_kind(product_type: str, kind: str) -> bool:
    """Is a type's narrowest shelf a weak name of `kind` and nothing else: Natkina's "Jewellery > Rings".
    The daily task of 2026-12-16: the type being the authority and naming no kind by a full name, its
    rings were doubtful, though Google's "Jewelry > Rings" named rings by the same weak form (the mend of
    15/12, `_weak_kind_of_the_shelf`); 1,051 of the 2,186 products on that line were still unread."""
    segments = [segment for segment in re.split(r"\s*(?:>|/)\s*", str(product_type or "")) if segment.strip()]
    if not segments:
        return False
    return _weak_name_kinds().get(normalize_understanding_text(segments[-1])) == frozenset({kind})


# A shelf's list of what it holds: "Jewellery & Watches", "Handbags, Wallets & Cases".
# Not at "/", which joins two names for one thing on a shelf ("Laptops/Notebooks").
_SHELF_LIST_SPLIT_RE = re.compile(r"\s*(?:&|,|\band\b|\bκαι\b)\s*", flags=re.IGNORECASE)


def _shelf_lists_an_unknown_kind(segment: str) -> bool:
    """Does this shelf list, besides what it names, something PicWise has no kind for?
    "Jewellery & Watches" lists jewellery; "Fans & Heaters" lists two known kinds, and
    "Tea & Coffee Makers" names one product."""
    parts = [part for part in _SHELF_LIST_SPLIT_RE.split(segment) if part.strip()]
    return len(parts) > 1 and any(
        _head_of_text(part, strict_tail=True) is None and _type_is_informative(part) for part in parts
    )


@lru_cache(maxsize=1)
def _english_names() -> frozenset[str]:
    """Every English name of the lexicon, as the reader writes text (`normalize_understanding_text`)."""
    return frozenset(
        normalize_understanding_text(name) for concept in get_product_concepts() for name in concept.english if name
    )


@lru_cache(maxsize=65536)
def title_past_its_brand(title: str, brand: str) -> str:
    """A product's title without the brand it opens with, as its kind is read: the brand names who
    makes or sells it, not what it is. The daily task of 2026-12-16: Starlight Beds' mattresses,
    brand "Starlight Beds", are titled "Starlight Beds | Memory Foam Mattress with ...", and on
    Google's "Mattresses" shelf the "Beds" of the shop's own name read as the product, a bed (made
    doubtful by the AI's line; never found by "mattress"). Kept whole when the brand is itself a name
    of the lexicon ("LEGO", "Hoover", "Kindle" name their kinds), when it runs into the next word
    ("Applewood" is no "Apple"), when a name of the lexicon begins in it and runs on past it (a
    brand "Polo" and its "Polo Shirt Navy" is a polo shirt, not a shirt), or when nothing follows it.
    And only a brand that names some kind is left out, the rest naming one too: a brand naming none
    cannot be read as the product, and leaving it out only moves the lead ("Disney - Mickey Mouse |
    Kids Mickey Face Baseball Cap" would lead with the mouse; the self-review of 2026-12-16)."""
    text, maker = str(title or ""), " ".join(str(brand or "").split())
    if len(maker) < 3 or text[: len(maker)].lower() != maker.lower():
        return text
    rest = text[len(maker):]
    maker_text = normalize_understanding_text(maker)
    if rest[:1].isalnum() or maker_text in _english_names() or not _concepts_in_text(maker):
        return text
    size = len(maker_text.split())
    if any(span.start < size < span.end for span in _concepts_in_text(text)):
        return text
    rest = rest.lstrip(" |:,.-\u2013\u2014")
    return rest if rest.strip() and _concepts_in_text(rest) else text


@lru_cache(maxsize=65536)
def product_text_names_concept(text: str, concept_id: str) -> bool:
    """Does this feed text name that kind of product as the product it is?

    The same reading `annotate_product_concepts` uses, for callers that have a concept
    in hand and only need to know whether a product's own words name it ("TV Show
    Theme Blanket" does not name a television).
    """
    return _head_of_text(text, strict_tail=True) == concept_id


# "Light" before a colour is the colour's: "Storage Bench Light Grey" and "Hoodie Light Pink" name no
# light, as "Mirror Light" does (found on 2026-12-26: a bench, a headboard and a hoodie so titled were
# read as lights for one, or as doubtful, and shown for no search of their kind).
_LIGHT_OF_A_COLOUR_RE = re.compile(
    r"(?:(?P<before>[^\W\d_]+)(?P<gap>\W+))?(?<!\w)light\s+(?=(?:gr[ea]y|blue|green|pink|brown|beige|yellow|orange|purple|"
    r"red|gold|silver|cream|khaki|olive|teal|turquoise|taupe|lilac|coral|stone|sand|oak|pine|ash|beech|walnut|"
    r"wood|natural|tan)\b)",
    flags=re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _names_of_lights() -> frozenset[str]:
    """The lamp's names a feed is trusted with that end so ("wall light"), not a buyer's own ("desk
    light": a "Desk Light Oak" is a desk)."""
    lamp = get_product_concepts_by_id().get("lamp")
    return frozenset(name for name in (set(lamp.english) - set(lamp.weak) if lamp else ()) if name.endswith(" light"))


# Words of a title that name a product of their own where they stand and another inside a maker's name:
# Yokohama's winter tyre is the "Ice Guard", so its 180 tyres were read as guards, accessories, and shown
# for no search (2026-12-26).
_MAKERS_NAMES = (
    (re.compile(r"(?<!\w)ice[\s-]guard(?!\w)", flags=re.IGNORECASE), "Iceguard"),
    # York Barbell makes weight plates and dumbbells too.
    (re.compile(r"(?<!\w)york\s+barbell(?!\w)(?=.*\w)", flags=re.IGNORECASE), "York"),
    # How a ceiling light is fixed, no mount: "Dimmable LED Ceiling Light Flush Mount in 3 Sizes".
    (re.compile(r"(?<!\w)((?:semi[\s-]*)?flush)[\s-]+mount(?:ed)?(?!\w)", flags=re.IGNORECASE), r"\1"),
    # A fraction, a dash joined to one side of a word, the wrapping a shop asks about, and a mouse of the cartoons.
    (re.compile(r"(?<![\w/])(?:1\s?/\s?4|\u00bc)[\s-]*(?:length[\s-]*)?zip(?!\w)", flags=re.IGNORECASE), "Quarter Zip"),
    (re.compile(r"(?<![\w/])(?:1\s?/\s?2|\u00bd)[\s-]*zip(?!\w)", flags=re.IGNORECASE), "Half Zip"),
    (re.compile(r"(?<!\w)EDT(?!\w)"), "Eau de Toilette"),
    (re.compile(r"(?<!\w)EDP(?!\w)"), "Eau de Parfum"),
    (re.compile(r"(?<=[a-z])-(?=\s)"), " -"),
    (re.compile(r"(?<=\s)-(?=[A-Z][a-z])"), "- "),
    (re.compile(r"\s*(?:-\s*|/\s*)?(?:no\s+gift\s+wrapping|gift\s+wrapped)(?!\w).*\Z", flags=re.IGNORECASE), ""),
    (re.compile(r"(?<!\w)(minnie|mickey)\s+mouse(?!\w)", flags=re.IGNORECASE), r"\1"),
    (re.compile(r"\s+as\s+seen\s+on\b.*?(?=\s-\s|\Z)", flags=re.IGNORECASE), ""),
    (re.compile(r"(?<!\w)(?:pj|pyjama|pajama)s?\s+(?:sleep\s+set|pants?|bottoms?|trousers?|shirt|shorts?|top)(?!\w)", flags=re.IGNORECASE), "Pyjamas"),
    (re.compile(r"(?<!\w)nike\s+blazers?(?!\w)", flags=re.IGNORECASE), "Nike"),
    # What a weight plate, a pan or a stove is made of, no iron.
    (re.compile(r"(?<!\w)(cast|wrought)[\s-]+iron(?!\w)", flags=re.IGNORECASE), r"\1iron"),
)
# What a title names with a kind's own word and is another thing. (Console and serial servers stay servers: the
# owner took them as such, 2026-10-26.)
_NAMED_ALIKE = {
    # A warranty's code names the tablet it covers; a box for a garden set's cushions names the set.
    "tablet": re.compile(r"(?<!\w)ext(?:ended)?[\s-]*war(?:ranty)?(?!\w)", flags=re.IGNORECASE),
    "garden_furniture": re.compile(r"(?<!\w)cushions?\s+(?:storage\s+)?(?:box|bag)(?:es|s)?(?!\w)", flags=re.IGNORECASE),
    "golf_balls": re.compile(r"(?<!\w)golf\s+balls?\s+dispensers?(?!\w)", flags=re.IGNORECASE),
    # What a mechanic lies on under a car, filed with the mirrors he looks in.
    "inspection_mirror": re.compile(r"(?<!\w)creepers?(?!\w)", flags=re.IGNORECASE),
    # A laptop's own screen sold as a part ("Lenovo HD IPS disply uni for"), its shop's spelling.
    "monitor": re.compile(r"(?<!\w)disply\s+(?:uni|for)", flags=re.IGNORECASE),
    # A top that makes a table for it of another; a gear stick, a rim or pedals for a racing wheel one has.
    "game_table": re.compile(r"(?<!\w)conversion\s+top(?!\w)", flags=re.IGNORECASE),
    "game_controller": re.compile(r"(?<!\w)(?:add-?\s?on|shifter|handbrake)(?!\w)|\A(?!.*(?<!\w)wheel(?!\w)).*(?<!\w)pedals(?!\w)", flags=re.IGNORECASE),
    # A laptop's or a till's screen filed under televisions, the cheapest "TV" of all.
    "television": re.compile(r"\A(?!.*(?<!\w)(?:tvs?|televisions?|smart)(?!\w)).*(?<!\w)(?:led|lcd)\s+disp\w*", flags=re.IGNORECASE),
}
# A tent for bikes that its shop calls an arch, and files with the arches roses climb.
_A_STORAGE_ARCH_RE = re.compile(r"(?<!\w)(?:storage arch|(?:bike|storage) tent)(?!\w)", flags=re.IGNORECASE)
# A motorcycle's tyre a shop files with the cars': "M/C", "Scooter" and a cross-ply size ("100/90 D19") say so,
# and two of the three cheapest "19 inch tyres" were such (2026-12-26).
# And so does the wheel it is for, where the size is no car's, whose widths end in five ("225/35 ZR19 ... Rear wheel" is a sports car's).
_A_MOTORCYCLE_S_TYRE_RE = re.compile(
    r"(?<!\w)(?:m/c|scooter|\d{2,3}/\d{2,3}\s?d\s?\d{2})(?!\w)|\A(?!.*(?<!\d)\d{2}5/\d{2}).*(?<!\w)(?:front|rear) wheel(?!\w)", flags=re.IGNORECASE
)
# A quad's or a mower's, filed there too, by its size: two whole numbers of inches on a rim of 14 or less, "26x9.00 D14", "25x10.00-12", or any on
# one of 12 or less. The page "Mud terrain tyres" recommended one (1 January 2027). A 4x4's says the half of an inch, "31x10.50 R15", "27x8.50
# R14"; and "7.50x16" and "205/55x16" are a width and a rim.
_A_QUAD_S_TYRE_RE = re.compile(r"(?<![\d./])(?:\d{2})\s?x\s?\d{1,2}(?P<half>\.\d{1,2})?\s?(?:-|[dr]|\s)\s?(?P<rim>\d{1,2})(?![\w./])", flags=re.IGNORECASE)


def _a_quads_tyre(title: str) -> bool:
    size = _A_QUAD_S_TYRE_RE.search(title)
    if size is None:
        return False
    whole = float(size.group("half") or 0) == 0
    return 5 < int(size.group("rim")) <= (14 if whole else 12)


# A stool a shop files with the chairs, named so before what it has or is for, no chair in its title.
# What stands beside a parasol, has a hole for one, or hangs from one: a table, a lounge set, a heater.
_BESIDE_A_PARASOL_RE = re.compile(
    r"(?<!\w)(?:parasol|umbrella) (?:hole|patio heater|heater|lights?|base|stand|cover)(?!\w)|(?<!\w)(?:set|table|sofa|lounge)(?!\w).*(?<!\w)parasol(?!\w)",
    flags=re.IGNORECASE,
)
# Squeezed and stretched in the hand, whatever its shop's shelf of soft toys says.
_SQUEEZED_RE = re.compile(r"(?<!\w)(?:squish\w*|squash\w*|stress ball|stretchy?|fidget|sensory|scrunchems)(?!\w)", flags=re.IGNORECASE)
_DRAWN_WITH_BEARS_RE = re.compile(r"(?<!\w)(?:teddy(?: bears?)?|bears?) (?:design|print|pattern|graphic|theme)(?!\w)|(?<!\w)tea set(?!\w)", flags=re.IGNORECASE)
_A_PET_S_RE = re.compile(r"(?<!\w)(?:for (?:cats?|dogs?|pets?|pupp(?:y|ies)|kittens?)|(?:dog|cat|pet|puppy|kitten) (?:chew )?toys?)(?!\w)", flags=re.IGNORECASE)
_NAILS_AND_STAPLES_RE = re.compile(r"(?<!\w)(?:nail(?:er)?s?(?: gun)? (?:and|&|/) staple(?:r|s)?|staple(?:r|s)?(?: gun)? (?:and|&|/) (?:\w+ ){0,3}nail(?:er|s)?)(?!\w)", flags=re.IGNORECASE)
# A scent says so of itself, on any shelf: MoreThisWay files an eau de parfum with the blenders.
_AN_EAU_RE = re.compile(r"(?<!\w)eau de (?:(parfum)|(toilette)|cologne)(?!\w)", flags=re.IGNORECASE)
_A_STOOL_RE = re.compile(
    r"\A(?!.*(?<!\w)(?:arm)?chairs?(?!\w))(?:(?!(?<!\w)(?:with|and|for)(?!\w)|[&+]).)*(?<!\w)stools?(?!\w)", flags=re.IGNORECASE
)


def _title_to_read(title: str) -> str:
    """A title as its kind is read from it: the light of a colour left out, a maker's name as one word."""
    text = _without_light_of_a_colour(title)
    for pattern, name in _MAKERS_NAMES:
        text = pattern.sub(name, text)
    return text


def _without_light_of_a_colour(title: str) -> str:
    """A title with the "Light" of its colour left out, "Wall Light Grey" kept: a wall light."""

    def kept(match: re.Match[str]) -> str:
        before, gap = match.group("before") or "", match.group("gap") or ""
        if gap.isspace() and any(name.endswith(f"{before.lower()} light") for name in _names_of_lights() if before):
            return match.group(0)
        return before + gap

    text = str(title or "")
    return _LIGHT_OF_A_COLOUR_RE.sub(kept, text) if "light" in text.lower() else text


# A shop's own word for things no kind of the lexicon is, whatever shelf of Google's it put them on: a florist's "Spray
# Cascade Luxe", typed "Flowers", stood on "Household Appliances > Vacuums" and answered "vacuum cleaner" second (26
# December 2026). Such a product is doubtful.
_TYPES_OF_ANOTHER_TRADE = frozenset(
    {"flowers", "flower", "bouquets", "plants", "house plants", "wine", "hampers", "chocolates", "gift cards"}
)


@lru_cache(maxsize=262144)
def annotate_product_concepts(product_type: str, category: str, title: str) -> frozenset[str]:
    """Which concepts one feed product is an instance of, including broader ones.

    The feed's own product type is the authority; the category is used when there is no
    type, and the title only when neither names a concept. The title may still refine
    the type into a narrower concept of the same kind: a "Vacuum Cleaners" product
    titled "Robot Vacuum Cleaner" is also a robot vacuum.

    Strict, by the owner's rule of 2026-10-16 that "laptop" must show laptops. Price
    order puts the cheapest products first, and the cheapest products in any kind are
    its accessories and look-alikes, so a doubtful reading is a wrong card at the top
    of the page. These make a product's kind doubtful rather than guessed
    (`UNCERTAIN_MARKER`): a feed type that names no kind PicWise knows ("Temperature &
    Humidity Sensors" is not a monitor, whatever its title says), or lists one ("...
    Sensors & Monitors") while the title names none of the known ones; a title whose
    own lead names another kind than the classification ("3 Seater Sofa" filed under
    "Chairs > Chaises", a car booster seat on the "Changing Tables" shelf); and a title
    that names a kind only in passing ("Toner Collection Unit" filed under "Toner
    Cartridges", "Wall-Mounted Coat Rack: 4 Hooks, Rail & Shelf"). A lead that ends in
    an accessory noun is that accessory ("Tab 11\" Folio Case" filed under "Tablets").
    A doubtful product is still found by its words, never by its kind. Pet and camping
    products carry a context marker (`PET_MARKER`, `CAMPING_MARKER`) that the search
    reads against the buyer's words: a dog bed answers "dog bed", not "bed".
    """
    games = _games_kinds(product_type, category, title)
    if games is not None:
        return games
    as_written, title = title, _title_to_read(title)
    if _A_MOTORCYCLES_RE.search(title) and is_golfs(product_type, category):
        # A motorcycle's gloves filed with golf's: the shelf says nothing of them.
        category = ""
    golfs = _golfs_kinds(product_type, category, title)
    if golfs is not None:
        return golfs
    set_of_many = kind_of_a_set(category, title)
    kinds = frozenset(broader_concepts(set_of_many)) if set_of_many else _annotate_kinds(product_type, category, title)
    if "parasol" in kinds and _BESIDE_A_PARASOL_RE.search(title):
        kinds = frozenset({UNCERTAIN_MARKER})
    if not kinds or kinds == {UNCERTAIN_MARKER} or kinds == {ACCESSORY_MARKER}:
        # Left without a kind or in doubt: Google's shelf and the title's own noun, where the two agree (`everyday_words`).
        second = second_kind(product_type, category, title, an_accessory=kinds == {ACCESSORY_MARKER})
        if second is not None:
            kinds = frozenset(broader_concepts(second))
    if any(kind in kinds and named.search(title) for kind, named in _NAMED_ALIKE.items()):
        return frozenset({ACCESSORY_MARKER})
    if "garden_arch" in kinds and _A_STORAGE_ARCH_RE.search(title):
        return frozenset({UNCERTAIN_MARKER})
    if "tyres" in kinds and "motorcycle_tyres" not in kinds and _A_MOTORCYCLE_S_TYRE_RE.search(title):
        kinds = kinds - {"tyres"} | {"motorcycle_tyres"}
    if kinds & {"tyres", "motorcycle_tyres"} and _a_quads_tyre(title):
        kinds = kinds - {"tyres", "motorcycle_tyres"} | {"quad_tyres"}
    if kinds == {"chair"} and _A_STOOL_RE.match(title):
        kinds = frozenset({"stool"})
    return _with_context_markers(_as_its_title_says(kinds, as_written), category, title, product_type)


_A_SET_OF_THINGS_RE = re.compile(r"(?<!\w)(?:set|bundle|combo)(?!\w)", flags=re.IGNORECASE)
_JOINED_RE = re.compile(r"\s(?:&|\+|and|with)\s|,\s", flags=re.IGNORECASE)


@lru_cache(maxsize=4096)
def sold_with_another(title: str) -> bool:
    """Does a title sell two things of different kinds as one: "Kettle & Four-Slice Toaster Set"?"""
    if not _A_SET_OF_THINGS_RE.search(str(title or "")):
        return False
    named = [head for part in _JOINED_RE.split(title) for head in [_head_of_text(part)] if head not in (None, ACCESSORY_MARKER, UNCERTAIN_MARKER)]
    return any(not _related(first, second) for at, first in enumerate(named) for second in named[at + 1 :])


def _told_apart(*rows: tuple[str, str, str]) -> tuple[tuple[str, re.Pattern[str], str], ...]:
    return tuple((among, re.compile(words, flags=re.IGNORECASE), kind) for among, words, kind in rows)


# Two things on one shelf that a title tells apart: the kind it was read as, the words, and what it is ("" where no kind here is it;
# `_NONE_KNOWN` where it is a thing of another name, still found by its words; with "+", what it is besides).
_NONE_KNOWN = "-"
# What turns by a motor or by air; "1000V" is what a hand is kept from.
_DRIVEN = r"cordless|brushless|air|pneumatic|(?:3\.6|7\.2|10\.8|12|14\.4|18|20|24|36|40|54|60)v"
# From the quality meter's wrong cards of the week to 28 December 2026.
_TOLD_APART = _told_apart(
    # "Bell Birthstone Pendant Charm", 24 of them among the cheapest of "necklace"; "Bow Hoop Earrings - Charms Only (No Hoops)".
    ("necklace", r"(?<!\w)pendant charms?(?! (?:necklace|bracelet))(?!\w)", "charm"),
    ("earrings", r"(?<!\w)charms? only(?!\w)", "charm"),
    # A Bluetooth stick joins no network.
    ("network_card", r"\A(?!.*(?:wi-?\s?fi|wlan|802\.11|ethernet|(?<!\w)(?:ax|ac|be|n)\d{3,5}(?!\w))).*(?:bluetooth|usb-bt\d)", "bluetooth_adapter"),
    # What stands on a hob.
    ("coffee_machine", r"(?<!\w)(?:moka|percolators?|stove[- ]?top)(?!\w)", "moka_pot"),
    ("multi_tool", r"(?<!\w)rotary(?!\w)", "rotary_tool"),
    # A decorator's scraper with ten uses.
    ("multi_tool", r"(?<!\w)\d+[- ]?in[- ]?1(?!\w)", ""),
    ("power_rack", r"(?<!\w)(?:plates?|dumbbells?|kettlebells?|storage) (?:\w+ )?racks?(?!\w)", "weight_rack"),
    ("bookcase", r"(?<!\w)wall[- ]mounted (?:\w+ )?book(?:case|shel(?:f|ves))(?!\w)", "wall_shelf+"),
    ("shelving", r"(?<!\w)(?:floating shel(?:f|ves)|picture (?:rail|ledge|shelf)|wall[- ]mounted (?:\w+ )?shel(?:f|ves|ving)|shel(?:f|ves) (?:\w+ )*wall storage)(?!\w)", "wall_shelf"),
    ("caulking_gun", r"(?<!\w)foam gun(?!\w)", "foam_gun"),
    ("hand_plane", r"(?<!\w)spokeshaves?(?!\w)", ""),
    ("boots", r"(?<!\w)(?:indoor|football|astro(?: ?turf)?|firm ground) boots?(?!\w)", "football_boots"),
    ("costume", r"(?<!\w)t-?shirt(?!\w)", "t_shirt"),
    ("costume", r"(?<!\w)baseball cap(?!\w)", "hat"),
    ("costume", r"(?<!\w)lingerie(?!\w)", ""),
    ("fan", r"(?<!\w)(?:diffuseair|dispenser fan)(?!\w)", ""),
    ("water_heater", r"(?<!\w)(?:hydor|aquarium)(?!\w)", ""),
    ("ip_phone", r"(?<!\w)base stations?(?!\w)", ""),
    # What a shop of plush toys files with them: "Talia The Plush Bunny White Stainless Steel Water Bottle", 13 of the 125 soft toys (1 January 2027).
    ("soft_toy", r"(?<!\w)hot[- ]water bottles?(?!\w)", "hot_water_bottle"),
    ("soft_toy", r"(?<!\w)bottle bags?(?!\w)", ""),
    ("soft_toy", r"(?<!\w)water bottles?(?!\w)", "water_bottle"),
    # A game's pieces, 84 of them the cheapest "toys" of all.
    ("toy", r"\A(?!.*(?<!\w)dolls?(?!\w)).*(?<!\w)miniatures?(?!\w)", "tabletop_miniature"),
    # What a shop files with its cameras and its jackets: "video doorbell" and "rain jacket" found none of theirs (30 December 2026).
    ("security_camera", r"(?<!\w)door ?bells?(?!\w)", "doorbell"),
    ("jacket", r"(?<!\w)rain ?(?:coat|jacket)s?(?!\w)", "raincoat+"),
    # What stirs in a pan is no pan: "Kitchen Utensil Set Non-Stick Cookware".
    ("cookware", r"(?<!\w)utensils?(?!\w)", ""),
    # On a shelf of steam cleaners by a mistake of its reading: a tool for the skin.
    ("steam_mop", r"\A(?!.*(?:steam|mop|clean))", ""),
    # What a shop files with its spanners and turns no nut by a hand alone, 130 of the 346 of the page "Spanners" (1 January 2027; the kinds
    # its other wrenches have of their own: `product_concepts`).
    ("spanner", r"(?<!\w)high[- ]torque wrench(?!\w)", "impact_wrench"),
    ("spanner", r"(?<!\w)impact driver ?/ ?wrench(?!\w)", "impact_driver"),
    ("spanner", rf"(?<!\w)(?:{_DRIVEN}).*(?<!\w)ratchet(?:ing)? (?:wrench|spanner)(?!\w)", "cordless_ratchet"),
    ("ratchet", r"(?<!\w)torque wrench set(?!\w)", "torque_wrench"),
    ("ratchet", rf"(?<!\w)(?:{_DRIVEN})(?!\w)", "cordless_ratchet"),
    ("spanner", r"(?<!\w)torque handles?(?!\w)", "torque_wrench"),
    ("spanner", r"(?<!\w)(?:torque multipliers?|shear wrench)(?!\w)", _NONE_KNOWN),
    ("spanner", r"(?<!\w)filter (?:\w+ ){1,2}wrench(?!\w)", "oil_filter_wrench"),
    ("spanner", r"(?<!\w)basin (?:\w+ )wrench(?!\w)", "basin_wrench"),
    ("spanner", r"(?<!\w)tap wrench(?!\w)", "tap_wrench"),
    # What holds trousers up, by the cut of its back.
    ("joint_support", r"(?<!\w)(?:[xyh][- ]back|trouser|clip[- ]on) braces(?!\w)", "trouser_braces"),
    # A sofa with its chaise among the chairs; what stands tall, or shows through glass, among the sideboards.
    ("chair", r"(?<!\w)sofa (?:and|&) chaise(?!\w)", "sofa"),
    ("sideboard", r"\A(?!.*(?<!\w)sideboards?(?!\w)).*(?<!\w)tall cabinets?(?!\w)", "storage_cabinet"),
    ("sideboard", r"\A(?!.*(?<!\w)sideboards?(?!\w)).*(?<!\w)cabinets? with glazed doors?(?!\w)", "display_cabinet"),
    # Made for a caravan, a boat or a lorry's cab, or cut to a shape of one's own: 700 of the 1,863 mattresses, and the Recommended of the pages
    # "Super king mattresses" and "Reflex foam mattresses" ("Cut Out Gradual Curve Corner - Any Size up to Super King"). Said of the mattress
    # itself, before its name: one "ideal for bunks, caravans and guest beds" is anybody's, and a fire truck is a child's bed.
    ("mattress", r"(?<!\w)(?:caravans?|motorhomes?|camper ?vans?|boats?|lorr(?:y|ies)|(?<!fire )trucks?)(?! beds?(?!\w))(?!\w)(?:[^\w|]+[\w\"]+){0,7}?[^\w|]+mattress(?:es)?(?!\w)(?! (?:toppers?|protectors?|covers?|pads?))"
                 r"|(?<!\w)(?:any size up to|cut ?outs?|corner cut off)(?!\w)", "caravan_mattress"),
    ("chair", r"(?<!\w)chaises?(?= - |\s*\Z)", "chaise_longue"),
    # Of the decor (2 January 2027, looked at before its lines open). A bulb with a silvered head, sold by its cap: the three cheapest "mirrors".
    ("mirror", r"\A(?=.*(?<!\w)(?:e27|e14|b22|gu10|bulb|globe|filament|\d+(?:\.\d+)? ?w)(?!\w))(?!.*(?<!\w)(?:vanity|hollywood|wall|bathroom|table|make-?up|cosmetic|illuminated|arch(?:ed)?|\d+ bulbs)(?!\w)).*(?<!\w)(?:(?:half|ring|top|crown|head)[- ]mirror|e27|e14|b22|gu10)(?!\w)", "light_bulb"),
    ("mirror", r"(?<!\w)jewell?e?ry (?:cabinet|armoire|organi[sz]er|storage|box)(?!\w)", "jewellery_box"),
    # What hangs beside a curtain or behind it, the four cheapest "curtains"; what lies under a rug, and a rug for the grass.
    ("curtains", r"\A(?!.*(?<!\w)(?:curtains|curtain(?: [\w\"-]+){0,4} with)(?!\w)).*(?<!\w)(?:tie[- ]?backs?|hold[- ]?backs?|swags?|pelmets?|linings?)(?!\w)|(?<!\w)(?:tie[- ]?backs?|hold[- ]?backs?|linings?) for (?:[\w-]+ ){0,3}curtains?(?!\w)|(?<!\w)(?:fly|insect|mosquito|foil|tinsel)(?!\w)", _NONE_KNOWN),
    ("rug", r"\A(?!.*(?<!\w)with (?:[\w-]+ ){0,3}(?:underlay|gripper)(?!\w)).*(?<!\w)(?:underlays?|grippers?)(?!\w)|(?<!\w)picnic (?:rug|blanket|mat)(?!\w)|(?<!\w)(?:for|under) (?:[\w-]+ )?rugs?(?!\w)|(?<!\w)(?:turn-?out|horse|pony|stable|fly|cooler) rugs?(?!\w)", ""),
    # "Scatter Cushions Garden Furniture Decorative Pillows": no pillow of a bed.
    ("pillow", r"(?<!\w)cushions? covers?(?!\w)", "cushion_cover"),
    ("cushion", r"(?<!\w)cushions? covers?(?!\w)", "cushion_cover"),
    ("pillow", r"\A(?!.*(?<!\w)(?:memory foam|neck|knee|body|maternity|pregnancy|orthopa?edic|v[- ]shaped?|travel|wedge)(?!\w)).*(?<!\w)cushions?(?!\w)|(?<!\w)(?:scatter|throw|decorative) pillows?(?!\w)", "cushion"),
    ("pillow", r"(?<!\w)pillow (?:mist|spray)s?(?!\w)", ""),
    # A cover and its pillowcases, as the shops call them: "Duchess Duvet Set - Cream / Super King".
    ("duvet", r"\A(?!.*\d ?tog(?!\w)).*(?<!\w)duvet sets?(?!\w)", "bed_linen"),
    ("towels", r"(?<!\w)golf(?!\w)|(?<!\w)(?:tri[- ]?fold|cart|tour|caddy|players) (?:\w+ )?towel(?!\w)"
               r"|\A(?:titleist|callaway|taylormade|mizuno|ping|cobra|odyssey|bushnell|srixon|cleveland|footjoy|ogio|big max)(?!\w)", "golf_towel"),
    # "Teddy Fleece Throw", bedding and no more.
    ("bedding", r"\A(?!.*(?<!\w)(?:duvet|quilt|pillow|sheet|pillowcase|bedspread)s?(?!\w)).*(?<!\w)(?:throws?|(?:under)?blankets?)(?!\w)", "blanket+"),
    # "Just Want to Stay in Bed with My Dog Candle", among the beds.
    ("bed", r"(?<!\w)candles?\s*\Z", "candle"),
    # A light on a shelf of chairs: "600x600 Backlit Ceiling Panel 28W 3000K".
    ("chair", r"(?<!\w)ceiling panels?(?!\w)", "lamp"),
    # What holds a car's door while it is painted, filed with the guns that dry it.
    ("heat_gun", r"(?<!\w)panel stands?(?!\w)", _NONE_KNOWN),
    # A wheel for racing by its maker's name of it ("G29 Driving Force"), filed with the controllers of a few pounds; not what is for one.
    ("game_controller", r"\A(?!.*(?<!\w)(?:bags?|cases?|covers?|seats?|cockpits?|stands?|mounts?|plates?|for)(?!\w))"
                        r".*(?<!\w)(?:rac(?:e|ing) wheels?|formula wheel|driving force|racing (?:simulator|system)|wheel (?:and|&) pedals?)(?!\w)", "racing_wheel"),
    ("jigsaw_puzzle", r"(?<!\w)(?:four in a row|connect 4)(?!\w)", "board_game"),
    ("jigsaw_puzzle", r"(?<!\w)(?:dvd|blu-?ray)(?!\w)", ""),
    # A computer without its memory and its disk, the three cheapest of the page "Desktop PCs".
    ("desktop_pc", r"(?<!\w)barebones?(?!\w)", "barebone_pc"),
    # A box for a garden's tools is nothing to sit on or eat at; a bench with one under its seat is.
    ("garden_furniture", r"\A(?!.*(?<!\w)(?:bench|seat(?:er|ing)?|sofa|table|chair|stool)(?!\w)).*(?<!\w)garden storage (?:\w+ )?box(?!\w)", _NONE_KNOWN),
)
_A_LEGO_SET_RE = re.compile(r"\s*lego\s+(?!compatible)", flags=re.IGNORECASE)


def _as_its_title_says(kinds: frozenset[str], title: str) -> frozenset[str]:
    """The kinds of a product whose shelf holds two things that its title tells apart."""
    if "toy" in kinds and _A_PET_S_RE.search(title):
        return frozenset({"pet_toy"})
    if "athletic_shoes" in kinds and re.search(r"(?<!\w)(?:hiking|walking) (?:trainers?|shoes?)(?!\w)", title, flags=re.IGNORECASE):
        return kinds | {"hiking_shoes"}
    if kinds == {"shoes"}:
        # "Nike Dunk Low - 42 / White": trainers, by their maker and model.
        return kinds | shoe_by_its_model(title)
    if "game_controller" in kinds and re.search(r"(?<!\w)hotas(?!\w)", title, flags=re.IGNORECASE):
        # A stick and a throttle, by the name flight simulators' makers give them.
        return (kinds - {"game_controller"}) | {"flight_stick"}
    said = next((kind for among, words, kind in _TOLD_APART if among in kinds and words.search(title)), None)
    if said is not None:
        if said == _NONE_KNOWN:
            return frozenset()
        told = frozenset(broader_concepts(said.rstrip("+"))) if said else frozenset({UNCERTAIN_MARKER})
        return kinds | told if said.endswith("+") else told
    if "jacket" in kinds and re.search(r"(?<!\w)crew(?:[- ]?neck)? fleece(?!\w)", title, flags=re.IGNORECASE):
        # Pulled over the head: a fleece, and no jacket.
        return kinds - {"jacket"} | {"fleece", "sweatshirt"}
    if "toy" in kinds and _A_LEGO_SET_RE.match(title):
        # "LEGO 75300 Star Wars Imperial TIE Fighter Building Toy": its last word made it any toy, and "lego" missed it.
        return kinds | {"lego", "building_blocks"}
    if "soft_toy" in kinds and (_SQUEEZED_RE.search(title) or _DRAWN_WITH_BEARS_RE.search(title)):
        return kinds - {"soft_toy"}
    if "welder" in kinds and re.search(r"(?<!\w)plastic weld", title, flags=re.IGNORECASE):
        return frozenset({UNCERTAIN_MARKER})
    if kinds & {"nail_gun", "staple_gun"} and _NAILS_AND_STAPLES_RE.search(title):
        return frozenset({"nail_gun", "staple_gun"})
    scent = _AN_EAU_RE.search(title) if kinds and not kinds & {ACCESSORY_MARKER, "perfume", "body_mist", "candle", "reed_diffuser"} else None
    if scent:
        return frozenset({"perfume", *(("eau_de_parfum",) if scent[1] else ("eau_de_toilette",) if scent[2] else ())})
    return kinds


def kinds_before_the_aisle_rule(product_type: str, category: str, title: str) -> frozenset[str]:
    """The kinds `annotate_product_concepts` gave before a title's kind was read against
    its aisle's departments (`_aisle_may_hold`, owner, 2026-10-25), and a type's or
    shelf's kind too (owner, 2026-11-05), so the build's note can say which products that
    rule made doubtful. Measured only: no search reads it."""
    games = _games_kinds(product_type, category, title)
    if games is not None:
        return games
    golfs = _golfs_kinds(product_type, category, title)
    if golfs is not None:
        return golfs
    return _with_context_markers(
        _annotate_kinds(product_type, category, title, aisle_rule=False), category, title, product_type
    )


def _games_kinds(product_type: str, category: str, title: str) -> frozenset[str] | None:
    """The kinds of a video game or a console by the machine it is for (`game_words.game_kinds`); None for anything else."""
    kinds = game_kinds(product_type, category, title)
    if kinds is None:
        return None
    return frozenset(kinds) if kinds else frozenset({ACCESSORY_MARKER})


_A_MOTORCYCLES_RE = re.compile(r"(?<!\w)(?:motorcycles?|motorbikes?)(?!\w)", flags=re.IGNORECASE)
_GOLFS_LEAD_RE = re.compile(r"[(\[,;:|]|\s[-\u2013\u2014]\s")


def _golfs_kinds(product_type: str, category: str, title: str) -> frozenset[str] | None:
    """The kinds of golf's a title names on golf's own aisle, whose words name other things elsewhere (a driver, irons, a
    wedge); None anywhere else, and for what stands there and is none of them (`aisle_words.golf_kind`)."""
    if not is_golfs(product_type, category):
        return None
    # A golf club's own name has a "+" ("Opus SP+ Golf Wedge"); one between two spaces adds what comes with it.
    lead = _GOLFS_LEAD_RE.split(str(title or ""), maxsplit=1)[0].replace(" + ", " and ")
    words = normalize_understanding_text(lead).split()
    lead = " ".join(words[: next((at for at, word in enumerate(words) if word in _PURPOSE_WORDS), len(words))])
    kind = golf_kind(
        product_type,
        category,
        lead,
        lambda text: any(not span.concept_id.startswith(("golf_", "putter", "fairway")) for span in _concepts_in_text(text)),
    )
    if kind is None:
        return None
    if kind == GOES_WITH:
        return frozenset({ACCESSORY_MARKER})
    juniors = {JUNIOR_MARKER} if _FOR_JUNIORS_RE.search(title) else set()
    return frozenset({*broader_concepts(kind), *juniors})


# A shoe of a European size under 35 is a child's: "New Balance 9060 - 22 / PV9060EB / Beige" was the cheapest of "new balance trainers".
_A_CHILDS_SHOE_SIZE_RE = re.compile(r"\s[-/]\s(?:1[6-9]|2\d|3[0-4])(?:[.,]5)?(?=\s*(?:/|\Z))")


def _with_context_markers(kinds: frozenset[str], category: str, title: str, product_type: str = "") -> frozenset[str]:
    if not kinds or kinds & {ACCESSORY_MARKER, UNCERTAIN_MARKER}:
        return kinds
    if not kinds.isdisjoint(kinds_worn()):
        name = str(title or "").split(" | ", 1)[0]
        if _A_RIDERS_TYPE_RE.fullmatch(str(product_type or "")) or _FOR_RIDING_RE.search(f"{product_type} | {category} | {name}"):
            kinds = kinds | {RIDING_MARKER}
        if _FOR_CHILDREN_RE.search(name) or _A_CHILDS_SHOE_SIZE_RE.search(title) and not kinds.isdisjoint(_kinds_of_footwear()):
            kinds = kinds | {JUNIOR_MARKER}
        if _GOLFS_SHOES_RE.search(name) or not kinds.isdisjoint(_kinds_of_footwear()) and is_golfs(product_type, category):
            kinds = kinds | {GOLF_MARKER}
        # A bed or a stove is for camping; a T-shirt that says the word is a T-shirt.
        return kinds | _product_context_markers(category, title) - {CAMPING_MARKER}
    return kinds | _product_context_markers(category, title)


@lru_cache(maxsize=1)
def _kinds_of_footwear() -> frozenset[str]:
    return frozenset(
        concept_id for concept_id, concept in get_product_concepts_by_id().items() if concept.mega_category_id == "footwear_shoes_sneakers_boots"
    )


@lru_cache(maxsize=1)
def kinds_worn() -> frozenset[str]:
    """Clothes, shoes, gloves and hats, but for what is a motorcyclist's by its own name."""
    worn = {kind for kind, concept in get_product_concepts_by_id().items() if concept.mega_category_id in _WORN_CATEGORIES}
    return frozenset(kind for kind in worn | {"gloves", "hat", "scarf"} if "motorcycle" not in kind)


def _annotate_kinds(product_type: str, category: str, title: str, *, aisle_rule: bool = True) -> frozenset[str]:
    # A shop's own path of shelves is read at its narrowest shelf (`_shop_path_type`).
    product_type = _shop_path_type(product_type)
    if normalize_understanding_text(product_type) == "table tennis":
        # The sport, not something for a table: fifteen tables were read as accessories of one.
        product_type = ""
    # A fitter's tap and a joiner's router, on their own shelves (`aisle_words.title_on_its_shelf`).
    title = title_on_its_shelf(title, category)
    # What follows a spaced "+" in a type comes with the product, as in a title:
    # Pro-Camera's "... > Canon EOS R5 + EF-EOS R mount adapter" is the camera (owner's
    # file, 2026-10-23: 63 cameras were read as adapters).
    product_type = _TYPE_WITH_RE.split(str(product_type or ""), maxsplit=1)[0]
    # The whole type first: "Mobile Phone Screen & Back Protectors" are protectors, and
    # "Laptop Docks & Port Replicators" docks, which splitting at "&" would hide.
    if str(product_type or "").strip() and _head_of_text(
        product_type, accessory_words=_CLASSIFICATION_ACCESSORY_WORDS
    ) is ACCESSORY_MARKER:
        return frozenset({ACCESSORY_MARKER})
    bases: list[str] = []
    # A type whose last words name a kind is that kind -- "Mobile Phone Screen & Back
    # Protectors" -- unless it is a list of one-word kinds ("Fans & Heaters"), read
    # part by part below.
    tail, tail_size = _tail_concept_and_size(str(product_type or ""))
    if tail is not None and (tail_size > 1 or not _TYPE_LIST_SPLIT_RE.search(product_type)):
        bases.append(tail)
    # A feed type can list several kinds: "Fans & Heaters", "Cases, Covers".
    unknown_part = False
    for part in _TYPE_LIST_SPLIT_RE.split(str(product_type or "")) if not bases else ():
        head = _head_of_text(part, accessory_words=_CLASSIFICATION_ACCESSORY_WORDS)
        if head is ACCESSORY_MARKER:
            return frozenset({ACCESSORY_MARKER})
        if head is not None:
            bases.append(head)
        elif _type_is_informative(part):
            unknown_part = True
    if bases and unknown_part:
        # "Industrial Environmental Sensors & Monitors", "Power Adapters & Inverters":
        # the list also holds a kind PicWise does not know, so only a title naming one
        # of the known kinds says the product is that kind.
        named = set(_kinds_named_before_purpose(title))
        confirmed = [
            base for base in bases if any(kind == base or _related(kind, base) for kind in named)
        ]
        if len(confirmed) != 1:
            return frozenset({UNCERTAIN_MARKER})
        bases = confirmed
    if bases and all(_type_names_kind_only_before_another_product(product_type, base) for base in bases):
        # "Lenses > Canon > Canon DSLR Lenses > ...": the type names the kind only to say
        # which other product it is, so a category that says otherwise decides -- an
        # accessory shelf ("Camera Lenses"), or another kind (owner's file, 2026-10-23:
        # 43 lenses of Pro-Camera were cameras). A category naming nothing, or the same
        # kind, leaves the type its kind.
        category_heads, category_says_accessory = _category_heads(category, title)
        if category_says_accessory or (
            category_heads
            and not any(head == base or _related(head, base) for head in category_heads for base in bases)
        ):
            bases = []
    from_category = not bases
    if not bases and normalize_understanding_text(product_type) in _TYPES_OF_ANOTHER_TRADE:
        return frozenset({UNCERTAIN_MARKER})
    if not bases:
        bases, category_says_accessory = _category_heads(category, title)
        if category_says_accessory:
            return frozenset({ACCESSORY_MARKER})
    title_spans = _concepts_in_text(title)
    if bases and title_spans:
        # "Smartphone USB-C" on a microphone whose title says "Microphone | Used for:
        # ... Smartphone": the type names what the product plugs into. When the title
        # names another product before any purpose word, and the category agrees with
        # the title rather than the type, the type was a compatibility label.
        # Read without the strict tail: the category agreeing with the title is the
        # corroboration that rule asks for.
        title_head = _head_of_text(title)
        if (
            title_head is not None
            and title_head is not ACCESSORY_MARKER
            and not any(_related(title_head, base) for base in bases)
            and not any(span.concept_id in bases for span in title_spans)
        ):
            category_heads, _accessory = _category_heads(category, title)
            if title_head in category_heads:
                bases = [title_head]
    if bases:
        bases = _kinds_a_shelf_keeps_apart(bases, category)
    if "printer" in bases:
        apart = _printer_the_title_says(title)
        if apart is UNCERTAIN_MARKER:
            return frozenset({UNCERTAIN_MARKER})
        if apart is not None:
            bases = list(dict.fromkeys(apart if base == "printer" else base for base in bases))
    if not bases:
        informative = _type_is_informative(product_type) and not _is_a_shop_of_jewellery(product_type)
        if informative or normalize_understanding_text(product_type) in _DEPARTMENTS_OF_TOOLS:
            # The type is the authority, and it names no kind PicWise knows. Reading the
            # kind off the title instead turned "Temperature & Humidity Sensors" into
            # monitors and "Computer Cooling Systems" into fans. The title is still
            # heard when the type shares a real word with what it names: "USB Flash
            # Drives" and a title saying "USB flash drive".
            lead_head = _head_of_text(_title_lead(title), first_phrase=True)
            if (
                lead_head is not None
                and lead_head is not ACCESSORY_MARKER
                and _type_supports_concept(product_type, lead_head)
                and not _type_ends_in_another_products_word(product_type, lead_head)
            ):
                return frozenset(broader_concepts(lead_head))
        if informative:
            # Natkina types its rings "Jewellery > Rings" on Google's "Jewelry > Rings": the type
            # names the kind Google's shelf names by the same weak form (`_type_names_the_weak_kind`).
            weak = _weak_kind_of_the_shelf(category)
            if weak is not None and _type_names_the_weak_kind(product_type, weak):
                verdict = _title_lead_verdict(title, [weak], trust_title=True, category=category)
                if verdict in (ACCESSORY_MARKER, UNCERTAIN_MARKER):
                    return frozenset({verdict})
                return frozenset(broader_concepts(verdict or weak))
            return frozenset({UNCERTAIN_MARKER})
        if not title_spans:
            # Google's "Jewelry > Rings" names its kind by a weak form only; it is heard when
            # nothing else names one, and the title's lead still decides as against a shelf.
            weak = _weak_kind_of_the_shelf(category)
            if weak is None:
                return frozenset()
            verdict = _title_lead_verdict(title, [weak], trust_title=True, category=category)
            if verdict in (ACCESSORY_MARKER, UNCERTAIN_MARKER):
                return frozenset({verdict})
            return frozenset(broader_concepts(verdict or weak))
        head = _title_fallback_head(title, category) if aisle_rule else _title_named_head(title, category)
        if head in (ACCESSORY_MARKER, UNCERTAIN_MARKER):
            return frozenset({head})
        if head is None:
            return frozenset()
        bases = [head]
    else:
        verdict = _title_lead_verdict(title, bases, trust_title=from_category, category=category)
        if verdict in (ACCESSORY_MARKER, UNCERTAIN_MARKER):
            return frozenset({verdict})
        if verdict is not None:
            bases = [verdict]
        if len(bases) > 1:
            # A shelf of several kinds ("Fans & Heaters"): the title says which.
            lead_head = _head_of_text(_title_lead(title), first_phrase=True)
            if lead_head in bases:
                bases = [lead_head]
            elif lead_head is not None and lead_head is not ACCESSORY_MARKER:
                # Or the title says a narrower kind of one of them: an oil filled radiator is a heater and no fan.
                bases = [base for base in bases if base in broader_concepts(lead_head)] or bases
        if aisle_rule:
            # Owner, 2026-11-05: «Εντάξει, προχώρα με το βήμα 2». A kind the type or the
            # shelf names is read against the aisle as a title's is: "Toners & Astringents"
            # (skin care) names no printer toner, "Washers" (fasteners) no washing machine,
            # "Life Jackets" no jacket. The title then decides under the same rule: its
            # own kind when the aisle may hold that one ("Biometric Monitors", "Digital
            # Blood Pressure Monitor"), else the product is doubtful.
            held = [base for base in bases if _aisle_may_hold(category, base)]
            if not held:
                head = _title_fallback_head(title, category)
                if head is ACCESSORY_MARKER:
                    return frozenset({ACCESSORY_MARKER})
                if head is None or head is UNCERTAIN_MARKER:
                    return frozenset({UNCERTAIN_MARKER})
                held = [head]
            bases = held
    concepts: set[str] = set()
    for base in bases:
        concepts.update(broader_concepts(base))
    for span in title_spans:
        chain = broader_concepts(span.concept_id)
        if any(base in chain[1:] for base in bases):
            concepts.update(chain)
    if "mobile_phone" in concepts:
        # Feeds file smartphones and basic phones alike under "Mobile Phones"; the
        # title says which (`_title_says_smartphone`).
        if _title_says_smartphone(title):
            concepts.discard("mobile_phone")
            concepts.update(broader_concepts("smartphone"))
        else:
            concepts.discard("smartphone")
    if "printer" in concepts:
        # Named by the title itself ("Thermal Transfer Printer"), as by a shelf above.
        apart = _printer_the_title_says(title)
        if apart is UNCERTAIN_MARKER:
            return frozenset({UNCERTAIN_MARKER})
        if apart is not None:
            concepts.discard("printer")
            concepts.update(broader_concepts(apart))
    return frozenset(concepts)


# The owner's rule of 2026-10-16: "smartphone" shows smartphones, and "mobile phone",
# "κινητό" or "phone" the other mobile phones -- basic, flip and big-button phones.
# Feeds file both under "Mobile Phones": the first real feed held its smartphones
# there, the third its basic phones, "Doro Leva E10 2.4\" Mobile Phone". So a phone
# is a smartphone when its title says so, or names what only a smartphone has: a
# smartphone system or 5G, 16 GB or more of storage, or a screen of 4 inches or more.
_PHONE_KINDS = frozenset({"smartphone", "mobile_phone"})
_SMARTPHONE_WORDS = frozenset({"android", "ios", "iphone", "5g"})
_STORAGE_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(gb|tb)\b", flags=re.IGNORECASE)
_SCREEN_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:\"|''|\u201d|inch(?:es)?\b|in\b)", flags=re.IGNORECASE)


def _title_says_smartphone(title: str) -> bool:
    text = str(title or "")
    if set(normalize_understanding_text(text).split()) & _SMARTPHONE_WORDS:
        return True
    if any(span.concept_id == "smartphone" for span in _concepts_in_text(text)):
        return True
    for value, unit in _STORAGE_RE.findall(text):
        if unit.lower() == "tb" or float(value.replace(",", ".")) >= 16:
            return True
    return any(4.0 <= float(value.replace(",", ".")) <= 8.0 for value in _SCREEN_RE.findall(text))


# Google files every printer on one line ("Printers, Copiers & Fax Machines") and a shop's
# type can be as wide ("Mobile Printers"): the title says which of the printers kept apart it
# is. It names one ("... Direct thermal POS printer"), or a way of printing that no printer of
# documents has: direct thermal and thermal transfer print labels and tickets. The home page's
# pick for a printer on 25/12 was "CUSTOM D4 302-K 203 x 203 DPI Wired Direct thermal / Thermal
# transfer". A photo printer that prints by thermal transfer stays a printer. One of 180 or 203
# dots an inch prints no document either, but that alone does not say whether tickets or labels
# ("Star Micronics TSP143III 203 x 203 DPI Wired & Wireless"): it is doubtful, found by its words.
_PRINTERS_APART = ("label_printer", "receipt_printer", "card_printer", "large_format_printer")
_LABEL_PRINTING_RE = re.compile(r"\b(?:direct\s+thermal|thermal\s+transfer)\b", flags=re.IGNORECASE)
_TICKET_DOTS_RE = re.compile(r"\b(?:180|203)\s*x\s*(?:180|203)\s*dpi\b", flags=re.IGNORECASE)
_PHOTO_WORD_RE = re.compile(r"\bphotos?\b", flags=re.IGNORECASE)


def _printer_the_title_says(title: str) -> str | None:
    """The printer kept apart from a document printer that the title names, doubtful
    (`UNCERTAIN_MARKER`) when it says only that it prints no documents, or None."""
    text = str(title or "")
    for kind in _kinds_named_before_purpose(text):
        if kind in _PRINTERS_APART:
            return kind
    if _PHOTO_WORD_RE.search(text):
        return None
    if _LABEL_PRINTING_RE.search(text):
        return "label_printer"
    return UNCERTAIN_MARKER if _TICKET_DOTS_RE.search(text) else None


# Products that belong with another product rather than being it: "Washing Machine
# Accessories", "Ανταλλακτικά για πλυντήριο", "Coffee Machine Descaler". Annotating them
# as the main product would answer "πλυντήριο" with hoses and filters.
ACCESSORY_MARKER = "__accessory__"
_ACCESSORY_WORDS = frozenset(
    """
    accessories accessory parts part spare spares replacement replacements refill refills
    filter filters cover covers stand stands mount mounts holder holders strap straps
    remote descaler descalers cleaner cleaners hose hoses belt belts blade blades
    nozzle nozzles brush brushes adapter adapters kit kits pads attachment attachments
    shield shields
    αξεσουαρ ανταλλακτικα ανταλλακτικο εξαρτηματα εξαρτημα φιλτρο φιλτρα σακουλες σακουλα
    καλυμμα καλυμματα βαση βασεις τηλεχειριστηριο λουρακι καθαριστικο αφαλατικο λαστιχο
    """.split()
)


# Words that turn the product name before them into a description of something else:
# "table runner", "cable ties", "mirror ball", "ring light", "shoe restore kit". Read
# off a real feed, where each of these answered a search with the wrong kind of
# product. Only English text puts the modifier first, so only English text is read
# this way. "Sauna Stones" go on a sauna's heater (owner, 2026-10-27: Steam & Oak's
# were saunas); the singular "stone" is a colour as often ("Corner Sofa Stone").
_MODIFIER_TAIL_WORDS = frozenset(
    """
    runner runners mat mats decor cloth cloths ties tie clip clips sleeving duct ducts
    ball balls light lights restore stopper stoppers component components
    clock clocks football tennis stones
    """.split()
)


# A feed's own classification names its product by the last word: "Tablet Cases" are
# cases, "UPS Batteries" batteries, "Fan Speed Controllers" controllers, "Desk
# Trays/Organizers" trays, "Printer Labels" and "Printer Drums" supplies, "Chair Back
# Supports" supports. Measured on the third real feed (2026-10-16), where each of
# these answered a search for the main product. A title cannot be read this way -- a
# phone's title lists "5000mAh battery" after the name, a console's "+ controller" --
# so these words count only in a product type or a category shelf.
_CLASSIFICATION_ACCESSORY_WORDS = _ACCESSORY_WORDS | frozenset(
    """
    case cases casing casings sleeve sleeves folio folios enclosure enclosures
    protector protectors tray trays organiser organisers organizer organizers
    drawer drawers controller controllers collector collectors ribbon ribbons
    sensor sensors cabinet cabinets cart carts trolley trolleys dock docks docking
    replicator replicators charger chargers cushion cushions shield shields
    battery batteries cartridge cartridges label labels drum drums cleaning
    upgrade upgrades support supports panel panels bracket brackets
    """.split()
)


# A product whose kind cannot be read with confidence. It is never a member of a
# concept, and is not offered to the "names the concept in its own words" fallback
# either, which would let the same doubtful text back in.
UNCERTAIN_MARKER = "__uncertain_kind__"

# Context a product's kind carries: a dog bed is a bed for a dog, a camping cot bed is
# a bed for a tent. The search answers "bed" without them and "dog bed" with them.
PET_MARKER = "__pet__"
CAMPING_MARKER = "__camping__"
# A child's golf club, a third of the length: the cheapest "golf driver" was one of U.S. Kids' for a five-year-old
# (27 December 2026). "Junior golf set" and "kids golf clubs" ask for them.
JUNIOR_MARKER = "__junior__"
_FOR_JUNIORS_RE = re.compile(r"(?<!\w)(?:kids?|juniors?|youths?|children'?s?)(?!\w)", flags=re.IGNORECASE)
_JUNIOR_WORDS = frozenset(
    "kid kids kid's junior juniors junior's child child's children childrens children's youth youths boy boys boy's girl girls girl's "
    "toddler toddlers son daughter grandson granddaughter school baby babies infant infants".split()
)
# Clothes, shoes and hats for children: a boys' cap or a child's tweed suit was among the cheapest of "hat" and of "suit".
# "Boys Lie" makes clothes for women, and a "baby tee" is a cut.
_FOR_CHILDREN_RE = re.compile(
    r"(?<!\w)(?:kid'?s|kids'|children'?s|childrens|toddlers?(?:'s)?|youth|juniors?)(?!\w)|^(?:boys|girls)'?(?! (?:lie|rule|just|will|night|who|like|of|in)(?!\w))(?!\w)|"
    r"(?<!\w)(?:boys|girls)'? (?:jeans|trousers|shorts|leggings|shirts?|t-?shirts?|tees?|tops?|hoodies?|sweatshirts?|jumpers?|jackets?|"
    r"coats?|dress(?:es)?|skirts?|suits?|shoes|trainers|boots|sandals|slippers|snapback|caps?|hats?|beanies?|gloves|pyjamas|swim\w*|school)(?!\w)",
    flags=re.IGNORECASE,
)

# What is worn on a motorcycle: 253 of the 429 answers to "jacket" and 70 of the 80 to "boots" were Webbs's armoured ones
# (27 December 2026). "Motorcycle jacket" and "biker boots" ask for them, and so does a word that no other jacket carries
# (`search_selection._select_products_for_concept`).
RIDING_MARKER = "__riding__"
_FOR_RIDING_RE = re.compile(r"(?<!\w)(?:motorcycles?|motorbikes?|motorcyclists?|motocross|moto-?x)(?!\w)", flags=re.IGNORECASE)
# Webbs files its riding gear under a type of its own, "Motorsport", and a maker's ordinary clothes elsewhere, with
# "| Triumph Motorcycle Clothing" at the end of the title: what follows a bar is read for no use.
_A_RIDERS_TYPE_RE = re.compile(r"\s*motorsports?\s*", flags=re.IGNORECASE)
_RIDING_WORDS = frozenset(
    "motorcycle motorcycles motorcyclist motorcyclists motorbike motorbikes motocross moto motox scooter bike bikes biker bikers "
    "biking riding rider riders armoured armored".split()
)
# A golfer's shoes: 890 of the 1,013 answers' rows to "shoes" were Discount Golf Store's, and so were the Recommended of "shoes" and of
# "boots" (28 December 2026). "Golf shoes" asks for them, and so does a maker or a word that no other shoes carry.
GOLF_MARKER = "__golf__"
_GOLFS_SHOES_RE = re.compile(r"(?<!\w)golf(?:ing)?\s+(?:shoes?|boots?|spikes|trainers?|sandals?|sliders?)(?!\w)", flags=re.IGNORECASE)
_GOLF_WORDS = frozenset("golf golfing golfer golfers golfer's spikeless".split())
_WORN_CATEGORIES = frozenset({"clothing_apparel_workwear", "footwear_shoes_sneakers_boots"})

_PET_WORDS = frozenset(
    normalize_understanding_text(word)
    for word in """
    pet pets dog dogs puppy puppies cat cats kitten kittens rabbit rabbits hamster
    hamsters guinea bird birds parrot parrots
    κατοικίδιο κατοικίδια σκύλος σκύλου σκύλους σκυλί σκυλιά σκυλιού κουτάβι κουτάβια
    γάτα γάτας γάτες γατάκι γατάκια κουνέλι κουνέλια χάμστερ
    """.split()
)
# The aisle words a category uses for pet products ("Animals & Pet Supplies", "Pets").
_PET_AISLE_WORDS = frozenset({"pet", "pets", "animal", "animals", "κατοικιδια"})
_CAMPING_WORDS = frozenset(
    normalize_understanding_text(word)
    for word in "camping camp campsite κάμπινγκ κατασκήνωση".split()
)

# Where a title stops naming the product and starts describing it: "Lenovo ThinkPad
# L13 13.3\" Laptop (21LB...) - Intel ..., 512GB SSD". Read past it and an English title
# names every spec as a product: the last product word of that title is "SSD". A "+"
# lists what comes in the box: "USB-C Headset +USB-C/A Adapter" is a headset. Between
# two digits it is a spec: "4+1 Burner Gas BBQ Grill". A square bracket opens a note as a
# round one does: MoreThisWay writes the size so, "Logo T-Shirt [Small] Black", whose lead
# read whole ended in "Small Black" and named its t-shirt only in passing (the daily task of
# 2026-12-17, the kinds' own lines still unread).
_TITLE_LEAD_RE = re.compile(r"[(\[,;:]|(?<!\d)\+|\+(?!\d)|\s[-–—|]\s")
# A bar between the parts of a title, and a spaced "+" in a feed's type: what follows
# it comes with the product ("... > Canon EOS R5 + EF-EOS R mount adapter").
_TITLE_BAR_RE = re.compile(r"\s\|\s")
_TYPE_WITH_RE = re.compile(r"\s\+\s")
# A shop's own type written as its shop software's paths of shelves, from the root, joined by
# "/", several paths joined by ".": GamingKit's and PCHUB.UK's "Default Category/Storage/Telecom
# &amp; Navigation/Mobile &amp; Accessories/Mobile Phones.PCHub Root/Storage/...".
_SHOP_PATH_ROOT_RE = re.compile(r"(?:^|\.)(Default Category|[A-Za-z0-9][A-Za-z0-9 ]* Root)/")
_SHELF_APOSTROPHE_PLURAL_RE = re.compile(r"(?<=[A-Za-z])'s\b")


@lru_cache(maxsize=65536)
def _shop_path_type(product_type: str) -> str:
    """A type written as a shop's own paths of shelves, read as its narrowest shelf; any other
    type as it is.

    The daily task of 2026-12-15 (the look of each kind's own lines read as no kind): GamingKit and
    PCHUB.UK type their products by their shop's own paths, "Default Category/Peripherals/
    Keyboards.PCHub Root/Peripherals/Keyboards", HTML codes left in ("Telecom &amp; Navigation").
    Read as one shelf, such a type named no kind PicWise knows, or listed one among unknown ones
    ("Mobile &amp; Accessories ... Mobile Phones"), and the type being the authority, the product
    was doubtful though Google's category and its title agreed: of the 284 products a card could
    show on Google's "Mobile Phones", 188; on "Hubs & Switches" 301 of 562. Read here as the
    shop's narrowest shelf of its deepest path that names a kind or says accessories, "Keyboards",
    "Mobile Phones", "Hospitality TVs", "Home Audio & Speakers" over its "Loudspeakers" (else its
    narrowest), the first of the deepest when several are as deep, "TV's" read as "TVs"; a path is
    a path only from a root of the shop software's, "Default Category" or "... Root", so
    "Laptops/Notebooks", two names on one shelf, stays as it is."""
    text = str(product_type or "")
    if "/" not in text:
        return text
    import html

    # "TV's", "PC's": a plural the shops write with an apostrophe.
    text = _SHELF_APOSTROPHE_PLURAL_RE.sub("s", html.unescape(text))
    starts = [match.start(1) for match in _SHOP_PATH_ROOT_RE.finditer(text)]
    if not starts or starts[0] != 0:
        return str(product_type or "")
    paths = [text[start:end].rstrip(". ") for start, end in zip(starts, starts[1:] + [len(text)])]
    deepest = max(paths, key=lambda path: len([part for part in path.split("/") if part.strip()]))
    segments = [part.strip() for part in deepest.split("/") if part.strip()]
    if len(segments) < 2:
        return str(product_type or "")
    # The narrowest shelf that names a kind, or says accessories, from the narrowest up: a brand's,
    # a condition's or a series' shelf under "Televisions" ("Loudspeakers" under "Home Audio &
    # Speakers", "PCs & Workstations" under "Desktop PCs") says nothing of the product.
    for segment in reversed(segments[1:]):
        if _concepts_in_text(segment) or _head_of_text(
            segment, accessory_words=_CLASSIFICATION_ACCESSORY_WORDS
        ) is not None:
            return segment
    return segments[-1]


_DEPARTMENTS_OF_TOOLS = frozenset({"hand tools", "power tools", "garden tools"})
_UNINFORMATIVE_TYPES = frozenset(
    {
        # A tool shop's departments and a sports shop's: My Tool Shed types its tape measures "Hand Tools" and Workout For
        # Less its rackets "Tennis", so all 56 of the one and 12 of the other were doubtful (27 December 2026).
        *_DEPARTMENTS_OF_TOOLS, "tennis", "squash", "badminton", "other sports",
        # A shop of games' own shelf of lamps, clocks and boards (ShopTo.Net).
        "merchandise", "novelty gifts",
        "", "not categorized", "uncategorized", "other", "others", "general", "misc",
        "miscellaneous", "n/a", "na", "none", "default", "product", "products", "all",
    }
)


# Department words: a type made only of these ("Home", "Home & Garden") says where a
# product is sold, not what it is, and the title is heard.
# Who a product is for ("Men's", "Womens", "Girls'") and a shop's department of clothes ("Tops",
# "Bottoms") say no kind either: MoreThisWay types its t-shirts "Men's Tops", so a "WWE ... Logo
# T-Shirt" on Google's "Shirts & Tops" was doubtful, the type the authority and naming none (the
# daily task of 2026-12-16, the lines still unread by the day's code). "Clothes" is "clothing"'s
# other word for that department: MoreThisWay types others "Boys' Clothes", so a "WWE William Regal
# ... Youth T-Shirt" on the same shelf was still doubtful (the daily task of 2026-12-22, the lines
# the deployed package still leaves unread).
_DEPARTMENT_WORDS = frozenset(
    """
    home house household garden kitchen electronics electronic computers computer
    furniture toys sports sport outdoor outdoors office clothing clothes fashion beauty health
    baby kids pets automotive car tools diy gifts gift sale clearance new accessories
    living
    men mens women womens ladies lady boys boy girls girl unisex children childrens kid
    tops bottoms
    """.split()
)


def _is_a_shop_of_jewellery(product_type: str) -> bool:
    """A whole type that says only that its shop sells jewellery, and for whom: Stattics types all it
    sells "Men's Jewellery", so its 78 rings on Google's "Rings" were doubtful, and "mens rings" found
    one (2026-12-26). Inside a longer type or a shelf ("Jewellery & Watches") the word still says that
    other things than watches are there."""
    words = normalize_understanding_text(product_type).split()
    return bool(words) and words[-1] in {"jewellery", "jewelry"} and all(_is_department_word(word) for word in words[:-1])


def _is_department_word(word: str) -> bool:
    """Is a type's word one of `_DEPARTMENT_WORDS`, its possessive read as the word ("Men's")?"""
    return word in _DEPARTMENT_WORDS or word.removesuffix("'s").rstrip("'") in _DEPARTMENT_WORDS
# A type is a kind label -- the merchant saying what the product is -- when it ends in
# a plural ("Temperature & Humidity Sensors", "Servers") or in a noun used for a whole
# kind ("Networking Software", "Photo Paper"). A device name ("iPhone XR") is a
# compatibility label instead, and the title still says what the product is. "Equipment"
# and "Lighting" name a department, not a kind (the daily task of 2026-12-15: Workout For Less
# and Sport and Leisure UK type every product "Fitness Equipment", so their dumbbells, filed
# under Google's "Free Weights" and titled "... Dumbbells 2kg", were doubtful, 173 of the 193
# products a card could show on that line; Simply LED and Dream Interiors type every light
# "Lighting", so their "... Flush Ceiling Light 12W" and "... Small Wall Light" were doubtful,
# most of the 1,779 of 2,649 on Google's "Ceiling Light Fixtures" and 782 of 981 on its "Wall
# Light Fixtures").
_KIND_LABEL_WORDS = frozenset(
    """
    software hardware clothing paper furniture storage bedding
    luggage jewellery jewelry footwear stationery packaging seating cookware tableware
    glassware apparel workwear sportswear nightwear underwear media film
    """.split()
)


def _type_is_informative(product_type: str) -> bool:
    words = normalize_understanding_text(product_type).split()
    if " ".join(str(product_type or "").lower().split()) in _UNINFORMATIVE_TYPES or not words:
        return False
    if all(_is_department_word(word) or word == "and" for word in words):
        return False
    last = words[-1]
    return last in _KIND_LABEL_WORDS or (len(last) > 3 and last.endswith("s") and not last.endswith("ss"))


_WITH_ABBREVIATION_RE = re.compile(r"(?<![\w/])[wW]/")


def _title_lead(title: str) -> str:
    # "laptop dock/port replicator", "desk tray/organizer": a slash in a title joins
    # two names of the same thing, so it is read as a space -- except in "w/", which
    # is "with".
    text = _WITH_ABBREVIATION_RE.sub(" with ", str(title or ""))
    return _TITLE_LEAD_RE.split(text, maxsplit=1)[0].replace("/", " ")


# Words that, right after the classified kind in a title, name a different product:
# "Toner Collection Unit", "Standing Desk Converter", "Tablet Cling", "Monitor Arm".
# A model name after the kind ("iPad Air", "Galaxy A17") is not one of them, which is
# why this is a list and not every unreadable word.
_OTHER_PRODUCT_TAIL_WORDS = frozenset(
    """
    collection converter converters cling arm arms riser risers extension extensions
    extender extenders lock locks bracket brackets hub hubs splitter splitters skin
    skins decal decals sticker stickers tray trays organiser organisers organizer
    organizers drawer drawers shield shields cushion cushions protector protectors
    case cases casing sleeve sleeves folio charger chargers cable cables
    battery batteries controller controllers lamp lamps hoop hoops net nets aid aids
    rail rails companion companions guard guards
    """.split()
)


@lru_cache(maxsize=1024)
def _own_name_words(concept_id: str) -> frozenset[str]:
    concept = get_product_concepts_by_id().get(concept_id)
    if concept is None:
        return frozenset()
    names = concept.english + concept.greek + concept.weak
    return frozenset(word for name in names for word in normalize_understanding_text(name).split())


def _siblings(left: str, right: str) -> bool:
    """Two kinds of one broader kind: a laptop bag and a backpack are both bags."""
    return bool(set(broader_concepts(left)[1:]) & set(broader_concepts(right)[1:]))


@lru_cache(maxsize=4096)
def _named_as_kind_of(narrow: str, wide: str) -> bool:
    """Is one kind named as a kind of the other: a "play tent" is a tent by its name, a
    "game table" a table, an "IP phone" a phone. A title calling a play tent "Tent"
    agrees with its "Play Tents" shelf; it does not contradict it."""
    by_id = get_product_concepts_by_id()
    narrow_concept, wide_concept = by_id.get(narrow), by_id.get(wide)
    if narrow_concept is None or wide_concept is None:
        return False
    # By its main name only: a "fridge freezer" is also sold as a fridge, and a "Mini
    # Freezer" on the fridges shelf is still a freezer.
    name = normalize_understanding_text(narrow_concept.primary_english)
    return any(
        name.endswith(" " + normalize_understanding_text(wide_name))
        for wide_name in wide_concept.english
        if wide_name
    )


def _same_department(left: str, right: str) -> bool:
    by_id = get_product_concepts_by_id()
    a, b = by_id.get(left), by_id.get(right)
    return a is not None and b is not None and a.mega_category_id == b.mega_category_id


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


# Words too general to say that a feed type and a product name mean the same thing.
_GENERIC_TYPE_WORDS = frozenset(
    """
    computer computers pc pcs electronic electronics accessory accessories home office
    digital smart portable wireless usb system systems device devices equipment unit
    units product products item items supply supplies other
    """.split()
)


def _type_supports_concept(product_type: str, concept_id: str) -> bool:
    """Does an unrecognised feed type share a real word with the kind's own names?

    "USB Flash Drives" supports a title saying "USB flash drive"; "Temperature &
    Humidity Sensors" does not support a title saying "Monitor".
    """
    type_words = {
        _singular(word)
        for word in normalize_understanding_text(product_type).split()
        if word not in _GENERIC_TYPE_WORDS
    }
    if not type_words:
        return False
    concept = get_product_concepts_by_id().get(concept_id)
    if concept is None:
        return False
    name_words = {
        _singular(word)
        for name in concept.english
        for word in normalize_understanding_text(name).split()
        if word not in _GENERIC_TYPE_WORDS
    }
    # An accessory word in common says nothing: "Equipment Cases" and a title saying
    # "Protector Case" are not phone cases.
    accessory = {_singular(word) for word in _CLASSIFICATION_ACCESSORY_WORDS}
    return bool((type_words & name_words) - accessory)


def _type_ends_in_another_products_word(product_type: str, concept_id: str) -> bool:
    """Does the type's own noun name an accessory the kind is not? "Storage Drive
    Enclosures" holds enclosures, whatever SSD their titles name first."""
    words = normalize_understanding_text(product_type).split()
    if not words or words[-1] not in _CLASSIFICATION_ACCESSORY_WORDS:
        return False
    return _singular(words[-1]) not in {_singular(word) for word in _own_name_words(concept_id)}


def _kinds_a_shelf_keeps_apart(bases: list[str], category: str) -> list[str]:
    """A shelf of the product's own category may name a kind that its name makes a kind of
    the one its type or first shelf gave, but which the lexicon keeps apart from it: then
    that shelf says what the product is. "Tyres" filed under "Motor Vehicle Tires >
    Motorcycle Tires" is a motorcycle tyre, which "tyres" (car tyres in this lexicon) does
    not hold; "Tablets" under "Dishwasher Tablets" are dishwasher tablets, "Tents" under
    "Play Tents" play tents. The first shelf naming a product decides a breadcrumb
    (`_breadcrumb_heads`), so without this a narrower shelf's word was never heard (the
    daily task of 2026-12-14: 761 motorcycle tyres read as "tyres", 8 of the first 12 cards
    of "car tyres"). Only one such kind, named whole at a shelf's end; else unchanged."""
    named: set[str] = set()
    for kind in _shelf_tail_kinds(str(category or "")):
        if kind not in bases:
            if any(_named_as_kind_of(kind, base) and not _related(kind, base) for base in bases):
                named.add(kind)
    if len(named) != 1:
        return bases
    apart = next(iter(named))
    kept: list[str] = []
    for base in bases:
        chosen = apart if _named_as_kind_of(apart, base) and not _related(apart, base) else base
        if chosen not in kept:
            kept.append(chosen)
    return kept


@lru_cache(maxsize=65536)
def _shelf_tail_kinds(category: str) -> tuple[str, ...]:
    """The kinds the shelves of a category name whole at their ends, each once, in order: read once
    for each category the night meets (categories repeat across a feed's rows)."""
    kinds: list[str] = []
    for crumb in category.split(CATEGORY_FIELD_SEPARATOR.strip()):
        for segment in _BREADCRUMB_SPLIT_RE.split(crumb):
            if not segment.strip():
                continue
            kind = _tail_concept(segment)
            if kind is not None and kind not in kinds:
                kinds.append(kind)
    return tuple(kinds)


def _tail_concept(text: str) -> str | None:
    """The kind a classification's last words name exactly, if any: "Mobile Phone
    Cases" ends in "phone cases", a phone case, where reading from its first words
    finds a mobile phone."""
    return _tail_concept_and_size(text)[0]


def _tail_concept_and_size(text: str) -> tuple[str | None, int]:
    tokens = tuple(normalize_understanding_text(text).split())
    if any(token in _PURPOSE_WORDS for token in tokens):
        # "Accessories for Laptops", "Spare Parts for Washing Machines": what follows
        # the purpose word is what the product is for.
        return None, 0
    for size in (3, 2, 1):
        if len(tokens) < size:
            continue
        tail = tokens[-size:]
        spans = [
            span
            for span in _find_spans(tail, [_exact_candidates(token) for token in tail])
            if not span.weak and span.start == 0 and span.end == size
        ]
        if len({span.concept_id for span in spans}) == 1:
            return spans[0].concept_id, size
    return None, 0


# Kinds that are aisles as much as kinds: a toy can be a balance bike or a kids' scooter,
# garden furniture a rattan sofa set or a bistro table. A shelf of one of these holds
# products another department also sells, and the shelf decides.
_AISLE_KINDS = frozenset({"toy", "garden_furniture"})


def _title_lead_verdict(
    title: str, bases: list[str], *, trust_title: bool = False, category: str = ""
) -> str | None:
    """Does the title's own lead contradict the kind the feed classified it as?

    None when it agrees or says nothing; ACCESSORY_MARKER when the lead reads as an
    accessory, or ends in an accessory noun without naming the classified kind ("Tab
    11\" Folio Case" filed under tablets); UNCERTAIN_MARKER when it names another kind
    of the same department, or names the classified kind only to say what it is for
    ("Toner Collection Unit" filed under toner cartridges). With `trust_title` -- the
    kind came from a category shelf, where misfiling happens ("3 Seater Sofa" on the
    chairs shelf) -- a same-department kind named by the title is returned instead, and
    is the product's kind, and a kind of another department makes it doubtful unless
    the shelf is an aisle (`_AISLE_KINDS`). A product type is precise and its titles
    name the device they fit ("... Car Charger Smartphone"), so a type is never
    overruled that way.
    """
    lead = _title_lead(title)
    # Only what the title names before "with" or "for" can contradict the feed: "Rattan
    # Bistro Set ... with Wicker Chairs" is a garden set, "... with Headset" a headset.
    lead_tokens = normalize_understanding_text(lead).split()
    cut = next((i for i, token in enumerate(lead_tokens) if token in _PURPOSE_WORDS), len(lead_tokens))
    lead = " ".join(lead_tokens[:cut])
    spans = _concepts_in_text(lead)
    names_a_base = any(
        span.concept_id in bases or any(_related(span.concept_id, base) for base in bases)
        for span in spans
    )
    if not names_a_base and _lead_ends_in_accessory(title, bases):
        return ACCESSORY_MARKER
    if not spans:
        # The lead names no kind PicWise knows. Its own noun may still name a narrower kind
        # of the classified one in the other number: a "Kids Trainer" on a shoes shelf is a
        # trainer (`_narrower_kind_the_lead_names`). A shelf's kind holds unless the lead
        # ends in another product's noun: a lens or a pair of propellers on a camera
        # shelf. A product type keeps its authority, as below.
        narrower = _narrower_kind_the_lead_names(title, bases)
        if narrower is not None:
            return narrower
        if (
            trust_title
            and not all(base in _AISLE_KINDS for base in bases)
            and _lead_names_another_product(title, bases, category)
        ):
            return UNCERTAIN_MARKER
        return None
    # The first product a title names is the product; English titles go on to list
    # parts and specs ("... Laptop Intel Celeron 64GB SSD").
    head = _head_of_text(lead, first_phrase=True)
    if head is ACCESSORY_MARKER:
        return ACCESSORY_MARKER
    if head is None:
        return None

    def is_base(concept_id: str) -> bool:
        return any(
            concept_id == base
            or _related(concept_id, base)
            or _siblings(concept_id, base)
            or _named_as_kind_of(base, concept_id)
            # A "Mobile Phones" type with a title saying "Smartphone": the title says
            # which phone it is, it does not contradict the type.
            or {concept_id, base} == _PHONE_KINDS
            for base in bases
        )

    # On a category shelf, a kind named inside the head's own phrase only describes it:
    # "Kids Desk Chairs" on the kids' desks shelf are chairs. A product type is read
    # the other way, because its titles put the type first and a feature after it
    # ("keyboard Mouse included").
    phrase = [spans[0]]
    for span in spans[1:]:
        if span.start != phrase[-1].end:
            break
        phrase.append(span)
    modifiers = phrase[:-1] if trust_title else []
    named_elsewhere = any(span.concept_id in bases for span in spans if span not in modifiers)
    if not is_base(head) and not named_elsewhere:
        # The lead's own noun, past the other kind's name, may name a narrower kind of the
        # classified one in the other number: that other name only describes it. A "White Rissmo
        # Low Basketball Trainer - 6" on a shoes shelf is a trainer, a "Wax Yellow Vernazza Football
        # Collar Tee - M" on the shirts' shelf a t-shirt (the daily task of 2026-12-16: the lines
        # still unread by the day's code; a basketball's or a football's name had made them doubtful).
        narrower = _narrower_kind_the_lead_names(title, bases, spans)
        if narrower is not None:
            return narrower
        # Another kind from the same department is a misfiled product: a sofa on the
        # chairs shelf. Another department is context, not a contradiction: a kids'
        # scooter on the toy shelf is a toy, a rattan sofa set is garden furniture.
        if any(_same_department(head, base) for base in bases):
            if trust_title:
                # The other kind's name may only describe the noun the lead ends with:
                # a "Dressing Table Stool" on the stools shelf is a stool, the shelf's
                # own product; on a shelf that does not name stools it is doubtful.
                noun = _noun_after_kind(title, [span for span in spans if span.concept_id == head])
                if noun is not None and _is_product_noun_of_another_kind(*noun, [head]):
                    shelf_holds_it = not _is_product_noun_of_another_kind(*noun, [head], category)
                    return None if shelf_holds_it else UNCERTAIN_MARKER
            return head if trust_title else UNCERTAIN_MARKER
        if trust_title and not all(base in _AISLE_KINDS for base in bases):
            # A shelf of one kind holding a product of another department is a shop's
            # misfiling, not context: a car booster seat on the "Changing Tables" shelf
            # is not a table, and PicWise cannot tell which of the two is wrong.
            return UNCERTAIN_MARKER
        return None
    tokens = tuple(normalize_understanding_text(lead).split())
    for span in spans:
        if is_base(span.concept_id) and span.end < len(tokens):
            following = tokens[span.end]
            # "Chandelier Lamp" names the same kind twice.
            if following in _OTHER_PRODUCT_TAIL_WORDS and following not in _own_name_words(span.concept_id):
                return UNCERTAIN_MARKER
            # The kind's name followed by the noun the lead ends with names that other
            # product: "Dressing Table Stool" is a stool.
            if span.concept_id not in _AISLE_KINDS and _kind_named_before_another_product(
                title, span, category
            ):
                return UNCERTAIN_MARKER
    return None


def _broader_named_after(head: _Span, spans: list[_Span], cut: int) -> bool:
    """Does a lead name, after its head and before its purpose words, a kind broader than the
    head (never the head's own kind): "Polo Tennis Shirt" names the shirt a polo shirt is."""
    broader = set(broader_concepts(head.concept_id)[1:])
    return any(span.start >= head.end and span.start < cut and span.concept_id in broader for span in spans)


@lru_cache(maxsize=1)
def _narrower_names_in_the_singular() -> dict[str, tuple[tuple[tuple[str, ...], str], ...]]:
    """Per kind, the English names of the kinds narrower than it (its own weak forms left out),
    each as its words in the singular, with the narrower kind, the longest first: under "shoes",
    ("trainer",) for trainers, ("running", "trainer") for running shoes, ("boot",) for boots."""
    found: dict[str, list[tuple[tuple[str, ...], str]]] = {}
    for concept in get_product_concepts():
        weak = set(concept.weak)
        names = [name for name in concept.english if name and name not in weak]
        for wide in broader_concepts(concept.concept_id)[1:]:
            for name in names:
                words = tuple(_singular(word) for word in normalize_understanding_text(name).split())
                if words:
                    found.setdefault(wide, []).append((words, concept.concept_id))
    return {
        wide: tuple(sorted(set(named), key=lambda item: (-len(item[0]), item[0], item[1])))
        for wide, named in found.items()
    }


def _narrower_kind_the_lead_names(title: str, bases: list[str], spans: list[_Span] | tuple = ()) -> str | None:
    """The narrower kind of a classified kind that a title's lead names by its own noun in the
    other number, when the lexicon lists that name in one number only: the shoes shelf holds a
    "Mb Kids Trainer - 4" and a "White Superbubble Fila Trainer - 3", and the lexicon knows
    "trainers". The daily task of 2026-12-16 (the look of each kind's own lines read as no kind,
    Google's "Shoes" line: 948 of 6,324 doubtful, "trainer" among their titles' commonest words):
    read as a noun of no known kind, so of another product, such a trainer was doubtful, and a
    search for "trainers" never showed it. Only under a kind already classified, so a "Golf
    Swing Trainer" in the golf aisle stays as it was: the singular "trainer" names no kind of
    itself. Its noun's words must end in the name's words, the longest name deciding; two
    narrower kinds named alike say nothing (None), as does a lead with no noun of its own, or
    one whose noun a name of the lexicon (`spans`, read in the same lead) already covers."""
    tokens = _lead_noun_tokens(title)
    if not tokens:
        return None
    index = _lead_noun_index(tokens, len(tokens))
    if index < 0 or any(span.start <= index < span.end for span in spans):
        return None
    singular = tuple(_singular(token) for token in tokens[: index + 1])
    best_size, best_kinds = 0, set()
    names = _narrower_names_in_the_singular()
    for base in bases:
        for words, kind in names.get(base, ()):
            size = len(words)
            if size < best_size:
                break
            if size <= len(singular) and singular[-size:] == words:
                if size > best_size:
                    best_size, best_kinds = size, {kind}
                else:
                    best_kinds.add(kind)
    if len(best_kinds) != 1:
        return None
    return next(iter(best_kinds))


def _names_another_product_after(tokens: tuple[str, ...], end: int) -> bool:
    """Do the words right after a product name name another product?

    "Sofa Arm Tray", "Basketball Hoop": one plain word may stand between. A spec stops
    the reading -- "Smartphone 5000mAh Battery" lists the phone's battery. Only for a
    title nothing else classifies: a classified title is read word by word, because
    its second word is often the shelf ("computer cooling system Computer case Fan").
    """
    for index in (end, end + 1):
        if index >= len(tokens) or any(ch.isdigit() for ch in tokens[index]):
            return False
        if tokens[index] in _OTHER_PRODUCT_TAIL_WORDS:
            return True
    return False


def _title_fallback_head(title: str, category: str) -> str | None:
    """The kind a title names when neither its type nor its category names one
    (`_title_named_head`), unless the category is an aisle of Google's whose shelves name
    no kind of that department: "Chocolate Mice" under "Food, Beverages & Tobacco" are no
    mice, a "Circular Barbell" under "Clothing & Accessories > Jewellery & Watches" is a
    piercing, and the "Colleen Hoover" of a book under "Media > Books" no vacuum cleaner
    (owner, 2026-10-25: «προχώρα στο επόμενο λάθος»). Such a kind is doubtful: the product
    is still found by its words, never by its kind. A category that is no aisle of
    Google's leaves the title to decide, as before.
    """
    head = _title_named_head(title, category)
    if head not in (None, ACCESSORY_MARKER, UNCERTAIN_MARKER) and not _aisle_may_hold(category, head):
        return UNCERTAIN_MARKER
    return head


# A spaced "in" between words, not between figures ("2 in 1", "55 in") and not joined to its word
# ("Built-in", "In-Ear", "Plug-in"): what follows it describes the product before it, its finish,
# colour or fabric. The daily task of 2026-12-16: Simply LED's and Dream Interiors' lights are titled
# "Zink Muto Outdoor Wall Light in Anthracite", "Zink Antar Downlight in Textured Black ...", and read
# strictly, a lead whose kind stood before "in Anthracite" named it only in passing: doubtful.
_IN_DESCRIPTION_RE = re.compile(r"(?<=[^\W\d_])\s+in\s+(?=[^\W\d_])", flags=re.IGNORECASE)


def _next_lead(title: str) -> str:
    """The lead of what follows a title's own lead (`_title_lead`) and its mark: "You Drink Funny
    Christmas T-Shirt" of "You Miss, You Drink Funny Christmas T-Shirt - Charcoal / 3XL"; "" when
    nothing follows."""
    text = str(title or "")
    rest = text[len(_title_lead(text)):].lstrip(" ,;:|+([-\u2013\u2014")
    return _title_lead(rest) if rest.strip() else ""


def _lead_before_in(lead: str) -> str:
    """A title's lead up to a spaced "in" (`_IN_DESCRIPTION_RE`), unless a name of the lexicon holds
    that "in" ("Bed in a Bag" is bedding), or what comes before it does not end in a name of the
    lexicon: "in" describes a product the lead has named ("... Wall Light in Anthracite"); a slogan's
    "in" is no boundary ("Balls Deep in Christmas Spirit Funny Christmas Jumper", "I'm In My Element
    ... T-Shirt": the self-review of 2026-12-16 found 27 such t-shirts and jumpers made doubtful)."""
    parts = _IN_DESCRIPTION_RE.split(str(lead or ""), maxsplit=1)
    if len(parts) < 2:
        return str(lead or "")
    tokens = normalize_understanding_text(lead).split()
    if any("in" in tokens[span.start:span.end] for span in _concepts_in_text(lead)):
        return str(lead or "")
    before = parts[0]
    size = len(normalize_understanding_text(before).split())
    if not any(span.end == size for span in _concepts_in_text(before)):
        return str(lead or "")
    return before


def _lead_tail_kind(lead: str, category: str, first: str | None) -> str | None:
    """The kind a lead's own last noun names when another kind named before it only describes it,
    on a shelf whose aisle may hold that kind: a "Wax Yellow Vernazza Football Collar Tee" on
    "Shirts & Tops" is a t-shirt, a "Champion Polo Neck Bookstore Spellout Logo Sweatshirt" a
    sweatshirt (the daily task of 2026-12-16: the first kind named, a football or a polo neck, made
    them doubtful). None without a shelf, when the last noun names the first kind again, or when a
    count or a size stands right before it ("... Laptop Intel Celeron 64GB SSD" lists its parts)."""
    if not str(category or "").strip():
        return None
    tail = _head_of_text(lead, strict_tail=True)
    if tail is None or tail is ACCESSORY_MARKER or tail == first:
        return None
    spans = [span for span in _concepts_in_text(lead) if span.concept_id == tail]
    if not spans:
        return None
    tokens = normalize_understanding_text(lead).split()
    if "free" in tokens[: spans[-1].start] and any(span.end == tokens.index("free") for span in _concepts_in_text(lead)):
        # "... Motorised Treadmill Free Fitness Watch & Water Bottle": what comes with it.
        return None
    before = tokens[spans[-1].start - 1] if spans[-1].start > 0 else ""
    if before and (any(ch.isdigit() for ch in before) or _MEASUREMENT_RE.match(before)):
        return None
    return tail if _aisle_may_hold(category, tail) else None


def _title_named_head(title: str, category: str) -> str | None:
    """The kind a title names when neither its type nor its category names one.

    The lead is read first, and read strictly: a lead that names a kind only to
    describe something else -- "Wall-Mounted Coat Rack: 4 Hooks, Rail & Shelf", "Sofa
    Arm Tray" -- makes the kind doubtful, and the rest of the title is not searched for
    a better one. A lead that names nothing lets the rest of the title speak ("Brand
    X200, Wireless Gaming Mouse"), unless the category names a kind PicWise does not
    know and shares no word with it: "Garden Sheds" and "..., Waterproof Bike Tent".

    A title that names a kind only after a "with" names something that comes with the
    product, unless the shop's own shelf names that kind too: "2.00 Ct Lab Grown 3 Stone
    With Side Halo Diamond Engagement Ring Platinum" on the shelf "Rings" is a ring, its
    description running on past "With" (`_cut_past_with`; owner, 2026-10-28). The weak
    name "rings" gives a shelf no kind of its own, but agrees with the one the title
    names; with no shelf, or another one ("E-Book Readers" and "... with Case"), the
    title still names an accessory.
    """
    # What follows a spaced "in" describes the product, as what follows "with" comes with it: a
    # "Zink Muto Outdoor Wall Light in Anthracite" is a wall light (`_lead_before_in`).
    lead_tokens = normalize_understanding_text(_lead_before_in(_title_lead(title))).split()
    cut = next((i for i, token in enumerate(lead_tokens) if token in _PURPOSE_WORDS), len(lead_tokens))
    lead = " ".join(lead_tokens[:cut])
    if _concepts_in_text(lead):
        head = _head_of_text(lead, first_phrase=True, strict_tail=True)
        if head is ACCESSORY_MARKER:
            return ACCESSORY_MARKER
        if head is None:
            # Named in passing -- unless the title names the same kind plainly further
            # on: "Rattan Pendant Light Handwoven Rustic Farmhouse Ceiling Light" -- or the
            # lead's own last noun names a kind its shelf's aisle may hold (`_lead_tail_kind`).
            loose = _head_of_text(lead, first_phrase=True)
            if loose is None or loose is ACCESSORY_MARKER or _head_of_text(title, strict_tail=True) != loose:
                tail = _lead_tail_kind(lead, category, loose)
                if tail is None:
                    return UNCERTAIN_MARKER
                loose = tail
            head = loose
        if _lead_names_another_product_after(title, head):
            return UNCERTAIN_MARKER
        return head

    head = _head_of_text(title, strict_tail=True)
    if head is None:
        # A lead that names nothing may be a slogan before its comma: "You Miss, You Drink Funny
        # Christmas T-Shirt - Charcoal / 3XL" names its product in the next part's own lead, before
        # its sizes (the daily task of 2026-12-16: the slogan t-shirts on Google's "Shirts & Tops").
        head = _head_of_text(_next_lead(title), strict_tail=True)
    shelf = _narrowest_shelf(category)
    if head is ACCESSORY_MARKER:
        past = _head_of_text(title, strict_tail=True, past_with=True)
        if past not in (None, ACCESSORY_MARKER) and _type_supports_concept(shelf, past):
            return past
    if head is None or head is ACCESSORY_MARKER:
        return head
    if (
        shelf
        and _type_is_informative(shelf)
        and not _type_supports_concept(shelf, head)
        and not _shelf_lists_a_department_holding(shelf, head)
    ):
        return UNCERTAIN_MARKER
    return head


def _shelf_lists_a_department_holding(shelf: str, concept_id: str) -> bool:
    """Does a shelf list, besides a kind it names, a shop's department (`_DEPARTMENT_WORDS`) that holds
    this kind as the named kind's department does: Google's "Shirts & Tops" names shirts and "Tops", a
    shop's department of clothes, which holds its jumpers and sweatshirts too. The daily task of
    2026-12-22, the lines the deployed package still leaves unread: "I'm Not an Elf, I'm Just Short
    Funny Christmas Jumper - Red / 3XL" on that shelf was doubtful, its slogan's comma ending the lead
    and the shelf sharing no word with "jumper", while the same shop's jumpers with no comma were
    jumpers. "Garden Sheds" lists no department, so a "..., Waterproof Bike Tent" on it stays
    doubtful; nor does "Tops" hold shoes or a necklace, which are of other departments."""
    parts = [part for part in _SHELF_LIST_SPLIT_RE.split(str(shelf or "")) if part.strip()]
    if len(parts) < 2:
        return False
    departments = [
        part
        for part in parts
        if all(_is_department_word(word) for word in normalize_understanding_text(part).split())
    ]
    if not departments:
        return False
    named = [_head_of_text(part, strict_tail=True) for part in parts if part not in departments]
    return any(
        kind not in (None, ACCESSORY_MARKER) and _same_department(kind, concept_id) for kind in named
    )


# Google's British names for its aisles where they differ from the US file the code
# reads: the shops of the server's feed file their jewellery under "Clothing & Accessories
# > Jewellery & Watches" (owner, 2026-10-25), Google's US file under "Apparel &
# Accessories > Jewelry".
_BRITISH_AISLE_NAMES = {
    "clothing & accessories": "apparel & accessories",
    "jewellery & watches": "jewelry",
    "jewellery": "jewelry",
    "jewellery cleaning & care": "jewelry cleaning & care",
    "healthcare": "health care",
}


@lru_cache(maxsize=1)
def _known_english_words() -> frozenset[str]:
    """The English words a query never corrects into a product's word, each in both
    numbers: the words of Google's product taxonomy (`_TAXONOMY_PATH`) and of the
    taxonomy packs (`picwise_taxonomy.deep_packs`). Empty when neither can be read."""
    texts: list[str] = []
    try:
        texts.extend(
            line for line in _TAXONOMY_PATH.read_text(encoding="utf-8").splitlines() if not line.startswith("#")
        )
    except OSError:
        pass
    import importlib

    for name in (
        "home_living_appliances",
        "tech_electronics_office",
        "auto_moto_mobility",
        "tools_diy_garden_repair",
        "health_beauty_family_lifestyle",
        "fashion_footwear_jewelry_accessories",
    ):
        try:
            module = importlib.import_module(f"picwise_taxonomy.deep_packs.{name}")
            pack = getattr(module, f"get_{name}_pack")()
        except (ImportError, AttributeError):
            continue
        for record in pack.get("mega_categories", []):
            for field_name in ("departments", "subcategories", "product_families"):
                texts.extend(str(text) for text in record.get(field_name) or ())
    words: set[str] = set()
    for text in texts:
        for word in normalize_understanding_text(text).split():
            if len(word) >= 3 and word.isascii() and word.isalpha():
                words.add(word)
                other = english_word_in_other_number(word)
                if other:
                    words.add(other)
    return frozenset(words)


def is_known_english_word(token: str) -> bool:
    """Is this a word spelt right, which a query reads as it is and never corrects?

    Owner, 2026-11-07 (the debugging; «...κάθε φορά βρίσκουμε λάθη και κενά... Πρότεινε
    τον καλύτερο τρόπο»): a word spelt right was corrected into another product's word,
    "rubber" into router, "boxes" into boxers, "chains" into chairs, "iphone" (a word of
    "iphone cable") into "ip phone", a desk phone. One rule for every word: a word of the
    lexicon's names (in both numbers), of Google's product taxonomy or of the taxonomy
    packs is read as it is, and where it names nothing the search says so rather than
    guess; only a word none of them holds is corrected ("wahsing" to washing).
    """
    if not token or not token.isascii():
        return False
    return token in _lexicon().english_spellings or token in _known_english_words()


def kinds_named_by_word(word: str) -> frozenset[str]:
    """The kinds whose English names hold this word: "coffee" is a word of coffee
    machines' names, so a "coffee grinder" may be no angle grinder."""
    return _lexicon().english_word_concepts.get(normalize_understanding_text(word), frozenset())


def _in_the_singular(text: str) -> str:
    return " ".join(_singular(word) for word in str(text or "").lower().split())


@lru_cache(maxsize=1)
def _aisle_departments() -> dict[str, frozenset[str]]:
    """Per aisle of Google's taxonomy, its top ("media") and its first two levels
    ("media > books"), the departments (`mega_category_id`) of the kinds its shelves name,
    each shelf read as it is and in the singular: the lexicon knows a "massager" but no
    "massagers", so "Electric Massagers" says nothing as it is. Empty when the taxonomy
    file is not there, and then no aisle is read."""
    try:
        lines = _TAXONOMY_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    by_id = get_product_concepts_by_id()
    departments: dict[str, set[str]] = {}
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        names = [" ".join(name.lower().split()) for name in line.split(">")]
        heads, _accessory = _category_heads(line.lower(), "")
        singular_heads, _accessory = _category_heads(" > ".join(_in_the_singular(name) for name in names), "")
        found = {by_id[head].mega_category_id for head in (*heads, *singular_heads) if head in by_id}
        for aisle in {names[0], " > ".join(names[:2])}:
            departments.setdefault(aisle, set()).update(found)
    return {aisle: frozenset(found) for aisle, found in departments.items()}


# Owner, 2026-11-03: «Στα tablets .. tablet... Βγάζει και χάπια ... αυτό πρέπει να
# συμβαίνει γενικά παντού». A search for a kind shows that kind, never another thing its
# word also names: on the live site "tablet" showed 11 toothpaste, mouthwash and
# supplement tablets among its first 12. Which departments of PicWise's (the lexicon's
# `mega_category_id`) each of Google's 21 aisles may hold, as a buyer would file them.
# Read from Google's shelves themselves, every aisle held computers: "Toners" (skin care),
# "Highlighters" (make-up), "Fertility Tests & Monitors" and "Practice Nets & Screens" read
# as printer toner, markers and monitors, and every "Cases" as phone cases. An aisle not
# listed holds every department.
_AISLE_HOLDS = {
    "animals & pet supplies": "BK FU BE",
    "apparel & accessories": "CL FO JW PH",
    "arts & entertainment": "AV BK FU",
    "baby & toddler": "BK FU HE KI HA",
    "cameras & optics": "AV CO PH",
    "electronics": "CO AV PH HA FU HE TY",
    "food, beverages & tobacco": "",
    "furniture": "FU BK GA",
    "hardware": "PT HT GA HA FU HE",
    "health & beauty": "HE BE FO",
    "home & garden": "KI FU HA GA HE HT BE AV",
    "luggage & bags": "JW CO BK",
    "mature": "",
    "media": "",
    "office supplies": "CO FU",
    "religious & ceremonial": "",
    "software": "CO AV",
    # Camp furniture and camp kitchens are sold here too; clothing is not read off a
    # title here, as before: a "Sauna Suit" is no suit.
    "sporting goods": "BK MO PH FO JW HE GA FU KI",
    "toys & games": "BK AV",
    "vehicles & parts": "CP TY MO AV PH",
}
# Owner, 2026-11-05: «Πρώτα το 1», the main kind's few wrong results put right first. A
# narrower aisle of Google's can hold fewer departments than the aisle it is in, or other
# ones; written here by its path, the top aisle and the narrower shelf's name (the levels
# between say where it is). Measured on the server's catalogue against the first main-kind
# rule (run 41998750052, 577,686 products): 56 of Finediam's rings titled "... Band Dress"
# are no dresses and 8 "Ballet Shoe" charms no shoes, jewellery holding jewellery only;
# 2 T-shirts filed under riding clothing are T-shirts; "Plasterboard Hammer-In Fixings", a
# hammer tacker, jigsaw and multi-tool blade sets and a set of washers are not the tools or
# the appliance they name (one socket set filed under "Tool Accessories" goes with them).
# Left out, measured: Baby & Toddler holding bags would bring back 6 kids' backpacks and a
# sling bag, and 5 nappy wallets and 2 breast-milk storage bags with them; Google's
# water-sport clothing would take in wetsuits titled "Full Suit" as suits, for a swimsuit
# filed among them.
_SUB_AISLE_HOLDS = {
    ("apparel & accessories", "jewelry"): "JW",
    # "Jewelry Cleaning & Care > Jewelry Holders": jewellery boxes.
    ("health & beauty", "jewelry cleaning & care"): "JW",
    # Riding clothing, in Google's newer and older names, and its accessories: riding
    # gloves are gloves (owner, 2026-11-05: «Εντάξει, προχώρα με το βήμα 2»; read from
    # the shelf too since then).
    ("sporting goods", "outdoor recreation", "equestrian", "riding apparel & accessories"): "CL FO JW",
    ("sporting goods", "outdoor recreation", "equestrian", "riding clothing & accessories"): "CL FO JW",
    # What goes on or with a tool is not the tool.
    ("hardware", "tool accessories"): "",
    ("hardware", "hardware accessories", "hardware fasteners"): "",
    # A gift may be anything ("Legend Slate Coaster" of a shop of gifts): its title says what.
    ("arts & entertainment", "party & celebration", "gift giving"): " ".join(sorted(_DEPARTMENT_BY_CODE)),
    # A bag to give it in is no bag.
    ("arts & entertainment", "party & celebration", "gift giving", "gift wrapping"): "",
}
# A shop's own shelf in Google's British or older names.
_BRITISH_SHELF_NAMES = {"sweets & chocolate": "candy & chocolate", "jewellery": "jewelry"}


def _us_shelf_name(name: str) -> str:
    name = " ".join(str(name or "").lower().split())
    name = _BRITISH_AISLE_NAMES.get(name, _BRITISH_SHELF_NAMES.get(name, name))
    return " ".join(_BRITISH_SHELF_NAMES.get(word, word) for word in name.split())


@lru_cache(maxsize=1)
def _google_shelf_paths() -> tuple[dict[str, frozenset[tuple[str, ...]]], dict[str, frozenset[tuple[str, ...]]]]:
    """Per name of a shelf of Google's (as it is and in the singular), the paths it is
    found at; and per last word of a shelf's name, the paths of the shelves that end in
    it. Empty when the taxonomy file is not there."""
    try:
        lines = _TAXONOMY_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}, {}
    by_name: dict[str, set[tuple[str, ...]]] = {}
    by_word: dict[str, set[tuple[str, ...]]] = {}
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        names = tuple(" ".join(name.lower().split()) for name in line.split(">"))
        shelf = names[-1]
        for form in {shelf, _in_the_singular(shelf)}:
            by_name.setdefault(form, set()).add(names)
        words = _in_the_singular(shelf).split()
        if words:
            by_word.setdefault(words[-1], set()).add(names)
    return (
        {name: frozenset(paths) for name, paths in by_name.items()},
        {word: frozenset(paths) for word, paths in by_word.items()},
    )


def _shelf_paths(shelf: str) -> frozenset[tuple[str, ...]]:
    """The paths of Google's a shop's own shelf is at: those of Google's shelves of the
    same name ("Vitamins & Supplements", "Mouthwash", "Fish Food"), else, for a name of
    two words or more, of those whose name ends in the same word ("Sports Nutrition" as
    "Fitness & Nutrition"). A shelf of one word Google has no shelf of ("Gadgets",
    "Health") says nothing: as a last word it ends shelves of too many kinds. None when
    Google has no such shelf."""
    by_name, by_word = _google_shelf_paths()
    name = _us_shelf_name(shelf)
    if not name:
        return frozenset()
    found = by_name.get(name) or by_name.get(_in_the_singular(name))
    if found:
        return found
    words = _in_the_singular(name).split()
    return by_word.get(words[-1], frozenset()) if len(words) > 1 else frozenset()


def _shelf_aisles(shelf: str) -> frozenset[str]:
    """The aisles of Google's a shop's own shelf is in (`_shelf_paths`)."""
    return frozenset(path[0] for path in _shelf_paths(shelf))


def _written_holds(path: tuple[str, ...]) -> str | None:
    """The departments the aisle at `path` may hold: those of the narrowest aisle written
    in `_SUB_AISLE_HOLDS` that the path is in (its top aisle the same, its shelf's name in
    the path), else of its top aisle (`_AISLE_HOLDS`); None when the top aisle is not
    written, which holds every department."""
    best: tuple[int, int] | None = None
    held = None
    for written, departments in _SUB_AISLE_HOLDS.items():
        if written[0] != path[0] or written[-1] not in path[1:]:
            continue
        depth = (path.index(written[-1], 1), len(written))
        if best is None or depth > best:
            best, held = depth, departments
    return held if best is not None else _AISLE_HOLDS.get(path[0])


def _aisle_may_hold(category: str, concept_id: str) -> bool:
    """May the aisle a product is filed in hold this kind (`_AISLE_HOLDS`, and a narrower
    aisle written in `_SUB_AISLE_HOLDS`): one of the kind's department, or of a broader
    kind's (a smartwatch is a watch too). The first category field that says which aisle
    decides: one that starts with an aisle of Google's ("Health & Beauty > ..."), or a
    shop's own shelf found among Google's shelves by its name ("Vitamins & Supplements",
    in Health & Beauty; owner, 2026-11-03). An aisle whose own name names the kind holds
    it ("Toys & Games", a toy), and so does a shelf. True when no field says which
    aisle."""
    by_id = get_product_concepts_by_id()
    if concept_id not in by_id:
        return True
    kinds = set(broader_concepts(concept_id))
    departments = {_MEGA_CODES.get(by_id[kind].mega_category_id, "") for kind in kinds if kind in by_id}
    aisles_of_google = set(_AISLE_HOLDS) | set(_aisle_departments())
    for crumb in str(category or "").split(CATEGORY_FIELD_SEPARATOR.strip()):
        names = [
            _us_shelf_name(name)
            for name in (" ".join(segment.lower().split()) for segment in _BREADCRUMB_SPLIT_RE.split(crumb))
            if name
        ]
        if not names:
            continue
        if names[0] in aisles_of_google:
            paths, named = {tuple(names)}, names[:2]
        else:
            paths, named = set(_shelf_paths(names[-1])), names[-1:]
            if not paths:
                continue
        if any(span.concept_id in kinds for name in named for span in _concepts_in_text(_in_the_singular(name))):
            return True
        held: set[str] = set()
        for path in paths:
            written = _written_holds(path)
            if written is None:
                return True
            held.update(written.split())
        return bool(departments & held)
    return True


def _narrowest_shelf(category: str) -> str:
    """The last shelf of the first category field that has one."""
    for crumb in str(category or "").split(CATEGORY_FIELD_SEPARATOR.strip()):
        segments = [segment for segment in _BREADCRUMB_SPLIT_RE.split(crumb) if segment.strip()]
        if segments:
            return segments[-1]
    return ""


def _narrowest_shelves(category: str) -> str:
    """The last shelf of every category field, joined."""
    shelves = []
    for crumb in str(category or "").split(CATEGORY_FIELD_SEPARATOR.strip()):
        segments = [segment for segment in _BREADCRUMB_SPLIT_RE.split(crumb) if segment.strip()]
        if segments:
            shelves.append(segments[-1])
    return " ".join(shelves)


# The noun an English title ends its lead with is what the product is: "Lenovo Tab 11\"
# Folio Case" is a case, "Safety Bed Rail" a rail, "Sandbox Cover" a cover, "Trampoline
# Anchor Kit" anchors. Measured on the third feed, where each of these was the cheapest
# product of a kind (tablet, bed, toy) that the feed's type or shelf had given it. Read
# only when the lead does not name the classified kind itself: "Apple Watch Series 11
# ... Aluminium Case" is a watch, and a lead that names the kind is read word by word.
# Left out: "tray" (a processor's packaging), "adapter" (a multiport adapter is sold as
# a dock) and "shield" (an "eco-shield" is a screen protector). "LOX Locking Earring
# Backs" hold an earring on and are none, though filed under "Earrings" (owner,
# 2026-10-27: 113 of Finediam's were priced far from its earrings); the singular
# "back" is said of a product ("Open Back", "Flat Back") and is left out too.
_LEAD_ACCESSORY_NOUNS = frozenset(
    """
    cover covers case cases casing casings folio folios sleeve sleeves protector
    protectors skin skins decal decals sticker stickers stand stands mount mounts holder
    holders bracket brackets strap straps rail rails cushion cushions organiser
    organisers organizer organizers anchor anchors refill refills replacement
    replacements spare spares filter filters nozzle nozzles brush brushes attachment
    attachments companion companions guard guards accessory accessories part parts
    cleaning repair maintenance pad pads backs backing backings
    """.split()
)
# Words that name a group of the noun before them: "Anchor Kit", "Cleaning Kit".
_GROUP_NOUNS = frozenset("kit kits bundle bundles".split())


# The nouns that name products: the last word of every shelf in Google's product
# taxonomy ("Camera Lenses", "Safes", "Stools", "Plates", "Knee Pads"). A title whose
# lead ends in one of them names that product. On the live feed of 2026-10-22 a shelf
# gave a kind to titles that named another product in words PicWise had no kind for:
# "Canon EF 50mm f/1.8 STM Lens" and "DJI Flip Propellers (Pair)" on camera shelves, a
# "Battery Charging Safe" on a chargers shelf, a keyboard "Plate" on the keyboards shelf
# (owner, 2026-10-22: work the rule that reads the kinds).
_TAXONOMY_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "taxonomy_sources" / "google" / "taxonomy.en-US.txt"
)
# Shelf words that say what a product is for, where it is sold or how it comes rather
# than what it is ("Speaker System", "Fireplace Suite", "Steam Cleaner Machine"), and
# words that end a title as a brand, a colour or a material more often than as a
# product ("Accent Chair Fabric", "Cushion in ... Cotton Linen"). A "Body" is the
# product itself, sold bare: "Canon EOS R6 Mark II Mirrorless Camera Body" is the camera
# without a lens; the word comes in only by Google's "Bath & Body" aisle (owner's file,
# 2026-10-23: 35 cameras were doubtful). A "Design" describes a product, as a style does: the
# word comes in only by Google's "Graphic Design & Illustration Software", and made a "... Ottoman
# Bed Grey Spacious Storage Bed Design" on the beds' shelf doubtful (the self-review of 2026-12-16).
# "Indoor", "Speed" and "Beauty" come in only where Google's shelves join two words before one
# noun or name a department ("Indoor & Outdoor Plants", "Speed & Agility Ladders", "Health &
# Beauty"), and made shoes named by their model doubtful on a shoes shelf: "Adidas Gazelle Indoor",
# "Hoka Mafate Speed 2", "Puma Slipstream Lo Beauty" (the daily task of 2026-12-17).
_NOT_PRODUCT_NOUNS = frozenset(
    """
    accessories accessory parts part supplies supply products product equipment gear
    care cleaning kits kit sets set items item goods clothing furniture hardware
    lighting food audio baby art games components devices device systems system
    machines machine units unit suites suite appliances appliance models model series
    range combos combo packages package extractors extractor materials essentials
    decor decorations paraphernalia manuals mixes feed hunting boxing hockey baseball
    body bodies design designs indoor speed beauty
    apple apples orange oranges cream creams charcoal sand stone stones slate copper
    bronze brass chrome ivory natural oak walnut walnuts pine rose roses mint olive
    olives lime limes peach peaches plum plums cherry cherries navy teal coral lilac
    lavender mustard taupe khaki burgundy champagne caramel
    fabric fabrics velvet linen linens cotton wood wooden metal steel glass plastic
    rattan wicker bamboo marble ceramic acrylic wool silk polyester vinyl foam mesh
    aluminium aluminum iron leather
    """.split()
)
# Product nouns the taxonomy has no shelf for, read off the live feed: a "Rocket Club
# Subscription" on the coffee machines shelf and a "Crakl Bonfire" on a heaters one
# (the build's list of 2026-10-23) are neither.
_EXTRA_PRODUCT_NOUNS = frozenset(
    "siren sirens keycap keycaps subscription subscriptions bonfire bonfires".split()
)
# Words that close a title's lead after its noun without being the product: a colour
# ("All White"), a pair, a pack. "Dishwasher Safe" is said of a product, not a safe.
_LEAD_CLOSING_WORDS = frozenset("all pair pairs".split())
_SAFE_FOR_WORDS = frozenset(
    "dishwasher microwave oven freezer fridge child food pet baby skin eco".split()
)
# A measurement or a count closes a lead without naming anything: "250V", "45x45cm",
# "4K", "2". A model code does name the product, by its maker's name for it: a lead that
# ends "My Sweet Piano 3108RF" or "Piggy Party 5108 V5" is a keyboard called that.
_MEASUREMENT_RE = re.compile(
    r"^\d+(?:[.,]\d+)?(?:x\d+(?:[.,]\d+)?)*"
    r"(?:mm|cm|m|km|in|inch|inches|ft|w|kw|v|a|ah|mah|wh|gb|tb|mb|l|ml|kg|g|lb|lbs|oz"
    r"|hz|khz|mhz|ghz|db|pcs|pc|p|k|th|st|nd|rd)?$"
)
# Words after which a title describes its product instead of naming it, besides the
# purpose words: "Cushion in Taupe Striped Cotton Linen".
_LEAD_DESCRIPTION_WORDS = frozenset({"in"})
# Joins that make a lead a list of names for one product: "Juice Maker & Citrus Squeezer".
_LEAD_LIST_RE = re.compile(r"&|\+|\band\b", flags=re.IGNORECASE)
_LEAD_PURPOSE_RE = re.compile(r"\s(?:with|for|without|incl\.?|including|in)\s", flags=re.IGNORECASE)
# A lead cut off at the first item of a list: "4-Piece Tea, Coffee, Sugar and Bread Bin
# Canister Set" goes on to the product after the list.
_LIST_AFTER_LEAD_RE = re.compile(r"^\s*,\s*[\w'’-]+(?:\s+[\w'’-]+)?\s*(?:,|&|\band\b)", flags=re.IGNORECASE)


def _noun_forms(word: str) -> frozenset[str]:
    forms = {word}
    if word.endswith("s") and not word.endswith("ss"):
        forms.add(word[:-1])
    if word.endswith("es"):
        forms.add(word[:-2])
    if len(word) > 4 and word.endswith("ies"):
        forms.add(word[:-3] + "y")
    return frozenset(forms)


@lru_cache(maxsize=1)
def _product_nouns() -> frozenset[str]:
    """The taxonomy's product nouns; empty when the taxonomy file is not there, and then
    no title is read against them."""
    try:
        lines = _TAXONOMY_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return frozenset()
    nouns: set[str] = set()
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        for item in re.split(r"\s*(?:&|,|\band\b)\s*", line.split(">")[-1]):
            words = normalize_understanding_text(item).split()
            if words and len(words[-1]) > 2 and words[-1].isalpha():
                nouns.update(_noun_forms(words[-1]))
    nouns.update(_EXTRA_PRODUCT_NOUNS)
    return frozenset(nouns - _NOT_PRODUCT_NOUN_FORMS)


_NOT_PRODUCT_NOUN_FORMS = frozenset(form for word in _NOT_PRODUCT_NOUNS for form in _noun_forms(word))


def _is_product_noun_of_another_kind(
    tokens: tuple[str, ...], index: int, kinds: list[str], category: str = ""
) -> bool:
    """Is the word at `index` a product noun that is none of these kinds' own words, and
    that the product's own category shelves do not name either?"""
    word = tokens[index]
    if word not in _product_nouns() or _is_descriptor_word(word):
        return False
    if word in {"level", "grade", "stage"} and tokens[index + 1 : index + 2] and tokens[index + 1].isdigit():
        # "Power Tube Level 1": which of them it is, no spirit level.
        return False
    if index > 0 and _MEASUREMENT_RE.match(tokens[index - 1]):
        # "7-Fin", "4-Seater", "2 Slice": a count of the noun is a spec of the product.
        return False
    forms = _noun_forms(word)
    own = {form for kind in kinds for name in _own_name_words(kind) for form in _noun_forms(name)}
    if forms & own:
        return False
    # The shelf names it too ("Sunloungers" for a "Sun Lounger", "Espresso Pots" for an
    # "Espresso Pot"): the shelf holds it. Only the narrowest shelf of each path: the
    # aisles above it say where a product is sold, and "Home & Garden" holds no "Family
    # Garden Set" on a heaters shelf (the build's list of 2026-10-23).
    shelf_forms = {
        shelf_form
        for shelf_word in normalize_understanding_text(_narrowest_shelves(category)).split()
        for shelf_form in _noun_forms(shelf_word)
    }
    return not any(shelf_form.endswith(form) for shelf_form in shelf_forms for form in forms)


def _lead_noun_index(tokens: tuple[str, ...], end: int) -> int:
    """Where the lead's own noun stands: the last word before `end` that is not a
    descriptor ("Grey", "250V", "Pair"), a material or a group noun ("Kit"); -1 when
    there is none, or when the lead ends in a model code instead ("3108RF")."""
    index = end - 1
    while index >= 0:
        token = tokens[index]
        if any(ch.isdigit() for ch in token) and not _MEASUREMENT_RE.match(token):
            return -1
        if token.isdigit() and len(token) > 2:
            return -1
        if token in {"safe", "proof"} and index > 0 and tokens[index - 1] in _SAFE_FOR_WORDS:
            # "Dishwasher Safe" is said of the product before it.
            index -= 2
            continue
        if not (
            token in _GROUP_NOUNS
            or token in _LEAD_CLOSING_WORDS
            or token in _NOT_PRODUCT_NOUN_FORMS
            or _is_descriptor_word(token)
        ):
            return index
        index -= 1
    return -1


def _lead_noun_tokens(title: str) -> tuple[str, ...] | None:
    """The lead's words up to where it starts describing its product, or None when the
    lead lists several names for it ("Juice Maker & Citrus Squeezer")."""
    lead = _title_lead(title)
    if _LEAD_LIST_RE.search(_LEAD_PURPOSE_RE.split(lead, maxsplit=1)[0]):
        return None
    if _LIST_AFTER_LEAD_RE.match(str(title or "")[len(lead):]):
        return None
    tokens = tuple(normalize_understanding_text(lead).split())
    cut = next(
        (i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS or token in _LEAD_DESCRIPTION_WORDS),
        len(tokens),
    )
    return tokens[:cut]


def _lead_names_another_product(title: str, kinds: list[str], category: str = "") -> bool:
    """Does a title's lead that names no known kind end in another product's noun?

    "MonsGeek M2 Plate - POM" on the keyboards shelf is a plate, "Pine Bench All White"
    on the tables shelf a bench. A lead that ends in a model name ("Dyson V15 Detect",
    "My Sweet Piano 3108RF"), a brand or a spec says nothing, and the shelf still
    decides -- unless the part after a bar names the product: "Batteryguard L-10 HE
    VDMA 24994 Certified | Lithium-Ion Battery Charging Safe" is a safe (owner's file,
    2026-10-23: 6 safes were phone chargers).
    """
    tokens = _lead_noun_tokens(title)
    if not tokens:
        return False
    index = _lead_noun_index(tokens, len(tokens))
    if index >= 0 and tokens[index] in _product_nouns():
        return _is_product_noun_of_another_kind(tokens, index, kinds, category)
    after_bar = _TITLE_BAR_RE.split(str(title or ""), maxsplit=1)[1:]
    return bool(after_bar) and _lead_names_another_product(after_bar[0], kinds, category)


def _type_names_kind_only_before_another_product(product_type: str, kind: str) -> bool:
    """Does every part of a type that names this kind name it only before another
    product's noun? Pro-Camera's "Lenses > Canon > Canon DSLR Lenses > Canon DSLR
    Standard Prime Lenses > ..." holds lenses, which "DSLR" describes; its "Cameras >
    Canon > Canon DSLR Cameras > ..." holds cameras."""
    described = False
    for segment in _BREADCRUMB_SPLIT_RE.split(str(product_type or "")):
        spans = _concepts_in_text(segment)
        named = [span for span in spans if span.concept_id == kind or _related(span.concept_id, kind)]
        if not named:
            continue
        tokens = tuple(normalize_understanding_text(segment).split())
        index = _lead_noun_index(tokens, len(tokens))
        if (
            index < 0
            or any(span.end > index for span in named)
            or any(span.start <= index < span.end for span in spans)
            or not _is_product_noun_of_another_kind(tokens, index, [kind])
        ):
            return False
        described = True
    return described


def _noun_after_kind(title: str, spans: list[_Span]) -> tuple[tuple[str, ...], int] | None:
    """The lead's words and where its own noun stands, when that noun comes right after
    one of these names of a kind ("Dressing Table Stool"); None otherwise."""
    tokens = _lead_noun_tokens(title)
    if not tokens:
        return None
    index = _lead_noun_index(tokens, len(tokens))
    if index < 0 or not any(span.end == index for span in spans):
        return None
    if any(span.start <= index < span.end for span in _concepts_in_text(" ".join(tokens))):
        # The noun is itself a kind PicWise knows ("Fan Heater"): the names are read
        # as a run, the last one the product, as before.
        return None
    return tokens, index


def _kind_named_before_another_product(title: str, span: _Span, category: str = "") -> bool:
    """Is the kind's name followed by the noun the lead ends with, another product's?
    "Dressing Table Stool" is a stool, "Chaise Sofa Block" a block."""
    noun = _noun_after_kind(title, [span])
    return noun is not None and _is_product_noun_of_another_kind(*noun, [span.concept_id], category)


def _lead_ends_in_accessory(title: str, kinds: list[str]) -> bool:
    """Does the title's lead end in an accessory noun that is not the kind's own name?"""
    tokens = normalize_understanding_text(_title_lead(title)).split()
    cut = next((i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS), len(tokens))
    index = cut - 1
    # Past the specs and colours that close a lead: "Folio Case Grey", "Stand 2 Pack".
    while index >= 0 and tokens[index] not in _LEAD_ACCESSORY_NOUNS and _is_descriptor_word(tokens[index]):
        index -= 1
    if index >= 0 and tokens[index] in _GROUP_NOUNS:
        index -= 1
    if index < 0 or tokens[index] not in _LEAD_ACCESSORY_NOUNS:
        return False
    own = {word for kind in kinds for word in _own_name_words(kind)}
    return tokens[index] not in own


# What the word a search names must not be followed by, or end with, in a product's own
# lead when no known kind reads the product: it is then a part of that thing or goes
# with it ("Rabbit Hutch Cover", "Cat Tree Replacement Post", "Dog Crate Mat").
_UNKNOWN_KIND_OTHER_PRODUCT_WORDS = (
    _LEAD_ACCESSORY_NOUNS
    | _OTHER_PRODUCT_TAIL_WORDS
    | _ACCESSORY_WORDS
    | frozenset("mat mats liner liners pad pads".split())
)
_TYPE_ALTERNATIVES_RE = re.compile(r"\s*(?:&|,|/|\band\b)\s*", flags=re.IGNORECASE)
# A title names its product in its first words; further into a long lead, a word lists
# what the product has or goes with: "PawHut 8 Panel Dog Playpen Puppy Pen Rabbits
# Guinea Metal Crate Pet Cage Run" is a playpen. The kind's word must stand within the
# lead's first seven words, unless the lead ends with it ("... Kids Ride on Car").
_MAX_KIND_WORD_PLACE = 6


@dataclass(frozen=True)
class KindWordReading:
    """How one product's own name reads one word of a search (`read_kind_word`)."""

    # The product is the thing the word names.
    names: bool = False
    # The word is the product's own noun: the last word of its type, or the noun its
    # title's lead ends with. A word no product of a feed has as its noun names no
    # product there: "lamb" is only ever "Lamb Fleece" or "Lamb Wool".
    as_noun: bool = False
    # The word before it in the name ("coffee" in "Coffee Machine"), or "".
    modifier: str = ""


def read_kind_word(product_type: str, title: str, word_forms: tuple[str, ...]) -> KindWordReading:
    """Does this product say it is the thing one word names, for a search with no known kind?

    Part 3b of the price-first plan (2026-10-17). A search whose product the lexicon
    does not know ("dog crate", "rabbit hutch", "network switch") is answered by its own
    words, and price order puts the cheapest product carrying them first: on the third
    real feed a £14.99 hutch cover, a pet carrier "with crate" and a £1.99 "Network
    Switch Tracking" licence. So the word naming the product must be what the product
    is, read the way a known kind is read:
    - a product type says it with its last word, in its last breadcrumb, in any of the
      kinds it lists: "Network Switches" and "Crates & Kennels" do, "Network Switch
      Components" and "USB Cables" do not;
    - with no type that says anything, the title's lead must carry the word, and must
      not end in an accessory noun or put one right after the word: "PawHut Wooden
      Rabbit Hutch" is a hutch and "Cat Tree Tower" a cat tree, "Waterproof Rabbit
      Hutch Cover" is a cover.
    """
    forms = {normalize_understanding_text(form) for form in word_forms if form}
    forms.discard("")
    if not forms:
        return KindWordReading()
    if not forms.isdisjoint(("light", "lights")):
        # "Christmas Lighting" is the shelf of Christmas lights: "christmas tree lights" had found none of 32.
        forms.add("lighting")
    last_crumb = str(product_type or "").split(">")[-1]
    type_tokens = normalize_understanding_text(last_crumb).split()
    type_says_something = bool(type_tokens) and not (
        " ".join(type_tokens) in _UNINFORMATIVE_TYPES
        or all(_is_department_word(token) for token in type_tokens)
    )
    if type_says_something:
        for alternative in _TYPE_ALTERNATIVES_RE.split(last_crumb):
            tokens = normalize_understanding_text(alternative).split()
            if tokens and tokens[-1] in forms:
                return KindWordReading(
                    names=True, as_noun=True, modifier=tokens[-2] if len(tokens) > 1 else ""
                )
        return KindWordReading()
    lead_tokens = normalize_understanding_text(_title_lead(title)).split()
    cut = next((i for i, token in enumerate(lead_tokens) if token in _PURPOSE_WORDS), len(lead_tokens))
    lead_tokens = lead_tokens[:cut]
    places = [i for i, token in enumerate(lead_tokens) if token in forms]
    if not places:
        return KindWordReading()
    # The lead's own noun, past the specs and colours that close it ("Hutch Cover Grey").
    index = len(lead_tokens) - 1
    while (
        index >= 0
        and lead_tokens[index] not in forms
        and lead_tokens[index] not in _UNKNOWN_KIND_OTHER_PRODUCT_WORDS
        and _is_descriptor_word(lead_tokens[index])
    ):
        index -= 1
    if index >= 0 and lead_tokens[index] in _GROUP_NOUNS:
        index -= 1
    if index >= 0 and lead_tokens[index] in _UNKNOWN_KIND_OTHER_PRODUCT_WORDS and lead_tokens[index] not in forms:
        return KindWordReading()
    as_noun = index in places
    standing = [
        place
        for place in places
        if (as_noun or place <= _MAX_KIND_WORD_PLACE)
        and (
            place + 1 >= len(lead_tokens)
            or lead_tokens[place + 1] in forms
            or lead_tokens[place + 1] not in _UNKNOWN_KIND_OTHER_PRODUCT_WORDS
        )
    ]
    if not standing:
        return KindWordReading()
    place = standing[0]
    return KindWordReading(
        names=True,
        as_noun=as_noun,
        modifier=lead_tokens[place - 1] if place > 0 else "",
    )


def _lead_names_another_product_after(title: str, concept_id: str) -> bool:
    lead_tokens = normalize_understanding_text(_title_lead(title)).split()
    cut = next((i for i, token in enumerate(lead_tokens) if token in _PURPOSE_WORDS), len(lead_tokens))
    lead = tuple(lead_tokens[:cut])
    return any(
        span.concept_id == concept_id and _names_another_product_after(lead, span.end)
        for span in _concepts_in_text(" ".join(lead))
    )


def _kinds_named_before_purpose(title: str) -> list[str]:
    """The kinds a title names before any "for" or "with": "Power Inverter ... with
    USB Charger" names no charger as the product. "power adapter/inverter" names both."""
    text = _WITH_ABBREVIATION_RE.sub(" with ", str(title or "")).replace("/", " ")
    tokens = normalize_understanding_text(text).split()
    cut = next((i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS), len(tokens))
    return [span.concept_id for span in _concepts_in_text(text) if span.start < cut]


# Google's shelf of teddy bears.
_STUFFED_ANIMALS_RE = re.compile(r"(?<!\w)stuffed animals(?!\w)", flags=re.IGNORECASE)


def _product_context_markers(category: str, title: str) -> frozenset[str]:
    markers: set[str] = set()
    category_words = set(normalize_understanding_text(category).split())
    lead = _title_lead(title)
    lead_tokens = tuple(normalize_understanding_text(lead).split())
    head = _pick_head(_concepts_in_text(lead), lead_tokens)
    before_head = lead_tokens[head.start - 1] if head is not None and head.start > 0 else ""
    if category_words & _PET_AISLE_WORDS and not _STUFFED_ANIMALS_RE.search(category) or before_head in _PET_WORDS:
        markers.add(PET_MARKER)
    if category_words & _CAMPING_WORDS or set(lead_tokens) & _CAMPING_WORDS:
        markers.add(CAMPING_MARKER)
    return frozenset(markers)


def query_allows_context(tokens: tuple[str, ...], marker: str) -> bool:
    """Do the buyer's own words ask for products of this context?"""
    words = set(tokens)
    if marker == PET_MARKER:
        return bool(words & _PET_WORDS)
    if marker == CAMPING_MARKER:
        return bool(words & _CAMPING_WORDS)
    if marker == JUNIOR_MARKER:
        return bool(words & _JUNIOR_WORDS)
    if marker == RIDING_MARKER:
        return bool(words & _RIDING_WORDS)
    if marker == GOLF_MARKER:
        return bool(words & _GOLF_WORDS)
    return True


# Words that may follow a product name in a title without changing what it is: a
# colour or other preference word, a spec, a number, a packaging or version word, a model
# line's word ("Pro", "Max", "Air": the daily task of 2026-12-16 found "Apple iPad Air" on
# Google's "Tablet Computers" shelf doubtful, its kind named before "Air" as if in passing,
# where "Apple iPad Pro" was a tablet; "Ultra" alike).
_DESCRIPTOR_TAIL_WORDS = frozenset(
    """
    color colour colours colors version edition set sets pack packs pcs piece pieces
    plus pro max mini lite air ultra uk eu us plug size type new
    metric imperial unc unf bsp whitworth collection assorted
    """.split()
)
# Metals right after a product's name describe it, as "gold" and "silver" do: "... Diamond
# Engagement Ring Platinum - Sterling Silver / 0.50 Carat" is a ring (measured on the
# server's catalogue of 2026-10-29: 1,891 of Finediam's rings were accessories, doubtful
# or of no kind for want of it). Read there only: elsewhere a metal may name a product's
# line ("Dr John Titanium 15KG" is dog food).
_METAL_TAIL_WORDS = frozenset("platinum palladium titanium tungsten sterling".split())
# Colours right after a product's name describe it too, as "black" and "grey" do, though the
# qualifiers do not know them: ANCHOR & CREW titles its tops "... Organic Cotton Sweatshirt
# Heather Black/S" and "... Forest Green/S", so a sweatshirt named before its colour was named in
# passing, doubtful (the daily task of 2026-12-22, the lines the deployed package still leaves
# unread). Only words that are colours and nothing else a product could be: not "stone", "sand"
# or "charcoal", which a "Pizza Oven Stone" or a "Grill Charcoal" is.
_COLOUR_TAIL_WORDS = frozenset(
    """
    heather marl forest navy beige brown burgundy khaki maroon teal turquoise violet indigo
    magenta cyan lilac taupe ivory ecru aqua gray multicolour multicolor natural
    """.split()
)
# "natural" since the daily task of 2026-12-23: ANCHOR & CREW's "... Cotton Blend Hoodie Natural/S"
# were doubtful in four sizes of five (its "Natural/2XL" read as a hoodie already).


# A wood right after the name, with nothing after it or a word that describes too: "Windsor Display Cabinet Walnut".
_WOOD_TAIL_WORDS = frozenset("walnut oak pine mahogany teak acacia beech birch".split())


@lru_cache(maxsize=4096)
def _one_word_names(concept_id: str) -> frozenset[str]:
    """A kind's own names of one word, weak ones included ("ring", "rings" of the ring): right after
    another of its names they name the same product, as in "9ct Gold Plated Wedding Band Ring 4mm"
    (the daily task of 2026-12-22, when "wedding band" became a ring's name)."""
    concept = get_product_concepts_by_id().get(concept_id)
    if concept is None:
        return frozenset()
    names = (normalize_understanding_text(name) for name in concept.english + concept.weak)
    return frozenset(name for name in names if name and " " not in name)


def _is_descriptor_word(token: str) -> bool:
    if not token or any(ch.isdigit() for ch in token):
        return True
    if token in _DESCRIPTOR_TAIL_WORDS or _is_exact_qualifier(token):
        return True
    return token in _lexicon().english_qualifier_words


# Kinds an English title names last, after what they are made of or show: "Son 3D Word
# Glass & Mirror 6x4 Photo Frame" is a frame (owner, 2026-10-27: InStock UK's photo
# frames were read as mirrors). Any other title names its product first and goes on to
# its parts ("Laptop Intel Celeron 64GB SSD").
_NAMED_LAST_KINDS = frozenset({"photo_frame"})


def _cut_past_with(
    tokens: tuple[str, ...], spans: list[_Span], cut: int, accessory_words: frozenset[str]
) -> int:
    """Where the words naming the product end, when text that names nothing before its
    first "with" goes on describing the product past it: "2.00 Ct Lab Grown 3 Stone With
    Side Halo Diamond Engagement Ring Platinum" is a ring (owner, 2026-10-28: 3,075 of
    Finediam's engagement rings were read as accessories of a ring). The name ends at the
    purpose word after the first kind named; `cut` is kept when a kind is named before
    it, when none is named before a "for", or when an accessory's noun stands before the
    kind ("Display Stand with Necklace").
    """
    if any(span.start < cut for span in spans):
        return cut
    covered = {i for span in spans for i in range(span.start, span.end)}
    at = cut
    while at < len(tokens) and tokens[at] in _WITH_WORDS:
        end = next(
            (i for i in range(at + 1, len(tokens)) if tokens[i] in _PURPOSE_WORDS and i not in covered),
            len(tokens),
        )
        named = [span for span in spans if at < span.start < end]
        if named:
            before = tokens[: named[0].start]
            if any(token in accessory_words or token in _LEAD_ACCESSORY_NOUNS for token in before):
                return cut
            return end
        at = end
    return cut


def _head_of_text(
    text: str,
    *,
    first: bool = False,
    first_phrase: bool = False,
    strict_tail: bool = False,
    accessory_words: frozenset[str] | None = None,
    past_with: bool = False,
) -> str | None:
    """The concept a piece of feed text names, or ACCESSORY_MARKER for an accessory of it.

    The accessory word's position decides: English puts the main product first and the
    accessory after it ("coffee machine filter"), while a word before it is a type
    ("filter coffee machine"). Greek is the other way round: "φίλτρο καφετιέρας" is a
    filter, "καφετιέρα φίλτρου" a coffee machine.

    Only the words before a purpose word name the product; what follows says what it is
    for or comes with. "Vacuum cleaner with filter" is a vacuum cleaner, and text that
    names a product only after a purpose word -- "filter for coffee machine",
    "accessories for laptops" -- names something for that product, an accessory.
    With `past_with`, text that names nothing before a "with" is read on past it
    (`_cut_past_with`).

    `accessory_words` is wider for a feed's own classification (its product type, its
    category shelves) than for a title: see `_CLASSIFICATION_ACCESSORY_WORDS`.
    """
    if accessory_words is not None and accessory_words is not _ACCESSORY_WORDS:
        # A classification names its product by its last words, and when those are a
        # known kind ("Mobile Phone Cases"), that kind is the product.
        tail = _tail_concept(text)
        if tail is not None:
            return tail
    accessory_words = _ACCESSORY_WORDS if accessory_words is None else accessory_words
    tokens = tuple(normalize_understanding_text(text).split())
    spans = _concepts_in_text(text)
    if not spans:
        return None
    covered = {i for span in spans for i in range(span.start, span.end)}
    cut = next(
        (i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS and i not in covered),
        len(tokens),
    )
    if past_with:
        cut = _cut_past_with(tokens, spans, cut, accessory_words)
    if first_phrase:
        # The product a title names first, read as English reads a noun phrase: the
        # last name in the first run of names. "Fan Heater" is a heater, "Laptop Intel
        # Celeron 64GB SSD" a laptop.
        head = spans[0]
        for span in spans[1:]:
            if span.start != head.end or head.concept_id in _COMES_WITH.get(span.concept_id, ()):
                break
            head = span
        named = [span for span in spans if span.start < cut]
        if named and named[-1].kind == "en" and named[-1].concept_id in _NAMED_LAST_KINDS:
            head = named[-1]
    else:
        head = spans[0] if first else _pick_head(spans, tokens, cut)
    if head is None:
        return None
    if head.start > cut:
        return ACCESSORY_MARKER
    if (
        head.kind == "en"
        and head.end < cut
        and tokens[head.end] in _MODIFIER_TAIL_WORDS
        and not _broader_named_after(head, spans, cut)
    ):
        # "table runner", "cable ties": the product name describes what the thing is
        # for, it does not name it. Not when the lead goes on to name the head's broader
        # kind: a "Fila Polo Tennis Shirt" is a polo shirt (the daily task of 2026-12-16);
        # a "Table Tennis Table" still names a table only to say which tennis it is.
        return ACCESSORY_MARKER
    # An accessory word counts even when it is itself a product name ("Luggage Cover"
    # is a cover, not luggage); only the head's own words, and other names of the same
    # product, are read as part of the product.
    head_words = {
        i
        for span in spans
        if span is head or _related(span.concept_id, head.concept_id)
        for i in range(span.start, span.end)
    }
    # A word that is one of the kind's own names, weak ones included, does not make it
    # an accessory of itself: a phone "Case Cover" is a phone case.
    own_words = _own_name_words(head.concept_id)
    # "Power banks and batteries" is a shelf of two kinds, not power bank batteries:
    # an English accessory word only counts before the first "and" after the name.
    list_at = next(
        (i for i in range(head.end, cut) if tokens[i] in {"and", "και"}),
        cut,
    )
    for index, token in enumerate(tokens[:cut]):
        if index in head_words or token not in accessory_words or token in own_words:
            continue
        if token in _GROUP_NOUNS and index - 1 in head_words:
            # "Camera Kit" is the camera and what comes with it, as an "Anchor Kit" is
            # anchors; a "Cleaning Kit" stays an accessory (owner's file, 2026-10-23:
            # 13 camera kits were read as accessories).
            continue
        if head.kind == "en" and index >= list_at:
            continue
        if head.kind == "en" and index >= head.end:
            return ACCESSORY_MARKER
        if head.kind == "el" and index < head.start:
            return ACCESSORY_MARKER
    tail = head.end
    while head.kind == "en" and tail < cut and tokens[tail] in _WOOD_TAIL_WORDS:
        tail += 1
    if tail > head.end and (tail == cut or _is_descriptor_word(tokens[tail]) or tokens[tail] in _COLOUR_TAIL_WORDS):
        return head.concept_id
    if (
        strict_tail
        and head.kind == "en"
        and head.end < cut
        and not _is_descriptor_word(tokens[head.end])
        and tokens[head.end] not in _METAL_TAIL_WORDS
        and tokens[head.end] not in _COLOUR_TAIL_WORDS
        and tokens[head.end] not in _one_word_names(head.concept_id)
    ):
        # The text names the product in passing, with a word PicWise cannot read right
        # after it: "Truck Bed Tailgate Extender", "Power banks and batteries". On
        # that evidence the kind is a guess, and PicWise shows nothing rather than the
        # wrong kind. A colour, a spec, a packaging word or a metal still reads as the
        # product ("Smartwatch Black Dial", "Speaker 40W", "Engagement Ring Platinum").
        return None
    return head.concept_id


# Words that make text a part of a product wherever they stand: "replacement coffee
# machine jug" is a jug.
_PART_WORDS = frozenset(
    """
    accessories accessory parts part spare spares replacement replacements refill refills
    αξεσουαρ ανταλλακτικα ανταλλακτικο εξαρτηματα εξαρτημα
    """.split()
)


@lru_cache(maxsize=65536)
def words_after_product_name(text: str, concept_id: str) -> str | None:
    """The words English product text puts after naming a `concept_id` product, or None.

    English puts a product's type before its name and an accessory after it: "filter
    coffee machine" and "battery lawn mower" are the products, "coffee machine filter"
    is a filter. None when the text does not name the product itself: only words before
    the first purpose word can name it ("battery for laptop" names no laptop), and an
    accessory word after the name or a part word anywhere makes it a part of one. Greek
    orders these the other way and is not read here. The words returned are normalised
    and stop at the purpose word.
    """
    tokens = tuple(normalize_understanding_text(text).split())
    if any(token in _PART_WORDS for token in tokens):
        return None
    cut = next((i for i, token in enumerate(tokens) if token in _PURPOSE_WORDS), len(tokens))
    named = tokens[:cut]
    spans = _choose_spans(_find_spans(named, [_exact_candidates(token) for token in named]))
    for span in spans:
        if concept_id not in broader_concepts(span.concept_id):
            continue
        after = named[span.end:]
        if span.kind != "en" or any(token in _ACCESSORY_WORDS for token in after):
            return None
        return " ".join(after)
    return None


_TYPE_LIST_SPLIT_RE = re.compile(r"\s*(?:&|,|/|\band\b|\bκαι\b)\s*", flags=re.IGNORECASE)


# --------------------------------------------------------------------------------------
# A tyre's size
# --------------------------------------------------------------------------------------

# A tyre's size is one thing said in many ways: "205/55 R16", "205 55 16", "205-55-R16", "225/45ZR17",
# "195/75 R16C", a motorcycle's "120/70-17" and "130/80B17". It was read as words apart, so that
# "205/55r16 tyres" found one tyre in sixty and "205 55 16 tyres", the way most of the UK types it,
# none by its size (found on 2026-12-26 with the categories' pages; 8,878 tyres on the site).
_TYRE_SIZE_RE = re.compile(
    r"(?<![\w.,/])(?P<width>\d{2,3})\s*(?P<slash>[/ -])\s*(?P<profile>\d{2,3})\s*[/ -]?\s*(?P<letter>z?rf?|[bd])?\s*-?\s*"
    r"(?P<rim>\d{2})(?P<van>c)?(?![\w.,/]|\s*(?:cm|mm|x)\b)",
    flags=re.IGNORECASE,
)
_TWO_LOADS_RE = re.compile(r"(?<![\w/])\d{2,3}/\d{2,3}\s?[a-z](?!\w)", flags=re.IGNORECASE)
# The disk "M.2", whose dot would part it ("m", "2").
# "Table & chairs": an ampersand is no word, and the chairs would stand beside the table as its use.
_BESIDE_AN_AMPERSAND_RE = re.compile(r"(?<!\w)(tables?|desks?|beds?)\s*(?:&|\+)\s*(?=\w)", flags=re.IGNORECASE)
_M2_RE = re.compile(r"(?<!\w)m\s?\.\s?2(?!\w)", flags=re.IGNORECASE)
_TYRE_WORDS = frozenset({"tyre", "tyres", "tire", "tires"})
_MOTORCYCLE_WORDS = frozenset({"motorcycle", "motorcycles", "motorbike", "motorbikes", "moto", "scooter", "scooters", "bike"})


def _tyre_size_of(match: re.Match[str]) -> str:
    """The size a match names, written the one way ("205/55r16"), or "" for three numbers no tyre has.
    A car's width ends in 5 (125 to 355), a motorcycle's in 0 (50 to 300)."""
    width, profile, rim = (int(match.group(part)) for part in ("width", "profile", "rim"))
    of_a_car = 125 <= width <= 355 and width % 10 == 5
    of_a_motorcycle = 50 <= width <= 300 and width % 10 == 0
    if not (of_a_car or of_a_motorcycle) or profile % 5 or not 20 <= profile <= 100 or not 8 <= rim <= 24:
        return ""
    return f"{width}/{profile}r{rim}"


def _titled_sizes(title: str) -> Iterator[tuple[re.Match[str], str]]:
    """The tyre sizes a title writes: with their letter, or a motorcycle's with a dash ("120/70-12"),
    three bare numbers being anything in a title."""
    for match in _TYRE_SIZE_RE.finditer(title):
        size = _tyre_size_of(match) if match.group("letter") or "-" in match.group(0) else ""
        if size:
            yield match, size


def tyre_size(title: str) -> str:
    """The tyre size a tyre's title names, written the one way ("205/55r16"); "" for none."""
    return next((size for _match, size in _titled_sizes(str(title or ""))), "")


def names_a_tyre(product_type: str, category: str) -> bool:
    """Whether a product's type or shelf says tyres: a size is looked for in no other title."""
    text = f"{product_type} {category}".lower()
    return "tyre" in text or "tires" in text


def with_tyre_size(title: str) -> str:
    """A tyre's title as the search reads it, with its size written the one way beside it, its rim in
    inches too ("16 inch tyres"), and a van tyre's with its "c"."""
    for match, size in _titled_sizes(title):
        rim = size.partition("r")[2]
        # A van tyre's load is said for one wheel and for two ("195/75 R16 107/105R"), its "C" or not.
        of_a_van = match.group("van") or _TWO_LOADS_RE.search(title, match.end())
        return f"{title} {size}{f' {size}c' if of_a_van else ''} r{rim} {rim}inch"
    return title


# Names written as one word that shoppers part: "book case" was read as a phone's case, "head phones" and "ear phones" as
# basic mobile phones, "dish washer" as a washing machine for dishes, "arm chair" as chairs with an arm (26 December 2026,
# some 350 searches typed as shoppers type them). Each pair of words that is together a kind's name is that name.
_NOT_ONE_WORD = frozenset({("car", "pet"), ("set", "tee")})


@lru_cache(maxsize=1)
def _names_in_one_word() -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    """The kinds' names of one word, and the pairs of words side by side in a name of several ("bar stool" of the
    "breakfast bar stool"): those are read as they are typed."""
    names = {normalize_understanding_text(name) for concept in get_product_concepts() for name in (*concept.english, *concept.weak)}
    pairs = {pair for name in names for pair in zip(name.split(), name.split()[1:])}
    return frozenset(name for name in names if len(name) >= 6 and name.isascii() and name.isalpha()), frozenset(pairs)


def _parted_names_joined(query: str) -> str:
    words, joined = query.split(), []
    names, pairs = _names_in_one_word()
    while words:
        first = words.pop(0)
        if words and len(first) >= 3 and len(words[0]) >= 3 and first + words[0] in names:
            if (first, words[0]) not in pairs and (first, words[0]) not in _NOT_ONE_WORD:
                first += words.pop(0)
        joined.append(first)
    return " ".join(joined)


# Misspellings of the shops' commonest names that are too short, or too far, to be corrected by their letters.
_MISSPELT = {
    wrong: right
    for right, wrongs in {
        "drawers": "draws", "jewellery": "jewlery jewelery jewellary jewerly jewlry jewelary jewellrey", "furniture": "furnature furniure furnitue",
        "bicycle": "bycicle bycycle bicyle bicylce bycle", "drill": "dril", "drills": "drils", "watch": "wach whatch wacth", "watches": "waches wathces",
        "duvet": "duvay duvat dovet duvey", "pillow": "pillo pilow", "pillows": "pillos pilows", "rug": "rugg", "rugs": "ruggs", "vase": "vace", "skateboard": "skatebord skeatboard", "backpack": "bagpack bakpack backpak",
    }.items()
    for wrong in wrongs.split()
}
_A_DRAWER_COUNTED_RE = re.compile(r"(?<!\w)(\d{1,2}|two|three|four|five|six) draw(?!\w)")


def well_spelt(query: str) -> str:
    """A normalised search with the common misspellings of shopping words written right: "white draws" are drawers."""
    if not any(word in _MISSPELT or word == "draw" for word in query.split()):
        return query
    return " ".join(_MISSPELT.get(word, word) for word in _A_DRAWER_COUNTED_RE.sub(r"\1 drawer", query).split())


# The things people type in one word with what comes before them, "diningtable"; not every kind's name: a "playstation" is no station.
_THINGS_JOINED = frozenset(
    """
    table tables lamp lamps chair chairs sofa sofas bed beds desk desks monitor monitors jacket jackets coat coats dress dresses shoes boots
    trainers mirror mirrors wardrobe wardrobes shelf shelves drawers bag bags watch watches drill drills saw saws heater heaters fan fans rug
    rugs curtains mattress mattresses pillow pillows perfume kettle toaster stool stools bench cabinet cabinets unit units stand stands
    printer printers laptop laptops camera cameras bike bikes necklace necklaces bracelet bracelets shirt shirts jumper jumpers hoodie jeans
    shorts trousers light lights
    """.split()
)
_BEFORE_A_LIGHT = frozenset("wall ceiling pendant outdoor garden kitchen bathroom table floor desk night security solar picture".split())
_ALSO_BEFORE_A_THING = _SAID_OF_ANYTHING | frozenset({"bunk", "ottoman", "divan"})


# Words of their own that end as two would.
_NOT_TWO = frozenset(
    """
    understand withstand bandstand grandstand nightstand kickstand flatbed seabed riverbed daybed daybeds sunbed sunbeds waterbed waterbeds airbed airbeds
    overcoat overcoats undercoat topcoat raincoat raincoats housecoat greatcoat waistcoat waistcoats petticoat nightdress nightdresses sundress sundresses
    headdress horseshoes snowshoes overshoes nightshirt nightshirts undershirt undershirts overshirt overshirts sweatshirt sweatshirts headlamp headlamps
    sunlamp blowlamp handbag handbags sandbag sandbags airbag airbags teabag teabags beanbag beanbags saddlebag saddlebags timetable worktable turntable
    turntables wheelchair wheelchairs armchair armchairs deckchair deckchairs pushchair pushchairs stopwatch wristwatch smartwatch overwatch jigsaw
    jigsaws hacksaw hacksaws chainsaw chainsaws handsaw handsaws motorbike motorbikes superbike minibike undershorts boardshorts workbench
    toadstool footstool footstools barstool barstools hairdryer
    """.split()
)


def _joined_names_parted(query: str) -> str:
    """A normalised search with two words typed as one apart: "diningtable", "floorlamp", "gamingchair"; a word spelt right, a maker's
    name and one with a figure stay."""
    words = query.split()
    makers = _BRAND_NAMES[0]
    parted = []
    for word in words:
        if len(word) >= 7 and word.isalpha() and word.isascii() and word not in makers and word not in _NOT_TWO and word not in _COMMON_WORDS and not is_known_english_word(word):
            for at in range(3, len(word) - 2):
                before, thing = word[:at], word[at:]
                if thing in _THINGS_JOINED and (
                    before in _BEFORE_A_LIGHT if thing in {"light", "lights"} else before in _ALSO_BEFORE_A_THING or is_known_english_word(before)
                ):
                    word = f"{before} {thing}"
                    break
        parted.append(word)
    return " ".join(parted)


_ONE_FOR_ANOTHER_RE = re.compile(
    r"(?P<said>(?:[a-z]+ )*?)(?P<thing>[a-z]+) for (?:(?:a|an|the|my|our|your|his|her) )?(?P<whose>[a-z0-9]+(?: [a-z0-9]+){0,3})"
)


@lru_cache(maxsize=1)
def _names_by_last_word() -> dict[str, tuple[tuple[str, ...], ...]]:
    """The kinds' names of several words by the last of them: "tv stand" under "stand"."""
    found: dict[str, set[tuple[str, ...]]] = {}
    for concept in get_product_concepts():
        for name in concept.english:
            words = tuple(normalize_understanding_text(name).split())
            if len(words) > 1:
                found.setdefault(words[-1], set()).add(words)
    return {last: tuple(sorted(names, key=lambda words: (-len(words), words))) for last, names in found.items()}


# Before "for" and no thing: "looking for a black dress", "ideas for dad".
_NO_THING = frozenset({"looking", "searching", "shopping", "hunting", "gift", "gifts", "present", "presents", "idea", "ideas", "something", "anything", "best", "good", "sale"})


def _names_a_kind(text: str) -> bool:
    return any(not span.weak for span in _concepts_in_text(text))


def _last_kind_named(text: str) -> str:
    """The kind the last name in a text is of: "torque wrench" a torque wrench, "wrench" a spanner; "" for none."""
    spans = [span for span in _concepts_in_text(text) if not span.weak]
    return str(max(spans, key=lambda span: (span.end, -span.start)).concept_id) if spans else ""


def _one_for_another_named(query: str) -> str:
    """A normalised search of one thing for another in the order shops name it: a "stand for tv" is a "tv stand", a "rack for shoes" a "shoe
    rack", a "strap for apple watch" an "apple watch strap", none of them a television, a pair of shoes or a watch. What is named by
    itself and has no such name stays ("keyboard for ipad"), and so does what a thing is for that is none ("lamp for bedroom")."""
    match = _ONE_FOR_ANOTHER_RE.fullmatch(query)
    if match is None:
        return query
    said, thing, whose = match.group("said"), match.group("thing"), match.group("whose").split()
    if thing in _NO_THING:
        return query
    named, alone = _last_kind_named(f"{said}{thing}"), _last_kind_named(thing)
    if named and alone and named != alone:
        # "Torque wrench for wheel nuts": its own name says which wrench it is, whatever it is for.
        return query
    one = english_other_number(whose[-1]) or ""
    if len(one) >= len(whose[-1]):
        one = ""
    for owner in dict.fromkeys((*((one,) if one else ()), whose[-1])):
        words = (*whose[:-1], owner)
        for name in _names_by_last_word().get(thing, ()):
            if words[-(len(name) - 1) :] == name[:-1]:
                return f"{said}{' '.join(words)} {thing}"
    if not _names_a_kind(f"{said}{thing}") and _names_a_kind(" ".join(whose)):
        return f"{said}{' '.join((*whose[:-1], one or whose[-1]))} {thing}"
    return query


# A table with its chairs, a bed with its mattress: one set, sold and searched as the table and the bed. "Dining table and
# chairs" was read as chairs (the last thing named) that no table was found with. A garden's have their own names.
_SET_OF_TWO_RE = re.compile(
    r"(?<!\w)(?P<main>tables?|desks?|beds?) (?:and |plus |n )(?:(?P<many>\d{1,2}|two|four|six|eight) )?"
    r"(?P<beside>chairs?|stools?|bench(?:es)?|mattress(?:es)?)(?!\w)"
)
_OF_A_GARDEN = frozenset({"garden", "patio", "outdoor", "bistro", "rattan"})
_COUNTED = {"two": "2", "four": "4", "six": "6", "eight": "8"}
_SIM_FREE_PHONE_RE = re.compile(r"(?<!\w)(?:sim free (?:mobile )?(?:phones?|mobiles?|handsets?)|(?:mobile )?phones? sim free)(?!\w)")
_PHONE_WORDS = frozenset({"phone", "phones", "mobile", "smartphone", "smartphones", "iphone", "galaxy", "pixel"})
_LIGHTS_OF_A_ROOM_RE = re.compile(
    r"(?<!\w)(?:lights?|lighting) for (?:the |my |a )?(bedroom|living room|dining room|kitchen|bathroom|hallway|garden)s?$"
)
_MADE_OR_SHAPED = (
    "wooden|wood|hardwood|softwood|teak|oak|pine|acacia|eucalyptus|bamboo|metal|steel|aluminium|cast iron|wrought iron|iron|rattan|wicker|plastic|resin|stone|concrete|glass"
    "|black|white|cream|grey|gray|green|brown|blue|small|large|long|narrow|round|circular|square|rectangular|oval|curved|folding|foldable|stacking|stackable|rocking|reclining"
    "|rustic|vintage|[2-8] ?seat(?:er)?|(?:two|three|four|six) seat(?:er)?"
)
_SAID_IN_OTHER_WORDS = tuple(
    (re.compile(rf"(?<!\w){typed}(?!\w)"), said)
    for typed, said in (
        ("touch screen", "touchscreen"),
        # A "dining room table" is what the shops call a dining table; the room's lights keep their name.
        (r"dining room (tables?|chairs?|sets?|furniture)", r"dining \1"),
        (r"desk drawers$", "desk with drawers"),
        # As the British type them: "chester draws", "dinning table", "sandles".
        (r"chest(?:er|s)?(?: of)? draw(?:er)?s?", "chest of drawers"),
        ("dinning", "dining"),
        (r"sandles?", "sandals"),
        # A router told by its collet cuts wood; the network's has no inches.
        (r"((?:1/2|1/4|3/8)(?:\"| ?in(?:ch)?)?) router", r"\1 wood router"),
        (r"(?<!wood )router(?= (?:.* )?(?:1/2|1/4|3/8)(?:\"| ?in(?:ch)?)?(?!\w))", "wood router"),
        # What it comes in says nothing of it: "a bottle of perfume", "roll of tape".
        (r"\A(?:a |one )?(?:bottle|roll|bunch|can|tin|tube|jar|piece|sheet|length) of(?= \S)", ""),
        # A table for so many is one of so many seats.
        (
            r"((?:tables?|sofas?|sets?|couch|bench|furniture)) (?:for|that seats?|seats?)(?: up to)? (\d{1,2}|two|four|six|eight|ten)"
            r"(?: people| persons?| adults| seats?)?(?! ?(?:years?|yrs?|months?|days?|x|in|cm|mm|inch|cars?))", r"\1 \2 seater",
        ),
        # A mattress is a bed's: "single bed mattress" showed what says "Starlight Beds", a double. A "cot bed" is a size, and a "sofa bed" another bed.
        (r"(single|double|king|queen|emperor|sized?|bunk|divan|ottoman|\dft\d?) beds? (mattress(?:es)?)", r"\1 \2"),
        (r"\Abeds? (mattress(?:es)?)", r"\1"),
        # What a walker or a golfer calls "my waterproofs"; the one word alone describes ("waterproof speaker").
        ("waterproofs", "waterproof jacket"),
        # One thing by two names: a "sleeper chair" and a "pull out sofa" are sofa beds, "bathing suit" a swimsuit, "board shorts" swim shorts,
        # a "work bench" one word (and no bench).
        (r"(?:sleeper (?:chairs?|sofas?)|(?<!sofa )bed (?:settees?|chairs?)|(?:pull|fold) out (?:sofas?|couch|settees?)(?! beds?))", "sofa bed"),
        (r"(?:swimming|bathing) suits?", "swimsuit"),
        # "High tops" are trainers and no tops, the patio is the garden, a "three piece suite" a sofa set.
        (r"hi(?:gh)? tops?(?: (?:trainers?|shoes?|sneakers?))?(?= |\Z)", "high top trainers"),
        (r"patio (?:lights?|lighting)", "outdoor lights"),
        (r"patio (tables?|chairs?|benches|bench|furniture)", r"garden \1"),
        # "Garden cast iron bench", "outdoor folding chair": what it is made of or its shape, said between.
        (rf"(garden|outdoor) ((?:(?:{_MADE_OR_SHAPED}) )+)(bench(?:es)?|chairs?|tables?|sofas?)(?= with | for |\Z)", r"\2\1 \3"),
        (r"(garden|outdoor) ((?:corner|memorial|picnic|storage) )(bench(?:es)?)(?= with | for |\Z)", r"\2\1 \3"),
        (r"(?:3|three) piece suites?", "sofa set"),
        (r"cardis?", "cardigan"),
        # Combats are cargo trousers, a "standard lamp" stands on the floor, an "occasional table" at the side; a "wardrobe light" is a light.
        (r"combat (trousers?|pants)", r"cargo \1"),
        (r"standard lamps?", "floor lamp"),
        (r"occasional tables?", "side table"),
        (r"(?:wardrobe|cupboard) lights?\Z", "under cabinet light"),
        (r"night dress(?:es)?", "nightdress"),
        (r"sit (?:and )?stand desks?", "standing desk"),
        # Straps to hang from, no shoes.
        (r"suspension trainers?", "suspension straps"),
        # Makers' names that are the thing itself, a cooler of a processor called a freezer, tiles that are a toy, and a trap no computer has.
        (r"crock ?pots?", "slow cooker"),
        (r"insta(?:nt)? ?pots?", "electric pressure cooker"),
        (r"arctic freezers?", "arctic freezer cpu cooler"),
        (r"(?:magna|magnetic) ?tiles", "magnetic building blocks"),
        (r"mouse ?traps?", "mousetrap"),
        (r"mattress pads?", "mattress topper"),
        (r"(?:board|swimming) shorts", "swim shorts"),
        (r"work bench(es)?", r"workbench\1"),
        # Names the shops' lists go by and no title says: "flash memory cards", "computer processors". A processor, a board or a graphics card goes
        # into nothing but a computer.
        (r"jigsaw tools?", "jigsaw"),
        (r"(?:computer|desktop|pc) (processors?|motherboards?|graphics cards?|servers?)", r"\1"),
        (r"computer power suppl(y|ies)", r"pc power suppl\1"),
        (r"flash (memory cards?)", r"\1"),
    )
)
# Another name of the same thing, tried only where no product says the one typed (`select_provider_products_for_query`): a shop's "Needle Nose
# Pliers", "White Office Table" and "Turtle Neck Jumper" are what was asked for, and where none is called so the long nose ones are, the desks and
# the roll necks. A router with "tool" after it cuts wood, the top a golfer wears is a polo shirt, and whose kit it is says nothing of what is in it.
_ANOTHER_NAME = (
    (re.compile(r"(?<!\w)router tools?\Z"), "wood router"),
    (re.compile(r"(?<!\w)needle[- ]?nosed? (pliers?)(?!\w)"), r"long nose \1"),
    (re.compile(r"(?<!\w)office tables?\Z"), "office desk"),
    (re.compile(r"(?<!\w)golf tops?(?= for |\Z)"), "golf polo shirt"),
    (re.compile(r"(?<!\w)food grinders?\Z"), "food processor"),
    (re.compile(r"\A(?:turtle ?necks?|roll necks)\Z"), "roll neck"),
    (re.compile(r"\A(?:mechanic(?: ?'?s)?|home|household|diy|basic|starter) tool (?:kits?|sets?)\Z"), "tool kit"),
)


def another_name_of(query: str) -> tuple[str, str]:
    """The name in a search whose thing has another one, and the search by that other ("needle nose pliers", "long nose pliers"); ("", "") where
    there is none."""
    asked = " ".join(normalize_understanding_text(query).split())
    for typed, said in _ANOTHER_NAME:
        found = typed.search(asked)
        if found is not None:
            return found.group(0), typed.sub(said, asked)
    return "", ""


# What a whole search says in another word than its kind's name; in a longer one the word may say anything ("light grey").
_WHOLE_SEARCHES = {
    "light": "lamp", "lights": "lamps", "lighting": "lamps", "weights": "dumbbells", "free weights": "dumbbells", "wedge": "golf wedge", "runners": "running shoes",
}


# "New balance trainers", "new era cap": a maker's name, where "new laptop" says nothing a shop would.
_MAKERS_NEW = frozenset({"balance", "era", "look", "rock"})


# Where a thing goes or what it is for, typed after its name: "boots walking", "chair office", "fan bathroom" are walking boots, an office
# chair, a bathroom fan (look 166: the first was answered with any boots, "not walking").
_SAID_AFTER_ITS_NAME = frozenset(
    "bathroom kitchen garden office work walking hiking running ski skiing wedding golf football school baby reading camping desk safety".split()
)


@lru_cache(maxsize=1)
def _names_of_the_kinds() -> dict[str, str]:
    """Every English name of a kind: the kind it names."""
    return {name: kind for kind, concept in get_product_concepts_by_id().items() for name in concept.english}


def _name_turned_round(query: str) -> str:
    """A search whose last two words are a kind's name turned round, as that name; any other as it is."""
    *before, thing, use = query.split() if query.count(" ") else ("", "", "")
    names = _names_of_the_kinds()
    if use in _SAID_AFTER_ITS_NAME and f"{use} {thing}" in names and f"{thing} {use}" not in names:
        return " ".join((*before, use, thing))
    return query


def _search_as_the_kinds_say_it(query: str) -> str:
    """A normalised search in the words the kinds are named by, before its product is looked for."""
    query = _joined_names_parted(well_spelt(query))
    query = search_for_a_game(search_on_its_aisle(_parted_names_joined(search_in_everyday_words(size_as_one(query)))))
    for typed, said in _SAID_IN_OTHER_WORDS:
        query = typed.sub(said, query)
    query = _name_turned_round(_one_for_another_named(query.strip()))
    query = _SIM_FREE_PHONE_RE.sub("smartphone", query)
    if "sim free" in query and _PHONE_WORDS & set(query.split()):
        query = " ".join(query.replace("sim free", " ").split())

    set_of_two = _SET_OF_TWO_RE.search(query)
    if set_of_two is not None:
        main, beside = set_of_two.group("main"), set_of_two.group("beside")
        many = _COUNTED.get(set_of_two.group("many") or "", set_of_two.group("many") or "")
        before, after = query[: set_of_two.start()], query[set_of_two.end() :]
        if _OF_A_GARDEN & set(before.split()):
            query = f"{many + ' seater ' if many else ''}{before}{main} and {beside}{after}"
        else:
            query = " ".join(f"{before}{main} with {many} {beside}{after}".split())
    query = _LIGHTS_OF_A_ROOM_RE.sub(r"\1 lights", query)
    asked = " ".join(word for word in query.split() if word not in _lexicon().english_judgements)
    return _WHOLE_SEARCHES.get(asked, query)


# The makers and words of smartphones: "samsung phone" asks for one, though "phone" by itself shows the basic ones (the
# owner's rule of 2026-10-16, which stands; `_title_says_smartphone`). It had answered with flip phones, "not samsung".
_SAID_OF_SMARTPHONES = frozenset(
    "samsung galaxy apple iphone google pixel motorola moto oneplus xiaomi redmi poco oppo realme honor huawei tcl sony "
    "xperia android 5g unlocked foldable".split()
)


# Those whose watches are smartwatches: "samsung watch" had answered with 1,685 watches, "not samsung".
# Garmin is not among them: the one Garmin in the shops is a golfer's watch, and "garmin watch" shows it.
_SAID_OF_SMARTWATCHES = frozenset("samsung galaxy apple google pixel fitbit huawei xiaomi amazfit gps bluetooth".split())


def _kind_its_maker_says(concept_id: str, tokens: tuple[str, ...]) -> str:
    """The kind a search asks for, where its maker says which of two it is."""
    if concept_id == "mobile_phone" and not _SAID_OF_SMARTPHONES.isdisjoint(tokens):
        return "smartphone"
    if concept_id == "watch" and not _SAID_OF_SMARTWATCHES.isdisjoint(tokens):
        return "smartwatch"
    return concept_id


# "Tyres 17", "size 18 tyres", "winter tyres r16": a car's rim, its inches left out.
_A_RIM_RE = re.compile(r"r?(1[2-9]|2[0-4])")
# What makes of such a number a count, a plate's year, a charge, a speed: "12 volt", "22 reg", "pack of 12".
_NO_RIM_AFTER = frozenset(
    """
    x inch inches in plate reg ply mph psi bar mm cm oz kg tonne tonnes ton tons volt volts v watt watts w amp amps ah pc pcs piece pieces pack packs
    hour hours hr hrs day days week weeks month months year years percent wheeler
    """.split()
)
# "4.00-18", "25x10-12", "205/55 16": the rim stands in a size already. A "4x4" is a car.
_A_SIZE_BEGUN_RE = re.compile(r"\d[./]\d|\d\dx\d|\dx\d\d")
_NO_RIM_BEFORE = frozenset("of x pack packs under over below above than".split())
# What rolls on wheels of its own sizes.
_ON_OTHER_WHEELS = _MOTORCYCLE_WORDS | frozenset(
    """
    bikes bicycle bicycles bmx mtb cycle cycles cycling pushchair pushchairs pram prams buggy stroller wheelchair wheelchairs mobility trolley barrow
    wheelbarrow mower mowers lawnmower tractor tractors kart karts karting cart quad quads atv atvs utv trike
    """.split()
)
# The short words a rim may follow. Any other of three letters or fewer is half of a model's name: "Nankang NS-20", "Pirelli MT-21".
_SHORT_BEFORE_A_RIM = frozenset("kia bmw vw mg gti gtd gts tt ka rio up zs hs van suv ev car mud ice all the my new for in".split())


# Who makes what is ridden, and no car, and what is ridden on it: "yamaha tyres" showed a car's.
_OF_A_MOTORCYCLE = frozenset("yamaha kawasaki ducati vespa harley ktm aprilia piaggio lambretta motocross supermoto trials".split())


def _with_the_motorcycle_meant(query: str) -> str:
    words = query.split()
    tyre = next((place for place, word in enumerate(words) if word in _TYRE_WORDS), None)
    if tyre is None or _OF_A_MOTORCYCLE.isdisjoint(words) or not _ON_OTHER_WHEELS.isdisjoint(words):
        return query
    return " ".join([*words[:tyre], "motorcycle", *words[tyre:]])


def _with_its_rim_in_inches(query: str) -> str:
    """The search with the rim of the tyre it asks for in inches, as the titles say it: "tyres 17" showed every tyre (1 January 2027)."""
    words = query.split()
    tyre = max((place for place, word in enumerate(words) if word in _TYRE_WORDS), default=None)
    rims = [place for place, word in enumerate(words) if _A_RIM_RE.fullmatch(word)]
    if tyre is None or len(rims) != 1 or not _ON_OTHER_WHEELS.isdisjoint(words) or _A_SIZE_BEGUN_RE.search(query):
        return query
    place = start = rims[0]
    if place and words[place - 1] in ("size", "r"):
        start -= 1
    before, after = words[start - 1] if start else "", words[place + 1] if place + 1 < len(words) else ""
    # "Tyre inflator 12", "tyre valve caps": what is for a tyre has numbers of its own.
    itself = words[tyre] in ("tyres", "tires") or tyre == len(words) - 1 or start == tyre + 1
    named = start == place and before.isalpha() and len(before) <= 3 and before not in _SHORT_BEFORE_A_RIM
    # A second number leaves it open which is the rim, but a count ("4 tyres 17") and a car's name ("fiat 500 tyres 16").
    others = [int(word) for other, word in enumerate(words) if other != place and word.isdigit()]
    if not itself or named or before in _NO_RIM_BEFORE or after in _NO_RIM_AFTER or any(
        number > 8 and not (number > 99 and start == tyre + 1) for number in others
    ):
        return query
    return " ".join([*words[:start], words[place].lstrip("r"), "inch", *words[place + 1:]])


def _search_with_tyre_size(query: str) -> str:
    """A search with its tyre size written the one way and the tyre named: "205 55 16" asks for
    "205/55r16 tyres", "tyres 120/70 zr17" for "motorcycle tyres 120/70r17". Three numbers that say
    neither "R" nor "/" are a tyre's only beside the word, or alone with a word or two ("michelin 205
    55 16"); a search that names another product ("alloy wheels 205/55 r16") keeps its product."""
    match = _TYRE_SIZE_RE.search(query)
    size = _tyre_size_of(match) if match else ""
    if not size:
        return _with_its_rim_in_inches(_with_the_motorcycle_meant(query))
    before, after = query[: match.start()].strip(), query[match.end():].strip()
    words = f"{before} {after}".split()
    named = [word for word in words if word in _TYRE_WORDS]
    if not named and not match.group("letter") and match.group("slash") != "/" and len(words) > 2:
        return query
    written = f"{before} {size}{'c' if match.group('van') else ''} {after}".strip()
    of_a_motorcycle = int(match.group("width")) % 10 == 0
    if not named:
        if words and any(not span.weak for span in _concepts_in_text(" ".join(words))):
            return written
        return f"{written} {'motorcycle ' if of_a_motorcycle and not _MOTORCYCLE_WORDS & set(words) else ''}tyres"
    if of_a_motorcycle and not _MOTORCYCLE_WORDS & set(words):
        return re.sub(rf"(?<!\w){named[0]}(?!\w)", f"motorcycle {named[0]}", written, count=1)
    return written


# --------------------------------------------------------------------------------------
# Feed text normalisation for specs
# --------------------------------------------------------------------------------------

_SPACED_SPEC_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(\"|''|inches|inch|kgs|kg|litres|liters|litre|liter|ltr|lt|l\b|"
    r"mah|wh\b|ah\b|watts|watt|w\b|volts|volt|v\b|gb|tb|hz|rpm|db\b|btu|mm\b|cm\b|mp\b)",
    flags=re.IGNORECASE,
)
_CANONICAL_UNIT = {
    "\"": "inch", "''": "inch", "inches": "inch", "inch": "inch",
    "kgs": "kg", "kg": "kg",
    "litres": "l", "liters": "l", "litre": "l", "liter": "l", "ltr": "l", "lt": "l", "l": "l",
    "watts": "w", "watt": "w", "w": "w", "volts": "v", "volt": "v", "v": "v",
}


# The hyphens a shop's program prints and no buyer types: a "V\u2011Neck" is a "V-Neck".
_HYPHENS = {0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2212: "-", 0x00AD: None}
# "23.8in" in a title is inches; "2 in 1" and "2-in-1" are not, so only the fused form.
_FUSED_INCH_RE = re.compile(r"(\d+(?:[.,]\d+)?)in\b", flags=re.IGNORECASE)
# A socket's square drive is told in inches, with their sign or without it: 1/2" Drive, "1/2 Drive", 3/8" Sq Dr.
_SQUARE_DRIVE_RE = re.compile(rf"(?<![\d/.])({_FRACTION})(?:inch)?\s*(?:sq(?:uare)?\b\.?\s*)?(?:drive|dr)\b", flags=re.IGNORECASE)


def normalize_spec_text(text: str) -> str:
    """Write every "<number> <unit>" in feed text as the fused token a query produces."""

    def replace(match: re.Match[str]) -> str:
        unit = match.group(2).lower()
        return f"{match.group(1).replace(',', '.')}{_CANONICAL_UNIT.get(unit, unit)}"

    fused = _SPACED_SPEC_RE.sub(replace, lengths_as_one(_fractions_in_figures(str(text or "")).translate(_HYPHENS)))
    fused = _FUSED_INCH_RE.sub(lambda match: f"{match.group(1).replace(',', '.')}inch", fused)
    return _SQUARE_DRIVE_RE.sub(r"\1inch drive", fused)
