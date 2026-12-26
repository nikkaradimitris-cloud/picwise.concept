"""What the categories' pages say beside their lists, on the server's catalogue: a read-only look (owner,
2026-12-26, 14:45 Athens).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_page_tables.py [slug ...]

For each open page: what its kind costs by the fact it is chosen by and by maker, the tyres' marks, how many of its
titles say each fact, and the facts of its first products; then the pages named, drawn as a visitor gets them,
compressed, the products' numbers taken out. Titles, prices, makers' and shops' names as the site shows them; never a
link or an id. Always exits 0.
"""
from __future__ import annotations

import base64
import gzip
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main(slugs: list[str]) -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface import category_pages, category_view, home_store
    from picwise_surface.category_facts import facts_of

    home_store.set_home_store_on_for_tests(True)
    resolve_live_search("kettle")
    told = lambda groups: " ¦ ".join(f"{group.name} {group.count} £{group.low:,.0f} £{group.middle:,.0f}" for group in groups)  # noqa: E731
    for page in category_pages.open_pages():
        if not page.query:
            continue
        facts = facts_of(page)
        print(f"P|{page.batch}|{page.slug}|{facts.count}|{len(facts.shops)}|{facts.company}")
        if facts.groups:
            print(f"K|{page.slug}|{facts.grouped_by}|{told(facts.groups)}")
        if facts.makers:
            print(f"M|{page.slug}|{told(facts.makers)}")
        if facts.loads or facts.speeds:
            print(f"Y|{page.slug}|" + " ¦ ".join(f"{mark.mark} {mark.most} {mark.count}" for mark in facts.loads + facts.speeds))
        with_facts = Counter(len(row.facts) for row in facts.listed)
        if with_facts and set(with_facts) != {0}:
            print(f"F|{page.slug}|" + ",".join(f"{many}:{with_facts[many]}" for many in sorted(with_facts)) + "|"
                  + " ¦ ".join(f"{row.title[:70]} => {' · '.join(row.facts)}" for row in facts.listed[:: max(1, len(facts.listed) // 4)][:4]))
    tree = category_pages.category_tree()
    for slug in slugs:
        page = tree.pages.get(slug)
        if page is None:
            print(f"D|{slug}|no such page")
            continue
        began = time.monotonic()
        text = category_view.render_category_page(page) or ""
        text = re.sub(r"pid=[^&\"]+", "pid=0", text)
        text = re.sub(r"data-(?:product|id|pid)[\w-]*=\"[^\"]*\"", "", text)
        packed = base64.b64encode(gzip.compress(text.encode("utf-8"), 9)).decode("ascii")
        print(f"D|{slug}|{len(text) // 1024} KB, {len(packed) // 1024} KB packed, {1000 * (time.monotonic() - began):.0f} ms")
        for start in range(0, len(packed), 4000):
            print(f"X|{slug}|{packed[start:start + 4000]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
