"""Pairs of words of the stock's own titles whose search shows few of the products that hold them: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_pairs_found.py [LEAST] [MOST] [--pairs]

Every two neighbouring words in the titles of LEAST new products a card can show or more (5), and every word alone in as many titles, are
asked of the search itself. A line where it shows under three in ten of the products whose titles hold the words:
D|products that hold them|shown|the words|read as|asks|a title. The most missed first, MOST lines (500). Titles and counts, never a link.
With --pairs, the pairs alone. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

LEFT_OUT = frozenset(
    "and the for with from size sizes uk eu us in of to by on or a an cm mm ml kg set pack new black white grey gray blue red green pink "
    "navy brown beige cream silver gold yellow orange purple dark light one two three pcs piece pieces x his her our your all men mens "
    "women womens ladies hand left right".split()
)


def _ask(words: str) -> tuple[str, int, str, str]:
    from picwise_search import resolve_live_search

    try:
        answer = resolve_live_search(words, shown=4)
    except Exception as error:  # a look goes on
        return words, -1, type(error).__name__, ""
    asks = ", ".join(str(one) for one in (*answer.did_you_mean, *(getattr(answer, "kind_choices", ()) or ())))
    return words, int(answer.provider_feed_total_count or 0), str(answer.understood_concept_id or "-"), asks[:90]


def main() -> int:
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    most = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    singles = "--pairs" not in sys.argv
    from picwise_providers import prepared_catalogue
    from picwise_nlu.concept_understanding import normalize_understanding_text

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_search import resolve_live_search

    # What a card can show: the products of the search itself, each kind of answer reads these.
    resolve_live_search("kettle", shown=4)
    cards = getattr(held, "card_eligible", None)
    titles: dict[str, set[str]] = defaultdict(set)
    example: dict[str, str] = {}
    for place, (product, condition) in enumerate(zip(held.products, held.non_new)):
        if condition or (cards is not None and not cards[place]):
            continue
        # One title in ten sizes is one card.
        title = re.split(r" - (?=[^-]*$)", str(product.title or ""))[0]
        words = normalize_understanding_text(title).split()
        line = " ".join(word for word in words if word.isalpha() and word not in LEFT_OUT)
        found = {f"{one} {two}" for one, two in zip(words, words[1:]) if one.isalpha() and two.isalpha() and len(one) > 2 and len(two) > 2 and not {one, two} & LEFT_OUT}
        if singles:
            found |= {word for word in words if word.isalpha() and len(word) > 3 and word not in LEFT_OUT}
        for words_of_it in found:
            titles[words_of_it].add(line)
            example.setdefault(words_of_it, title)
    asked = sorted((words for words, its in titles.items() if len(its) >= least), key=lambda words: (-len(titles[words]), words))
    print(f"ASKED {len(asked):,}: words and pairs of {least} titles or more")
    with ProcessPoolExecutor(max_workers=os.cpu_count() or 2, mp_context=get_context("fork")) as pool:
        answers = list(pool.map(_ask, asked, chunksize=40))
    few = [(words, shown, kind, asks) for words, shown, kind, asks in answers if shown < 0.3 * len(titles[words])]
    kinds = Counter(shown == 0 for _words, shown, _kind, _asks in few)
    print(f"FEW {len(few)} show under three in ten of theirs, {kinds[True]} of them nothing")
    few.sort(key=lambda row: -(len(titles[row[0]]) - max(0, row[1])))
    for words, shown, kind, asks in few[:most]:
        print(f"D|{len(titles[words])}|{shown}|{words}|{kind}|{asks}|{example[words][:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
