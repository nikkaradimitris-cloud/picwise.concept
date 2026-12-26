"""The price check's figures on the server's own catalogue and price notes: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_PRICE_NOTES_FILE=... look_price_check.py [--leave-out "GamingKit"]

Prints counts, the departments and the list as the page would show it: titles, prices, shops; never an address or an id.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue, state
    from picwise_providers.price_history import read_price_notes
    from picwise_surface import category_facts, price_check
    from picwise_surface.category_pages import open_pages

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    if notes is None:
        print("no price notes could be read")
        return 0
    state._PREPARED_STATE["prepared"] = held
    state._is_fresh = lambda _prepared: True
    price_check.notes_for_catalogue = category_facts.notes_for_catalogue = lambda _when: notes
    began = time.perf_counter()
    first = price_check.price_check_now()
    print(f"asked at once: {time.perf_counter() - began:.1f} s, {len(first.falls) if first else 'no page'} falls")
    began = time.perf_counter()
    worked = category_facts.refresh_category_facts(pause=0)
    print(f"{worked} of {len(open_pages())} pages' facts in {time.perf_counter() - began:.0f} s")
    began = time.perf_counter()
    price_check.refresh_price_check()
    check = price_check.current_price_check()
    print(f"worked out again in {time.perf_counter() - began:.1f} s")
    if check is None:
        print("no page")
        return 0
    print(f"followed {check.products:,} in {check.shops} shops | down {check.down:,} | up {check.up:,} | brought back {check.back:,}")
    print(f"few shops: {check.down_shops} | rises' part {check.up_part:.2f}")
    for row in check.departments:
        print(f"  {row.name:22s} {row.products:7,} | down {row.down:5,} {row.fall or 0:5.1f}% | up {row.up:5,} {row.rise or 0:5.1f}% | {row.href}")
    for fall in check.falls:
        print(f"  {fall.percent:4.0f}% | {fall.item.price}, {fall.item.fall_pence / 100:,.2f} less since {fall.item.since} | {fall.item.title[:80]} | {fall.item.shop} | {fall.page.slug}")
    print(f"the page: {len(price_check.render_price_check(check)) // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
