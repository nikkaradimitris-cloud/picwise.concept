"""What is worn, and by whom: a read-only look (27/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_worn.py KINDS.json

KINDS.json is `look_kinds_changed.py read`'s, by the code in hand. Two lists of the clothes, shoes, hats and gloves: those that name a
motorcycle in their type, shelf or title (M|marked for riding or not|kind|type|shelf|products|titles), and those whose title names a
child (J|word|kind|products|titles). Titles, types and shelves only. Always exits 0.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]

RIDING = re.compile(r"(?i)(?<!\w)(?:motorcycl\w*|motorbik\w*|motocross|moto-?x|biker)(?!\w)")
CHILD = re.compile(r"(?i)(?<!\w)(?:kids?|kid's|boys?|boy's|girls?|girl's|child|children|children's|childrens|toddlers?|infants?|bab(?:y|ies)|juniors?|youths?|"
                   r"\d{1,2} ?(?:-|to) ?\d{1,2} ?(?:years?|yrs?|y|months?|m))(?!\w)")


def main(path: str) -> int:
    from look_kinds_changed import _prepared
    from picwise_nlu.product_concepts import get_product_concepts_by_id
    from picwise_providers.search_selection import product_kind_key

    worn = {kind for kind, concept in get_product_concepts_by_id().items()
            if concept.mega_category_id in {"clothing_apparel_workwear", "footwear_shoes_sneakers_boots"}} | {"gloves", "hat", "scarf"}
    prepared, kinds = _prepared(), json.loads(Path(path).read_text())
    riding, child = defaultdict(list), defaultdict(list)
    shops: dict[tuple, Counter] = defaultdict(Counter)
    for place, product in enumerate(prepared.products):
        read = set(kinds[place])
        kind = ",".join(sorted(read & worn))
        if not kind:
            continue
        kind_type, shelf = product_kind_key(product, prepared.search_fields[place])[:2]
        shop = str((product.raw or {}).get("merchant_name") or "")[:18]
        if RIDING.search(f"{kind_type} | {shelf} | {product.title}"):
            key = ("marked" if "__riding__" in read else "not", kind, kind_type[:50], shelf.split("||")[0].strip()[-70:])
            riding[key].append(product.title[:70]); shops[key][shop] += 1
        for word in {found.lower() for found in CHILD.findall(product.title)}:
            key = (re.sub(r"\d+", "9", word), kind)
            child[key].append(product.title[:75]); shops[key][shop] += 1
    for key, titles in sorted(riding.items(), key=lambda pair: -len(pair[1])):
        print("M|" + "|".join(key) + f"|{len(titles)}|{dict(shops[key].most_common(3))}|" + " ¦ ".join(titles[:: max(1, len(titles) // 5)][:5]))
    for key, titles in sorted(child.items(), key=lambda pair: -len(pair[1])):
        print("J|" + "|".join(key) + f"|{len(titles)}|{dict(shops[key].most_common(3))}|" + " ¦ ".join(titles[:: max(1, len(titles) // 8)][:8]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
