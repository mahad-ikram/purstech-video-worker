#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Deterministic 8-Scene Obsidian Motion Renderer
Renders ElevenLabs-grade dark-obsidian UI motion graphics frame-by-frame via
Playwright Chromium -> FFmpeg H.264 (CRF 17) + 48kHz Studio AAC audio.
Zero CSS keyframe drift: every transform, opacity, blur, conic rotation, and
camera zoom is driven mathematically by STEP(t_ms).
"""

from __future__ import annotations

import html
import json
import os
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


def _run_ffmpeg(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        err_tail = (res.stderr or "")[-1200:]
        raise RuntimeError(f"FFmpeg failed during {label} (rc={res.returncode}):\n{err_tail}")


def build_cinema_html(bp: CinemaBlueprint, w: int, h: int) -> str:
    """Builds the self-contained obsidian HTML5 motion canvas scaled cleanly for any ratio."""
    u = min(w, h) / 1080.0
    is_wide = w > h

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

    code_lines_html = "".join(f'<div class="ch-line">{_e(ln)}</div>' for ln in bp.code_horizon_lines[:3])
    claim_js_data = [{"p": c[0], "a": c[1]} for c in bp.contour_claims[:3]]

    meta_json = (
        json.dumps(
            {
                "f1": bp.form_field_1_value,
                "f2": bp.form_field_2_value,
                "beams": bp.beam_tokens[:3],
                "claims": claim_js_data,
            },
            ensure_ascii=False,
        )
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )

    ring_w_scale = 1.45 if is_wide else 1.0

    css = f"""
:root {{
  --u: {u:.4f}px;
  --cyan: #38BDF8;
  --cyan-bright: #67E8F9;
  --void: #020408;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{
  width: {w}px; height: {h}px; overflow: hidden;
  background: var(--void); color: #F8FAFC;
  font-family: 'Inter', 'Plus Jakarta Sans', 'Poppins', 'DejaVu Sans', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}}

/* Atmospheric obsidian top-down volumetric light cone + micro architectural dot grid */
.atmo {{
  position: absolute; inset: 0; pointer-events: none;
  background:
    radial-gradient(ellipse 68% 42% at 50% -6%, rgba(56, 189, 248, 0.25) 0%, rgba(14, 165, 233, 0.08) 42%, rgba(2, 4, 8, 0) 74%),
    radial-gradient(ellipse 52% 36% at 50% 108%, rgba(14, 116, 144, 0.14) 0%, rgba(2, 4, 8, 0) 70%),
    radial-gradient(rgba(148, 163, 184, 0.07) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, calc(36 * var(--u)) calc(36 * var(--u));
}}
.vignette {{
  position: absolute; inset: 0; pointer-events: none; z-index: 30;
  background: radial-gradient(circle at 50% 50%, transparent 56%, rgba(0, 0, 0, 0.72) 100%);
}}

/* Scene containers */
.sc {{
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  opacity: 0; pointer-events: none; will-change: transform, opacity, filter;
}}

/* ── SCENE 1: 3x3 Obsidian Glass Category Grid + Z-Zoom ── */
.grid-cam {{
  display: grid;
  grid-template-columns: repeat(3, calc({310 if not is_wide else 340} * var(--u)));
  gap: calc(22 * var(--u));
  transform-origin: center center;
}}
.g-tile {{
  height: calc(170 * var(--u));
  border-radius: calc(20 * var(--u));
  background: rgba(8, 13, 22, 0.78);
  border: 1px solid rgba(148, 163, 184, 0.12);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: calc(14 * var(--u)); color: rgba(148, 163, 184, 0.45);
}}
.g-tile.hero-tile {{
  background: linear-gradient(180deg, rgba(14, 34, 52, 0.88), rgba(6, 14, 26, 0.94));
  border: 1.5px solid rgba(56, 189, 248, 0.82);
  color: #F8FAFC;
  box-shadow:
    0 0 calc(46 * var(--u)) rgba(56, 189, 248, 0.30),
    inset 0 1px 0 rgba(186, 230, 253, 0.38);
}}
.g-ico {{ width: calc(34 * var(--u)); height: calc(34 * var(--u)); }}
.g-ico svg {{ width: 100%; height: 100%; }}
.g-lbl {{ font-size: calc(23 * var(--u)); font-weight: 600; letter-spacing: -0.01em; }}

/* ── SCENE 2: Live Interactive Form + Instant Result ── */
.form-card {{
  width: calc({840 if not is_wide else 900} * var(--u));
  border-radius: calc(26 * var(--u));
  background: rgba(6, 11, 20, 0.94);
  border: 1px solid rgba(56, 189, 248, 0.25);
  padding: calc(44 * var(--u));
  box-shadow: 0 calc(32 * var(--u)) calc(80 * var(--u)) rgba(0, 0, 0, 0.75);
}}
.f-hdr {{ font-size: calc(28 * var(--u)); font-weight: 600; color: #E2E8F0; margin-bottom: calc(30 * var(--u)); letter-spacing: -0.02em; }}
.f-lbl {{ font-size: calc(19 * var(--u)); color: #64748B; margin-bottom: calc(10 * var(--u)); font-weight: 500; }}
.f-inp {{
  height: calc(68 * var(--u)); border-radius: calc(14 * var(--u));
  background: rgba(2, 6, 14, 0.94); border: 1px solid rgba(148, 163, 184, 0.18);
  padding: 0 calc(22 * var(--u)); display: flex; align-items: center;
  font-size: calc(22 * var(--u)); color: #F1F5F9; margin-bottom: calc(24 * var(--u));
  font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.f-inp.active {{ border-color: rgba(56, 189, 248, 0.78); box-shadow: 0 0 calc(22 * var(--u)) rgba(56, 189, 248, 0.22); }}
.f-caret {{
  display: inline-block; width: calc(2.5 * var(--u)); height: calc(26 * var(--u));
  background: var(--cyan-bright); margin-left: calc(4 * var(--u));
  box-shadow: 0 0 calc(10 * var(--u)) var(--cyan-bright);
  opacity: 0; flex-shrink: 0;
}}
.f-foot {{ display: flex; justify-content: flex-end; margin-top: calc(10 * var(--u)); }}
.f-btn {{
  padding: calc(16 * var(--u)) calc(32 * var(--u)); border-radius: calc(14 * var(--u));
  background: linear-gradient(180deg, rgba(14, 116, 144, 0.88), rgba(8, 47, 73, 0.96));
  border: 1.5px solid rgba(103, 232, 249, 0.78);
  color: #FFFFFF; font-size: calc(23 * var(--u)); font-weight: 600;
  box-shadow: 0 0 calc(28 * var(--u)) rgba(56, 189, 248, 0.30);
}}
.res-pop {{
  margin-top: calc(26 * var(--u)); padding: calc(26 * var(--u)) calc(30 * var(--u));
  border-radius: calc(20 * var(--u));
  background: linear-gradient(135deg, rgba(12, 42, 64, 0.88), rgba(4, 14, 24, 0.94));
  border: 1px solid rgba(103, 232, 249, 0.58);
  display: flex; align-items: center; gap: calc(20 * var(--u));
  opacity: 0;
}}
.res-badge {{ font-size: calc(17 * var(--u)); font-weight: 700; letter-spacing: 0.08em; color: var(--cyan-bright); text-transform: uppercase; }}
.res-txt {{ font-size: calc(22 * var(--u)); color: #E2E8F0; margin-top: calc(4 * var(--u)); }}

/* ── SCENE 3: Signature Metallic Conic Orb Reveal ── */
.orb-halo {{
  position: absolute; width: calc(520 * var(--u)); height: calc(520 * var(--u));
  border-radius: 50%; pointer-events: none;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.24) 0%, rgba(14, 165, 233, 0.06) 46%, transparent 72%);
}}
.orb-shell {{
  position: relative;
  width: calc(300 * var(--u)); height: calc(300 * var(--u));
  border-radius: 50%;
  box-shadow:
    0 0 calc(95 * var(--u)) rgba(56, 189, 248, 0.36),
    inset 0 0 calc(32 * var(--u)) rgba(2, 6, 23, 0.85);
  overflow: hidden;
}}
.orb-conic {{
  position: absolute; inset: -15%;
  background: conic-gradient(
    from 0deg,
    #020617 0deg,
    #0EA5E9 48deg,
    #67E8F9 78deg,
    #030712 135deg,
    #1D4ED8 195deg,
    #38BDF8 245deg,
    #020617 315deg,
    #020617 360deg
  );
}}
.orb-rim {{
  position: absolute; inset: 0; border-radius: 50%;
  border: 2px solid rgba(186, 230, 253, 0.58);
  box-shadow:
    inset 0 0 calc(24 * var(--u)) rgba(2, 6, 23, 0.72),
    inset calc(-14 * var(--u)) calc(-14 * var(--u)) calc(28 * var(--u)) rgba(103, 232, 249, 0.16);
}}
.mini-orb {{
  width: calc(48 * var(--u)); height: calc(48 * var(--u)); border-radius: 50%; flex-shrink: 0;
  background: conic-gradient(from 40deg, #020617, #0EA5E9, #67E8F9, #020617, #38BDF8, #020617);
  border: 1px solid rgba(186, 230, 253, 0.55);
  box-shadow: 0 0 calc(20 * var(--u)) rgba(56, 189, 248, 0.45);
}}
.brand-word {{
  position: relative; margin-top: calc(46 * var(--u));
  font-size: calc(68 * var(--u)); font-weight: 700; letter-spacing: -0.03em; color: #FFFFFF;
  opacity: 0;
}}
.brand-word span {{ color: var(--cyan); }}

/* ── SCENE 4: Glowing Cyan Horizontal Light-Beam Ribbon ── */
.beam-bar {{
  position: relative; width: 100%; height: calc(170 * var(--u)); overflow: hidden;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(180deg, rgba(14,165,233,0) 0%, rgba(14,165,233,0.42) 32%, rgba(56,189,248,0.88) 50%, rgba(14,165,233,0.42) 68%, rgba(14,165,233,0) 100%);
  box-shadow: 0 0 calc(90 * var(--u)) rgba(56, 189, 248, 0.45);
}}
.beam-flare {{
  position: absolute; top: 0; bottom: 0; width: calc(360 * var(--u)); pointer-events: none;
  background: radial-gradient(ellipse at center, rgba(224, 242, 254, 0.65) 0%, rgba(103, 232, 249, 0.18) 45%, transparent 72%);
}}
.beam-line-top, .beam-line-bot {{
  position: absolute; left: 0; right: 0; height: 1px;
  background: linear-gradient(90deg, transparent, rgba(186,230,253,0.88), transparent);
}}
.beam-line-top {{ top: calc(28 * var(--u)); }}
.beam-line-bot {{ bottom: calc(28 * var(--u)); }}
.beam-txt {{
  position: relative; z-index: 2;
  font-size: calc(74 * var(--u)); font-weight: 700; letter-spacing: 0.06em;
  color: #FFFFFF; text-shadow: 0 0 calc(28 * var(--u)) rgba(255,255,255,0.65);
}}

/* ── SCENE 5: Concentric Contour Ripples + 2-Word Kinetic Claims ── */
.contours {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }}
.c-ring {{
  position: absolute; border-radius: calc(90 * var(--u));
  border: 1.5px solid rgba(56, 189, 248, 0.18);
  background: radial-gradient(circle, rgba(14, 165, 233, 0.06), transparent 72%);
}}
.claim-txt {{
  position: relative; z-index: 5;
  font-size: calc(82 * var(--u)); font-weight: 700; letter-spacing: -0.03em; color: #FFFFFF;
  text-shadow: 0 0 calc(40 * var(--u)) rgba(56, 189, 248, 0.25);
}}
.claim-accent {{ color: var(--cyan); }}

/* ── SCENE 6: Corner-Node Framed Live UI + Depth-of-Field Spotlight ── */
.node-frame {{
  position: relative;
  width: calc({860 if not is_wide else 1040} * var(--u));
  padding: calc(40 * var(--u));
  background: rgba(5, 10, 18, 0.90);
  border: 1px solid rgba(56, 189, 248, 0.30);
  border-radius: calc(14 * var(--u));
}}
.c-dot {{
  position: absolute; width: calc(10 * var(--u)); height: calc(10 * var(--u));
  border-radius: 50%; background: var(--cyan-bright);
  box-shadow: 0 0 calc(16 * var(--u)) var(--cyan-bright);
}}
.cd-tl {{ top: calc(-5 * var(--u)); left: calc(-5 * var(--u)); }}
.cd-tr {{ top: calc(-5 * var(--u)); right: calc(-5 * var(--u)); }}
.cd-bl {{ bottom: calc(-5 * var(--u)); left: calc(-5 * var(--u)); }}
.cd-br {{ bottom: calc(-5 * var(--u)); right: calc(-5 * var(--u)); }}
.nf-title {{ font-size: calc(22 * var(--u)); font-weight: 600; color: #94A3B8; margin-bottom: calc(24 * var(--u)); letter-spacing: 0.02em; }}
.d-row {{
  display: grid; grid-template-columns: 2fr 1fr 1fr; align-items: center;
  padding: calc(20 * var(--u)) calc(22 * var(--u)); margin-bottom: calc(12 * var(--u));
  border-radius: calc(12 * var(--u));
  background: rgba(15, 23, 42, 0.55); border: 1px solid rgba(148, 163, 184, 0.10);
  font-size: calc(23 * var(--u));
}}
.d-c1 {{ color: #F1F5F9; font-weight: 600; }}
.d-c2 {{ color: #64748B; text-align: center; }}
.d-c3 {{ color: var(--cyan-bright); font-weight: 700; text-align: right; }}
.spot-card {{
  position: absolute; z-index: 12;
  width: calc({740 if not is_wide else 800} * var(--u));
  padding: calc(34 * var(--u)) calc(38 * var(--u));
  border-radius: calc(24 * var(--u));
  background: linear-gradient(135deg, rgba(10, 32, 52, 0.96), rgba(4, 12, 22, 0.98));
  border: 1.5px solid rgba(103, 232, 249, 0.65);
  box-shadow: 0 calc(30 * var(--u)) calc(90 * var(--u)) rgba(0, 0, 0, 0.85), 0 0 calc(45 * var(--u)) rgba(56, 189, 248, 0.24);
  display: flex; align-items: center; gap: calc(24 * var(--u));
  opacity: 0;
}}
.spot-t {{ font-size: calc(32 * var(--u)); font-weight: 700; color: #FFFFFF; letter-spacing: -0.02em; }}
.spot-s {{ font-size: calc(22 * var(--u)); color: #94A3B8; margin-top: calc(6 * var(--u)); }}

/* ── SCENE 7: Dual-Node Energy Bridge + 3D Code Horizon ── */
.bridge-row {{ display: flex; align-items: center; justify-content: center; gap: calc(28 * var(--u)); position: relative; }}
.b-pill {{
  min-width: calc(290 * var(--u)); padding: calc(28 * var(--u)) calc(36 * var(--u));
  border-radius: calc(20 * var(--u)); text-align: center;
  background: rgba(8, 16, 28, 0.92); border: 1.5px solid rgba(56, 189, 248, 0.45);
  font-size: calc(34 * var(--u)); font-weight: 700; color: #FFFFFF;
  box-shadow: 0 0 calc(32 * var(--u)) rgba(56, 189, 248, 0.16);
}}
.b-spark {{
  position: absolute; width: calc(160 * var(--u)); height: calc(160 * var(--u));
  border-radius: 50%; background: radial-gradient(circle, rgba(103,232,249,0.75), rgba(56,189,248,0) 70%);
  opacity: 0; pointer-events: none;
}}
.code-horizon {{
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  perspective: calc(900 * var(--u)); opacity: 0;
}}
.ch-plane {{
  width: calc({940 if not is_wide else 1300} * var(--u));
  padding: calc(40 * var(--u)) calc(44 * var(--u));
  border-top: 1px solid rgba(56, 189, 248, 0.55);
  border-bottom: 1px solid rgba(56, 189, 248, 0.25);
  background: linear-gradient(180deg, rgba(14, 165, 233, 0.14), rgba(2, 6, 14, 0.85));
  transform: rotateX(28deg);
  font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace;
  font-size: calc({19 if not is_wide else 22} * var(--u)); line-height: 1.95; color: #7DD3FC;
}}
.ch-line {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

/* ── SCENE 8: Quiet Luxury Brand Lock ── */
.outro-brand {{ font-size: calc(88 * var(--u)); font-weight: 700; letter-spacing: -0.035em; color: #FFFFFF; }}
.outro-brand span {{ color: var(--cyan); }}
.outro-pos {{ font-size: calc(30 * var(--u)); font-weight: 500; color: #94A3B8; margin-top: calc(16 * var(--u)); letter-spacing: -0.01em; opacity: 0; }}
.outro-url {{ font-size: calc(24 * var(--u)); font-weight: 600; color: var(--cyan-bright); margin-top: calc(34 * var(--u)); letter-spacing: 0.04em; opacity: 0; }}

/* ── Glowing Cyan Cursor ── */
.cur {{
  position: absolute; width: calc(46 * var(--u)); height: calc(46 * var(--u));
  z-index: 40; pointer-events: none; opacity: 0;
  filter: drop-shadow(0 0 calc(14 * var(--u)) rgba(56, 189, 248, 0.85));
}}
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><style>{css}</style></head>
<body>
  <div class="atmo"></div>

  <!-- SCENE 1: 3x3 Category Grid -> Z-Zoom -->
  <section class="sc" id="s1">
    <div class="grid-cam" id="gcam">{"".join(tiles_html)}</div>
  </section>

  <!-- SCENE 2: Live Form + Instant Result -->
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

  <!-- SCENE 3: Signature Conic Orb Reveal -->
  <section class="sc" id="s3">
    <div class="orb-halo" id="ohalo"></div>
    <div class="orb-shell" id="oshell">
      <div class="orb-conic" id="oconic"></div>
      <div class="orb-rim"></div>
    </div>
    <div class="brand-word" id="s3brand">Purs<span>Tech</span></div>
  </section>

  <!-- SCENE 4: Cyan Horizontal Light Beam -->
  <section class="sc" id="s4">
    <div class="beam-bar" id="bbar">
      <div class="beam-flare" id="bflare"></div>
      <div class="beam-line-top"></div>
      <div class="beam-txt" id="btxt">{_e(bp.beam_tokens[0])}</div>
      <div class="beam-line-bot"></div>
    </div>
  </section>

  <!-- SCENE 5: Concentric Contour Ripples + 2-Word Claims -->
  <section class="sc" id="s5">
    <div class="contours">
      <div class="c-ring" id="cr0" style="width:calc({int(360*ring_w_scale)}*var(--u));height:calc(360*var(--u));"></div>
      <div class="c-ring" id="cr1" style="width:calc({int(540*ring_w_scale)}*var(--u));height:calc(540*var(--u));"></div>
      <div class="c-ring" id="cr2" style="width:calc({int(720*ring_w_scale)}*var(--u));height:calc(720*var(--u));"></div>
      <div class="c-ring" id="cr3" style="width:calc({int(900*ring_w_scale)}*var(--u));height:calc(900*var(--u));"></div>
    </div>
    <div class="claim-txt" id="ctxt"><span id="ctxt-p"></span> <span class="claim-accent" id="ctxt-a"></span></div>
  </section>

  <!-- SCENE 6: Corner-Node Framed UI + Depth-of-Field Spotlight -->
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

  <!-- SCENE 7: Dual-Node Energy Bridge + 3D Code Horizon -->
  <section class="sc" id="s7">
    <div class="bridge-row" id="brow">
      <div class="b-pill" id="bpl">{_e(bp.bridge_left)}</div>
      <div class="b-spark" id="bspk"></div>
      <div class="b-pill" id="bpr">{_e(bp.bridge_right)}</div>
    </div>
    <div class="code-horizon" id="chzn">
      <div class="ch-plane" id="chplane">{code_lines_html}</div>
    </div>
  </section>

  <!-- SCENE 8: Quiet Luxury Brand Lock -->
  <section class="sc" id="s8">
    <div class="outro-brand" id="obrand">Purs<span>Tech</span></div>
    <div class="outro-pos" id="opos">{_e(bp.outro_positioning)}</div>
    <div class="outro-url" id="ourl">{_e(bp.url_display)}</div>
  </section>

  <!-- Glowing Cyan Cursor -->
  <div class="cur" id="cur">
    <svg viewBox="0 0 24 24" fill="#38BDF8" stroke="#E0F2FE" stroke-width="1.2">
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
  const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
  const easeOutExpo = (x) => x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x));
  const easeInOutQuart = (x) => {
    const c = clamp(x);
    return c < 0.5 ? 8 * c * c * c * c : 1 - Math.pow(-2 * c + 2, 4) / 2;
  };
  const win = (st, en, fin=0.28, fout=0.24) => {
    if (s < st || s > en) return 0;
    const a = fin <= 0 ? 1 : easeOutExpo((s - st) / fin);
    const b = en >= 23.9 ? 1 : easeOutExpo((en - s) / fout);
    return Math.min(a, b);
  };

  const setScene = (id, op) => {
    const el = document.getElementById(id);
    if (el) el.style.opacity = op.toFixed(4);
  };

  // Scene windows (24.0s total) — Scene 1 starts immediately visible (fin=0) so Frame 0 is a sharp thumbnail
  const o1 = win(0.0, 3.25, 0.0, 0.35);
  const o2 = win(3.15, 6.25, 0.30, 0.28);
  const o3 = win(6.15, 8.85, 0.32, 0.28);
  const o4 = win(8.75, 11.45, 0.22, 0.22);
  const o5 = win(11.35, 14.85, 0.25, 0.25);
  const o6 = win(14.75, 18.85, 0.28, 0.28);
  const o7 = win(18.75, 21.45, 0.25, 0.25);
  const o8 = win(21.35, 24.50, 0.45, 0.01);

  setScene('s1', o1); setScene('s2', o2); setScene('s3', o3); setScene('s4', o4);
  setScene('s5', o5); setScene('s6', o6); setScene('s7', o7); setScene('s8', o8);

  const cur = document.getElementById('cur');
  cur.style.opacity = 0;

  // ── SCENE 1: 3x3 Grid -> Cursor Click @ 1.55s -> Z-Depth Zoom ──
  if (o1 > 0.001) {
    const gcam = document.getElementById('gcam');
    const hero = document.getElementById('gt4');
    const zoomP = easeInOutQuart((s - 1.72) / 1.43);
    const sc = 0.94 + easeOutExpo(s / 1.15) * 0.06 + zoomP * 1.45;
    gcam.style.transform = `scale(${sc.toFixed(4)})`;

    const tilePress = (s > 1.53 && s < 1.71) ? 0.96 : 1.0;
    hero.style.transform = `scale(${tilePress})`;

    if (s < 2.05) {
      // Lock cursor target to screen center (gt4's exact geometric center) so scale transforms never cause jitter
      const tx = window.innerWidth * 0.525, ty = window.innerHeight * 0.52;
      const sx = window.innerWidth * 0.80, sy = window.innerHeight * 0.78;
      const mp = easeOutExpo((s - 0.30) / 1.15);
      cur.style.opacity = clamp((s - 0.22) / 0.20) * (1 - clamp((s - 1.74) / 0.22));
      cur.style.left = (sx + (tx - sx) * mp) + 'px';
      cur.style.top = (sy + (ty - sy) * mp) + 'px';
      const press = (s > 1.53 && s < 1.71) ? 0.80 : 1.0;
      cur.style.transform = `scale(${press})`;
    }
  }

  // ── SCENE 2: Live Form Typing (3.45->4.08s, 4.12->4.75s) -> Click @ 5.05s -> Bloom @ 5.25s ──
  if (o2 > 0.001) {
    const p1 = clamp((s - 3.45) / 0.63);
    const p2 = clamp((s - 4.12) / 0.63);
    const inp1 = document.getElementById('inp1');
    const inp2 = document.getElementById('inp2');
    const car1 = document.getElementById('car1');
    const car2 = document.getElementById('car2');
    document.getElementById('inp1-txt').textContent = M.f1.slice(0, Math.floor(p1 * M.f1.length));
    document.getElementById('inp2-txt').textContent = M.f2.slice(0, Math.floor(p2 * M.f2.length));

    const onF2 = s >= 4.10;
    inp1.classList.toggle('active', !onF2);
    inp2.classList.toggle('active', onF2 && s < 4.95);
    const blink = Math.floor(s * 5) % 2 === 0 ? 1 : 0.2;
    car1.style.opacity = (!onF2 && s >= 3.40) ? blink : 0;
    car2.style.opacity = (onF2 && s < 4.88) ? blink : 0;

    const btn = document.getElementById('fbtn');
    btn.style.transform = (s > 5.03 && s < 5.20) ? 'scale(0.95)' : 'scale(1.0)';

    const rpop = document.getElementById('rpop');
    const rp = easeOutExpo((s - 5.25) / 0.42);
    rpop.style.opacity = rp;
    rpop.style.transform = `translateY(${(1 - rp) * 18}px)`;

    if (s >= 4.45 && s < 5.50) {
      const rc = btn.getBoundingClientRect();
      const tx = rc.left + rc.width * 0.52, ty = rc.top + rc.height * 0.55;
      const sx = window.innerWidth * 0.35, sy = window.innerHeight * 0.76;
      const mp = easeOutExpo((s - 4.45) / 0.55);
      cur.style.opacity = clamp((s - 4.45) / 0.15) * (1 - clamp((s - 5.25) / 0.20));
      cur.style.left = (sx + (tx - sx) * mp) + 'px';
      cur.style.top = (sy + (ty - sy) * mp) + 'px';
      cur.style.transform = `scale(${(s > 5.03 && s < 5.20) ? 0.80 : 1.0})`;
    }
  }

  // ── SCENE 3: Spinning Conic Metallic Orb ──
  if (o3 > 0.001) {
    const oc = document.getElementById('oconic');
    const os = document.getElementById('oshell');
    const oh = document.getElementById('ohalo');
    const bw = document.getElementById('s3brand');
    const p3 = easeOutExpo((s - 6.20) / 0.75);
    oc.style.transform = `rotate(${((s - 6.15) * 95).toFixed(2)}deg)`;
    os.style.transform = `scale(${(0.76 + p3 * 0.24).toFixed(4)})`;
    oh.style.transform = `scale(${(0.90 + Math.sin((s - 6.15) * 2.4) * 0.08).toFixed(4)})`;
    const bp3 = easeOutExpo((s - 6.75) / 0.55);
    bw.style.opacity = bp3;
    bw.style.transform = `translateY(${(1 - bp3) * 22}px)`;
  }

  // ── SCENE 4: Horizontal Glowing Cyan Light Beam (8.75s, 9.65s, 10.55s) ──
  if (o4 > 0.001) {
    const seg = Math.min(2, Math.floor((s - 8.75) / 0.90));
    const localP = clamp(((s - 8.75) - seg * 0.90) / 0.90);
    const bt = document.getElementById('btxt');
    const bf = document.getElementById('bflare');
    bt.textContent = M.beams[Math.max(0, seg)] || M.beams[0];
    const xShift = (0.5 - easeInOutQuart(localP)) * 42;
    bt.style.transform = `translateX(${xShift.toFixed(1)}px)`;
    bt.style.opacity = Math.min(easeOutExpo(localP / 0.22), easeOutExpo((1 - localP) / 0.20));
    bf.style.left = `${(localP * 120 - 15).toFixed(1)}%`;
  }

  // ── SCENE 5: Concentric Contour Ripples + 2-Word Claims (11.40s, 12.55s, 13.70s) ──
  if (o5 > 0.001) {
    const dt5 = Math.max(0, s - 11.40);
    for (let i = 0; i < 4; i++) {
      const rEl = document.getElementById('cr' + i);
      const pulse = 1.0 + Math.sin(dt5 * 2.1 - i * 0.65) * 0.045;
      rEl.style.transform = `scale(${pulse.toFixed(4)})`;
    }
    const seg = Math.min(2, Math.floor(dt5 / 1.15));
    const lp = clamp((dt5 - seg * 1.15) / 1.15);
    const cObj = M.claims[Math.max(0, seg)] || M.claims[0];
    const ctxt = document.getElementById('ctxt');
    document.getElementById('ctxt-p').textContent = cObj.p;
    document.getElementById('ctxt-a').textContent = cObj.a;
    const fade = Math.min(easeOutExpo(lp / 0.24), easeOutExpo((1 - lp) / 0.22));
    ctxt.style.opacity = fade;
    ctxt.style.filter = `blur(${((1 - fade) * 8).toFixed(2)}px)`;
    ctxt.style.transform = `scale(${(0.95 + fade * 0.05).toFixed(4)})`;
  }

  // ── SCENE 6: Corner-Node UI -> Depth-of-Field Blur + Spotlight Card @ 16.75s ──
  if (o6 > 0.001) {
    const nf = document.getElementById('nframe');
    const scard = document.getElementById('scard');
    const blurP = easeInOutQuart((s - 16.55) / 0.55);
    nf.style.filter = `blur(${(blurP * 7.5).toFixed(2)}px)`;
    nf.style.opacity = (1 - blurP * 0.52).toFixed(3);
    nf.style.transform = `scale(${(1.0 - blurP * 0.04).toFixed(4)})`;
    const sp = easeOutExpo((s - 16.75) / 0.55);
    scard.style.opacity = sp;
    scard.style.transform = `translateY(${((1 - sp) * 26).toFixed(1)}px) scale(${(0.94 + sp * 0.06).toFixed(4)})`;
  }

  // ── SCENE 7: Dual-Node Energy Bridge -> 3D Code Horizon @ 20.10s ──
  if (o7 > 0.001) {
    const brow = document.getElementById('brow');
    const bpl = document.getElementById('bpl');
    const bpr = document.getElementById('bpr');
    const bspk = document.getElementById('bspk');
    const chzn = document.getElementById('chzn');
    const chplane = document.getElementById('chplane');

    const snapP = easeOutExpo((s - 18.85) / 0.65);
    const gapOff = (1 - snapP) * 90;
    bpl.style.transform = `translateX(${(-gapOff).toFixed(1)}px)`;
    bpr.style.transform = `translateX(${gapOff.toFixed(1)}px)`;
    const sparkOp = (s > 19.30 && s < 20.15) ? Math.sin(((s - 19.30) / 0.85) * Math.PI) : 0;
    bspk.style.opacity = sparkOp.toFixed(3);

    const codeP = easeInOutQuart((s - 20.10) / 0.35);
    brow.style.opacity = (1 - codeP).toFixed(3);
    chzn.style.opacity = codeP.toFixed(3);
    const scrollY = (s - 20.10) * -24;
    chplane.style.transform = `rotateX(28deg) translateY(${scrollY.toFixed(1)}px)`;
  }

  // ── SCENE 8: Quiet Luxury Brand Lock ──
  if (o8 > 0.001) {
    const p8 = easeOutExpo((s - 21.45) / 0.70);
    const p8sub = easeOutExpo((s - 21.85) / 0.65);
    document.getElementById('obrand').style.transform = `scale(${(0.92 + p8 * 0.08).toFixed(4)})`;
    document.getElementById('opos').style.opacity = p8sub;
    document.getElementById('opos').style.transform = `translateY(${((1 - p8sub) * 14).toFixed(1)}px)`;
    document.getElementById('ourl').style.opacity = p8sub * 0.92;
  }

  void document.body.offsetHeight;
  return true;
}"""


def _contact_sheet_frames(total_frames: int, fps: int, dur: float) -> list[int]:
    """Computes 6 valid frame indices for the 3x2 visual QA contact sheet regardless of --dur."""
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

        wav_path = os.path.join(work_dir, f"{bp.slug}_{dur:.2f}s_cinema_48k.wav")
        if not os.path.exists(wav_path):
            synthesize_cinema_audio(dur, wav_path)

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
