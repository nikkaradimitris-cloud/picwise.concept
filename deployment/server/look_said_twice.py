"""How many cards said one choice twice, as options read from the titles and as sizes named by the shop's page: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_said_twice.py ROOT

ROOT holds the code that says it once (`variant_names.merged_variants`). Every main kind of the pages' tree is searched with all its products
shown; each card's variants are put together as before and as now, and those that differ are counted by kind, with some of both. Titles'
values as the shops write them, never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path


def main(root: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_checks.page_options import NAMED, kept
    from picwise_providers import search_selection as selection
    from picwise_providers import variant_names as names
    from picwise_search import resolve_live_search
    from picwise_surface.reference import _variant_lines

    def before(from_titles, from_pages):
        pages, titles = dict(from_pages), dict(from_titles)
        named = [(kind, values) for kind, values in from_pages if kind.startswith(NAMED)]
        kinds = []
        for kind in names.KINDS:
            if kind == names.COLOURS:
                seen: dict[str, str] = {}
                for value in list(titles.get(kind) or ()) + list(pages.get(kind) or ()):
                    seen.setdefault(names._key(value), value)
                kinds.append((kind, tuple(seen.values())))
            elif kind == names.OPTIONS:
                kinds.extend(named or ([] if pages.get(names.COLOURS) else [(kind, tuple(titles.get(kind) or ()))]))
            else:
                kinds.append((kind, tuple(pages.get(kind) or titles.get(kind) or ())))
        return kept(kinds)

    now = names.merged_variants
    put, differ, examples = Counter(), Counter(), {}
    kind_asked = [""]

    def watched(from_titles, from_pages):
        new, was = now(from_titles, from_pages), before(from_titles, from_pages)
        if new:
            put[kind_asked[0]] += 1
        if new != was:
            differ[kind_asked[0]] += 1
            examples.setdefault(kind_asked[0], []).append((_variant_lines(was), _variant_lines(new)))
        return new

    selection.merged_variants = watched
    tree = json.loads(Path("data/category_pages.json").read_text(encoding="utf-8"))["pages"]
    top = {page["slug"] for page in tree if not page.get("query")}
    asked = [page["query"] for page in tree if page.get("query") and (page.get("under") in top or page.get("department"))]
    resolve_live_search("kettle")
    for query in asked:
        kind_asked[0] = query
        try:
            resolve_live_search(query, shown=100_000)
        except Exception as error:  # noqa: BLE001
            print("X", query, type(error).__name__)
    print(f"{len(asked)} main kinds searched; {sum(put.values()):,} cards name a variant; {sum(differ.values()):,} said one twice")
    for query, count in differ.most_common(30):
        print(f"D|{query}|{count} of {put[query]}")
        for was, new in examples[query][:3]:
            print(f"   {' / '.join(was)}  ->  {' / '.join(new)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
