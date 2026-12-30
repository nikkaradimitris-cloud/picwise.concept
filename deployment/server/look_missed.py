"""The searches that find nothing, or say a word was not found, while titles in stock hold every word of them: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_missed.py ANSWERS.json [--least 3]

ANSWERS.json is what `look_page_candidates.py ask` wrote. A search is missed where its answer is empty or left words out, and so many new
products of one shop or more hold all its words in their titles (a word and its plural alike; "for", "and", "with" and the like aside).
X|why|search|titles with every word|the answer|kinds of those titles|shops|titles. Counts, kinds, shops' names and titles as the site shows
them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
_ASIDE = frozenset("a an and at best buy by cheap cheapest deal deals for from good in near new of on online or sale the to top uk under with without price prices me my i".split())


def stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "ches", "shes", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def words_of(text: str) -> list[str]:
    text = re.sub(r"(?<=\w)['’](?=s\b)", "", text.lower())
    return [stem(word) for word in re.findall(r"[a-z0-9]+", text)]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    least = int(sys.argv[sys.argv.index("--least") + 1]) if "--least" in sys.argv else 3
    holding: dict[str, set[int]] = defaultdict(set)
    non_new = prepared.non_new
    for place, product in enumerate(prepared.products):
        if non_new[place]:
            continue
        for word in set(words_of(product.title or "")):
            holding[word].add(place)
    answers = json.loads(Path(sys.argv[1]).read_text())
    rows = []
    for query, row in answers.items():
        words = [word for word in dict.fromkeys(words_of(query)) if word not in _ASIDE and len(word) > 1]
        total = int(row.get("total") or 0)
        left = [str(word) for word in row.get("unmatched") or ()]
        if not words or (total and not left):
            continue
        places = set.intersection(*(holding.get(word, set()) for word in words))
        if len(places) < least:
            continue
        kinds, shops = Counter(), Counter()
        for place in places:
            held = [kind for kind in prepared.kinds[place]]
            kinds.update(held or ["-"])
            shops[str((prepared.products[place].raw or {}).get("merchant_name") or "-")[:18]] += 1
        rows.append((len(places), query, "nothing" if not total else f"{total} not {','.join(left)}", kinds, shops, sorted(places)))
    rows.sort(key=lambda row: (row[2] == "nothing", -row[0], row[1]))
    print(f"MISSED {len(answers)} searches, {sum(1 for row in rows if row[2] == 'nothing')} find nothing and {sum(1 for row in rows if row[2] != 'nothing')} leave a word out "
          f"while {least} titles or more hold every word")
    for count, query, answer, kinds, shops, places in rows[:420]:
        step = max(1, len(places) // 3)
        print(f"X|{query}|{count}|{answer}|{' '.join(f'{kind}:{many}' for kind, many in kinds.most_common(4))}|"
              f"{' ; '.join(f'{shop}:{many}' for shop, many in shops.most_common(2))}|" + " ¦ ".join((prepared.products[place].title or "")[:70] for place in places[::step][:3]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
