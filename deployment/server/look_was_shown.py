"""How the shops' own pages show the higher price beside tonight's: a read-only look (31/12/2026), after `look_was_prices.py`.

    look_was_shown.py ROOT SAMPLE.json

`compare_at_price` is what a shop writes in its product's data; what a visitor reads is the page. Of up to three products of each
shop counted, the page is asked once, as the checks' bot asks it (its name, its robots.txt, one request at a time a shop, 3 seconds
apart), and the higher price is looked for in the text a visitor sees: crossed out or not, and the words beside it ("was", "RRP",
"regular price", "save"). Then the figures of the shops whose pages do show it, a maker's recommended price (RRP) apart: what the
site's page may tell (`FILE`). The public log says a shop's number and trade, never its name, an address or a product's title: of the
words beside a price only those of `WORDS` are printed. Always exits 0.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

WORDS = frozenset("""was rrp r.r.p srp msrp regular price prices sale save saving savings saved off now from compare compared at list original originally retail recommended
 unit tax vat inc included incl ex you old usual usually previous previously before discount discounted reduced clearance offer deal today only our per special final
 christmas winter january boxing day flash limited end ends""".split())
STRUCK = re.compile(r"line-through|strike|compare|(?:^|[-_ ])(?:was|old|regular|rrp|original|previous|crossed)(?:$|[-_ ])", re.I)
SKIPPED = frozenset(("script", "style", "template", "noscript", "svg", "head"))
VOID = frozenset("area base br col embed hr img input link meta source track wbr path use".split())


class Seen(HTMLParser):
    """The texts a visitor sees, each with the tags it stands in: (text, ((tag, its class and style), ...))."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[str, str]] = []
        self.texts: list[tuple[str, tuple]] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag not in VOID:
            held = dict(attrs)
            self.open.append((tag, " ".join(str(held.get(name) or "") for name in ("class", "style"))[:200]))

    def handle_endtag(self, tag: str) -> None:
        for at in range(len(self.open) - 1, -1, -1):
            if self.open[at][0] == tag:
                del self.open[at:]
                break

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if text and not any(tag in SKIPPED for tag, _said in self.open):
            self.texts.append((text, tuple(self.open)))


def written(pence: int) -> str:
    """An amount as a page may write it, for a regular expression."""
    pounds, rest = divmod(pence, 100)
    forms = {f"{pounds:,}.{rest:02d}", f"{pounds}.{rest:02d}"}
    if not rest:
        forms |= {f"{pounds:,}", str(pounds)}
    return r"(?<![\d.,])(?:" + "|".join(sorted(map(re.escape, forms), key=len, reverse=True)) + r")(?![\d]|[.,]\d)"


def shown(page: str, was: int) -> tuple[str, str, str]:
    """How a page shows an amount: "crossed out", "plain", "in its data only" or "not there"; the words beside it; its tags."""
    reader = Seen()
    try:
        reader.feed(page)
    except Exception:  # noqa: BLE001 - a page's broken mark-up: what was read so far
        pass
    amount, best = re.compile(written(was)), ("", "", "")
    for at, (text, tags) in enumerate(reader.texts):
        found = amount.search(text)
        if not found or "£" not in text[:found.start()][-4:] + "".join(one[0][-2:] for one in reader.texts[max(0, at - 1):at]) + text[found.end():][:4]:
            continue
        near = [f"{tag}.{said}" for tag, said in tags[-4:] if tag in ("s", "del", "strike") or STRUCK.search(said)]
        before = " ".join(one[0] for one in reader.texts[max(0, at - 5):at]) + " " + text[:found.start()]
        after = text[found.end():] + " " + " ".join(one[0] for one in reader.texts[at + 1:at + 5])
        words = " ".join(word if word == "[WAS]" or word.lower().strip(":()!.,£") in WORDS or re.fullmatch(r"[£\d.,%()-]+", word) else "·" for word in (before[-60:] + " [WAS] " + after[:45]).split())
        how = "crossed out" if near else "plain"
        if how == "crossed out" or not best[0]:
            best = (how, re.sub(r"(?:· )+·", "··", words), " ".join((near or [f"{tag}.{said}" for tag, said in tags[-1:]])[-1:])[:70])
        if how == "crossed out":
            break
    if best[0]:
        return best
    return ("in its data only" if amount.search(page) or re.search(rf"(?<!\d){was}(?!\d)", page) else "not there"), "", ""


RECOMMENDED = re.compile(r"(?:\brrp\b|r\.r\.p|\bmsrp\b|\bsrp\b|recommended)", re.I)


def fetch(url: str, limit: int, agent: str) -> tuple[int, bytes, str]:
    """One page as the checks' bot asks it, for the United Kingdom: a shop that sells abroad shows another money to a visitor from there."""
    parts = urlsplit(url)
    plain = urlunsplit((parts.scheme, parts.netloc, quote(unquote(parts.path), safe="/%:@!$&'()*+,;=~-._"), quote(unquote(parts.query), safe="=&%:@!$'()*+,;~-._/?"), ""))
    request = urllib.request.Request(plain, headers={"User-Agent": agent, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5", "Accept-Language": "en-GB,en;q=0.8", "Cookie": "localization=GB; cart_currency=GBP"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(limit), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        return error.code, b"", ""
    except Exception as error:  # noqa: BLE001 - no answer: told by its kind
        return 0, type(error).__name__.encode(), ""


def main(root: str, sample: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src"), str(Path(root) / "deployment" / "bot")]
    import shop_catalogue_test as look

    held = json.loads(Path(sample).read_text(encoding="utf-8"))
    shops = held["shops"]

    def ask(shop: dict) -> list[tuple[str, str]]:
        """What each page asked of a shop shows: ("was", "rrp", "not seen", "not asked"), and its line."""
        told, rules, name = [], [], f"shop {shop['number']}|{shop['trade']}"
        for at, (address, now, was) in enumerate(shop["pages"]):
            parts = urlsplit(address)
            if not at:
                status, body, _kind = fetch(f"{parts.scheme}://{parts.netloc}/robots.txt", 500 * 1024, look.USER_AGENT)
                if status == 200:
                    rules, _delay = look.robots_rules(body.decode("utf-8", "replace"))
                elif status not in (404, 410):
                    return [("not asked", f"{name}|robots.txt answered {status or body.decode()}: not asked")]
            if not look.robots_allows(rules, parts.path or "/"):
                told.append(("not asked", f"{name}|not allowed by its robots.txt"))
                continue
            time.sleep(3)
            status, body, _kind = fetch(address, 6 * 1024 * 1024, look.USER_AGENT)
            if status != 200:
                told.append(("not asked", f"{name}|answered {status or body.decode()}"))
                continue
            page = body.decode("utf-8", "replace")
            how, words, tag = shown(page, was)
            beside = words.split("[WAS]")
            near = " ".join((beside[0].split()[-5:] + beside[-1].split()[:3])) if words else ""
            seen = how == "crossed out" or (how == "plain" and re.search(r"original|was|regular|before|save|sale", near, re.I))
            verdict = "rrp" if seen and RECOMMENDED.search(near) else "was" if seen else "not seen"
            told.append((verdict, f"{name}|was {was / 100:.2f} now {now / 100:.2f}|{verdict}|{how}|{words}|{tag}|now: {shown(page, now)[0]}"))
        return told

    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(ask, shops))
    verdict_of = {}
    for shop, told in zip(shops, answers):
        for _verdict, line in told:
            print(line)
        said = Counter(verdict for verdict, _line in told)
        verdict_of[shop["number"]] = "rrp" if said["rrp"] else "was" if said["was"] else "not seen" if said["not seen"] else "not asked"
    print("the shops:", dict(Counter(verdict_of.values())), "| their products:", dict(Counter(verdict_of.get(line[0], "not asked") for line in held["products"])))

    def figures(lines: list) -> dict:
        by_shop: dict = {}
        for number, _slug, way, *_rest in lines:
            by_shop.setdefault(number, Counter())[way] += 1
        ways = Counter(line[2] for line in lines)
        claimed = sorted(100 * (was - now) / was for _number, _slug, _way, now, was, _first in lines)
        big = [count for count in by_shop.values() if sum(count.values()) >= 10]
        return {"products": len(lines), "shops": len(by_shop), "charged": ways["charged"], "between": ways["between"], "never_dearer": ways["never dearer"], "claimed": round(claimed[len(claimed) // 2]) if claimed else 0,
                "first_shop": max((sum(count.values()) for count in by_shop.values()), default=0), "shops_of_10": len(big), "shops_none_ever": sum(1 for count in big if not count["charged"])}

    for verdict in ("was", "rrp", "not seen", "not asked"):
        print("FIGURES", verdict, json.dumps(figures([line for line in held["products"] if verdict_of.get(line[0], "not asked") == verdict])))
    # Both the shops whose pages show the higher price crossed out and those that give it in their data alone (31/12/2026, an independent reading: left
    # out, one shop that had charged it for most of its own was not told of). A maker's recommended price stays out.
    told = [line for line in held["products"] if verdict_of.get(line[0]) in ("was", "not seen")]
    for slug in sorted({line[1] for line in told} - {""}):
        # For our own reading: in most departments one shop holds most of the products, so no line of these is ever shown.
        print(f"  {slug}: {json.dumps(figures([line for line in told if line[1] == slug]))}")
    at_one = Counter(line[0] for line in told if line[2] == "charged")
    kept = figures(told)
    # The page's own file, ready to be kept as it is (`data/was_prices_2027.json`, its `about` and `run` apart), and the letter's figures.
    print("FILE", json.dumps({
        "from": held["from"], "seen_by": max((line[5] for line in told), default=held["from"]), "now": held["now"], "products": kept["products"], "shops": kept["shops"],
        "shops_seen": len({line[0] for line in told if verdict_of.get(line[0]) == "was"}), "charged": kept["charged"], "charged_most_of_one": max(at_one.values(), default=0),
        "between": kept["between"], "never_dearer": kept["never_dearer"], "shops_of_10": kept["shops_of_10"], "shops_none_ever": kept["shops_none_ever"]}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:3]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
