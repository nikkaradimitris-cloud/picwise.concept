"""What the searches that name no kind are answered with: a read-only look (27/12/2026).

    look_by_words.py ANSWERS.json

One line for each search with products: how many, their kinds as the catalogue holds them, their shops, the first titles.
Titles, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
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


def main(argv: list[str]) -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    changed = json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()) if os.environ.get("PICWISE_LOOK_KINDS") else {}
    kinds_of = {}
    for place, (product, kinds) in enumerate(zip(held.products, held.kinds)):
        kinds_of[str(product.provider_product_id)] = tuple(changed.get(str(place), sorted(str(kind) for kind in kinds)))
    answers = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    empty = []
    for search, answer in sorted(answers.items(), key=lambda row: -int(row[1].get("total") or 0)):
        if not answer.get("total"):
            empty.append(search)
            continue
        kinds = Counter(kind for one in answer["ids"] for kind in (kinds_of.get(one) or ("-",)) if not kind.startswith("__"))
        said = ", ".join(f"{kind} {count}" for kind, count in kinds.most_common(5))
        shops = ", ".join(f"{shop[:16]} {count}" for shop, count in answer["shops"][:3])
        note = (f" not {','.join(answer['unmatched'])}" if answer.get("unmatched") else "") + (
            f" some {','.join(term for term, _count in answer['partial'])}" if answer.get("partial") else "")
        print(f"B|{search}|{answer['total']}{note}|{said}|{len(answer['shops'])}: {shops}|" + " ¦ ".join(answer["first"][:5]))
    print("E|" + "; ".join(empty))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
