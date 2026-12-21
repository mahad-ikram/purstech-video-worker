#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Rotating All-Dark Motion Renderer
Renders:
  - Short-form native multi-aspect videos: 9x16 (1080x1920), 1x1 (1080x1080), 16x9 (1920x1080)
  - Long-form chaptered deep-dive video: 16x9 (1920x1080) with live chapter progress bar
  - Custom YouTube 1280x720 thumbnail for long-form uploads
Strictly preserves the #0A0A14 / #13131F all-dark PursTech identity and exact
PT (#6C3AFF / #00D4FF) favicon + Purs (white) / Tech (#6C3AFF) wordmark.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .style_registry import StyleTheme

BG_DARK = (10, 10, 20)
CARD_DARK = (19, 19, 31)
CARD_BORDER = (46, 46, 72)
WHITE = (248, 250, 252)
MUTED = (164, 174, 196)
VIOLET = (108, 58, 255)
CYAN = (0, 212, 255)
EMERALD = (16, 185, 129)
AMBER = (245, 158, 11)
CORAL = (255, 58, 108)

RATIO_DIMS: dict[str, tuple[int, int]] = {
    "9x16": (1080, 1920),
    "1x1": (1080, 1080),
    "16x9": (1920, 1080),
}


def _find_font(bold: bool = False) -> str | None:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    for p in candidates:
        if Path(p).exists():
            return p
    return None


_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (size, bold)
    if key not in _FONT_CACHE:
        path = _find_font(bold=bold)
        _FONT_CACHE[key] = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    return _FONT_CACHE[key]


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        bb = draw.textbbox((0, 0), test, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def draw_purstech_logo(draw: ImageDraw.ImageDraw, x: int, y: int, icon_size: int = 56) -> int:
    """Draws exact PursTech PT favicon + Purs/Tech wordmark. Returns total width."""
    r = max(10, icon_size // 5)
    draw.rounded_rectangle([x, y, x + icon_size, y + icon_size], radius=r, fill=BG_DARK, outline=CARD_BORDER, width=2)
    f_icon = get_font(int(icon_size * 0.46), bold=True)
    bb_p = draw.textbbox((0, 0), "P", font=f_icon)
    bb_t = draw.textbbox((0, 0), "T", font=f_icon)
    pw, ph = bb_p[2] - bb_p[0], bb_p[3] - bb_p[1]
    tw = bb_t[2] - bb_t[0]
    total_pt = pw + tw - 2
    tx = x + (icon_size - total_pt) // 2
    ty = y + (icon_size - ph) // 2 - int(icon_size * 0.08)
    draw.text((tx, ty), "P", font=f_icon, fill=VIOLET)
    draw.text((tx + pw - 2, ty), "T", font=f_icon, fill=CYAN)

    f_word = get_font(int(icon_size * 0.62), bold=True)
    wx = x + icon_size + int(icon_size * 0.28)
    wy = y + int(icon_size * 0.12)
    draw.text((wx, wy), "Purs", font=f_word, fill=WHITE)
    bb_purs = draw.textbbox((0, 0), "Purs", font=f_word)
    purs_w = bb_purs[2] - bb_purs[0]
    draw.text((wx + purs_w, wy), "Tech", font=f_word, fill=VIOLET)
    bb_tech = draw.textbbox((0, 0), "Tech", font=f_word)
    return icon_size + int(icon_size * 0.28) + purs_w + (bb_tech[2] - bb_tech[0])


def draw_theme_background(draw: ImageDraw.ImageDraw, w: int, h: int, theme: StyleTheme, t: float) -> None:
    draw.rectangle([0, 0, w, h], fill=BG_DARK)
    pr, pg, pb = theme.primary
    sr, sg, sb = theme.secondary
    pat = theme.bg_pattern

    if pat == "cad_grid":
        step = 72
        for x in range(0, w, step):
            draw.line([(x, 0), (x, h)], fill=(18, 22, 38), width=1)
        for y in range(0, h, step):
            draw.line([(0, y), (w, y)], fill=(18, 22, 38), width=1)
    elif pat == "radar_rings":
        cx, cy = w // 2, h // 2
        pulse = (t * 28.0) % 140
        for i in range(6):
            rad = int(120 + i * 140 + pulse)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(18, 30, 44), width=2)
    elif pat == "scan_beams":
        beam_y = int((math.sin(t * 0.85) * 0.5 + 0.5) * h)
        draw.rectangle([0, beam_y - 3, w, beam_y + 3], fill=(pr // 3, pg // 3, pb // 3))
        for y in range(0, h, 96):
            draw.line([(0, y), (w, y)], fill=(16, 16, 30), width=1)
    elif pat == "ledger_lines":
        for y in range(80, h, 64):
            draw.line([(0, y), (w, y)], fill=(17, 24, 34), width=1)
    elif pat == "hex_mesh":
        step = 84
        for y in range(0, h, step):
            off = (step // 2) if ((y // step) % 2 == 1) else 0
            for x in range(off, w, step):
                draw.regular_polygon((x, y, 16), n_sides=6, outline=(18, 28, 42))
    else:
        step = 64
        for y in range(32, h, step):
            for x in range(32, w, step):
                draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(26, 30, 48))

    # Corner subtle brand glow dots/arcs
    draw.rectangle([0, 0, w, 6], fill=theme.primary)
    draw.rectangle([0, 0, w // 3, 6], fill=(sr, sg, sb))


def draw_hero_mechanic(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    theme: StyleTheme,
    t: float,
    prog: float,
) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=CARD_DARK, outline=theme.primary, width=3)

    m = theme.hero_mechanic
    if m == "laser_wipe":
        split_x = int(x0 + 40 + (bw - 80) * (0.15 + 0.7 * (math.sin(t * 1.4) * 0.5 + 0.5)))
        draw.rounded_rectangle([x0 + 36, y0 + 40, split_x, y1 - 40], radius=16, fill=(38, 28, 56))
        draw.rounded_rectangle([split_x, y0 + 40, x1 - 36, y1 - 40], radius=16, fill=(14, 34, 42))
        draw.line([(split_x, y0 + 28), (split_x, y1 - 28)], fill=CYAN, width=5)
        draw.ellipse([split_x - 10, cy - 10, split_x + 10, cy + 10], fill=WHITE, outline=CYAN, width=3)
    elif m == "radial_vault":
        rad = min(bw, bh) // 3
        draw.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=0, end=360, fill=CARD_BORDER, width=14)
        ang = int(ease_out_cubic(prog) * 325)
        draw.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=-90, end=-90 + ang, fill=theme.primary, width=16)
        pct = int(ease_out_cubic(prog) * 86)
        f_big = get_font(max(36, rad // 2), bold=True)
        txt = f"-{pct}%"
        bb = draw.textbbox((0, 0), txt, font=f_big)
        draw.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 8), txt, font=f_big, fill=WHITE)
    elif m == "qr_scanner":
        sz = min(bw, bh) - 110
        qx, qy = cx - sz // 2, cy - sz // 2
        cells = 7
        cw = sz // cells
        for r in range(cells):
            for c in range(cells):
                is_finder = (r < 2 and c < 2) or (r < 2 and c >= cells - 2) or (r >= cells - 2 and c < 2)
                if is_finder or ((r * 3 + c * 5) % 2 == 0):
                    draw.rounded_rectangle(
                        [qx + c * cw + 3, qy + r * cw + 3, qx + (c + 1) * cw - 3, qy + (r + 1) * cw - 3],
                        radius=4,
                        fill=WHITE,
                    )
        scan_y = int(qy + (math.sin(t * 2.1) * 0.5 + 0.5) * sz)
        draw.rectangle([qx - 18, scan_y - 3, qx + sz + 18, scan_y + 3], fill=CYAN)
    elif m == "fold_3d":
        ang = math.radians(24 + math.sin(t * 1.1) * 14)
        dx = int(min(bw, bh) * 0.24)
        dy = int(min(bw, bh) * 0.16)
        lift = int(math.sin(ang) * dy * 0.9)
        front = [(cx - dx, cy), (cx + dx, cy), (cx + dx, cy + dy), (cx - dx, cy + dy)]
        top = [(cx - dx, cy), (cx + dx, cy), (cx + dx - lift, cy - dy + 16), (cx - dx + lift, cy - dy + 16)]
        side = [(cx + dx, cy), (cx + dx + 42, cy - 28), (cx + dx + 42, cy + dy - 28), (cx + dx, cy + dy)]
        draw.polygon(front, fill=(24, 34, 58), outline=CYAN, width=3)
        draw.polygon(top, fill=(38, 28, 72), outline=AMBER, width=3)
        draw.polygon(side, fill=(18, 52, 62), outline=CYAN, width=3)
    elif m == "kpi_ramp":
        n_bars = 6
        gap = 20
        bar_w = (bw - 120 - gap * (n_bars - 1)) // n_bars
        base_y = y1 - 44
        for i in range(n_bars):
            target = (0.28 + 0.13 * i) * (bh - 90)
            cur_h = int(target * ease_out_cubic(min(1.0, prog * 1.4 - i * 0.08)))
            bx0 = x0 + 60 + i * (bar_w + gap)
            col = theme.primary if i == n_bars - 1 else theme.accent
            draw.rounded_rectangle([bx0, base_y - max(8, cur_h), bx0 + bar_w, base_y], radius=8, fill=col)
    else:
        # Biometric frame / terminal diff / score meter
        pad = 54
        draw.rounded_rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], radius=18, outline=theme.secondary, width=3)
        for i in range(3):
            lw = int((bw - pad * 2 - 60) * (0.45 + 0.2 * i) * ease_out_cubic(prog))
            ly = y0 + pad + 42 + i * 48
            draw.rounded_rectangle([x0 + pad + 28, ly, x0 + pad + 28 + max(24, lw), ly + 22], radius=8, fill=theme.primary if i == 0 else CARD_BORDER)
        # Check badge
        draw.ellipse([x1 - pad - 44, y0 + pad - 22, x1 - pad + 18, y0 + pad + 40], fill=EMERALD)
        draw.text((x1 - pad - 24, y0 + pad - 10), "✓", font=get_font(34, bold=True), fill=BG_DARK)


def draw_cursor_cta(
    draw: ImageDraw.ImageDraw,
    w: int,
    h: int,
    cta_headline: str,
    cta_button: str,
    theme: StyleTheme,
    local_t: float,
) -> None:
    is_tall = h > w
    btn_w = int(w * (0.72 if is_tall else 0.36))
    btn_h = 92
    bx0 = (w - btn_w) // 2
    by0 = int(h * (0.56 if is_tall else 0.58))

    f_head = get_font(56 if is_tall else 64, bold=True)
    lines = wrap_lines(draw, cta_headline, f_head, int(w * 0.84))
    y_txt = by0 - 110 - len(lines) * 62
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=f_head)
        draw.text(((w - (bb[2] - bb[0])) // 2, y_txt), ln, font=f_head, fill=WHITE)
        y_txt += 66

    # Button pulse on click
    clicked = local_t > 1.35
    scale_pad = 6 if (1.28 <= local_t <= 1.50) else 0
    fill_col = EMERALD if clicked else theme.primary
    draw.rounded_rectangle(
        [bx0 - scale_pad, by0 - scale_pad, bx0 + btn_w + scale_pad, by0 + btn_h + scale_pad],
        radius=46,
        fill=fill_col,
        outline=WHITE,
        width=3,
    )
    f_btn = get_font(34 if is_tall else 32, bold=True)
    btxt = "OPENING PURSTECH.COM..." if clicked else cta_button.upper()
    bb = draw.textbbox((0, 0), btxt, font=f_btn)
    draw.text(((w - (bb[2] - bb[0])) // 2, by0 + (btn_h - (bb[3] - bb[1])) // 2 - 4), btxt, font=f_btn, fill=WHITE)

    # Ripple rings after click
    if clicked:
        rt = min(1.0, (local_t - 1.35) / 1.1)
        rp = int(20 + rt * 110)
        draw.rounded_rectangle(
            [bx0 - rp // 2, by0 - rp // 3, bx0 + btn_w + rp // 2, by0 + btn_h + rp // 3],
            radius=56,
            outline=CYAN,
            width=3,
        )

    # Animated mouse pointer
    move_p = ease_out_cubic(min(1.0, local_t / 1.15))
    cur_x = int(bx0 + btn_w + 150 - move_p * (btn_w * 0.42 + 120))
    cur_y = int(by0 + btn_h + 150 - move_p * (btn_h * 0.48 + 120))
    pts = [(cur_x, cur_y), (cur_x, cur_y + 44), (cur_x + 12, cur_y + 33), (cur_x + 28, cur_y + 48), (cur_x + 35, cur_y + 41), (cur_x + 20, cur_y + 26), (cur_x + 34, cur_y + 24)]
    draw.polygon(pts, fill=WHITE, outline=BG_DARK)

    f_url = get_font(30, bold=True)
    url_txt = "https://www.purstech.com"
    ubb = draw.textbbox((0, 0), url_txt, font=f_url)
    draw.text(((w - (ubb[2] - ubb[0])) // 2, by0 + btn_h + 44), url_txt, font=f_url, fill=CYAN)


def _render_short_frame(
    ratio: str,
    t: float,
    duration: float,
    tool_name: str,
    script_pkg: dict[str, Any],
    theme: StyleTheme,
) -> Image.Image:
    w, h = RATIO_DIMS[ratio]
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    draw_theme_background(draw, w, h, theme, t)

    margin = 64 if ratio != "1x1" else 56
    draw_purstech_logo(draw, margin, 48, icon_size=54)

    # Top-right badge
    f_badge = get_font(22, bold=True)
    badge = theme.tagline_badge
    bb = draw.textbbox((0, 0), badge, font=f_badge)
    bw_px = (bb[2] - bb[0]) + 34
    draw.rounded_rectangle([w - margin - bw_px, 56, w - margin, 98], radius=21, fill=CARD_DARK, outline=theme.primary, width=2)
    draw.text((w - margin - bw_px + 17, 65), badge, font=f_badge, fill=theme.primary)

    frac = t / max(1.0, duration)
    if frac >= 0.78:
        local_t = t - duration * 0.78
        draw_cursor_cta(draw, w, h, script_pkg.get("cta_headline", f"Try {tool_name} Free"), script_pkg.get("cta_button", "Try Free Now"), theme, local_t)
    else:
        is_tall = h > w
        is_wide = w > h
        headline = script_pkg.get("hook_headline", tool_name)
        sub = script_pkg.get("hook_sub", "")
        if frac < 0.28:
            phase_label = "DAILY PROBLEM"
            phase_col = CORAL
            bullets = script_pkg.get("problem_bullets", [])[:3]
        elif frac < 0.56:
            phase_label = f"THE FIX · {tool_name.upper()}"
            phase_col = theme.primary
            bullets = script_pkg.get("solution_steps", [])[:3]
        else:
            phase_label = "WHY PURSTECH"
            phase_col = EMERALD
            bullets = script_pkg.get("proof_badges", [])[:3]

        f_pill = get_font(24, bold=True)
        draw.text((margin, 148), phase_label, font=f_pill, fill=phase_col)

        f_h1 = get_font(62 if is_tall else (54 if is_wide else 50), bold=True)
        text_max_w = int(w * 0.44) if is_wide else (w - margin * 2)
        h_lines = wrap_lines(draw, headline, f_h1, text_max_w)[:3]
        hy = 192
        for ln in h_lines:
            draw.text((margin, hy), ln, font=f_h1, fill=WHITE)
            hy += int(f_h1.size * 1.15) if hasattr(f_h1, "size") else 64

        f_sub = get_font(28 if not is_wide else 30, bold=False)
        for ln in wrap_lines(draw, sub, f_sub, text_max_w)[:2]:
            draw.text((margin, hy + 12), ln, font=f_sub, fill=MUTED)
            hy += 38

        # Bullet cards
        by = hy + 44
        for idx, b in enumerate(bullets):
            draw.rounded_rectangle([margin, by, margin + text_max_w, by + 68], radius=16, fill=CARD_DARK, outline=CARD_BORDER, width=2)
            draw.ellipse([margin + 20, by + 22, margin + 44, by + 46], fill=phase_col)
            draw.text((margin + 60, by + 18), str(b)[:48], font=get_font(26, bold=True), fill=WHITE)
            by += 86

        # Hero visual panel
        if is_wide:
            hero_box = (int(w * 0.52), 164, w - margin, h - 120)
        elif is_tall:
            hero_box = (margin, int(h * 0.52), w - margin, h - 140)
        else:
            hero_box = (margin, int(h * 0.62), w - margin, h - 92)
        draw_hero_mechanic(draw, hero_box, theme, t, min(1.0, frac / 0.75))

    # Bottom progress bar
    bar_y = h - 14
    draw.rectangle([0, bar_y, w, h], fill=(24, 24, 40))
    draw.rectangle([0, bar_y, int(w * min(1.0, frac)), h], fill=theme.primary)
    return img


def _render_long_frame(
    t: float,
    duration: float,
    tool_name: str,
    script_pkg: dict[str, Any],
    theme: StyleTheme,
) -> Image.Image:
    w, h = RATIO_DIMS["16x9"]
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    draw_theme_background(draw, w, h, theme, t)

    margin = 76
    draw_purstech_logo(draw, margin, 44, icon_size=52)

    chapters = script_pkg.get("chapters", [])
    n_ch = max(1, len(chapters))
    ch_dur = duration / n_ch
    ch_idx = min(n_ch - 1, int(t / ch_dur))
    ch = chapters[ch_idx] if chapters else {"title": tool_name, "badge": "DEMO", "bullets": [], "visual_note": ""}
    local_t = t - ch_idx * ch_dur
    ch_prog = min(1.0, local_t / max(1.0, ch_dur))

    # Chapter indicator pill
    ch_label = f"CHAPTER {ch_idx + 1}/{n_ch} · {ch.get('badge', 'DEMO')}"
    f_pill = get_font(24, bold=True)
    pbb = draw.textbbox((0, 0), ch_label, font=f_pill)
    pw = (pbb[2] - pbb[0]) + 36
    draw.rounded_rectangle([w - margin - pw, 50, w - margin, 94], radius=22, fill=CARD_DARK, outline=theme.primary, width=2)
    draw.text((w - margin - pw + 18, 59), ch_label, font=f_pill, fill=theme.primary)

    if ch_idx == n_ch - 1 and ch_prog > 0.45:
        draw_cursor_cta(draw, w, h, script_pkg.get("cta_headline", f"Try {tool_name} Free"), script_pkg.get("cta_button", "Open on PursTech.com"), theme, (ch_prog - 0.45) * ch_dur)
    else:
        col_w = int(w * 0.44)
        f_title = get_font(56, bold=True)
        y = 178
        for ln in wrap_lines(draw, ch.get("title", tool_name), f_title, col_w)[:3]:
            draw.text((margin, y), ln, font=f_title, fill=WHITE)
            y += 66

        note = ch.get("visual_note", "")
        if note:
            draw.text((margin, y + 10), note[:56], font=get_font(28, bold=False), fill=CYAN)
            y += 58

        y += 28
        for b in ch.get("bullets", [])[:4]:
            draw.rounded_rectangle([margin, y, margin + col_w, y + 76], radius=16, fill=CARD_DARK, outline=CARD_BORDER, width=2)
            draw.ellipse([margin + 22, y + 26, margin + 46, y + 50], fill=theme.primary)
            draw.text((margin + 64, y + 22), str(b)[:52], font=get_font(26, bold=True), fill=WHITE)
            y += 96

        hero_box = (int(w * 0.52), 162, w - margin, h - 140)
        draw_hero_mechanic(draw, hero_box, theme, t, ch_prog)

    # Segmented chapter progress bar
    seg_y = h - 62
    seg_gap = 10
    total_bar_w = w - margin * 2
    seg_w = (total_bar_w - seg_gap * (n_ch - 1)) // n_ch
    for i in range(n_ch):
        sx0 = margin + i * (seg_w + seg_gap)
        draw.rounded_rectangle([sx0, seg_y, sx0 + seg_w, seg_y + 12], radius=6, fill=(30, 32, 50))
        fill_w = seg_w if i < ch_idx else (int(seg_w * ch_prog) if i == ch_idx else 0)
        if fill_w > 0:
            draw.rounded_rectangle([sx0, seg_y, sx0 + fill_w, seg_y + 12], radius=6, fill=theme.primary)
        short_lbl = f"{i+1}. {chapters[i].get('badge', '')}"[:16] if chapters else ""
        draw.text((sx0, seg_y + 18), short_lbl, font=get_font(18, bold=(i == ch_idx)), fill=WHITE if i == ch_idx else MUTED)

    return img


def _encode_frames_to_mp4(
    frame_fn,
    audio_wav: Path,
    out_mp4: Path,
    width: int,
    height: int,
    duration: float,
    fps: int = 24,
    long_form: bool = False,
) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(round(duration * fps)))
    v_rate = ["-crf", "24", "-maxrate", "4M", "-bufsize", "8M"] if long_form else ["-crf", "22"]
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_wav),
        "-c:v", "libx264",
        "-preset", "veryfast",
        *v_rate,
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(total_frames):
            img = frame_fn(i / float(fps))
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
    err_tail = (proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else "")[-400:]
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed for {out_mp4.name} (exit {rc}): {err_tail}")
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[RENDER OK] {out_mp4.name} ({width}x{height}, {duration:.1f}s, {size_mb:.2f} MB)")
    return out_mp4


def render_spotlight_outputs(
    out_dir: Path,
    tool_slug: str,
    tool_name: str,
    script_pkg: dict[str, Any],
    mixed_audio_wav: Path,
    duration: float,
    theme: StyleTheme,
    video_format: str = "short",
    ratios: list[str] | None = None,
    fps: int = 24,
) -> dict[str, Path]:
    """Renders requested MP4 formats (short: 9x16/1x1/16x9, long: 16x9) and returns ratio->Path map."""
    outputs: dict[str, Path] = {}
    if video_format == "long":
        w, h = RATIO_DIMS["16x9"]
        out_mp4 = out_dir / f"PursTech_{tool_slug}_LongForm_16x9.mp4"
        _encode_frames_to_mp4(
            lambda t: _render_long_frame(t, duration, tool_name, script_pkg, theme),
            mixed_audio_wav,
            out_mp4,
            w, h, duration, fps=fps, long_form=True,
        )
        outputs["16x9"] = out_mp4
        return outputs

    for r in (ratios or ["9x16", "1x1", "16x9"]):
        if r not in RATIO_DIMS:
            continue
        w, h = RATIO_DIMS[r]
        out_mp4 = out_dir / f"PursTech_{tool_slug}_{r}.mp4"
        _encode_frames_to_mp4(
            lambda t, rr=r: _render_short_frame(rr, t, duration, tool_name, script_pkg, theme),
            mixed_audio_wav,
            out_mp4,
            w, h, duration, fps=fps,
        )
        outputs[r] = out_mp4
    return outputs


def render_youtube_thumbnail(
    out_jpg: Path,
    tool_name: str,
    script_pkg: dict[str, Any],
    theme: StyleTheme,
) -> Path:
    """Renders a crisp 1280x720 high-contrast dark YouTube thumbnail."""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    draw_theme_background(draw, w, h, theme, 1.4)

    draw_purstech_logo(draw, 54, 42, icon_size=52)

    badge = script_pkg.get("thumbnail_badge", "FREE BROWSER TOOL")
    f_b = get_font(26, bold=True)
    bb = draw.textbbox((0, 0), badge, font=f_b)
    bw_px = (bb[2] - bb[0]) + 40
    draw.rounded_rectangle([54, 152, 54 + bw_px, 206], radius=27, fill=theme.primary)
    draw.text((74, 164), badge, font=f_b, fill=WHITE)

    title = script_pkg.get("thumbnail_title") or tool_name.upper()
    f_t = get_font(78, bold=True)
    y = 240
    for ln in wrap_lines(draw, title, f_t, 640)[:3]:
        draw.text((54, y), ln, font=f_t, fill=WHITE)
        y += 88

    draw.text((54, h - 88), "100% Free · No Sign-Up · purstech.com", font=get_font(28, bold=True), fill=CYAN)

    draw_hero_mechanic(draw, (740, 120, w - 54, h - 100), theme, 1.8, 0.85)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_jpg), quality=92)
    print(f"[THUMB OK] {out_jpg.name} (1280x720)")
    return out_jpg
