"""Which categories of Google's taxonomy the site shows: a switch for each category and
subcategory (`docs/PICWISE_CATEGORY_SWITCHES.md`).

The owner, 2026-11-22, on problem categories («Τι θα έλεγες άμα κάναμε λίγο πιο
συγκεκριμένες τις κατηγορίες ... αυτές που είναι που προβληματικές τώρα ... να της
αφαιρούσαμε τελείως»), and which stay: «Σπίτι κήπος ...τεχνολογία ..ένδυση υπόδηση.. κρατάμε και τα
δαχτυλίδια ρολόγια αξεσουάρ», toys too; «Όλο το παιχνίδι είναι στις υπό κατηγορίες», the
ones of products of little value or hard to identify out; «Και τα είδη pet shop έξω.. όπως
και τα είδη καλλωπισμού»; «Καλώδια αντάπτορες φορτιστές προστατευτικά οθόνες θήκες κινητών
τηλεχειριστήρια μπαταρίες ραντάρ ... έξω»; «κρατάμε τα αρώματα». 2026-11-23, asked of what
had not been talked over: bedding, pools and hot tubs, fireplaces and smoke alarms out, ink
and toner out, video games, television mounts and hats, scarves and gloves in; no lowest
price at this step («Κανένα όριο σε αυτό το επίπεδο»); and how: «Να δημιουργήσεις έναν
διακόπτη για κάθε μία κατηγορία και υποκατηγορία αυτής έτσι ώστε όταν φτιάξουμε το
διαχειριστικό να μπορεί ένας άνθρωπος με το χέρι να ανοίγει να κλείνει μία κατηγορία ...
χωρίς πολλά μπερδέματα ή κώδικες».

The list (`data/category_switches.json`): one line a category or subcategory of Google's
taxonomy (`google`, read by the program), its name for the owner (`name`), open or closed
(`on`); a line may carry `site`, the words a visitor is told PicWise covers. A product is
shown only when the line the AI gave it (`ai_shelves`) is under a top line of the list and
every line of the list above it, its own included, is open: closing a category closes all
under it. A level the list does not name takes its parent's word. A product the AI has
given no line yet, or a slip (`ai_shelves.SLIP_LINES`), is not decided here: the checks
hold a new one until it has its line and cut one with none (their rules 5.5). With no
answers of the AI at all, nothing is decided.

A line may carry `min`, the lowest price in pounds a product of it is shown at (the owner,
2026-11-24: «κανένα προϊόν μέσα στα αρώματα δεν μπορεί να έχει λιγότερο από 10 λίρες γλυτώνω με
όλη αυτή τη σαβούρα ... όλες τις κατηγορίες και υποκατηγορίες πρέπει να δεις και να ορίσεις ένα
ελάχιστο ποσό»; the 95 floors proposed that day, «Τα εγκρίνω όπως είναι», closed lines too, «και
ας είναι κλειστό»). A product of an open line priced under the floor of the nearest line at or
above its own that has one is left out as a closed one is (`Switches.floor`), at the shop's own
price (its sale price where the shop gives one), nothing worked out.

The whole rule stands behind the list's own switch (its top `on`), false until the owner's
«ανέβασε»: with it false nothing is closed and the night only counts what each line holds,
for the night's note (`last_note`) and the dashboard to come. Applied in the preparation
before anything counts products (`state.prepare_feed_catalogue`): the answers to the
question "is it the kind itself", how many of a shop's products pass, the cap of a
category, the bot's candidates and the AI's next questions all see only what the list
lets through. Read with the code (`prepared_catalogue._FROZEN_FILES`): a change to the list
prepares the catalogue again.

The closed categories close completely (the owner, 2026-12-04 17:08 Athens, shown the closed
categories: «Ωραία να κλείσουν εντελώς αυτές»): no product of a closed line shows, whatever
line the AI gave it. The AI's line alone let through products of kinds every line of which
the list closes, filed under another, open line, often far off (saunas under "Exercise Bands",
toner under "Electronics > Video", rugs under "End Tables"), or under a line kept open for one
narrower line alone ("Health & Beauty > Personal Care", open for perfume); the kinds' lists keep
such lines as the kind's own where the check found the kind's products there
(`kind_lines.json`, `exact`), so those products kept their kind. With the list's `kinds` true
(beside `on`), a kind the list closes (`closed_kind`: every line the AI chose for it closed) is
closed whole: a product whose narrowest kinds are all such kinds leaves the preparation with
the closed lines' products, before anything counts products (`settle_kinds`), the cut products
the bot asks again are not of them (`passing`), and a search for such a kind puts no other
product in its place, none of its broader kind ("backpack" is no search for bags) and none found
by its words (`kind_closed`, `search_selection`).
"""
from __future__ import annotations

import json
import threading
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import ai_shelves
from .contracts import ProviderProduct
from .decision_labels import parse_price_amount

_REPO_ROOT = Path(__file__).resolve().parents[2]
SWITCHES_FILE = _REPO_ROOT / "data" / "category_switches.json"
# How many shops the night's note names, those the list closes most products of first.
SHOPS_LISTED = 40

_LOCK = threading.Lock()
_READ: dict[str, Any] = {}
_LAST_NOTE: dict[str, Any] | None = None


def levels_of(line: str) -> tuple[str, ...]:
    """A line of Google's taxonomy as its levels, as the AI's lines are read
    (`ai_shelves._levels`: spaces and case do not count)."""
    return tuple(" ".join(part.split()).casefold() for part in str(line or "").split(">") if part.strip())


@dataclass(frozen=True)
class Line:
    """A line of the list."""

    google: str
    levels: tuple[str, ...]
    name: str
    on: bool
    site: str = ""
    # The lowest price in pounds a product of it is shown at; None when the line sets none.
    min_price: float | None = None


@dataclass(frozen=True)
class Switches:
    """The list as read: its own switch and its lines, in the file's order; `kinds`, whether a
    kind every line of which the list closes is closed whole (the owner, 2026-12-04: «Ωραία να
    κλείσουν εντελώς αυτές»)."""

    on: bool
    lines: tuple[Line, ...]
    by_levels: Mapping[tuple[str, ...], Line]
    kinds: bool = False
    # Whether a product the AI's first reading put on a broad line (`general`) is judged by the
    # second reading's line where it has one (`ai_shelves.second_line_of`; owner, 2026-12-07
    # 00:40 Athens, «Ναι να το φτιάξεις»: what goes to a closed line leaves).
    second: bool = False
    # Every level above a closed line of the list (`general` reads it).
    narrower_closed: frozenset[tuple[str, ...]] = frozenset()

    def general(self, levels: Sequence[str]) -> bool:
        """A line the list keeps open while it closes a line under it ("Electronics" open, its
        cables closed): a product filed at it is of none of the narrower lines, so the list
        cannot tell whether it is of a closed one (the look of 5/12, 2b)."""
        levels = tuple(levels)
        return levels in self.narrower_closed and self.is_open(levels)

    def closing(self, levels: Sequence[str]) -> Line | None:
        """The line of the list that closes a product of these levels, the highest first;
        None when it is open."""
        for depth in range(1, len(levels) + 1):
            line = self.by_levels.get(tuple(levels[:depth]))
            if line is not None and not line.on:
                return line
        return None

    def is_open(self, levels: Sequence[str]) -> bool:
        """Whether a product of these levels is shown: its top line is on the list, and no
        line of the list above it, its own included, is closed."""
        levels = tuple(levels)
        if not levels or levels[:1] not in self.by_levels:
            return False
        return self.closing(levels) is None

    def floor(self, levels: Sequence[str]) -> Line | None:
        """The nearest line at or above these levels that sets a lowest price; None when none
        does."""
        for depth in range(len(levels), 0, -1):
            line = self.by_levels.get(tuple(levels[:depth]))
            if line is not None and line.min_price is not None:
                return line
        return None

    def under_floor(self, levels: Sequence[str], product: ProviderProduct) -> Line | None:
        """The line whose lowest price this product, of these levels, is priced under; None
        when it is not, or its price cannot be read."""
        line = self.floor(levels)
        if line is None:
            return None
        price = parse_price_amount(getattr(product, "price_text", ""))
        return line if price is not None and price < float(line.min_price or 0) else None

    def line_open(self, line: Line) -> bool:
        """Whether a line of the list is open with every line above it."""
        return self.is_open(line.levels)


def _parse(payload: Any) -> Switches:
    if not isinstance(payload, Mapping) or not isinstance(payload.get("lines"), list):
        raise ValueError("no list of lines")
    lines: list[Line] = []
    by_levels: dict[tuple[str, ...], Line] = {}
    for entry in payload["lines"]:
        if not isinstance(entry, Mapping):
            raise ValueError("a line that is not an object")
        google = str(entry.get("google") or "").strip()
        levels = levels_of(google)
        if not levels:
            raise ValueError("a line with no category")
        if levels in by_levels:
            raise ValueError(f"a category twice: {google}")
        if not isinstance(entry.get("on"), bool):
            raise ValueError(f"no true or false for {google}")
        floor = entry.get("min")
        if floor is not None and (isinstance(floor, bool) or not isinstance(floor, (int, float)) or floor < 0):
            raise ValueError(f"a lowest price that is no number of pounds for {google}")
        line = Line(google=google, levels=levels, name=str(entry.get("name") or "").strip() or google,
                    on=entry["on"], site=str(entry.get("site") or "").strip(),
                    min_price=float(floor) if floor is not None else None)
        lines.append(line)
        by_levels[levels] = line
    if "kinds" in payload and not isinstance(payload.get("kinds"), bool):
        raise ValueError("no true or false for the kinds")
    if "second" in payload and not isinstance(payload.get("second"), bool):
        raise ValueError("no true or false for the second reading")
    narrower_closed = frozenset(line.levels[:depth] for line in lines if not line.on
                                for depth in range(1, len(line.levels)))
    return Switches(on=payload.get("on") is True, lines=tuple(lines), by_levels=by_levels,
                    kinds=payload.get("kinds") is True, second=payload.get("second") is True,
                    narrower_closed=narrower_closed)


def read_switches(path: Path | None = None) -> Switches | None:
    """The list, read again only when its file changes; None when it cannot be read (then
    nothing is closed, and the night's note says why)."""
    path = SWITCHES_FILE if path is None else path
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return None
    key = str(path)
    with _LOCK:
        cached = _READ.get(key)
        if cached is not None and cached[0] == stamp:
            return cached[1]
    try:
        switches = _parse(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        switches = None
    with _LOCK:
        _READ[key] = (stamp, switches)
    return switches


def scope_on(path: Path | None = None) -> bool:
    """The whole rule's switch: true when the list closes what it says."""
    switches = read_switches(path)
    return switches is not None and switches.on


def product_levels(product: ProviderProduct, table: Mapping[str, str] | None = None) -> tuple[str, ...] | None:
    """The levels of the line the AI gave a product; None when it has none yet, none fits,
    or it slipped (the checks decide those: their rules 5.5)."""
    line = ai_shelves.line_of(product.title, product.brand, product.raw, table)
    if not line or ai_shelves.is_slip(line):
        return None
    return levels_of(line) or None


def judged_levels(
    product: ProviderProduct,
    switches: Switches,
    table: Mapping[str, str] | None = None,
    second: Mapping[str, tuple[str, str]] | None = None,
) -> tuple[tuple[str, ...] | None, bool]:
    """The levels the list judges a product by, and whether they are the second reading's: the
    first reading's line (`product_levels`); with the list's `second` on, for a product whose
    first line is a broad one (`Switches.general`), the second reading's line where it gave one
    (not "no line fits", not a slip) about that same first line."""
    table = ai_shelves.answers() if table is None else table
    line = ai_shelves.line_of(product.title, product.brand, product.raw, table)
    if not line or ai_shelves.is_slip(line):
        return None, False
    levels = levels_of(line) or None
    if levels is None or not switches.second or not switches.general(levels):
        return levels, False
    key = ai_shelves.key_of(product.title, product.brand, product.raw)
    deeper = ai_shelves.second_line_of(key, line, second)
    if not deeper or ai_shelves.is_slip(deeper) or not levels_of(deeper):
        return levels, False
    return levels_of(deeper), True


def closes(product: ProviderProduct, *, switches: Switches | None = None,
           table: Mapping[str, str] | None = None) -> bool:
    """Whether the list, its switch on, leaves this product out."""
    switches = read_switches() if switches is None else switches
    if switches is None or not switches.on:
        return False
    table = ai_shelves.answers() if table is None else table
    if not table:
        return False
    levels, _second = judged_levels(product, switches, table)
    return levels is not None and (not switches.is_open(levels) or switches.under_floor(levels, product) is not None)


def passing(products: Iterable[ProviderProduct]) -> list[ProviderProduct]:
    """The products the list lets through (all of them with its switch off, and all of them
    should reading it fail: the list never stops the night's preparation); with its `kinds`
    on, not those read as a kind it closes whole either (`kinds_closed`, each product's kinds
    as the search reads them; should that fail, those the lines let through)."""
    products = list(products)
    try:
        switches = read_switches()
        if switches is None or not switches.on:
            return products
        table = ai_shelves.answers()
        if not table:
            return products
        kept = [product for product in products if not closes(product, switches=switches, table=table)]
    except Exception:
        return products
    try:
        closed = closed_kinds(switches)
        if not closed:
            return kept
        from .search_selection import _product_search_fields, kinds_read

        return [product for product in kept
                if not kinds_closed(kinds_read(product, _product_search_fields(product))[1], closed)]
    except Exception:
        return kept


def closed_kind(kind_lines: Sequence[tuple[tuple[str, ...], bool]], switches: Switches) -> bool:
    """A kind the list closes whole: every line the AI chose for it (`ai_shelves.kind_lists`,
    its own and its narrower kinds', not those its check added alone), or every line when it
    has none of its own, closed. Read by the look of 2026-12-04 first
    (`deployment/server/look_kind_itself.py`): 101 kinds, 557 products of them on the site."""
    own = [levels for levels, alone in kind_lines if not alone] or [levels for levels, _alone in kind_lines]
    return bool(own) and not any(switches.is_open(levels) for levels in own)


def _closed_kinds_of(switches: Switches, lists: Mapping[str, Any]) -> frozenset[str]:
    return frozenset(kind for kind, kind_lines in lists.items() if kind_lines and closed_kind(kind_lines, switches))


# The kinds worked out for the last list and kinds' lists read: (the list, the lists, the kinds).
_CLOSED: list[Any] = [None, None, frozenset()]


def closed_kinds(switches: Switches | None = None, lists: Mapping[str, Any] | None = None) -> frozenset[str]:
    """The kinds the list closes whole (`closed_kind`) while its switch and its `kinds` are on;
    none otherwise. Worked out once for a list and the kinds' lists as read."""
    switches = read_switches() if switches is None else switches
    if switches is None or not switches.on or not switches.kinds:
        return frozenset()
    lists = ai_shelves.kind_lists() if lists is None else lists
    with _LOCK:
        if _CLOSED[0] is switches and _CLOSED[1] is lists:
            return _CLOSED[2]
    found = _closed_kinds_of(switches, lists)
    with _LOCK:
        _CLOSED[0], _CLOSED[1], _CLOSED[2] = switches, lists, found
    return found


def _narrowest(real: Sequence[str]) -> list[str]:
    """The kinds that are no broader kind of another of these (a backpack is a bag)."""
    from picwise_nlu.product_concepts import broader_concepts

    broad = {wide for kind in real for wide in broader_concepts(kind)[1:]}
    return [kind for kind in real if kind not in broad] or list(real)


def kinds_closed(kinds: Iterable[str], closed: frozenset[str]) -> bool:
    """Whether a product read as these kinds is of a kind the list closes whole: it has a kind,
    and each of its narrowest kinds is one of `closed`. A product read as a closed kind and,
    beside it, an open one that is no broader kind of it stays."""
    if not closed:
        return False
    real = [kind for kind in kinds if not kind.startswith("__")]
    if not real or not any(kind in closed for kind in real):
        return False
    return all(kind in closed for kind in _narrowest(real))


def kind_closed(concept_id: str) -> bool:
    """Whether a search for this kind puts no other product in its place (none of its broader
    kind, none found by its words): the list closes the kind whole (`closed_kinds`), and its own
    products left the night's preparation (`settle_kinds`). Read from the list and the kinds'
    lists alone, as the site reads them. False should either fail to be read."""
    if not concept_id:
        return False
    try:
        return str(concept_id) in closed_kinds()
    except Exception:
        return False


def settle_kinds(
    products: Sequence[ProviderProduct],
    kinds: Sequence[Iterable[str]],
    *,
    switches: Switches | None = None,
    lists: Mapping[str, Any] | None = None,
    table: Mapping[str, str] | None = None,
) -> list[bool] | None:
    """For each product, in order with its kinds, whether the kinds the list closes whole let it
    through (`kinds_closed`); None when every product passes (the list's switch or its `kinds`
    off, the list, the kinds' lists or the AI's answers missing, or nothing closed). With the
    list's switch on, the night's note (`last_note`, its `kinds`) counts the kinds closed and
    the products of them, by kind and by shop, and with `kinds` off what they would close."""
    global _LAST_NOTE
    switches = read_switches() if switches is None else switches
    if switches is None or not switches.on:
        return None
    note: dict[str, Any]
    table = ai_shelves.answers() if table is None else table
    lists = ai_shelves.kind_lists() if lists is None else lists
    if not table or not lists:
        note = {"applied": False, "why": "no answers of the AI's categories or no kinds' lists: nothing is decided"}
        _LAST_NOTE = {**(_LAST_NOTE or {}), "kinds": note}
        return None
    from .catalogue_cap import shop_of

    found = closed_kinds(switches, lists) if switches.kinds else _closed_kinds_of(switches, lists)
    keep: list[bool] = []
    by_kind: Counter = Counter()
    by_shop: Counter = Counter()
    for product, product_kinds in zip(products, kinds):
        if kinds_closed(product_kinds, found):
            keep.append(False)
            by_kind.update(_narrowest([kind for kind in product_kinds if not kind.startswith("__")]))
            by_shop[shop_of(product)] += 1
        else:
            keep.append(True)
    closed_count = len(keep) - sum(keep)

    def most(counter: Counter) -> list[tuple[str, int]]:
        return sorted(counter.items(), key=lambda pair: (-pair[1], pair[0]))[:SHOPS_LISTED]

    note = {
        "applied": switches.kinds,
        "closed_kinds": len(found),
        "closed": closed_count,
        "by_kind": [{"kind": kind, "closed": count} for kind, count in most(by_kind)],
        "by_shop": [{"shop": shop, "closed": count} for shop, count in most(by_shop)],
    }
    if not switches.kinds:
        note["why"] = "the kinds off: what they would close is counted, nothing is closed"
    _LAST_NOTE = {**(_LAST_NOTE or {}), "kinds": note}
    if not switches.kinds or not closed_count:
        return None
    return keep


def settle_kinds_or_keep(products: Sequence[ProviderProduct], kinds: Sequence[Iterable[str]]) -> list[bool] | None:
    """`settle_kinds`, but a failure keeps every product and is only noted (its kind, never its
    text): the list never stops the night's preparation."""
    global _LAST_NOTE
    try:
        return settle_kinds(products, kinds)
    except Exception as error:
        _LAST_NOTE = {**(_LAST_NOTE or {}),
                      "kinds": {"applied": False, "error": f"the kinds failed ({type(error).__name__}): every product kept"}}
        return None


def settle(
    products: Sequence[ProviderProduct],
    *,
    switches: Switches | None = None,
    table: Mapping[str, str] | None = None,
) -> list[bool] | None:
    """For each product, whether the list lets it through; None when every product passes
    (the switch off, the list or the AI's answers missing, or nothing closed). The night's
    note (`last_note`) is kept whenever the list and the answers can be read: what each line
    holds of these products, and what the list closes or would close."""
    global _LAST_NOTE
    switches = read_switches() if switches is None else switches
    if switches is None:
        _LAST_NOTE = {"applied": False, "why": "the list cannot be read"}
        return None
    table = ai_shelves.answers() if table is None else table
    if not table:
        _LAST_NOTE = {"applied": False, "why": "no answers of the AI's categories: nothing is decided"}
        return None
    from .catalogue_cap import shop_of

    keep: list[bool] = []
    held: Counter = Counter()
    open_count = closed_count = undecided = 0
    closed_by_shop: Counter = Counter()
    open_by_shop: Counter = Counter()
    closed_by_line: Counter = Counter()
    below_count = 0
    below_by_line: Counter = Counter()
    below_by_shop: Counter = Counter()
    # The second reading (`judged_levels`): read only with the list's `second` on.
    second_table = ai_shelves.second_answers() if switches.second else {}
    by_second = closed_by_second = 0
    closed_by_second_line: Counter = Counter()
    for product in products:
        levels, second = judged_levels(product, switches, table, second_table)
        if levels is None:
            undecided += 1
            keep.append(True)
            continue
        by_second += second
        for depth in range(1, len(levels) + 1):
            if levels[:depth] in switches.by_levels:
                held[levels[:depth]] += 1
        if switches.is_open(levels):
            floor = switches.under_floor(levels, product)
            if floor is not None:
                below_count += 1
                below_by_line[floor.levels] += 1
                below_by_shop[shop_of(product)] += 1
                closed_by_second += second
                keep.append(False)
                continue
            open_count += 1
            open_by_shop[shop_of(product)] += 1
            keep.append(True)
            continue
        closed_count += 1
        closed_by_shop[shop_of(product)] += 1
        line = switches.closing(levels)
        closed_by_line[line.levels if line is not None else levels[:1]] += 1
        if second:
            closed_by_second += 1
            closed_by_second_line[line.google if line is not None else " > ".join(levels[:1])] += 1
        keep.append(False)
    note: dict[str, Any] = {
        "applied": switches.on,
        "products": len(products),
        "open": open_count,
        "closed": closed_count,
        "undecided": undecided,
        "not_listed": sum(count for levels, count in closed_by_line.items() if levels not in switches.by_levels),
        # Under the lowest price of their line (`Switches.floor`; owner, 2026-11-24).
        "under_floor": below_count,
        "under_floor_by_shop": [
            {"shop": shop, "under_floor": count} for shop, count in below_by_shop.most_common(SHOPS_LISTED)
        ],
        "lines": [
            {"google": line.google, "name": line.name, "on": line.on, "open": switches.line_open(line),
             "products": held.get(line.levels, 0),
             **({"min": line.min_price, "under_floor": below_by_line.get(line.levels, 0)}
                if line.min_price is not None else {})}
            for line in switches.lines
        ],
        "closed_by_shop": [
            {"shop": shop, "closed": count, "open": open_by_shop.get(shop, 0)}
            for shop, count in closed_by_shop.most_common(SHOPS_LISTED)
        ],
        # The second reading: the products judged by its line, and those its line closes.
        "second": {"on": switches.second, "answers": len(second_table), "judged": by_second,
                   "closed": closed_by_second,
                   "closed_by_line": [{"google": google, "closed": count}
                                      for google, count in closed_by_second_line.most_common(SHOPS_LISTED)]},
    }
    if not switches.on:
        note["why"] = "the switch is off: what the list would close is counted, nothing is closed"
    _LAST_NOTE = note
    if not switches.on or not (closed_count or below_count):
        return None
    return keep


def settle_or_keep(products: Sequence[ProviderProduct]) -> list[bool] | None:
    """`settle`, but a failure keeps every product and is only noted (its kind, never its text,
    which could quote a row): the list never stops the night's preparation."""
    global _LAST_NOTE
    try:
        return settle(products)
    except Exception as error:
        _LAST_NOTE = {"applied": False, "error": f"the list failed ({type(error).__name__}): every product kept"}
        return None


def last_note() -> dict[str, Any] | None:
    """The note of the last `settle`: what each line of the list holds, and what it closes."""
    return dict(_LAST_NOTE) if _LAST_NOTE is not None else None


def site_words(path: Path | None = None) -> str:
    """What a visitor is told PicWise covers, under "No products found", with the list's
    switch on ("" with it off): the `site` words of the open lines, a line's left out when a
    line above it already says it, in the list's order."""
    switches = read_switches(path)
    if switches is None or not switches.on:
        return ""
    said: list[Line] = []
    for line in switches.lines:
        if not line.site or not switches.line_open(line):
            continue
        if any(line.levels[:len(other.levels)] == other.levels for other in said):
            continue
        said.append(line)
    words = [line.site for line in said]
    if not words:
        return ""
    listed = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]
    return f"PicWise covers {listed}."


def reset_for_tests() -> None:
    global _LAST_NOTE
    with _LOCK:
        _READ.clear()
        _CLOSED[0], _CLOSED[1], _CLOSED[2] = None, None, frozenset()
    _LAST_NOTE = None
