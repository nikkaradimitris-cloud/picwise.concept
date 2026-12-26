"""A narrower kind with no product shows none, not its broader kind: behind its switch.

The general manager's order (`docs/PICWISE_DAILY_WORK.md`, step 2; question (8) of
2026-12-25, answered by the role: built behind a switch, its numbers first, then the
owner's «ανέβασε»). Until now a search for a narrower kind of which the catalogue holds no
product ("robot vacuum") is answered with its broader kind, and the page says which word of
the name it could not match ("PicWise could not match: robot"; `search_selection`, the
owner's 2026-10-16). The quality meter calls every such card wrong ("play tent", "safety
shoes", "work gloves", "work trousers", "robot vacuum", "sandals": about 77 of the 269 wrong
cards of the week to 16/12), and since 25/12 the home page draws none of those kinds
(`home_store_facts.answers_its_kind`). The price-first plan's first rule says the same:
"the kind asked for, and only that ... fewer and right beats more and wrong" (owner,
2026-10-15 and 2026-10-16); the fallback had stopped it short of none.

With the switch on, such a search shows no product, as a kind with none does: "No products
found", and its broader kind, when it has products tonight, is the first of the two searches
the page offers to try ("vacuum cleaner"). A narrower kind with one product shows that one,
as before; one of a broader kind the categories' list closes is answered as before.

A kind stays answered by its broader one when the shops' rows do not say which narrower kind
a product is, so that "none" would be false: each such kind is in the switch's file with why
(`keep_broader`). The tyres' seasons were such until they stopped being kinds (2026-12-26): a
season is a word of a tyres' search, known by the makers' names of their lines
(`search_selection._LINES_OF_A_KIND`).

Read when a search answers, never by the night's preparation (`answer_only`), and the file is
not frozen with the catalogue (`prepared_catalogue._FROZEN_FILES`): turning it deploys in
minutes, nothing prepared again.
"""
from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path

from .answer_only import answer_only

SWITCH_FILE = Path(__file__).resolve().parents[2] / "data" / "narrower_none_switch.json"
# For a measure on a copy of the catalogue (`deployment/server/look_price_drops.py`,
# `--narrower`), never set on the server: "on" or "off" in place of the file's `on`.
SWITCH_ENV = "PICWISE_NARROWER_NONE"


@dataclass(frozen=True)
class Switch:
    on: bool = False
    # The narrower kinds still answered by their broader kind, by id.
    keep_broader: frozenset[str] = frozenset()


_LOCK = threading.Lock()
_READ: dict[str, Switch] = {}


def read_switch(path: Path | None = None) -> Switch:
    """The switch as its file says it; off when the file cannot be read."""
    try:
        data = json.loads((path or SWITCH_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Switch()
    if not isinstance(data, dict):
        return Switch()
    keep = data.get("keep_broader") or {}
    return Switch(on=data.get("on") is True, keep_broader=frozenset(str(kind) for kind in keep))


def forget() -> None:
    """Read the file again at the next search (the tests)."""
    with _LOCK:
        _READ.clear()


@answer_only
def current_switch() -> Switch:
    """The switch, its file read once a process; the environment's word (`SWITCH_ENV`), when
    given, in place of its `on`."""
    with _LOCK:
        found = _READ.get("switch")
        if found is None:
            found = _READ["switch"] = read_switch()
    word = str(os.environ.get(SWITCH_ENV) or "").strip().lower()
    if word in {"on", "off"}:
        return Switch(on=word == "on", keep_broader=found.keep_broader)
    return found


@answer_only
def shows_none(concept_id: str, *, switch: Switch | None = None) -> bool:
    """Whether a search for this narrower kind, of which the catalogue holds no product, shows
    none rather than its broader kind's products."""
    switch = switch if switch is not None else current_switch()
    return bool(switch.on and concept_id and str(concept_id) not in switch.keep_broader)
