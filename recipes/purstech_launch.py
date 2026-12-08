"""
Recipe: PursTech Launch Film  (purstech.com)

6-Beat SaaS Launch Film modeled on FlowUp's problem-first, product-second pacing:
  Beat 1 (0.0s - 4.5s)  : Problem   — Floating paywall/login/upload chaos + kinetic text
  Beat 2 (4.5s - 7.5s)  : Promise   — Cursor click on "100% LOCAL" -> PursTech. reveal
  Beat 3 (7.5s - 10.5s) : Product   — "74+ tools. One browser." + floating tool cards
  Beat 4 (10.5s - 18.5s): Features  — 3 rapid interactive UI demos (OCR, BG Remover, CSS Studio)
  Beat 5 (18.5s - 21.5s): Payoff    — "Work faster. Keep it private. Pay nothing." -> PursTech.
  Beat 6 (21.5s - 24.0s): Outro     — purstech.com · No Login · 100% Free

Customizable via env vars for the Creative Team workflow:
  LAUNCH_HOOK (optional override for Beat 1 sub-hook)
  LAUNCH_TAGLINE (optional override for Beat 5 sub-tagline)
"""

import html
import os

from engine import scale_css

SLUG = "purstech-launch"
TAG = "PursTechLaunch"
NAME = "PursTech 6-Beat Launch Film"
DUR = 24.0
URL = "https://www.purstech.com"
TAGLINE = "74+ free browser-only tools — zero login, zero file uploads."
STANDARD_AUDIO = False

# Beat-synced audio cues layered on top of engine.py bed
AUDIO = [
    ("whoosh", 4.35),
    ("pluck", 5.35, 880.0, 0.14),     # Cursor click on "100% LOCAL"
    ("whoosh", 7.35),
    ("pluck", 8.40, 587.33, 0.11),    # Floating cards fan out
    ("whoosh", 10.35),
    ("keys", 10.90, 12.10),           # Demo 1: Ctrl+V OCR typing
    ("pluck", 12.60, 783.99, 0.13),   # Demo 1: .XLS ready
    ("scanhum", 13.45, 1.85),         # Demo 2: Local WASM BG scan
    ("pluck", 15.30, 987.77, 0.13),   # Demo 2: Cutout complete
    ("pluck", 17.65, 1174.66, 0.14),  # Demo 3: Copy Tailwind v4
    ("riser", 17.90, 0.85, 0.11),
    ("whoosh", 18.45),
    ("pluck", 19.80, 1046.50, 0.14),  # Payoff brand lock
    ("pluck", 21.65, 1318.51, 0.12),  # Outro chime
]

CSS = r"""
*{margin:0;padding:0;box-sizing:border-box;}
html,body{
  width:@W@px;height:@H@px;overflow:hidden;
  background:#070710;color:#FFFFFF;
  font-family:'Poppins','Noto Color Emoji',sans-serif;
}
.bg{
  position:absolute;inset:0;
  background:
    radial-gradient(circle at 50% 45%, rgba(56,189,248,.16) 0%, rgba(108,58,255,.14) 36%, rgba(7,7,16,0) 72%);
}
.orb{position:absolute;border-radius:50%;opacity:.42;}
.orb1{width:P(560);height:P(560);left:P(-140);top:P(-120);background:radial-gradient(circle,#6C3AFF,transparent 70%);filter:blur(P(45));}
.orb2{width:P(620);height:P(620);right:P(-180);bottom:P(-140);background:radial-gradient(circle,#06B6D4,transparent 70%);filter:blur(P(50));}
.dots{
  position:absolute;inset:0;
  background-image:radial-gradient(rgba(255,255,255,.055) P(1.4),transparent P(1.4));
  background-size:P(40) P(40);opacity:.45;
}
.vig{position:absolute;inset:0;background:radial-gradient(circle at 50% 50%,transparent 52%,rgba(0,0,0,.62));pointer-events:none;}
.hair{
  position:absolute;left:0;top:0;width:100%;height:P(7);z-index:10;
  background:linear-gradient(90deg,#06B6D4,#6C3AFF,#EC4899);
}
.brandtop{
  position:absolute;top:P(54);width:100%;text-align:center;z-index:8;
  font-weight:800;font-size:P(40);letter-spacing:-1px;
}
.brandtop .w{color:#FFFFFF;}.brandtop .t{color:#8A5BFF;}

.stage{
  position:absolute;inset:0;
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  padding:P(120) P(64) P(190) P(64);
  text-align:center;z-index:4;
}
.beat{
  position:absolute;inset:0;
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  padding:P(110) P(64) P(190) P(64);
  opacity:0;pointer-events:none;
}
.k-title{
  font-size:P(86);font-weight:800;line-height:1.08;letter-spacing:-2px;color:#FFFFFF;
}
.k-sub{
  font-size:P(34);font-weight:500;line-height:1.4;color:#94A3B8;margin-top:P(22);max-width:P(820);
}
.pill-hi{
  display:inline-block;padding:P(6) P(22);border-radius:P(16);
  background:linear-gradient(90deg,#2563EB,#38BDF8);color:#FFFFFF;
  box-shadow:0 P(10) P(32) rgba(56,189,248,.35);
}
.grad{
  background:linear-gradient(90deg,#06B6D4,#8A5BFF,#EC4899);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}

/* Floating chaos cards (Beat 1) */
.chaos-wrap{position:relative;width:P(880);height:P(440);margin-bottom:P(36);}
.c-card{
  position:absolute;padding:P(18) P(26);border-radius:P(18);
  background:rgba(18,18,34,.92);border:P(1.5) solid rgba(244,63,94,.45);
  color:#FDA4AF;font-size:P(24);font-weight:600;
  box-shadow:0 P(16) P(40) rgba(0,0,0,.45);
  white-space:nowrap;
}

/* Cursor + Ripple */
.cursor{
  position:absolute;width:P(46);height:P(46);z-index:20;pointer-events:none;
  transform:translate(0,0);opacity:0;
}
.cursor svg{width:100%;height:100%;filter:drop-shadow(0 P(6) P(12) rgba(0,0,0,.55));}
.click-ring{
  position:absolute;width:P(80);height:P(80);border-radius:50%;
  border:P(4) solid #38BDF8;opacity:0;pointer-events:none;z-index:19;
}

/* Floating Product Suite Cards (Beat 3) */
.suite-grid{
  display:grid;grid-template-columns:1fr 1fr;gap:P(22);
  width:P(840);margin-top:P(42);
}
.s-card{
  background:rgba(16,18,34,.92);border:P(1.5) solid rgba(138,91,255,.35);
  border-radius:P(22);padding:P(26) P(24);text-align:left;
  box-shadow:0 P(18) P(44) rgba(0,0,0,.45);
}
.s-tag{font-size:P(18);font-weight:700;letter-spacing:1.2px;color:#38BDF8;text-transform:uppercase;}
.s-name{font-size:P(28);font-weight:800;color:#FFFFFF;margin-top:P(6);}
.s-meta{font-size:P(20);color:#94A3B8;margin-top:P(4);}

/* Feature Demo Window (Beat 4) */
.demo-box{
  width:P(880);background:rgba(14,16,30,.96);
  border:P(2) solid rgba(56,189,248,.42);border-radius:P(28);
  padding:P(34);text-align:left;
  box-shadow:0 P(28) P(70) rgba(0,0,0,.6);
  margin-top:P(32);position:relative;overflow:hidden;
}
.demo-head{
  display:flex;align-items:center;justify-content:space-between;
  padding-bottom:P(20);border-bottom:1px solid rgba(255,255,255,.08);
  margin-bottom:P(24);
}
.demo-title{font-size:P(28);font-weight:800;color:#FFFFFF;}
.demo-pill{
  padding:P(8) P(18);border-radius:999px;font-size:P(18);font-weight:700;
  background:rgba(34,197,94,.16);border:1px solid rgba(34,197,94,.5);color:#4ADE80;
}
.tbl-row{
  display:grid;grid-template-columns:2fr 1fr 1fr;gap:P(12);
  padding:P(14) P(18);border-radius:P(12);margin-bottom:P(10);
  background:rgba(255,255,255,.04);font-size:P(23);color:#E2E8F0;
}
.tbl-row.hdr{background:rgba(108,58,255,.22);font-weight:700;color:#C4B5FD;}
.scan-line{
  position:absolute;left:0;right:0;height:P(5);
  background:linear-gradient(90deg,transparent,#22D3EE,#EC4899,transparent);
  box-shadow:0 0 P(22) #22D3EE;opacity:0;
}
.code-pre{
  background:#090A14;border:1px solid rgba(255,255,255,.1);border-radius:P(16);
  padding:P(22);font-family:monospace;font-size:P(21);line-height:1.55;color:#7DD3FC;
}

/* Brand Lock & Outro */
.logo-xl{font-size:P(118);font-weight:800;letter-spacing:-3px;}
.logo-sub{font-size:P(28);letter-spacing:P(4);color:#94A3B8;text-transform:uppercase;margin-top:P(14);}
.cta-url{font-size:P(64);font-weight:800;letter-spacing:-1px;margin-top:P(18);}
.trust-row{display:flex;flex-wrap:wrap;justify-content:center;gap:P(14);margin-top:P(28);}
.tchip{
  padding:P(12) P(22);border-radius:999px;font-size:P(22);font-weight:600;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);color:#E2E8F0;
}

/* FlowUp-style 6-Beat Chapter Timeline Bar at Bottom */
.timeline{
  position:absolute;left:P(56);right:P(56);bottom:P(48);z-index:12;
  background:rgba(12,13,24,.92);border:1px solid rgba(255,255,255,.12);
  border-radius:P(20);padding:P(12);
  display:grid;grid-template-columns:repeat(6,1fr);gap:P(8);
  box-shadow:0 P(14) P(36) rgba(0,0,0,.5);
}
.tl-item{
  padding:P(12) P(6);border-radius:P(12);text-align:center;
  font-size:P(19);font-weight:700;color:#64748B;
  background:rgba(255,255,255,.03);transition:none;
}
.tl-item.active{
  background:linear-gradient(135deg,#2563EB,#38BDF8);
  color:#FFFFFF;box-shadow:0 P(6) P(20) rgba(37,99,235,.45);
}

.mt-28{margin-top:P(28);opacity:0;}
.mt-36{margin-top:P(36);}
.h-feat{font-size:P(62);}
.d2-body{padding:P(34);text-align:center;font-size:P(30);color:#E2E8F0;background:rgba(255,255,255,.03);border-radius:P(16);}
"""


def build(w, h, scale=None):
    hook = html.escape(os.environ.get("LAUNCH_HOOK", "Too many logins. Too many paywalls."))
    tagline = html.escape(os.environ.get("LAUNCH_TAGLINE", "74+ Free Browser Tools · Zero Uploads"))
    css = scale_css(CSS, w, h, scale)
    if w == h:  # 1080x1080 square cut: compact spacing so zero overlap with header or timeline
        css += (
            "\n/* launch-film 1x1 responsive polish */\n"
            ".beat{padding:105px 52px 128px 52px !important;}\n"
            ".chaos-wrap{width:760px !important;height:230px !important;margin-bottom:20px !important;}\n"
            ".k-title{font-size:60px !important;}\n"
            ".k-sub{font-size:24px !important;margin-top:14px !important;}\n"
            ".suite-grid{width:780px !important;gap:14px !important;margin-top:24px !important;}\n"
            ".s-card{padding:18px 20px !important;}\n"
            ".demo-box{width:800px !important;padding:24px !important;margin-top:20px !important;}\n"
            ".logo-xl{font-size:88px !important;}\n"
            ".timeline{left:40px !important;right:40px !important;bottom:24px !important;padding:8px !important;}\n"
            ".tl-item{padding:9px 4px !important;font-size:15px !important;}\n"
        )
    elif w > h:  # 1920x1080 widescreen cut (YouTube / Product Hunt / Website Hero)
        css += (
            "\n/* launch-film 16x9 widescreen polish */\n"
            ".brandtop{top:34px !important;font-size:34px !important;}\n"
            ".beat{padding:96px 140px 136px 140px !important;}\n"
            ".chaos-wrap{width:1180px !important;height:250px !important;margin-bottom:18px !important;}\n"
            ".k-title{font-size:74px !important;}\n"
            ".k-sub{font-size:28px !important;margin-top:16px !important;}\n"
            ".suite-grid{grid-template-columns:repeat(4,1fr) !important;width:1360px !important;gap:18px !important;margin-top:34px !important;}\n"
            ".demo-box{width:1040px !important;padding:28px !important;margin-top:22px !important;}\n"
            ".timeline{left:220px !important;right:220px !important;bottom:28px !important;}\n"
        )

    html_doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head>
<body>
  <div class="bg"></div><div class="orb orb1"></div><div class="orb orb2"></div>
  <div class="dots"></div><div class="vig"></div><div class="hair"></div>
  <div class="brandtop"><span class="w">Purs</span><span class="t">Tech</span></div>

  <!-- BEAT 1: PROBLEM (0.0s - 4.5s) -->
  <div class="beat" id="b1">
    <div class="chaos-wrap">
      <div class="c-card" id="cc1" style="left:4%;top:8%;transform:rotate(-5deg);">🔒 Create account to download</div>
      <div class="c-card" id="cc2" style="right:4%;top:14%;transform:rotate(4deg);">💳 Free limit: 2 files/day</div>
      <div class="c-card" id="cc3" style="left:12%;bottom:16%;transform:rotate(3deg);">☁️ Uploading private invoice...</div>
      <div class="c-card" id="cc4" style="right:10%;bottom:8%;transform:rotate(-4deg);">⚠️ Watermark added on export</div>
    </div>
    <div class="k-title" id="b1t">{hook}</div>
    <div class="k-sub">Every quick task turns into 5 tabs and a subscription wall.</div>
  </div>

  <!-- BEAT 2: PROMISE (4.5s - 7.5s) -->
  <div class="beat" id="b2">
    <div class="k-title" id="b2t1">Give yourself <span class="pill-hi" id="b2btn">100% LOCAL</span></div>
    <div class="logo-xl mt-28" id="b2logo">Purs<span class="grad">Tech.</span></div>
  </div>

  <!-- BEAT 3: PRODUCT (7.5s - 10.5s) -->
  <div class="beat" id="b3">
    <div class="k-title">74+ tools. <span class="grad">One browser.</span></div>
    <div class="suite-grid">
      <div class="s-card" id="sc1"><div class="s-tag">OCR · WASM</div><div class="s-name">Image to Excel</div><div class="s-meta">Ctrl+V → .XLS</div></div>
      <div class="s-card" id="sc2"><div class="s-tag">AI · LOCAL</div><div class="s-name">BG Remover</div><div class="s-meta">Zero server upload</div></div>
      <div class="s-card" id="sc3"><div class="s-tag">DEV · CSS</div><div class="s-name">Tailwind v4 Studio</div><div class="s-meta">Gradients &amp; glass</div></div>
      <div class="s-card" id="sc4"><div class="s-tag">PDF · PRIVACY</div><div class="s-name">EXIF &amp; PDF Suite</div><div class="s-meta">Strip GPS &amp; merge</div></div>
    </div>
  </div>

  <!-- BEAT 4: FEATURES (10.5s - 18.5s) -->
  <div class="beat" id="b4">
    <div class="k-title h-feat" id="b4head">Extract tables in seconds</div>
    <div class="demo-box" id="d1">
      <div class="demo-head"><div class="demo-title">📊 Image to Excel OCR</div><div class="demo-pill" id="d1p">CTRL+V READY</div></div>
      <div class="tbl-row hdr"><div>Item</div><div>Qty</div><div>Total</div></div>
      <div class="tbl-row" id="d1r1"><div>Q4 Cloud Audit</div><div>12</div><div>$4,250.00</div></div>
      <div class="tbl-row" id="d1r2"><div>Design Retainer</div><div>04</div><div>$1,800.00</div></div>
    </div>
    <div class="demo-box" id="d2" style="display:none;">
      <div class="demo-head"><div class="demo-title">✂️ AI Background Remover</div><div class="demo-pill" id="d2p">SCANNING...</div></div>
      <div class="d2-body">Subject isolated cleanly · Transparent PNG ready</div>
      <div class="scan-line" id="d2scan"></div>
    </div>
    <div class="demo-box" id="d3" style="display:none;">
      <div class="demo-head"><div class="demo-title">🎨 CSS &amp; Tailwind v4 Studio</div><div class="demo-pill" id="d3p">EXPORT READY</div></div>
      <div class="code-pre">bg-gradient-to-r from-cyan-400 via-violet-500 to-pink-500<br/>backdrop-blur-xl border border-white/15 rounded-2xl</div>
    </div>
  </div>

  <!-- BEAT 5: PAYOFF (18.5s - 21.5s) -->
  <div class="beat" id="b5">
    <div class="k-title" id="b5t">Work <span class="grad">faster.</span> Keep it <span class="grad">private.</span></div>
    <div class="logo-xl mt-36">Purs<span class="grad">Tech.</span></div>
    <div class="logo-sub">{tagline}</div>
  </div>

  <!-- BEAT 6: OUTRO (21.5s - 24.0s) -->
  <div class="beat" id="b6">
    <div class="logo-xl">Purs<span class="grad">Tech.</span></div>
    <div class="cta-url"><span class="grad">purstech.com</span></div>
    <div class="trust-row">
      <span class="tchip">✓ No Login</span>
      <span class="tchip">✓ No Watermarks</span>
      <span class="tchip">✓ 100% Free</span>
    </div>
  </div>

  <!-- Animated Cursor -->
  <div class="cursor" id="cur">
    <svg viewBox="0 0 24 24" fill="#FFFFFF" stroke="#070710" stroke-width="1.5">
      <path d="M5 3l14 9-6 1.5L10 20z"/>
    </svg>
  </div>
  <div class="click-ring" id="ring"></div>

  <!-- 6-Beat Timeline Bar -->
  <div class="timeline">
    <div class="tl-item active" id="tl0">Problem</div>
    <div class="tl-item" id="tl1">Promise</div>
    <div class="tl-item" id="tl2">Product</div>
    <div class="tl-item" id="tl3">Features</div>
    <div class="tl-item" id="tl4">Payoff</div>
    <div class="tl-item" id="tl5">Outro</div>
  </div>
</body></html>"""
    return html_doc


STEP = r"""(t)=>{
  var sec = t / 1000.0;
  var beats = [
    {id:'b1', s:0.0,  e:4.5},
    {id:'b2', s:4.5,  e:7.5},
    {id:'b3', s:7.5,  e:10.5},
    {id:'b4', s:10.5, e:18.5},
    {id:'b5', s:18.5, e:21.5},
    {id:'b6', s:21.5, e:24.5}
  ];
  var activeIdx = 0;
  for(var i=0;i<beats.length;i++){
    var b = beats[i], el = document.getElementById(b.id);
    if(!el) continue;
    var inWin = (sec >= b.s && sec < b.e) || (i===5 && sec >= b.s);
    if(inWin) activeIdx = i;
    var fadeIn = Math.max(0, Math.min(1, (sec - b.s) / 0.25));
    var fadeOut = (i < 5) ? Math.max(0, Math.min(1, (b.e - sec) / 0.20)) : 1;
    var op = inWin ? Math.min(fadeIn, fadeOut) : 0;
    el.style.opacity = op;
    el.style.transform = 'translateY(' + ((1 - fadeIn) * 24) + 'px)';
    var tl = document.getElementById('tl' + i);
    if(tl) tl.className = 'tl-item' + (i === activeIdx ? ' active' : '');
  }

  // Beat 1 subtle float on chaos cards
  for(var k=1;k<=4;k++){
    var cc = document.getElementById('cc'+k);
    if(cc && sec < 4.6){
      var dy = Math.sin(sec * 2.2 + k) * 8;
      cc.style.marginTop = dy + 'px';
    }
  }

  // Beat 2 cursor click at 5.35s -> reveal logo
  var cur = document.getElementById('cur');
  var ring = document.getElementById('ring');
  var b2logo = document.getElementById('b2logo');
  if(sec >= 4.7 && sec < 7.4){
    var p2 = Math.max(0, Math.min(1, (sec - 4.7) / 0.65));
    cur.style.opacity = 1;
    var btn = document.getElementById('b2btn');
    var tx = window.innerWidth * 0.56, ty = window.innerHeight * 0.44;
    if(btn){ var rc = btn.getBoundingClientRect(); tx = rc.left + rc.width * 0.52; ty = rc.top + rc.height * 0.55; }
    var sx = window.innerWidth * 0.24, sy = window.innerHeight * 0.72;
    cur.style.left = (sx + (tx - sx) * p2) + 'px';
    cur.style.top = (sy + (ty - sy) * p2) + 'px';
    var clickScale = (sec > 5.30 && sec < 5.55) ? 0.82 : 1.0;
    cur.style.transform = 'scale(' + clickScale + ')';
    if(sec >= 5.35 && sec < 5.85){
      var rp = (sec - 5.35) / 0.5;
      ring.style.opacity = 1 - rp;
      ring.style.left = (tx - 32) + 'px'; ring.style.top = (ty - 32) + 'px';
      ring.style.transform = 'scale(' + (0.6 + rp * 1.4) + ')';
    } else { ring.style.opacity = 0; }
    if(b2logo){
      var lp = Math.max(0, Math.min(1, (sec - 5.45) / 0.35));
      b2logo.style.opacity = lp;
      b2logo.style.transform = 'scale(' + (0.88 + lp * 0.12) + ')';
    }
  } else {
    cur.style.opacity = 0;
    ring.style.opacity = 0;
  }

  // Beat 4 sub-demos: 10.5-13.2 OCR, 13.2-15.9 BG Remover, 15.9-18.5 CSS Studio
  var d1 = document.getElementById('d1'), d2 = document.getElementById('d2'), d3 = document.getElementById('d3');
  var b4h = document.getElementById('b4head');
  if(sec >= 10.5 && sec < 18.5){
    if(sec < 13.2){
      d1.style.display='block'; d2.style.display='none'; d3.style.display='none';
      b4h.textContent = 'Extract tables in seconds';
      var p1 = Math.max(0, Math.min(1, (sec - 11.2) / 1.0));
      document.getElementById('d1r1').style.opacity = p1 > 0.2 ? 1 : 0.2;
      document.getElementById('d1r2').style.opacity = p1 > 0.6 ? 1 : 0.2;
      document.getElementById('d1p').textContent = (sec > 12.4) ? '.XLS EXPORTED ✓' : 'RUNNING OCR...';
    } else if(sec < 15.9){
      d1.style.display='none'; d2.style.display='block'; d3.style.display='none';
      b4h.textContent = 'Cut backgrounds locally';
      var sp = Math.max(0, Math.min(1, (sec - 13.45) / 1.8));
      var sl = document.getElementById('d2scan');
      sl.style.top = (sp * 100) + '%';
      sl.style.opacity = (sp > 0 && sp < 0.96) ? 1 : 0;
      document.getElementById('d2p').textContent = (sec > 15.2) ? '100% LOCAL PNG ✓' : 'ISOLATING SUBJECT...';
    } else {
      d1.style.display='none'; d2.style.display='none'; d3.style.display='block';
      b4h.textContent = 'Ship UI gradients faster';
      document.getElementById('d3p').textContent = (sec > 17.5) ? 'COPIED TAILWIND V4 ✓' : 'LIVE PREVIEW';
    }
  }
  void document.body.offsetHeight;
  return true;
}"""
