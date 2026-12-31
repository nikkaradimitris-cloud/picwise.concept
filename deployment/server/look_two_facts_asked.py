"""The pages of two facts chosen from `look_two_facts.py`, each asked by its own search and read: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_two_facts_asked.py ROOT ANSWERS.json CHOSEN.json

For each: how many products of how many companies, the largest share, the words its search left out, an open or waiting page (or one before
it here) with nearly the same products, how much of the page above it is, and titles spread over its whole list, to be read by eye. ANSWERS:
what `look_page_candidates.py ask` found for the pages' own searches. Never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import statistics
import sys
from collections import Counter
from pathlib import Path


def main(root: str, answers: str, chosen: str) -> int:
    found = json.loads(Path(answers).read_text(encoding="utf-8"))
    rows = json.loads(Path(chosen).read_text(encoding="utf-8"))
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_search import resolve_live_search
    from picwise_surface import category_pages as pages
    from picwise_surface.reference import provider_feed_cards_will_render
    from picwise_surface.shop_names import company_of, shop_display_name

    tree = pages.category_tree()
    sets = {slug: frozenset((found.get(page.query) or {}).get("ids") or ()) for slug, page in tree.pages.items() if page.query}
    resolve_live_search("kettle")
    good = 0
    for row in rows:
        answer = resolve_live_search(row["query"], shown=100_000)
        if not provider_feed_cards_will_render(answer):
            print(f"A|{row['slug']}|NO: finds nothing")
            continue
        products = tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())
        got = frozenset(str(product.get("provider_product_id") or "") for product in products)
        shops = Counter(str(product.get("merchant_name") or "") for product in products)
        companies = Counter()
        for shop, count in shops.items():
            companies[company_of(shop) or company_of(shop_display_name(shop)) or shop] += count
        share = companies.most_common(1)[0][1] / max(1, len(products))
        left = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())]
        some = [f"{term}:{count}" for term, count in (answer.provider_feed_partially_matched_terms or ())]
        twin = next((slug for slug, other in sets.items() if other and len(got & other) >= 0.85 * len(got | other)), "")
        above = sets.get(row["under"], frozenset())
        why = ("not " + ",".join(left) if left else "few" if len(products) < 8 else "one company" if len(companies) < 2 else f"share {100 * share:.0f}%" if share > (0.80 if len(products) < 20 else 0.95) else f"twin of {twin}" if twin else "")
        prices = sorted(price for price in (parse_price_amount(str(product.get("price_text") or "")) or 0.0 for product in products) if price)
        ordered = sorted(products, key=lambda product: parse_price_amount(str(product.get("price_text") or "")) or 0.0)
        titles = list(dict.fromkeys(str(product.get("title") or "")[:58] for product in ordered))
        spread = titles if len(titles) <= 9 else [titles[round(place * (len(titles) - 1) / 8)] for place in range(9)]
        good += not why
        print(f"A|{row['slug']}|{'NO: ' + why if why else 'yes'}|{len(products)}|{len(companies)} companies|{100 * share:.0f}% {companies.most_common(1)[0][0][:16]}|{'' if str(answer.provider_feed_decision_status) == 'recommended' else 'no Recommended '}{' '.join(some)}|"
              f"of {row['under']} {100 * len(got & above) / max(1, len(above)):.0f}%, outside it {len(got - above)}|£{prices[0]:,.0f} £{statistics.median(prices):,.0f} £{prices[-1]:,.0f}|" + " ¦ ".join(spread))
        if not why:
            sets[row["slug"]] = got
    print("asked", len(rows), "good", good)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(*sys.argv[1:4]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(traceback.format_exc().splitlines(True)[-8:]))
        raise SystemExit(0)
