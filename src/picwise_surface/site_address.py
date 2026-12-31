"""The address the site is known by, and the ones it had before: `data/site_address.json`, read by all that says it.

While `earlier` is empty this only names the address. Should the site move (the owner's to decide), the file says the new name in
`host` and the old one in `earlier`, and whoever asks the old one is sent to the same page of the new one, for good: 301, page by
page, kept at least a year, as Google's guide to moving a site with its addresses asks. What stays at the old name is what watches it
and what proves it ours (`_KEPT`). A move is written in one place, so going back is that file as it was.

The standard library only.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

ADDRESS_FILE = Path(__file__).resolve().parents[2] / "data" / "site_address.json"
# The name the site opened with (`PROJECT_RULES.md`, 8): what is said if the file cannot be read.
FIRST_HOST = "picwise.subby.cloud"
_A_NAME = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")
# Answered at an old name too, for a sent-on answer would read there as a fall: whether the site answers, which the watches open by its
# whole address, and the night's note. The site's routes add what proves the old name ours (Google's file, which its move asks for, and Bing's key).
_KEPT = ("/health", "/prepared.json")
# How long a browser may remember being sent on: an hour, not for ever, so that going back finds nobody sent in circles.
MOVED_CACHE_CONTROL = "public, max-age=3600"


@lru_cache(maxsize=8)
def _read(path: str) -> tuple[str, tuple[str, ...]]:
    try:
        told = json.loads(Path(path).read_text(encoding="utf-8"))
        name, before = str(told.get("host") or "").strip().lower(), told.get("earlier") or []
        old = tuple(dict.fromkeys(str(each).strip().lower() for each in before))
    except (OSError, ValueError, AttributeError, TypeError):
        return FIRST_HOST, ()
    if not _A_NAME.fullmatch(name):
        return FIRST_HOST, ()
    return name, tuple(each for each in old if _A_NAME.fullmatch(each) and each != name)


def host() -> str:
    """The name the site is known by."""
    return _read(str(ADDRESS_FILE))[0]


def origin() -> str:
    """The scheme and the name, without a trailing slash."""
    return f"https://{host()}"


def coming_hosts(path: Path | None = None) -> tuple[str, ...]:
    """The names the site is about to have, `coming` in the file: from the release before a move, so that the pages a visitor still has open
    when it happens may send their search there. A browser refuses a form that is sent on to a name its page did not allow."""
    try:
        told = json.loads((path or ADDRESS_FILE).read_text(encoding="utf-8")).get("coming") or []
        names = tuple(dict.fromkeys(str(each).strip().lower() for each in told))
    except (OSError, ValueError, AttributeError, TypeError):
        return ()
    return tuple(name for name in names if _A_NAME.fullmatch(name))


def earlier_hosts() -> tuple[str, ...]:
    """The names the site had before, which send on."""
    return _read(str(ADDRESS_FILE))[1]


def moved_to(environ: Mapping[str, object], *, kept: tuple[str, ...] = ()) -> str:
    """Where an asker of an old name is sent: the same page, with all that was asked of it, at the name the site has now. "" when
    the name asked is no old one, or the address is one that stays (`_KEPT` and `kept`)."""
    asked = str(environ.get("HTTP_HOST") or "").strip().lower().split(":")[0].rstrip(".")
    if not asked or asked not in earlier_hosts():
        return ""
    path = str(environ.get("PATH_INFO") or "/")
    if path in _KEPT or path in kept:
        return ""
    # A path comes decoded, its bytes one for one (PEP 3333); what was asked after "?" comes as it was written.
    where = quote(path.encode("latin-1", "replace"), safe="/~!$&'()*+,;=:@-._")
    query = str(environ.get("QUERY_STRING") or "")
    if re.search(r"[^\x21-\x7e]", query):
        query = quote(query.encode("latin-1", "replace"), safe="%/~!$&'()*+,;=:@-._?")
    return origin() + ("/" + where.lstrip("/")) + (f"?{query}" if query else "")
