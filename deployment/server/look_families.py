"""What a colour's or a cloth's family would add to its searches: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_families.py

"Blue sofa" is answered by the sofas that say blue; a navy one says "Navy" alone. For each word and its family, by kind: how many titles say
the word, how many say one of the family and not the word, with three of them. And of leather, how many say it is faux. Never a link.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]

FAMILIES = {
    "blue": "navy|teal|turquoise|cobalt|aqua|azure|denim|indigo|midnight|duck egg", "grey": "charcoal|anthracite|slate|gunmetal|graphite|ash|gray|dove|platinum",
    "green": "olive|sage|emerald|khaki|mint|forest|lime|moss|bottle", "red": "burgundy|maroon|wine|crimson|scarlet|cherry|bordeaux|terracotta",
    "brown": "tan|chocolate|cognac|mocha|chestnut|coffee|caramel|camel", "pink": "blush|rose|fuchsia|coral|magenta|salmon", "purple": "lilac|plum|lavender|violet|mauve|aubergine|grape",
    "yellow": "mustard|ochre|lemon|gold", "white": "ivory|cream|off-white|chalk|snow", "beige": "cream|sand|taupe|oatmeal|stone|natural|latte|champagne", "orange": "rust|terracotta|tangerine|burnt",
    "wooden": "wood|oak|pine|walnut|beech|ash|acacia|mango|mahogany|teak|birch|rubberwood", "metal": "steel|iron|aluminium|brass|chrome|copper", "fabric": "velvet|linen|chenille|boucle|bouclé|tweed|cotton|corduroy|plush|teddy",
    "gold": "brass|golden", "silver": "chrome|nickel|stainless|polished steel",
}
KINDS = ("sofa", "chair", "bed", "table", "rug", "lamp", "dress", "jumper", "sweater", "t_shirt", "shirt", "polo_shirt", "jacket", "trousers", "hoodie", "sweatshirt", "shoes", "athletic_shoes", "bag", "cushion", "curtains",
         "bedside_table", "wardrobe", "sideboard", "chest_of_drawers", "stool", "desk", "coffee_table", "shelving", "mirror", "hat", "shorts", "skirt", "heels", "boots", "watch")


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    words = {word: (re.compile(rf"(?<!\w){word}(?!\w)", re.I), re.compile(rf"(?<!\w)(?:{family})(?!\w)", re.I)) for word, family in FAMILIES.items()}
    said, more, examples = Counter(), Counter(), defaultdict(list)
    which = defaultdict(Counter)
    leather, faux = Counter(), Counter()
    for product, kinds, not_new in zip(prepared.products, prepared.kinds, prepared.non_new):
        named = [kind for kind in KINDS if kind in kinds]
        if not named or not_new or any(kind.startswith("__") for kind in kinds):
            continue
        title = str(product.title or "")
        if re.search(r"(?<!\w)leather(?!\w)", title, re.I):
            for kind in named:
                (faux if re.search(r"(?<!\w)(?:faux|pu|vegan|imitation|synthetic|artificial|bonded|leather[\s-]?(?:effect|look|style)|leatherette)(?!\w)", title, re.I) else leather)[kind] += 1
        for word, (itself, family) in words.items():
            if itself.search(title):
                for kind in named:
                    said[(word, kind)] += 1
                continue
            found = family.search(title)
            if found:
                for kind in named:
                    more[(word, kind)] += 1
                    which[(word, kind)][found.group(0).lower()] += 1
                    if len(examples[(word, kind)]) < 40:
                        examples[(word, kind)].append(title[:64])
    for word in FAMILIES:
        rows = sorted(((more[(word, kind)], said[(word, kind)], kind) for kind in KINDS if more[(word, kind)] or said[(word, kind)]), reverse=True)[:14]
        print(f"== {word}: " + ", ".join(f"{kind} {have}+{extra}" for extra, have, kind in rows))
        for extra, _have, kind in rows[:4]:
            shown = examples[(word, kind)]
            print(f"   {kind}: {', '.join(f'{name} {count}' for name, count in which[(word, kind)].most_common(6))} | " + " ¦ ".join(shown[:: max(1, len(shown) // 3)][:3]))
    print("== leather, real or not said / faux: " + ", ".join(f"{kind} {leather[kind]}/{faux[kind]}" for kind in KINDS if leather[kind] or faux[kind]))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
