"""How far the Recommended stands from the middle price of its answer: a read-only look (28/12/2026).

    look_recommended_far.py ANSWERS.json [SHOWN]

ANSWERS is what `look_page_candidates.py ask` wrote. The card of the Recommended says "Mid-priced for this category", and it is
the nearest in price to the middle that carries a barcode: where few do, the nearest can be far. Titles, prices and shops' names
as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    answers = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    shown = int(argv[1]) if len(argv) > 1 else 60
    told, count, sets = [], 0, set()
    for query, row in answers.items():
        if row.get("recommended") != "recommended" or not row.get("first") or not row.get("middle"):
            continue
        found = re.search(r"\[\D*([\d,]+(?:\.\d+)?)", row["first"][0])
        if not found:
            continue
        # A search that answers as another did is told once.
        key = tuple(sorted(row.get("ids") or []))[:50] + (row["total"],)
        if key in sets:
            continue
        sets.add(key)
        count += 1
        ratio = float(found.group(1).replace(",", "")) / float(row["middle"])
        told.append((max(ratio, 1 / ratio), ratio, query, row))
    told.sort(key=lambda entry: -entry[0])
    for limit in (1.25, 1.5, 2, 3):
        print(f"R|over {limit} times from the middle|{sum(1 for entry in told if entry[0] > limit)} of {count} different answers with a Recommended")
    outside = [entry for entry in told if not 0.25 <= entry[3].get("rank", 0.5) <= 0.75]
    print(f"R|outside the middle half of its answer's prices|{len(outside)} of {count}")
    none = [(query, row) for query, row in answers.items() if row.get("total", 0) >= 4 and row.get("recommended") != "recommended"]
    print(f"R|answers of four or more with no Recommended|{len(none)} of {sum(1 for row in answers.values() if row.get('total', 0) >= 4)} searches")
    for query, row in sorted(none, key=lambda entry: -entry[1]["total"])[:shown]:
        print(f"R0|{query}|{row['total']}|middle £{row['middle']:,.0f}|{row['first'][0] if row.get('first') else ''}")
    for far, ratio, query, row in sorted(told, key=lambda entry: -entry[3]["total"] if entry[0] > 1.5 else 1)[:shown]:
        if far > 1.5:
            print(f"R|{query}|{row['total']}|middle £{row['middle']:,.0f}, the Recommended {ratio:.2f} of it, dearer than {100 * row.get('rank', 0):.0f}%|{row['first'][0]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
