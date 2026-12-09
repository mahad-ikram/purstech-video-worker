#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Scene Director & Tool Presets
Maps any PursTech tool slug into an 8-scene, 24-second ElevenLabs-grade
obsidian motion-graphics blueprint (show-first, quiet-luxury copywriting).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CinemaBlueprint:
    slug: str
    tool_name: str
    url_display: str
    grid_tiles: list[tuple[str, str]]  # 9 tiles: (icon_svg_key, label); index 4 is hero center
    form_title: str
    form_field_1_label: str
    form_field_1_value: str
    form_field_2_label: str
    form_field_2_value: str
    form_cta: str
    instant_output_badge: str
    instant_output_text: str
    beam_tokens: list[str]             # 3 tokens swept across glowing cyan light beam
    contour_claims: list[tuple[str, str]]  # 2-word kinetic claims: (plain_prefix, cyan_accent)
    demo_window_title: str
    demo_rows: list[tuple[str, str, str]]  # 3 rows shown in corner-node framed UI
    spotlight_title: str
    spotlight_sub: str
    bridge_left: str
    bridge_right: str
    code_horizon_lines: list[str]      # <= 58 chars per line so 3D code plane never wraps
    outro_positioning: str
    dur: float = 24.0
    extra: dict[str, Any] = field(default_factory=dict)


PRESETS: dict[str, CinemaBlueprint] = {
    "image-to-excel": CinemaBlueprint(
        slug="image-to-excel",
        tool_name="Image to Excel OCR",
        url_display="purstech.com/tools/image-to-excel",
        grid_tiles=[
            ("pdf", "PDF Merge"),
            ("img", "BG Remover"),
            ("code", "CSS Studio"),
            ("lock", "EXIF Strip"),
            ("table", "Image to Excel"),
            ("json", "JSON → XLS"),
            ("clock", "Time Zones"),
            ("qr", "WiFi QR"),
            ("seo", "Schema JSON"),
        ],
        form_title="Drop or Ctrl+V Screenshot",
        form_field_1_label="Source Image",
        form_field_1_value="q4-invoice-table.png (Local WASM)",
        form_field_2_label="Export Format",
        form_field_2_value="Formula-Safe .XLS / Sheets TSV",
        form_cta="Extract Table",
        instant_output_badge="WASM OCR · 0.8s",
        instant_output_text="42 cells extracted locally. Zero bytes uploaded.",
        beam_tokens=["WASM OCR", "CTRL+V", "ZERO UPLOAD"],
        contour_claims=[
            ("Zero", "uploads"),
            ("Instant", "accuracy"),
            ("100%", "private"),
        ],
        demo_window_title="Editable Sheet · Auto-Sum Ready",
        demo_rows=[
            ("Cloud Infrastructure", "12 mo", "$4,250.00"),
            ("Design Retainer", "04 wk", "$1,800.00"),
            ("Security Audit", "01 ×", "$2,400.00"),
        ],
        spotlight_title="Export clean spreadsheet",
        spotlight_sub="Formula-injection safe .XLS, .CSV & Google Sheets TSV",
        bridge_left="PNG / JPG",
        bridge_right="Clean .XLS",
        code_horizon_lines=[
            "const ocr = await createWorker('eng', { wasm: true });",
            "const rows = clusterColumns(blocks, 2.1);",
            "exportSheet(sanitizeCells(rows), 'invoice.xls');",
        ],
        outro_positioning="Browser Tools for Builders",
    ),
    "background-remover": CinemaBlueprint(
        slug="background-remover",
        tool_name="AI Background Remover",
        url_display="purstech.com/tools/background-remover",
        grid_tiles=[
            ("table", "Image to Excel"),
            ("pdf", "PDF Compress"),
            ("code", "CSS Studio"),
            ("lock", "EXIF Strip"),
            ("img", "BG Remover"),
            ("seo", "OG Generator"),
            ("clock", "Time Zones"),
            ("json", "JSON → XLS"),
            ("qr", "WiFi QR"),
        ],
        form_title="Local AI Cutout Studio",
        form_field_1_label="Input Asset",
        form_field_1_value="product-hero-4k.png (On-Device)",
        form_field_2_label="Output Mode",
        form_field_2_value="Transparent PNG · Full 4K Res",
        form_cta="Isolate Subject",
        instant_output_badge="ON-DEVICE AI · 1.2s",
        instant_output_text="Hair-edge alpha mask generated locally.",
        beam_tokens=["ON-DEVICE AI", "FULL HD", "NO WATERMARK"],
        contour_claims=[
            ("Crisp", "edges"),
            ("Zero", "uploads"),
            ("Always", "free"),
        ],
        demo_window_title="Alpha Mask · 4K Transparent PNG",
        demo_rows=[
            ("Subject Mask", "ONNX Local", "99.4% Edge"),
            ("Resolution", "Native 4K", "No Downscale"),
            ("Server Transfer", "0 Bytes", "100% Private"),
        ],
        spotlight_title="Download transparent PNG",
        spotlight_sub="Zero paywalls, zero watermarks, zero account required",
        bridge_left="Raw Photo",
        bridge_right="Alpha PNG",
        code_horizon_lines=[
            "const mask = await removeBg(blob, { local: true });",
            "canvas.compositeAlpha(src, mask, { native4K: true });",
            "downloadLocal(canvas.toBlob('image/png'), 'out.png');",
        ],
        outro_positioning="Local AI Tools for Creators",
    ),
    "time-zone-converter": CinemaBlueprint(
        slug="time-zone-converter",
        tool_name="Time Zone Converter",
        url_display="purstech.com/tools/time-zone-converter",
        grid_tiles=[
            ("table", "Image to Excel"),
            ("img", "BG Remover"),
            ("pdf", "PDF Merge"),
            ("code", "Cron Sim"),
            ("clock", "Time Zones"),
            ("json", "JSON → XLS"),
            ("lock", "EXIF Strip"),
            ("seo", "Schema JSON"),
            ("qr", "WiFi QR"),
        ],
        form_title="Global Meeting Overlap",
        form_field_1_label="Reference Time",
        form_field_1_value="10:00 AM EST · New York",
        form_field_2_label="Team Cities",
        form_field_2_value="London · Karachi · Tokyo · SF",
        form_cta="Sync Schedule",
        instant_output_badge="IANA DST · LIVE",
        instant_output_text="Zero DST math errors across 65+ cities.",
        beam_tokens=["IANA TZDB", "AUTO DST", "65+ CITIES"],
        contour_claims=[
            ("Zero", "guesswork"),
            ("Live", "overlap"),
            ("Instant", "sync"),
        ],
        demo_window_title="Live World Clock · Business Hours",
        demo_rows=[
            ("New York", "EST · UTC-5", "10:00 AM"),
            ("London", "GMT · UTC+0", "03:00 PM"),
            ("Karachi", "PKT · UTC+5", "08:00 PM"),
        ],
        spotlight_title="Copy meeting invite",
        spotlight_sub="All team zones formatted cleanly in one click",
        bridge_left="10 AM EST",
        bridge_right="Global Sync",
        code_horizon_lines=[
            "const fmt = Intl.DateTimeFormat('en-US', { timeZone });",
            "const slot = findOverlap(['New_York', 'Karachi']);",
            "clipboard.writeText(formatInvite(slot, { dst: true }));",
        ],
        outro_positioning="Precision Tools for Global Teams",
    ),
    "purstech-suite": CinemaBlueprint(
        slug="purstech-suite",
        tool_name="PursTech Suite",
        url_display="purstech.com",
        grid_tiles=[
            ("table", "Image to Excel"),
            ("img", "BG Remover"),
            ("code", "CSS Studio"),
            ("lock", "EXIF Strip"),
            ("spark", "74+ Free Tools"),
            ("pdf", "PDF Suite"),
            ("json", "JSON → XLS"),
            ("clock", "Time Zones"),
            ("seo", "Schema JSON"),
        ],
        form_title="Open Any Utility Instantly",
        form_field_1_label="Account Required",
        form_field_1_value="None — Zero Login, Zero Paywalls",
        form_field_2_label="Execution Engine",
        form_field_2_value="100% Client-Side WASM & Web APIs",
        form_cta="Launch Workspace",
        instant_output_badge="74+ TOOLS · READY",
        instant_output_text="Private by architecture. Files never leave your device.",
        beam_tokens=["74+ TOOLS", "WASM LOCAL", "ZERO LOGIN"],
        contour_claims=[
            ("Lowest", "friction"),
            ("Highest", "privacy"),
            ("Always", "free"),
        ],
        demo_window_title="PursTech Workspace · All Categories",
        demo_rows=[
            ("Image to Excel OCR", "WASM Local", "Ready"),
            ("AI Background Remover", "On-Device", "Ready"),
            ("CSS & Tailwind v4 Studio", "Instant Export", "Ready"),
        ],
        spotlight_title="Stop searching. Start doing.",
        spotlight_sub="74+ browser utilities built for developers, designers & ops",
        bridge_left="Your Files",
        bridge_right="Your Device",
        code_horizon_lines=[
            "import { runLocalWasm } from '@purstech/core';",
            "const out = await runLocalWasm(file, { upload: false });",
            "assert(out.bytesSent === 0 && !out.loginRequired);",
        ],
        outro_positioning="74+ Browser Tools for Builders",
    ),
}


def sanitize_slug(raw: str) -> str:
    """Normalizes any user-supplied tool slug into a safe lowercase filename/URL slug."""
    cleaned = (raw or "purstech-suite").strip().lower()
    cleaned = re.sub(r"^/?tools/", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9-]+", "-", cleaned).strip("-")
    return cleaned or "purstech-suite"


def get_blueprint(
    slug: str,
    custom_name: str = "",
    custom_claim: str = "",
    custom_outro: str = "",
) -> CinemaBlueprint:
    """Returns a curated preset or synthesizes a clean blueprint for any of PursTech's 74+ tools."""
    key = sanitize_slug(slug)
    if key in PRESETS:
        bp = PRESETS[key]
        if not (custom_name or custom_claim or custom_outro):
            return bp
        claims = list(bp.contour_claims)
        if custom_claim:
            parts = custom_claim.strip().split(None, 1)
            claims[0] = (parts[0], parts[1] if len(parts) > 1 else "speed")
        return CinemaBlueprint(
            **{
                **bp.__dict__,
                "tool_name": custom_name or bp.tool_name,
                "contour_claims": claims,
                "outro_positioning": custom_outro or bp.outro_positioning,
            }
        )

    pretty = custom_name or key.replace("-", " ").title()
    claims = [
        ("Instant", "results"),
        ("Zero", "uploads"),
        ("Always", "free"),
    ]
    if custom_claim:
        parts = custom_claim.strip().split(None, 1)
        claims[0] = (parts[0], parts[1] if len(parts) > 1 else "speed")

    return CinemaBlueprint(
        slug=key,
        tool_name=pretty,
        url_display=f"purstech.com/tools/{key}",
        grid_tiles=[
            ("table", "Image to Excel"),
            ("img", "BG Remover"),
            ("code", "CSS Studio"),
            ("lock", "EXIF Strip"),
            ("spark", pretty[:16]),
            ("pdf", "PDF Suite"),
            ("json", "JSON → XLS"),
            ("clock", "Time Zones"),
            ("seo", "Schema JSON"),
        ],
        form_title=f"Run {pretty} Locally",
        form_field_1_label="Execution Mode",
        form_field_1_value="100% Client-Side Browser Engine",
        form_field_2_label="Privacy Guarantee",
        form_field_2_value="Zero Server Uploads · No Sign-Up",
        form_cta=f"Launch {pretty[:14]}",
        instant_output_badge="LOCAL · INSTANT",
        instant_output_text=f"{pretty} completed in milliseconds on your device.",
        beam_tokens=["CLIENT-SIDE", "NO LOGIN", "100% FREE"],
        contour_claims=claims,
        demo_window_title=f"{pretty} · Browser Engine",
        demo_rows=[
            ("Processing", "Local Browser", "< 100 ms"),
            ("Server Uploads", "0 Bytes", "Private"),
            ("Account / Paywall", "None", "100% Free"),
        ],
        spotlight_title=f"Try {pretty} free",
        spotlight_sub="Runs locally inside your browser — zero sign-up required",
        bridge_left="Input",
        bridge_right="Instant Out",
        code_horizon_lines=[
            f"const out = await purstech.run('{key[:22]}', input);",
            "assert(out.bytesSent === 0 && !out.loginRequired);",
            "exportCleanOutput(out, { instant: true });",
        ],
        outro_positioning=custom_outro or "74+ Browser Tools for Builders",
    )
