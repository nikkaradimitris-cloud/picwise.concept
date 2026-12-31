"""Which readers ask the site's pages besides Google, by day: a read-only look (31/12/2026), run on the server.

    sudo python3 - [DAYS] < look_other_readers.py

Bing is told of the pages by IndexNow, and the assistants that answer with pages (ChatGPT's search, Perplexity, Apple's) bring readers of
their own: do they come, what do they ask, and how is it answered? By the names the readers give themselves; numbers only, nothing of a
visitor. Always exits 0.
"""
from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

LINE = re.compile(r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<clock>\d{2}):\d{2}:\d{2}[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"')
NAMES = ("bingbot", "bingpreview", "msnbot", "adidxbot", "duckduckbot", "duckassistbot", "yandex", "applebot", "oai-searchbot", "chatgpt-user", "gptbot",
         "perplexitybot", "perplexity-user", "claudebot", "claude-user", "claude-searchbot", "anthropic", "amazonbot", "bytespider", "petalbot", "ahrefsbot", "semrushbot",
         "mj12bot", "dotbot", "ccbot", "meta-externalagent", "facebookexternalhit", "facebot", "pinterest", "twitterbot", "linkedinbot", "slurp", "qwant", "seznambot",
         "mojeekbot", "baiduspider", "sogou", "dataforseo", "serpstat", "awin", "metricool", "googlebot")


def kind(target: str) -> str:
    parts = urllib.parse.urlsplit(target)
    path = parts.path or "/"
    if path == "/search":
        return "/search"
    if path.startswith("/uk/"):
        return "/uk/"
    if path.startswith("/assets"):
        return "assets"
    if path.startswith("/out/"):
        return "/out/"
    return path if path in ("/", "/robots.txt", "/sitemap.xml", "/new-pages.xml", "/uk-price-check", "/favicon.ico", "/llms.txt") or path.startswith("/sitemap") else "other"


def main(days: int) -> int:
    since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).date()
    done = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "-g", "bot|spider|crawl|preview|externalhit|slurp|chatgpt|perplexity|claude|anthropic|pinterest|metricool|awin|agent",
                           "--since", f"{since.isoformat()} 00:00:00 UTC"], capture_output=True, text=True, timeout=500, check=False)
    by_name: dict = defaultdict(Counter)
    days_of: dict = defaultdict(Counter)
    pages: dict = defaultdict(set)
    states: dict = defaultdict(Counter)
    unknown: Counter = Counter()
    keyfile: Counter = Counter()
    for line in done.stdout.splitlines():
        found = LINE.search(line)
        if not found:
            continue
        agent = found.group("agent").lower()
        name = next((known for known in NAMES if known in agent), None)
        if name is None:
            if re.search(r"bot|spider|crawl|preview", agent):
                unknown[re.sub(r"[\d.]+", "", agent)[:70]] += 1
            continue
        day = datetime.strptime(found.group("day"), "%d/%b/%Y").date().isoformat()[5:]
        by_name[name][kind(found.group("target"))] += 1
        days_of[name][day] += 1
        states[name][found.group("status")] += 1
        if found.group("target").startswith("/uk/") and found.group("status") in ("200", "304"):
            pages[name].add(urllib.parse.urlsplit(found.group("target")).path)
        if name in ("bingbot", "yandex", "seznambot") and re.search(r"/[0-9a-f]{8,}\.txt", found.group("target")):
            keyfile[f"{day} {name} {found.group('status')}"] += 1
    for name, counted in sorted(by_name.items(), key=lambda pair: -sum(pair[1].values())):
        print(f"R| {name}: {sum(counted.values())} | pages of /uk/ {len(pages[name])} | " + ", ".join(f"{what} {count}" for what, count in counted.most_common(9))
              + " | by day " + " ".join(f"{day}:{count}" for day, count in sorted(days_of[name].items())) + " | " + " ".join(f"{state}:{count}" for state, count in states[name].most_common(5)))
    print("R| the key's file asked by:", dict(keyfile))
    print("R| other readers:", "; ".join(f"{agent} x{count}" for agent, count in unknown.most_common(25)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 14))
    except Exception as error:  # noqa: BLE001 - a look never fails the run
        print("R| could not:", type(error).__name__, error)
        sys.exit(0)
