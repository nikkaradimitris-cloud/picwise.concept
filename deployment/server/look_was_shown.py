"""How the shops' own pages show the higher price beside tonight's: a read-only look (31/12/2026), after `look_was_prices.py`.

    look_was_shown.py ROOT SAMPLE.json

`compare_at_price` is what a shop writes in its product's data; what a visitor reads is the page. Of up to three products of each
shop counted, the page is asked once, as the checks' bot asks it (its name, its robots.txt, one request at a time a shop, 3 seconds
apart), and the higher price is looked for in the text a visitor sees: crossed out or not, and the words beside it ("was", "RRP",
"regular price", "save"). The public log says a shop's number and trade, never its name, an address or a product's title: of the
words beside a price only those of `WORDS` are printed. Always exits 0.
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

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


def main(root: str, sample: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src"), str(Path(root) / "deployment" / "bot")]
    import shop_catalogue_test as look
    import shop_checks_bot as bot

    shops = json.loads(Path(sample).read_text(encoding="utf-8"))

    def ask(shop: dict) -> list[str]:
        lines, rules = [], []
        for at, (address, now, was) in enumerate(shop["pages"]):
            parts = urlsplit(address)
            if not at:
                robots = bot.fetch(f"{parts.scheme}://{parts.netloc}/robots.txt", 500 * 1024)
                if robots.status == 200:
                    rules, _delay = look.robots_rules(bot._text(robots))
                elif robots.status not in (404, 410):
                    return [f"shop {shop['number']}|{shop['trade']}|robots.txt answered {robots.status or robots.error}: not asked"]
            if not look.robots_allows(rules, parts.path or "/"):
                lines.append(f"shop {shop['number']}|{shop['trade']}|not allowed by its robots.txt")
                continue
            time.sleep(3)
            answer = bot.fetch(address, 6 * 1024 * 1024)
            if answer.status != 200:
                lines.append(f"shop {shop['number']}|{shop['trade']}|answered {answer.status or answer.error}")
                continue
            page = bot._text(answer)
            how, words, tag = shown(page, was)
            today = shown(page, now)[0]
            lines.append(f"shop {shop['number']}|{shop['trade']}|was {was / 100:.2f} now {now / 100:.2f}|{how}|{words}|{tag}|now: {today}")
        return lines

    with ThreadPoolExecutor(8) as pool:
        told = list(pool.map(ask, shops))
    ways, by_shop = Counter(), Counter()
    for shop, lines in zip(shops, told):
        for line in lines:
            print(line)
        hows = [line.split("|")[3] for line in lines if line.count("|") >= 6]
        ways.update(hows)
        by_shop[("crossed out" if "crossed out" in hows else "plain" if "plain" in hows else "in its data only" if "in its data only" in hows else "not there" if hows else "not read")] += 1
    print("FIGURES SHOWN", json.dumps({"pages": dict(ways), "shops": dict(by_shop)}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(*sys.argv[1:3]))
    except Exception as error:  # noqa: BLE001
        import traceback

        print("the look stopped:", type(error).__name__, error)
        print("".join(line for line in traceback.format_exc().splitlines(True) if "line" in line)[-1500:])
        sys.exit(0)
