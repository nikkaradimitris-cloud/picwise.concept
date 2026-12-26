"""PicWise's photo pins for Pinterest, 1000 x 1500: a room with the thing in it, one useful fact, the page it leads to.

    python3 build_pins.py        # pins/<name>.png

Photos: products of Living and Home, a shop the account is joined to at Awin, read from the day's list; in photos/, not kept
here. Every figure is a guide's on the page the pin leads to (`src/picwise_surface/page_guides.py`). No price: a pin stays
for years, a price for a night.
"""
import asyncio, base64
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
CREAM, NAVY, BLUE, GOLD, SOFT = "#f8f5ef", "#0f2442", "#1f5fd6", "#f9bd3b", "#4a5b73"
MARK = ('<svg width="46" height="46" viewBox="0 0 34 34"><defs><linearGradient id="g" x1="0.33" y1="0" x2="0.67" y2="1">'
        '<stop offset="0" stop-color="#30a0ff"/><stop offset="0.7" stop-color="#1f6cff"/></linearGradient></defs>'
        '<rect width="34" height="34" rx="11" fill="url(#g)"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="#fff" '
        'stroke-width="3"/><circle cx="24" cy="24" r="3" fill="#fff"/></svg>')
# name: (photo, where the photo's middle is across and down, in %, the fact, what it is of)
PINS = {
    "rattan-over-the-table": ("rattan-pendant-light-2", 50, 40, "60 to 80 cm above the table", "How high to hang a pendant light over a dining table"),
    "pendant-over-an-island": ("rattan-pendant-light-1", 50, 45, "75 to 90 cm above the worktop", "How high to hang a pendant light over a kitchen island"),
    "chandelier-over-the-table": ("crystal-chandelier-4", 50, 40, "Half to two thirds of the table", "How wide a chandelier suits a dining table"),
    "crystal-chandelier": ("crystal-chandelier-3", 45, 30, "Crystal chandeliers", "From UK shops, cheapest first"),
    "velvet-armchair": ("velvet-chair-3", 45, 50, "Velvet chairs", "From UK shops, cheapest first"),
    "rocking-chair": ("rocking-chair-2", 55, 50, "Rocking chairs", "From UK shops, cheapest first"),
    "bench-at-the-end-of-the-bed": ("storage-bench-3", 50, 60, "Storage at the end of the bed", "Storage benches from UK shops, cheapest first"),
    "bar-stool-height": ("bar-stool-3", 50, 55, "60 to 65 cm to the seat", "What height of bar stool suits a kitchen worktop of about 90 cm"),
    "office-chair": ("office-chair-9", 45, 50, "Top of the screen at eye level", "First check once your office chair is at your desk"),
    "floor-lamp": ("floor-lamp-6", 45, 45, "Old 60 W, now 800 lumens", "What to look for on the box of an LED bulb"),
    "boucle-chair": ("boucle-chair-1", 50, 55, "Bouclé chairs", "From UK shops, cheapest first"),
    "crystal-over-an-island": ("crystal-chandelier-7", 45, 45, "LED chandeliers", "From UK shops, cheapest first"),
}
FIT = """()=>{for(const h of document.querySelectorAll('h1')){let s=92;h.style.fontSize=s+'px';while(h.scrollWidth>h.clientWidth&&s>40){s-=1;h.style.fontSize=s+'px';}}}"""


def pin(photo, x, y, fact, of):
    data = base64.b64encode((HERE / "photos" / f"{photo}.jpg").read_bytes()).decode()
    question = of.startswith(("How", "What", "First"))
    top, bottom = (of, fact) if question else (fact, of)
    head = (f'<p class="of">{top}</p><h1>{bottom}</h1>' if question else f'<h1>{top}</h1><p class="of">{bottom}</p>')
    return f"""<!doctype html><meta charset=utf-8><style>
*{{box-sizing:border-box;margin:0;padding:0}}body{{width:1000px;height:1500px;overflow:hidden;background:{CREAM};color:{NAVY};font-family:Inter,sans-serif;-webkit-font-smoothing:antialiased;display:flex;flex-direction:column}}
.photo{{height:1090px;flex:none;background:url(data:image/jpeg;base64,{data}) {x}% {y}%/cover}}
.words{{flex:1;padding:44px 60px 0;display:flex;flex-direction:column;justify-content:flex-start}}
h1{{font:800 92px/1.02 'Inter Display';letter-spacing:-.033em;white-space:nowrap}}
.of{{font:500 37px/1.3 Inter;letter-spacing:-.012em;color:{SOFT};text-wrap:balance}}.of+h1{{margin-top:20px}}h1+.of{{margin-top:18px}}
footer{{position:absolute;left:60px;right:60px;bottom:46px;display:flex;align-items:center;gap:13px;font:800 34px/1 'Inter Display';letter-spacing:-.025em}}
.ad{{margin-left:auto;font:600 24px/1 Inter;letter-spacing:0;padding:8px 15px 9px;border:2px solid {SOFT};color:{SOFT};border-radius:999px}}
</style><div class="photo"></div><div class="words">{head}</div><footer>{MARK}picwise<span class="ad">Ad</span></footer>"""


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        page = await browser.new_page(viewport={"width": 1000, "height": 1500})
        for name, given in PINS.items():
            await page.set_content(pin(*given))
            await page.evaluate("document.fonts.ready")
            await page.evaluate(FIT)
            await page.screenshot(path=str(HERE / "pins" / f"{name}.png"))
        await browser.close()

asyncio.run(main())
