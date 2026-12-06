"""The second reading of the categories, asked once for what the site shows now: the products the
AI's first reading put on a broad line, asked again by a stronger model.

Owner, 2026-12-07 00:40 Athens, «Ναι να το φτιάξεις», to: what the first reading (Claude Haiku 5.5)
leaves at a broad line is asked again automatically by a stronger model (Claude Sonnet 5.5), as the
question "is it the kind itself" has two readings; what goes to a closed line leaves the site;
first today's count and the exact cost; nothing on the site before he sees the numbers. A broad
line is one the categories' list keeps open while it closes a line under it ("Electronics" open,
its cables closed: `category_scope.Switches.general`): a product filed there is of none of the
narrower lines, so the list cannot tell whether it is of a closed one (the look of 5/12, 2b:
1,877 such products on the catalogue of 4/12, 1,286 of them with no kind or a doubtful one).

Every morning `deployment/server/shelves_service.py` asks the new ones (its `second_reading`); this
asks, once, those the site shows now, from GitHub's runner with a copy of the server's prepared
catalogue and answers (`.github/workflows/ai-shelves-second.yml`). Its answers go to their own file
(`second-answers.jsonl.gz`, beside the first answers on the server), each with the first line it
was asked about; no code the site runs reads that file until the list's `second` is turned on with
a deployment, on the owner's «ανέβασε».

With `--dry-run`, nothing is asked: the products and keys it would ask, by line, kind and shop, and
the cost worked out from the request's own words (about 3.5 characters a token) and the model's
prices. Asked, it prints what the answers would do on the list: the products whose second line is
closed (they would leave), by line and shop with the cheapest of each; those still on a broad line;
"no line fits" (they stay as they are). Titles, shops, prices and lines only, never a link or a key.

    python3 deployment/server/second_shelves.py CATALOGUE.json.gz --answers FIRST.jsonl.gz \
        [--second KEPT.jsonl.gz] --out SECOND.jsonl.gz [--workers 4] [--budget 1.90] \
        [--stop-after 5400] [--dry-run]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (ROOT, ROOT / "src", HERE):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

LISTED = 25
EXAMPLES = 3
# Characters a token, for a guess of the request's size (English titles with numbers and codes).
CHARS_A_TOKEN = 3.5
# Output tokens an answer, guessed high: {"n":12,"line":4321,"name":"Light Bulbs"} and the array's
# own, with room for the model's own working at effort low.
OUTPUT_TOKENS_AN_ANSWER = 45


def broad_products(
    products: Sequence[Any],
    keys: Sequence[str],
    table: Mapping[str, str],
    switches: Any,
    second: Mapping[str, tuple[str, str]],
) -> list[int]:
    """The places of the products whose first line is a broad one on the list and that the second
    reading has not answered about it."""
    from picwise_providers.ai_shelves import is_slip, second_line_of
    from picwise_providers.category_scope import levels_of

    held: dict[str, bool] = {}
    found = []
    for place, key in enumerate(keys):
        line = table.get(key)
        if not line or is_slip(line):
            continue
        if line not in held:
            held[line] = switches.general(levels_of(line))
        if held[line] and second_line_of(key, line, second) is None:
            found.append(place)
    return found


def estimate(items: Sequence[dict[str, Any]], lines: Sequence[str], workers: int) -> dict[str, float]:
    """The cost of asking these items, worked out from the request's own words and the second
    model's prices: the instructions and the tree written to the cache once a worker and read
    from it on every other call; the products as input; the answers as output."""
    from picwise_ai.client import PRICES_PER_MILLION
    from picwise_ai.shelves import SECOND_MODEL, SECOND_PER_CALL, second_request_kwargs

    prices = PRICES_PER_MILLION[SECOND_MODEL]
    calls = max(1, -(-len(items) // SECOND_PER_CALL)) if items else 0
    request = second_request_kwargs(list(items[:SECOND_PER_CALL]), lines)
    system_tokens = sum(len(part["text"]) for part in request["system"]) / CHARS_A_TOKEN
    product_tokens = sum(len(_item_text(item)) for item in items) / CHARS_A_TOKEN
    output_tokens = OUTPUT_TOKENS_AN_ANSWER * len(items)
    writes = min(max(1, workers), calls)
    cost = (writes * system_tokens * prices["cache_write"]
            + max(0, calls - writes) * system_tokens * prices["cache_read"]
            + product_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000
    return {"calls": calls, "system_tokens": system_tokens, "product_tokens": product_tokens,
            "output_tokens": output_tokens, "cost_usd": cost}


def _item_text(item: Mapping[str, Any]) -> str:
    from picwise_ai.shelves import SECOND_ABOUT_CHARS, item_line

    return item_line(1, dict(item), SECOND_ABOUT_CHARS)


def counts(counter: Counter, listed: int = LISTED) -> str:
    return ", ".join(f"{name} {count:,}" for name, count in counter.most_common(listed)) or "none"


def kind_name(kinds: Iterable[str]) -> str:
    real = sorted(kind for kind in kinds if not kind.startswith("__"))
    if real:
        return ", ".join(real[:2])
    return "doubtful" if "__uncertain_kind__" in kinds else "no kind"


def what_they_do(
    places: Sequence[int],
    products: Sequence[Any],
    keys: Sequence[str],
    kinds: Sequence[frozenset[str]],
    table: Mapping[str, str],
    second: Mapping[str, tuple[str, str]],
    switches: Any,
    shop_of: Any,
) -> list[str]:
    """What the second reading's answers would do on the list, product by product: left out (its
    line closed, or priced under its line's lowest price), still on a broad line, on an open line,
    "no line fits", or not answered."""
    from picwise_providers.ai_shelves import is_slip, second_line_of
    from picwise_providers.category_scope import levels_of

    outcome: Counter = Counter()
    left_by_line: Counter = Counter()
    left_by_shop: Counter = Counter()
    left_by_kind: Counter = Counter()
    moved: Counter = Counter()
    examples: dict[str, list[tuple[float, int, str]]] = {}
    with_a_kind: list[tuple[str, float, int, str]] = []
    for place in places:
        product, key = products[place], keys[place]
        first = table.get(key) or ""
        deeper = second_line_of(key, first, second)
        if deeper is None:
            outcome["not answered"] += 1
            continue
        if not deeper or is_slip(deeper):
            outcome["no line fits (it stays as it is)"] += 1
            continue
        levels = levels_of(deeper)
        moved[f"{first} -> {deeper}"] += 1
        name = ""
        if not switches.is_open(levels):
            closing = switches.closing(levels)
            name = closing.google if closing is not None else " > ".join(levels[:1]) + " (not on the list)"
        else:
            floor = switches.under_floor(levels, product)
            if floor is not None:
                name = f"{floor.google} (under its lowest price)"
        if name:
            outcome["left out (a closed line, or under its line's lowest price)"] += 1
            left_by_line[name] += 1
            left_by_shop[shop_of(product)] += 1
            left_by_kind[kind_name(kinds[place])] += 1
            examples.setdefault(name, []).append((_price(product), place, deeper))
            if any(not kind.startswith("__") for kind in kinds[place]):
                with_a_kind.append((kind_name(kinds[place]), _price(product), place, deeper))
        elif switches.general(levels):
            outcome["still on a broad line (it stays)"] += 1
        else:
            outcome["on an open line (it stays)"] += 1
    lines = [
        "what the answers would do: " + counts(outcome),
        f"  left out by line: {counts(left_by_line)}",
        f"  left out by shop: {counts(left_by_shop, 15)}",
        f"  left out by kind: {counts(left_by_kind, 15)}",
        f"  the most common moves: {counts(moved, 15)}",
    ]
    for name, found in sorted(examples.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:12]:
        for _price_value, place, deeper in sorted(found)[:EXAMPLES]:
            lines.append(f"  {name}: {_card(products[place], shop_of)} | now: {deeper}")
    # Those read as a kind that would leave, every one: the ones a search for their kind finds now.
    for kind, _price_value, place, deeper in sorted(with_a_kind)[:30]:
        lines.append(f"  left out, of a kind ({kind}): {_card(products[place], shop_of)} | now: {deeper}")
    return lines


def _price(product: Any) -> float:
    from picwise_providers.decision_labels import parse_price_amount

    value = parse_price_amount(getattr(product, "price_text", ""))
    return float(value) if value is not None else float("inf")


def _card(product: Any, shop_of: Any) -> str:
    title = " ".join(str(product.title or "").split())
    title = title if len(title) <= 70 else title[:69].rstrip() + "…"
    return f"{product.price_text} {title} ({shop_of(product)})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--answers", type=Path, required=True, help="the first reading's answers")
    parser.add_argument("--second", type=Path, default=None, help="the second reading's answers kept so far")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--budget", type=float, default=1.90)
    parser.add_argument("--stop-after", type=float, default=5400.0, help="seconds")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass

    from picwise_ai.shelves import SECOND_MODEL, SECOND_PER_CALL, second_request_kwargs, taxonomy_lines
    from picwise_providers import category_scope
    from picwise_providers.ai_shelves import key_of, read_answers, read_second
    from picwise_providers.catalogue_cap import shop_of
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure
    from scan_shelves import Asking, Notices, _Recording, groups_of, read_answers as read_kept, report_totals, scan, write_answers

    began = time.monotonic()
    lines = taxonomy_lines()
    switches = category_scope.read_switches()
    prepared = read_prepared_catalogue_to_measure(args.catalogue)
    if prepared is None or not lines or switches is None:
        print("the copy is not a prepared catalogue, or no taxonomy, or no list: nothing to ask")
        return 1
    products = prepared.products
    keys = [key_of(str(product.title or ""), str(product.brand or ""), product.raw) for product in products]
    table = read_answers(args.answers)
    kept = read_kept(args.second) if args.second is not None else {}
    second_before = read_second(args.second) if args.second is not None and args.second.is_file() else {}
    places = broad_products(products, keys, table, switches, second_before)
    broad_lines = sorted(" > ".join(levels) for levels in switches.narrower_closed if switches.is_open(levels))
    print(f"the catalogue: {len(products):,} products; the list's broad lines (open, a line under them closed): "
          f"{len(broad_lines)}: {', '.join(broad_lines)}")
    by_line: Counter = Counter(table.get(keys[place]) for place in places)
    by_kind: Counter = Counter(kind_name(prepared.kinds[place]) for place in places)
    by_shop: Counter = Counter(shop_of(products[place]) for place in places)
    print(f"on a broad line, not answered by the second reading: {len(places):,} products")
    print(f"  by line: {counts(by_line)}")
    print(f"  by kind: {counts(by_kind, 15)}")
    print(f"  by shop: {counts(by_shop, 15)}")
    groups = groups_of([products[place] for place in places], lines)
    firsts = {keys[place]: table.get(keys[place]) or "" for place in places}
    ask = sorted(groups, key=lambda key: (-groups[key].products, key))
    items = [dict(groups[key].item, about=str(groups[key].item.get("about") or "")) for key in ask]
    guess = estimate(items, lines, args.workers)
    print(f"to ask: {len(ask):,} keys ({len(places):,} products), {SECOND_PER_CALL} a call, {SECOND_MODEL}: "
          f"about {guess['calls']:,.0f} calls; the instructions and the tree about {guess['system_tokens']:,.0f} tokens "
          f"(cached), the products about {guess['product_tokens']:,.0f}, the answers about "
          f"{guess['output_tokens']:,.0f}: about ${guess['cost_usd']:.2f}")
    if args.dry_run or not os.environ.get("ANTHROPIC_API_KEY") or not ask:
        print("not asked: " + ("--dry-run" if args.dry_run else "nothing to ask" if not ask else "no ANTHROPIC_API_KEY"))
        if second_before:
            # What the answers kept already would do, over every product on a broad line now.
            every = broad_products(products, keys, table, switches, {})
            print(f"the answers kept ({len(second_before):,}), over the {len(every):,} products on a broad line now:")
            for line in what_they_do(every, products, keys, prepared.kinds, table, second_before, switches, shop_of):
                print(line)
        if not args.dry_run:
            write_answers(args.out, kept)
        return 0

    from picwise_ai.client import ask as ask_api, make_client

    client = _Recording(make_client(timeout=240.0, max_retries=3))

    def ask_fn(request: dict[str, Any]) -> tuple[Any, str]:
        asked = ask_api(request, client=client)
        return asked, client.message

    before = {key: kept.get(key) for key in ask}
    for key in ask:
        record = kept.get(key)
        if record is not None and category_scope.levels_of(record.get("first") or "") != category_scope.levels_of(firsts[key]):
            del kept[key]
    asking = Asking(
        ask_fn=ask_fn, groups=groups, answers=kept, lines=lines, workers=max(1, args.workers), budget=args.budget,
        deadline=time.monotonic() + args.stop_after, out=None, notices=Notices(),
        request_fn=second_request_kwargs,
    )
    unasked = scan(asking, ask, SECOND_PER_CALL)
    for key in ask:
        record = kept.get(key)
        if record is None:
            if before.get(key) is not None:
                kept[key] = before[key]
            continue
        if record is not before.get(key):
            record["first"] = firsts[key]
            record["model"] = SECOND_MODEL
    write_answers(args.out, kept)
    for line in report_totals(asking, began, len(unasked)):
        print(line)
    second_after = read_second(args.out)
    for line in what_they_do(places, products, keys, prepared.kinds, table, second_after, switches, shop_of):
        print(line)
    print(f"done {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
