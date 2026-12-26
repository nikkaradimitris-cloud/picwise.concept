"""Three reels of January, 1080 x 1920, 30 fps, each with a sound of its own: the same facts as the pictures of `build_jan*.py`.

    python3 reels.py tyre --stills      # frames to look at: tyre-stills.png
    python3 reels.py tyre bed monitor   # <name>-reel.mp4 and <name>-reel-cover.jpg

Facts (read 26/12/2026, sources in claude/PicWise-social-kampania.md): 205/55 R16 91V = 205 mm wide, wall 55% of it, 16 inch
wheel, 615 kg a tyre, 149 mph; a UK king is 150 cm wide, a European one 160; 27 inch 60 x 34 cm, 34 inch ultrawide 80 x 33 cm,
49 inch 120 x 34 cm. No price, no product, no shop: nothing in them goes stale. "Ad" on each, for the caption leads to our pages.
"""
import argparse, asyncio, subprocess, wave
from pathlib import Path

import numpy as np
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
FPS, W, H = 30, 1080, 1920
CREAM, NAVY, BLUE, GOLD, GREEN, SKY, CORAL = "#f8f5ef", "#0f2442", "#1f5fd6", "#f9bd3b", "#35c07f", "#8fbcff", "#ff9a7a"

BASE = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{width:1080px;height:1920px;overflow:hidden}
body{position:relative;font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased;background:%(back)s;color:%(ink)s}
.s{position:absolute;inset:0}.d{font-family:'Inter Display';font-weight:800;letter-spacing:-.035em;line-height:1}
.l{position:absolute;left:84px;white-space:nowrap}.t{font-weight:600;letter-spacing:-.02em;line-height:1.24}
#brand{position:absolute;left:84px;right:84px;top:216px;display:flex;align-items:center;gap:18px;font:800 46px/1 'Inter Display';letter-spacing:-.025em;z-index:5;color:%(brandink)s}
#brand svg{width:64px;height:64px}#brand i{margin-left:auto;font:600 28px/1 'Inter';letter-spacing:0;padding:10px 17px 11px;border:2px solid currentColor;border-radius:999px;opacity:.86}
.pill{display:inline-block;border-radius:999px;font:700 46px/1 'Inter';padding:18px 28px 20px;letter-spacing:-.01em;background:#f9bd3b;color:#0f2442}
svg text{font-family:'Inter Display','Inter',sans-serif}
</style><body>
<svg width="0" height="0" style="position:absolute"><defs><linearGradient id="g" x1="0.33" y1="0" x2="0.67" y2="1"><stop offset="0" stop-color="#30a0ff"/><stop offset="0.7" stop-color="#1f6cff"/></linearGradient></defs></svg>
%(body)s
<div class="s" id="end" style="background:#0f2442;color:#fff;z-index:9;text-align:center">
 <div id="e0" style="position:absolute;left:0;right:0;top:620px"><svg width="220" height="220" viewBox="0 0 34 34"><rect width="34" height="34" rx="11" fill="url(#g)"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="#fff" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="#fff"/></svg></div>
 <div class="d" id="e1" style="position:absolute;left:0;right:0;top:890px;font-size:150px">picwise</div>
 <div class="t" id="e2" style="position:absolute;left:60px;right:60px;top:1080px;font-size:54px">%(end)s</div>
 <div id="e3" style="position:absolute;left:0;right:0;top:1290px"><span class="pill">picwise.subby.cloud</span></div></div>
<div id="brand"><svg viewBox="0 0 34 34"><rect width="34" height="34" rx="11" fill="%(mark)s"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="%(markink)s" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="%(markink)s"/></svg>picwise<i>Ad</i></div>
<script>
const $=i=>document.getElementById(i),c=x=>Math.max(0,Math.min(1,x)),p=(t,a,b)=>c((t-a)/(b-a)),out=x=>1-Math.pow(1-x,3),io=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,back=x=>1+2.2*Math.pow(x-1,3)+1.2*Math.pow(x-1,2);
const mix=(a,b,x)=>a+(b-a)*x;
function up(id,t,a,d=.45,y=60){const x=out(p(t,a,a+d)),e=$(id);e.style.opacity=x;e.style.transform=`translateY(${(1-x)*y}px)`}
function away(id,t,b,y=-90){const x=io(p(t,b-.3,b)),e=$(id);if(t>=b-.3){e.style.opacity=1-x;e.style.transform=`translateY(${x*y}px)`}}
function bounce(x){if(x<1/2.75)return 7.5625*x*x;if(x<2/2.75)return 7.5625*(x-=1.5/2.75)*x+.75;if(x<2.5/2.75)return 7.5625*(x-=2.25/2.75)*x+.9375;return 7.5625*(x-=2.625/2.75)*x+.984375}
function ending(t,a){const e=$('end');e.style.visibility=t<a?'hidden':'visible';e.style.opacity=p(t,a,a+.3);const x=back(p(t,a+.05,a+.55));$('e0').style.opacity=p(t,a+.05,a+.3);$('e0').style.transform=`scale(${.6+.4*x})`;up('e1',t,a+.2);up('e2',t,a+.4);up('e3',t,a+.6);$('brand').style.opacity=1-p(t,a,a+.2)}
%(script)s
draw(0);
</script>"""

# ---------------------------------------------------------------- how to read a tyre
TEETH = "".join(f'<rect x="-13" y="752" width="26" height="30" rx="4" transform="rotate({a})"/>' for a in range(0, 360, 4))
TYRE = dict(
    back=CREAM, ink=NAVY, mark="#fff", markink=BLUE, brandink="#fff", end="Tyres in stock at UK shops,<br>cheapest first.", long=15.6, cover=1.6,
    body=f"""
<svg class="s" width="1080" height="1920"><g id="wheel" transform="translate(540 250)"><g fill="#12161f">{TEETH}</g><circle r="764" fill="#12161f"/><circle r="744" fill="none" stroke="#2a3140" stroke-width="3"/>
<circle r="500" fill="{BLUE}"/><circle r="500" fill="none" stroke="#2a3140" stroke-width="10"/>
<path id="arc" d="M-684 0A684 684 0 0 0 684 0" fill="none"/><text font-size="158" font-weight="800" letter-spacing="-2"><textPath href="#arc" startOffset="50%" text-anchor="middle"><tspan id="k1" fill="{GOLD}">205</tspan><tspan id="k0" fill="#8b93a3">/</tspan><tspan id="k2" fill="{SKY}">55</tspan> <tspan id="k3" fill="#ffffff">R16</tspan> <tspan id="k4" fill="{GREEN}">91</tspan><tspan id="k5" fill="{CORAL}">V</tspan></textPath></text></g></svg>
<div class="d" id="h" style="position:absolute;left:0;right:0;top:350px;text-align:center;color:#fff;font-size:116px">How to read<br>a tyre</div>
<div id="card" style="position:absolute;left:70px;top:1130px;width:940px;height:400px;border-radius:44px;background:#12161f;color:#fff"><div class="d" id="big" style="position:absolute;left:48px;top:46px;font-size:150px"></div>
<div class="t" id="say" style="position:absolute;left:50px;top:226px;font-size:56px;white-space:nowrap"></div><svg id="pic" style="position:absolute;right:26px;top:40px" width="330" height="320" viewBox="0 0 330 320"></svg></div>
<div class="t" id="last" style="position:absolute;left:84px;right:84px;top:1180px;font-size:62px">It is written on the side of yours. Your handbook says which size to buy.</div>""",
    script=f"""
const S=[['205','{GOLD}','205 mm wide,<br>wall to wall'],['55','{SKY}','the wall is 55%<br>of the width'],['R16','#ffffff','for a wheel of<br>16 inches'],['91','{GREEN}','carries up to<br>615 kg a tyre'],['V','{CORAL}','up to 149 mph']];
const ar=(x0,y0,x1,y1,k)=>`<path d="M${{x0}} ${{y0}}L${{x1}} ${{y1}}" stroke="${{k}}" stroke-width="7" stroke-linecap="round" marker-start="url(#m)" marker-end="url(#m)"/>`;
const mk=k=>`<defs><marker id="m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${{k}}"/></marker></defs>`;
function pic(i,q){{const k=S[i][1],m=mk(k);
 if(i==0)return m+`<rect x="85" y="70" width="160" height="236" rx="46" fill="#2a3140"/>${{[0,1,2,3,4].map(j=>`<path d="M100 ${{104+j*42}}l65 16l65-16" stroke="#12161f" stroke-width="9" fill="none"/>`).join('')}}`+ar(165-80*q,34,165+80*q,34,k);
 if(i==1)return m+`<circle cx="165" cy="165" r="142" fill="#2a3140"/><circle cx="165" cy="165" r="78" fill="#8b93a3"/>`+ar(165,165+82,165,165+82+56*q,k);
 if(i==2)return m+`<circle cx="165" cy="165" r="142" fill="#2a3140"/><circle cx="165" cy="165" r="86" fill="#5c6880"/>`+ar(165-82*q,165,165+82*q,165,k);
 if(i==3)return m+`<circle cx="165" cy="238" r="76" fill="#2a3140"/><circle cx="165" cy="238" r="40" fill="#8b93a3"/><g transform="translate(0 ${{-70*(1-q)}})" opacity="${{q}}"><path d="M95 156h140l-18-104h-104z" fill="${{k}}"/><circle cx="165" cy="38" r="17" fill="none" stroke="${{k}}" stroke-width="10"/><text x="165" y="124" text-anchor="middle" font-size="52" font-weight="800" fill="#12161f">615</text></g>`;
 const a=Math.PI*(1-.82*q),x=165+118*Math.cos(a),y=230-118*Math.sin(a);return `<path d="M25 230A140 140 0 0 1 305 230" fill="none" stroke="#2a3140" stroke-width="30"/><path d="M25 230A140 140 0 0 1 305 230" fill="none" stroke="${{k}}" stroke-width="30" stroke-dasharray="${{440*.82*q}} 999"/><path d="M165 230L${{x}} ${{y}}" stroke="#fff" stroke-width="12" stroke-linecap="round"/><circle cx="165" cy="230" r="18" fill="#fff"/>`}}
function draw(t){{
 const roll=-150*Math.pow(1-p(t,0,1.5),3);$('wheel').setAttribute('transform',`translate(540 250) rotate(${{roll}})`);
 const at=(t-2.0)/2.05,i=Math.floor(at),on=t>=2.0&&i<5;
 for(let j=1;j<=5;j++)$('k'+j).setAttribute('opacity',on?(j==i+1?1:.22):1);$('k0').setAttribute('opacity',on?.22:1);
 $('card').style.opacity=on||t<12.6&&t>2?1-io(p(t,12.05,12.4)):0;
 if(on){{const u=(at-i)*2.05;$('big').textContent=S[i][0];$('big').style.color=S[i][1];$('say').innerHTML=S[i][2];const x=out(p(u,0,.35));for(const e of ['big','say']){{$(e).style.opacity=x;$(e).style.transform=`translateX(${{(1-x)*-40}}px)`}}$('pic').innerHTML=pic(i,out(p(u,.15,.8)));if(i==0)$('card').style.transform=`translateY(${{(1-out(p(u,0,.4)))*120}}px)`,$('card').style.opacity=out(p(u,0,.3))}}
 up('last',t,12.3);
 ending(t,13.9)}}""",
    ticks=[2.0 + 2.05 * i for i in range(5)] + [12.3],
)

# ---------------------------------------------------------------- is a king 150 or 160
BED = dict(
    back=CREAM, ink=NAVY, mark="url(#g)", markink="#fff", brandink=NAVY, end="Mattresses in stock at UK shops,<br>by size.", long=14.4, cover=2.2,
    body=f"""
<div class="l d" id="h1" style="top:340px;font-size:128px">Is a king bed</div><div class="l d" id="h2" style="top:474px;font-size:128px"><span style="color:{BLUE}">150</span> or <span style="color:{BLUE}">160</span> cm</div><div class="l d" id="h3" style="top:608px;font-size:128px">wide?</div>
<div class="l d" id="q1" style="top:340px;font-size:128px">European king:</div><div class="l d" id="q2" style="top:474px;font-size:128px">160 cm.</div><div class="l t" id="q3" style="top:640px;font-size:60px">It won’t fit a UK frame.</div>
<div class="l d" id="r1" style="top:340px;font-size:128px">UK king:</div><div class="l d" id="r2" style="top:474px;font-size:128px;color:{BLUE}">150 cm.</div><div class="l t" id="r3" style="top:640px;font-size:56px">Measure the frame, not the name.</div>
<svg class="s" id="bed" width="1080" height="1920"><g id="matt"><rect id="mrect" x="-400" y="-150" width="800" height="150" rx="34"/><path id="mline" d="M-370 -75H370" stroke-width="5" stroke-dasharray="16 14" fill="none"/><text id="mtext" y="-60" text-anchor="middle" font-size="62" font-weight="800"></text></g>
<g fill="{NAVY}"><rect x="127" y="1290" width="38" height="190" rx="10"/><rect x="915" y="1290" width="38" height="190" rx="10"/><rect x="127" y="1400" width="826" height="34" rx="8"/><rect x="150" y="1480" width="0" height="0"/></g>
<path d="M60 1482H1020" stroke="#cfc7b8" stroke-width="6"/><g id="inner"><path d="M165 1530V1560M915 1530V1560M165 1545H915" stroke="{NAVY}" stroke-width="5" fill="none"/><rect x="420" y="1510" width="240" height="70" fill="{CREAM}"/><text x="540" y="1563" text-anchor="middle" font-size="50" font-weight="800" fill="{NAVY}">150 cm</text></g>
<g id="mark"></g></svg>
<div class="s" id="sizes"><div class="l d" style="top:340px;font-size:112px">UK bed sizes,</div><div class="l d" style="top:456px;font-size:112px">drawn to scale.</div><svg class="s" width="1080" height="1920" id="rows"></svg></div>""",
    script=f"""
const R=[['Single',90,'#fbe4ae','{NAVY}'],['Small double',120,'{GOLD}','{NAVY}'],['Double',135,'#b9d2ff','{NAVY}'],['King',150,'{BLUE}','#fff'],['Super king',180,'{NAVY}','#fff']];
function matt(w,y,fill,ink,words,tilt){{$('mrect').setAttribute('x',-w/2);$('mrect').setAttribute('width',w);$('mrect').setAttribute('fill',fill);$('mline').setAttribute('d',`M${{-w/2+26}} -112H${{w/2-26}}`);$('mline').setAttribute('stroke',ink);$('mline').setAttribute('opacity',.35);$('mtext').textContent=words;$('mtext').setAttribute('fill',ink);$('mtext').setAttribute('y',-38);$('matt').setAttribute('transform',`translate(540 ${{y}}) rotate(${{tilt}})`)}}
function draw(t){{
 for(const [k,a] of [['h1',-1],['h2',-1],['h3',-1]]){{up(k,t,a);away(k,t,2.9)}}
 up('q1',t,2.95);up('q2',t,3.05);up('q3',t,4.4);for(const k of ['q1','q2','q3'])away(k,t,6.5);
 up('r1',t,6.55);up('r2',t,6.65);up('r3',t,8.0);for(const k of ['r1','r2','r3'])away(k,t,9.9);
 $('inner').setAttribute('opacity',p(t,.2,.6));
 $('matt').setAttribute('opacity',1);let m='';
 if(t<3.1){{matt(775,1130+16*Math.sin(t*2.6)-430*io(p(t,2.6,3.1)),'#fff','{NAVY}','?',0);$('mrect').setAttribute('stroke','{NAVY}');$('mrect').setAttribute('stroke-width',5)}}
 else if(t<6.4){{const x=bounce(p(t,3.1,4.1)),o=io(p(t,6.0,6.4));matt(800,mix(700,1290,x)-o*900,'#fff','{NAVY}','160 cm',0);$('mrect').setAttribute('stroke','{NAVY}');$('mrect').setAttribute('stroke-width',5);
  const q=out(p(t,4.2,4.5))*(1-o);m=`<g opacity="${{q}}"><circle cx="905" cy="1090" r="${{66*back(p(t,4.2,4.6))}}" fill="{CORAL}"/><path d="M880 1065l50 50M930 1065l-50 50" stroke="#fff" stroke-width="15" stroke-linecap="round"/></g><g opacity="${{q}}" fill="{CORAL}"><rect x="140" y="1262" width="25" height="28"/><rect x="915" y="1262" width="25" height="28"/></g>`}}
 else{{const x=bounce(p(t,6.7,7.7));matt(750,mix(700,1400,x),'{BLUE}','#fff','150 cm',0);$('mrect').setAttribute('stroke-width',0);const q=out(p(t,7.75,8.05));m=`<g opacity="${{q}}"><circle cx="905" cy="1090" r="${{66*back(p(t,7.75,8.15))}}" fill="{GREEN}"/><path d="M876 1092l20 21l38-44" stroke="#fff" stroke-width="15" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>`}}
 $('mark').innerHTML=m;
 const b=1-io(p(t,9.6,9.9));$('bed').style.opacity=b;$('sizes').style.visibility=t<9.85?'hidden':'visible';$('sizes').style.opacity=p(t,9.85,10.15);
 $('rows').innerHTML=R.map((r,i)=>{{const x=out(p(t,9.95+.14*i,10.5+.14*i)),w=r[1]*5*x,y=660+i*170;return `<rect x="${{540-w/2}}" y="${{y}}" width="${{w}}" height="146" rx="30" fill="${{r[2]}}"/><text x="540" y="${{y+66}}" text-anchor="middle" font-size="46" font-weight="700" fill="${{r[3]}}" opacity="${{x}}">${{r[0]}}</text><text x="540" y="${{y+120}}" text-anchor="middle" font-size="46" font-weight="600" fill="${{r[3]}}" opacity="${{x}}">${{r[1]}} cm</text>`}}).join('');
 ending(t,12.7)}}""",
    ticks=[3.85, 7.4, 9.95, 10.09, 10.23, 10.37, 10.51],
)

# ---------------------------------------------------------------- is a 34 bigger than a 27
MONITOR = dict(
    back=NAVY, ink="#fff", mark="url(#g)", markink="#fff", brandink="#fff", end="Monitors in stock at UK shops,<br>by size.", long=14.2, cover=1.4,
    body=f"""
<div class="l d" id="h1" style="top:340px;font-size:124px">Is a 34 inch</div><div class="l d" id="h2" style="top:470px;font-size:124px">monitor taller</div><div class="l d" id="h3" style="top:600px;font-size:124px">than a <span style="color:{GOLD}">27?</span></div>
<div class="l d" id="q1" style="top:340px;font-size:124px">No. It is</div><div class="l d" id="q2" style="top:470px;font-size:124px;color:{GOLD}">20 cm wider.</div>
<div class="l d" id="r1" style="top:340px;font-size:124px">And a 49 is</div><div class="l d" id="r2" style="top:470px;font-size:124px;color:{GOLD}">two 27s.</div><div class="l t" id="r3" style="top:640px;font-size:60px">Side by side: 120 cm of desk.</div>
<div class="l d" id="z1" style="top:760px;font-size:124px">Measure</div><div class="l d" id="z2" style="top:890px;font-size:124px">your desk</div><div class="l d" id="z3" style="top:1020px;font-size:124px;color:{GOLD}">first.</div>
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=f"""
const K=7.5;function scr(x,y,w,h,fill,ink,a,b,o=1){{return `<g opacity="${{o}}"><rect x="${{x}}" y="${{y}}" width="${{w*K}}" height="${{h*K}}" rx="16" fill="${{fill}}"/><text x="${{x+w*K/2}}" y="${{y+h*K/2-4}}" text-anchor="middle" font-size="54" font-weight="800" fill="${{ink}}">${{a}}</text><text x="${{x+w*K/2}}" y="${{y+h*K/2+52}}" text-anchor="middle" font-size="40" font-weight="600" fill="${{ink}}">${{b}}</text></g>`}}
const foot=(x,y,o)=>`<g opacity="${{o}}" fill="#6b7a94"><rect x="${{x-22}}" y="${{y}}" width="44" height="62"/><rect x="${{x-100}}" y="${{y+58}}" width="200" height="14" rx="7"/></g>`;
function draw(t){{
 for(const [k,a] of [['h1',-1],['h2',-1],['h3',-1]]){{up(k,t,a);away(k,t,2.7)}}
 up('q1',t,2.75);up('q2',t,3.9);for(const k of ['q1','q2'])away(k,t,6.6);
 up('r1',t,6.65);up('r2',t,8.0);up('r3',t,8.6);for(const k of ['r1','r2','r3'])away(k,t,10.7);
 let s='';
 if(t<6.6){{const m=io(p(t,2.8,3.7)),o=1-io(p(t,6.3,6.6)),x34=240,y34=mix(1210,1130,m);const x27=mix(315,240,m),y27=mix(800,1130,m);
  s+=foot(x34+300,y34+248,o)+foot(x27+225,y27+255,o*(1-m));s+=scr(x34,y34,80,33,'{BLUE}','#fff',m>.5?'':'34 inch',m>.5?'':'80 × 33 cm',o);
  s+=scr(x27,y27,60,34,'{GOLD}','{NAVY}','27 inch','60 × 34 cm',o);
  const q=out(p(t,3.8,4.3))*o;s+=`<g opacity="${{q}}"><text x="${{x34+525}}" y="${{y34+118}}" text-anchor="middle" font-size="50" font-weight="800" fill="#fff">+20</text><text x="${{x34+525}}" y="${{y34+168}}" text-anchor="middle" font-size="40" font-weight="600" fill="#fff">cm</text><path d="M110 ${{y34}}H970M110 ${{y34+252}}H970" stroke="#fff" stroke-width="4" stroke-dasharray="14 12" opacity=".7"/></g>`}}
 else if(t<10.7){{const o=1-io(p(t,10.4,10.7)),q=out(p(t,6.8,7.4)),m=io(p(t,7.5,8.1)),y=1130;s+=foot(540,y+255,q*o);s+=scr(90,y,120,34,'{BLUE}','#fff',m>.4?'':'49 inch',m>.4?'':'120 × 34 cm',q*o);
  s+=scr(mix(-480,90,m)+4*m,y,59,34,'{GOLD}','{NAVY}','27 inch','60 × 34 cm',o)+scr(mix(1110,540,m)+4*m,y,59,34,'{GOLD}','{NAVY}','27 inch','60 × 34 cm',o)}}
 $('v').innerHTML=s;
 up('z1',t,10.75);up('z2',t,10.9);up('z3',t,11.05);
 ending(t,12.5)}}""",
    ticks=[3.6, 8.0, 10.75, 10.9, 11.05],
)

REELS = {"tyre": TYRE, "bed": BED, "monitor": MONITOR}


def sound(path: Path, long: float, ticks: list[float], end: float, seed: int) -> None:
    """Soft plucks, a knock where something lands or turns, a chord at the end: written here, no one else's."""
    rate = 44100
    n = int(rate * long)
    out = np.zeros(n + 3 * rate)

    def add(at, sound_, gain):
        i = int(at * rate)
        out[i:i + len(sound_)] += gain * sound_[: max(0, len(out) - i)]

    def pluck(freq, last=0.9):
        t = np.arange(int(rate * last)) / rate
        return (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)) * np.exp(-t * 5.2) * np.minimum(1, t / 0.004)

    def knock():
        t = np.arange(int(rate * 0.18)) / rate
        return np.sin(2 * np.pi * (150 * np.exp(-t * 18) + 70) * t) * np.exp(-t * 24)

    sets = [[(293.66, 369.99, 440.0, 587.33), (246.94, 293.66, 369.99, 493.88), (196.0, 293.66, 392.0, 493.88), (220.0, 277.18, 329.63, 440.0)],
            [(261.63, 329.63, 392.0, 493.88), (220.0, 261.63, 329.63, 392.0), (174.61, 261.63, 329.63, 440.0), (196.0, 246.94, 293.66, 392.0)],
            [(329.63, 415.3, 493.88, 659.25), (277.18, 329.63, 415.3, 554.37), (220.0, 329.63, 440.0, 554.37), (246.94, 369.99, 493.88, 622.25)]]
    chords, beat, t, k = sets[seed % 3], 60 / (100 + 4 * seed), 0.0, 0
    order = [[0, 2, 1, 3, 2, 1, 3, 2], [0, 1, 2, 3, 2, 3, 1, 2], [0, 3, 2, 1, 2, 3, 2, 1]][seed % 3]
    while t < end:
        chord = chords[(k // 8) % 4]
        add(t, pluck(chord[order[k % 8]]), 0.16)
        if k % 8 == 0:
            low = np.arange(int(rate * 1.6)) / rate
            add(t, np.sin(np.pi * chord[0] * low) * np.exp(-low * 2.2) * np.minimum(1, low / 0.01), 0.20)
        t += beat / 2
        k += 1
    for at in ticks:
        add(at, knock(), 0.42)
    for i, freq in enumerate(chords[0]):
        add(end + 0.1 * i, pluck(freq * 2 if i == 0 else freq, 1.9), 0.20)
    out = out[:n] * np.minimum(1, (n - np.arange(n)) / (rate * 0.7))
    out = np.tanh(out * 1.1)
    out = out / np.abs(out).max() * 0.72
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1); handle.setsampwidth(2); handle.setframerate(rate)
        handle.writeframes((out * 32767).astype("<i2").tobytes())


async def main(names: list[str], stills: bool) -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for seed, name in enumerate(REELS):
            if name not in names:
                continue
            reel = REELS[name]
            page = await browser.new_page(viewport={"width": W, "height": H})
            page.on("pageerror", lambda error: print("page error:", error))
            await page.set_content(BASE % reel)
            await page.evaluate("document.fonts.ready")
            if stills:
                from PIL import Image

                sheet = Image.new("RGB", (8 * 278, 2 * 500), "#888")
                for i in range(16):
                    await page.evaluate("t=>draw(t)", reel["long"] * (i + 0.35) / 16)
                    await page.screenshot(path=str(HERE / "still.jpg"), type="jpeg", quality=88)
                    sheet.paste(Image.open(HERE / "still.jpg").resize((270, 480)), (4 + (i % 8) * 278, 10 + (i // 8) * 500))
                sheet.save(HERE / f"{name}-stills.png")
                continue
            sound(HERE / f"{name}.wav", reel["long"], reel["ticks"], reel["long"] - 1.7, seed)
            part = HERE / f"{name}-part.mp4"
            film = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-i", str(HERE / f"{name}.wav"),
                 "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-color_range", "tv", "-vf", "scale=in_range=pc:out_range=tv",
                 "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(part)], stdin=subprocess.PIPE)
            for i in range(round(FPS * reel["long"])):
                await page.evaluate("t=>draw(t)", i / FPS)
                film.stdin.write(await page.screenshot(type="jpeg", quality=92))
            film.stdin.close()
            if film.wait() == 0:
                part.rename(HERE / f"{name}-reel.mp4")
            await page.evaluate("t=>draw(t)", reel["cover"])
            await page.screenshot(path=str(HERE / f"{name}-reel-cover.jpg"), type="jpeg", quality=92)
        await browser.close()


if __name__ == "__main__":
    asked = argparse.ArgumentParser(); asked.add_argument("names", nargs="+", choices=list(REELS)); asked.add_argument("--stills", action="store_true")
    given = asked.parse_args()
    asyncio.run(main(given.names, given.stills))
