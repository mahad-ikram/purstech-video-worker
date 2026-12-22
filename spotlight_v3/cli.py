#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.0 Agency Motion Engine) — CLI Entrypoint
Orchestrates:
  1. Style & Narrative Archetype rotation (avoids repeating recent Supabase runs)
  2. Agency Creative Director 5-act storyboard + human copywriting + 4-platform copy kit
  3. Expressive Act-Synced Gemini 2.5 Flash TTS (with Edge Neural fallback)
  4. Warm Tech-Pop Audio Bed + UI/Click SFX + FFmpeg Sidechain Ducking
  5. Deterministic Chromium HTML/SVG/CSS/JS Frame-by-Frame Render (9x16, 1x1, 16x9) + 1280x720 Thumbnail
  6. Google Drive archive, optional YouTube upload (fault-isolated), and Supabase cinema_storyboards logging
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from .audio_mixer import mix_voice_and_music
from .publisher import (
    archive_bundle_to_drive,
    fetch_recent_spotlight_history,
    record_storyboard_supabase,
    upload_youtube_longform,
)
from .renderer import render_thumbnail, render_video_ratio
from .script_engine import generate_spotlight_package
from .style_registry import pick_archetype, pick_style
from .tts_engine import synthesize_act_synced_voiceover


def main() -> int:
    ap = argparse.ArgumentParser(description="PursTech Spotlight v3 (v4.0 Agency Motion Engine)")
    ap.add_argument("--slug", required=True, help="Target PursTech tool slug (e.g. background-remover)")
    ap.add_argument("--name", default="", help="Optional human display name for the tool")
    ap.add_argument("--desc", default="", help="Optional short tool description")
    ap.add_argument("--category", default="utility", help="Tool category")
    ap.add_argument("--format", dest="video_format", default="short", choices=["short", "long"])
    ap.add_argument("--ratios", default="9x16,1x1,16x9", help="Comma-separated ratios")
    ap.add_argument("--style", default="auto", help="Style override or 'auto'")
    ap.add_argument("--archetype", default="auto", help="Narrative archetype override or 'auto'")
    ap.add_argument("--voice", default="Puck", help="Gemini 2.5 Flash TTS voice name")
    ap.add_argument("--out-dir", default="out_spotlight_v3", help="Output directory")
    ap.add_argument("--upload-yt", "--upload-youtube", dest="upload_youtube", action="store_true", help="Upload to YouTube")
    ap.add_argument("--dry-run", action="store_true", help="Render artifacts locally only (skip Drive/YT/Supabase)")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    slug = re.sub(r"[^a-z0-9-]", "", args.slug.strip().lower()).strip("-")
    if not slug:
        raise ValueError("Invalid tool slug (must contain alphanumeric characters).")
    tool_name = args.name.strip() or slug.replace("-", " ").title()

    recent_styles: list[str] = []
    if not args.dry_run:
        try:
            recent_styles, _ = fetch_recent_spotlight_history(limit=5)
        except Exception:
            recent_styles = []

    style = pick_style(tool_slug=slug, style_override=args.style, recent_styles=recent_styles)
    archetype = pick_archetype(tool_slug=slug, archetype_override=args.archetype)

    print(
        f"[SPOTLIGHT v4.0] slug={slug} format={args.video_format} "
        f"style={style['id']} archetype={archetype['id']} voice={args.voice}"
    )

    storyboard = generate_spotlight_package(
        tool_slug=slug,
        tool_name=tool_name,
        tool_desc=args.desc,
        category=args.category,
        archetype=archetype,
        style=style,
        video_format=args.video_format,
    )

    # Ensure LinkedIn copy kit carries both 'body' and 'caption' keys for publisher compatibility
    li_kit = (storyboard.get("copy_kit") or {}).get("linkedin")
    if isinstance(li_kit, dict):
        if li_kit.get("caption") and not li_kit.get("body"):
            li_kit["body"] = li_kit["caption"]
        elif li_kit.get("body") and not li_kit.get("caption"):
            li_kit["caption"] = li_kit["body"]

    # Save full package JSON for debugging & auditability
    pkg_json = os.path.join(args.out_dir, f"PursTech_{slug}_package.json")
    with open(pkg_json, "w", encoding="utf-8") as f:
        json.dump(storyboard, f, indent=2, ensure_ascii=False)

    # 1. Expressive Act-Synced Voiceover
    if args.video_format == "long" and storyboard.get("chapters"):
        acts = [
            {
                "id": f"chapter_{idx}",
                "visual_mode": "chapter_slide",
                "chapter_index": idx,
                **ch,
            }
            for idx, ch in enumerate(storyboard["chapters"])
        ]
        storyboard["render_chapters"] = acts
    else:
        acts = storyboard.get("acts") or []
    voice_wav = os.path.join(args.out_dir, f"PursTech_{slug}_voice.wav")
    tts_engine_used, act_timings, total_dur = synthesize_act_synced_voiceover(
        acts=acts,
        out_wav=voice_wav,
        voice_name=args.voice,
    )

    # 2. Studio Music Bed + UI/Click SFX + Sidechain Ducking
    mixed_m4a = os.path.join(args.out_dir, f"PursTech_{slug}_audio.m4a")
    mix_voice_and_music(
        voice_wav=voice_wav,
        out_m4a=mixed_m4a,
        duration_s=total_dur,
        music_key=style.get("music_key", "fmaj7_upbeat"),
        act_timings=act_timings,
    )

    # 3. Render requested aspect ratios via Chromium -> FFmpeg
    valid_ratios = {"9x16", "1x1", "16x9"}
    ratios = [r.strip() for r in args.ratios.split(",") if r.strip() in valid_ratios]
    if args.video_format == "long":
        ratios = ["16x9"]
    elif not ratios:
        ratios = ["9x16", "1x1", "16x9"]

    rendered_files: dict[str, str] = {}
    for ratio in ratios:
        out_mp4 = os.path.join(args.out_dir, f"PursTech_{slug}_{ratio}.mp4")
        render_video_ratio(
            storyboard=storyboard,
            style=style,
            act_timings=act_timings,
            audio_m4a=mixed_m4a,
            out_mp4=out_mp4,
            ratio=ratio,
            is_long=(args.video_format == "long"),
        )
        rendered_files[ratio] = out_mp4

    # 4. Crisp 1280x720 YouTube Thumbnail
    thumb_png = os.path.join(args.out_dir, f"PursTech_{slug}_thumb.png")
    render_thumbnail(storyboard, style, thumb_png)

    if args.dry_run:
        print(f"[DRY RUN COMPLETE] Rendered {list(rendered_files.keys())} + thumbnail -> {args.out_dir}")
        return 0

    # 5. Archive to Google Drive
    drive_url = ""
    try:
        date_tag = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        folder_name = f"{date_tag}_SpotlightV3_{args.video_format}_{slug}"
        bundle_paths = [Path(p) for p in list(rendered_files.values()) + [thumb_png, pkg_json]]
        drive_res = archive_bundle_to_drive(folder_name=folder_name, files=bundle_paths)
        drive_url = str(drive_res.get("folder_url") or "")
    except Exception as exc:
        print(f"[DRIVE WARN] Drive upload failed: {exc}")

    # 6. Optional YouTube upload (fault-isolated so Drive + Supabase still succeed)
    youtube_url = ""
    if args.upload_youtube:
        yt_mp4 = rendered_files.get("16x9") if args.video_format == "long" else (rendered_files.get("9x16") or next(iter(rendered_files.values())))
        try:
            yt_res = upload_youtube_longform(
                video_path=Path(yt_mp4),
                thumbnail_path=Path(thumb_png) if args.video_format == "long" else None,
                script_pkg=storyboard,
                total_duration=total_dur,
                act_timings=act_timings,
            )
            youtube_url = str(yt_res.get("url") or yt_res.get("youtube_url") or "")
        except Exception as exc:
            print(f"[YOUTUBE WARN] YouTube upload skipped/failed (Drive & Supabase preserved): {exc}")

    # 7. Log to Supabase cinema_storyboards
    record_storyboard_supabase(
        tool_slug=slug,
        tool_name=storyboard.get("tool_name", tool_name),
        video_format=args.video_format,
        style_theme=style["id"],
        voice_id=args.voice,
        ratios_str=",".join(ratios),
        drive_url=drive_url,
        youtube_url=youtube_url,
        copy_payload=storyboard,
    )
    print(f"[DONE] tts={tts_engine_used} drive={drive_url or 'none'} youtube={youtube_url or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
