"""Whose Recommended changes between two versions of the code, and how far each stands from the middle price: a read-only look
(30/12/2026).

    look_recommended_change.py OLD.json NEW.json PAGES.json [SHOWN]

OLD and NEW are what `look_page_candidates.py ask` wrote on the same catalogue; PAGES the site's `data/category_pages.json`: the
searches of its pages are told first, each change of them. Titles, prices and shops' names as the site shows them; never a link
or an id. Always exits 0.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path


def picked(row: dict) -> tuple[str, float] | None:
    if row.get("recommended") != "recommended" or not row.get("first"):
        return None
    found = re.search(r"\[\D*([\d,]+(?:\.\d+)?)", row["first"][0])
    return (row["first"][0], float(found.group(1).replace(",", ""))) if found else None


def far(price: float, middle: float) -> float:
    return max(price / middle, middle / price) if price and middle else 1.0


def main(argv: list[str]) -> int:
    old, new = (json.loads(Path(path).read_text(encoding="utf-8")) for path in argv[:2])
    pages = {page["query"]: page["slug"] for page in json.loads(Path(argv[2]).read_text(encoding="utf-8"))["pages"] if page.get("query") and page["batch"] <= 3}
    shown = int(argv[3]) if len(argv) > 3 else 150
    seen, before, after, changed, none = set(), [], [], [], [0, 0]
    for query, row in new.items():
        was, now = picked(old.get(query) or {}), picked(row)
        key = tuple(sorted(row.get("ids") or []))
        if row.get("total", 0) < 3 or key in seen:
            continue
        seen.add(key)
        none[0] += was is None
        none[1] += now is None
        if was:
            before.append(far(was[1], row["middle"]))
        if now:
            after.append(far(now[1], row["middle"]))
        if (was or ("", 0))[0] != (now or ("", 0))[0]:
            changed.append((query, row, was, now))
    print(f"R|{len(seen)} different answers of three products or more; with no Recommended {none[0]} -> {none[1]}; the Recommended changes in {len(changed)}")
    for limit in (1.1, 1.25, 1.5, 2, 3):
        print(f"R|over {limit} times from the middle price: {sum(1 for one in before if one > limit)} -> {sum(1 for one in after if one > limit)}")
    print(f"R|the middle distance: {statistics.median(before or [1]):.3f} -> {statistics.median(after or [1]):.3f}")
    changed.sort(key=lambda entry: (entry[0] not in pages, -entry[1]["total"]))
    for query, row, was, now in changed[:shown]:
        print(f"R|{'PAGE ' + pages[query] if query in pages else 'search'}|{query}|{row['total']}|middle £{row['middle']:,.2f}|{was[0] if was else 'none'} -> {now[0] if now else 'none'}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
