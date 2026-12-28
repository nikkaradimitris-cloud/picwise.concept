"""The titles that say a pre-order, whole, and the titles a shop's words of its sale leave: a read-only look (28/12/2026).
Titles, kinds and what the feed says of the stock; never a link."""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import without_sale_words

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    cleaned = {}
    for product, kinds in zip(prepared.products, prepared.kinds):
        raw = product.raw or {}
        if re.search(r"(?i)pre[- ]?order|back[- ]?order", product.title):
            stock = {key: raw.get(key) for key in ("in_stock", "stock_status", "availability", "stock_quantity", "pre_order", "is_for_sale") if raw.get(key)}
            print("PRE", sorted(kinds or ()), "|", product.title, "|", raw.get("merchant_name"), "|", stock)
        after = without_sale_words(product.title)
        if after != product.title:
            cleaned.setdefault(re.sub(r"[^a-z]+", " ", product.title.lower().replace(after.lower(), ""))[-30:], []).append((product.title, after))
        if re.search(r"(?i)under ?bed", product.title):
            print("UNDER", sorted(kinds or ()), "|", product.title[:120], "|", raw.get("merchant_product_category_path") or raw.get("product_type"), "|", raw.get("category_name") or raw.get("google_product_category"))
    print("CLEANED", sum(map(len, cleaned.values())))
    for rows in list(cleaned.values())[:40]:
        print("CL", len(rows), "|", " ## ".join(f"{a[:120]} => {b[:100]}" for a, b in rows[:2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
