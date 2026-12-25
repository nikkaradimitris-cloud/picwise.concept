"""The shops that say yes to PicWise at Awin come on the site by themselves.

Owner, 2026-12-25 (14:24 Athens): «ξεκίνα να προωθεί στα καταστήματα που πληρώνουνε μετά αφού
φέρουμε λίγο traffic θα ξανακάνουμε αιτήματα και θα βάλουμε κι άλλους μέσα δεν θα ξαναπώ ότι
πρέπει να γίνει ναι» (`docs/PICWISE_DAILY_WORK.md`, "The general manager's order", step 1). A
feed link of Awin names its feeds one by one (`/fid/1,2,3/`), so a shop that approved the
account came in only with a new link made by hand in his Awin account: on 25/12 eleven approved
shops with a feed were on no page of the site, while 84.5% of its products pay nothing.

1. **The list, each night.** The checks' recording reads Awin's programmes and its feed list
   already (the checks' rules 5.6.3 and 5.6.4). From them `choose_feeds` names the feeds to ask
   for beside the second link's own: of every programme Awin lists as joined, of a shop neither
   link carries, one feed in English for the United Kingdom, the one with the most products. A
   new one only when Awin imported it within `FRESH_DAYS` days, and at most `MOST_NEW` new
   shops a night, the largest first: each new shop's products are asked on its own site by the
   checks and their category of the AI, so three shops of 5,000 products cost a morning under
   $1.50 (a category about $0.00007). One that is in stays while its programme is joined and
   its feed listed, however old (an old feed's products are the checks' rule 5.6.4's). A shop
   the owner left out never comes (`eligibility.LEFT_OUT_SHOPS`). More than `MOST_OUT` of them
   gone in one reading is a reading gone wrong: the list stays as it was.
2. **The download.** `link_with_joined` puts the list's feeds beside those the second link
   names, in the same link: the same columns, the same key, nothing new asked of him. The copy
   keeps the name the link's own copy has (`awin_adapter.materialize_feed_url`), so the night's
   bots read one copy of the second link, not two; and when Awin refuses the longer link, the
   link as he gave it is asked, so these shops can never cost the site the others.

Everything after the download is as for every other shop: the first link's shop before the
second's, the categories' list, the caps, the checks (a new shop's product shows only once it
passed), the order and the Recommended. Commission decides none of it: it decided only which
shops the account is joined to.

Behind one switch (`data/joined_shops_switch.json`, frozen with the code): false, the list is
empty and the log says which shops would come; nothing is asked for beside the links. The list
holds feeds' numbers and stays on the server (`/srv/picwise/shared/checks`); a log and the
night's note say how many and which shops, never a link, a key or a feed's number.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Collection, Iterable, Mapping, Sequence
from urllib.parse import unquote

SWITCH_FILE = Path(__file__).resolve().parents[2] / "data" / "joined_shops_switch.json"
# Where the night's recording keeps the list and the preparation reads it.
LIST_FILE_ENV = "PICWISE_JOINED_FEEDS_FILE"
LIST_NAME = "joined_feeds.json"
# As a feed is called old in the checks' rules (5.6.4) and in the programmes' look.
FRESH_DAYS = 7
MOST_NEW = 3
MOST_OUT = 3
_REGIONS = frozenset({"gb", "uk", "united kingdom", "great britain"})
# The feeds a link names: a word of its path followed by their numbers.
_FEEDS = re.compile(r"(/fid/)([^/?#]*)")


@dataclass(frozen=True)
class JoinedFeed:
    """A feed asked for beside the second link's own, and the shop it is of."""

    feed: str
    advertiser: str
    shop: str
    products: int
    imported: str
    since: str


@dataclass(frozen=True)
class Choice:
    """A night's list, and how it came from the one before."""

    feeds: tuple[JoinedFeed, ...]
    new: tuple[JoinedFeed, ...] = ()
    out: tuple[JoinedFeed, ...] = ()
    # Shops that could come and wait for another night (`MOST_NEW`), and why the others do not.
    waiting: tuple[str, ...] = ()
    left_aside: tuple[tuple[str, str], ...] = ()
    # The reading put out more than `MOST_OUT` at once: the list before stands.
    kept_as_it_was: bool = False


def joined_shops_on(path: Path | None = None) -> bool:
    """The switch: true when the list's feeds are asked for beside the second link's."""
    try:
        return json.loads((path or SWITCH_FILE).read_text(encoding="utf-8")).get("on") is True
    except (OSError, ValueError, AttributeError):
        return False


def _column(row: Mapping[str, Any], name: str) -> str:
    """A column of Awin's feed list by the name Awin gives it, whatever its case or its spaces
    (a row of the list is a feed, not a product: these are no columns of a product's row)."""
    wanted = name.casefold()
    for key, value in row.items():
        if str(key or "").strip().casefold().replace("_", " ") == wanted:
            return " ".join(str(value or "").split())
    return ""


def _number(text: str) -> int:
    digits = re.sub(r"[^0-9]", "", text)
    return int(digits) if digits else 0


def _day(text: str) -> date | None:
    try:
        return date.fromisoformat(str(text or "")[:10])
    except ValueError:
        return None


def feeds_of_link(link: str) -> tuple[str, ...]:
    """The numbers of the feeds a link names (`/fid/1,2,3/`), in their order."""
    match = _FEEDS.search(str(link or ""))
    if match is None:
        return ()
    return tuple(item for item in (part.strip() for part in unquote(match.group(2)).split(",")) if item.isdigit())


def with_feeds(link: str, feeds: Iterable[str]) -> str:
    """The link asking for these feeds too, each once, after its own; the link as it is when it
    names no feeds one by one."""
    own = feeds_of_link(link)
    if not own:
        return link
    added = [feed for feed in dict.fromkeys(str(item) for item in feeds) if feed.isdigit() and feed not in own]
    if not added:
        return link
    return _FEEDS.sub(lambda match: match.group(1) + ",".join((*own, *added)), link, count=1)


def choose_feeds(
    joined: Collection[str],
    feed_rows: Iterable[Mapping[str, Any]],
    links: Sequence[str],
    *,
    in_copies: Collection[str] = (),
    before: Sequence[JoinedFeed] = (),
    today: date,
    left_out: Collection[str] = (),
) -> Choice:
    """The night's list (see above, 1). `joined`, the advertisers whose programme Awin lists as
    joined; `feed_rows`, its feed list; `in_copies`, the advertisers found in the feed's copies
    of the night before, those of the list before among them."""
    known = {item.advertiser: item for item in before}
    by_feed: dict[str, str] = {}
    of_shop: dict[str, list[Mapping[str, Any]]] = {}
    for row in feed_rows:
        advertiser, feed = _column(row, "Advertiser ID"), _column(row, "Feed ID")
        if not advertiser or not feed.isdigit():
            continue
        by_feed[feed] = advertiser
        of_shop.setdefault(advertiser, []).append(row)
    carried = {by_feed[feed] for link in links for feed in feeds_of_link(link) if feed in by_feed}
    carried |= {str(advertiser) for advertiser in in_copies} - set(known)
    folded_out = {" ".join(name.split()).casefold() for name in left_out}

    stay: list[JoinedFeed] = []
    could: list[JoinedFeed] = []
    aside: list[tuple[str, str]] = []
    for advertiser in sorted({str(item) for item in joined}, key=lambda item: (len(item), item)):
        rows = of_shop.get(advertiser) or []
        if not rows or advertiser in carried:
            continue
        name = _column(rows[0], "Advertiser Name")
        if name.casefold() in folded_out:
            aside.append((name, "left out by the owner"))
            continue
        ours = [row for row in rows if _column(row, "Language").casefold().startswith("en")
                and _column(row, "Primary Region").casefold() in _REGIONS]
        ours.sort(key=lambda row: (-_number(_column(row, "No of products")), _column(row, "Feed ID")))
        was = known.get(advertiser)
        if was is not None:
            row = next((row for row in ours if _column(row, "Feed ID") == was.feed), ours[0] if ours else None)
            if row is not None:
                stay.append(_feed_of(row, name, since=was.since))
            continue
        fresh = [row for row in ours if (_day(_column(row, "Last Imported")) or date.min)
                 >= today - timedelta(days=FRESH_DAYS) and _number(_column(row, "No of products")) > 0]
        if fresh:
            could.append(_feed_of(fresh[0], name, since=today.isoformat()))
        else:
            aside.append((name, "no feed in English for the UK" if not ours else
                          f"its feed not imported in the last {FRESH_DAYS} days, or empty"))
    out = tuple(item for item in before if item.advertiser not in {feed.advertiser for feed in stay})
    # A shop of the list that a link of his names now has not gone: it comes by the link.
    gone = tuple(item for item in out if item.advertiser not in carried)
    if len(gone) > MOST_OUT:
        return Choice(feeds=tuple(before), kept_as_it_was=True, left_aside=tuple(aside))
    could.sort(key=lambda feed: (-feed.products, feed.advertiser))
    return Choice(feeds=tuple(stay) + tuple(could[:MOST_NEW]), new=tuple(could[:MOST_NEW]), out=out,
                  waiting=tuple(feed.shop for feed in could[MOST_NEW:]), left_aside=tuple(aside))


def only_told(choice: Choice) -> Choice:
    """The choice with the switch off: nothing on the list, every shop that could come waiting, so
    that the night it is turned on brings the first few and not every shop at once."""
    return Choice(feeds=(), waiting=tuple(feed.shop for feed in choice.feeds) + choice.waiting,
                  left_aside=choice.left_aside)


def _feed_of(row: Mapping[str, Any], shop: str, *, since: str) -> JoinedFeed:
    return JoinedFeed(feed=_column(row, "Feed ID"), advertiser=_column(row, "Advertiser ID"), shop=shop,
                      products=_number(_column(row, "No of products")),
                      imported=_column(row, "Last Imported")[:10], since=since)


def read_list(path: str | os.PathLike[str] | None) -> tuple[JoinedFeed, ...]:
    """The list as the last recording wrote it; none when there is no file, or not one."""
    if not path:
        return ()
    try:
        words = json.loads(Path(path).read_text(encoding="utf-8"))
        return tuple(JoinedFeed(feed=str(item["feed"]), advertiser=str(item["advertiser"]), shop=str(item["shop"]),
                                products=int(item.get("products") or 0), imported=str(item.get("imported") or ""),
                                since=str(item.get("since") or ""))
                     for item in words["feeds"] if str(item["feed"]).isdigit())
    except (OSError, ValueError, KeyError, TypeError):
        return ()


def write_list(path: str | os.PathLike[str], choice: Choice, *, now: datetime | None = None) -> None:
    """The night's list, written whole and then put in place."""
    target = Path(path)
    partial = target.with_name(f"{target.name}.part{os.getpid()}")
    words = {"written_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
             "feeds": [asdict(feed) for feed in choice.feeds], "waiting": list(choice.waiting)}
    try:
        partial.write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)


def say_choice(choice: Choice, *, on: bool) -> str:
    """The night's list in one line of the log: how many, which shops; never a feed's number."""
    def named(feeds: Iterable[JoinedFeed]) -> str:
        return ", ".join(f"{feed.shop} ({feed.products:,} products)" for feed in feeds)

    line = f"the joined shops in neither link: {len(choice.feeds)} asked for beside the second link"
    if choice.kept_as_it_was:
        return line + f"; more than {MOST_OUT} gone in one reading of Awin: the list stays as it was"
    if choice.new:
        line += "; new " + named(choice.new)
    if choice.out:
        line += "; out " + ", ".join(feed.shop for feed in choice.out)
    if choice.waiting:
        line += (f"; waiting for another night ({MOST_NEW} new a night) " if on else "; the switch is off, these would come: "
                 ) + ", ".join(choice.waiting)
    if choice.left_aside:
        line += "; left aside " + ", ".join(f"{name} ({why})" for name, why in choice.left_aside)
    return line


def note_of(choice: Choice, *, on: bool) -> dict[str, Any]:
    """What the night's note keeps of the list, for the health look: counts and shops' names."""
    return {"on": on, "listed": len(choice.feeds), "new": [feed.shop for feed in choice.new],
            "out": [feed.shop for feed in choice.out], "waiting": len(choice.waiting),
            "kept_as_it_was": choice.kept_as_it_was}


def link_with_joined(link: str) -> str:
    """The second link with the list's feeds beside its own, when the switch is on and the
    preparation is told where the list is (`LIST_FILE_ENV`); else the link as it is."""
    path = str(os.environ.get(LIST_FILE_ENV) or "").strip()
    if not path or not joined_shops_on():
        return link
    return with_feeds(link, (feed.feed for feed in read_list(path)))
