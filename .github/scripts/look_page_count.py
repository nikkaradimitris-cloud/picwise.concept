"""A read-only look at what a few of the live site's pages say of their count, as a visitor's browser receives them.

For the posts' look of the day (docs/PICWISE_DAILY_WORK.md, "The posts in batches": before a post goes out its count,
price and stock and the page it leads to are read again on the site). Each page asked once, under a name the site's
count of visitors leaves out ("PicWise look"); never a shop's link. Prints each page's status, its heading, the
sentences that state a count, and its first four cards' titles and prices.
"""
import html
import re
import sys
import urllib.request

SITE = "https://picwise.subby.cloud"


def ask(path: str) -> tuple[int, str]:
    request = urllib.request.Request(SITE + path, headers={"User-Agent": "PicWise look (read-only)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return answer.status, answer.read().decode("utf-8", "replace")
    except Exception as error:  # noqa: BLE001
        return 0, str(error)


def text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def main(paths: list[str]) -> int:
    for path in paths:
        status, page = ask(path)
        print(f"== {path}: status {status}")
        heading = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        print("heading:", text(heading.group(1)) if heading else "-")
        words = text(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S))
        counts = sorted(set(re.findall(r"[^.!?]{0,60}\b\d[\d,]*\s+(?:laptops?|products?|of\s+\d[\d,]*)\b[^.!?]{0,40}", words)))
        for line in counts[:8]:
            print("count:", line.strip())
        for card in re.findall(r'<article class="pw-card.*?</article>', page, re.S)[:4]:
            title = re.search(r'data-fav-title="([^"]*)"', card)
            price = re.search(r'data-fav-price="([^"]*)"', card)
            shop = re.search(r'data-fav-shop="([^"]*)"', card)
            print("card:", html.unescape(title.group(1)) if title else "-", "|", html.unescape(price.group(1)) if price else "-",
                  "|", html.unescape(shop.group(1)) if shop else "-")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
