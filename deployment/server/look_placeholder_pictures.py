"""Pictures that show no product: a read-only look (owner, 2026-12-26, 14:45 Athens; a card of "amd motherboard" showed
"Image Coming Soon" on 26/12).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_placeholder_pictures.py [search ...]

A picture many different products of one shop share is no picture of any of them: for each shop, the pictures that
five products or more with other first words share, by the picture's file name alone; then, for each search given, its
Recommended and first cards with their prices. Titles, prices and shops' names as the site shows them; never a link or
an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

_SAYS_NONE = re.compile(r"(?:no|coming|awaiting|missing|default|placeholder|unavailable|not)[\s_-]*(?:image|img|photo|picture|soon|available)|placeholder|coming[\s_-]*soon|noimage", re.I)


def main(searches: list[str]) -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    shared: dict[tuple[str, str], set[str]] = defaultdict(set)
    named: dict[str, int] = defaultdict(int)
    without = defaultdict(int)
    for product in prepared.products:
        shop = str(product.raw.get("merchant_name") or "")
        picture = str(product.image_url or "").strip()
        if not picture:
            without[shop] += 1
            continue
        shared[(shop, picture)].add(str(product.title))
        name = unquote(urlsplit(picture).path.rsplit("/", 1)[-1])
        if _SAYS_NONE.search(name):
            named[f"{shop}|{re.sub(r'[0-9a-f]{16,}|[0-9]{5,}', '#', name)[:60]}"] += 1
    rows = []
    for (shop, picture), titles in shared.items():
        words = {" ".join(re.findall(r"\w+", title.lower())[:3]) for title in titles}
        if len(words) >= 5:
            rows.append((len(titles), len(words), shop, re.sub(r"[0-9a-f]{16,}|[0-9]{5,}", "#", unquote(urlsplit(picture).path.rsplit("/", 1)[-1]))[:60], sorted(titles)[:2]))
    rows.sort(reverse=True)
    print(f"{len(prepared.products)} products, {sum(without.values())} without a picture: {dict(without)}")
    for many, words, shop, name, titles in rows[:60]:
        print(f"I|{shop}|{many} products, {words} different|{name}|" + " ¦ ".join(title[:60] for title in titles))
    for key, many in sorted(named.items(), key=lambda pair: -pair[1])[:40]:
        print(f"N|{key}|{many}")
    from picwise_search import resolve_live_search

    for search in searches:
        answer = resolve_live_search(search)
        chosen = str(answer.provider_feed_recommended_product_id or "")
        cards = [
            f"{'RECOMMENDED ' if chosen and str(product.get('provider_product_id')) == chosen else ''}{str(product.get('title'))[:90]} £{product.get('price_text')} [{product.get('merchant_name')}]"
            for product in answer.provider_feed_selected_products
        ]
        print(f"R|{search}|{answer.provider_feed_total_count}|" + " ¦ ".join(cards))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
