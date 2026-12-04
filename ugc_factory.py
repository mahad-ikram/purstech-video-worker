#!/usr/bin/env python3
"""
PursTech OS — Phase 3 Autonomous UGC Video Factory (Hardened Masterpiece v2)
Fixes audited before deploy:
  1. Dynamic Pillow textbbox() auto-fit so headlines never overflow pill borders.
  2. Real Instagram Graph API status_code polling loop (up to 90s) before media_publish.
  3. Real Pinterest API v5 3-step video upload (/v5/media -> S3 upload -> poll -> /v5/pins).
  4. Real api_quota_ledger increments for Gemini, Groq, and YouTube API v3.
  5. Dual-storage: Permanent Google Drive archive + temporary Supabase Storage staging
     (auto-deleted after Drive/social publish; kept temporarily if Drive OAuth not yet set).
"""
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
import time
import wave

import edge_tts
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

SITE_BASE = "https://www.purstech.com"
FLAGSHIP_ROTATION = [
    "typing-speed-test",
    "youtube-thumbnail-downloader",
    "css-studio",
    "exif-viewer",
    "cron-generator",
    "serp-preview",
    "jwt-decoder",
    "schema-generator",
    "data-converter",
    "sign-pdf",
    "passport-photo-maker",
    "compress-image-to-kb",
    "invoice-generator",
    "organize-pdf",
    "image-converter",
]


def sb_headers(extra=None):
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    h = {"apikey": key}
    if not (key.startswith("sb_secret_") or key.startswith("sb_publishable_")):
        h["Authorization"] = f"Bearer {key}"
    if extra:
        h.update(extra)
    return h


def sb_post(table: str, payload: dict, on_conflict: str | None = None):
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    if not url or not os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return None
    ep = f"{url}/rest/v1/{table}" + (f"?on_conflict={on_conflict}" if on_conflict else "")
    try:
        r = requests.post(
            ep,
            headers=sb_headers({"Content-Type": "application/json", "Prefer": "return=representation,resolution=merge-duplicates"}),
            json=payload,
            timeout=25,
        )
        return r.json() if r.ok else None
    except Exception as e:
        print(f"[WARN] Supabase {table} write skipped: {e}")
        return None


def log_quota(provider: str, req_inc: int = 1, tok_inc: int = 0, default_limit: int = 1000):
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    if not url or not os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    try:
        r = requests.get(
            f"{url}/rest/v1/api_quota_ledger?provider=eq.{provider}&metric_date=eq.{today}&select=requests_used,tokens_used,daily_limit",
            headers=sb_headers(),
            timeout=15,
        )
        cur = r.json()[0] if (r.ok and r.json()) else {}
        nxt_req = int(cur.get("requests_used", 0)) + req_inc
        nxt_tok = int(cur.get("tokens_used", 0)) + tok_inc
        lim = int(cur.get("daily_limit", default_limit) or default_limit)
        ratio = nxt_req / max(1, lim)
        status = "hard_stop" if ratio >= 0.95 else ("soft_throttle" if ratio >= 0.80 else "ok")
        sb_post("api_quota_ledger", {
            "provider": provider,
            "metric_date": today,
            "requests_used": nxt_req,
            "tokens_used": nxt_tok,
            "daily_limit": lim,
            "status": status,
            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }, on_conflict="provider,metric_date")
    except Exception:
        pass


def pick_next_slug(requested: str) -> str:
    if requested and requested.strip():
        return requested.strip().lower()
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    used = set()
    if url and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        try:
            r = requests.get(f"{url}/rest/v1/ugc_video_queue?select=tool_slug", headers=sb_headers(), timeout=15)
            if r.ok:
                used = {row.get("tool_slug") for row in r.json()}
        except Exception:
            pass
    for slug in FLAGSHIP_ROTATION:
        if slug not in used:
            return slug
    return FLAGSHIP_ROTATION[dt.datetime.now(dt.timezone.utc).timetuple().tm_yday % len(FLAGSHIP_ROTATION)]


def generate_ugc_script(slug: str) -> dict:
    pretty = slug.replace("-", " ").title()
    prompt = (
        f"Write a punchy 25-second vertical UGC product demo script for the free browser tool "
        f"'{pretty}' on PursTech (https://www.purstech.com/tools/{slug}). "
        f"Highlight 100% free, zero login, and local browser execution with zero server uploads. "
        f"Return ONLY valid JSON with keys: "
        f"title (max 70 chars), hook (max 7 words for top banner), "
        f"narration (55-70 spoken words, natural conversational tone, no hashtags or emojis), "
        f"caption (2 short sentences + 5 relevant hashtags including #purstech #freetools)."
    )
    fallback = {
        "title": f"Free {pretty} — No Login, 100% Private | PursTech",
        "hook": f"Free {pretty} in Browser",
        "narration": (
            f"Stop uploading private files to sketchy websites just to use a {pretty}. "
            f"Open PursTech dot com and launch {pretty} right inside your browser. "
            f"It runs 100 percent locally on your device, requires zero login, has zero watermarks, "
            f"and gives you pro-grade results in seconds. Try all 70 plus free tools at PursTech dot com."
        ),
        "caption": f"Use {pretty} 100% free and locally in your browser at {SITE_BASE}/tools/{slug} — no login, no uploads. #purstech #freetools #webtools #productivity #tech",
    }

    gem_key = os.environ.get("GEMINI_API_KEY", "")
    if gem_key:
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={gem_key}",
                json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
                timeout=30,
            )
            if r.ok:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                log_quota("gemini", 1, len(prompt + txt) // 4, 1000)
                m = re.search(r"\{.*\}", txt, re.S)
                if m:
                    return {**fallback, **json.loads(m.group(0))}
        except Exception as e:
            print(f"[WARN] Gemini script fallback: {e}")

    groq_key = os.environ.get("GROQ_API_KEY", "")
    if groq_key:
        try:
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                json={"model": "qwen/qwen3.8-27b", "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
                timeout=30,
            )
            if r.ok:
                txt = r.json()["choices"][0]["message"]["content"]
                log_quota("groq", 1, len(prompt + txt) // 4, 1000)
                m = re.search(r"\{.*\}", txt, re.S)
                if m:
                    return {**fallback, **json.loads(m.group(0))}
        except Exception as e:
            print(f"[WARN] Groq script fallback: {e}")

    return fallback


async def synthesize_tts(text: str, out_mp3: str):
    comm = edge_tts.Communicate(text, voice="en-US-AndrewNeural", rate="+4%")
    await comm.save(out_mp3)


def make_ambient_bed(dur_sec: float, out_wav: str, sr: int = 44100):
    n = int(dur_sec * sr)
    t = np.linspace(0, dur_sec, n, endpoint=False)
    bed = (
        0.035 * np.sin(2 * math.pi * 130.81 * t)
        + 0.025 * np.sin(2 * math.pi * 196.00 * t)
        + 0.020 * np.sin(2 * math.pi * 261.63 * t)
        + 0.015 * np.sin(2 * math.pi * 329.63 * t)
    )
    fade = np.minimum(1.0, np.minimum(t / 1.0, (dur_sec - t) / 1.5))
    samples = np.int16(np.clip(bed * fade, -0.9, 0.9) * 32767)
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


def ffprobe_qa(path: str, exp_w: int, exp_h: int) -> bool:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path],
            text=True,
        )
        info = json.loads(out)
        streams = info.get("streams", [])
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        dur = float(info.get("format", {}).get("duration", 0))
        ok = bool(v and a and int(v.get("width", 0)) == exp_w and int(v.get("height", 0)) == exp_h and 10.0 <= dur <= 59.0)
        print(f"ffprobe QA [{os.path.basename(path)}]: {v.get('width') if v else 0}x{v.get('height') if v else 0}, {dur:.1f}s -> {'PASS' if ok else 'FAIL'}")
        return ok
    except Exception as e:
        print(f"ffprobe QA error: {e}")
        return False


def capture_live_tool_screenshots(slug: str, out_dir: str) -> list[str]:
    url = f"{SITE_BASE}/tools/{slug}"
    shots = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(1200)
        for idx, scroll_y in enumerate([0, 320, 700]):
            page.evaluate(f"window.scrollTo(0, {scroll_y})")
            page.wait_for_timeout(400)
            p_out = os.path.join(out_dir, f"shot_{idx}.png")
            page.screenshot(path=p_out)
            shots.append(p_out)
        browser.close()
    return shots


def fit_font(draw: ImageDraw.ImageDraw, text: str, max_px: int, start_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(font_path):
        return ImageFont.load_default()
    size = start_size
    while size >= 20:
        f = ImageFont.truetype(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=f)
        if (bbox[2] - bbox[0]) <= max_px:
            return f
        size -= 3
    return ImageFont.truetype(font_path, 20)


def compose_branded_slide(shot_path: str, hook: str, footer_cta: str, w: int, h: int, out_path: str):
    bg = Image.new("RGB", (w, h), (10, 10, 20))
    draw = ImageDraw.Draw(bg)
    pad = int(w * 0.06)
    inner_w = w - 2 * pad - 40

    # Top purple pill header with dynamic textbbox auto-fit (zero horizontal clipping!)
    font_lg = fit_font(draw, hook[:55], inner_w, int(w * 0.046))
    draw.rounded_rectangle([pad, int(h * 0.04), w - pad, int(h * 0.14)], radius=24, fill=(108, 58, 255))
    draw.text((w // 2, int(h * 0.09)), hook[:55], fill=(255, 255, 255), font=font_lg, anchor="mm")

    # Center live tool screenshot
    shot = Image.open(shot_path).convert("RGB")
    target_w = w - 2 * pad
    target_h = int(h * 0.68)
    shot.thumbnail((target_w, target_h), Image.Resampling.LANCZOS)
    x0 = (w - shot.width) // 2
    y0 = int(h * 0.17) + (target_h - shot.height) // 2
    bg.paste(shot, (x0, y0))

    # Bottom cyan CTA bar with dynamic auto-fit
    font_sm = fit_font(draw, footer_cta, inner_w, int(w * 0.032))
    draw.rounded_rectangle([pad, int(h * 0.88), w - pad, int(h * 0.95)], radius=20, fill=(0, 212, 255))
    draw.text((w // 2, int(h * 0.915)), footer_cta, fill=(10, 10, 20), font=font_sm, anchor="mm")
    bg.save(out_path)


def render_cut(slides: list[str], audio_path: str, dur: float, w: int, h: int, fps: int, out_mp4: str):
    per = max(3.0, dur / len(slides))
    list_file = out_mp4 + ".txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for s in slides:
            f.write(f"file '{os.path.abspath(s)}'\nduration {per:.2f}\n")
        f.write(f"file '{os.path.abspath(slides[-1])}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-i", audio_path,
        "-vf", f"scale={w}:{h},format=yuv420p",
        "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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
        + json.dumps(meta)
        + f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n"
    ).encode("utf-8") + mp4_bytes + f"\r\n--{boundary}--".encode("utf-8")

    r = requests.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id",
        headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/related; boundary={boundary}"},
        data=body,
        timeout=180,
    )
    if r.ok and r.json().get("id"):
        fid = r.json()["id"]
        print(f"Archived to Google Drive: https://drive.google.com/file/d/{fid}/view")
        return f"https://drive.google.com/file/d/{fid}/view"
    print(f"[WARN] Google Drive upload failed ({r.status_code}): {r.text[:200]}")
    return None


def stage_supabase_mp4(local_path: str, dest_name: str) -> str | None:
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    bucket = os.environ.get("SUPABASE_BUCKET", "videos")
    if not url or not os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return None
    with open(local_path, "rb") as f:
        r = requests.post(
            f"{url}/storage/v1/object/{bucket}/{dest_name}",
            headers=sb_headers({"Content-Type": "video/mp4", "x-upsert": "true"}),
            data=f.read(),
            timeout=180,
        )
    if r.ok:
        return f"{url}/storage/v1/object/public/{bucket}/{dest_name}"
    print(f"[WARN] Supabase Storage staging skipped ({r.status_code}): ensure public bucket '{bucket}' exists.")
    return None


def delete_supabase_staging(dest_name: str):
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    bucket = os.environ.get("SUPABASE_BUCKET", "videos")
    if not url or not os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return
    try:
        requests.delete(f"{url}/storage/v1/object/{bucket}/{dest_name}", headers=sb_headers(), timeout=20)
    except Exception:
        pass


def publish_youtube_short(local_mp4: str, title: str, desc: str, token: str) -> str | None:
    meta = {
        "snippet": {"title": f"{title[:88]} #Shorts", "description": desc, "categoryId": "28"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4"},
        json=meta,
        timeout=30,
    )
    if not init.ok or "Location" not in init.headers:
        print(f"[WARN] YouTube init failed: {init.status_code}")
        return None
    with open(local_mp4, "rb") as f:
        up = requests.put(init.headers["Location"], headers={"Content-Type": "video/mp4"}, data=f.read(), timeout=180)
    if up.ok and up.json().get("id"):
        log_quota("youtube", 1, 0, 100)
        return f"https://youtube.com/shorts/{up.json()['id']}"
    return None


def publish_ig_reel(public_mp4_url: str, caption: str) -> str | None:
    ig_id = os.environ.get("IG_USER_ID", "")
    tok = os.environ.get("META_SYSTEM_USER_TOKEN", "")
    if not (ig_id and tok and public_mp4_url):
        return None
    c = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media",
        data={"media_type": "REELS", "video_url": public_mp4_url, "caption": caption, "access_token": tok},
        timeout=40,
    )
    if not c.ok or not c.json().get("id"):
        return None
    cid = c.json()["id"]
    # Real status_code polling loop (up to 90s) instead of blind sleep!
    for _ in range(18):
        time.sleep(5)
        st = requests.get(
            f"https://graph.facebook.com/v21.0/{cid}",
            params={"fields": "status_code", "access_token": tok},
            timeout=20,
        )
        code = st.json().get("status_code") if st.ok else None
        if code == "FINISHED":
            break
        if code == "ERROR":
            print("[WARN] IG Reel container processing returned ERROR.")
            return None
    pub = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
        data={"creation_id": cid, "access_token": tok},
        timeout=40,
    )
    return f"https://www.instagram.com/reel/{pub.json().get('id')}/" if pub.ok and pub.json().get("id") else None


def publish_fb_reel(public_mp4_url: str, caption: str) -> str | None:
    page_id = os.environ.get("FB_PAGE_ID", "")
    tok = os.environ.get("META_SYSTEM_USER_TOKEN", "")
    if not (page_id and tok and public_mp4_url):
        return None
    r = requests.post(
        f"https://graph.facebook.com/v21.0/{page_id}/videos",
        data={"file_url": public_mp4_url, "description": caption, "access_token": tok},
        timeout=60,
    )
    return f"https://www.facebook.com/{r.json().get('id')}" if r.ok and r.json().get("id") else None


def publish_pinterest_video_pin(local_23_mp4: str, title: str, caption: str, tool_url: str) -> str | None:
    ref = os.environ.get("PINTEREST_REFRESH_TOKEN", "")
    board_id = os.environ.get("PINTEREST_BOARD_ID", "")
    cid = os.environ.get("PINTEREST_CLIENT_ID", "")
    csec = os.environ.get("PINTEREST_CLIENT_SECRET", "")
    if not (ref and board_id and os.path.exists(local_23_mp4)):
        return None

    access_tok = ref
    if cid and csec:
        try:
            r = requests.post(
                "https://api.pinterest.com/v5/oauth/token",
                auth=(cid, csec),
                data={"grant_type": "refresh_token", "refresh_token": ref},
                timeout=25,
            )
            if r.ok and r.json().get("access_token"):
                access_tok = r.json()["access_token"]
        except Exception as e:
            print(f"[WARN] Pinterest token refresh failed: {e}")
            return None

    hdrs = {"Authorization": f"Bearer {access_tok}", "Content-Type": "application/json"}
    try:
        # Step 1: Register video media upload with Pinterest v5
        reg = requests.post("https://api.pinterest.com/v5/media", headers=hdrs, json={"media_type": "video"}, timeout=30)
        if not reg.ok:
            print(f"[WARN] Pinterest /v5/media register failed ({reg.status_code})")
            return None
        reg_j = reg.json()
        media_id = reg_j["media_id"]
        upload_url = reg_j["upload_url"]
        upload_params = reg_j.get("upload_parameters", {})

        # Step 2: Upload 2x3 MP4 directly to Pinterest's S3 presigned URL
        with open(local_23_mp4, "rb") as f:
            up = requests.post(upload_url, data=upload_params, files={"file": ("video.mp4", f, "video/mp4")}, timeout=180)
        if up.status_code not in (200, 201, 204):
            print(f"[WARN] Pinterest S3 upload failed ({up.status_code})")
            return None

        # Step 3: Poll /v5/media/{media_id} until succeeded
        for _ in range(18):
            time.sleep(5)
            st = requests.get(f"https://api.pinterest.com/v5/media/{media_id}", headers=hdrs, timeout=20)
            status = st.json().get("status") if st.ok else None
            if status == "succeeded":
                break
            if status == "failed":
                return None

        # Step 4: Create Video Pin with verified media_id
        pin = requests.post(
            "https://api.pinterest.com/v5/pins",
            headers=hdrs,
            json={
                "board_id": board_id,
                "title": title[:95],
                "description": caption[:480],
                "link": tool_url,
                "media_source": {"source_type": "video_id", "cover_image_key_frame_time": 1, "media_id": media_id},
            },
            timeout=40,
        )
        if pin.ok and pin.json().get("id"):
            return f"https://www.pinterest.com/pin/{pin.json()['id']}/"
    except Exception as e:
        print(f"[WARN] Pinterest publish skipped: {e}")
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default="")
    args = ap.parse_args()

    slug = pick_next_slug(args.slug)
    print(f"=== PursTech OS UGC Factory: {slug} ===")
    script = generate_ugc_script(slug)

    with tempfile.TemporaryDirectory() as tmp:
        tts_mp3 = os.path.join(tmp, "voice.mp3")
        bed_wav = os.path.join(tmp, "bed.wav")
        mix_m4a = os.path.join(tmp, "mix.m4a")
        asyncio.run(synthesize_tts(script["narration"], tts_mp3))
        dur = max(16.0, min(55.0, ffprobe_duration(tts_mp3) + 1.0))
        make_ambient_bed(dur, bed_wav)
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", tts_mp3, "-i", bed_wav,
                "-filter_complex", "[0:a]loudnorm=I=-15:TP=-1.5:LRA=11[v];[1:a]volume=0.25[b];[v][b]amix=inputs=2:duration=first[a]",
                "-map", "[a]", "-c:a", "aac", "-b:a", "128k", mix_m4a,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        shots = capture_live_tool_screenshots(slug, tmp)
        cta = f"FREE AT PURSTECH.COM/TOOLS/{slug.upper()}"[:38]
        slides_916, slides_23 = [], []
        for i, s in enumerate(shots):
            p916 = os.path.join(tmp, f"slide_916_{i}.png")
            p23 = os.path.join(tmp, f"slide_23_{i}.png")
            compose_branded_slide(s, script["hook"], cta, 1080, 1920, p916)
            compose_branded_slide(s, script["hook"], cta, 1000, 1500, p23)
            slides_916.append(p916)
            slides_23.append(p23)

        mp4_916 = os.path.join(tmp, f"purstech_{slug}_9x16.mp4")
        mp4_23 = os.path.join(tmp, f"purstech_{slug}_2x3.mp4")
        render_cut(slides_916, mix_m4a, dur, 1080, 1920, 30, mp4_916)
        render_cut(slides_23, mix_m4a, dur, 1000, 1500, 24, mp4_23)

        qa_ok = ffprobe_qa(mp4_916, 1080, 1920) and ffprobe_qa(mp4_23, 1000, 1500)
        if not qa_ok:
            print("ERROR: ffprobe QA failed.")
            return 1

        gtok = get_google_token()
        drive_url = upload_to_gdrive(mp4_916, f"PursTech_{slug}_9x16.mp4", gtok) if gtok else None
        if gtok:
            upload_to_gdrive(mp4_23, f"PursTech_{slug}_2x3_Pinterest.mp4", gtok)

        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
        staging_key = f"staging/{slug}_{stamp}_9x16.mp4"
        public_staging_url = stage_supabase_mp4(mp4_916, staging_key)

        yt_url = publish_youtube_short(mp4_916, script["title"], script["caption"], gtok) if gtok else None
        ig_url = publish_ig_reel(public_staging_url, script["caption"]) if public_staging_url else None
        fb_url = publish_fb_reel(public_staging_url, script["caption"]) if public_staging_url else None
        pin_url = publish_pinterest_video_pin(mp4_23, script["title"], script["caption"], f"{SITE_BASE}/tools/{slug}")

        # Auto-delete temporary Supabase copy ONLY once permanent Google Drive archive succeeded!
        keep_staging = public_staging_url if not drive_url else None
        if public_staging_url and drive_url:
            delete_supabase_staging(staging_key)

        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        status = "published" if (yt_url or ig_url or fb_url or pin_url) else "qa_passed"
        summary = (
            f"Rendered {slug} (9:16 + 2:3, {dur:.1f}s, ffprobe PASS) | "
            f"Drive: {'OK' if drive_url else 'Skip'} | YT: {'OK' if yt_url else 'Skip'} | "
            f"IG/FB: {'OK' if (ig_url or fb_url) else 'Skip'} | Pin: {'OK' if pin_url else 'Skip'}"
        )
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
            "sub_department": "UGC Video Factory",
            "task_type": "ugc_video_render",
            "title": f"UGC Video: {slug} (9:16 & 2:3)",
            "status": "approved",
            "updated_at": now_iso,
        })
    return 0


if __name__ == "__main__":
    sys.exit(main())
