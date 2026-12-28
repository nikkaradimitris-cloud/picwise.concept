"""The first cards of a list of searches that ask to be read by eye: a read-only look (27/12/2026).

    look_first_cards.py ANSWERS.json SEARCHES.json [--all]

ANSWERS is what `look_page_candidates.py ask` wrote. The first page holds the Recommended and then the cheapest, so what
does not belong to a kind stands there first. A line is printed where one of the first four costs under an eighth of the
middle price, or has a word in its title that a part, a cover or a refill has; with --all, every line.
Titles, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

A_PART = re.compile(
    r"(?<!\w)(?:for|compatible|replacement|spares?|refills?|covers?|cases?|pads?|stand|holder|cables?|adapt[eo]rs?|chargers?|straps?|cleaner|"
    r"filters?|parts?|brackets?|mount|remote|tray|inserts?|liner|protector|sticker|decal|toy|miniature|costume|figure|card|book|poster|print|"
    r"sample|spacer|screws?|hooks?|rings?|clips?|hose|nozzle|blades?|bulbs?|lid|handle|legs?|feet|shelf|rail|wheel|topper|only)(?!\w)",
    flags=re.IGNORECASE,
)


def main(argv: list[str]) -> int:
    answers = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    everything = "--all" in argv
    told = 0
    for query in json.loads(Path(argv[1]).read_text(encoding="utf-8")):
        query = query["query"] if isinstance(query, dict) else query
        row = answers.get(query) or {}
        if not row.get("total"):
            if "--none" in argv:
                print(f"N|{query}|{','.join(row.get('unmatched') or [])}|{row.get('state', '')}")
            continue
        first = row["first"][:int(os.environ.get("PICWISE_LOOK_PRINT", "4"))]
        prices = [float(found.group(1).replace(",", "")) for card in first if (found := re.search(r"\[\D*([\d,]+(?:\.\d+)?)", card))]
        cheap = bool(prices) and row["middle"] >= 15 and min(prices) < row["middle"] / 8
        asked = set(re.findall(r"\w+", query.lower()))
        words = sorted({word.group(0).lower() for card in first for word in A_PART.finditer(card.rsplit(" [", 1)[0])
                        if word.group(0).lower() not in asked and word.group(0).lower().rstrip("s") not in {w.rstrip("s") for w in asked}})
        if not (everything or cheap or words):
            continue
        told += 1
        print(f"F|{query}|{row['total']}|£{row['low']:,.0f} £{row['middle']:,.0f}" + ("|cheap" if cheap else "")
              + (f"|not {','.join(row['unmatched'])}" if row.get("unmatched") else "") + "|" + " ¦ ".join(first))
    print(f"{told} searches told")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
