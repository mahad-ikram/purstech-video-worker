#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.0 Agency Motion Engine) — Creative Director & Copywriting Engine
Generates human-sounding, emotionally paced 5-act storyboards (Short) or chaptered scripts (Long-Form),
plus bespoke per-tool interactive demo specs and 4-platform copy kits.
Uses x-goog-api-key header for Gemini (zero URL key leakage) + Groq fallback.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

import requests

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_TEXT_MODEL = os.environ.get("GEMINI_TEXT_MODEL", "gemini-2.5-flash").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip()


def _extract_json(text: str) -> dict[str, Any]:
    raw = text.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Model response did not contain a valid JSON object.")
    return json.loads(raw[start : end + 1])


def _call_gemini(prompt: str, temperature: float = 0.82) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_TEXT_MODEL}:generateContent"
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=90)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                wait_s = 2.0 * (2 ** attempt)
                print(f"[DIRECTOR RETRY] Gemini HTTP {resp.status_code}; retrying in {wait_s:.1f}s")
                time.sleep(wait_s)
                last_err = RuntimeError(f"Gemini HTTP {resp.status_code}")
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as exc:
            last_err = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Gemini text generation failed after 3 attempts: {last_err}")


def _call_groq(prompt: str, temperature: float = 0.78) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY not set")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an award-winning Creative Director and Direct-Response Copywriter for PursTech.com. "
                    "Return valid JSON only. Never write robotic or generic marketing copy."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=90)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _infer_demo_type(tool_slug: str, tool_name: str, category: str) -> str:
    s = f"{tool_slug} {tool_name} {category}".lower()
    if any(k in s for k in ("background", "remove-bg", "bg-remov", "cutout", "eraser")):
        return "bg_remover"
    if any(k in s for k in ("passport", "id-photo", "visa-photo", "headshot")):
        return "passport_photo"
    if any(k in s for k in ("dieline", "packaging", "box", "cad", "3d")):
        return "cad_dieline"
    if any(k in s for k in ("qr", "barcode", "scan")):
        return "qr_code"
    if any(k in s for k in ("compress", "resize", "webp", "crop", "image", "photo", "convert-image")):
        return "image_optimize"
    if any(k in s for k in ("pdf", "merge", "split", "doc", "invoice", "resume")):
        return "pdf_workbench"
    if any(k in s for k in ("json", "csv", "excel", "xml", "yaml", "html", "markdown", "code", "hash", "regex", "meta")):
        return "code_transform"
    return "smart_browser_demo"


def _human_title(tool_slug: str, tool_name: str) -> str:
    acronyms = {"pdf", "qr", "svg", "png", "jpg", "webp", "json", "csv", "html", "css", "cad", "3d", "seo", "ai", "bmi", "url", "xml", "fda", "emi", "rgb", "hex", "hsl"}
    raw = (tool_name or "").strip()
    if raw and raw.lower() != tool_slug.strip().lower() and any(c.isupper() for c in raw):
        return raw
    src = raw if raw else tool_slug.replace("_", " ").replace("-", " ")
    return " ".join(w.upper() if w.lower() in acronyms else w.capitalize() for w in src.replace("_", " ").replace("-", " ").split() if w)


def _rich_fallback_storyboard(
    tool_slug: str,
    tool_name: str,
    tool_desc: str,
    category: str,
    archetype: dict[str, str],
    video_format: str = "short",
) -> dict[str, Any]:
    """High-craft, human, tool-aware fallback storyboard when LLM APIs are offline."""
    clean_name = _human_title(tool_slug, tool_name)
    demo_type = _infer_demo_type(tool_slug, clean_name, category)
    url = f"https://www.purstech.com/tools/{tool_slug}"

    if demo_type == "bg_remover":
        acts = [
            {
                "id": "hook",
                "visual_mode": archetype.get("act1_visual", "receipt_card"),
                "badge": "FREE AI BROWSER TOOL",
                "headline": "Need a clean cutout right now?",
                "subhead": "Most 'free' editors trap you at export.",
                "card_header": "TYPICAL 'FREE' BG REMOVER · TRAP",
                "rows": [
                    {"label": "Upload private photo to server", "value": "RISKY", "tone": "danger"},
                    {"label": "HD transparent PNG export", "value": "$12.99/mo", "tone": "danger"},
                    {"label": "Free download resolution", "value": "BLURRY 400px", "tone": "amber"},
                ],
                "total_label": "REAL COST",
                "total_value": "PAYWALL + WATERMARK",
                "pill_alert": "FOR ONE SIMPLE CUTOUT?!",
                "voiceover": (
                    "Ever spend ten minutes removing a photo background, only to get slapped with a twelve-dollar paywall just to download it in HD?"
                ),
                "voice_emotion": "Relatable, slightly exasperated, conversational friend tone",
            },
            {
                "id": "pivot",
                "visual_mode": "kinetic_pivot",
                "line1": "SKIP THE PAYWALL.",
                "line2": "CUT IT OUT IN 3 SECONDS.",
                "voiceover": "Forget subscriptions and blurry previews. Do it right in your browser.",
                "voice_emotion": "Crisp, confident, upbeat pivot",
            },
            {
                "id": "demo",
                "visual_mode": "tool_demo",
                "demo_type": "bg_remover",
                "url_bar": f"purstech.com/tools/{tool_slug}",
                "headline": "AI Background Remover",
                "subhead": "Local neural edge-masking — zero server uploads",
                "demo_stages": [
                    {"label": "DROP PHOTO", "status": "DETECTING SUBJECT & HAIR EDGES..."},
                    {"label": "AI SCAN", "status": "ISOLATING FOREGROUND MASK (99.4%)"},
                    {"label": "CLEAN PNG", "status": "TRANSPARENT HD READY · 0 KB UPLOADED"},
                ],
                "demo_pills": ["Transparent PNG", "Studio White", "Custom Color", "HD 4K"],
                "voiceover": (
                    "Open the free Background Remover on PursTech dot com. Drop any product shot or portrait, watch the AI trace every hair and edge cleanly in seconds, and export a razor-sharp transparent PNG with zero watermarks."
                ),
                "voice_emotion": "Warm, enthusiastic, clear walkthrough pace",
            },
            {
                "id": "proof",
                "visual_mode": "benefit_cards",
                "headline": "100% Private. Free Forever.",
                "subhead": "Your photos stay on your own device — never uploaded.",
                "cards": [
                    {"title": "RUNS IN YOUR BROWSER", "desc": "Your photos never leave your laptop or phone", "accent": "emerald"},
                    {"title": "FULL HD · ZERO WATERMARKS", "desc": "No blurry previews, no hidden export credits", "accent": "cyan"},
                    {"title": "NO ACCOUNT · NO LIMITS", "desc": "Clean up 1 photo or 50 — completely free", "accent": "violet"},
                ],
                "bottom_pill": "100% CLIENT-SIDE  ·  $0 FOREVER",
                "voiceover": (
                    "Best part? Everything runs right inside your browser, so your photos stay private, there's no sign-up wall, and you get full HD downloads completely free."
                ),
                "voice_emotion": "Reassuring, warm, genuine delight",
            },
            {
                "id": "cta",
                "visual_mode": "cta_endcard",
                "headline": "Clean Cutouts. Zero Cost.",
                "subhead": "AI Background Remover + 80 Free Browser Tools",
                "cta_text": "Try Free at PursTech.com",
                "trust_items": ["Free Forever", "No Login", "100% Private"],
                "voiceover": "Save your money and your time. Try it free right now at PursTech dot com.",
                "voice_emotion": "Smiling, friendly, decisive closing invitation",
            },
        ]
    else:
        acts = [
            {
                "id": "hook",
                "visual_mode": archetype.get("act1_visual", "receipt_card"),
                "badge": "FREE BROWSER TOOL",
                "headline": f"Still wasting time on {clean_name}?",
                "subhead": "Why do simple tasks always turn into paywalls?",
                "card_header": "THE OLD WAY · HIDDEN FRICTION",
                "rows": [
                    {"label": "Create account + verify email", "value": "5 mins", "tone": "danger"},
                    {"label": "Monthly 'Pro' export lock", "value": "$19/mo", "tone": "danger"},
                    {"label": "Uploading private files online", "value": "NO THANKS", "tone": "amber"},
                ],
                "total_label": "TOTAL HASSLE",
                "total_value": "WAY TOO MUCH",
                "pill_alert": "JUST TO GET ONE FILE DONE?!",
                "voiceover": (
                    f"Ever need a quick {clean_name.lower()}, and suddenly you're stuck creating an account, uploading private files, and hitting a paywall just to hit export?"
                ),
                "voice_emotion": "Relatable, lightly frustrated, human conversational tone",
            },
            {
                "id": "pivot",
                "visual_mode": "kinetic_pivot",
                "line1": "SKIP THE SIGN-UP.",
                "line2": "GET IT DONE IN SECONDS.",
                "voiceover": "Skip all of that. There's a way faster, totally free way right in your browser.",
                "voice_emotion": "Crisp, upbeat, energetic transition",
            },
            {
                "id": "demo",
                "visual_mode": "tool_demo",
                "demo_type": demo_type,
                "url_bar": f"purstech.com/tools/{tool_slug}",
                "headline": clean_name,
                "subhead": tool_desc[:72] if tool_desc else "Instant, private in-browser workflow",
                "demo_stages": [
                    {"label": "OPEN TOOL", "status": "ZERO INSTALL · INSTANT LOAD"},
                    {"label": "LIVE PROCESS", "status": f"RUNNING {clean_name.upper()} LOCALLY..."},
                    {"label": "EXPORT CLEAN", "status": "READY IN SECONDS · ZERO WATERMARKS"},
                ],
                "demo_pills": ["Instant Preview", "HD Export", "Zero Upload", "Free Forever"],
                "voiceover": (
                    f"Open {clean_name} on PursTech dot com. Drop your file or tweak your settings live, watch it process right on your screen in seconds, and export a clean result immediately."
                ),
                "voice_emotion": "Clear, helpful, enthusiastic creator pace",
            },
            {
                "id": "proof",
                "visual_mode": "benefit_cards",
                "headline": "100% Private. Free Forever.",
                "subhead": "Built for speed — no logins, no servers, no catch.",
                "cards": [
                    {"title": "LOCAL IN-BROWSER", "desc": "Your files stay safely on your own device", "accent": "emerald"},
                    {"title": "ZERO FEES OR WATERMARKS", "desc": "Full-quality exports without credit limits", "accent": "cyan"},
                    {"title": "80+ FREE TOOLS", "desc": "One bookmark for every everyday workflow", "accent": "violet"},
                ],
                "bottom_pill": "100% CLIENT-SIDE  ·  $0 FOREVER",
                "voiceover": (
                    "Everything runs locally inside your browser, so your files stay private, there are zero watermarks, and it won't cost you a single cent."
                ),
                "voice_emotion": "Warm, reassuring, authentic relief",
            },
            {
                "id": "cta",
                "visual_mode": "cta_endcard",
                "headline": "Work Faster. Pay Nothing.",
                "subhead": f"{clean_name} + 80 Free Browser Tools",
                "cta_text": "Try Free at PursTech.com",
                "trust_items": ["Free Forever", "No Login", "100% Private"],
                "voiceover": "Bookmark it once and save yourself hours. Try it free right now at PursTech dot com.",
                "voice_emotion": "Friendly, warm smile, confident CTA",
            },
        ]

    sb: dict[str, Any] = {
        "tool_slug": tool_slug,
        "tool_name": clean_name,
        "archetype": archetype["id"],
        "demo_type": demo_type,
        "video_format": video_format,
        "badge": acts[0]["badge"],
        "hook_headline": acts[0]["headline"],
        "acts": acts,
        "thumbnail": {
            "kicker": "FREE BROWSER TOOL",
            "title_line1": clean_name.upper(),
            "title_line2": "ZERO PAYWALLS.",
            "badge": "100% PRIVATE · $0",
        },
        "copy_kit": {
            "youtube": {
                "title": f"Stop Paying for {clean_name} — Free Browser Tool (No Sign-Up)" + (" #Shorts" if video_format == "short" else ""),
                "description": (
                    f"Why pay monthly or upload private files just to use a {clean_name.lower()}?\n\n"
                    f"Try it free right in your browser (zero installs, zero watermarks, 100% private):\n"
                    f"-> {url}\n\n"
                    f"Explore 80+ free browser utilities at https://www.purstech.com\n\n"
                    + ("#PursTech #FreeTools #Productivity #Shorts" if video_format == "short" else "#PursTech #FreeTools #Productivity #Tutorial")
                ),
                "first_comment": f"Try {clean_name} free right here (no sign-up needed): {url}",
                "tags": ["purstech", tool_slug.replace("-", " "), "free browser tools", "productivity", "no sign up"],
            },
            "linkedin": {
                "title": f"Free Browser {clean_name} — Zero Paywalls, 100% Private",
                "caption": (
                    f"Simple everyday tasks shouldn't require a $15/mo subscription or uploading private files to random servers.\n\n"
                    f"We built a free, 100% client-side {clean_name} at PursTech:\n"
                    f"- Runs locally in your browser (zero server uploads)\n"
                    f"- Full-quality export with zero watermarks\n"
                    f"- No account, no credit limits, free forever\n\n"
                    f"Link in the first comment below."
                ),
                "first_comment": f"Try {clean_name} free right here: {url}",
            },
            "instagram": {
                "caption": (
                    f"Stop hitting paywalls just to finish a 10-second task.\n\n"
                    f"{clean_name} on PursTech.com runs 100% free right in your browser — no login, no watermarks, no uploads.\n\n"
                    f"Save this for later & visit purstech.com/tools/{tool_slug} #purstech #freetools #techhacks #productivity"
                ),
            },
            "facebook": {
                "caption": (
                    f"Need a fast {clean_name.lower()} without downloading bloated software or paying for HD exports?\n\n"
                    f"Try it 100% free in your browser at {url} — no sign-up, no watermarks, works right on your device."
                ),
            },
        },
    }

    if video_format == "long":
        sb["chapters"] = [
            {
                "chapter_num": 1,
                "chapter_title": "The Hidden Problem",
                "beat_type": "stat_hook",
                "badge": "CH 1 · THE PROBLEM",
                "headline": f"Why {clean_name} Tools Frustrate Everyone",
                "big_stat": "$144/YR",
                "stat_sub": "Wasted on simple single-task subscriptions",
                "voiceover": f"Why does a five-second {clean_name.lower()} task somehow cost twelve bucks a month? Let's fix that right now.",
                "voice_emotion": "Energetic, curious, fast YouTube hook",
            },
            {
                "chapter_num": 1,
                "chapter_title": "The Hidden Problem",
                "beat_type": "pain_receipt",
                "badge": "CH 1 · THE TRAP",
                "headline": "The Typical 'Free' Tool Trap",
                "rows": [
                    {"label": "Forced account sign-up", "value": "5 MINS", "tone": "danger"},
                    {"label": "Upload private files to server", "value": "RISKY", "tone": "danger"},
                    {"label": "HD export locked behind Pro", "value": "$12/MO", "tone": "amber"},
                ],
                "pill_alert": "ZERO REASON TO PAY FOR THIS",
                "voiceover": "You upload your file, wait in a queue, and right at download you get hit with a watermark or paywall.",
                "voice_emotion": "Relatable, punchy, brisk pace",
            },
            {
                "chapter_num": 2,
                "chapter_title": "Live Walkthrough",
                "beat_type": "kinetic_pivot",
                "badge": "CH 2 · THE FIX",
                "line1": "ZERO UPLOADS.",
                "line2": "INSTANT IN-BROWSER FIX.",
                "voiceover": f"Here's the faster way—open {clean_name} on PursTech dot com with zero logins.",
                "voice_emotion": "Crisp, upbeat transition",
            },
            {
                "chapter_num": 2,
                "chapter_title": "Live Walkthrough",
                "beat_type": "live_demo",
                "badge": "CH 2 · LIVE DEMO",
                "headline": f"Live Demo: {clean_name}",
                "url_bar": f"purstech.com/tools/{tool_slug}",
                "voiceover": "Drop your file in, watch the local engine process it in real time, and export a clean result in under two seconds.",
                "voice_emotion": "Clear, lively, enthusiastic demo pace",
            },
            {
                "chapter_num": 2,
                "chapter_title": "Live Walkthrough",
                "beat_type": "kpi_burst",
                "badge": "CH 2 · LIVE RESULTS",
                "headline": "Built For Pure Speed",
                "kpis": [
                    {"val": "0.4s", "label": "LOCAL PROCESS", "color": "cyan"},
                    {"val": "0 KB", "label": "UPLOADED", "color": "emerald"},
                    {"val": "$0", "label": "FOREVER FREE", "color": "violet"},
                ],
                "voiceover": "No server queues, zero watermarks, and full original quality straight to your downloads folder.",
                "voice_emotion": "Confident, crisp, impressive",
            },
            {
                "chapter_num": 3,
                "chapter_title": "Real-World Use Cases",
                "beat_type": "use_case",
                "badge": "CH 3 · USE CASE #1",
                "headline": "Faster Workflows, Happier Clients",
                "metric_before": "15 MIN",
                "metric_after": "10 SEC",
                "desc": f"Finish client deliverables & daily {clean_name.lower()} tasks without opening heavy desktop apps.",
                "voiceover": "Whether you're prepping client deliverables, web assets, or quick email attachments, you finish in ten seconds instead of fifteen minutes.",
                "voice_emotion": "Helpful peer sharing a real productivity win",
            },
            {
                "chapter_num": 3,
                "chapter_title": "Real-World Use Cases",
                "beat_type": "privacy_diagram",
                "badge": "CH 3 · 100% PRIVATE",
                "headline": "Your Files Never Leave Your Device",
                "voiceover": "Best of all, everything executes inside your own browser memory—so private client docs and photos never touch an external server.",
                "voice_emotion": "Warm, reassuring, trustworthy",
            },
            {
                "chapter_num": 3,
                "chapter_title": "Real-World Use Cases",
                "beat_type": "ecosystem_grid",
                "badge": "CH 3 · 80+ FREE TOOLS",
                "headline": "One Bookmark. 80+ Pro Utilities.",
                "tools": ["Background Remover", "Image Compressor", "PDF Merger", "QR Generator", "JSON to Excel", "3D Dieline CAD", "Passport Photo", "CSS Studio"],
                "voiceover": "And it sits right alongside eighty other free utilities on PursTech—from PDF merging and QR codes to background removal and CAD dielines.",
                "voice_emotion": "Upbeat, exciting reveal",
            },
            {
                "chapter_num": 4,
                "chapter_title": "Try It Free Now",
                "beat_type": "cta_endcard",
                "badge": "CH 4 · TRY IT FREE",
                "headline": "Work Faster. Pay Nothing.",
                "subhead": f"{clean_name} + 80 Free Browser Tools",
                "cta_text": "Try Free at PursTech.com",
                "voiceover": "The direct link is right in the description below. Bookmark PursTech dot com and try it free on your next project.",
                "voice_emotion": "Smiling, friendly, decisive YouTube outro",
            },
        ]
    return sb


def generate_spotlight_package(
    tool_slug: str,
    tool_name: str,
    tool_desc: str,
    category: str,
    archetype: dict[str, str],
    style: dict[str, Any],
    video_format: str = "short",
) -> dict[str, Any]:
    """
    Generates an agency-grade 5-act promotional storyboard + emotional voiceover script + 4-platform copy kit.
    Uses Gemini 2.5 Flash (x-goog-api-key) -> Groq fallback -> high-craft tool-aware local fallback.
    """
    clean_name = _human_title(tool_slug, tool_name)
    demo_type = _infer_demo_type(tool_slug, clean_name, category)
    url = f"https://www.purstech.com/tools/{tool_slug}"

    prompt = f"""
You are an award-winning Creative Director, Direct-Response Copywriter, and Motion Designer creating a high-converting promotional video for PursTech.com.

TOOL TO PROMOTE:
- Name: {clean_name}
- Slug: {tool_slug}
- URL: {url}
- Category: {category or 'utility'}
- What it does: {tool_desc or f'Free, private, instant in-browser {clean_name}'}

CREATIVE BRIEF:
- Format: {video_format.upper()} ({'35-42 second high-retention promo video' if video_format == 'short' else '2.5-4 minute chaptered YouTube/LinkedIn deep-dive'})
- Narrative Archetype: {archetype['name']} — {archetype['hook_style']}
- Visual Art Direction: {style['name']} (Dark PursTech brand: #0A0A14 bg, violet #6C3AFF, cyan #00D4FF, emerald #10B981, coral #FF3A6C)
- Demo Engine Type: {demo_type}

STRICT COPYWRITING & STORYTELLING RULES (CRITICAL):
1. Sound like a REAL HUMAN sharing a genuinely helpful discovery with a friend—warm, conversational, relatable, lightly playful on the pain point, genuinely relieved and helpful on the solution.
2. NEVER use robotic AI phrases ("Still struggling with...", "Meet X on PursTech", "In today's fast-paced world", "game-changer", "revolutionize", "unlock the power").
3. Highlight a SPECIFIC, everyday real-world frustration that makes the viewer nod ("yes, that happens to me!")—like paywalls at export, blurry free downloads, wasted studio trips, clunky software, or uploading private files to sketchy servers.
4. Make the viewer IMMEDIATELY understand what {clean_name} does and how it makes their life easier—for $0, in-browser, with zero sign-up.
5. Keep on-screen text punchy and scannable (headlines <= 6 words, row labels <= 36 chars, short values <= 16 chars) so nothing ever wraps awkwardly or overflows.
6. Every act's voiceover should be natural spoken English (12–28 words per act for Short; 45–65 words per chapter for Long).

Return ONLY valid JSON with this exact schema:
{{
  "badge": "2-4 WORD UPPERCASE TAG",
  "hook_headline": "Short punchy question or hook (<= 6 words)",
  "acts": [
    {{
      "id": "hook",
      "visual_mode": "{archetype['act1_visual']}",
      "badge": "2-4 WORD UPPERCASE TAG",
      "headline": "Short relatable hook (<= 6 words)",
      "subhead": "1 crisp supporting line (<= 48 chars)",
      "card_header": "UPPERCASE CONTEXT HEADER · 3-5 WORDS",
      "rows": [
        {{"label": "Specific everyday friction #1", "value": "short cost/time", "tone": "danger"}},
        {{"label": "Specific everyday friction #2", "value": "short cost/time", "tone": "danger"}},
        {{"label": "Specific everyday friction #3", "value": "short cost/time", "tone": "amber"}}
      ],
      "total_label": "TOTAL COST",
      "total_value": "Short punchy total",
      "pill_alert": "EMOTIONAL PUNCHLINE?! (<= 26 chars)",
      "voiceover": "Natural human spoken hook (16-24 words)",
      "voice_emotion": "Emotional vocal direction for TTS"
    }},
    {{
      "id": "pivot",
      "visual_mode": "kinetic_pivot",
      "line1": "PUNCHY 2-4 WORDS.",
      "line2": "BOLD PROMISE 3-5 WORDS.",
      "voiceover": "Crisp energetic transition (8-14 words)",
      "voice_emotion": "Confident upbeat lift"
    }},
    {{
      "id": "demo",
      "visual_mode": "tool_demo",
      "demo_type": "{demo_type}",
      "url_bar": "purstech.com/tools/{tool_slug}",
      "headline": "{clean_name}",
      "subhead": "Short clear value subtitle (<= 50 chars)",
      "demo_stages": [
        {{"label": "STEP 1", "status": "SHORT UPPERCASE STATUS"}},
        {{"label": "STEP 2", "status": "SHORT UPPERCASE STATUS"}},
        {{"label": "STEP 3", "status": "SHORT UPPERCASE STATUS"}}
      ],
      "demo_pills": ["Feature 1", "Feature 2", "Feature 3", "Feature 4"],
      "voiceover": "Clear, lively explanation of how the viewer uses {clean_name} and what they get (24-34 words)",
      "voice_emotion": "Enthusiastic, clear creator demo tone"
    }},
    {{
      "id": "proof",
      "visual_mode": "benefit_cards",
      "headline": "100% Private. Free Forever.",
      "subhead": "Short trust subtitle (<= 52 chars)",
      "cards": [
        {{"title": "BENEFIT 1 UPPERCASE", "desc": "Specific concrete detail (<= 46 chars)", "accent": "emerald"}},
        {{"title": "BENEFIT 2 UPPERCASE", "desc": "Specific concrete detail (<= 46 chars)", "accent": "cyan"}},
        {{"title": "BENEFIT 3 UPPERCASE", "desc": "Specific concrete detail (<= 46 chars)", "accent": "violet"}}
      ],
      "bottom_pill": "100% CLIENT-SIDE  ·  $0 FOREVER",
      "voiceover": "Casual, reassuring explanation of why it's private and zero cost (18-26 words)",
      "voice_emotion": "Warm, reassuring, genuine smile"
    }},
    {{
      "id": "cta",
      "visual_mode": "cta_endcard",
      "headline": "Outcome. In Seconds.",
      "subhead": "{clean_name} + 80 Free Browser Tools",
      "cta_text": "Try Free at PursTech.com",
      "trust_items": ["Free Forever", "No Login", "100% Private"],
      "voiceover": "Warm, casual closing CTA mentioning PursTech dot com (10-16 words)",
      "voice_emotion": "Friendly, smiling, upbeat close"
    }}
  ],
  "chapters": [
    {{"chapter_num": 1, "beat_type": "stat_hook", "badge": "CH 1 · THE PROBLEM", "headline": "Why {clean_name} Tools Frustrate Everyone", "stat_num": "$144/YR", "stat_sub": "Wasted on single-task subscriptions", "voiceover": "Punchy 14-18 word relatable hook about why typical tools waste time or money.", "voice_emotion": "Conversational, empathetic, energetic hook"}},
    {{"chapter_num": 1, "beat_type": "pain_receipt", "badge": "CH 1 · THE TRAP", "headline": "The Typical Free Tool Trap", "rows": [{{"label": "Pain point 1", "value": "5 MINS", "tone": "danger"}}, {{"label": "Pain point 2", "value": "RISKY", "tone": "danger"}}, {{"label": "Pain point 3", "value": "$12/MO", "tone": "amber"}}], "pill_alert": "ZERO REASON TO PAY FOR THIS", "voiceover": "Crisp 15-20 word callout of the 3 frustrations viewers recognize instantly.", "voice_emotion": "Relatable, lightly frustrated, crisp pacing"}},
    {{"chapter_num": 2, "beat_type": "kinetic_pivot", "badge": "CH 2 · THE FIX", "line1": "ZERO UPLOADS.", "line2": "INSTANT IN-BROWSER FIX.", "voiceover": "Upbeat 12-16 word pivot introducing PursTech's free in-browser solution.", "voice_emotion": "Confident, bright, energetic pivot"}},
    {{"chapter_num": 2, "beat_type": "live_demo", "badge": "CH 2 · LIVE DEMO", "headline": "Live Demo: {clean_name}", "url_bar": "purstech.com/tools/{tool_slug}", "voiceover": "Engaging 16-22 word walkthrough of how {clean_name} works live in seconds.", "voice_emotion": "Enthusiastic, hands-on live demo energy"}},
    {{"chapter_num": 2, "beat_type": "kpi_burst", "badge": "CH 2 · LIVE RESULTS", "headline": "Built For Pure Speed", "kpis": [{{"val": "0.4s", "label": "LOCAL PROCESS", "color": "cyan"}}, {{"val": "0 KB", "label": "UPLOADED", "color": "emerald"}}, {{"val": "$0", "label": "FOREVER FREE", "color": "violet"}}], "voiceover": "Snappy 14-18 word punch highlighting speed, zero uploads, and zero cost.", "voice_emotion": "Impressed, energetic, crisp"}},
    {{"chapter_num": 3, "beat_type": "use_case", "badge": "CH 3 · REAL WORKFLOW", "headline": "Faster Workflows, Happier Clients", "metric_before": "15 MIN", "metric_after": "10 SEC", "desc": "Concrete everyday workflow speedup using {clean_name} in the browser.", "voiceover": "Relatable 16-20 word real-world use case showing time saved.", "voice_emotion": "Warm, practical peer tone"}},
    {{"chapter_num": 3, "beat_type": "privacy_diagram", "badge": "CH 3 · 100% PRIVATE", "headline": "Your Files Never Leave Your Device", "voiceover": "Reassuring 15-19 word explanation of local client-side privacy.", "voice_emotion": "Warm, reassuring, trustworthy"}},
    {{"chapter_num": 3, "beat_type": "ecosystem_grid", "badge": "CH 3 · 80+ FREE TOOLS", "headline": "One Bookmark. 80+ Pro Utilities.", "tools": ["Background Remover", "Image Compressor", "PDF Merger", "QR Generator", "JSON to Excel", "3D Dieline CAD", "Passport Photo", "CSS Studio"], "voiceover": "Upbeat 14-18 word mention that {clean_name} is part of 80+ free tools on PursTech.", "voice_emotion": "Upbeat, generous, exciting"}},
    {{"chapter_num": 4, "beat_type": "cta_endcard", "badge": "CH 4 · TRY IT FREE", "headline": "Work Faster. Pay Nothing.", "subhead": "{clean_name} + 80 Free Browser Tools", "cta_text": "Try Free at PursTech.com", "voiceover": "Warm, smiling 12-16 word closing CTA inviting viewers to try PursTech dot com.", "voice_emotion": "Friendly, smiling, upbeat close"}}
  ],
  "thumbnail": {{
    "kicker": "FREE BROWSER TOOL",
    "title_line1": "2-3 BIG WORDS",
    "title_line2": "2-3 BIG WORDS",
    "badge": "100% PRIVATE · $0"
  }},
  "copy_kit": {{
    "youtube": {{"title": "...", "description": "...", "first_comment": "...", "tags": ["..."]}},
    "linkedin": {{"title": "...", "caption": "...", "first_comment": "..."}},
    "instagram": {{"caption": "..."}},
    "facebook": {{"caption": "..."}}
  }}
}}
"""

    fallback = _rich_fallback_storyboard(tool_slug, clean_name, tool_desc, category, archetype, video_format)

    raw = None
    for provider, fn in (("Gemini", _call_gemini), ("Groq", _call_groq)):
        try:
            raw = fn(prompt)
            print(f"[DIRECTOR OK] Creative storyboard generated via {provider} ({archetype['id']} / {style['id']})")
            break
        except Exception as exc:
            print(f"[DIRECTOR WARN] {provider} skipped: {exc}")

    if not raw:
        print(f"[DIRECTOR INFO] Using high-craft local storyboard ({archetype['id']} / {demo_type})")
        return fallback

    try:
        parsed = _extract_json(raw)
        if not isinstance(parsed.get("acts"), list) or len(parsed["acts"]) < 5:
            raise ValueError("LLM storyboard missing 5 acts")
        # Normalize & preserve critical metadata
        parsed["tool_slug"] = tool_slug
        parsed["tool_name"] = clean_name
        parsed["archetype"] = archetype["id"]
        parsed["demo_type"] = demo_type
        parsed["video_format"] = video_format
        for idx, act in enumerate(parsed["acts"]):
            if isinstance(act.get("rows"), list):
                act["rows"] = act["rows"][:3]
            if isinstance(act.get("cards"), list):
                act["cards"] = act["cards"][:3]
            if isinstance(act.get("demo_pills"), list):
                act["demo_pills"] = act["demo_pills"][:4]
            if not str(act.get("voiceover") or "").strip():
                act["voiceover"] = fallback["acts"][min(idx, len(fallback["acts"]) - 1)]["voiceover"]
            if act.get("id") == "demo":
                act.setdefault("demo_type", demo_type)
                act.setdefault("url_bar", f"purstech.com/tools/{tool_slug}")
        valid_beats = {
            "stat_hook", "pain_receipt", "kinetic_pivot", "live_demo",
            "kpi_burst", "use_case", "privacy_diagram", "ecosystem_grid", "cta_endcard",
        }
        fb_chapters = fallback.get("chapters", [])
        if isinstance(parsed.get("chapters"), list):
            for cidx, ch in enumerate(parsed["chapters"]):
                if isinstance(ch.get("bullets"), list):
                    ch["bullets"] = ch["bullets"][:3]
                if isinstance(ch.get("rows"), list):
                    ch["rows"] = ch["rows"][:3]
                if isinstance(ch.get("kpis"), list):
                    ch["kpis"] = ch["kpis"][:3]
                if isinstance(ch.get("tools"), list):
                    ch["tools"] = ch["tools"][:8]
                if not str(ch.get("voiceover") or "").strip() and fb_chapters:
                    ch["voiceover"] = fb_chapters[min(cidx, len(fb_chapters) - 1)]["voiceover"]
        parsed.setdefault("thumbnail", fallback["thumbnail"])
        parsed.setdefault("copy_kit", fallback["copy_kit"])
        if video_format == "long":
            chs = parsed.get("chapters") or []
            if len(chs) < 6 or not all(c.get("beat_type") in valid_beats for c in chs):
                parsed["chapters"] = fb_chapters
        return parsed
    except Exception as exc:
        print(f"[DIRECTOR WARN] Storyboard JSON validation failed ({exc}); using high-craft fallback.")
        return fallback
