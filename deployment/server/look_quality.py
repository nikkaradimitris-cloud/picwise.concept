"""Why the quality of the 40 searches fell: a read-only look (owner, 2026-12-02: «ναι»).

The quality meter (`meter_service.py`; `docs/PICWISE_KIND_ITSELF_RULES.md`, section 9) read
the first 12 cards of the 40 searches right at 95.1% on 27/11 and at 93.0% on 2/12. Asked
whether to look, read-only, at why, the owner said «ναι» (2026-12-02, evening Athens; the
checks' rules, section 24). Run on GitHub's runner by `.github/workflows/server-look-quality.yml`
with copies of the server's files: the meter's days and verdicts, the prepared catalogue and
what the site reads beside it, the AI's shelves and the kind-itself answers. Nothing is asked
of any AI; nothing on the server or the site changes.

1. the meter's days: the 40 searches' cards right, wrong and unsure, day by day;
2. what changed in their first cards since `--since`: each product (a search's words, a card's
   title and its shop; a card whose price changed is the same product) by the first and the
   last day the meter saw it: the wrong ones and the right ones that came and went, by shop
   and by search;
3. the 40 searches as the site answers them on the copy: how many of their cards are products
   the catalogue first kept after `--since` (its memory, when given); each card the meter calls
   wrong, the way it came, the night its product was first kept and what the kind-itself
   answers kept say of it;
4. the same searches were the kind-itself answers read (`data/kind_itself_switch.json` on, no
   brake): the cards that would leave and come, each with the meter's verdict where it has
   one; and what an asking would ask now, and its cost by the trials of 22/11.

Titles, shops, prices and kinds' names are printed, never a link, an id or a key. Exits 0.

    python3 deployment/server/look_quality.py CATALOGUE.json.gz --meter DIR [--since 2026-11-27] \
        [--shelves SHELVES.jsonl.gz] [--itself ANSWERS.jsonl.gz] [--memory MEMORY.sqlite] \
        [--gone GONE.json] [--offers OFFERS.json] [--families FAMILIES.json]
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (ROOT, ROOT / "src", HERE):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

CARDS = 12
SINCE = "2026-11-27"
# The meter's days printed before `--since`.
DAYS_BEFORE = 7
TITLE = 80
# The products a list names, at most.
LISTED = 60
VERDICTS = ("yes", "no", "unsure")
NOT_MATCHED = "not matched"
NEVER_JUDGED = "never judged"


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split()).lower()


def _short(text: Any, width: int = TITLE) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= width else text[: width - 1].rstrip() + "…"


def _share(right: int, wrong: int) -> str:
    return f"{100 * right / (right + wrong):.1f}%" if right + wrong else "none judged"


def shop_name(line: Any) -> str:
    """A card's shop line ("GamingKit via Awin") as the shop's own name."""
    text = " ".join(str(line or "").split())
    return text.rsplit(" via ", 1)[0] if " via " in text else text


@dataclass
class Seen:
    """One product of a search as the meter's verdicts saw it: the first and the last day,
    and the verdict, price and reason of its card seen last."""

    q: str
    title: str
    shop: str
    first: str
    last: str
    verdict: str
    price: str
    why: str


def products_seen(verdicts: Mapping[str, Mapping[str, Any]], searches: Iterable[str]) -> dict[tuple[str, str, str], Seen]:
    """The meter's verdicts of `searches`, one entry a product (a search's words, a card's
    title, its shop): a card whose price changed was judged again under a new key, and is
    still the same product."""
    wanted = {_norm(search) for search in searches}
    found: dict[tuple[str, str, str], Seen] = {}
    for entry in verdicts.values():
        q = _norm(entry.get("q"))
        if q not in wanted or entry.get("is") not in VERDICTS:
            continue
        title, shop = " ".join(str(entry.get("title") or "").split()), shop_name(entry.get("shop"))
        last = str(entry.get("seen") or entry.get("at") or "")
        first = str(entry.get("at") or last)
        key = (q, _norm(title), _norm(shop))
        known = found.get(key)
        if known is None:
            found[key] = Seen(q, title, shop, first, last, str(entry["is"]), str(entry.get("price") or ""),
                              str(entry.get("why") or ""))
            continue
        if first and (not known.first or first < known.first):
            known.first = first
        if last > known.last:
            known.last, known.verdict = last, str(entry["is"])
            known.price, known.why = str(entry.get("price") or ""), str(entry.get("why") or "")
    return found


def days_report(days: Sequence[Mapping[str, Any]], since: str, before: int = DAYS_BEFORE) -> list[str]:
    """The meter's days from `before` days ahead of `since`: the 40 searches' cards."""
    start = (date.fromisoformat(since) - timedelta(days=before)).isoformat()
    lines = []
    for entry in sorted(days, key=lambda entry: str(entry.get("day"))):
        if str(entry.get("day")) < start:
            continue
        yes, no = int(entry.get("yes") or 0), int(entry.get("no") or 0)
        unsure, not_judged = int(entry.get("unsure") or 0), int(entry.get("not_judged") or 0)
        lines.append(f"{entry['day']}: {yes} of {yes + no} cards right ({_share(yes, no)}); wrong {no}, cannot be told"
                     f" {unsure}, not judged {not_judged}; cards {yes + no + unsure + not_judged}")
    return lines or ["no day kept"]


def _counts(items: Iterable[Seen]) -> str:
    counted = Counter(item.verdict for item in items)
    return f"right {counted['yes']}, wrong {counted['no']}, cannot be told {counted['unsure']}"


def _by(items_came: Iterable[Seen], items_gone: Iterable[Seen], name: str) -> list[tuple[str, Counter]]:
    """Per shop or per search: what came and went, by verdict; the most wrong gained first."""
    table: dict[str, Counter] = {}
    for word, items in (("came", items_came), ("gone", items_gone)):
        for item in items:
            table.setdefault(getattr(item, name), Counter())[f"{word} {item.verdict}"] += 1
    return sorted(table.items(), key=lambda pair: (pair[1]["gone no"] - pair[1]["came no"],
                                                    -sum(pair[1].values()), pair[0]))


def _row(counter: Counter) -> str:
    return (f"came wrong {counter['came no']}, gone wrong {counter['gone no']}, came right {counter['came yes']},"
            f" gone right {counter['gone yes']}"
            + (f", came or gone not told {counter['came unsure'] + counter['gone unsure']}"
               if counter["came unsure"] + counter["gone unsure"] else ""))


def change_report(seen: Mapping[tuple[str, str, str], Seen], since: str, listed: int = LISTED) -> list[str]:
    """What changed in the searches' first cards since `since`, by the days the meter saw
    each product: there then, came after, gone since; by shop and by search; the wrong ones
    that came and went, and the right ones that went, named."""
    if not seen:
        return ["no verdict of the 40 searches kept"]
    latest = max(item.last for item in seen.values())
    now = [item for item in seen.values() if item.last == latest]
    then = [item for item in seen.values() if item.first <= since <= item.last]
    came = [item for item in now if item.first > since]
    gone = [item for item in seen.values() if since <= item.last < latest]
    lines = [
        f"the meter's last day: {latest}; its products then {len(now)} ({_counts(now)})",
        f"there on {since} (first seen then or before, last then or after): {len(then)} ({_counts(then)})",
        f"came after {since}, there on {latest}: {len(came)} ({_counts(came)})",
        f"gone: seen on {since} or after, not on {latest}: {len(gone)} ({_counts(gone)})",
        "by shop, the most wrong gained first:",
        *(f"  {shop}: {_row(counter)}" for shop, counter in _by(came, gone, "shop")),
        "by search, the most wrong gained first:",
        *(f'  "{search}": {_row(counter)}' for search, counter in _by(came, gone, "q")),
    ]
    for title, items, day in (
        (f"came after {since}, wrong", [item for item in came if item.verdict == "no"], "first"),
        (f"gone since {since}, wrong", [item for item in gone if item.verdict == "no"], "last"),
        (f"gone since {since}, right", [item for item in gone if item.verdict == "yes"], "last"),
    ):
        lines.append(f"{title} ({len(items)}):")
        for item in sorted(items, key=lambda item: (item.q, getattr(item, day), item.shop, item.title))[:listed]:
            lines.append(f'  "{item.q}": {_short(item.title)} ({item.shop}, {item.price}), {day} {getattr(item, day)}'
                         + (f": {_short(item.why, 70)}" if item.verdict == "no" else ""))
        if len(items) > listed:
            lines.append(f"  {len(items) - listed} more not named")
    return lines


def match(pool: Iterable[Seen], title: str, shop: str) -> Seen | None:
    """The meter's product for a card of the copy, of the same search: the same shop and
    title, or a title one begins with the other (the page names a product its shop lists in
    sizes without its size); the one seen last first."""
    shop_key, title_key = _norm(shop), _norm(title)
    candidates = sorted((item for item in pool if _norm(item.shop) == shop_key), key=lambda item: item.last, reverse=True)
    for item in candidates:
        if _norm(item.title) == title_key:
            return item
    for item in candidates:
        other = _norm(item.title)
        if other and title_key and (title_key.startswith(other) or other.startswith(title_key)):
            return item
    return None


def answers_said(by_key: Mapping[str, Sequence[Any]], key: str, kinds: Iterable[str], kind: str) -> str:
    """What the kind-itself answers kept say of a product: for the search's kind and the
    product's own narrowest kinds, the first and the second reading."""
    if not key:
        return "no question (no kind of its own)"
    kept = {record.kind: record for record in by_key.get(key, ())}
    if not kept:
        return "no question kept (the asking has not reached it)"
    import look_itself

    wanted = [kind] if kind else []
    wanted += [one for one in sorted(look_itself.narrowest(look_itself.real_kinds(frozenset(kinds)))) if one not in wanted]
    parts = []
    for one in wanted:
        record = kept.get(one)
        if record is not None:
            parts.append(f"{one}: first {record.first.said if record.first else '-'},"
                         f" second {record.second.said if record.second else '-'}")
    return "; ".join(parts) if parts else "kept for other kinds only: " + ", ".join(sorted(kept))


def memory_reader(path: str, since: str = SINCE) -> Callable[[Any], tuple[str, str]]:
    """By the catalogue's memory (`catalogue_memory`, read only), the night a product was
    first kept, and on which prepared nights from `since` it was kept, one mark a night ("+"
    kept, "-" not): its `seen_nights` has bit 0 for its last night kept, bit 1 for the
    prepared night before it, and so on. ("", "") when it is not there, or no memory is given."""
    if not path or not Path(path).is_file():
        return lambda product: ("", "")
    from picwise_providers.catalogue_memory import product_key

    connection = sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro&immutable=1", uri=True)
    nights = [str(row[0]) for row in connection.execute("SELECT night FROM nights ORDER BY night")]
    place = {night: number for number, night in enumerate(nights)}
    shown = [night for night in nights if night >= since]

    def kept(product: Any) -> tuple[str, str]:
        row = connection.execute("SELECT first_seen, last_seen, seen_nights FROM products WHERE key = ?",
                                 (product_key(product),)).fetchone()
        if row is None:
            return "", ""
        first, last, bits = str(row[0]), str(row[1]), int(row[2] or 1)
        marks = "".join(
            "+" if night <= last and last in place and bits >> (place[last] - place[night]) & 1 else "-"
            for night in shown
        )
        return first, marks

    return kept


def _use(prepared: Any, path: Path) -> None:
    """`prepared` made this process's site catalogue, its kinds as it carries them (as
    `look_itself._load` does with the copy)."""
    from picwise_providers import state
    from picwise_providers.awin_adapter import feed_file_cache_key
    from picwise_providers.prepared_catalogue import PreparedFileCheck
    from picwise_providers.search_selection import product_kind_key

    state._PREPARED_STATE.clear()
    state._PREPARED_STATE.update(
        file_key=feed_file_cache_key(str(path)),
        prepared=prepared,
        check=PreparedFileCheck("fresh", prepared, prepared.prepared_at),
    )
    state.remember_product_kinds({
        product_kind_key(product, fields): kinds
        for product, fields, kinds in zip(prepared.products, prepared.search_fields, prepared.kinds)
    })


def catalogue_report(
    catalogue: Path,
    seen: Mapping[tuple[str, str, str], Seen],
    searches: Sequence[str],
    *,
    shelves: str = "",
    itself: str = "",
    memory: str = "",
    gone: str = "",
    offers: str = "",
    families: str = "",
    today: str = "",
    since: str = SINCE,
) -> list[str]:
    """Parts 3 and 4: the searches on the copy as the site answers them, then with the
    kind-itself answers read."""
    import ask_itself
    import look_itself
    from picwise_providers import kind_itself
    from picwise_providers.catalogue_cap import shop_of
    from picwise_surface.shop_names import shop_display_name

    began = time.monotonic()
    if shelves and Path(shelves).is_file() and Path(shelves).stat().st_size:
        os.environ["PICWISE_AI_SHELVES_FILE"] = str(Path(shelves).resolve())
    prepared = look_itself._load(catalogue, gone=gone, offers=offers, families=families)
    if prepared is None:
        return ["look 3: the copy is not a prepared catalogue"]
    records = kind_itself.read_answers(itself) if itself and Path(itself).is_file() else {}
    by_key: dict[str, list[Any]] = {}
    for record in records.values():
        by_key.setdefault(record.key, []).append(record)
    read, counts = ask_itself.read_kinds(prepared)
    first_kept = memory_reader(memory, since)
    index = {str(product.provider_product_id): place for place, product in enumerate(prepared.products)}
    by_q: dict[str, list[Seen]] = {}
    for item in seen.values():
        by_q.setdefault(item.q, []).append(item)
    latest = max((item.last for item in seen.values()), default="")
    lines = [
        f"the copy, prepared at {prepared.prepared_at.isoformat()}: {len(prepared.products):,} products,"
        f" {counts['with_a_question']:,} with a question, {counts['read_otherwise_here']:,} whose kinds read here are"
        f" not the prepared file's; {len(records):,} kind-itself questions kept; read in {time.monotonic() - began:.0f} s",
    ]

    def cards_of(query: str) -> tuple[str, int, list[int], str]:
        found = look_itself.searched(query, CARDS)
        return found["kind"], found["total"], [index[one] for one in found["cards"] if one in index], found["error"]

    def shop(place: int) -> str:
        return shop_display_name(shop_of(prepared.products[place]))

    def verdict(query: str, place: int, today_only: bool) -> str:
        pool = by_q.get(_norm(query), [])
        if today_only:
            pool = [item for item in pool if item.last == latest]
        item = match(pool, str(prepared.products[place].title or ""), shop(place))
        return item.verdict if item is not None else ""

    def card(place: int, kind: str, kinds: Sequence[frozenset[str]]) -> str:
        product = prepared.products[place]
        return (f"{product.price_text} | {_short(product.title, 70)} | {_short(shop(place), 24)}"
                f" | {look_itself.way_of(kinds[place], kind)}")

    lines.append(f"look 3: the 40 searches on the copy as the site answers them; the cards first kept after {since};"
                 f" each card the meter called wrong on {latest}")
    before: dict[str, tuple[str, list[int]]] = {}
    totals: Counter = Counter()
    for query in searches:
        kind, total, places, error = cards_of(query)
        before[query] = (kind, places)
        said = [verdict(query, place, True) or NOT_MATCHED for place in places]
        kept = [first_kept(prepared.products[place]) for place in places]
        counted = Counter(said)
        counted["new"] = sum(1 for day, _marks in kept if day > since)
        counted["new wrong"] = sum(1 for (day, _marks), one in zip(kept, said) if day > since and one == "no")
        totals.update(counted)
        lines.append(f'  "{query}" ({kind or "no kind"}, {total:,} products): {len(places)} cards; right {counted["yes"]},'
                     f' wrong {counted["no"]}, cannot be told {counted["unsure"]}, {NOT_MATCHED} {counted[NOT_MATCHED]};'
                     f' first kept after {since} {counted["new"]}' + (f"; the search failed ({error})" if error else ""))
        for place, one, (day, marks) in zip(places, said, kept):
            if one == "no":
                lines.append(f"    {card(place, kind, prepared.kinds)} | kept from {day or '?'}"
                             + (f", the nights from {since} {marks}" if marks else "")
                             + f" | {answers_said(by_key, read(place)[2], prepared.kinds[place], kind)}")
    lines.append(f"  in all: right {totals['yes']}, wrong {totals['no']}, cannot be told {totals['unsure']},"
                 f" {NOT_MATCHED} {totals[NOT_MATCHED]} ({_share(totals['yes'], totals['no'])} of those matched);"
                 f" first kept after {since} {totals['new']}, of them wrong {totals['new wrong']}")

    began = time.monotonic()
    items, night, kinds = ask_itself.name_round(records, prepared.products, read,
                                                today or datetime.now(timezone.utc).date().isoformat())
    lines += [
        "look 4: the same searches were the kind-itself answers read (its switch on, no brake)",
        *(f"  {line}" for line in ask_itself.effect(night)),
        f"  what an asking would ask now: {ask_itself.named(items)}",
        f"  {ask_itself.estimate(items)}",
        f"  {ask_itself.by_shop(items)}",
    ]
    switched = replace(prepared, kinds=tuple(kinds))
    _use(switched, catalogue)
    left_all: Counter = Counter()
    came_all: Counter = Counter()
    after: Counter = Counter()
    for query in searches:
        kind, places = before[query]
        _kind, _total, now, error = cards_of(query)
        left = [place for place in places if place not in now]
        came = [place for place in now if place not in places]
        for place in now:
            after[verdict(query, place, False) or NEVER_JUDGED] += 1
        if not left and not came and not error:
            continue
        left_said = [verdict(query, place, True) or NOT_MATCHED for place in left]
        came_said = [verdict(query, place, False) or NEVER_JUDGED for place in came]
        left_all.update(left_said)
        came_all.update(came_said)
        lines.append(f'  "{query}": leave {len(left)}, come {len(came)}' + (f"; the search failed ({error})" if error else ""))
        for place, one in zip(left, left_said):
            lines.append(f"    leaves: {card(place, kind, prepared.kinds)} | the meter: {one}")
        for place, one in zip(came, came_said):
            lines.append(f"    comes: {card(place, kind, switched.kinds)} | the meter: {one}")
    lines += [
        f"  in all, cards that leave {sum(left_all.values())}: wrong {left_all['no']}, right {left_all['yes']}, cannot be"
        f" told {left_all['unsure']}, {NOT_MATCHED} {left_all[NOT_MATCHED]}",
        f"  cards that come {sum(came_all.values())}: right {came_all['yes']}, wrong {came_all['no']}, cannot be told"
        f" {came_all['unsure']}, {NEVER_JUDGED} {came_all[NEVER_JUDGED]} (the meter's verdict of any day it saw them)",
        f"  the 40 searches' cards right, of those judged: now {_share(totals['yes'], totals['no'])};"
        f" with the answers read {_share(after['yes'], after['no'])}, {after[NEVER_JUDGED]} cards never judged left out",
        f"  look 4 took {time.monotonic() - began:.0f} s",
    ]
    return lines


def wrong_seen_report(verdicts: Mapping[str, Mapping[str, Any]], today: str, days: int,
                      *, searches_listed: int = 80, cards_listed: int = 6) -> list[str]:
    """Look 0 (`--wrong-days`, the daily task of 14/12): every card the meter judged wrong and last saw on
    a page within `days` days up to `today`, of the 40 searches and of every kind's first name alike: by
    shop, then by search with each card's price, title, shop and the meter's reason, the searches with
    the most first. What the health run's few lines leave out, so that the wrong cards are read by cause,
    many at once. Titles, shops, prices and the meter's words only."""
    first = (date.fromisoformat(today) - timedelta(days=days - 1)).isoformat()
    wrong = [entry for entry in verdicts.values()
             if entry.get("is") == "no" and first <= str(entry.get("seen") or "") <= today]
    judged = [entry for entry in verdicts.values()
              if entry.get("is") in ("yes", "no") and first <= str(entry.get("seen") or "") <= today]
    lines = [f"look 0: the cards the meter judged wrong and saw last from {first} to {today}: {len(wrong):,} of "
             f"{len(judged):,} judged cards seen then"]
    shops = Counter(shop_name(entry.get("shop")) for entry in wrong)
    lines.append("  by shop: " + "; ".join(f"{shop} {count:,}" for shop, count in shops.most_common(15)))
    by_search: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for entry in wrong:
        by_search[str(entry.get("q") or "")].append(entry)
    ordered = sorted(by_search.items(), key=lambda item: (-len(item[1]), item[0]))
    for search, entries in ordered[:searches_listed]:
        lines.append(f"  \"{search}\": {len(entries)}")
        for entry in sorted(entries, key=lambda one: str(one.get("title") or ""))[:cards_listed]:
            lines.append(f"    {_short(entry.get('price'), 14)} | {_short(entry.get('title'), 70)} | "
                         f"{_short(shop_name(entry.get('shop')), 24)} | {_short(entry.get('why'), 60)}")
    if len(ordered) > searches_listed:
        lines.append(f"  and {len(ordered) - searches_listed} more searches, "
                     f"{sum(len(entries) for _search, entries in ordered[searches_listed:]):,} cards")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("catalogue", type=Path, help="a copy of the server's prepared catalogue")
    parser.add_argument("--meter", type=Path, required=True, help="a copy of the meter's folder")
    parser.add_argument("--since", default=SINCE, help="the day the changes are counted from")
    parser.add_argument("--shelves", default="")
    parser.add_argument("--itself", default="", help="the kind-itself answers kept")
    parser.add_argument("--memory", default="", help="the catalogue's memory, read only")
    parser.add_argument("--gone", default="")
    parser.add_argument("--offers", default="")
    parser.add_argument("--families", default="")
    parser.add_argument("--wrong-days", type=int, default=0, help="look 0: the wrong cards seen in so many days")
    parser.add_argument("--only-wrong", action="store_true", help="look 0 alone")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    import meter_service
    from measure_after import SEARCHES

    began = time.monotonic()
    if args.wrong_days > 0:
        verdicts = meter_service.read_verdicts(args.meter / meter_service.VERDICTS_NAME)
        days_kept = meter_service.read_days(args.meter / meter_service.DAYS_NAME)
        today = max((str(entry.get("day") or "") for entry in days_kept), default="") or max(
            (str(entry.get("seen") or "") for entry in verdicts.values()), default="")
        if today:
            for line in wrong_seen_report(verdicts, today, args.wrong_days):
                print(line)
        else:
            print("look 0: the meter has kept no day")
        if args.only_wrong:
            print(f"the look took {time.monotonic() - began:.0f} s")
            return 0
    print("look 1: the meter's days, the 40 searches")
    for line in days_report(meter_service.read_days(args.meter / meter_service.DAYS_NAME), args.since):
        print(f"  {line}")
    verdicts = meter_service.read_verdicts(args.meter / meter_service.VERDICTS_NAME)
    versions = Counter(str(entry.get("v") or "") for entry in verdicts.values())
    print(f"look 2: the 40 searches' first cards since {args.since}, by the meter's verdicts ({len(verdicts):,} kept;"
          f" {len(versions)} versions of its question)")
    seen = products_seen(verdicts, SEARCHES)
    for line in change_report(seen, args.since):
        print(f"  {line}")
    try:
        lines = catalogue_report(args.catalogue, seen, SEARCHES, shelves=args.shelves, itself=args.itself,
                                 memory=args.memory, gone=args.gone, offers=args.offers, families=args.families,
                                 since=args.since)
    except Exception as error:  # a look only
        lines = [f"look 3 and 4: failed: {type(error).__name__}: {error}"]
    for line in lines:
        print(line)
    print(f"the look took {time.monotonic() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
