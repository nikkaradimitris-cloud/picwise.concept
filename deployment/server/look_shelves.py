"""Google's shelves in the catalogue against the kinds another version of the code reads: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LOOK_KINDS=kinds-changed.json look_shelves.py

For each shelf the products stand on: how many there are, how many read as no kind, the kinds the others read as, what a search of
the shelf's own name is understood as, and a few titles of the unread. Counts, words and titles only.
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


def main() -> int:
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    changed = {int(place): kinds for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
    count, unread, kinds_of, titles, shops = Counter(), Counter(), defaultdict(Counter), defaultdict(list), defaultdict(set)
    for place, (product, before, fields) in enumerate(zip(held.products, held.kinds, held.search_fields)):
        kinds = set(changed.get(place, before))
        parts = product_kind_key(product, fields)[1].split(" > ")
        shelf = " > ".join(parts[-2:]) if len(parts) > 1 else parts[0]
        count[shelf] += 1
        shops[shelf].add(str(extract_merchant_name(product.raw) or "").strip())
        named = [kind for kind in kinds if not kind.startswith("__")]
        if named:
            kinds_of[shelf].update(named)
        else:
            unread[shelf] += 1
            titles[shelf].append(str(product.title or ""))
    print(f"shelves: {len(count):,}; products {sum(count.values()):,}; unread {sum(unread.values()):,}")
    for shelf, many in count.most_common():
        if many < 5:
            break
        name = shelf.split(" > ")[-1]
        read = understand_product_query(name)
        rows = titles[shelf]
        step = max(1, len(rows) // 4)
        told = ", ".join(f"{kind} {times}" for kind, times in kinds_of[shelf].most_common(4))
        print(f"S|{many}|{unread[shelf]}|{len(shops[shelf])}|{shelf[-70:]}|{read.concept_id or '-'}|{told}|" + " ¦ ".join(row[:60] for row in rows[::step][:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
