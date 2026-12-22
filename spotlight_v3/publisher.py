#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Hardened Publisher & Archiver
  - Standard YouTube Long-Form uploader (NO #Shorts tag, chapters, 1280x720 thumbnail)
  - Google Drive multi-file bundle archiver
  - Supabase cinema_storyboards logger matching the EXACT phase6 + phase11 schema
  - Recent style/voice history lookup for true cross-run anti-repetition
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_MEDIA_REFRESH_TOKEN = os.environ.get("GOOGLE_MEDIA_REFRESH_TOKEN", "").strip()
GDRIVE_OUTPUT_FOLDER_ID = os.environ.get("GDRIVE_OUTPUT_FOLDER_ID", "").strip()

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()


def _sb_headers() -> dict[str, str]:
    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Content-Type": "application/json",
    }
    if SUPABASE_SERVICE_ROLE_KEY and not (
        SUPABASE_SERVICE_ROLE_KEY.startswith("sb_secret_")
        or SUPABASE_SERVICE_ROLE_KEY.startswith("sb_publishable_")
    ):
        headers["Authorization"] = f"Bearer {SUPABASE_SERVICE_ROLE_KEY}"
    return headers


def fetch_recent_spotlight_history(limit: int = 5) -> tuple[list[str], list[str]]:
    """Returns (recent_styles, recent_voices) from Supabase for cross-run anti-repetition."""
    if not (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY):
        return [], []
    try:
        r = requests.get(
            f"{SUPABASE_URL}/rest/v1/cinema_storyboards"
            f"?linkedin_template=eq.spotlight_v3&order=created_at.desc&limit={limit}"
            f"&select=style_theme,voice_id",
            headers=_sb_headers(),
            timeout=15,
        )
        if not r.ok:
            return [], []
        rows = r.json() or []
        styles = [x["style_theme"] for x in rows if x.get("style_theme")]
        voices = [x["voice_id"] for x in rows if x.get("voice_id")]
        return styles, voices
    except Exception:
        return [], []


def _refresh_google_token() -> str | None:
    if not (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET and GOOGLE_MEDIA_REFRESH_TOKEN):
        return None
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "refresh_token": GOOGLE_MEDIA_REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("access_token")


def _format_chapters(
    chapters: list[dict[str, Any]],
    total_duration: float,
    act_timings: list[dict[str, Any]] | None = None,
) -> str:
    if not chapters:
        return ""
    n = len(chapters)
    step = total_duration / max(1, n)
    seen_ch: set[int] = set()
    lines: list[str] = []
    for i, ch in enumerate(chapters):
        ch_num = ch.get("chapter_num")
        if ch_num is not None:
            if ch_num in seen_ch:
                continue
            seen_ch.add(ch_num)
        if act_timings and i < len(act_timings):
            sec = 0 if not lines else int(round(float(act_timings[i].get("start", i * step))))
        else:
            sec = 0 if not lines else int(round(i * step))
        mm, ss = divmod(max(0, sec), 60)
        raw_title = (
            ch.get("title")
            or ch.get("headline")
            or ch.get("badge")
            or f"Chapter {len(lines) + 1}"
        )
        clean_title = str(raw_title).replace("00:00 ", "").strip()[:75]
        lines.append(f"{mm:02d}:{ss:02d} {clean_title}")
    return "\n".join(lines)


def upload_youtube_longform(
    video_path: Path,
    thumbnail_path: Path | None,
    script_pkg: dict[str, Any],
    total_duration: float,
    privacy_status: str = "public",
    act_timings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Uploads a standard 16:9 YouTube video (NO #Shorts) with chapters and custom thumbnail."""
    token = _refresh_google_token()
    if not token:
        return {"ok": False, "error": "Missing Google OAuth credentials"}

    yt_copy = (script_pkg.get("copy_kit") or {}).get("youtube") or {}
    is_short = str(script_pkg.get("video_format") or "long").lower() == "short"
    raw_title = str(yt_copy.get("title") or script_pkg.get("tool_name") or "PursTech Tool Guide").strip()
    base_desc = str(yt_copy.get("description") or "").strip()
    raw_tags = list(yt_copy.get("tags") or ["purstech", "free tools"])
    if is_short:
        title = (raw_title if "#shorts" in raw_title.lower() else f"{raw_title[:86]} #Shorts").strip()[:95]
        description = base_desc
        tags = raw_tags[:15]
    else:
        title = raw_title.replace("#Shorts", "").replace("#shorts", "").strip()[:95]
        chapter_block = _format_chapters(script_pkg.get("chapters") or [], total_duration, act_timings=act_timings)
        clean_desc = base_desc.replace("#Shorts", "").replace("#shorts", "").strip()
        description = f"{clean_desc}\n\nChapters:\n{chapter_block}".strip() if chapter_block else clean_desc
        tags = [t for t in raw_tags if str(t).lower() != "shorts"][:15]

    meta = {
        "snippet": {
            "title": title,
            "description": description[:4900],
            "tags": tags,
            "categoryId": "28",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    init_resp = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(video_path.stat().st_size),
        },
        json=meta,
        timeout=60,
    )
    init_resp.raise_for_status()
    upload_url = init_resp.headers["Location"]

    with video_path.open("rb") as fh:
        up_resp = requests.put(
            upload_url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"},
            data=fh,
            timeout=300,
        )
    up_resp.raise_for_status()
    vid_id = up_resp.json().get("id", "")
    url = f"https://youtu.be/{vid_id}" if vid_id else ""

    thumb_ok = False
    if vid_id and thumbnail_path and thumbnail_path.exists():
        t_resp = requests.post(
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid_id}&uploadType=media",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "image/png" if thumbnail_path.suffix.lower() == ".png" else "image/jpeg"},
            data=thumbnail_path.read_bytes(),
            timeout=60,
        )
        thumb_ok = t_resp.ok

    print(f"[YT OK] Long-form uploaded: {url} (thumb={thumb_ok})")
    return {"ok": True, "video_id": vid_id, "url": url, "thumbnail_uploaded": thumb_ok}


def _drive_create_folder(token: str, name: str, parent_id: str) -> str:
    body: dict[str, Any] = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        body["parents"] = [parent_id]
    r = requests.post(
        "https://www.googleapis.com/drive/v3/files?fields=id",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["id"]


def _drive_upload_file(token: str, path: Path, folder_id: str, mime: str) -> str:
    meta = {"name": path.name, "parents": [folder_id]}
    init_r = requests.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,webViewLink",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": mime,
            "X-Upload-Content-Length": str(path.stat().st_size),
        },
        json=meta,
        timeout=30,
    )
    init_r.raise_for_status()
    loc = init_r.headers["Location"]
    with path.open("rb") as fh:
        up = requests.put(loc, headers={"Content-Type": mime}, data=fh, timeout=300)
    up.raise_for_status()
    return up.json().get("webViewLink", "")


def archive_bundle_to_drive(folder_name: str, files: list[Path]) -> dict[str, Any]:
    token = _refresh_google_token()
    if not token or not GDRIVE_OUTPUT_FOLDER_ID:
        return {"ok": False, "error": "Missing Drive credentials or GDRIVE_OUTPUT_FOLDER_ID"}

    folder_id = _drive_create_folder(token, folder_name, GDRIVE_OUTPUT_FOLDER_ID)
    uploaded: dict[str, str] = {}
    for p in files:
        if not p.exists():
            continue
        ext = p.suffix.lower()
        mime = (
            "video/mp4" if ext == ".mp4"
            else "image/png" if ext == ".png"
            else "image/jpeg" if ext in (".jpg", ".jpeg")
            else "application/json"
        )
        uploaded[p.name] = _drive_upload_file(token, p, folder_id, mime)
    folder_url = f"https://drive.google.com/drive/folders/{folder_id}"
    print(f"[DRIVE OK] Archived {len(uploaded)} files -> {folder_url}")
    return {"ok": True, "folder_id": folder_id, "folder_url": folder_url, "files": uploaded}


def record_storyboard_supabase(
    tool_slug: str,
    tool_name: str,
    video_format: str,
    style_theme: str,
    voice_id: str,
    ratios_str: str,
    drive_url: str,
    youtube_url: str,
    copy_payload: dict[str, Any],
) -> bool:
    """Logs the rendered Spotlight v3 package into Supabase cinema_storyboards (exact schema match)."""
    if not (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY):
        print("[SUPABASE SKIP] Credentials not set.")
        return False

    ck = copy_payload.get("copy_kit") or {}
    yt = ck.get("youtube") or {}
    li = ck.get("linkedin") or {}

    payload = {
        "tool_slug": tool_slug,
        "tool_name": tool_name,
        "status": "rendered",
        "youtube_template": "spotlight_v3",
        "linkedin_template": "spotlight_v3",
        "video_format": video_format,
        "style_theme": style_theme,
        "voice_id": voice_id,
        "ratios": ratios_str,
        "drive_url": drive_url or None,
        "youtube_url": youtube_url or None,
        "youtube_title": str(yt.get("title") or "")[:200],
        "youtube_description": str(yt.get("description") or "")[:4000],
        "youtube_cta": str(yt.get("first_comment") or "")[:500],
        "linkedin_caption": str(li.get("body") or "")[:3000],
        "linkedin_first_comment": str(li.get("first_comment") or "")[:1000],
        "copy_kit_json": json.dumps(copy_payload),
    }
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/cinema_storyboards",
        headers={**_sb_headers(), "Prefer": "return=minimal"},
        json=payload,
        timeout=30,
    )
    if not resp.ok:
        print(f"[SUPABASE WARN] HTTP {resp.status_code}: {resp.text[:220]}")
        return False
    print(f"[SUPABASE OK] Logged spotlight_v3 ({video_format}) for {tool_slug}")
    return True
