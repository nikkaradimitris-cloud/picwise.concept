"""Which host keeps each shop's photos, how large they are, and what a width asked of Shopify's image server gives: a
read-only look (26/12/2026). Prints shops, hosts, counts and sizes, never an address. Always exits 0.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_photo_hosts.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(HERE)]

from look_photo_weight import at_width, shopify, weigh  # noqa: E402


def words(rows):
    good = [row for row in rows if row[0]]
    if not good:
        return "none read (" + ", ".join(sorted({row[1] for row in rows})) + ")"
    sizes = [row[2][0] for row in good if row[2]]
    return (f"{sum(row[0] for row in good) / len(good) / 1024:.0f} KB, {min(sizes)}-{max(sizes)} px wide" if sizes
            else f"{sum(row[0] for row in good) / len(good) / 1024:.0f} KB") + (f", {len(rows) - len(good)} not read" if len(good) < len(rows) else "")


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name, large_image_url

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    of_shop = defaultdict(list)
    for product in held.products:
        shop = " ".join(str(extract_merchant_name(product.raw) or "").split())
        main_url = str(product.image_url or "")
        of_shop[shop].append((main_url, large_image_url(product.raw, main_url)))
    print(f"{len(held.products)} products of {len(of_shop)} shops")

    def host(url):
        return ("SHOPIFY " if shopify(url) else "") + urlsplit(url).netloc if url else "-"

    with ThreadPoolExecutor(8) as pool:
        for shop, urls in sorted(of_shop.items(), key=lambda item: -len(item[1])):
            mains, larges = Counter(host(url) for url, _large in urls), Counter(host(large) for _url, large in urls)
            step = max(1, len(urls) // 5)
            some = urls[::step][:5]
            line = f"{shop} | {len(urls)} | card {dict(mains.most_common(2))}: {words(list(pool.map(weigh, [url for url, _ in some])))}"
            large = [url for _url, url in some if url]
            if large:
                line += f" | shop's own {dict(larges.most_common(2))}: {words(list(pool.map(weigh, large)))}"
            small = [at_width(url, 600) for pair in some for url in pair if url and shopify(url)]
            if small:
                line += f" | at 600: {words(list(pool.map(weigh, small[:5])))}"
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
