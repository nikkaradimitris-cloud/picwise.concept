"""What the site's own search answers for each candidate page for Google: a read-only look
(owner, 2026-12-25: «δες πόσες υποκατηγορίες έχει, φτιάξε τα pages»).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_page_candidates.py CANDIDATES.json [--titles 4]

For each candidate (name, query, parent), the search as the site makes it, with no AI and kept nowhere:
how many products, shops, the share of the largest, the lowest, middle and highest price, the share of
its parent's products it holds, an earlier candidate with nearly the same products, the words it could
not match, the time it took; and the first titles as its page would show them. Titles, prices and shops'
names as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Iterable

LEAST = 6


def _ready() -> None:
    root = Path(__file__).resolve().parents[2]
    for folder in (root, root / "src"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


def main(argv: Iterable[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidates", type=Path)
    parser.add_argument("--titles", type=int, default=4)
    args = parser.parse_args(list(argv))
    _ready()
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.state import peek_search_catalogue_counts, prepared_catalogue_status
    from picwise_search import resolve_live_search
    from picwise_surface.reference import provider_feed_cards_will_render

    began = time.monotonic()
    resolve_live_search("kettle")
    print("the catalogue:", prepared_catalogue_status(), peek_search_catalogue_counts(), f"loaded in {time.monotonic() - began:.0f} s")
    rows = json.loads(args.candidates.read_text(encoding="utf-8"))
    sets: dict[str, frozenset[str]] = {}
    order: list[tuple[str, frozenset[str]]] = []
    took_all = []
    for row in rows:
        began = time.monotonic()
        try:
            answer = resolve_live_search(row["query"], shown=100_000)
        except Exception as error:  # noqa: BLE001
            print(f"P|{row['name']}|failed {type(error).__name__}")
            continue
        took = time.monotonic() - began
        took_all.append(took)
        if not provider_feed_cards_will_render(answer):
            print(f"P|{row['name']}|0|{getattr(answer, 'resolver_state', '')}|{getattr(answer, 'provider_feed_selection_status', '')}")
            continue
        products = tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())
        ids = frozenset(str(product.get("provider_product_id") or "") for product in products)
        sets[row["name"]] = ids
        shops = Counter(str(product.get("merchant_name") or "") for product in products)
        prices = sorted(price for price in (parse_price_amount(str(product.get("price_text") or product.get("price") or "")) or 0.0 for product in products) if price)
        total = int(answer.provider_feed_total_count or 0)
        unmatched = ",".join(str(term) for term in (answer.provider_feed_unmatched_query_terms or ()))
        partial = ",".join(f"{term}:{count}" for term, count in (answer.provider_feed_partially_matched_terms or ()))
        parent = sets.get(row.get("parent") or "")
        share = f"{100 * len(ids & parent) / max(1, len(parent)):.0f}%" if parent else "-"
        twin = ""
        if len(ids) >= LEAST:
            for name, other in order:
                if len(ids & other) >= 0.85 * len(ids | other):
                    twin = name
                    break
            order.append((row["name"], ids))
        top = shops.most_common(1)[0] if shops else ("", 0)
        print(f"P|{row['name']}|{total}|{len(products)}|{len(shops)}|{100 * top[1] // max(1, len(products))}% {top[0]}|"
              f"£{prices[0] if prices else 0:,.0f} £{statistics.median(prices) if prices else 0:,.0f} £{prices[-1] if prices else 0:,.0f}|"
              f"of parent {share}|twin {twin}|not {unmatched}|some {partial}|{answer.provider_feed_decision_status}|{1000 * took:.0f} ms")
        if total >= LEAST and not unmatched:
            shown = []
            for product in products[:args.titles]:
                shown.append(f"{str(product.get('title') or '')[:78]} [{str(product.get('price_text') or product.get('price') or '')} {str(product.get('merchant_name') or '')[:16]}]")
            print("T|" + " ¦ ".join(shown))
    if took_all:
        took_all.sort()
        print(f"{len(took_all)} searches, {sum(took_all):.0f} s; the middle {1000 * took_all[len(took_all) // 2]:.0f} ms, the slowest {1000 * took_all[-1]:.0f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
