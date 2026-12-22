#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.0 Agency Motion Engine) — Style & Archetype Registry
8 distinct all-dark PursTech art directions + 6 distinct agency storytelling archetypes.
All anchored strictly in PursTech's brand palette (#0A0A14 / #13131F / #6C3AFF / #00D4FF / #10B981 / #FF3A6C / #F59E0B).
"""

from __future__ import annotations

import datetime as dt
import hashlib
from typing import Any

BRAND_COLORS = {
    "bg_deep": "#0A0A14",
    "bg_card": "#13131F",
    "violet": "#6C3AFF",
    "cyan": "#00D4FF",
    "emerald": "#10B981",
    "coral": "#FF3A6C",
    "amber": "#F59E0B",
    "text_primary": "#F8FAFC",
    "text_muted": "#94A3B8",
}

ARCHETYPES: list[dict[str, str]] = [
    {
        "id": "pain_receipt_demo",
        "name": "Cost & Time Receipt",
        "hook_style": "Itemized receipt showing hidden time, fees, and paywalls of the old way before revealing PursTech's free browser fix.",
        "act1_visual": "receipt_card",
    },
    {
        "id": "split_chaos_calm",
        "name": "Chaos vs. Calm Split",
        "hook_style": "Contrasts cluttered tabs, sign-up popups, and watermarks against one clean browser click on PursTech.",
        "act1_visual": "chaos_cards",
    },
    {
        "id": "live_speedrun",
        "name": "5-Second Speedrun",
        "hook_style": "Opens with a ticking deadline scenario ('Client needs this in 2 minutes') and proves how fast PursTech finishes it.",
        "act1_visual": "speedrun_timer",
    },
    {
        "id": "myth_vs_reality",
        "name": "Paywall Myth Buster",
        "hook_style": "Calls out the myth that you need expensive desktop apps or $20/mo subscriptions for a simple everyday task.",
        "act1_visual": "myth_bust",
    },
    {
        "id": "before_after_transform",
        "name": "Instant Transformation",
        "hook_style": "Leads immediately with the dramatic before-and-after frustration, then zooms straight into the live browser transformation.",
        "act1_visual": "pain_stack",
    },
    {
        "id": "mini_story_vignette",
        "name": "Everyday Relatable Story",
        "hook_style": "Casual real-life moment ('Friday 4:55 PM, 20 files to fix...') that resolves effortlessly with zero installs and zero cost.",
        "act1_visual": "story_chat",
    },
]

STYLES: list[dict[str, Any]] = [
    {
        "id": "neon_studio",
        "name": "Neon Studio Glow",
        "bg": "#0A0A14",
        "card": "rgba(19, 19, 31, 0.88)",
        "accent": "#6C3AFF",
        "accent2": "#00D4FF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(108, 58, 255, 0.28)",
        "glow_b": "rgba(0, 212, 255, 0.18)",
        "backdrop": "grid",
        "font_display": "'Inter Display', 'Inter', 'Plus Jakarta Sans', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DM Sans', 'DejaVu Sans', sans-serif",
        "music_key": "fmaj7_upbeat",
    },
    {
        "id": "obsidian_telemetry",
        "name": "Obsidian Telemetry",
        "bg": "#080912",
        "card": "rgba(16, 18, 32, 0.90)",
        "accent": "#00D4FF",
        "accent2": "#10B981",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(0, 212, 255, 0.24)",
        "glow_b": "rgba(16, 185, 129, 0.16)",
        "backdrop": "dots",
        "font_display": "'Space Grotesk', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'DM Sans', 'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "dmaj7_crisp",
    },
    {
        "id": "cyber_prism",
        "name": "Cyber Prism Glass",
        "bg": "#0B0A16",
        "card": "rgba(22, 19, 38, 0.86)",
        "accent": "#8B5CF6",
        "accent2": "#00D4FF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(139, 92, 246, 0.28)",
        "glow_b": "rgba(255, 58, 108, 0.14)",
        "backdrop": "radial_rings",
        "font_display": "'Plus Jakarta Sans', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "am7_groove",
    },
    {
        "id": "emerald_lab",
        "name": "Emerald Clean Lab",
        "bg": "#070D14",
        "card": "rgba(14, 24, 34, 0.88)",
        "accent": "#10B981",
        "accent2": "#00D4FF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(16, 185, 129, 0.24)",
        "glow_b": "rgba(108, 58, 255, 0.18)",
        "backdrop": "grid",
        "font_display": "'DM Sans', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "fmaj7_upbeat",
    },
    {
        "id": "amber_blueprint",
        "name": "Precision Blueprint",
        "bg": "#0A0C16",
        "card": "rgba(18, 21, 34, 0.90)",
        "accent": "#F59E0B",
        "accent2": "#00D4FF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(245, 158, 11, 0.20)",
        "glow_b": "rgba(0, 212, 255, 0.20)",
        "backdrop": "blueprint",
        "font_display": "'Space Grotesk', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "dmaj7_crisp",
    },
    {
        "id": "crimson_focus",
        "name": "High-Contrast Editorial",
        "bg": "#0B0913",
        "card": "rgba(20, 17, 30, 0.90)",
        "accent": "#FF3A6C",
        "accent2": "#6C3AFF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(255, 58, 108, 0.22)",
        "glow_b": "rgba(108, 58, 255, 0.22)",
        "backdrop": "dots",
        "font_display": "'Plus Jakarta Sans', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'DM Sans', 'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "am7_groove",
    },
    {
        "id": "midnight_aurora",
        "name": "Midnight Aurora",
        "bg": "#080B16",
        "card": "rgba(17, 20, 36, 0.86)",
        "accent": "#00D4FF",
        "accent2": "#6C3AFF",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(0, 212, 255, 0.24)",
        "glow_b": "rgba(108, 58, 255, 0.24)",
        "backdrop": "radial_rings",
        "font_display": "'Inter Display', 'Inter', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "fmaj7_upbeat",
    },
    {
        "id": "violet_pulse",
        "name": "Violet Pulse Studio",
        "bg": "#090814",
        "card": "rgba(19, 17, 34, 0.88)",
        "accent": "#6C3AFF",
        "accent2": "#10B981",
        "success": "#10B981",
        "danger": "#FF3A6C",
        "glow_a": "rgba(108, 58, 255, 0.28)",
        "glow_b": "rgba(16, 185, 129, 0.18)",
        "backdrop": "grid",
        "font_display": "'Space Grotesk', 'Plus Jakarta Sans', 'DejaVu Sans', sans-serif",
        "font_body": "'Inter', 'DejaVu Sans', sans-serif",
        "music_key": "dmaj7_crisp",
    },
]

# Map legacy style IDs from admin UI to new v4.0 styles seamlessly
_LEGACY_STYLE_MAP = {
    "neon_laser": "neon_studio",
    "telemetry_vault": "obsidian_telemetry",
    "qr_viewfinder": "emerald_lab",
    "biometric_studio": "cyber_prism",
    "cad_blueprint": "amber_blueprint",
    "terminal_pulse": "violet_pulse",
    "glass_dashboard": "midnight_aurora",
    "editorial_meter": "crimson_focus",
}


def pick_style(
    tool_slug: str = "",
    style_override: str = "",
    recent_styles: list[str] | None = None,
) -> dict[str, Any]:
    """Selects a dark PursTech art direction, rotating daily and avoiding recent repeats."""
    if style_override and style_override not in ("auto", ""):
        mapped = _LEGACY_STYLE_MAP.get(style_override, style_override)
        for st in STYLES:
            if st["id"] == mapped:
                return st
    recent = set(recent_styles or [])
    day_seed = int(dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d"))
    slug_hash = int(hashlib.md5((tool_slug or "purstech").encode()).hexdigest()[:6], 16)
    candidates = [s for s in STYLES if s["id"] not in recent] or STYLES
    return candidates[(day_seed + slug_hash) % len(candidates)]


def pick_archetype(
    tool_slug: str = "",
    archetype_override: str = "",
    recent_archetypes: list[str] | None = None,
) -> dict[str, str]:
    """Selects a fresh storytelling archetype so consecutive videos never repeat the same format."""
    if archetype_override and archetype_override not in ("auto", ""):
        for a in ARCHETYPES:
            if a["id"] == archetype_override:
                return a
    recent = set(recent_archetypes or [])
    day_seed = int(dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d"))
    slug_hash = int(hashlib.md5((tool_slug + "_arc").encode()).hexdigest()[:6], 16)
    candidates = [a for a in ARCHETYPES if a["id"] not in recent] or ARCHETYPES
    return candidates[(day_seed + slug_hash) % len(candidates)]
