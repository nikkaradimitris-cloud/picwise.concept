"""What asks for the site's pages and presses the shops' buttons as a browser would: a read-only look (31/12/2026), run on the server.

    sudo python3 - [DAYS] < look_visitors.py

On 30/12 the health run counted 3,396 pages asked by browsers and 47 presses of a shop's button, where the seven days before had six
presses: a tool that calls itself a browser reads the site, and a shop's network takes its presses for a visitor's. The site keeps no
address of anyone; its log has the browser's name, the page and the hour. Told here: by the kind and version a browser gives of itself,
how many pages, presses, arrivals, in which hours, how fast. A name with fewer than 20 pages a day is told with the others. No word
searched, no page's address with a word of a visitor, nothing of a person. Always exits 0.
"""
from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

LINE = re.compile(r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<clock>\d{2}:\d{2}):(?P<sec>\d{2})[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"')
NOT_A_PERSON = re.compile(r"picwise|(?<!cu)bot\b|crawl|spider|slurp|curl|wget|python|httpx|go-http|java/|okhttp|headless|lighthouse|monitor|uptime|preview|facebookexternalhit|scanner|libwww|axios|node-fetch|ahrefs|semrush|bytespider|gptbot|claude|anthropic|perplexity|^-?$", re.I)
NOT_A_PAGE = ("/assets", "/static", "/searched", "/health", "/prepared.json", "/out/", "/assist", "/api", "/cron", "/ai", "/favicon", "/robots.txt", "/sitemap", "/subby-proof", "/.well-known")


def called(agent: str) -> str:
    """A browser by its family, its version's first number and its system: "Chrome 131, Windows"."""
    system = next((name for mark, name in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Macintosh", "Mac"), ("CrOS", "ChromeOS"), ("Linux", "Linux")) if mark in agent), "no system")
    family = next(((name, found.group(1)) for mark, name in ((r"Edg(?:A|iOS)?/(\d+)", "Edge"), (r"OPR/(\d+)", "Opera"), (r"SamsungBrowser/(\d+)", "Samsung"), (r"(?:Firefox|FxiOS)/(\d+)", "Firefox"),
                                                                (r"CriOS/(\d+)", "Chrome"), (r"Chrome/(\d+)", "Chrome"), (r"Version/(\d+)[^ ]* (?:Mobile/\S+ )?Safari", "Safari")) if (found := re.search(mark, agent))), ("another name", ""))
    return f"{family[0]} {family[1]}, {system}".replace(" ,", ",")


def what(path: str) -> str:
    return "home" if path == "/" else "search" if path == "/search" else "category" if path.startswith("/uk/") else "price check" if path == "/uk-price-check" else "other"


def main(days: int) -> int:
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=days - 1)).date()
    done = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "--since", f"{since.isoformat()} 00:00:00 UTC"], capture_output=True, text=True, timeout=400, check=False)
    print("the log of", since.isoformat(), "to now:", done.returncode, len(done.stdout), "letters")
    held: dict = defaultdict(lambda: {"pages": 0, "presses": 0, "outside": 0, "kinds": Counter(), "hours": Counter(), "minutes": Counter(), "paths": set(), "refused": 0, "files": 0, "press from": Counter()})
    for line in done.stdout.splitlines():
        found = LINE.search(line)
        if not found or found.group("method") != "GET" or NOT_A_PERSON.search(found.group("agent")):
            continue
        day = datetime.strptime(found.group("day"), "%d/%b/%Y").date().isoformat()
        one = held[(day, called(found.group("agent")))]
        path = urllib.parse.urlsplit(found.group("target")).path or "/"
        referrer = found.group("referrer")
        ours = "picwise.subby.cloud" in referrer
        if path.startswith("/out/feed"):
            one["presses"] += 1
            one["press from"][(what(urllib.parse.urlsplit(referrer).path or "/") if ours else "no page of ours") + " " + found.group("status")] += 1
            one["hours"][found.group("clock")[:2]] += 1
            continue
        if path.startswith(("/assets", "/static", "/favicon")):
            one["files"] += 1
            continue
        if path.startswith(NOT_A_PAGE) or "." in path.rsplit("/", 1)[-1]:
            continue
        if found.group("status") != "200":
            one["refused"] += 1
            continue
        one["pages"] += 1
        one["outside"] += not ours
        one["kinds"][what(path)] += 1
        one["hours"][found.group("clock")[:2]] += 1
        one["minutes"][found.group("clock")] += 1
        one["paths"].add(found.group("target"))
    for day in sorted({key[0] for key in held}):
        mine = sorted(((name, one) for (when, name), one in held.items() if when == day), key=lambda pair: -pair[1]["pages"] - 50 * pair[1]["presses"])
        print(f"\n== {day}: {sum(one['pages'] for _name, one in mine)} pages, {sum(one['presses'] for _name, one in mine)} presses, {len(mine)} names of browsers")
        few = [one for name, one in mine if one["pages"] < 20 and not one["presses"]]
        for name, one in mine:
            if one["pages"] < 20 and not one["presses"]:
                continue
            busiest = max(one["minutes"].values(), default=0)
            print(f"  {name}: {one['pages']} pages ({len(one['paths'])} different), {one['outside']} with no page of ours before, {one['presses']} presses {dict(one['press from'])}, {one['files']} files, {one['refused']} not answered 200"
                  f" | {dict(one['kinds'].most_common(5))} | hours {' '.join(f'{hour}:{count}' for hour, count in sorted(one['hours'].items()))} | the busiest minute {busiest}")
        print(f"  the others, fewer than 20 pages each and no press: {len(few)} names, {sum(one['pages'] for one in few)} pages")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
