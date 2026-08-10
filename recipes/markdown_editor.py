"""
Recipe: Markdown Editor  (purstech.com/tools/markdown-editor)

Scene: typewriter markdown source on top, live-rendered preview blocks
popping in below (H1 -> bold paragraph -> bullets) -> CTA.
"""

from engine import scale_css

SLUG = "markdown-editor"
TAG  = "MarkdownEditor"
NAME = "Markdown Editor"
DUR  = 14.6

AUDIO = [
    # keystroke texture while the source types itself
    ("keys", 4.8, 9.8),
    # a chime as each rendered block pops in (D5, F5, A5, C6)
    ("pluck",  6.15, 587.33, 0.11),
    ("pluck",  7.98, 698.46, 0.11),
    ("pluck",  9.20, 880.00, 0.11),
    ("pluck", 10.10, 1046.50, 0.11),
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
.hook{font-weight:800;font-size:P(110);line-height:1.06;letter-spacing:-3px;color:#fff;margin-top:P(20);animation:riseb .8s cubic-bezier(.34,1.5,.5,1) .55s both;}
.hook .g{background:linear-gradient(90deg,#8A5BFF,#00D4FF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.eyebrow{color:#9A7BFF;font-weight:700;font-size:P(38);letter-spacing:2px;margin-bottom:P(34);animation:riseb .6s ease 3.4s both;}
.edwrap{animation:float 5s ease-in-out 1.2s infinite;}
.ed{position:relative;width:P(900);border-radius:P(30);background:linear-gradient(180deg,#100E1B,#0C0A15);border:1px solid rgba(255,255,255,.14);padding:P(38) P(44);animation:pop .8s cubic-bezier(.34,1.5,.5,1) 4.0s both;text-align:left;box-shadow:0 P(30) P(90) rgba(108,58,255,.30);}
.shine{position:absolute;inset:0;border-radius:inherit;overflow:hidden;pointer-events:none;z-index:7;}
.shine i{position:absolute;inset:0;display:block;background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.13) 48%,transparent 66%);transform:translateX(-120%);animation:shine 1.3s ease 6.0s both;}
.md-top{display:flex;align-items:center;gap:P(14);margin-bottom:P(22);}
.md-dotg{width:P(16);height:P(16);border-radius:50%;background:#8A5BFF;box-shadow:0 0 P(14) #8A5BFF;}
.md-title{color:#fff;font-weight:700;font-size:P(40);}
.md-chips{margin-left:auto;display:flex;gap:P(10);}
.chip{font-size:P(25);font-weight:700;color:#C2C2D4;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);padding:P(8) P(15);border-radius:P(999);}
.md-pane{background:#0A0813;border:1px solid rgba(255,255,255,.10);border-radius:P(16);padding:P(16) P(18);margin-top:P(16);}
.md-plabel{font-size:P(23);font-weight:800;letter-spacing:2px;text-transform:uppercase;margin-bottom:P(12);}
.md-pane.src .md-plabel{color:#7C7C92;}
.md-pane.prev .md-plabel{color:#5fe0a8;}
.md-src{font-family:'JetBrains Mono','DejaVu Sans Mono',monospace;font-size:P(31);line-height:1.5;color:#9AA0B4;white-space:pre-wrap;min-height:P(190);}
.caret{display:inline-block;width:P(3);height:P(34);background:#00D4FF;vertical-align:P(-4);margin-left:P(2);box-shadow:0 0 P(8) #00D4FF;animation:caret 1s ease-in-out 4.4s infinite;}
.md-prev{min-height:P(210);}
.mb{opacity:0;}
.md-h1{font-weight:800;font-size:P(52);color:#fff;letter-spacing:-1px;padding-bottom:P(10);margin-bottom:P(8);border-bottom:1px solid rgba(255,255,255,.10);}
.md-p{font-size:P(36);color:#D8D8E6;line-height:1.4;margin-bottom:P(10);}
.md-p b{color:#fff;font-weight:800;}
.md-li{font-size:P(36);color:#D8D8E6;line-height:1.5;display:flex;align-items:center;gap:P(12);}
.md-li .bu{color:#2BF089;font-weight:900;font-size:P(40);line-height:1;}
.spk{position:absolute;width:P(15);height:P(15);border-radius:50%;background:radial-gradient(circle,#fff,#8A5BFF);opacity:0;z-index:6;}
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
@keyframes caret{0%,45%{opacity:1}55%,100%{opacity:.15}}
@keyframes shine{0%{transform:translateX(-120%)}100%{transform:translateX(120%)}}
@keyframes spk{0%{opacity:0;transform:scale(0)}40%{opacity:1;transform:scale(1.25)}100%{opacity:0;transform:scale(.4)}}
@keyframes ripple{0%{transform:scale(0);opacity:.6}100%{transform:scale(10);opacity:0}}
"""


def build(W, H, scale=None):
    css = scale_css(CSS, W, H, scale)
    sparks="".join(
        f"<span class='spk' style='left:{x}%;top:{y}%;animation:spk .9s ease {d}s both'></span>"
        for x,y,d in [(22,20,9.9),(40,14,10.0),(58,22,9.95),(74,16,10.05),(50,40,10.1),(30,50,10.15)])
    html="""<!DOCTYPE html><html><head><meta charset='utf-8'><style>@@CSS@@</style></head><body>
<div class='bg'></div><div class='orb orb1'></div><div class='orb orb2'></div>
<div class='dots'></div><div class='vig'></div><div class='hair'></div>
<div class='brandtop'><span class='w'>Purs</span><span class='t'>Tech</span></div>
<div class='scene sH'>
  <div class='hookq'>Formatting docs the slow way? ✍️</div>
  <div class='hook'>Type Markdown,<br><span class='g'>see it instantly.</span></div>
</div>
<div class='scene sS'>
  <div class='eyebrow'>TYPE → LIVE PREVIEW 👇</div>
  <div class='edwrap'><div class='ed'>
    <div class='shine'><i></i></div>
    <div class='md-top'><span class='md-dotg'></span><span class='md-title'>Markdown Editor</span>
      <span class='md-chips'><span class='chip'>notes</span><span class='chip'>README</span></span></div>
    <div class='md-pane src'><div class='md-plabel'>Markdown</div><div><span class='md-src' id='md-src'></span><span class='caret'></span></div></div>
    <div class='md-pane prev'><div class='md-plabel'>Preview</div><div class='md-prev' id='md-prev'>
      <div class='mb md-h1'>Weekly Update</div>
      <div class='mb md-p'><b>Shipped</b> the new API</div>
      <div class='mb md-li'><span class='bu'>&bull;</span>Faster search</div>
      <div class='mb md-li'><span class='bu'>&bull;</span>Dark mode</div>
    </div></div>
    @@SPARKS@@
  </div></div>
  <div class='cap'>Write formatted notes, READMEs &amp; docs — rendered as you type. <b>Free, in your browser.</b></div>
</div>
<div class='scene sC'>
  <div class='ctah'>Start <span class='g'>writing.</span></div>
  <div class='trust'><span class='tchip'><span class='ck'>✓</span> No sign-up</span><span class='tchip'><span class='ck'>✓</span> Instant</span><span class='tchip'><span class='ck'>✓</span> 100% private</span></div>
  <div class='ctawrap'><div class='ctabtn'>Open the editor <span class='ar'>→</span><span class='ripple'></span></div></div>
  <div class='ctaurl'><span class='w'>purs</span><span class='g'>tech.com</span></div>
  <div class='ctasub'>free forever — no catch</div>
</div></body></html>"""
    html=html.replace("@@CSS@@",css).replace("@@SPARKS@@",sparks)
    return html


STEP = r"""(t)=>{
  document.getAnimations().forEach(x=>{x.currentTime=t});
  var S=4400,E=11000;
  var p=Math.max(0,Math.min(1,(t-S)/(E-S)));
  var SRC="# Weekly Update\n**Shipped** the new API\n- Faster search\n- Dark mode";
  var pt=Math.max(0,Math.min(1,(p-0.05)/0.77));
  var typed=Math.round(pt*SRC.length);
  var src=document.getElementById('md-src'); if(src){src.textContent=SRC.substring(0,typed);}
  var thr=[0.222,0.498,0.682,0.820];
  var blocks=document.querySelectorAll('#md-prev .mb');
  for(var i=0;i<blocks.length;i++){
    var a=Math.max(0,Math.min(1,(p-thr[i])/0.045));
    blocks[i].style.opacity=a;
    blocks[i].style.transform='translateY('+((1-a)*12)+'px) scale('+(0.92+0.08*a)+')';
  }
  void document.body.offsetHeight;
  return true;
}"""
