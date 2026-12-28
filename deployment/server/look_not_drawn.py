"""Searches that find products and draw none: a read-only look (28/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_not_drawn.py ROOT SEARCHES.json [SEARCHES.json ...]

Titles, prices and shops' names only; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "src"), str(Path(__file__).resolve().parent)]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface import reference as R

    searches = []
    for name in sys.argv[2:]:
        rows = json.loads(Path(name).read_text(encoding="utf-8"))
        searches += [row["query"] if isinstance(row, dict) else row for row in rows]
    searches = list(dict.fromkeys(searches))
    began, told, states = time.monotonic(), 0, Counter()
    for query in searches:
        try:
            answer = resolve_live_search(query, shown=100_000)
        except Exception as error:  # noqa: BLE001
            print(f"D|{query}|{type(error).__name__}")
            continue
        state = str(answer.provider_feed_selection_status or "")
        drawn = R.provider_feed_cards_will_render(answer)
        states[(state, drawn)] += 1
        if state == "selected" and not drawn:
            told += 1
            if told > 150:
                continue
            first = answer.provider_feed_selected_products
            why = []
            decision = str(answer.provider_feed_decision_status or "")
            if decision not in R._PRICE_FIRST_DISCLOSURES:
                why.append(f"decision {decision}")
            if not 1 <= len(first) <= 4:
                why.append(f"{len(first)} on the first page")
            for product in first:
                if not R._feed_product_dict_complete(product):
                    why.append("not whole: " + ",".join(k for k in ("title", "price_text", "merchant_name", "image_url", "affiliate_url", "brand", "description", "currency", "availability") if not str(product.get(k) or "").strip()) + f" [{str(product.get('title'))[:50]}]")
                if R._provider_feed_product_blocks_ui(product):
                    why.append(f"blocked: {product.get('purchasability_state')} {product.get('availability_state')} {product.get('card_eligible')} [{str(product.get('title'))[:50]}]")
            if decision == "recommended" and first and str(answer.provider_feed_recommended_product_id or "") != str(first[0].get("provider_product_id") or ""):
                why.append("the Recommended is not first")
            print(f"D|{query}|{answer.provider_feed_total_count}|price first {getattr(answer, 'provider_feed_price_first', None)}|{decision}|{','.join(str(c) for c in answer.provider_feed_selection_reason_codes)}|{' ; '.join(why)}|"
                  + " ¦ ".join(str(product.get("title"))[:50] for product in first))
    print(f"D# {len(searches)} searches in {time.monotonic() - began:.0f} s; {told} found products and drew none; {dict((f'{a} {b}', c) for (a, b), c in states.items())}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
