"""PicWise social posts: the campaign "You need one." and the price check.

Every number is real and read the same day: the count of a search from its page on the live
site, the price notes ("price notes: N down, N up") and the products and shops from the day's
server-health.yml log. A product shown is from a shop the account is joined to at Awin.

    python3 build.py        # out/<post>-instagram.png and out/<post>-pinterest.png

Beside it: laptop.svg (assets/home/art/laptop.svg of the repo, its shadow raised to cy=168) and
chair.png (the shop's own photo, 992 x 992). Fonts: Inter and Inter Display, installed.
"""
import asyncio, base64, math
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
SIZES = {"instagram": (1080, 1350), "pinterest": (1000, 1500)}
DAY = "25 Dec 2026"
LAPTOPS, CHAIRS = 297, 24
UP, DOWN, WHOLE, SHOPS = 4933, 3465, 80080, 101
CREAM, NAVY, BLUE, GOLD, GREEN, WHITE = "#f8f5ef", "#0f2442", "#1f5fd6", "#f9bd3b", "#35c07f", "#ffffff"


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode((HERE / path).read_bytes()).decode()


MARK = ('<svg class="mark" viewBox="0 0 34 34"><defs><linearGradient id="g" x1="0.33" y1="0" x2="0.67" y2="1">'
        '<stop offset="0" stop-color="#30a0ff"/><stop offset="0.7" stop-color="#1f6cff"/></linearGradient></defs>'
        '<rect width="34" height="34" rx="11" fill="{fill}"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" '
        'stroke="{ink}" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="{ink}"/></svg>')


def header(ink, *, on_blue=False, ad=False):
    mark = MARK.format(fill="#fff" if on_blue else "url(#g)", ink=BLUE if on_blue else "#fff")
    tag = '<span class="ad">Ad</span>' if ad else ""
    return f'<header style="color:{ink}">{mark}<b>picwise</b>{tag}</header>'


BASE = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:var(--w);height:var(--h);overflow:hidden;font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased;
     font-feature-settings:'tnum' 0;position:relative}
header{position:absolute;left:var(--m);right:var(--m);top:60px;height:60px;display:flex;align-items:center;gap:16px}
header b{font:800 42px/1 'Inter Display';letter-spacing:-.025em}
.mark{width:58px;height:58px}
.ad{margin-left:auto;font:600 27px/1 'Inter';padding:9px 16px 10px;border:2px solid currentColor;border-radius:999px;opacity:.86}
h1{position:absolute;left:var(--m);font-family:'Inter Display';font-weight:800;letter-spacing:-.033em;line-height:1;white-space:nowrap}
p{position:absolute;left:var(--m);text-wrap:balance}
.small{font-size:27px;line-height:1.4}
"""

LAPTOP = '<rect x="4" y="0" width="16" height="11" rx="1.8"/><path d="M0 13h24l-2 4H2z"/>'
CHAIR = ('<rect x="6.5" y="0" width="11" height="10.5" rx="3"/><rect x="4" y="12" width="16" height="4" rx="2"/>'
         '<rect x="11" y="16" width="2" height="4"/><path d="M12 19.4 5 23.2M12 19.4l7 3.8M12 19.4v4" fill="none" '
         'stroke="currentColor" stroke-width="2" stroke-linecap="round"/>')


def field(count, columns, width, glyph, box, chosen, *, faint, pick, scale=1.0):
    """`count` small glyphs in rows of `columns`; exactly `count` are drawn, one of them picked."""
    pitch = width / columns
    size = pitch * 0.74
    out = []
    centre = (0, 0)
    for i in range(count):
        col, row = i % columns, i // columns
        x, y = col * pitch + (pitch - size) / 2, row * pitch + (pitch - size * box[1] / box[0]) / 2
        if i == chosen:
            centre = (x + size / 2, y + size * box[1] / box[0] / 2)
            continue
        out.append(f'<g transform="translate({x:.2f} {y:.2f}) scale({size / box[0]:.4f})" fill="{faint}" color="{faint}">{glyph}</g>')
    big = size * scale
    out.append(f'<g transform="translate({centre[0] - big / 2:.2f} {centre[1] - big * box[1] / box[0] / 2:.2f}) '
               f'scale({big / box[0]:.4f})" fill="{pick}" color="{pick}">{glyph}</g>')
    rows = -(-count // columns)
    return "".join(out), centre, rows * pitch


def laptops(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    top = 540 if pin else 486
    marks, centre, tall = field(LAPTOPS, 27, inner, LAPTOP, (24, 17), 27 * 7 + 20, faint="rgba(255,255,255,.36)", pick=GOLD, scale=1.5)
    cx, cy = m + centre[0], top + centre[1]
    r = 216 if pin else 204
    dx, dy = w - m - r + 22, (1212 if pin else 1080)
    d = math.hypot(dx - cx, dy - cy)
    a = math.atan2(dy - cy, dx - cx)
    r0 = 26
    b = math.acos((r - r0) / d)
    pts = []
    for s in (1, -1):
        t = a + s * (math.pi - b)
        pts.append(((cx + r0 * math.cos(t), cy + r0 * math.sin(t)), (dx + r * math.cos(t), dy + r * math.sin(t))))
    beam = (f'<path d="M{pts[0][0][0]:.1f} {pts[0][0][1]:.1f}L{pts[0][1][0]:.1f} {pts[0][1][1]:.1f}'
            f'L{pts[1][1][0]:.1f} {pts[1][1][1]:.1f}L{pts[1][0][0]:.1f} {pts[1][0][1]:.1f}Z" fill="{GOLD}" fill-opacity=".20"/>')
    art = r * 1.62
    svg = (f'<svg style="position:absolute;inset:0" width="{w}" height="{h}">'
           f'<g transform="translate({m} {top})">{marks}</g>{beam}'
           f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r0}" fill="none" stroke="{GOLD}" stroke-width="4"/>'
           f'<circle cx="{dx}" cy="{dy}" r="{r}" fill="{GOLD}"/>'
           f'<image href="{data_uri("laptop.svg", "image/svg+xml")}" x="{dx - art / 2}" y="{dy - art / 2 - 10}" width="{art}" height="{art}"/></svg>')
    body = f"""
    {svg}{header(WHITE, on_blue=True, ad=True)}
    <h1 data-fit="{inner}" data-max="140" style="top:{176 if pin else 164}px;color:#fff">{LAPTOPS} laptops.<br>You need <span style="color:{GOLD}">one.</span></h1>
    <p style="top:{1010 if pin else 912}px;width:{470 if pin else 480}px;color:#fff;font:600 44px/1.28 'Inter';letter-spacing:-.015em">PicWise shows you four and recommends one.</p>
    <p style="top:{1200 if pin else 1100}px;width:{300 if pin else 460}px;color:#fff;font:500 38px/1.32 'Inter';letter-spacing:-.01em">Nobody pays to&nbsp;be&nbsp;first.</p>
    <p class="small" style="bottom:64px;color:rgba(255,255,255,.9)"><b style="font-weight:700">picwise.subby.cloud</b><br>{'Laptops in stock<br>on PicWise, ' + DAY if pin else 'Laptops in stock on PicWise, ' + DAY}</p>"""
    return BLUE, m, body


def prices(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    up, down, whole = UP, DOWN, WHOLE
    y1, y2 = (616, 850) if pin else (548, 776)
    def row(y, sign, value, words, colour):
        width = inner * value / up
        return f"""<div style="position:absolute;left:{m}px;top:{y}px;width:{inner}px;color:#fff">
        <div style="display:flex;align-items:baseline;gap:22px"><svg width="54" height="50" viewBox="0 0 54 50"><path d="{'M27 3 51 47H3z' if sign > 0 else 'M27 47 3 3h48z'}" fill="{colour}"/></svg>
        <span style="font:800 124px/1 'Inter Display';letter-spacing:-.03em">{value:,}</span><span style="font:600 46px/1 'Inter';letter-spacing:-.015em">{words}</span></div>
        <div style="margin-top:20px;height:36px;width:{width:.1f}px;background:{colour};border-radius:0 6px 6px 0"></div></div>"""
    body = f"""
    {header(WHITE)}
    <h1 data-fit="{inner}" data-max="128" style="top:{250 if pin else 216}px;color:#fff">More prices went<br>up than down.</h1>
    <p style="top:{186 if pin else 160}px;color:{GOLD};font:700 34px/1 'Inter';letter-spacing:-.005em">Christmas price check, last 30 nights</p>
    {row(y1, 1, up, "went up", GOLD)}{row(y2, -1, down, "came down", GREEN)}
    <p style="top:{1090 if pin else 1012}px;width:{inner}px;color:#fff;font:600 44px/1.3 'Inter';letter-spacing:-.015em">See a sale tag? Check the last 30 nights first. PicWise shows them on every product.</p>
    <p class="small" style="bottom:60px;width:{inner}px;color:rgba(255,255,255,.78);text-wrap:pretty">{whole:,} products in {SHOPS} UK shops, {DAY}. Each price compared with the last one its shop kept for 7 nights or more. <b style="font-weight:700;color:#fff">picwise.subby.cloud</b></p>"""
    return NAVY, m, body


def chairs(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    left, top = (400, 596) if pin else (430, 512)
    pw, ph = w - left, h - top
    s = ph / 992
    centre = (284 + 808) / 2 * s
    x = -max(centre - pw / 2, 186 * s)
    marks, _, tall = field(CHAIRS, 24, inner, CHAIR, (24, 25), 17, faint="#b9b3a6", pick=BLUE, scale=1.36)
    row = 476 if pin else 424
    body = f"""
    <div style="position:absolute;left:{left}px;top:{top}px;width:{pw}px;height:{ph}px;overflow:hidden;border-radius:44px 0 0 0">
      <img src="{data_uri('chair.png', 'image/png')}" style="position:absolute;left:{x:.1f}px;top:0;width:{992 * s:.1f}px;height:{992 * s:.1f}px"></div>
    {header(NAVY, ad=True)}
    <h1 data-fit="{inner}" data-max="122" style="top:{182 if pin else 162}px;color:{NAVY}">{CHAIRS} office chairs.<br>You need <span style="color:{BLUE}">one.</span></h1>
    <svg style="position:absolute;left:{m}px;top:{row}px" width="{inner}" height="{tall + 12:.0f}" overflow="visible">{marks}</svg>
    <div style="position:absolute;left:{m}px;top:{top + (70 if pin else 44)}px;width:{left - m - 26}px;color:{NAVY}">
      <div style="display:inline-block;background:{GOLD};border-radius:999px;font:700 28px/1 'Inter';padding:13px 18px 14px;letter-spacing:-.01em;white-space:nowrap">★ Recommended</div>
      <div style="font:800 {90 if pin else 96}px/1 'Inter Display';letter-spacing:-.035em;margin-top:34px">£58.99</div>
      <div style="font:600 {35 if pin else 37}px/1.24 'Inter';letter-spacing:-.018em;margin-top:26px;white-space:nowrap">White mesh-back<br>swivel chair</div>
      <div style="font:500 32px/1.32 'Inter';letter-spacing:-.01em;margin-top:22px;color:#3d4f66">In stock at<br>Living and Home</div>
      <div style="font:500 32px/1.32 'Inter';letter-spacing:-.01em;margin-top:14px;color:#3d4f66">6th cheapest of&nbsp;{CHAIRS}</div>
    </div>
    <p class="small" style="bottom:64px;width:{left - m - 20}px;color:#3d4f66"><b style="font-weight:700;color:{NAVY}">picwise.subby.cloud</b><br>Price checked<br>{DAY}</p>"""
    return CREAM, m, body


POSTS = {"1-prices": prices, "2-laptops": laptops, "3-office-chair": chairs}
FIT = """for(const e of document.querySelectorAll('[data-fit]')){let s=+e.dataset.max;e.style.fontSize=s+'px';
while(e.scrollWidth>+e.dataset.fit&&s>40){s-=1;e.style.fontSize=s+'px'}}"""


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for size, (w, h) in SIZES.items():
            page = await browser.new_page(viewport={"width": w, "height": h})
            for name, draw in POSTS.items():
                back, m, body = draw(w, h)
                await page.set_content(f"<!doctype html><meta charset=utf-8><style>{BASE}</style>"
                                       f"<body style='--w:{w}px;--h:{h}px;--m:{m}px;background:{back}'>{body}</body>")
                await page.evaluate("document.fonts.ready")
                await page.evaluate(FIT)
                await page.screenshot(path=str(HERE / "out" / f"{name}-{size}.png"))
        await browser.close()

asyncio.run(main())
