"""How often the titles of a kind say certain words, with samples: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_words_of_a_kind.py --leave-out "GamingKit" KIND=pattern,pattern ... [--loose word,word]

For each kind, each pattern (a regular expression, without case): how many of its products' titles say it, some of them; how many
say none of the kind's patterns. `--loose`: a word counted over the whole catalogue, with the kinds its products were read as.
Titles as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import argparse
import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(argv: list[str]) -> int:
    asked = argparse.ArgumentParser()
    asked.add_argument("--leave-out", action="append", default=[])
    asked.add_argument("--first", type=int, default=9)
    asked.add_argument("--loose", action="append", default=[])
    asked.add_argument("--reread", action="store_true", help="beside each loose product, the kinds that the code of this folder reads")
    asked.add_argument("kinds", nargs="*")
    given = asked.parse_args(argv)
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    out = {name.casefold() for name in given.leave_out}
    of_kind, everything = defaultdict(list), []
    for product, kinds, fields in zip(held.products, held.kinds, held.search_fields):
        shop = " ".join(str(extract_merchant_name(product.raw) or "").split())
        if shop.casefold() in out:
            continue
        row = (str(product.title or ""), shop, tuple(sorted(str(kind) for kind in kinds)),
               f"type: {str(fields.get('product_type') or '')[:80]} | shelf: {str(product.category_text or '')[-110:]}", product, fields)
        everything.append(row)
        for kind in kinds:
            of_kind[str(kind)].append(row)
    for asked_kind in given.kinds:
        kind, _equals, patterns = asked_kind.partition("=")
        rows = of_kind.get(kind, [])
        print(f"\nKIND {kind}: {len(rows)} products")
        said = set()
        for pattern in patterns.split(","):
            found = re.compile(pattern, re.I)
            hits = [place for place, row in enumerate(rows) if found.search(row[0])]
            said.update(hits)
            step = max(1, len(hits) // given.first)
            print(f"  /{pattern}/ {len(hits)}: " + " ¦ ".join(rows[place][0][:64] for place in hits[::step][: given.first]))
        rest = [row for place, row in enumerate(rows) if place not in said]
        step = max(1, len(rest) // given.first)
        print(f"  none of them {len(rest)}: " + " ¦ ".join(row[0][:64] for row in rest[::step][: given.first]))
    for words in given.loose:
        # "words@@kind,kind": but for those the code of this folder reads as such a kind.
        words, _mark, but_for = words.partition("@@")
        found = re.compile(words, re.I)
        hits = [row for row in everything if found.search(row[0])]
        if but_for:
            hits = [row for row in hits if not annotate_product_concepts(*product_kind_key(row[4], row[5])) & set(but_for.split(","))]
        kinds = Counter(kind for row in hits for kind in (row[2] or ("-",)))
        step = max(1, len(hits) // given.first)
        print(f"\nLOOSE /{words}/ {len(hits)}: {dict(kinds.most_common(8))} | shops {dict(Counter(row[1] for row in hits).most_common(5))}")
        for row in hits[::step][: given.first]:
            now = ("now " + (",".join(sorted(annotate_product_concepts(*product_kind_key(row[4], row[5])))) or "-") + " | ") if given.reread else ""
            print(f"    {row[0][:96]} | {','.join(row[2]) or '-'} | {now}{row[1][:24]} | {row[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
