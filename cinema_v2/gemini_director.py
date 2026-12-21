#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Gemini Creative Director & Supabase Storyboard Bridge
- Fetches an approved/auto-approved storyboard by ID from Supabase (`cinema_storyboards`).
- Atomically claims expired Smart Review Window drafts (`claim_due_smart_window_storyboards`)
  so busy days never miss a post even when /admin/creative is never opened.
- Calls Gemini 2.5 Flash (free tier REST API, zero extra pip deps) when auto-planning.
- Updates `cinema_storyboards.drive_url` & `status = 'rendered' | 'failed'` after archival.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from cinema_v2.director import (
    CinemaBlueprint,
    VALID_ARCS,
    VALID_AUDIO_MOODS,
    VALID_LIGHTING,
    VALID_ORB_STYLES,
    VALID_TEXTURES,
    from_storyboard_dict,
    get_blueprint,
)


def _sb_headers() -> tuple[str, dict[str, str]]:
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        return "", {}
    hdrs = {
        "apikey": key,
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    if not (key.startswith("sb_secret_") or key.startswith("sb_publishable_")):
        hdrs["Authorization"] = f"Bearer {key}"
    return url, hdrs


def _sb_req(method: str, path: str, payload: Any = None) -> Any:
    base, hdrs = _sb_headers()
    if not base:
        return None
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(f"{base}/rest/v1/{path}", data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else None


def fetch_director_settings() -> dict[str, Any] | None:
    try:
        rows = _sb_req("GET", "cinema_director_settings?id=eq.default&limit=1")
        if isinstance(rows, list) and rows:
            return rows[0]
    except Exception as e:
        print(f"[WARN] Could not read cinema_director_settings: {e}", flush=True)
    return None


def fetch_storyboard_row(storyboard_id: str) -> dict[str, Any] | None:
    if not storyboard_id:
        return None
    q = urllib.parse.quote(storyboard_id, safe="")
    rows = _sb_req("GET", f"cinema_storyboards?id=eq.{q}&limit=1")
    if isinstance(rows, list) and rows:
        return rows[0]
    return None


def claim_due_smart_window_storyboards(limit: int = 2) -> list[dict[str, Any]]:
    """
    Busy-proof autopilot worker check:
    If `cinema_director_settings.approval_mode == 'smart_window'`, finds pending_review
    storyboards whose `auto_approve_at <= now()` and atomically claims them by setting
    `status = 'rendering'` with a conditional filter (`status=eq.pending_review`).
    """
    settings = fetch_director_settings()
    if not settings or settings.get("approval_mode") != "smart_window":
        return []

    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    q_now = urllib.parse.quote(now_iso, safe="")
    try:
        due = _sb_req(
            "GET",
            f"cinema_storyboards?status=eq.pending_review&auto_approve_at=lte.{q_now}&or=(youtube_template.eq.cinema_v2,linkedin_template.eq.cinema_v2)&order=auto_approve_at.asc&limit={limit}",
        )
    except Exception as e:
        print(f"[WARN] Failed querying due storyboards: {e}", flush=True)
        return []

    if not isinstance(due, list) or not due:
        return []

    claimed: list[dict[str, Any]] = []
    for row in due:
        sid = str(row.get("id") or "").strip()
        if not sid:
            continue
        if row.get("youtube_template") != "cinema_v2" and row.get("linkedin_template") != "cinema_v2":
            continue
        q_id = urllib.parse.quote(sid, safe="")
        try:
            updated = _sb_req(
                "PATCH",
                f"cinema_storyboards?id=eq.{q_id}&status=eq.pending_review",
                {
                    "status": "rendering",
                    "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                },
            )
            if isinstance(updated, list) and updated:
                claimed.append(updated[0])
        except Exception as e:
            print(f"[WARN] Could not atomically claim storyboard {sid}: {e}", flush=True)
    return claimed


def update_storyboard_status(
    storyboard_id: str,
    status: str,
    drive_url: str | None = None,
) -> None:
    if not storyboard_id:
        return
    patch: dict[str, Any] = {
        "status": status,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if drive_url:
        patch["drive_url"] = drive_url
    q = urllib.parse.quote(storyboard_id, safe="")
    try:
        _sb_req("PATCH", f"cinema_storyboards?id=eq.{q}", patch)
    except Exception as e:
        print(f"[WARN] Failed to update cinema_storyboards status: {e}", flush=True)


def reset_creative_dept_ok() -> None:
    try:
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        _sb_req("PATCH", "company_departments?id=eq.creative_ugc", {"status": "ok", "updated_at": now})
    except Exception:
        pass


def load_blueprint_for_storyboard(storyboard_id: str) -> tuple[CinemaBlueprint, dict[str, Any]]:
    row = fetch_storyboard_row(storyboard_id)
    if not row:
        raise RuntimeError(f"Storyboard '{storyboard_id}' not found in Supabase cinema_storyboards.")
    return from_storyboard_dict(row), row


def generate_gemini_storyboard_cli(slug: str = "") -> CinemaBlueprint:
    """Optional CLI-side Gemini Creative Director call (falls back cleanly to get_blueprint if no key)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return get_blueprint(slug or "purstech-suite")

    target = slug or "image-to-excel"
    prompt = (
        f"You are the Creative Director for PursTech (74+ free client-side browser tools, zero uploads, zero logins). "
        f"Create a quiet-luxury ElevenLabs-style 24s obsidian video storyboard JSON for tool slug '{target}'. "
        f"Return STRICT JSON with keys: tool_name, hook_eyebrow (<=32 chars), form_title, form_field_1_label, "
        f"form_field_1_value, form_field_2_label, form_field_2_value, form_cta, instant_output_badge, "
        f"instant_output_text, beam_tokens (3 short UPPERCASE strings), contour_claims (3 pairs of [plain, accent] 1-word each), "
        f"demo_window_title, demo_rows (3 arrays of [col1, col2, col3]), spotlight_title, spotlight_sub, "
        f"bridge_left, bridge_right, code_horizon_lines (3 realistic JS lines each <= 56 chars), outro_positioning, "
        f"arc_id (one of {list(VALID_ARCS)}), lighting_id (one of {list(VALID_LIGHTING)}), "
        f"texture_id (one of {list(VALID_TEXTURES)}), audio_mood (one of {list(VALID_AUDIO_MOODS)}), "
        f"orb_style (one of {list(VALID_ORB_STYLES)})."
    )
    model = os.environ.get("GEMINI_TEXT_MODEL", "gemini-2.5-flash").strip()
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7},
    }
    try:
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            j = json.loads(resp.read().decode("utf-8"))
        txt = j["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(txt)
        parsed["slug"] = target
        return from_storyboard_dict(parsed, fallback_slug=target)
    except Exception as e:
        print(f"[WARN] Gemini CLI director fallback to local preset: {type(e).__name__}", flush=True)
        return get_blueprint(target)
