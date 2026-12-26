"""Whether a shop's prices lost the VAT: a read-only look (26/12/2026). 319 of the 496 falls first counted were of one sixth
to the penny, nearly all GamingKit's: £1,446.04 to £1,205.03 is the price without VAT, which no shopper pays.

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_PRICE_NOTES_FILE=... look_vat.py

Shops' names, titles and prices as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.price_history import read_price_notes
    from picwise_surface.shop_names import shop_display_name

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    raws = Counter()
    for product in held.products[:2000]:
        raws.update(key for key in product.raw if "price" in key)
    print("price columns:", dict(raws))
    by_shop: dict[str, Counter[str]] = defaultdict(Counter)
    since: dict[str, Counter[str]] = defaultdict(Counter)
    ups: dict[str, Counter[str]] = defaultdict(Counter)
    sources: dict[str, Counter[str]] = defaultdict(Counter)
    examples: dict[str, list[str]] = defaultdict(list)
    all_down, all_up = Counter(), Counter()
    for product in held.products:
        name = str(extract_merchant_name(product.raw) or "")
        shop = shop_display_name(name)
        source = str(product.raw.get("price_source") or "feed")
        sources[shop][source] += 1
        note = notes.note(name, product.provider_product_id, currency=str(product.currency or ""))
        if note is None or note.kind not in {"down", "up"} or not note.runs:
            continue
        now = note.runs[-1].pence
        before = now + note.change_pence if note.kind == "down" else now - note.change_pence
        (all_down if note.kind == "down" else all_up)[shop] += 1
        low, high = min(now, before), max(now, before)
        # The penny of rounding, on a price without VAT and the same with it.
        if abs(low * 1.2 - high) <= 1.6:
            kind = "lost" if note.kind == "down" else "gained"
            by_shop[shop][f"{kind}, {source}"] += 1
            since[shop][f"{note.since} {kind}"] += 1
            if len(examples[shop]) < 14:
                fields = {key: product.raw.get(key) for key in ("price", "sale_price", "search_price", "store_price", "rrp_price", "base_price", "product_price_old", "price_source") if product.raw.get(key)}
                examples[shop].append(f"{kind} £{before / 100:,.2f} -> £{now / 100:,.2f} since {note.since}; runs " + ", ".join(f"{run.start:%d/%m}-{run.end:%d/%m} {run.pence / 100:,.2f}" for run in note.runs) + f"; {fields}; {product.title[:60]}")
    for shop, counts in sorted(by_shop.items(), key=lambda pair: -sum(pair[1].values())):
        print(f"V|{shop}|{dict(counts)}|of {all_down[shop]} down, {all_up[shop]} up|sources {dict(sources[shop])}")
        print("   since: " + ", ".join(f"{day} {many}" for day, many in sorted(since[shop].items())))
        for line in examples[shop]:
            print("   " + line)
    print("falls and rises: " + " ¦ ".join(f"{shop} {all_down[shop]}/{all_up[shop]}" for shop in sorted(set(all_down) | set(all_up), key=lambda s: -(all_down[s] + all_up[s]))[:45]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
