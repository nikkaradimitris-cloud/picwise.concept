"""How the shops say for what age a child's thing is: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_ages.py ROOT

"Toys for 3 year old" opened with a collector's figure: a search reads no age. For the kinds a child is given, how many products say an age in
their title or their description, in what words, and the youngest age each says; then how the searches with an age are answered now. Titles and
counts, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter
from pathlib import Path

KINDS = ("toy", "soft toy", "jigsaw puzzle", "board game", "building blocks", "action figure", "doll", "toy car", "craft kit", "costume", "kids bike", "scooter", "slide", "swing",
         "playhouse", "trampoline", "kids bed", "football", "video game")
MONTHS = re.compile(r"(?<![\w.])(\d{1,2})\s?(?:-\s?\d{1,2}\s?)?(?:\+\s?)?(?:months?|mths?|m\+)(?!\w)", re.I)
FROM = (
    ("ages N+", re.compile(r"\bage[sd]?:?\s*(?:range:?\s*|group:?\s*|from:?\s*)?(\d{1,2})\s*(?:\+|plus|and (?:up|over|above|older)|years? (?:and|\+|old))", re.I)),
    ("ages N to M", re.compile(r"\bage[sd]?:?\s*(?:range:?\s*|group:?\s*|from:?\s*|between:?\s*)?(\d{1,2})\s*(?:-|\u2013|to|and)\s*\d{1,2}", re.I)),
    ("N+ years", re.compile(r"(?<![\w.])(\d{1,2})\s?\+\s?(?:years?|yrs?)", re.I)),
    ("N years+", re.compile(r"(?<![\w.])(\d{1,2})\s?(?:years?|yrs?)\s?(?:\+|plus|and (?:up|over|above|older))", re.I)),
    ("N-M years", re.compile(r"(?<![\w.])(\d{1,2})\s?(?:-|\u2013|to)\s?\d{1,2}\s?(?:years?|yrs?)", re.I)),
    ("over N years", re.compile(r"\b(?:over|from|above|children of|kids of|aged?|at least)\s(\d{1,2})\s?(?:years?|yrs?)", re.I)),
    ("N year old", re.compile(r"(?<![\w.])(\d{1,2})[\s-]?(?:years?|yrs?)[\s-]olds?", re.I)),
    ("under N", re.compile(r"\b(?:under|below|younger than)\s(\d{1,2})\s?(?:years?|yrs?|\()", re.I)),
    ("36 months", re.compile(r"\b(?:under|below)?\s?(36)\s?months?", re.I)),
    ("(N)+ alone", re.compile(r"(?<![\w.\u00a3])\(?(\d{1,2})\+\)?(?![\w%])")),
)


def said(text: str) -> dict[str, int]:
    return {name: int(found.group(1)) for name, pattern in FROM if (found := pattern.search(text))}


def main(root: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue
    from picwise_providers import search_selection as selection

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search

    held: dict[str, object] = {}
    export = selection.provider_product_to_backend_dict

    def kept(product, **kwargs):
        told = export(product, **kwargs)
        held[(told["provider_key"], told["provider_product_id"])] = product
        return told

    for name in ("search_selection", "state"):
        module = sys.modules.get(f"picwise_providers.{name}")
        if module is not None and hasattr(module, "provider_product_to_backend_dict"):
            module.provider_product_to_backend_dict = kept
    from picwise_search import live_search_resolver
    live_search_resolver.provider_product_to_backend_dict = kept
    columns = Counter()
    for query in KINDS:
        held.clear()
        answer = resolve_live_search(query, shown=100_000)
        products = list(held.values())
        titles, texts, youngest, forms, examples = 0, 0, Counter(), Counter(), []
        for product in products:
            raw = product.raw if isinstance(product.raw, dict) else {}
            columns.update(key for key, value in raw.items() if value)
            title, text = str(product.title or ""), str(raw.get("description") or "")
            in_title, in_text = said(title), said(text)
            titles += bool(in_title)
            texts += bool(in_text)
            forms.update({f"title {name}": 1 for name in in_title})
            forms.update({f"text {name}": 1 for name in in_text})
            ages = [age for name, age in {**in_text, **in_title}.items() if name not in ("36 months", "under N") and age <= 18]
            if ages:
                youngest[min(ages)] += 1
            if (in_title or in_text) and len(examples) < 4:
                found = next(iter((in_title or in_text).items()))
                examples.append(f"{title[:70]} [{found[0]}: {found[1]}]")
        print(f"A|{query}|{answer.provider_feed_total_count} products, {len(products)} read|title {titles}, description {texts}|{dict(forms.most_common(8))}|youngest {dict(sorted(youngest.items()))}")
        for example in examples:
            print("    ", example)
    print("columns:", dict(columns.most_common(30)))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        raise SystemExit(0)
