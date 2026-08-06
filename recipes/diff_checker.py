"""
Recipe: Diff Checker  (purstech.com/tools/diff-checker)

Scene: hook -> scan-line reveal of a red/removed / green/added diff with a
ticking "changes found" counter -> CTA. Reconstructed verbatim from the
verified generator used to produce the shipped clips.
"""

from engine import scale_css

SLUG = "diff-checker"
TAG  = "DiffChecker"
NAME = "Diff Checker"
DUR  = 14.6

# Mid-scene audio cues layered on top of the standard bed.
# Scan hum during the reveal, then an ascending ping per detected change.
AUDIO = [
    ("scanhum", 4.6, 5.9),
    ("pluck",   6.45,  659.25, 0.12),
    ("pluck",   8.36,  830.60, 0.12),
    ("pluck",  10.14, 1046.50, 0.12),
]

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
.hook{font-weight:800;font-size:P(112);line-height:1.05;letter-spacing:-3px;color:#fff;margin-top:P(20);animation:riseb .8s cubic-bezier(.34,1.5,.5,1) .55s both;}
.hook .g{background:linear-gradient(90deg,#8A5BFF,#00D4FF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.eyebrow{color:#9A7BFF;font-weight:700;font-size:P(38);letter-spacing:2px;margin-bottom:P(34);animation:riseb .6s ease 3.4s both;}
.edwrap{animation:float 5s ease-in-out 1.2s infinite;}
.ed{position:relative;width:P(900);border-radius:P(30);background:linear-gradient(180deg,#100E1B,#0C0A15);border:1px solid rgba(255,255,255,.14);padding:P(40) P(46);animation:pop .8s cubic-bezier(.34,1.5,.5,1) 4.0s both;text-align:left;box-shadow:0 P(30) P(90) rgba(108,58,255,.30);}
.shine{position:absolute;inset:0;border-radius:inherit;overflow:hidden;pointer-events:none;z-index:7;}
.shine i{position:absolute;inset:0;display:block;background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.13) 48%,transparent 66%);transform:translateX(-120%);animation:shine 1.3s ease 6.0s both;}
.df-top{display:flex;align-items:center;gap:P(14);margin-bottom:P(20);}
.df-dotg{width:P(16);height:P(16);border-radius:50%;background:#00D4FF;box-shadow:0 0 P(14) #00D4FF;}
.df-title{color:#fff;font-weight:700;font-size:P(40);}
.df-chips{margin-left:auto;display:flex;gap:P(10);}
.chip{font-size:P(25);font-weight:700;color:#C2C2D4;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);padding:P(8) P(15);border-radius:P(999);}
.df-lblrow{display:flex;align-items:baseline;gap:P(14);margin-bottom:P(16);}
.df-count{font-weight:800;font-size:P(72);line-height:.9;background:linear-gradient(90deg,#FF3A6C,#2BF089);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 P(14) rgba(43,240,137,.3));}
.df-countlbl{color:#7A7A8E;font-weight:700;font-size:P(28);letter-spacing:1px;text-transform:uppercase;}
.df-code{position:relative;background:#0A0813;border:1px solid rgba(255,255,255,.10);border-radius:P(16);padding:P(16) P(12);overflow:hidden;}
.df-line{display:flex;align-items:center;gap:P(12);font-family:'JetBrains Mono','DejaVu Sans Mono',monospace;font-size:P(32);line-height:1.45;padding:P(5) P(10);border-radius:P(7);white-space:nowrap;}
.df-line.hide{opacity:.13;}
.df-line.ctx{color:#8A8A9E;}
.df-line.del{background:rgba(255,58,108,.15);color:#FF9DB4;}
.df-line.add{background:rgba(43,240,137,.15);color:#8FF0BE;}
.df-gut{width:P(26);text-align:center;font-weight:800;flex:none;}
.df-line.ctx .df-gut{color:#54546A;}
.df-line.del .df-gut{color:#FF3A6C;}
.df-line.add .df-gut{color:#2BF089;}
.df-scan{position:absolute;left:0;width:100%;height:P(8);top:0;background:linear-gradient(90deg,rgba(0,212,255,0),rgba(0,212,255,.9),rgba(0,212,255,0));box-shadow:0 0 P(22) rgba(0,212,255,.85);opacity:0;z-index:4;}
.df-badge{margin-top:P(20);display:inline-flex;align-items:center;gap:P(10);background:rgba(43,240,137,.13);border:1px solid rgba(43,240,137,.55);padding:P(12) P(24);border-radius:P(999);opacity:0;transform-origin:left center;box-shadow:0 0 P(22) rgba(43,240,137,.20);}
.df-badge .ck{color:#2BF089;font-weight:800;font-size:P(34);}
.df-badge .bt{color:#9FF5C8;font-weight:800;font-size:P(34);}
.spk{position:absolute;width:P(15);height:P(15);border-radius:50%;background:radial-gradient(circle,#fff,#00D4FF);opacity:0;z-index:6;}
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
@keyframes shine{0%{transform:translateX(-120%)}100%{transform:translateX(120%)}}
@keyframes spk{0%{opacity:0;transform:scale(0)}40%{opacity:1;transform:scale(1.25)}100%{opacity:0;transform:scale(.4)}}
@keyframes ripple{0%{transform:scale(0);opacity:.6}100%{transform:scale(10);opacity:0}}
"""

LINES=[("The quick brown fox","ctx",0.08),
("jumps over the lazy dog.","del",0.24),
("leaps over the lazy dog.","add",0.31),
("Pack my box with","ctx",0.43),
("five dozen liquor jugs.","del",0.53),
("five dozen jugs.","add",0.60),
("Sphinx of black quartz,","ctx",0.71),
("judge my vow.","del",0.80),
("judge my vows.","add",0.87)]
GUT={"ctx":"&nbsp;","del":"\u2212","add":"+"}


def build(W, H, scale=None):
    css = scale_css(CSS, W, H, scale)
    rows="".join(f"<div class='df-line hide'><span class='df-gut'>{GUT[t]}</span><span>{txt}</span></div>" for txt,t,_ in LINES)
    sparks="".join(
        f"<span class='spk' style='left:{x}%;top:{y}%;animation:spk .9s ease {d}s both'></span>"
        for x,y,d in [(20,18,11.0),(35,12,11.1),(50,20,11.05),(66,14,11.15),(80,22,11.1),(58,40,11.2),(30,46,11.25)])
    html="""<!DOCTYPE html><html><head><meta charset='utf-8'><style>@@CSS@@</style></head><body>
<div class='bg'></div><div class='orb orb1'></div><div class='orb orb2'></div>
<div class='dots'></div><div class='vig'></div><div class='hair'></div>
<div class='brandtop'><span class='w'>Purs</span><span class='t'>Tech</span></div>
<div class='scene sH'>
  <div class='hookq'>Two versions. What changed? 👀</div>
  <div class='hook'>Find every diff<br><span class='g'>in 1 second.</span></div>
</div>
<div class='scene sS'>
  <div class='eyebrow'>PASTE BOTH — IT SCANS 👇</div>
  <div class='edwrap'><div class='ed'>
    <div class='shine'><i></i></div>
    <div class='df-top'><span class='df-dotg'></span><span class='df-title'>Diff Checker</span>
      <span class='df-chips'><span class='chip'>text</span><span class='chip'>code</span></span></div>
    <div class='df-lblrow'><span class='df-count' id='df-count'>0</span><span class='df-countlbl'>changes found</span></div>
    <div class='df-code' id='df-code'>@@ROWS@@<div class='df-scan' id='df-scan'></div></div>
    <div class='df-badge' id='df-badge'><span class='ck'>✓</span><span class='bt'>3 changes found</span></div>
    @@SPARKS@@
  </div></div>
  <div class='cap'>Compare any two texts or code blocks — changes highlighted instantly. <b>Free, in your browser.</b></div>
</div>
<div class='scene sC'>
  <div class='ctah'>Spot every <span class='g'>change.</span></div>
  <div class='trust'><span class='tchip'><span class='ck'>✓</span> No sign-up</span><span class='tchip'><span class='ck'>✓</span> Instant</span><span class='tchip'><span class='ck'>✓</span> 100% private</span></div>
  <div class='ctawrap'><div class='ctabtn'>Compare text free <span class='ar'>→</span><span class='ripple'></span></div></div>
  <div class='ctaurl'><span class='w'>purs</span><span class='g'>tech.com</span></div>
  <div class='ctasub'>free forever — no catch</div>
</div></body></html>"""
    html=html.replace("@@CSS@@",css).replace("@@ROWS@@",rows).replace("@@SPARKS@@",sparks)
    return html


STEP = r"""(t)=>{
  document.getAnimations().forEach(x=>{x.currentTime=t});
  var S=4400,E=11000;
  var p=Math.max(0,Math.min(1,(t-S)/(E-S)));
  var th=[0.08,0.24,0.31,0.43,0.53,0.60,0.71,0.80,0.87];
  var ty=['ctx','del','add','ctx','del','add','ctx','del','add'];
  var lines=document.querySelectorAll('#df-code .df-line');
  var cnt=0;
  for(var k=0;k<lines.length;k++){
    var rev=p>=th[k];
    lines[k].className='df-line '+(rev?ty[k]:'hide');
    if(rev && ty[k]=='add') cnt++;
  }
  var c=document.getElementById('df-count'); if(c){c.textContent=cnt;}
  var sc=document.getElementById('df-scan');
  if(sc){ sc.style.top=(Math.min(p,1)*100)+'%'; sc.style.opacity=(p>0 && p<0.96)?'1':'0'; }
  var badge=document.getElementById('df-badge');
  if(badge){ var loc=Math.max(0,Math.min(1,(p-0.88)/0.06)); badge.style.opacity=loc; badge.style.transform='scale('+(0.7+0.3*loc)+')'; }
  void document.body.offsetHeight;
  return true;
}"""
