"""In what order Google's reader asks our pages under /uk/, and how often the same one: a read-only look (31/12/2026), run on the server.

    sudo python3 - [DAYS] < look_google_order.py

The hub was told of `/new-pages.xml` on 31/12: whether what it read since follows that list's order, or our own links, says which of the
two brings it. Told: each page of ours it asked, by day and minute, and the pages it came back to. Our own addresses only: no visitor,
no address of an asker. Always exits 0.
"""
from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from collections import Counter
from datetime import datetime, timedelta, timezone

LINE = re.compile(r'\[(?P<day>\d{2}/[A-Za-z]{3}/\d{4}):(?P<clock>\d{2}:\d{2}):\d{2}[^\]]*\] "(?P<method>[A-Z]+) (?P<target>\S+) [^"]*" (?P<status>\d{3}) \S+ "(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"')


def main(days: int) -> int:
    since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).date()
    done = subprocess.run(["journalctl", "-u", "picwise-web.service", "-o", "cat", "--no-pager", "-g", "googlebot", "--since", f"{since.isoformat()} 00:00:00 UTC"],
                          capture_output=True, text=True, timeout=400, check=False)
    asked: list = []
    for line in done.stdout.splitlines():
        found = LINE.search(line)
        if not found or "googlebot-image" in found.group("agent").lower():
            continue
        parts = urllib.parse.urlsplit(found.group("target"))
        path = parts.path or "/"
        if parts.query or not (path.startswith("/uk") or path in ("/", "/departments", "/new-pages.xml", "/sitemap.xml") or path.startswith("/department/")):
            continue
        day = datetime.strptime(found.group("day"), "%d/%b/%Y").date().isoformat()
        asked.append((day, found.group("clock"), path, found.group("status")))
    times = Counter(path for _, _, path, _ in asked)
    print("asked since", since.isoformat(), len(asked), "times,", len(times), "different")
    print("the home page:", "; ".join(f"{day[5:]} {clock}" for day, clock, path, _ in asked if path == "/"))
    print("come back to:", "; ".join(f"{path} {count}" for path, count in times.most_common(60) if count > 1))
    seen: set = set()
    for day, clock, path, status in asked:
        print("G|" + "|".join((day, clock, path, status, "again" if path in seen else "new")))
        seen.add(path)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 7))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
