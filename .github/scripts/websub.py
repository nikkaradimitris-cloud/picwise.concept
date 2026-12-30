"""Tell the hub of the site's feed that it has changed (WebSub, w3.org/TR/websub): Google's page on sitemaps says that a site with an Atom feed
"can use WebSub to broadcast your changes to search engines, including Google" (read on 2026-12-31). Free, without an account or a secret.

    python3 .github/scripts/websub.py [--say-only]

Reads the live site's own feed first, so that the hub is told only of a feed that answers, holds pages and names that hub. A 2xx means that the
hub took it, not that a page is read or indexed. Prints how many pages the feed holds, never fails a run for the hub's answer.
"""
from __future__ import annotations

import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from picwise_surface.seo import DEFAULT_CANONICAL_ORIGIN, NEW_PAGES_PATH, WEBSUB_HUB  # noqa: E402

FEED = DEFAULT_CANONICAL_ORIGIN + NEW_PAGES_PATH


def body(feed: str = FEED) -> bytes:
    return urllib.parse.urlencode({"hub.mode": "publish", "hub.url": feed}).encode("ascii")


def main(argv: list[str]) -> int:
    asked = urllib.request.Request(FEED, headers={"User-Agent": "PicWise-WebSub/1.0"})
    try:
        with urllib.request.urlopen(asked, timeout=60) as answer:  # noqa: S310 - the site's own address
            text = answer.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        print(f"the feed answered {error.code}: nothing told")
        return 1
    pages = len(re.findall(r"<entry>", text))
    print(f"{pages} pages in the feed, updated {(re.findall(r'<updated>([^<]+)</updated>', text) or ['never'])[0]}")
    if not pages or f'rel="hub" href="{WEBSUB_HUB}"' not in text:
        print("no pages in it, or another hub: nothing told")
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
