#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Hardened CLI Entrypoint
Validates slug against path traversal, queries Supabase for cross-run style/voice
anti-repetition, and tunes long-form encoding to stay safely under LinkedIn's 250 MB cap.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .audio_mixer import mix_voiceover_and_music
from .publisher import (
    archive_bundle_to_drive,
    fetch_recent_spotlight_history,
    record_storyboard_supabase,
    upload_youtube_longform,
)
from .renderer import render_spotlight_outputs, render_youtube_thumbnail
from .script_engine import generate_script_and_copy
from .style_registry import pick_style_for_tool
from .tts_engine import pick_next_voice, synthesize_voiceover


def _sanitize_slug(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    if not cleaned or len(cleaned) > 80:
        raise ValueError(f"Invalid tool slug: {raw!r}")
    return cleaned


def main() -> int:
    ap = argparse.ArgumentParser(description="PursTech Spotlight v3 (Short + Long-Form Engine #3)")
    ap.add_argument("--slug", required=True, help="Tool slug on purstech.com")
    ap.add_argument("--name", required=True, help="Display name of the tool")
    ap.add_argument("--url", default="", help="Canonical URL (defaults to https://www.purstech.com/tools/<slug>)")
    ap.add_argument("--category", default="utility", help="Tool category for smart style matching")
    ap.add_argument("--description", default="", help="Short description of what the tool does")
    ap.add_argument("--format", dest="video_format", choices=["short", "long"], default="short")
    ap.add_argument("--style", default="", help="Optional StyleTheme id override")
    ap.add_argument("--voice", default="", help="Optional Gemini TTS voice override (Puck/Aoede/Fenrir/Leda/Zephyr/Kore)")
    ap.add_argument("--ratios", default="9x16,1x1,16x9", help="Comma-separated ratios for short format")
    ap.add_argument("--fps", type=int, default=0, help="Override FPS (defaults to 24 short, 20 long)")
    ap.add_argument("--out-dir", default="out_spotlight_v3")
    ap.add_argument("--music-dir", default="music")
    ap.add_argument("--upload-yt", action="store_true", help="Upload long-form 16x9 directly to YouTube")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--dry-run", action="store_true", help="Render locally without Drive/YouTube/Supabase uploads")
    args = ap.parse_args()

    slug = _sanitize_slug(args.slug)
    tool_url = args.url.strip() or f"https://www.purstech.com/tools/{slug}"
    if not tool_url.startswith("https://"):
        raise ValueError("Tool URL must use https://")

    out_root = Path(args.out_dir).resolve()
    out_dir = (out_root / f"{slug}_{args.video_format}").resolve()
    if out_root not in out_dir.parents:
        raise ValueError("Resolved output path escaped out_dir.")
    out_dir.mkdir(parents=True, exist_ok=True)

    recent_styles, recent_voices = fetch_recent_spotlight_history(limit=5)
    theme = pick_style_for_tool(slug, args.category, recent_styles=recent_styles, override=args.style)
    voice = pick_next_voice(recent_voices=recent_voices, override=args.voice)
    fps = args.fps if args.fps > 0 else (20 if args.video_format == "long" else 24)
    print(f"[SPOTLIGHT V3] tool={slug} format={args.video_format} style={theme.id} voice={voice} fps={fps}")

    script_pkg = generate_script_and_copy(
        tool_name=args.name.strip()[:120],
        tool_slug=slug,
        tool_url=tool_url,
        category=args.category.strip()[:60],
        description=args.description.strip()[:500],
        video_format=args.video_format,
    )

    vo_wav = out_dir / "voiceover.wav"
    tts_res = synthesize_voiceover(script_pkg["full_voiceover"], vo_wav, voice_name=voice)
    total_dur = max(14.0, tts_res["duration_sec"] + 1.2)

    mixed_wav = out_dir / "mixed_audio.wav"
    mix_voiceover_and_music(vo_wav, mixed_wav, total_dur, Path(args.music_dir), seed=slug)

    ratios = ["16x9"] if args.video_format == "long" else [r.strip() for r in args.ratios.split(",") if r.strip()]
    mp4_map = render_spotlight_outputs(
        out_dir=out_dir,
        tool_slug=slug,
        tool_name=args.name.strip()[:120],
        script_pkg=script_pkg,
        mixed_audio_wav=mixed_wav,
        duration=total_dur,
        theme=theme,
        video_format=args.video_format,
        ratios=ratios,
        fps=fps,
    )

    files_to_archive = list(mp4_map.values())
    thumb_path = None
    if args.video_format == "long":
        thumb_path = render_youtube_thumbnail(out_dir / f"PursTech_{slug}_Thumbnail.jpg", args.name.strip()[:120], script_pkg, theme)
        files_to_archive.append(thumb_path)

    copy_path = out_dir / "copy_kit.json"
    copy_payload = {
        "tool_slug": slug,
        "tool_name": args.name.strip()[:120],
        "tool_url": tool_url,
        "video_format": args.video_format,
        "style_theme": theme.id,
        "voice_id": tts_res["voice"],
        "tts_provider": tts_res["provider"],
        "duration_sec": round(total_dur, 2),
        "copy_kit": script_pkg.get("copy_kit", {}),
        "chapters": script_pkg.get("chapters", []),
    }
    copy_path.write_text(json.dumps(copy_payload, indent=2), encoding="utf-8")
    files_to_archive.append(copy_path)

    if args.dry_run:
        print(f"[DRY RUN COMPLETE] Files saved in {out_dir}")
        return 0

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    drive_res = archive_bundle_to_drive(f"SpotlightV3_{slug}_{args.video_format}_{ts}", files_to_archive)
    drive_url = drive_res.get("folder_url", "")

    yt_url = ""
    if args.upload_yt and args.video_format == "long" and "16x9" in mp4_map:
        try:
            yt_res = upload_youtube_longform(mp4_map["16x9"], thumb_path, script_pkg, total_dur, privacy_status=args.privacy)
            yt_url = yt_res.get("url", "")
        except Exception as exc:
            print(f"[YT WARN] YouTube upload skipped after error ({type(exc).__name__}); continuing to log Drive bundle.")

    record_storyboard_supabase(
        tool_slug=slug,
        tool_name=args.name.strip()[:120],
        video_format=args.video_format,
        style_theme=theme.id,
        voice_id=tts_res["voice"],
        ratios_str=",".join(mp4_map.keys()),
        drive_url=drive_url,
        youtube_url=yt_url,
        copy_payload=copy_payload,
    )
    print(f"[SPOTLIGHT V3 DONE] drive={drive_url} yt={yt_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
