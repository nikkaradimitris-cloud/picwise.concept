"""Pages of the live site as a phone and a computer draw them, whole: a read-only look (31/12/2026). look_shots.py 390:/uk/furniture/ 1280:/ ...
The pictures go into the log as text (JPEG, base64), a line a piece: S|<n>|<piece>. Nothing is pressed, no shop's page is asked. Always exits 0."""
import base64
import site
import subprocess
import sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
sys.path.append(site.getusersitepackages())  # made by this very install: the interpreter had not looked for it
from playwright.sync_api import sync_playwright  # noqa: E402

# With "webkit" among the words asked: the iPhone's own engine in place of Chrome, fetched for the run.
APPLE = "webkit" in sys.argv
sys.argv = [word for word in sys.argv if word != "webkit"]
if APPLE:
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "webkit"], check=True, stdout=subprocess.DEVNULL)
AGENT = "Mozilla/5.0 (iPhone; PicWise look; robot)" if APPLE else "Mozilla/5.0 (PicWise look; robot)"

with sync_playwright() as play:
    browser = play.webkit.launch() if APPLE else play.chromium.launch(channel="chrome")
    for number, asked in enumerate(sys.argv[1:]):
        width, path = asked.split(":", 1)
        phone = int(width) < 700
        context = browser.new_context(
            viewport={"width": int(width), "height": 844 if phone else 900}, is_mobile=phone, has_touch=phone, device_scale_factor=1,
            user_agent=AGENT, locale="en-GB", timezone_id="Europe/London",
        )
        page = context.new_page()
        problems: list[str] = []
        page.on("console", lambda message: problems.append(message.text[:160]) if message.type == "error" else None)
        page.on("pageerror", lambda error: problems.append(str(error)[:160]))
        try:
            answer = page.goto("https://picwise.subby.cloud" + path, wait_until="load", timeout=45000)
            height = page.evaluate("document.documentElement.scrollHeight")
            for at in range(0, height, 700):
                page.evaluate(f"window.scrollTo(0, {at})")
                page.wait_for_timeout(120)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(700)
            wide = page.evaluate("document.documentElement.scrollWidth")
            small = page.evaluate("""() => [...document.querySelectorAll('main a, main button')].filter(e => { const r = e.getBoundingClientRect();
                return r.width > 0 && r.height > 0 && r.height < 24 && !e.closest('p, td, th, li p'); }).slice(0, 12).map(e => (e.textContent || '').trim().slice(0, 40) + ' ' + Math.round(e.getBoundingClientRect().height))""")
            broken = page.evaluate("[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.alt.slice(0, 40)).slice(0, 10)")
            print(f"P|{number}|{asked}|{answer.status}|{height} high|{wide} wide{' WIDER THAN THE SCREEN' if wide > int(width) else ''}|small to press: {small}|pictures missing: {broken}|errors: {problems[:4]}")
            picture = page.screenshot(full_page=True, type="jpeg", quality=55, clip={"x": 0, "y": 0, "width": int(width), "height": min(height, 9000)})
            text = base64.b64encode(picture).decode()
            for start in range(0, len(text), 6000):
                print(f"S|{number}|{text[start:start + 6000]}")
        except Exception as error:  # noqa: BLE001
            print(f"P|{number}|{asked}|{type(error).__name__}: {str(error)[:200]}")
        context.close()
    browser.close()
sys.exit(0)
