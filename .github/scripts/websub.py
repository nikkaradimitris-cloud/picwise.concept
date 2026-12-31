"""Tell the hub of the site's feed that it has changed (WebSub, w3.org/TR/websub): Google's page on sitemaps says that a site with an Atom feed
"can use WebSub to broadcast your changes to search engines, including Google" (read on 2026-12-31). Free, without an account or a secret.

    python3 .github/scripts/websub.py [--say-only]

Reads the live site's own feed first, so that the hub is told only of a feed that answers, holds pages and names that hub, and waits until it is
whole: for some minutes after a release the server works its pages' figures out anew, each of its processes by itself, and the feed holds titles
without a number and no price check (seen on 2026-12-31). Google's reader takes the feed the minute its hub is told. A 2xx means that the hub took
it, not that a page is read or indexed. Prints how many pages the feed holds, never fails a run for the hub's answer.
"""
from __future__ import annotations

import http.client
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from picwise_surface.seo import DEFAULT_CANONICAL_ORIGIN, NEW_PAGES_PATH, PRICE_CHECK_PATH, WEBSUB_HUB  # noqa: E402

FEED = DEFAULT_CANONICAL_ORIGIN + NEW_PAGES_PATH
# So many readings one after the other, so that each of the server's processes answers some; so many rounds of them, so far apart.
READINGS, ROUNDS, SECONDS = 10, 20, 30


def body(feed: str = FEED) -> bytes:
    return urllib.parse.urlencode({"hub.mode": "publish", "hub.url": feed}).encode("ascii")


def held(text: str) -> tuple[int, int, bool]:
    """How many pages a feed holds, how many of them say from what price, and whether the night's price check is the first."""
    entries = re.findall(r"<entry>.*?</entry>", text, re.S)
    first = bool(entries) and f"<id>{DEFAULT_CANONICAL_ORIGIN}{PRICE_CHECK_PATH}</id>" in entries[0]
    return len(entries), sum("\u00a3" in entry for entry in entries), first


def is_whole(text: str) -> bool:
    """Whether its pages say their figures (the price check and the home page name no price) and the price check is in it."""
    pages, priced, first = held(text)
    return first and priced >= 0.9 * (pages - 2)


def read_feed() -> str:
    """The feed as it stands; "" when the site did not answer just then, as while it starts again after a release: read again with the rest."""
    asked = urllib.request.Request(FEED, headers={"User-Agent": "PicWise-WebSub/1.0"})
    try:
        with urllib.request.urlopen(asked, timeout=60) as answer:  # noqa: S310 - the site's own address
            return answer.read().decode("utf-8")
    except (OSError, http.client.HTTPException) as error:
        print(f"the feed did not answer: {error}")
        return ""


def main(argv: list[str]) -> int:
    for left in range(ROUNDS - 1, -1, -1):
        feeds = [read_feed() for _ in range(READINGS)]
        text = min(feeds, key=lambda feed: held(feed)[1:])
        if is_whole(text) or not left:
            break
        print(f"not whole yet, {held(text)[1]} of {held(text)[0]} pages with a price: read again in {SECONDS} s")
        time.sleep(SECONDS)
    pages, priced, first = held(text)
    print(f"{pages} pages in the feed, {priced} with a price, the price check {'first' if first else 'not in it'}, "
          f"updated {(re.findall(r'<updated>([^<]+)</updated>', text) or ['never'])[0]}")
    if not priced or f'rel="hub" href="{WEBSUB_HUB}"' not in text:
        print("no page with its figures in it, or another hub: nothing told")
        return 1
    if "--say-only" in argv:
        return 0
    told = urllib.request.Request(WEBSUB_HUB, data=body(), headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urllib.request.urlopen(told, timeout=60) as answer:  # noqa: S310 - the hub's own address
            print(f"the hub answered {answer.status}: told")
    except urllib.error.HTTPError as error:
        print(f"the hub answered {error.code}: " + " ".join(error.read(400).decode("utf-8", "replace").split())[:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
