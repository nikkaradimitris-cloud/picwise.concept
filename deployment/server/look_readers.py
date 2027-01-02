"""What the search engines' readers ask of the site, and what the visits without a source are: a read-only look (30/12/2026).

Run on the server by `ssh ... sudo python3 - < look_readers.py`: the site's own access log of the last nine days. Numbers, statuses and
the names of our own pages only: never what a visitor typed, never an address of a shop, no address of a person (the log holds none).
"""
import re
import subprocess
import urllib.parse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

LINE = re.compile(
    r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<hour>\d{2})[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<size>\S+) "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"'
)
READERS = (
    ("google", re.compile(r"googlebot|google-inspectiontool", re.I)), ("googleother", re.compile(r"googleother|google-extended|storebot", re.I)),
    ("bing", re.compile(r"bingbot", re.I)), ("duck", re.compile(r"duckduckbot", re.I)), ("apple", re.compile(r"applebot", re.I)),
    ("openai", re.compile(r"gptbot|oai-searchbot|chatgpt-user", re.I)), ("anthropic", re.compile(r"claudebot|claude-searchbot|claude-user", re.I)),
    ("perplexity", re.compile(r"perplexity", re.I)), ("meta", re.compile(r"meta-externalagent|facebookexternalhit", re.I)),
    ("pinterest", re.compile(r"pinterestbot|pinterest/", re.I)), ("yandex", re.compile(r"yandex", re.I)), ("petal", re.compile(r"petalbot", re.I)),
    ("semrush/ahrefs", re.compile(r"semrush|ahrefs|mj12|dotbot", re.I)), ("bytespider", re.compile(r"bytespider", re.I)), ("amazon", re.compile(r"amazonbot", re.I)),
)
NOT_A_PERSON = re.compile(
    r"picwise|(?<!cu)bot\b|crawl|spider|slurp|curl|wget|python|httpx|go-http|java/|okhttp|headless|lighthouse|monitor|uptime|preview|"
    r"facebookexternalhit|scanner|libwww|axios|node-fetch|ahrefs|semrush|bytespider|gptbot|claude|anthropic|perplexity|^-?$", re.I)
NOT_A_PAGE = ("/assets", "/static", "/searched", "/health", "/prepared.json", "/out/", "/assist", "/api", "/cron", "/ai", "/favicon", "/robots.txt",
              "/sitemap", "/subby-proof", "/.well-known")


def place_of(target):
    split = urllib.parse.urlsplit(target)
    path = split.path or "/"
    if path.startswith("/uk/"):
        return "/uk/ page 2 on" if "page=" in split.query else "/uk/ with a query" if split.query else "/uk/"
    if path == "/":
        return "home"
    if path in ("/search", "/results"):
        return "search?" + "+".join(sorted(urllib.parse.parse_qs(split.query))[:4])
    first = "/" + path.strip("/").split("/")[0]
    return first if first in ("/assets", "/out", "/department", "/robots.txt", "/sitemap.xml", "/searched", "/health", "/about", "/privacy", "/terms", "/cookies",
                              "/contact", "/how-we-choose", "/uk-price-check", "/trends", "/affiliate-disclosure", "/favicon.ico", "/prepared.json", "/store") else "another"


today = datetime.now(timezone.utc).date()
since = today - timedelta(days=8)
log = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "--since", f"{since.isoformat()} 00:00:00 UTC"],
                     capture_output=True, text=True, timeout=200, check=False).stdout.splitlines()
asked, different, by_day, uk_last, statuses = Counter(), defaultdict(set), Counter(), {}, Counter()
from_none, none_day, none_agent, landing, sizes = Counter(), Counter(), Counter(), Counter(), defaultdict(list)
not_given, hours, lists = Counter(), Counter(), Counter()
for line in log:
    found = LINE.search(line)
    if not found:
        continue
    agent, target, status, day = found["agent"], found["target"], found["status"], found["day"][:6]
    who = next((name for name, mark in READERS if mark.search(agent)), "")
    if who:
        place = place_of(target)
        asked[(who, place, status)] += 1
        different[(who, place)].add(target)
        if who in ("google", "bing"):
            hours[(who, day, found["hour"], place)] += 1
            if re.fullmatch(r"/[a-z0-9-]+\.(?:xml|txt|csv)", urllib.parse.urlsplit(target).path):
                lists[(who, urllib.parse.urlsplit(target).path, day, found["hour"], status)] += 1
            if status not in ("200", "304") and not place.startswith("search"):
                not_given[(who, day, status, urllib.parse.urlsplit(target).path[:120])] += 1
        by_day[(who, day, "/uk/" if place.startswith("/uk/") else "search" if place.startswith("search") else "the rest")] += 1
        if place == "/uk/" and status == "200":
            uk_last[(who, urllib.parse.urlsplit(target).path[4:].strip("/"))] = found["day"][:6]
        if who == "google" and found["size"].isdigit():
            sizes[place].append(int(found["size"]))
        continue
    if found["method"] != "GET" or NOT_A_PERSON.search(agent) or status != "200":
        continue
    path = urllib.parse.urlsplit(target).path or "/"
    if path.startswith(NOT_A_PAGE) or "." in path.rsplit("/", 1)[-1]:
        continue
    if found["referrer"] in ("", "-"):
        system = "iPhone" if "iPhone" in agent else "Android" if "Android" in agent else "Windows" if "Windows" in agent else "Mac" if "Macintosh" in agent else "Linux" if "Linux" in agent else "other"
        version = re.search(r"(?:Chrome|Version|Firefox)/(\d+)", agent)
        none_day[day] += 1
        none_agent[f"{system} {version.group(0).split('/')[0] if version else '?'} {version.group(1) if version else ''}"] += 1
        landing[place_of(target) if not path.startswith("/uk/") else "/uk/"] += 1
print(f"READERS the log from {since} to {today}: {len(log)} lines")
for (who, place, status), count in sorted(asked.items(), key=lambda row: (row[0][0], -row[1])):
    if count >= 3 or who in ("google", "bing"):
        print(f"READ {who} | {place} | {status} | {count} asked, {len(different[(who, place)])} different")
for (who, day, place), count in sorted(by_day.items(), key=lambda row: (row[0][0], row[0][1][3:], row[0][1], row[0][2])):
    if who in ("google", "bing", "googleother", "openai", "duck"):
        print(f"DAY {who} {day} {place} {count}")
for (who, day, status, path), count in sorted(not_given.items(), key=lambda row: (row[0][0], row[0][1][3:], row[0][1])):
    print(f"NOT GIVEN {who} {day} {status} {path} {count}")
for (who, path, day, hour, status), count in sorted(lists.items(), key=lambda row: (row[0][0], row[0][1], row[0][2][3:], row[0][2], row[0][3])):
    if path != "/robots.txt" or who == "google":
        print(f"LIST {who} {path} {day} {hour} UTC {status} {count}")
last = sorted({(day[3:], day[:2]) for _who, day, _hour, _place in hours})[-2:]
for (who, day, hour, place), count in sorted(hours.items(), key=lambda row: (row[0][0], row[0][1][3:], row[0][1], row[0][2])):
    if (day[3:], day[:2]) in last:
        print(f"HOUR {who} {day} {hour} UTC {place} {count}")
for place, held in sizes.items():
    print(f"SIZE google {place}: {len(held)} answers, {sum(held) // 1024} KB in all, {sum(held) // max(1, len(held)) // 1024} KB each")
for who in ("google", "googleother", "bing", "openai"):
    mine = sorted((slug, day) for (name, slug), day in uk_last.items() if name == who)
    print(f"PAGES {who} {len(mine)}: " + " ".join(f"{slug}:{day[:2]}" for slug, day in mine))
print("NONE by day: " + ", ".join(f"{day} {count}" for day, count in sorted(none_day.items(), key=lambda row: (row[0][3:], row[0]))))
print("NONE by browser: " + ", ".join(f"{name} {count}" for name, count in none_agent.most_common(25)))
print("NONE by first page: " + ", ".join(f"{name} {count}" for name, count in landing.most_common(15)))
