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
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name, is_no_picture
    from picwise_providers.price_history import DOWN, UP, read_price_notes
    from picwise_surface import price_check

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    if notes is None:
        print("no price notes could be read")
        return 0
    print(f"the notes of {notes.night}, {len(notes):,}; the catalogue of {held.prepared_at:%d/%m %H:%M} UTC, the same preparation: {notes.prepared_at == held.prepared_at}")
    out = {"gamingkit"}
    rows = [(product, kinds) for product, kinds, used in zip(held.products, held.kinds, held.non_new)
            if not used and not is_no_picture(str(product.image_url or "")) and str(extract_merchant_name(product.raw) or "").strip().casefold() not in out]
    began = time.perf_counter()
    check = price_check.work_out(rows, notes, prepared_at=held.prepared_at)
    print(f"worked out in {time.perf_counter() - began:.1f} s")
    if check is None:
        print("too few changes: no page")
        return 0
    print(f"followed {check.products:,} in {check.shops} shops | down {check.down:,} | up {check.up:,} | falls that bring a price back {check.back:,} ({100 * check.back / max(1, check.down):.0f}%)")
    for row in check.departments:
        print(f"  {row.name:22s} {row.products:7,} | down {row.down:5,} {row.fall or 0:5.1f}% | up {row.up:5,} {row.rise or 0:5.1f}%")
    by_shop = {DOWN: Counter(), UP: Counter()}
    for product, _kinds in rows:
        shop = str(extract_merchant_name(product.raw) or "").strip()
        note = notes.note(shop, product.provider_product_id)
        if note is not None and note.kind in by_shop:
            by_shop[note.kind][shop] += 1
    print("  down by shop:", ", ".join(f"{shop} {count}" for shop, count in by_shop[DOWN].most_common(12)))
    print("  up by shop:", ", ".join(f"{shop} {count}" for shop, count in by_shop[UP].most_common(12)))
    for fall in check.falls:
        print(f"  {fall.percent:4.0f}% | {fall.before} -> {fall.item.price} since {fall.item.since} | {fall.item.title[:80]} | {fall.item.shop}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
