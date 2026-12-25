"""The products of no sure kind by the shelf they stand on, the most first: which kinds the lexicon
lacks (2026-12-26: sideboards, chests of drawers and TV stands are no kind). A read-only look.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_no_kind.py

Per last name of the shelf and per type: how many products, how many shops, a sample of titles; then the
nouns those titles end with. Titles as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    count, shops, titles, marks = Counter(), defaultdict(Counter), defaultdict(list), defaultdict(Counter)
    for product, kinds, non_new, fields in zip(prepared.products, prepared.kinds, prepared.non_new, prepared.search_fields):
        sure = [kind for kind in kinds if not str(kind).startswith("__")]
        if non_new or sure:
            continue
        shop = str((product.raw or {}).get("merchant_name") or "") or "-"
        shelf = str(product.category_text or "")
        last = re.split(r"\s*(?:>|\|\|)\s*", shelf)[-1].strip() or str(fields.get("product_type") or "")
        count[last] += 1
        shops[last][shop] += 1
        marks[last][",".join(sorted(str(kind) for kind in kinds)) or "none"] += 1
        if len(titles[last]) < 6 and sum(1 for row in titles[last] if row[0] == shop) < 2:
            titles[last].append((shop, product.title[:58]))
    print(f"{sum(count.values())} products of no sure kind on {len(count)} shelves")
    for shelf, total in count.most_common(170):
        print(f"S|{shelf[:70]}|{total}|{len(shops[shelf])} shops: {', '.join(f'{name[:18]} {n}' for name, n in shops[shelf].most_common(3))}|{dict(marks[shelf])}|" + " ¦ ".join(title for _shop, title in titles[shelf]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
