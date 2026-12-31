"""The live site used as a visitor uses it, by a real browser on GitHub's runner: a read-only look (31/12/2026). look_use.py list|walk
Nothing that leads to a shop is pressed. The pictures go into the log as text (JPEG, base64): S|<n>|<piece>. Always exits 0."""
import base64
import site
import subprocess
import sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
sys.path.append(site.getusersitepackages())
from playwright.sync_api import sync_playwright  # noqa: E402

# With "webkit" among the words asked: the iPhone's own engine in place of Chrome, fetched for the run.
APPLE = "webkit" in sys.argv
sys.argv = [word for word in sys.argv if word != "webkit"]
if APPLE:
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "webkit"], check=True, stdout=subprocess.DEVNULL)
AGENT = "Mozilla/5.0 (iPhone; PicWise look; robot)" if APPLE else "Mozilla/5.0 (PicWise look; robot)"

SITE = "https://picwise.subby.cloud"
LIST = """() => [...document.querySelectorAll('button, summary, input, select, [role=button], [role=slider], dialog, a[href^="#"]')].map(e => {
  const r = e.getBoundingClientRect(); return [e.tagName.toLowerCase(), e.id, e.className && e.className.toString().slice(0, 60), e.type || '',
  (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 60), Math.round(r.width) + 'x' + Math.round(r.height)].join(' | '); })"""

CARDS = "document.querySelectorAll('.pw-product-image-wrap').length"


def shot(page, name, whole=False):
    picture = page.screenshot(type="jpeg", quality=55, full_page=whole)
    text = base64.b64encode(picture).decode()
    for start in range(0, len(text), 6000):
        print(f"S|{name}|{text[start:start + 6000]}")


def seen(page, selector, most=260):
    """The words of what is on the screen of the first visible one of these."""
    for one in page.query_selector_all(selector):
        if one.is_visible():
            return " ".join(one.inner_text().split())[:most]
    return "NOT SEEN"


def walk(browser, width, height):
    phone = width < 700
    context = browser.new_context(viewport={"width": width, "height": height}, is_mobile=phone, has_touch=phone, device_scale_factor=1,
                                  user_agent=AGENT, locale="en-GB", timezone_id="Europe/London")
    context.route("**/out/**", lambda route: route.abort())  # never a shop's link
    page = context.new_page()
    problems = []
    page.on("console", lambda message: problems.append(message.text[:200]) if message.type == "error" else None)
    page.on("pageerror", lambda error: problems.append("SCRIPT " + str(error)[:200]))
    press = (lambda one: one.tap()) if phone else (lambda one: one.click())
    number = [width * 100]

    def step(name, act, picture=True):
        try:
            said = act()
        except Exception as error:  # noqa: BLE001
            said = f"FAILED {type(error).__name__}: {' '.join(str(error).split())[:220]}"
        page.wait_for_timeout(500)
        print(f"W|{width}|{name}|{page.url.replace(SITE, '')}|{said}" + (f"|errors {problems}" if problems else ""))
        problems.clear()
        if picture:
            number[0] += 1
            shot(page, number[0])

    def search():
        page.goto(SITE + "/", wait_until="load", timeout=45000)
        page.fill(".pw-search-input", "oak table")
        press(page.locator(".pw-search-button").first)
        page.wait_for_url("**/search**", timeout=30000)
        page.wait_for_load_state("load")
        return f"{page.evaluate(CARDS)} cards; {page.title()}"

    def history_of_price():
        press(page.locator("summary.pw-ph-chip").first)
        page.wait_for_timeout(400)
        return seen(page, "details[open]", 400)

    def photo():
        press(page.locator(".pw-zoomable").first)
        page.wait_for_timeout(700)
        said = page.evaluate("[...document.querySelectorAll('dialog[open], [aria-modal=true]')].filter(e => e.getBoundingClientRect().width).map(e => e.className + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height)).join('; ')")
        shot(page, number[0] + 500)
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        still = page.evaluate("[...document.querySelectorAll('dialog[open], [aria-modal=true]')].filter(e => e.getBoundingClientRect().width).length")
        return f"opened: {said or 'NOTHING'}; still open after Escape: {still}"

    def favourite():
        press(page.locator("button.pw-fav").first)
        page.wait_for_timeout(300)
        held = page.locator("button.pw-fav").first.get_attribute("aria-pressed")
        press(page.locator("#pw-favourites-button"))
        page.wait_for_timeout(500)
        return f"pressed {held}; panel: " + seen(page, "#pw-favourites-panel, .pw-panel", 300)

    def close_panel():
        for one in page.query_selector_all(".pw-panel-close"):
            if one.is_visible():
                one.tap() if phone else one.click()
                break
        page.wait_for_timeout(300)
        return "still open: " + str(sum(one.is_visible() for one in page.query_selector_all(".pw-panel-close")))

    def price():
        before = seen(page, ".pw-pricebar, form.pw-pricebar-form", 120)
        bar = page.locator("#pw-pricebar-range-max")
        bar.focus()
        for _ in range(12):
            page.keyboard.press("ArrowLeft")
        page.keyboard.press("Tab")
        page.wait_for_timeout(2500)
        return f"{before} -> {seen(page, '.pw-pricebar, form.pw-pricebar-form', 160)}; {page.evaluate(CARDS)} cards"

    def more():
        page.goto(SITE + "/search?q=oak%20table", wait_until="load", timeout=45000)
        press(page.locator("a:text-is('More'), button:text-is('More')").first)
        page.wait_for_timeout(2500)
        return f"{page.evaluate(CARDS)} cards; at {page.evaluate('Math.round(scrollY)')} of {page.evaluate('document.documentElement.scrollHeight')}"

    def searches_kept():
        press(page.locator("#pw-history-button"))
        page.wait_for_timeout(500)
        return seen(page, "#pw-history-panel, .pw-panel", 300)

    def about():
        press(page.locator("#pw-info-button"))
        page.wait_for_timeout(700)
        return seen(page, "[aria-modal=true], dialog[open], .pw-info-panel, main", 200)

    def list_of_a_kind():
        page.goto(SITE + "/uk/oak-tables/", wait_until="load", timeout=45000)
        press(page.locator("a:has-text('See all 1')").first)
        page.wait_for_timeout(900)
        return f"at {page.evaluate('Math.round(scrollY)')}; first on the screen: " + str(page.evaluate("(document.elementFromPoint(innerWidth / 2, 120) || {}).textContent || ''"))[:80]

    def next_page():
        press(page.locator("a:text-is('Next')").first)
        page.wait_for_load_state("load")
        return page.title() + "; " + seen(page, "h1", 80)

    def departments():
        press(page.locator("a:has-text('All departments'), button:has-text('All departments'), summary:has-text('All departments')").first)
        page.wait_for_timeout(1200)
        return page.title() + "; " + seen(page, "[aria-modal=true], dialog[open], .pw-hs-menu, main", 260)

    def nothing():
        page.goto(SITE + "/search?q=vr%20headset", wait_until="load", timeout=45000)
        press(page.locator("main a").first)
        page.wait_for_load_state("load")
        return "its first link led to " + page.title()

    step("a search from the home page", search)
    step("a price's thirty nights", history_of_price)
    step("a photo, larger", photo, False)
    step("a favourite kept and read", favourite)
    step("the panel closed", close_panel, False)
    step("the price bar moved", price)
    step("More", more)
    step("the searches kept", searches_kept)
    step("the panel closed", close_panel, False)
    step("What is PicWise?", about)
    step("See all on a kind's page", list_of_a_kind)
    step("its next page", next_page, False)
    step("All departments", departments)
    step("a search that finds nothing", nothing, False)
    context.close()


def fingers(browser):
    """What a finger does that a mouse does not: the price bar dragged, the lists swiped, small things pressed near one another."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=1,
                                  user_agent=AGENT, locale="en-GB", timezone_id="Europe/London")
    context.route("**/out/**", lambda route: route.abort())
    page = context.new_page()
    touch = context.new_cdp_session(page)
    number = [700]

    def drag(x, y, to_x, to_y, steps=12):
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "radiusX": 12, "radiusY": 12}]})
        for step in range(1, steps + 1):
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [
                {"x": x + (to_x - x) * step / steps, "y": y + (to_y - y) * step / steps, "radiusX": 12, "radiusY": 12}]})
            page.wait_for_timeout(16)
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(1800)

    def told(name, said):
        number[0] += 1
        print(f"W|finger|{name}|{page.url.replace(SITE, '')}|{said}")
        shot(page, number[0])

    knobs = """() => ['#pw-pricebar-range', '#pw-pricebar-range-max'].map(one => { const e = document.querySelector(one), r = e.getBoundingClientRect();
        const share = (e.value - e.min) / (e.max - e.min); return {x: r.left + 24 + share * (r.width - 48), y: r.top + r.height / 2, value: e.value, min: e.min, max: e.max, left: r.left, width: r.width}; })"""
    page.goto(SITE + "/search?q=oak%20table", wait_until="load", timeout=45000)
    page.wait_for_timeout(700)
    low, high = page.evaluate(knobs)
    told("the bar as it stands", f"{low} {high}")
    drag(high["x"], high["y"], high["x"] - 110, high["y"])
    told("the right knob dragged left", seen(page, ".pw-pricebar", 120) + f"; {page.evaluate(CARDS)} cards; " + seen(page, "h1, .pw-results-title, .pw-result-heading", 120))
    low, high = page.evaluate(knobs)
    drag(low["x"], low["y"], low["x"] + 40, low["y"])
    told("the left knob dragged right", seen(page, ".pw-pricebar", 120) + f"; {page.evaluate(CARDS)} cards")
    low, high = page.evaluate(knobs)
    drag(high["x"], high["y"], high["x"] + 200, high["y"])
    told("the right knob back to its end", seen(page, ".pw-pricebar", 120) + f"; {page.evaluate(CARDS)} cards")
    # The page still scrolls when a finger goes up over the bar.
    page.goto(SITE + "/search?q=oak%20table", wait_until="load", timeout=45000)
    page.wait_for_timeout(500)
    low, high = page.evaluate(knobs)
    drag((low["x"] + high["x"]) / 2, low["y"], (low["x"] + high["x"]) / 2, low["y"] - 160)
    told("a swipe up over the bar", f"scrolled to {page.evaluate('Math.round(scrollY)')}; {page.url.replace(SITE, '')}")
    # The swiped rows of the home page and of a department.
    page.goto(SITE + "/", wait_until="load", timeout=45000)
    page.wait_for_timeout(500)
    rows = page.evaluate("""() => [...document.querySelectorAll('*')].filter(e => e.scrollWidth > e.clientWidth + 8 && ['auto', 'scroll'].includes(getComputedStyle(e).overflowX))
        .map(e => e.className.toString().slice(0, 40) + ' ' + e.clientWidth + '/' + e.scrollWidth)""")
    told("what is swiped on the home page", f"{rows}")
    # A tap in the middle of a card's photo, by a wide finger.
    page.goto(SITE + "/uk/oak-tables/", wait_until="load", timeout=45000)
    page.wait_for_timeout(700)
    box = page.locator(".pw-zoomable").first.bounding_box()
    touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box["x"] + 48, "y": box["y"] + 48, "radiusX": 16, "radiusY": 16}]})
    touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(700)
    told("a tap in the middle of a photo", "the photo opened" if page.evaluate("!!document.querySelector('.pw-viewer:not([hidden])')") else "the photo did not open; the heart " + str(page.locator(".pw-fav").first.get_attribute("aria-pressed")))
    context.close()


def lists(browser):
    """What the browser keeps for its visitor: the searches, once asked for, and the favourites; and that they are there the next time."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=1,
                                  user_agent=AGENT, locale="en-GB", timezone_id="Europe/London")
    context.route("**/out/**", lambda route: route.abort())
    page = context.new_page()
    problems = []
    page.on("pageerror", lambda error: problems.append(str(error)[:160]))

    def go(path):
        page.goto(SITE + path, wait_until="load", timeout=45000)
        page.wait_for_timeout(600)

    def open_list(which):
        page.locator(which).tap()
        page.wait_for_timeout(500)
        return seen(page, ".pw-panel:not([hidden])", 420)

    def told(name, said):
        print(f"W|lists|{name}|{page.url.replace(SITE, '')}|{said}" + (f"|errors {problems}" if problems else ""))

    go("/search?q=oak%20table")
    told("the searches before they are asked for", open_list("#pw-history-button"))
    page.locator("button:has-text('Keep my searches')").first.tap()
    page.wait_for_timeout(500)
    told("asked for", seen(page, ".pw-panel:not([hidden])", 300))
    for query in ("lamp", "winter tyres"):
        go("/search?q=" + query.replace(" ", "%20"))
    told("after two more searches", open_list("#pw-history-button"))
    shot(page, 801)
    first = page.locator(".pw-panel:not([hidden]) a").first
    if first.count():
        first.tap()
        page.wait_for_load_state("load")
        page.wait_for_timeout(700)
        told("the first of them pressed", page.title())
    go("/uk/oak-tables/")
    hearts = page.locator("button.pw-fav")
    for number in (0, 2):
        box = hearts.nth(number).bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(300)
    told("two hearts pressed", str([hearts.nth(number).get_attribute("aria-pressed") for number in range(4)]))
    told("the favourites", open_list("#pw-favourites-button"))
    shot(page, 802)
    page.locator(".pw-panel:not([hidden]) button:has-text('Remove')").first.tap()
    page.wait_for_timeout(400)
    told("one removed", seen(page, ".pw-panel:not([hidden])", 300))
    again = context.new_page()
    again.goto(SITE + "/", wait_until="load", timeout=45000)
    again.wait_for_timeout(600)
    print("W|lists|the next page in the same browser|/|favourites " + str(again.evaluate("(document.getElementById('pw-favourites-count') || {}).textContent")))
    go("/")
    told("the searches from the home page", open_list("#pw-history-button"))
    clear = page.locator(".pw-panel:not([hidden]) button:has-text('Clear')").first
    if clear.count():
        clear.tap()
        page.wait_for_timeout(400)
        told("cleared", seen(page, ".pw-panel:not([hidden])", 300))
    context.close()


with sync_playwright() as play:
    browser = play.webkit.launch() if APPLE else play.chromium.launch(channel="chrome")
    if sys.argv[1:] == ["fingers"]:
        fingers(browser)
    elif sys.argv[1:] == ["lists"]:
        lists(browser)
    elif sys.argv[1:] == ["walk"]:
        walk(browser, 390, 844)
        walk(browser, 1280, 900)
    else:
        page = browser.new_page()
        for path in ("/search?q=oak%20table", "/uk/oak-tables/"):
            page.goto(SITE + path, wait_until="load", timeout=45000)
            page.wait_for_timeout(800)
            print(f"== {path}")
            for line in page.evaluate(LIST):
                print("U|" + line)
    browser.close()
sys.exit(0)
