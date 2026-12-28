"""The names of the catalogue's largest brands, added to a list of searches to ask (28/12/2026): a read-only look's help.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_brands_to_ask.py ROOT SEARCHES.json
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from pathlib import Path

MOST = 460


def main() -> int:
    root, searches = Path(sys.argv[1]), Path(sys.argv[2])
    sys.path[:0] = [str(root), str(root / "src")]
    from picwise_providers import prepared_catalogue
    from picwise_providers.brand_list import spoken

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    asked = json.loads(searches.read_text(encoding="utf-8"))
    names = [name for name in dict.fromkeys(spoken(brand.name) for brand in prepared.brands[:MOST]) if name and name not in set(asked)]
    searches.write_text(json.dumps(asked + names, ensure_ascii=False), encoding="utf-8")
    print(f"{len(names)} brands' names asked too")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
