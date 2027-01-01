"""The products that stand with a kind whose titles nearly always say its name, and do not say it: what a shop filed on the wrong shelf
("600x600 Backlit Ceiling Panel" among the chairs, 1 January 2027). Read-only; titles and shelves alone, no shop, no link.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_strays.py [least products of a kind] [least share of its titles that say it]
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_nlu.product_concepts import broader_concepts
    from picwise_providers import prepared_catalogue
    from picwise_providers.kind_check import _kind_nouns, _title_words
    from picwise_providers.search_selection import product_kind_key

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    least, share = int(sys.argv[1]) if len(sys.argv) > 1 else 15, float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
    of_kind: dict[str, int] = defaultdict(int)
    strays: dict[str, list[str]] = defaultdict(list)
    for product, fields, before in zip(held.products, held.search_fields, held.kinds):
        kinds = {kind for kind in annotate_product_concepts(*product_kind_key(product, fields)) if not kind.startswith("__")}
        kept = kinds & set(before)
        if not kept:
            continue
        words = _title_words(str(product.title or ""))
        said = {kind for kind in kept if words & _kind_nouns(kind)}
        covered = {wider for kind in said for wider in broader_concepts(kind)} | said
        for kind in kept:
            of_kind[kind] += 1
            if kind not in covered:
                shelf = str(fields.get("category") or product.category_text or "")
                strays[kind].append(f"{str(product.title)[:78]} [{shelf.split('>')[-1].strip()[:34]}]")
    shown = 0
    for kind in sorted(strays, key=lambda name: len(strays[name]) / of_kind[name]):
        count, lost = of_kind[kind], strays[kind]
        if count < least or 1 - len(lost) / count < share:
            continue
        shown += len(lost)
        print(f"S|{kind}|{count}|{len(lost)}|" + " ¦ ".join(sorted(set(lost))[:30]))
    print(f"T|{len(of_kind)} kinds, {shown} strays shown")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
