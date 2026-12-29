"""The night's lower prices, one public list the visitor's own browser compares its favourites with: behind its switch.

Step 6 of the general manager's order (`docs/PICWISE_DAILY_WORK.md`; `docs/PICWISE_PRICE_DROP_NOTICE_SPEC.md`): a
notice when the price of a favourite falls, first on the visitor's own device. The favourites live in the browser and
are never sent to PicWise (the privacy page: «Nothing in these lists is sent to PicWise, which never sees them»), so
the server gives everyone the same list and the browser finds its own favourites in it.

The list (`PATH`): each product the site shows tonight (new, its photo there) whose price, the shop's own as its card
shows it, stands lower than on some night of the last 30 (`price_history.WINDOW_NIGHTS`) by at least £1 and 1%
(`MIN_CHANGE_PENCE`, `MIN_CHANGE_PERCENT`, the cards' own measure): its id (the card's, which a favourite keeps), its
price now in pence and the nights since it came down to it. Pounds only. An id two shops' products share is left out,
for a favourite of it could not be told apart. Numbers and ids only: no title, no shop, nothing of a visitor; the same
list for everyone, worked out once for each night's catalogue and its notes.

A fall that only brings back a price the shop had before a rise is in the list too: the browser compares with the price
the favourite was saved at, so it tells such a fall only to a visitor who saved the product at the higher price, which
is true for that visitor. Nothing here says "cheapest" or "hurry".

Off (`data/price_drops_switch.json`): the address answers "not found" and no page asks for it. Not frozen with the
catalogue (`picwise_providers.prepared_catalogue._FROZEN_FILES`): turning it prepares nothing again. On only on the
owner's word, with the notice's words and look shown to him first.
"""
from __future__ import annotations

import json
import threading
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from picwise_providers.decision_labels import parse_price_amount
from picwise_providers.normalization import extract_merchant_name
from picwise_providers.price_history import DOWN, MIN_CHANGE_PENCE, MIN_CHANGE_PERCENT, WATCH, PriceNote, notes_for_catalogue

SWITCH_FILE = Path(__file__).resolve().parents[2] / "data" / "price_drops_switch.json"
PATH = "/price-drops.json"
# How long a browser or a cache may keep the list: the catalogue changes once a night.
CACHE_CONTROL = "public, max-age=3600"
FORMAT = "picwise-price-drops"
VERSION = 1


def price_drops_on(path: Path | None = None) -> bool:
    """The switch: true when the list is given and the pages' script compares the favourites with it."""
    try:
        return json.loads((path or SWITCH_FILE).read_text(encoding="utf-8")).get("on") is True
    except (OSError, ValueError, AttributeError):
        return False


def nights_since_lower(note: PriceNote | None, now_pence: int | None) -> int | None:
    """The nights since a product's price came down to `now_pence`, when the card shows that price (the note's newest
    run) and it stands lower than on some night of the note's window by the cards' own measure; else None."""
    if note is None or now_pence is None or note.kind not in (DOWN, WATCH) or len(note.runs) < 2:
        return None
    current = note.runs[-1]
    if current.pence != now_pence or current.end != note.night:
        return None
    highest = max(run.pence for run in note.runs[:-1])
    fall = highest - now_pence
    if fall < MIN_CHANGE_PENCE or fall * 100 < MIN_CHANGE_PERCENT * highest:
        return None
    return (note.night - current.start).days


def _pence(product: Any) -> int | None:
    amount = parse_price_amount(str(getattr(product, "price_text", "") or ""))
    return None if amount is None else int(round(amount * 100))


def work_out(products: Iterable[Any], notes: Any) -> dict[str, list[int]]:
    """Of the products shown tonight, those whose price stands lower (see above): id -> [pence now, nights since]."""
    shown = [product for product in products if str(getattr(product, "provider_product_id", "") or "").strip()]
    times = Counter(str(product.provider_product_id).strip() for product in shown)
    drops: dict[str, list[int]] = {}
    for product in shown:
        product_id = str(product.provider_product_id).strip()
        if times[product_id] > 1 or str(getattr(product, "currency", "") or "GBP").upper() != "GBP":
            continue
        shop = str(extract_merchant_name(getattr(product, "raw", None)) or "").strip()
        now = _pence(product)
        since = nights_since_lower(notes.note(shop, product_id, currency="GBP"), now)
        if since is not None and now is not None:
            drops[product_id] = [now, since]
    return drops


def list_body(drops: dict[str, list[int]], *, night: str, prepared_at: datetime) -> bytes:
    payload = {"format": FORMAT, "version": VERSION, "night": night, "prepared_at": prepared_at.isoformat(),
               "currency": "GBP", "drops": drops}
    return json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("ascii")


# ---- tonight's, kept for the catalogue this process answers from ----
_LOCK = threading.Lock()
_KEPT: dict[str, Any] = {"when": None, "body": None}


def tonights_body() -> bytes | None:
    """Tonight's list as the address gives it; None while the catalogue or its notes are not there."""
    from picwise_providers.product_photos import gone_photos, photo_is_gone
    from picwise_providers.state import _PREPARED_STATE, _is_fresh

    prepared = _PREPARED_STATE.get("prepared")
    if prepared is None or not _is_fresh(prepared):
        return None
    with _LOCK:
        if _KEPT["when"] == prepared.prepared_at and _KEPT["body"] is not None:
            return _KEPT["body"]
        notes = notes_for_catalogue(prepared.prepared_at)
        if notes is None:
            return None
        gone = gone_photos()
        shown = (
            product
            for product, used in zip(prepared.products, prepared.non_new)
            if not used and not photo_is_gone(product, gone)
        )
        body = list_body(work_out(shown, notes), night=notes.night.isoformat(), prepared_at=prepared.prepared_at)
        _KEPT.update(when=prepared.prepared_at, body=body)
        return body


def _reset_for_tests() -> None:
    with _LOCK:
        _KEPT.update(when=None, body=None)
