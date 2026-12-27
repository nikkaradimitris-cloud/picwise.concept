"""Every title the code of this folder would not show (`eligibility.title_not_shown`), each once, by shop: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_titles_not_shown.py [--also PATTERN]

With --also, the titles that match a pattern beside them, to see what else a word stands in. Never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(argv: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.eligibility import title_not_shown
    from picwise_providers.normalization import extract_merchant_name

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    left, count = defaultdict(set), defaultdict(int)
    also = [re.compile(pattern, re.I) for pattern in argv if pattern != "--also"]
    beside = defaultdict(lambda: defaultdict(int))
    for product in held.products:
        shop = " ".join(str(extract_merchant_name(product.raw) or "").split())
        title = str(product.title or "")
        if title_not_shown(title, str(product.category_text or "")):
            count[shop] += 1
            left[shop].add(re.sub(r"\s-\s(?!.*\s-\s).*$", "", title))
        for words in also:
            if words.search(title):
                beside[words.pattern][f"{re.sub(r'\s-\s(?!.*\s-\s).*$', '', title)[:90]} [{shop[:14]}]"] += 1
    for shop, titles in sorted(left.items(), key=lambda item: -count[item[0]]):
        print(f"\nNOTSHOWN {shop}: {count[shop]} products, {len(titles)} titles")
        for title in sorted(titles)[:400]:
            print(f"N| {title[:120]}")
    for words, titles in beside.items():
        print(f"\nALSO /{words}/ {sum(titles.values())} products, {len(titles)} titles")
        for title, many in sorted(titles.items())[:60]:
            print(f"A| {title} ({many})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
