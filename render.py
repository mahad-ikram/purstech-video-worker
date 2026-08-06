#!/usr/bin/env python3
"""
PursTech video render worker.

Usage:
  python render.py --slug diff-checker
  python render.py --slug diff-checker --only 9x16 --skip-upload
  python render.py --list

Renders the three platform cuts (9x16 / 2x3 / 1x1) with embedded audio,
then (unless --skip-upload) pushes them to Supabase Storage and records a
row in the `runs` table so the dashboard can show them.
"""

import argparse
import os
import sys
import time

import engine
import registry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", help="tool slug, e.g. diff-checker")
    ap.add_argument("--out", default="out", help="output directory")
    ap.add_argument("--only", default="", help="comma list of ratios: 9x16,2x3,1x1")
    ap.add_argument("--dur", type=float, default=None, help="override duration (for quick tests)")
    ap.add_argument("--skip-upload", action="store_true", help="render only, no Supabase")
    ap.add_argument("--list", action="store_true", help="list available recipes")
    a = ap.parse_args()

    if a.list:
        print("Available recipes:")
        for s in registry.available():
            print("  -", s)
        return

    if not a.slug:
        ap.error("--slug is required (or use --list)")

    recipe = registry.get(a.slug)
    only = [x.strip() for x in a.only.split(",") if x.strip()] or None

    t0 = time.time()
    print(f"== Rendering {recipe.NAME} ({recipe.SLUG}) ==", flush=True)
    videos = engine.render_all(recipe, a.out, work="_work", only=only, dur=a.dur)
    print(f"== Rendered {len(videos)} cut(s) in {time.time()-t0:.0f}s ==", flush=True)

    if a.skip_upload:
        print("Skipping upload (--skip-upload).")
        for k, v in videos.items():
            print(f"  {k}: {v}")
        return

    if not os.environ.get("SUPABASE_URL"):
        print("SUPABASE_URL not set — skipping upload. Files are in", a.out)
        return

    import upload
    run = upload.publish(recipe, videos)
    print("Uploaded. run id:", run.get("id"))
    for k in ("video_9x16_url", "video_2x3_url", "video_1x1_url"):
        if run.get(k):
            print(f"  {k}: {run[k]}")


if __name__ == "__main__":
    sys.exit(main())
