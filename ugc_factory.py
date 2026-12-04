#!/usr/bin/env python3
"""
PursTech OS — Creative & UGC Marketing Department (Agency Studio v5.0)
Motion-Design Grade Video Factory ($0.00/mo):
  - Retina 2x Playwright live interactive tool capture (strips cookies, ads, & floating chat widgets)
  - Sleek macOS/Arc browser mockup chrome (zero badge overlap with tool UI) + animated cursor & click ripples
  - 4-Beat motion-design composition with 0.25s smooth crossfade transitions & spring easing
  - True CapCut/Hormozi kinetic captions (no boxy border, thick black stroke, active-word pop highlight)
  - 120 BPM copyright-free SaaS tech beat + transition whoosh & UI click SFX ducked under broadcast VO
  - Dual-format render (9:16 1080x1920 @ 30fps + 2:3 1000x1500 @ 24fps) + ffprobe QA gate
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave
from typing import Any

import edge_tts
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

SITE_BASE = "https://www.purstech.com"
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

DEFAULT_SLUGS = [
    "youtube-thumbnail-downloader",
    "ai-video-script-generator",
    "typing-speed-test",
    "ai-code-reviewer",
    "pdf-to-word-converter",
    "image-compressor",
    "invoice-generator",
    "qr-code-generator",
    "json-formatter",
    "color-palette-generator",
]


def sb_headers(content_type: str = "application/json") -> dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": content_type,
        "Prefer": "return=representation",
    }


def sb_post(table: str, payload: dict[str, Any], on_conflict: str | None = None) -> dict[str, Any] | None:
    if not (SUPABASE_URL and SUPABASE_KEY):
        return None
    try:
        url = f"{SUPABASE_URL}/rest/v1/{table}"
        hdrs = sb_headers()
        if on_conflict:
            url += f"?on_conflict={on_conflict}"
            hdrs["Prefer"] = "resolution=merge-duplicates,return=representation"
        r = requests.post(url, headers=hdrs, json=payload, timeout=20)
        if r.ok:
            data = r.json()
            return data[0] if isinstance(data, list) and data else data
        print(f"[ERROR] Supabase POST {table} -> HTTP {r.status_code}: {r.text[:300]}")
    except Exception as e:
        print(f"[WARN] Supabase POST {table}: {e}")
    return None


def log_quota(provider: str, model: str, units: int = 1):
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    try:
        r = requests.get(
            f"{SUPABASE_URL}/rest/v1/api_quota_ledger?provider=eq.{provider}&model_or_endpoint=eq.{model}&select=id,used_today",
            headers=sb_headers(),
            timeout=10,
        )
        rows = r.json() if r.ok else []
        if rows:
            requests.patch(
                f"{SUPABASE_URL}/rest/v1/api_quota_ledger?id=eq.{rows[0]['id']}",
                headers=sb_headers(),
                json={"used_today": int(rows[0].get("used_today", 0)) + units},
                timeout=10,
            )
    except Exception:
        pass


def pick_next_slug(requested_slug: str) -> str:
    if requested_slug and requested_slug.strip():
        return requested_slug.strip().lower()
    used: set[str] = set()
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            r = requests.get(
                f"{SUPABASE_URL}/rest/v1/ugc_video_queue?select=tool_slug&order=created_at.desc&limit=50",
                headers=sb_headers(),
                timeout=15,
            )
            if r.ok:
                used = {row.get("tool_slug", "") for row in r.json()}
        except Exception:
            pass
    for s in DEFAULT_SLUGS:
        if s not in used:
            return s
    return DEFAULT_SLUGS[dt.datetime.now(dt.timezone.utc).timetuple().tm_yday % len(DEFAULT_SLUGS)]


def generate_agency_script(slug: str) -> dict[str, Any]:
    """Generates a tight, tool-specific agency UGC script + kinetic hook lines."""
    tool_name = slug.replace("-", " ").title()
    short_words = tool_name.split()
    h1_fb = " ".join(short_words[:2]).upper() if len(short_words) >= 2 else "FREE BROWSER"
    h2_fb = (" ".join(short_words[2:4]).upper() if len(short_words) > 2 else "IN 1 CLICK")

    fallback = {
        "hook_kicker": "STOP PAYING FOR SUBSCRIPTIONS",
        "hook_line1": h1_fb,
        "hook_line2": h2_fb,
        "narration": (
            f"Stop wasting time on sketchy sites for a {tool_name}. "
            f"PursTech runs right inside your browser with zero installs and zero watermarks. "
            f"Just open the tool, drop in your input, and get instant studio-grade results in one click. "
            f"Everything stays one hundred percent private on your device. "
            f"Try {tool_name} and seventy other free tools right now at PursTech dot com."
        ),
        "bullets": ["Instant 1-Click Results", "100% Private In-Browser", "Zero Login or Watermarks"],
        "title": f"Free {tool_name} Online (No Login) | PursTech",
        "caption": f"Stop paying for {tool_name} tools. Try it free at {SITE_BASE}/tools/{slug} #purstech #freetools #productivity #webtools",
    }

    prompt = (
        f"You are a senior SaaS motion-graphics creative director writing a high-retention 20-second vertical promo reel "
        f"for the free browser tool '{tool_name}' on PursTech ({SITE_BASE}/tools/{slug}). "
        f"Return STRICT JSON ONLY with keys:\n"
        f"- hook_kicker: 3-4 punchy uppercase words (e.g. 'STOP USING SKETCHY SITES')\n"
        f"- hook_line1: 2-3 bold uppercase words SPECIFIC to '{tool_name}'\n"
        f"- hook_line2: 2-3 bold uppercase words completing the punchline (e.g. 'IN 1 CLICK', '100% FREE')\n"
        f"- narration: 48-58 spoken words, natural energetic SaaS creator tone, zero emojis, zero URLs (say 'PursTech dot com' at the end)\n"
        f"- bullets: array of EXACTLY 3 ultra-punchy benefits (3-4 words each, specific to '{tool_name}')\n"
        f"- title: catchy YouTube Shorts title <= 72 chars\n"
        f"- caption: engaging social caption with {SITE_BASE}/tools/{slug} and 4 hashtags\n"
    )

    for prov in ("groq", "gemini"):
        try:
            if prov == "groq" and GROQ_API_KEY:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": "openai/gpt-oss-120b",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.45,
                        "response_format": {"type": "json_object"},
                    },
                    timeout=25,
                )
                if r.ok:
                    log_quota("groq", "openai/gpt-oss-120b", 1)
                    data = json.loads(r.json()["choices"][0]["message"]["content"])
                    return {**fallback, **data}
            elif prov == "gemini" and GEMINI_API_KEY:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=25,
                )
                if r.ok:
                    log_quota("gemini", "gemini-3.8-flash", 1)
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    m = re.search(r"\{[\s\S]*\}", raw)
                    if m:
                        return {**fallback, **json.loads(m.group(0))}
        except Exception as e:
            print(f"[WARN] {prov} script fallback: {e}")

    return fallback


async def synthesize_tts_with_word_timings(text: str, out_mp3: str) -> list[dict]:
    """Synthesizes crisp agency voiceover and captures exact word timestamps."""
    comm = edge_tts.Communicate(text, voice="en-US-AndrewNeural", rate="+8%", boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append({"word": chunk["text"], "start": start_s, "end": start_s + dur_s})
    return words


def ensure_word_timings(words: list[dict], narration: str, voice_dur: float) -> list[dict]:
    """Guarantees synced kinetic captions even if edge-tts omits WordBoundary events."""
    if len(words) >= 5:
        return words
    tokens = [w for w in narration.split() if w.strip()]
    if not tokens:
        return []
    usable = max(2.0, voice_dur - 0.35)
    total_chars = sum(max(2, len(t)) for t in tokens)
    cur = 0.15
    out = []
    for tok in tokens:
        w_dur = usable * (max(2, len(tok)) / total_chars)
        out.append({"word": tok, "start": cur, "end": cur + w_dur})
        cur += w_dur
    return out


def make_studio_beat_and_sfx(dur_sec: float, beat_times: list[float], click_times: list[float], out_wav: str, sr: int = 44100):
    """Synthesizes a 120 BPM copyright-free SaaS tech groove + transition whooshes & UI clicks."""
    n = int(dur_sec * sr)
    t = np.linspace(0, dur_sec, n, endpoint=False)
    rng = np.random.default_rng(77)

    # 1. Warm ambient SaaS chord progression (Am -> F -> C -> G, 2s per bar)
    chords = [
        (220.00, 261.63, 329.63),  # Am
        (174.61, 220.00, 261.63),  # F
        (196.00, 261.63, 329.63),  # C/G
        (196.00, 246.94, 293.66),  # G
    ]
    pad = np.zeros(n, dtype=np.float64)
    bar_s = 2.0
    for idx in range(int(math.ceil(dur_sec / bar_s))):
        i0 = int(idx * bar_s * sr)
        i1 = min(n, int((idx + 1) * bar_s * sr))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1]
        local_env = np.minimum(1.0, np.minimum((seg_t - seg_t[0]) / 0.18, (seg_t[-1] - seg_t + 1e-4) / 0.25))
        f1, f2, f3 = chords[idx % len(chords)]
        chord_wave = (
            0.032 * np.sin(2 * math.pi * f1 * seg_t)
            + 0.022 * np.sin(2 * math.pi * f2 * seg_t)
            + 0.016 * np.sin(2 * math.pi * f3 * seg_t)
            + 0.018 * np.sin(2 * math.pi * (f1 * 0.5) * seg_t)
        )
        pad[i0:i1] += chord_wave * local_env

    # 2. Modern 120 BPM soft sub-kick + subtle crisp hi-hat tick
    beat_len = 0.5  # 120 BPM
    perc = np.zeros(n, dtype=np.float64)
    num_beats = int(dur_sec / beat_len)
    for b in range(num_beats):
        # Soft punchy sub-kick on every quarter note
        k0 = int(b * beat_len * sr)
        k_len = int(0.14 * sr)
        if k0 + k_len < n:
            kt = np.linspace(0, 0.14, k_len)
            freq_sweep = 115.0 * np.exp(-kt * 28.0) + 46.0
            kick = 0.095 * np.sin(2 * math.pi * freq_sweep * kt) * np.exp(-kt * 22.0)
            perc[k0:k0 + k_len] += kick
        # Subtle muted hi-hat tick on off-beat eighth note
        h0 = int((b + 0.5) * beat_len * sr)
        h_len = int(0.035 * sr)
        if h0 + h_len < n:
            ht = np.linspace(0, 0.035, h_len)
            hat = rng.normal(0, 0.018, h_len) * np.exp(-ht * 95.0)
            # High-pass feel via simple first-difference
            hat = np.diff(hat, prepend=0.0)
            perc[h0:h0 + h_len] += hat

    # 3. Crisp filtered whoosh SFX at scene transitions
    sfx = np.zeros(n, dtype=np.float64)
    for bt in beat_times:
        i0 = int(max(0.0, bt - 0.12) * sr)
        w_len = int(0.32 * sr)
        if 0 <= i0 < n - w_len:
            wt = np.linspace(0, 0.32, w_len)
            env = np.sin(math.pi * wt / 0.32) ** 2
            raw_n = rng.normal(0, 0.055, w_len)
            # Smooth low-mid swoosh via moving average
            kernel = np.ones(12) / 12.0
            swoosh = np.convolve(raw_n, kernel, mode="same") * env
            sub_hit = 0.08 * np.sin(2 * math.pi * (140.0 * np.exp(-wt * 10.0) + 55.0) * wt) * env
            sfx[i0:i0 + w_len] += swoosh + sub_hit

    # 4. Crisp subtle UI mouse click pops during live browser demo
    for ct in click_times:
        i0 = int(ct * sr)
        c_len = int(0.045 * sr)
        if 0 <= i0 < n - c_len:
            ct_arr = np.linspace(0, 0.045, c_len)
            click = 0.12 * np.sin(2 * math.pi * 1150.0 * ct_arr) * np.exp(-ct_arr * 120.0)
            sfx[i0:i0 + c_len] += click

    mix = pad + perc + sfx
    fade = np.minimum(1.0, np.minimum(t / 0.35, np.maximum(0.0, (dur_sec - t) / 0.85)))
    samples = np.int16(np.clip(mix * fade, -0.95, 0.95) * 32767)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        text=True,
    ).strip()
    return float(out)


def ffprobe_qa(path: str, min_w: int, min_h: int) -> bool:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,duration", "-of", "json", path],
            text=True,
        )
        info = json.loads(out)["streams"][0]
        w, h, dur = int(info["width"]), int(info["height"]), float(info.get("duration") or 0)
        ok = (w >= min_w and h >= min_h and dur >= 4.0 and os.path.getsize(path) > 100_000)
        print(f"ffprobe QA [{os.path.basename(path)}]: {w}x{h}, {dur:.1f}s -> {'PASS' if ok else 'FAIL'}")
        return ok
    except Exception as e:
        print(f"ffprobe QA error: {e}")
        return False


def capture_live_interactive_frames(slug: str, out_dir: str, num_frames: int = 30) -> list[str]:
    """Captures Retina 2x live interactive tool frames with cookies, ads, and floating widgets stripped."""
    url = f"{SITE_BASE}/tools/{slug}"
    frames: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 620, "height": 840},
            device_scale_factor=2,
            color_scheme="dark",
        )
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(1200)

        # Strip cookie banners, ads, header nav clutter, and floating AI chat widget for pure studio demo
        page.evaluate(
            """() => {
                const selectors = [
                    '[class*="cookie"]', '[id*="cookie"]', '[aria-label*="cookie" i]',
                    '.adsbygoogle', 'ins.adsbygoogle', '[class*="consent"]',
                    'button[aria-label*="PursTech AI" i]', '[class*="floating"]',
                    'header', 'nav'
                ];
                selectors.forEach(sel => document.querySelectorAll(sel).forEach(el => el.remove()));
                document.querySelectorAll('button, div').forEach(el => {
                    const txt = (el.innerText || '').trim();
                    const st = window.getComputedStyle(el);
                    if (st.position === 'fixed' && (txt.includes('PursTech AI') || txt.includes('Cookie') || txt.includes('Accept'))) {
                        el.remove();
                    }
                });
                document.body.style.overflowX = 'hidden';
            }"""
        )
        page.wait_for_timeout(350)

        # Scroll neatly to the interactive tool workspace
        page.evaluate("window.scrollTo(0, 20)")
        page.wait_for_timeout(200)

        for i in range(num_frames):
            # Subtle interaction during mid-demo
            if i == 8:
                try:
                    inp = page.locator("textarea, input[type='text'], input[type='url']").first
                    if inp.is_visible(timeout=400):
                        inp.click(timeout=400)
                except Exception:
                    pass
            elif i == 16:
                try:
                    btn = page.locator("main button:not([disabled])").first
                    if btn.is_visible(timeout=400):
                        btn.hover(timeout=400)
                except Exception:
                    pass
            if i > 3:
                page.evaluate(f"window.scrollTo(0, {20 + int((i - 3) * 11)})")
            page.wait_for_timeout(70)
            fp = os.path.join(out_dir, f"demo_{i:02d}.png")
            page.screenshot(path=fp)
            frames.append(fp)

        browser.close()
    return frames


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fit_font(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_size: int, min_size: int = 20) -> ImageFont.FreeTypeFont:
    sz = start_size
    while sz >= min_size:
        f = load_font(sz, True)
        bbox = draw.textbbox((0, 0), text, font=f)
        if (bbox[2] - bbox[0]) <= max_w:
            return f
        sz -= 2
    return load_font(min_size, True)


def build_studio_bg_cache(w: int, h: int, steps: int = 60) -> list[Image.Image]:
    """Pre-computes 60 seamless animated dark-studio frames with subtle tech dot-grid."""
    sw, sh = w // 4, h // 4
    # Build static subtle dot-grid overlay at full res once
    grid_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grid_overlay)
    step_px = max(36, w // 22)
    for gx in range(step_px // 2, w, step_px):
        for gy in range(step_px // 2, h, step_px):
            gdraw.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(148, 163, 184, 24))

    cache = []
    for i in range(steps):
        phase = (2.0 * math.pi * i) / steps
        small = Image.new("RGB", (sw, sh), (7, 9, 18))
        sd = ImageDraw.Draw(small)
        gx1 = int(sw * (0.28 + 0.12 * math.sin(phase)))
        gy1 = int(sh * (0.18 + 0.06 * math.cos(phase)))
        r1 = int(sw * 0.62)
        sd.ellipse([gx1 - r1, gy1 - r1, gx1 + r1, gy1 + r1], fill=(56, 28, 135))

        gx2 = int(sw * (0.76 + 0.10 * math.cos(phase)))
        gy2 = int(sh * (0.78 + 0.06 * math.sin(phase)))
        r2 = int(sw * 0.56)
        sd.ellipse([gx2 - r2, gy2 - r2, gx2 + r2, gy2 + r2], fill=(0, 88, 130))

        small = small.filter(ImageFilter.GaussianBlur(radius=max(16, sw // 6)))
        full = small.resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")
        full = Image.alpha_composite(full, grid_overlay).convert("RGB")
        cache.append(full)
    return cache


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def draw_cursor(draw: ImageDraw.ImageDraw, cx: int, cy: int, click_prog: float | None = None):
    """Draws a crisp SaaS demo cursor with optional glowing click ripple."""
    if click_prog is not None and 0.0 <= click_prog <= 1.0:
        r = int(12 + 44 * ease_out_cubic(click_prog))
        width = max(2, int(6 * (1.0 - click_prog)))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 238, 255), width=width)
    # Clean pointer polygon with dark outline
    pts = [
        (cx, cy),
        (cx, cy + 38),
        (cx + 10, cy + 29),
        (cx + 18, cy + 43),
        (cx + 24, cy + 40),
        (cx + 16, cy + 26),
        (cx + 29, cy + 26),
    ]
    draw.polygon(pts, fill=(255, 255, 255), outline=(10, 12, 24))


def draw_viral_captions(draw: ImageDraw.ImageDraw, words: list[dict], cur_t: float, w: int, y_center: int):
    """True CapCut/Hormozi kinetic captions: NO boxy border, big bold stroked text, glowing active-word pop."""
    if not words:
        return
    active_idx = -1
    for i, wd in enumerate(words):
        if wd["start"] <= cur_t <= wd["end"] + 0.14:
            active_idx = i
            break
    if active_idx == -1:
        for i, wd in enumerate(words):
            if wd["start"] <= cur_t:
                active_idx = i
    if active_idx == -1:
        return

    chunk_start = (active_idx // 3) * 3
    chunk = words[chunk_start:chunk_start + 3]
    base_sz = int(w * 0.064)
    pop_sz = int(w * 0.072)
    font_base = load_font(base_sz, True)
    font_pop = load_font(pop_sz, True)
    stroke_w = max(5, int(w * 0.007))

    # Measure total width
    gap = int(w * 0.022)
    items = []
    total_w = 0
    for idx_in_chunk, wd in enumerate(chunk):
        txt = re.sub(r"[.,;:]+$", "", wd["word"]).upper() or wd["word"].upper()
        is_act = (chunk_start + idx_in_chunk) == active_idx
        f = font_pop if is_act else font_base
        bb = draw.textbbox((0, 0), txt, font=f, stroke_width=stroke_w)
        tw = bb[2] - bb[0]
        th = bb[3] - bb[1]
        items.append((txt, is_act, f, tw, th))
        total_w += tw
    total_w += gap * max(0, len(items) - 1)

    # Auto-shrink if chunk exceeds 90% width
    if total_w > int(w * 0.90):
        scale = int(w * 0.88) / total_w
        font_base = load_font(max(24, int(base_sz * scale)), True)
        font_pop = load_font(max(26, int(pop_sz * scale)), True)
        items = []
        total_w = 0
        for idx_in_chunk, wd in enumerate(chunk):
            txt = re.sub(r"[.,;:]+$", "", wd["word"]).upper() or wd["word"].upper()
            is_act = (chunk_start + idx_in_chunk) == active_idx
            f = font_pop if is_act else font_base
            bb = draw.textbbox((0, 0), txt, font=f, stroke_width=stroke_w)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            items.append((txt, is_act, f, tw, th))
            total_w += tw
        total_w += gap * max(0, len(items) - 1)

    x = (w - total_w) // 2
    for txt, is_act, f, tw, th in items:
        cx = x + tw // 2
        if is_act:
            # Vibrant highlight pill behind ONLY the active spoken word
            pad_x, pad_y = 16, 10
            draw.rounded_rectangle(
                [x - pad_x, y_center - th // 2 - pad_y, x + tw + pad_x, y_center + th // 2 + pad_y],
                radius=16,
                fill=(108, 58, 255),
            )
            # Drop shadow + bright electric yellow active word
            draw.text((cx + 3, y_center + 4), txt, fill=(0, 0, 0), font=f, anchor="mm")
            draw.text((cx, y_center), txt, fill=(255, 236, 61), font=f, anchor="mm", stroke_width=stroke_w, stroke_fill=(10, 10, 22))
        else:
            draw.text((cx + 3, y_center + 4), txt, fill=(0, 0, 0), font=f, anchor="mm")
            draw.text((cx, y_center), txt, fill=(255, 255, 255), font=f, anchor="mm", stroke_width=stroke_w, stroke_fill=(10, 10, 22))
        x += tw + gap


def render_beat_frame(
    beat_id: int,
    local_t: float,
    beat_dur: float,
    base_bg: Image.Image,
    pre_demos: list[Image.Image],
    script: dict,
    slug: str,
    w: int,
    h: int,
    bf: ImageFont.FreeTypeFont,
    chrome_f: ImageFont.FreeTypeFont,
    click_local_times: list[float],
) -> Image.Image:
    """Renders a single beat frame cleanly so beats can be crossfaded smoothly."""
    img = base_bg.copy()
    draw = ImageDraw.Draw(img)
    pad = int(w * 0.055)
    url_display = f"purstech.com/tools/{slug}"
    bullets = script.get("bullets") or ["Instant 1-Click Results", "100% Private In-Browser", "Zero Login or Watermarks"]

    # Top sleek studio header pill
    hdr_txt = "PURSTECH.COM  •  70+ FREE BROWSER TOOLS"
    h_bb = draw.textbbox((0, 0), hdr_txt, font=bf)
    hw = h_bb[2] - h_bb[0]
    draw.rounded_rectangle(
        [(w - hw) // 2 - 24, int(h * 0.032), (w + hw) // 2 + 24, int(h * 0.068)],
        radius=20,
        fill=(18, 22, 42),
        outline=(79, 70, 229),
        width=2,
    )
    draw.text((w // 2, int(h * 0.050)), hdr_txt, fill=(196, 181, 253), font=bf, anchor="mm")

    if beat_id == 1:
        # BEAT 1: Kinetic Typography Hook (No boxy border, massive typography + spring overshoot)
        p1 = ease_out_back(local_t / 0.38)
        p2 = ease_out_back(max(0.0, local_t - 0.14) / 0.40)
        kicker = (script.get("hook_kicker") or "STOP PAYING FOR SUBSCRIPTIONS").upper()
        l1 = (script.get("hook_line1") or "FREE BROWSER").upper()
        l2 = (script.get("hook_line2") or "IN 1 CLICK").upper()

        # Red/rose urgency kicker pill
        kf = fit_font(draw, kicker, int(w * 0.78), int(w * 0.038))
        kbb = draw.textbbox((0, 0), kicker, font=kf)
        kw = kbb[2] - kbb[0]
        ky = int(h * 0.29) + int((1.0 - p1) * 40)
        draw.rounded_rectangle([(w - kw) // 2 - 26, ky - 26, (w + kw) // 2 + 26, ky + 26], radius=24, fill=(225, 29, 72))
        draw.text((w // 2, ky), kicker, fill=(255, 255, 255), font=kf, anchor="mm")

        # Line 1: Huge white bold
        f1 = fit_font(draw, l1, int(w * 0.88), int(w * 0.115))
        y1 = int(h * 0.40) + int((1.0 - p1) * 70)
        draw.text((w // 2 + 4, y1 + 6), l1, fill=(0, 0, 0), font=f1, anchor="mm")
        draw.text((w // 2, y1), l1, fill=(255, 255, 255), font=f1, anchor="mm")

        # Line 2: Huge electric cyan with glow underline bar
        f2 = fit_font(draw, l2, int(w * 0.88), int(w * 0.122))
        y2 = int(h * 0.505) + int((1.0 - p2) * 80)
        draw.text((w // 2 + 4, y2 + 6), l2, fill=(0, 0, 0), font=f2, anchor="mm")
        draw.text((w // 2, y2), l2, fill=(0, 238, 255), font=f2, anchor="mm")

        bar_hw = int(w * 0.28 * ease_out_cubic(local_t / 0.55))
        draw.rounded_rectangle([w // 2 - bar_hw, int(h * 0.565), w // 2 + bar_hw, int(h * 0.573)], radius=4, fill=(108, 58, 255))

    elif beat_id == 2:
        # BEAT 2: Sleek macOS/Arc Browser Window Mockup + Live Retina Demo + Animated Cursor
        demo_prog = max(0.0, min(1.0, local_t / max(0.1, beat_dur)))
        d_idx = min(len(pre_demos) - 1, int(demo_prog * len(pre_demos)))
        shot = pre_demos[d_idx]

        # Smooth cinematic zoom-in (1.00 -> 1.10)
        zoom = 1.0 + 0.04 * ease_out_cubic(demo_prog)
        zw, zh = int(shot.width * zoom), int(shot.height * zoom)
        z_shot = shot.resize((zw, zh), Image.Resampling.BILINEAR)
        cx0 = (zw - shot.width) // 2
        cy0 = int((zh - shot.height) * 0.35)
        cropped = z_shot.crop((cx0, cy0, cx0 + shot.width, cy0 + shot.height))

        chrome_h = int(h * 0.036)
        win_w = cropped.width + 16
        win_h = cropped.height + chrome_h + 16
        x0 = (w - win_w) // 2
        y0 = int(h * 0.105)

        # Outer glowing browser shell
        draw.rounded_rectangle([x0 - 4, y0 - 4, x0 + win_w + 4, y0 + win_h + 4], radius=24, fill=(14, 16, 30), outline=(108, 58, 255), width=3)
        # Browser chrome titlebar (ZERO overlap with page!)
        draw.rounded_rectangle([x0, y0, x0 + win_w, y0 + chrome_h + 10], radius=20, fill=(22, 26, 46))
        # Traffic-light dots
        dot_y = y0 + chrome_h // 2 + 2
        for di, dcol in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
            dx = x0 + 24 + di * 22
            draw.ellipse([dx - 6, dot_y - 6, dx + 6, dot_y + 6], fill=dcol)
        # Centered URL pill in chrome bar
        short_url = f"purstech.com/tools/{slug}"
        if len(short_url) > 34:
            short_url = short_url[:31] + "..."
        draw.text((x0 + win_w // 2 - 18, dot_y), short_url, fill=(180, 192, 220), font=chrome_f, anchor="mm")
        # Clean LIVE indicator on right side of chrome bar
        draw.rounded_rectangle([x0 + win_w - 110, dot_y - 14, x0 + win_w - 16, dot_y + 14], radius=12, fill=(16, 185, 129))
        draw.text((x0 + win_w - 63, dot_y), "● LIVE", fill=(255, 255, 255), font=chrome_f, anchor="mm")

        # Paste crisp tool viewport BELOW chrome bar
        vp_x, vp_y = x0 + 8, y0 + chrome_h + 6
        img.paste(cropped, (vp_x, vp_y))

        # Animated agency mouse cursor gliding to interactive area + click ripple
        cur_x = int(vp_x + cropped.width * (0.25 + 0.42 * math.sin(demo_prog * math.pi * 0.9)))
        cur_y = int(vp_y + cropped.height * (0.28 + 0.36 * ease_out_cubic(demo_prog)))
        click_p = None
        for ct in click_local_times:
            if 0.0 <= (local_t - ct) <= 0.45:
                click_p = (local_t - ct) / 0.45
                break
        draw_cursor(draw, cur_x, cur_y, click_p)

    elif beat_id == 3:
        # BEAT 3: Staggered Glassmorphic Value Proof Cards with Numbered Cyan Badges
        h_f = fit_font(draw, "BUILT FOR SPEED & PRIVACY", int(w * 0.86), int(w * 0.058))
        draw.text((w // 2, int(h * 0.21)), "BUILT FOR SPEED & PRIVACY", fill=(0, 238, 255), font=h_f, anchor="mm")
        for idx, b_txt in enumerate(bullets[:3]):
            lt = local_t - idx * 0.35
            if lt < 0:
                continue
            pe = ease_out_back(lt / 0.34)
            x_off = int((1.0 - pe) * 140)
            by = int(h * (0.285 + idx * 0.125))
            card_h = int(h * 0.095)
            draw.rounded_rectangle(
                [pad + x_off, by, w - pad + x_off, by + card_h],
                radius=24,
                fill=(18, 22, 46),
                outline=(79, 70, 229),
                width=3,
            )
            # Numbered cyan pill badge on left
            badge_x0 = pad + x_off + 24
            badge_cy = by + card_h // 2
            draw.rounded_rectangle([badge_x0, badge_cy - 30, badge_x0 + 68, badge_cy + 30], radius=16, fill=(0, 212, 255))
            nf = load_font(int(w * 0.036), True)
            draw.text((badge_x0 + 34, badge_cy), f"0{idx + 1}", fill=(10, 12, 24), font=nf, anchor="mm")
            bf_item = fit_font(draw, b_txt, int(w * 0.68), int(w * 0.048))
            draw.text((badge_x0 + 92, badge_cy), b_txt, fill=(255, 255, 255), font=bf_item, anchor="lm")

    else:
        # BEAT 4: Agency Brand End-Card with Monogram + Animated Glowing CTA Pill
        p_end = ease_out_back(local_t / 0.38)
        y_shift = int((1.0 - p_end) * 45)
        # Geometric PursTech monogram badge
        mx, my = w // 2, int(h * 0.24) + y_shift
        mr = int(w * 0.075)
        draw.rounded_rectangle([mx - mr, my - mr, mx + mr, my + mr], radius=28, fill=(108, 58, 255), outline=(0, 238, 255), width=4)
        mf = load_font(int(w * 0.088), True)
        draw.text((mx, my), "P", fill=(255, 255, 255), font=mf, anchor="mm")

        brand_f = load_font(int(w * 0.105), True)
        draw.text((w // 2, int(h * 0.37) + y_shift), "PursTech", fill=(255, 255, 255), font=brand_f, anchor="mm")

        sub_f = fit_font(draw, "70+ FREE BROWSER TOOLS  •  NO LOGIN", int(w * 0.84), int(w * 0.038))
        draw.text((w // 2, int(h * 0.445) + y_shift), "70+ FREE BROWSER TOOLS  •  NO LOGIN", fill=(165, 180, 252), font=sub_f, anchor="mm")

        # Subtle pulsing CTA button
        pulse = int(4 * math.sin(local_t * 8.0))
        url_f = fit_font(draw, url_display, int(w * 0.80), int(w * 0.042))
        draw.rounded_rectangle(
            [pad - pulse, int(h * 0.51) - pulse, w - pad + pulse, int(h * 0.605) + pulse],
            radius=28,
            fill=(0, 229, 255),
            outline=(255, 255, 255),
            width=3,
        )
        draw.text((w // 2, int(h * 0.557)), url_display, fill=(8, 10, 22), font=url_f, anchor="mm")

        cta_f = load_font(int(w * 0.034), True)
        draw.text((w // 2, int(h * 0.645)), "TRY IT FREE IN YOUR BROWSER  →", fill=(255, 236, 61), font=cta_f, anchor="mm")

    return img


def render_agency_video(
    demo_frames: list[str],
    script: dict,
    words: list[dict],
    audio_path: str,
    dur: float,
    slug: str,
    w: int,
    h: int,
    fps: int,
    out_mp4: str,
    sample_dir: str | None = None,
):
    """Renders Agency Studio v5 MP4 with smooth 0.25s crossfade transitions & zero BrokenPipeError."""
    total_frames = int(round(dur * fps))
    bg_cache = build_studio_bg_cache(w, h, steps=60)
    pad = int(w * 0.055)
    card_w = w - 2 * pad - 16
    card_h = int(h * 0.54)

    pre_demos = []
    for fp in demo_frames:
        im = Image.open(fp).convert("RGB")
        im.thumbnail((card_w, card_h), Image.Resampling.LANCZOS)
        pre_demos.append(im)

    t_hook_end = min(2.4, dur * 0.14)
    t_demo_end = max(t_hook_end + 2.0, dur - min(5.4, dur * 0.28))
    t_bullets_end = max(t_demo_end + 1.4, dur - min(2.2, dur * 0.13))
    xfade = 0.25
    click_local_times = [max(0.8, (t_demo_end - t_hook_end) * 0.30), max(1.6, (t_demo_end - t_hook_end) * 0.68)]

    bf = load_font(int(w * 0.028), True)
    chrome_f = load_font(int(w * 0.022), True)

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", audio_path,
        "-t", f"{total_frames / fps:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        out_mp4,
    ]
    ff_err_path = f"{out_mp4}.ffmpeg.log"
    ff_err_f = open(ff_err_path, "wb")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_err_f)

    def get_beat_params(t_val: float) -> tuple[int, float, float]:
        if t_val < t_hook_end:
            return 1, t_val, t_hook_end
        elif t_val < t_demo_end:
            return 2, t_val - t_hook_end, t_demo_end - t_hook_end
        elif t_val < t_bullets_end:
            return 3, t_val - t_demo_end, t_bullets_end - t_demo_end
        else:
            return 4, t_val - t_bullets_end, max(0.5, dur - t_bullets_end)

    sample_targets = {
        int(total_frames * 0.06): "beat1_hook.png",
        int(total_frames * 0.42): "beat2_demo.png",
        int(total_frames * 0.80): "beat3_cards.png",
        int(total_frames * 0.94): "beat4_endcard.png",
    }

    for f_idx in range(total_frames):
        cur_t = f_idx / fps
        bg = bg_cache[f_idx % len(bg_cache)]
        b_id, loc_t, b_dur = get_beat_params(cur_t)

        frame = render_beat_frame(b_id, loc_t, b_dur, bg, pre_demos, script, slug, w, h, bf, chrome_f, click_local_times)

        # Smooth 0.25s crossfade into the next beat
        boundaries = [(t_hook_end, 1, 2), (t_demo_end, 2, 3), (t_bullets_end, 3, 4)]
        for b_time, prev_b, next_b in boundaries:
            if b_time - xfade <= cur_t < b_time:
                alpha = (cur_t - (b_time - xfade)) / xfade
                next_dur = (t_demo_end - t_hook_end) if next_b == 2 else ((t_bullets_end - t_demo_end) if next_b == 3 else max(0.5, dur - t_bullets_end))
                next_img = render_beat_frame(next_b, 0.0, next_dur, bg, pre_demos, script, slug, w, h, bf, chrome_f, click_local_times)
                frame = Image.blend(frame, next_img, ease_out_cubic(alpha))
                break

        draw = ImageDraw.Draw(frame)

        # True Viral Kinetic Captions in Shorts/Reels safe zone (y = 0.74h)
        if cur_t < dur - 0.6:
            draw_viral_captions(draw, words, cur_t, w, int(h * 0.74))

        # Glowing bottom retention progress bar
        bar_w = int(w * (f_idx / max(1, total_frames - 1)))
        draw.rectangle([0, h - 10, w, h], fill=(20, 24, 42))
        draw.rectangle([0, h - 10, bar_w, h], fill=(0, 238, 255))

        if sample_dir and f_idx in sample_targets:
            frame.save(os.path.join(sample_dir, sample_targets[f_idx]))

        try:
            proc.stdin.write(frame.tobytes())
        except BrokenPipeError:
            break

    try:
        proc.stdin.close()
    except Exception:
        pass
    proc.wait()
    ff_err_f.close()
    if proc.returncode != 0:
        err_tail = ""
        try:
            with open(ff_err_path, "r", errors="replace") as ef:
                err_tail = ef.read()[-1500:]
        except Exception:
            pass
        raise RuntimeError(f"FFmpeg exited with code {proc.returncode}:\n{err_tail}")


def get_google_token() -> str | None:
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    sec = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    ref = os.environ.get("GOOGLE_MEDIA_REFRESH_TOKEN", "")
    if not (cid and sec and ref):
        return None
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"},
        timeout=20,
    )
    return r.json().get("access_token") if r.ok else None


def upload_to_gdrive(local_path: str, filename: str, token: str) -> str | None:
    folder_id = os.environ.get("GDRIVE_OUTPUT_FOLDER_ID", "")
    meta = {"name": filename}
    if folder_id:
        meta["parents"] = [folder_id]
    boundary = "purstech_drive_boundary"
    with open(local_path, "rb") as f:
        mp4_bytes = f.read()
    body = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{json.dumps(meta)}\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n"
    ).encode("utf-8") + mp4_bytes + f"\r\n--{boundary}--".encode("utf-8")
    r = requests.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,webViewLink",
        headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/related; boundary={boundary}"},
        data=body,
        timeout=120,
    )
    if r.ok:
        fid = r.json().get("id")
        if fid:
            requests.post(
                f"https://www.googleapis.com/drive/v3/files/{fid}/permissions",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={"role": "reader", "type": "anyone"},
                timeout=15,
            )
            return f"https://drive.google.com/file/d/{fid}/view"
    return None


def stage_supabase_mp4(local_path: str, object_key: str) -> str | None:
    if not (SUPABASE_URL and SUPABASE_KEY):
        return None
    with open(local_path, "rb") as f:
        data = f.read()
    r = requests.post(
        f"{SUPABASE_URL}/storage/v1/object/videos/{object_key}",
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "video/mp4",
            "x-upsert": "true",
        },
        data=data,
        timeout=60,
    )
    return f"{SUPABASE_URL}/storage/v1/object/public/videos/{object_key}" if r.ok else None


def delete_supabase_staging(object_key: str):
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    requests.delete(
        f"{SUPABASE_URL}/storage/v1/object/videos/{object_key}",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"},
        timeout=20,
    )


def publish_youtube_short(local_path: str, title: str, description: str, token: str | None) -> str | None:
    if not token:
        return None
    try:
        meta = {
            "snippet": {"title": title[:95], "description": description, "tags": ["PursTech", "FreeTools", "Shorts"], "categoryId": "28"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        init = requests.post(
            "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=meta,
            timeout=30,
        )
        upload_url = init.headers.get("Location")
        if not upload_url:
            return None
        with open(local_path, "rb") as f:
            up = requests.put(upload_url, headers={"Content-Type": "video/mp4"}, data=f.read(), timeout=180)
        if up.ok and up.json().get("id"):
            log_quota("youtube", "videos.insert", 1600)
            return f"https://youtube.com/shorts/{up.json()['id']}"
    except Exception as e:
        print(f"[WARN] YouTube upload skipped: {e}")
    return None


def publish_ig_reel(public_mp4_url: str, caption: str) -> str | None:
    ig_id = os.environ.get("IG_BUSINESS_ACCOUNT_ID", "")
    tok = os.environ.get("META_SYSTEM_USER_TOKEN", "")
    if not (ig_id and tok and public_mp4_url):
        return None
    try:
        c = requests.post(
            f"https://graph.facebook.com/v22.0/{ig_id}/media",
            data={"media_type": "REELS", "video_url": public_mp4_url, "caption": caption, "access_token": tok},
            timeout=30,
        )
        cid = c.json().get("id")
        if not cid:
            return None
        for _ in range(12):
            import time
            time.sleep(5)
            st = requests.get(f"https://graph.facebook.com/v22.0/{cid}?fields=status_code&access_token={tok}", timeout=15).json()
            if st.get("status_code") == "FINISHED":
                break
        pub = requests.post(
            f"https://graph.facebook.com/v22.0/{ig_id}/media_publish",
            data={"creation_id": cid, "access_token": tok},
            timeout=30,
        )
        return f"https://www.instagram.com/reel/{pub.json()['id']}/" if pub.ok and pub.json().get("id") else None
    except Exception:
        return None


def publish_fb_reel(public_mp4_url: str, caption: str) -> str | None:
    page_id = os.environ.get("FB_PAGE_ID", "")
    tok = os.environ.get("META_SYSTEM_USER_TOKEN", "")
    if not (page_id and tok and public_mp4_url):
        return None
    try:
        r = requests.post(
            f"https://graph.facebook.com/v22.0/{page_id}/videos",
            data={"file_url": public_mp4_url, "description": caption, "access_token": tok},
            timeout=60,
        )
        return f"https://www.facebook.com/reel/{r.json()['id']}" if r.ok and r.json().get("id") else None
    except Exception:
        return None


def publish_pinterest_video_pin(local_path: str, title: str, desc: str, link: str) -> str | None:
    tok = os.environ.get("PINTEREST_ACCESS_TOKEN", "")
    board_id = os.environ.get("PINTEREST_BOARD_ID", "")
    if not (tok and board_id):
        return None
    try:
        hdr = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
        reg = requests.post("https://api.pinterest.com/v5/media", headers=hdr, json={"media_type": "video"}, timeout=20).json()
        media_id = reg.get("media_id")
        up_url = reg.get("upload_url")
        params = reg.get("upload_parameters", {})
        if not (media_id and up_url):
            return None
        with open(local_path, "rb") as f:
            requests.post(up_url, data=params, files={"file": f}, timeout=120)
        pin = requests.post(
            "https://api.pinterest.com/v5/pins",
            headers=hdr,
            json={
                "board_id": board_id,
                "title": title[:100],
                "description": desc[:500],
                "link": link,
                "media_source": {"source_type": "video_id", "media_id": media_id},
            },
            timeout=30,
        )
        return f"https://www.pinterest.com/pin/{pin.json()['id']}/" if pin.ok and pin.json().get("id") else None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default="")
    args = ap.parse_args()

    slug = pick_next_slug(args.slug)
    print(f"=== PursTech OS Agency Studio UGC Factory v5.0: {slug} ===")
    script = generate_agency_script(slug)

    with tempfile.TemporaryDirectory() as tmp:
        tts_mp3 = os.path.join(tmp, "voice.mp3")
        bed_wav = os.path.join(tmp, "bed.wav")
        mix_m4a = os.path.join(tmp, "mix.m4a")

        raw_words = asyncio.run(synthesize_tts_with_word_timings(script["narration"], tts_mp3))
        voice_dur = ffprobe_duration(tts_mp3)
        dur = max(16.0, min(55.0, voice_dur + 0.9))
        words = ensure_word_timings(raw_words, script["narration"], voice_dur)

        t_hook_end = min(2.4, dur * 0.14)
        t_demo_end = max(t_hook_end + 2.0, dur - min(5.4, dur * 0.28))
        t_bullets_end = max(t_demo_end + 1.4, dur - min(2.2, dur * 0.13))
        beat_times = [0.05, t_hook_end, t_demo_end, t_bullets_end]
        click_times = [t_hook_end + max(0.8, (t_demo_end - t_hook_end) * 0.30), t_hook_end + max(1.6, (t_demo_end - t_hook_end) * 0.68)]

        make_studio_beat_and_sfx(dur, beat_times, click_times, bed_wav)

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", tts_mp3, "-i", bed_wav,
                "-filter_complex", "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[v];[1:a]volume=0.34[b];[v][b]amix=inputs=2:duration=longest:dropout_transition=2[a]",
                "-map", "[a]", "-c:a", "aac", "-b:a", "128k", mix_m4a,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        demo_frames = capture_live_interactive_frames(slug, tmp, num_frames=30)

        mp4_916 = os.path.join(tmp, f"purstech_{slug}_v5_9x16.mp4")
        mp4_23 = os.path.join(tmp, f"purstech_{slug}_v5_2x3.mp4")
        render_agency_video(demo_frames, script, words, mix_m4a, dur, slug, 1080, 1920, 30, mp4_916)
        render_agency_video(demo_frames, script, words, mix_m4a, dur, slug, 1000, 1500, 24, mp4_23)

        qa_ok = ffprobe_qa(mp4_916, 1080, 1920) and ffprobe_qa(mp4_23, 1000, 1500)
        if not qa_ok:
            print("ERROR: ffprobe QA failed.")
            return 1

        gtok = get_google_token()
        drive_url = upload_to_gdrive(mp4_916, f"PursTech_{slug}_9x16.mp4", gtok) if gtok else None
        if gtok:
            upload_to_gdrive(mp4_23, f"PursTech_{slug}_2x3_Pinterest.mp4", gtok)

        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
        staging_key = f"staging/{slug}_v5_{stamp}_9x16.mp4"
        public_staging_url = stage_supabase_mp4(mp4_916, staging_key)

        yt_url = publish_youtube_short(mp4_916, script["title"], script["caption"], gtok) if gtok else None
        ig_url = publish_ig_reel(public_staging_url, script["caption"]) if public_staging_url else None
        fb_url = publish_fb_reel(public_staging_url, script["caption"]) if public_staging_url else None
        pin_url = publish_pinterest_video_pin(mp4_23, script["title"], script["caption"], f"{SITE_BASE}/tools/{slug}")

        keep_staging = public_staging_url if not drive_url else None
        if public_staging_url and drive_url:
            delete_supabase_staging(staging_key)

        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        published_count = sum(1 for u in (yt_url, ig_url, fb_url, pin_url) if u)
        status = "published" if published_count > 0 else "qa_passed"
        summary = f"Agency Studio v5 rendered {slug} ({dur:.1f}s) | QA PASS | Published: {published_count}/4 | Drive: {'YES' if drive_url else 'Staging Preview'}"
        print(summary)

        sb_post("ugc_video_queue", {
            "tool_slug": slug,
            "title": script["title"],
            "status": status,
            "drive_url": drive_url,
            "supabase_staging_url": keep_staging,
            "yt_url": yt_url,
            "fb_url": fb_url,
            "ig_url": ig_url,
            "pinterest_url": pin_url,
            "ffprobe_ok": qa_ok,
        })
        sb_post("company_departments", {
            "id": "creative_ugc",
            "name": "Creative & UGC Marketing",
            "sub_departments": "Scriptwriter, Playwright Renderer, Omni-Publisher",
            "workflow_file": "render-videos.yml",
            "cron_utc": "Daily 09:00 UTC",
            "status": "idle",
            "last_run_at": now_iso,
            "last_result": summary,
            "updated_at": now_iso,
        }, on_conflict="id")
        sb_post("company_tasks", {
            "department_id": "creative_ugc",
            "sub_department": "Agency Studio v5",
            "task_type": "ugc_video_render",
            "title": f"Agency Studio v5: {slug} (9:16 & 2:3)",
            "status": "approved",
            "updated_at": now_iso,
        })

        print(f"DONE v5.0: {slug} | status={status} | drive={drive_url} | staging={keep_staging}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
