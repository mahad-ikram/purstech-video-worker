#!/usr/bin/env python3
"""
PursTech Spotlight v3 — 8 Rotating All-Dark Visual Design Styles
Every theme stays strictly inside the #0A0A14 / #13131F PursTech dark identity
with the exact PT (#6C3AFF / #00D4FF) favicon + Purs/Tech wordmark.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StyleTheme:
    id: str
    name: str
    bg_pattern: str          # dots | cad_grid | radar_rings | thirds_grid | scan_beams | hex_mesh | ledger_lines | editorial_rules
    primary: tuple[int, int, int]
    secondary: tuple[int, int, int]
    accent: tuple[int, int, int]
    hero_mechanic: str       # laser_wipe | radial_vault | qr_scanner | biometric_frame | fold_3d | terminal_diff | kpi_ramp | score_meter
    default_voice: str
    categories: tuple[str, ...]
    tagline_badge: str


STYLES: dict[str, StyleTheme] = {
    "neon_scanner": StyleTheme(
        id="neon_scanner",
        name="Neon Laser Studio",
        bg_pattern="scan_beams",
        primary=(108, 58, 255),
        secondary=(0, 212, 255),
        accent=(16, 185, 129),
        hero_mechanic="laser_wipe",
        default_voice="Puck",
        categories=("image", "ai"),
        tagline_badge="LOCAL AI STUDIO",
    ),
    "telemetry_vault": StyleTheme(
        id="telemetry_vault",
        name="Hydraulic Telemetry Vault",
        bg_pattern="dots",
        primary=(16, 185, 129),
        secondary=(0, 212, 255),
        accent=(108, 58, 255),
        hero_mechanic="radial_vault",
        default_voice="Zephyr",
        categories=("pdf", "compression"),
        tagline_badge="FREE BROWSER TOOL",
    ),
    "viewfinder_matrix": StyleTheme(
        id="viewfinder_matrix",
        name="Camera Viewfinder Matrix",
        bg_pattern="radar_rings",
        primary=(0, 212, 255),
        secondary=(16, 185, 129),
        accent=(108, 58, 255),
        hero_mechanic="qr_scanner",
        default_voice="Aoede",
        categories=("qr", "utility", "network"),
        tagline_badge="INSTANT SCAN TOOL",
    ),
    "biometric_studio": StyleTheme(
        id="biometric_studio",
        name="Biometric Framing Studio",
        bg_pattern="thirds_grid",
        primary=(16, 185, 129),
        secondary=(108, 58, 255),
        accent=(0, 212, 255),
        hero_mechanic="biometric_frame",
        default_voice="Fenrir",
        categories=("photo", "id", "passport"),
        tagline_badge="STUDIO FROM HOME",
    ),
    "cad_blueprint_3d": StyleTheme(
        id="cad_blueprint_3d",
        name="3D CAD Blueprint",
        bg_pattern="cad_grid",
        primary=(0, 212, 255),
        secondary=(245, 158, 11),
        accent=(108, 58, 255),
        hero_mechanic="fold_3d",
        default_voice="Leda",
        categories=("print", "packaging", "dieline", "barcode"),
        tagline_badge="3D CAD DIELINE TOOL",
    ),
    "terminal_pulse": StyleTheme(
        id="terminal_pulse",
        name="Cyber Terminal Pulse",
        bg_pattern="hex_mesh",
        primary=(0, 212, 255),
        secondary=(108, 58, 255),
        accent=(16, 185, 129),
        hero_mechanic="terminal_diff",
        default_voice="Puck",
        categories=("dev", "security", "code", "json", "regex"),
        tagline_badge="DEV & PRIVACY TOOL",
    ),
    "glass_dashboard": StyleTheme(
        id="glass_dashboard",
        name="Dark Glass Dashboard",
        bg_pattern="ledger_lines",
        primary=(16, 185, 129),
        secondary=(245, 158, 11),
        accent=(108, 58, 255),
        hero_mechanic="kpi_ramp",
        default_voice="Kore",
        categories=("finance", "calculator", "loan", "invoice"),
        tagline_badge="SMART CALCULATOR",
    ),
    "editorial_spotlight": StyleTheme(
        id="editorial_spotlight",
        name="Editorial Score Meter",
        bg_pattern="editorial_rules",
        primary=(108, 58, 255),
        secondary=(0, 212, 255),
        accent=(245, 158, 11),
        hero_mechanic="score_meter",
        default_voice="Aoede",
        categories=("seo", "text", "writing", "markdown"),
        tagline_badge="SEO & CONTENT TOOL",
    ),
}

STYLE_ORDER = list(STYLES.keys())


def pick_style_for_tool(
    slug: str,
    category: str = "",
    recent_styles: list[str] | None = None,
    override: str = "",
) -> StyleTheme:
    """Chooses the best matching visual style while never repeating the previous day's style."""
    if override and override in STYLES:
        return STYLES[override]

    hay = f"{slug} {category}".lower()
    last_style = (recent_styles or [None])[0]

    # Direct keyword/category match first
    for st in STYLES.values():
        if st.id == last_style:
            continue
        if any(k in hay for k in st.categories):
            return st

    # Rotate sequentially away from recent styles
    recent_set = set((recent_styles or [])[:3])
    for sid in STYLE_ORDER:
        if sid not in recent_set and sid != last_style:
            return STYLES[sid]
    return STYLES[STYLE_ORDER[0]]
