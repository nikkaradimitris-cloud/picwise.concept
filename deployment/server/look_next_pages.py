"""The next batch of categories' pages, read by eye before any of them is a page: a read-only look (from 28/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... [PICWISE_LOOK_KINDS=...] look_next_pages.py CANDIDATES.json

Run in the checkout that has the code of the site. Each candidate is worked out as its page would be (`category_facts.work_out_page`: its
own search, without jokes in coarse words, two shops of one company counted once), and put to the rule of a page: 8 products or more (10
under a kind, 12 under a part), of 2 companies or more, no shop with more than 95% of them (80% under 20 products), every word of its
search carried, no twin of an open page or of an earlier candidate (85% of the products of both).
P|verdict|slug|name|query|products|companies|the biggest shop|lowest, middle, highest price|its Recommended;
T|slug|titles spread from the cheapest to the dearest. Titles, prices and shops' names as the site shows them. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main(path: str) -> int:
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    if os.environ.get("PICWISE_LOOK_KINDS"):
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(os.environ["PICWISE_LOOK_KINDS"]).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            return dataclasses.replace(prepared, kinds=type(prepared.kinds)([changed.get(place, held) for place, held in enumerate(prepared.kinds)]))

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_search import resolve_live_search
    from picwise_search.plain_words import for_a_page
    from picwise_surface.category_facts import work_out_page
    from picwise_surface.category_pages import CategoryPage, category_tree, set_tree_for_tests, tree_from
    from picwise_surface.reference import _build_price_first_cards
    from picwise_surface.shop_names import company_of

    resolve_live_search("kettle")
    tree_file = json.loads((Path.cwd() / "data" / "category_pages.json").read_text(encoding="utf-8"))
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    have = {page["slug"] for page in tree_file["pages"]}
    last = max(page["batch"] for page in tree_file["pages"])
    more = [{**row, "batch": last + 1} for row in rows if row["slug"] not in have]
    departments = {row["under"] for row in more} - have - {row["slug"] for row in more}
    more = [{"slug": slug, "name": slug.replace("-", " ").capitalize(), "batch": last + 1, "department": slug} for slug in sorted(departments)] + more
    set_tree_for_tests(tree_from({**tree_file, "pages": tree_file["pages"] + more}))
    tree = category_tree()
    print(f"{len(tree.pages)} pages in the tree, {len(more)} of them asked")

    def ids_of(query: str) -> frozenset[str]:
        with for_a_page():
            answer = resolve_live_search(query, shown=1_000_000)
        return frozenset(str(product.get("provider_product_id") or "") for product in
                         tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ()))

    parents = {row["slug"]: row.get("under") for row in tree_file["pages"] + more}

    def depth(slug: str) -> int:
        steps = 1
        while parents.get(slug):
            slug, steps = parents[slug], steps + 1
        return steps

    standing: list[tuple[str, frozenset[str]]] = [
        (page["slug"], ids_of(page["query"])) for page in tree_file["pages"] if page.get("query") and page["batch"] <= tree_file["open"]
    ]
    for row in more:
        if not row.get("query"):
            continue
        page = tree.pages.get(row["slug"])
        if page is None:
            print(f"P|no: not under a page of the tree|{row['slug']}|{row['name']}|{row['query']}")
            continue
        facts = work_out_page(page)
        least = {1: 8, 2: 8, 3: 10}.get(depth(row["slug"]), 12)
        why = []
        if facts.count < least:
            why.append(f"{facts.count} of {least} products")
        if facts.count and facts.sellers < 2:
            why.append("one company")
        top = facts.shops[0] if facts.shops else None
        if top and top.count > (0.95 if facts.count >= 20 else 0.80) * facts.count:
            why.append(f"{100 * top.count // facts.count}% of {top.name}")
        # Two shops of one company are one (Tooled Up and My Tool Shed, the four of The Sleep People).
        of_a_company = Counter()
        for shop in facts.shops:
            of_a_company[company_of(shop.name) or shop.name] += shop.count
        company, theirs = of_a_company.most_common(1)[0] if of_a_company else ("-", 0)
        if not why and theirs > (0.95 if facts.count >= 20 else 0.80) * facts.count:
            why.append(f"{100 * theirs // facts.count}% of the company of {company}")
        ids = ids_of(row["query"])
        twin = next((slug for slug, other in standing if ids and len(ids & other) >= 0.85 * len(ids | other)), "")
        if row.get("alone"):
            # A kind one company alone sells: a page when it has a real choice, 20 products, and says something of its own.
            why = [reason for reason in why if " products" in reason]
            if facts.sellers < 2 and facts.count < 20:
                why.append(f"{facts.count} of 20 products of one company")
        if twin:
            why.append(f"twin of {twin}")
        elif not why:
            standing.append((row["slug"], ids))
        cards = _build_price_first_cards(resolution=facts.first) if facts.first is not None else []
        pick = next((f"{card.get('price')} {str(card.get('name') or '')[:60]}" for card in cards if card.get("recommended")), "-")
        share = f"{100 * top.count // facts.count}% {top.name}, {100 * theirs // max(1, facts.count)}% {company}" if top else "-"
        print(f"P|{'no: ' + ', '.join(why) if why else 'yes'}|{row['slug']}|{row['name']}|{row['query']}|{facts.count}|{facts.sellers}|{share}|"
              f"{facts.low} £{facts.middle:,.2f} {facts.high}|{pick}")
        if not why:
            listed = facts.listed
            step = max(1, len(listed) // 14)
            print(f"T|{row['slug']}|" + " ¦ ".join(f"{item.title[:58]} [{item.price} {item.shop[:14]}]" for item in listed[::step][:15]))
            if row.get("alone") or os.environ.get("PICWISE_LOOK_FIRST"):
                # Its first products, and the titles a table could be made of.
                print(f"H|{row['slug']}|" + " ¦ ".join(f"{item.title[:90]} [{item.price}]" for item in listed[:12]))
                if facts.makers:
                    print(f"M|{row['slug']}|" + " ¦ ".join(f"{group.name} {group.count} £{group.low:,.0f} £{group.middle:,.0f}" for group in facts.makers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
