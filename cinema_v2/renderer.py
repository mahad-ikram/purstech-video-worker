#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Deterministic Multi-Arc Obsidian Motion Renderer
Authentic PursTech Brand Edition with 432 Anti-Repetition Variants:
  - 4 Narrative Arcs (show_first, hook_proof, speed_run, problem_bridge)
  - 4 PursTech Lighting Presets (all strictly inside #070614 / #7C3AED / #7991F6 / #23CFEE)
  - 3 Backdrop Textures (micro_dots, fine_grid, pure_obsidian)
  - 3 Orb Styles (liquid_sphere, orbital_rings, prism_pulse)
  - Optional cold-feed hook eyebrow & 3-tone syntax-highlighted 3D code plane
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
from typing import Any

from cinema_v2.audio_engine import synthesize_cinema_audio
from cinema_v2.director import CinemaBlueprint

RATIOS: dict[str, dict[str, Any]] = {
    "9x16": {"w": 1080, "h": 1920, "fps": 30, "prefix": "PursTech_CinemaV2_9x16"},
    "1x1":  {"w": 1080, "h": 1080, "fps": 30, "prefix": "PursTech_CinemaV2_1x1"},
    "16x9": {"w": 1920, "h": 1080, "fps": 30, "prefix": "PursTech_CinemaV2_16x9"},
}

CHROMIUM_ARGS = [
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--disable-backgrounding-occluded-windows",
]

# 4 Distinct 24.0s Narrative Arcs — guarantees no two consecutive videos share the same scene order!
ARC_SCHEDULES: dict[str, dict[str, tuple[float, float]]] = {
    "show_first": {
        "s1": (0.00, 3.25), "s2": (3.15, 6.25), "s3": (6.15, 8.85), "s4": (8.75, 11.45),
        "s5": (11.35, 14.85), "s6": (14.75, 18.85), "s7": (18.75, 21.45), "s8": (21.35, 24.50),
    },
    "hook_proof": {
        "s5": (0.00, 3.50), "s6": (3.40, 7.50), "s2": (7.40, 10.50), "s4": (10.40, 13.10),
        "s1": (13.00, 16.25), "s7": (16.15, 18.85), "s3": (18.75, 21.45), "s8": (21.35, 24.50),
    },
    "speed_run": {
        "s4": (0.00, 2.75), "s1": (2.65, 5.90), "s2": (5.80, 8.90), "s7": (8.80, 11.50),
        "s6": (11.40, 15.50), "s5": (15.40, 18.90), "s3": (18.80, 21.45), "s8": (21.35, 24.50),
    },
    "problem_bridge": {
        "s7": (0.00, 2.80), "s2": (2.70, 5.80), "s6": (5.70, 9.80), "s5": (9.70, 13.20),
        "s4": (13.10, 15.80), "s1": (15.70, 18.95), "s3": (18.85, 21.45), "s8": (21.35, 24.50),
    },
}

LIGHTING_CSS: dict[str, str] = {
    "violet_top_cyan_bot": (
        "radial-gradient(ellipse 68% 44% at 24% 8%, rgba(124, 58, 237, 0.28) 0%, rgba(79, 70, 229, 0.10) 42%, rgba(7, 6, 20, 0) 74%),"
        "radial-gradient(ellipse 64% 44% at 80% 92%, rgba(35, 207, 238, 0.22) 0%, rgba(6, 182, 212, 0.08) 44%, rgba(7, 6, 20, 0) 72%)"
    ),
    "cyan_top_violet_bot": (
        "radial-gradient(ellipse 66% 42% at 76% 10%, rgba(35, 207, 238, 0.26) 0%, rgba(56, 190, 245, 0.09) 42%, rgba(7, 6, 20, 0) 74%),"
        "radial-gradient(ellipse 68% 46% at 22% 92%, rgba(124, 58, 237, 0.26) 0%, rgba(79, 70, 229, 0.10) 44%, rgba(7, 6, 20, 0) 74%)"
    ),
    "center_indigo_halo": (
        "radial-gradient(ellipse 72% 40% at 50% -4%, rgba(79, 70, 229, 0.32) 0%, rgba(124, 58, 237, 0.12) 42%, rgba(7, 6, 20, 0) 74%),"
        "radial-gradient(ellipse 60% 34% at 50% 104%, rgba(35, 207, 238, 0.24) 0%, rgba(7, 6, 20, 0) 70%)"
    ),
    "aurora_diagonal": (
        "radial-gradient(ellipse 70% 42% at 18% 22%, rgba(124, 58, 237, 0.26) 0%, transparent 72%),"
        "radial-gradient(ellipse 62% 38% at 54% 52%, rgba(56, 190, 245, 0.11) 0%, transparent 68%),"
        "radial-gradient(ellipse 66% 42% at 86% 84%, rgba(35, 207, 238, 0.24) 0%, transparent 72%)"
    ),
}

ICONS: dict[str, str] = {
    "table": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="9" y1="4" x2="9" y2="20"/><line x1="15" y1="4" x2="15" y2="20"/></svg>',
    "img":   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="M21 15l-5-5L5 20"/></svg>',
    "pdf":   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
    "code":  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "lock":  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    "json":  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M8 3H6a2 2 0 0 0-2 2v4a2 2 0 0 1-2 2 2 2 0 0 1 2 2v4a2 2 0 0 0 2 2h2"/><path d="M16 3h2a2 2 0 0 1 2 2v4a2 2 0 0 0 2 2 2 2 0 0 0-2 2v4a2 2 0 0 1-2 2h-2"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>',
    "qr":    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM18 18h3v3h-3z"/></svg>',
    "seo":   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    "spark": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/></svg>',
}


def _e(s: str) -> str:
    return html.escape(str(s or ""))


def _highlight_code_line(raw: str) -> str:
    """Safe 3-tone syntax highlight (violet keywords, cyan strings, crisp white code)."""
    esc = _e(raw)
    esc = re.sub(r"(&#x27;[^&]*&#x27;|&quot;[^&]*&quot;)", r'<span class="ck-str">\1</span>', esc)
    esc = re.sub(
        r"\b(const|await|import|from|return|async|true|false|assert)\b",
        r'<span class="ck-kw">\1</span>',
        esc,
    )
    return f'<div class="ch-line">{esc}</div>'


def _run_ffmpeg(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        err_tail = (res.stderr or "")[-1200:]
        raise RuntimeError(f"FFmpeg failed during {label} (rc={res.returncode}):\n{err_tail}")


def build_cinema_html(bp: CinemaBlueprint, w: int, h: int) -> str:
    """Builds the self-contained PursTech-branded multi-arc obsidian HTML5 motion canvas."""
    u = min(w, h) / 1080.0
    is_wide = w > h
    schedule = ARC_SCHEDULES.get(bp.arc_id, ARC_SCHEDULES["show_first"])
    first_scene = min(schedule.items(), key=lambda kv: kv[1][0])[0]

    tiles_html = []
    for idx, (ico_key, label) in enumerate(bp.grid_tiles[:9]):
        svg = ICONS.get(ico_key, ICONS["spark"])
        cls = "g-tile hero-tile" if idx == 4 else "g-tile"
        tiles_html.append(
            f'<div class="{cls}" id="gt{idx}"><div class="g-ico">{svg}</div><div class="g-lbl">{_e(label)}</div></div>'
        )

    rows_html = []
    for idx, (c1, c2, c3) in enumerate(bp.demo_rows[:3]):
        rows_html.append(
            f'<div class="d-row" id="dr{idx}"><span class="d-c1">{_e(c1)}</span>'
            f'<span class="d-c2">{_e(c2)}</span><span class="d-c3">{_e(c3)}</span></div>'
        )

    code_lines_html = "".join(_highlight_code_line(ln) for ln in bp.code_horizon_lines[:3])
    claim_js_data = [{"p": c[0], "a": c[1]} for c in bp.contour_claims[:3]]

    meta_json = (
        json.dumps(
            {
                "f1": bp.form_field_1_value,
                "f2": bp.form_field_2_value,
                "beams": bp.beam_tokens[:3],
                "claims": claim_js_data,
                "sched": schedule,
                "first": first_scene,
                "orbStyle": bp.orb_style,
            },
            ensure_ascii=False,
        )
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )

    ring_w_scale = 1.45 if is_wide else 1.0
    light_bg = LIGHTING_CSS.get(bp.lighting_id, LIGHTING_CSS["violet_top_cyan_bot"])
    if bp.texture_id == "fine_grid":
        tex_bg = ", linear-gradient(rgba(121,145,246,0.045) 1px, transparent 1px), linear-gradient(90deg, rgba(121,145,246,0.045) 1px, transparent 1px)"
        tex_sz = f", calc(44 * var(--u)) calc(44 * var(--u)), calc(44 * var(--u)) calc(44 * var(--u))"
    elif bp.texture_id == "pure_obsidian":
        tex_bg = ""
        tex_sz = ""
    else:
        tex_bg = ", radial-gradient(rgba(148, 163, 184, 0.065) 1px, transparent 1px)"
        tex_sz = ", calc(36 * var(--u)) calc(36 * var(--u))"
    light_layers = len(light_bg.split("radial-gradient")) - 1
    atmo_size = ", ".join(["100% 100%"] * light_layers) + tex_sz

    orb_extra_html = ""
    if bp.orb_style == "orbital_rings":
        orb_extra_html = '<div class="orb-ring-a" id="oringA"></div><div class="orb-ring-b" id="oringB"></div>'
    elif bp.orb_style == "prism_pulse":
        orb_extra_html = '<div class="orb-prism" id="oprism"></div>'

    eyebrow_html = f'<div class="hook-eyebrow" id="heyebrow">{_e(bp.hook_eyebrow)}</div>' if bp.hook_eyebrow else '<div class="hook-eyebrow" id="heyebrow" style="display:none"></div>'

    css = f"""
:root {{
  --u: {u:.4f}px;
  --void: #070614;
  --violet: #7C3AED;
  --periwinkle: #7991F6;
  --sky: #38BEF5;
  --cyan: #23CFEE;
  --brand-grad: linear-gradient(90deg, #23CFEE 0%, #38BEF5 50%, #7991F6 100%);
  --cta-grad: linear-gradient(90deg, #7C3AED 0%, #4F46E5 32%, #38BEF5 74%, #23CFEE 100%);
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{
  width: {w}px; height: {h}px; overflow: hidden;
  background: var(--void); color: #F8FAFC;
  font-family: 'Inter', 'Plus Jakarta Sans', 'Poppins', 'DejaVu Sans', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}}

.atmo {{
  position: absolute; inset: 0; pointer-events: none;
  background: {light_bg}{tex_bg};
  background-size: {atmo_size};
}}
.vignette {{
  position: absolute; inset: 0; pointer-events: none; z-index: 30;
  background: radial-gradient(circle at 50% 50%, transparent 56%, rgba(3, 2, 10, 0.72) 100%);
}}

.top-pill {{
  position: absolute; top: calc({74 if not is_wide else 42} * var(--u)); left: 50%;
  transform: translateX(-50%); z-index: 25;
  padding: calc(11 * var(--u)) calc(26 * var(--u));
  border-radius: 999px;
  background: rgba(15, 13, 36, 0.72);
  border: 1px solid rgba(121, 145, 246, 0.28);
  box-shadow: 0 0 calc(24 * var(--u)) rgba(124, 58, 237, 0.18);
  display: flex; align-items: center; gap: calc(10 * var(--u));
  font-size: calc(16 * var(--u)); font-weight: 600; letter-spacing: 0.11em;
  color: rgba(226, 232, 240, 0.84); text-transform: uppercase;
  white-space: nowrap; opacity: 0;
}}
.top-dot {{
  width: calc(8 * var(--u)); height: calc(8 * var(--u)); border-radius: 50%;
  background: var(--cyan); box-shadow: 0 0 calc(10 * var(--u)) var(--cyan);
}}

.sc {{
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  opacity: 0; pointer-events: none; will-change: transform, opacity, filter;
}}

.pt-word {{ font-weight: 800; letter-spacing: -0.03em; color: #FFFFFF; line-height: 1.05; }}
.pt-word .pt-tech {{
  background: var(--brand-grad);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}}
.pt-bar {{
  margin: calc(14 * var(--u)) auto 0;
  height: calc(5 * var(--u)); border-radius: 999px;
  background: var(--brand-grad);
  box-shadow: 0 0 calc(18 * var(--u)) rgba(35, 207, 238, 0.55);
}}

/* ── SCENE 1: 3x3 Obsidian Glass Category Grid + Optional Cold-Feed Hook Eyebrow ── */
.hook-eyebrow {{
  font-size: calc(36 * var(--u)); font-weight: 700; letter-spacing: -0.025em;
  color: #E2E8F0; margin-bottom: calc(38 * var(--u));
  text-shadow: 0 0 calc(28 * var(--u)) rgba(124, 58, 237, 0.35);
}}
.grid-cam {{
  display: grid;
  grid-template-columns: repeat(3, calc({310 if not is_wide else 340} * var(--u)));
  gap: calc(22 * var(--u));
  transform-origin: center center;
}}
.g-tile {{
  height: calc(170 * var(--u));
  border-radius: calc(20 * var(--u));
  background: rgba(14, 13, 32, 0.78);
  border: 1px solid rgba(121, 145, 246, 0.14);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: calc(14 * var(--u)); color: rgba(148, 163, 184, 0.50);
}}
.g-tile.hero-tile {{
  background: linear-gradient(145deg, rgba(42, 26, 94, 0.88), rgba(10, 26, 48, 0.94));
  border: 1.5px solid rgba(56, 190, 245, 0.85);
  color: #FFFFFF;
  box-shadow:
    0 0 calc(46 * var(--u)) rgba(56, 190, 245, 0.28),
    0 0 calc(24 * var(--u)) rgba(124, 58, 237, 0.24),
    inset 0 1px 0 rgba(186, 230, 253, 0.38);
}}
.g-ico {{ width: calc(34 * var(--u)); height: calc(34 * var(--u)); }}
.g-ico svg {{ width: 100%; height: 100%; }}
.g-lbl {{ font-size: calc(23 * var(--u)); font-weight: 600; letter-spacing: -0.01em; }}

/* ── SCENE 2: Live Interactive Form + Instant Result ── */
.form-card {{
  width: calc({840 if not is_wide else 900} * var(--u));
  border-radius: calc(26 * var(--u));
  background: rgba(11, 10, 28, 0.94);
  border: 1px solid rgba(121, 145, 246, 0.28);
  padding: calc(44 * var(--u));
  box-shadow: 0 calc(32 * var(--u)) calc(80 * var(--u)) rgba(0, 0, 0, 0.78), 0 0 calc(40 * var(--u)) rgba(124, 58, 237, 0.12);
}}
.f-hdr {{ font-size: calc(28 * var(--u)); font-weight: 600; color: #F1F5F9; margin-bottom: calc(30 * var(--u)); letter-spacing: -0.02em; }}
.f-lbl {{ font-size: calc(19 * var(--u)); color: #94A3B8; margin-bottom: calc(10 * var(--u)); font-weight: 500; }}
.f-inp {{
  height: calc(68 * var(--u)); border-radius: calc(14 * var(--u));
  background: rgba(6, 5, 18, 0.95); border: 1px solid rgba(121, 145, 246, 0.20);
  padding: 0 calc(22 * var(--u)); display: flex; align-items: center;
  font-size: calc(22 * var(--u)); color: #F8FAFC; margin-bottom: calc(24 * var(--u));
  font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.f-inp.active {{
  border-color: rgba(35, 207, 238, 0.82);
  box-shadow: 0 0 calc(22 * var(--u)) rgba(35, 207, 238, 0.22), 0 0 calc(10 * var(--u)) rgba(124, 58, 237, 0.18);
}}
.f-caret {{
  display: inline-block; width: calc(2.5 * var(--u)); height: calc(26 * var(--u));
  background: var(--cyan); margin-left: calc(4 * var(--u));
  box-shadow: 0 0 calc(10 * var(--u)) var(--cyan);
  opacity: 0; flex-shrink: 0;
}}
.f-foot {{ display: flex; justify-content: flex-end; margin-top: calc(10 * var(--u)); }}
.f-btn {{
  padding: calc(16 * var(--u)) calc(34 * var(--u)); border-radius: calc(14 * var(--u));
  background: var(--cta-grad);
  border: 1px solid rgba(255, 255, 255, 0.24);
  color: #FFFFFF; font-size: calc(23 * var(--u)); font-weight: 700;
  box-shadow: 0 0 calc(30 * var(--u)) rgba(56, 190, 245, 0.34), 0 0 calc(18 * var(--u)) rgba(124, 58, 237, 0.28);
}}
.res-pop {{
  margin-top: calc(26 * var(--u)); padding: calc(26 * var(--u)) calc(30 * var(--u));
  border-radius: calc(20 * var(--u));
  background: linear-gradient(135deg, rgba(31, 23, 81, 0.88), rgba(8, 28, 48, 0.94));
  border: 1px solid rgba(56, 190, 245, 0.55);
  display: flex; align-items: center; gap: calc(20 * var(--u));
  opacity: 0;
}}
.res-badge {{ font-size: calc(17 * var(--u)); font-weight: 700; letter-spacing: 0.08em; color: var(--cyan); text-transform: uppercase; }}
.res-txt {{ font-size: calc(22 * var(--u)); color: #E2E8F0; margin-top: calc(4 * var(--u)); }}

/* ── SCENE 3: Liquid-Glass / Orbital-Rings / Prism-Pulse Brand Orb ── */
.orb-halo {{
  position: absolute; width: calc(560 * var(--u)); height: calc(560 * var(--u));
  border-radius: 50%; pointer-events: none;
  background: radial-gradient(circle, rgba(124, 58, 237, 0.28) 0%, rgba(35, 207, 238, 0.14) 44%, transparent 72%);
}}
.orb-stage {{ position: relative; display: flex; align-items: center; justify-content: center; }}
.orb-ring-a, .orb-ring-b {{
  position: absolute; border-radius: 50%; pointer-events: none;
}}
.orb-ring-a {{
  width: calc(380 * var(--u)); height: calc(380 * var(--u));
  border: 2px solid transparent;
  border-top-color: rgba(35, 207, 238, 0.80); border-right-color: rgba(124, 58, 237, 0.55);
}}
.orb-ring-b {{
  width: calc(440 * var(--u)); height: calc(440 * var(--u));
  border: 1.5px solid transparent;
  border-bottom-color: rgba(121, 145, 246, 0.72); border-left-color: rgba(35, 207, 238, 0.40);
}}
.orb-prism {{
  position: absolute; width: calc(340 * var(--u)); height: calc(340 * var(--u));
  border-radius: calc(48 * var(--u)); pointer-events: none;
  border: 1.5px solid rgba(56, 190, 245, 0.45);
  box-shadow: 0 0 calc(45 * var(--u)) rgba(124, 58, 237, 0.25);
}}
.orb-shell {{
  position: relative;
  width: calc(300 * var(--u)); height: calc(300 * var(--u));
  border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #261B66 0%, #0D0B24 62%, #05040E 100%);
  box-shadow:
    0 0 calc(95 * var(--u)) rgba(56, 190, 245, 0.34),
    0 0 calc(65 * var(--u)) rgba(124, 58, 237, 0.30),
    inset 0 0 calc(38 * var(--u)) rgba(5, 4, 16, 0.88);
  overflow: hidden;
}}
.orb-conic {{
  position: absolute; inset: -24%;
  filter: blur(calc(20 * var(--u)));
  opacity: 0.92;
  background: conic-gradient(
    from 0deg, #080718 0deg, #7C3AED 55deg, #7991F6 105deg,
    #080718 165deg, #23CFEE 235deg, #38BEF5 280deg, #080718 345deg, #080718 360deg
  );
}}
.orb-glass {{
  position: absolute; inset: 0; border-radius: 50%;
  background:
    radial-gradient(circle at 32% 24%, rgba(255, 255, 255, 0.28) 0%, rgba(255, 255, 255, 0.04) 28%, transparent 52%),
    radial-gradient(circle at 50% 54%, rgba(8, 7, 24, 0.35) 0%, rgba(8, 7, 24, 0.72) 82%);
  border: 2px solid rgba(165, 216, 255, 0.52);
  box-shadow: inset calc(-16 * var(--u)) calc(-16 * var(--u)) calc(34 * var(--u)) rgba(35, 207, 238, 0.22);
}}
.mini-orb {{
  width: calc(48 * var(--u)); height: calc(48 * var(--u)); border-radius: 50%; flex-shrink: 0;
  background: radial-gradient(circle at 30% 28%, #67E8F9 0%, #38BEF5 35%, #7C3AED 75%, #120E36 100%);
  border: 1.5px solid rgba(186, 230, 253, 0.55);
  box-shadow: 0 0 calc(20 * var(--u)) rgba(56, 190, 245, 0.45);
}}
.s3-lockup {{ position: relative; margin-top: calc(44 * var(--u)); text-align: center; opacity: 0; }}
.s3-lockup .pt-word {{ font-size: calc(68 * var(--u)); }}
.s3-lockup .pt-bar {{ width: calc(150 * var(--u)); }}

/* ── SCENE 4: Volumetric Brand Light-Beam Ribbon ── */
.beam-bar {{
  position: relative; width: 100%; height: calc(210 * var(--u)); overflow: hidden;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(180deg, rgba(7,6,20,0) 0%, rgba(124,58,237,0.34) 26%, rgba(56,190,245,0.82) 50%, rgba(35,207,238,0.34) 74%, rgba(7,6,20,0) 100%);
  box-shadow: 0 0 calc(95 * var(--u)) rgba(56, 190, 245, 0.36);
}}
.beam-flare {{
  position: absolute; top: 0; bottom: 0; width: calc(380 * var(--u)); pointer-events: none;
  background: radial-gradient(ellipse at center, rgba(224, 242, 254, 0.62) 0%, rgba(121, 145, 246, 0.22) 45%, transparent 72%);
}}
.beam-line-top, .beam-line-bot {{
  position: absolute; left: 0; right: 0; height: 1px;
  background: linear-gradient(90deg, transparent, rgba(121,145,246,0.75), rgba(35,207,238,0.90), transparent);
}}
.beam-line-top {{ top: calc(42 * var(--u)); }}
.beam-line-bot {{ bottom: calc(42 * var(--u)); }}
.beam-txt {{
  position: relative; z-index: 2;
  font-size: calc(74 * var(--u)); font-weight: 800; letter-spacing: 0.06em;
  color: #FFFFFF; text-shadow: 0 0 calc(28 * var(--u)) rgba(255,255,255,0.60);
}}

/* ── SCENE 5: Concentric Contour Ripples + 2-Word Claims ── */
.contours {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }}
.c-ring {{
  position: absolute; border-radius: calc(90 * var(--u));
  border: 1.5px solid rgba(121, 145, 246, 0.26);
  background: radial-gradient(circle, rgba(124, 58, 237, 0.07), rgba(35, 207, 238, 0.03) 55%, transparent 75%);
  box-shadow: 0 0 calc(28 * var(--u)) rgba(56, 190, 245, 0.08);
}}
.c-ring.alt {{ border-color: rgba(35, 207, 238, 0.28); }}
.claim-txt {{
  position: relative; z-index: 5;
  font-size: calc(82 * var(--u)); font-weight: 800; letter-spacing: -0.03em; color: #FFFFFF;
  text-shadow: 0 0 calc(40 * var(--u)) rgba(56, 190, 245, 0.22);
}}
.claim-accent {{
  background: var(--brand-grad);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}}

/* ── SCENE 6: Corner-Node Framed Live UI + Depth-of-Field Spotlight ── */
.node-frame {{
  position: relative;
  width: calc({860 if not is_wide else 1040} * var(--u));
  padding: calc(40 * var(--u));
  background: rgba(11, 10, 28, 0.92);
  border: 1px solid rgba(121, 145, 246, 0.34);
  border-radius: calc(14 * var(--u));
}}
.c-dot {{
  position: absolute; width: calc(10 * var(--u)); height: calc(10 * var(--u));
  border-radius: 50%; background: var(--cyan);
  box-shadow: 0 0 calc(16 * var(--u)) var(--cyan);
}}
.cd-tl {{ top: calc(-5 * var(--u)); left: calc(-5 * var(--u)); }}
.cd-tr {{ top: calc(-5 * var(--u)); right: calc(-5 * var(--u)); background: var(--periwinkle); box-shadow: 0 0 calc(16 * var(--u)) var(--periwinkle); }}
.cd-bl {{ bottom: calc(-5 * var(--u)); left: calc(-5 * var(--u)); background: var(--periwinkle); box-shadow: 0 0 calc(16 * var(--u)) var(--periwinkle); }}
.cd-br {{ bottom: calc(-5 * var(--u)); right: calc(-5 * var(--u)); }}
.nf-title {{ font-size: calc(22 * var(--u)); font-weight: 600; color: #94A3B8; margin-bottom: calc(24 * var(--u)); letter-spacing: 0.02em; }}
.d-row {{
  display: grid; grid-template-columns: 2fr 1fr 1fr; align-items: center; gap: calc(16 * var(--u));
  padding: calc(20 * var(--u)) calc(22 * var(--u)); margin-bottom: calc(12 * var(--u));
  border-radius: calc(12 * var(--u));
  background: rgba(24, 21, 56, 0.52); border: 1px solid rgba(121, 145, 246, 0.14);
  font-size: calc(23 * var(--u));
}}
.d-c1 {{ color: #F1F5F9; font-weight: 600; }}
.d-c2 {{ color: #94A3B8; text-align: center; }}
.d-c3 {{ color: var(--cyan); font-weight: 700; text-align: right; }}
.spot-card {{
  position: absolute; z-index: 12;
  width: calc({760 if not is_wide else 820} * var(--u));
  padding: calc(34 * var(--u)) calc(38 * var(--u));
  border-radius: calc(24 * var(--u));
  background: linear-gradient(135deg, rgba(31, 23, 81, 0.96), rgba(9, 24, 44, 0.98));
  border: 1.5px solid rgba(56, 190, 245, 0.65);
  box-shadow: 0 calc(30 * var(--u)) calc(90 * var(--u)) rgba(0, 0, 0, 0.85), 0 0 calc(45 * var(--u)) rgba(124, 58, 237, 0.24);
  display: flex; align-items: center; gap: calc(24 * var(--u));
  opacity: 0;
}}
.spot-t {{ font-size: calc(32 * var(--u)); font-weight: 700; color: #FFFFFF; letter-spacing: -0.02em; }}
.spot-s {{ font-size: calc(22 * var(--u)); color: #CBD5E1; margin-top: calc(6 * var(--u)); }}

/* ── SCENE 7: Dual-Node Energy Bridge + 3-Tone Syntax 3D Code Horizon ── */
.bridge-row {{ display: flex; align-items: center; justify-content: center; gap: calc(28 * var(--u)); position: relative; }}
.b-pill {{
  min-width: calc(290 * var(--u)); padding: calc(28 * var(--u)) calc(36 * var(--u));
  border-radius: calc(20 * var(--u)); text-align: center;
  background: rgba(15, 13, 38, 0.94); border: 1.5px solid rgba(121, 145, 246, 0.55);
  font-size: calc(34 * var(--u)); font-weight: 700; color: #FFFFFF;
  box-shadow: 0 0 calc(34 * var(--u)) rgba(124, 58, 237, 0.20);
}}
.b-pill.right-pill {{ border-color: rgba(35, 207, 238, 0.65); box-shadow: 0 0 calc(34 * var(--u)) rgba(35, 207, 238, 0.22); }}
.b-spark {{
  position: absolute; width: calc(170 * var(--u)); height: calc(170 * var(--u));
  border-radius: 50%; background: radial-gradient(circle, rgba(35,207,238,0.80), rgba(124,58,237,0.30) 45%, rgba(7,6,20,0) 72%);
  opacity: 0; pointer-events: none;
}}
.code-horizon {{
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  perspective: calc(900 * var(--u)); opacity: 0;
}}
.ch-plane {{
  width: calc({960 if not is_wide else 1320} * var(--u));
  padding: calc(40 * var(--u)) calc(44 * var(--u));
  border-top: 2px solid rgba(35, 207, 238, 0.80);
  border-bottom: 1px solid rgba(124, 58, 237, 0.45);
  background: linear-gradient(180deg, rgba(42, 26, 94, 0.38), rgba(7, 6, 20, 0.92));
  box-shadow: 0 calc(-10 * var(--u)) calc(36 * var(--u)) rgba(35, 207, 238, 0.18);
  transform: rotateX(26deg);
  font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace;
  font-size: calc({21 if not is_wide else 23} * var(--u)); line-height: 1.95; color: #F1F5F9;
}}
.ch-line {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ck-kw {{ color: #C4B5FD; font-weight: 700; }}
.ck-str {{ color: #67E8F9; }}

/* ── SCENE 8: Official PursTech Medallion Brand Lock + Gradient URL Pill ── */
.outro-medallion {{
  width: calc(360 * var(--u)); height: calc(360 * var(--u));
  border-radius: 50%;
  background: radial-gradient(circle at 50% 38%, rgba(36, 26, 96, 0.95) 0%, rgba(12, 10, 32, 0.98) 72%);
  border: 1.5px solid rgba(121, 145, 246, 0.32);
  box-shadow:
    0 0 calc(85 * var(--u)) rgba(124, 58, 237, 0.32),
    0 0 calc(55 * var(--u)) rgba(35, 207, 238, 0.22);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.outro-medallion .pt-word {{ font-size: calc(66 * var(--u)); }}
.outro-medallion .pt-bar {{ width: calc(164 * var(--u)); }}
.outro-pos {{
  font-size: calc(28 * var(--u)); font-weight: 600; color: #CBD5E1;
  margin-top: calc(34 * var(--u)); letter-spacing: 0.04em; text-transform: uppercase; opacity: 0;
}}
.outro-url-pill {{
  margin-top: calc(28 * var(--u));
  padding: calc(18 * var(--u)) calc(44 * var(--u));
  border-radius: calc(18 * var(--u));
  background: var(--brand-grad);
  color: #060918; font-size: calc(24 * var(--u)); font-weight: 800; letter-spacing: -0.01em;
  max-width: calc(960 * var(--u)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  box-shadow: 0 0 calc(36 * var(--u)) rgba(56, 190, 245, 0.38);
  opacity: 0;
}}

.cur {{
  position: absolute; width: calc(46 * var(--u)); height: calc(46 * var(--u));
  z-index: 40; pointer-events: none; opacity: 0;
  filter: drop-shadow(0 0 calc(14 * var(--u)) rgba(35, 207, 238, 0.85));
}}
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><style>{css}</style></head>
<body>
  <div class="atmo"></div>
  <div class="top-pill" id="tpill"><span class="top-dot"></span>PURSTECH.COM · 74+ FREE BROWSER TOOLS</div>

  <section class="sc" id="s1">
    {eyebrow_html}
    <div class="grid-cam" id="gcam">{"".join(tiles_html)}</div>
  </section>

  <section class="sc" id="s2">
    <div class="form-card">
      <div class="f-hdr">{_e(bp.form_title)}</div>
      <div class="f-lbl">{_e(bp.form_field_1_label)}</div>
      <div class="f-inp active" id="inp1"><span id="inp1-txt"></span><span class="f-caret" id="car1"></span></div>
      <div class="f-lbl">{_e(bp.form_field_2_label)}</div>
      <div class="f-inp" id="inp2"><span id="inp2-txt"></span><span class="f-caret" id="car2"></span></div>
      <div class="f-foot"><div class="f-btn" id="fbtn">{_e(bp.form_cta)}</div></div>
      <div class="res-pop" id="rpop">
        <div class="mini-orb"></div>
        <div>
          <div class="res-badge">{_e(bp.instant_output_badge)}</div>
          <div class="res-txt">{_e(bp.instant_output_text)}</div>
        </div>
      </div>
    </div>
  </section>

  <section class="sc" id="s3">
    <div class="orb-halo" id="ohalo"></div>
    <div class="orb-stage">
      {orb_extra_html}
      <div class="orb-shell" id="oshell">
        <div class="orb-conic" id="oconic"></div>
        <div class="orb-glass"></div>
      </div>
    </div>
    <div class="s3-lockup" id="s3brand">
      <div class="pt-word">Purs<span class="pt-tech">Tech</span></div>
      <div class="pt-bar"></div>
    </div>
  </section>

  <section class="sc" id="s4">
    <div class="beam-bar" id="bbar">
      <div class="beam-flare" id="bflare"></div>
      <div class="beam-line-top"></div>
      <div class="beam-txt" id="btxt">{_e(bp.beam_tokens[0])}</div>
      <div class="beam-line-bot"></div>
    </div>
  </section>

  <section class="sc" id="s5">
    <div class="contours">
      <div class="c-ring" id="cr0" style="width:calc({int(360*ring_w_scale)}*var(--u));height:calc(360*var(--u));"></div>
      <div class="c-ring alt" id="cr1" style="width:calc({int(540*ring_w_scale)}*var(--u));height:calc(540*var(--u));"></div>
      <div class="c-ring" id="cr2" style="width:calc({int(720*ring_w_scale)}*var(--u));height:calc(720*var(--u));"></div>
      <div class="c-ring alt" id="cr3" style="width:calc({int(900*ring_w_scale)}*var(--u));height:calc(900*var(--u));"></div>
    </div>
    <div class="claim-txt" id="ctxt"><span id="ctxt-p"></span> <span class="claim-accent" id="ctxt-a"></span></div>
  </section>

  <section class="sc" id="s6">
    <div class="node-frame" id="nframe">
      <span class="c-dot cd-tl"></span><span class="c-dot cd-tr"></span>
      <span class="c-dot cd-bl"></span><span class="c-dot cd-br"></span>
      <div class="nf-title">{_e(bp.demo_window_title)}</div>
      {"".join(rows_html)}
    </div>
    <div class="spot-card" id="scard">
      <div class="mini-orb"></div>
      <div>
        <div class="spot-t">{_e(bp.spotlight_title)}</div>
        <div class="spot-s">{_e(bp.spotlight_sub)}</div>
      </div>
    </div>
  </section>

  <section class="sc" id="s7">
    <div class="bridge-row" id="brow">
      <div class="b-pill" id="bpl">{_e(bp.bridge_left)}</div>
      <div class="b-spark" id="bspk"></div>
      <div class="b-pill right-pill" id="bpr">{_e(bp.bridge_right)}</div>
    </div>
    <div class="code-horizon" id="chzn">
      <div class="ch-plane" id="chplane">{code_lines_html}</div>
    </div>
  </section>

  <section class="sc" id="s8">
    <div class="outro-medallion" id="obrand">
      <div class="pt-word">Purs<span class="pt-tech">Tech</span></div>
      <div class="pt-bar"></div>
    </div>
    <div class="outro-pos" id="opos">{_e(bp.outro_positioning)}</div>
    <div class="outro-url-pill" id="ourl">{_e(bp.url_display)}</div>
  </section>

  <div class="cur" id="cur">
    <svg viewBox="0 0 24 24" fill="#23CFEE" stroke="#E0F2FE" stroke-width="1.2">
      <path d="M4 2l15 9-6.5 1.8L9.5 20z"/>
    </svg>
  </div>

  <div class="vignette"></div>
  <script>window.__CINEMA_META__ = {meta_json};</script>
</body>
</html>"""


STEP_JS = r"""(tMs) => {
  const s = tMs / 1000.0;
  const M = window.__CINEMA_META__;
  const S = M.sched;
  const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
  const easeOutExpo = (x) => x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x));
  const easeInOutQuart = (x) => {
    const c = clamp(x);
    return c < 0.5 ? 8 * c * c * c * c : 1 - Math.pow(-2 * c + 2, 4) / 2;
  };
  const win = (key, fin=0.28, fout=0.24) => {
    const pair = S[key];
    if (!pair) return 0;
    const [st, en] = pair;
    if (s < st || s > en) return 0;
    const isFirst = key === M.first && st <= 0.01;
    const a = (isFirst || fin <= 0) ? 1 : easeOutExpo((s - st) / fin);
    const b = en >= 23.9 ? 1 : easeOutExpo((en - s) / fout);
    return Math.min(a, b);
  };

  const setScene = (id, op) => {
    const el = document.getElementById(id);
    if (el) el.style.opacity = op.toFixed(4);
  };

  const o1 = win('s1', 0.30, 0.32);
  const o2 = win('s2', 0.30, 0.28);
  const o3 = win('s3', 0.32, 0.28);
  const o4 = win('s4', 0.22, 0.22);
  const o5 = win('s5', 0.25, 0.25);
  const o6 = win('s6', 0.28, 0.28);
  const o7 = win('s7', 0.25, 0.25);
  const o8 = win('s8', 0.45, 0.01);

  setScene('s1', o1); setScene('s2', o2); setScene('s3', o3); setScene('s4', o4);
  setScene('s5', o5); setScene('s6', o6); setScene('s7', o7); setScene('s8', o8);

  const ls1 = S.s1 ? (s - S.s1[0]) : 0;
  const s1ZoomFade = 1 - easeInOutQuart((ls1 - 1.72) / 0.85);
  const pillOp = Math.max(o1 * s1ZoomFade, o2, o6, o8) * 0.88;
  document.getElementById('tpill').style.opacity = pillOp.toFixed(3);

  const cur = document.getElementById('cur');
  cur.style.opacity = 0;

  // ── SCENE 1: 3x3 Grid -> Cursor Click -> Z-Depth Zoom (local time ls1) ──
  if (o1 > 0.001 && S.s1) {
    const gcam = document.getElementById('gcam');
    const hero = document.getElementById('gt4');
    const eb = document.getElementById('heyebrow');
    const zoomP = easeInOutQuart((ls1 - 1.72) / 1.43);
    const sc = 0.94 + easeOutExpo(ls1 / 1.15) * 0.06 + zoomP * 1.45;
    gcam.style.transform = `scale(${sc.toFixed(4)})`;
    eb.style.opacity = (1 - easeInOutQuart((ls1 - 1.55) / 0.55)).toFixed(3);

    const tilePress = (ls1 > 1.53 && ls1 < 1.71) ? 0.96 : 1.0;
    hero.style.transform = `scale(${tilePress})`;

    if (ls1 < 2.05) {
      const tx = window.innerWidth * 0.525, ty = window.innerHeight * 0.54;
      const sx = window.innerWidth * 0.80, sy = window.innerHeight * 0.78;
      const mp = easeOutExpo((ls1 - 0.30) / 1.15);
      cur.style.opacity = clamp((ls1 - 0.22) / 0.20) * (1 - clamp((ls1 - 1.74) / 0.22));
      cur.style.left = (sx + (tx - sx) * mp) + 'px';
      cur.style.top = (sy + (ty - sy) * mp) + 'px';
      cur.style.transform = `scale(${(ls1 > 1.53 && ls1 < 1.71) ? 0.80 : 1.0})`;
    }
  }

  // ── SCENE 2: Live Form Typing -> Click -> Result Bloom (local time ls2) ──
  if (o2 > 0.001 && S.s2) {
    const ls2 = s - S.s2[0];
    const p1 = clamp((ls2 - 0.30) / 0.63);
    const p2 = clamp((ls2 - 0.97) / 0.63);
    const inp1 = document.getElementById('inp1');
    const inp2 = document.getElementById('inp2');
    const car1 = document.getElementById('car1');
    const car2 = document.getElementById('car2');
    document.getElementById('inp1-txt').textContent = M.f1.slice(0, Math.floor(p1 * M.f1.length));
    document.getElementById('inp2-txt').textContent = M.f2.slice(0, Math.floor(p2 * M.f2.length));

    const onF2 = ls2 >= 0.95;
    inp1.classList.toggle('active', !onF2);
    inp2.classList.toggle('active', onF2 && ls2 < 1.80);
    const blink = Math.floor(s * 5) % 2 === 0 ? 1 : 0.2;
    car1.style.opacity = (!onF2 && ls2 >= 0.25) ? blink : 0;
    car2.style.opacity = (onF2 && ls2 < 1.73) ? blink : 0;

    const btn = document.getElementById('fbtn');
    btn.style.transform = (ls2 > 1.88 && ls2 < 2.05) ? 'scale(0.95)' : 'scale(1.0)';

    const rpop = document.getElementById('rpop');
    const rp = easeOutExpo((ls2 - 2.10) / 0.42);
    rpop.style.opacity = rp;
    rpop.style.transform = `translateY(${(1 - rp) * 18}px)`;

    if (ls2 >= 1.30 && ls2 < 2.35) {
      const rc = btn.getBoundingClientRect();
      const tx = rc.left + rc.width * 0.50, ty = rc.top + rc.height * 0.50;
      const sx = window.innerWidth * 0.35, sy = window.innerHeight * 0.76;
      const mp = easeOutExpo((ls2 - 1.30) / 0.55);
      cur.style.opacity = clamp((ls2 - 1.30) / 0.15) * (1 - clamp((ls2 - 2.10) / 0.20));
      cur.style.left = (sx + (tx - sx) * mp) + 'px';
      cur.style.top = (sy + (ty - sy) * mp) + 'px';
      cur.style.transform = `scale(${(ls2 > 1.88 && ls2 < 2.05) ? 0.80 : 1.0})`;
    }
  }

  // ── SCENE 3: Brand Orb + Official PursTech Lockup (local time ls3) ──
  if (o3 > 0.001 && S.s3) {
    const ls3 = s - S.s3[0];
    const oc = document.getElementById('oconic');
    const os = document.getElementById('oshell');
    const oh = document.getElementById('ohalo');
    const bw = document.getElementById('s3brand');
    const p3 = easeOutExpo((ls3 - 0.05) / 0.75);
    oc.style.transform = `rotate(${(ls3 * 95).toFixed(2)}deg)`;
    os.style.transform = `scale(${(0.76 + p3 * 0.24).toFixed(4)})`;
    oh.style.transform = `scale(${(0.92 + Math.sin(ls3 * 2.4) * 0.08).toFixed(4)})`;
    const rA = document.getElementById('oringA');
    const rB = document.getElementById('oringB');
    const pr = document.getElementById('oprism');
    if (rA) rA.style.transform = `rotate(${(ls3 * 65).toFixed(1)}deg)`;
    if (rB) rB.style.transform = `rotate(${(-ls3 * 45).toFixed(1)}deg)`;
    if (pr) pr.style.transform = `rotate(${(45 + ls3 * 28).toFixed(1)}deg) scale(${(0.95 + Math.sin(ls3 * 3) * 0.05).toFixed(3)})`;
    const bp3 = easeOutExpo((ls3 - 0.60) / 0.55);
    bw.style.opacity = bp3;
    bw.style.transform = `translateY(${(1 - bp3) * 22}px)`;
  }

  // ── SCENE 4: Volumetric Brand Light Beam (local time ls4) ──
  if (o4 > 0.001 && S.s4) {
    const ls4 = s - S.s4[0];
    const segD = (S.s4[1] - S.s4[0]) / 3.0;
    const seg = Math.min(2, Math.floor(ls4 / segD));
    const localP = clamp((ls4 - seg * segD) / segD);
    const bt = document.getElementById('btxt');
    const bf = document.getElementById('bflare');
    bt.textContent = M.beams[Math.max(0, seg)] || M.beams[0];
    const xShift = (0.5 - easeInOutQuart(localP)) * 42;
    bt.style.transform = `translateX(${xShift.toFixed(1)}px)`;
    bt.style.opacity = Math.min(easeOutExpo(localP / 0.22), easeOutExpo((1 - localP) / 0.20));
    bf.style.left = `${(localP * 120 - 15).toFixed(1)}%`;
  }

  // ── SCENE 5: Concentric Contour Ripples + 2-Word Claims (local time ls5) ──
  if (o5 > 0.001 && S.s5) {
    const ls5 = Math.max(0, s - S.s5[0]);
    for (let i = 0; i < 4; i++) {
      const rEl = document.getElementById('cr' + i);
      const pulse = 1.0 + Math.sin(ls5 * 2.1 - i * 0.65) * 0.045;
      rEl.style.transform = `scale(${pulse.toFixed(4)})`;
    }
    const segD = (S.s5[1] - S.s5[0]) / 3.0;
    const seg = Math.min(2, Math.floor(ls5 / segD));
    const lp = clamp((ls5 - seg * segD) / segD);
    const cObj = M.claims[Math.max(0, seg)] || M.claims[0];
    const ctxt = document.getElementById('ctxt');
    document.getElementById('ctxt-p').textContent = cObj.p;
    document.getElementById('ctxt-a').textContent = cObj.a;
    const fade = Math.min(easeOutExpo(lp / 0.24), easeOutExpo((1 - lp) / 0.22));
    ctxt.style.opacity = fade;
    ctxt.style.filter = `blur(${((1 - fade) * 8).toFixed(2)}px)`;
    ctxt.style.transform = `scale(${(0.95 + fade * 0.05).toFixed(4)})`;
  }

  // ── SCENE 6: Corner-Node UI -> Depth-of-Field Blur + Spotlight (local time ls6) ──
  if (o6 > 0.001 && S.s6) {
    const ls6 = s - S.s6[0];
    const nf = document.getElementById('nframe');
    const scard = document.getElementById('scard');
    const blurP = easeInOutQuart((ls6 - 1.80) / 0.55);
    nf.style.filter = `blur(${(blurP * 7.5).toFixed(2)}px)`;
    nf.style.opacity = (1 - blurP * 0.52).toFixed(3);
    nf.style.transform = `scale(${(1.0 - blurP * 0.04).toFixed(4)})`;
    const sp = easeOutExpo((ls6 - 2.00) / 0.55);
    scard.style.opacity = sp;
    scard.style.transform = `translateY(${((1 - sp) * 26).toFixed(1)}px) scale(${(0.94 + sp * 0.06).toFixed(4)})`;
  }

  // ── SCENE 7: Dual-Node Energy Bridge -> 3D Code Horizon (local time ls7) ──
  if (o7 > 0.001 && S.s7) {
    const ls7 = s - S.s7[0];
    const brow = document.getElementById('brow');
    const bpl = document.getElementById('bpl');
    const bpr = document.getElementById('bpr');
    const bspk = document.getElementById('bspk');
    const chzn = document.getElementById('chzn');
    const chplane = document.getElementById('chplane');

    const snapP = easeOutExpo((ls7 - 0.10) / 0.65);
    const gapOff = (1 - snapP) * 90;
    bpl.style.transform = `translateX(${(-gapOff).toFixed(1)}px)`;
    bpr.style.transform = `translateX(${gapOff.toFixed(1)}px)`;
    const sparkOp = (ls7 > 0.55 && ls7 < 1.40) ? Math.sin(((ls7 - 0.55) / 0.85) * Math.PI) : 0;
    bspk.style.opacity = sparkOp.toFixed(3);

    const codeP = easeInOutQuart((ls7 - 1.35) / 0.35);
    brow.style.opacity = (1 - codeP).toFixed(3);
    chzn.style.opacity = codeP.toFixed(3);
    const scrollY = (ls7 - 1.35) * -24;
    chplane.style.transform = `rotateX(26deg) translateY(${scrollY.toFixed(1)}px)`;
  }

  // ── SCENE 8: Official PursTech Medallion Brand Lock (local time ls8) ──
  if (o8 > 0.001 && S.s8) {
    const ls8 = s - S.s8[0];
    const p8 = easeOutExpo((ls8 - 0.10) / 0.70);
    const p8sub = easeOutExpo((ls8 - 0.50) / 0.65);
    const p8url = easeOutExpo((ls8 - 0.80) / 0.55);
    document.getElementById('obrand').style.transform = `scale(${(0.90 + p8 * 0.10).toFixed(4)})`;
    document.getElementById('opos').style.opacity = p8sub;
    document.getElementById('opos').style.transform = `translateY(${((1 - p8sub) * 14).toFixed(1)}px)`;
    document.getElementById('ourl').style.opacity = p8url;
    document.getElementById('ourl').style.transform = `translateY(${((1 - p8url) * 14).toFixed(1)}px)`;
  }

  void document.body.offsetHeight;
  return true;
}"""


def _contact_sheet_frames(total_frames: int, fps: int, dur: float) -> list[int]:
    if dur >= 23.0:
        targets_sec = [1.4, 5.4, 7.2, 12.2, 17.5, 22.5]
        return [min(total_frames - 1, max(0, int(round(t * fps)))) for t in targets_sec]
    step = max(1, total_frames // 7)
    return [min(total_frames - 1, step * (i + 1)) for i in range(6)]


def render_cinema_cut(
    bp: CinemaBlueprint,
    ratio_key: str,
    out_dir: str,
    work_dir: str,
    dur_override: float | None = None,
) -> tuple[str, str | None]:
    """Renders one aspect ratio MP4 + 6-frame QA contact sheet with guaranteed temp cleanup."""
    if ratio_key not in RATIOS:
        raise ValueError(f"Unsupported ratio '{ratio_key}'. Choose from: {', '.join(RATIOS)}")
    cfg = RATIOS[ratio_key]
    w, h, fps = cfg["w"], cfg["h"], cfg["fps"]
    dur = float(dur_override if dur_override is not None else bp.dur)
    if dur < 1.0:
        raise ValueError(f"Duration must be >= 1.0s (got {dur})")

    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    html_path = os.path.join(work_dir, f"cinema_{bp.slug}_{ratio_key}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build_cinema_html(bp, w, h))

    frames_dir = os.path.join(work_dir, f"frames_{ratio_key}")
    silent_mp4 = os.path.join(work_dir, f"{bp.slug}_{ratio_key}_silent.mp4")
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    if not os.environ.get("PLAYWRIGHT_BROWSERS_PATH") and os.path.isdir("/opt/pw-browsers"):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/opt/pw-browsers"

    from playwright.sync_api import sync_playwright  # type: ignore

    total_frames = max(6, int(round(dur * fps)))
    final_mp4 = os.path.join(out_dir, f"{cfg['prefix']}_{bp.slug}.mp4")
    sheet_path: str | None = os.path.join(out_dir, f"{cfg['prefix']}_{bp.slug}_contact_sheet.png")
    schedule = ARC_SCHEDULES.get(bp.arc_id, ARC_SCHEDULES["show_first"])

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=CHROMIUM_ARGS)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.goto("file://" + os.path.abspath(html_path), wait_until="load")
            page.evaluate("() => document.fonts ? document.fonts.ready : true")
            page.wait_for_timeout(150)
            for k in range(total_frames):
                page.evaluate(STEP_JS, k * 1000.0 / fps)
                page.screenshot(path=os.path.join(frames_dir, f"f{k:04d}.png"))
            browser.close()

        vo_hash = hashlib.sha1(bp.voiceover_script.encode("utf-8")).hexdigest()[:8] if bp.voiceover_script else "0"
        vo_tag = f"{bp.voice_id}_{vo_hash}" if (bp.voiceover_script and bp.voice_id != "none") else "music"
        wav_path = os.path.join(work_dir, f"{bp.slug}_{bp.arc_id}_{bp.audio_mood}_{vo_tag}_{dur:.2f}s.wav")
        if not os.path.exists(wav_path):
            synthesize_cinema_audio(
                dur,
                wav_path,
                audio_mood=bp.audio_mood,
                scene_windows=schedule,
                voiceover_script=bp.voiceover_script,
                voice_id=bp.voice_id,
            )

        _run_ffmpeg(
            [
                "ffmpeg", "-y", "-framerate", str(fps),
                "-i", os.path.join(frames_dir, "f%04d.png"),
                "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
                "-crf", "17", "-movflags", "+faststart", silent_mp4,
            ],
            "video encode",
        )
        _run_ffmpeg(
            [
                "ffmpeg", "-y", "-i", silent_mp4, "-i", wav_path,
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-shortest", "-movflags", "+faststart", final_mp4,
            ],
            "audio mux",
        )

        try:
            frame_idxs = _contact_sheet_frames(total_frames, fps, dur)
            select_expr = "+".join(f"eq(n,{idx})" for idx in frame_idxs)
            _run_ffmpeg(
                [
                    "ffmpeg", "-y", "-i", final_mp4,
                    "-vf", f"select='{select_expr}',scale=360:-1,tile=3x2",
                    "-frames:v", "1", sheet_path,
                ],
                "contact sheet",
            )
        except Exception:
            sheet_path = None
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
        if os.path.exists(silent_mp4):
            try:
                os.remove(silent_mp4)
            except OSError:
                pass

    return final_mp4, sheet_path
