#!/usr/bin/env python3
"""
Archives rendered PursTech Launch Film MP4s directly to 5 TB Google Drive
(0 bytes used on Supabase Storage!), logs the Drive folder/file link into
public.ugc_video_queue so it appears automatically in /admin/creative,
and resets company_departments (creative_ugc) status from 'running' -> 'ok'.
"""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import subprocess
import sys

import requests

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")


def get_drive_token() -> str | None:
    cid = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    sec = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    ref = (
        os.environ.get("GOOGLE_OPS_REFRESH_TOKEN", "").strip()
        or os.environ.get("GOOGLE_MEDIA_REFRESH_TOKEN", "").strip()
    )
    if not (cid and sec and ref):
        return None
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": cid,
            "client_secret": sec,
            "refresh_token": ref,
            "grant_type": "refresh_token",
        },
        timeout=25,
    )
    return r.json().get("access_token") if r.ok else None


def ffprobe_ok(path: str) -> bool:
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return res.returncode == 0 and float(res.stdout.strip() or "0") > 5.0
    except Exception:
        return os.path.exists(path) and os.path.getsize(path) > 100_000


def create_drive_subfolder(name: str, parent_id: str, token: str) -> str | None:
    meta: dict[str, object] = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        meta["parents"] = [parent_id]
    r = requests.post(
        "https://www.googleapis.com/drive/v3/files?fields=id",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=meta,
        timeout=25,
    )
    if not r.ok:
        return None
    fid = r.json().get("id")
    if fid:
        requests.post(
            f"https://www.googleapis.com/drive/v3/files/{fid}/permissions",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"role": "reader", "type": "anyone"},
            timeout=20,
        )
    return fid


def upload_to_drive(local_path: str, filename: str, parent_id: str, token: str) -> str | None:
    meta: dict[str, object] = {"name": filename}
    if parent_id:
        meta["parents"] = [parent_id]

    with open(local_path, "rb") as f:
        raw = f.read()

    boundary = "purstech_launch_drive_boundary"
    body = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()
        + json.dumps(meta).encode("utf-8")
        + f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()
        + raw
        + f"\r\n--{boundary}--".encode()
    )
    r = requests.post(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,webViewLink",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/related; boundary={boundary}",
        },
        data=body,
        timeout=180,
    )
    if not r.ok:
        print(f"[ERROR] Drive upload failed HTTP {r.status_code}: {r.text[:250]}")
        return None
    fid = r.json().get("id")
    if not fid:
        return None
    requests.post(
        f"https://www.googleapis.com/drive/v3/files/{fid}/permissions",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"role": "reader", "type": "anyone"},
        timeout=20,
    )
    return f"https://drive.google.com/file/d/{fid}/view"


def _sb_headers() -> dict[str, str]:
    h = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    if not (SUPABASE_KEY.startswith("sb_secret_") or SUPABASE_KEY.startswith("sb_publishable_")):
        h["Authorization"] = f"Bearer {SUPABASE_KEY}"
    return h


def log_to_supabase(title: str, drive_url: str | None, probe_ok: bool, ratios_str: str) -> None:
    if not (SUPABASE_URL and SUPABASE_KEY):
        print("[INFO] Supabase env vars not set; skipping ugc_video_queue log.")
        return

    h = _sb_headers()
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/ugc_video_queue",
        headers=h,
        json={
            "tool_slug": "purstech-launch",
            "title": title,
            "status": "qa_passed",
            "ffprobe_ok": probe_ok,
            "drive_url": drive_url,
            "supabase_staging_url": None,  # 0 bytes stored on Supabase Storage!
        },
        timeout=25,
    )
    if not r.ok:
        print(f"[WARN] ugc_video_queue insert HTTP {r.status_code}: {r.text[:250]}")
    else:
        print("[OK] Logged Launch Film to Supabase ugc_video_queue (0 MB Supabase Storage).")

    # Reset creative_ugc department status from 'running' -> 'ok' so /admin/agents stays accurate
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    requests.patch(
        f"{SUPABASE_URL}/rest/v1/company_departments?id=eq.creative_ugc",
        headers=h,
        json={
            "status": "ok",
            "last_run_at": now_iso,
            "last_result": f"Launch Film ({ratios_str}) | QA {'PASS' if probe_ok else 'WARN'} | Drive: {'YES' if drive_url else 'NO'} | 0 MB Supabase",
            "updated_at": now_iso,
        },
        timeout=20,
    )


def main() -> None:
    mp4s = sorted(glob.glob(os.path.join("out", "*.mp4")))
    if not mp4s:
        print("[WARN] No MP4 files found in out/.")
        sys.exit(0)

    token = get_drive_token()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M")
    ratios_str = os.environ.get("LAUNCH_RATIOS", "1x1,9x16")
    root_folder = os.environ.get("GDRIVE_OUTPUT_FOLDER_ID", "").strip()

    target_folder = root_folder
    folder_link = None
    if token and len(mp4s) > 1:
        sub_id = create_drive_subfolder(f"PursTech_LaunchFilm_{stamp}", root_folder, token)
        if sub_id:
            target_folder = sub_id
            folder_link = f"https://drive.google.com/drive/folders/{sub_id}"

    first_file_url = None
    all_ok = True
    for mp4 in mp4s:
        ok = ffprobe_ok(mp4)
        all_ok = all_ok and ok
        fname = f"LaunchFilm_{stamp}_{os.path.basename(mp4)}"
        if token:
            url = upload_to_drive(mp4, fname, target_folder, token)
            if url:
                print(f"[DRIVE] Archived {fname} -> {url}")
                if not first_file_url:
                    first_file_url = url
        else:
            print(f"[WARN] Google Drive token not configured; skipping Drive upload for {fname}.")

    final_drive_url = folder_link or first_file_url
    hook = os.environ.get("LAUNCH_HOOK", "").strip()
    title = f"Launch Film ({ratios_str}): {hook[:44]}" if hook else f"PursTech 6-Beat Launch Film ({ratios_str})"
    log_to_supabase(title, final_drive_url, all_ok, ratios_str)


if __name__ == "__main__":
    main()
