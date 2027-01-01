"""What the open pages of a plain kind are made of (1 January 2027): "spanners" held 76 torque wrenches and 67 pipe wrenches among 346. For each,
the words its titles say right before the kind's own noun, and the titles that say no noun of it. Read-only; titles alone, no shop.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_page_made_of.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def singular(word: str) -> str:
    return re.sub(r"(?<=[a-z]{2})(?:(?<=ch|sh|ss)es|(?<!s)s)$", "", word)


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_search import resolve_live_search
    from picwise_surface.category_pages import open_pages

    began, asked = time.monotonic(), 0
    for page in open_pages():
        reading = understand_product_query(page.query) if page.query else None
        if reading is None or not reading.concept_id or reading.filters or reading.specs:
            continue
        found = resolve_live_search(page.query, shown=400)
        titles = [str(product.get("title") or "") for product in (*found.provider_feed_selected_products, *(found.provider_feed_more_products or ()))]
        if not titles:
            continue
        asked += 1
        nouns = {singular(name.lower().split()[-1]) for name in get_product_concepts_by_id()[reading.concept_id].english}
        said: Counter[str] = Counter()
        silent: list[str] = []
        for title in titles:
            words = [singular(word) for word in re.findall(r"[a-z][a-z'-]+", re.split(r" - |\||\(", title.lower())[0])]
            at = next((i for i in range(len(words) - 1, -1, -1) if words[i] in nouns), None)
            if at is None:
                silent.append(title)
                said["(no noun) " + " ".join(words[-2:])] += 1
            else:
                said[" ".join(words[max(0, at - 1) : at + 1])] += 1
        print(f"M|{page.slug}|{found.provider_feed_total_count or len(titles)}|read {len(titles)}|" + "; ".join(f"{name} {count}" for name, count in said.most_common(22)) + f"|silent {len(silent)}: " + " ¦ ".join(title[:60] for title in silent[:: max(1, len(silent) // 4)][:4]))
    print(f"T|{asked} pages of a plain kind, {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
