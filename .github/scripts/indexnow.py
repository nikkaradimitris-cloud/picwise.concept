"""Tell Bing, and by it DuckDuckGo and Yahoo, of the site's pages: IndexNow (indexnow.org/documentation, read on
2026-12-26). Free and without an account: the engines read the site's own key file (`seo.INDEXNOW_PATH`).

    python3 .github/scripts/indexnow.py [--say-only]

Reads the live site's own sitemap, so that only what is open to search engines is told, checks that the key's file
answers as it should, and gives the addresses in one call. A 200 or a 202 means that they were received, not that a page
is indexed. Prints how many, never fails a run for an engine's answer; run when a batch of pages opens, not every night:
the protocol warns against telling too often.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from picwise_surface.seo import DEFAULT_CANONICAL_ORIGIN, INDEXNOW_KEY, INDEXNOW_PATH, SITEMAP_PATH  # noqa: E402

ENDPOINT = "https://api.indexnow.org/indexnow"
MOST = 10_000


def addresses(sitemap: str, origin: str = DEFAULT_CANONICAL_ORIGIN) -> list[str]:
    """The sitemap's pages that are the site's own, each once, in its order."""
    found = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sitemap)
    return [url for url in dict.fromkeys(found) if url.startswith(origin + "/")][:MOST]


def body(urls: list[str], origin: str = DEFAULT_CANONICAL_ORIGIN) -> bytes:
    host = origin.removeprefix("https://")
    return json.dumps({"host": host, "key": INDEXNOW_KEY, "keyLocation": origin + INDEXNOW_PATH, "urlList": urls}).encode("utf-8")


def _get(path: str) -> str:
    request = urllib.request.Request(DEFAULT_CANONICAL_ORIGIN + path, headers={"User-Agent": "PicWise-IndexNow/1.0"})
    with urllib.request.urlopen(request, timeout=60) as answer:  # noqa: S310 - the site's own address
        return answer.read().decode("utf-8")


def main(argv: list[str]) -> int:
    if _get(INDEXNOW_PATH).strip() != INDEXNOW_KEY:
        print("the key's file does not answer as it should: nothing told")
        return 1
    urls = addresses(_get(SITEMAP_PATH))
    print(f"{len(urls)} pages in the sitemap")
    if not urls or "--say-only" in argv:
        return 0
    request = urllib.request.Request(ENDPOINT, data=body(urls), headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:  # noqa: S310 - IndexNow's own address
            status = answer.status
    except urllib.error.HTTPError as error:
        status = error.code
        # Its reason, a word of its own ("SiteVerificationNotCompleted": the key is still to be read, told again later).
        reason = re.search(r'"(?:errorCode|code)"\s*:\s*"(\w+)"', error.read(2000).decode("utf-8", "replace"))
        print(f"its reason: {reason.group(1) if reason else 'none given'}")
    said = {200: "received", 202: "received, the key still to be read", 400: "a bad form", 403: "the key not accepted",
            422: "addresses not of the site", 429: "told too often"}.get(status, "an answer not known")
    print(f"IndexNow answered {status}: {said}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
