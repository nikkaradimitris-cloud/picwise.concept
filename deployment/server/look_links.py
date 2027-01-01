"""Every page of the site that its home page leads to, asked once from outside, a second apart (the monthly check, C.2): read only, never a shop's
link (`/out/`), a file or a form. Prints each that does not answer 200 or answers with little or an error, and the count.

    look_links.py [/page ...]      the pages named too
"""
from __future__ import annotations

import html
import re
import sys
import time
import urllib.parse
import urllib.request

SITE = "https://picwise.subby.cloud"


def ask(path: str) -> tuple[int, str, float]:
    began = time.monotonic()
    request = urllib.request.Request(SITE + path, headers={"User-Agent": "Mozilla/5.0 (PicWise look; robot)"})
    try:
        with urllib.request.urlopen(request, timeout=40) as answer:
            return answer.status, answer.read().decode("utf-8", "replace"), time.monotonic() - began
    except Exception as error:  # noqa: BLE001 - a look prints what happened
        return int(getattr(error, "code", 0) or 0), type(error).__name__, time.monotonic() - began


def main(named: list[str]) -> int:
    status, home, took = ask("/")
    print(f"/|{status}|{len(home)} letters|{took:.2f} s")
    paths = list(named)
    for link in re.findall(r'href="([^"#]+)', home):
        address = urllib.parse.urljoin(SITE + "/", html.unescape(link))
        parts = urllib.parse.urlsplit(address)
        if f"{parts.scheme}://{parts.netloc}" != SITE or parts.path.startswith(("/out/", "/assets/")) or re.search(r"\.(?:css|js|svg|png|ico|webmanifest|xml)$", parts.path):
            continue
        paths.append(parts.path + (f"?{parts.query}" if parts.query else ""))
    paths = [path for path in dict.fromkeys(paths) if path != "/"]
    wrong = 0
    for path in paths:
        time.sleep(0.6)
        status, page, took = ask(path)
        text = " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S)).split())
        bad = status != 200 or (len(text) < 120 and path not in ("/health", "/robots.txt")) or re.search(r"Traceback|Internal Server Error|went wrong", text)
        wrong += bool(bad)
        if bad or path in named:
            print(f"{'WRONG ' if bad else ''}{path}|{status}|{len(text)} letters|{took:.2f} s")
    print(f"{len(paths)} pages, {wrong} wrong")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
