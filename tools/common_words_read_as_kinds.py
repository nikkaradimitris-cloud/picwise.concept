#!/usr/bin/env python3
"""The common English words that a search corrects into a product's name, for `picwise_nlu/common_words.py`.

    pip install wordfreq && python3 tools/common_words_read_as_kinds.py

Run after kinds are added to the lexicon; read each word before it goes into the list ("hover" is typed for a hoover).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main() -> int:
    from wordfreq import top_n_list

    from picwise_nlu.concept_understanding import is_known_english_word, understand_product_query

    found = []
    for word in top_n_list("en", 40000):
        if len(word) < 4 or not (word.isascii() and word.isalpha()) or is_known_english_word(word):
            continue
        reading = understand_product_query(word)
        if reading.concept_id and not reading.exact:
            found.append(f"{word} > {reading.concept_id}")
    print("\n".join(found) or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
