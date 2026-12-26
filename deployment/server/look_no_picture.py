"""Awin's "no image" picture and a shop's own "coming soon": what else the feed gives of such a product: a read-only
look (owner, 2026-12-26, 14:45 Athens; his rule of 2026-11-01: «Όταν το προϊόν δεν φέρνει φωτογραφία δεν πρέπει να
εμφανίζεται»).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_no_picture.py

For each shop with such products: how many, which other picture columns their rows fill, the site those pictures are on
and the last word of a few of their names. Never a whole address, a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def _name(address: str) -> str:
    parts = urlsplit(address)
    inner = parse_qs(parts.query).get("url", [""])[0]
    path = unquote(inner or parts.path)
    return re.sub(r"[0-9a-f]{12,}|[0-9]{5,}", "#", path.split("?")[0].rsplit("/", 1)[-1])[:70]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    by_picture: Counter = Counter()
    for product in prepared.products:
        by_picture[(str(product.raw.get("merchant_name") or ""), str(product.image_url or ""))] += 1
    columns: dict[str, Counter] = defaultdict(Counter)
    hosts: dict[str, Counter] = defaultdict(Counter)
    names: dict[str, list[str]] = defaultdict(list)
    shops: Counter = Counter()
    every: Counter = Counter()
    kinds: dict[str, Counter] = defaultdict(Counter)
    for product, of_kinds in zip(prepared.products, prepared.kinds):
        shop, picture = str(product.raw.get("merchant_name") or ""), str(product.image_url or "")
        every[shop] += 1
        if not (picture.lower().rsplit("/", 1)[-1].startswith("noimage") or by_picture[(shop, picture)] >= 40):
            continue
        shops[shop] += 1
        kinds[shop].update(kind for kind in of_kinds if not kind.startswith("__"))
        for column, value in product.raw.items():
            if not re.search(r"image|thumb|photo|picture", str(column), re.I) or not str(value or "").strip():
                continue
            columns[shop][str(column)] += 1
            hosts[shop][f"{column} on {urlsplit(str(value)).netloc}"] += 1
            if len(names[shop]) < 6:
                names[shop].append(f"{column}: {_name(str(value))}")
    for shop, many in shops.most_common():
        print(f"W|{shop}|{many} of its {every[shop]}|{dict(columns[shop])}|{dict(hosts[shop].most_common(6))}|{names[shop]}|{dict(kinds[shop].most_common(6))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
