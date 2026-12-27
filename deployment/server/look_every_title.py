"""Every title of a shop about to come in, by the shop's own type: a read-only look, to write its reader (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LOOK_NOTE=... look_every_title.py "ShopTo.Net"

Then, for each shop of the note, its rows, those a card can show and why the others are held. Titles, prices, words and counts
only; never an address or an id.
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


def main(asked: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.search_selection import product_kind_key

    note = json.loads(Path(os.environ["PICWISE_LOOK_NOTE"]).read_text(encoding="utf-8"))
    for entry in (note.get("intake") or {}).get("shops") or []:
        if isinstance(entry, dict):
            print("note |", entry.get("shop"), "|", {name: value for name, value in entry.items() if name not in ("shop",) and not isinstance(value, (list,))})
    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    groups, brands, raws = defaultdict(list), Counter(), Counter()
    for product, kinds, fields in zip(held.products, held.kinds, held.search_fields):
        shop = str(extract_merchant_name(product.raw) or "").strip()
        if shop not in asked:
            continue
        product_type, category, _title = product_kind_key(product, fields)
        groups[(product_type, category.split(" || ")[0])].append(f"{str(product.title)[:120]}~{str(product.price_text).lstrip('£')}~{str(getattr(product, 'brand', '') or '')[:18]}")
        brands[str(getattr(product, "brand", "") or "")] += 1
        raws.update(name for name, value in product.raw.items() if str(value or "").strip())
    print("brands:", brands.most_common(40))
    print("columns with words:", raws.most_common(60))
    for (product_type, shelf), titles in sorted(groups.items(), key=lambda pair: -len(pair[1])):
        print(f"G|{len(titles)}|{product_type}|{shelf}")
        for at in range(0, len(titles), 12):
            print("  " + " ¦ ".join(titles[at: at + 12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
