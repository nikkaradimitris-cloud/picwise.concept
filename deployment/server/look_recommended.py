"""What the Recommended is where facts decide whether it does the job: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_recommended.py "GamingKit"

The Recommended is the product in the middle by price. An outside reader of 26/12 asked for a floor of facts: a laptop with
4GB of memory is what Windows 11 asks at the least. For searches a shopper makes of computers and their like, without the shop
named (it leaves tonight): the Recommended with the facts its title says, how many of the answer are under a floor, and what the
middle would be without them. Titles, prices and shops' names as the site shows them. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]

LAPTOPS = ["laptop", "cheap laptop", "student laptop", "laptop for work", "gaming laptop", "laptop under £300", "laptop under £500", "refurbished laptop",
           "14 inch laptop", "15.6 inch laptop", "17 inch laptop", "lenovo laptop", "hp laptop", "dell laptop", "asus laptop", "acer laptop", "microsoft laptop",
           "thinkpad", "chromebook", "macbook", "8gb laptop", "16gb laptop", "i5 laptop", "ryzen 5 laptop", "2 in 1 laptop"]
DESKTOPS = ["desktop pc", "mini pc", "all in one pc", "lenovo desktop pc", "hp desktop pc", "dell desktop pc", "gaming pc"]
OTHERS = ["tablet", "android tablet", "samsung tablet", "ipad", "lenovo tablet", "smartphone", "samsung phone", "motorola phone", "monitor", "24 inch monitor",
          "27 inch monitor", "tv", "55 inch tv", "43 inch tv", "ssd", "external hard drive", "usb stick", "memory card", "router", "projector", "printer"]


def main(names: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name, is_no_picture
    from picwise_providers.product_photos import set_gone_photos

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_surface.title_facts import _disk, _memory, facts_of_title

    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    out = {name.casefold() for name in names}
    gone = {str(product.image_url) for product in held.products
            if " ".join(str(extract_merchant_name(product.raw) or "").split()).casefold() in out or is_no_picture(str(product.image_url or ""))}
    del held
    set_gone_photos(gone)

    def number(fact) -> float | None:
        return None if fact is None else float(fact.value)

    for query in LAPTOPS + DESKTOPS + OTHERS:
        answer = resolve_live_search(query, shown=1_000_000)
        products = [product for product in tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())]
        priced = sorted(((parse_price_amount(str(product.get("price_text") or "")) or 0.0, str(product.get("title") or "")) for product in products))
        kind = str(getattr(answer, "understood_concept_id", "") or "")
        chosen = next((product for product in products if str(product.get("provider_product_id") or "") == str(answer.provider_feed_recommended_product_id or "")), None)
        lost = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())] + [f"{term}:{count}" for term, count in (answer.provider_feed_partially_matched_terms or ())]
        line = f"R|{query}|{len(products)}|" + (f"£{priced[0][0]:,.0f} £{priced[len(priced) // 2][0]:,.0f} £{priced[-1][0]:,.0f}" if priced else "") + (f"|not {','.join(lost)}" if lost else "|")
        if chosen is not None:
            title = str(chosen.get("title") or "")
            line += f"|£{parse_price_amount(str(chosen.get('price_text') or '')) or 0:,.0f}|{title[:90]}|" + " · ".join(facts_of_title(title, kind))
        else:
            line += f"|no Recommended ({answer.provider_feed_decision_status})"
        print(line)
        if kind in ("laptop", "desktop_pc"):
            memory = [number(_memory(title)) for _price, title in priced]
            disk = [number(_disk(title)) for _price, title in priced]
            weak = [i for i, (m, d) in enumerate(zip(memory, disk)) if (m is not None and m < 8) or (d is not None and d < 128)]
            print(f"W|{query}|under 8GB or 128GB: {len(weak)} of {len(priced)}; no memory said {memory.count(None)}, no disk said {disk.count(None)}; "
                  + " ¦ ".join(f"{priced[i][1][:60]} £{priced[i][0]:,.0f}" for i in weak[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
