"""
Pushes rendered cuts to Supabase Storage and records the run.

Env required:
  SUPABASE_URL                e.g. https://abcdefgh.supabase.co
  SUPABASE_SERVICE_ROLE_KEY   service_role key (Actions secret — never client-side)
Optional:
  SUPABASE_BUCKET             default "videos" (create it, set to Public)
"""

import datetime as dt
import json
import os

import requests

URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
BUCKET = os.environ.get("SUPABASE_BUCKET", "videos")

SITE = "https://www.purstech.com/tools"


def _is_new_format(key):
    """New Supabase keys (sb_secret_… / sb_publishable_…) are opaque, not JWTs."""
    return key.startswith("sb_secret_") or key.startswith("sb_publishable_")


def _h(extra=None):
    # Legacy JWT keys need Authorization: Bearer. New opaque keys must NOT be
    # sent as a bearer token — Supabase tries to parse them as a JWT and 401s.
    h = {"apikey": KEY}
    if not _is_new_format(KEY):
        h["Authorization"] = f"Bearer {KEY}"
    if extra:
        h.update(extra)
    return h


def upload_file(local_path, dest_path):
    """PUT a file into Storage (upsert) and return its public URL."""
    with open(local_path, "rb") as f:
        data = f.read()
    r = requests.post(
        f"{URL}/storage/v1/object/{BUCKET}/{dest_path}",
        headers=_h({"Content-Type": "video/mp4", "x-upsert": "true"}),
        data=data,
        timeout=300,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"upload failed {r.status_code}: {r.text[:300]}")
    return f"{URL}/storage/v1/object/public/{BUCKET}/{dest_path}"


def copy_pack(recipe):
    """
    Templated 5-platform copy. Kept deliberately plain and honest —
    no hype, always '50+ free tools', never superlatives.
    """
    name = recipe.NAME
    slug = recipe.SLUG
    url = getattr(recipe, "URL", f"{SITE}/{slug}")
    tagline = getattr(recipe, "TAGLINE", f"{name} — free, in your browser, no sign-up.")
    return {
        "youtube": {
            "title": f"{name} — Free Online Tool (No Sign-Up) #Shorts",
            "description": f"{tagline}\n\nTry it free: {url}\n\n74+ free browser tools at purstech.com — no login, nothing uploaded to a server.\n\n#Shorts #freetools #productivity",
            "tags": [name.lower(), slug, "free tools", "online tools", "no sign up", "purstech"],
        },
        "instagram": {
            "caption": f"{tagline}\n\nSave this for when you need it 🔖\n\nLink in bio → {slug}\n\n#freetools #productivity #webtools #developertools #purstech",
        },
        "facebook": {
            "caption": f"{tagline}\n\nFree, no login, runs in your browser: {url}",
        },
        "tiktok": {
            "caption": f"{tagline} Free tool 👉 purstech.com/tools/{slug} #freetools #productivity #tech",
            "note": "Layer a trending in-app sound over the clip before posting.",
        },
        "linkedin": {
            "post": f"{tagline}\n\nOne of 74+ free browser-based tools we built at PursTech. No account, no upload — it runs locally in your browser.\n\n(Link in the first comment.)",
            "first_comment": url,
            "alt_text": f"Short animated demo of the PursTech {name} tool.",
            "note": "Post on a weekday. Keep the link in the first comment, not the post body.",
        },
        "pinterest": {
            "title": f"{name} — Free Online Tool",
            "description": f"{tagline} Free, no sign-up, works in your browser. One of 74+ free tools at PursTech.",
            "destination_url": url,
            "alt_text": f"Animated demo of the free {name} tool from PursTech.",
        },
    }


def publish(recipe, videos):
    """Upload cuts, insert a completed `runs` row, mark the tool done."""
    if not URL or not KEY:
        raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY not set")

    stamp = dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    row = {"tool_slug": recipe.SLUG, "status": "complete", "copy_pack": copy_pack(recipe)}

    for ratio, local in videos.items():
        dest = f"{recipe.SLUG}/{stamp}/{os.path.basename(local)}"
        print(f"  uploading {ratio} -> {dest}", flush=True)
        pub_url = upload_file(local, dest)
        if ratio in ("9x16", "2x3", "1x1"):
            row[f"video_{ratio}_url"] = pub_url
        else:
            row["copy_pack"][f"video_{ratio}_url"] = pub_url

    r = requests.post(
        f"{URL}/rest/v1/runs",
        headers=_h({"Content-Type": "application/json", "Prefer": "return=representation"}),
        data=json.dumps(row),
        timeout=60,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"runs insert failed {r.status_code}: {r.text[:300]}")
    run = r.json()[0] if isinstance(r.json(), list) else r.json()

    # flip the tool to done
    now = dt.datetime.utcnow().isoformat() + "Z"
    status = "done" if len(videos) >= 3 else "partial"
    requests.patch(
        f"{URL}/rest/v1/tools?slug=eq.{recipe.SLUG}",
        headers=_h({"Content-Type": "application/json"}),
        data=json.dumps({"video_status": status, "last_generated_at": now}),
        timeout=60,
    )
    return run
