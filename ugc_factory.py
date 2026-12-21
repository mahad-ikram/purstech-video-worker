#!/usr/bin/env python3
"""
PursTech OS — Creative & UGC Marketing Department (Agency Studio v6.0)
Chromium HTML5/CSS3 Motion-Design Engine ($0.00/mo):
  - Live sitemap.xml tool discovery + HTTP 200 & non-404 DOM verification (NEVER films a 404 page)
  - Network-level CMP/AdSense/popup blocker via Playwright page.route() (zero privacy/cookie banners)
  - Strict Markdown sanitizer on all LLM outputs (zero **bold** artifacts)
  - Real HTML5/CSS3 + SVG Apple/Linear/Vercel studio templates rendered natively in Playwright Chromium
  - Retina 2x live interactive tool demo inside a frosted macOS/Arc glass window + animated cursor & click ripples
  - True CapCut/Hormozi kinetic captions synced to voiceover (cleanly hidden on End-Card)
  - 120 BPM copyright-free SaaS tech groove + transition whooshes & UI clicks
  - Dual-format render (9:16 1080x1920 @ 30fps + 2:3 1000x1500 @ 24fps) + ffprobe QA + exact Supabase schema
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import glob
import html
import json
import math
import os
import re
import statistics
import xml.etree.ElementTree as ET
import subprocess
import sys
import tempfile
import wave
from typing import Any

import edge_tts
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

SITE_BASE = "https://www.purstech.com"
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

VERIFIED_FALLBACK_SLUGS = [
    "youtube-thumbnail-downloader",
    "typing-speed-test",
    "image-compressor",
    "qr-code-generator",
    "json-formatter",
    "password-generator",
    "word-counter",
]

BLOCKED_DOMAINS = (
    "fundingchoicesmessages.google.com",
    "googlesyndication.com",
    "doubleclick.net",
    "googleadservices.com",
    "googletagmanager.com",
    "google-analytics.com",
    "adservice.google",
    "pagead2.googlesyndication.com",
)


def clean_text(val: Any, fallback: str = "") -> str:
    """Strips Markdown formatting (**bold**, __italic__, `code`, # headings, quotes)."""
    s = str(val or "").strip()
    s = re.sub(r"[*_`#]+", "", s)
    s = s.strip('"\' ')
    s = re.sub(r"\s+", " ", s)
    return s or fallback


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


def fetch_live_sitemap_tool_slugs() -> list[str]:
    """Fetches real live /tools/<slug> routes directly from purstech.com/sitemap.xml."""
    try:
        r = requests.get(f"{SITE_BASE}/sitemap.xml", timeout=20)
        if r.ok:
            slugs = [s.lower() for s in re.findall(r"https?://(?:www\.)?purstech\.com/tools/([a-zA-Z0-9-]+?)/?\s*</loc>", r.text)]
            seen = []
            for s in slugs:
                if s not in seen and s != "tools":
                    seen.append(s)
            if seen:
                print(f"[INFO] Loaded {len(seen)} live tool slugs from sitemap.xml")
                return seen
    except Exception as e:
        print(f"[WARN] sitemap.xml fetch fallback: {e}")
    return list(VERIFIED_FALLBACK_SLUGS)


def verify_slug_live(slug: str) -> bool:
    """Verifies tool URL returns HTTP 200 (never grepping raw Next.js RSC <script> payloads)."""
    try:
        r = requests.head(f"{SITE_BASE}/tools/{slug}", allow_redirects=True, timeout=12)
        if r.status_code == 200:
            return True
        r2 = requests.get(f"{SITE_BASE}/tools/{slug}", timeout=15)
        return r2.status_code == 200 and not bool(re.search(r"<title>\s*404\b", r2.text, re.I))
    except Exception:
        return False


def pick_next_slug(
    requested_slug: str,
    trends: list[str] | None = None,
    breakouts: list[dict[str, Any]] | None = None,
) -> str:
    if requested_slug and requested_slug.strip():
        cand = requested_slug.strip().lower()
        if verify_slug_live(cand):
            return cand
        print(f"[WARN] Requested slug '{cand}' returned 404; auto-selecting a verified live tool.")

    used: set[str] = set()
    if SUPABASE_URL and SUPABASE_KEY:
        for q_url in (
            f"{SUPABASE_URL}/rest/v1/ugc_video_queue?select=tool_slug&order=created_at.desc&limit=100",
            f"{SUPABASE_URL}/rest/v1/ugc_video_queue?select=tool_slug&limit=100",
        ):
            try:
                r = requests.get(q_url, headers=sb_headers(), timeout=15)
                if r.ok:
                    used = {str(row.get("tool_slug", "")).strip().lower() for row in r.json() if row.get("tool_slug")}
                    print(f"[INFO] Loaded {len(used)} previously filmed tool slugs from Supabase: {sorted(used)[:8]}")
                    break
                else:
                    print(f"[WARN] ugc_video_queue query HTTP {r.status_code}: {r.text[:160]}")
            except Exception as e:
                print(f"[WARN] ugc_video_queue query error: {e}")

    live_slugs = fetch_live_sitemap_tool_slugs()
    # Rotate starting offset by day+hour so we spread across all 70 tools cleanly
    rot = (dt.datetime.now(dt.timezone.utc).timetuple().tm_yday + dt.datetime.now(dt.timezone.utc).hour) % max(1, len(live_slugs))
    live_slugs = live_slugs[rot:] + live_slugs[:rot]
    unused = [s for s in live_slugs if s not in used]
    pool = unused if unused else live_slugs

    # Score pool against live Google Trends RSS + YouTube Competitor Breakouts
    trend_blob = " ".join((trends or []) + [str(b.get("title", "")) for b in (breakouts or [])]).lower()
    if trend_blob:
        def trend_score(sl: str) -> int:
            toks = [t for t in sl.split("-") if len(t) >= 3 and t not in ("tool", "free", "online", "generator")]
            return sum(2 for t in toks if t in trend_blob)
        pool = sorted(pool, key=trend_score, reverse=True)

    for s in pool:
        if verify_slug_live(s):
            return s
    return "youtube-thumbnail-downloader"



# ============================================================================
# YOUTUBE ALGORITHM INTELLIGENCE SUITE (Ported from MetaboMetric Production)
# 1. 0-Quota YouTube Search Autocomplete SEO Keyword Harvester
# 2. 0-Quota Google Trends US Tech/AI RSS Radar
# 3. 0-Quota Atom RSS + 1-Unit videos.list Competitor Outlier Radar
# 4. 100-Point YouTube Studio Retention Heatmap (elapsedVideoTimeRatio)
# 5. Self-Learning Script Lessons & Winning Hooks Feedback Loop
# ============================================================================

TECH_COMPETITOR_HANDLES = [
    "@KevinStratvert",
    "@Fireship",
    "@JeffSu",
    "@NetworkChuck",
    "@mattvidpro",
]
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def fetch_youtube_autocomplete(seed: str, limit: int = 10) -> list[str]:
    """0-quota live YouTube Search Autocomplete for exact real viewer search phrases."""
    try:
        r = requests.get(
            "https://suggestqueries.google.com/complete/search",
            params={"client": "firefox", "ds": "yt", "hl": "en", "gl": "us", "q": seed},
            timeout=12,
        )
        if r.ok:
            data = r.json()
            if isinstance(data, list) and len(data) >= 2 and isinstance(data[1], list):
                return [str(x).strip() for x in data[1][:limit] if x]
    except Exception:
        pass
    return []


def fetch_tech_google_trends_rss(geo: str = "US", limit: int = 15) -> list[str]:
    """0-quota real-time Google Trends US RSS headlines."""
    try:
        r = requests.get("https://trends.google.com/trending/rss", params={"geo": geo}, timeout=15)
        if r.ok:
            root = ET.fromstring(r.text)
            return [el.text.strip() for el in root.findall(".//item/title") if el.text][:limit]
    except Exception:
        pass
    return []


def scan_tech_competitor_breakouts(yt_token: str | None) -> list[dict[str, Any]]:
    """0-quota Atom RSS + 1-unit videos.list to spot tech/productivity videos hitting >=1.45x median views."""
    if not yt_token:
        return []
    vid_to_ch: dict[str, str] = {}
    vid_titles: dict[str, str] = {}
    hdrs = {"Authorization": f"Bearer {yt_token}"}
    for handle in TECH_COMPETITOR_HANDLES:
        try:
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "id", "forHandle": handle.lstrip("@")},
                headers=hdrs,
                timeout=12,
            )
            items = (r.json().get("items") or []) if r.ok else []
            if not items:
                continue
            cid = items[0]["id"]
            rr = requests.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", timeout=12)
            if not rr.ok:
                continue
            root = ET.fromstring(rr.text)
            for entry in root.findall("atom:entry", ATOM_NS)[:6]:
                vel = entry.find("yt:videoId", ATOM_NS)
                tel = entry.find("atom:title", ATOM_NS)
                if vel is not None and vel.text:
                    vid_to_ch[vel.text.strip()] = handle
                    vid_titles[vel.text.strip()] = (tel.text or "").strip() if tel is not None else ""
        except Exception:
            continue

    all_vids = list(vid_to_ch.keys())[:40]
    if not all_vids:
        return []
    try:
        vr = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "statistics,snippet", "id": ",".join(all_vids)},
            headers=hdrs,
            timeout=15,
        )
        items = (vr.json().get("items") or []) if vr.ok else []
        if vr.ok:
            log_quota("youtube", "videos.list", len(TECH_COMPETITOR_HANDLES) + 1)
    except Exception:
        return []

    by_ch: dict[str, list[float]] = {}
    rows = []
    for it in items:
        vid = it["id"]
        ch = vid_to_ch.get(vid, "")
        views = float((it.get("statistics") or {}).get("viewCount") or 0)
        by_ch.setdefault(ch, []).append(views)
        rows.append({"vid": vid, "channel": ch, "title": vid_titles.get(vid) or (it.get("snippet") or {}).get("title", ""), "views": int(views)})

    outliers = []
    for rw in rows:
        ch_v = by_ch.get(rw["channel"]) or [1.0]
        med = statistics.median(ch_v) if len(ch_v) >= 3 else max(1.0, sum(ch_v) / len(ch_v))
        mult = round(rw["views"] / max(1.0, med), 2)
        if mult >= 1.45 and rw["title"]:
            outliers.append({**rw, "multiple": mult})
    outliers.sort(key=lambda x: x["multiple"], reverse=True)
    return outliers[:6]


def fetch_100pt_retention_heatmap(video_id: str, yt_token: str) -> dict[str, Any]:
    """Queries YouTube Analytics API v2 elapsedVideoTimeRatio for true 100-bucket retention heatmap."""
    end_d = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    start_d = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%d")
    try:
        r = requests.get(
            "https://youtubeanalytics.googleapis.com/v2/reports",
            params={
                "ids": "channel==MINE",
                "startDate": start_d,
                "endDate": end_d,
                "dimensions": "elapsedVideoTimeRatio",
                "metrics": "audienceWatchRatio,relativeRetentionPerformance",
                "filters": f"video=={video_id}",
            },
            headers={"Authorization": f"Bearer {yt_token}"},
            timeout=20,
        )
        if not r.ok:
            return {}
        rows = r.json().get("rows") or []
        if not rows:
            return {}
        intro_vals = [float(rw[1]) * 100.0 for rw in rows if float(rw[0]) <= 0.15]
        avg_ret = round(sum(float(rw[1]) * 100.0 for rw in rows) / len(rows), 1)
        peaks = [round(float(rw[0]), 2) for rw in rows if len(rw) >= 3 and float(rw[2] or 0) >= 1.15]
        return {
            "intro_retention_pct": round(min(intro_vals), 1) if intro_vals else avg_ret,
            "avg_retention_pct": avg_ret,
            "rewatch_peaks": peaks[:3],
        }
    except Exception:
        return {}


def run_youtube_feedback_loop(yt_token: str | None) -> dict[str, Any]:
    """Pulls recent PursTech Shorts views & 100-pt retention heatmaps to teach the AI winning hooks."""
    intel: dict[str, Any] = {"winning_titles": [], "avoid_notes": [], "avg_intro_pct": None, "best_hour_utc": None, "scheduled_dates": [], "scanned": 0}
    if not yt_token:
        return intel
    hdrs = {"Authorization": f"Bearer {yt_token}"}
    try:
        ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "contentDetails", "mine": "true"}, headers=hdrs, timeout=15)
        items = (ch.json().get("items") or []) if ch.ok else []
        if not items:
            return intel
        uploads_pid = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = requests.get("https://www.googleapis.com/youtube/v3/playlistItems", params={"part": "contentDetails", "playlistId": uploads_pid, "maxResults": 15}, headers=hdrs, timeout=15)
        vids = [it["contentDetails"]["videoId"] for it in ((pl.json().get("items") or []) if pl.ok else [])]
        if not vids:
            return intel
        vr = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet,statistics,status", "id": ",".join(vids)}, headers=hdrs, timeout=15)
        videos = (vr.json().get("items") or []) if vr.ok else []
        if not videos:
            return intel
        views_list = [float((v.get("statistics") or {}).get("viewCount") or 0) for v in videos]
        med = statistics.median(views_list) if len(views_list) >= 3 else max(10.0, sum(views_list) / len(views_list))
        intros = []
        for idx, v in enumerate(videos[:8]):
            vid = v["id"]
            title = (v.get("snippet") or {}).get("title", "")
            views = float((v.get("statistics") or {}).get("viewCount") or 0)
            hm = fetch_100pt_retention_heatmap(vid, yt_token) if idx < 5 else {}
            if hm.get("intro_retention_pct"):
                intros.append(hm["intro_retention_pct"])
                if hm["intro_retention_pct"] < 62.0:
                    intel["avoid_notes"].append(f"Hook dropped early ({hm['intro_retention_pct']}% intro) on '{title[:45]}' -> open with a sharper visual pain-point in first 1.5s.")
            if views >= max(50.0, med * 1.4):
                intel["winning_titles"].append(f"{title} ({int(views)} views)")
        sched_dates = []
        for v in videos:
            pa = (v.get("status") or {}).get("publishAt") or ""
            if len(pa) >= 10:
                sched_dates.append(pa[:10])
        intel["scheduled_dates"] = sorted(set(sched_dates))
        hour_views: dict[int, list[float]] = {}
        for v in videos:
            pub_str = (v.get("snippet") or {}).get("publishedAt") or ""
            try:
                hr = dt.datetime.fromisoformat(pub_str.replace("Z", "+00:00")).hour
                hour_views.setdefault(hr, []).append(float((v.get("statistics") or {}).get("viewCount") or 0))
            except Exception:
                pass
        if len(videos) >= 6 and hour_views:
            best_hr = max(hour_views.items(), key=lambda kv: sum(kv[1]) / max(1, len(kv[1])))[0]
            intel["best_hour_utc"] = best_hr
        intel["scanned"] = len(videos)
        if intros:
            intel["avg_intro_pct"] = round(sum(intros) / len(intros), 1)
        print(f"[ALGO INTEL] Scanned {intel['scanned']} videos | avg_intro={intel['avg_intro_pct']}% | best_hr={intel['best_hour_utc']} UTC | winners={len(intel['winning_titles'])}")
    except Exception as e:
        print(f"[WARN] YouTube feedback loop skipped: {e}")
    return intel


def build_youtube_seo_description(summary_line: str, bullets: list[str], slug: str, hashtags: list[str]) -> str:
    """Algorithm-first YouTube Shorts description: keyword + clickable link in top 2 lines + crisp hashtags."""
    tool_url = f"{SITE_BASE}/tools/{slug}"
    clean_tags = []
    for h in hashtags:
        t = "#" + re.sub(r"[^a-zA-Z0-9]", "", str(h))
        if len(t) > 2 and t.lower() not in [x.lower() for x in clean_tags]:
            clean_tags.append(t)
    if "#Shorts" not in clean_tags:
        clean_tags.insert(0, "#Shorts")
    if "#PursTech" not in clean_tags:
        clean_tags.append("#PursTech")
    b_lines = "\n".join(f"• {b}" for b in bullets[:3])
    return (
        f"{summary_line}\n"
        f"Try it 100% free (no login): {tool_url}\n\n"
        f"Why creators & developers switch to PursTech:\n"
        f"{b_lines}\n\n"
        f"Explore 70+ free browser-based tools: {SITE_BASE}\nComment which free tool you want us to build next!\n\n"
        f"{' '.join(clean_tags[:5])}"
    )

def generate_agency_script(slug: str, seo_keywords: list[str] | None = None, algo_intel: dict[str, Any] | None = None, breakouts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Generates a tight, tool-specific agency script and sanitizes all Markdown."""
    tool_name = slug.replace("-", " ").title()
    words_list = tool_name.split()
    h1_fb = " ".join(words_list[:2]).upper() if len(words_list) >= 2 else "FREE BROWSER"
    h2_fb = (" ".join(words_list[2:4]).upper() if len(words_list) > 2 else "IN 1 CLICK")

    fallback = {
        "hook_kicker": "STOP PAYING FOR SUBSCRIPTIONS",
        "hook_line1": h1_fb,
        "hook_line2": h2_fb,
        "narration": (
            f"Stop wasting time on sketchy websites for a {tool_name}. "
            f"PursTech runs straight inside your browser with instant results and zero watermarks. "
            f"Just open the tool, drop in your input, and finish in one click with complete privacy on your device. "
            f"Try {tool_name} and seventy other free tools right now at PursTech dot com."
        ),
        "bullets": ["Instant 1-Click Results", "100% Private In-Browser", "Zero Login or Watermarks"],
        "title": f"Free {tool_name} Online (No Login) | PursTech",
        "caption": f"Stop paying for {tool_name} tools. Try it free at {SITE_BASE}/tools/{slug} #purstech #freetools #productivity #webtools",
    }

    kw_hint = ", ".join((seo_keywords or [])[:8]) or f"free {tool_name.lower()}, {tool_name.lower()} online"
    win_hint = "; ".join(((algo_intel or {}).get("winning_titles") or [])[:3]) or "None yet"
    avoid_hint = "; ".join(((algo_intel or {}).get("avoid_notes") or [])[:2]) or "Keep first 1.5s ultra-punchy"
    brk_hint = "; ".join([f"{b['title']} ({b['multiple']}x)" for b in (breakouts or [])[:3]]) or "None"

    prompt = (
        f"You are a senior YouTube Shorts algorithm strategist & SaaS motion-graphics creative director writing a high-retention 16-second vertical reel "
        f"for the free browser tool '{tool_name}' on PursTech ({SITE_BASE}/tools/{slug}).\n"
        f"LIVE YOUTUBE SEARCH AUTOCOMPLETE KEYWORDS: {kw_hint}\n"
        f"CHANNEL RETENTION & WINNING HOOKS: Winners=[{win_hint}] | Fix=[{avoid_hint}]\n"
        f"TRENDING TECH BREAKOUT TITLES: {brk_hint}\n"
        f"IMPORTANT: Plain text ONLY — NEVER use markdown asterisks (**), underscores, hashes, or emojis anywhere.\n"
        f"Return STRICT JSON ONLY with keys:\n"
        f"- hook_kicker: 3-4 punchy uppercase plain words (e.g. 'STOP USING SKETCHY SITES')\n"
        f"- hook_line1: EXACTLY 2 short bold uppercase words (max 15 chars total) SPECIFIC to '{tool_name}' (e.g. '4K YOUTUBE', 'INSTANT PDF')\n"
        f"- hook_line2: EXACTLY 2 short bold uppercase words (max 15 chars total) completing the punchline (e.g. 'THUMBS FREE', 'IN 1 CLICK')\n"
        f"- narration: 42-48 spoken words in ONE smooth continuous flow, naturally weaving the #1 search keyword, NEVER use possessive PursTech's (say PursTech instead), ending smoothly with 'Try it free right now at PursTech dot com.'\n"
        f"- bullets: array of EXACTLY 3 ultra-punchy plain benefits (3-4 words each, specific to '{tool_name}')\n"
        f"- title: high-CTR YouTube Shorts search+curiosity title <= 70 chars packing the top autocomplete keyword\n"
        f"- alt_title: second A/B test YouTube title <= 70 chars with a different curiosity angle\n"
        f"- summary_line: 1 punchy SEO opening sentence for YouTube description packing the top keyword\n"
        f"- hashtags: array of 4 concise hashtags without # (e.g. ['Shorts','PursTech','FreeTools','Productivity'])\n"
        f"- tags: array of 10-14 high-intent YouTube search tags combining the autocomplete keywords\n"
    )

    raw_data = dict(fallback)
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
                    raw_data = {**fallback, **json.loads(r.json()["choices"][0]["message"]["content"])}
                    break
            elif prov == "gemini" and GEMINI_API_KEY:
                for gmodel in ("gemini-2.5-flash", "gemini-2.5-flash-lite"):
                    r = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{gmodel}:generateContent",
                        headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                        json={"contents": [{"parts": [{"text": prompt}]}]},
                        timeout=25,
                    )
                    if r.ok:
                        log_quota("gemini", gmodel, 1)
                        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        m = re.search(r"\{[\s\S]*\}", txt)
                        if m:
                            raw_data = {**fallback, **json.loads(m.group(0))}
                            break
                if raw_data != fallback:
                    break
        except Exception as e:
            print(f"[WARN] {prov} script fallback: {e}")

    bullets_clean = [clean_text(b) for b in (raw_data.get("bullets") or fallback["bullets"]) if clean_text(b)][:3]
    while len(bullets_clean) < 3:
        bullets_clean.append(fallback["bullets"][len(bullets_clean)])

    hashtags_clean = [clean_text(h) for h in (raw_data.get("hashtags") or ["Shorts", "PursTech", "FreeTools", "WebTools"]) if clean_text(h)][:5]
    tags_raw = list(raw_data.get("tags") or []) + list(seo_keywords or []) + ["PursTech", "FreeTools", "Shorts", tool_name]
    tags_clean = []
    total_tag_chars = 0
    for tg in tags_raw:
        t = re.sub(r'[<>\"\']+', "", clean_text(tg))[:38].strip()
        if not t or t.lower() in [x.lower() for x in tags_clean]:
            continue
        if total_tag_chars + len(t) + 2 > 440:
            break
        tags_clean.append(t)
        total_tag_chars += len(t) + 2
    summary_line = clean_text(raw_data.get("summary_line"), f"Use {tool_name} 100% free in your browser with zero login or watermarks.")
    seo_desc = build_youtube_seo_description(summary_line, bullets_clean, slug, hashtags_clean)
    return {
        "hook_kicker": clean_text(raw_data.get("hook_kicker"), fallback["hook_kicker"]).upper(),
        "hook_line1": clean_text(raw_data.get("hook_line1"), fallback["hook_line1"]).upper(),
        "hook_line2": clean_text(raw_data.get("hook_line2"), fallback["hook_line2"]).upper(),
        "narration": re.sub(r"\bPursTech['’]s\b", "PursTech", clean_text(raw_data.get("narration"), fallback["narration"]), flags=re.IGNORECASE),
        "bullets": bullets_clean,
        "title": clean_text(raw_data.get("title"), fallback["title"])[:78],
        "alt_title": clean_text(raw_data.get("alt_title"), fallback["title"])[:78],
        "caption": seo_desc,
        "tags": tags_clean[:15],
    }


async def synthesize_tts_with_word_timings(text: str, out_mp3: str) -> list[dict]:
    """Resilient TTS: tries 4 studio Edge-TTS voices with backoff, then falls back to Groq TTS."""
    voices = [
        ("en-US-AndrewNeural", "+8%"),
        ("en-US-BrianNeural", "+6%"),
        ("en-US-ChristopherNeural", "+6%"),
        ("en-US-GuyNeural", "+6%"),
    ]
    last_err = None
    for attempt, (voice, rate) in enumerate(voices):
        try:
            comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
            words = []
            audio_bytes = bytearray()
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    audio_bytes.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start_s = chunk["offset"] / 10_000_000.0
                    dur_s = chunk["duration"] / 10_000_000.0
                    words.append({"word": chunk["text"], "start": start_s, "end": start_s + dur_s})
            if len(audio_bytes) > 4000:
                with open(out_mp3, "wb") as f:
                    f.write(audio_bytes)
                if attempt > 0:
                    print(f"[TTS] Succeeded on fallback voice: {voice}")
                return words
        except Exception as e:
            last_err = e
            print(f"[WARN] Edge-TTS voice {voice} failed: {e}")
            await asyncio.sleep(2.0 * (attempt + 1))

    # Secondary fallback: Groq TTS (free tier, uses existing GROQ_API_KEY)
    if GROQ_API_KEY:
        for model, v_name in (("canopylabs/orpheus-v1-english", "troy"), ("playai-tts", "Fritz-PlayAI")):
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/audio/speech",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                    json={"model": model, "voice": v_name, "input": text, "response_format": "wav"},
                    timeout=45,
                )
                if r.ok and len(r.content) > 4000:
                    tmp_wav = out_mp3 + ".groq.wav"
                    with open(tmp_wav, "wb") as f:
                        f.write(r.content)
                    subprocess.run(["ffmpeg", "-y", "-i", tmp_wav, "-c:a", "libmp3lame", "-b:a", "128k", out_mp3], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    print(f"[TTS] Succeeded on Groq fallback TTS ({model}/{v_name})")
                    return []
            except Exception as e:
                print(f"[WARN] Groq TTS ({model}) failed: {e}")

    raise RuntimeError(f"All TTS providers failed. Last error: {last_err}")


def ensure_word_timings(words: list[dict], narration: str, voice_dur: float) -> list[dict]:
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

    chords = [
        (220.00, 261.63, 329.63),
        (174.61, 220.00, 261.63),
        (196.00, 261.63, 329.63),
        (196.00, 246.94, 293.66),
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
        pad[i0:i1] += (
            0.032 * np.sin(2 * math.pi * f1 * seg_t)
            + 0.022 * np.sin(2 * math.pi * f2 * seg_t)
            + 0.016 * np.sin(2 * math.pi * f3 * seg_t)
            + 0.018 * np.sin(2 * math.pi * (f1 * 0.5) * seg_t)
        ) * local_env

    beat_len = 0.5
    perc = np.zeros(n, dtype=np.float64)
    for b in range(int(dur_sec / beat_len)):
        k0 = int(b * beat_len * sr)
        k_len = int(0.14 * sr)
        if k0 + k_len < n:
            kt = np.linspace(0, 0.14, k_len)
            perc[k0:k0 + k_len] += 0.095 * np.sin(2 * math.pi * (115.0 * np.exp(-kt * 28.0) + 46.0) * kt) * np.exp(-kt * 22.0)
        h0 = int((b + 0.5) * beat_len * sr)
        h_len = int(0.035 * sr)
        if h0 + h_len < n:
            ht = np.linspace(0, 0.035, h_len)
            hat = np.diff(rng.normal(0, 0.018, h_len) * np.exp(-ht * 95.0), prepend=0.0)
            perc[h0:h0 + h_len] += hat

    sfx = np.zeros(n, dtype=np.float64)
    for bt in beat_times:
        i0 = int(max(0.0, bt - 0.12) * sr)
        w_len = int(0.32 * sr)
        if 0 <= i0 < n - w_len:
            wt = np.linspace(0, 0.32, w_len)
            env = np.sin(math.pi * wt / 0.32) ** 2
            swoosh = np.convolve(rng.normal(0, 0.055, w_len), np.ones(12) / 12.0, mode="same") * env
            sub_hit = 0.075 * np.sin(2 * math.pi * (140.0 * np.exp(-wt * 10.0) + 55.0) * wt) * env
            sfx[i0:i0 + w_len] += swoosh + sub_hit

    for ct in click_times:
        i0 = int(ct * sr)
        c_len = int(0.045 * sr)
        if 0 <= i0 < n - c_len:
            ct_arr = np.linspace(0, 0.045, c_len)
            sfx[i0:i0 + c_len] += 0.11 * np.sin(2 * math.pi * 1150.0 * ct_arr) * np.exp(-ct_arr * 120.0)

    mix = pad + perc + sfx
    fade = np.minimum(1.0, np.minimum(t / 0.35, np.maximum(0.0, (dur_sec - t) / 0.85)))
    samples = np.int16(np.clip(mix * fade, -0.95, 0.95) * 32767)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())



def pick_music_track(slug: str) -> str | None:
    """Picks a royalty-free track from ./music/ (*.mp3, *.wav, *.m4a) if present."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    music_dir = os.path.join(base_dir, "music")
    tracks = sorted(
        glob.glob(os.path.join(music_dir, "*.mp3"))
        + glob.glob(os.path.join(music_dir, "*.wav"))
        + glob.glob(os.path.join(music_dir, "*.m4a"))
    )
    if not tracks:
        return None
    idx = (dt.datetime.now(dt.timezone.utc).timetuple().tm_yday + sum(ord(c) for c in slug)) % len(tracks)
    return tracks[idx]


def make_sfx_only_wav(dur_sec: float, beat_times: list[float], click_times: list[float], out_wav: str, sr: int = 44100):
    """Synthesizes crisp transition whooshes & UI click pops without synth bed (for layering over real MP3 music)."""
    n = int(dur_sec * sr)
    rng = np.random.default_rng(77)
    sfx = np.zeros(n, dtype=np.float64)
    for bt in beat_times:
        i0 = int(max(0.0, bt - 0.12) * sr)
        w_len = int(0.32 * sr)
        if 0 <= i0 < n - w_len:
            wt = np.linspace(0, 0.32, w_len)
            env = np.sin(math.pi * wt / 0.32) ** 2
            swoosh = np.convolve(rng.normal(0, 0.055, w_len), np.ones(12) / 12.0, mode="same") * env
            sub_hit = 0.075 * np.sin(2 * math.pi * (140.0 * np.exp(-wt * 10.0) + 55.0) * wt) * env
            sfx[i0:i0 + w_len] += swoosh + sub_hit
    for ct in click_times:
        i0 = int(ct * sr)
        c_len = int(0.045 * sr)
        if 0 <= i0 < n - c_len:
            ct_arr = np.linspace(0, 0.045, c_len)
            sfx[i0:i0 + c_len] += 0.11 * np.sin(2 * math.pi * 1150.0 * ct_arr) * np.exp(-ct_arr * 120.0)
    samples = np.int16(np.clip(sfx, -0.95, 0.95) * 32767)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())


def mix_audio_with_sidechain(tts_mp3: str, dur: float, beat_times: list[float], click_times: list[float], slug: str, tmp: str, out_m4a: str):
    """Mixes VO + real MP3 music (beat-drop seek + FFmpeg sidechain ducking + alimiter) + SFX, with zero-crash fallback."""
    track = pick_music_track(slug)
    if track:
        try:
            tr_dur = ffprobe_duration(track)
            seek_s = 12.0 if tr_dur >= 45.0 else (4.0 if tr_dur >= 25.0 else 0.0)
            print(f"[AUDIO] Sidechain-ducked music: {os.path.basename(track)} (seek {seek_s:.0f}s into beat)")
            sfx_wav = os.path.join(tmp, "sfx.wav")
            make_sfx_only_wav(dur, beat_times, click_times, sfx_wav)
            fade_out_st = max(0.2, dur - 0.85)
            fc = (
                f"[0:a]aresample=44100,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15:p=0.92,volume=1.15,asplit=2[vo][vo_sc];"
                f"[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_st:.3f}:d=0.85,volume=0.22[bgm_raw];"
                f"[bgm_raw][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=18:release=260:makeup=1[bgm_duck];"
                f"[2:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.38[sfx];"
                f"[vo][bgm_duck][sfx]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.95[a]"
            )
            cmd = ["ffmpeg", "-y", "-i", tts_mp3, "-vn", "-stream_loop", "-1"]
            if seek_s > 0:
                cmd += ["-ss", f"{seek_s:.1f}"]
            cmd += ["-i", track, "-i", sfx_wav, "-filter_complex", fc, "-map", "[a]", "-t", f"{dur:.3f}", "-c:a", "aac", "-b:a", "128k", out_m4a]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception as e:
            print(f"[WARN] MP3 music mix failed ({e}); falling back to built-in 120 BPM groove.")

    print("[AUDIO] Using built-in 120 BPM SaaS synth groove + SFX")
    bed_wav = os.path.join(tmp, "bed.wav")
    make_studio_beat_and_sfx(dur, beat_times, click_times, bed_wav)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", tts_mp3, "-i", bed_wav,
            "-filter_complex", "[0:a]aresample=44100,dynaudnorm=f=150:g=15:p=0.92,volume=1.15[v];[1:a]aresample=44100,volume=0.30[b];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",
            "-map", "[a]", "-c:a", "aac", "-b:a", "128k", out_m4a,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        text=True,
    ).strip()
    return float(out)


def ffprobe_qa(path: str, min_w: int, min_h: int) -> bool:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,duration", "-of", "json", path],
            text=True,
        )
        streams = json.loads(out).get("streams") or []
        v_st = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_st = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if not v_st or not a_st:
            print(f"ffprobe QA [{os.path.basename(path)}]: MISSING VIDEO OR AUDIO STREAM -> FAIL")
            return False
        w, h, dur = int(v_st["width"]), int(v_st["height"]), float(v_st.get("duration") or 0)
        ok = (w >= min_w and h >= min_h and dur >= 4.0 and os.path.getsize(path) > 100_000)
        print(f"ffprobe QA [{os.path.basename(path)}]: {w}x{h}, {dur:.1f}s, audio={a_st.get('codec_name')} -> {'PASS' if ok else 'FAIL'}")
        return ok
    except Exception as e:
        print(f"ffprobe QA error: {e}")
        return False


def build_studio_html_shell(body_html: str, w: int, h: int) -> str:
    """Luxury Apple/Linear/Vercel dark-studio HTML5/CSS3 base shell rendered in Chromium."""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {w}px; height: {h}px; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', 'Liberation Sans', sans-serif;
    background: #060814;
    color: #fff;
    position: relative;
  }}
  .mesh {{
    position: absolute; inset: 0;
    background:
      radial-gradient(circle at 20% 16%, rgba(124, 58, 237, 0.42), transparent 46%),
      radial-gradient(circle at 82% 78%, rgba(6, 182, 212, 0.36), transparent 48%),
      radial-gradient(circle at 50% 48%, rgba(30, 27, 75, 0.55), transparent 60%);
  }}
  .grid {{
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(148, 163, 184, 0.16) 1.5px, transparent 1.5px);
    background-size: 42px 42px;
    mask-image: radial-gradient(circle at 50% 45%, black 35%, transparent 90%);
  }}
  .top-pill {{
    position: absolute; top: {int(h * 0.036)}px; left: 50%; transform: translateX(-50%);
    display: inline-flex; align-items: center; gap: 12px;
    padding: 12px 28px; border-radius: 999px;
    background: rgba(15, 23, 42, 0.72);
    border: 1.5px solid rgba(139, 92, 246, 0.45);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    font-size: {int(w * 0.025)}px; font-weight: 800; letter-spacing: 0.11em;
    color: #c4b5fd; white-space: nowrap;
  }}
  .top-dot {{
    width: 10px; height: 10px; border-radius: 50%;
    background: #22d3ee; box-shadow: 0 0 12px #22d3ee;
  }}
  .stage {{ position: relative; z-index: 2; width: 100%; height: 100%; }}
</style>
</head>
<body>
  <div class="mesh"></div>
  <div class="grid"></div>
  <div class="top-pill"><span class="top-dot"></span>PURSTECH.COM &nbsp;•&nbsp; 70+ FREE BROWSER TOOLS</div>
  <div class="stage">{body_html}</div>
</body>
</html>"""


def render_studio_assets_in_chromium(
    slug: str, script: dict, out_dir: str, sizes: list[tuple[int, int]], num_demo_frames: int = 30
) -> tuple[list[str], dict[tuple[int, int], dict[str, str]]]:
    """Single Chromium session: captures live verified tool frames + renders HTML5/CSS3 studio plates."""
    url = f"{SITE_BASE}/tools/{slug}"
    demo_frames: list[str] = []
    studio_plates: dict[tuple[int, int], dict[str, str]] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Capture Retina 2x live interactive tool frames with network-level CMP/Ad blocker
        ctx = browser.new_context(viewport={"width": 620, "height": 820}, device_scale_factor=2, color_scheme="dark")
        page = ctx.new_page()
        page.route(
            "**/*",
            lambda route: route.abort() if any(d in route.request.url for d in BLOCKED_DOMAINS) else route.continue_(),
        )
        resp = page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(1200)

        body_txt = (page.inner_text("body") or "").lower()
        if (resp and resp.status >= 400) or "this page could not be found" in body_txt:
            browser.close()
            raise RuntimeError(f"Tool URL {url} rendered a 404 page — aborting render.")

        # Strip remaining cookie banners, floating AI chat bubble, header/nav
        page.evaluate(
            """() => {
                const sels = [
                    '[class*="cookie"]', '[id*="cookie"]', '[aria-label*="cookie" i]',
                    '.adsbygoogle', 'ins.adsbygoogle', '[class*="consent"]',
                    'header', 'nav', '[class*="fc-consent"]', '.fc-consent-root'
                ];
                sels.forEach(s => document.querySelectorAll(s).forEach(el => el.remove()));
                document.querySelectorAll('button, div, aside').forEach(el => {
                    const txt = (el.innerText || '').trim();
                    const st = window.getComputedStyle(el);
                    if (st.position === 'fixed' && (txt.includes('PursTech AI') || txt.includes('Do Not Sell') || txt.includes('Cookie'))) {
                        el.remove();
                    }
                });
                document.body.style.overflowX = 'hidden';
            }"""
        )
        page.wait_for_timeout(350)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        # Capture ONE ultra-sharp Retina 2x tall viewport for silky-smooth 30fps pixel-by-pixel scroll
        fp = os.path.join(out_dir, "demo_tall_retina.png")
        page.screenshot(path=fp, full_page=True)
        demo_frames.append(fp)
        ctx.close()

        # 2. Render Apple/Linear-grade HTML5/CSS3 Studio Plates for each target resolution
        kicker = html.escape(script["hook_kicker"])
        h1 = html.escape(script["hook_line1"])
        h2 = html.escape(script["hook_line2"])
        bullets = [html.escape(b) for b in script["bullets"][:3]]
        url_disp = html.escape(f"purstech.com/tools/{slug}")
        short_url = url_disp if len(url_disp) <= 34 else url_disp[:31] + "..."

        icons_svg = [
            '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#060814" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
            '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#060814" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
            '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#060814" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>',
        ]

        for (w, h) in sizes:
            tag = f"{w}x{h}"
            plates = {}
            sctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            sp = sctx.new_page()

            # Plate A: Clean Studio Background
            sp.set_content(build_studio_html_shell("", w, h))
            p_bg = os.path.join(out_dir, f"plate_bg_{tag}.png")
            sp.screenshot(path=p_bg)
            plates["bg"] = p_bg

            # Plate B: Beat 1 — Luxury Kinetic Hook
            hook_html = f"""
            <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 {int(w*0.07)}px;margin-top:-{int(h*0.09)}px;text-align:center;">
              <div style="display:inline-flex;align-items:center;gap:10px;padding:14px 32px;border-radius:999px;background:linear-gradient(135deg,#f43f5e,#e11d48);box-shadow:0 12px 35px rgba(225,29,72,0.45);font-size:{int(w*0.032)}px;font-weight:900;letter-spacing:0.08em;margin-bottom:38px;">
                {kicker}
              </div>
              <div style="font-size:{int(w*0.086)}px;font-weight:900;line-height:1.08;letter-spacing:-0.035em;color:#ffffff;text-shadow:0 12px 40px rgba(0,0,0,0.65);margin-bottom:16px;">
                {h1}
              </div>
              <div style="font-size:{int(w*0.090)}px;font-weight:900;line-height:1.08;letter-spacing:-0.035em;background:linear-gradient(90deg,#22d3ee 0%,#818cf8 55%,#c084fc 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;filter:drop-shadow(0 10px 28px rgba(34,211,238,0.32));">
                {h2}
              </div>
              <div style="width:{int(w*0.36)}px;height:8px;border-radius:999px;background:linear-gradient(90deg,#22d3ee,#8b5cf6);margin-top:42px;box-shadow:0 0 24px rgba(139,92,246,0.65);"></div>
              <div style="margin-top:34px;font-size:{int(w*0.028)}px;font-weight:700;letter-spacing:0.14em;color:#94a3b8;">
                LIVE BROWSER DEMO BELOW
              </div>
            </div>"""
            sp.set_content(build_studio_html_shell(hook_html, w, h))
            p_hook = os.path.join(out_dir, f"plate_hook_{tag}.png")
            sp.screenshot(path=p_hook)
            plates["hook"] = p_hook

            # Plate C: Beat 2 — Frosted macOS/Arc Browser Studio Frame
            win_w = int(w * 0.89)
            chrome_h = int(h * 0.038)
            vp_h = int(h * 0.54)
            win_h = vp_h + chrome_h + 16
            win_y = int(h * 0.102)
            browser_html = f"""
            <div style="position:absolute;top:{win_y}px;left:50%;transform:translateX(-50%);width:{win_w}px;height:{win_h}px;border-radius:28px;background:rgba(15,23,42,0.88);border:2px solid rgba(139,92,246,0.55);box-shadow:0 28px 80px rgba(0,0,0,0.75), 0 0 60px rgba(108,58,255,0.22);overflow:hidden;">
              <div style="height:{chrome_h}px;background:linear-gradient(180deg,rgba(30,41,59,0.95),rgba(15,23,42,0.95));border-bottom:1px solid rgba(255,255,255,0.08);display:flex;align-items:center;justify-content:space-between;padding:0 22px;">
                <div style="display:flex;gap:10px;">
                  <span style="width:13px;height:13px;border-radius:50%;background:#ef4444;"></span>
                  <span style="width:13px;height:13px;border-radius:50%;background:#f59e0b;"></span>
                  <span style="width:13px;height:13px;border-radius:50%;background:#22c55e;"></span>
                </div>
                <div style="padding:5px 22px;border-radius:999px;background:rgba(2,6,23,0.65);border:1px solid rgba(255,255,255,0.08);font-size:{int(w*0.021)}px;font-weight:600;color:#cbd5e1;letter-spacing:0.01em;">
                  {short_url}
                </div>
                <div style="display:inline-flex;align-items:center;gap:7px;padding:5px 14px;border-radius:999px;background:rgba(16,185,129,0.2);border:1px solid rgba(16,185,129,0.6);font-size:{int(w*0.019)}px;font-weight:800;color:#34d399;">
                  <span style="width:8px;height:8px;border-radius:50%;background:#10b981;box-shadow:0 0 8px #10b981;"></span>LIVE
                </div>
              </div>
            </div>"""
            sp.set_content(build_studio_html_shell(browser_html, w, h))
            p_browser = os.path.join(out_dir, f"plate_browser_{tag}.png")
            sp.screenshot(path=p_browser)
            plates["browser"] = p_browser
            plates["vp_box"] = json.dumps({
                "x": (w - win_w) // 2 + 8,
                "y": win_y + chrome_h + 6,
                "w": win_w - 16,
                "h": vp_h,
            })

            # Plate D: Beat 3 — Apple/Linear Bento Value Proof Cards (1, 2, 3 staggered states)
            for count in (1, 2, 3):
                cards_html = ""
                for idx in range(count):
                    cards_html += f"""
                    <div style="display:flex;align-items:center;gap:26px;padding:28px 34px;border-radius:26px;background:linear-gradient(135deg,rgba(30,41,59,0.82),rgba(15,23,42,0.92));border:1.5px solid rgba(99,102,241,0.45);box-shadow:0 20px 45px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.12);width:100%;">
                      <div style="width:68px;height:68px;border-radius:18px;background:linear-gradient(135deg,#22d3ee,#818cf8);display:flex;align-items:center;justify-content:center;flex-shrink:0;box-shadow:0 8px 24px rgba(34,211,238,0.35);">
                        {icons_svg[idx]}
                      </div>
                      <div style="text-align:left;">
                        <div style="font-size:{int(w*0.022)}px;font-weight:800;letter-spacing:0.12em;color:#38bdf8;margin-bottom:6px;">ADVANTAGE 0{idx+1}</div>
                        <div style="font-size:{int(w*0.044)}px;font-weight:800;color:#ffffff;letter-spacing:-0.015em;line-height:1.15;">{bullets[idx]}</div>
                      </div>
                    </div>"""
                b3_html = f"""
                <div style="position:absolute;top:{int(h*0.145)}px;left:0;right:0;padding:0 {int(w*0.065)}px;display:flex;flex-direction:column;align-items:center;">
                  <div style="font-size:{int(w*0.030)}px;font-weight:800;letter-spacing:0.16em;color:#22d3ee;margin-bottom:14px;">WHY CREATORS SWITCH</div>
                  <div style="font-size:{int(w*0.068)}px;font-weight:900;letter-spacing:-0.03em;margin-bottom:44px;text-align:center;">Built for Speed &amp; Privacy</div>
                  <div style="display:flex;flex-direction:column;gap:24px;width:100%;">{cards_html}</div>
                </div>"""
                sp.set_content(build_studio_html_shell(b3_html, w, h))
                p_b3 = os.path.join(out_dir, f"plate_b3_{count}_{tag}.png")
                sp.screenshot(path=p_b3)
                plates[f"b3_{count}"] = p_b3

            # Plate E: Beat 4 — Official PursTech Vector Crest & Brand End-Card
            url_font_sz = int(w * (0.038 if len(url_disp) < 34 else (0.032 if len(url_disp) < 46 else 0.026)))
            crest_sz = int(w * 0.37)
            end_html = f"""
            <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 {int(w*0.07)}px;text-align:center;">
              <div style="width:{crest_sz}px;height:{crest_sz}px;border-radius:50%;background:radial-gradient(circle at 50% 45%, rgba(49,38,116,0.72) 0%, rgba(16,13,52,0.90) 68%, rgba(10,8,34,0.96) 100%);border:2px solid rgba(139,92,246,0.32);box-shadow:0 20px 64px rgba(108,75,255,0.30), inset 0 0 44px rgba(0,216,255,0.10);display:flex;flex-direction:column;align-items:center;justify-content:center;margin-bottom:42px;">
                <svg width="{int(crest_sz*0.86)}" height="{int(crest_sz*0.38)}" viewBox="0 0 520 200" xmlns="http://www.w3.org/2000/svg">
                  <defs>
                    <linearGradient id="ptTechGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                      <stop offset="0%" stop-color="#6C4BFF"/>
                      <stop offset="52%" stop-color="#3B82F6"/>
                      <stop offset="100%" stop-color="#00D8FF"/>
                    </linearGradient>
                    <linearGradient id="ptBarGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                      <stop offset="0%" stop-color="#6C4BFF"/>
                      <stop offset="100%" stop-color="#00D8FF"/>
                    </linearGradient>
                  </defs>
                  <text x="260" y="114" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', 'Liberation Sans', sans-serif" font-size="94" font-weight="800" letter-spacing="-2.5">
                    <tspan fill="#FFFFFF">Purs</tspan><tspan fill="url(#ptTechGrad)">Tech</tspan>
                  </text>
                  <rect x="112" y="144" width="296" height="14" rx="7" fill="url(#ptBarGrad)"/>
                </svg>
              </div>
              <div style="font-size:{int(w*0.031)}px;font-weight:700;letter-spacing:0.12em;color:#a5b4fc;margin-bottom:38px;">70+ FREE BROWSER TOOLS &nbsp;•&nbsp; ZERO LOGIN</div>
              <div style="width:100%;padding:28px 32px;border-radius:26px;background:linear-gradient(90deg,#22d3ee 0%,#38bdf8 50%,#818cf8 100%);color:#060814;font-size:{url_font_sz}px;font-weight:900;letter-spacing:-0.01em;box-shadow:0 18px 50px rgba(34,211,238,0.45);margin-bottom:32px;">
                {url_disp}
              </div>
              <div style="display:inline-flex;align-items:center;gap:10px;padding:12px 28px;border-radius:999px;background:rgba(255,236,61,0.12);border:1.5px solid rgba(255,236,61,0.45);font-size:{int(w*0.030)}px;font-weight:800;letter-spacing:0.08em;color:#fde047;">
                TRY IT FREE IN YOUR BROWSER &nbsp;&rarr;
              </div>
            </div>"""
            sp.set_content(build_studio_html_shell(end_html, w, h))
            p_end = os.path.join(out_dir, f"plate_end_{tag}.png")
            sp.screenshot(path=p_end)
            plates["end"] = p_end

            sctx.close()
            studio_plates[(w, h)] = plates

        browser.close()
    return demo_frames, studio_plates


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def draw_cursor(draw: ImageDraw.ImageDraw, cx: int, cy: int, click_prog: float | None = None):
    if click_prog is not None and 0.0 <= click_prog <= 1.0:
        r = int(12 + 44 * ease_out_cubic(click_prog))
        width = max(2, int(6 * (1.0 - click_prog)))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(34, 211, 238), width=width)
    pts = [
        (cx, cy), (cx, cy + 38), (cx + 10, cy + 29),
        (cx + 18, cy + 43), (cx + 24, cy + 40), (cx + 16, cy + 26), (cx + 29, cy + 26),
    ]
    draw.polygon(pts, fill=(255, 255, 255), outline=(10, 12, 24))


def draw_viral_captions(draw: ImageDraw.ImageDraw, words: list[dict], cur_t: float, w: int, y_center: int):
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
    base_sz = int(w * 0.062)
    pop_sz = int(w * 0.070)
    font_base = load_font(base_sz, True)
    font_pop = load_font(pop_sz, True)
    stroke_w = max(5, int(w * 0.007))
    gap = int(w * 0.022)

    def measure(fb, fp):
        itms, tot = [], 0
        for idx_c, wd in enumerate(chunk):
            txt = re.sub(r"[.,;:]+$", "", wd["word"]).upper() or wd["word"].upper()
            is_act = (chunk_start + idx_c) == active_idx
            f = fp if is_act else fb
            bb = draw.textbbox((0, 0), txt, font=f, stroke_width=stroke_w)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            itms.append((txt, is_act, f, tw, th))
            tot += tw
        tot += gap * max(0, len(itms) - 1)
        return itms, tot

    items, total_w = measure(font_base, font_pop)
    if total_w > int(w * 0.88):
        sc = int(w * 0.86) / total_w
        items, total_w = measure(load_font(max(24, int(base_sz * sc)), True), load_font(max(26, int(pop_sz * sc)), True))

    x = (w - total_w) // 2
    for txt, is_act, f, tw, th in items:
        cx = x + tw // 2
        if is_act:
            draw.rounded_rectangle([x - 16, y_center - th // 2 - 10, x + tw + 16, y_center + th // 2 + 10], radius=16, fill=(108, 58, 255))
            draw.text((cx + 3, y_center + 4), txt, fill=(0, 0, 0), font=f, anchor="mm")
            draw.text((cx, y_center), txt, fill=(255, 236, 61), font=f, anchor="mm", stroke_width=stroke_w, stroke_fill=(10, 10, 22))
        else:
            draw.text((cx + 3, y_center + 4), txt, fill=(0, 0, 0), font=f, anchor="mm")
            draw.text((cx, y_center), txt, fill=(255, 255, 255), font=f, anchor="mm", stroke_width=stroke_w, stroke_fill=(10, 10, 22))
        x += tw + gap


def render_agency_video(
    demo_frames: list[str],
    plates: dict[str, str],
    words: list[dict],
    audio_path: str,
    voice_dur: float,
    dur: float,
    w: int,
    h: int,
    fps: int,
    out_mp4: str,
):
    """Composites Chromium HTML5/CSS3 studio plates + live Retina demo + 30fps motion & captions."""
    total_frames = int(round(dur * fps))
    img_hook = Image.open(plates["hook"]).convert("RGB")
    img_browser = Image.open(plates["browser"]).convert("RGB")
    img_b3 = [Image.open(plates[f"b3_{i}"]).convert("RGB") for i in (1, 2, 3)]
    img_end = Image.open(plates["end"]).convert("RGB")
    vp = json.loads(plates["vp_box"])

    # Prepare ONE ultra-sharp tall Retina canvas scaled to exact browser viewport width for buttery 30fps scrolling
    tall_im = Image.open(demo_frames[0]).convert("RGB")
    scale_w = vp["w"] / tall_im.width
    tall_h = max(vp["h"], int(tall_im.height * scale_w))
    tall_canvas = tall_im.resize((vp["w"], tall_h), Image.Resampling.LANCZOS)
    max_scroll_y = max(0, min(int(vp["h"] * 0.58), tall_h - vp["h"]))

    t_hook_end = min(2.2, dur * 0.13)
    t_bullets_end = max(t_hook_end + 3.5, voice_dur - 1.95)
    t_demo_end = max(t_hook_end + 2.5, t_bullets_end - 3.0)
    xfade = 0.25
    click_local_times = [max(0.8, (t_demo_end - t_hook_end) * 0.30), max(1.6, (t_demo_end - t_hook_end) * 0.68)]

    def build_beat(b_id: int, local_t: float, b_dur: float) -> Image.Image:
        if b_id == 1:
            # Subtle cinematic push-in on HTML5 Hook plate
            z = 1.0 + 0.035 * ease_out_cubic(local_t / max(0.1, b_dur))
            zw, zh = int(w * z), int(h * z)
            im = img_hook.resize((zw, zh), Image.Resampling.BILINEAR)
            return im.crop(((zw - w) // 2, (zh - h) // 2, (zw - w) // 2 + w, (zh - h) // 2 + h))
        elif b_id == 2:
            frame = img_browser.copy()
            prog = max(0.0, min(1.0, local_t / max(0.1, b_dur)))
            # Smooth ease-in-out S-curve vertical scroll at native 30fps (zero lag!)
            s_curve = 3 * (prog ** 2) - 2 * (prog ** 3)
            scroll_y = int(max_scroll_y * s_curve)
            view = tall_canvas.crop((0, scroll_y, vp["w"], scroll_y + vp["h"]))
            frame.paste(view, (vp["x"], vp["y"]))

            draw = ImageDraw.Draw(frame)
            cur_x = int(vp["x"] + vp["w"] * (0.26 + 0.40 * math.sin(prog * math.pi * 0.9)))
            cur_y = int(vp["y"] + vp["h"] * (0.26 + 0.38 * ease_out_cubic(prog)))
            click_p = None
            for ct in click_local_times:
                if 0.0 <= (local_t - ct) <= 0.42:
                    click_p = (local_t - ct) / 0.42
                    break
            draw_cursor(draw, cur_x, cur_y, click_p)
            return frame
        elif b_id == 3:
            # Smoothly reveal Bento Card 1 -> 2 -> 3 with micro crossfades
            step = b_dur / 3.2
            if local_t < step:
                return img_b3[0].copy()
            elif local_t < step * 2.0:
                a = min(1.0, (local_t - step) / 0.22)
                return Image.blend(img_b3[0], img_b3[1], ease_out_cubic(a)) if a < 1.0 else img_b3[1].copy()
            else:
                a = min(1.0, (local_t - step * 2.0) / 0.22)
                return Image.blend(img_b3[1], img_b3[2], ease_out_cubic(a)) if a < 1.0 else img_b3[2].copy()
        else:
            # Subtle breathing scale on End-Card
            z = 1.0 + 0.025 * ease_out_cubic(local_t / max(0.1, b_dur))
            zw, zh = int(w * z), int(h * z)
            im = img_end.resize((zw, zh), Image.Resampling.BILINEAR)
            return im.crop(((zw - w) // 2, (zh - h) // 2, (zw - w) // 2 + w, (zh - h) // 2 + h))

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

    for f_idx in range(total_frames):
        cur_t = f_idx / fps
        if cur_t < t_hook_end:
            b_id, loc_t, b_dur = 1, cur_t, t_hook_end
        elif cur_t < t_demo_end:
            b_id, loc_t, b_dur = 2, cur_t - t_hook_end, t_demo_end - t_hook_end
        elif cur_t < t_bullets_end:
            b_id, loc_t, b_dur = 3, cur_t - t_demo_end, t_bullets_end - t_demo_end
        else:
            b_id, loc_t, b_dur = 4, cur_t - t_bullets_end, max(0.5, dur - t_bullets_end)

        frame = build_beat(b_id, loc_t, b_dur)

        for b_time, next_b in ((t_hook_end, 2), (t_demo_end, 3), (t_bullets_end, 4)):
            if b_time - xfade <= cur_t < b_time:
                alpha = ease_out_cubic((cur_t - (b_time - xfade)) / xfade)
                n_dur = (t_demo_end - t_hook_end) if next_b == 2 else ((t_bullets_end - t_demo_end) if next_b == 3 else max(0.5, dur - t_bullets_end))
                frame = Image.blend(frame, build_beat(next_b, 0.0, n_dur), alpha)
                break

        draw = ImageDraw.Draw(frame)

        # Viral kinetic captions during Beats 1-3, stopping cleanly before End-Card & never lingering past voice_dur
        if cur_t < min(t_bullets_end - 0.08, voice_dur - 0.05):
            draw_viral_captions(draw, words, cur_t, w, int(h * 0.745))

        # Glowing bottom retention progress bar
        bar_w = int(w * (f_idx / max(1, total_frames - 1)))
        draw.rectangle([0, h - 10, w, h], fill=(18, 22, 42))
        draw.rectangle([0, h - 10, bar_w, h], fill=(34, 211, 238))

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


def get_google_token(refresh_env: str = "GOOGLE_MEDIA_REFRESH_TOKEN") -> str | None:
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    sec = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    ref = os.environ.get(refresh_env, "")
    if not (cid and sec and ref):
        return None
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"},
        timeout=20,
    )
    if not r.ok:
        print(f"[WARN] Google OAuth ({refresh_env}) HTTP {r.status_code}: {r.text[:220]}")
        return None
    return r.json().get("access_token")


def upload_to_gdrive(local_path: str, filename: str, token: str) -> str | None:
    try:
        folder_id = os.environ.get("GDRIVE_OUTPUT_FOLDER_ID", "").strip()
        meta: dict[str, Any] = {"name": filename}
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
        print(f"[ERROR] Google Drive upload HTTP {r.status_code}: {r.text[:300]}")
    except Exception as e:
        print(f"[ERROR] Google Drive upload exception: {e}")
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



def compute_next_peak_publish_at(best_hour_utc: int | None = None, taken_dates: list[str] | None = None) -> str:
    """Computes next open Tier-1 US/Global tech peak publish slot, skipping any day already scheduled."""
    target_hour = best_hour_utc if (best_hour_utc is not None and 0 <= best_hour_utc <= 23) else 17
    now = dt.datetime.now(dt.timezone.utc)
    slot = now.replace(hour=target_hour, minute=0, second=0, microsecond=0)
    if slot <= now + dt.timedelta(minutes=30):
        slot += dt.timedelta(days=1)
    taken = set(taken_dates or [])
    for _ in range(30):
        if slot.strftime("%Y-%m-%d") not in taken:
            break
        slot += dt.timedelta(days=1)
    return slot.strftime("%Y-%m-%dT%H:%M:%SZ")

def publish_youtube_short(
    local_path: str,
    title: str,
    description: str,
    token: str | None,
    tags: list[str] | None = None,
    publish_at: str | None = None,
) -> str | None:
    if not token:
        return None
    try:
        file_size = os.path.getsize(local_path)
        desc_final = description if "#shorts" in description.lower() else f"{description}\n\n#Shorts #PursTech #FreeTools"
        status_obj: dict[str, Any] = {"selfDeclaredMadeForKids": False}
        if publish_at:
            status_obj["privacyStatus"] = "private"
            status_obj["publishAt"] = publish_at
        else:
            status_obj["privacyStatus"] = "public"
        meta = {
            "snippet": {
                "title": title[:95],
                "description": desc_final[:4900],
                "tags": (tags or ["PursTech", "FreeTools", "Shorts", "Productivity"])[:15],
                "categoryId": "28",
            },
            "status": status_obj,
        }
        init = requests.post(
            "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Type": "video/mp4",
                "X-Upload-Content-Length": str(file_size),
            },
            json=meta,
            timeout=30,
        )
        upload_url = init.headers.get("Location")
        if not init.ok or not upload_url:
            print(f"[ERROR] YouTube init HTTP {init.status_code}: {init.text[:300]}")
            return None
        with open(local_path, "rb") as f:
            up = requests.put(
                upload_url,
                headers={"Content-Type": "video/mp4", "Content-Length": str(file_size)},
                data=f.read(),
                timeout=180,
            )
        if up.ok and up.json().get("id"):
            log_quota("youtube", "videos.insert", 1600)
            return f"https://youtube.com/shorts/{up.json()['id']}"
        print(f"[ERROR] YouTube upload HTTP {up.status_code}: {up.text[:300]}")
    except Exception as e:
        print(f"[ERROR] YouTube upload exception: {e}")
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
    ap.add_argument("--publish-mode", default="scheduled", choices=["scheduled", "now"])
    args = ap.parse_args()

    yt_tok = get_google_token("GOOGLE_MEDIA_REFRESH_TOKEN")
    drive_tok = get_google_token("GOOGLE_OPS_REFRESH_TOKEN") or yt_tok
    algo_intel = run_youtube_feedback_loop(yt_tok)
    trends_rss = fetch_tech_google_trends_rss()
    breakouts = scan_tech_competitor_breakouts(yt_tok)

    slug = pick_next_slug(args.slug, trends=trends_rss, breakouts=breakouts)
    tool_label = slug.replace("-", " ")
    seo_keywords = fetch_youtube_autocomplete(f"free {tool_label}") + fetch_youtube_autocomplete(tool_label)
    seo_keywords = list(dict.fromkeys(seo_keywords))[:12]
    print(f"=== PursTech OS Agency Studio v7.5.2 (YouTube Algorithm & Heatmap Engine): {slug} ===")
    print(f"[SEO] Autocomplete keywords ({len(seo_keywords)}): {', '.join(seo_keywords[:5])}")
    script = generate_agency_script(slug, seo_keywords=seo_keywords, algo_intel=algo_intel, breakouts=breakouts)

    with tempfile.TemporaryDirectory() as tmp:
        tts_mp3 = os.path.join(tmp, "voice.mp3")
        bed_wav = os.path.join(tmp, "bed.wav")
        mix_m4a = os.path.join(tmp, "mix.m4a")

        raw_words = asyncio.run(synthesize_tts_with_word_timings(script["narration"], tts_mp3))
        voice_dur = ffprobe_duration(tts_mp3)
        dur = max(14.0, min(55.0, voice_dur + 0.65))
        words = ensure_word_timings(raw_words, script["narration"], voice_dur)

        t_hook_end = min(2.2, dur * 0.13)
        t_bullets_end = max(t_hook_end + 3.5, voice_dur - 1.95)
        t_demo_end = max(t_hook_end + 2.5, t_bullets_end - 3.0)
        beat_times = [0.05, t_hook_end, t_demo_end, t_bullets_end]
        click_times = [t_hook_end + max(0.8, (t_demo_end - t_hook_end) * 0.30), t_hook_end + max(1.6, (t_demo_end - t_hook_end) * 0.68)]

        mix_audio_with_sidechain(tts_mp3, dur, beat_times, click_times, slug, tmp, mix_m4a)

        demo_frames, studio_plates = render_studio_assets_in_chromium(
            slug, script, tmp, sizes=[(1080, 1920), (1000, 1500)], num_demo_frames=30
        )

        mp4_916 = os.path.join(tmp, f"purstech_{slug}_v6_9x16.mp4")
        mp4_23 = os.path.join(tmp, f"purstech_{slug}_v6_2x3.mp4")
        render_agency_video(demo_frames, studio_plates[(1080, 1920)], words, mix_m4a, voice_dur, dur, 1080, 1920, 30, mp4_916)
        render_agency_video(demo_frames, studio_plates[(1000, 1500)], words, mix_m4a, voice_dur, dur, 1000, 1500, 24, mp4_23)

        qa_ok = ffprobe_qa(mp4_916, 1080, 1920) and ffprobe_qa(mp4_23, 1000, 1500)
        if not qa_ok:
            print("ERROR: ffprobe QA failed.")
            return 1

        drive_url = upload_to_gdrive(mp4_916, f"PursTech_{slug}_9x16.mp4", drive_tok) if drive_tok else None
        if drive_tok:
            upload_to_gdrive(mp4_23, f"PursTech_{slug}_2x3_Pinterest.mp4", drive_tok)
        if drive_url:
            print(f"[OK] Archived to 5TB Google Drive: {drive_url}")

        needs_meta_staging = bool(os.environ.get("META_SYSTEM_USER_TOKEN", "").strip())
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
        staging_key = f"staging/{slug}_v6_{stamp}_9x16.mp4"
        public_staging_url = stage_supabase_mp4(mp4_916, staging_key) if (needs_meta_staging or not drive_url) else None

        pub_slot = compute_next_peak_publish_at(algo_intel.get("best_hour_utc"), algo_intel.get("scheduled_dates")) if args.publish_mode == "scheduled" else None
        yt_url = publish_youtube_short(mp4_916, script["title"], script["caption"], yt_tok, tags=script.get("tags"), publish_at=pub_slot) if yt_tok else None
        if yt_url:
            print(f"[OK] YouTube Short ({'Scheduled ' + pub_slot if pub_slot else 'Live Now'}): {yt_url}")
        ig_url = publish_ig_reel(public_staging_url, script["caption"]) if public_staging_url else None
        fb_url = publish_fb_reel(public_staging_url, script["caption"]) if public_staging_url else None
        pin_url = publish_pinterest_video_pin(mp4_23, script["title"], script["caption"], f"{SITE_BASE}/tools/{slug}")

        keep_staging = public_staging_url if not drive_url else None
        if public_staging_url and drive_url:
            delete_supabase_staging(staging_key)

        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        published_count = sum(1 for u in (yt_url, ig_url, fb_url, pin_url) if u)
        status = "published" if published_count > 0 else "qa_passed"
        summary = f"Agency Studio v7.5.2 rendered {slug} ({dur:.1f}s) | QA PASS | Published: {published_count}/4 | Drive: {'YES' if drive_url else 'Staging Preview'} | A/B Alt: {script.get('alt_title', '')[:42]}"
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
            "sub_department": "Agency Studio v6 (HTML5)",
            "task_type": "ugc_video_render",
            "title": f"Agency Studio v7.5.2: {slug} (9:16 & 2:3)",
            "status": "approved",
            "updated_at": now_iso,
        })

        print(f"DONE v7.5.2: {slug} | status={status} | drive={drive_url} | staging={keep_staging}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
