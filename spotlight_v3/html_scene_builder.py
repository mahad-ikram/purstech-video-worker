#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.1 Hardened Agency Motion Engine) — Bespoke HTML5/SVG/CSS/JS Scene Builder
- XSS-safe JSON serialization (\u003c / \u003e / \u0026 escaping inside <script>)
- 6 visually distinct Act 1 narrative archetypes (receipt_card, chaos_cards, speedrun_timer, myth_bust, story_chat, pain_stack)
- 7 bespoke animated tool demos (bg_remover, qr_code, image_optimize, pdf_workbench, code_transform, cad_dieline, passport_photo + smart_browser_demo)
- Full Long-Form 16:9 chaptered tutorial renderer + Short 9x16/1x1/16x9 promo renderer
- Crisp 1280x720 Chromium YouTube thumbnail generator
"""

from __future__ import annotations

import html
import json
from typing import Any


def _esc(s: Any) -> str:
    return html.escape(str(s or ""), quote=True)


def _safe_json_for_script(obj: Any) -> str:
    """Escapes <, >, &, and JS line terminators so JSON inside <script> can never break out (CWE-79)."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_video_html(
    storyboard: dict[str, Any],
    style: dict[str, Any],
    act_timings: list[dict[str, Any]],
    width: int,
    height: int,
) -> str:
    """Generates a self-contained HTML5 animation document driven deterministically by window.setTime(t)."""
    is_tall = height > width
    is_wide = width > height
    is_long = storyboard.get("video_format") == "long" and bool(storyboard.get("render_chapters") or storyboard.get("chapters"))

    base = min(width, height)
    pad_x = int(width * (0.075 if is_tall else (0.075 if is_wide else 0.075)))
    pad_y = int(height * (0.055 if is_tall else (0.060 if is_wide else 0.055)))

    backdrop = style.get("backdrop", "grid")
    if backdrop == "dots":
        bg_pattern = "radial-gradient(rgba(255,255,255,0.065) 1.5px, transparent 1.5px)"
        bg_size = "36px 36px"
    elif backdrop == "blueprint":
        bg_pattern = (
            "linear-gradient(rgba(0,212,255,0.045) 1px, transparent 1px), "
            "linear-gradient(90deg, rgba(0,212,255,0.045) 1px, transparent 1px)"
        )
        bg_size = "48px 48px"
    else:
        bg_pattern = (
            "linear-gradient(rgba(255,255,255,0.032) 1px, transparent 1px), "
            "linear-gradient(90deg, rgba(255,255,255,0.032) 1px, transparent 1px)"
        )
        bg_size = "64px 64px"

    payload_json = _safe_json_for_script(
        {
            "storyboard": storyboard,
            "style": style,
            "timings": act_timings,
            "width": width,
            "height": height,
            "isTall": is_tall,
            "isWide": is_wide,
            "isLong": is_long,
        }
    )

    badge_text = _esc(storyboard.get("badge") or "FREE BROWSER TOOL")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: {style['bg']};
    color: #F8FAFC;
    font-family: {style['font_body']};
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}

  #stage {{
    position: relative;
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background-color: {style['bg']};
    background-image:
      radial-gradient(circle at 18% 15%, {style['glow_a']} 0%, transparent 48%),
      radial-gradient(circle at 84% 82%, {style['glow_b']} 0%, transparent 50%),
      {bg_pattern};
    background-size: 100% 100%, 100% 100%, {bg_size};
  }}

  .topbar {{
    position: absolute;
    top: {pad_y}px;
    left: {pad_x}px;
    right: {pad_x}px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 30;
  }}
  .brand {{ display: flex; align-items: center; gap: {int(base * 0.015)}px; }}
  .pt-badge {{
    width: {int(base * 0.048)}px;
    height: {int(base * 0.048)}px;
    border-radius: {int(base * 0.013)}px;
    background: linear-gradient(135deg, #17162E 0%, #0E0E1C 100%);
    border: 2px solid rgba(108, 58, 255, 0.72);
    box-shadow: 0 0 22px rgba(108, 58, 255, 0.35);
    display: flex; align-items: center; justify-content: center;
    font-family: {style['font_display']};
    font-weight: 800; font-size: {int(base * 0.022)}px; letter-spacing: -0.03em;
  }}
  .pt-badge .p {{ color: #00D4FF; }}
  .pt-badge .t {{ color: #A78BFA; }}
  .wordmark {{
    font-family: {style['font_display']};
    font-weight: 800; font-size: {int(base * 0.032)}px; letter-spacing: -0.025em;
  }}
  .wordmark .w1 {{ color: #F8FAFC; }}
  .wordmark .w2 {{ color: #7C5CFF; }}

  .top-pill {{
    padding: {int(base * 0.009)}px {int(base * 0.022)}px;
    border-radius: 999px;
    background: rgba(0, 212, 255, 0.08);
    border: 1.5px solid rgba(0, 212, 255, 0.55);
    color: #00D4FF;
    font-family: 'JetBrains Mono', 'Liberation Mono', 'DejaVu Sans Mono', monospace;
    font-size: {int(base * 0.0155)}px; font-weight: 700; letter-spacing: 0.07em;
    text-transform: uppercase;
  }}

  .act-layer {{
    position: absolute; inset: 0;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: {int(pad_y * 2.30)}px {pad_x}px {int(pad_y * 1.65)}px {pad_x}px;
    opacity: 0; pointer-events: none;
  }}

  .h-title {{
    font-family: {style['font_display']};
    font-weight: 800;
    font-size: {int(base * (0.056 if is_tall else 0.051))}px;
    line-height: 1.12; letter-spacing: -0.03em; text-align: center;
    color: #F8FAFC; max-width: 92%;
  }}
  .h-sub {{
    margin-top: {int(base * 0.014)}px;
    font-size: {int(base * 0.0235)}px; color: #94A3B8;
    text-align: center; font-weight: 500; max-width: 86%;
  }}

  /* ACT 1: Receipt / Speedrun / Chaos / Myth / Chat variants */
  .pain-card {{
    margin-top: {int(base * 0.040)}px;
    width: {'94%' if is_tall else ('76%' if is_wide else '88%')};
    max-width: 980px;
    background: {style['card']};
    border: 2px solid rgba(255, 58, 108, 0.58);
    border-radius: {int(base * 0.026)}px;
    padding: {int(base * 0.036)}px {int(base * 0.040)}px;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.55), 0 0 42px rgba(255, 58, 108, 0.14);
  }}
  .pain-card-head {{
    display: flex; align-items: center; justify-content: space-between;
    padding-bottom: {int(base * 0.020)}px; margin-bottom: {int(base * 0.020)}px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
    font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.0175)}px; letter-spacing: 0.11em; color: #94A3B8;
    text-transform: uppercase;
  }}
  .timer-pill {{
    padding: 6px 14px; border-radius: 999px;
    background: rgba(255, 58, 108, 0.18); border: 1px solid rgba(255, 58, 108, 0.7);
    color: #FF5C87; font-weight: 800;
  }}
  .pain-row {{
    display: flex; align-items: center; justify-content: space-between;
    padding: {int(base * 0.018)}px 0; font-size: {int(base * 0.0255)}px; font-weight: 600;
    opacity: 0; transform: translateY(18px);
  }}
  .pain-row .lbl {{ color: #E2E8F0; }}
  .pain-row .val {{ font-family: 'JetBrains Mono', 'Liberation Mono', monospace; font-weight: 700; font-size: {int(base * 0.0235)}px; }}
  .val.danger {{ color: #FF4D79; }}
  .val.amber {{ color: #F59E0B; }}
  .pain-total {{
    margin-top: {int(base * 0.018)}px; padding-top: {int(base * 0.022)}px;
    border-top: 1px solid rgba(148, 163, 184, 0.22);
    display: flex; align-items: center; justify-content: space-between;
    font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.0255)}px; font-weight: 800;
    opacity: 0; transform: translateY(14px);
  }}
  .pain-total .tlbl {{ color: #F8FAFC; }}
  .pain-total .tval {{ color: #FF4D79; }}

  /* Story Chat Bubbles Archetype */
  .chat-stack {{
    margin-top: {int(base * 0.036)}px;
    width: {'94%' if is_tall else ('74%' if is_wide else '86%')};
    max-width: 920px;
    display: flex; flex-direction: column; gap: {int(base * 0.022)}px;
  }}
  .chat-bubble {{
    padding: {int(base * 0.024)}px {int(base * 0.032)}px;
    border-radius: 22px;
    background: {style['card']};
    border: 1.5px solid rgba(148, 163, 184, 0.24);
    box-shadow: 0 18px 44px rgba(0,0,0,0.45);
    opacity: 0; transform: translateY(20px);
  }}
  .chat-bubble.me {{
    align-self: flex-end; max-width: 84%;
    background: rgba(255, 58, 108, 0.14); border-color: rgba(255, 58, 108, 0.55);
  }}
  .chat-bubble.other {{ align-self: flex-start; max-width: 84%; border-color: rgba(0, 212, 255, 0.42); }}
  .chat-meta {{ font-family: monospace; font-size: {int(base * 0.016)}px; color: #94A3B8; margin-bottom: 6px; }}
  .chat-txt {{ font-size: {int(base * 0.025)}px; font-weight: 600; color: #F8FAFC; line-height: 1.35; }}

  /* Chaos Popups Archetype */
  .chaos-grid {{
    margin-top: {int(base * 0.036)}px;
    width: {'94%' if is_tall else ('78%' if is_wide else '88%')};
    display: flex; flex-direction: column; gap: {int(base * 0.020)}px;
  }}
  .chaos-pop {{
    padding: {int(base * 0.024)}px {int(base * 0.032)}px;
    border-radius: 18px; background: rgba(26, 14, 28, 0.94);
    border: 2px solid rgba(255, 58, 108, 0.65);
    display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 18px 42px rgba(255, 58, 108, 0.16);
    opacity: 0;
  }}

  /* Myth Bust Archetype */
  .myth-box {{
    margin-top: {int(base * 0.036)}px;
    width: {'92%' if is_tall else ('74%' if is_wide else '86%')};
    padding: {int(base * 0.042)}px;
    border-radius: 24px; background: {style['card']};
    border: 2px solid rgba(255, 58, 108, 0.55);
    position: relative; text-align: center;
  }}
  .myth-slash {{
    position: absolute; left: 8%; right: 8%; top: 50%; height: 6px;
    background: #FF3A6C; box-shadow: 0 0 22px #FF3A6C;
    transform: rotate(-4deg) scaleX(0); transform-origin: left center;
  }}

  .alert-pill {{
    margin-top: {int(base * 0.030)}px;
    padding: {int(base * 0.015)}px {int(base * 0.036)}px;
    border-radius: 999px;
    background: linear-gradient(90deg, #FF3A6C 0%, #E11D48 100%);
    color: #FFFFFF; font-family: {style['font_display']};
    font-weight: 800; font-size: {int(base * 0.022)}px; letter-spacing: 0.06em;
    box-shadow: 0 12px 32px rgba(255, 58, 108, 0.42);
    opacity: 0; transform: scale(0.84);
  }}

  /* ACT 2: Kinetic Pivot */
  .pivot-wrap {{ display: flex; flex-direction: column; align-items: center; gap: {int(base * 0.024)}px; text-align: center; }}
  .pivot-l1 {{
    font-family: {style['font_display']}; font-weight: 900;
    font-size: {int(base * (0.072 if is_tall else 0.068))}px;
    letter-spacing: -0.03em; color: #FFFFFF; text-transform: uppercase;
    opacity: 0; transform: translateY(28px);
  }}
  .pivot-l2 {{
    font-family: {style['font_display']}; font-weight: 900;
    font-size: {int(base * (0.068 if is_tall else 0.064))}px;
    letter-spacing: -0.03em; text-transform: uppercase;
    background: linear-gradient(90deg, #00D4FF 0%, #10B981 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    opacity: 0; transform: translateY(34px) scale(0.94);
  }}
  .pivot-ring {{
    position: absolute; width: {int(base * 0.55)}px; height: {int(base * 0.55)}px;
    border-radius: 50%; border: 2px solid rgba(0, 212, 255, 0.35);
    opacity: 0; pointer-events: none;
  }}

  /* ACT 3: Live Interactive Tool Demo */
  .url-chip {{
    padding: {int(base * 0.010)}px {int(base * 0.026)}px; border-radius: 999px;
    background: rgba(19, 19, 31, 0.92); border: 1.5px solid rgba(108, 58, 255, 0.55);
    color: #E2E8F0; font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.0185)}px; font-weight: 600; margin-bottom: {int(base * 0.016)}px;
  }}
  .demo-stage {{
    margin-top: {int(base * 0.024)}px;
    width: {'94%' if is_tall else ('82%' if is_wide else '86%')};
    max-width: 1080px;
    height: {int(height * (0.42 if is_tall else (0.50 if is_wide else 0.45)))}px;
    background: rgba(13, 15, 28, 0.94);
    border: 2px solid rgba(0, 212, 255, 0.42);
    border-radius: {int(base * 0.026)}px;
    box-shadow: 0 28px 80px rgba(0, 0, 0, 0.6), 0 0 48px rgba(0, 212, 255, 0.14);
    position: relative; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
  }}
  .demo-pills {{ margin-top: {int(base * 0.022)}px; display: flex; flex-wrap: wrap; justify-content: center; gap: {int(base * 0.014)}px; }}
  .demo-pill {{
    padding: {int(base * 0.010)}px {int(base * 0.022)}px; border-radius: 999px;
    background: rgba(19, 19, 31, 0.9); border: 1.5px solid rgba(148, 163, 184, 0.24);
    color: #94A3B8; font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.0175)}px; font-weight: 700;
  }}
  .demo-pill.active {{
    background: linear-gradient(90deg, #6C3AFF 0%, #00D4FF 100%);
    border-color: transparent; color: #FFFFFF;
    box-shadow: 0 0 22px rgba(108, 58, 255, 0.45);
  }}
  .demo-status {{
    margin-top: {int(base * 0.018)}px;
    padding: {int(base * 0.011)}px {int(base * 0.028)}px; border-radius: 999px;
    background: rgba(0, 212, 255, 0.09); border: 1.5px solid rgba(0, 212, 255, 0.55);
    color: #00D4FF; font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.018)}px; font-weight: 700; letter-spacing: 0.06em;
  }}
  .demo-status.done {{
    background: rgba(16, 185, 129, 0.14); border-color: rgba(16, 185, 129, 0.75); color: #10B981;
  }}

  .alpha-checker {{
    background-image:
      linear-gradient(45deg, #1E2438 25%, transparent 25%),
      linear-gradient(-45deg, #1E2438 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, #1E2438 75%),
      linear-gradient(-45deg, transparent 75%, #1E2438 75%);
    background-size: 28px 28px;
    background-position: 0 0, 0 14px, 14px -14px, -14px 0px;
    background-color: #131726;
  }}

  /* ACT 4: Benefit Cards */
  .benefit-stack {{
    margin-top: {int(base * 0.040)}px;
    width: {'94%' if is_tall else ('76%' if is_wide else '88%')};
    max-width: 980px; display: flex; flex-direction: column; gap: {int(base * 0.022)}px;
  }}
  .b-card {{
    position: relative; background: {style['card']};
    border: 1.5px solid rgba(148, 163, 184, 0.22);
    border-radius: {int(base * 0.022)}px;
    padding: {int(base * 0.028)}px {int(base * 0.036)}px {int(base * 0.028)}px {int(base * 0.046)}px;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.4);
    opacity: 0; transform: translateX(-34px); overflow: hidden;
  }}
  .b-card .bar {{ position: absolute; left: {int(base * 0.018)}px; top: 22%; bottom: 22%; width: 6px; border-radius: 6px; }}
  .b-card.emerald {{ border-color: rgba(16, 185, 129, 0.55); }}
  .b-card.emerald .bar {{ background: #10B981; box-shadow: 0 0 16px #10B981; }}
  .b-card.cyan {{ border-color: rgba(0, 212, 255, 0.55); }}
  .b-card.cyan .bar {{ background: #00D4FF; box-shadow: 0 0 16px #00D4FF; }}
  .b-card.violet {{ border-color: rgba(108, 58, 255, 0.62); }}
  .b-card.violet .bar {{ background: #6C3AFF; box-shadow: 0 0 16px #6C3AFF; }}
  .b-card .bt {{ font-family: 'JetBrains Mono', 'Liberation Mono', monospace; font-weight: 800; font-size: {int(base * 0.0235)}px; letter-spacing: 0.05em; color: #F8FAFC; }}
  .b-card .bd {{ margin-top: 6px; font-size: {int(base * 0.0215)}px; color: #94A3B8; font-weight: 500; }}
  .proof-pill {{
    margin-top: {int(base * 0.036)}px;
    padding: {int(base * 0.013)}px {int(base * 0.032)}px; border-radius: 999px;
    background: rgba(16, 185, 129, 0.10); border: 1.5px solid rgba(16, 185, 129, 0.55);
    color: #00D4FF; font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.0185)}px; font-weight: 700; letter-spacing: 0.09em;
    display: inline-flex; align-items: center; gap: 10px;
  }}
  .proof-pill .dot {{ width: 10px; height: 10px; border-radius: 50%; background: #10B981; box-shadow: 0 0 12px #10B981; }}

  /* ACT 5: CTA End-Card */
  .cta-halo {{
    position: absolute; width: {int(base * 0.72)}px; height: {int(base * 0.72)}px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(108, 58, 255, 0.24) 0%, rgba(0, 212, 255, 0.08) 48%, transparent 72%);
    pointer-events: none;
  }}
  .cta-logo {{ display: flex; align-items: center; gap: {int(base * 0.020)}px; margin-bottom: {int(base * 0.036)}px; }}
  .cta-logo .pt-badge {{ width: {int(base * 0.072)}px; height: {int(base * 0.072)}px; border-radius: {int(base * 0.018)}px; font-size: {int(base * 0.034)}px; }}
  .cta-logo .wordmark {{ font-size: {int(base * 0.052)}px; }}
  .cta-headline {{
    font-family: {style['font_display']}; font-weight: 900;
    font-size: {int(base * (0.064 if is_tall else 0.060))}px;
    letter-spacing: -0.03em; text-align: center; color: #FFFFFF; max-width: 90%;
  }}
  .cta-sub {{
    margin-top: {int(base * 0.016)}px;
    font-family: 'JetBrains Mono', 'Liberation Mono', monospace;
    font-size: {int(base * 0.021)}px; color: #00D4FF; text-align: center; font-weight: 600;
  }}
  .cta-btn-wrap {{ position: relative; margin-top: {int(base * 0.052)}px; display: inline-flex; align-items: center; justify-content: center; }}
  .cta-btn {{
    position: relative; z-index: 2;
    padding: {int(base * 0.022)}px {int(base * 0.052)}px; border-radius: 999px;
    background: linear-gradient(90deg, #6C3AFF 0%, #5B5BFF 55%, #00B4D8 100%);
    color: #FFFFFF; font-family: {style['font_display']}; font-weight: 800;
    font-size: {int(base * 0.029)}px; letter-spacing: -0.01em;
    box-shadow: 0 14px 44px rgba(108, 58, 255, 0.55); white-space: nowrap;
  }}
  .cta-btn.clicked {{ background: linear-gradient(90deg, #059669 0%, #10B981 100%); box-shadow: 0 14px 44px rgba(16, 185, 129, 0.55); }}
  .cta-ripple {{ position: absolute; inset: -10px; border-radius: 999px; border: 2.5px solid #00D4FF; opacity: 0; pointer-events: none; }}
  .cta-trust {{ margin-top: {int(base * 0.058)}px; font-family: 'JetBrains Mono', 'Liberation Mono', monospace; font-size: {int(base * 0.0185)}px; color: #94A3B8; letter-spacing: 0.08em; }}

  /* Long-form Chapter Timeline Bar */
  .ch-nav {{
    display: flex; gap: 12px; margin-bottom: 24px;
  }}
  .ch-chip {{
    padding: 8px 18px; border-radius: 999px;
    background: rgba(19, 19, 31, 0.86); border: 1.5px solid rgba(148, 163, 184, 0.25);
    color: #94A3B8; font-family: monospace; font-size: 16px; font-weight: 700;
  }}
  .ch-chip.active {{
    background: linear-gradient(90deg, #6C3AFF, #00D4FF); color: #FFFFFF; border-color: transparent;
  }}

  #cursor {{
    position: absolute; z-index: 40;
    width: {int(base * 0.044)}px; height: {int(base * 0.044)}px;
    opacity: 0; pointer-events: none;
    filter: drop-shadow(0 6px 12px rgba(0,0,0,0.65));
  }}

  .prog-track {{
    position: absolute; left: {pad_x}px; right: {pad_x}px; bottom: {int(pad_y * 0.72)}px;
    height: 7px; border-radius: 999px; background: rgba(148, 163, 184, 0.16);
    overflow: hidden; z-index: 35;
  }}
  .prog-fill {{ height: 100%; width: 0%; border-radius: 999px; background: #FF3A6C; }}
</style>
</head>
<body>
<div id="stage">
  <div class="topbar" id="topbar">
    <div class="brand">
      <div class="pt-badge"><span class="p">P</span><span class="t">T</span></div>
      <div class="wordmark"><span class="w1">Purs</span><span class="w2">Tech</span></div>
    </div>
    <div class="top-pill" id="topPill">{badge_text}</div>
  </div>

  <div class="act-layer" id="act-hook"></div>
  <div class="act-layer" id="act-pivot"></div>
  <div class="act-layer" id="act-demo"></div>
  <div class="act-layer" id="act-proof"></div>
  <div class="act-layer" id="act-cta"></div>
  <div class="act-layer" id="act-chapters"></div>

  <svg id="cursor" viewBox="0 0 32 32" fill="none">
    <path d="M5 3L25 14.5L15.8 17.2L12.5 26.5L5 3Z" fill="#FFFFFF" stroke="#0A0A14" stroke-width="2.4" stroke-linejoin="round"/>
  </svg>

  <div class="prog-track"><div class="prog-fill" id="progFill"></div></div>
</div>

<script>
const CFG = {payload_json};
const ACTS = CFG.storyboard.acts || [];
const CHAPTERS = CFG.storyboard.render_chapters || CFG.storyboard.chapters || [];
const TIMINGS = CFG.timings || [];
const TOTAL_DUR = TIMINGS.length ? TIMINGS[TIMINGS.length - 1].end : 35.0;

function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, v)); }}
function easeOutCubic(x) {{ x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); }}
function easeOutBack(x) {{
  x = clamp(x, 0, 1);
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}}
function esc(s) {{
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

function buildDemoInnerHTML(demoType, slug) {{
  if (demoType === 'bg_remover') {{
    return `
      <div style="position:relative; width:86%; height:84%; border-radius:20px; overflow:hidden; border:2px solid rgba(255,255,255,0.14); box-shadow:0 20px 50px rgba(0,0,0,0.5);">
        <div class="alpha-checker" style="position:absolute; inset:0;"></div>
        <div id="bgBeforeLayer" style="position:absolute; inset:0; background:linear-gradient(135deg, #2D1F3D 0%, #3E2735 50%, #1E293B 100%); clip-path:inset(0 0 0 0);">
          <svg viewBox="0 0 600 400" width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
            <rect x="28" y="34" width="120" height="92" rx="8" fill="#473357" stroke="#644B7A" stroke-width="4"/>
            <circle cx="88" cy="80" r="24" fill="#F59E0B" opacity="0.5"/>
            <rect x="445" y="42" width="125" height="105" rx="8" fill="#3B2F4A" stroke="#5C4870" stroke-width="4"/>
            <path d="M460 130 L495 85 L525 112 L555 75 L560 130 Z" fill="#6D5487"/>
            <rect x="0" y="295" width="600" height="105" fill="#2A1E33"/>
            <rect x="35" y="215" width="95" height="80" rx="6" fill="#523A61"/>
            <circle cx="515" cy="245" r="38" fill="#F97316" opacity="0.45"/>
            <line x1="0" y1="295" x2="600" y2="295" stroke="#7C5E94" stroke-width="3"/>
          </svg>
        </div>
        <svg viewBox="0 0 600 400" width="100%" height="100%" style="position:relative; z-index:4;">
          <defs>
            <linearGradient id="hpBand" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#E2E8F0"/><stop offset="50%" stop-color="#94A3B8"/><stop offset="100%" stop-color="#475569"/>
            </linearGradient>
            <linearGradient id="hpCup" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#6C3AFF"/><stop offset="100%" stop-color="#00D4FF"/>
            </linearGradient>
          </defs>
          <path d="M 188 235 C 188 88, 412 88, 412 235" fill="none" stroke="url(#hpBand)" stroke-width="26" stroke-linecap="round"/>
          <path d="M 205 228 C 205 110, 395 110, 395 228" fill="none" stroke="#1E293B" stroke-width="10" stroke-linecap="round"/>
          <rect x="148" y="210" width="66" height="114" rx="30" fill="#131726" stroke="url(#hpCup)" stroke-width="6"/>
          <rect x="196" y="220" width="26" height="94" rx="13" fill="#334155"/>
          <circle cx="178" cy="267" r="14" fill="url(#hpCup)" opacity="0.9"/>
          <rect x="386" y="210" width="66" height="114" rx="30" fill="#131726" stroke="url(#hpCup)" stroke-width="6"/>
          <rect x="378" y="220" width="26" height="94" rx="13" fill="#334155"/>
          <circle cx="422" cy="267" r="14" fill="url(#hpCup)" opacity="0.9"/>
          <g id="edgeContour" opacity="0">
            <path d="M 188 235 C 188 88, 412 88, 412 235" fill="none" stroke="#10B981" stroke-width="3" stroke-dasharray="8 6"/>
            <rect x="144" y="206" width="74" height="122" rx="34" fill="none" stroke="#10B981" stroke-width="2.5" stroke-dasharray="8 6"/>
            <rect x="382" y="206" width="74" height="122" rx="34" fill="none" stroke="#10B981" stroke-width="2.5" stroke-dasharray="8 6"/>
          </g>
        </svg>
        <div id="scanLine" style="position:absolute; top:0; bottom:0; left:0%; width:4px; background:#00D4FF; box-shadow:0 0 24px 6px rgba(0,212,255,0.85); z-index:10;"></div>
        <div id="maskBadge" style="position:absolute; top:16px; left:18px; z-index:12; padding:8px 16px; border-radius:10px; background:rgba(10,10,20,0.88); border:1.5px solid rgba(0,212,255,0.65); font-family:monospace; font-size:16px; font-weight:700; color:#00D4FF;">AI SCANNING...</div>
        <div id="sizeBadge" style="position:absolute; bottom:16px; right:18px; z-index:12; padding:8px 16px; border-radius:10px; background:rgba(16,185,129,0.18); border:1.5px solid rgba(16,185,129,0.75); font-family:monospace; font-size:16px; font-weight:700; color:#10B981; opacity:0;">TRANSPARENT PNG · 0 KB UPLOADED</div>
      </div>
    `;
  }}

  if (demoType === 'qr_code') {{
    // Authentic-looking 11x11 QR matrix with 3 finder squares + deterministic data modules
    const cells = [];
    for (let r = 0; r < 11; r++) {{
      for (let c = 0; c < 11; c++) {{
        const inTL = r < 3 && c < 3;
        const inTR = r < 3 && c > 7;
        const inBL = r > 7 && c < 3;
        if (inTL || inTR || inBL) continue;
        if (((r * 7 + c * 13 + r * c) % 3) !== 0) {{
          cells.push(`<rect class="qr-mod" x="${{40 + c * 20}}" y="${{40 + r * 20}}" width="16" height="16" rx="3" fill="#0A0A14" opacity="0"/>`);
        }}
      }}
    }}
    return `
      <div style="display:flex; flex-direction:${{CFG.isTall ? 'column' : 'row'}}; width:88%; height:86%; gap:24px; align-items:center; justify-content:center;">
        <div style="flex:1; display:flex; flex-direction:column; gap:18px;">
          <div style="font-family:monospace; font-size:16px; color:#00D4FF; font-weight:700; letter-spacing:0.08em;">DESTINATION LINK</div>
          <div style="padding:18px 20px; border-radius:14px; background:#0B0E1B; border:2px solid rgba(108,58,255,0.65); font-family:monospace; font-size:20px; color:#F8FAFC; min-height:62px;">
            <span id="qrTypedUrl">https://</span><span style="color:#00D4FF;">|</span>
          </div>
          <div style="display:flex; gap:12px;">
            <div style="flex:1; padding:14px; border-radius:12px; background:rgba(16,185,129,0.12); border:1.5px solid rgba(16,185,129,0.55); font-family:monospace; font-size:15px; color:#10B981; font-weight:700;">∞ NEVER EXPIRES</div>
            <div style="flex:1; padding:14px; border-radius:12px; background:rgba(0,212,255,0.10); border:1.5px solid rgba(0,212,255,0.45); font-family:monospace; font-size:15px; color:#00D4FF; font-weight:700;">VECTOR SVG + PNG</div>
          </div>
          <div id="qrExportBadge" style="padding:14px 20px; border-radius:12px; background:linear-gradient(90deg, #10B981, #059669); color:#FFFFFF; font-weight:800; font-size:18px; text-align:center; opacity:0; transform:translateY(10px);">✓ INSTANT SVG READY · $0 FOREVER</div>
        </div>
        <div style="position:relative; width:290px; height:290px; background:#F8FAFC; border-radius:22px; padding:14px; box-shadow:0 20px 50px rgba(0,212,255,0.22); border:3px solid #00D4FF; overflow:hidden; flex-shrink:0;">
          <svg viewBox="0 0 300 300" width="100%" height="100%">
            <!-- 3 Real QR Finder Patterns -->
            <rect x="36" y="36" width="60" height="60" rx="8" fill="none" stroke="#0A0A14" stroke-width="10"/>
            <rect x="52" y="52" width="28" height="28" rx="4" fill="#6C3AFF"/>
            <rect x="204" y="36" width="60" height="60" rx="8" fill="none" stroke="#0A0A14" stroke-width="10"/>
            <rect x="220" y="52" width="28" height="28" rx="4" fill="#6C3AFF"/>
            <rect x="36" y="204" width="60" height="60" rx="8" fill="none" stroke="#0A0A14" stroke-width="10"/>
            <rect x="52" y="220" width="28" height="28" rx="4" fill="#6C3AFF"/>
            ${{cells.join('')}}
          </svg>
          <div id="qrScanBar" style="position:absolute; left:0; right:0; top:0%; height:4px; background:#00D4FF; box-shadow:0 0 18px 4px rgba(0,212,255,0.9);"></div>
        </div>
      </div>
    `;
  }}

  if (demoType === 'image_optimize') {{
    return `
      <div style="position:relative; width:88%; height:84%; border-radius:20px; overflow:hidden; border:2px solid rgba(0,212,255,0.55); box-shadow:0 20px 55px rgba(0,0,0,0.55);">
        <div style="position:absolute; inset:0; background:linear-gradient(135deg, #0D1B2A 0%, #102A3A 55%, #064E3B 100%);">
          <svg viewBox="0 0 800 400" width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
            <circle cx="620" cy="115" r="46" fill="#00D4FF" opacity="0.28"/>
            <path d="M0 330 L220 155 L410 275 L590 130 L800 310 L800 400 L0 400 Z" fill="#10B981" opacity="0.35"/>
            <path d="M0 360 L180 230 L390 340 L630 200 L800 350 L800 400 L0 400 Z" fill="#065F46" opacity="0.65"/>
          </svg>
          <div style="position:absolute; top:22px; right:22px; padding:10px 18px; border-radius:10px; background:rgba(6,78,59,0.92); border:1.5px solid #10B981; font-family:monospace; font-size:20px; font-weight:800; color:#10B981;">310 KB WebP · -93%</div>
        </div>
        <div id="optBefore" style="position:absolute; inset:0; background:linear-gradient(135deg, #2D1936 0%, #1E293B 100%); clip-path:inset(0 50% 0 0);">
          <svg viewBox="0 0 800 400" width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
            <circle cx="620" cy="115" r="46" fill="#FF3A6C" opacity="0.25"/>
            <path d="M0 330 L220 155 L410 275 L590 130 L800 310 L800 400 L0 400 Z" fill="#6C3AFF" opacity="0.30"/>
            <path d="M0 360 L180 230 L390 340 L630 200 L800 350 L800 400 L0 400 Z" fill="#312E81" opacity="0.55"/>
          </svg>
          <div style="position:absolute; top:22px; left:22px; padding:10px 18px; border-radius:10px; background:rgba(45,18,36,0.92); border:1.5px solid #FF4D79; font-family:monospace; font-size:20px; font-weight:800; color:#FF4D79;">4.8 MB RAW PNG</div>
        </div>
        <div id="optSlider" style="position:absolute; top:0; bottom:0; left:50%; width:4px; background:#00D4FF; box-shadow:0 0 22px 4px rgba(0,212,255,0.85);"></div>
      </div>
    `;
  }}

  if (demoType === 'pdf_workbench') {{
    return `
      <div style="width:86%; height:82%; display:flex; align-items:center; justify-content:center; gap:24px; position:relative;">
        <div id="pdfP1" style="width:${{CFG.isTall ? 130 : 150}}px; height:${{CFG.isTall ? 185 : 210}}px; border-radius:14px; background:#161A2E; border:2px solid #6C3AFF; padding:16px; font-family:monospace; color:#94A3B8; font-size:15px;">PAGE 1<br/><br/>Invoice.pdf</div>
        <div id="pdfP2" style="width:${{CFG.isTall ? 130 : 150}}px; height:${{CFG.isTall ? 185 : 210}}px; border-radius:14px; background:#161A2E; border:2px solid #00D4FF; padding:16px; font-family:monospace; color:#94A3B8; font-size:15px;">PAGE 2<br/><br/>Contract.pdf</div>
        <div id="pdfP3" style="width:${{CFG.isTall ? 130 : 150}}px; height:${{CFG.isTall ? 185 : 210}}px; border-radius:14px; background:#161A2E; border:2px solid #10B981; padding:16px; font-family:monospace; color:#94A3B8; font-size:15px;">PAGE 3<br/><br/>Receipt.pdf</div>
        <div id="pdfMerged" style="position:absolute; padding:22px 36px; border-radius:18px; background:#0B2622; z-index:10; box-shadow:0 20px 50px rgba(0,0,0,0.78); border:2px solid #10B981; font-family:monospace; font-size:22px; font-weight:800; color:#10B981; opacity:0; transform:scale(0.85);">✓ MERGED_CLEAN.PDF (3 PAGES)</div>
      </div>
    `;
  }}

  if (demoType === 'cad_dieline') {{
    return `
      <div style="width:92%; height:86%; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:18px;">
        <div style="display:flex; flex-direction:${{CFG.isTall ? 'column' : 'row'}}; align-items:center; justify-content:center; gap:36px; width:100%; perspective:900px;">
          <div style="padding:18px 22px; border-radius:16px; background:rgba(11,15,30,0.92); border:1.5px solid rgba(245,158,11,0.45); display:flex; flex-direction:column; align-items:center; gap:8px;">
            <div style="font-family:monospace; font-size:13px; color:#F59E0B; font-weight:700; letter-spacing:0.08em;">2D CAD DIELINE · CUT &amp; CREASE</div>
            <svg viewBox="0 0 260 170" style="width:${{CFG.isTall ? 230 : 280}}px; height:auto;">
              <rect x="65" y="18" width="70" height="30" fill="rgba(245,158,11,0.08)" stroke="#F59E0B" stroke-width="2"/>
              <rect x="20" y="48" width="45" height="74" fill="rgba(0,212,255,0.08)" stroke="#F59E0B" stroke-width="2"/>
              <rect x="65" y="48" width="70" height="74" fill="rgba(108,58,255,0.14)" stroke="#00D4FF" stroke-width="2" stroke-dasharray="5 4"/>
              <rect x="135" y="48" width="45" height="74" fill="rgba(0,212,255,0.08)" stroke="#00D4FF" stroke-width="2" stroke-dasharray="5 4"/>
              <rect x="180" y="48" width="60" height="74" fill="rgba(108,58,255,0.10)" stroke="#F59E0B" stroke-width="2"/>
              <rect x="65" y="122" width="70" height="30" fill="rgba(245,158,11,0.08)" stroke="#F59E0B" stroke-width="2"/>
              <line x1="65" y1="48" x2="135" y2="48" stroke="#00D4FF" stroke-width="2" stroke-dasharray="4 3"/>
              <line x1="65" y1="122" x2="135" y2="122" stroke="#00D4FF" stroke-width="2" stroke-dasharray="4 3"/>
              <text x="100" y="90" text-anchor="middle" fill="#E2E8F0" font-family="monospace" font-size="11" font-weight="700">FRONT</text>
              <text x="210" y="90" text-anchor="middle" fill="#94A3B8" font-family="monospace" font-size="10">BACK</text>
            </svg>
          </div>
          <div style="font-size:38px; color:#00D4FF; font-weight:900;">${{CFG.isTall ? '↓' : '→'}}</div>
          <div id="cadBox" style="padding:18px 26px; border-radius:18px; background:rgba(19,19,31,0.92); border:2px solid #00D4FF; box-shadow:0 0 38px rgba(0,212,255,0.24); display:flex; flex-direction:column; align-items:center; gap:8px;">
            <div style="font-family:monospace; font-size:13px; color:#10B981; font-weight:700; letter-spacing:0.08em;">3D AUTO-FOLD PREVIEW</div>
            <svg viewBox="0 0 200 170" style="width:${{CFG.isTall ? 185 : 215}}px; height:auto;">
              <polygon points="100,18 168,48 100,78 32,48" fill="rgba(0,212,255,0.28)" stroke="#00D4FF" stroke-width="2.5"/>
              <polygon points="32,48 100,78 100,152 32,122" fill="rgba(108,58,255,0.34)" stroke="#6C3AFF" stroke-width="2.5"/>
              <polygon points="100,78 168,48 168,122 100,152" fill="rgba(16,185,129,0.22)" stroke="#10B981" stroke-width="2.5"/>
              <text x="66" y="106" text-anchor="middle" fill="#F8FAFC" font-family="monospace" font-size="11" font-weight="800" transform="skewY(22)">PT</text>
            </svg>
          </div>
        </div>
        <div id="cadLabel" style="font-family:monospace; font-size:18px; color:#F59E0B; font-weight:700;">120 × 80 × 160 MM · FOLD 0%</div>
      </div>
    `;
  }}

  if (demoType === 'passport_photo') {{
    return `
      <div style="width:86%; height:82%; display:flex; align-items:center; justify-content:center; gap:28px;">
        <div style="width:210px; height:240px; border-radius:18px; background:#1E293B; border:3px solid #00D4FF; position:relative; display:flex; align-items:center; justify-content:center;">
          <div style="width:92px; height:114px; border-radius:50%; border:2.5px dashed #10B981;"></div>
          <div style="position:absolute; left:10px; right:10px; top:44%; border-top:2px dashed #00D4FF;"></div>
          <div style="position:absolute; bottom:10px; font-family:monospace; font-size:14px; color:#10B981; font-weight:700;">EYE LINE ALIGNED</div>
        </div>
        <div style="display:grid; grid-template-columns:repeat(3, 76px); gap:10px;">
          ${{[0,1,2,3,4,5].map(i => `<div id="ppCell-${{i}}" style="width:76px; height:92px; border-radius:8px; background:#334155; border:2px solid #10B981; opacity:0.15;"></div>`).join('')}}
        </div>
      </div>
    `;
  }}

  if (demoType === 'code_transform') {{
    return `
      <div style="display:grid; grid-template-columns:${{CFG.isTall ? '1fr' : '1fr 64px 1fr'}}; gap:16px; width:90%; height:84%; align-items:center;">
        <div style="height:100%; background:#0B0E1A; border:1.5px solid rgba(255,58,108,0.45); border-radius:16px; padding:22px; font-family:monospace; font-size:18px; color:#94A3B8; line-height:1.65;">
          <div style="color:#FF4D79; font-weight:700; margin-bottom:10px;">RAW INPUT</div>
          <div>{{"id": 1042,</div><div>&nbsp;&nbsp;"user": {{"name": "Alex"}},</div><div>&nbsp;&nbsp;"plan": "Pro",</div><div>&nbsp;&nbsp;"status": "Active"}}</div>
        </div>
        <div style="text-align:center; font-size:38px; color:#00D4FF; font-weight:900;">→</div>
        <div id="codeOut" style="height:100%; background:#0B131E; border:1.5px solid rgba(16,185,129,0.65); border-radius:16px; padding:22px; font-family:monospace; font-size:17px; color:#E2E8F0; opacity:0.25;">
          <div style="color:#10B981; font-weight:700; margin-bottom:12px;">CLEAN STRUCTURED OUTPUT</div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; padding:10px; background:rgba(16,185,129,0.12); border-radius:8px;">
            <span>id</span><span>1042</span><span>user.name</span><span>Alex</span><span>plan</span><span>Pro</span><span>status</span><span style="color:#10B981;">Active</span>
          </div>
        </div>
      </div>
    `;
  }}

  return `
    <div style="width:88%; height:82%; display:flex; flex-direction:column; justify-content:space-between; padding:26px; background:rgba(17,20,36,0.92); border-radius:18px; border:1.5px solid rgba(108,58,255,0.45);">
      <div style="display:flex; justify-content:space-between; align-items:center; font-family:monospace; font-size:18px; color:#94A3B8;">
        <span>● PURSTECH LOCAL ENGINE</span><span id="genPct" style="color:#00D4FF; font-weight:800;">0%</span>
      </div>
      <div style="flex:1; display:flex; align-items:center; justify-content:center; gap:26px;">
        <div style="width:40%; height:72%; border-radius:14px; border:2px dashed rgba(148,163,184,0.35); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px;">
          <div style="font-size:36px;">📄</div><div style="font-family:monospace; font-size:16px; color:#94A3B8;">INPUT FILE</div>
        </div>
        <div style="font-size:34px; color:#00D4FF; font-weight:900;">→</div>
        <div id="genOutBox" style="width:40%; height:72%; border-radius:14px; border:2px solid rgba(16,185,129,0.75); background:rgba(16,185,129,0.10); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px; opacity:0.25; transform:scale(0.92);">
          <div style="font-size:38px; color:#10B981;">✓</div><div style="font-family:monospace; font-size:16px; color:#10B981; font-weight:800;">CLEAN EXPORT</div>
        </div>
      </div>
      <div style="height:12px; border-radius:999px; background:rgba(148,163,184,0.16); overflow:hidden;">
        <div id="genBar" style="height:100%; width:0%; background:linear-gradient(90deg, #6C3AFF, #00D4FF, #10B981);"></div>
      </div>
    </div>
  `;
}}

function buildActsDOM() {{
  if (CFG.isLong && CHAPTERS.length) {{
    document.getElementById('act-chapters').innerHTML = `
      <div class="ch-nav" id="chNav">
        ${{[1,2,3,4].map(n => `<div class="ch-chip" id="chChip-${{n}}">CH ${{n}}</div>`).join('')}}
      </div>
      <div id="chSub" style="font-family:monospace; font-size:20px; font-weight:700; color:#00D4FF; letter-spacing:0.08em; margin-bottom:10px;"></div>
      <div class="h-title" id="chTitle" style="margin-bottom:24px;"></div>
      <div id="chBody" style="width:84%; max-width:1180px; display:flex; flex-direction:column; align-items:center; justify-content:center;"></div>
    `;
    return;
  }}

  const hook = ACTS.find(a => a.id === 'hook') || ACTS[0];
  const pivot = ACTS.find(a => a.id === 'pivot') || ACTS[1];
  const demo = ACTS.find(a => a.id === 'demo') || ACTS[2];
  const proof = ACTS.find(a => a.id === 'proof') || ACTS[3];
  const cta = ACTS.find(a => a.id === 'cta') || ACTS[4];

  if (hook) {{
    const vm = hook.visual_mode || 'receipt_card';
    const rows = hook.rows || [];
    if (vm === 'story_chat') {{
      document.getElementById('act-hook').innerHTML = `
        <div class="h-title">${{esc(hook.headline)}}</div>
        <div class="h-sub">${{esc(hook.subhead)}}</div>
        <div class="chat-stack">
          ${{rows.map((r, i) => `
            <div class="chat-bubble ${{i % 2 === 0 ? 'other' : 'me'}}" id="painRow-${{i}}">
              <div class="chat-meta">${{i % 2 === 0 ? 'TEAM CHAT · JUST NOW' : 'REALITY CHECK · ' + esc(r.value)}}</div>
              <div class="chat-txt">${{esc(r.label)}}</div>
            </div>
          `).join('')}}
        </div>
        <div class="alert-pill" id="alertPill">${{esc(hook.pill_alert || 'WHY PAY FOR THIS?!')}}</div>
      `;
    }} else if (vm === 'chaos_cards') {{
      document.getElementById('act-hook').innerHTML = `
        <div class="h-title">${{esc(hook.headline)}}</div>
        <div class="h-sub">${{esc(hook.subhead)}}</div>
        <div class="chaos-grid">
          ${{rows.map((r, i) => `
            <div class="chaos-pop" id="painRow-${{i}}" style="transform:rotate(${{i % 2 === 0 ? '-1.2' : '1.2'}}deg);">
              <span style="font-size:24px; font-weight:700; color:#F8FAFC;">⚠ ${{esc(r.label)}}</span>
              <span class="val danger">${{esc(r.value)}}</span>
            </div>
          `).join('')}}
        </div>
        <div class="alert-pill" id="alertPill">${{esc(hook.pill_alert || 'ENOUGH PAYWALLS!')}}</div>
      `;
    }} else if (vm === 'myth_bust') {{
      document.getElementById('act-hook').innerHTML = `
        <div class="h-title">${{esc(hook.headline)}}</div>
        <div class="myth-box">
          <div style="font-family:monospace; color:#FF4D79; font-size:18px; margin-bottom:14px; letter-spacing:0.08em;">COMMON MYTH</div>
          <div style="position:relative; display:inline-block; padding:4px 14px;">
            <div style="font-size:34px; font-weight:800; color:#E2E8F0;">${{esc(hook.subhead)}}</div>
            <div class="myth-slash" id="mythSlash" style="top:50%; left:-4%; width:108%;"></div>
          </div>
        </div>
        <div class="alert-pill" id="alertPill">${{esc(hook.pill_alert || '100% FALSE!')}}</div>
      `;
    }} else {{
      const isTimer = vm === 'speedrun_timer';
      document.getElementById('act-hook').innerHTML = `
        <div class="h-title">${{esc(hook.headline)}}</div>
        <div class="h-sub">${{esc(hook.subhead)}}</div>
        <div class="pain-card">
          <div class="pain-card-head">
            <span>${{esc(hook.card_header || 'THE OLD WAY · RECEIPT')}}</span>
            ${{isTimer ? '<span class="timer-pill" id="hookTimer">00:00.0</span>' : '<span style="color:#FF4D79;">● LIVE AUDIT</span>'}}
          </div>
          ${{rows.map((r, i) => `
            <div class="pain-row" id="painRow-${{i}}">
              <span class="lbl">${{esc(r.label)}}</span>
              <span class="val ${{r.tone === 'amber' ? 'amber' : 'danger'}}">${{esc(r.value)}}</span>
            </div>
          `).join('')}}
          <div class="pain-total" id="painTotal">
            <span class="tlbl">${{esc(hook.total_label || 'TOTAL COST')}}</span>
            <span class="tval">${{esc(hook.total_value || 'WASTED TIME')}}</span>
          </div>
        </div>
        <div class="alert-pill" id="alertPill">${{esc(hook.pill_alert || 'WHY PAY FOR THIS?!')}}</div>
      `;
    }}
  }}

  if (pivot) {{
    document.getElementById('act-pivot').innerHTML = `
      <div class="pivot-ring" id="pivotRing"></div>
      <div class="pivot-wrap">
        <div class="pivot-l1" id="pivotL1">${{esc(pivot.line1)}}</div>
        <div class="pivot-l2" id="pivotL2">${{esc(pivot.line2)}}</div>
      </div>
    `;
  }}

  if (demo) {{
    const demoType = demo.demo_type || CFG.storyboard.demo_type || 'smart_browser_demo';
    const pillsHtml = (demo.demo_pills || ['Instant', 'HD Export', 'Zero Upload', 'Free']).map((p, i) =>
      `<div class="demo-pill" id="dpill-${{i}}">${{esc(p)}}</div>`
    ).join('');
    document.getElementById('act-demo').innerHTML = `
      <div class="url-chip">${{esc(demo.url_bar || 'purstech.com')}}</div>
      <div class="h-title">${{esc(demo.headline)}}</div>
      <div class="demo-stage">${{buildDemoInnerHTML(demoType, CFG.storyboard.tool_slug || 'tool')}}</div>
      <div class="demo-pills">${{pillsHtml}}</div>
      <div class="demo-status" id="demoStatus">${{esc((demo.demo_stages && demo.demo_stages[0] && demo.demo_stages[0].status) || 'PROCESSING LOCALLY...')}}</div>
    `;
  }}

  if (proof) {{
    const cardsHtml = (proof.cards || []).map((c, i) => `
      <div class="b-card ${{esc(c.accent || 'emerald')}}" id="bcard-${{i}}">
        <div class="bar"></div>
        <div class="bt">${{esc(c.title)}}</div>
        <div class="bd">${{esc(c.desc)}}</div>
      </div>
    `).join('');
    document.getElementById('act-proof').innerHTML = `
      <div class="h-title">${{esc(proof.headline)}}</div>
      <div class="h-sub" style="color:#00D4FF;">${{esc(proof.subhead)}}</div>
      <div class="benefit-stack">${{cardsHtml}}</div>
      <div class="proof-pill" id="proofPill"><span class="dot"></span><span>${{esc(proof.bottom_pill || '100% CLIENT-SIDE · $0 FOREVER')}}</span></div>
    `;
  }}

  if (cta) {{
    const trust = (cta.trust_items || ['Free Forever', 'No Login', '100% Private']).join('   ·   ');
    document.getElementById('act-cta').innerHTML = `
      <div class="cta-halo"></div>
      <div class="cta-logo">
        <div class="pt-badge"><span class="p">P</span><span class="t">T</span></div>
        <div class="wordmark"><span class="w1">Purs</span><span class="w2">Tech</span></div>
      </div>
      <div class="cta-headline">${{esc(cta.headline)}}</div>
      <div class="cta-sub">${{esc(cta.subhead)}}</div>
      <div class="cta-btn-wrap">
        <div class="cta-ripple" id="ctaRip1"></div>
        <div class="cta-ripple" id="ctaRip2"></div>
        <div class="cta-btn" id="ctaBtn">${{esc(cta.cta_text || 'Try Free at PursTech.com')}}  →</div>
      </div>
      <div class="cta-trust">${{esc(trust)}}</div>
    `;
  }}
}}

buildActsDOM();
let lastRenderedChapter = -1;


function animateDemoVisual(demoType, localP) {{
  if (demoType === 'bg_remover') {{
    const scanP = easeOutCubic(clamp((localP - 0.14) / 0.56, 0, 1));
    const pct = (scanP * 100).toFixed(2);
    const before = document.getElementById('bgBeforeLayer'), line = document.getElementById('scanLine');
    const contour = document.getElementById('edgeContour'), mb = document.getElementById('maskBadge'), sb = document.getElementById('sizeBadge');
    if (before) before.style.clipPath = `inset(0 0 0 ${{pct}}%)`;
    if (line) {{ line.style.left = pct + '%'; line.style.opacity = (localP > 0.10 && localP < 0.78) ? '1' : '0'; }}
    if (contour) contour.setAttribute('opacity', clamp((localP - 0.55) / 0.20, 0, 0.85).toFixed(3));
    if (mb) {{
      if (localP < 0.16) mb.textContent = 'DROP PHOTO · LOCAL AI';
      else if (localP < 0.72) mb.textContent = `EDGE MASK: ${{(60 + scanP * 39.4).toFixed(1)}}%`;
      else {{ mb.textContent = '✓ CLEAN CUTOUT COMPLETE'; mb.style.color = '#10B981'; mb.style.borderColor = '#10B981'; }}
    }}
    if (sb) sb.style.opacity = easeOutCubic(clamp((localP - 0.68) / 0.18, 0, 1)).toFixed(3);
  }} else if (demoType === 'qr_code') {{
    const fullUrl = 'https://purstech.com/menu';
    const chars = Math.max(8, Math.floor(easeOutCubic(clamp(localP / 0.42, 0, 1)) * fullUrl.length));
    const uEl = document.getElementById('qrTypedUrl');
    if (uEl) uEl.textContent = fullUrl.slice(0, chars);
    const mods = document.querySelectorAll('.qr-mod');
    const matP = clamp((localP - 0.12) / 0.48, 0, 1);
    mods.forEach((m, i) => m.setAttribute('opacity', matP >= i / Math.max(1, mods.length) ? '1' : '0'));
    const scan = document.getElementById('qrScanBar');
    if (scan) {{
      const sp = clamp((localP - 0.48) / 0.28, 0, 1);
      scan.style.top = (sp * 96).toFixed(1) + '%';
      scan.style.opacity = (localP > 0.45 && localP < 0.80) ? '1' : '0';
    }}
    const exp = document.getElementById('qrExportBadge');
    if (exp) {{
      const ep = easeOutCubic(clamp((localP - 0.68) / 0.18, 0, 1));
      exp.style.opacity = ep.toFixed(3);
      exp.style.transform = `translateY(${{(1 - ep) * 12}}px)`;
    }}
  }} else if (demoType === 'image_optimize') {{
    const sp = 10 + 82 * easeOutCubic(clamp((localP - 0.12) / 0.65, 0, 1));
    const b = document.getElementById('optBefore'), s = document.getElementById('optSlider');
    if (b) b.style.clipPath = `inset(0 ${{sp.toFixed(1)}}% 0 0)`;
    if (s) s.style.left = (100 - sp).toFixed(1) + '%';
  }} else if (demoType === 'pdf_workbench') {{
    const mp = easeOutCubic(clamp((localP - 0.20) / 0.45, 0, 1));
    const fadePages = (1 - 0.72 * clamp((localP - 0.58) / 0.16, 0, 1)).toFixed(3);
    const p1 = document.getElementById('pdfP1'), p2 = document.getElementById('pdfP2'), p3 = document.getElementById('pdfP3'), mg = document.getElementById('pdfMerged');
    if (p1) {{ p1.style.transform = `translateX(${{(mp * 154).toFixed(1)}}px)`; p1.style.opacity = fadePages; }}
    if (p2) p2.style.opacity = fadePages;
    if (p3) {{ p3.style.transform = `translateX(${{(-mp * 154).toFixed(1)}}px)`; p3.style.opacity = fadePages; }}
    if (mg) {{
      const gp = easeOutBack(clamp((localP - 0.62) / 0.22, 0, 1));
      mg.style.opacity = clamp((localP - 0.62) / 0.12, 0, 1).toFixed(3);
      mg.style.transform = `scale(${{(0.85 + 0.15 * gp).toFixed(3)}})`;
    }}
  }} else if (demoType === 'cad_dieline') {{
    const fp = easeOutCubic(clamp((localP - 0.12) / 0.65, 0, 1));
    const box = document.getElementById('cadBox'), lbl = document.getElementById('cadLabel');
    if (box) box.style.transform = `rotateX(${{(fp * 32).toFixed(1)}}deg) rotateY(${{(-fp * 38).toFixed(1)}}deg)`;
    if (lbl) lbl.textContent = `120 × 80 × 160 MM · FOLD ${{Math.round(fp * 100)}}%`;
  }} else if (demoType === 'passport_photo') {{
    for (let i = 0; i < 6; i++) {{
      const c = document.getElementById('ppCell-' + i);
      if (c) c.style.opacity = localP > (0.18 + i * 0.10) ? '1' : '0.15';
    }}
  }} else if (demoType === 'code_transform') {{
    const out = document.getElementById('codeOut');
    if (out) out.style.opacity = (0.25 + 0.75 * easeOutCubic(clamp((localP - 0.20) / 0.45, 0, 1))).toFixed(3);
  }} else {{
    const gp = easeOutCubic(clamp((localP - 0.10) / 0.62, 0, 1));
    const bar = document.getElementById('genBar'), pctEl = document.getElementById('genPct'), box = document.getElementById('genOutBox');
    if (bar) bar.style.width = (gp * 100).toFixed(1) + '%';
    if (pctEl) pctEl.textContent = Math.round(gp * 100) + '%';
    if (box) {{ box.style.opacity = (0.25 + 0.75 * gp).toFixed(3); box.style.transform = `scale(${{0.92 + 0.08 * gp}})`; }}
  }}
}}

function animateCtaClick(localP) {{
  const cursor = document.getElementById('cursor');
  const btn = document.getElementById('ctaBtn'), rip1 = document.getElementById('ctaRip1'), rip2 = document.getElementById('ctaRip2');
  const rect = btn ? btn.getBoundingClientRect() : {{ left: CFG.width/2, top: CFG.height/2, width: 320, height: 70 }};
  const targetX = rect.left + rect.width * 0.56, targetY = rect.top + rect.height * 0.54;
  const startX = rect.left + rect.width * 1.05, startY = rect.top + rect.height * 2.1;
  const moveP = easeOutCubic(clamp((localP - 0.18) / 0.36, 0, 1));
  const cx = startX + (targetX - startX) * moveP, cy = startY + (targetY - startY) * moveP;
  const clicked = localP >= 0.58;
  const pressScale = (localP >= 0.56 && localP <= 0.64) ? 0.92 : 1.0;
  cursor.style.opacity = clamp((localP - 0.14) / 0.10, 0, 1).toFixed(3);
  cursor.style.left = cx.toFixed(1) + 'px';
  cursor.style.top = cy.toFixed(1) + 'px';
  cursor.style.transform = `scale(${{pressScale}})`;
  if (btn) {{ btn.className = 'cta-btn' + (clicked ? ' clicked' : ''); btn.style.transform = `scale(${{pressScale}})`; }}
  if (rip1 && rip2 && clicked) {{
    const rp1 = easeOutCubic(clamp((localP - 0.58) / 0.30, 0, 1)), rp2 = easeOutCubic(clamp((localP - 0.65) / 0.30, 0, 1));
    rip1.style.opacity = ((1 - rp1) * 0.85).toFixed(3);
    rip1.style.transform = `scale(${{1 + rp1 * 0.24}}, ${{1 + rp1 * 0.55}})`;
    rip2.style.opacity = ((1 - rp2) * 0.65).toFixed(3);
    rip2.style.transform = `scale(${{1 + rp2 * 0.36}}, ${{1 + rp2 * 0.78}})`;
  }} else if (rip1 && rip2) {{ rip1.style.opacity = '0'; rip2.style.opacity = '0'; }}
}}

window.setTime = function(t) {{
  const globalP = clamp(t / Math.max(0.1, TOTAL_DUR), 0, 1);
  const pf = document.getElementById('progFill');
  pf.style.width = (globalP * 100).toFixed(2) + '%';

  let activeIdx = 0;
  for (let i = 0; i < TIMINGS.length; i++) {{
    if (t >= TIMINGS[i].start) activeIdx = i;
  }}
  const tm = TIMINGS[activeIdx] || {{ id: 'hook', start: 0, duration: 5 }};
  const localP = clamp((t - tm.start) / Math.max(0.1, tm.duration), 0, 1);

  if (CFG.isLong && CHAPTERS.length) {{
    pf.style.background = 'linear-gradient(90deg, #6C3AFF, #00D4FF, #10B981)';
    const layer = document.getElementById('act-chapters');
    layer.style.opacity = easeOutCubic(localP / 0.12).toFixed(3);
    const ch = CHAPTERS[activeIdx] || CHAPTERS[0];
    const bt = ch.beat_type || 'bullets';
    const chNum = ch.chapter_num || Math.min(4, Math.floor(activeIdx / 2) + 1);
    [1,2,3,4].forEach(n => {{
      const chip = document.getElementById('chChip-' + n);
      if (chip) chip.className = 'ch-chip' + (n === chNum ? ' active' : '');
    }});
    const cursor = document.getElementById('cursor');
    cursor.style.opacity = '0';

    if (lastRenderedChapter !== activeIdx) {{
      lastRenderedChapter = activeIdx;
      const titleEl = document.getElementById('chTitle');
      const subEl = document.getElementById('chSub');
      const bodyEl = document.getElementById('chBody');
      subEl.textContent = ch.badge || ('CHAPTER ' + chNum);
      titleEl.textContent = bt === 'kinetic_pivot' ? '' : (ch.headline || ch.title || '');

      if (bt === 'stat_hook') {{
        bodyEl.innerHTML = `
          <div style="padding:44px 72px; border-radius:28px; background:rgba(255,58,108,0.10); border:2px solid rgba(255,58,108,0.65); text-align:center; box-shadow:0 24px 60px rgba(255,58,108,0.18);">
            <div id="lfBigStat" style="font-size:112px; font-weight:900; color:#FF4D79; letter-spacing:-0.04em; line-height:1;">$0/YR</div>
            <div style="margin-top:16px; font-size:26px; color:#E2E8F0; font-weight:600;">${{esc(ch.stat_sub || 'Wasted on simple single-task subscriptions')}}</div>
          </div>
        `;
      }} else if (bt === 'pain_receipt') {{
        bodyEl.innerHTML = `
          <div class="pain-card" style="margin-top:0; width:82%;">
            ${{(ch.rows || []).map((r, i) => `
              <div class="pain-row" id="lfRow-${{i}}">
                <span class="lbl">${{esc(r.label)}}</span>
                <span class="val ${{r.tone === 'amber' ? 'amber' : 'danger'}}">${{esc(r.value)}}</span>
              </div>
            `).join('')}}
          </div>
          <div class="alert-pill" id="lfAlert">${{esc(ch.pill_alert || 'ZERO REASON TO PAY FOR THIS')}}</div>
        `;
      }} else if (bt === 'kinetic_pivot') {{
        bodyEl.innerHTML = `
          <div class="pivot-wrap" style="margin-top:32px;">
            <div class="pivot-l1" id="pivotL1" style="font-size:84px;">${{esc(ch.line1 || 'ZERO UPLOADS.')}}</div>
            <div class="pivot-l2" id="pivotL2" style="font-size:76px;">${{esc(ch.line2 || 'INSTANT IN-BROWSER FIX.')}}</div>
          </div>
        `;
      }} else if (bt === 'live_demo') {{
        const dt = CFG.storyboard.demo_type || 'smart_browser_demo';
        bodyEl.innerHTML = `
          <div class="url-chip" style="margin-bottom:14px;">${{esc(ch.url_bar || 'purstech.com')}}</div>
          <div class="demo-stage" style="width:94%; height:460px; margin-top:0;">${{buildDemoInnerHTML(dt, CFG.storyboard.tool_slug || 'tool')}}</div>
        `;
      }} else if (bt === 'kpi_burst') {{
        bodyEl.innerHTML = `
          <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:26px; width:94%;">
            ${{(ch.kpis || []).map((k, i) => `
              <div id="lfKpi-${{i}}" style="padding:44px 28px; border-radius:24px; background:rgba(19,19,31,0.92); border:2px solid ${{k.color==='emerald'?'#10B981':(k.color==='violet'?'#6C3AFF':'#00D4FF')}}; text-align:center; opacity:0; transform:translateY(28px) scale(0.9);">
                <div style="font-size:74px; font-weight:900; color:${{k.color==='emerald'?'#10B981':(k.color==='violet'?'#A78BFA':'#00D4FF')}};">${{esc(k.val)}}</div>
                <div style="margin-top:12px; font-family:monospace; font-size:19px; color:#94A3B8; font-weight:700;">${{esc(k.label)}}</div>
              </div>
            `).join('')}}
          </div>
        `;
      }} else if (bt === 'use_case') {{
        bodyEl.innerHTML = `
          <div style="display:flex; align-items:center; gap:36px; margin-bottom:24px;">
            <div style="padding:32px 48px; border-radius:22px; background:rgba(255,58,108,0.12); border:2px solid #FF4D79; text-align:center;">
              <div style="font-family:monospace; font-size:16px; color:#FF4D79;">OLD WAY</div>
              <div style="font-size:62px; font-weight:900; color:#F8FAFC;">${{esc(ch.metric_before || '15 MIN')}}</div>
            </div>
            <div style="font-size:58px; color:#00D4FF; font-weight:900;">→</div>
            <div id="lfAfterBox" style="padding:32px 48px; border-radius:22px; background:rgba(16,185,129,0.16); border:2px solid #10B981; text-align:center; transform:scale(0.88); opacity:0;">
              <div style="font-family:monospace; font-size:16px; color:#10B981;">PURSTECH</div>
              <div style="font-size:62px; font-weight:900; color:#10B981;">${{esc(ch.metric_after || '10 SEC')}}</div>
            </div>
          </div>
          <div style="font-size:26px; color:#CBD5E1; text-align:center; max-width:820px;">${{esc(ch.desc || '')}}</div>
        `;
      }} else if (bt === 'privacy_diagram') {{
        bodyEl.innerHTML = `
          <div style="display:flex; align-items:center; justify-content:center; gap:34px; width:92%; padding:42px; border-radius:26px; background:rgba(16,185,129,0.08); border:2px solid rgba(16,185,129,0.55);">
            <div style="padding:30px 38px; border-radius:20px; background:#0F172A; border:2px solid #10B981; text-align:center;">
              <div style="font-size:44px;">🔒</div>
              <div style="margin-top:8px; font-family:monospace; font-size:20px; font-weight:800; color:#10B981;">YOUR BROWSER</div>
              <div style="font-size:16px; color:#94A3B8; margin-top:4px;">100% Local Processing</div>
            </div>
            <div id="lfShield" style="font-family:monospace; font-size:28px; font-weight:900; color:#FF4D79; padding:12px 24px; border-radius:999px; border:2px dashed #FF4D79;">✕ ZERO UPLOAD ✕</div>
            <div style="padding:30px 38px; border-radius:20px; background:#13131F; border:2px solid rgba(148,163,184,0.28); text-align:center; opacity:0.45;">
              <div style="font-size:44px;">☁️</div>
              <div style="margin-top:8px; font-family:monospace; font-size:20px; font-weight:800; color:#94A3B8;">EXTERNAL SERVER</div>
              <div style="font-size:16px; color:#64748B; margin-top:4px;">0 Bytes Sent</div>
            </div>
          </div>
        `;
      }} else if (bt === 'ecosystem_grid') {{
        bodyEl.innerHTML = `
          <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:18px; width:96%;">
            ${{(ch.tools || []).map((tn, i) => `
              <div id="lfTool-${{i}}" style="padding:24px 18px; border-radius:16px; background:rgba(19,19,31,0.92); border:1.5px solid rgba(108,58,255,0.45); font-size:20px; font-weight:700; color:#F8FAFC; text-align:center; opacity:0; transform:scale(0.86);">${{esc(tn)}}</div>
            `).join('')}}
          </div>
        `;
      }} else if (bt === 'cta_endcard') {{
        bodyEl.innerHTML = `
          <div style="display:flex; flex-direction:column; align-items:center; gap:24px; margin-top:12px;">
            <div class="cta-sub" style="margin-top:0;">${{esc(ch.subhead || '')}}</div>
            <div class="cta-btn-wrap" style="margin-top:12px;">
              <div class="cta-ripple" id="ctaRip1"></div>
              <div class="cta-ripple" id="ctaRip2"></div>
              <div class="cta-btn" id="ctaBtn">${{esc(ch.cta_text || 'Try Free at PursTech.com')}}  →</div>
            </div>
            <div class="cta-trust" style="margin-top:6px;">Free Forever   ·   No Login   ·   100% Private</div>
          </div>
        `;
      }} else {{
        const bl = Array.isArray(ch.bullets) ? ch.bullets.slice(0, 3) : [];
        bodyEl.innerHTML = `
          <div style="display:flex; flex-direction:column; gap:18px; width:82%;">
            ${{bl.map((b, i) => `
              <div style="padding:22px 28px; border-radius:16px; background:rgba(19,19,31,0.92); border:1.5px solid rgba(108,58,255,0.45); font-size:24px; color:#F8FAFC; font-weight:600;">
                <span style="color:#00D4FF; font-family:monospace; margin-right:14px;">0${{i + 1}}</span>${{esc(b)}}
              </div>
            `).join('')}}
          </div>
        `;
      }}
    }}

    // Per-beat rapid kinetic animations (zero frozen frames!)
    if (bt === 'stat_hook') {{
      const el = document.getElementById('lfBigStat');
      if (el) {{
        const rawStat = String(ch.stat_num || '$144/YR');
        const m = rawStat.match(/^([^0-9]*)([0-9]+(?:\.[0-9]+)?)(.*)$/);
        if (m) {{
          const target = parseFloat(m[2]);
          const val = Math.round(target * easeOutCubic(clamp(localP / 0.55, 0, 1)));
          el.textContent = m[1] + val + m[3];
        }} else {{
          el.textContent = rawStat;
        }}
      }}
    }} else if (bt === 'pain_receipt') {{
      (ch.rows || []).forEach((_, i) => {{
        const el = document.getElementById('lfRow-' + i);
        if (!el) return;
        const p = easeOutCubic((localP - (0.06 + i * 0.18)) / 0.20);
        el.style.opacity = p.toFixed(3); el.style.transform = `translateY(${{(1 - p) * 18}}px)`;
      }});
      const al = document.getElementById('lfAlert');
      if (al) {{
        const p = easeOutBack((localP - 0.62) / 0.24);
        al.style.opacity = clamp((localP - 0.62) / 0.12, 0, 1).toFixed(3);
        al.style.transform = `scale(${{0.84 + 0.16 * p}})`;
      }}
    }} else if (bt === 'kinetic_pivot') {{
      const l1 = document.getElementById('pivotL1'), l2 = document.getElementById('pivotL2');
      const p1 = easeOutCubic((localP - 0.05) / 0.28), p2 = easeOutBack((localP - 0.28) / 0.32);
      if (l1) {{ l1.style.opacity = p1; l1.style.transform = `translateY(${{(1 - p1) * 26}}px)`; }}
      if (l2) {{ l2.style.opacity = clamp((localP - 0.28) / 0.16, 0, 1); l2.style.transform = `translateY(${{(1 - p2) * 28}}px)`; }}
    }} else if (bt === 'live_demo') {{
      animateDemoVisual(CFG.storyboard.demo_type || 'smart_browser_demo', localP);
    }} else if (bt === 'kpi_burst') {{
      (ch.kpis || []).forEach((_, i) => {{
        const el = document.getElementById('lfKpi-' + i);
        if (!el) return;
        const p = easeOutBack((localP - (0.08 + i * 0.20)) / 0.24);
        el.style.opacity = clamp((localP - (0.08 + i * 0.20)) / 0.12, 0, 1).toFixed(3);
        el.style.transform = `translateY(${{(1 - p) * 26}}px) scale(${{0.9 + 0.1 * p}})`;
      }});
    }} else if (bt === 'use_case') {{
      const ab = document.getElementById('lfAfterBox');
      if (ab) {{
        const p = easeOutBack((localP - 0.28) / 0.28);
        ab.style.opacity = clamp((localP - 0.28) / 0.14, 0, 1).toFixed(3);
        ab.style.transform = `scale(${{0.88 + 0.12 * p}})`;
      }}
    }} else if (bt === 'privacy_diagram') {{
      const sh = document.getElementById('lfShield');
      if (sh) sh.style.transform = `scale(${{(1 + 0.05 * Math.sin(localP * Math.PI * 4)).toFixed(3)}})`;
    }} else if (bt === 'ecosystem_grid') {{
      (ch.tools || []).forEach((_, i) => {{
        const el = document.getElementById('lfTool-' + i);
        if (!el) return;
        const p = easeOutBack((localP - (0.04 + i * 0.08)) / 0.18);
        el.style.opacity = clamp((localP - (0.04 + i * 0.08)) / 0.10, 0, 1).toFixed(3);
        el.style.transform = `scale(${{0.86 + 0.14 * p}})`;
      }});
    }} else if (bt === 'cta_endcard') {{
      animateCtaClick(localP);
    }}
    return;
  }}

  if (tm.id === 'hook') pf.style.background = '#FF3A6C';
  else if (tm.id === 'pivot' || tm.id === 'demo') pf.style.background = 'linear-gradient(90deg, #6C3AFF, #00D4FF)';
  else pf.style.background = 'linear-gradient(90deg, #00D4FF, #10B981)';

  document.getElementById('topbar').style.opacity = tm.id === 'cta' ? '0' : '1';

  ['hook', 'pivot', 'demo', 'proof', 'cta'].forEach(id => {{
    const el = document.getElementById('act-' + id);
    if (!el) return;
    el.style.opacity = id === tm.id ? easeOutCubic(localP / 0.10).toFixed(3) : '0';
  }});

  const cursor = document.getElementById('cursor');
  cursor.style.opacity = '0';

  if (tm.id === 'hook') {{
    const hook = ACTS.find(a => a.id === 'hook') || ACTS[0];
    (hook.rows || []).forEach((_, i) => {{
      const el = document.getElementById('painRow-' + i);
      if (!el) return;
      const p = easeOutCubic((localP - (0.08 + i * 0.17)) / 0.16);
      el.style.opacity = p.toFixed(3);
      el.style.transform = `translateY(${{(1 - p) * 20}}px)`;
    }});
    const tot = document.getElementById('painTotal');
    if (tot) {{
      const p = easeOutCubic((localP - 0.58) / 0.16);
      tot.style.opacity = p.toFixed(3);
      tot.style.transform = `translateY(${{(1 - p) * 14}}px)`;
    }}
    const slash = document.getElementById('mythSlash');
    if (slash) {{
      const sp = easeOutCubic((localP - 0.35) / 0.25);
      slash.style.transform = `rotate(-4deg) scaleX(${{sp.toFixed(3)}})`;
    }}
    const pill = document.getElementById('alertPill');
    if (pill) {{
      const p = easeOutBack((localP - 0.72) / 0.18);
      pill.style.opacity = clamp((localP - 0.72) / 0.10, 0, 1).toFixed(3);
      pill.style.transform = `scale(${{0.82 + 0.18 * p}})`;
    }}
    const timer = document.getElementById('hookTimer');
    if (timer) timer.textContent = '00:' + (t - tm.start).toFixed(1).padStart(4, '0');
  }}

  if (tm.id === 'pivot') {{
    const l1 = document.getElementById('pivotL1'), l2 = document.getElementById('pivotL2'), ring = document.getElementById('pivotRing');
    const p1 = easeOutCubic((localP - 0.05) / 0.25), p2 = easeOutBack((localP - 0.24) / 0.30);
    if (l1) {{ l1.style.opacity = p1; l1.style.transform = `translateY(${{(1 - p1) * 28}}px)`; }}
    if (l2) {{ l2.style.opacity = clamp((localP - 0.24) / 0.16, 0, 1); l2.style.transform = `translateY(${{(1 - p2) * 32}}px) scale(${{0.94 + 0.06 * p2}})`; }}
    if (ring) {{ const rp = easeOutCubic(localP); ring.style.opacity = ((1 - rp) * 0.45).toFixed(3); ring.style.transform = `scale(${{0.65 + rp * 0.9}})`; }}
  }}

  if (tm.id === 'demo') {{
    const demo = ACTS.find(a => a.id === 'demo') || ACTS[2];
    const demoType = demo.demo_type || CFG.storyboard.demo_type || 'smart_browser_demo';
    const pills = demo.demo_pills || [];
    const activePill = Math.min(pills.length - 1, Math.floor(localP * pills.length));
    pills.forEach((_, i) => {{
      const el = document.getElementById('dpill-' + i);
      if (el) el.className = 'demo-pill' + (i === activePill ? ' active' : '');
    }});
    const stages = demo.demo_stages || [];
    const stIdx = Math.min(stages.length - 1, Math.floor(localP * stages.length));
    const stEl = document.getElementById('demoStatus');
    if (stEl && stages[stIdx]) {{
      stEl.textContent = (stIdx === stages.length - 1 ? '✓  ' : '●  ') + stages[stIdx].status;
      stEl.className = 'demo-status' + (stIdx === stages.length - 1 ? ' done' : '');
    }}

    if (demoType === 'bg_remover') {{
      const scanP = easeOutCubic(clamp((localP - 0.14) / 0.56, 0, 1));
      const pct = (scanP * 100).toFixed(2);
      const before = document.getElementById('bgBeforeLayer'), line = document.getElementById('scanLine');
      const contour = document.getElementById('edgeContour'), mb = document.getElementById('maskBadge'), sb = document.getElementById('sizeBadge');
      if (before) before.style.clipPath = `inset(0 0 0 ${{pct}}%)`;
      if (line) {{ line.style.left = pct + '%'; line.style.opacity = (localP > 0.10 && localP < 0.78) ? '1' : '0'; }}
      if (contour) contour.setAttribute('opacity', clamp((localP - 0.55) / 0.20, 0, 0.85).toFixed(3));
      if (mb) {{
        if (localP < 0.16) mb.textContent = 'DROP PHOTO · LOCAL AI';
        else if (localP < 0.72) mb.textContent = `EDGE MASK: ${{(60 + scanP * 39.4).toFixed(1)}}%`;
        else {{ mb.textContent = '✓ CLEAN CUTOUT COMPLETE'; mb.style.color = '#10B981'; mb.style.borderColor = '#10B981'; }}
      }}
      if (sb) sb.style.opacity = easeOutCubic(clamp((localP - 0.68) / 0.18, 0, 1)).toFixed(3);
    }} else if (demoType === 'qr_code') {{
      const fullUrl = 'https://purstech.com/menu';
      const chars = Math.max(8, Math.floor(easeOutCubic(clamp(localP / 0.42, 0, 1)) * fullUrl.length));
      const uEl = document.getElementById('qrTypedUrl');
      if (uEl) uEl.textContent = fullUrl.slice(0, chars);
      const mods = document.querySelectorAll('.qr-mod');
      const matP = clamp((localP - 0.12) / 0.48, 0, 1);
      mods.forEach((m, i) => {{
        const thresh = i / Math.max(1, mods.length);
        m.setAttribute('opacity', matP >= thresh ? '1' : '0');
      }});
      const scan = document.getElementById('qrScanBar');
      if (scan) {{
        const sp = clamp((localP - 0.48) / 0.28, 0, 1);
        scan.style.top = (sp * 96).toFixed(1) + '%';
        scan.style.opacity = (localP > 0.45 && localP < 0.80) ? '1' : '0';
      }}
      const exp = document.getElementById('qrExportBadge');
      if (exp) {{
        const ep = easeOutCubic(clamp((localP - 0.68) / 0.18, 0, 1));
        exp.style.opacity = ep.toFixed(3);
        exp.style.transform = `translateY(${{(1 - ep) * 12}}px)`;
      }}
    }} else if (demoType === 'image_optimize') {{
      const sp = 10 + 82 * easeOutCubic(clamp((localP - 0.12) / 0.65, 0, 1));
      const b = document.getElementById('optBefore'), s = document.getElementById('optSlider');
      if (b) b.style.clipPath = `inset(0 ${{sp.toFixed(1)}}% 0 0)`;
      if (s) s.style.left = (100 - sp).toFixed(1) + '%';
    }} else if (demoType === 'pdf_workbench') {{
      const mp = easeOutCubic(clamp((localP - 0.20) / 0.45, 0, 1));
      const p1 = document.getElementById('pdfP1'), p3 = document.getElementById('pdfP3'), mg = document.getElementById('pdfMerged');
      const fadePages = (1 - 0.72 * clamp((localP - 0.58) / 0.16, 0, 1)).toFixed(3);
      const p2 = document.getElementById('pdfP2');
      if (p1) {{ p1.style.transform = `translateX(${{(mp * 154).toFixed(1)}}px)`; p1.style.opacity = fadePages; }}
      if (p2) p2.style.opacity = fadePages;
      if (p3) {{ p3.style.transform = `translateX(${{(-mp * 154).toFixed(1)}}px)`; p3.style.opacity = fadePages; }}
      if (mg) {{
        const gp = easeOutBack(clamp((localP - 0.62) / 0.22, 0, 1));
        mg.style.opacity = clamp((localP - 0.62) / 0.12, 0, 1).toFixed(3);
        mg.style.transform = `scale(${{(0.85 + 0.15 * gp).toFixed(3)}})`;
      }}
    }} else if (demoType === 'cad_dieline') {{
      const fp = easeOutCubic(clamp((localP - 0.12) / 0.65, 0, 1));
      const box = document.getElementById('cadBox'), lbl = document.getElementById('cadLabel');
      if (box) box.style.transform = `rotateX(${{(fp * 32).toFixed(1)}}deg) rotateY(${{(-fp * 38).toFixed(1)}}deg)`;
      if (lbl) lbl.textContent = `120 × 80 × 160 MM · FOLD ${{Math.round(fp * 100)}}%`;
    }} else if (demoType === 'passport_photo') {{
      for (let i = 0; i < 6; i++) {{
        const c = document.getElementById('ppCell-' + i);
        if (c) c.style.opacity = localP > (0.18 + i * 0.10) ? '1' : '0.15';
      }}
    }} else if (demoType === 'code_transform') {{
      const out = document.getElementById('codeOut');
      if (out) out.style.opacity = (0.25 + 0.75 * easeOutCubic(clamp((localP - 0.20) / 0.45, 0, 1))).toFixed(3);
    }} else {{
      const gp = easeOutCubic(clamp((localP - 0.10) / 0.62, 0, 1));
      const bar = document.getElementById('genBar'), pctEl = document.getElementById('genPct'), box = document.getElementById('genOutBox');
      if (bar) bar.style.width = (gp * 100).toFixed(1) + '%';
      if (pctEl) pctEl.textContent = Math.round(gp * 100) + '%';
      if (box) {{ box.style.opacity = (0.25 + 0.75 * gp).toFixed(3); box.style.transform = `scale(${{0.92 + 0.08 * gp}})`; }}
    }}
  }}

  if (tm.id === 'proof') {{
    const proof = ACTS.find(a => a.id === 'proof') || ACTS[3];
    (proof.cards || []).forEach((_, i) => {{
      const el = document.getElementById('bcard-' + i);
      if (!el) return;
      const p = easeOutCubic((localP - (0.08 + i * 0.20)) / 0.22);
      el.style.opacity = p.toFixed(3);
      el.style.transform = `translateX(${{(1 - p) * -36}}px)`;
    }});
  }}

  if (tm.id === 'cta') {{
    const btn = document.getElementById('ctaBtn'), rip1 = document.getElementById('ctaRip1'), rip2 = document.getElementById('ctaRip2');
    const rect = btn ? btn.getBoundingClientRect() : {{ left: CFG.width/2, top: CFG.height/2, width: 320, height: 70 }};
    const targetX = rect.left + rect.width * 0.56, targetY = rect.top + rect.height * 0.54;
    const startX = rect.left + rect.width * 1.05, startY = rect.top + rect.height * 2.1;
    const moveP = easeOutCubic(clamp((localP - 0.18) / 0.36, 0, 1));
    const cx = startX + (targetX - startX) * moveP, cy = startY + (targetY - startY) * moveP;
    const clicked = localP >= 0.58;
    const pressScale = (localP >= 0.56 && localP <= 0.64) ? 0.92 : 1.0;

    cursor.style.opacity = clamp((localP - 0.14) / 0.10, 0, 1).toFixed(3);
    cursor.style.left = cx.toFixed(1) + 'px';
    cursor.style.top = cy.toFixed(1) + 'px';
    cursor.style.transform = `scale(${{pressScale}})`;

    if (btn) {{ btn.className = 'cta-btn' + (clicked ? ' clicked' : ''); btn.style.transform = `scale(${{pressScale}})`; }}
    if (rip1 && rip2 && clicked) {{
      const rp1 = easeOutCubic(clamp((localP - 0.58) / 0.30, 0, 1)), rp2 = easeOutCubic(clamp((localP - 0.65) / 0.30, 0, 1));
      rip1.style.opacity = ((1 - rp1) * 0.85).toFixed(3);
      rip1.style.transform = `scale(${{1 + rp1 * 0.24}}, ${{1 + rp1 * 0.55}})`;
      rip2.style.opacity = ((1 - rp2) * 0.65).toFixed(3);
      rip2.style.transform = `scale(${{1 + rp2 * 0.36}}, ${{1 + rp2 * 0.78}})`;
    }} else if (rip1 && rip2) {{ rip1.style.opacity = '0'; rip2.style.opacity = '0'; }}
  }}
}};

window.setTime(0);
</script>
</body>
</html>
"""


def build_thumbnail_html(storyboard: dict[str, Any], style: dict[str, Any]) -> str:
    """Builds a crisp 1280x720 agency-grade YouTube thumbnail HTML document."""
    th = storyboard.get("thumbnail") or {}
    kicker = _esc(th.get("kicker") or "FREE BROWSER TOOL")
    l1 = _esc(th.get("title_line1") or storyboard.get("tool_name", "PURSTECH TOOL").upper())
    l2 = _esc(th.get("title_line2") or "ZERO PAYWALLS.")
    badge = _esc(th.get("badge") or "100% PRIVATE · $0")

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1280px; height: 720px; overflow: hidden;
    background: {style['bg']};
    background-image:
      radial-gradient(circle at 20% 25%, {style['glow_a']} 0%, transparent 52%),
      radial-gradient(circle at 82% 78%, {style['glow_b']} 0%, transparent 50%),
      linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 56px 56px, 56px 56px;
    font-family: {style['font_display']};
    color: #F8FAFC;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 58px 72px;
  }}
  .top {{ display:flex; align-items:center; justify-content:space-between; }}
  .brand {{ display:flex; align-items:center; gap:16px; }}
  .pt {{
    width:62px; height:62px; border-radius:16px; background:#141428;
    border:2.5px solid #6C3AFF; display:flex; align-items:center; justify-content:center;
    font-weight:900; font-size:28px; box-shadow:0 0 28px rgba(108,58,255,0.45);
  }}
  .wm {{ font-size:40px; font-weight:900; letter-spacing:-0.03em; }}
  .kicker {{
    padding:12px 26px; border-radius:999px; background:rgba(0,212,255,0.12);
    border:2px solid #00D4FF; color:#00D4FF; font-family:monospace; font-size:22px; font-weight:800;
  }}
  .hero {{ display:flex; flex-direction:column; gap:16px; }}
  .l1 {{ font-size:94px; font-weight:900; line-height:1.0; letter-spacing:-0.035em; color:#FFFFFF; }}
  .l2 {{
    font-size:84px; font-weight:900; line-height:1.02; letter-spacing:-0.035em;
    background:linear-gradient(90deg, #00D4FF 0%, #10B981 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
  }}
  .foot {{ display:flex; align-items:center; justify-content:space-between; }}
  .badge {{
    padding:16px 34px; border-radius:999px; background:linear-gradient(90deg, #6C3AFF, #00B4D8);
    color:#FFFFFF; font-size:26px; font-weight:800; box-shadow:0 12px 34px rgba(108,58,255,0.5);
  }}
  .url {{ font-family:monospace; font-size:28px; color:#94A3B8; font-weight:700; }}
</style></head>
<body>
  <div class="top">
    <div class="brand">
      <div class="pt"><span style="color:#00D4FF">P</span><span style="color:#A78BFA">T</span></div>
      <div class="wm">Purs<span style="color:#7C5CFF">Tech</span></div>
    </div>
    <div class="kicker">{kicker}</div>
  </div>
  <div class="hero">
    <div class="l1">{l1}</div>
    <div class="l2">{l2}</div>
  </div>
  <div class="foot">
    <div class="badge">{badge}</div>
    <div class="url">purstech.com</div>
  </div>
</body></html>
"""
