#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Scene Director, Presets & Anti-Repetition Variant Engine
Supports 432 on-brand visual/audio combinations across 4 narrative arcs,
4 PursTech lighting angles, 3 textures, 3 musical keys, and 3 orb styles,
plus direct hydration from Gemini Creative Director JSON storyboards.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

VALID_ARCS = ("show_first", "hook_proof", "speed_run", "problem_bridge")
VALID_LIGHTING = ("violet_top_cyan_bot", "cyan_top_violet_bot", "center_indigo_halo", "aurora_diagonal")
VALID_TEXTURES = ("micro_dots", "fine_grid", "pure_obsidian")
VALID_AUDIO_MOODS = ("dm9_obsidian", "am9_midnight", "fm9_kinetic")
VALID_ORB_STYLES = ("liquid_sphere", "orbital_rings", "prism_pulse")
VALID_VOICES = (
    "en-US-AndrewNeural",
    "en-US-AvaNeural",
    "en-US-BrianNeural",
    "en-US-EmmaNeural",
    "none",
)

def _smart_trim(text: str, max_len: int) -> str:
    s = " ".join(str(text or "").split()).strip()
    if len(s) <= max_len:
        return s
    cut = s[:max_len].rsplit(" ", 1)[0].strip(" ·-,;:")
    return cut if len(cut) >= max(4, max_len // 2) else s[:max_len].strip()



@dataclass(frozen=True)
class CinemaBlueprint:
    slug: str
    tool_name: str
    url_display: str
    grid_tiles: list[tuple[str, str]]      # 9 tiles: (icon_svg_key, label); index 4 is hero center
    form_title: str
    form_field_1_label: str
    form_field_1_value: str
    form_field_2_label: str
    form_field_2_value: str
    form_cta: str
    instant_output_badge: str
    instant_output_text: str
    beam_tokens: list[str]                 # 3 tokens swept across glowing light beam
    contour_claims: list[tuple[str, str]]  # 3 two-word kinetic claims: (plain_prefix, gradient_accent)
    demo_window_title: str
    demo_rows: list[tuple[str, str, str]]  # 3 rows shown in corner-node framed UI
    spotlight_title: str
    spotlight_sub: str
    bridge_left: str
    bridge_right: str
    code_horizon_lines: list[str]          # <= 58 chars per line so 3D code plane never wraps
    outro_positioning: str
    hook_eyebrow: str = ""                 # Optional 3-4 word cold-feed hook above Scene 1
    arc_id: str = "show_first"
    lighting_id: str = "violet_top_cyan_bot"
    texture_id: str = "micro_dots"
    audio_mood: str = "dm9_obsidian"
    orb_style: str = "liquid_sphere"
    voice_id: str = "en-US-AndrewNeural"
    voiceover_script: str = ""
    dur: float = 24.0
    extra: dict[str, Any] = field(default_factory=dict)


PRESETS: dict[str, CinemaBlueprint] = {
    "image-to-excel": CinemaBlueprint(
        slug="image-to-excel",
        tool_name="Image to Excel OCR",
        url_display="purstech.com/tools/image-to-excel",
        hook_eyebrow="Stop retyping tables.",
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
        arc_id="show_first",
        lighting_id="violet_top_cyan_bot",
        texture_id="micro_dots",
        audio_mood="dm9_obsidian",
        orb_style="liquid_sphere",
    ),
    "background-remover": CinemaBlueprint(
        slug="background-remover",
        tool_name="AI Background Remover",
        url_display="purstech.com/tools/background-remover",
        hook_eyebrow="Cutouts without uploads.",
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
        arc_id="hook_proof",
        lighting_id="cyan_top_violet_bot",
        texture_id="fine_grid",
        audio_mood="am9_midnight",
        orb_style="orbital_rings",
    ),
    "time-zone-converter": CinemaBlueprint(
        slug="time-zone-converter",
        tool_name="Time Zone Converter",
        url_display="purstech.com/tools/time-zone-converter",
        hook_eyebrow="Zero DST guesswork.",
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
        arc_id="speed_run",
        lighting_id="center_indigo_halo",
        texture_id="pure_obsidian",
        audio_mood="fm9_kinetic",
        orb_style="prism_pulse",
    ),
    "purstech-suite": CinemaBlueprint(
        slug="purstech-suite",
        tool_name="PursTech Suite",
        url_display="purstech.com",
        hook_eyebrow="74+ tools. Zero logins.",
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
        arc_id="problem_bridge",
        lighting_id="aurora_diagonal",
        texture_id="micro_dots",
        audio_mood="dm9_obsidian",
        orb_style="liquid_sphere",
    ),
}


def sanitize_slug(raw: str) -> str:
    """Normalizes any user-supplied tool slug into a safe lowercase filename/URL slug."""
    cleaned = (raw or "purstech-suite").strip().lower()
    cleaned = re.sub(r"^https?://[^/]+", "", cleaned)
    cleaned = re.sub(r"^/?tools/", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9-]+", "-", cleaned).strip("-")
    return cleaned or "purstech-suite"


def _pick_valid(val: str, valid: tuple[str, ...], fallback: str) -> str:
    v = (val or "").strip().lower()
    lookup = {item.lower(): item for item in valid}
    return lookup.get(v, fallback)


def from_storyboard_dict(data: dict[str, Any], fallback_slug: str = "purstech-suite") -> CinemaBlueprint:
    """Safely hydrates a CinemaBlueprint from Gemini Creative Director JSON or Supabase row."""
    slug = sanitize_slug(str(data.get("slug") or data.get("tool_slug") or fallback_slug))
    base = get_blueprint(slug)
    sb = data.get("storyboard_json") if isinstance(data.get("storyboard_json"), dict) else data

    raw_beams = sb.get("beam_tokens")
    beams = [str(x).strip()[:18] for x in raw_beams[:3]] if isinstance(raw_beams, list) and len(raw_beams) >= 3 else base.beam_tokens

    raw_claims = sb.get("contour_claims")
    claims: list[tuple[str, str]] = []
    if isinstance(raw_claims, list):
        for item in raw_claims[:3]:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                claims.append((str(item[0]).strip()[:14], str(item[1]).strip()[:14]))
            elif isinstance(item, dict) and item.get("prefix") and item.get("accent"):
                claims.append((str(item["prefix"]).strip()[:14], str(item["accent"]).strip()[:14]))
            elif isinstance(item, str) and item.strip():
                parts = item.strip().split(None, 1)
                claims.append((parts[0][:14], (parts[1] if len(parts) > 1 else "fast")[:14]))
    if len(claims) < 3:
        claims = base.contour_claims

    raw_rows = sb.get("demo_rows")
    rows: list[tuple[str, str, str]] = []
    if isinstance(raw_rows, list):
        for r in raw_rows[:3]:
            if isinstance(r, (list, tuple)) and len(r) >= 3:
                rows.append((_smart_trim(r[0], 28), _smart_trim(r[1], 24), _smart_trim(r[2], 20)))
    if len(rows) < 3:
        rows = base.demo_rows

    raw_code = sb.get("code_horizon_lines")
    code_lines = (
        [str(ln).strip()[:58] for ln in raw_code[:3] if str(ln).strip()]
        if isinstance(raw_code, list)
        else []
    )
    if len(code_lines) < 3:
        code_lines = base.code_horizon_lines

    tool_name = str(sb.get("tool_name") or data.get("tool_name") or base.tool_name).strip()[:40]
    tiles = list(base.grid_tiles)
    tiles[4] = (tiles[4][0], _smart_trim(tool_name, 24))

    return CinemaBlueprint(
        slug=slug,
        tool_name=tool_name,
        url_display=str(sb.get("url_display") or base.url_display).strip()[:64],
        hook_eyebrow=str(sb.get("hook_eyebrow") or base.hook_eyebrow).strip()[:42],
        grid_tiles=tiles,
        form_title=str(sb.get("form_title") or base.form_title).strip()[:42],
        form_field_1_label=str(sb.get("form_field_1_label") or base.form_field_1_label).strip()[:28],
        form_field_1_value=str(sb.get("form_field_1_value") or base.form_field_1_value).strip()[:42],
        form_field_2_label=str(sb.get("form_field_2_label") or base.form_field_2_label).strip()[:28],
        form_field_2_value=str(sb.get("form_field_2_value") or base.form_field_2_value).strip()[:42],
        form_cta=str(sb.get("form_cta") or base.form_cta).strip()[:22],
        instant_output_badge=str(sb.get("instant_output_badge") or base.instant_output_badge).strip()[:26],
        instant_output_text=str(sb.get("instant_output_text") or base.instant_output_text).strip()[:58],
        beam_tokens=beams,
        contour_claims=claims,
        demo_window_title=str(sb.get("demo_window_title") or base.demo_window_title).strip()[:44],
        demo_rows=rows,
        spotlight_title=str(sb.get("spotlight_title") or base.spotlight_title).strip()[:36],
        spotlight_sub=str(sb.get("spotlight_sub") or base.spotlight_sub).strip()[:64],
        bridge_left=_smart_trim(sb.get("bridge_left") or base.bridge_left, 22),
        bridge_right=_smart_trim(sb.get("bridge_right") or base.bridge_right, 22),
        code_horizon_lines=code_lines,
        outro_positioning=_smart_trim(sb.get("outro_positioning") or base.outro_positioning, 56),
        arc_id=_pick_valid(str(data.get("arc_id") or sb.get("arc_id") or ""), VALID_ARCS, base.arc_id),
        lighting_id=_pick_valid(str(data.get("lighting_id") or sb.get("lighting_id") or ""), VALID_LIGHTING, base.lighting_id),
        texture_id=_pick_valid(str(data.get("texture_id") or sb.get("texture_id") or ""), VALID_TEXTURES, base.texture_id),
        audio_mood=_pick_valid(str(data.get("audio_mood") or sb.get("audio_mood") or ""), VALID_AUDIO_MOODS, base.audio_mood),
        orb_style=_pick_valid(str(data.get("orb_style") or sb.get("orb_style") or ""), VALID_ORB_STYLES, base.orb_style),
        voice_id=_pick_valid(str(sb.get("voice_id") or data.get("voice_id") or ""), VALID_VOICES, base.voice_id),
        voiceover_script=str(sb.get("voiceover_script") or data.get("voiceover_script") or base.voiceover_script or "").strip()[:600],
    )


def get_blueprint(
    slug: str,
    custom_name: str = "",
    custom_claim: str = "",
    custom_outro: str = "",
    arc_id: str = "",
    lighting_id: str = "",
    texture_id: str = "",
    audio_mood: str = "",
    orb_style: str = "",
) -> CinemaBlueprint:
    """Returns a curated preset or synthesizes a clean blueprint for any of PursTech's 74+ tools."""
    key = sanitize_slug(slug)
    if key in PRESETS:
        bp = PRESETS[key]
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
                "arc_id": _pick_valid(arc_id, VALID_ARCS, bp.arc_id),
                "lighting_id": _pick_valid(lighting_id, VALID_LIGHTING, bp.lighting_id),
                "texture_id": _pick_valid(texture_id, VALID_TEXTURES, bp.texture_id),
                "audio_mood": _pick_valid(audio_mood, VALID_AUDIO_MOODS, bp.audio_mood),
                "orb_style": _pick_valid(orb_style, VALID_ORB_STYLES, bp.orb_style),
                "voiceover_script": bp.voiceover_script or (
                    f"Still uploading private files to slow online tools? Meet {custom_name or bp.tool_name} on PursTech. "
                    f"It runs 100% locally inside your browser with zero uploads and zero paywalls. "
                    f"Try it free right now at purstech.com!"
                ),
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

    # Deterministic anti-repetition seed from slug hash so even un-directed dynamic tools vary
    h = sum(ord(c) for c in key)
    return CinemaBlueprint(
        slug=key,
        tool_name=pretty,
        url_display=f"purstech.com/tools/{key}",
        hook_eyebrow=f"Run {_smart_trim(pretty, 20)} locally.",
        grid_tiles=[
            ("table", "Image to Excel"),
            ("img", "BG Remover"),
            ("code", "CSS Studio"),
            ("lock", "EXIF Strip"),
            ("spark", _smart_trim(pretty, 22)),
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
        form_cta=f"Launch {_smart_trim(pretty, 14)}",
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
        arc_id=_pick_valid(arc_id, VALID_ARCS, VALID_ARCS[h % len(VALID_ARCS)]),
        lighting_id=_pick_valid(lighting_id, VALID_LIGHTING, VALID_LIGHTING[(h // 3) % len(VALID_LIGHTING)]),
        texture_id=_pick_valid(texture_id, VALID_TEXTURES, VALID_TEXTURES[(h // 7) % len(VALID_TEXTURES)]),
        audio_mood=_pick_valid(audio_mood, VALID_AUDIO_MOODS, VALID_AUDIO_MOODS[(h // 5) % len(VALID_AUDIO_MOODS)]),
        orb_style=_pick_valid(orb_style, VALID_ORB_STYLES, VALID_ORB_STYLES[(h // 11) % len(VALID_ORB_STYLES)]),
        voice_id=VALID_VOICES[h % 4],
        voiceover_script=(
            f"Tired of logins and paywalls just to run a simple tool? Meet {pretty} on PursTech. "
            f"It runs 100% locally in your browser with zero server uploads and zero signups. "
            f"Try it free right now at purstech.com!"
        ),
    )
