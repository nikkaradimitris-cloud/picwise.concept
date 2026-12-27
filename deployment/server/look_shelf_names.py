"""Every name of Google's shelves asked as a search: which are answered with products of another shelf? A read-only look (27/12/2026).

    look_shelf_names.py NAMES.json ANSWERS.json

NAMES: [[name, [lines]]]. For each name with products: how many stand on its own line or beside it (the line above's), their kinds,
and the first titles, where fewer than half do. Titles, prices and shops' names as the site shows them; never a link or an id.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def _words(text: str) -> frozenset[str]:
    return frozenset(re.sub(r"s\Z", "", word) for word in re.findall(r"[a-z]+", text.lower()) if len(word) > 2)


def main(argv: list[str]) -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    changed = json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()) if os.environ.get("PICWISE_LOOK_KINDS") else {}
    of = {}
    for place, (product, kinds) in enumerate(zip(held.products, held.kinds)):
        of[str(product.provider_product_id)] = (
            tuple(changed.get(str(place), sorted(str(kind) for kind in kinds))), str(product.category_text or ""), str(product.title or ""))
    lines_of = {name: lines for name, lines in json.loads(Path(argv[0]).read_text(encoding="utf-8"))}
    answers = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    with_products = agree = 0
    rows = []
    for name, answer in answers.items():
        total = int(answer.get("total") or 0)
        if not total:
            continue
        with_products += 1
        lines = lines_of.get(name, [])
        above = [line.rsplit(" > ", 1)[0] if line.count(" > ") > 1 else line for line in lines]
        asked = _words(name)
        there = said_last = 0
        kinds, shelves = Counter(), Counter()
        for one in answer["ids"]:
            its_kinds, shelf, title = of.get(one, ((), "", ""))
            there += any(shelf.startswith(line) for line in (*lines, *above))
            head = re.split(r" (?:with|for|in|by|from) | [-|\u2013] |,|\(", title)[0]
            said_last += bool(asked & _words(" ".join(re.findall(r"[A-Za-z]+", head)[-2:])))
            kinds.update(kind for kind in (its_kinds or ("-",)) if not kind.startswith("__"))
            shelves[shelf.split(" > ")[-1][:28]] += 1
        share = max(there, said_last) / max(1, len(answer["ids"]))
        if share >= 0.5:
            agree += 1
            continue
        note = (f" not {','.join(answer['unmatched'])}" if answer.get("unmatched") else "") + (
            f" some {','.join(term for term, _count in answer['partial'])}" if answer.get("partial") else "")
        rows.append((total, f"N|{name}|{total}{note}|{100 * share:.0f}%|{', '.join(f'{k} {c}' for k, c in kinds.most_common(3))}|"
                            f"{', '.join(f'{s} {c}' for s, c in shelves.most_common(2))}|" + " ¦ ".join(t[:44] for t in answer["first"][:4])))
    print(f"{len(answers)} names asked, {with_products} with products, {agree} of them on their own shelf; the others:")
    for _total, row in sorted(rows, key=lambda one: -one[0]):
        print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
