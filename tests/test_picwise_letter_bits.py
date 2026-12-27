"""A word's letters as bits (`picwise_nlu.letter_bits`) and the lookups that ask them first.

They only save time: whatever they leave out is over the limit of edits, so every lookup answers as it did when it
counted the edits to each of the index's entries. Every search here is a test's own.
"""
from __future__ import annotations

import gc
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu import category_detector  # noqa: E402
from picwise_nlu.letter_bits import edits_at_least, letter_bits, words_within  # noqa: E402
from picwise_search.index_resolver_adapter import get_cached_offline_search_index  # noqa: E402
from picwise_search_memory import index_lookup  # noqa: E402
from picwise_search_memory.index_contracts import SearchIndex  # noqa: E402
from picwise_search_memory.lookup_safety import _levenshtein_distance, build_exact_canonical_term_index  # noqa: E402

LETTERS = "abcdeeeeiost0125éλφ"

SEARCHES = (
    "kettle", "ketle", "kettel", "office chair", "ofice chiar", "officechair", "car tyres", "car tires", "gaming mouse",
    "wireless noise cancelling headphone", "coffe grindr", "coffee grinder", "boots", "bots", "boot", "monitor", "monitr",
    "washing machine", "washin machin", "tv", "tv stand", "bnk", "bank", "usb c cable", "usbc cable", "laptop bag",
    "lptp bg", "garden table and chairs", "λάπτοπ", "καφετιέρα", "crème brûlée torch", "4 x 2", "ipad pro 11", "aaaa",
    "zzzzzz", "a", "ab", "categories", "power bank", "powr bnk", "perfume", "parfum", "ladies jacket", "solar panel",
    "electric toothbrush", "electrc tothbrush", "robot vacuum cleaner", "robotvacuum", "running shoes", "runing shoos",
)


class LetterBitsTests(unittest.TestCase):
    def test_two_words_are_never_nearer_than_their_letters_say(self) -> None:
        rng = random.Random(27)
        words = ["".join(rng.choice(LETTERS) for _ in range(rng.randrange(0, 11))) for _ in range(260)]
        for first in words[:60]:
            for second in words:
                least = edits_at_least(letter_bits(first), letter_bits(second))
                self.assertLessEqual(least, _levenshtein_distance(first, second), (first, second))

    def test_letters_the_one_has_and_the_other_lacks(self) -> None:
        for first, second, least in (
            ("kettle", "kettle", 0), ("kettle", "ketle", 1), ("kettle", "kettel", 0), ("sofa", "lamp", 3),
            ("", "tv", 2), ("aaaa", "a", 3), ("λαμπα", "λαμπες", 2),
        ):
            with self.subTest(first=first, second=second):
                self.assertEqual(edits_at_least(letter_bits(first), letter_bits(second)), least)
                self.assertEqual(edits_at_least(letter_bits(second), letter_bits(first)), least)

    def test_the_words_near_one_in_the_list_s_order(self) -> None:
        words = ("tables", "stable", "chair", "table", "cable", "tabel", "sofa", "tablet")
        self.assertEqual(words_within("table", words, 1), ["tables", "stable", "table", "cable", "tabel", "tablet"])
        rng = random.Random(28)
        many = tuple("".join(rng.choice("abest") for _ in range(rng.randrange(3, 9))) for _ in range(900))
        for word in many[:40]:
            for limit in (1, 2):
                near = words_within(word, many, limit)
                self.assertTrue({other for other in many if _levenshtein_distance(word, other) <= limit} <= set(near))
                places = iter(many)
                self.assertTrue(all(other in places for other in near), "in the list's order")


class SameAnswersTests(unittest.TestCase):
    """Beside the lookup that looks through everything, as it was until 27 December 2026."""

    def test_the_index_answers_as_when_each_of_its_entries_is_counted(self) -> None:
        index = get_cached_offline_search_index()
        everything = list(index.entries)
        terms = build_exact_canonical_term_index(index)
        rng = random.Random(29)
        own = [entry.normalized_variant for entry in rng.sample(everything, 25)]
        for search in (*SEARCHES, *own, *(word[:3] + word[4:] for word in own)):
            quick = index_lookup.lookup_offline_search_index(search, index)
            with (
                patch.object(index_lookup._PreparedIndex, "near", lambda _self, _search: everything),
                patch.object(index_lookup._PreparedIndex, "canonical_terms_near", lambda _self, _search: terms),
            ):
                slow = index_lookup.lookup_offline_search_index(search, index)
            with self.subTest(search=search):
                self.assertEqual(quick, slow)

    def test_a_word_is_put_right_as_when_every_word_is_counted(self) -> None:
        _vocabulary, words = category_detector._build_vocab_index()
        spoilt = {word for search in SEARCHES for word in search.split()} | {word[1:] for word in words[::9]}
        for word in sorted(spoilt):
            quick = category_detector._best_token_match(word, words)
            with patch.object(category_detector, "words_within", lambda _word, every, _limit: list(every)):
                slow = category_detector._best_token_match(word, words)
            with self.subTest(word=word):
                self.assertEqual(quick, slow)

    def test_each_index_is_asked_by_its_own_entries_and_forgotten_with_it(self) -> None:
        whole = get_cached_offline_search_index()
        kettles = tuple(entry for entry in whole.entries if "kettle" in entry.normalized_variant)
        small = SearchIndex(entries=kettles, report=whole.report, schema_version=whole.schema_version, source=whole.source)
        self.assertEqual(index_lookup.lookup_offline_search_index("office chair", small).status, "no_match")
        self.assertEqual(index_lookup.lookup_offline_search_index("kettle", small).status, "match")
        key = id(small)
        self.assertIn(key, index_lookup._PREPARED)
        del small
        gc.collect()
        self.assertNotIn(key, index_lookup._PREPARED)


if __name__ == "__main__":
    unittest.main()
