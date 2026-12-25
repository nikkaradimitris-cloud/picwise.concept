"""Where the catalogue says whom a product is made for, and which shelves name a kind after it: a
read-only look (2026-12-26: "mens polo shirt" is said by few titles).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_audience.py

For the kinds people search by "mens", "womens" or "kids": per shop, how many products say it in their
title, their type or their shelf alone. Then the products of no sure kind whose type or shelf ends in such a
word and a kind's name ("Mens Rings"), by that shelf. Titles as the site shows them. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

KINDS = "shoes athletic_shoes running_shoes boots sandals slippers shirt t_shirt polo_shirt trousers jeans shorts jacket hoodie sweatshirt sweater dress skirt leggings joggers tracksuit track_top suit swimwear hat gloves belt wallet handbag bag watch ring necklace bracelet earrings perfume eau_de_parfum eau_de_toilette sunglasses toy bed bicycle".split()
SAYS = re.compile(r"(?<!\w)(men|mens|gents|gentlemen|male|women|womens|ladies|female|girls?|boys?|kids?|children|childrens|unisex|junior|baby|infant|toddler)(?!\w)", re.I)


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_nlu.concept_understanding import annotate_product_concepts

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    rows = defaultdict(Counter)
    shelves = defaultdict(Counter)
    lost, lost_titles = Counter(), {}
    columns = Counter()
    for product, kinds, non_new, fields in zip(prepared.products, prepared.kinds, prepared.non_new, prepared.search_fields):
        if non_new:
            continue
        shop = str((product.raw or {}).get("merchant_name") or "")
        title, kept, shelf = product.title, str(fields.get("product_type") or ""), str(product.category_text or "")
        for key, value in (product.raw or {}).items():
            if key not in {"product_name", "description", "product_short_description", "keywords"} and isinstance(value, str) and SAYS.search(value) and value != title and len(value) < 200:
                columns[key] += 1
        for kind in kinds:
            if kind in KINDS:
                where = "title" if SAYS.search(title) else "type" if SAYS.search(kept) else "shelf" if SAYS.search(shelf) else "none"
                rows[(kind, shop)][where] += 1
                if where in {"type", "shelf"} and len(shelves[(kind, shop)]) < 40:
                    shelves[(kind, shop)][(kept if where == "type" else shelf)[-70:]] += 1
        if not [kind for kind in kinds if not kind.startswith("__")]:
            for text in (kept, shelf):
                last = re.split(r"\s*(?:>|\||/)\s*", text)[-1].strip()
                bare = SAYS.sub("", last).replace("'s", "").strip(" -&'’")
                if bare and bare != last:
                    named = annotate_product_concepts(bare, "", "")
                    if [kind for kind in named if not kind.startswith("__")]:
                        lost[(shop, last, ",".join(sorted(named)))] += 1
                        lost_titles.setdefault((shop, last, ",".join(sorted(named))), []).append(title[:60])
                        break
    print("columns that say it:", columns.most_common(25))
    totals = defaultdict(Counter)
    for (kind, _shop), counts in rows.items():
        totals[kind].update(counts)
    for kind, counts in sorted(totals.items(), key=lambda row: -sum(row[1].values())):
        print(f"K|{kind}|{sum(counts.values())}|{dict(counts)}")
        for (own, shop), held in sorted(rows.items(), key=lambda row: -sum(row[1].values())):
            if own == kind and sum(held.values()) >= 20:
                print(f"   {shop[:26]} {dict(held)} " + "; ".join(f"{name} {n}" for name, n in shelves[(kind, shop)].most_common(3)))
    print("shelves that name a kind after whom it is for, of products of no sure kind:")
    for key, count in lost.most_common(60):
        print(f"L|{key[0]}|{key[1]}|{key[2]}|{count}|{' ¦ '.join(lost_titles[key][:4])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
