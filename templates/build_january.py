"""Are the January sales cheaper than Black Friday? The post of 6 January 2027, in place of "Was Black Friday cheaper?" (its question of
the day; the same hundred price tags), and of any later day of January: a video and two pictures, from the page's own figures.

    python3 build_january.py january_sales_2027.json --stills    # frames to look at: january-stills.png
    python3 build_january.py january_sales_2027.json             # january-reel.mp4, january-reel-cover.jpg, january-instagram.png, january-pinterest.png

The figures are read from the file the site's page `/uk-price-check` is written from (`deployment/server/look_january_sales.py` of
`claude/look-january-sales`): each product once, its price of `now` against its lowest from Black Friday to Cyber Monday, car tyres apart.
Drawn again the day before it goes out, with that night's figures. It leads to a page of prices, not to products: no "Ad".
Copy this folder elsewhere to draw: `reels.py`, `reels2.py` and `reels3.py` are read from a folder `reels/` beside it (they look for `build_jan2.py`
in the folder above them): `mkdir reels && cp reels.py reels2.py reels3.py reels/`.
"""
import argparse
import asyncio
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


asked = argparse.ArgumentParser()
asked.add_argument("figures", type=Path)
asked.add_argument("--stills", action="store_true")
given = asked.parse_args()
held = json.loads(given.figures.read_text(encoding="utf-8"))
PRODUCTS, SHOPS = held["products"], held["shops"]
LESS, MORE = (round(100 * held[name] / held["products"]) for name in ("cheaper", "dearer"))
NOW = date.fromisoformat(held["now"])
DAY = f"{NOW.day} {NOW:%B %Y}"
assert 1 <= LESS <= 40 and 1 <= MORE <= 30, "too many to stand apart among a hundred tags: draw it another way"

two = _load("reels2", HERE / "reels" / "reels2.py")
reels = two.reels
NAVY, GOLD, GREEN = reels.NAVY, reels.GOLD, reels.GREEN
# Which of the hundred tags are the cheaper and the dearer: spread, the same on every drawing.
SPREAD = [23, 38, 54, 71, 12, 65, 87, 6, 49, 30, 77, 92, 19, 58, 41, 3, 84, 27, 69, 96, 14, 52, 35, 79, 61, 8, 44, 89, 25, 73, 17, 46, 85, 33, 57, 99, 1, 63, 21, 81]
CHEAPER = SPREAD[:LESS]
DEARER = [i for i in (17, 46, 85, 33, 57, 99, 1, 63, 21, 81, *range(100)) if i not in CHEAPER][:MORE]

JANUARY = dict(
    back=NAVY, ink="#fff", mark="url(#g)", markink="#fff", brandink="#fff", end="What prices really did,<br>checked every night.", long=17.0, cover=1.5,
    body=f"""<style>#brand i{{display:none}}</style>
{two.lines("h", ["Are January", "sales really", "cheaper?"], size=136, colours={2: GOLD})}
{two.small("n0", "We checked", 350)}<div class="l d" id="n1" style="top:430px;font-size:226px;color:{GOLD};font-variant-numeric:tabular-nums">0</div>{two.small("n2", f"prices in {SHOPS} UK shops<br>against Black Friday.", 680)}
{two.lines("a", [f"{LESS} in 100", "cost less."], colours={0: GREEN})}{two.lines("b", [f"{MORE} in 100", "cost more."], colours={0: GOLD})}{two.lines("d", ["The rest", "cost the same."])}
{two.lines("z", ["See a sale tag?", "Check the last", "30 nights first."], top=640, size=128, colours={2: GOLD})}
<svg class="s" id="v" width="1080" height="1920"></svg>
<div class="t" id="f" style="position:absolute;left:84px;right:84px;top:1546px;font-size:33px;font-weight:500;letter-spacing:-.01em;color:#c3cede">Prices on {DAY} against the lowest<br>from Black Friday to Cyber Monday.</div>""",
    script=two.SHOW + f"""
const LESS={CHEAPER},MORE={DEARER};
const tag=(x,y,s,k,r=0,o=1)=>`<g transform="translate(${{x}} ${{y}}) rotate(${{r}}) scale(${{s}}) translate(-12 -12)" opacity="${{o}}"><path d="{two.TAG}" fill="${{k}}"/><circle cx="7.6" cy="7.6" r="1.7" fill="{NAVY}"/></g>`;
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.5,0);
 let s='';
 if(t<2.9){{const o=1-io(p(t,2.3,2.6)),r=9*Math.sin(t*3.1)*Math.exp(-t*.25);s+=`<g transform="translate(540 940) rotate(${{r}})" opacity="${{o}}"><path d="M0 0V130" stroke="#fff" stroke-opacity=".5" stroke-width="6"/><g transform="translate(0 330)"><rect x="-330" y="-190" width="660" height="380" rx="44" fill="{GOLD}"/><circle cx="0" cy="-148" r="20" fill="{NAVY}"/>${{txt(0,62,'SALE',200,'{NAVY}')}}${{txt(0,146,'January',62,'{NAVY}','middle',700)}}</g></g>`}}
 up('n0',t,2.6);up('n1',t,2.7);up('n2',t,3.0);for(const k of ['n0','n1','n2'])away(k,t,5.3);
 $('n1').textContent=Math.round({PRODUCTS}*out(p(t,2.8,4.2))).toLocaleString('en-GB');
 const X0=140,Y0=700,P=89;
 if(t>2.8&&t<13.1){{const o=1-io(p(t,12.7,13.05)),g=out(p(t,5.6,6.1)),m=out(p(t,8.0,8.5)),e=out(p(t,10.4,10.9));
  for(let i=0;i<100;i++){{const r=Math.floor(i/10),c0=i%10,q=out(p(t,3.0+.012*i,3.5+.012*i)),x=X0+c0*P,shift=mix(210,0,io(p(t,5.0,5.5)));let y=Y0+r*P+shift+(1-q)*-260,k='#ffffff',a=.30,z=3.35;
   if(LESS.includes(i)){{k=t>5.6?'{GREEN}':k;a=t>5.6?1:a;z+=1.1*g*(1-.55*m);y+=14*g*(1-m)}}
   else if(MORE.includes(i)){{k=t>8.0?'{GOLD}':k;a=t>8.0?1:a;z+=1.1*m*(1-.55*e);y-=14*m*(1-e)}}
   else a=mix(.30,.62,e);
   s+=tag(x,y,z,k,0,a*q*o)}}}}
 show(['a1','a2'],t,5.4,7.8);show(['b1','b2'],t,7.85,10.2);show(['d1','d2'],t,10.25,12.8);
 $('f').style.opacity=Math.min(p(t,5.5,5.9),1-p(t,12.6,12.9));
 show(['z1','z2','z3'],t,13.05,0,.16);
 $('v').innerHTML=s;ending(t,15.0)}}""",
    ticks=[2.7, 5.6, 8.0, 10.4, 13.05, 13.21, 13.37],
)

# ---------------------------------------------------------------- the two pictures, as those of `build_bf.py`
src = (HERE / "build.py").read_text().rsplit("asyncio.run(main())", 1)[0]
ns = {"__file__": str(HERE / "build.py"), "__name__": "first"}
exec(compile(src, "build.py", "exec"), ns)
header, BASE, FIT, SIZES, WHITE = ns["header"], ns["BASE"], ns["FIT"], ns["SIZES"], ns["WHITE"]


def picture(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    pitch = 57 if pin else 58
    size = pitch * 0.84
    top = 552 if pin else 500
    tags = []
    for i in range(100):
        row, column = divmod(i, 10)
        colour = ns["GREEN"] if i < LESS else GOLD if i >= 100 - MORE else "rgba(255,255,255,.26)"
        tags.append(f'<g transform="translate({m + column * pitch - 4:.1f} {top + row * pitch:.1f}) scale({size / 24:.4f})"><path d="{two.TAG}" fill="{colour}"/><circle cx="7.6" cy="7.6" r="1.7" fill="{NAVY}"/></g>')
    left = m + 10 * pitch + (24 if pin else 36)

    def said(at, number, words, colour, large):
        return (f'<div style="position:absolute;left:{left}px;top:{top + at:.0f}px;color:#fff">'
                f'<div style="font:800 {large}px/.92 \'Inter Display\';letter-spacing:-.04em;color:{colour};white-space:nowrap">{number}</div>'
                f'<div style="font:600 {35 if pin else 39}px/1.2 \'Inter\';letter-spacing:-.018em;margin-top:12px;white-space:nowrap">{words}</div></div>')

    body = f"""
    {header(WHITE)}
    <p style="top:{192 if pin else 158}px;color:{GOLD};font:700 34px/1 'Inter';letter-spacing:-.005em">UK price check, {NOW:%B %Y}</p>
    <h1 data-fit="{inner}" data-max="{128 if pin else 118}" style="top:{258 if pin else 212}px;color:#fff">Are January sales<br>cheaper?</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(tags)}</svg>
    {said(-4, LESS, "in 100 cost less", ns["GREEN"], 168)}{said(214, MORE, "in 100 cost more", GOLD, 168)}{said(446, "The rest", "cost the same", WHITE, 74 if pin else 80)}
    <p style="top:{top + 10 * pitch + (56 if pin else 34)}px;width:{inner}px;color:#fff;font:600 {40 if pin else 36}px/1.3 'Inter';letter-spacing:-.015em">Prices on {NOW.day} {NOW:%B}, against the lowest from Black Friday to Cyber Monday.</p>
    <p class="small" style="bottom:{58 if pin else 48}px;width:{inner}px;color:rgba(255,255,255,.78);text-wrap:pretty">{PRODUCTS:,} products in {SHOPS} UK shops, car tyres apart. Codes typed at the till not counted.{"<br>" if pin else " "}<b style="font-weight:700;color:#fff;white-space:nowrap">picwise.subby.cloud/uk-price-check</b></p>"""
    return NAVY, m, body


async def pictures():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for size, (w, h) in SIZES.items():
            page = await browser.new_page(viewport={"width": w, "height": h})
            back, m, body = picture(w, h)
            await page.set_content(f"<!doctype html><meta charset=utf-8><style>{BASE}</style><body style='--w:{w}px;--h:{h}px;--m:{m}px;background:{back}'>{body}</body>")
            await page.evaluate("document.fonts.ready")
            await page.evaluate(FIT)
            await page.screenshot(path=str(HERE / f"january-{size}.png"))
        await browser.close()


reels.HERE = HERE
reels.REELS.clear()
reels.REELS["january"] = JANUARY
asyncio.run(reels.main(["january"], given.stills))
if not given.stills:
    asyncio.run(pictures())
