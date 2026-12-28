"""The trial of the line of Google's taxonomy the AI names for a shop's products from their titles alone (the general
manager's order, step 1). On GitHub's runner, never on the server; read-only: nothing on the server or the site changes.

The Happy Puzzle Company, joined at Awin and paying, never arrives: its rows carry a title, prices and links and nothing
else (look 52190693275), and the contract asks of every card "a product type or category". Whether to let the AI's line,
named from the title, be that category is the owner's (a change of the contract). This trial gives him the numbers:
Claude Haiku asked as the night's shelves ask (`picwise_ai.shelves`: the same tree, the same rule, 50 products a call),
each answer checked against the taxonomy; then each line held against his categories' list (`data/category_switches.json`:
open, closed, under its lowest price), with the cost.

    python3 trial_titles_lines.py ROWS.jsonl --budget 0.40

The repository is public and so is this log: counts, lines, titles and prices only; the key is never printed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def main(argv: list[str] | None = None) -> int:
    from picwise_ai.shelves import PER_CALL, checked_lines, levels, request_kwargs, taxonomy_lines
    from picwise_providers.category_scope import read_switches

    parser = argparse.ArgumentParser()
    parser.add_argument("rows", type=Path)
    parser.add_argument("--budget", type=float, default=0.40)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.rows.read_text(encoding="utf-8").splitlines() if line.strip()]
    items = [{"title": row.get("t", ""), "price": f"{row.get('p', '')} {row.get('c', '')}".strip()} for row in rows if row.get("t")]
    print(f"rows {len(rows):,}; with a title {len(items):,}; different titles {len({item['title'] for item in items}):,}")
    if not items or not os.environ.get("ANTHROPIC_API_KEY"):
        print("not asked: " + ("no rows" if not items else "no ANTHROPIC_API_KEY"))
        return 0
    from picwise_ai.client import ask, make_client

    lines = taxonomy_lines()
    client = make_client(timeout=120.0, max_retries=2)
    answers: list[str | None] = []
    cost, dearest, calls, failed = 0.0, 0.0, 0, 0
    for start in range(0, len(items), PER_CALL):
        if cost + (1.5 * dearest if calls else 0.02) > args.budget:
            print(f"stopped at the budget: {len(items) - start:,} not asked")
            break
        batch = items[start:start + PER_CALL]
        asked = ask(request_kwargs(batch, lines), client=client)
        calls += 1
        cost += asked.cost_usd
        dearest = max(dearest, asked.cost_usd, 0.002)
        if asked.error or asked.answer is None:
            failed += 1
        found = checked_lines(asked.answer, len(batch), lines)
        answers.extend(found.get(number) for number in range(1, len(batch) + 1))
    asked_items = items[:len(answers)]
    switches = read_switches()
    told = Counter()
    tops, deepest = Counter(), Counter()
    samples: list[str] = []
    for item, line in zip(asked_items, answers):
        if line is None:
            told["no answer or refused"] += 1
            continue
        if line == "":
            told["no line fits"] += 1
            continue
        names = levels(line)
        tops[names[0]] += 1
        deepest[" > ".join(names[:3])] += 1
        state = "a line"
        if switches is not None:
            state = "open" if switches.is_open(names) else "closed by his list"
            floor = switches.floor(names)
            if state == "open" and floor is not None and getattr(floor, "min_price", None):
                try:
                    if float(item["price"].split()[0]) < float(floor.min_price):
                        state = "open, under its lowest price"
                except (ValueError, IndexError):
                    pass
        told[state] += 1
        if len(samples) < 20 and len(samples) * 90 <= len(asked_items):
            samples.append(f"  {item['title'][:70]} ({item['price']}) -> {line}")
    print(f"asked {len(asked_items):,} in {calls} calls ({failed} failed); ${cost:.4f}")
    print("answers: " + ", ".join(f"{name} {count:,}" for name, count in told.most_common()))
    print("by department: " + ", ".join(f"{name} {count:,}" for name, count in tops.most_common()))
    print("the lines, three deep, the most first:")
    for name, count in deepest.most_common(15):
        print(f"  {count:,}  {name}")
    print("a few, as asked:")
    for line in samples:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
