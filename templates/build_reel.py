"""PicWise reel: the UK price check in 17 seconds, 1080 x 1920, 30 fps, with a sound of its own.

Every figure is the night's, read from the page /uk-price-check on the day: NIGHT, WHOLE, SHOPS, DOWN, UP, BACK. The two charts
are drawn examples and say so. No product, no shop, no price of a real thing: nothing in it goes stale but the figures.

    python3 build_reel.py --stills        # six frames to look at, stills.png
    python3 build_reel.py                 # price-check-reel.mp4 and its cover
"""
import argparse, asyncio, json, math, subprocess, wave
from pathlib import Path

import numpy as np
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
FIGURES = {"night": "26 December 2026", "whole": 70529, "shops": 93, "down": 2944, "up": 1816, "back": 157}
FPS, LONG = 30, 17.0
W, H = 1080, 1920

PAGE = r"""<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#0f2442}
body{position:relative;font-family:'Inter',sans-serif;color:#fff;-webkit-font-smoothing:antialiased}
.s{position:absolute;inset:0;opacity:0;will-change:transform,opacity}
.d{font-family:'Inter Display';font-weight:800;letter-spacing:-.035em;line-height:1}
.l{position:absolute;left:84px;white-space:nowrap}
.gold{color:#f9bd3b}.green{color:#35c07f}
#brand{position:absolute;left:84px;top:236px;display:flex;align-items:center;gap:18px;font:800 46px/1 'Inter Display';letter-spacing:-.025em}
#brand svg{width:64px;height:64px}
#hang{position:absolute;left:540px;top:712px;width:0;height:0;transform-origin:0 0}
#tag{position:absolute;left:-250px;top:96px;width:500px;height:690px;transform-style:preserve-3d}
#tag>div{position:absolute;inset:0;border-radius:44px;backface-visibility:hidden}
#front{background:#f9bd3b;color:#0f2442;clip-path:polygon(22% 0,78% 0,100% 16%,100% 100%,0 100%,0 16%)}
#back{background:#f8f5ef;color:#0f2442;transform:rotateY(180deg);clip-path:polygon(22% 0,78% 0,100% 16%,100% 100%,0 100%,0 16%)}
.hole{position:absolute;left:50%;top:44px;width:48px;height:48px;margin-left:-24px;border-radius:50%;background:#0f2442}
.bar{position:absolute;left:84px;height:54px;border-radius:0 10px 10px 0}
.card{position:absolute;left:70px;width:940px;border-radius:44px;background:#f8f5ef;color:#0f2442}
.eg{position:absolute;right:38px;top:34px;font:600 28px/1 'Inter';color:#566278}
.pill{display:inline-block;border-radius:999px;font:700 38px/1 'Inter';padding:18px 28px 20px;letter-spacing:-.01em}
</style><body>
<div id="brand"><svg viewBox="0 0 34 34"><defs><linearGradient id="g" x1="0.33" y1="0" x2="0.67" y2="1"><stop offset="0" stop-color="#30a0ff"/><stop offset="0.7" stop-color="#1f6cff"/></linearGradient></defs><rect width="34" height="34" rx="11" fill="url(#g)"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="#fff" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="#fff"/></svg>picwise</div>

<div class="s" id="s1">
  <div class="l d" id="a1" style="top:350px;font-size:150px">Is the sale</div>
  <div class="l d" id="a2" style="top:502px;font-size:150px">price <span class="gold">real?</span></div>
  <div id="hang"><svg style="position:absolute;left:-60px;top:-14px" width="120" height="190"><path d="M60 14V176" stroke="#dfe8f7" stroke-width="5" fill="none"/><circle cx="60" cy="14" r="13" fill="#dfe8f7"/></svg>
    <div id="tag"><div id="front"><div class="hole"></div><div class="d" style="position:absolute;left:0;right:0;top:170px;text-align:center;font-size:118px">SALE</div>
      <div class="d" style="position:absolute;left:0;right:0;top:310px;text-align:center;font-size:206px;letter-spacing:-.05em">50%</div><div class="d" style="position:absolute;left:0;right:0;top:532px;text-align:center;font-size:92px">OFF</div></div>
      <div id="back"><div class="hole"></div><div style="position:absolute;left:0;right:0;top:150px;text-align:center;font:700 40px/1 'Inter'">the last 30 nights</div>
      <svg style="position:absolute;left:46px;top:240px" width="408" height="360"><path d="M0 300H408M0 20H408" stroke="#d9d2c4" stroke-width="3"/><path d="M0 270H170V60H300V270H408" fill="none" stroke="#0f2442" stroke-width="14" stroke-linejoin="round"/></svg></div></div></div>
</div>

<div class="s" id="s2">
  <div class="l" id="b0" style="top:372px;font:700 46px/1 'Inter';color:#f9bd3b">Last night we checked</div>
  <div class="l d" id="b1" style="top:440px;font-size:222px;letter-spacing:-.03em"></div>
  <div class="l" id="b2" style="top:690px;font:600 60px/1 'Inter';letter-spacing:-.02em"></div>
  <div class="l" id="b3" style="top:930px"><span class="d" id="n3" style="font-size:146px;letter-spacing:-.02em"></span> <span style="font:600 58px/1 'Inter';letter-spacing:-.02em;margin-left:14px">came down</span></div>
  <div class="bar" id="w3" style="top:1096px;background:#35c07f"></div>
  <div class="l" id="b4" style="top:1236px"><span class="d" id="n4" style="font-size:146px;letter-spacing:-.02em"></span> <span style="font:600 58px/1 'Inter';letter-spacing:-.02em;margin-left:14px">went up</span></div>
  <div class="bar" id="w4" style="top:1402px;background:#f9bd3b"></div>
</div>

<div class="s" id="s3">
  <div class="l d" id="c1" style="top:360px;font-size:128px"></div>
  <div class="l" id="c2" style="top:510px;font:600 58px/1.22 'Inter';letter-spacing:-.02em">only brought back<br>an old price.</div>
  <div class="card" id="k3" style="top:730px;height:640px"><div class="eg">Example</div>
    <svg id="v3" style="position:absolute;left:0;top:0" width="940" height="640"></svg></div>
  <div class="l d" id="c3" style="top:1420px;font-size:78px">Up first, then “50% off”.</div>
</div>

<div class="s" id="s4">
  <div class="l d" id="d1" style="top:350px;font-size:118px">Before you buy,</div>
  <div class="l d" id="d2" style="top:474px;font-size:118px">look at the last</div>
  <div class="l d gold" id="d3" style="top:598px;font-size:118px">30 nights.</div>
  <div class="card" id="k4" style="top:800px;height:690px"><div class="eg">Example</div>
    <img id="art" style="position:absolute;left:44px;top:44px;width:250px;height:250px">
    <div class="d" style="position:absolute;left:330px;top:92px;font-size:100px">£80.00</div>
    <div class="pill" id="chip" style="position:absolute;left:330px;top:212px;background:#dfe8f7;color:#0f2442">Same price for 30 nights</div>
    <svg id="v4" style="position:absolute;left:0;top:320px" width="940" height="330"></svg></div>
</div>

<div class="s" id="s5">
  <div id="e0" style="position:absolute;left:0;right:0;top:640px;text-align:center"><svg width="220" height="220" viewBox="0 0 34 34"><rect width="34" height="34" rx="11" fill="url(#g)"/><path d="M22.16 10.84A8 8 0 1 0 22.16 22.16" fill="none" stroke="#fff" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="#fff"/></svg></div>
  <div class="d" id="e1" style="position:absolute;left:0;right:0;top:910px;text-align:center;font-size:150px">picwise</div>
  <div id="e2" style="position:absolute;left:0;right:0;top:1100px;text-align:center;font:600 54px/1.3 'Inter';letter-spacing:-.02em">The UK price check,<br>counted every night.</div>
  <div id="e3" style="position:absolute;left:0;right:0;top:1300px;text-align:center"><span class="pill" style="background:#f9bd3b;color:#0f2442;font-size:46px">picwise.subby.cloud</span></div>
  <div id="e4" style="position:absolute;left:0;right:0;top:1430px;text-align:center;font:500 32px/1.35 'Inter';color:rgba(255,255,255,.8)"></div>
</div>
<script>
const F=__FIGURES__, $=i=>document.getElementById(i), c=(x)=>Math.max(0,Math.min(1,x)), p=(t,a,b)=>c((t-a)/(b-a));
const out=x=>1-Math.pow(1-x,3), io=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2, back=x=>1+2.2*Math.pow(x-1,3)+1.2*Math.pow(x-1,2);
const n=x=>Math.round(x).toLocaleString('en-GB');
$('c1').textContent=n(F.back)+' of the falls'; $('b2').textContent='prices in '+F.shops+' UK shops';
$('e4').innerHTML='Night of '+F.night+'. Each price against the last one<br>its shop kept for 7 nights or more.';
function up(id,t,a,d=.5,y=70){const x=out(p(t,a,a+d)),e=$(id);e.style.opacity=x;e.style.transform=`translateY(${(1-x)*y}px)`}
function scene(id,t,a,b,first,last){const e=$(id),i=first?1:p(t,a,a+.35),o=last?0:io(p(t,b-.35,b));e.style.opacity=Math.min(i,1-o);e.style.transform=o?`translateY(${-o*90}px)`:'none';e.style.visibility=t<a||t>=b?'hidden':'visible'}
// a step line that is drawn as the nights pass; `runs`: [nights, y]
function steps(runs,x0,x1,q){const all=runs.reduce((s,r)=>s+r[0],0),w=(x1-x0)/all,end=q*all;let at=0,d='',pts=[];for(const [k,y] of runs){if(at>=end)break;const till=Math.min(at+k,end);d+=(d?'L':'M')+(x0+at*w).toFixed(1)+' '+y+'L'+(x0+till*w).toFixed(1)+' '+y;pts=[x0+till*w,y];at+=k}return [d,pts]}
function draw(t){
  $('brand').style.opacity=1-io(p(t,14.2,14.5));
  scene('s1',t,0,3.0,true);
  {const e1=1,e2=1;$('a1').style.opacity=e1;$('a1').style.transform=`translateY(${(1-e1)*70}px)`;$('a2').style.opacity=e2;$('a2').style.transform=`translateY(${(1-e2)*70}px)`;
   const sw=9*Math.exp(-t*.8)*Math.cos(t*4.6), f=io(p(t,1.35,2.15));$('hang').style.transform=`perspective(1600px) rotate(${sw}deg)`;$('tag').style.transform=`perspective(1600px) rotateY(${180*f}deg)`;
   $('front').style.visibility=f<.5?'visible':'hidden';$('back').style.visibility=f<.5?'hidden':'visible'}
  scene('s2',t,2.95,7.0);
  up('b0',t,3.0);up('b1',t,3.1);$('b1').textContent=n(F.whole*out(p(t,3.1,4.2)));up('b2',t,3.35);
  const most=Math.max(F.down,F.up),q3=out(p(t,4.3,5.3)),q4=out(p(t,4.8,5.8));
  up('b3',t,4.25);$('n3').textContent=n(F.down*q3);$('w3').style.width=900*F.down/most*q3+'px';
  up('b4',t,4.75);$('n4').textContent=n(F.up*q4);$('w4').style.width=900*F.up/most*q4+'px';
  scene('s3',t,6.95,11.2);
  up('c1',t,7.0);up('c2',t,7.2);up('k3',t,7.35,.5,110);
  {const q=io(p(t,7.8,9.7)),r=[[11,470],[11,200],[8,470]],[d,pt]=steps(r,70,870,q);const o=out(p(t,9.55,9.95)),b=back(p(t,9.55,9.95));
   $('v3').innerHTML=`<path d="M70 540H870" stroke="#d9d2c4" stroke-width="4"/><text x="70" y="592" font-size="30" font-weight="600" fill="#566278">30 nights ago</text><text x="870" y="592" text-anchor="end" font-size="30" font-weight="600" fill="#566278">tonight</text>`
    +`<path d="${d}" fill="none" stroke="#0f2442" stroke-width="16" stroke-linejoin="round" stroke-linecap="round"/>`+(pt.length?`<circle cx="${pt[0]}" cy="${pt[1]}" r="20" fill="#1f5fd6" stroke="#f8f5ef" stroke-width="7"/>`:'')
    +`<text x="80" y="428" font-size="58" font-weight="800" fill="#0f2442" opacity="${p(t,7.9,8.2)}">£80</text><text x="378" y="158" font-size="58" font-weight="800" fill="#0f2442" opacity="${p(t,8.55,8.85)}">£160</text>`
    +`<g opacity="${o}" transform="translate(745 330) rotate(-7) scale(${.6+.4*b})"><rect x="-150" y="-58" width="300" height="116" rx="58" fill="#f9bd3b"/><text y="20" text-anchor="middle" font-size="54" font-weight="800" fill="#0f2442">50% OFF</text></g>`}
  up('c3',t,9.9);
  scene('s4',t,11.15,14.5);
  up('d1',t,11.2);up('d2',t,11.35);up('d3',t,11.5);up('k4',t,11.55,.5,110);
  {const q=io(p(t,12.0,13.0)),[d,pt]=steps([[30,130]],70,870,q),o=out(p(t,12.9,13.3));$('chip').style.opacity=o;$('chip').style.transform=`scale(${.85+.15*o})`;$('chip').style.transformOrigin='0 50%';
   $('v4').innerHTML=`<path d="M70 230H870" stroke="#d9d2c4" stroke-width="4"/><text x="70" y="282" font-size="30" font-weight="600" fill="#566278">30 nights ago</text><text x="870" y="282" text-anchor="end" font-size="30" font-weight="600" fill="#566278">tonight</text><path d="${d}" fill="none" stroke="#0f2442" stroke-width="16" stroke-linecap="round"/>`+(pt.length?`<circle cx="${pt[0]}" cy="${pt[1]}" r="20" fill="#1f5fd6" stroke="#f8f5ef" stroke-width="7"/>`:'')}
  scene('s5',t,14.45,99,false,true);
  {const x=back(p(t,14.5,15.0));$('e0').style.opacity=p(t,14.5,14.75);$('e0').style.transform=`scale(${.6+.4*x})`}
  up('e1',t,14.65);up('e2',t,14.85);up('e3',t,15.05);up('e4',t,15.3);
}
draw(0);
</script>"""


def sound(path: Path) -> None:
    """A sound of our own: soft plucks at 104 beats a minute, a tick under each count, a breath under the tag's turn."""
    rate = 44100
    n = int(rate * LONG)
    out = np.zeros(n + rate, dtype=np.float64)
    rng = np.random.default_rng(7)

    def add(at, wavef, gain):
        i = int(at * rate)
        out[i:i + len(wavef)] += gain * wavef[: max(0, len(out) - i)]

    def pluck(freq, long=0.9):
        t = np.arange(int(rate * long)) / rate
        return (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)) * np.exp(-t * 5.2) * np.minimum(1, t / 0.004)

    beat = 60 / 104
    chords = [(261.63, 329.63, 392.0, 523.25), (220.0, 261.63, 329.63, 440.0), (174.61, 261.63, 349.23, 440.0), (196.0, 293.66, 392.0, 493.88)]
    t, k = 0.0, 0
    while t < LONG - 1.2:
        chord = chords[(k // 8) % 4]
        add(t, pluck(chord[[0, 2, 1, 3, 2, 1, 3, 2][k % 8]]), 0.16)
        if k % 8 == 0:
            low = np.arange(int(rate * 1.6)) / rate
            add(t, np.sin(2 * np.pi * chord[0] / 2 * low) * np.exp(-low * 2.2) * np.minimum(1, low / 0.01), 0.20)
        t += beat / 2
        k += 1
    def tick():
        s = np.arange(int(rate * 0.03)) / rate
        return np.sin(2 * np.pi * 1900 * s) * np.exp(-s * 190)
    for start, end in ((3.1, 4.1), (4.3, 5.2), (4.8, 5.7)):
        x = 0.0
        while x < 1:
            add(start + (end - start) * x ** 1.6, tick(), 0.05)
            x += 0.05
    s = np.arange(int(rate * 0.8)) / rate
    breath = np.convolve(rng.standard_normal(len(s)), np.ones(40) / 40, "same") * np.sin(np.pi * s / 0.8) ** 2
    for at in (1.3, 6.8, 11.0, 14.3):
        add(at, breath, 0.30)
    add(9.6, pluck(783.99, 1.2), 0.20)
    add(14.6, pluck(523.25, 1.8), 0.22); add(14.72, pluck(659.25, 1.8), 0.20); add(14.84, pluck(783.99, 2.0), 0.20)
    out = out[:n]
    out *= np.minimum(1, (n - np.arange(n)) / (rate * 0.9))
    out = np.tanh(out * 1.1)
    out = out / np.abs(out).max() * 0.72
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1); handle.setsampwidth(2); handle.setframerate(rate)
        handle.writeframes((out * 32767).astype("<i2").tobytes())


async def main(stills: bool) -> None:
    html = PAGE.replace("__FIGURES__", json.dumps(FIGURES))
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        page = await browser.new_page(viewport={"width": W, "height": H})
        await page.set_content(html)
        art = (HERE / "example.svg").read_text(encoding="utf-8")
        await page.evaluate("s=>{document.getElementById('art').src='data:image/svg+xml;utf8,'+encodeURIComponent(s)}", art)
        await page.evaluate("document.fonts.ready")
        if stills:
            from PIL import Image

            sheet = Image.new("RGB", (6 * 370, 2 * 660), "#888")
            for i, t in enumerate((0.0, 0.9, 1.75, 2.5, 3.8, 6.2, 8.6, 10.6, 12.2, 13.8, 14.8, 16.0)):
                await page.evaluate("t=>draw(t)", t)
                shot = HERE / "still.jpg"
                await page.screenshot(path=str(shot), type="jpeg", quality=88)
                sheet.paste(Image.open(shot).resize((360, 640)), (5 + (i % 6) * 370, 10 + (i // 6) * 660))
            sheet.save(HERE / "stills.png")
            await browser.close()
            return
        sound(HERE / "sound.wav")
        part = HERE / "part.mp4"
        film = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-i", str(HERE / "sound.wav"),
             "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-color_range", "tv", "-vf", "scale=in_range=pc:out_range=tv", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(part)],
            stdin=subprocess.PIPE)
        for i in range(int(FPS * LONG)):
            await page.evaluate("t=>draw(t)", i / FPS)
            film.stdin.write(await page.screenshot(type="jpeg", quality=92))
        film.stdin.close()
        if film.wait() == 0:
            part.rename(HERE / "price-check-reel.mp4")
        await page.evaluate("t=>draw(t)", 0.9)
        await page.screenshot(path=str(HERE / "price-check-reel-cover.jpg"), type="jpeg", quality=92)
        await browser.close()


if __name__ == "__main__":
    asked = argparse.ArgumentParser(); asked.add_argument("--stills", action="store_true")
    asyncio.run(main(asked.parse_args().stills))
