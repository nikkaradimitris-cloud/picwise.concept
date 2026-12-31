"""Whether the pictures a page asks for only near the screen come in time, in the iPhone's engine and in Chrome: a read-only look (31/12/2026).
look_lazy.py [webkit] /path ...: scrolled as a finger does, a screen at a time; what is on the screen without its picture, and what never came."""
import base64
import site
import subprocess
import sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
sys.path.append(site.getusersitepackages())
from playwright.sync_api import sync_playwright  # noqa: E402

APPLE = "webkit" in sys.argv
sys.argv = [word for word in sys.argv if word != "webkit"]
if APPLE:
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "webkit"], check=True, stdout=subprocess.DEVNULL)
EMPTY = """() => [...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && !(i.complete && i.naturalWidth); })
    .map(i => (i.currentSrc || i.src).replace('https://picwise.subby.cloud', '').slice(-50) + ' ' + i.loading)"""
with sync_playwright() as play:
    browser = play.webkit.launch() if APPLE else play.chromium.launch(channel="chrome")
    number = 900
    for path in sys.argv[1:]:
        context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2,
                                      user_agent="Mozilla/5.0 (PicWise look; robot)", locale="en-GB")
        page = context.new_page()
        asked: list[str] = []
        failed: list[str] = []
        page.on("request", lambda request: asked.append(request.url) if request.resource_type == "image" else None)
        page.on("requestfailed", lambda request: failed.append(f"{request.url[-60:]} {request.failure}"))
        page.goto("https://picwise.subby.cloud" + path, wait_until="load", timeout=45000)
        page.wait_for_timeout(600)
        height = page.evaluate("document.documentElement.scrollHeight")
        print(f"Z|{'webkit' if APPLE else 'chrome'}|{path}|{height} high|{len(asked)} pictures asked for before any scrolling; behaviour {page.evaluate('getComputedStyle(document.documentElement).scrollBehavior')}")
        for at in range(0, height, 700):
            page.evaluate(f"window.scrollTo(0, {at})")
            page.wait_for_timeout(250)
            soon = page.evaluate(EMPTY)
            page.wait_for_timeout(900)
            late = page.evaluate(EMPTY)
            print(f"Z|at {at}|really at {page.evaluate('Math.round(scrollY)')}|{len(asked)} asked for|empty after 0.25 s: {len(soon)}|after 1.15 s: {len(late)} {late[:3]}")
            if at in (2100, 4200):
                number += 1
                text = base64.b64encode(page.screenshot(type="jpeg", quality=55)).decode()
                for start in range(0, len(text), 6000):
                    print(f"S|{number}|{text[start:start + 6000]}")
        print(f"Z|never came: {page.evaluate('[...document.images].filter(i => !(i.complete && i.naturalWidth)).length')} of {page.evaluate('document.images.length')}|failed {failed[:4]}")
        context.close()
    browser.close()
sys.exit(0)
