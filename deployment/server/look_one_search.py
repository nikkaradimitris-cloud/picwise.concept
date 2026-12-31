"""Why a search finds what it finds: a read-only look at a few searches, product by product (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_one_search.py "mario kart" "f1 game" ...

For each: the answer's state, reasons and counts, how it was read, and each product whose title holds all its words: is it one a card can
show, its kinds, its price, its shop. Titles, prices and shops' names as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_nlu.concept_understanding import understand_product_query
    from picwise_providers.offer_health import build_feed_availability_context, evaluate_product_eligibility
    from picwise_providers.state import peek_search_catalogue_counts
    from picwise_search import resolve_live_search
    from picwise_surface.reference import provider_feed_cards_will_render

    resolve_live_search("kettle")
    around = build_feed_availability_context(prepared.products)
    print("the catalogue:", peek_search_catalogue_counts())
    for query in sys.argv[1:]:
        reading = understand_product_query(query)
        answer = resolve_live_search(query, shown=24)
        print(f"== {query}: kind {reading.concept_id}, filters {reading.filters}; {answer.provider_feed_selection_status}, "
              f"{answer.provider_feed_total_count} products, drawn {provider_feed_cards_will_render(answer)}, not {answer.provider_feed_unmatched_query_terms}")
        print("   reasons:", " ".join(str(code) for code in (getattr(answer, "provider_feed_selection_reason_codes", None) or getattr(answer, "reason_codes", None) or ())))
        families = tuple(getattr(answer, "provider_feed_ambiguous_product_families", ()) or ())
        try:
            # What the one search says before the kinds are asked between, and what each of those finds.
            from picwise_search.live_search_resolver import _resolve_one_search
            from picwise_search.several_kinds import searches_of_kinds

            one = _resolve_one_search(query, shown=4, min_price=None, max_price=None, fitting_for=None)
            asked = tuple(one.provider_feed_ambiguous_product_families or ())
            print(f"   the one search: {one.provider_feed_selection_status}, {one.provider_feed_total_count}, between {asked}, kinds {getattr(one, 'provider_feed_ambiguous_kinds', ())}, not {one.provider_feed_unmatched_query_terms}")
            for text in searches_of_kinds(query, asked):
                found = _resolve_one_search(text, shown=4, min_price=None, max_price=None, fitting_for=None)
                print(f"      '{text}': {found.provider_feed_total_count}, read {found.understood_concept_id}, not {found.provider_feed_unmatched_query_terms}")
        except Exception as error:  # noqa: BLE001
            print(f"   ({type(error).__name__}: {error})")
        print(f"   asks between {families}; choices {tuple(getattr(answer, 'kind_choices', ()) or ())}")
        for product in tuple(answer.provider_feed_selected_products)[: int(os.environ.get("TITLES", "4"))]:
            print(f"   > {str(product.get('title'))[:90]} [{product.get('price_text')} {product.get('merchant_name')}]")
        words = [word for word in re.findall(r"\w+", query.lower())]
        shown = 0
        for place, product in enumerate(prepared.products):
            title = str(product.title or "")
            if all(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", title, re.IGNORECASE) for word in words):
                raw = product.raw or {}
                try:
                    told = evaluate_product_eligibility(product, feed_ctx=around)
                    why = "a card" if told.card_eligible else "no card: " + ",".join(str(code) for code in (getattr(told, "reason_codes", None) or getattr(told, "reasons", None) or ()))[:160]
                except Exception as error:  # noqa: BLE001
                    why = type(error).__name__
                print(f"   . {title[:90]} | {why} | {sorted(prepared.kinds[place])} | {product.price_text} {product.availability_text} | {raw.get('merchant_name')} | {str(raw.get('product_type'))[:40]}")
                shown += 1
                if shown >= int(os.environ.get("NAMED", "8")):
                    break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
