"""The third batch's candidates, read by eye before any of them is a page: a read-only look (owner, 2026-12-25, 15:50:
«τμηματικά ανεβαζέτα»; 2026-12-26, 14:45).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_batch.py CANDIDATES.json

Each candidate asked as the site asks it, the products with no picture of theirs left out as the next preparation will
leave them out: how many, of which shops, from what price, whether it meets the rule of a page, whether it holds nearly
the same as an open page or an earlier candidate; and twelve of its titles, spread from the cheapest to the dearest.
Titles, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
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

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


# Words a page given to Google does not repeat.
COARSE = re.compile(r"(?i)\b(?:f+u+c+k\w*|f[*#u.@]+c?k\w*|s+h+i+t+\w*|sh[*!1]t\w*|c+u+n+t\w*|c[*u]nt\w*|cock\w*|dick\w*|d[*!1]ck\w*|penis\w*|vagin\w*|pussy|puss[*]\w*|tits?|titt\w*|boobs?|boobies|arse\w*|ass|asshole\w*|a[*$]{2}\w*|bitch\w*|b[*!]tch\w*|bastard\w*|wank\w*|slut\w*|whore\w*|milf\w*|dilf\w*|sex\w*|orgasm\w*|cum|blow ?jobs?|bollock\w*|twat\w*|prick\w*|porn\w*|anal|horny|erection\w*|stripper\w*|piss\w*|crap\w*|bugger\w*|fart\w*|naked|nude)\b")


def main(path: str) -> int:
    from picwise_providers import prepared_catalogue

    catalogue = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(catalogue, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import is_no_picture
    from picwise_providers.product_photos import set_gone_photos
    from picwise_search import resolve_live_search

    held = prepared_catalogue.read_prepared_catalogue_to_measure(catalogue)
    set_gone_photos({str(product.image_url) for product in held.products if is_no_picture(str(product.image_url or ""))})
    del held

    def ask(query: str) -> dict:
        answer = resolve_live_search(query, shown=1_000_000)
        products = sorted(
            ((parse_price_amount(str(product.get("price_text") or "")) or 0.0, product)
             for product in tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())),
            key=lambda pair: pair[0],
        )
        return {
            "ids": frozenset(str(product.get("provider_product_id") or "") for _price, product in products),
            "shops": Counter(str(product.get("merchant_name") or "") for _price, product in products),
            "prices": [price for price, _product in products],
            "brands": [str(product.get("brand") or "") for _price, product in products],
            "titles": [f"{str(product.get('title') or '')[:70]} £{price:,.0f}" for price, product in products],
            "lost": [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())]
            + [f"{term}:{count}" for term, count in (answer.provider_feed_partially_matched_terms or ())],
        }

    listed = json.loads((Path.cwd() / "data" / "category_pages.json").read_text(encoding="utf-8"))["pages"]
    sets = [(page["slug"], ask(page["query"])["ids"]) for page in listed if page.get("query") and page["batch"] <= 2]
    print(f"{len(sets)} pages of batches 1 and 2 read")
    for row in json.loads(Path(path).read_text(encoding="utf-8")):
        found = ask(row["query"])
        many, shops = len(found["ids"]), found["shops"].most_common()
        share = 100 * shops[0][1] / many if many else 100
        why = ("not " + ",".join(found["lost"]) if found["lost"] else f"{many} products" if many < 8 else "one shop" if len(shops) < 2
               else f"{share:.0f}% one shop's" if share > (80 if many < 20 else 95) else "")
        rude = sum(1 for title in found["titles"] if COARSE.search(title))
        makers = Counter(found["brands"]).most_common(6)
        twin = next((name for name, other in sets if many and len(found["ids"] & other) >= 0.85 * len(found["ids"] | other)), "")
        prices = found["prices"]
        print(f"B|{row['name']}|{row['query']}|{row['parent']}|{many}|{len(shops)}|{share:.0f}% {shops[0][0] if shops else ''}|"
              + (f"£{prices[0]:,.0f} £{statistics.median(prices):,.0f} £{prices[-1]:,.0f}" if prices else "") + "|" + (why or "MEETS") + (f"|twin of {twin}" if twin else ""))
        if many and (rude or row["parent"] in ("Fashion", "Home")):
            print(f"C|{row['name']}|coarse {rude}|Bad Shirt Club {found['shops'].get('Bad Shirt Club', 0)}|" + ", ".join(f"{name} {count}" for name, count in makers))
        if not why and not twin:
            sets.append((row["query"], found["ids"]))
            titles = found["titles"]
            step = max(1, (len(titles) - 1) / 11)
            print("T|" + " ¦ ".join(titles[min(len(titles) - 1, round(i * step))] for i in range(min(12, len(titles)))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
