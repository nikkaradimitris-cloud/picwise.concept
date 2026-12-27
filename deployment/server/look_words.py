"""What the site answers a few searches with, in full: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_words.py --leave-out "GamingKit" [--first 14] "greenhouse" "gazebo" ...

For each: how many, the kind read, the words left out, the kinds the page would ask between, the Recommended and the first cards
(title, price, shop). No AI, nothing kept. Always exits 0.
"""
from __future__ import annotations

import argparse
import time
import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def main(argv: list[str]) -> int:
    asked = argparse.ArgumentParser()
    asked.add_argument("--leave-out", action="append", default=[])
    asked.add_argument("--first", type=int, default=12)
    asked.add_argument("--titles", action="append", default=[], help="count the catalogue's titles that carry these words")
    asked.add_argument("--again-not-new", action="store_true", help="read again which products are not new, by this code's rule")
    asked.add_argument("searches", nargs="*")
    given = asked.parse_args(argv)
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name, is_no_picture
    from picwise_providers.product_photos import set_gone_photos

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    if os.environ.get("PICWISE_LOOK_KINDS"):
        # The products another version of the code gives another kind (`look_kinds_changed.py`).
        import dataclasses
        import json

        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            return dataclasses.replace(prepared, kinds=type(prepared.kinds)([changed.get(place, held) for place, held in enumerate(prepared.kinds)]))

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_search import resolve_live_search

    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    out = {name.casefold() for name in given.leave_out}

    def shop_of(product) -> str:
        return " ".join(str(extract_merchant_name(product.raw) or "").split())

    gone = {str(product.image_url) for product in held.products if shop_of(product).casefold() in out or is_no_picture(str(product.image_url or ""))}
    for words in given.titles:
        wanted = [re.compile(r"(?<!\w)" + re.escape(word), re.I) for word in words.split()]
        found = [product for product in held.products if all(word.search(str(product.title or "")) for word in wanted)]
        print(f"TITLES {words!r}: {len(found)}")
        for product in found[: given.first]:
            print(f"   {str(product.title or '')[:90]} | {str(product.raw.get('category_name') or product.raw.get('merchant_category') or '')[:60]} | {shop_of(product)[:26]}")
    del held
    set_gone_photos(gone)
    if given.again_not_new:
        import dataclasses

        from picwise_providers import state
        from picwise_providers.search_selection import product_non_new_condition

        resolve_live_search("monitor", shown=1)
        kept = state._PREPARED_STATE["prepared"]
        flags = tuple(product_non_new_condition(product) for product in kept.products)
        print(f"not new: {sum(map(bool, kept.non_new))} before, {sum(map(bool, flags))} now")
        for product, before, now in zip(kept.products, kept.non_new, flags):
            if bool(before) != bool(now):
                print(f"   {now or 'new'} | {product.price_text} | {str(product.title or '')[:110]} | {shop_of(product)[:26]}")
        state._PREPARED_STATE["prepared"] = dataclasses.replace(kept, non_new=flags)
        gone.discard("")
        set_gone_photos(gone | {"look-again"})
    for query in given.searches:
        began = time.perf_counter()
        answer = resolve_live_search(query, shown=given.first)
        took = 1000 * (time.perf_counter() - began)
        first = [*(answer.provider_feed_selected_products or ()), *(getattr(answer, "provider_feed_more_products", ()) or ())]
        recommended = str(answer.provider_feed_recommended_product_id or "")
        lost = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())] + [f"{term}:{many}" for term, many in (answer.provider_feed_partially_matched_terms or ())]
        families = [str(name) for name in getattr(answer, "provider_feed_ambiguous_product_families", ()) or ()]
        print(f"\nQ {query!r}: {int(getattr(answer, 'provider_feed_total_count', 0) or 0)} | kind {getattr(answer, 'understood_concept_id', '') or '-'} | not {lost} | asks {families} | {getattr(answer, 'resolver_state', '')} | {took:.0f} ms")
        if getattr(answer, "kind_choices", ()) or getattr(answer, "understood_by_correction", False):
            print(f"  as {getattr(answer, 'understood_concept_name', '')!r} | asks above the cards: {list(getattr(answer, 'kind_choices', ()) or ())}")
        for product in first[: given.first]:
            star = "★" if str(product.get("provider_product_id") or "") == recommended else " "
            price = parse_price_amount(str(product.get("price_text") or "")) or 0
            print(f"  {star} £{price:,.0f} | {str(product.get('title') or '')[:92]} | {str(product.get('merchant_name') or product.get('merchant') or '')[:26]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
