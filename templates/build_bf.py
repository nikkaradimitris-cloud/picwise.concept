"""PicWise social post: was Black Friday cheaper? (6 January 2027, in place of a second plain price check).

    python3 build_bf.py      # bf/black-friday-instagram.png and bf/black-friday-pinterest.png

The figures are those of the page (`data/black_friday_2026.json` of the site's repository: 22,471 products of 78 shops, each once
whatever its sizes; their lowest price from 27 to 30 November against 20 November). They do not go old.
"""
import asyncio
import importlib.util  # noqa: F401
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).parent
src = (HERE / "build.py").read_text().rsplit("asyncio.run(main())", 1)[0]
ns = {"__file__": str(HERE / "build.py"), "__name__": "first"}
exec(compile(src, "build.py", "exec"), ns)
header, BASE, FIT, SIZES = ns["header"], ns["BASE"], ns["FIT"], ns["SIZES"]
NAVY, GOLD, GREEN, WHITE = ns["NAVY"], ns["GOLD"], ns["GREEN"], ns["WHITE"]
PRODUCTS, SHOPS, LESS, MORE = 22471, 78, 4, 3
# A price tag, drawn once in a box of 24 x 24.
TAG = "M3 10.6V4.4C3 3.6 3.600 3 4.400 3h6.200c.700 0 1.400.300 1.900.800l7.900 7.900c1 1 1 2.600 0 3.600l-5.100 5.100c-1 1-2.600 1-3.600 0L3.800 12.500C3.300 12 3 11.300 3 10.600z"


def black_friday(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    pitch = 57 if pin else 58
    size = pitch * 0.84
    top = 552 if pin else 500
    tags = []
    for i in range(100):
        row, column = divmod(i, 10)
        colour = GREEN if i < LESS else GOLD if i >= 100 - MORE else "rgba(255,255,255,.26)"
        tags.append(f'<g transform="translate({m + column * pitch - 4:.1f} {top + row * pitch:.1f}) scale({size / 24:.4f})"><path d="{TAG}" fill="{colour}"/><circle cx="7.6" cy="7.6" r="1.7" fill="{NAVY}"/></g>')
    left = m + 10 * pitch + (24 if pin else 36)

    def said(at, number, words, colour, large):
        return (f'<div style="position:absolute;left:{left}px;top:{top + at:.0f}px;color:#fff">'
                f'<div style="font:800 {large}px/.92 \'Inter Display\';letter-spacing:-.04em;color:{colour};white-space:nowrap">{number}</div>'
                f'<div style="font:600 {35 if pin else 39}px/1.2 \'Inter\';letter-spacing:-.018em;margin-top:12px;white-space:nowrap">{words}</div></div>')

    body = f"""
    {header(WHITE)}
    <p style="top:{192 if pin else 158}px;color:{GOLD};font:700 34px/1 'Inter';letter-spacing:-.005em">UK price check, November 2026</p>
    <h1 data-fit="{inner}" data-max="{128 if pin else 118}" style="top:{258 if pin else 212}px;color:#fff">Was Black Friday<br>cheaper?</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(tags)}</svg>
    {said(-4, LESS, "in 100 cost less", GREEN, 168)}{said(214, MORE, "in 100 cost more", GOLD, 168)}{said(446, "The rest", "did not change", WHITE, 74 if pin else 80)}
    <p style="top:{top + 10 * pitch + (56 if pin else 34)}px;width:{inner}px;color:#fff;font:600 {40 if pin else 36}px/1.3 'Inter';letter-spacing:-.015em">The lowest price from Black Friday to Cyber Monday, against a week earlier.</p>
    <p class="small" style="bottom:{58 if pin else 48}px;width:{inner}px;color:rgba(255,255,255,.78);text-wrap:pretty">{PRODUCTS:,} products in {SHOPS} UK shops, 20 to 30 November 2026. Codes typed at the till not counted.{"<br>" if pin else " "}<b style="font-weight:700;color:#fff;white-space:nowrap">picwise.subby.cloud/uk-price-check</b></p>"""
    return NAVY, m, body


async def main():
    out = HERE / "bf"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for size, (w, h) in SIZES.items():
            page = await browser.new_page(viewport={"width": w, "height": h})
            back, m, body = black_friday(w, h)
            await page.set_content(f"<!doctype html><meta charset=utf-8><style>{BASE}</style><body style='--w:{w}px;--h:{h}px;--m:{m}px;background:{back}'>{body}</body>")
            await page.evaluate("document.fonts.ready")
            await page.evaluate(FIT)
            await page.screenshot(path=str(out / f"black-friday-{size}.png"))
        await browser.close()


asyncio.run(main())
