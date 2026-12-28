"""The names in our own catalogue's titles that a search corrects into another thing ("flowerbomb" into flower bulbs): a read-only
look (28/12/2026). Words of titles, counts and kinds only. Always exits 0.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_names_corrected.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]
BEHIND = (
    "bag bags light lights lamp table chair sofa bed shoes boots trainers dress top jacket coat hat scarf jumper shirt shorts jeans watch ring necklace "
    "perfume aftershave tv laptop monitor phone case set knife pot pan box cabinet shelf desk mirror rug towel curtains cushion toy game console "
    "controller headphones speaker camera drill saw tool ladder bike helmet gloves socks wallet belt tyres golf putter driver ball clubs trolley"
).split()


def main() -> int:
    from picwise_nlu import concept_understanding as reading
    from picwise_providers import prepared_catalogue
    from picwise_providers.brand_list import BrandReader, brand_key

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    reader = BrandReader(prepared.brands)
    single, several = reader.reading_names()
    reading.set_brand_names(single, several)
    began = time.monotonic()
    count: Counter[str] = Counter()
    kinds_of: dict[str, Counter[str]] = defaultdict(Counter)
    for product, kinds in zip(prepared.products, prepared.kinds):
        for word in set(re.findall(r"[a-z]{4,}", reading.normalize_understanding_text(product.title))):
            count[word] += 1
            for kind in kinds or ():
                kinds_of[word][kind] += 1
    took = time.monotonic() - began
    known = [word for word in count if count[word] >= 3 and not reading.is_known_english_word(word) and word not in single]
    print(f"NAMES different words {len(count)}, in 3 titles or more and not known {len(known)}, counted in {took:.1f} s")
    base = {word: reading.understand_product_query(word).concept_id for word in BEHIND}
    alone, behind = [], []
    for word in sorted(known, key=lambda word: -count[word]):
        kind = reading.understand_product_query(word).concept_id
        if kind is not None and not kinds_of[word].get(kind):
            alone.append((word, count[word], kind, kinds_of[word].most_common(2)))
        changed = []
        for noun in BEHIND:
            if base[noun] is None:
                continue
            got = reading.understand_product_query(f"{word} {noun}").concept_id
            if got != base[noun] and not (got and kinds_of[word].get(got)):
                changed.append(f"{noun}>{got}")
        if changed:
            behind.append((word, count[word], changed))
    print(f"NAMES read alone as another kind: {len(alone)}; behind which some thing is another: {len(behind)}")
    # A maker's name alone: how many titles say it, what their brand column says, and how many a search by it counts.
    from collections import Counter as Count

    makers = (
        "lancome;burberry;dior;chanel;tom ford;armani;giorgio armani;hugo boss;versace;gucci;prada;valentino;jimmy choo;marc jacobs;chloe;calvin klein;davidoff;joop;"
        "diesel;police;azzaro;rochas;guerlain;givenchy;hermes;kenzo;issey miyake;narciso rodriguez;elizabeth arden;estee lauder;clinique;thierry mugler;mugler;"
        "carolina herrera;paco rabanne;rabanne;jean paul gaultier;yves saint laurent;dolce gabbana;viktor rolf;jo malone;creed;abercrombie;ralph lauren;michael kors;"
        "north face;under armour;new balance;adidas;nike;puma;reebok;converse;vans;fila;ted baker;tommy hilfiger;levis;superdry;barbour;lego;playmobil;samsung;sony;"
        "dell;hp;lenovo;acer;asus;apple;bosch;makita;dewalt;stanley;milwaukee;ryobi;titleist;callaway;taylormade;footjoy;ping"
    ).split(";")
    plain = [(reading.normalize_understanding_text(product.title), str(product.brand or ""), str((product.raw or {}).get("merchant_name") or "")) for product in prepared.products]
    for maker in makers:
        words = maker.split()
        said = [(brand, shop) for title, brand, shop in plain if all(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", title) for word in words)]
        if not said:
            print(f"M|{maker}|0")
            continue
        answer = reader.alone(words, maker)
        named = sum(brand_key(brand) in set(answer.keys) for brand, _shop in said) if answer is not None else -1
        print(f"M|{maker}|{len(said)} titles|{named} by the brand read|{Count(brand for brand, _shop in said).most_common(4)}|{Count(shop for _brand, shop in said).most_common(3)}")
    for phrase in (
        "dog bed;cat bed;pet bed;dog crate;cat tree;cat litter;dog food;dog coat;dog lead;puppy pen;hamster cage;rabbit hutch;chicken coop;fish tank;dog ramp;pet carrier;"
        "dog kennel;cat scratching post;bird feeder;bird cage;aquarium"
    ).split(";"):
        words = phrase.split()
        titles = [(title, kinds) for (title, _brand, _shop), kinds in zip(plain, prepared.kinds) if all(re.search(rf"(?<!\w){word}s?(?!\w)", title) for word in words)]
        print(f"P|{phrase}|{len(titles)}|{Count(kind for _title, kinds in titles for kind in kinds or ()).most_common(4)}|{titles[0][0][:70] if titles else ''}")
    for word, number, kind, kinds in alone[:330]:
        print(f"A|{word}|{number}|{kind}|{kinds}")
    for word, number, changed in behind[:330]:
        print(f"B|{word}|{number}|{len(changed)}|{' '.join(changed[:6])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
