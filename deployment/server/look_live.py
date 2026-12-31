"""What a visitor reads on the live site, asked from outside: a read-only look before and after a release (26/12/2026).

    look_live.py "gucci perfume" /uk/laptops/ ...

For each search or page: its status, its size and time, the line that counts what was found, any line that says a word
could not be matched, and its first cards' titles, prices and shops. One request at a time, a second apart; never a
shop's link. Always exits 0.
"""
from __future__ import annotations

import html
import re
import sys
import time
import urllib.parse
import urllib.request

SITE = "https://picwise.subby.cloud"


def _text(piece: str) -> str:
    piece = re.sub(r"<(script|style|svg|template)\b.*?</\1>", " ", piece, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", piece)).split())


def main(asked: list[str]) -> int:
    for item in asked:
        path = item if item.startswith("/") else "/search?q=" + urllib.parse.quote_plus(item)
        began = time.monotonic()
        try:
            request = urllib.request.Request(SITE + path, headers={"User-Agent": "Mozilla/5.0 (PicWise look; robot)"})
            with urllib.request.urlopen(request, timeout=40) as answer:
                status, page, where = answer.status, answer.read().decode("utf-8", "replace"), urllib.parse.urlsplit(answer.url)
        except Exception as error:  # noqa: BLE001 - a look prints what happened
            print(f"L|{item}|{type(error).__name__} {getattr(error, 'code', '')}")
            continue
        took = time.monotonic() - began
        if path == "/robots.txt":
            print(f"L|{item}|{status}|{len(page)} letters|{took:.2f} s")
            print("   " + "\n   ".join(line for line in page.splitlines() if line.strip()))
            time.sleep(1.0)
            continue
        if path == "/favicon.ico":
            print(f"L|{item}|{status}|{answer.headers.get('Content-Type')}|{answer.headers.get('Content-Length')} bytes|{took:.2f} s")
            time.sleep(1.0)
            continue
        if path.startswith("/sitemap"):
            days: dict[str, int] = {}
            for day in re.findall(r"<lastmod>(.*?)</lastmod>", page):
                days[day] = days.get(day, 0) + 1
            print(f"L|{item}|{status}|{len(page) // 1024} KB|{took:.2f} s|{page.count('<loc>')} addresses, {sum(days.values())} with a day: "
                  + ", ".join(f"{day} {count}" for day, count in sorted(days.items(), reverse=True)[:12]))
            time.sleep(1.0)
            continue
        if path == "/prepared.json":
            import json

            def sale(held, at=""):
                if isinstance(held, dict):
                    for name, value in held.items():
                        if name == "sale_prices":
                            print(f"   {at}.{name}: " + json.dumps(value)[:1500])
                        elif isinstance(value, dict):
                            sale(value, f"{at}.{name}")

            note = json.loads(page)
            print(f"L|{item}|{status}|{len(page) // 1024} KB|{took:.2f} s|prepared {note.get('prepared')} at {note.get('prepared_at')}")
            sale(note)
            continue
        if path == "/new-pages.xml":
            entries = re.findall(r"<entry>.*?</entry>", page, re.S)
            said = lambda entry, name: html.unescape((re.findall(rf"<{name}>(.*?)</{name}>", entry, re.S) or [""])[0])  # noqa: E731
            print(f"L|{item}|{status}|{answer.headers.get('Content-Type')}|{len(page) // 1024} KB|{took:.2f} s|{len(entries)} pages, updated {said(page, 'updated')}, hub {'yes' if 'rel=\"hub\"' in page else 'no'}")
            for entry in entries[:3] + entries[-2:]:
                print(f"   {said(entry, 'updated')[:10]} | {said(entry, 'title')} | {said(entry, 'summary')[:140]}")
            time.sleep(1.0)
            continue
        words = _text(page)
        for wanted in ("Recommended", "January sales", "What to know"):
            if item in ("/how-we-choose", "/uk-price-check") and wanted in words:
                at = words.find(wanted)
                print(f"   ABOUT {wanted}: " + words[max(0, at - 40):][:1700])
                break
        title = re.search(r"<title>(.*?)</title>", page, re.S)
        count = re.search(r"\b\d+ of [\d,]+\b|\bNo products found[^.]{0,80}|[\d,]+ [^.]{0,60}listed in stock[^.]{0,140}\.", words)
        unmatched = re.findall(r"[^.]{0,40}could not match[^.]{0,80}", words)
        print(f"L|{item}|{status}|{len(page) // 1024} KB|{took:.2f} s|{html.unescape(title.group(1)) if title else ''}|{count.group(0).strip() if count else ''}" + (f"|UNMATCHED {unmatched[0].strip()}" if unmatched else ""))
        if where.path != urllib.parse.urlsplit(path).path:
            print(f"   SENT TO {where.path}?{where.query}")
        proof = re.findall(r'<meta name="(p:domain_verify|google-site-verification)"', page)
        if proof:
            print("   PROOFS " + ", ".join(proof))
        heads = re.findall(r"<h2\b[^>]*>(.*?)</h2>", page, re.S) if item.startswith("/") else []
        if heads:
            print("   PARTS " + " · ".join(_text(head) for head in heads)[:400])
        cards = re.findall(r"<article\b.*?</article>", page, re.S) or re.findall(r'<li class="pw-card.*?</li>', page, re.S)
        choices = re.findall(r'<a class="pw-kind-choice"[^>]*>(.*?)</a>', page, re.S)
        if choices:
            print("   ASKS " + " · ".join(_text(choice) for choice in choices))
        if not cards:
            main_part = page[page.find('class="pw-query-line"'):] if 'class="pw-query-line"' in page else page
            print("   SAYS " + _text("<p " + main_part)[:420])
            if "Black Friday" in words:
                print("   BLACK FRIDAY " + words[max(0, words.find("Black Friday") - 80):][:3200])
        for card in cards[:4]:
            said = _text(card)
            price = re.search(r"(?:From )?£[\d,]+(?:\.\d\d)?", said)
            shop = re.search(r'class="pw-card-shop">(.*?)</p>', card, re.S)
            print(f"   {price.group(0) if price else '-'} | {_text(shop.group(1)) if shop else ''} | {said[:110]}")
        time.sleep(1.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
