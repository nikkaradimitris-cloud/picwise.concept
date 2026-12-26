"""The categories' pages as the site would serve them, each worked out by its own code on the server's
catalogue: a read-only look (owner, 2026-12-25, 15:50).

    PICWISE_PREPARED_CATALOGUE_FILE=... [PICWISE_LOOK_KINDS=...] look_pages_drawn.py [slug ...]

Every page of the tree in the repository, whatever its batch: how many products, their shops and prices, its
first eight, the share of the page above it, a page that holds nearly the same; how long and how much
memory they took; then the pages named, drawn as a visitor gets them, compressed, the products' numbers
taken out. Titles, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import base64
import dataclasses
import gzip
import json
import os
import re
import resource
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def _memory() -> int:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS"):
            return int(line.split()[1]) // 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def main(slugs: list[str]) -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    other_kinds = os.environ.get("PICWISE_LOOK_KINDS", "")
    if other_kinds:
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(other_kinds).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            kinds = [changed.get(place, held) for place, held in enumerate(prepared.kinds)]
            from look_names import as_this_code_names

            products, fields, _places = as_this_code_names(prepared.products, prepared.search_fields)
            return dataclasses.replace(
                prepared, kinds=type(prepared.kinds)(kinds), products=type(prepared.products)(products),
                search_fields=type(prepared.search_fields)(fields),
            )

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_search import resolve_live_search
    from picwise_surface import category_pages, category_view, home_store
    from picwise_surface.category_facts import facts_of, known_facts

    home_store.set_home_store_on_for_tests(True)
    resolve_live_search("kettle")
    tree = category_pages.category_tree()
    # Every batch of the file, to be looked at before it is opened.
    category_pages.set_tree_for_tests(dataclasses.replace(tree, open=max((page.batch for page in tree.pages.values()), default=1)))
    before, began = _memory(), time.monotonic()
    pages = category_pages.open_pages()
    held: dict[str, frozenset] = {}
    slow = []
    for page in pages:
        start = time.monotonic()
        try:
            facts = facts_of(page)
        except Exception as error:  # noqa: BLE001
            print(f"G|{page.slug}|failed {type(error).__name__}: {error}")
            continue
        slow.append((time.monotonic() - start, page.slug))
        if not page.query:
            print(f"G|{page.slug}|a department")
            continue
        ids = frozenset(row.product_id for row in facts.listed)
        above = held.get(page.under)
        twin = next((slug for slug, other in held.items() if len(ids) >= 6 and len(ids & other) >= 0.85 * len(ids | other)), "")
        if facts.count <= len(facts.listed):
            held[page.slug] = ids
        top = facts.shops[0] if facts.shops else None
        status = str(getattr(facts.first, "provider_feed_decision_status", "") or "none")
        print(f"G|{page.slug}|{page.name}|{facts.count}|{len(facts.shops)}|"
              + (f"{100 * top.count // max(1, facts.count)}% {top.name}" if top else "")
              + f"|{facts.low} {facts.middle:,.0f} {facts.high}"
              + ("" if status == "recommended" else f"|{status}")
              + (f"|outside its parent {len(ids - above)}" if above is not None and facts.count <= 240 and ids - above else "")
              + (f"|twin of {twin}" if twin else "")
              + ("|a long title" if len(category_view.page_title(page, facts)) > 70 else ""))
        print("H|" + " ¦ ".join(f"{row.title[:58]} [{row.price} {row.shop[:9]}]" for row in facts.listed[:8]))
    slow.sort(reverse=True)
    print(f"{len(pages)} pages in {time.monotonic() - began:.0f} s, {_memory() - before} MB more (from {before} MB); the slowest " + ", ".join(f"{slug} {took:.1f} s" for took, slug in slow[:5]))
    for slug in slugs:
        page = tree.pages.get(slug)
        if page is None:
            print(f"D|{slug}|no such page")
            continue
        began = time.monotonic()
        text = category_view.render_category_page(page) or ""
        took = 1000 * (time.monotonic() - began)
        text = re.sub(r"pid=[^&\"]+", "pid=0", text)
        text = re.sub(r"data-(?:product|id|pid)[\w-]*=\"[^\"]*\"", "", text)
        packed = base64.b64encode(gzip.compress(text.encode("utf-8"), 9)).decode("ascii")
        print(f"D|{slug}|{len(text) // 1024} KB, {len(packed) // 1024} KB packed, {took:.0f} ms, known {known_facts(slug) is not None}")
        for start in range(0, len(packed), 4000):
            print(f"X|{slug}|{packed[start:start + 4000]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
