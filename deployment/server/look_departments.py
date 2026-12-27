"""What the departments' pages would show with this code: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... [PICWISE_LOOK_KINDS=...] look_departments.py

Run in the checkout whose `data/home_departments.json` is asked. A line a kind: D|department|kind's name|its search|products|lowest
price|its Recommended's price and title; D0 for a kind that would not be shown. Titles and prices as the site shows them. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    if os.environ.get("PICWISE_LOOK_KINDS"):
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            return dataclasses.replace(prepared, kinds=type(prepared.kinds)([changed.get(place, held) for place, held in enumerate(prepared.kinds)]))

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_search import resolve_live_search
    from picwise_surface.home_store import load_departments
    from picwise_surface.home_store_facts import work_out_kind_facts

    resolve_live_search("kettle")
    began = time.monotonic()
    departments = load_departments()
    facts = work_out_kind_facts(departments=departments)
    print(f"{sum(len(items) for items in departments.kinds.values())} kinds asked in {time.monotonic() - began:.0f} s")
    for department, items in departments.kinds.items():
        shown = 0
        for item in items:
            fact = facts.kinds.get(item.query)
            if fact is None or fact.count < 2:
                print(f"D0|{department}|{item.name}|{item.query}|{fact.count if fact else 0}")
                continue
            shown += 1
            pick = f"{fact.pick.price} {fact.pick.title[:70]}" if fact.pick else "-"
            print(f"D|{department}|{item.name}|{item.query}|{fact.count}|{fact.low}|{pick}")
        print(f"{department}: {shown} of {len(items)} shown")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
