"""The picture that goes with the article for small shops' magazines (January 2027): how many of the shops PicWise follows changed no price after
Christmas, each shop a square. 1000 x 480 pixels, as SME Today asks for (smetoday.co.uk/editorial-submission-guidelines, read on 31 December 2026).

    python3 build_press_chart.py january_sales_2027.json inter-latin-wght-normal.woff2 shops-after-christmas.png [1.5]

The last is how many times larger it is drawn: 1.5 gives 1500 x 720, for an office that asks for 1,200 x 677 or more (eCommerceNews UK).

The figures are the page's own file (`data/january_sales_2027.json` of the site; `deployment/server/look_january_sales.py` of
`claude/look-january-sales` prints it), the font the site's (`assets/picwise/fonts/`). Drawn again with the figures of the day it is sent.
"""
import base64
import json
import sys
from datetime import date

from playwright.sync_api import sync_playwright

INK, SOFT, STILL, LESS, MORE = "#12263f", "#4a5b72", "#c3ccd8", "#1d8a4e", "#d98a00"
COLUMNS, SIDE, GAP = 15, 33, 6


def main(figures: str, font: str, out: str, larger: str = "1") -> None:
    held = json.load(open(figures, encoding="utf-8"))
    since = held["since_christmas"]
    shops, still = since["shops"], since["shops_still"]
    both = still + since["shops_cheaper"] + since["shops_dearer"] - shops
    less, more = since["shops_cheaper"] - both, since["shops_dearer"] - both
    assert min(still, less, more, both) >= 0 and still + less + more + both == shops, "the shops do not add up"
    day = lambda name: (lambda told: f"{told.day} {told:%B}")(date.fromisoformat(held[name]))  # noqa: E731
    fill = {"still": STILL, "less": LESS, "more": MORE, "both": f"linear-gradient(135deg,{LESS} 0 48%,#fff 48% 52%,{MORE} 52%)"}
    kinds = ["still"] * still + ["less"] * less + ["both"] * both + ["more"] * more
    squares = "".join(f'<i style="background:{fill[kind]}"></i>' for kind in kinds)
    told = (("still", still, "changed no price"), ("less", less, "only lowered prices"), ("both", both, "did both"), ("more", more, "only raised prices"))
    key = "".join(f'<li><i style="background:{fill[kind]}"></i><b>{count}</b><span>{words}</span></li>' for kind, count, words in told if count)
    face = base64.b64encode(open(font, "rb").read()).decode("ascii")
    page = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:I;src:url(data:font/woff2;base64,{face}) format("woff2");font-weight:100 900}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1000px;height:480px;background:#fff;color:{INK};font-family:I,sans-serif;padding:34px 40px 0;-webkit-font-smoothing:antialiased}}
h1{{font-size:29px;line-height:1.2;font-weight:750;letter-spacing:-.02em}}
p{{font-size:17px;line-height:1.4;color:{SOFT};margin-top:6px}}
main{{display:flex;gap:44px;margin-top:24px;align-items:center}}
.g{{display:grid;grid-template-columns:repeat({COLUMNS},{SIDE}px);gap:{GAP}px;flex:none}}
i{{display:block;width:{SIDE}px;height:{SIDE}px;border-radius:4px}}
ul{{list-style:none}}
li{{display:flex;align-items:center;font-size:19px;margin:13px 0}}
li i{{width:20px;height:20px;flex:none}}
li b{{font-size:25px;font-weight:750;width:48px;text-align:right;margin-right:11px;font-variant-numeric:tabular-nums}}
footer{{position:absolute;left:40px;bottom:22px;font-size:14px;color:{SOFT}}}
</style><h1>{still} of {shops} small online shops changed no price over Christmas</h1>
<p>Every shop is one square. Prices on {day("now")} against those of {day("before_christmas")}, on the shops\u2019 own sites.</p>
<main><div class="g">{squares}</div><ul>{key}</ul></main><footer>Source: PicWise, picwise.subby.cloud/uk-price-check</footer>"""
    with sync_playwright() as play:
        browser = play.chromium.launch()
        sheet = browser.new_page(viewport={"width": 1000, "height": 480}, device_scale_factor=float(larger))
        sheet.set_content(page)
        sheet.evaluate("document.fonts.ready")
        sheet.screenshot(path=out)
        browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:5])
