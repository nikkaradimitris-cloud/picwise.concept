"""Which products of the server's catalogue another version of the code gives another kind: a
read-only look.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_kinds_changed.py read ROOT OUT.json
    PICWISE_PREPARED_CATALOGUE_FILE=... look_kinds_changed.py changes OLD.json NEW.json CHANGED.json

`read`: every product's kinds by the code at ROOT, from its type, shelf and title alone (no AI, no
list). `changes`: the products the two read differently, counted by what they were and are, with some
titles as the site shows them; CHANGED.json holds their new kinds by their place in the catalogue, for
`look_page_candidates.py ask` to answer with (PICWISE_LOOK_KINDS). Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path


def _prepared():
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    return prepared_catalogue.read_prepared_catalogue_to_measure(path)


def read(root: Path, out: Path) -> None:
    for folder in (root, root / "src"):
        sys.path.insert(0, str(folder))
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers.search_selection import product_kind_key

    prepared, began = _prepared(), time.monotonic()
    products, all_fields = prepared.products, prepared.search_fields
    if (root / "deployment" / "server" / "look_names.py").exists():
        sys.path.insert(0, str(root / "deployment" / "server"))
        from look_names import as_this_code_names

        products, all_fields, places = as_this_code_names(products, all_fields)
        print(f"{len(places)} tyres named as this code names them, such as: " + "; ".join(products[place].title for place in places[:6]))
    kinds = [
        sorted(annotate_product_concepts(*product_kind_key(product, fields)))
        for product, fields in zip(products, all_fields)
    ]
    out.write_text(json.dumps(kinds), encoding="utf-8")
    print(f"{len(kinds)} products read in {time.monotonic() - began:.0f} s")


def changes(old_path: Path, new_path: Path, out: Path) -> None:
    sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
    old, new = json.loads(old_path.read_text()), json.loads(new_path.read_text())
    prepared = _prepared()
    counts, samples, changed = Counter(), defaultdict(list), {}
    for place, (before, after) in enumerate(zip(old, new)):
        if before == after:
            continue
        product = prepared.products[place]
        changed[place] = after
        key = f"{','.join(before) or 'none'} -> {','.join(after) or 'none'}"
        counts[key] += 1
        shop = str((product.raw or {}).get("merchant_name") or "")
        if len(samples[key]) < 9 and sum(1 for row in samples[key] if row[0] == shop) < 5:
            samples[key].append((shop, product.title[:90], str(product.price_text)))
    print(f"{len(changed)} products of {len(old)} read differently")
    for key, count in counts.most_common(60):
        print(f"K|{key}|{count}")
        for shop, title, price in samples[key]:
            print(f"   {shop[:18]} | {title} | {price}")
    out.write_text(json.dumps(changed), encoding="utf-8")


if __name__ == "__main__":
    kind, *paths = sys.argv[1:]
    {"read": read, "changes": changes}[kind](*(Path(path) for path in paths))
