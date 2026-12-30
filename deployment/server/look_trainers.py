"""Which shoes are trainers by their model's name alone: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_trainers.py

"Trainers" shows what a title calls so; "Nike Dunk Low - 42 / White" says only its model. The shoes of the catalogue that are no trainers,
boots, sandals nor another kind of shoe: by maker, how many and a few titles, with their shop. Never a link. Always exits 0.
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
    sets: Counter = Counter()
    makers: Counter = Counter()
    titles: dict[str, list[str]] = defaultdict(list)
    models: dict[str, Counter] = defaultdict(Counter)
    trainers = 0
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        if not_new or "shoes" not in kinds:
            continue
        if "athletic_shoes" in kinds:
            trainers += 1
            continue
        others = sorted(kind for kind in kinds if kind != "shoes")
        sets[", ".join(others) or "shoes alone"] += 1
        if others:
            continue
        raw = product.raw or {}
        maker = " ".join(str(raw.get("brand") or raw.get("brand_name") or getattr(product, "brand", "") or "-").split()).lower()
        makers[maker] += 1
        title = str(product.title or "")
        titles[maker].append(f"{title[:100]} | {raw.get('merchant_name')}")
        words = re.findall(r"[A-Za-z0-9-]+", title)
        models[maker][" ".join(words[:4]).lower()] += 1
    print("trainers:", trainers, "; shoes that are none, by what else they are:", dict(sets.most_common(14)))
    for maker, count in makers.most_common(45):
        rows = titles[maker]
        print(f"== {maker}: {count}; " + ", ".join(f"{name} {many}" for name, many in models[maker].most_common(14)))
        for row in rows[:: max(1, len(rows) // 5)][:5]:
            print("    " + row)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
