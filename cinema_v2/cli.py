#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Standalone CLI
Zero interference with existing ugc_factory.py or render.py!

Usage:
  python3 -m cinema_v2.cli --slug image-to-excel --ratios 9x16,1x1
  python3 -m cinema_v2.cli --slug purstech-suite --ratios 9x16,16x9 --drive
  python3 -m cinema_v2.cli --list
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time
from pathlib import Path

from cinema_v2.director import PRESETS, get_blueprint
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


def main() -> int:
    ap = argparse.ArgumentParser(description="PursTech Cinema Engine v2 (ElevenLabs Obsidian Style)")
    ap.add_argument("--slug", default="purstech-suite", help="Tool slug or preset (e.g. image-to-excel, purstech-suite)")
    ap.add_argument("--ratios", default="9x16", help="Comma-separated ratios: 9x16,1x1,16x9")
    ap.add_argument("--out", default="out_cinema_v2", help="Output directory")
    ap.add_argument("--work", default="_work_cinema_v2", help="Scratch work directory")
    ap.add_argument("--name", default="", help="Optional custom tool name override")
    ap.add_argument("--claim", default="", help="Optional custom 2-word hero claim override")
    ap.add_argument("--outro", default="", help="Optional custom outro positioning line")
    ap.add_argument("--dur", type=float, default=None, help="Optional duration override (>= 1.0s) for quick test")
    ap.add_argument("--drive", action="store_true", help="Archive rendered MP4s to 5 TB Google Drive (0 MB Supabase)")
    ap.add_argument("--list", action="store_true", help="List built-in curated presets")
    args = ap.parse_args()

    if args.list:
        print("Curated Cinema v2 presets (any of 74+ PursTech tool slugs also works dynamically):")
        for k, bp in sorted(PRESETS.items()):
            print(f"  - {k:24s} -> {bp.tool_name}")
        return 0

    if args.dur is not None and args.dur < 1.0:
        raise SystemExit(f"Invalid --dur '{args.dur}': must be >= 1.0 seconds.")

    bp = get_blueprint(args.slug, custom_name=args.name, custom_claim=args.claim, custom_outro=args.outro)
    req_ratios = [r.strip() for r in args.ratios.split(",") if r.strip()]
    if not req_ratios:
        raise SystemExit("No ratios specified. Supported: " + ", ".join(RATIOS))
    for r in req_ratios:
        if r not in RATIOS:
            raise SystemExit(f"Invalid ratio '{r}'. Supported: {', '.join(RATIOS)}")

    t0 = time.time()
    print(f"== Cinema Engine v2: {bp.tool_name} ({bp.slug}) | ratios={','.join(req_ratios)} ==", flush=True)
    rendered_mp4s: list[str] = []
    summary_lines = [f"### Cinema Engine v2 — `{bp.slug}` ({bp.tool_name})"]
    for r in req_ratios:
        mp4, sheet = render_cinema_cut(bp, r, args.out, args.work, dur_override=args.dur)
        rendered_mp4s.append(mp4)
        size_mb = os.path.getsize(mp4) / (1024 * 1024)
        print(f"  [OK] {r}: {mp4} ({size_mb:.2f} MB)" + (f" | sheet={sheet}" if sheet else ""), flush=True)
        summary_lines.append(f"- **{r}**: `{os.path.basename(mp4)}` ({size_mb:.2f} MB)")

    elapsed = time.time() - t0
    print(f"== Completed {len(rendered_mp4s)} cut(s) in {elapsed:.1f}s ==", flush=True)

    if args.drive and rendered_mp4s:
        try:
            repo_root = str(Path(__file__).resolve().parent.parent)
            if repo_root not in sys.path:
                sys.path.insert(0, repo_root)
            import archive_launch_drive as ald

            token = ald.get_drive_token()
            if not token:
                print("[WARN] Drive token not set; skipping 5 TB Drive archive.")
            else:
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
                dest = folder_link or first_url
                if dest:
                    print(f"[DRIVE ARCHIVE COMPLETE] {dest}")
                    summary_lines.append(f"- **5 TB Google Drive Archive**: {dest}")
        except Exception as e:
            print(f"[WARN] Drive archive skipped: {e}")

    _append_step_summary(summary_lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
