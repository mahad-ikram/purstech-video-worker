#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Hardened Script & 4-Platform Copy Kit Engine
Uses x-goog-api-key header for Gemini (zero URL key leakage) + Groq fallback.
"""

from __future__ import annotations

import json
import os
import re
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
    return json.loads(raw[start:end + 1])


def _call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_TEXT_MODEL}:generateContent"
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.72,
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=90)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _call_groq(prompt: str) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY not set")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Return ONLY valid JSON matching the requested schema."},
            {"role": "user", "content": prompt},
        ],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=90)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _build_prompt(
    tool_name: str,
    tool_slug: str,
    tool_url: str,
    category: str,
    description: str,
    video_format: str,
) -> str:
    if video_format == "long":
        return f"""You are the creative director for PursTech (https://www.purstech.com), a suite of 80+ free, browser-based utility tools.
Write a crisp, encouraging, high-retention 3-to-4 minute LONG-FORM YouTube/LinkedIn deep-dive video package for this tool:
- Tool Name: {tool_name}
- Slug: {tool_slug}
- URL: {tool_url}
- Category: {category}
- What it does: {description}

Return ONLY a JSON object with this exact schema:
{{
  "video_format": "long",
  "hook_headline": "Short punchy 4-7 word headline for thumbnail & intro",
  "hook_sub": "Short 6-10 word subheadline",
  "problem_bullets": ["daily pain point 1", "daily pain point 2", "daily pain point 3"],
  "proof_badges": ["100% Free", "Runs in Browser", "No Sign-Up"],
  "cta_headline": "Try {tool_name} Free",
  "cta_button": "Open on PursTech.com",
  "chapters": [
    {{
      "title": "The Problem",
      "badge": "INTRO",
      "visual_note": "Short 1-line UI label",
      "bullets": ["point 1", "point 2"],
      "narration": "75-95 spoken words in upbeat, natural conversational English."
    }},
    {{
      "title": "Why Old Workflows Fail",
      "badge": "PROBLEM",
      "visual_note": "Short 1-line UI label",
      "bullets": ["point 1", "point 2"],
      "narration": "75-95 spoken words."
    }},
    {{
      "title": "Live Walkthrough on PursTech",
      "badge": "DEMO",
      "visual_note": "Short 1-line UI label",
      "bullets": ["step 1", "step 2", "step 3"],
      "narration": "90-115 spoken words."
    }},
    {{
      "title": "Pro Tips & Speed Shortcuts",
      "badge": "PRO TIPS",
      "visual_note": "Short 1-line UI label",
      "bullets": ["tip 1", "tip 2", "tip 3"],
      "narration": "80-100 spoken words."
    }},
    {{
      "title": "Try It Free Right Now",
      "badge": "CTA",
      "visual_note": "Short 1-line UI label",
      "bullets": ["No installs", "No watermarks", "{tool_url}"],
      "narration": "65-80 spoken words with a super engaging call-to-action."
    }}
  ],
  "full_voiceover": "Concatenate all chapter narrations seamlessly (approx 390-480 words).",
  "thumbnail_title": "3-4 HUGE WORDS",
  "thumbnail_badge": "FREE BROWSER TOOL",
  "copy_kit": {{
    "youtube": {{
      "title": "SEO title under 70 chars (NO #Shorts)",
      "description": "Rich description with benefits and link {tool_url}.",
      "tags": ["purstech", "{tool_slug}", "free online tool", "productivity"],
      "first_comment": "Engaging pinned question + direct link {tool_url}"
    }},
    "linkedin": {{
      "title": "Thoughtful founder/builder title",
      "body": "Clean scannable post explaining the real-world problem and how {tool_name} solves it + {tool_url}",
      "alt_text": "Concise descriptive alt text for the video",
      "first_comment": "Direct link {tool_url} + conversation prompt"
    }},
    "instagram": {{
      "caption": "Punchy caption with line breaks + CTA",
      "hashtags": ["#PursTech", "#ProductivityTools", "#FreeTools", "#WebTools", "#TechTips"],
      "first_comment": "Direct link mention + engaging question"
    }},
    "facebook": {{
      "title": "Clear benefit-driven title",
      "description": "Friendly description + {tool_url}",
      "first_comment": "Question + direct link {tool_url}"
    }}
  }}
}}"""

    return f"""You are the creative director for PursTech (https://www.purstech.com), a suite of 80+ free, browser-based utility tools.
Write an upbeat, energetic, encouraging 35-to-45 second SHORT-FORM promo video package for this single tool:
- Tool Name: {tool_name}
- Slug: {tool_slug}
- URL: {tool_url}
- Category: {category}
- What it does: {description}

Arc: Daily-life problem hook -> Quick frustration -> PursTech instant solution -> 3 crisp proof badges -> Super engaging click CTA.
Target spoken length: 95 to 118 words total.

Return ONLY a JSON object with this exact schema:
{{
  "video_format": "short",
  "hook_headline": "Short punchy 4-7 word problem headline",
  "hook_sub": "Short 5-9 word upbeat promise",
  "problem_bullets": ["relatable pain 1", "relatable pain 2", "relatable pain 3"],
  "solution_steps": ["Upload or paste", "Instant local processing", "Export clean result"],
  "proof_badges": ["100% Free", "Browser-Private", "No Sign-Up"],
  "cta_headline": "Try {tool_name} Free",
  "cta_button": "Click Link in Bio / Below",
  "full_voiceover": "95-118 spoken words. Sound genuinely upbeat, happening, encouraging, and human. End with a high-energy CTA mentioning PursTech.com.",
  "copy_kit": {{
    "youtube": {{
      "title": "Hooky Shorts title under 65 chars #Shorts",
      "description": "Short description + {tool_url} + #Shorts #PursTech",
      "tags": ["purstech", "{tool_slug}", "shorts", "free tools"],
      "first_comment": "Direct link {tool_url} + engaging question"
    }},
    "linkedin": {{
      "title": "Crisp professional hook title",
      "body": "Short scannable post about the daily problem + {tool_name} fix + {tool_url}",
      "alt_text": "Descriptive alt text for accessibility",
      "first_comment": "Direct link {tool_url} + question"
    }},
    "instagram": {{
      "caption": "Punchy Reels caption with hook, bullets, and CTA",
      "hashtags": ["#PursTech", "#Reels", "#TechTips", "#FreeTools", "#Productivity"],
      "first_comment": "Comment TOOL or visit PursTech.com + quick question"
    }},
    "facebook": {{
      "title": "Benefit-driven title",
      "description": "Friendly upbeat description + {tool_url}",
      "first_comment": "Direct link {tool_url} + engaging prompt"
    }}
  }}
}}"""


def _fallback_package(
    tool_name: str,
    tool_slug: str,
    tool_url: str,
    description: str,
    video_format: str,
) -> dict[str, Any]:
    if video_format == "long":
        chapters = [
            {
                "title": "The Daily Workflow Bottleneck",
                "badge": "INTRO",
                "visual_note": f"Why {tool_name} saves real time",
                "bullets": ["No bloated desktop software", "No hidden paywalls or accounts"],
                "narration": f"We have all been stuck wasting time on something that should take ten seconds. Today on PursTech, we are walking through {tool_name}—completely free, right in your browser, with zero sign-up.",
            },
            {
                "title": "What Slows Most People Down",
                "badge": "PROBLEM",
                "visual_note": "Old tools vs. browser-first speed",
                "bullets": ["Slow uploads & watermarks", "Confusing menus for simple tasks"],
                "narration": "Most apps force you to create an account, install heavy packages, or accept annoying watermarks just to finish one quick job. That friction adds up every single day.",
            },
            {
                "title": f"How {tool_name} Works Live",
                "badge": "DEMO",
                "visual_note": tool_url,
                "bullets": ["Open the tool in your browser", "Apply your settings", "Export cleanly in seconds"],
                "narration": f"With {tool_name} on PursTech, {description} Everything runs smoothly with a clean dark interface designed for speed and accuracy.",
            },
            {
                "title": "Quick Pro Tips",
                "badge": "PRO TIPS",
                "visual_note": "Get better results faster",
                "bullets": ["Bookmark it for daily access", "Check our 80+ companion tools"],
                "narration": "Pro tip: bookmark your most-used PursTech tools right in your browser bar, and explore our full suite of over eighty free utilities whenever you need a fast fix.",
            },
            {
                "title": "Try It Free Right Now",
                "badge": "CTA",
                "visual_note": "purstech.com",
                "bullets": ["100% Free", "No Sign-Up", tool_url],
                "narration": f"Go try {tool_name} free right now at PursTech.com. The direct link is right in the description and pinned comment—go save yourself ten minutes today!",
            },
        ]
        return {
            "video_format": "long",
            "hook_headline": f"Master {tool_name} in Minutes",
            "hook_sub": "Free browser workflow — zero installs or sign-up",
            "problem_bullets": ["Bloated desktop apps", "Annoying paywalls", "Slow manual steps"],
            "proof_badges": ["100% Free", "Runs in Browser", "No Sign-Up"],
            "cta_headline": f"Try {tool_name} Free",
            "cta_button": "Open on PursTech.com",
            "chapters": chapters,
            "full_voiceover": " ".join(c["narration"] for c in chapters),
            "thumbnail_title": tool_name.upper()[:20],
            "thumbnail_badge": "FREE DEEP-DIVE",
            "copy_kit": {
                "youtube": {
                    "title": f"{tool_name} Full Walkthrough — Free Browser Tool on PursTech",
                    "description": f"{description}\n\nTry it free: {tool_url}",
                    "tags": ["purstech", tool_slug, "free tools", "tutorial"],
                    "first_comment": f"Try {tool_name} here: {tool_url} — Which tool should we cover next?",
                },
                "linkedin": {
                    "title": f"How {tool_name} eliminates a daily workflow bottleneck",
                    "body": f"{description}\n\nNo sign-up, no watermarks — try it free: {tool_url}",
                    "alt_text": f"Walkthrough video demonstrating {tool_name} on PursTech.com",
                    "first_comment": f"Direct link: {tool_url}",
                },
                "instagram": {
                    "caption": f"Stop wasting time on clunky apps. {tool_name} is free right in your browser on PursTech.com.",
                    "hashtags": ["#PursTech", "#Productivity", "#FreeTools", "#WebTools"],
                    "first_comment": f"Link: {tool_url} — Save this for your next project!",
                },
                "facebook": {
                    "title": f"{tool_name} — Free Browser Tool",
                    "description": f"{description}\n\nTry it free: {tool_url}",
                    "first_comment": f"Open {tool_name} free: {tool_url}",
                },
            },
        }

    return {
        "video_format": "short",
        "hook_headline": f"Still Struggling With {tool_name}?",
        "hook_sub": "Fix it free in seconds — right in your browser!",
        "problem_bullets": ["Clunky desktop installs", "Surprise paywalls", "Wasted time every day"],
        "solution_steps": ["Open PursTech.com", f"Launch {tool_name}", "Export clean result"],
        "proof_badges": ["100% Free", "Browser-Private", "No Sign-Up"],
        "cta_headline": f"Try {tool_name} Free",
        "cta_button": "Click PursTech.com Now",
        "full_voiceover": (
            f"Still fighting clunky apps just to finish a quick task? "
            f"Meet {tool_name} on PursTech! {description} "
            f"No installs, no watermarks, no sign-up—just open your browser, get instant results, and keep moving. "
            f"It is one of over eighty free tools waiting for you at PursTech.com. "
            f"Click the link below and try it right now!"
        ),
        "copy_kit": {
            "youtube": {
                "title": f"Fix It Fast With {tool_name} on PursTech #Shorts",
                "description": f"{description}\n\nTry free: {tool_url}\n#Shorts #PursTech",
                "tags": ["purstech", tool_slug, "shorts", "free tools"],
                "first_comment": f"Try it free right here: {tool_url}",
            },
            "linkedin": {
                "title": f"Quick win: {tool_name} free in your browser",
                "body": f"{description}\n\nZero sign-up, zero clutter: {tool_url}",
                "alt_text": f"Short promo video showing {tool_name} on PursTech",
                "first_comment": f"Direct link: {tool_url} — what's your daily go-to utility?",
            },
            "instagram": {
                "caption": f"Daily headache, solved in seconds. Try {tool_name} free on PursTech.com!",
                "hashtags": ["#PursTech", "#Reels", "#FreeTools", "#TechTips"],
                "first_comment": f"Direct link: {tool_url}",
            },
            "facebook": {
                "title": f"{tool_name} — Instant Free Fix",
                "description": f"{description}\n\nTry it free: {tool_url}",
                "first_comment": f"Open {tool_name}: {tool_url}",
            },
        },
    }


def generate_script_and_copy(
    tool_name: str,
    tool_slug: str,
    tool_url: str,
    category: str = "utility",
    description: str = "",
    video_format: str = "short",
) -> dict[str, Any]:
    desc = description.strip() or f"{tool_name} lets you get the job done cleanly and privately in your browser."
    fmt = "long" if video_format == "long" else "short"
    prompt = _build_prompt(tool_name, tool_slug, tool_url, category, desc, fmt)

    for label, fn in (("gemini", _call_gemini), ("groq", _call_groq)):
        try:
            raw = fn(prompt)
            data = _extract_json(raw)
            if data.get("full_voiceover") and data.get("copy_kit"):
                data["video_format"] = fmt
                data["_provider"] = label
                print(f"[SCRIPT OK] provider={label} format={fmt} tool={tool_slug}")
                return data
        except Exception as exc:
            print(f"[SCRIPT WARN] {label} failed: {type(exc).__name__}")

    print("[SCRIPT WARN] Using deterministic fallback script.")
    fb = _fallback_package(tool_name, tool_slug, tool_url, desc, fmt)
    fb["_provider"] = "fallback"
    return fb
