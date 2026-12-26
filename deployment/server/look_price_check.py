"""How the prices of the whole catalogue moved in 30 nights, by the cards' own rule: a read-only look for a page of the
UK's prices (owner, 2026-12-26, 14:45 Athens: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_PRICE_NOTES_FILE=... look_price_check.py

How many products cost less and more than the last price their shop kept 7 nights, by how much, by the kinds that have
a page, by shop, and the largest falls, their titles as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.price_history import read_price_notes

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    print(f"notes: {len(notes) if notes else 0}, night {notes.night if notes else '-'}")
    from picwise_search import resolve_live_search
    from picwise_surface import category_pages, home_store
    from picwise_surface.category_facts import work_out_page
    from picwise_surface.home_store_facts import _catalogue_products
    from picwise_surface.shop_names import shop_display_name

    home_store.set_home_store_on_for_tests(True)
    resolve_live_search("kettle")
    began = time.monotonic()
    products = _catalogue_products()
    kinds: Counter[str] = Counter()
    by_shop: dict[str, Counter[str]] = defaultdict(Counter)
    moves = {"down": [], "up": []}
    falls = []
    for product in products:
        shop = str(product.raw.get("merchant_name") or "")
        note = notes.note(shop, product.provider_product_id, currency=str(product.currency or "")) if notes else None
        kind = note.kind if note is not None else "none"
        kinds[kind] += 1
        by_shop[shop_display_name(shop)][kind] += 1
        if kind in moves and note.runs:
            now = note.runs[-1].pence
            before = now + note.change_pence if kind == "down" else now - note.change_pence
            share = 100 * note.change_pence / max(1, before)
            moves[kind].append(share)
            if kind == "down":
                falls.append((share, note.change_pence, before, now, shop_display_name(shop), product.title, note.since))
    print(f"all: {len(products)} products; {dict(kinds)}; {time.monotonic() - began:.2f} s")
    for kind, shares in moves.items():
        if shares:
            cuts = statistics.quantiles(shares, n=20)
            print(f"{kind}: {len(shares)}, 5% {cuts[0]:.0f}, quarter {cuts[4]:.0f}, middle {cuts[9]:.1f}, three quarters {cuts[14]:.0f}, 95% {cuts[18]:.0f}")
            print("   by size: " + ", ".join(f"{low}-{high}% {sum(1 for share in shares if low <= share < high)}" for low, high in ((0, 5), (5, 10), (10, 20), (20, 30), (30, 50), (50, 70), (70, 101))))
    print("shops: " + " ¦ ".join(f"{shop} {sum(counts.values())}: {counts['down']} down {counts['up']} up"
                                 for shop, counts in sorted(by_shop.items(), key=lambda pair: -(pair[1]['down'] + pair[1]['up']))[:40]))
    tree = category_pages.category_tree()
    for page in category_pages.open_pages():
        above = tree.pages.get(page.under)
        if not page.query or above is None or above.under:
            continue
        facts = work_out_page(page, prepared_at=None, notes=notes)
        print(f"K|{above.name}|{page.name}|{facts.count}|{facts.down}|{facts.up}|{facts.noted}")
    falls.sort(key=lambda row: -row[0])
    for title, rows in (("share", falls[:60]), ("pounds", sorted(falls, key=lambda row: -row[1])[:40])):
        for share, change, before, now, shop, name, since in rows:
            print(f"F|{title}|{share:.0f}%|£{before / 100:,.2f} -> £{now / 100:,.2f}|{since}|{shop}|{name[:90]}")
    # What a page could show: a fall of 10 to 60 in a hundred, one shop at most three times, the largest first.
    shown: Counter[str] = Counter()
    for share, change, before, now, shop, name, since in falls:
        if 10 <= share <= 60 and shown[shop] < 3:
            shown[shop] += 1
            print(f"S|{share:.0f}%|£{before / 100:,.2f} -> £{now / 100:,.2f}|{since}|{shop}|{name[:90]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
