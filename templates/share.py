"""What a shared link of PicWise shows (og:image), 1200 x 630: one picture for the site and one for each department with pages.

    python3 share.py        # share/<name>.png
"""
import asyncio, base64, sys
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
ART = Path("/home/claude/r3/assets/home/art")
BLUE, GOLD, WHITE, NAVY = "#1f5fd6", "#f9bd3b", "#ffffff", "#0f2442"
MARK = ('<svg width="56" height="56" viewBox="0 0 34 34"><rect width="34" height="34" rx="11" fill="#fff"/>'
        f'<path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="{BLUE}" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="{BLUE}"/></svg>')
LINE = "In stock at UK shops, cheapest first. One Recommended, never by&nbsp;commission."
DEPARTMENTS = {
    "furniture": ("Furniture", "sofa"), "lighting": ("Lighting", "lamp"), "car-tyres": ("Car tyres", "tyre"),
    "computers": ("Computers<br>&amp; tech", "laptop"), "jewellery-watches": ("Jewellery<br>&amp; watches", "watch"),
    "perfume": ("Perfume", "perfume"), "sports": ("Sports", "dumbbell"),
}


def art(name):
    return "data:image/svg+xml;base64," + base64.b64encode((ART / f"{name}.svg").read_bytes()).decode()


def page(title, picture, line=LINE):
    return f"""<!doctype html><meta charset=utf-8><style>
*{{box-sizing:border-box;margin:0;padding:0}}body{{width:1200px;height:630px;overflow:hidden;background:{BLUE};color:#fff;font-family:Inter,sans-serif;position:relative;-webkit-font-smoothing:antialiased}}
header{{position:absolute;left:72px;top:60px;display:flex;align-items:center;gap:15px;font:800 41px/1 'Inter Display';letter-spacing:-.025em}}
h1{{position:absolute;left:72px;bottom:236px;font:800 96px/1 'Inter Display';letter-spacing:-.033em}}
p{{position:absolute;left:72px;top:420px;width:560px;font:500 35px/1.36 Inter;letter-spacing:-.012em}}
</style><header>{MARK}picwise</header><h1>{title}</h1><p>{line}</p>{picture}"""


def one(name):
    r = 224
    # The lamp and the perfume are gold themselves.
    back = "#f8f5ef" if name in ("lamp", "perfume") else GOLD
    return (f'<svg style="position:absolute;right:64px;top:{315 - r}px" width="{2 * r}" height="{2 * r}"><circle cx="{r}" cy="{r}" r="{r}" fill="{back}"/>'
            f'<image href="{art(name)}" x="{r * .2}" y="{r * .18}" width="{r * 1.6}" height="{r * 1.6}"/></svg>')


def four():
    size, gap = 206, 20
    tiles = ""
    for place, name in enumerate(("laptop", "sofa", "watch", "kettle")):
        x, y = (place % 2) * (size + gap), (place // 2) * (size + gap)
        chosen = place == 1
        tiles += (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="30" fill="{GOLD if chosen else "#ffffff"}"/>'
                  f'<image href="{art(name)}" x="{x + 23}" y="{y + 20}" width="{size - 46}" height="{size - 46}"/>')
    whole = 2 * size + gap
    return f'<svg style="position:absolute;right:72px;top:{(630 - whole) // 2}px" width="{whole}" height="{whole}">{tiles}</svg>'


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        tab = await browser.new_page(viewport={"width": 1200, "height": 630})
        drawn = {"site": page("Four choices.<br>One pick.", four(), "In stock at UK shops, cheapest first. The Recommended is never chosen by&nbsp;commission.")}
        drawn.update({name: page(title, one(picture)) for name, (title, picture) in DEPARTMENTS.items()})
        for name, html in drawn.items():
            await tab.set_content(html)
            await tab.evaluate("document.fonts.ready")
            await tab.screenshot(path=str(HERE / "share" / f"{name}.png"))
        await browser.close()

asyncio.run(main())
