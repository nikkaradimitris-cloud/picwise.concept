"""The words of the titles that no kind reads, by shop: a read-only look for new kinds (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_no_kind.py

Of each shop with many: how many have no kind or are in doubt, the last words of their titles counted, and some titles. Titles
and counts only; never an address or an id.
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
    from picwise_providers.normalization import extract_merchant_name

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    none, doubt, whole = Counter(), Counter(), Counter()
    titles = defaultdict(Counter)
    for product, kinds in zip(held.products, held.kinds):
        shop = str(extract_merchant_name(product.raw) or "").strip()
        whole[shop] += 1
        real = {kind for kind in kinds if not kind.startswith("__")}
        if real:
            continue
        (doubt if "__uncertain_kind__" in kinds else none)[shop] += 1
        head = re.split(r" - |\(|,| \| | with | for ", str(product.title or ""))[0].strip()
        titles[shop][head] += 1
    print(f"{sum(whole.values()):,} products; with no kind {sum(none.values()):,}, in doubt {sum(doubt.values()):,}")
    for shop, count in (none + doubt).most_common(34):
        print(f"  {count:5,} of {whole[shop]:5,} | none {none[shop]:5,} | in doubt {doubt[shop]:5,} | {shop}")
    golf = titles["Discount Golf Store"]
    print(f"\n== Discount Golf Store: {len(golf)} names")
    ends = Counter()
    for head, count in golf.items():
        words = re.sub(r"[^A-Za-z/&' ]+", " ", head).lower().split()
        for size in (1, 2, 3):
            if len(words) >= size:
                ends[" ".join(words[-size:])] += 1
    print(" ¦ ".join(f"{name} {count}" for name, count in ends.most_common(230) if count > 2))
    print("\nnames:")
    print(" ¦ ".join(name[:70] for name in sorted(golf))[:14000])
    for shop in ("My Tool Shed", "Tooled Up", "Shopping Ads: Google & Bing", "Living with Luxury", "Webbs Motorcycles", "MoreThisWay"):
        ends = Counter()
        for head, count in titles[shop].items():
            words = re.sub(r"[^A-Za-z/&' ]+", " ", head).lower().split()
            for size in (1, 2):
                if len(words) >= size:
                    ends[" ".join(words[-size:])] += 1
        print(f"\n== {shop}: {len(titles[shop])} names")
        print(" ¦ ".join(f"{name} {count}" for name, count in ends.most_common(260) if count > 1)[:6500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
