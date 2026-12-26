"""PicWise social posts, January 2027: two that do not go old (no price, no count of a day).

    python3 build_jan.py      # jan/<post>-instagram.png and jan/<post>-pinterest.png

Sizes of beds: Which?, Dreams and Silentnight give the same (read 26/12/2026). Tyre marks: Halfords,
Goodyear UK and National (read the same day): 91 is 615 kg, V is 240 km/h (149 mph).
"""
import asyncio, math
from pathlib import Path
from playwright.async_api import async_playwright
import importlib.util

HERE = Path(__file__).parent
src = (HERE / "build.py").read_text().rsplit("asyncio.run(main())", 1)[0]
ns = {"__file__": str(HERE / "build.py"), "__name__": "first"}
exec(compile(src, "build.py", "exec"), ns)
header, BASE, FIT = ns["header"], ns["BASE"], ns["FIT"]
CREAM, NAVY, BLUE, GOLD, GREEN, WHITE = (ns[k] for k in ("CREAM", "NAVY", "BLUE", "GOLD", "GREEN", "WHITE"))
SIZES = ns["SIZES"]

BEDS = [("Small single", "2ft 6in", 75, 190, "#ffffff", NAVY), ("Single", "3ft", 90, 190, "#fde6b0", NAVY), ("Small double", "4ft", 120, 190, GOLD, NAVY),
        ("Double", "4ft 6in", 135, 190, "#b9d2ff", NAVY), ("King size", "5ft", 150, 200, BLUE, WHITE), ("Super king", "6ft", 180, 200, NAVY, WHITE)]


def beds(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    scale = (inner - 8) / 180
    tall, gap = (126, 7) if pin else (112, 6)
    floor = 1268 if pin else 1130
    pea = 15
    y = floor - 2 * pea + 3
    shapes = [f'<rect x="{m}" y="{floor}" width="{inner}" height="5" rx="2.5" fill="{NAVY}" fill-opacity=".16"/>',
              f'<circle cx="{w / 2 + 118}" cy="{floor - pea}" r="{pea}" fill="#1d8a4e"/>']
    for name, feet, wide, long, fill, ink in reversed(BEDS):
        y -= tall
        bw = wide * scale
        x = (w - bw) / 2
        edge = f'stroke="{NAVY}" stroke-opacity=".22" stroke-width="2.5"' if fill == "#ffffff" else ""
        shapes.append(f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{tall}" rx="24" fill="{fill}" {edge}/>')
        for line in (13, tall - 13):
            shapes.append(f'<path d="M{x + 20:.1f} {y + line}H{x + bw - 20:.1f}" stroke="{ink}" stroke-opacity=".28" stroke-width="2.5" stroke-dasharray="9 7"/>')
        middle = y + tall / 2
        shapes.append(f'<text x="{w / 2}" y="{middle - 7}" text-anchor="middle" fill="{ink}" style="font:700 {33 if pin else 32}px Inter;letter-spacing:-.015em">{name}, {feet}</text>'
                      f'<text x="{w / 2}" y="{middle + 29}" text-anchor="middle" fill="{ink}" style="font:500 {29 if pin else 28}px Inter;letter-spacing:-.005em">{wide} × {long} cm</text>')
        y -= gap
    body = f"""
    {header(NAVY, ad=True)}
    <h1 data-fit="{inner}" data-max="{118 if pin else 112}" style="top:{176 if pin else 150}px;color:{NAVY}">UK bed sizes,<br>drawn to scale.</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(shapes)}</svg>
    <p style="top:{floor + (42 if pin else 30)}px;width:{inner}px;color:{NAVY};font:600 {34 if pin else 32}px/1.3 'Inter';letter-spacing:-.012em">Most European beds are 200 cm long and 90, 140 or&nbsp;160 cm wide. Measure your frame first.</p>
    <p class="small" style="bottom:{46 if pin else 40}px;color:#3d4f66;font-size:25px"><b style="font-weight:700;color:{NAVY}">picwise.subby.cloud</b>&ensp;Mattress width × length, widths drawn to scale</p>"""
    return CREAM, m, body


SKY, CORAL = "#8fbcff", "#ff9d7a"
MARKS = [("205", GOLD, "Width of the tyre, in millimetres"), ("55", SKY, "Height of the sidewall: 55% of the width"), ("R16", WHITE, "Radial tyre for a 16 inch wheel"),
         ("91", "#53d79a", "Load: up to 615 kg on each tyre"), ("V", CORAL, "Speed: up to 149 mph (240 km/h)")]


def tyre(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    cx, cy = w / 2, (-96 if pin else -130)
    out, rim = (844, 610) if pin else (820, 592)
    mid = (out + rim) / 2 + 6
    blocks = "".join(f'<rect x="{cx - 17}" y="{cy + out - 7}" width="34" height="26" rx="5" fill="#0a0d13" transform="rotate({a} {cx} {cy})"/>' for a in [x * 3.35 for x in range(-22, 23)])
    size = 116 if pin else 118
    r = mid + size * .36
    path = f"M{cx - r} {cy}A{r} {r} 0 0 0 {cx + r} {cy}"
    spans = (f'<tspan fill="{GOLD}">205</tspan><tspan fill="#8c97a8">/</tspan><tspan fill="{SKY}">55</tspan><tspan fill="{WHITE}" dx="26">R16</tspan>'
             f'<tspan fill="#53d79a" dx="26">91</tspan><tspan fill="{CORAL}">V</tspan>')
    art = (f'<svg style="position:absolute;inset:0" width="{w}" height="{h}"><defs><path id="arc" d="{path}"/></defs>{blocks}'
           f'<circle cx="{cx}" cy="{cy}" r="{out}" fill="#10141c"/><circle cx="{cx}" cy="{cy}" r="{out - 16}" fill="none" stroke="#2b3342" stroke-width="3"/>'
           f'<circle cx="{cx}" cy="{cy}" r="{rim + 16}" fill="none" stroke="#2b3342" stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="{rim}" fill="{BLUE}"/>'
           f'<text style="font:800 {size}px \'Inter Display\';letter-spacing:.01em" text-anchor="middle"><textPath href="#arc" startOffset="50%">{spans}</textPath></text></svg>')
    top, step = (824, 95) if pin else (756, 91)
    rows = ""
    for i, (mark, colour, words) in enumerate(MARKS):
        rows += (f'<div style="position:absolute;left:{m}px;top:{top + i * step}px;width:{inner}px;height:{step - 14}px;display:flex;align-items:center;gap:26px;color:{NAVY}">'
                 f'<span style="flex:none;width:138px;height:{step - 18}px;border-radius:20px;background:#10141c;color:{colour};font:800 46px/{step - 18}px \'Inter Display\';text-align:center">{mark}</span>'
                 f'<span style="font:600 {34 if pin else 35}px/1.2 Inter;letter-spacing:-.018em">{words}</span></div>')
    body = f"""
    {art}{header(WHITE, on_blue=True, ad=True)}
    <h1 style="left:0;right:0;text-align:center;top:{196 if pin else 168}px;color:#fff;font-size:{104 if pin else 104}px">How to read<br>a tyre</h1>
    {rows}
    <p style="top:{top + 5 * step + (24 if pin else 12)}px;width:{inner}px;color:{NAVY};font:500 {31 if pin else 29}px/1.35 'Inter';letter-spacing:-.01em">Buy the size in your handbook, or on the sticker by the driver’s&nbsp;door.{'<br>' if pin else ' '}<b style="font-weight:700">picwise.subby.cloud</b></p>"""
    return CREAM, m, body


POSTS = {"1-bed-sizes": beds, "2-read-a-tyre": tyre}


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
                await page.screenshot(path=str(HERE / "jan" / f"{name}-{size}.png"))
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
