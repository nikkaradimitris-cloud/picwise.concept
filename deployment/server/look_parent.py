"""The pages of the owner's own domain beside PicWise: do they answer, what they are called, and do they lead to PicWise? A read-only look
(1/1/2027). look_parent.py HOST ... Titles, statuses and counts of links only. Always exits 0."""
import re
import sys
import urllib.request

AGENT = {"User-Agent": "Mozilla/5.0 (PicWise look; robot)"}
for host in sys.argv[1:]:
    for path in ("/", "/robots.txt", "/sitemap.xml"):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://{host}{path}", headers=AGENT), timeout=25) as answer:
                text = answer.read(400_000).decode("utf-8", "replace")
                title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
                links = re.findall(r'href="([^"]+)"', text)
                print(f"P|{host}{path}|{answer.status}|now at {answer.geturl()}|{len(text)}|{' '.join(title[1].split())[:120] if title else ''}|links {len(links)}, to picwise {sum('picwise' in link for link in links)}"
                      f"|noindex {'noindex' in text.lower()}|robots header {answer.headers.get('X-Robots-Tag') or '-'}")
                if path != "/":
                    print("   ", " / ".join(text.split("\n")[:8])[:300])
        except Exception as error:  # noqa: BLE001
            print(f"P|{host}{path}|{type(error).__name__}: {str(error)[:120]}")
