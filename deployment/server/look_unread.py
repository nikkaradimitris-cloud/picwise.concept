"""The products another version of the code reads as no kind, one line for each title without its size: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LOOK_KINDS=kinds-changed.json look_unread.py

The shop, its type, Google's shelf and the title, with how many sizes or colours stand behind it. Never an address, a price or an id.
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


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    changed = {int(place): kinds for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
    rows, said = Counter(), {}
    for place, (product, before, fields) in enumerate(zip(held.products, held.kinds, held.search_fields)):
        kinds = set(changed.get(place, before))
        if any(not kind.startswith("__") for kind in kinds):
            continue
        shop = str(extract_merchant_name(product.raw) or "").strip()
        kind_type, category = product_kind_key(product, fields)[:2]
        title = " ".join(str(product.title or "").split())
        name = re.split(r" - (?=[^-]*$)", title)[0].lower()
        key = (shop, kind_type, category, name)
        rows[key] += 1
        said.setdefault(key, title)
    print(f"unread {sum(rows.values()):,} in {len(rows):,} lines")
    for (shop, kind_type, category, _name), count in sorted(rows.items(), key=lambda pair: (pair[0][0], pair[0][2], pair[0][3])):
        print("U|" + json.dumps([count, shop, kind_type[:70], category[-170:], said[(shop, kind_type, category, _name)][:120]], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
