"""The form of the addresses of photos on servers other than Shopify's, and what a smaller size asked of them gives: a
read-only look (26/12/2026). Prints the form with every name and number blanked, never an address. Always exits 0."""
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

from look_photo_hosts import words  # noqa: E402
from look_photo_weight import shopify, weigh  # noqa: E402

KNOWN = {"images", "image", "stencil", "products", "product", "original", "cdn", "shop", "media", "catalog", "cache", "jpg", "jpeg", "png", "webp",
         "gif", "w", "h", "width", "height", "wp", "content", "uploads", "c", "x", "s", "zoom", "large", "small", "thumb", "artwork", "prodzoom"}


def form(url):
    parts = urlsplit(url)
    text = parts.path + ("?" + parts.query if parts.query else "")
    return re.sub(r"[A-Za-z]+|\d+", lambda m: m[0] if m[0].lower() in KNOWN else ("N" * min(4, len(m[0])) if m[0].isdigit() else "_"), text)[:140]


def smaller(url):
    """Every way to ask the same photo smaller that its address suggests."""
    found = {}
    if "bigcommerce.com" in url:
        if "/images/stencil/" in url:
            for width in (200, 480, 960):
                found[f"stencil {width}"] = re.sub(r"/images/stencil/[^/]+/", f"/images/stencil/{width}x{width}/", url)
        match = re.match(r"(https://[^/]+/s-[^/]+)/products/(\d+)/images/(\d+)/(.+)", url)
        if match:
            for width in (200, 480, 960):
                found[f"stencil of products {width}"] = f"{match[1]}/images/stencil/{width}x{width}/products/{match[2]}/{match[3]}/{match[4]}"
    return {name: other for name, other in found.items() if other != url}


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
        own = large_image_url(product.raw, str(product.image_url or ""))
        if own and not shopify(own) and not shopify(str(product.image_url or "")):
            of_shop[shop].append(own)
    with ThreadPoolExecutor(6) as pool:
        for shop, urls in sorted(of_shop.items(), key=lambda item: -len(item[1]))[:16]:
            forms = Counter(form(url) for url in urls)
            print(f"{shop} | {len(urls)} | {urlsplit(urls[0]).netloc}")
            for one, times in forms.most_common(3):
                print(f"    {times} x {one}")
            some = urls[:: max(1, len(urls) // 24)][:24]
            print(f"    as it is, asked from this site's page: {words(list(pool.map(weigh, some)))}")
            tried = defaultdict(list)
            for url in some:
                for name, other in smaller(url).items():
                    tried[name].append(other)
            for name, others in tried.items():
                print(f"    {name}: {words(list(pool.map(weigh, others)))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
