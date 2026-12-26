"""PicWise social posts, January 2027: three more that do not go old (no price, no count of a day).

    python3 build_jan2.py      # jan/<post>-instagram.png and jan/<post>-pinterest.png

Monitors: the screen's own size by its diagonal and shape (16:9, 21:9 as 3440 x 1440, 32:9); HP's table and
RTINGS say the same: a 34 inch ultrawide is as tall as a 27 inch, a 49 inch is two 27s side by side.
Bulb caps: Toolstation, Screwfix and Lightbulbs Direct give the same millimetres. Desk: the Health and Safety
Executive, "Good posture when using display screen equipment". All read on 26/12/2026.
"""
import asyncio, math
from pathlib import Path
import importlib.util

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("build_jan", HERE / "build_jan.py")
jan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jan)
header, SIZES = jan.header, jan.SIZES
CREAM, NAVY, BLUE, GOLD, GREEN, WHITE, SKY, CORAL = jan.CREAM, jan.NAVY, jan.BLUE, jan.GOLD, jan.GREEN, jan.WHITE, jan.SKY, jan.CORAL


def screen(inches, shape):
    """Width and height of the picture in centimetres."""
    across = inches * 2.54 * shape / math.hypot(shape, 1)
    return across, across / shape


MONITORS = [(24, 16 / 9, SKY, NAVY), (27, 16 / 9, GOLD, NAVY), (32, 16 / 9, WHITE, NAVY), (34, 43 / 18, BLUE, WHITE), (49, 32 / 9, BLUE, WHITE)]


def monitors(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    sized = {inches: screen(inches, shape) for inches, shape, *_rest in MONITORS}
    gap2 = 40
    k = (inner - gap2) / (sized[34][0] + sized[49][0])
    gap1 = (inner - k * sum(sized[i][0] for i in (24, 27, 32))) / 2
    lines = (752, 1086) if pin else (690, 1000)
    shapes = []
    for line, row, gap in ((lines[0], (24, 27, 32), gap1), (lines[1], (34, 49), gap2)):
        shapes.append(f'<rect x="{m - 26}" y="{line}" width="{inner + 52}" height="8" rx="4" fill="#fff" fill-opacity=".34"/>')
        x = m
        for inches, _shape, fill, ink in (item for item in MONITORS if item[0] in row):
            wide, tall = sized[inches]
            bw, bh = wide * k, tall * k
            y = line - 34 - bh
            shapes.append(f'<rect x="{x + bw / 2 - 15:.1f}" y="{y + bh - 4:.1f}" width="30" height="34" fill="#fff" fill-opacity=".62"/>'
                          f'<rect x="{x + bw / 2 - 58:.1f}" y="{line - 11}" width="116" height="11" rx="5.5" fill="#fff" fill-opacity=".62"/>'
                          f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="10" fill="{fill}"/>')
            if inches == 34:
                cut = x + sized[27][0] * k
                shapes.append(f'<path d="M{cut:.1f} {y + bh - (37 if pin else 46):.1f}V{y + bh:.1f}" stroke="{GOLD}" stroke-width="4" stroke-dasharray="10 8"/>'
                              f'<text x="{x + sized[27][0] * k / 2:.1f}" y="{y + bh - 17:.1f}" text-anchor="middle" fill="{GOLD}" style="font:700 25px Inter">as tall as a 27</text>'
                              f'<text x="{(cut + x + bw) / 2:.1f}" y="{y + bh - 17:.1f}" text-anchor="middle" fill="{GOLD}" style="font:700 25px Inter">+20</text>')
            if inches == 49:
                shapes.append(f'<path d="M{x + bw / 2:.1f} {y + bh - (37 if pin else 46):.1f}V{y + bh:.1f}" stroke="{GOLD}" stroke-width="4" stroke-dasharray="10 8"/>')
                for part in (.25, .75):
                    shapes.append(f'<text x="{x + bw * part:.1f}" y="{y + bh - 17:.1f}" text-anchor="middle" fill="{GOLD}" style="font:700 25px Inter">one 27</text>')
            middle = y + (bh / 2 if inches < 34 else 56)
            words = {34: "34 inch ultrawide", 49: "49 inch super ultrawide"}.get(inches, f"{inches} inch")
            size = 40 if inches < 34 else (33 if pin else 36)
            shapes.append(f'<text x="{x + bw / 2:.1f}" y="{middle - 4:.1f}" text-anchor="middle" fill="{ink}" style="font:800 {size}px \'Inter Display\';letter-spacing:-.02em">{words}</text>'
                          f'<text x="{x + bw / 2:.1f}" y="{middle + 30:.1f}" text-anchor="middle" fill="{ink}" style="font:500 {27 if pin else 28}px Inter;letter-spacing:-.01em">{wide:.0f} × {tall:.0f} cm</text>')
            x += bw + gap
    body = f"""
    {header(WHITE, ad=True)}
    <h1 data-fit="{inner}" data-max="{122 if pin else 116}" style="top:{190 if pin else 164}px;color:#fff">Monitor sizes,<br>drawn to scale.</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(shapes)}</svg>
    <p style="top:{lines[1] + (84 if pin else 72)}px;width:{inner}px;color:#fff;font:600 {38 if pin else 41}px/1.4 'Inter';letter-spacing:-.018em;text-wrap:wrap">A 34 inch ultrawide is no taller than a&nbsp;27.<br>A 49 inch is two 27s side by side.</p>
    <p class="small" style="bottom:{60 if pin else 50}px;width:{inner}px;color:rgba(255,255,255,.86)"><b style="font-weight:700;color:#fff">picwise.subby.cloud</b>&ensp;Width × height of the picture, without the&nbsp;frame.</p>"""
    return NAVY, m, body


METAL, SHADE, DARK, GLASS = "#d3dae4", "#a3afc0", "#56647f", "#fff4d2"


def _glass(cx, top, near, far, s):
    """The bulb above its cap: from the cap's own half width out to `far`, then up past the card's edge."""
    return (f'<path d="M{cx - near:.1f} {top + 6:.1f}C{cx - near:.1f} {top - 7 * s:.1f} {cx - far:.1f} {top - 9 * s:.1f} {cx - far:.1f} {top - 21 * s:.1f}V{top - 90 * s:.1f}H{cx + far:.1f}V{top - 21 * s:.1f}'
            f'C{cx + far:.1f} {top - 9 * s:.1f} {cx + near:.1f} {top - 7 * s:.1f} {cx + near:.1f} {top + 6:.1f}Z" fill="{GLASS}"/>')


def _bayonet(cx, floor, s, wide):
    """A bayonet cap `wide` millimetres across, its contacts on `floor`, `s` pixels a millimetre."""
    half, tall = wide * s / 2, 24 * s
    top = floor - 3 * s - tall
    glass = half * 1.02
    return (_glass(cx, top, glass, glass * 2.05, s)
            + f'<rect x="{cx - half - 2.8 * s:.1f}" y="{top + 11 * s:.1f}" width="{2 * half + 5.6 * s:.1f}" height="{3 * s:.1f}" rx="{1.3 * s:.1f}" fill="{SHADE}"/>'
            f'<rect x="{cx - half:.1f}" y="{top:.1f}" width="{2 * half:.1f}" height="{tall:.1f}" rx="{1.4 * s:.1f}" fill="{METAL}"/>'
            f'<rect x="{cx + half * .42:.1f}" y="{top:.1f}" width="{half * .58:.1f}" height="{tall:.1f}" rx="{1.4 * s:.1f}" fill="{SHADE}" fill-opacity=".55"/>'
            f'<rect x="{cx - half:.1f}" y="{top + 2 * s:.1f}" width="{2 * half:.1f}" height="{.9 * s:.1f}" fill="{SHADE}"/>'
            f'<rect x="{cx - half * .92:.1f}" y="{top + tall - 1:.1f}" width="{half * 1.84:.1f}" height="{1.6 * s:.1f}" fill="{DARK}"/>'
            f'<circle cx="{cx - half * .42:.1f}" cy="{top + tall + 1.8 * s:.1f}" r="{1.5 * s:.1f}" fill="{SHADE}"/><circle cx="{cx + half * .42:.1f}" cy="{top + tall + 1.8 * s:.1f}" r="{1.5 * s:.1f}" fill="{SHADE}"/>')


def _screw(cx, floor, s, wide):
    half = wide * s / 2
    turn, turns = (3.9 * s, 4) if wide > 20 else (3.2 * s, 5)
    tall = turn * turns
    top = floor - 5.2 * s - tall
    glass = half * .98
    left, right = [], []
    for i in range(turns):
        a = top + i * turn
        left.append(f"C{cx - half - 1.1 * s:.1f} {a + turn * .1:.1f} {cx - half - 1.1 * s:.1f} {a + turn * .9:.1f} {cx - half:.1f} {a + turn:.1f}")
    for i in reversed(range(turns)):
        a = top + i * turn
        right.append(f"C{cx + half + 1.1 * s:.1f} {a + turn * .9:.1f} {cx + half + 1.1 * s:.1f} {a + turn * .1:.1f} {cx + half:.1f} {a:.1f}")
    threads = "".join(f'<path d="M{cx - half:.1f} {top + i * turn + turn * .25:.1f}L{cx + half:.1f} {top + i * turn - turn * .25 + turn:.1f}" stroke="{SHADE}" stroke-width="{.95 * s:.1f}" stroke-linecap="round"/>' for i in range(turns))
    return (_glass(cx, top, glass, glass * (1.75 if wide > 20 else 2.0), s)
            + f'<path d="M{cx - half:.1f} {top:.1f}{"".join(left)}H{cx + half:.1f}{"".join(right)}Z" fill="{METAL}"/>{threads}'
            f'<path d="M{cx - half * .92:.1f} {top + tall:.1f}H{cx + half * .92:.1f}L{cx + half * .45:.1f} {top + tall + 3.6 * s:.1f}H{cx - half * .45:.1f}Z" fill="{DARK}"/>'
            f'<rect x="{cx - half * .34:.1f}" y="{top + tall + 3.2 * s:.1f}" width="{half * .68:.1f}" height="{2 * s:.1f}" rx="{.8 * s:.1f}" fill="{SHADE}"/>')


def _spot(cx, floor, s, apart, twist):
    """A spotlight's base: its two pins `apart` millimetres centre to centre; twist: GU10's stubs, else thin pins."""
    pin = 7 * s
    base, tall = (27 * s, 13 * s) if twist else (18 * s, 11 * s)
    top = floor - pin - tall
    pins = ""
    for side in (-1, 1):
        x = cx + side * apart * s / 2
        if twist:
            pins += (f'<rect x="{x - 1.5 * s:.1f}" y="{top + tall - 2:.1f}" width="{3 * s:.1f}" height="{pin:.1f}" fill="{SHADE}"/>'
                     f'<rect x="{x - 2.5 * s:.1f}" y="{floor - 3.4 * s:.1f}" width="{5 * s:.1f}" height="{3.4 * s:.1f}" rx="{.9 * s:.1f}" fill="{METAL}"/>')
        else:
            pins += f'<rect x="{x - .8 * s:.1f}" y="{top + tall - 2:.1f}" width="{1.6 * s:.1f}" height="{pin + 2:.1f}" rx="{.7 * s:.1f}" fill="{METAL}"/>'
    return (_glass(cx, top, base / 2, 24 * s, s)
            + f'<rect x="{cx - base / 2:.1f}" y="{top:.1f}" width="{base:.1f}" height="{tall:.1f}" rx="{1.6 * s:.1f}" fill="{DARK}"/>{pins}')


CAPS = [("B22", "Bayonet, 22 mm wide", lambda *a: _bayonet(*a, 22)), ("E27", "Screw, 27 mm wide", lambda *a: _screw(*a, 27)),
        ("GU10", "Twist, pins 10 mm apart", lambda *a: _spot(*a, 10, True)), ("B15", "Bayonet, 15 mm wide", lambda *a: _bayonet(*a, 15)),
        ("E14", "Screw, 14 mm wide", lambda *a: _screw(*a, 14)), ("GU5.3", "Push, pins 5.3 mm apart", lambda *a: _spot(*a, 5.3, False))]


def caps(w, h):
    m = 60
    inner = w - 2 * m
    pin = h > 1400
    gap = 20
    cw = (inner - 2 * gap) / 3
    ch = 418 if pin else 368
    top = 422 if pin else 394
    s = 5.3 if pin else 5.0
    cells = []
    for i, (code, words, draw) in enumerate(CAPS):
        x, y = m + (i % 3) * (cw + gap), top + (i // 3) * (ch + gap)
        floor = y + ch - (150 if pin else 138)
        cx = x + cw / 2
        first, second = words.split(", ")
        cells.append(f'<clipPath id="c{i}"><rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch}" rx="30"/></clipPath>'
                     f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch}" rx="30" fill="{NAVY}"/><g clip-path="url(#c{i})">{draw(cx, floor, s)}</g>'
                     f'<text x="{cx:.1f}" y="{y + ch - 86:.1f}" text-anchor="middle" fill="{GOLD}" style="font:800 50px \'Inter Display\';letter-spacing:-.02em">{code}</text>'
                     f'<text x="{cx:.1f}" y="{y + ch - 50:.1f}" text-anchor="middle" fill="#fff" style="font:600 26px Inter;letter-spacing:-.01em">{first}</text>'
                     f'<text x="{cx:.1f}" y="{y + ch - 20:.1f}" text-anchor="middle" fill="#fff" fill-opacity=".86" style="font:500 {23 if pin else 24}px Inter;letter-spacing:-.015em">{second}</text>')
    body = f"""
    {header(NAVY, ad=True)}
    <h1 data-fit="{inner}" data-max="{112 if pin else 108}" style="top:{168 if pin else 146}px;color:{NAVY}">Which bulb cap<br>do you need?</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(cells)}</svg>
    <p style="top:{top + 2 * ch + gap + (28 if pin else 22)}px;width:{inner}px;color:{NAVY};font:600 {34 if pin else 33}px/1.26 'Inter';letter-spacing:-.015em">The number is millimetres: how wide the cap is, or how far apart the pins&nbsp;are.</p>
    <p class="small" style="bottom:{40 if pin else 28}px;color:{NAVY};font-size:25px"><b style="font-weight:700">picwise.subby.cloud</b>&ensp;Drawn to one scale</p>"""
    return GOLD, m, body


def desk(w, h):
    m = 76
    inner = w - 2 * m
    pin = h > 1400
    # The room: drawn on a board of 100 x 74 units, `u` pixels each.
    u = 8.1 if pin else 7.5
    ox, oy = m + (inner - 100 * u) / 2 + 4, (452 if pin else 396)
    floor = oy + 74 * u
    P = lambda x, y: f"{ox + x * u:.1f} {oy + y * u:.1f}"  # noqa: E731
    line = lambda a, b, colour, width: f'<path d="M{P(*a)}L{P(*b)}" stroke="{colour}" stroke-width="{width * u:.1f}" stroke-linecap="round" fill="none"/>'  # noqa: E731
    body_blue, chair, wood = BLUE, NAVY, "#d8a63c"
    eye, screen_top = (33.6, 12.4), (78, 12.4)
    art = [
        f'<rect x="{m - 26:.1f}" y="{floor:.1f}" width="{inner + 52:.1f}" height="8" rx="4" fill="{NAVY}" fill-opacity=".2"/>',
        # The chair: back, seat, post, foot.
        line((13, 25), (15.5, 45), chair, 3.4), line((15.5, 48.4), (35, 48.4), chair, 4), line((24, 50), (24, 67), chair, 2.4),
        line((13.5, 69.6), (24, 66.4), chair, 2.2), line((34.5, 69.6), (24, 66.4), chair, 2.2),
        *(f'<circle cx="{ox + x * u:.1f}" cy="{oy + 71.8 * u:.1f}" r="{2.1 * u:.1f}" fill="{chair}"/>' for x in (13.5, 24, 34.5)),
        # The desk and what stands on it.
        line((50, 39.4), (97, 39.4), wood, 2.6), line((93, 41), (93, 73), wood, 2.6),
        line((79.5, 14), (79.5, 33.6), NAVY, 2.4), line((81, 26), (85, 37), NAVY, 1.8), line((77, 37.4), (89, 37.4), NAVY, 1.5),
        line((54, 37.6), (68, 37.0), "#6f7f98", 1.5),
        # The person: legs, trunk, head, arm.
        line((24, 43.4), (44.6, 43.4), body_blue, 8), line((44.8, 44), (44.8, 69), body_blue, 6.4), line((44.2, 71.3), (52, 71.3), "#13357c", 4.4),
        line((26.4, 16), (25.2, 24), "#d9946a", 5.6), line((24, 42), (24.6, 25.4), body_blue, 11.6),
        f'<circle cx="{ox + 27.4 * u:.1f}" cy="{oy + 12.2 * u:.1f}" r="{6.9 * u:.1f}" fill="#e9a77c"/>',
        f'<path d="M{P(20.6, 14)}C{P(18.6, 3)} {P(31, 1.4)} {P(34, 7.6)}C{P(29, 8.6)} {P(26.4, 9.4)} {P(25.4, 15.6)}C{P(23.6, 17.4)} {P(21.4, 17)} {P(20.6, 14)}Z" fill="{NAVY}"/>',
        line((26, 25.6), (28.4, 36.2), "#1a54c9", 5.6), line((28.6, 36.4), (51.6, 36.0), "#1a54c9", 4.8), f'<circle cx="{ox + 54.6 * u:.1f}" cy="{oy + 35.6 * u:.1f}" r="{2.6 * u:.1f}" fill="#e9a77c"/>',
        # What is measured.
        f'<path d="M{P(eye[0] + 2.4, eye[1])}L{P(screen_top[0] - .6, screen_top[1])}" stroke="{CORAL}" stroke-width="5" stroke-dasharray="14 11" fill="none"/>',
        f'<circle cx="{ox + eye[0] * u - 6:.1f}" cy="{oy + eye[1] * u:.1f}" r="6" fill="{NAVY}"/>',
    ]
    spots = {1: (56, 12.4), 2: (56, 24.2), 3: (63.4, 32.4), 4: (57.8, 69)}
    for number, (x, y) in spots.items():
        art.append(f'<circle cx="{ox + x * u:.1f}" cy="{oy + y * u:.1f}" r="25" fill="{GOLD}" stroke="{CREAM}" stroke-width="5"/>'
                   f'<text x="{ox + x * u:.1f}" y="{oy + y * u + 12:.1f}" text-anchor="middle" fill="{NAVY}" style="font:800 34px \'Inter Display\'">{number}</text>')
    art.append(f'<path d="M{P(34, 24.2)}H{ox + 51.6 * u:.1f}M{P(60.4, 24.2)}H{ox + 77 * u:.1f}M{P(36, 22.4)}L{P(34, 24.2)}L{P(36, 26)}M{P(75, 22.4)}L{P(77, 24.2)}L{P(75, 26)}" stroke="{NAVY}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    steps = ("Top of the screen level with your eyes", "Screen about an arm’s length away", "Keyboard just below your elbows", "Both feet flat on the floor")
    top, step = (floor + 46, 78) if pin else (floor + 34, 67)
    rows = "".join(f'<div style="position:absolute;left:{m}px;top:{top + i * step:.0f}px;display:flex;align-items:center;gap:22px;color:{NAVY};white-space:nowrap">'
                   f'<span style="flex:none;width:54px;height:54px;border-radius:50%;background:{GOLD};font:800 32px/54px \'Inter Display\';text-align:center">{i + 1}</span>'
                   f'<span style="font:600 {38 if pin else 37}px/1.2 Inter;letter-spacing:-.018em">{words}</span></div>' for i, words in enumerate(steps))
    body = f"""
    {header(NAVY, ad=True)}
    <h1 data-fit="{inner}" data-max="{118 if pin else 110}" style="top:{176 if pin else 146}px;color:{NAVY}">Set up your desk<br>in four checks.</h1>
    <svg style="position:absolute;inset:0" width="{w}" height="{h}">{''.join(art)}</svg>
    {rows}
    <p class="small" style="bottom:{44 if pin else 34}px;width:{inner}px;color:#3d4f66;font-size:25px"><b style="font-weight:700;color:{NAVY}">picwise.subby.cloud</b>&ensp;Advice: Health and Safety Executive, hse.gov.uk</p>"""
    return CREAM, m, body


jan.POSTS = {"3-monitor-sizes": monitors, "4-bulb-caps": caps, "5-desk-checks": desk}

if __name__ == "__main__":
    asyncio.run(jan.main())
