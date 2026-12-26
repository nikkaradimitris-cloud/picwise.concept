"""One product in two shops of computers, by its barcode: whose price is with VAT, a read-only look (26/12/2026).

GamingKit's own page says £28.14 for a converter its basket charges £33.77 for: the VAT is added in the basket. Its
prices beside Back to the Office's for the same barcode, those that lately fell by one sixth apart from the rest, say
whether the whole shop is so. Titles, prices and shops only. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]
WANTED = ("21WN0072UK", "21SX000VUK", "21WN006WUK", "iPhone 17", "iPhone Air", "iPhone 16", "iPhone 18", "Xbox Wireless Controller", "AirTag", "DualSense", "PlayStation",
          "DS124", "RTX 5060", "RTX 5070", "Ryzen 7 9800X3D", "EV-X", "MX Master", "Kindle", "iPad", "Galaxy S26", "Galaxy A")


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.price_history import read_price_notes
    from picwise_surface.shop_names import shop_display_name

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    by_code: dict[str, dict[str, tuple[float, str, bool]]] = defaultdict(dict)
    print("columns:", sorted({key for product in held.products[:3000] for key in product.raw})[:60])
    for product in held.products:
        name = str(extract_merchant_name(product.raw) or "")
        shop = shop_display_name(name)
        price = parse_price_amount(product.price_text)
        if not price:
            continue
        note = notes.note(name, product.provider_product_id, currency=str(product.currency or ""))
        lost = bool(note is not None and note.kind == "down" and note.runs and abs(note.runs[-1].pence * 1.2 - (note.runs[-1].pence + note.change_pence)) <= 1.6)
        code = re.sub(r"\D", "", str(product.raw.get("ean") or product.raw.get("product_GTIN") or product.raw.get("gtin") or product.raw.get("upc") or "")).lstrip("0")
        if len(code) >= 8:
            by_code[code].setdefault(shop, (float(price), product.title, lost))
        if shop in {"GamingKit", "Back to the Office", "Game Over"} and any(word.lower() in product.title.lower() for word in WANTED):
            print(f"W|{shop}|£{float(price):,.2f}|{'lost' if lost else ''}|{product.title[:110]}")
    pairs = Counter()
    ratios = defaultdict(list)
    for code, shops in by_code.items():
        names = sorted(shops)
        for i, one in enumerate(names):
            for two in names[i + 1:]:
                pairs[(one, two)] += 1
                if {one, two} == {"GamingKit", "Back to the Office"}:
                    mine, other = shops["GamingKit"], shops["Back to the Office"]
                    ratios["lost" if mine[2] else "kept"].append((mine[0] / other[0], mine, other))
    print("the same barcode in two shops:", pairs.most_common(15))
    for kind, rows in ratios.items():
        shares = sorted(ratio for ratio, _mine, _other in rows)
        print(f"GamingKit to Back to the Office, {kind}: {len(rows)}; "
              + (f"middle {statistics.median(shares):.2f}, " + ", ".join(f"{low:.2f}-{high:.2f} {sum(1 for share in shares if low <= share < high)}" for low, high in
                 ((0, .7), (.7, .8), (.8, .85), (.85, .9), (.9, .95), (.95, 1), (1, 1.05), (1.05, 1.1), (1.1, 1.2), (1.2, 1.5), (1.5, 99)))))
        for ratio, mine, other in sorted(rows, key=lambda row: row[0])[:: max(1, len(rows) // 14)][:15]:
            print(f"   {ratio:.2f}: GamingKit £{mine[0]:,.2f}, Back to the Office £{other[0]:,.2f}: {mine[1][:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
