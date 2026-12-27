"""The other four of January's reels: rings, bar stools, necklaces, the desk. Made and filmed by `reels2.py`."""
import math
import sys

r2 = sys.modules.get("__main__") if hasattr(sys.modules.get("__main__"), "SHOW") else sys.modules["reels2"]
reels = r2.reels
CREAM, NAVY, BLUE, GOLD, GREEN, SKY, CORAL = r2.CREAM, r2.NAVY, r2.BLUE, r2.GOLD, r2.GREEN, r2.SKY, r2.CORAL
SHOW, CROSS, TICK, lines, small = r2.SHOW, r2.CROSS, r2.TICK, r2.lines, r2.small
RED = "#d8563a"

# ---------------------------------------------------------------- UK ring sizes
SIZES = [("J", 48.7), ("K", 50.0), ("L", 51.2), ("M", 52.5), ("N", 53.8), ("O", 55.1), ("P", 56.3), ("Q", 57.6), ("R", 58.9), ("S", 60.2), ("T", 61.4), ("U", 62.7)]
RING = dict(
    back=BLUE, ink="#fff", mark="#fff", markink=BLUE, brandink="#fff", end="Rings in stock at UK shops,<br>cheapest first.", long=15.0, cover=1.4,
    body=f"""
{lines("h", ["Planning a", "surprise?"], size=140)}
{lines("a", ["Borrow a ring", "that fits."], size=132)}
{lines("b", ["Measure across", "the inside."], size=128, colours={1: GOLD})}
{lines("d", ["17.1 mm", "is a UK N."], size=140, colours={0: GOLD})}
{lines("w", ["Measure twice.", "Save the chart."], size=126)}
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=SHOW + f"""
const Z={[[letter, round(around / math.pi, 1)] for letter, around in SIZES]};
function ring(x,y,r,o=1,gem=0){{return `<g opacity="${{o}}"><circle cx="${{x}}" cy="${{y}}" r="${{r+26}}" fill="none" stroke="{GOLD}" stroke-width="52"/><circle cx="${{x}}" cy="${{y}}" r="${{r+44}}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="6"/>${{gem?`<g transform="translate(${{x}} ${{y-r-64}})" opacity="${{gem}}"><path d="M-92 -66H92L132 -10L0 116L-132 -10Z" fill="#dbeaff"/><path d="M-92 -66L-46 -10L0 -66L46 -10L92 -66M-132 -10H132M-46 -10L0 116L46 -10" fill="none" stroke="{BLUE}" stroke-width="7" stroke-linejoin="round"/></g>`:''}}</g>`}}
const glint=(x,y,q)=>`<path transform="translate(${{x}} ${{y}}) scale(${{q}}) rotate(${{q*40}})" d="M0 -60C6 -14 14 -6 60 0C14 6 6 14 0 60C-6 14 -14 6 -60 0C-14 -6 -6 -14 0 -60Z" fill="#fff"/>`;
function draw(t){{
 show(['h1','h2'],t,-1,2.4,0);show(['a1','a2'],t,2.45,4.9);show(['b1','b2'],t,4.95,7.6);show(['d1','d2'],t,7.65,10.2);show(['w1','w2'],t,10.25,0);
 let s='';
 if(t<10.4){{const o=1-io(p(t,9.95,10.25)),gem=1-io(p(t,2.3,2.8)),y=1140,R=250,x=540,m=out(p(t,5.2,6.0));
  s+=ring(x,y,R,o,gem);if(t<2.6)s+=glint(700,790,Math.max(0,Math.sin(t*3.4)))+glint(410,850,Math.max(0,Math.sin(t*3.4+2)));
  if(t>5.0){{const q=Math.min(p(t,5.05,5.2),1-p(t,7.5,7.7));s+=`<g opacity="${{q}}">${{wide(y,x-R*m,x+R*m,'#fff',12,30)}}</g>`;
   const tag=Math.min(p(t,5.9,6.2),o),yy=t>7.6?150*io(p(t,7.6,8.0)):0;s+=`<g opacity="${{tag}}"><rect x="${{x-160}}" y="${{y+yy-62}}" width="320" height="124" rx="62" fill="#fff"/>${{txt(x,y+yy+25,'17.1 mm',68,'{BLUE}')}}</g>`}}
  if(t>7.8)s+=`<g opacity="${{Math.min(p(t,7.85,8.05),o)}}" transform="translate(${{x}} ${{y+30}}) scale(${{back(Math.max(.001,p(t,7.85,8.3)))}})">${{txt(0,0,'N',300,'#fff')}}</g>`}}
 else Z.forEach((r,i)=>{{const q=out(p(t,10.4+.06*i,10.8+.06*i)),x=212+(i%4)*219,y=790+Math.floor(i/4)*262,R=r[1]*4.05,on=r[0]=='N';s+=`<g opacity="${{q}}" transform="translate(0 ${{(1-q)*50}})"><circle cx="${{x}}" cy="${{y}}" r="${{R+9}}" fill="${{on?'{GOLD}':'none'}}" stroke="{GOLD}" stroke-width="18"/>${{txt(x,y+24,r[0],70,on?'{NAVY}':'#fff')}}${{txt(x,y+R+66,r[1].toFixed(1)+' mm',38,'#fff','middle',600)}}</g>`}});
 $('v').innerHTML=s;ending(t,13.1)}}""",
    ticks=[2.8, 5.2, 7.9, 10.4, 10.6, 10.8, 11.0],
)

# ---------------------------------------------------------------- what height of bar stool
STOOL = dict(
    back=CREAM, ink=NAVY, mark="url(#g)", markink="#fff", brandink=NAVY, end="Bar stools in stock at UK shops,<br>cheapest first.", long=15.2, cover=1.4,
    body=f"""
{lines("h", ["What height of", "bar stool do", "you need?"], size=126)}
{lines("a", ["Kitchen worktop?", "75 cm is too tall."], size=112, colours={1: RED})}
{lines("b", ["Seat at", "60 to 65 cm."], size=132, colours={1: BLUE})}
{lines("d", ["Breakfast bar?", "70 to 80 cm."], size=128, colours={1: BLUE})}
{lines("w", ["Leave 25 to 30 cm", "for your knees."], size=112, colours={0: "#b57a00"})}
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=SHOW + f"""
const K=7.0,FL=1590;
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.4,0);show(['a1','a2'],t,2.45,5.1);show(['b1','b2'],t,5.15,7.8);show(['d1','d2'],t,7.85,10.5);show(['w1','w2'],t,10.55,0);
 const top=mix(90,105,io(p(t,7.7,8.3))),seat=mix(mix(75,61,io(p(t,5.0,5.6))),75.5,io(p(t,7.8,8.4))),slide=t<2.4?0:out(p(t,2.5,3.2));
 const Y=FL-top*K,b=3.8*K,sy=FL-seat*K,sx=mix(-260,430,slide),L=560;
 const bad=Math.min(p(t,3.3,3.6),1-p(t,4.95,5.15)),ok=p(t,5.7,6.0),clear=(top-3.8-seat);
 let s=`<rect x="0" y="${{FL}}" width="1080" height="6" fill="{NAVY}" fill-opacity=".14"/>`;
 s+=`<rect x="600" y="${{Y+b}}" width="330" height="${{top*K-b}}" fill="{NAVY}" fill-opacity=".16"/><rect x="${{L-250}}" y="${{Y}}" width="${{1080-L+250-70}}" height="${{b}}" rx="8" fill="{NAVY}"/>`;
 if(t<2.6)s+=`<g opacity="${{1-io(p(t,2.2,2.5))}}">${{txt(410,FL-190+8*Math.sin(t*4),'?',330,'{GOLD}')}}</g>`;
 s+=`<g><path d="M${{sx-11*K}} ${{sy+4*K}}L${{sx-17*K}} ${{FL-3}}M${{sx+11*K}} ${{sy+4*K}}L${{sx+17*K}} ${{FL-3}}M${{sx-14.6*K}} ${{FL-24*K}}H${{sx+14.6*K}}" stroke="{BLUE}" stroke-width="${{2.8*K}}" stroke-linecap="round" fill="none"/><rect x="${{sx-17*K}}" y="${{sy}}" width="${{34*K}}" height="${{5.6*K}}" rx="${{2.8*K}}" fill="{BLUE}"/></g>`;
 if(bad>0)s+=`<g opacity="${{bad}}">${{bar(sx,Y+b+6,sy-6,'{RED}',10,24)}}</g>`+mark(840,Y+b+190,bad,`{CROSS}`);
 if(ok>0){{const q=out(p(t,5.7,6.2));s+=`<g opacity="${{ok}}">${{bar(sx,mix((Y+b+sy)/2,Y+b+8,q),mix((Y+b+sy)/2,sy-8,q),'{GOLD}',12,26)}}</g>`;const big=1+.10*Math.max(0,Math.sin(Math.max(0,t-10.6)*5))*(t>10.6?1:0);s+=`<g opacity="${{p(t,6.0,6.3)}}" transform="translate(${{sx+44}} ${{(Y+b+sy)/2+2}}) scale(${{big}})">${{txt(0,18,Math.round(clear)+' cm',62,'#8a5d00','start')}}</g>`;
  s+=`<g opacity="${{p(t,5.9,6.2)}}">${{bar(150,sy,FL-6,'{NAVY}',8,20)}}<path d="M170 ${{sy}}H${{sx-18*K}}" stroke="{NAVY}" stroke-opacity=".35" stroke-width="4" stroke-dasharray="9 11"/><g transform="translate(112 ${{(sy+FL)/2}}) rotate(-90)">${{txt(0,0,t<8.1?'60–65 cm':'70–80 cm',64,'{NAVY}')}}</g></g>`;s+=mark(840,Y+b+190,Math.min(ok,1),`{TICK}`)}}
 s+=txt(765,FL-60,t<8.0?'90 cm':'105 cm',58,'{NAVY}','middle',800,.75);
 $('v').innerHTML=s;ending(t,13.2)}}""",
    ticks=[3.2, 5.6, 8.4, 10.6],
)

# ---------------------------------------------------------------- necklace lengths
CHAINS = [[14, 35, "a choker"], [16, 41, "base of the throat"], [18, 46, "on the collarbone"], [20, 51, "just below it"], [24, 61, "top of the bust"], [30, 76, "middle of the chest"]]
NECK = dict(
    back=CREAM, ink=NAVY, mark="url(#g)", markink="#fff", brandink=NAVY, end="Necklaces in stock at UK shops,<br>cheapest first.", long=15.6, cover=1.5,
    body=f"""
{lines("h", ["Where does an", "18 inch chain sit?"], size=116, colours={1: BLUE})}
<div class="l d" id="n1" style="top:340px;font-size:150px"></div><div class="l t" id="n2" style="top:510px;font-size:70px"></div>
{lines("w", ["Buying a gift?", "Measure one they", "already wear."], size=104, top=330)}
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=SHOW + f"""
const C={CHAINS!r},K=34,CX=540,BS=930,N=5.9*K,ST=BS-1.9*K,T0=2.6,ST2=[2.6,3.9,5.2,7.2,8.4,9.6,11.0];
const low=cm=>BS+.7*K+Math.max(0,cm-35)/2*.80*K;
const chain=(cm,k,w,o)=>{{const l=low(cm),h=l-ST,s=N*.985;return `<g opacity="${{o}}"><path d="M${{CX-s}} ${{ST}}C${{CX-s*.96}} ${{ST+h*.6}} ${{CX-s*.52}} ${{l}} ${{CX}} ${{l}}S${{CX+s*.96}} ${{ST+h*.6}} ${{CX+s}} ${{ST}}" fill="none" stroke="${{k}}" stroke-width="${{w}}" stroke-linecap="round"/><circle cx="${{CX}}" cy="${{l+12}}" r="${{w*1.8}}" fill="${{k}}"/></g>`}};
const G=v=>BS+v*K,F=v=>CX+v*K;
const body=`<path d="M${{CX-N}} ${{G(-6.6)}}C${{CX-N}} ${{G(-1.2)}} ${{CX-N*1.05}} ${{G(-.3)}} ${{F(-11.5)}} ${{G(1.7)}}C${{F(-17.5)}} ${{G(3.6)}} ${{F(-19.4)}} ${{G(6.2)}} ${{F(-19.4)}} ${{G(11)}}V1620H${{F(19.4)}}V${{G(11)}}C${{F(19.4)}} ${{G(6.2)}} ${{F(17.5)}} ${{G(3.6)}} ${{F(11.5)}} ${{G(1.7)}}C${{CX+N*1.05}} ${{G(-.3)}} ${{CX+N}} ${{G(-1.2)}} ${{CX+N}} ${{G(-6.6)}}Z" fill="{NAVY}"/><path d="M${{CX-N}} ${{G(-6.5)}}C${{F(-6.2)}} ${{G(-3.6)}} ${{F(6.2)}} ${{G(-3.6)}} ${{CX+N}} ${{G(-6.5)}}Z" fill="#0a1830"/>`;
function draw(t){{
 show(['h1','h2'],t,-1,2.5,0);show(['w1','w2','w3'],t,11.05,0);
 let i=-1;for(let j=0;j<6;j++)if(t>=ST2[j])i=j;const on=i>=0&&t<11.0;
 const o=on?Math.min(p(t,ST2[i],ST2[i]+.25),i==5?1-p(t,10.75,11.0):1):0;$('n1').style.opacity=o;$('n2').style.opacity=o;
 if(on){{$('n1').textContent=C[i][0]+' in, '+C[i][1]+' cm';$('n1').style.color=C[i][0]==18?'{BLUE}':'{NAVY}';$('n2').textContent=C[i][2]}}
 let s=body;
 if(t<2.6)s+=chain(35+(41+30*Math.max(0,Math.sin(t*1.9)))*.55,'{GOLD}',9,1-io(p(t,2.3,2.6)));
 if(on){{const q=io(p(t,ST2[i],ST2[i]+.45)),from=i?C[i-1][1]:35;for(let j=0;j<i;j++)s+=chain(C[j][1],'#f6e2b4',4,C[j][0]==18?.9:.45);s+=chain(mix(from,C[i][1],q),'{GOLD}',C[i][0]==18?13:9,1)}}
 if(t>=11.0)s+=chain(46,'{GOLD}',13,p(t,11.0,11.4));
 $('v').innerHTML=`<g ${{t>=11?'transform="translate(0 0)"':''}}>${{s}}</g>`;ending(t,13.6)}}""",
    ticks=[2.6, 3.9, 5.2, 7.2, 8.4, 9.6, 11.05],
)


# ---------------------------------------------------------------- the desk in four checks
def person():
    line = lambda points, ink, width: '<path d="M' + "L".join(f"{x} {y}" for x, y in points) + f'" stroke="{ink}" stroke-width="{width}" stroke-linecap="round" fill="none"/>'  # noqa: E731
    return (line([(13, 25), (15.5, 45)], NAVY, 3.4) + line([(15.5, 48.4), (35, 48.4)], NAVY, 4) + line([(24, 50), (24, 67)], NAVY, 2.4) + line([(13.5, 69.6), (24, 66.4), (34.5, 69.6)], NAVY, 2.2)
            + "".join(f'<circle cx="{x}" cy="71.8" r="2.1" fill="{NAVY}"/>' for x in (13.5, 24, 34.5))
            + line([(50, 39.4), (97, 39.4)], "#d8a63c", 2.6) + line([(93, 41), (93, 73)], "#d8a63c", 2.6)
            + line([(24, 43.4), (44.6, 43.4)], BLUE, 8) + "@LEG@" + line([(26.4, 16), (25.2, 24)], "#d9946a", 5.6) + line([(24, 42), (24.6, 25.4)], BLUE, 11.6)
            + '<circle cx="27.4" cy="12.2" r="6.9" fill="#e9a77c"/>' + f'<path d="M20.6 14C18.6 3 31 1.4 34 7.6C29 8.6 26.4 9.4 25.4 15.6C23.6 17.4 21.4 17 20.6 14Z" fill="{NAVY}"/><circle cx="32.8" cy="12.4" r=".85" fill="{NAVY}"/>')


FRONT, BACK = person().split("@LEG@")
DESK = dict(
    back=CREAM, ink=NAVY, mark="url(#g)", markink="#fff", brandink=NAVY, end="Office chairs in stock<br>at UK shops, cheapest first.", long=16.2, cover=1.4,
    body=f"""
{lines("h", ["Does your desk", "pass these", "four checks?"], size=128, colours={2: BLUE})}
{lines("a", ["1. Top of the", "screen level", "with your eyes."], size=118)}
{lines("b", ["2. Screen an", "arm’s length", "away."], size=118)}
{lines("d", ["3. Keyboard", "just below", "your elbows."], size=118)}
{lines("k", ["4. Both feet", "flat on", "the floor."], size=118)}
{lines("w", ["How many", "did you pass?"], size=128)}
<div class="t" id="src" style="position:absolute;left:84px;top:1560px;font-size:34px;font-weight:500;color:#3d4f66;letter-spacing:-.01em">Advice: Health and Safety Executive</div>
<svg class="s" id="v" width="1080" height="1920"></svg>""",
    script=SHOW + f"""
const U=9.3,X0=66,Y0=810,FRONT=`{FRONT}`,BACK=`{BACK}`;
const ln=(a,k,w)=>`<path d="M${{a.map(q=>q.join(' ')).join('L')}}" stroke="${{k}}" stroke-width="${{w}}" stroke-linecap="round" fill="none"/>`;
function draw(t){{
 show(['h1','h2','h3'],t,-1,2.4,0);show(['a1','a2','a3'],t,2.45,4.9);show(['b1','b2','b3'],t,4.95,7.2);show(['d1','d2','d3'],t,7.25,9.5);show(['k1','k2','k3'],t,9.55,11.9);show(['w1','w2'],t,11.95,0);
 const scr=mix(5,0,io(p(t,2.9,3.6))),far=mix(-8,0,io(p(t,5.2,5.9))),key=mix(-6,0,io(p(t,7.5,8.1))),foot=1-io(p(t,9.9,10.5));
 const c1=p(t,3.6,3.9),c2=p(t,5.9,6.2),c3=p(t,8.1,8.4),c4=p(t,10.5,10.8);
 let s=`<rect x="0" y="${{Y0+74*U}}" width="1080" height="6" fill="{NAVY}" fill-opacity=".14"/><g transform="translate(${{X0}} ${{Y0}}) scale(${{U}})">`;
 s+=FRONT;
 // the leg: on its toes, then flat
 s+=ln([[44.8,44],[44.8-1.5*foot,69-3*foot]],'{BLUE}',6.4)+(foot>0?`<g transform="rotate(${{32*foot}} 51 72)">${{ln([[44.2,71.3],[52,71.3]],'#13357c',4.4)}}</g>`:ln([[44.2,71.3],[52,71.3]],'#13357c',4.4));
 s+=BACK;
 const kx=key,ah=mix(-5,0,io(p(t,7.5,8.1)));
 s+=ln([[26,25.6],[28.4,36.2+ah*.2]],'#1a54c9',5.6)+ln([[28.6,36.4+ah*.2],[51.6,36.0+ah]],'#1a54c9',4.8)+`<circle cx="54.6" cy="${{35.6+ah}}" r="2.6" fill="#e9a77c"/>`;
 if(ah<-.05)s+=`<rect x="55" y="${{38.3+ah}}" width="14" height="${{-ah}}" fill="#c9b98f"/>`;
 s+=ln([[54,37.6+ah],[68,37.0+ah]],'#6f7f98',1.5);
 s+=`<g transform="translate(${{far}} ${{scr}})">${{ln([[79.5,14],[79.5,33.6]],'{NAVY}',2.4)}}</g>${{ln([[81+far,27],[85+far,37]],'{NAVY}',1.8)}}${{ln([[77+far,37.4],[89+far,37.4]],'{NAVY}',1.5)}}`;
 const g=(q)=>q>0?'{GREEN}':'{RED}';
 if(t>2.6){{const o=t<4.9?p(t,2.6,2.8):.0;s+=`<path d="M36 12.4H${{77.8+far}}" stroke="${{g(c1)}}" stroke-width=".8" stroke-dasharray="1.8 1.4" opacity="${{o}}"/>`}}
 if(t>5.0&&t<7.2){{s+=`<path d="M36 22.4H${{77+far}}M38 20.6L36 22.4L38 24.200M${{75+far}} 20.6L${{77+far}} 22.4L${{75+far}} 24.2" stroke="${{g(c2)}}" stroke-width=".9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>`}}
 if(t>7.3&&t<9.5){{s+=`<path d="M20 34.4H72" stroke="${{g(c3)}}" stroke-width=".8" stroke-dasharray="1.8 1.4"/>`}}
 if(t>9.6&&t<11.9){{s+=`<path d="M38 74.2H60" stroke="${{g(c4)}}" stroke-width="1.6" stroke-linecap="round"/>`}}
 s+='</g>';
 [[c1,0],[c2,1],[c3,2],[c4,3]].forEach(([q,i])=>{{const x=150+i*130,y=1530-0;}});
 const at=[[c1,57,12.4,2.6,4.9],[c2,57,22.4,5.0,7.2],[c3,40,28.0,7.3,9.5],[c4,60,64,9.6,11.9]];
 at.forEach(([q,x,y,a,b])=>{{if(q>0&&t<b+.1)s+=`<g opacity="${{1-p(t,b-.15,b+.05)}}">${{mark(X0+x*U,Y0+y*U,q,`<g transform="scale(.72)">{TICK}</g>`)}}</g>`}});
 if(t>11.9)for(let i=0;i<4;i++)s+=mark(174+i*170,690,p(t,12.1+.14*i,12.5+.14*i),`{TICK}`);
 $('src').style.opacity=1-p(t,14.0,14.2);
 $('v').innerHTML=s;ending(t,14.2)}}""",
    ticks=[3.6, 5.9, 8.1, 10.5, 12.1, 12.24, 12.38, 12.52],
)

MORE = {"ring": RING, "stool": STOOL, "neck": NECK, "desk": DESK}
