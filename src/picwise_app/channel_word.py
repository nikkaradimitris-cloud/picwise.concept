"""The word of our own link a visitor came by, passed on to Awin with a shop's button: behind its switch.

The general manager's order (`docs/PICWISE_DAILY_WORK.md`, step 3, its second half; the owner's word
of 24/11: «πόσοι ... όχι ποιος»). A post's link carries the word of its channel (`?s=pin`, `?s=ig`),
and the visits' count reads it (`deployment/server/count_searches.py`: the arrivals, and the shops'
buttons pressed on the page such a link led to). So that a commission says which channel brought it,
the button of a shop pressed on that page passes the same word on to Awin, in the click reference
Awin keeps with each click and gives back with its commission (`clickref`, Awin's "click reference":
lower case, at most 50 characters, before a link's destination). The word is a channel's ("pin"),
never anything of the visitor.

How the button knows it: the browser names the page it leaves (the site's `Referrer-Policy`,
strict-origin-when-cross-origin, keeps the whole address between PicWise's own pages). Only a page of
PicWise's own, by the host the request was asked of, and only a word of `CHANNELS` count; any other
page or word passes nothing on, and the shop's address is the one its feed gives, as before. Nothing
is kept: no cookie, nothing written; the word is read from the request alone and only for the address
it answers with. A press after the visitor moved on to another page carries no word, by design.

The privacy page already names the referrer among the server's technical logs, and Awin's processing
once one follows a link to a shop; what Awin is given more is a channel's word. The address stays
Awin's own (`Do not mask destination intent`, `docs/CTA_AND_REDIRECT_SPEC.md`), and the order and the
Recommended never read the word.

Off (`data/channel_word_switch.json`): every button answers with the shop's address as before. Not
frozen with the catalogue (`picwise_providers.prepared_catalogue._FROZEN_FILES`): turning it prepares
nothing again. On only on the owner's «ανέβασε».
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

SWITCH_FILE = Path(__file__).resolve().parents[2] / "data" / "channel_word_switch.json"
# The channels' words: the visits' count's own (`count_searches.CHANNELS`; a test holds the two the same).
CHANNELS = ("ig", "pin", "tt", "fb", "yt", "x", "email")
# Awin's own addresses of a click: a product's (`pclick.php`) and a link's (`cread.php`).
AWIN_HOSTS = ("awin1.com",)
CLICK_REFERENCE = "clickref"
# A link's destination (`cread.php`'s `ued`): Awin asks for the click references before it.
DESTINATION = "ued"


def channel_word_on(path: Path | None = None) -> bool:
    """The switch: true when a button passes the page's word on to Awin; off when the file cannot be
    read."""
    try:
        return json.loads((path or SWITCH_FILE).read_text(encoding="utf-8")).get("on") is True
    except (OSError, ValueError, AttributeError):
        return False


def word_of_page(referrer: object, own_host: object) -> str:
    """The word of our link on the page a button was pressed on: its `s`, when that page is PicWise's own
    (the host the request was asked of) and the word one of `CHANNELS`; "" for any other."""
    text = str(referrer or "").strip()
    own = str(own_host or "").strip().lower().split(":")[0]
    if not text or not own:
        return ""
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").lower()
    except ValueError:
        return ""
    if host != own:
        return ""
    word = (parse_qs(parts.query).get("s") or [""])[0].strip().lower()
    return word if word in CHANNELS else ""


def with_click_reference(address: str, word: str) -> str:
    """Awin's address of the click with `word` as its click reference, before a link's destination; the
    address as it is when it is no Awin click's, carries a click reference already, or `word` is no word
    of ours."""
    if word not in CHANNELS:
        return address
    try:
        parts = urlsplit(address)
        host = (parts.hostname or "").lower()
    except ValueError:
        return address
    if not any(host == name or host.endswith("." + name) for name in AWIN_HOSTS):
        return address
    pairs = parts.query.split("&") if parts.query else []
    names = [pair.split("=", 1)[0].strip().lower() for pair in pairs]
    if CLICK_REFERENCE in names:
        return address
    at = names.index(DESTINATION) if DESTINATION in names else len(pairs)
    pairs.insert(at, f"{CLICK_REFERENCE}={word}")
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "&".join(pairs), parts.fragment))


def passed_on(address: str, referrer: object, own_host: object, *, on: bool | None = None) -> str:
    """The address a shop's button answers with: Awin's, with the page's word as its click reference,
    while the switch is on (see above); the shop's address as it is while it is off."""
    if not (channel_word_on() if on is None else on):
        return address
    return with_click_reference(address, word_of_page(referrer, own_host))
