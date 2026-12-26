"""What a buyer in the UK reads as the price on a few products' own pages: a read-only look (26/12/2026).

    ssh picwise 'sudo systemd-run ... /usr/bin/python3 - --shop "Finediam" ...' < deployment/bot/shop_price_look.py

The checks' rules 7.5: where a shop's reader of prices never agrees with its feed, the feed's price stands until a look
names the cause. For each shop named, its robots.txt and then `SAMPLE` of its products whose page said another price than
the feed on the last night, one request at a time, a few seconds apart, only what its robots.txt allows; never an Awin
link, and a redirect to another site is not followed. For each: the feed's price, the price the bot read, and what the
page itself says: its price for machines (schema.org, og:price) with its currency, the money amounts a reader sees with
the words before them, the currency its Shopify store is on, and any words around "VAT". Read from the server in London,
as a buyer in the UK is answered.

Prints shops' names, prices and the few words around them; never an address, an id or a product's name. Changes nothing.
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path[:0] = [os.path.join(os.getcwd(), "src"), os.path.join(os.getcwd(), "deployment", "bot")]

import shop_catalogue_test as look  # noqa: E402

CHECKS = Path("/srv/picwise/shared/checks")
SAMPLE = 3
PAUSE = 4.0
_MONEY = re.compile(r"((?:£|€|\$|GBP|EUR|USD)\s?\d[\d,]*(?:\.\d{1,2})?|\d[\d,]*\.\d\d\s?(?:GBP|EUR|USD|€))")
_META = re.compile(r"<meta[^>]+(?:property|name|itemprop)=[\"']((?:og:|product:)?price(?::amount|:currency|Currency)?)[\"'][^>]*content=[\"']([^\"']*)[\"']", re.I)
_LD = re.compile(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", re.I | re.S)


def _offers(value, found):
    if isinstance(value, dict):
        if "price" in value or "lowPrice" in value:
            found.append((str(value.get("price") or value.get("lowPrice")), str(value.get("priceCurrency") or ""),
                          str(value.get("valueAddedTaxIncluded", ""))))
        for part in value.values():
            _offers(part, found)
    elif isinstance(value, list):
        for part in value:
            _offers(part, found)


def read(text: str) -> dict:
    offers: list = []
    for block in _LD.findall(text):
        try:
            _offers(json.loads(html.unescape(block) if "&quot;" in block else block), offers)
        except ValueError:
            continue
    shopify = re.search(r"Shopify\.currency\s*=\s*(\{[^}]*\})", text)
    country = re.search(r"Shopify\.country\s*=\s*\"(\w+)\"", text)
    body = re.sub(r"<(script|style|noscript|template)\b.*?</\1>", " ", text, flags=re.I | re.S)
    words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
    seen, money = set(), []
    for match in _MONEY.finditer(words):
        before = words[max(0, match.start() - 34):match.start()].strip()
        if (match.group(1), before) in seen:
            continue
        seen.add((match.group(1), before))
        money.append(f"...{before} {match.group(1)}")
    vat = [words[max(0, m.start() - 45):m.end() + 35] for m in re.finditer(r"\bVAT\b", words)]
    return {"machine": sorted(set(offers))[:6], "meta": sorted(set(_META.findall(text)))[:6],
            "shopify": (shopify.group(1) if shopify else "") + (" " + country.group(1) if country else ""),
            "money": money[:14], "vat": vat[:3]}


def _amounts(text: str) -> list[float]:
    return [float(found.replace(",", "")) for found in re.findall(r"\d[\d,]*(?:\.\d{1,2})?", text)]


def every_shop(of_shop: dict[str, list], sample: int) -> None:
    """Each shop's price held against the VAT: whether its page also says the price with a fifth on it, or a word
    that the VAT is left out, on `sample` of its products."""
    quiet = []
    for shop, rows in sorted(of_shop.items()):
        rows = sorted((row for row in rows if row.price and row.address), key=lambda row: row.key)
        if not rows:
            continue
        chosen = [rows[round((place + 0.5) * len(rows) / sample) % len(rows)] for place in range(min(sample, len(rows)))]
        host = urlsplit(chosen[0].address)
        if "awin" in host.netloc or not host.netloc:
            quiet.append(f"{shop} (no address)")
            continue
        robots = look.fetch(f"{host.scheme}://{host.netloc}/robots.txt", look.ROBOTS_BYTES)
        if robots.status not in (200, 404, 410):
            quiet.append(f"{shop} (robots {robots.status or robots.error})")
            continue
        rules = look.robots_rules(robots.body.decode("utf-8", "replace"))[0] if robots.status == 200 else []
        flagged, answered = [], 0
        for row in chosen:
            if not look.robots_allows(rules, urlsplit(row.address).path or "/"):
                continue
            time.sleep(PAUSE)
            answer = look.fetch(row.address, 4 * 1024 * 1024)
            if answer.status != 200:
                continue
            answered += 1
            body = re.sub(r"<(script|style|noscript|template)\b.*?</\1>", " ", answer.body.decode("utf-8", "replace"), flags=re.I | re.S)
            words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
            more = [match for match in _MONEY.finditer(words) if any(abs(amount - row.price * 1.2) <= 0.011 for amount in _amounts(match.group(1)))]
            left_out = [match for match in re.finditer(r"\b(?:ex|exc|excl|excluding|excludes|plus|before|without|not including|net of)\.?\s*(?:of\s*)?(?:UK\s*)?VAT\b|\+\s*VAT\b|\bVAT\s*(?:excluded|exempt|not included|will be added|is added)", words, re.I)]
            if more or left_out:
                said = [words[max(0, match.start() - 60):match.end() + 30] for match in (more + left_out)[:4]]
                flagged.append(f"   £{row.price:,.2f}; the page also says {'the price with a fifth on it' if more else ''}{' and ' if more and left_out else ''}{'the VAT left out' if left_out else ''}: {said}")
        if flagged:
            print(f"V| {shop} ({len(rows)} products)")
            for line in flagged:
                print(line)
        else:
            quiet.append(f"{shop} {answered}/{len(chosen)}")
    print(f"nothing of it said on the pages of {len(quiet)}: " + ", ".join(quiet))


def names_of(of_shop: dict[str, list]) -> None:
    """Each shop's name in its feed beside the name its own site gives itself: its host, og:site_name."""
    for shop, rows in sorted(of_shop.items()):
        rows = sorted((row for row in rows if row.address), key=lambda row: row.key)
        host = urlsplit(rows[len(rows) // 2].address) if rows else None
        if host is None or "awin" in host.netloc or not host.netloc:
            print(f"N|{shop}|{len(rows)}|no address of its own")
            continue
        robots = look.fetch(f"{host.scheme}://{host.netloc}/robots.txt", look.ROBOTS_BYTES)
        rules = look.robots_rules(robots.body.decode("utf-8", "replace"))[0] if robots.status == 200 else []
        said = ""
        if robots.status in (200, 404, 410) and look.robots_allows(rules, host.path or "/"):
            time.sleep(1.5)
            answer = look.fetch(rows[len(rows) // 2].address, 4 * 1024 * 1024)
            page = answer.body.decode("utf-8", "replace") if answer.status == 200 else ""
            named = re.search(r"<meta[^>]+og:site_name[\"'][^>]*content=[\"']([^\"']*)[\"']", page, re.I) or re.search(r"<meta[^>]+content=[\"']([^\"']*)[\"'][^>]*og:site_name", page, re.I)
            title = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
            ends = re.split(r"\s[|–—-]\s", " ".join(html.unescape(title.group(1)).split()))[-1][:50] if title else ""
            said = f"{html.unescape(named.group(1)) if named else ''}|its title ends: {ends}"
        print(f"N|{shop}|{len(rows)}|{host.netloc}|{said}")


def options_of(of_shop: dict[str, list]) -> None:
    """What the cards of each Shopify shop would say of its sizes and colours in stock, from the first page of its own
    catalogue (one request a shop): its options' names, how long they are, and the lines three of its cards would have."""
    from collections import Counter

    from picwise_checks.page_reader import options_in_stock, read_catalogue_page
    from picwise_providers.variant_names import option_kind, shop_option_values
    from picwise_surface.reference import _variant_lines

    seen, letters, lined = 0, 0, 0
    for shop, rows in sorted(of_shop.items()):
        ours = {row.handle.lower(): row for row in rows if row.handle}
        if not ours:
            continue
        host = urlsplit(next(iter(ours.values())).address)
        robots = look.fetch(f"{host.scheme}://{host.netloc}/robots.txt", look.ROBOTS_BYTES)
        rules = look.robots_rules(robots.body.decode("utf-8", "replace"))[0] if robots.status == 200 else []
        if robots.status not in (200, 404, 410) or not look.robots_allows(rules, "/products.json"):
            continue
        time.sleep(1.5)
        answer = look.fetch(f"{host.scheme}://{host.netloc}/products.json?limit=250&page=1", 20 * 1024 * 1024)
        page = read_catalogue_page(answer.body) if answer.status == 200 else None
        if page is None:
            print(f"O|{shop}|{len(rows)}|its catalogue answered {answer.status}")
            continue
        names, lines, of_ours = Counter(), [], 0
        values: dict[str, Counter] = {}
        for handle, read in page[1]:
            if handle not in ours:
                continue
            of_ours += 1
            said = options_in_stock(read)
            seen += 1
            letters += len(said)
            if said:
                print(f"J|{shop}|{said}")
            for name, found in json.loads(said) if said else []:
                names[name] += 1
                values.setdefault(name, Counter()).update(found)
            card = _variant_lines(shop_option_values((said,))[:2]) if said else []
            lined += bool(card)
            if card:
                lines.append(card)
        print(f"O|{shop}|{len(rows)}|on the page {page[0]}, ours {of_ours}, with a line {len(lines)}")
        for name, count in names.most_common(6):
            print(f"     {name} -> {option_kind(name)} ({count}): " + "; ".join(value[:40] for value, _n in values[name].most_common(7)))
        for card in sorted(lines, key=lambda card: -sum(map(len, card)))[:1] + lines[:1]:
            print("     card: " + " | ".join(card))
    print(f"read {seen} of ours; with a line {lined}; letters of options a product {letters / max(1, seen):.0f}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--options", action="store_true", help="what the cards would say of sizes and colours in stock")
    parser.add_argument("--shop", action="append", default=[])
    parser.add_argument("--sample", type=int, default=SAMPLE)
    parser.add_argument("--every", action="store_true")
    parser.add_argument("--names", action="store_true", help="each shop's name beside the one its own site gives itself")
    parser.add_argument("--html", default="", help="print the page's own code around this text")
    parser.add_argument("--all", action="store_true", help="products whose page says the feed's price too")
    args = parser.parse_args()
    from picwise_checks import bot_rows as B
    from picwise_checks import ledger as L

    wanted = {L.shop_name_key(name): name for name in args.shop}
    of_shop: dict[str, list] = {}
    clones = B.clones_switch().clones
    for number in range(1, clones + 1):
        # The files the night's preparation wrote for the bots: light beside the whole catalogue.
        with gzip.open(B.bot_file(CHECKS / L.CANDIDATES_NAME, number=number, clones=clones), "rt", encoding="utf-8") as handle:
            payload = json.load(handle)
        shown = set(payload["shown"])
        for values in payload["rows"]:
            if values[0] in shown and (args.every or args.names or args.options or L.shop_name_key(values[1]) in wanted):
                of_shop.setdefault(values[1], []).append(B.row_from_record(values))
        del payload, shown
    if args.options:
        options_of(of_shop)
        return 0
    if args.names:
        names_of(of_shop)
        return 0
    if args.every:
        every_shop(of_shop, args.sample)
        return 0
    book = L.load(CHECKS / L.LEDGER_NAME, shops=frozenset(of_shop))
    for shop, rows in sorted(of_shop.items()):
        apart = []
        for row in sorted(rows, key=lambda row: row.key):
            product = book.products.get(row.key)
            if product is not None and product.site_price and product.feed_price and product.site_price != product.feed_price:
                apart.append((row, product))
        print(f"== {shop}: {len(rows)} shown, {len(apart)} whose page said another price")
        if args.all:
            apart = [(row, book.products.get(row.key) or L.Product(shop=shop)) for row in sorted(rows, key=lambda row: row.key)]
        if not apart:
            continue
        chosen = [apart[round(place * (len(apart) - 1) / max(1, args.sample - 1))] for place in range(min(args.sample, len(apart)))]
        parts = urlsplit(chosen[0][0].address)
        if "awin" in parts.netloc or not parts.netloc:
            print("   no address of its own")
            continue
        robots = look.fetch(f"{parts.scheme}://{parts.netloc}/robots.txt", look.ROBOTS_BYTES)
        rules = look.robots_rules(robots.body.decode("utf-8", "replace"))[0] if robots.status == 200 else []
        if robots.status not in (200, 404, 410):
            print(f"   its robots.txt answered {robots.status or robots.error}: nothing asked")
            continue
        for row, product in chosen:
            parts = urlsplit(row.address)
            path = parts.path or "/"
            if not look.robots_allows(rules, path):
                print("   its robots.txt keeps this one from us")
                continue
            time.sleep(PAUSE)
            answer = look.fetch(row.address, 4 * 1024 * 1024)
            said = read(answer.body.decode("utf-8", "replace")) if answer.status == 200 else {}
            print(f"   shown £{row.price}, feed £{product.feed_price}, the bot read {product.site_price} ({product.tie}, {product.price_on}); the page answered {answer.status}")
            for name, value in said.items():
                if value and value != " ":
                    print(f"      {name}: {value}")
            if args.html and answer.status == 200:
                page = answer.body.decode("utf-8", "replace")
                for match in list(re.finditer(re.escape(args.html), page))[:3]:
                    around = page[max(0, match.start() - 700):match.end() + 200]
                    around = re.sub(r"(?:https?:)?//[^\s\"'<>]+", "(address)", around)
                    print("      html: " + " ".join(around.split()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
