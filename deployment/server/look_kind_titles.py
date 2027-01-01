"""Every title of a kind, once, by how many products say it: read-only; titles alone, no shop, no link (1 January 2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_kind_titles.py spanner "pattern the titles must hold"
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    kind, pattern = sys.argv[1], re.compile(sys.argv[2] if len(sys.argv) > 2 else "", flags=re.IGNORECASE)
    titles: Counter[str] = Counter()
    for product, kinds in zip(held.products, held.kinds):
        title = " ".join(str(product.title or "").split())
        if (kind == "*" or kind in kinds) and pattern.search(title):
            titles[f"{title[:86]} [{'+'.join(sorted(kinds))[:60]}]" if kind == "*" else title[:86]] += 1
    print(f"K|{kind}|{sum(titles.values())} products, {len(titles)} titles")
    line = ""
    for title, count in sorted(titles.items()):
        line += f"{title}{f' x{count}' if count > 1 else ''} ¦ "
        if len(line) > 3000:
            print("L|" + line)
            line = ""
    print("L|" + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
