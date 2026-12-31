"""The site's pages and its certificate, read from outside every day (the owner's «Ναι και στα τρία»,
2026-12-03, to the day's report, question 3: the monthly check's pages and the certificate's expiry
in the daily check, read only).

Run on GitHub's runner by `.github/workflows/site-pages.yml`, since a scheduled session reaches
neither (2/12). A page is asked as a browser asks it with no script, so no search of this is kept
among the visitors' (`/searched` keeps what a page's own script sends): the monthly check's pages
(the scheduled task's part C.2), then every link of the home page, its footer's too, to the site
itself, one at a time; never a shop's link (anything under `/out/`), never a form. Then, since the
categories' pages opened to Google (2026-12-26), the pages `/sitemap.xml` names, 60 a day and others
each day: each answers, names its own address and does not say `noindex`. Then the site's https
certificate: its last day and the days left; fewer than 21 means its renewal is failing (the
scheduled task's part C.3).

Printed: each page that does not answer 200, or answers empty or with an error page; how many
were asked; the certificate's last day; each limit passed as "over the limit: ...", else
"within every limit". Links are printed as the site's own paths only. Always exits 0.

    python3 deployment/server/check_site_pages.py [--site https://...] [--given 60]
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

# The site's address: said in one file of this commit's (`picwise_surface.site_address`).
ADDRESS_FILE = Path(__file__).resolve().parents[2] / "data" / "site_address.json"
SITE = "https://" + str(json.loads(ADDRESS_FILE.read_text(encoding="utf-8"))["host"])
# The monthly check's pages (the scheduled task's part C.2).
PAGES = ("/", "/about", "/privacy", "/terms", "/cookies", "/contact", "/affiliate-disclosure", "/robots.txt", "/health")
# The home page's links asked, at most.
MOST_LINKS = 150
# The pages given to Google, and how many of them are asked a day (`--given`, for a release them all).
SITEMAP = "/sitemap.xml"
GIVEN = 60
PAUSE = 0.3
TIMEOUT = 20.0
CERTIFICATE_DAYS = 21
# What an error page of the site, or of what stands before it, says.
ERROR_WORDS = ("Traceback (most recent call last)", "Internal Server Error", "502 Bad Gateway", "503 Service Unavailable")
USER_AGENT = "PicWise's daily look at its own pages"

Fetch = Callable[[str], tuple[int, bytes, str]]
Certificate = Callable[[str], tuple[datetime | None, str]]


def fetch(url: str) -> tuple[int, bytes, str]:
    """A page's status and body as a browser with no script gets them; (0, b"", why) when no
    answer came."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            return answer.status, answer.read(), ""
    except urllib.error.HTTPError as error:
        return error.code, error.read() if hasattr(error, "read") else b"", ""
    except (urllib.error.URLError, OSError, ValueError) as error:
        return 0, b"", type(error).__name__


def certificate(host: str) -> tuple[datetime | None, str]:
    """The last day of the certificate the site shows (UTC); (None, why) when it cannot be read."""
    context = ssl.create_default_context()
    try:
        with socket.create_connection((host, 443), timeout=TIMEOUT) as raw:
            with context.wrap_socket(raw, server_hostname=host) as secure:
                seen = secure.getpeercert()
    except (OSError, ssl.SSLError, ValueError) as error:
        return None, f"{type(error).__name__}: {error}"
    ends = seen.get("notAfter") if isinstance(seen, dict) else None
    if not ends:
        return None, "the certificate names no last day"
    return datetime.fromtimestamp(ssl.cert_time_to_seconds(ends), tz=timezone.utc), ""


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.found.append(href)


def site_links(page: str, site: str = SITE, most: int = MOST_LINKS) -> list[str]:
    """The paths of the site's own pages a page links to, each once, in their order: never a shop's
    link (`/out/`), another site, a mail or a phone number."""
    parser = _Links()
    try:
        parser.feed(page)
    except Exception:  # a page that cannot be read has no link
        return []
    host = urlsplit(site).netloc
    paths: list[str] = []
    for href in parser.found:
        url = urldefrag(urljoin(site + "/", href.strip()))[0]
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or parts.netloc != host:
            continue
        path = parts.path or "/"
        if path.startswith("/out/") or path == "/out":
            continue
        path = path + (f"?{parts.query}" if parts.query else "")
        if path not in paths:
            paths.append(path)
    return paths[:most]


def sitemap_paths(text: str, site: str = SITE) -> list[str]:
    """The paths of the site's own pages a sitemap names, each once, in their order."""
    host = urlsplit(site).netloc
    paths: list[str] = []
    for url in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text):
        parts = urlsplit(url)
        path = parts.path or "/"
        if parts.netloc == host and path not in paths:
            paths.append(path)
    return paths


def of_the_day(paths: list[str], count: int, day: int) -> list[str]:
    """So many of them, spread over the whole list, others each day."""
    if count >= len(paths):
        return list(paths)
    return [paths[(day + index * len(paths) // count) % len(paths)] for index in range(max(0, count))]


def given_wrong(path: str, body: bytes, site: str = SITE) -> str:
    """What a page given to Google says that it must not, "" for nothing."""
    text = body.decode("utf-8", "replace")
    if re.search(r'<meta name="robots" content="[^"]*noindex', text):
        return "is in the sitemap and says noindex"
    named = re.findall(r'<link rel="canonical" href="([^"]*)"', text)
    if named != [site + path]:
        return f"names {len(named)} addresses, not its own alone" if len(named) != 1 else "names another address as its own"
    return ""


def judged(status: int, body: bytes, why: str) -> str:
    """"" for a page that answered well, else what was wrong, in a few words."""
    if status == 0:
        return f"no answer ({why or 'none'})"
    if status != 200:
        return f"answered {status}"
    text = body.decode("utf-8", "replace")
    if not text.strip():
        return "answered empty"
    word = next((word for word in ERROR_WORDS if word in text), "")
    return f"answered with an error page ({word})" if word else ""


def main(argv: Iterable[str] | None = None, *, get: Fetch = fetch, read_certificate: Certificate = certificate,
         now: datetime | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site", default=SITE)
    parser.add_argument("--given", type=int, default=GIVEN)
    args = parser.parse_args(list(argv) if argv is not None else sys.argv[1:])
    site = args.site.rstrip("/")
    now = now or datetime.now(timezone.utc)
    limits: list[str] = []
    asked: list[str] = []
    failed: list[str] = []
    home = ""
    for path in PAGES:
        status, body, why = get(site + path)
        asked.append(path)
        if path == "/":
            home = body.decode("utf-8", "replace") if status == 200 else ""
        wrong = judged(status, body, why)
        if wrong:
            failed.append(f"{path} {wrong}")
        sleep(PAUSE)
    links = [path for path in site_links(home, site) if path not in asked]
    for path in links:
        status, body, why = get(site + path)
        asked.append(path)
        wrong = judged(status, body, why)
        if wrong:
            failed.append(f"{path} {wrong}")
        sleep(PAUSE)
    print(f"pages: {len(asked)} asked ({len(PAGES)} of the monthly check, {len(links)} more linked from the home page)"
          + ("; all answered" if not failed else f"; {len(failed)} did not answer well"))
    for line in failed:
        print(f"page: {line}")
        limits.append(f"the page {line}")
    if not home:
        limits.append("the home page could not be read: its links were not asked")
    status, body, _why = get(site + SITEMAP)
    named = sitemap_paths(body.decode("utf-8", "replace"), site) if status == 200 else []
    if not named:
        print(f"given to Google: no page ({'the sitemap names none' if status == 200 else f'the sitemap answered {status}'})")
        limits.append("the sitemap names no page")
    else:
        today = of_the_day(named, args.given, now.toordinal())
        wrongs = []
        for path in today:
            status, body, why = get(site + path)
            wrong = judged(status, body, why) or given_wrong(path, body, site)
            if wrong:
                wrongs.append(f"{path} {wrong}")
            sleep(PAUSE)
        print(f"given to Google: {len(named)} pages in the sitemap, {len(today)} asked"
              + ("; all as they should be" if not wrongs else f"; {len(wrongs)} not"))
        for line in wrongs:
            print(f"given: {line}")
            limits.append(f"the page given to Google {line}")
    host = urlsplit(site).netloc
    ends, why = read_certificate(host)
    if ends is None:
        print(f"certificate: could not be read ({why})")
        limits.append(f"the certificate could not be read ({why})")
    else:
        days = (ends - now).total_seconds() / 86400
        print(f"certificate: its last day {ends.strftime('%Y-%m-%d %H:%M')} UTC, {int(days)} days left")
        if days < CERTIFICATE_DAYS:
            limits.append(f"the certificate ends in {int(days)} days, fewer than {CERTIFICATE_DAYS}: its renewal is failing")
    for line in limits:
        print(f"over the limit: {line}")
    if not limits:
        print("within every limit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
