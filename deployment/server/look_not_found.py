"""Which addresses are asked of the site that it does not have: a read-only look (31/12/2026), run on the server.

    sudo python3 - [DAYS] < look_not_found.py

Assistants and people guess an address ("/shops", "/faq") and get a page not found. Told: the paths that answered 404, how often, and by
whom (a named reader, a tool, a browser), without what follows "?", and of the shape-only guesses of attackers (".php", ".env") the
number alone. No visitor's words. Always exits 0.
"""
from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

LINE = re.compile(r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):\d{2}:\d{2}:\d{2}[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"')
ATTACK = re.compile(r"\.(?:php\d?|env|git|asp|aspx|jsp|cgi|sql|bak|zip|yml|yaml|ini|log|old|sh|py|xml\.gz)\b|wp-|wordpress|/\.|admin|phpmyadmin|cgi-bin|actuator|/vendor|/config|graphql|swagger|/api/|xmlrpc|/login|/console|/server-status|/debug", re.IGNORECASE)
NAMED = re.compile(r"(chatgpt-user|gptbot|oai-searchbot|claude-user|claudebot|perplexity\w*|googlebot|bingbot|yandex\w*|applebot|pinterest\w*|meta-external\w*|facebookexternalhit|picwise look|picwise\W?\w*)", re.IGNORECASE)


def main(days: int) -> int:
    since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).date()
    done = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "-g", '" 404 ', "--since", f"{since.isoformat()} 00:00:00 UTC"],
                          capture_output=True, text=True, timeout=500, check=False)
    paths: Counter = Counter()
    who: dict = defaultdict(Counter)
    attacks = 0
    for line in done.stdout.splitlines():
        found = LINE.search(line)
        if not found or found.group("status") != "404":
            continue
        path = urllib.parse.unquote(urllib.parse.urlsplit(found.group("target")).path)[:80]
        if ATTACK.search(path):
            attacks += 1
            continue
        agent = found.group("agent")
        named = NAMED.search(agent)
        name = named.group(1).lower() if named else "a tool" if re.search(r"bot|crawl|spider|python|curl|go-http|java/", agent, re.IGNORECASE) else "a browser's name" if "Mozilla" in agent else "no name"
        paths[path] += 1
        who[path][name] += 1
    print("R| since", since.isoformat(), "| other addresses not found:", sum(paths.values()), "of", len(paths), "paths | guesses of attackers:", attacks)
    read = [(path, count) for path, count in paths.most_common() if any(not name.startswith(("a ", "no ", "picwise")) for name in who[path])]
    for path, count in read[:90]:
        print(f"R| {count} {path} | " + ", ".join(f"{name} {times}" for name, times in who[path].most_common(4)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 14))
    except Exception as error:  # noqa: BLE001
        print("R| could not:", type(error).__name__, error)
        sys.exit(0)
