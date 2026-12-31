"""The live site used as a visitor uses it, by a real browser on GitHub's runner: a read-only look (31/12/2026). look_use.py list|walk
Nothing that leads to a shop is pressed. The pictures go into the log as text (JPEG, base64): S|<n>|<piece>. Always exits 0."""
import base64
import site
import subprocess
import sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
sys.path.append(site.getusersitepackages())
from playwright.sync_api import sync_playwright  # noqa: E402

SITE = "https://picwise.subby.cloud"
LIST = """() => [...document.querySelectorAll('button, summary, input, select, [role=button], [role=slider], dialog, a[href^="#"]')].map(e => {
  const r = e.getBoundingClientRect(); return [e.tagName.toLowerCase(), e.id, e.className && e.className.toString().slice(0, 60), e.type || '',
  (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 60), Math.round(r.width) + 'x' + Math.round(r.height)].join(' | '); })"""

with sync_playwright() as play:
    browser = play.chromium.launch(channel="chrome")
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=1,
                                  user_agent="Mozilla/5.0 (PicWise look; robot)", locale="en-GB", timezone_id="Europe/London")
    page = context.new_page()
    for path in ("/search?q=oak%20table", "/uk/oak-tables/"):
        page.goto(SITE + path, wait_until="load", timeout=45000)
        page.wait_for_timeout(800)
        print(f"== {path}")
        for line in page.evaluate(LIST):
            print("U|" + line)
    browser.close()
sys.exit(0)
