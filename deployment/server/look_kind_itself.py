"""Task 6's look before its «ανέβασε»: the catalogue with the answers to "is it the kind itself" read.

`docs/PICWISE_KIND_ITSELF_RULES.md`, section 12.3: the catalogue with the answers and the switch
on, as the server would read it; per kind, what leaves by answer and what comes back, with
examples; the kinds a brake would hold; the meter on the 40 searches and every kind, before and
after; the Recommended of each of the 40 searches before and after. Built on the owner's «Ναι και
στα τρία» (2026-12-03, to the day's report, question 1: the asking of the questions the answers
kept did not hold, then this look). Run on GitHub's runner by
`.github/workflows/server-look-kind-itself.yml` with copies of the server's files: the prepared
catalogue and what the site reads beside it, the AI's shelves, the kind-itself answers, the quality
meter's verdicts. Nothing is asked of any AI: a card the meter has never judged is counted as such.
Nothing on the server or the site changes.

1. the answers kept, by reading and answer, and what an asking would still ask;
2. the catalogue with them read: the switch's first night reads every answer (the rules' 7.5), so
   no brake holds; per kind, what leaves (by answer) and what comes back, the cheapest as examples,
   each with the reading's own words;
3. the 40 searches before and after: the Recommended, the cards that leave and come, each with the
   meter's verdict of any day it saw it;
4. every kind's first name searched before and after, counted by the meter's verdicts;
5. with `--judge-budget` above 0 (the handoff's next step of 2026-12-03: "the cards the meter never
   judged, judged by the meter's model on the runner, within the day's $2"): every card of parts 3
   and 4, before or after, that the meter never judged is judged by the meter's own question and
   model (`picwise_ai.meter`, Claude Opus 5.5), one search a call, the meter's twelve cards at most,
   stopped before the budget as the meter stops; then both parts counted again with every card
   judged, and the cards judged now named. Its verdicts are printed only: nothing is kept on the
   server, and the meter's own days are untouched. With no budget it counts what it would ask.

Titles, shops, prices and kinds' names are printed, never a link, an id or a key. Exits 0.

    python3 deployment/server/look_kind_itself.py CATALOGUE.json.gz --meter DIR --itself ANSWERS.jsonl.gz \
        [--shelves SHELVES.jsonl.gz] [--gone GONE.json] [--offers OFFERS.json] [--families FAMILIES.json] \
        [--judge-budget DOLLARS]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (ROOT, ROOT / "src", HERE):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from look_quality import NEVER_JUDGED, Seen, _norm, _share, _short, _use, match, products_seen  # noqa: E402

CARDS = 12
# The kinds named, and the examples of each, at most.
KINDS_LISTED = 40
EXAMPLES = 3
TITLE = 60
# Part 5: calls out at once, as the meter's own (`meter_service.WORKERS`); the cards judged now
# that a list names, at most.
JUDGE_WORKERS = 4
JUDGED_LISTED = 80


def readings_report(records: Mapping[tuple[str, str], Any]) -> list[str]:
    """The answers kept: how many questions, and each reading by what it said."""
    first = Counter(record.first.said for record in records.values() if record.first is not None)
    second = Counter(record.second.said for record in records.values() if record.second is not None)

    def said(counter: Counter) -> str:
        return ", ".join(f"{answer} {count:,}" for answer, count in counter.most_common()) or "none"

    return [
        f"questions kept {len(records):,}; first readings {sum(first.values()):,} ({said(first)})",
        f"second readings {sum(second.values()):,} ({said(second)})",
    ]


def _real(kinds: frozenset[str]) -> frozenset[str]:
    return frozenset(kind for kind in kinds if not kind.startswith("__"))


def changes_by_kind(
    products: Sequence[Any],
    before: Sequence[frozenset[str]],
    after: Sequence[frozenset[str]],
    keys: Callable[[int], str],
    records: Mapping[tuple[str, str], Any],
) -> dict[str, dict[str, Any]]:
    """Per kind, the products that leave it (by the answer that took them, or "with a narrower
    kind" for a broader kind left with it) and those that come back, each as (price, place)."""
    from picwise_providers.kind_itself import _price

    table: dict[str, dict[str, Any]] = {}
    for place, (old, new) in enumerate(zip(before, after)):
        old_real, new_real = _real(old), _real(new)
        if old_real == new_real:
            continue
        price = _price(products[place])
        for kind in old_real - new_real:
            record = records.get((keys(place), kind))
            answer = record.second.said if record is not None and record.second is not None else "with a narrower kind"
            entry = table.setdefault(kind, {"leave": Counter(), "come": 0, "left": [], "came": []})
            entry["leave"][answer] += 1
            entry["left"].append((price, place))
        for kind in new_real - old_real:
            entry = table.setdefault(kind, {"leave": Counter(), "come": 0, "left": [], "came": []})
            entry["come"] += 1
            entry["came"].append((price, place))
    return table


def kinds_report(
    table: Mapping[str, Mapping[str, Any]],
    products: Sequence[Any],
    keys: Callable[[int], str],
    records: Mapping[tuple[str, str], Any],
    listed: int = KINDS_LISTED,
    examples: int = EXAMPLES,
) -> list[str]:
    """The kinds that change the most, each with its counts and the cheapest examples."""
    from picwise_providers.catalogue_cap import shop_of

    def example(place: int, kind: str) -> str:
        product = products[place]
        record = records.get((keys(place), kind))
        reading = record.second if record is not None and record.second is not None else None
        words = f' ("{_short(reading.what, 50)}")' if reading is not None and reading.what else ""
        return f"{product.price_text} {_short(product.title, TITLE)} ({_short(shop_of(product), 20)}){words}"

    def cheapest(places: Sequence[tuple[float, int]]) -> list[int]:
        """The cheapest, one a title: a product's sizes and colours are one example."""
        chosen: list[int] = []
        titles: set[str] = set()
        for _price, place in sorted(places, key=lambda pair: pair[0]):
            title = " ".join(str(products[place].title or "").lower().split())
            if title not in titles:
                titles.add(title)
                chosen.append(place)
            if len(chosen) == examples:
                break
        return chosen

    order = sorted(table.items(), key=lambda pair: (-(sum(pair[1]["leave"].values()) + pair[1]["come"]), pair[0]))
    lines = [f"kinds that change: {len(table)}; the {min(listed, len(table))} that change the most:"]
    for kind, entry in order[:listed]:
        leave = sum(entry["leave"].values())
        how = ", ".join(f"{answer} {count:,}" for answer, count in entry["leave"].most_common())
        lines.append(f"  {kind}: leave {leave:,}" + (f" ({how})" if how else "") + f", come back {entry['come']:,}")
        for place in cheapest(entry["left"]):
            lines.append(f"    leaves: {example(place, kind)}")
        for place in cheapest(entry["came"]):
            lines.append(f"    comes back: {example(place, kind)}")
    return lines


def closed_kind(kind_lines: Sequence[tuple[tuple[str, ...], bool]], switches: Any) -> bool:
    """A kind the owner's category list closes: every line the AI chose for it (`kind_lines.json`,
    not those its check added alone), or every line when it has none of its own, closed."""
    own = [levels for levels, alone in kind_lines if not alone] or [levels for levels, _alone in kind_lines]
    return bool(own) and not any(switches.is_open(levels) for levels in own)


def closed_kinds_report(
    table: Mapping[str, Mapping[str, Any]],
    products: Sequence[Any],
    before: Sequence[frozenset[str]],
    after: Sequence[frozenset[str]],
    *,
    lists: Mapping[str, Any] | None = None,
    switches: Any = None,
    listed: int = KINDS_LISTED,
    examples: int = EXAMPLES,
) -> list[str]:
    """The kinds the owner's category list closes (`closed_kind`; owner, 2026-11-22: «Καλώδια
    αντάπτορες φορτιστές ... έξω»), and the products of them the catalogue holds now and with the
    answers read: a product reaches the site under the line the category AI gave it, so one filed
    under another, open line is shown in a closed kind (2026-12-04: three shampoos come back to
    "shampoo" though the list closes Hair Care, filed under kitchen tools, track lighting and personal
    care). Counts by kind; the cheapest of those that come back, and of the closed kinds that hold
    the most now, named with the category AI's line."""
    from picwise_providers import ai_shelves, category_scope
    from picwise_providers.catalogue_cap import shop_of
    from picwise_surface.shop_names import shop_display_name

    lists = ai_shelves.kind_lists() if lists is None else lists
    switches = category_scope.read_switches() if switches is None else switches
    if switches is None:
        return ["the kinds the owner's list closes: the list cannot be read, not counted"]
    closed = {kind for kind, kind_lines in lists.items() if kind_lines and closed_kind(kind_lines, switches)}
    now: dict[str, list[int]] = {}
    then: dict[str, list[int]] = {}
    places_now: set[int] = set()
    places_then: set[int] = set()
    for place, (old, new) in enumerate(zip(before, after)):
        for kind in _real(old) & closed:
            now.setdefault(kind, []).append(place)
            places_now.add(place)
        for kind in _real(new) & closed:
            then.setdefault(kind, []).append(place)
            places_then.add(place)
    came = {kind: list(entry.get("came") or ()) for kind, entry in table.items() if kind in closed and entry.get("came")}
    left = {kind: list(entry.get("left") or ()) for kind, entry in table.items() if kind in closed and entry.get("left")}

    def counts(found: Mapping[str, Sequence[Any]]) -> str:
        order = sorted(found.items(), key=lambda pair: (-len(pair[1]), pair[0]))
        return ", ".join(f"{kind} {len(places):,}" for kind, places in order[:listed]) or "none"

    def named(place: int, kind: str) -> str:
        product = products[place]
        return (f"  {kind}: {product.price_text} {_short(product.title, TITLE)}"
                f" ({_short(shop_display_name(shop_of(product)), 20)}){ai_line_of(product)}")

    lines_out = [
        f"the kinds the owner's list closes (every line the AI chose for the kind closed): {len(closed):,};"
        f" with products now {len(now):,}",
        f"products of a closed kind now: {len(places_now):,} ({counts(now)})",
        f"with the answers read: {len(places_then):,}; come back to a closed kind {sum(len(v) for v in came.values()):,}"
        f" ({counts(came)}); leave one {sum(len(v) for v in left.values()):,} ({counts(left)})",
    ]
    for kind, found in sorted(came.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:listed]:
        for _price, place in sorted(found, key=lambda pair: pair[0])[:examples]:
            lines_out.append("comes back" + named(place, kind))
    from picwise_providers.kind_itself import _price

    for kind, found in sorted(now.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:listed]:
        for place in sorted(found, key=lambda one: _price(products[one]))[:2]:
            lines_out.append("shown now" + named(place, kind))
    return lines_out


def ai_line_of(product: Any) -> str:
    """The category AI's line of a card that comes or leaves, as look 3 prints it after the card
    (2026-12-04: three shampoos come to "shampoo" though the owner's list closes Hair Care); ""
    when the shelves' answers are not copied or hold none for it."""
    from picwise_providers import ai_shelves

    found = ai_shelves.line_of(str(product.title or ""), str(product.brand or ""), product.raw)
    return f" | the AI's line: {found}" if found else ""


def judge_card(product: Any) -> dict[str, str]:
    """A card as part 5's judge is shown it: its title, its shop's name and its price, as the
    look reads them from the copy (the page draws a product its shop lists in sizes without its
    size, and its shop "via Awin": neither is what a verdict turns on)."""
    from picwise_providers.catalogue_cap import shop_of
    from picwise_surface.shop_names import shop_display_name

    price = " ".join(str(product.price_text or "").split())
    currency = str(getattr(product, "currency", "") or "").strip().upper()
    try:
        amount = float(price.replace(",", ""))
    except ValueError:
        amount = None
    if amount is not None and currency in ("", "GBP"):
        price = f"£{amount:,.2f}"
    elif amount is not None:
        price = f"{amount:,.2f} {currency}"
    return {"title": " ".join(str(product.title or "").split()), "shop": shop_display_name(shop_of(product)),
            "price": price}


def judge_calls(wanted: Mapping[str, Sequence[int]], cards: int) -> list[tuple[str, list[int]]]:
    """The calls part 5 makes: one search's cards never judged, at most `cards` a call."""
    calls = []
    for query, places in wanted.items():
        for start in range(0, len(places), max(1, cards)):
            calls.append((query, list(places[start:start + max(1, cards)])))
    return calls


def judge(
    calls: Sequence[tuple[str, Sequence[int]]],
    card_of: Callable[[int], dict[str, str]],
    ask_fn: Callable[[dict[str, Any]], Any],
    budget: float,
    workers: int = JUDGE_WORKERS,
) -> tuple[dict[tuple[str, int], tuple[str, str]], dict[str, Any]]:
    """Each call's cards judged by the meter's own question (`picwise_ai.meter.request_kwargs`),
    stopped before `budget` dollars as the meter stops (`meter_service.run`): a call is sent only
    when its guessed cost fits beside what is spent; a call that failed leaves its cards with no
    verdict. The verdicts by (search, place), and the run's counts."""
    import meter_service
    from picwise_ai import meter
    from picwise_ai.client import Budget

    spend = Budget(budget)
    lock = threading.Lock()
    state: dict[str, Any] = {"calls": 0, "failed": 0, "cost": 0.0, "stopped": "", "judged": 0}
    found_all: dict[tuple[str, int], tuple[str, str]] = {}

    def one(call: tuple[str, Sequence[int]]) -> None:
        query, places = call
        with lock:
            if state["stopped"]:
                return
            guess = 1.5 * state["cost"] / state["calls"] if state["calls"] else meter_service.FIRST_GUESS_USD
        if not spend.reserve(guess):
            with lock:
                state["stopped"] = state["stopped"] or f"its limit of ${budget:.2f}"
            return
        answer, cost = None, 0.0
        try:
            answer = ask_fn(meter.request_kwargs(query, [card_of(place) for place in places]))
            cost = float(getattr(answer, "cost_usd", 0.0) or 0.0)
        except Exception:  # a call that failed is a call with no verdict
            answer = None
        finally:
            spend.settle(guess, cost)
        found = meter.checked_verdicts(getattr(answer, "answer", None), len(places))
        with lock:
            state["calls"] += 1
            state["cost"] += cost
            state["failed"] += not found
            for number, place in enumerate(places, 1):
                if number in found:
                    state["judged"] += 1
                    found_all[(query, place)] = found[number]

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(one, calls))
    return found_all, state


def meter_rate(folder: Path) -> tuple[int, float] | None:
    """The meter's last day as its note gives it: the cards it judged and what they cost; None
    when the note is not there or judged nothing."""
    try:
        note = json.loads((folder / "day.json").read_text(encoding="utf-8"))
        judged, cost = int(note.get("judged_today") or 0), float(note.get("cost_usd") or 0.0)
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    return (judged, cost) if judged > 0 and cost > 0 else None


def main(argv: list[str] | None = None, ask_fn: Callable[[dict[str, Any]], Any] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("catalogue", type=Path, help="a copy of the server's prepared catalogue")
    parser.add_argument("--meter", type=Path, required=True, help="a copy of the meter's folder")
    parser.add_argument("--itself", required=True, help="the kind-itself answers kept")
    parser.add_argument("--shelves", default="")
    parser.add_argument("--gone", default="")
    parser.add_argument("--offers", default="")
    parser.add_argument("--families", default="")
    parser.add_argument("--judge-budget", type=float, default=0.0,
                        help="part 5: the most the judging of the cards never judged may cost, in dollars (0: count only)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    import ask_itself
    import look_itself
    import meter_service
    from measure_after import SEARCHES
    from picwise_nlu.product_concepts import get_product_concepts
    from picwise_providers import kind_itself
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
    records = kind_itself.read_answers(args.itself) if Path(args.itself).is_file() else {}
    read, counts = ask_itself.read_kinds(prepared)
    names = [(concept.concept_id, concept.english[0]) for concept in get_product_concepts() if concept.english]
    queries = list(dict.fromkeys([*SEARCHES, *(name for _kind, name in names)]))
    seen = products_seen(meter_service.read_verdicts(args.meter / meter_service.VERDICTS_NAME), queries)
    by_q: dict[str, list[Seen]] = {}
    for item in seen.values():
        by_q.setdefault(item.q, []).append(item)
    index = {str(product.provider_product_id): place for place, product in enumerate(prepared.products)}
    print(f"the copy, prepared at {prepared.prepared_at.isoformat()}: {len(prepared.products):,} products,"
          f" {counts['with_a_question']:,} with a question, {counts['taken_out_by_the_lists']:,} taken out of a kind by the"
          f" lists (the category AI's line off the kind's); the meter's products {len(seen):,}; read in"
          f" {time.monotonic() - began:.0f} s")

    print("look 1: the answers kept")
    for line in readings_report(records):
        print(f"  {line}")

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

    def ai_line(place: int) -> str:
        return ai_line_of(prepared.products[place])

    before_searches = search_all(SEARCHES)
    before_kinds = search_all([name for _kind, name in names if name not in SEARCHES])
    today = datetime.now(timezone.utc).date().isoformat()
    items, night, kinds = ask_itself.name_round(records, prepared.products, read, today)
    print("look 2: the catalogue with the answers read (the switch on; its first night reads every answer, the"
          " rules' 7.5: no brake holds)")
    for line in ask_itself.effect(night):
        print(f"  {line}")
    print(f"  what an asking would still ask: {ask_itself.named(items)}")
    keys = lambda place: read(place)[2]  # noqa: E731
    table = changes_by_kind(prepared.products, prepared.kinds, kinds, keys, records)
    for line in kinds_report(table, prepared.products, keys, records):
        print(f"  {line}")
    for line in closed_kinds_report(table, prepared.products, prepared.kinds, kinds):
        print(f"  {line}")

    switched = replace(prepared, kinds=tuple(kinds))
    _use(switched, args.catalogue)
    after_searches = search_all(SEARCHES)
    after_kinds = search_all([name for _kind, name in names if name not in SEARCHES])

    print("look 3: the 40 searches before and after (the meter's verdict of any day it saw a card)")
    totals = {"before": Counter(), "after": Counter()}
    for query in SEARCHES:
        old, new = before_searches[query], after_searches[query]
        totals["before"].update(verdict(query, place) for place in old["places"])
        totals["after"].update(verdict(query, place) for place in new["places"])
        left = [place for place in old["places"] if place not in new["places"]]
        came = [place for place in new["places"] if place not in old["places"]]
        same = old["recommended_place"] == new["recommended_place"]
        if not left and not came and same:
            continue
        print(f'  "{query}": {old["total"]:,} products -> {new["total"]:,}; leave {len(left)}, come {len(came)}')
        if not same:
            print("    the Recommended: "
                  + (card(old["recommended_place"]) if old["recommended_place"] is not None else "none")
                  + "  ->  " + (card(new["recommended_place"]) if new["recommended_place"] is not None else "none"))
        for place in left:
            print(f"    leaves: {card(place)} | the meter: {verdict(query, place)}{ai_line(place)}")
        for place in came:
            print(f"    comes: {card(place)} | the meter: {verdict(query, place)}{ai_line(place)}")
    for when in ("before", "after"):
        counted = totals[when]
        print(f"  {when}: right {counted['yes']}, wrong {counted['no']}, cannot be told {counted['unsure']},"
              f" {NEVER_JUDGED} {counted[NEVER_JUDGED]} ({_share(counted['yes'], counted['no'])} of those judged)")

    print(f"look 4: every kind's first name searched before and after ({len(names)} kinds; the meter's verdict of"
          " any day it saw a card)")
    kind_totals = {"before": Counter(), "after": Counter()}
    changed_kinds = 0
    wrong_gone: Counter = Counter()
    right_gone: Counter = Counter()
    for _kind, name in names:
        old = (before_searches.get(name) or before_kinds.get(name) or {}).get("places", [])
        new = (after_searches.get(name) or after_kinds.get(name) or {}).get("places", [])
        kind_totals["before"].update(verdict(name, place) for place in old)
        kind_totals["after"].update(verdict(name, place) for place in new)
        if old != new:
            changed_kinds += 1
        for place in old:
            if place not in new:
                said = verdict(name, place)
                if said == "no":
                    wrong_gone[name] += 1
                elif said == "yes":
                    right_gone[name] += 1
    for when in ("before", "after"):
        counted = kind_totals[when]
        print(f"  {when}: right {counted['yes']:,}, wrong {counted['no']:,}, cannot be told {counted['unsure']:,},"
              f" {NEVER_JUDGED} {counted[NEVER_JUDGED]:,} ({_share(counted['yes'], counted['no'])} of those judged)")
    print(f"  kinds whose first {CARDS} cards change: {changed_kinds}")
    print("  the wrong cards that leave, by kind: "
          + (", ".join(f"{name} {count}" for name, count in wrong_gone.most_common(KINDS_LISTED)) or "none"))
    print("  the right cards that leave, by kind: "
          + (", ".join(f"{name} {count}" for name, count in right_gone.most_common(KINDS_LISTED)) or "none"))

    def kind_places(name: str, when: str) -> list[int]:
        found = ((before_searches.get(name) or before_kinds.get(name)) if when == "before"
                 else (after_searches.get(name) or after_kinds.get(name)))
        return list((found or {}).get("places", []))

    look_judged(
        searches=[(query, before_searches[query]["places"], after_searches[query]["places"]) for query in SEARCHES],
        kinds=[(name, kind_places(name, "before"), kind_places(name, "after")) for _kind, name in names],
        verdict=verdict, card=card, card_of=lambda place: judge_card(prepared.products[place]), by_q=by_q,
        meter_folder=args.meter, budget=args.judge_budget, ask_fn=ask_fn,
    )
    print(f"the look took {time.monotonic() - began:.0f} s")
    return 0


def look_judged(
    *,
    searches: Sequence[tuple[str, Sequence[int], Sequence[int]]],
    kinds: Sequence[tuple[str, Sequence[int], Sequence[int]]],
    verdict: Callable[[str, int], str],
    card: Callable[[int], str],
    card_of: Callable[[int], dict[str, str]],
    by_q: dict[str, list[Any]],
    meter_folder: Path,
    budget: float,
    ask_fn: Callable[[dict[str, Any]], Any] | None,
) -> None:
    """Part 5: the cards of parts 3 and 4 (each search's first cards before and after) that the
    meter never judged, judged now by its own question and model; then both parts counted again
    with every card judged, and the cards judged now named. Its verdicts join `by_q` for this
    run only."""
    from picwise_ai import meter

    wanted: dict[str, list[int]] = {}
    for query, before, after in [*searches, *kinds]:
        for place in [*before, *after]:
            if verdict(query, place) == NEVER_JUDGED:
                bucket = wanted.setdefault(query, [])
                if place not in bucket:
                    bucket.append(place)
    count = sum(len(places) for places in wanted.values())
    calls = judge_calls(wanted, meter.CARDS)
    print(f"look 5: the cards of looks 3 and 4 the meter never judged, judged now by its own question and model"
          f" ({meter.MODEL}, effort {meter.EFFORT}); the verdicts are printed only, nothing is kept on the server")
    rate = meter_rate(meter_folder)
    guess = (f"; by the meter's last day ({rate[0]:,} cards, ${rate[1]:.2f}) about ${count * rate[1] / rate[0]:.2f}"
             if rate else "")
    print(f"  never judged: {count:,} cards of {len(wanted):,} searches, {len(calls):,} calls{guess}")
    if not calls:
        return
    if budget <= 0:
        print("  not asked: no budget given (a count only)")
        return
    if ask_fn is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("  no key in the environment: nothing is judged")
            return
        from picwise_ai.client import ask, make_client

        client = make_client(timeout=120.0, max_retries=3)
        ask_fn = lambda request: ask(request, client=client)  # noqa: E731
    found, state = judge(calls, card_of, ask_fn, budget)
    print(f"  judged now {state['judged']:,} of {count:,} cards in {state['calls']:,} calls ({state['failed']} failed);"
          f" ${state['cost']:.4f} of the ${budget:.2f}" + (f"; stopped at {state['stopped']}" if state["stopped"] else ""))
    today = datetime.now(timezone.utc).date().isoformat()
    for (query, place), (said, why) in sorted(found.items(), key=lambda pair: (pair[0][0], pair[0][1])):
        shown = card_of(place)
        by_q.setdefault(_norm(query), []).append(
            Seen(_norm(query), shown["title"], shown["shop"], today, today, said, shown["price"], why))

    def said_now(query: str, place: int) -> str:
        pair = found.get((query, place))
        return f"{pair[0]}: {pair[1]}" if pair is not None else verdict(query, place)

    for part, sets in (("the 40 searches", searches), ("every kind's first name", kinds)):
        totals = {"before": Counter(), "after": Counter()}
        for query, before, after in sets:
            totals["before"].update(verdict(query, place) for place in before)
            totals["after"].update(verdict(query, place) for place in after)
        print(f"  {part}, with the cards judged now:")
        for when in ("before", "after"):
            counted = totals[when]
            share = (f"{_share(counted['yes'], counted['no'])} of those judged" if counted["yes"] + counted["no"]
                     else "none judged")
            print(f"    {when}: right {counted['yes']:,}, wrong {counted['no']:,}, cannot be told {counted['unsure']:,},"
                  f" {NEVER_JUDGED} {counted[NEVER_JUDGED]:,} ({share})")
    print("  the 40 searches, the cards judged now that come or leave:")
    named = 0
    for query, before, after in searches:
        for word, places, other in (("comes", after, before), ("leaves", before, after)):
            for place in places:
                if place not in other and (query, place) in found:
                    print(f'    "{query}": {word}: {card(place)} | judged now: {said_now(query, place)}')
                    named += 1
    if not named:
        print("    none")
    moves: dict[str, Counter] = {"wrong that come": Counter(), "right that come": Counter(),
                                 "wrong that leave": Counter(), "right that leave": Counter()}
    wrong_came: list[tuple[str, int]] = []
    for name, before, after in kinds:
        for place in after:
            if place not in before:
                said = verdict(name, place)
                if said in ("yes", "no"):
                    moves["wrong that come" if said == "no" else "right that come"][name] += 1
                if said == "no" and (name, place) in found:
                    wrong_came.append((name, place))
        for place in before:
            if place not in after:
                said = verdict(name, place)
                if said in ("yes", "no"):
                    moves["wrong that leave" if said == "no" else "right that leave"][name] += 1
    print("  every kind, with the cards judged now:")
    for title, counter in moves.items():
        print(f"    the {title} ({sum(counter.values()):,}), by kind: "
              + (", ".join(f"{name} {number}" for name, number in counter.most_common(KINDS_LISTED)) or "none"))
    print(f"  every kind, the wrong cards judged now that come ({len(wrong_came):,}):")
    for name, place in wrong_came[:JUDGED_LISTED]:
        print(f'    "{name}": {card(place)} | {said_now(name, place)}')
    if len(wrong_came) > JUDGED_LISTED:
        print(f"    {len(wrong_came) - JUDGED_LISTED:,} more not named")


if __name__ == "__main__":
    sys.exit(main())
