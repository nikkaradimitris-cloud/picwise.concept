"""PicWise social posts, the second half of January 2027: five that do not go old (no price, no count of a day).

    python3 build_jan3.py      # jan/<post>-instagram.png and jan/<post>-pinterest.png

Each is the drawing of a guide that stands on a page of the site (`src/picwise_surface/page_guides.py`, where the
sources are named; read on 26/12/2026). TVs: 16:9 by the diagonal. Pendants: Louis Poulsen, Philips Hue, Industville,
Lights.co.uk. Rings: Beaverbrooks and Goldsmiths. Stools: DFS, Lakeland Furniture, Wayfair. Necklaces: H.Samuel,
Brilliant Earth, Chapelle; where a chain falls is drawn as (its length - 35 cm) / 2 below the base of the neck.
"""
import asyncio, math
from pathlib import Path
import importlib.util

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("build_jan", HERE / "build_jan.py")
jan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jan)
header = jan.header
CREAM, NAVY, BLUE, GOLD, WHITE, SKY = jan.CREAM, jan.NAVY, jan.BLUE, jan.GOLD, jan.WHITE, jan.SKY
GREY = "#3d4f66"


def text(x, y, words, size, ink, *, weight=700, anchor="middle", face="Inter", track=-.015):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{ink}" '
            f'style="font:{weight} {size}px \'{face}\';letter-spacing:{track}em">{words}</text>')


def measure(x, y1, y2, ink, *, cap=15, wide=5):
    """An upright measure between two heights, with a stop at each end."""
    return (f'<path d="M{x:.1f} {y1:.1f}V{y2:.1f}M{x - cap:.1f} {y1:.1f}h{2 * cap}M{x - cap:.1f} {y2:.1f}h{2 * cap}" '
            f'stroke="{ink}" stroke-width="{wide}" stroke-linecap="round" fill="none"/>')


def page(w, h, m, back, ink, title, art, words, small, *, title_max=(118, 112), top=(182, 156), words_top=None, dark=False):
    inner, pin = w - 2 * m, h > 1400
    soft = "rgba(255,255,255,.86)" if dark else GREY
    lead = "" if not words else (f'<p style="top:{words_top}px;width:{inner}px;color:{ink};font:600 {37 if pin else 38}px/1.36 \'Inter\';'
                                 f'letter-spacing:-.016em;text-wrap:wrap">{words}</p>')
    return back, m, f"""
    {header(WHITE if dark else NAVY, on_blue=back == BLUE, ad=True)}
    <h1 data-fit="{inner}" data-max="{title_max[0] if pin else title_max[1]}" style="top:{top[0] if pin else top[1]}px;color:{ink}">{title}</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{art}</svg>{lead}
    <p class="small" style="bottom:{52 if pin else 42}px;width:{inner}px;color:{soft};font-size:25px"><b style="font-weight:700;color:{ink}">picwise.subby.cloud</b>&ensp;{small}</p>"""


TVS = [(75, "#2a4d8f", WHITE), (65, BLUE, WHITE), (55, GOLD, NAVY), (43, SKY, NAVY), (32, WHITE, NAVY)]


def tvs(w, h):
    m, pin = 76, h > 1400
    inner = w - 2 * m
    across = {inch: inch * 2.54 * 16 / math.hypot(16, 9) for inch, *_rest in TVS}
    k = inner / across[75]
    floor = 1106 if pin else 1000
    art = []
    for inch, fill, ink in TVS:
        wide, tall = across[inch] * k, across[inch] * 9 / 16 * k
        art.append(f'<rect x="{m}" y="{floor - tall:.1f}" width="{wide:.1f}" height="{tall:.1f}" rx="12" fill="{fill}" stroke="{NAVY}" stroke-width="5"/>')
        x, y = m + wide - 22, floor - tall + (47 if pin else 50)
        size = 35 if pin else 38
        art.append(text(x, y, f"{inch} inch: {across[inch]:.0f} cm", size, ink, weight=800, anchor="end", face="Inter Display"))
    stand = floor + 14
    art.append(f'<rect x="{m}" y="{stand}" width="{inner}" height="54" rx="10" fill="#fff" fill-opacity=".16"/>'
               f'<rect x="{m + 50}" y="{stand + 54}" width="18" height="34" fill="#fff" fill-opacity=".16"/><rect x="{w - m - 68}" y="{stand + 54}" width="18" height="34" fill="#fff" fill-opacity=".16"/>')
    return page(w, h, m, NAVY, WHITE, f'How wide is a<br><span style="color:{GOLD}">55 inch</span> TV?' + ('<br>122 cm.' if pin else ""), "".join(art),
                "The inches run corner to corner. It is the width that has to fit the&nbsp;stand.", "Width of a 16:9 picture. The frame adds a little.",
                words_top=stand + (134 if pin else 118), dark=True)


def pendants(w, h):
    m, pin = 76, h > 1400
    k = 3.95 if pin else 3.62
    floor = 1216 if pin else 1090
    cx = 432 if pin else 420
    table = floor - 75 * k
    light = table - 70 * k
    ceiling = 446 if pin else 398
    art = [f'<rect x="0" y="{floor}" width="{w}" height="6" fill="{NAVY}" fill-opacity=".14"/>']
    # The light: its cable, a dome and what it throws on the table.
    r = 31 * k
    art.append(f'<path d="M{cx - r * .92:.1f} {light:.1f}L{cx - 84 * k:.1f} {table:.1f}H{cx + 84 * k:.1f}L{cx + r * .92:.1f} {light:.1f}Z" fill="{GOLD}" fill-opacity=".30"/>'
               f'<path d="M{cx} {ceiling:.1f}V{light - r * .9:.1f}" stroke="{NAVY}" stroke-width="7"/>'
               f'<rect x="{cx - 46}" y="{ceiling - 14:.1f}" width="92" height="20" rx="8" fill="{NAVY}"/>'
               f'<path d="M{cx - r:.1f} {light:.1f}A{r:.1f} {r * .93:.1f} 0 0 1 {cx + r:.1f} {light:.1f}Z" fill="{BLUE}"/>'
               f'<ellipse cx="{cx}" cy="{light:.1f}" rx="{r * .93:.1f}" ry="9" fill="{GOLD}"/>')
    # The table and two chairs.
    half = 80 * k
    for side in (-1, 1):
        x = cx + side * (half + 6 * k)
        art.append(f'<path d="M{x + side * 14 * k:.1f} {floor - 88 * k:.1f}L{x + side * 10 * k:.1f} {floor - 45 * k:.1f}H{x - side * 22 * k:.1f}" fill="none" stroke="#b9ab90" stroke-width="{5.2 * k:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
                   f'<path d="M{x + side * 9 * k:.1f} {floor - 44 * k:.1f}V{floor - 2:.1f}M{x - side * 20 * k:.1f} {floor - 44 * k:.1f}V{floor - 2:.1f}" stroke="#b9ab90" stroke-width="{3.4 * k:.1f}" stroke-linecap="round"/>')
    art.append(f'<rect x="{cx - half:.1f}" y="{table:.1f}" width="{2 * half:.1f}" height="{5 * k:.1f}" rx="7" fill="{NAVY}"/>'
               + "".join(f'<path d="M{cx + side * 66 * k:.1f} {table + 4 * k:.1f}L{cx + side * 72 * k:.1f} {floor - 1:.1f}" stroke="{NAVY}" stroke-width="{4.6 * k:.1f}" stroke-linecap="butt"/>' for side in (-1, 1)))
    # The measure, and its words.
    x = cx + r + 34
    art.append(measure(x, light, table - 4, NAVY))
    art.append(text(x + 38, (light + table) / 2 - 6, "60 to 80 cm", 56 if pin else 62, NAVY, weight=800, anchor="start", face="Inter Display", track=-.03)
               + text(x + 38, (light + table) / 2 + 40, "from the table to the light", 27 if pin else 30, GREY, weight=500, anchor="start"))
    return page(w, h, m, CREAM, NAVY, "How high to hang<br>a pendant light", "".join(art),
                'Over a kitchen island: 75 to 90&nbsp;cm.<br>Several in a row: 60 to 90 cm apart.', "A rule of thumb: try it before you cut.",
                title_max=(104, 104), words_top=floor + (52 if pin else 40))


RINGS = [("J", 48.7), ("K", 50.0), ("L", 51.2), ("M", 52.5), ("N", 53.8), ("O", 55.1), ("P", 56.3), ("Q", 57.6), ("R", 58.9), ("S", 60.2), ("T", 61.4), ("U", 62.7)]


def rings(w, h):
    m, pin = 76, h > 1400
    inner = w - 2 * m
    columns = 3 if pin else 4
    rows = len(RINGS) // columns
    top, cell_h = (424, 208) if pin else (408, 238)
    k = 6.8 if pin else 7.3
    cell = inner / columns
    art = []
    for i, (letter, around) in enumerate(RINGS):
        cx, cy = m + cell * (i % columns + .5), top + cell_h * (i // columns) + cell_h / 2 - 22
        r = around / math.pi * k / 2
        art.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 7:.1f}" fill="none" stroke="{GOLD}" stroke-width="14"/>'
                   + text(cx, cy + 18, letter, 54, WHITE, weight=800, face="Inter Display")
                   + text(cx, cy + r + 50, f"{around / math.pi:.1f} mm", 31, WHITE, weight=600))
    return page(w, h, m, BLUE, WHITE, "UK ring sizes<br>in millimetres", "".join(art),
                "Measure straight across the inside of a ring that fits. Fingers change through the day: do it&nbsp;twice.",
                "Drawn to scale with each other, not life size.", words_top=top + rows * cell_h + (22 if pin else 18), dark=True)


def stools(w, h):
    m, pin = 76, h > 1400
    inner = w - 2 * m
    k = 5.35 if pin else 4.9
    floor = 1140 if pin else 1016
    half = inner / 2
    art = [f'<rect x="0" y="{floor}" width="{w}" height="6" fill="{NAVY}" fill-opacity=".14"/>']
    for place, (worktop, seat, says, name, under) in enumerate(((90, 62.5, "60\u201365 cm", "Kitchen worktop", "about 90 cm"), (105, 75, "70\u201380 cm", "Breakfast bar", "100 to 110 cm"))):
        left = m + place * half
        right = left + half - (26 if place == 0 else 0)
        slab, board = floor - worktop * k, 4.4 * k
        # The worktop comes in from the right on its panel.
        art.append(f'<rect x="{right - 47 * k:.1f}" y="{slab:.1f}" width="{47 * k:.1f}" height="{board:.1f}" rx="6" fill="{NAVY}"/>'
                   f'<rect x="{right - 16 * k:.1f}" y="{slab + board:.1f}" width="{16 * k:.1f}" height="{worktop * k - board:.1f}" fill="{NAVY}" fill-opacity=".16"/>')
        # The stool, half under it.
        sx, sy = right - 34 * k, floor - seat * k
        art.append(f'<path d="M{sx - 11 * k:.1f} {sy + 4 * k:.1f}L{sx - 17 * k:.1f} {floor - 2:.1f}M{sx + 11 * k:.1f} {sy + 4 * k:.1f}L{sx + 17 * k:.1f} {floor - 2:.1f}M{sx - 14.6 * k:.1f} {floor - 27 * k:.1f}H{sx + 14.6 * k:.1f}" '
                   f'stroke="{BLUE}" stroke-width="{2.7 * k:.1f}" stroke-linecap="round" fill="none"/>'
                   f'<rect x="{sx - 17 * k:.1f}" y="{sy:.1f}" width="{34 * k:.1f}" height="{5.6 * k:.1f}" rx="{2.8 * k:.1f}" fill="{BLUE}"/>')
        art.append(measure(sx, slab + board + 9, sy - 9, GOLD, cap=12, wide=6))
        # How high the seat is.
        x = left + 14
        art.append(measure(x, sy, floor - 6, NAVY, cap=12))
        art.append(f'<path d="M{x + 18:.1f} {sy:.1f}H{sx - 18.5 * k:.1f}" stroke="{NAVY}" stroke-opacity=".35" stroke-width="3" stroke-dasharray="7 8"/>')
        art.append(f'<g transform="translate({x + 42:.1f} {(sy + floor) / 2:.1f}) rotate(-90)">{text(0, 0, says, 44 if pin else 42, NAVY, weight=800, face="Inter Display", track=-.025)}</g>')
        art.append(text(left + (half - 26) / 2, floor + 60, name, 37 if pin else 38, NAVY, weight=700) + text(left + (half - 26) / 2, floor + 102, under, 32, GREY, weight=500))
    return page(w, h, m, CREAM, NAVY, "What height of<br>bar stool?", "".join(art),
                f'Leave <span style="background:{GOLD};border-radius:8px;padding:1px 9px 3px">25 to 30 cm</span> between the seat and the&nbsp;underside of the worktop.',
                "Measure your own worktop first.", words_top=floor + (138 if pin else 132))


CHAINS = [(14, 35, "a choker"), (16, 41, "base of the throat"), (18, 46, "on the collarbone"), (20, 51, "just below it"),
          (22, 56, "above the bust"), (24, 61, "top of the bust"), (30, 76, "middle of the chest")]


def necklaces(w, h):
    m, pin = 76, h > 1400
    k = 25.5 if pin else 22.5
    cx, base = (302, 566) if pin else (330, 520)
    neck = 5.9 * k
    foot = 1190 if pin else 1072
    row0, step = (506, 96) if pin else (462, 88)
    col = 598 if pin else 640
    skin = NAVY
    art = [f'<path d="M{cx - neck:.1f} {base - 5.4 * k:.1f}C{cx - neck:.1f} {base - 1.2 * k:.1f} {cx - neck * 1.05:.1f} {base - .3 * k:.1f} {cx - 11.5 * k:.1f} {base + 1.7 * k:.1f}'
           f'C{cx - 17.5 * k:.1f} {base + 3.6 * k:.1f} {cx - 19.4 * k:.1f} {base + 6.2 * k:.1f} {cx - 19.4 * k:.1f} {base + 11 * k:.1f}V{foot}H{cx + 10.2 * k:.1f}'
           f'C{cx + 10.2 * k:.1f} {base + 9 * k:.1f} {cx + 10.4 * k:.1f} {base + 4.4 * k:.1f} {cx + 9.6 * k:.1f} {base + 1.3 * k:.1f}C{cx + neck * 1.08:.1f} {base - .4 * k:.1f} {cx + neck:.1f} {base - 1.4 * k:.1f} {cx + neck:.1f} {base - 5.4 * k:.1f}Z" fill="{skin}"/>']
    start = base - 1.9 * k
    for place, (inches, cm, where) in enumerate(CHAINS):
        low = base + .7 * k + max(0, cm - 35) / 2 * .92 * k
        tall = low - start
        s = neck * .985
        on = inches == 18
        ink = GOLD if on else "#f6e2b4"
        art.append(f'<path d="M{cx - s:.1f} {start:.1f}C{cx - s * .96:.1f} {start + tall * .60:.1f} {cx - s * .52:.1f} {low:.1f} {cx} {low:.1f}S{cx + s * .96:.1f} {start + tall * .60:.1f} {cx + s:.1f} {start:.1f}" '
                   f'fill="none" stroke="{ink}" stroke-width="{8 if on else 4.5}" stroke-linecap="round"/><circle cx="{cx}" cy="{low + (9 if on else 5):.1f}" r="{13 if on else 7}" fill="{ink}"/>')
        y = row0 + place * step
        edge = cx + 9.2 * k
        art.append(f'<path d="M{cx + (22 if on else 14):.1f} {low + (9 if on else 5):.1f}L{edge:.1f} {y - 12:.1f}" stroke="{ink}" stroke-opacity=".75" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>'
                   f'<path d="M{edge + 34:.1f} {y - 12:.1f}H{col - 16}" stroke="{NAVY}" stroke-opacity=".38" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>')
        art.append(text(col, y, f"{inches} in, {cm} cm", 41 if pin else 42, NAVY if not on else BLUE, weight=800, anchor="start", face="Inter Display", track=-.022)
                   + text(col, y + 34, where, 28, GREY, weight=500, anchor="start"))
    return page(w, h, m, CREAM, NAVY, "Necklace lengths,<br>and where each falls", "".join(art),
                "18 inches is the most usual. Lay a string of the same length on you before you&nbsp;choose.",
                "It depends on your neck and on the pendant.", title_max=(98, 100), words_top=foot + (34 if pin else 30))


jan.POSTS = {"6-tv-widths": tvs, "7-pendant-height": pendants, "8-ring-sizes": rings, "9-bar-stools": stools, "10-necklace-lengths": necklaces}

if __name__ == "__main__":
    asyncio.run(jan.main())
