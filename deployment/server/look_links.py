"""How our own pages lead to one another, asked from outside: a read-only look (31/12/2026).

    look_links.py

Google comes to our pages by our links (31/12: its list of addresses, the sitemap, was read once, on 26/12). So: every page of the
sitemap and the few beside it asked once, and of each the pages of ours it leads to, as numbers, so that the whole net can be read at
home: which page nothing leads to, how many steps each is from the home page. No shop's button is asked. Always exits 0.
"""
from __future__ import annotations

import concurrent.futures
import gzip
import re
import sys
import urllib.parse
import urllib.request

SITE = "https://picwise.subby.cloud"
AGENT = "Mozilla/5.0 (PicWise look; robot)"
BESIDE = ("/", "/departments", "/about", "/offers", "/shops")
LINK = re.compile(r'<a\b[^>]*?\bhref="([^"]+)"', re.IGNORECASE)


def ask(path: str) -> tuple[str, str]:
    request = urllib.request.Request(SITE + path, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=40) as answer:
            body = answer.read()
            if answer.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return str(answer.status), body.decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return str(error.code), ""
    except Exception as error:  # noqa: BLE001 - what failed is the answer
        return type(error).__name__, ""


def main() -> int:
    _, listed = ask("/sitemap.xml")
    paths = [urllib.parse.urlsplit(address).path for address in re.findall(r"<loc>([^<]+)</loc>", listed)]
    paths += [path for path in BESIDE if path not in paths]
    number = {path: place for place, path in enumerate(paths)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(ask, paths))
    states: dict = {}
    for path, (state, page) in zip(paths, answers):
        states[state] = states.get(state, 0) + 1
        led = []
        for link in LINK.findall(page):
            parts = urllib.parse.urlsplit(link.replace("&amp;", "&"))
            if parts.netloc and parts.netloc != "picwise.subby.cloud":
                continue
            to = parts.path
            if to in number and to != path and number[to] not in led:
                led.append(number[to])
        searches = len({link for link in LINK.findall(page) if link.startswith("/search?")})
        print(f"L|{number[path]}|{path}|{state}|{len(page)}|{searches}|{' '.join(map(str, led))}")
    print("pages asked", len(paths), states)
    return 0


if __name__ == "__main__":
    sys.exit(main())
