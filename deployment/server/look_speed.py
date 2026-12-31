"""How long the pages for Google take to answer, asked from outside: a read-only look (31/12/2026).

    look_speed.py [HOW_MANY]

So many pages spread over the sitemap, each asked twice, half a second apart, compressed as Google asks them: the first byte and the
whole answer. Google asks more of a site that answers quickly. Always exits 0.
"""
from __future__ import annotations

import http.client
import re
import ssl
import statistics
import sys
import time
import urllib.parse
import urllib.request

SITE = "https://picwise.subby.cloud"
AGENT = "Mozilla/5.0 (compatible; PicWise's own look; +https://picwise.subby.cloud)"


def main(many: int) -> int:
    with urllib.request.urlopen(urllib.request.Request(f"{SITE}/sitemap.xml", headers={"User-Agent": AGENT}), timeout=40) as answer:
        pages = [urllib.parse.urlsplit(address).path for address in re.findall(r"<loc>([^<]+)</loc>", answer.read().decode("utf-8")) if "/uk/" in address]
    print(len(pages), "pages in the sitemap")
    chosen = pages[:: max(1, len(pages) // many)][:many]
    link = http.client.HTTPSConnection("picwise.subby.cloud", timeout=40, context=ssl.create_default_context())
    link.request("GET", "/health", headers={"User-Agent": AGENT})
    link.getresponse().read()
    rows = []
    for path in chosen:
        times = []
        for _ in range(2):
            began = time.monotonic()
            link.request("GET", path, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
            answer = link.getresponse()
            first = time.monotonic() - began
            size = len(answer.read())
            times.append((first, time.monotonic() - began, answer.status, size))
            time.sleep(0.5)
        rows.append((path, times))
    link.request("GET", "/health", headers={"User-Agent": AGENT})
    began = time.monotonic()
    link.getresponse().read()
    base = time.monotonic() - began
    for path, times in sorted(rows, key=lambda row: -row[1][0][0]):
        print(f"V|{path}|{times[0][2]}|{times[0][3] // 1024} KB|first asking: first byte {times[0][0]:.2f} s, whole {times[0][1]:.2f} s|again: {times[1][0]:.2f} s, {times[1][1]:.2f} s")
    print(f"the first byte, first asking: the middle {statistics.median(row[1][0][0] for row in rows):.2f} s, the slowest {max(row[1][0][0] for row in rows):.2f} s; again: the middle "
          f"{statistics.median(row[1][1][0] for row in rows):.2f} s, the slowest {max(row[1][1][0] for row in rows):.2f} s; /health {base:.2f} s")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 30))
    except Exception as error:  # noqa: BLE001
        print("the look stopped:", type(error).__name__, error)
        sys.exit(0)
