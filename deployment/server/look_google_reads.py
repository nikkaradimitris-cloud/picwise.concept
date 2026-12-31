"""What Google's reader asks of the site, by day and by kind of address: a read-only look (31/12/2026), run on the server.

    sudo python3 - [DAYS] < look_google_reads.py

It reads a few dozen pages a day, so what else it asks takes the place of a page meant for it: the site's own searches (which say
`noindex`), files, pictures. Told: how many of each kind a day, and of the searches which form their addresses have and how often the
same one is asked again. The searches Google asks are links of our own pages, no visitor's words. Always exits 0.
"""
from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

LINE = re.compile(r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<clock>\d{2}):\d{2}:\d{2}[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"')


def kind(target: str) -> str:
    parts = urllib.parse.urlsplit(target)
    path = parts.path or "/"
    if path == "/search":
        names = sorted(urllib.parse.parse_qs(parts.query, keep_blank_values=True))
        return "search " + "&".join(names)
    if path.startswith("/uk/"):
        return "/uk/ page 2 on" if "page=" in parts.query else "/uk/ with a word" if parts.query else "/uk/"
    if path.startswith("/assets"):
        return "assets " + path.rsplit(".", 1)[-1]
    if path.startswith("/out/"):
        return "/out/"
    return path if path in ("/", "/robots.txt", "/sitemap.xml", "/new-pages.xml", "/suggest.json", "/searched", "/uk-price-check", "/favicon.ico", "/health") or path.startswith("/sitemap") else "other"


def main(days: int) -> int:
    since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).date()
    done = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "-g", "googlebot|google-inspectiontool|googleother|google-extended|storebot", "--since", f"{since.isoformat()} 00:00:00 UTC"],
                          capture_output=True, text=True, timeout=400, check=False)
    by_day: dict = defaultdict(Counter)
    readers: Counter = Counter()
    searches: Counter = Counter()
    hours: dict = defaultdict(Counter)
    missed: Counter = Counter()
    other: Counter = Counter()
    lists: list = []
    for line in done.stdout.splitlines():
        found = LINE.search(line)
        if not found:
            continue
        agent = found.group("agent").lower()
        who = "googleother" if "googleother" in agent else "inspection" if "inspectiontool" in agent else "storebot" if "storebot" in agent else "googlebot image" if "googlebot-image" in agent else "googlebot"
        readers[who] += 1
        day = datetime.strptime(found.group("day"), "%d/%b/%Y").date().isoformat()
        by_day[(who, day)][kind(found.group("target")) + ("" if found.group("status") in ("200", "304") else " " + found.group("status"))] += 1
        path = urllib.parse.urlsplit(found.group("target")).path
        if found.group("status") not in ("200", "304", "204") and not path.startswith("/search"):
            missed[f"{day[5:]} {who} {path[:70]} {found.group('status')}"] += 1
        if kind(found.group("target")) == "other":
            other[path[:60]] += 1
        if re.search(r"robots|sitemap|new-pages", path):
            lists.append(f"{day[5:]} {found.group('clock')}h {who} {path} {found.group('status')}")
        if who == "googlebot":
            hours[day][found.group("clock")] += 1
            if found.group("target").startswith("/search"):
                searches[urllib.parse.parse_qs(urllib.parse.urlsplit(found.group("target")).query).get("q", [""])[0][:40]] += 1
    print("asked since", since.isoformat(), dict(readers))
    for (who, day), counted in sorted(by_day.items()):
        print(f"  {who} {day}: {sum(counted.values())} | " + ", ".join(f"{name} {count}" for name, count in counted.most_common(14)))
    for day, counted in sorted(hours.items()):
        print(f"  the hours of {day}: " + " ".join(f"{hour}:{count}" for hour, count in sorted(counted.items())))
    print("answered with something else than the page:", "; ".join(f"{name} x{count}" for name, count in sorted(missed.items())))
    print("the other pages:", "; ".join(f"{name} x{count}" for name, count in other.most_common(30)))
    print("the lists, one by one:", "; ".join(lists[-30:]))
    print("the searches it asked:", len(searches), "different of", sum(searches.values()), "|", "; ".join(f"{words} {count}" for words, count in searches.most_common(40)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 6))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
