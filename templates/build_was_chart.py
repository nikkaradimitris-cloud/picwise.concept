"""The picture that goes with the count of the shops' "was" prices (January 2027): of every hundred products shown as reduced, how many had cost the
crossed-out price. 1000 x 480 pixels, as `build_press_chart.py`. Used only once the owner has said yes to the count (`docs/PICWISE_DAILY_WORK.md`,
«FOR HIS NEXT MESSAGE», 9).

    python3 build_was_chart.py was_prices_2027.json inter-latin-wght-normal.woff2 was-prices.png [2, twice the size]

The figures are the page's own file (`data/was_prices_2027.json` of `claude/was-prices`; `look_was_shown.py` of `claude/look-was-prices` prints it), the font the
site's (`assets/picwise/fonts/`). Drawn again with the figures of the day it is sent.
"""
import base64
import json
import sys
from datetime import date

from playwright.sync_api import sync_playwright

INK, SOFT, NEVER, BETWEEN, CHARGED = "#12263f", "#4a5b72", "#d98a00", "#c3ccd8", "#1d8a4e"
COLUMNS, SIDE, GAP = 20, 39, 7


def hundredths(counts: list[int]) -> list[int]:
    """The counts as parts of a hundred, whole numbers that add up to it: the largest remainders first."""
    whole = sum(counts)
    parts = [100 * count // whole for count in counts]
    for at in sorted(range(len(counts)), key=lambda at: -(100 * counts[at] % whole))[: 100 - sum(parts)]:
        parts[at] += 1
    return parts


def main(figures: str, font: str, out: str, times: str = "1") -> None:
    held = json.load(open(figures, encoding="utf-8"))
    counts = [held["never_dearer"], held["between"], held["charged"]]
    assert sum(counts) == held["products"], "the products do not add up"
    parts = hundredths(counts)
    day = lambda name: (lambda told: f"{told.day} {told:%B}")(date.fromisoformat(held[name]))  # noqa: E731
    weeks = round((date.fromisoformat(held["now"]) - date.fromisoformat(held["from"])).days / 7)
    said = {7: "seven", 8: "eight", 9: "nine", 10: "ten"}.get(weeks, str(weeks))
    kinds = (("never", NEVER, "never cost more than on " + day("now")), ("between", BETWEEN, "had cost more, but never the \u201cwas\u201d price"), ("charged", CHARGED, "had cost the \u201cwas\u201d price"))
    squares = "".join(f'<i style="background:{colour}"></i>' * part for (_name, colour, _words), part in zip(kinds, parts))
    key = "".join(f'<li><i style="background:{colour}"></i><b>{count:,}</b><span>{words}</span></li>' for (_name, colour, words), count in zip(kinds, counts))
    face = base64.b64encode(open(font, "rb").read()).decode("ascii")
    page = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:I;src:url(data:font/woff2;base64,{face}) format("woff2");font-weight:100 900}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1000px;height:480px;background:#fff;color:{INK};font-family:I,sans-serif;padding:26px 40px 0;-webkit-font-smoothing:antialiased}}
h1{{font-size:29px;line-height:1.2;font-weight:750;letter-spacing:-.02em}}
p{{font-size:17px;line-height:1.4;color:{SOFT};margin-top:6px}}
main{{margin-top:16px}}
.g{{display:grid;grid-template-columns:repeat({COLUMNS},{SIDE}px);gap:{GAP}px}}
i{{display:block;width:{SIDE}px;height:31px;border-radius:4px}}
ul{{list-style:none;margin-top:14px}}
li{{display:flex;align-items:center;font-size:18px;margin:6px 0}}
li i{{width:18px;height:18px;flex:none}}
li b{{font-size:21px;font-weight:750;width:76px;text-align:right;margin-right:11px;font-variant-numeric:tabular-nums}}
footer{{position:absolute;left:40px;bottom:16px;font-size:14px;color:{SOFT}}}
</style><h1>{held["charged"]:,} of {held["products"]:,} \u201cwas\u201d prices had been charged in {said} weeks</h1>
<p>Each square: one in a hundred of the products {held["shops"]} small online shops gave a \u201cwas\u201d price on {day("now")}.</p>
<main><div class="g">{squares}</div><ul>{key}</ul></main><footer>Prices recorded every night since {day("from")}. Source: PicWise, picwise.subby.cloud/uk-price-check</footer>"""
    with sync_playwright() as play:
        browser = play.chromium.launch()
        sheet = browser.new_page(viewport={"width": 1000, "height": 480}, device_scale_factor=int(times))
        sheet.set_content(page)
        sheet.evaluate("document.fonts.ready")
        sheet.screenshot(path=out)
        browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:5])
