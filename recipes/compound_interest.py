"""
Recipe: Compound Interest Calculator  (purstech.com/tools/compound-interest-calculator)

Scene: struck-through 'wrong guess' hook -> glowing growth curve with a tracing
dot, floating +interest pop-ups and a ticking total -> CTA.
Demo figures are an illustrative 8%/yr example, not a projected return.
"""

from engine import scale_css

SLUG = "compound-interest-calculator"
TAG  = "CompoundInterest"
NAME = "Compound Interest Calculator"
DUR  = 14.6

AUDIO = [
    # ascending twinkles as interest accrues (E5, G5, A5, C6)
    ("pluck",  5.2,  659.25, 0.11),
    ("pluck",  6.9,  783.99, 0.11),
    ("pluck",  8.5,  880.00, 0.11),
    ("pluck", 10.0, 1046.50, 0.11),
]

I=0.08/12
def bal(y):
    m=y*12
    return 0 if m<=0 else 1000*(((1+I)**m -1)/I)
MAXV=bal(10)
PTS=[(yr/10*100, 100 - bal(yr)/MAXV*100) for yr in range(0,11)]
LINE_D="M"+" L".join(f"{x:.2f} {y:.2f}" for x,y in PTS)
AREA_D="M0 100 L"+" L".join(f"{x:.2f} {y:.2f}" for x,y in PTS)+" L100 100 Z"

CSS = r"""
*{margin:0;padding:0;box-sizing:border-box;}
html,body{width:@W@px;height:@H@px;overflow:hidden;background:#08060F;font-family:'Poppins','Noto Color Emoji',sans-serif;}
.bg{position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,rgba(108,58,255,.22)0%,rgba(0,212,255,.08)44%,rgba(8,6,15,0)72%);animation:breathe 8s ease-in-out infinite alternate;}
.orb{position:absolute;border-radius:50%;opacity:.45;}
.orb1{width:P(560);height:P(560);left:P(-130);top:P(-90);background:radial-gradient(circle,#6C3AFF,transparent 70%);filter:blur(P(40));animation:orbA 15s ease-in-out infinite alternate;}
.orb2{width:P(640);height:P(640);right:P(-170);bottom:P(-130);background:radial-gradient(circle,#00D4FF,transparent 70%);filter:blur(P(46));animation:orbB 17s ease-in-out infinite alternate;}
.dots{position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.05) P(1.5),transparent P(1.5));background-size:P(46) P(46);opacity:.42;animation:dmove 28s linear infinite;}
.vig{position:absolute;inset:0;background:radial-gradient(circle at 50% 50%,transparent 54%,rgba(0,0,0,.55));pointer-events:none;}
.hair{position:absolute;left:0;top:0;width:100%;height:P(8);background:linear-gradient(90deg,rgba(108,58,255,0),#6C3AFF,#00D4FF,#22DD7A,rgba(34,221,122,0));background-size:200% 100%;animation:slide 5s linear infinite;z-index:6;}
.brandtop{position:absolute;top:P(60);width:100%;text-align:center;z-index:6;font-weight:800;font-size:P(46);letter-spacing:-1.5px;animation:fadehold 1s ease 0s both;}
.brandtop .w{color:#fff;}.brandtop .t{color:#8A5BFF;}
.scene{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 P(70);opacity:0;z-index:4;}
.sH{animation:fade 3.4s linear 0s both;}
.sS{animation:fade 8.6s linear 3.2s both;}
.sC{animation:hold2 3.4s linear 11.8s both;}
.hookq{font-weight:700;font-size:P(48);color:#C2C2D4;letter-spacing:.5px;animation:riseb .7s cubic-bezier(.2,1.1,.3,1) .2s both;}
.hook{font-weight:800;font-size:P(116);line-height:1.04;letter-spacing:-3px;color:#fff;margin-top:P(20);animation:riseb .8s cubic-bezier(.34,1.5,.5,1) .55s both;}
.hook .g{background:linear-gradient(90deg,#8A5BFF,#00D4FF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.guess{margin-top:P(44);font-weight:700;font-size:P(40);color:#9A9AAE;animation:riseb .6s ease 1.25s both;}
.guess .num{position:relative;color:#C2C2D4;}
.guess .num .strike{position:absolute;left:P(-4);top:52%;height:P(5);width:0;background:#FF3A6C;border-radius:P(5);box-shadow:0 0 P(10) rgba(255,58,108,.7);animation:strike .45s ease 1.85s both;}
.eyebrow{color:#9A7BFF;font-weight:700;font-size:P(38);letter-spacing:2px;margin-bottom:P(34);animation:riseb .6s ease 3.4s both;}
.edwrap{animation:float 5s ease-in-out 1.2s infinite;}
.ed{position:relative;width:P(900);border-radius:P(30);background:linear-gradient(180deg,#100E1B,#0C0A15);border:1px solid rgba(255,255,255,.14);padding:P(40) P(46);animation:pop .8s cubic-bezier(.34,1.5,.5,1) 4.0s both;text-align:left;box-shadow:0 P(30) P(90) rgba(108,58,255,.30);}
.shine{position:absolute;inset:0;border-radius:inherit;overflow:hidden;pointer-events:none;z-index:5;}
.shine i{position:absolute;inset:0;display:block;background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.13) 48%,transparent 66%);transform:translateX(-120%);animation:shine 1.3s ease 6.0s both;}
.ci-top{display:flex;align-items:center;gap:P(14);margin-bottom:P(22);}
.ci-dotg{width:P(16);height:P(16);border-radius:50%;background:#22DD7A;box-shadow:0 0 P(14) #22DD7A;}
.ci-title{color:#fff;font-weight:700;font-size:P(40);}
.ci-chips{margin-left:auto;display:flex;gap:P(10);}
.chip{font-size:P(25);font-weight:700;color:#C2C2D4;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);padding:P(8) P(15);border-radius:P(999);}
.ci-lbl{color:#9A9AAE;font-weight:700;font-size:P(25);letter-spacing:1.5px;text-transform:uppercase;}
.ci-bal{font-weight:800;font-size:P(108);letter-spacing:-2px;line-height:1;margin-top:P(6);background:linear-gradient(90deg,#22DD7A,#5FE0FF);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 P(16) rgba(43,240,137,.35));animation:balpulse 1.3s ease-in-out 4.6s infinite;}
.ci-plot{position:relative;height:P(255);margin-top:P(26);}
.ci-grid{position:absolute;inset:0;background-image:repeating-linear-gradient(to top,rgba(255,255,255,.07) 0,rgba(255,255,255,.07) 1px,transparent 1px,transparent 25%);}
.ci-bars{position:absolute;inset:0;display:flex;align-items:flex-end;gap:P(10);}
.bar{flex:1;height:100%;display:flex;flex-direction:column-reverse;border-radius:P(8) P(8) 0 0;overflow:hidden;background:rgba(255,255,255,.035);}
.bar .dep{width:100%;height:0%;background:linear-gradient(180deg,#7B4DFF,#5A2FE0);}
.bar .int{width:100%;height:0%;background:linear-gradient(180deg,#2BF089,#13b863);}
.ci-curve{position:absolute;inset:0;width:100%;height:100%;overflow:visible;z-index:3;}
.ci-curve .ln{fill:none;stroke:url(#lg);stroke-width:P(5);stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke;filter:drop-shadow(0 0 P(7) rgba(0,212,255,.75));}
.ci-curve .ar{fill:url(#ag);}
.ci-dot{position:absolute;width:P(26);height:P(26);margin-left:P(-13);margin-top:P(-13);border-radius:50%;background:#fff;box-shadow:0 0 P(10) #fff,0 0 P(26) #00D4FF,0 0 P(46) rgba(0,212,255,.6);left:0;top:100%;z-index:4;}
.ci-dot::after{content:'';position:absolute;inset:P(-9);border-radius:50%;border:P(3) solid rgba(0,212,255,.55);animation:dotring 1.5s ease-out 4.7s infinite;}
.pop{position:absolute;font-weight:800;font-size:P(34);color:#2BF089;text-shadow:0 0 P(12) rgba(43,240,137,.6);opacity:0;z-index:4;}
.spk{position:absolute;width:P(15);height:P(15);border-radius:50%;background:radial-gradient(circle,#fff,#2BF089);opacity:0;z-index:6;}
.ci-axis{display:flex;justify-content:space-between;color:#7A7A8E;font-size:P(24);font-weight:600;margin-top:P(12);}
.ci-foot{display:flex;align-items:center;gap:P(24);margin-top:P(18);}
.lg{display:flex;align-items:center;gap:P(9);color:#C2C2D4;font-size:P(26);font-weight:600;}
.sw{width:P(20);height:P(20);border-radius:P(5);}
.sw.v{background:#6C3AFF;}.sw.g{background:#22DD7A;}
.ci-badge{margin-left:auto;display:inline-flex;align-items:center;gap:P(12);background:rgba(34,221,122,.13);border:1px solid rgba(34,221,122,.55);padding:P(12) P(22);border-radius:P(999);opacity:0;transform-origin:right center;box-shadow:0 0 P(22) rgba(43,240,137,.20);}
.ci-badge .blbl{color:#5fe0a8;font-weight:700;font-size:P(26);}
.ci-badge .v{color:#22DD7A;font-weight:800;font-size:P(40);}
.cap{color:#D8D8E6;font-weight:400;font-size:P(40);line-height:1.4;margin-top:P(34);max-width:P(920);animation:riseb .6s ease 8.8s both;}
.cap b{color:#fff;font-weight:700;}
.ctah{font-weight:800;font-size:P(112);letter-spacing:-2.5px;line-height:1.08;color:#fff;animation:riseb .8s cubic-bezier(.2,1.2,.4,1) 11.9s both;}
.ctah .g{background:linear-gradient(90deg,#2BF089,#5FE0FF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.trust{display:flex;gap:P(14);margin-top:P(36);flex-wrap:wrap;justify-content:center;}
.tchip{display:inline-flex;align-items:center;gap:P(8);font-weight:700;font-size:P(30);color:#E6E6F0;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.15);padding:P(13) P(24);border-radius:P(999);opacity:0;}
.tchip .ck{color:#2BF089;font-weight:800;}
.trust .tchip:nth-child(1){animation:riseb .5s ease 12.2s both;}
.trust .tchip:nth-child(2){animation:riseb .5s ease 12.35s both;}
.trust .tchip:nth-child(3){animation:riseb .5s ease 12.5s both;}
.ctawrap{position:relative;margin-top:P(52);display:inline-block;animation:riseb .6s cubic-bezier(.2,1.3,.4,1) 12.55s both;}
.ctabtn{position:relative;overflow:hidden;display:inline-flex;align-items:center;gap:P(16);background:linear-gradient(90deg,#7B4DFF,#00D4FF);color:#fff;font-weight:800;font-size:P(52);padding:P(30) P(66);border-radius:P(999);box-shadow:0 P(18) P(64) rgba(108,58,255,.6);animation:pulse 2.2s ease-in-out 13.6s infinite;}
.ctabtn::after{content:'';position:absolute;top:0;left:0;width:100%;height:100%;background:linear-gradient(115deg,transparent 35%,rgba(255,255,255,.5) 50%,transparent 65%);transform:translateX(-120%);animation:shine 1.5s ease 12.9s both;}
.ctabtn .ar{display:inline-block;animation:nudge 1.3s ease-in-out 13.7s infinite;}
.ripple{position:absolute;left:50%;top:50%;width:P(40);height:P(40);margin-left:P(-20);margin-top:P(-20);border-radius:50%;background:rgba(255,255,255,.5);transform:scale(0);opacity:0;animation:ripple .7s ease-out 13.2s both;z-index:2;}
.ctaurl{font-weight:800;font-size:P(48);margin-top:P(30);animation:riseb .6s ease 12.9s both;}
.ctaurl .w{color:#fff;}.ctaurl .g{background:linear-gradient(90deg,#8A5BFF,#00D4FF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.ctasub{color:#9A9AAE;font-weight:500;font-size:P(30);margin-top:P(14);animation:riseb .6s ease 13.1s both;}
@keyframes breathe{0%{transform:scale(1);opacity:.9}100%{transform:scale(1.12);opacity:1}}
@keyframes orbA{0%{transform:translate(0,0)}100%{transform:translate(P(60),P(40))}}
@keyframes orbB{0%{transform:translate(0,0)}100%{transform:translate(P(-50),P(-30))}}
@keyframes dmove{to{background-position:P(160) P(200)}}
@keyframes slide{to{background-position:200% 0}}
@keyframes fadehold{0%{opacity:0}11%{opacity:1}100%{opacity:1}}
@keyframes fade{0%{opacity:0}9%{opacity:1}90%{opacity:1}100%{opacity:0}}
@keyframes hold2{0%{opacity:0}13%{opacity:1}100%{opacity:1}}
@keyframes riseb{0%{opacity:0;transform:translateY(P(30));filter:blur(6px)}100%{opacity:1;transform:none;filter:blur(0)}}
@keyframes pop{0%{opacity:0;transform:scale(.65)}100%{opacity:1;transform:scale(1)}}
@keyframes float{0%,100%{transform:translateY(P(-8))}50%{transform:translateY(P(8))}}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
@keyframes nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(P(10))}}
@keyframes balpulse{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}
@keyframes strike{0%{width:0}100%{width:P(232)}}
@keyframes shine{0%{transform:translateX(-120%)}100%{transform:translateX(120%)}}
@keyframes dotring{0%{transform:scale(.6);opacity:.8}100%{transform:scale(1.9);opacity:0}}
@keyframes popup{0%{opacity:0;transform:translateY(P(20)) scale(.8)}22%{opacity:1;transform:translateY(0) scale(1)}78%{opacity:1}100%{opacity:0;transform:translateY(P(-66)) scale(1)}}
@keyframes spk{0%{opacity:0;transform:scale(0)}40%{opacity:1;transform:scale(1.25)}100%{opacity:0;transform:scale(.4)}}
@keyframes ripple{0%{transform:scale(0);opacity:.6}100%{transform:scale(10);opacity:0}}
"""


def build(W, H, scale=None):
    css = scale_css(CSS, W, H, scale)
    bars="".join("<div class='bar'><div class='dep'></div><div class='int'></div></div>" for _ in range(10))
    sparks="".join(
        f"<span class='spk' style='left:{x}%;top:{y}%;animation:spk .9s ease {d}s both'></span>"
        for x,y,d in [(16,24,10.95),(30,16,11.05),(43,28,11.0),(60,20,11.15),(73,15,11.1),(50,40,11.2),(85,58,11.25),(70,66,11.3)])
    pops=(
      "<span class='pop' style='left:28%;top:64%;animation:popup 1.7s ease 5.2s both'>+$1,200</span>"
      "<span class='pop' style='left:50%;top:48%;animation:popup 1.7s ease 6.9s both'>+$2,700</span>"
      "<span class='pop' style='left:68%;top:34%;animation:popup 1.7s ease 8.5s both'>+$4,400</span>"
      "<span class='pop' style='left:83%;top:21%;animation:popup 1.7s ease 10.0s both'>+$6,300</span>")
    html="""<!DOCTYPE html><html><head><meta charset='utf-8'><style>@@CSS@@</style></head><body>
<div class='bg'></div><div class='orb orb1'></div><div class='orb orb2'></div>
<div class='dots'></div><div class='vig'></div><div class='hair'></div>
<div class='brandtop'><span class='w'>Purs</span><span class='t'>Tech</span></div>
<div class='scene sH'>
  <div class='hookq'>$1,000/mo · 8%/yr · 10 yrs 🤔</div>
  <div class='hook'>Most people<br><span class='g'>guess way low.</span></div>
  <div class='guess'>Their guess: <span class='num'>$120,000<span class='strike'></span></span></div>
</div>
<div class='scene sS'>
  <div class='eyebrow'>WATCH IT GROW 📈</div>
  <div class='edwrap'><div class='ed'>
    <div class='shine'><i></i></div>
    <div class='ci-top'><span class='ci-dotg'></span><span class='ci-title'>Compound Interest</span>
      <span class='ci-chips'><span class='chip'>$1,000/mo</span><span class='chip'>8%/yr</span><span class='chip'>10 yrs</span></span></div>
    <div class='ci-lbl'>Projected balance</div>
    <div class='ci-bal' id='ci-bal'>$0</div>
    <div class='ci-plot'>
      <div class='ci-grid'></div>
      <div class='ci-bars' id='ci-bars'>@@BARS@@</div>
      <svg class='ci-curve' viewBox='0 0 100 100' preserveAspectRatio='none'>
        <defs>
          <linearGradient id='lg' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#8A5BFF'/><stop offset='1' stop-color='#00D4FF'/></linearGradient>
          <linearGradient id='ag' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='rgba(43,240,137,.38)'/><stop offset='1' stop-color='rgba(43,240,137,0)'/></linearGradient>
          <clipPath id='cl' clipPathUnits='userSpaceOnUse'><rect id='ci-cliprect' x='0' y='0' width='0' height='100'/></clipPath>
        </defs>
        <path class='ar' d='@@AREA@@' clip-path='url(#cl)'/>
        <path class='ln' id='ci-line' d='@@LINE@@' pathLength='1'/>
      </svg>
      <div class='ci-dot' id='ci-dot'></div>
      @@POPS@@
      @@SPARKS@@
    </div>
    <div class='ci-axis'><span>Year 0</span><span>Year 10</span></div>
    <div class='ci-foot'>
      <span class='lg'><span class='sw v'></span>Deposited</span>
      <span class='lg'><span class='sw g'></span>Interest</span>
      <span class='ci-badge' id='ci-badge'><span class='blbl'>Interest earned</span><span class='v'>$0</span></span>
    </div>
  </div></div>
  <div class='cap'>Test any deposit, rate &amp; timeframe — instantly. <b>Free, in your browser.</b></div>
</div>
<div class='scene sC'>
  <div class='ctah'>See <span class='g'>your number.</span></div>
  <div class='trust'><span class='tchip'><span class='ck'>✓</span> No sign-up</span><span class='tchip'><span class='ck'>✓</span> Instant</span><span class='tchip'><span class='ck'>✓</span> 100% private</span></div>
  <div class='ctawrap'><div class='ctabtn'>Run your numbers <span class='ar'>→</span><span class='ripple'></span></div></div>
  <div class='ctaurl'><span class='w'>purs</span><span class='g'>tech.com</span></div>
  <div class='ctasub'>free forever — no catch</div>
</div></body></html>"""
    html=html.replace("@@CSS@@",css).replace("@@BARS@@",bars).replace("@@SPARKS@@",sparks).replace("@@POPS@@",pops)
    html=html.replace("@@AREA@@",AREA_D).replace("@@LINE@@",LINE_D)
    return html


STEP = r"""(t)=>{
  document.getAnimations().forEach(x=>{x.currentTime=t});
  var S=4400,E=11000;
  var p=Math.max(0,Math.min(1,(t-S)/(E-S)));
  var pe=p*p*(3-2*p);
  var Y=pe*10;
  var i=0.08/12;
  function bal(yr){var m=yr*12; if(m<=0)return 0; return 1000*((Math.pow(1+i,m)-1)/i);}
  function dep(yr){return 1000*yr*12;}
  var MAX=bal(10);
  var b=document.getElementById('ci-bal'); if(b){b.textContent='$'+Math.round(bal(Y)).toLocaleString('en-US');}
  var bars=document.querySelectorAll('#ci-bars .bar');
  for(var k=1;k<=bars.length;k++){
    var rf=Math.max(0,Math.min(1,Y-(k-1)));
    var bk=bal(k), dk=dep(k);
    bars[k-1].querySelector('.dep').style.height=(rf*dk/MAX*100)+'%';
    bars[k-1].querySelector('.int').style.height=(rf*(bk-dk)/MAX*100)+'%';
  }
  var ln=document.getElementById('ci-line'); if(ln){ln.style.strokeDasharray='1'; ln.style.strokeDashoffset=(1-pe);}
  var rc=document.getElementById('ci-cliprect'); if(rc){rc.setAttribute('width', (pe*100).toFixed(2));}
  var dot=document.getElementById('ci-dot'); if(dot){var by=bal(Y); dot.style.left=(pe*100)+'%'; dot.style.top=((1-by/MAX)*100)+'%';}
  var badge=document.getElementById('ci-badge');
  if(badge){
    var inter=Math.max(0,bal(Y)-dep(Y));
    badge.querySelector('.v').textContent='$'+Math.round(inter).toLocaleString('en-US');
    var loc=Math.max(0,Math.min(1,(p-0.5)/0.12));
    badge.style.opacity=loc; badge.style.transform='scale('+(0.7+0.3*loc)+')';
  }
  void document.body.offsetHeight;
  return true;
}"""
