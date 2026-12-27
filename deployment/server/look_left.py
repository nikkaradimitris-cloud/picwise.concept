"""What no kind reads after another version of the code: a read-only look for the next kinds (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_LOOK_KINDS=kinds-changed.json look_left.py

The last nouns of the titles left without a kind or in doubt, each with how many products and of which shops. Titles, words and
counts only; never an address or an id.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_nlu.concept_understanding import _lead_noun_index, _lead_noun_tokens
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name
    from picwise_providers.search_selection import product_kind_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    changed = {int(place): kinds for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
    nouns, shops, titles, shelves, left = Counter(), defaultdict(Counter), defaultdict(dict), defaultdict(Counter), Counter()
    lofts = Counter()
    chosen = [name for name in os.environ.get("PICWISE_LOOK_SHOPS", "").split(";") if name]
    of_chosen = defaultdict(lambda: defaultdict(list))
    for place, (product, before, fields) in enumerate(zip(held.products, held.kinds, held.search_fields)):
        kinds = set(changed.get(place, before))
        shop = str(extract_merchant_name(product.raw) or "").strip()
        title = str(product.title or "")
        if "golf_wedge" in kinds:
            lofts.update(re.findall(r"Loft\W{0,3}(\d\d)", title))
        if any(not kind.startswith("__") for kind in kinds):
            continue
        left[shop] += 1
        if shop in chosen:
            of_chosen[shop][" | ".join((product_kind_key(product, fields)[0][:40], product_kind_key(product, fields)[1].split(" > ")[-1][-34:])) + (" ?" if kinds else "")].append(title)
        tokens = _lead_noun_tokens(title) or tuple(re.sub(r"[^a-z ]+", " ", title.lower()).split())
        index = _lead_noun_index(tokens, len(tokens))
        noun = tokens[index] if index >= 0 else "-"
        both = " ".join(tokens[max(0, index - 1): index + 1]) if index >= 0 else "-"
        for name in {noun, both}:
            nouns[name] += 1
            shops[name][shop] += 1
            shelves[name][product_kind_key(product, fields)[1].split(" > ")[-1][-40:]] += 1
            if len(titles[name]) < 4:
                titles[name].setdefault(title[:70], None)
    print("wedges by loft:", sorted(lofts.items()))
    print(f"left: {sum(left.values()):,}: " + " ¦ ".join(f"{shop} {count}" for shop, count in left.most_common(45)))
    for shop in chosen:
        print(f"\n== {shop}: {sum(len(rows) for rows in of_chosen[shop].values())}")
        for shelf, rows in sorted(of_chosen[shop].items(), key=lambda pair: -len(pair[1])):
            step = max(1, len(rows) // 10)
            print(f"L|{len(rows)}|{shelf}| " + " ¦ ".join(row[:80] for row in rows[::step][:12]))
    for name, count in nouns.most_common(330):
        if count < 9:
            break
        print(f"N|{count}|{name}| {', '.join(f'{shop} {many}' for shop, many in shops[name].most_common(3))} | {', '.join(shelf for shelf, _ in shelves[name].most_common(2))} | {' ¦ '.join(titles[name])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
