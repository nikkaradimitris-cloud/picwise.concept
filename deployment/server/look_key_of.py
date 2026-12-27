"""What a product's kind is read from, and what this code reads: a read-only look (27/12/2026).

    look_key_of.py OLD_KINDS.json NEW_KINDS.json [how many]

For the products two readings differ on: type, shelf and title as the reader takes them, with both answers. No link, no id.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(argv: list[str]) -> int:
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers import prepared_catalogue
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    old, new = (json.loads(Path(name).read_text()) for name in argv[:2])
    rows = [place for place, (was, now) in enumerate(zip(old, new)) if was != now]
    step = max(1, len(rows) // int(argv[2] if len(argv) > 2 else 60))
    for place in rows[::step]:
        product, fields = held.products[place], held.search_fields[place]
        kind_type, category, title = product_kind_key(product, fields)
        print(f"Y|{','.join(old[place])}->{','.join(new[place])}|{','.join(sorted(annotate_product_concepts(kind_type, category, title)))}|"
              f"{kind_type[:60]!r}|{category[-150:]!r}|{title[:70]!r}|{str(product.brand or '')[:24]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
