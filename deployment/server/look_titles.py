"""The titles of a kind that hold some words, as the shops write them: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_titles.py "chair~set of 4" "watch~two.?tone" ...

For each "kind~pattern": how many, and up to 14 titles with their shop. A kind of "*" is every product. Never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    asked = [(kind, re.compile(pattern, re.IGNORECASE)) for kind, _tilde, pattern in (row.partition("~") for row in sys.argv[1:])]
    found: list[list[str]] = [[] for _ in asked]
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if not_new:
            continue
        title = str(product.title or "")
        raw = product.raw or {}
        for place, (kind, pattern) in enumerate(asked):
            if (kind == "*" or kind in kinds) and pattern.search(title):
                doubt = "".join(sorted(held.strip("_")[:3] for held in kinds if held.startswith("__")))
                found[place].append(f"{title[:110]} | {raw.get('merchant_name')} | {str(raw.get('product_type'))[:36]}{' | ' + doubt if doubt else ''}")
    for (kind, pattern), rows in zip(asked, found):
        print(f"== {kind} ~ {pattern.pattern}: {len(rows)}")
        step = max(1, len(rows) // 14)
        for row in rows[::step][:14]:
            print("   ", row)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
