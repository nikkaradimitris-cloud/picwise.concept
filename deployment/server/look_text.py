"""The words of a page of the live site as a reader sees them, whole: a read-only look (31/12/2026). look_text.py /uk-price-check ... Always exits 0."""
import html
import re
import sys
import time
import urllib.request

for path in sys.argv[1:]:
    try:
        with urllib.request.urlopen(urllib.request.Request("https://picwise.subby.cloud" + path, headers={"User-Agent": "Mozilla/5.0 (PicWise look; robot)"}), timeout=40) as answer:
            page = answer.read().decode("utf-8", "replace")
    except Exception as error:  # noqa: BLE001
        print(f"X|{path}|{type(error).__name__} {getattr(error, 'code', '')}")
        continue
    main = re.search(r"<main\b.*?</main>", page, re.S)
    words = re.sub(r"<(script|style|svg|template)\b.*?</\1>", " ", main.group(0) if main else page, flags=re.S)
    words = re.sub(r"</(?:h1|h2|h3|p|li|tr|table|section|header|ul|figcaption)>", "\n", words)
    lines = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", line)).split()) for line in words.split("\n")]
    print(f"X|{path}|{len(page) // 1024} KB")
    print("\n".join(f"  {line}" for line in lines if line))
    time.sleep(1)
sys.exit(0)
