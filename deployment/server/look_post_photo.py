"""What a search shows now, for the post that leads to it: how many, its first cards and their own photos (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_post_photo.py OUT "office chair"

A post that says a price, a count or the Recommended is read again on the day it goes out; changed, it is drawn again. Prints
the count, each of the four cards (the title, the price, its shop, its place from the cheapest, whether it is the Recommended)
and saves their photos in OUT, as large as the shop keeps them. Titles, prices and shops' names only; never an address.
"""
from __future__ import annotations

import gzip
import io
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(HERE)]

from PIL import Image  # noqa: E402

from look_photo_weight import at_width, read, shopify  # noqa: E402


def main(out: str, *searches: str) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    if stated:
        prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface.reference import _build_price_first_cards

    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    resolve_live_search("kettle")
    for query in searches:
        answer = resolve_live_search(query, shown=1000)
        rows = [*(answer.provider_feed_selected_products or ()), *(answer.provider_feed_more_products or ())]
        prices = sorted(parse_price_amount(str(row.get("price_text") or "")) or 0.0 for row in rows)
        cards = _build_price_first_cards(resolution=resolve_live_search(query))
        picked = {str(card.get("name") or "") for card in cards if card.get("recommended")}
        print(f"\nSEARCH {query!r}: {answer.provider_feed_total_count} products of {len({row.get('merchant_name') for row in rows})} shops, "
              f"£{prices[0]:,.2f} to £{prices[-1]:,.2f}, the middle £{prices[len(prices) // 2]:,.2f}" if prices else f"\nSEARCH {query!r}: none")
        for number, row in enumerate(rows[:4], start=1):
            price = parse_price_amount(str(row.get("price_text") or "")) or 0.0
            place = sum(1 for other in prices if other < price) + 1
            title = str(row.get("title") or "")
            print(f"  {number}. {'RECOMMENDED | ' if title in picked or number == 1 and picked else ''}{title} | £{price:,.2f} | {row.get('merchant_name')} | {place} of {len(prices)} from the cheapest | "
                  f"brand {row.get('brand') or '-'} | barcode {'yes' if row.get('gtin') or row.get('ean') else 'no'}")
            url = str(row.get("image_url") or "")
            for width in (2048, 1200, 0):
                try:
                    data, _kind, _status = read(at_width(url, width) if shopify(url) and width else url, "image/webp,image/*,*/*;q=0.8")
                    picture = Image.open(io.BytesIO(data)).convert("RGB")
                except Exception as error:  # noqa: BLE001
                    print("     photo:", type(error).__name__)
                    continue
                name = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")
                picture.save(folder / f"{name}-{number}.jpg", quality=94)
                print(f"     photo {picture.width}x{picture.height}")
                break
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
