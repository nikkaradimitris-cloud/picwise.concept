"""How many searches visitors made, and how many found no product: counted on the server,
printed as numbers only (owner, 2026-11-16, the daily work's Sunday summary: «αναζητήσεις
επισκεπτών (συχνές και χωρίς αποτέλεσμα)»).

`.github/workflows/server-health.yml` sends this file to the server every morning and runs
it there (`python3 - < count_searches.py`), so this commit's code runs, not the release's.
It reads the day files `picwise_app.search_log` keeps (`/srv/picwise/shared/searches`,
`<UTC day>.jsonl`, one `{"q": "the words"}` a line). The workflow's log is public, like the
repository: no search's words are printed, nor anything made from them; a search is only
counted.

- Every day: yesterday's searches (the last whole UTC day), the searches of the last
  `DAYS` whole days, how many different ones (the same words whatever their capitals and
  spaces), and how many times the most searched one was searched.
- With `--check` (the workflow: on Sundays, or by hand): every different search of those
  days is asked of the site on the server itself (`SITE`, where `picwise-web` listens, never
  the internet) and counted when its page shows no product card. Such a request is no
  visitor's search: the site keeps only what a page's own script reports
  (`picwise_app.search_log`) and asks the AI only when a page's script asks for its answer
  (`picwise_ai.store`), so it is not kept and costs nothing. At most `MAX_CHECKED`
  searches, the most searched first, within `MAX_CHECK_SECONDS`; the rest are counted as
  not checked.

- With `--visits` (the general manager's order of 2026-12-25, step 3: «πόσοι ... όχι ποιος»,
  the owner's word of 24/11): the visits of the last whole day and of the last `DAYS`, read
  from the site's own access log (gunicorn's, kept by systemd's journal for `picwise-web`:
  the pages requested and where from, which the privacy page names among the technical
  logs), counted by where they came from: our own links' word (`?s=ig`, `?s=pin`, ...),
  else the site the visitor came from (Instagram, Pinterest, Google ...), else none; with the
  shops' buttons pressed (`/out/feed`), each one pressed on the page one of our links led to
  counted under that link's word too (`page_word`, the second half of step 3, 2026-12-28: what a
  post brought is told by its presses as well as its arrivals, the plan's measure of whether to
  go on with the posts). Robots, tools and PicWise's own looks are left out
  by what they say they are; one that says it is a browser is known only by reading a hundred
  pages of a day without their files (`_tools`), so the pages asked
  by browsers are still more than the people who read them (on 26/12: 188 searches in 7 days,
  where the pages' own script, which only a browser runs, reported 5). The arrivals from
  our links and from Instagram or Pinterest are the posts' measure. Numbers only, and only
  the words of `CHANNELS` and `SITES`: nothing of a visitor is kept or printed, nothing new
  is written anywhere.
  With them, of the pages given to Google since 26/12 (`/uk/`): how many different ones the
  readers of Google and Bing have read, today so far too, how many of their askings were refused
  or failed, and how many people came to those pages and from where. A reader is known by the
  name it gives, which anyone can give; it is a machine, so no one is counted by name.

The standard library only: the server's own python3 runs it, outside the site's packages.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

SEARCHES_DIR = Path("/srv/picwise/shared/searches")
SITE = "http://127.0.0.1:8016"
# The site's name and the ones it had before (`data/site_address.json` of the release in use): this file is read from the standard input, so
# it has no folder of its own to look in.
ADDRESS_FILE = Path("/srv/picwise/current/data/site_address.json")


def site_hosts(path: Path = ADDRESS_FILE) -> tuple[str, ...]:
    """The site's names, today's first."""
    try:
        told = json.loads(path.read_text(encoding="utf-8"))
        return tuple(dict.fromkeys(str(name).strip().lower() for name in (told["host"], *(told.get("earlier") or []))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ("picwise.subby.cloud",)


OWN_HOSTS = site_hosts()
SITE_HOST = OWN_HOSTS[0]
DAYS = 7
MAX_CHECKED = 200
MAX_CHECK_SECONDS = 180.0
REQUEST_SECONDS = 15.0
# Each product card of a search's page opens with this (`picwise_surface.reference`).
CARD_MARK = '<article class="pw-card'

# A search's words -> the page the site shows for it, or None when it did not answer.
Fetch = Callable[[str], "str | None"]


def read_day(folder: Path, day: date) -> list[str]:
    """The searches kept on one day; a line that is not one is left out."""
    try:
        text = (folder / f"{day.isoformat()}.jsonl").read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return []
    searches = []
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        words = " ".join(str(record.get("q") or "").split()) if isinstance(record, dict) else ""
        if words:
            searches.append(words)
    return searches


def same_search(words: str) -> str:
    """What makes two searches the same one: their words, whatever capitals and spaces."""
    return " ".join(words.split()).casefold()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The check stays on the server: a page that sends elsewhere is not followed."""

    def redirect_request(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return None


def fetch_page(words: str) -> str | None:
    """The site's page for a search, asked on the server itself."""
    request = urllib.request.Request(
        f"{SITE}/search?{urllib.parse.urlencode({'q': words})}",
        headers={"Host": SITE_HOST, "User-Agent": "picwise-server-health"},
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=REQUEST_SECONDS) as response:
            if response.status != 200:
                return None
            return response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError, ValueError):
        return None


def found_nothing(page: str) -> bool:
    return CARD_MARK not in page


def check(
    searches: Counter,
    first_words: dict[str, str],
    fetch: Fetch,
    *,
    max_checked: int = MAX_CHECKED,
    max_seconds: float = MAX_CHECK_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[int, int, int]:
    """The different searches that found no product, the searches they were, and how many
    different ones were not checked."""
    started = clock()
    nothing = nothing_times = unchecked = 0
    for checked, (key, times) in enumerate(searches.most_common()):
        if checked >= max_checked or clock() - started > max_seconds:
            unchecked += 1
            continue
        page = fetch(first_words[key])
        if page is None:
            unchecked += 1
        elif found_nothing(page):
            nothing += 1
            nothing_times += times
    return nothing, nothing_times, unchecked


def _days(today: date, count: int) -> list[date]:
    return [today - timedelta(days=back) for back in range(count, 0, -1)]


def _count(days_searches: Iterable[list[str]]) -> tuple[int, Counter, dict[str, str]]:
    total = 0
    counted: Counter = Counter()
    first_words: dict[str, str] = {}
    for searches in days_searches:
        for words in searches:
            total += 1
            key = same_search(words)
            counted[key] += 1
            first_words.setdefault(key, words)
    return total, counted, first_words


def summary(folder: Path, today: date, *, do_check: bool, fetch: Fetch = fetch_page, days: int = DAYS) -> list[str]:
    """The lines to print: numbers only."""
    if not folder.is_dir():
        return ["searches by visitors: none kept (the server has no folder for them)"]
    span = _days(today, days)
    try:
        by_day = [read_day(folder, day) for day in span]
    except OSError as error:
        return [f"searches by visitors: not read ({type(error).__name__})"]
    total, counted, first_words = _count(by_day)
    most = counted.most_common(1)[0][1] if counted else 0
    lines = [
        f"searches by visitors: {len(by_day[-1])} yesterday ({span[-1].isoformat()}); "
        f"{total} in the {days} days {span[0].isoformat()} to {span[-1].isoformat()}, "
        f"{len(counted)} different, the most searched one {most} times"
    ]
    if do_check:
        if not counted:
            lines.append("searches that found no product: none to check")
        else:
            nothing, nothing_times, unchecked = check(counted, first_words, fetch)
            lines.append(
                f"searches that found no product, asked again on the server: {nothing} of the "
                f"{len(counted)} different ({nothing_times} of the {total} searches); not checked: {unchecked}"
            )
    return lines


# Our own links' word (`?s=`), each a channel of the posts: printed by name. Any other word is
# counted as "another word", never printed (anyone can type one into an address).
CHANNELS = ("ig", "pin", "tt", "fb", "yt", "x", "email")
# Where a visitor came from, by the referring site's name: printed by these names alone.
SITES = (
    ("instagram", ("instagram.com",)),
    ("pinterest", ("pinterest.",)),
    ("tiktok", ("tiktok.com",)),
    ("facebook", ("facebook.com", "fb.com", "fb.me")),
    ("google", ("google.",)),
    ("bing", ("bing.com",)),
    ("duckduckgo", ("duckduckgo.com",)),
    ("yahoo", ("yahoo.",)),
    ("chatgpt", ("chatgpt.com", "openai.com")),
)
# What robots, tools and PicWise's own looks say they are; a person's browser says none of these ("Cubot"
# is a maker of phones).
NOT_A_PERSON = re.compile(
    r"picwise|(?<!cu)bot\b|crawl|spider|slurp|curl|wget|python|httpx|go-http|java/|okhttp|headless|"
    r"lighthouse|monitor|uptime|preview|facebookexternalhit|scanner|libwww|axios|node-fetch|ahrefs|"
    r"semrush|bytespider|gptbot|claude|anthropic|perplexity|^-?$",
    re.IGNORECASE,
)
# The readers of search engines, by the name they give, and the pages given to them.
READERS = (("google", re.compile(r"googlebot|google-inspectiontool", re.IGNORECASE)), ("bing", re.compile(r"bingbot", re.IGNORECASE)))
GIVEN = "/uk/"
# Who asks for the site's lists beside them: the hub that is told when the feed changes, and the readers of feeds it tells (WebSub).
LIST_READERS = (*READERS, ("the feed's hub", re.compile(r"pubsubhubbub", re.IGNORECASE)), ("a feeds' reader", re.compile(r"feedfetcher|feedburner|feedly", re.IGNORECASE)))
A_LIST = re.compile(r"/(?:robots\.txt|sitemap(?:-\d+)?\.xml|new-pages\.xml)")
# A line of gunicorn's access log: '127.0.0.1 - - [25/Dec/2026:22:58:20 +0000] "GET /search?q=kettle
# HTTP/1.1" 200 51234 "referrer" "browser"'.
ACCESS_LINE = re.compile(
    r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<clock>\d{2}:\d{2})?[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" '
    r'(?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"'
)
# Not pages a person reads: files, the page's own reports, the server's notes, the shops' button.
NOT_A_PAGE = (
    "/assets", "/static", "/searched", "/health", "/prepared.json", "/out/", "/assist", "/api",
    "/cron", "/ai", "/favicon", "/robots.txt", "/sitemap", "/subby-proof", "/.well-known",
)
# Reads the site's access log of the days from `since` to `until` (UTC, `until` left out).
ReadLog = Callable[[date, date], "list[str] | None"]


def read_access_log(since: date, until: date) -> list[str] | None:
    """The site's access log lines of those days, from systemd's journal; None when it cannot
    be read."""
    try:
        done = subprocess.run(
            ["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager",
             "--since", f"{since.isoformat()} 00:00:00 UTC", "--until", f"{until.isoformat()} 00:00:00 UTC"],
            capture_output=True, text=True, timeout=120, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.splitlines()


def read_google_log(since: date, until: date) -> list[str] | None:
    """Of the same log, the lines of Google's reader alone: a few hundred a week, where all of them are half a million."""
    try:
        done = subprocess.run(
            ["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "-g", "googlebot|google-inspectiontool",
             "--since", f"{since.isoformat()} 00:00:00 UTC", "--until", f"{until.isoformat()} 00:00:00 UTC"],
            capture_output=True, text=True, timeout=120, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    # It ends 1 when no line is his.
    return done.stdout.splitlines() if done.returncode in (0, 1) else None


def _is_ours(host: str) -> bool:
    return any(host == name or host.endswith("." + name) for name in OWN_HOSTS)


def where_from(target: str, referrer: str) -> str:
    """A visit's source: our link's word ("our link ig"), else the referring site's name, "the
    site itself" for a page reached from another of PicWise's, "none" without a referrer, else
    "another site"; "another word" for a word of ours not in `CHANNELS`."""
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(target).query)
    word = (query.get("s") or [""])[0].strip().lower()
    if word:
        return f"our link {word}" if word in CHANNELS else "our link, another word"
    host = (urllib.parse.urlsplit(referrer).hostname or "").lower() if referrer not in ("", "-") else ""
    if not host:
        return "none"
    if _is_ours(host):
        return "the site itself"
    for name, marks in SITES:
        if any(mark in host for mark in marks):
            return name
    return "another site"


def page_word(referrer: str) -> str:
    """The word of our own link under which a shop's button was pressed: the `s` of the page the button
    was on, when that page is PicWise's own ("our link pin"); "" for any other page or none. The browser
    names the page it leaves (the site's `Referrer-Policy`, strict-origin-when-cross-origin, keeps the
    whole address between PicWise's own pages), so a press on the page a post led to counts for that
    post's channel, and a press after the visitor moved on to another page counts for none."""
    if referrer in ("", "-"):
        return ""
    parts = urllib.parse.urlsplit(referrer)
    host = (parts.hostname or "").lower()
    if not _is_ours(host):
        return ""
    word = (urllib.parse.parse_qs(parts.query).get("s") or [""])[0].strip().lower()
    if not word:
        return ""
    return f"our link {word}" if word in CHANNELS else "our link, another word"


# So many pages in a day by one browser's name, and next to no file with them (a font, an icon, a picture of ours, which a browser fetches with
# its first page): a tool that calls itself a browser. On 30/12 one read 3,124 pages in an hour and another 138, with 47 presses: 1 file in all.
TOOL_PAGES, TOOL_FILES = 100, 0.02
A_FILE = ("/assets", "/static", "/favicon")


def _tools(lines: Iterable[str]) -> set[tuple[str, str]]:
    """The names of browsers that were tools' on a day: (the day as the log writes it, the name)."""
    pages: Counter = Counter()
    files: Counter = Counter()
    for line in lines:
        found = ACCESS_LINE.search(line)
        if not found or found.group("method") != "GET" or NOT_A_PERSON.search(found.group("agent")):
            continue
        path = urllib.parse.urlsplit(found.group("target")).path or "/"
        name = (found.group("day"), found.group("agent"))
        if path.startswith(A_FILE):
            files[name] += 1
        elif not path.startswith(NOT_A_PAGE):
            pages[name] += 1
    return {name for name, count in pages.items() if count >= TOOL_PAGES and files[name] < TOOL_FILES * count}


def _visit_days(lines: Iterable[str], days: set[date]) -> dict[date, dict[str, Counter]]:
    """Per day: the pages browsers asked and the arrivals by source, the buttons pressed, what
    robots and tools that say so asked, and what tools with a browser's name did."""
    counted: dict[date, dict[str, Counter]] = {
        day: {"pages": Counter(), "from": Counter(), "pressed": Counter(), "not people": Counter(), "tools": Counter()} for day in days
    }
    lines = list(lines)
    tools = _tools(lines)
    for line in lines:
        found = ACCESS_LINE.search(line)
        if not found or found.group("method") != "GET":
            continue
        try:
            day = datetime.strptime(found.group("day"), "%d/%b/%Y").date()
        except ValueError:
            continue
        if day not in counted:
            continue
        held = counted[day]
        if NOT_A_PERSON.search(found.group("agent")):
            held["not people"]["asked"] += 1
            continue
        target, status = found.group("target"), found.group("status")
        path = urllib.parse.urlsplit(target).path or "/"
        if (found.group("day"), found.group("agent")) in tools:
            held["tools"]["pressed" if path.startswith("/out/feed") else "asked"] += 1
            continue
        source = where_from(target, found.group("referrer"))
        if path.startswith("/out/feed"):
            if status in ("200", "302"):
                held["pressed"][page_word(found.group("referrer"))] += 1
            continue
        if status != "200" or path.startswith(NOT_A_PAGE) or "." in path.rsplit("/", 1)[-1]:
            continue
        held["pages"]["all"] += 1
        if path == "/search":
            held["pages"]["searches"] += 1
        if source != "the site itself":
            held["from"][source] += 1
    return counted


def _visits_line(label: str, held: dict[str, Counter]) -> str:
    arrivals = sum(held["from"].values())
    sources = ", ".join(f"{name} {count}" for name, count in sorted(held["from"].items(), key=lambda row: (-row[1], row[0])))
    pressed = sum(held["pressed"].values())
    under = ", ".join(f"{name} {count}" for name, count in sorted(held["pressed"].items(), key=lambda row: (-row[1], row[0]))
                      if name)
    return (f"visits, {label}: {held['pages']['all']} pages asked by browsers ({held['pages']['searches']} of them searches), "
            f"{arrivals} arrivals from outside" + (f" ({sources})" if sources else "")
            + f"; the shops' buttons pressed {pressed}" + (f" (on pages reached by {under})" if under else "")
            + f"; asked by robots and tools that say so {held['not people']['asked']}"
            + (f", by tools with a browser's name {held['tools']['asked']}, with {held['tools']['pressed']} presses" if held["tools"] else ""))


def _what_it_is(path: str) -> str:
    """What a reader asked for that is no page given to it, in a word; the address itself is never printed."""
    if path == "/":
        return "the home page"
    if path.startswith(GIVEN):
        return "given pages moved or gone"
    if path.startswith("/sitemap") or path == "/robots.txt":
        return "the lists for robots"
    if path in ("/search", "/searched"):
        return "searches"
    if path.startswith("/out/"):
        return "the shops' buttons"
    if path.startswith(("/assets", "/static", "/favicon")) or "." in path.rsplit("/", 1)[-1]:
        return "files and pictures"
    return "other pages"


def _new_each_day(by_day: dict[date, set[str]]) -> str:
    """"28/12 40 (31 new)": the different pages of each day, and how many of them no earlier day here had."""
    seen: set[str] = set()
    told = []
    for day in sorted(by_day):
        told.append(f"{day.day}/{day.month} {len(by_day[day])} ({len(by_day[day] - seen)} new)")
        seen |= by_day[day]
    return ", ".join(told)


def lists_asked(lines: Iterable[str], since: date, today: date) -> str:
    """Which of the site's lists each search engine's reader took, how many times and when last (UTC): a page that is in no list it has taken
    is one it may not know of."""
    taken: dict[str, dict[str, list[datetime]]] = {name: {} for name, _mark in LIST_READERS}
    for line in lines:
        found = ACCESS_LINE.search(line)
        path = urllib.parse.urlsplit(found.group("target")).path if found else ""
        if not A_LIST.fullmatch(path) or found.group("status") not in ("200", "304"):
            continue
        reader = next((name for name, mark in LIST_READERS if mark.search(found.group("agent"))), "")
        when = datetime.strptime(f"{found.group('day')} {found.group('clock') or '00:00'}", "%d/%b/%Y %H:%M")
        if reader and since <= when.date() <= today:
            taken[reader].setdefault(path, []).append(when)
    return "; ".join(
        f"{name} " + ", ".join(f"{path} {len(times)} (last {max(times):%-d/%-m %H:%M})" for path, times in sorted(held.items()))
        for name, held in taken.items() if held
    ) or "none"


# The day the first batch of the categories' pages opened, and the tree of the release in use, which says each page's batch.
GIVEN_SINCE = date(2026, 12, 26)
TREE = Path("/srv/picwise/current/data/category_pages.json")


def read_by_batch(lines: Iterable[str], since: date, today: date) -> str:
    """How many pages of each open batch Google has read since the first one opened: the next opens once it has read most of the last."""
    try:
        tree = json.loads(TREE.read_text(encoding="utf-8"))
        batch_of = {f"{GIVEN}{page['slug']}/": int(page["batch"]) for page in tree["pages"]}
        last = int(tree["open"])
    except (OSError, ValueError, KeyError, TypeError):
        return "not told (the pages' tree could not be read)"
    read: dict[int, set[str]] = {}
    for line in lines:
        found = ACCESS_LINE.search(line)
        if not found or found.group("status") not in ("200", "304") or not READERS[0][1].search(found.group("agent")):
            continue
        path = urllib.parse.urlsplit(found.group("target")).path
        if path in batch_of and since <= datetime.strptime(found.group("day"), "%d/%b/%Y").date() <= today:
            read.setdefault(batch_of[path], set()).add(path)
    sizes = Counter(batch for batch in batch_of.values() if batch <= last)
    return ", ".join(f"batch {batch} {len(read.get(batch, ()))} of {sizes[batch]}" for batch in sorted(sizes)) or "no batch open"


def given_pages_summary(lines: list[str], since: date, today: date) -> list[str]:
    """Of the pages given to Google (`GIVEN`), from `since` to this moment: how many different ones the
    search engines' readers have read, and the people who came to them, by source. Numbers only."""
    read: dict[str, set[str]] = {name: set() for name, _mark in READERS}
    read_today: dict[str, set[str]] = {name: set() for name, _mark in READERS}
    asked: dict[str, Counter] = {name: Counter() for name, _mark in READERS}
    # Of Google alone: the different pages it read each day, those never read before in these days, and what else it asked for.
    by_day: dict[date, set[str]] = {}
    beside: Counter = Counter()
    people, came = 0, Counter()
    for line in lines:
        found = ACCESS_LINE.search(line)
        if not found or found.group("method") != "GET":
            continue
        try:
            day = datetime.strptime(found.group("day"), "%d/%b/%Y").date()
        except ValueError:
            continue
        if not since <= day <= today:
            continue
        path, status, agent = urllib.parse.urlsplit(found.group("target")).path or "/", found.group("status"), found.group("agent")
        reader = next((name for name, mark in READERS if mark.search(agent)), "")
        if reader:
            asked[reader]["all"] += 1
            asked[reader]["sitemap"] += path.startswith("/sitemap")
            asked[reader]["failed"] += status[0] in "45"
            if path.startswith(GIVEN) and status in ("200", "304"):
                if reader == "google":
                    by_day.setdefault(day, set()).add(path)
                read[reader].add(path)
                if day == today:
                    read_today[reader].add(path)
            elif reader == "google":
                beside[_what_it_is(path)] += 1
        elif path.startswith(GIVEN) and status == "200" and not NOT_A_PERSON.search(agent):
            people += 1
            source = where_from(found.group("target"), found.group("referrer"))
            if source != "the site itself":
                came[source] += 1
    sources = ", ".join(f"{name} {count}" for name, count in sorted(came.items(), key=lambda row: (-row[1], row[0])))
    told = f"{since.isoformat()} to {today.isoformat()} so far"
    return [
        f"search engines' readers, {told}: "
        + "; ".join(
            f"{name} read {len(read[name])} different pages under {GIVEN} ({len(read_today[name])} of them on the last day), asked "
            f"{asked[name]['all']} addresses in all, the sitemap {asked[name]['sitemap']}, refused or failed {asked[name]['failed']}"
            for name, _mark in READERS
        ),
        f"google, day by day under {GIVEN}: " + (_new_each_day(by_day) or "none") + "; what else it asked: "
        + (", ".join(f"{name} {count}" for name, count in sorted(beside.items(), key=lambda row: (-row[1], row[0]))) or "nothing"),
        f"the site's lists taken, {told}: {lists_asked(lines, since, today)}",
        f"the pages under {GIVEN}, {told}: {people} asked by browsers, {sum(came.values())} arrivals from outside" + (f" ({sources})" if sources else ""),
    ]


def visits_summary(today: date, *, read: ReadLog = read_access_log, read_google: ReadLog = read_google_log, days: int = DAYS) -> list[str]:
    """The lines to print: numbers only, the last whole day and the last `days`; then the pages given to
    Google, today so far too."""
    span = _days(today, days)
    lines = read(span[0], today + timedelta(days=1))
    if lines is None:
        return ["visits: not read (the site's access log could not be read)"]
    counted = _visit_days(lines, set(span))
    total: dict[str, Counter] = {"pages": Counter(), "from": Counter(), "pressed": Counter(), "not people": Counter(), "tools": Counter()}
    for held in counted.values():
        for name, counter in held.items():
            total[name].update(counter)
    first = next((day for day in span if sum(counted[day]["pages"].values()) or counted[day]["not people"]["asked"]), None)
    return [
        _visits_line(f"yesterday ({span[-1].isoformat()})", counted[span[-1]]),
        _visits_line(f"the {days} days {span[0].isoformat()} to {span[-1].isoformat()}", total)
        + (f" (the log holds them from {first.isoformat()})" if first is not None and first != span[0] else ""),
        *given_pages_summary(lines, span[0], today),
        f"google has read since {GIVEN_SINCE.isoformat()}, of each open batch: "
        + (read_by_batch(his, GIVEN_SINCE, today) if (his := read_google(GIVEN_SINCE, today + timedelta(days=1))) is not None else "not told (its lines could not be read)"),
    ]


def main(
    argv: list[str] | None = None,
    *,
    fetch: Fetch = fetch_page,
    now: datetime | None = None,
    read_log: ReadLog = read_access_log,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, default=SEARCHES_DIR)
    parser.add_argument("--check", action="store_true", help="ask the site again which searches find no product")
    parser.add_argument("--visits", action="store_true", help="count the visits by where they came from")
    args = parser.parse_args(argv)
    today = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).date()
    for line in summary(args.dir, today, do_check=args.check, fetch=fetch):
        print(line)
    if args.visits:
        for line in visits_summary(today, read=read_log, read_google=read_google_log if read_log is read_access_log else read_log):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
