"""How a few products stand in the catalogue, by words of their titles: a read-only look (2026-12-26).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_titles.py

Their shop, type, shelf and kinds; and how many titles of each kind hold a coarse word. Titles as the site
shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

WANTED = (
    ("a screen's part", r"(?i)led disp|lcd panel|display panel", 14), ("gazebos", r"(?i)gazebo", 24), ("sheds", r"(?i)\bshed\b", 14),
    ("York Barbell", r"(?i)york barbell", 6), ("trampolines", r"(?i)trampoline", 8), ("stools", r"(?i)\bstools?\b", 26),
    ("headboards", r"(?i)headboard", 16), ("docking stations", r"(?i)docking station|\bdock\b", 12), ("home safes", r"(?i)\bsafes?\b", 10),
    ("rugs", r"(?i)\brugs?\b", 10), ("mirrors", r"(?i)\bmirror\b", 14), ("golf", r"(?i)\bgolf\b", 10), ("radiators", r"(?i)radiator", 10),
    ("fans", r"(?i)\bfan\b", 12), ("bedding", r"(?i)duvet|bedding|pillow|mattress topper", 12), ("curtains", r"(?i)curtain|blind\b", 10),
)
COARSE = re.compile(r"(?i)\b(?:pussy|vagin[ae]|cocks?|dick|penis|fuck\w*|shit\w*|cunt|wank\w*|bastard|tits?|boobs?|sexy|porn\w*|dildo|bitch\w*|arse\w*|bollocks|slut|whore|milf|cum)\b")


def main() -> int:
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers import prepared_catalogue
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    coarse, words, shops = Counter(), Counter(), Counter()
    lines: dict[str, list[str]] = {name: [] for name, _pattern, _most in WANTED}
    counts: dict[str, Counter] = {name: Counter() for name in lines}
    for product, held, non_new, fields in zip(prepared.products, prepared.kinds, prepared.non_new, prepared.search_fields):
        if non_new:
            continue
        title, shop = product.title, str((product.raw or {}).get("merchant_name") or "")
        found = COARSE.search(title)
        if found:
            coarse[",".join(sorted(held)) or "none"] += 1
            words[found.group(0).lower()] += 1
            shops[shop] += 1
        for name, pattern, most in WANTED:
            if re.search(pattern, title):
                kinds = ",".join(sorted(annotate_product_concepts(*product_kind_key(product, fields)))) or "none"
                counts[name][f"{shop[:20]}: {kinds}"] += 1
                if counts[name][f"{shop[:20]}: {kinds}"] <= 2 and len(lines[name]) < most:
                    lines[name].append(f"   {shop[:18]} | {title[:84]} | {product.price_text} | type {str(fields.get('product_type') or '')[:46]} | {str(product.category_text or '')[-60:]} | held {','.join(sorted(held)) or 'none'} | now {kinds}")
    for name in lines:
        print(f"## {name}: {sum(counts[name].values())} | " + "; ".join(f"{key} {count}" for key, count in counts[name].most_common(14)))
        print("\n".join(lines[name]))
    print("## coarse words", sum(coarse.values()), coarse.most_common(20), words.most_common(30), shops.most_common(14))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
