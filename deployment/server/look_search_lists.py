"""The searches a mend is measured on: a read-only look (owner, 2026-12-26, 14:45 Athens).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_search_lists.py make SEARCHES.json PAIRS.json
    look_search_lists.py orders ANSWERS.json PAIRS.json

`make`: every page candidate, the kept list of searches, and for each kind of 60 products or more its titles'
commonest words typed before its name ("gucci perfume"); and pairs of one search in two orders of its words.
`orders`: the pairs answered with different products. Titles only; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]

_STOP = set("""with and for the from its your that this set pack new per all any one two uk size small large medium
in of to by on or x cm mm inch inches ft kg ml gb tb not non you without only other""".split())
_COMMONEST = 24


def make(out: Path, pairs_out: Path) -> None:
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_providers import prepared_catalogue
    from picwise_providers import search_selection as S

    here = Path(__file__).resolve().parent
    candidates = [row["query"] for row in json.loads((here / "page_candidates.json").read_text(encoding="utf-8"))]
    kept = json.loads((here / "searches_before_after.json").read_text(encoding="utf-8"))
    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    of_kind: dict[str, list] = defaultdict(list)
    for product, fields, kinds in zip(prepared.products, prepared.search_fields, prepared.kinds):
        for kind in kinds:
            if not kind.startswith("__"):
                of_kind[kind].append(fields)
    natural = []
    for kind, rows in of_kind.items():
        concept = get_product_concepts_by_id().get(kind)
        if len(rows) < 60 or concept is None or not concept.english:
            continue
        name = concept.english[0]
        own = set(re.findall(r"\w+", " ".join(concept.english)))
        said = Counter()
        for fields in rows:
            said.update({word for word in re.findall(r"[^\W\d_][^\W\d_'’]{2,}", fields.get("title", ""))} - own - _STOP)
        natural += [f"{word} {name}" for word, many in said.most_common(_COMMONEST) if many >= 8]
    searches = sorted(set(candidates) | set(kept) | set(natural))
    out.write_text(json.dumps(searches), encoding="utf-8")
    pairs = []
    for query in candidates + natural:
        reading = understand_product_query(query)
        word = S._kind_modifier(reading, frozenset()) if reading.concept_id else ""
        tokens = query.split()
        if not word or word not in tokens or len(tokens) - len(reading.concept_words) < 2:
            continue
        other = " ".join([word] + [token for token in tokens if token != word])
        if other != query:
            pairs.append([query, other])
    pairs_out.write_text(json.dumps(pairs), encoding="utf-8")
    everything = sorted(set(searches) | {text for pair in pairs for text in pair})
    out.with_name("with-orders.json").write_text(json.dumps(everything), encoding="utf-8")
    print(f"{len(candidates)} candidates, {len(kept)} kept searches, {len(natural)} natural ones: {len(searches)} searches; {len(pairs)} pairs of orders")


def orders(answers: Path, pairs: Path) -> None:
    found = json.loads(answers.read_text(encoding="utf-8"))
    same = 0
    rows = json.loads(pairs.read_text(encoding="utf-8"))
    for first, second in rows:
        one, two = found.get(first) or {}, found.get(second) or {}
        if set(one.get("ids", [])) == set(two.get("ids", [])):
            same += 1
            continue
        print(f"O|{first}|{one.get('total', 0)}{' not ' + ','.join(one.get('unmatched') or []) if one.get('unmatched') else ''}"
              f"|{second}|{two.get('total', 0)}{' not ' + ','.join(two.get('unmatched') or []) if two.get('unmatched') else ''}")
    print(f"{len(rows)} pairs, {same} answered the same")


if __name__ == "__main__":
    what, *paths = sys.argv[1:]
    {"make": make, "orders": orders}[what](*(Path(path) for path in paths))
