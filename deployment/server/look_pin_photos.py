"""The photos of the shops that pay, by search, on sheets to choose from for the posts (26/12/2026). Read-only on the site;
writes pictures in a folder of the runner. Prints titles and prices, never an address.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_pin_photos.py OUT --shops "Living and Home,..." [--pick "search#3" ...] "search" ...
"""
from __future__ import annotations

import argparse
import gzip
import io
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(HERE)]

from PIL import Image, ImageDraw  # noqa: E402

from look_photo_weight import at_width, read, shopify  # noqa: E402

SIDE, COLUMNS, MOST = 300, 6, 12


def slug(words: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")


def photo(url: str, width: int):
    try:
        data, _kind, _status = read(at_width(url, width) if shopify(url) else url, "image/webp,image/*,*/*;q=0.8")
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:  # noqa: BLE001 - a photo that does not come is left out
        return None


def main(argv: list[str]) -> int:
    asked = argparse.ArgumentParser()
    asked.add_argument("out")
    asked.add_argument("--shops", required=True)
    asked.add_argument("--pick", action="append", default=[])
    asked.add_argument("searches", nargs="*")
    given = asked.parse_args(argv)
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search

    shops = {name.strip().casefold() for name in given.shops.split(",")}
    out = Path(given.out)
    out.mkdir(parents=True, exist_ok=True)
    picks: dict[str, set[int]] = {}
    for pick in given.pick:
        words, _hash, number = pick.rpartition("#")
        picks.setdefault(words, set()).add(int(number))
    for query in [*given.searches, *(words for words in picks if words not in given.searches)]:
        answer = resolve_live_search(query, shown=400)
        rows = [*(answer.provider_feed_selected_products or ()), *(getattr(answer, "provider_feed_more_products", ()) or ())]
        kept, seen = [], set()
        for row in rows:
            url = str(row.get("image_url") or "")
            if str(row.get("merchant_name") or "").strip().casefold() in shops and url and url not in seen:
                seen.add(url)
                kept.append(row)
        kept.sort(key=lambda row: str(row.get("provider_product_id") or ""))
        step = max(1, len(kept) // MOST)
        some = kept[::step][:MOST]
        print(f"\nPIN {query!r}: {len(rows)} products, {len(kept)} photos of the shops that pay")
        if query in picks:
            for number in sorted(picks[query]):
                if number <= len(some):
                    row = some[number - 1]
                    large = photo(str(row["image_url"]), 1600)
                    if large is not None:
                        large.save(out / f"{slug(query)}-{number}.jpg", quality=90)
                        print(f"   {number}. saved {large.width}x{large.height} | {str(row.get('title') or '')[:110]} | {row.get('price_text')} | {row.get('merchant_name')}")
            continue
        with ThreadPoolExecutor(6) as pool:
            photos = list(pool.map(lambda row: photo(str(row["image_url"]), 600), some))
        lines = -(-len(some) // COLUMNS)
        sheet = Image.new("RGB", (SIDE * COLUMNS, SIDE * max(1, lines)), "white")
        for place, (row, one) in enumerate(zip(some, photos)):
            x, y = (place % COLUMNS) * SIDE, (place // COLUMNS) * SIDE
            if one is not None:
                one.thumbnail((SIDE - 8, SIDE - 8))
                sheet.paste(one, (x + (SIDE - one.width) // 2, y + (SIDE - one.height) // 2))
            draw = ImageDraw.Draw(sheet)
            draw.rectangle([x, y, x + 34, y + 24], fill="black")
            draw.text((x + 8, y + 5), str(place + 1), fill="white")
            price = parse_price_amount(str(row.get("price_text") or "")) or 0
            print(f"   {place + 1}. £{price:,.0f} | {str(row.get('title') or '')[:90]} | {row.get('merchant_name')}")
        if some:
            sheet.save(out / f"{slug(query)}.jpg", quality=82)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
