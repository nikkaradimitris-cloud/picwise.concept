"""Why the first reading leaves a joined shop's rows out: a read-only look on GitHub's runner (27/12/2026).

    look_rows_held.py joined.bin

Of each shop: its rows, by currency, by what its stock says, how many have a price, a category's words, a picture, and five
titles. Titles, words and counts only; never an address, an id or a link.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(path: str) -> int:
    from picwise_providers import awin_adapter

    told, titles, words = defaultdict(Counter), defaultdict(list), defaultdict(Counter)
    keep = awin_adapter.second_row_keep_of(set())

    def take(row: dict) -> None:
        shop = " ".join(str(row.get("merchant_name") or "").split()) or "(no name)"
        count = told[shop]
        count["rows"] += 1
        count["kept"] += 1 if keep(row) else 0
        count["currency " + (str(row.get("currency") or "").strip().upper() or "none")] += 1
        price = str(row.get("search_price") or row.get("price") or "").strip()
        count["price " + ("none" if price in ("", "0", "0.00") else "given")] += 1
        for column in ("in_stock", "stock_status", "is_for_sale", "stock_quantity"):
            value = str(row.get(column) or "").strip().lower()
            count[f"{column}={value if len(value) < 14 and not value.isdigit() or value in ('0', '1') else 'a number'}"] += 1
        for column in ("merchant_product_category_path", "category_name", "merchant_category", "merchant_product_third_category", "product_type"):
            value = str(row.get(column) or "").strip()
            count[f"{column} {'filled' if value else 'empty'}"] += 1
            if value:
                words[(shop, column)][value[:60]] += 1
        for column in ("merchant_image_url", "aw_image_url", "large_image", "merchant_deep_link", "ean", "description"):
            count[f"{column} {'filled' if str(row.get(column) or '').strip() else 'empty'}"] += 1
        if count["rows"] % 90 == 1 and len(titles[shop]) < 25:
            titles[shop].append(f"{str(row.get('product_name') or '')[:80]} {price}")

    print("errors:", awin_adapter.read_feed_rows_into(path, take))
    for shop, count in sorted(told.items(), key=lambda pair: -pair[1]["rows"]):
        print(f"\n== {shop}: {count.pop('rows'):,} rows, {count.pop('kept', 0):,} read on")
        print("   " + "; ".join(f"{what} {number:,}" for what, number in sorted(count.items())))
        for (name, column), values in words.items():
            if name == shop:
                print(f"   {column}: " + "; ".join(f"{value} {number:,}" for value, number in values.most_common(14)))
        print("   " + " ¦ ".join(titles[shop]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
