"""Every open page of the categories on the server's catalogue of now: a read-only look before a release (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_pages_now.py [batch]

One line a page of the batch asked for: how many, of how many shops, from what price, its Recommended and its first two products;
then the pages of any batch with few products or none, and those that would not stand. Titles, prices and shops only.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(batch: int) -> int:
    from picwise_providers import prepared_catalogue, state
    from picwise_providers.price_history import read_price_notes
    from picwise_surface import category_facts
    from picwise_surface.category_pages import indexed_paths, open_pages, page_path, stands
    from picwise_surface.category_view import page_title, render_category_page

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    state._PREPARED_STATE["prepared"] = held
    state._is_fresh = lambda _prepared: True
    category_facts.notes_for_catalogue = lambda _when: notes
    began = time.perf_counter()
    worked = category_facts.refresh_category_facts(pause=0)
    print(f"{len(held.products):,} products; {worked} of {len(open_pages())} pages' facts in {time.perf_counter() - began:.0f} s; in the sitemap {len(indexed_paths())}")
    few = []
    for page in open_pages():
        facts = category_facts.known_facts(page.slug)
        if facts is None:
            print(f"X|{page.slug}|no facts")
            continue
        if not stands(page) or (page.query and facts.count < 8):
            few.append((page.slug, facts.count, stands(page)))
        if page.batch != batch:
            continue
        first = [*(facts.first.provider_feed_selected_products or ())][:4] if facts.first is not None else []
        best = str(getattr(facts.first, "provider_feed_recommended_product_id", "") or "") if facts.first is not None else ""
        told = " ¦ ".join(("★ " if str(row.get("provider_product_id")) == best else "") + str(row.get("title") or "")[:58] for row in first[:3])
        weight = len(render_category_page(page) or "") // 1024
        print(f"P|{page.slug}|{facts.count}|{len(facts.shops)} shops|{facts.low}|{page_title(page, facts)}|{told}|{weight} KB")
    print("few or none:", few)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 2))
