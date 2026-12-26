"""What the site is without a shop: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_without_shop.py "GamingKit"

GamingKit's pages say their prices without VAT and its basket adds it (two products of two kinds put in a basket on
26/12: £28.14 -> £33.77, £183.13 -> £219.75), so no price of its feed is one a buyer pays. Before it is left out: each
kind it has, how many products are left and in how many shops; the categories' pages open and next, how many products,
shops and companies each keeps; the home page's own searches. Counts, kinds and shops' names only. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main(names: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.normalization import extract_merchant_name, is_no_picture
    from picwise_providers.product_photos import set_gone_photos

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface import category_pages, home_store
    from picwise_surface.category_facts import facts_of
    from picwise_surface.shop_names import company_of, shop_display_name

    home_store.set_home_store_on_for_tests(True)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    out = {name.casefold() for name in names}
    shop_of = [" ".join(str(extract_merchant_name(product.raw) or "").split()) for product in held.products]
    gone = {str(product.image_url) for product, shop in zip(held.products, shop_of) if shop.casefold() in out}
    shared = Counter(shop for product, shop in zip(held.products, shop_of) if str(product.image_url) in gone and shop.casefold() not in out)
    none = {str(product.image_url) for product in held.products if is_no_picture(str(product.image_url or ""))}
    leaving = sum(1 for product in held.products if str(product.image_url) in gone)
    print(f"{len(held.products)} products; {leaving} of {names} (other shops' with one of their pictures: {dict(shared)}); "
          f"{sum(1 for product in held.products if str(product.image_url) in none)} with no picture")
    left: dict[str, Counter] = defaultdict(Counter)
    was: Counter = Counter()
    for product, kinds, shop in zip(held.products, held.kinds, shop_of):
        if str(product.image_url) in none:
            continue
        for kind in kinds:
            if kind.startswith("__"):
                continue
            if shop.casefold() in out:
                was[kind] += 1
            else:
                left[kind][shop_display_name(shop)] += 1
    print("KINDS IT HAS: its products, the products left, their shops")
    for kind, many in was.most_common():
        rest = left[kind]
        if many >= 3:
            print(f"Q|{kind}|{many}|{sum(rest.values())}|{len(rest)}|" + ", ".join(f"{name} {count}" for name, count in rest.most_common(3)))
    del held
    set_gone_photos(none | gone)
    resolve_live_search("kettle")
    for page in category_pages.open_pages():
        if not page.query:
            continue
        facts = facts_of(page)
        sold = Counter()
        for shop in facts.shops:
            sold[company_of(shop.name) or shop.name] += shop.count
        seller, many = sold.most_common(1)[0] if sold else ("", 0)
        most = 100 * many // max(1, facts.count)
        few, alone = facts.count < 8, len(sold) < 2 or most > (80 if facts.count < 20 else 95)
        print(f"P|{page.batch}|{page.slug}|{facts.count}|{len(sold)}|{most}% {seller}" + ("|FEW" if few else "") + ("|ONE SELLER" if alone else "")
              + ("|EMPTY" if facts.count < 4 else ""))
    asked = set()
    for department in getattr(home_store, "departments", lambda: ())():
        for tile in getattr(department, "tiles", ()) or ():
            asked.add(str(getattr(tile, "query", "") or ""))
    for query in sorted(filter(None, asked)):
        print(f"H|{query}|{len(resolve_live_search(query).cards)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or ["GamingKit"]))
