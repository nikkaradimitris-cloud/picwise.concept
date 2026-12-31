"""Pages of two facts together, "black outdoor wall lights", "oak king size beds": which ones the catalogue can carry: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_two_facts.py ROOT ANSWERS.json

Google has in its index what it reads of our pages within hours, and the first of them on its first page is one of a colour and a kind ("grey
wall lights", place 8). So: for every page whose parts are open, each two of its parts under different headings (a colour and a material, a
size and a kind), the products both hold; where they are enough for a page by the rule (8 of 2 companies, none over its share) and are not
nearly all of either part, the search of both words asked as a visitor would, and told when it answers with those products. ANSWERS: what
`look_page_candidates.py ask` found for the pages' own searches. Titles, prices, shops' names as the site shows them; never a link or an id.
Always exits 0.
"""
from __future__ import annotations

import gzip
import itertools
import json
import os
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

# In what order the words stand before the kind: "black", "oak", then the rest.
_ORDER = {"colour": 0, "material": 1, "brand": -1}


def main(root: str, answers: str) -> int:
    found = json.loads(Path(answers).read_text(encoding="utf-8"))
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
    from picwise_surface.shop_names import company_of

    tree = pages.category_tree()
    ids = {slug: frozenset((found.get(page.query) or {}).get("ids") or ()) for slug, page in tree.pages.items() if page.query}
    asked = resolve_live_search("kettle")
    del asked
    have = {pages.query_key(page.query) for page in tree.pages.values() if page.query}
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shop_of = {str(product.provider_product_id): str((product.raw or {}).get("merchant_name") or getattr(product, "merchant_name", "") or "") for product in held.products}
    del held

    def rule(some: frozenset) -> str:
        shops = Counter(company_of(shop_of.get(one, "")) or shop_of.get(one, "") for one in some)
        if len(some) < 8:
            return "few"
        if len(shops) < 2:
            return "one company"
        share = shops.most_common(1)[0][1] / len(some)
        return f"{100 * share:.0f}%" if share > (0.80 if len(some) < 20 else 0.95) else ""

    tried = passing = 0
    why: Counter = Counter()
    seen: list[frozenset] = []
    began = time.monotonic()
    for slug, above in tree.pages.items():
        if not pages.is_open(above, tree) or not above.query:
            continue
        parts = [tree.pages[one] for one in tree.children.get(slug, ()) if pages.is_open(tree.pages[one], tree)]
        for one, other in itertools.combinations(parts, 2):
            if one.by == other.by and one.by != "type":
                continue
            both = ids.get(one.slug, frozenset()) & ids.get(other.slug, frozenset())
            tried += 1
            reason = rule(both)
            if not reason and len(both) > 0.85 * min(len(ids[one.slug]), len(ids[other.slug])):
                reason = "nearly all of a part"
            if reason:
                why[re.sub(r"\d+%", "one shop's share", reason)] += 1
                continue
            first, second = sorted((one, other), key=lambda page: _ORDER.get(page.by, 2))
            own = [pages.own_words(page.name, above.name) for page in (first, second)]
            kind = above.query
            # The words of each part's own search that are not the kind's: "black", "outdoor".
            words = [pages.own_words(page.query, kind) for page in (first, second)]
            tail = [word for word in words if word.split(" ", 1)[0] in ("with", "for")]
            query = " ".join([*(word for word in words if word not in tail), kind, *tail])
            if pages.query_key(query) in have:
                why["has a page"] += 1
                continue
            answer = resolve_live_search(query, shown=100_000)
            if not provider_feed_cards_will_render(answer):
                why["its search finds nothing"] += 1
                continue
            products = tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())
            got = frozenset(str(product.get("provider_product_id") or "") for product in products)
            alike = len(got & both) / max(1, len(got | both))
            left = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())]
            if left or alike < 0.8 or rule(got):
                why["its search answers with others"] += 1
                print(f"O|{query}|both {len(both)}|search {len(got)}|alike {100 * alike:.0f}%|{'not ' + ','.join(left) if left else rule(got)}")
                continue
            twin = next((True for some in seen if len(some & got) >= 0.85 * len(some | got)), False)
            if twin:
                why["a twin of another"] += 1
                continue
            seen.append(got)
            passing += 1
            prices = sorted(price for price in (parse_price_amount(str(product.get("price_text") or "")) or 0.0 for product in products) if price)
            shops = Counter(shop_of.get(one_id, "?") for one_id in got).most_common(3)
            titles = [str(product.get("title") or "")[:52] for product in products[:3]]
            print(f"2|{slug}|{first.by}+{second.by}|{own[0]} + {own[1]}|{query}|{len(got)}|{len(set(shop_of.get(i, '') for i in got))} shops|{100 * shops[0][1] // len(got)}% {shops[0][0][:18]}|£{prices[0]:,.0f} £{statistics.median(prices):,.0f} £{prices[-1]:,.0f}|" + " ¦ ".join(titles))
    print("pairs of parts", tried, "| pages they could be", passing, "|", dict(why), f"| {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1], sys.argv[2]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(traceback.format_exc().splitlines(True)[-8:]))
        raise SystemExit(0)
