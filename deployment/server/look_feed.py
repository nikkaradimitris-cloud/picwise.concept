"""The feed Google's hub is told of, as it stands on the live site, and the titles of the pages named: a read-only look (31/12/2026).
look_feed.py [/uk/furniture/ ...]: how many entries, the first ones, whether each entry's page answers and is one a search engine may keep,
then the title and the description of each page named. Always exits 0."""
import concurrent.futures
import html
import re
import sys
import urllib.request

SITE = "https://picwise.subby.cloud"


def read(path: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "Mozilla/5.0 (PicWise look; robot)"}), timeout=40) as answer:
            return answer.status, answer.read().decode("utf-8", "replace")
    except Exception as error:  # noqa: BLE001
        return getattr(error, "code", 0) or 0, type(error).__name__


status, feed = read("/new-pages.xml")
entries = re.findall(r"<entry\b.*?</entry>", feed, re.S)
paths = [html.unescape(found.group(1)).replace(SITE, "") for entry in entries if (found := re.search(r'<link[^>]*href="([^"]+)"', entry))]
print(f"F|/new-pages.xml|{status}|{len(entries)} entries|{len(feed) // 1024} KB|different {len(set(paths))}")
for entry in entries[:8]:
    print("  " + " | ".join(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", found)).split()) for found in re.findall(r"<(?:title|updated|published)\b.*?</(?:title|updated|published)>", entry, re.S)))
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    answers = list(pool.map(read, paths))
closed = [path for path, (one, page) in zip(paths, answers) if one != 200 or "noindex" in page[:6000]]
print(f"F|of the feed's pages {sum(one == 200 for one, _ in answers)} of {len(paths)} answer 200; closed or missing: {closed or 'none'}")
print("F|" + " ".join(path.replace("/uk/", "").strip("/") or "/" for path in paths))
for path in sys.argv[1:]:
    one, page = read(path)
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    said = re.search(r'<meta name="description" content="([^"]*)"', page)
    print(f"T|{path}|{one}|{html.unescape(title.group(1)) if title else ''}|{html.unescape(said.group(1)) if said else ''}")
sys.exit(0)
