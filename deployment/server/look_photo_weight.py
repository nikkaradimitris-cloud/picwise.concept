"""What the products' photos on the live site's pages weigh, by the host that keeps them, and what a width asked of
Shopify's image server saves. Prints hosts and sizes, never an address."""
import re
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SITE = "https://picwise.subby.cloud"
PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"


def read(url, accept="text/html"):
    request = urllib.request.Request(url, headers={"User-Agent": PHONE, "Accept": accept, "Referer": SITE + "/", "Sec-Fetch-Dest": "image", "Sec-Fetch-Mode": "no-cors",
                                                    "Sec-Fetch-Site": "cross-site"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return answer.read(), answer.headers.get("Content-Type", ""), answer.status


def size_of(data):
    """Width and height of a JPEG, PNG or WebP."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8 ":
            return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    if data[:2] == b"\xff\xd8":
        at = 2
        while at + 9 < len(data):
            if data[at] != 0xFF:
                at += 1
                continue
            marker = data[at + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(data[at + 7:at + 9], "big"), int.from_bytes(data[at + 5:at + 7], "big")
            at += 2 + int.from_bytes(data[at + 2:at + 4], "big") if marker not in (0xD8, 0x01) and not 0xD0 <= marker <= 0xD7 else 2
    return None


def at_width(url, width):
    parts = urlsplit(url)
    query = [(name, value) for name, value in parse_qsl(parts.query, keep_blank_values=True) if name not in ("width", "height")]
    return urlunsplit(parts._replace(query=urlencode([*query, ("width", str(width))])))


def shopify(url):
    parts = urlsplit(url)
    return parts.netloc == "cdn.shopify.com" or parts.path.startswith("/cdn/shop/")


def weigh(url):
    try:
        data, kind, _status = read(url, "image/webp,image/apng,image/*,*/*;q=0.8")
        return len(data), kind, size_of(data)
    except Exception as error:  # noqa: BLE001
        return 0, type(error).__name__, None


def main():
    found = defaultdict(list)
    for path in sys.argv[1:]:
        try:
            page = read(SITE + path)[0].decode("utf-8", "replace")
        except Exception as error:  # noqa: BLE001
            print(path, "not read:", type(error).__name__)
            continue
        for source in re.findall(r'<img[^>]+src="(https://[^"]+)"', page):
            url = unescape(source)
            host = "SHOPIFY " + urlsplit(url).netloc if shopify(url) else urlsplit(url).netloc
            if url not in found[host]:
                found[host].append(url)
    with ThreadPoolExecutor(6) as pool:
        for host, urls in sorted(found.items(), key=lambda item: -len(item[1])):
            some = urls[:14]
            weights = list(pool.map(weigh, some))
            good = [item for item in weights if item[0]]
            line = f"{host}: {len(urls)} photos; {len(good)} of {len(some)} read; {sum(item[0] for item in good) / max(1, len(good)) / 1024:.0f} KB each; "
            line += "sizes " + ", ".join(f"{item[2][0]}x{item[2][1]}" if item[2] else "?" for item in good[:8]) + "; " + ", ".join(sorted({item[1] for item in weights}))
            print(line)
            if host.startswith("SHOPIFY"):
                for width in (240, 480, 600, 800):
                    smaller = list(pool.map(weigh, [at_width(url, width) for url in some]))
                    good = [item for item in smaller if item[0]]
                    print(f"    width {width}: {len(good)} of {len(some)}; {sum(item[0] for item in good) / max(1, len(good)) / 1024:.0f} KB each; "
                          + ", ".join(f"{item[2][0]}x{item[2][1]}" if item[2] else "?" for item in good[:8]) + "; " + ", ".join(sorted({item[1] for item in smaller})))


if __name__ == "__main__":
    main()
