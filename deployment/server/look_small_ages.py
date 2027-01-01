"""What a child of an age is shown of the toys, kind by kind, and by which words of their shop (1 January 2027). Read-only; titles and the words read.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_small_ages.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_providers.product_description import product_description_text
    from picwise_search import ages as reading

    of_kind: dict[str, list] = {}
    for place, product in enumerate(prepared.products):
        for kind in prepared.kinds[place]:
            if reading._is_played_with(kind):
                of_kind.setdefault(kind, []).append(product)
    for age, query in ((6, "toys for 6 month old"), (12, "toys for 1 year old"), (24, "toys for 2 year old")):
        asked = reading.without_an_age(query)
        for kind, products in sorted(of_kind.items()):
            with reading.for_a_child(query, asked):
                with reading.of_the_kind(kind.replace("_", " ")):
                    shown = reading.fit_for_the_child(products)
            print(f"K|{age} months|{kind}|{len(shown)} of {len(products)}")
            for product in shown if age != 12 else shown[:80]:
                text = " ".join(f"{product_description_text(product.raw or {}, title=str(product.title))}".split())
                near = [text[max(0, found.start() - 40) : found.end() + 25] for found in re.finditer(r"(?i)\b\d{1,2}\s?(?:\+|-|to|years?|yrs?|months?|mths?|m\b)|\bbirth\b|\bages?d?\b|newborn", text)][:3]
                print(f"A|{age}|{kind}|{reading._ages_of(product)}|{str(product.title)[:90]}|" + " ¦ ".join(near))
    for query in ("toys for 3 year old", "toys for 4 year old", "toys for 5 year old", "toys for 6 year old", "toys for 8 year old"):
        asked = reading.without_an_age(query)
        for kind, products in sorted(of_kind.items()):
            with reading.for_a_child(query, asked) as child:
                with reading.of_the_kind(kind.replace("_", " ")):
                    shown = reading.fit_for_the_child(products)
                suited = len(child.suited)
            gone = [one for one in products if one not in shown] if query == "kids games" else []
            for one in gone[:25]:
                print(f"G|{kind}|{reading._ages_of(one)}|{str(one.title)[:80]}")
            print(f"C|{query}|{kind}|shown {len(shown)} of {len(products)}, say so {suited}, things {len({reading._what_it_is(one) for one in shown})}|" + " ¦ ".join(str(one.title)[:45] for one in shown[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
