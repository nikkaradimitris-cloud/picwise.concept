"""Which products of the server's catalogue another version of the code gives another kind: a
read-only look.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_kinds_changed.py read ROOT OUT.json
    PICWISE_PREPARED_CATALOGUE_FILE=... look_kinds_changed.py changes OLD.json NEW.json CHANGED.json

`read`: every product's kinds by the code at ROOT, from its type, shelf and title alone (no AI, no
list). `changes`: the products the two read differently, counted by what they were and are, with some
titles as the site shows them; CHANGED.json holds their new kinds by their place in the catalogue, for
`look_page_candidates.py ask` to answer with (PICWISE_LOOK_KINDS). Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path


# Google's shelves as its British list names them, by the names of the American one the kinds' lists are written in.
_AMERICAN = {
    "clothing & accessories": "apparel & accessories", "jewellery & watches": "jewelry", "body jewellery": "body jewelry",
    "jewellery sets": "jewelry sets", "healthcare": "health care", "trousers & jeans": "pants", "trousers": "pants",
    "nightwear & loungewear": "sleepwear & loungewear", "pyjamas": "pajamas", "skincare": "skin care",
    "lotions & moisturisers": "lotion & moisturizer", "haircare": "hair care", "weightlifting": "weight lifting",
    "armchairs, recliners & sleeper chairs": "arm chairs, recliners & sleeper chairs", "bedside tables": "nightstands",
    "printers, photocopiers & fax machines": "printers, copiers & fax machines", "make-up": "makeup", "gilets": "vests",
    "i/o cards & adaptors": "i/o cards & adapters", "graphics cards & video adaptors": "video cards & adapters",
    "cupboards & wardrobes": "armoires & wardrobes", "wine & spirit cabinets": "wine & liquor cabinets",
    "video-game console accessories": "video game console accessories", "storage & organisation": "storage & organization",
}


def _american(line: str) -> str:
    return " > ".join(_AMERICAN.get(step.strip().lower(), step.strip()) for step in line.split(">"))


def _prepared():
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    return prepared_catalogue.read_prepared_catalogue_to_measure(path)


def read(root: Path, out: Path) -> None:
    for folder in (root, root / "src"):
        sys.path.insert(0, str(folder))
    from picwise_nlu.concept_understanding import annotate_product_concepts
    from picwise_providers.search_selection import product_kind_key

    prepared, began = _prepared(), time.monotonic()
    products, all_fields = prepared.products, prepared.search_fields
    if (root / "deployment" / "server" / "look_names.py").exists():
        sys.path.insert(0, str(root / "deployment" / "server"))
        from look_names import as_this_code_names

        products, all_fields, places = as_this_code_names(products, all_fields)
        print(f"{len(places)} tyres named as this code names them, such as: " + "; ".join(products[place].title for place in places[:6]))
    kinds = [
        sorted(annotate_product_concepts(*product_kind_key(product, fields)))
        for product, fields in zip(products, all_fields)
    ]
    out.write_text(json.dumps(kinds), encoding="utf-8")
    print(f"{len(kinds)} products read in {time.monotonic() - began:.0f} s")


def changes(old_path: Path, new_path: Path, out: Path) -> None:
    sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
    old, new = json.loads(old_path.read_text()), json.loads(new_path.read_text())
    from picwise_providers import ai_shelves
    from picwise_providers.search_selection import product_kind_key

    prepared, lists = _prepared(), ai_shelves.kind_lists()

    def checked(place: int, kinds: list[str]) -> list[str]:
        """The kinds left by the check against the kinds' own lines, the line that the product carries read as the AI's."""
        line = product_kind_key(prepared.products[place], prepared.search_fields[place])[1].split("||")[0].strip()
        real = {kind for kind in kinds if not kind.startswith("__")}
        line = _american(line)
        left = {kind for kind in real if kind in lists and not ai_shelves.on_list(line, lists[kind])} if line else set()
        if left and ">" not in line:
            # A department alone says nothing against a kind that stands in it (`ai_shelves.checked_kinds`).
            department = ai_shelves._levels(line)
            left = {kind for kind in left if all(part[0] != department[0] for part, _alone in lists[kind])}
        return kinds if not left else ["__uncertain_kind__"] if left == real else sorted(set(kinds) - left)

    counts, samples, changed = Counter(), defaultdict(list), {}
    for place, (before, after) in enumerate(zip(old, new)):
        held = sorted(prepared.kinds[place])
        if before == after and not ("lamp" in after and held == ["__uncertain_kind__"]):
            continue
        before, after = held, checked(place, after)
        if before == after:
            continue
        product = prepared.products[place]
        changed[place] = after
        key = f"{','.join(before) or 'none'} -> {','.join(after) or 'none'}"
        counts[key] += 1
        shop = str((product.raw or {}).get("merchant_name") or "")
        if len(samples[key]) < 9 and sum(1 for row in samples[key] if row[0] == shop) < 5:
            samples[key].append((shop, product.title[:90], str(product.price_text)))
    print(f"{len(changed)} products of {len(old)} read differently")
    for key, count in counts.most_common(int(os.environ.get("PICWISE_LOOK_GROUPS", "60"))):
        print(f"K|{key}|{count}")
        for shop, title, price in samples[key]:
            print(f"   {shop[:18]} | {title} | {price}")
    out.write_text(json.dumps(changed), encoding="utf-8")


if __name__ == "__main__":
    kind, *paths = sys.argv[1:]
    {"read": read, "changes": changes}[kind](*(Path(path) for path in paths))
