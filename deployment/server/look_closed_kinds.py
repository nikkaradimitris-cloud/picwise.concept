"""The closed categories close completely: the look at what passes though its kind is closed, and at the mend.

The owner, 2026-12-04 17:08 Athens, shown the closed categories: «Ωραία να κλείσουν εντελώς αυτές»
(the handoff's next step: "the read-only count of the products that pass though their kind is closed
(557 on 4/12 ...) and of the category AI's far-off lines behind them; then their mend by cause, tested,
with the 40 searches and every kind before and after"). The mend: with the list's `kinds` on, a kind
every line the AI chose for it is closed (`category_scope.closed_kind`) is closed whole: a product whose
narrowest kinds are all such kinds leaves the preparation (`category_scope.settle_kinds`), and a search
for such a kind puts no other product in its place, none of its broader kind and none found by its
words (`category_scope.kind_closed`).

Run on GitHub's runner by `.github/workflows/server-look-closed-kinds.yml` with copies of the server's
prepared catalogue, what the site reads beside it, the AI's shelves and the quality meter's verdicts.
Nothing is asked of any AI; nothing on the server or the site changes.

1. the kinds the list closes, and the products of them the site shows now: by kind, by the category
   AI's line (open; kept open only for a narrower line, as "Health & Beauty > Personal Care" for
   perfume; a line the kinds' lists keep as the kind's own, "exact"), by shop; the cheapest of each kind;
   the products read as a closed kind and an open one beside it, which stay;
2. the doubtful products (the kinds' lists took every kind of theirs) whose own words read only as a
   closed kind: the mend leaves them, and no search for their kind finds them; 2b. the products filed
   at a line the list keeps open for narrower lines alone, by line, kind and shop;
3. the catalogue with the mend: products and shops before and after; the kinds left with none; the
   open kinds that lose products;
4. the 40 searches before and after (the site as it is, then the mend), with the meter's verdict of any
   day it saw a card; then every kind's first name the same way.

Titles, shops, prices, kinds' names and the AI's lines are printed, never a link, an id or a key.
Exits 0.

    python3 deployment/server/look_closed_kinds.py CATALOGUE.json.gz --meter DIR [--shelves SHELVES.jsonl.gz] \
        [--gone GONE.json] [--offers OFFERS.json] [--families FAMILIES.json]
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import sys
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (ROOT, ROOT / "src", HERE):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from look_quality import NEVER_JUDGED, Seen, _norm, _share, _short, _use, match, products_seen  # noqa: E402

CARDS = 12
# Every kind's first name is searched (look 5); a test searches a few.
KIND_NAMES: int | None = None
LISTED = 40
EXAMPLES = 2
TITLE = 60


def _real(kinds: Any) -> list[str]:
    return [kind for kind in kinds if not str(kind).startswith("__")]


def line_kind(levels: Sequence[str], switches: Any) -> str:
    """How the list holds an AI's line: "closed"; "open"; or "open for a narrower line", a line
    the list keeps open while closing lines under it (a product filed at it is of none of them)."""
    if not switches.is_open(levels):
        return "closed"
    levels = tuple(levels)
    under = [line for line in switches.lines if len(line.levels) > len(levels) and line.levels[:len(levels)] == levels]
    return "open for a narrower line" if any(not line.on for line in under) else "open"


def on_exact(levels: Sequence[str], kinds: Sequence[str], lists: Mapping[str, Any]) -> bool:
    """Whether the line is one the kinds' lists keep as one of these kinds' own because the
    check found the kind's products there (`exact`, kept alone)."""
    levels = tuple(levels)
    return any(entry == levels and alone for kind in kinds for entry, alone in lists.get(kind, ()))


def counts(counter: Counter, listed: int = LISTED) -> str:
    return ", ".join(f"{key} {count:,}" for key, count in counter.most_common(listed)) or "none"


def closed_now(
    products: Sequence[Any],
    kinds: Sequence[frozenset[str]],
    closed: frozenset[str],
    switches: Any,
    lists: Mapping[str, Any],
    line_of: Any,
    shop_of: Any,
) -> tuple[list[bool], list[str]]:
    """Part 1: which products the mend closes, and the lines that say what they are."""
    from picwise_providers import category_scope

    shut = [category_scope.kinds_closed(product_kinds, closed) for product_kinds in kinds]
    by_kind: Counter = Counter()
    by_line: Counter = Counter()
    by_way: Counter = Counter()
    by_shop: Counter = Counter()
    examples: dict[str, list[tuple[float, int]]] = {}
    mixed: list[int] = []
    for place, (product, product_kinds) in enumerate(zip(products, kinds)):
        real = _real(product_kinds)
        if not shut[place]:
            if any(kind in closed for kind in real):
                mixed.append(place)
            continue
        narrow = category_scope._narrowest(real)
        by_kind.update(narrow)
        line = line_of(product)
        levels = category_scope.levels_of(line) if line else ()
        held = line_kind(levels, switches) if levels else "no line"
        by_line[f"{line or 'no line'} [{held}{', exact' if levels and on_exact(levels, real, lists) else ''}]"] += 1
        by_way[held] += 1
        by_shop[shop_of(product)] += 1
        for kind in narrow:
            examples.setdefault(kind, []).append((_price(product), place))
    total = sum(shut)
    lines = [
        f"the kinds the list closes whole: {len(closed):,}; with products on the site now {len(by_kind):,}",
        f"products of them on the site now: {total:,} ({counts(by_kind)})",
        f"  by how the list holds the AI's line: {counts(by_way)}",
        f"  by shop: {counts(by_shop, 20)}",
        "  by the category AI's line (exact: a line the kinds' lists keep as the kind's own):",
    ]
    lines += [f"    {count:,} {name}" for name, count in by_line.most_common(LISTED)]
    for kind, found in sorted(examples.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:LISTED]:
        for _price_value, place in sorted(found)[:EXAMPLES]:
            lines.append(f"  {kind}: {_card(products[place], shop_of)} | the AI's line: {line_of(products[place]) or 'none'}")
    lines.append(f"read as a closed kind and an open one beside it (they stay): {len(mixed):,}")
    for place in mixed[:EXAMPLES * 5]:
        lines.append(f"  {sorted(_real(kinds[place]))}: {_card(products[place], shop_of)}")
    return shut, lines


def doubtful_now(
    products: Sequence[Any],
    fields: Sequence[dict[str, str]],
    kinds: Sequence[frozenset[str]],
    closed: frozenset[str],
    line_of: Any,
    shop_of: Any,
) -> list[str]:
    """Part 2: the doubtful products whose own words read only as a closed kind."""
    from picwise_providers import category_scope
    from picwise_providers.search_selection import kinds_before_the_kind_lists

    by_kind: Counter = Counter()
    by_line: Counter = Counter()
    examples: dict[str, list[tuple[float, int]]] = {}
    for place, (product, product_kinds) in enumerate(zip(products, kinds)):
        if _real(product_kinds) or "__uncertain_kind__" not in product_kinds:
            continue
        own = kinds_before_the_kind_lists(product, fields[place])
        if not category_scope.kinds_closed(own, closed):
            continue
        narrow = category_scope._narrowest(_real(own))
        by_kind.update(narrow)
        by_line[line_of(product) or "no line"] += 1
        for kind in narrow:
            examples.setdefault(kind, []).append((_price(product), place))
    lines = [
        f"doubtful products (the lists took their kinds) whose own words read only as a closed kind: "
        f"{sum(by_kind.values()):,} ({counts(by_kind)})",
        f"  by the category AI's line: {counts(by_line, 25)}",
    ]
    for kind, found in sorted(examples.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:20]:
        for _price_value, place in sorted(found)[:EXAMPLES]:
            lines.append(f"  {kind}: {_card(products[place], shop_of)} | the AI's line: {line_of(products[place]) or 'none'}")
    return lines


def parents_now(
    products: Sequence[Any],
    kinds: Sequence[frozenset[str]],
    switches: Any,
    line_of: Any,
    shop_of: Any,
) -> list[str]:
    """Look 2b: the products the category AI filed at a line the list keeps open for narrower
    lines alone ("Health & Beauty > Personal Care", open for perfume): by line, by their kind
    (none, or doubtful), by shop, the cheapest of each line. A product of a closed narrower line
    filed there is shown; one of a closed kind leaves with the mend."""
    from picwise_providers import category_scope

    held: dict[tuple[str, ...], str] = {}
    by_line: Counter = Counter()
    by_kind: Counter = Counter()
    by_shop: Counter = Counter()
    examples: dict[str, list[tuple[float, int]]] = {}
    for place, (product, product_kinds) in enumerate(zip(products, kinds)):
        line = line_of(product)
        levels = category_scope.levels_of(line) if line else ()
        if not levels:
            continue
        if levels not in held:
            held[levels] = line_kind(levels, switches)
        if held[levels] != "open for a narrower line":
            continue
        real = _real(product_kinds)
        name = (", ".join(sorted(category_scope._narrowest(real))) if real
                else "doubtful" if "__uncertain_kind__" in product_kinds else "no kind")
        by_line[line] += 1
        by_kind[name] += 1
        by_shop[shop_of(product)] += 1
        examples.setdefault(line, []).append((_price(product), place))
    lines = [
        f"products filed at a line kept open for narrower lines alone: {sum(by_line.values()):,}",
        f"  by line: {counts(by_line, 25)}",
        f"  by kind: {counts(by_kind, 30)}",
        f"  by shop: {counts(by_shop, 15)}",
    ]
    for line, found in sorted(examples.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:12]:
        for _price_value, place in sorted(found)[:3]:
            real = _real(kinds[place])
            lines.append(f"  {line}: {_card(products[place], shop_of)} | kind: "
                         f"{', '.join(sorted(real)) or ('doubtful' if '__uncertain_kind__' in kinds[place] else 'none')}")
    return lines


def _price(product: Any) -> float:
    from picwise_providers.decision_labels import parse_price_amount

    value = parse_price_amount(getattr(product, "price_text", ""))
    return float(value) if value is not None else float("inf")


def _card(product: Any, shop_of: Any) -> str:
    from picwise_surface.shop_names import shop_display_name

    return f"{product.price_text} {_short(product.title, TITLE)} ({_short(shop_display_name(shop_of(product)), 22)})"


def without(prepared: Any, shut: Sequence[bool]) -> Any:
    """The copy as the mend's preparation would leave it: the products it closes gone, the
    choices of a general kind worked out again on what stays."""
    from picwise_providers.kind_choices import build_kind_choices

    keep = [place for place, closed in enumerate(shut) if not closed]
    products = tuple(prepared.products[place] for place in keep)
    non_new = tuple(prepared.non_new[place] for place in keep)
    kinds = tuple(prepared.kinds[place] for place in keep)
    fields = tuple(prepared.search_fields[place] for place in keep)
    new = [place for place, condition in enumerate(non_new) if not condition]
    choices = build_kind_choices([products[place] for place in new], [kinds[place] for place in new],
                                 [fields[place] for place in new])
    return dataclasses.replace(prepared, products=products, non_new=non_new, kinds=kinds, search_fields=fields,
                               choices=choices)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("catalogue", type=Path, help="a copy of the server's prepared catalogue")
    parser.add_argument("--meter", type=Path, required=True, help="a copy of the meter's folder")
    parser.add_argument("--shelves", default="")
    parser.add_argument("--gone", default="")
    parser.add_argument("--offers", default="")
    parser.add_argument("--families", default="")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    import look_itself
    import meter_service
    from measure_after import SEARCHES
    from picwise_nlu.product_concepts import get_product_concepts
    from picwise_providers import ai_shelves, category_scope
    from picwise_providers.catalogue_cap import shop_of
    from picwise_surface.shop_names import shop_display_name

    began = time.monotonic()
    if args.shelves and Path(args.shelves).is_file() and Path(args.shelves).stat().st_size:
        os.environ["PICWISE_AI_SHELVES_FILE"] = str(Path(args.shelves).resolve())
    try:
        prepared = look_itself._load(args.catalogue, gone=args.gone, offers=args.offers, families=args.families)
    except Exception as error:  # a look only
        print(f"the look: the catalogue could not be read: {type(error).__name__}: {error}")
        return 0
    if prepared is None:
        print("the look: the copy is not a prepared catalogue")
        return 0
    switches = category_scope.read_switches()
    lists = ai_shelves.kind_lists()
    if switches is None or not lists:
        print("the look: the list or the kinds' lists cannot be read")
        return 0
    closed = category_scope._closed_kinds_of(switches, lists)
    table = ai_shelves.answers()

    def line_of(product: Any) -> str:
        return ai_shelves.line_of(str(product.title or ""), str(product.brand or ""), product.raw, table) or ""

    print(f"the copy, prepared at {prepared.prepared_at.isoformat()}: {len(prepared.products):,} products; the list's"
          f" switch {'on' if switches.on else 'off'}, its kinds {'on' if switches.kinds else 'off'} in this checkout;"
          f" the AI's lines {len(table):,}; read in {time.monotonic() - began:.0f} s")

    print("look 1: the products of a kind the list closes whole, on the site now")
    shut, lines = closed_now(prepared.products, prepared.kinds, closed, switches, lists, line_of, shop_of)
    for line in lines:
        print(f"  {line}")
    print("look 2: the doubtful products of a closed kind (they stay; no search for their kind finds them)")
    for line in doubtful_now(prepared.products, prepared.search_fields, prepared.kinds, closed, line_of, shop_of):
        print(f"  {line}")
    print("look 2b: the products filed at a line the list keeps open for narrower lines alone")
    for line in parents_now(prepared.products, prepared.kinds, switches, line_of, shop_of):
        print(f"  {line}")

    after = without(prepared, shut)
    shops_before = {shop_of(product) for product in prepared.products}
    shops_after = {shop_of(product) for product in after.products}
    kinds_before: Counter = Counter(kind for kinds in prepared.kinds for kind in _real(kinds))
    kinds_after: Counter = Counter(kind for kinds in after.kinds for kind in _real(kinds))
    emptied = sorted(kind for kind in kinds_before if not kinds_after.get(kind))
    open_lose = Counter({kind: kinds_before[kind] - kinds_after.get(kind, 0) for kind in kinds_before
                         if kind not in closed and kinds_before[kind] > kinds_after.get(kind, 0)})
    print("look 3: the catalogue with the mend")
    print(f"  products {len(prepared.products):,} -> {len(after.products):,}; shops {len(shops_before):,} ->"
          f" {len(shops_after):,}" + (f" (gone: {', '.join(sorted(shop_display_name(s) for s in shops_before - shops_after))})"
                                     if shops_before - shops_after else ""))
    print(f"  kinds left with no product: {len(emptied)} ({', '.join(emptied) or 'none'})")
    print(f"  open kinds that lose products (a broader kind of a closed one): {counts(open_lose)}")

    names = [(concept.concept_id, concept.english[0]) for concept in get_product_concepts() if concept.english][:KIND_NAMES]
    queries = list(dict.fromkeys([*SEARCHES, *(name for _kind, name in names)]))
    seen = products_seen(meter_service.read_verdicts(args.meter / meter_service.VERDICTS_NAME), queries)
    by_q: dict[str, list[Seen]] = {}
    for item in seen.values():
        by_q.setdefault(item.q, []).append(item)
    index = {str(product.provider_product_id): place for place, product in enumerate(prepared.products)}

    def search_all(query_list: Sequence[str]) -> dict[str, dict[str, Any]]:
        found = {}
        for query in query_list:
            answer = look_itself.searched(query, CARDS)
            answer["places"] = [index[one] for one in answer["cards"] if one in index]
            answer["recommended_place"] = index.get(answer["recommended"])
            found[query] = answer
        return found

    def verdict(query: str, place: int) -> str:
        product = prepared.products[place]
        item = match(by_q.get(_norm(query), []), str(product.title or ""), shop_display_name(shop_of(product)))
        return item.verdict if item is not None else NEVER_JUDGED

    def card(place: int) -> str:
        product = prepared.products[place]
        return f"{product.price_text} | {_short(product.title, TITLE)} | {_short(shop_display_name(shop_of(product)), 22)}"

    kind_queries = [name for _kind, name in names if name not in SEARCHES]
    # The site as it is: the list's kinds off, so that a search for a closed kind reads as before.
    as_now = dataclasses.replace(switches, kinds=False)
    with mock.patch.object(category_scope, "read_switches", lambda path=None: as_now):
        before_searches = search_all(SEARCHES)
        before_kinds = search_all(kind_queries)
    _use(after, args.catalogue)
    mended = dataclasses.replace(switches, kinds=True)
    with mock.patch.object(category_scope, "read_switches", lambda path=None: mended):
        after_searches = search_all(SEARCHES)
        after_kinds = search_all(kind_queries)

    print("look 4: the 40 searches before and after (the meter's verdict of any day it saw a card)")
    totals = {"before": Counter(), "after": Counter()}
    for query in SEARCHES:
        old, new = before_searches[query], after_searches[query]
        totals["before"].update(verdict(query, place) for place in old["places"])
        totals["after"].update(verdict(query, place) for place in new["places"])
        left = [place for place in old["places"] if place not in new["places"]]
        came = [place for place in new["places"] if place not in old["places"]]
        same = old["recommended_place"] == new["recommended_place"]
        if not left and not came and same and old["total"] == new["total"]:
            continue
        print(f'  "{query}" ({old["kind"] or "no kind"}): {old["total"]:,} products -> {new["total"]:,};'
              f" leave {len(left)}, come {len(came)}")
        if not same:
            print("    the Recommended: "
                  + (card(old["recommended_place"]) if old["recommended_place"] is not None else "none")
                  + "  ->  " + (card(new["recommended_place"]) if new["recommended_place"] is not None else "none"))
        for place in left:
            print(f"    leaves: {card(place)} | the meter: {verdict(query, place)} | the AI's line:"
                  f" {line_of(prepared.products[place]) or 'none'}")
        for place in came:
            print(f"    comes: {card(place)} | the meter: {verdict(query, place)} | the AI's line:"
                  f" {line_of(prepared.products[place]) or 'none'}")
    for when in ("before", "after"):
        counted = totals[when]
        print(f"  {when}: right {counted['yes']}, wrong {counted['no']}, cannot be told {counted['unsure']},"
              f" {NEVER_JUDGED} {counted[NEVER_JUDGED]} ({_share(counted['yes'], counted['no'])} of those judged)")

    print(f"look 5: every kind's first name searched before and after ({len(names)} kinds)")
    kind_totals = {"before": Counter(), "after": Counter()}
    changed: list[str] = []
    emptied_searches: list[str] = []
    for kind, name in names:
        old = before_searches.get(name) or before_kinds.get(name) or {}
        new = after_searches.get(name) or after_kinds.get(name) or {}
        kind_totals["before"].update(verdict(name, place) for place in old.get("places", []))
        kind_totals["after"].update(verdict(name, place) for place in new.get("places", []))
        if old.get("places") != new.get("places") or old.get("total") != new.get("total"):
            changed.append(f"{name} ({kind}{', closed' if kind in closed else ''}) {old.get('total', 0):,} -> {new.get('total', 0):,}")
            if old.get("total") and not new.get("total"):
                emptied_searches.append(name)
    for when in ("before", "after"):
        counted = kind_totals[when]
        print(f"  {when}: right {counted['yes']:,}, wrong {counted['no']:,}, cannot be told {counted['unsure']:,},"
              f" {NEVER_JUDGED} {counted[NEVER_JUDGED]:,} ({_share(counted['yes'], counted['no'])} of those judged)")
    print(f"  searches that change: {len(changed)}; left with no product: {len(emptied_searches)}"
          f" ({', '.join(emptied_searches) or 'none'})")
    for line in changed:
        print(f"    {line}")
    print(f"the look took {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
