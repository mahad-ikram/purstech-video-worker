#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Standalone CLI
Zero interference with existing ugc_factory.py or render.py!

Usage:
  python3 -m cinema_v2.cli --slug image-to-excel --ratios 9x16,1x1
  python3 -m cinema_v2.cli --storyboard-id <uuid> --ratios 9x16,1x1 --drive
  python3 -m cinema_v2.cli --process-due --drive
  python3 -m cinema_v2.cli --slug exif-viewer --gemini --ratios 9x16 --drive
  python3 -m cinema_v2.cli --list
"""

from __future__ import annotations

import argparse
from dataclasses import replace
import datetime as dt
import os
import sys
import time
from pathlib import Path

from cinema_v2.director import (
    CinemaBlueprint,
    PRESETS,
    VALID_ARCS,
    VALID_AUDIO_MOODS,
    VALID_LIGHTING,
    VALID_ORB_STYLES,
    VALID_TEXTURES,
    VALID_VOICES,
    from_storyboard_dict,
    get_blueprint,
)
from cinema_v2.gemini_director import (
    claim_due_smart_window_storyboards,
    generate_gemini_storyboard_cli,
    load_blueprint_for_storyboard,
    reset_creative_dept_ok,
    update_storyboard_status,
)
from cinema_v2.renderer import RATIOS, render_cinema_cut


def _append_step_summary(lines: list[str]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _apply_cli_overrides(bp: CinemaBlueprint, args: argparse.Namespace) -> CinemaBlueprint:
    updates: dict[str, object] = {}
    if args.name.strip():
        clean_name = args.name.strip()[:40]
        updates["tool_name"] = clean_name
        updates["form_title"] = clean_name[:28]
        updates["spotlight_title"] = clean_name[:28]
    if args.outro.strip():
        updates["outro_positioning"] = args.outro.strip()[:60]
    if args.claim.strip():
        parts = args.claim.strip().split()
        if len(parts) >= 2:
            updates["contour_claims"] = [(parts[0], " ".join(parts[1:])), *bp.contour_claims[1:]]
        else:
            updates["contour_claims"] = [(parts[0], "Local"), *bp.contour_claims[1:]]
    if args.arc.strip() in VALID_ARCS:
        updates["arc_id"] = args.arc.strip()
    if args.lighting.strip() in VALID_LIGHTING:
        updates["lighting_id"] = args.lighting.strip()
    if args.texture.strip() in VALID_TEXTURES:
        updates["texture_id"] = args.texture.strip()
    if args.audio_mood.strip() in VALID_AUDIO_MOODS:
        updates["audio_mood"] = args.audio_mood.strip()
    if args.orb_style.strip() in VALID_ORB_STYLES:
        updates["orb_style"] = args.orb_style.strip()
    v_lookup = {v.lower(): v for v in VALID_VOICES}
    if args.voice.strip().lower() in v_lookup:
        updates["voice_id"] = v_lookup[args.voice.strip().lower()]
    return replace(bp, **updates) if updates else bp


def _archive_to_drive(bp: CinemaBlueprint, rendered_mp4s: list[str]) -> str | None:
    if not rendered_mp4s:
        return None
    try:
        repo_root = str(Path(__file__).resolve().parent.parent)
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)
        import archive_launch_drive as ald

        token = ald.get_drive_token()
        if not token:
            print("[WARN] Drive token not set; skipping 5 TB Drive archive.")
            return None

        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M")
        root_folder = os.environ.get("GDRIVE_OUTPUT_FOLDER_ID", "").strip()
        target_folder = root_folder
        folder_link = None
        if len(rendered_mp4s) > 1:
            sub_id = ald.create_drive_subfolder(f"CinemaV2_{bp.slug}_{stamp}", root_folder, token)
            if sub_id:
                target_folder = sub_id
                folder_link = f"https://drive.google.com/drive/folders/{sub_id}"
        first_url = None
        for mp4 in rendered_mp4s:
            u = ald.upload_to_drive(mp4, f"CinemaV2_{stamp}_{os.path.basename(mp4)}", target_folder, token)
            if u:
                print(f"  [DRIVE] {os.path.basename(mp4)} -> {u}", flush=True)
                if not first_url:
                    first_url = u
        drive_dest = folder_link or first_url
        if drive_dest:
            print(f"[DRIVE ARCHIVE COMPLETE] {drive_dest}")
        return drive_dest
    except Exception as e:
        print(f"[WARN] Drive archive skipped: {e}")
        return None


def _execute_render_job(
    bp: CinemaBlueprint,
    req_ratios: list[str],
    out_dir: str,
    work_dir: str,
    dur_override: float | None,
    upload_drive: bool,
    storyboard_id: str = "",
) -> None:
    t0 = time.time()
    print(
        f"== Cinema Engine v2: {bp.tool_name} ({bp.slug}) | ratios={','.join(req_ratios)} | "
        f"arc={bp.arc_id} lighting={bp.lighting_id} audio={bp.audio_mood} orb={bp.orb_style} ==",
        flush=True,
    )
    rendered_mp4s: list[str] = []
    summary_lines = [
        f"### Cinema Engine v2 — `{bp.slug}` ({bp.tool_name})",
        f"- **DNA**: `arc={bp.arc_id}` · `lighting={bp.lighting_id}` · `audio={bp.audio_mood}` · `orb={bp.orb_style}`",
    ]
    try:
        for r in req_ratios:
            mp4, sheet = render_cinema_cut(bp, r, out_dir, work_dir, dur_override=dur_override)
            rendered_mp4s.append(mp4)
            size_mb = os.path.getsize(mp4) / (1024 * 1024)
            print(f"  [OK] {r}: {mp4} ({size_mb:.2f} MB)" + (f" | sheet={sheet}" if sheet else ""), flush=True)
            summary_lines.append(f"- **{r}**: `{os.path.basename(mp4)}` ({size_mb:.2f} MB)")
    except Exception:
        if storyboard_id:
            update_storyboard_status(storyboard_id, "failed")
        reset_creative_dept_ok()
        raise

    elapsed = time.time() - t0
    print(f"== Completed {len(rendered_mp4s)} cut(s) in {elapsed:.1f}s ==", flush=True)

    drive_dest = _archive_to_drive(bp, rendered_mp4s) if upload_drive else None
    if drive_dest:
        summary_lines.append(f"- **5 TB Google Drive Archive**: {drive_dest}")

    if storyboard_id:
        update_storyboard_status(storyboard_id, "rendered", drive_url=drive_dest)
    reset_creative_dept_ok()
    _append_step_summary(summary_lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="PursTech Cinema Engine v2 (Brand Obsidian + Gemini Director)")
    ap.add_argument("--slug", default="purstech-suite", help="Tool slug or preset")
    ap.add_argument("--storyboard-id", default="", help="Supabase cinema_storyboards UUID to render")
    ap.add_argument("--process-due", action="store_true", help="Claim & render expired Smart Window storyboards")
    ap.add_argument("--gemini", action="store_true", help="Generate fresh storyboard via Gemini 2.5 Flash")
    ap.add_argument("--ratios", default="9x16", help="Comma-separated ratios: 9x16,1x1,16x9")
    ap.add_argument("--out", default="out_cinema_v2", help="Output directory")
    ap.add_argument("--work", default="_work_cinema_v2", help="Scratch work directory")
    ap.add_argument("--name", default="", help="Optional custom tool name override")
    ap.add_argument("--claim", default="", help="Optional custom 2-word hero claim override")
    ap.add_argument("--outro", default="", help="Optional custom outro positioning line")
    ap.add_argument("--arc", default="", help="Narrative arc override")
    ap.add_argument("--lighting", default="", help="Lighting preset override")
    ap.add_argument("--texture", default="", help="Backdrop texture override")
    ap.add_argument("--audio-mood", default="", help="Audio musical key override")
    ap.add_argument("--orb-style", default="", help="Orb style override")
    ap.add_argument("--voice", default="", help="Neural voiceover ID override (or none)")
    ap.add_argument("--dur", type=float, default=None, help="Optional duration override (>= 1.0s)")
    ap.add_argument("--drive", action="store_true", help="Archive rendered MP4s to 5 TB Google Drive (0 MB Supabase)")
    ap.add_argument("--list", action="store_true", help="List built-in curated presets")
    args = ap.parse_args()

    if args.list:
        print("Curated Cinema v2 presets (any of 74+ PursTech tool slugs also works dynamically):")
        for k, bp in sorted(PRESETS.items()):
            print(f"  - {k:24s} -> {bp.tool_name} ({bp.arc_id} / {bp.lighting_id} / {bp.audio_mood})")
        return 0

    if args.dur is not None and args.dur < 1.0:
        raise SystemExit(f"Invalid --dur '{args.dur}': must be >= 1.0 seconds.")

    # Busy-proof Smart Review Window cron mode
    if args.process_due:
        claimed = claim_due_smart_window_storyboards(limit=2)
        if not claimed:
            print("[AUTOPILOT] No expired Smart Window storyboards due right now. Exiting cleanly.")
            return 0
        failures = 0
        for row in claimed:
            sid = str(row["id"])
            try:
                bp = from_storyboard_dict(row)
                derived: list[str] = []
                if row.get("youtube_template") == "cinema_v2":
                    derived.append("9x16")
                if row.get("linkedin_template") == "cinema_v2":
                    derived.append("1x1")
                if derived:
                    req = derived
                else:
                    raw_ratios = str(row.get("ratios") or "9x16,1x1")
                    req = [r.strip() for r in raw_ratios.split(",") if r.strip() in RATIOS] or ["9x16"]
                _execute_render_job(bp, req, args.out, args.work, args.dur, args.drive, storyboard_id=sid)
            except Exception as exc:
                failures += 1
                update_storyboard_status(sid, "failed")
                print(f"[AUTOPILOT ERROR] Storyboard {sid} failed: {exc}", flush=True)
        return 1 if failures else 0

    sid = args.storyboard_id.strip()
    if sid:
        bp, _ = load_blueprint_for_storyboard(sid)
        bp = _apply_cli_overrides(bp, args)
    elif args.gemini:
        bp = generate_gemini_storyboard_cli(args.slug)
        bp = _apply_cli_overrides(bp, args)
    else:
        bp = get_blueprint(
            args.slug,
            custom_name=args.name,
            custom_claim=args.claim,
            custom_outro=args.outro,
            arc_id=args.arc,
            lighting_id=args.lighting,
            texture_id=args.texture,
            audio_mood=args.audio_mood,
            orb_style=args.orb_style,
        )

    req_ratios = [r.strip() for r in args.ratios.split(",") if r.strip()]
    if not req_ratios:
        raise SystemExit("No ratios specified. Supported: " + ", ".join(RATIOS))
    for r in req_ratios:
        if r not in RATIOS:
            raise SystemExit(f"Invalid ratio '{r}'. Supported: {', '.join(RATIOS)}")

    _execute_render_job(bp, req_ratios, args.out, args.work, args.dur, args.drive, storyboard_id=sid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
