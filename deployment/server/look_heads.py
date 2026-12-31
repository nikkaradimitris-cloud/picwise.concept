"""What every open page says of itself to a search engine, read from the live site: a read-only look (31/12/2026).

    look_heads.py

Every address of the sitemap asked once: its title, its description's length, its one address, whether it says `noindex`, how many robots
lines it has and how many of our pages it leads to; two pages with one title or one description are told. Then the lists: how many
addresses `/robots.txt` closes among them, how many entries the feed has and its first five. No shop's button is asked. Always exits 0.
"""
from __future__ import annotations

import concurrent.futures
import html
import re
import sys
import urllib.parse
from collections import Counter

from look_links import SITE, ask

HEAD = re.compile(r"<head\b.*?</head>", re.S)


def said(page: str, pattern: str) -> str:
    found = re.search(pattern, page, re.S)
    return " ".join(html.unescape(found.group(1)).split()) if found else ""


def main() -> int:
    _, listed = ask("/sitemap.xml")
    paths = [urllib.parse.urlsplit(address).path for address in re.findall(r"<loc>([^<]+)</loc>", listed)]
    dated = len(re.findall(r"<lastmod>", listed))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(ask, paths))
    titles: Counter = Counter()
    words: Counter = Counter()
    for path, (state, page) in zip(paths, answers):
        head = said(page, r"(<head\b.*?</head>)") if page else ""
        head = (HEAD.search(page) or [""])[0] if page else ""
        title, description = said(head, r"<title>(.*?)</title>"), said(head, r'<meta name="description" content="([^"]*)"')
        robots = re.findall(r'<meta name="robots" content="([^"]*)"', head)
        canonical = said(head, r'<link rel="canonical" href="([^"]*)"')
        led = {link.split("?")[0].split("#")[0] for link in re.findall(r'<a\b[^>]*?\bhref="(/uk/[^"]+)"', page)} - {path}
        titles[title] += 1
        words[description] += 1
        wrong = [] if canonical == SITE + path else [f"canonical {canonical}"]
        wrong += [f"answers {state}"] if state != "200" else []
        wrong += ["noindex"] if any("noindex" in one for one in robots) else []
        print(f"T|{path}|{title}|{len(title)}|{description[:110]}|{','.join(robots) or '-'}|{len(led)}" + (f"|WRONG {'; '.join(wrong)}" if wrong else ""))
    print("pages", len(paths), "with a day in the sitemap", dated)
    print("one title on several:", [title for title, count in titles.items() if count > 1][:20])
    print("one description on several:", [text[:80] for text, count in words.items() if count > 1][:20])
    _, robots = ask("/robots.txt")
    rules = [line.split(": ", 1)[1] for line in robots.splitlines() if line.startswith("Disallow: ")]
    print("robots.txt:", " | ".join(robots.split("\n")))
    print("closed among them:", [path for path in paths if any(re.match(re.escape(rule).replace(r"\*", ".*"), path) for rule in rules)])
    _, feed = ask("/new-pages.xml")
    entries = re.findall(r"<entry>.*?</entry>", feed, re.S)
    print("the feed:", len(entries), "entries, updated", said(feed, r"<updated>(.*?)</updated>"))
    for entry in entries[:5]:
        print("  F|" + "|".join(said(entry, rf"<{tag}>(.*?)</{tag}>") for tag in ("id", "title", "updated", "summary")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
