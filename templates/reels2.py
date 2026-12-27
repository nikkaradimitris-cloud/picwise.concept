"""Eight more reels of January, made as those of `reels.py` (same page, sound and film): the pictures of `build_bf.py`, `build_jan2.py` and
`build_jan3.py` as videos of 13 to 17 seconds.

    python3 reels2.py friday --stills     # frames to look at: friday-stills.png
    python3 reels2.py friday tv ...       # <name>-reel.mp4 and <name>-reel-cover.jpg

Facts: the same as the pictures, sources in claude/PicWise-social-kampania.md. Black Friday: 22,471 products of 78 shops, the lowest price from
27 to 30/11 against 20/11 (`data/black_friday_2026.json`); it leads to a page of prices, not to products, and carries no "Ad". The others lead to
pages of products: "Ad" on each. No price of a product, no shop, no count of a day: nothing in them goes stale.
"""
import argparse, asyncio, importlib.util, sys
from pathlib import Path

HERE = Path(__file__).parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


reels = _load("reels", HERE / "reels.py")
jan2 = _load("build_jan2", HERE.parent / "build_jan2.py")
CREAM, NAVY, BLUE, GOLD, GREEN, SKY, CORAL = reels.CREAM, reels.NAVY, reels.BLUE, reels.GOLD, reels.GREEN, reels.SKY, reels.CORAL
TAG = "M3 10.6V4.4C3 3.6 3.6 3 4.4 3h6.2c.7 0 1.4.3 1.9.8l7.9 7.900c1 1 1 2.600 0 3.600l-5.100 5.100c-1 1-2.600 1-3.600 0L3.800 12.500C3.300 12 3 11.300 3 10.600z"


def lines(key, rows, *, top=340, size=124, step=None, colours=None, ink=""):
    """Large lines, one under the other: ids key1, key2 ..."""
    step = step or round(size * 1.05)
    colours = colours or {}
    return "".join(f'<div class="l d" id="{key}{i + 1}" style="top:{top + i * step}px;font-size:{size}px;{f"color:{colours[i]}" if i in colours else ink}">{words}</div>' for i, words in enumerate(rows))


def small(key, words, top, size=58, ink=""):
    return f'<div class="l t" id="{key}" style="top:{top}px;font-size:{size}px;{ink}">{words}</div>'


CROSS = f'<circle r="66" fill="{CORAL}"/><path d="M-25 -25l50 50M25 -25l-50 50" stroke="#fff" stroke-width="15" stroke-linecap="round"/>'
TICK = f'<circle r="66" fill="{GREEN}"/><path d="M-29 2l20 21l38-44" stroke="#fff" stroke-width="15" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
# Lines that come and go: show(['a1','a2'], from, to), one after the other.
SHOW = """
function show(ids,t,a,b,gap=.12){ids.forEach((k,i)=>{up(k,t,a+gap*i);if(b)away(k,t,b)})}
const mark=(x,y,q,k)=>`<g transform="translate(${x} ${y}) scale(${back(Math.max(.001,q))})" opacity="${Math.min(1,q*3)}">${k}</g>`;
const bar=(x,y1,y2,k,w=6,cap=16)=>`<path d="M${x} ${y1}V${y2}M${x-cap} ${y1}h${2*cap}M${x-cap} ${y2}h${2*cap}" stroke="${k}" stroke-width="${w}" stroke-linecap="round" fill="none"/>`;
const wide=(y,x1,x2,k,w=6,cap=16)=>`<path d="M${x1} ${y}H${x2}M${x1} ${y-cap}v${2*cap}M${x2} ${y-cap}v${2*cap}" stroke="${k}" stroke-width="${w}" stroke-linecap="round" fill="none"/>`;
const txt=(x,y,s,z,k,a='middle',w=800,o=1)=>`<text x="${x}" y="${y}" text-anchor="${a}" font-size="${z}" font-weight="${w}" fill="${k}" opacity="${o}" letter-spacing="-.02em">${s}</text>`;
"""

# ---------------------------------------------------------------- was Black Friday cheaper
FRIDAY = dict(
    back=NAVY, ink="#fff", mark="url(#g)", markink="#fff", brandink="#fff", end="What prices really did,<br>checked every night.", long=17.0, cover=1.5,
    body=f"""<style>#brand i{{display:none}}</style>
{lines("h", ["Was Black", "Friday really", "cheaper?"], size=136, colours={2: GOLD})}
{small("n0", "We followed", 350)}<div class="l d" id="n1" style="top:430px;font-size:226px;color:{GOLD};font-variant-numeric:tabular-nums">0</div>{small("n2", "products in 78 UK shops.", 680)}
{lines("a", ["4 in 100", "cost less."], colours={0: GREEN})}{lines("b", ["3 in 100", "cost more."], colours={0: GOLD})}{lines("d", ["The rest", "did not change."])}
{lines("z", ["See a sale tag?", "Check the last", "30 nights first."], top=640, size=128, colours={2: GOLD})}
<svg class="s" id="v" width="1080" height="1920"></svg>
<div class="t" id="f" style="position:absolute;left:84px;right:84px;top:1546px;font-size:33px;font-weight:500;letter-spacing:-.01em;color:#c3cede">Lowest price from Black Friday to Cyber Monday<br>against a week earlier. November 2026.</div>""",
    script=SHOW + f"""
const LESS=[23,38,54,71],MORE=[17,46,85];
const tag=(x,y,s,k,r=0,o=1)=>`<g transform="translate(${{x}} ${{y}}) rotate(${{r}}) scale(${{s}}) translate(-12 -12)" opacity="${{o}}"><path d="{TAG}" fill="${{k}}"/><circle cx="7.6" cy="7.6" r="1.7" fill="{NAVY}"/></g>`;
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.5,0);
 let s='';
 if(t<2.9){{const o=1-io(p(t,2.3,2.6)),r=9*Math.sin(t*3.1)*Math.exp(-t*.25);s+=`<g transform="translate(540 940) rotate(${{r}})" opacity="${{o}}"><path d="M0 0V130" stroke="#fff" stroke-opacity=".5" stroke-width="6"/><g transform="translate(0 330)"><rect x="-330" y="-190" width="660" height="380" rx="44" fill="{GOLD}"/><circle cx="0" cy="-148" r="20" fill="{NAVY}"/>${{txt(0,62,'SALE',200,'{NAVY}')}}${{txt(0,146,'Black Friday',62,'{NAVY}','middle',700)}}</g></g>`}}
 up('n0',t,2.6);up('n1',t,2.7);up('n2',t,3.0);for(const k of ['n0','n1','n2'])away(k,t,5.3);
 $('n1').textContent=Math.round(22471*out(p(t,2.8,4.2))).toLocaleString('en-GB');
 const X0=140,Y0=700,P=89;
 if(t>2.8&&t<13.1){{const o=1-io(p(t,12.7,13.05)),g=out(p(t,5.6,6.1)),m=out(p(t,8.0,8.5)),e=out(p(t,10.4,10.9));
  for(let i=0;i<100;i++){{const r=Math.floor(i/10),c0=i%10,q=out(p(t,3.0+.012*i,3.5+.012*i)),x=X0+c0*P,shift=mix(140,0,io(p(t,5.0,5.5)));let y=Y0+r*P+shift+(1-q)*-260,k='#ffffff',a=mix(.30,.30,1),z=3.35;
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

# ---------------------------------------------------------------- how wide is a 55 inch TV
TV = dict(
    back=NAVY, ink="#fff", mark="url(#g)", markink="#fff", brandink="#fff", end="TV stands in stock at UK shops,<br>cheapest first.", long=14.6, cover=1.5,
    body=f"""
{lines("h", ["Is a 55 inch TV", "55 inches", "wide?"], size=128, colours={1: GOLD})}
{lines("a", ["No. They run", "corner to", "corner."], size=128, colours={2: GOLD})}
{lines("b", ["It is 122 cm", "wide."], size=128, colours={0: GOLD})}
{lines("d", ["Measure your", "stand, not", "the box."], size=128, colours={1: GOLD})}
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=SHOW + f"""
const K=6.7,TVS=[[75,166,'#2a4d8f','#fff'],[65,144,'{BLUE}','#fff'],[55,122,'{GOLD}','{NAVY}'],[43,95,'{SKY}','{NAVY}'],[32,71,'#fff','{NAVY}']];
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.5,0);show(['a1','a2','a3'],t,2.55,5.6);show(['b1','b2'],t,5.65,8.3);show(['d1','d2','d3'],t,8.35,0);
 let s='';const w=122*K,h=w*9/16,x=540-w/2,y=880;
 if(t<8.35){{const o=1-io(p(t,8.0,8.3)),d=out(p(t,2.9,3.9)),m=out(p(t,5.9,6.6)),fade=1-io(p(t,5.5,5.8));
  s+=`<g opacity="${{o}}"><rect x="${{x-14}}" y="${{y-14}}" width="${{w+28}}" height="${{h+28}}" rx="22" fill="#05101f"/><rect x="${{x}}" y="${{y}}" width="${{w}}" height="${{h}}" rx="10" fill="{BLUE}"/><path d="M${{x+w*.16}} ${{y+h}}L${{x+w*.46}} ${{y}}H${{x+w*.62}}L${{x+w*.32}} ${{y+h}}Z" fill="#fff" fill-opacity=".08"/><rect x="${{x+120}}" y="${{y+h+14}}" width="20" height="46" fill="#6b7a94"/><rect x="${{x+w-140}}" y="${{y+h+14}}" width="20" height="46" fill="#6b7a94"/><rect x="100" y="${{y+h+58}}" width="880" height="26" rx="8" fill="#6b7a94"/>
  ${{t<2.7?txt(540,y+h/2+76,'55″',220,'#fff','middle',800,1-io(p(t,2.35,2.65))):''}}
  <g opacity="${{fade}}"><path d="M${{x+22}} ${{y+22}}L${{mix(x+22,x+w-22,d)}} ${{mix(y+22,y+h-22,d)}}" stroke="{GOLD}" stroke-width="12" stroke-linecap="round" opacity="${{p(t,2.85,2.95)}}"/><g opacity="${{p(t,3.7,4.0)}}"><rect x="378" y="${{y+h/2-66}}" width="324" height="132" rx="66" fill="{GOLD}"/>${{txt(540,y+h/2+26,'55 inch',74,'{NAVY}')}}</g></g>
  <g opacity="${{p(t,5.85,5.95)}}">${{wide(y+h+150,540-w/2*m,540+w/2*m,'{GOLD}',10,24)}}${{txt(540,y+h+250,'122 cm',92,'{GOLD}','middle',800,p(t,6.4,6.7))}}</g></g>`}}
 else{{const k=5.45,floor=1500;TVS.forEach((r,i)=>{{const q=out(p(t,8.5+.16*(4-i),9.0+.16*(4-i))),W=r[1]*k,Hh=W*9/16;s+=`<g opacity="${{q}}" transform="translate(0 ${{(1-q)*60}})"><rect x="88" y="${{floor-Hh}}" width="${{W}}" height="${{Hh}}" rx="12" fill="${{r[2]}}" stroke="{NAVY}" stroke-width="6"/>${{txt(88+W-22,floor-Hh+52,r[0]+' inch: '+r[1]+' cm',42,r[3],'end')}}</g>`}});s+=`<rect x="88" y="1512" width="905" height="40" rx="10" fill="#fff" fill-opacity=".2"/>`}}
 $('v').innerHTML=s;ending(t,12.6)}}""",
    ticks=[2.9, 5.9, 8.5, 8.66, 8.82, 8.98, 9.14],
)


# ---------------------------------------------------------------- which bulb cap
def _big(draw, scale):
    return draw(0, 0, scale)


CAPS = [("B22", "Bayonet:", "push and turn", "22 mm wide", 22, jan2._bayonet), ("E27", "Screw", "", "27 mm wide", 27, jan2._screw)]
BULB = dict(
    back=GOLD, ink=NAVY, mark="#0f2442", markink=GOLD, brandink=NAVY, end="Lights in stock at UK shops,<br>cheapest first.", long=15.4, cover=1.5,
    body=f"""
{lines("h", ["Bulb gone?", "Look at the", "number on it."], size=132)}
{lines("a", ["B22", "22 mm wide."], size=132)}{small("a3", "Bayonet: push and turn.", 640, 62)}
{lines("b", ["E27", "27 mm wide."], size=132)}{small("b3", "The big screw.", 640, 62)}
{lines("d", ["GU10", "Pins 10 mm apart."], size=118)}{small("d3", "Spotlights: push and twist.", 610, 62)}
{lines("w", ["The number is", "millimetres."], size=124)}
<svg class="s" id="v" width="1080" height="1920"><defs><clipPath id="card"><rect x="110" y="800" width="860" height="700" rx="60"/></clipPath></defs>
<g id="one"><rect x="110" y="800" width="860" height="700" rx="60" fill="{NAVY}"/><g clip-path="url(#card)">
<g id="c1">{jan2._bayonet(540, 1330, 13.5, 22)}</g><g id="c2">{jan2._screw(540, 1330, 13.5, 27)}</g><g id="c3">{jan2._spot(540, 1330, 13.5, 10, True)}</g></g><g id="mm"></g></g>
<g id="six">{"".join(f'<g id="s{i}"><rect x="{84 + (i % 3) * 312}" y="{690 + (i // 3) * 420}" width="288" height="396" rx="34" fill="{NAVY}"/><svg x="{84 + (i % 3) * 312}" y="{690 + (i // 3) * 420}" width="288" height="250"><g>{draw(144, 236, 5.4)}</g></svg><text x="{84 + (i % 3) * 312 + 144}" y="{690 + (i // 3) * 420 + 318}" text-anchor="middle" font-size="66" font-weight="800" fill="{GOLD}">{code}</text><text x="{84 + (i % 3) * 312 + 144}" y="{690 + (i // 3) * 420 + 364}" text-anchor="middle" font-size="31" font-weight="600" fill="#fff">{words.split(", ")[1].replace(" wide", "").replace(" apart", "")}</text></g>' for i, (code, words, draw) in enumerate(jan2.CAPS))}</g></svg>""",
    script=SHOW + f"""
const M=[[1,2.6,5.4,22,'22 mm'],[2,5.4,8.2,27,'27 mm'],[3,8.2,11.0,10,'10 mm']];
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.5,0);show(['a1','a2','a3'],t,2.55,5.3);show(['b1','b2','b3'],t,5.35,8.1);show(['d1','d2','d3'],t,8.15,10.9);show(['w1','w2'],t,10.95,0);
 const one=1-io(p(t,10.7,11.0));$('one').setAttribute('opacity',one);
 for(const [i,a,b] of M){{const q=i==1?1:out(p(t,a,a+.35)),o=i==1?1-p(t,5.2,5.4):Math.min(p(t,a,a+.2),1-p(t,b-.2,b));$('c'+i).setAttribute('opacity',o);$('c'+i).setAttribute('transform',`translate(${{(1-q)*260}} 0) rotate(${{i==1&&t<2.5?3*Math.sin(t*4):0}} 540 800)`)}}
 let s='';for(const [i,a,b,mm,w] of M){{const q=out(p(t,a+.45,a+.95)),o=Math.min(p(t,a+.4,a+.5),1-p(t,b-.2,b));if(o>0)s+=`<g opacity="${{o}}">${{wide(1392,540-mm*13.5/2*q,540+mm*13.5/2*q,'{GOLD}',9,22)}}${{txt(540,1480,w,64,'{GOLD}','middle',800,p(t,a+.8,a+1))}}</g>`}}
 $('mm').innerHTML=s;
 $('six').setAttribute('opacity',t<10.9?0:1);for(let i=0;i<6;i++){{const q=out(p(t,11.0+.12*i,11.45+.12*i));$('s'+i).setAttribute('opacity',q);$('s'+i).setAttribute('transform',`translate(0 ${{(1-q)*80}})`)}}
 ending(t,13.6)}}""",
    ticks=[2.6, 5.4, 8.2, 11.0, 11.12, 11.24, 11.36, 11.48, 11.6],
)

# ---------------------------------------------------------------- how high to hang a pendant light
# Someone at a table, side on, as in the picture of the desk: a board of 74 units from the floor, two centimetres each.
def sitter(clothes, arm, hair):
    at = lambda *points: "M" + "L".join(f"{x} {y}" for x, y in points)  # noqa: E731
    line = lambda points, ink, width: f'<path d="{at(*points)}" stroke="{ink}" stroke-width="{width}" stroke-linecap="round" fill="none"/>'  # noqa: E731
    chair = "#b9ab90"
    return (line([(13.4, 24), (15.6, 47.5)], chair, 2.8) + line([(15.6, 49), (35, 49)], chair, 3.2) + line([(16.4, 50), (14.4, 73)], chair, 2.4) + line([(34, 50), (35.4, 73)], chair, 2.4)
            + line([(24, 44), (43.5, 44)], clothes, 8) + line([(43.8, 45), (43.8, 69)], clothes, 6.4) + line([(43.4, 71.6), (50.5, 71.6)], NAVY, 4)
            + line([(26.4, 16), (25.2, 24)], "#d9946a", 5.6) + line([(24, 42), (24.6, 25.4)], clothes, 11.6) + '<circle cx="27.4" cy="12.2" r="6.9" fill="#e9a77c"/>'
            + f'<path d="M20.6 14C18.6 3 31 1.4 34 7.6C29 8.6 26.4 9.4 25.4 15.6C23.6 17.4 21.4 17 20.6 14Z" fill="{hair}"/>' + line([(26, 25.8), (29, 34.6)], arm, 5.4)
            + line([(29.2, 34.8), (43, 34.2)], arm, 4.6) + f'<circle cx="45.4" cy="34" r="2.6" fill="#e9a77c"/><circle cx="32.9" cy="12.4" r=".8" fill="{NAVY}"/>')


PENDANT = dict(
    back=CREAM, ink=NAVY, mark="url(#g)", markink="#fff", brandink=NAVY, end="Pendant lights in stock<br>at UK shops, cheapest first.", long=15.0, cover=1.4,
    body=f"""
{lines("h", ["How high do you", "hang a pendant?"], size=118)}
{lines("a", ["Too low: it hides", "who you are with."], size=112, colours={0: "#d8563a"})}
{lines("b", ["Too high:", "it dazzles."], size=118, colours={0: "#d8563a"})}
{lines("d", ["60 to 80 cm", "above the table."], size=118, colours={0: BLUE})}
{lines("w", ["Kitchen island:", "75 to 90 cm."], size=118, colours={1: BLUE})}
<svg class="s" id="v" width="1080" height="1920"></svg>
<svg style="display:none"><g id="left">{sitter(BLUE, "#1a54c9", NAVY)}</g><g id="right">{sitter("#35c07f", "#2aa56b", "#6b4a2f")}</g></svg>""",
    script=SHOW + f"""
const K=3.9,FL=1600,TB=FL-75*K,CX=540,TOP=682,U=2*K,EY=FL-61.6*U,EX=-60+34.6*U;
function draw(t){{
 show(['h1','h2'],t,-1,2.4,0);show(['a1','a2'],t,2.45,5.2);show(['b1','b2'],t,5.25,7.7);show(['d1','d2'],t,7.75,10.5);show(['w1','w2'],t,10.55,0);
 let hgt=mix(70,36,io(p(t,2.3,2.9)));hgt=mix(hgt,131,io(p(t,5.0,5.7)));hgt=mix(hgt,70,io(p(t,7.6,8.3)));hgt=mix(hgt,82.5,io(p(t,10.4,10.9)));
 const y=TB-hgt*K,sw=t<2.4?4*Math.sin(t*3)*Math.exp(-t*.5):0,R=30*K,isl=io(p(t,10.4,10.8)),ppl=1-isl;
 const low=Math.min(p(t,3.0,3.3),1-p(t,5.0,5.2)),high=Math.min(p(t,5.8,6.1),1-p(t,7.5,7.7)),ok=p(t,8.4,8.8),spread=Math.min(292,R*.9+hgt*1.5);
 let s=`<rect x="0" y="${{FL}}" width="1080" height="6" fill="{NAVY}" fill-opacity=".14"/>`;
 s+=`<g opacity="${{ppl}}"><g transform="translate(-60 ${{FL-74*U}}) scale(${{U}})">${{$('left').innerHTML}}</g><g transform="translate(1140 ${{FL-74*U}}) scale(${{-U}} ${{U}})">${{$('right').innerHTML}}</g></g>`;
 s+=`<path d="M${{CX-R*.92}} ${{y}}L${{CX-spread}} ${{TB}}H${{CX+spread}}L${{CX+R*.92}} ${{y}}Z" fill="{GOLD}" fill-opacity=".34"/>`;
 s+=`<g opacity="${{ppl}}"><rect x="238" y="${{TB}}" width="604" height="20" rx="8" fill="{NAVY}"/><path d="M322 ${{TB+16}}L306 ${{FL}}M758 ${{TB+16}}L774 ${{FL}}" stroke="{NAVY}" stroke-width="18"/></g>`;
 s+=`<g opacity="${{isl}}"><rect x="150" y="${{TB}}" width="780" height="26" rx="8" fill="{NAVY}"/><rect x="200" y="${{TB+26}}" width="680" height="${{FL-TB-26}}" fill="{NAVY}" fill-opacity=".16"/></g>`;
 s+=`<g opacity="${{low}}" stroke="#d8563a" stroke-width="8" stroke-dasharray="18 13"><path d="M${{EX}} ${{EY}}H${{CX-R*.8}}M${{1080-EX}} ${{EY}}H${{CX+R*.8}}"/></g>`;
 s+=`<path d="M${{EX}} ${{EY}}H${{1080-EX}}" stroke="{GREEN}" stroke-width="8" stroke-dasharray="18 13" opacity="${{ok*ppl}}"/>`;
 s+=`<g opacity="${{high}}" stroke="{GOLD}" stroke-width="9" stroke-linecap="round" stroke-dasharray="26 20" stroke-dashoffset="${{-t*70}}"><path d="M${{CX-70}} ${{y+26}}L${{EX+34}} ${{EY-26}}M${{CX-30}} ${{y+34}}L${{EX+40}} ${{EY-4}}M${{CX+70}} ${{y+26}}L${{1080-EX-34}} ${{EY-26}}M${{CX+30}} ${{y+34}}L${{1080-EX-40}} ${{EY-4}}"/></g>`;
 s+=`<g transform="rotate(${{sw}} ${{CX}} ${{TOP}})"><path d="M${{CX}} ${{TOP}}V${{y-R*.8}}" stroke="{NAVY}" stroke-width="7"/><path d="M${{CX-R}} ${{y}}A${{R}} ${{R*.9}} 0 0 1 ${{CX+R}} ${{y}}Z" fill="{BLUE}"/><ellipse cx="${{CX}}" cy="${{y}}" rx="${{R*.93}}" ry="9" fill="{GOLD}"/></g><rect x="${{CX-56}}" y="${{TOP-12}}" width="112" height="20" rx="8" fill="{NAVY}"/>`;
 if(low>0)s+=mark(CX,y-R*.38,low,`{CROSS}`);
 if(high>0)s+=mark(CX,TB-118,high,`{CROSS}`);
 if(ok>0){{const x=CX+R+30,q=out(p(t,8.4,8.9));s+=`<g opacity="${{ok}}">${{bar(x,mix((y+TB)/2,y,q),mix((y+TB)/2,TB-4,q),'{NAVY}',8,17)}}</g><g opacity="${{1-isl}}">${{mark(CX,TB-84,ok,`<g transform="scale(.8)">{TICK}</g>`)}}</g>`}}
 $('v').innerHTML=s;ending(t,13.1)}}""",
    ticks=[2.9, 5.7, 8.3, 10.8],
)

NEW = {"friday": FRIDAY, "tv": TV, "bulb": BULB, "pendant": PENDANT}

if __name__ == "__main__":
    asked = argparse.ArgumentParser(); asked.add_argument("names", nargs="+"); asked.add_argument("--stills", action="store_true")
    given = asked.parse_args()
    extra = HERE / "reels3.py"
    if extra.exists():
        NEW.update(_load("reels3", extra).MORE)
    reels.REELS.clear(); reels.REELS.update(NEW)
    asyncio.run(reels.main(given.names, given.stills))
