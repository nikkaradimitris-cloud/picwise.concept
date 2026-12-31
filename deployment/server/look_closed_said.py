"""Products whose title says a kind the owner's list closes, while the catalogue shows them as another kind: a read-only look (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_closed_said.py ROOT

Seen by eye that day: a satin pillowcase among the satin dresses. For each closed kind whose own name (never one of its weak names) a new
product's title says whole, before a dash or a bar, while the product is held as other kinds alone: how many, as what, their titles, shops
and the category the shop gives them. Titles as the site shows them, never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def main(root: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    os.chdir(root)
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import normalize_understanding_text
    from picwise_nlu.product_concepts import get_product_concepts
    from picwise_providers.category_scope import closed_kinds

    closed = closed_kinds()
    print("kinds closed whole:", len(closed))
    by_name: dict[tuple[str, ...], set[str]] = defaultdict(set)
    for concept in get_product_concepts():
        weak = {normalize_understanding_text(name) for name in concept.weak}
        for name in concept.english:
            name = normalize_understanding_text(name)
            if name and name not in weak:
                by_name[tuple(name.split())].add(concept.concept_id)
    longest = max(map(len, by_name))
    found: dict[str, list[str]] = defaultdict(list)
    as_what: dict[str, Counter] = defaultdict(Counter)
    seen = 0
    mixed: dict[tuple[str, str], list[str]] = defaultdict(list)
    for product, kinds, condition in zip(held.products, held.kinds, held.non_new):
        real = {kind for kind in kinds if not kind.startswith("__")}
        if condition:
            continue
        if real & closed:
            # Held as a kind the list closes and an open one beside it, so it stayed: which of the two its title says.
            said_words = " " + " ".join(normalize_understanding_text(re.split(r"\s[-\u2013\u2014|]\s", str(product.title or ""))[0]).split()) + " "
            says = {kind for name, kinds_named in by_name.items() if f" {' '.join(name)} " in said_words for kind in kinds_named}
            if not says & (real - closed):
                raw = product.raw or {}
                mixed[(",".join(sorted(real & closed)), ",".join(sorted(real - closed)) or "-")].append(
                    f"{str(product.title)[:90]} [{str(product.merchant_name if hasattr(product, 'merchant_name') else raw.get('merchant_name') or '?')[:20]}] says {','.join(sorted(says)) or 'none'} | {','.join(sorted(k for k in kinds if k.startswith('__')))}")
            continue
        seen += 1
        words = normalize_understanding_text(re.split(r"\s[-\u2013\u2014|]\s", str(product.title or ""))[0]).split()
        at, last = 0, None
        while at < len(words):
            for size in range(longest, 0, -1):
                named = by_name.get(tuple(words[at : at + size]))
                if named:
                    # The longest name at each place: "pillow case" before "case".
                    last = named if last is None or named else last
                    if named & closed and not named & real and not named - closed:
                        kind = sorted(named & closed)[0]
                        raw = product.raw or {}
                        text = f"{str(product.title)[:90]} [{str(raw.get('merchant_name') or '?')[:20]} | {str(raw.get('merchant_category') or raw.get('category_name') or '')[:50]}] as {','.join(sorted(real)) or '-'}"
                        found[kind].append(text)
                        as_what[kind].update(real or {"-"})
                    at += size - 1
                    break
            at += 1
    print("held as a closed kind and an open one, the title saying no open one:", sum(map(len, mixed.values())), "of", len(mixed), "pairs")
    for (shut, open_), texts in sorted(mixed.items(), key=lambda pair: -len(pair[1])):
        print(f"M|{shut}|{open_}|{len(texts)}")
        for text in list(dict.fromkeys(texts))[:6]:
            print("   ", text)
    print("products looked at", seen, "| titles that say a closed kind and are held as others", sum(map(len, found.values())), "of", len(found), "kinds")
    for kind, texts in sorted(found.items(), key=lambda pair: -len(pair[1])):
        distinct = list(dict.fromkeys(texts))
        print(f"C|{kind}|{len(texts)}|{' '.join(f'{one}:{many}' for one, many in as_what[kind].most_common(5))}")
        for text in distinct[:: max(1, len(distinct) // 8)][:8]:
            print("   ", text)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(traceback.format_exc().splitlines(True)[-6:]))
        raise SystemExit(0)
