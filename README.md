# PursTech Video Worker

Renders the three PursTech short-form cuts for a tool, with an embedded
audio bed, on **GitHub Actions** (free), and pushes them to Supabase so
the Content Studio dashboard can show them.

```
9x16   1080x1920 @30fps   YouTube Shorts / Reels / TikTok / Facebook
2x3    1000x1500 @24fps   Pinterest
1x1    1080x1080 @24fps   LinkedIn
```

---

## 1. Install (all via the GitHub web UI — no terminal needed)

1. Open your `purstech` repo → **Add file → Upload files**.
2. Drag in the whole `video-worker` folder.
3. The workflow must sit at the repo root, not inside `video-worker`.
   After uploading, move `video-worker/.github/workflows/render-videos.yml`
   to `.github/workflows/render-videos.yml`.
   Easiest way: **Add file → Create new file**, name it
   `.github/workflows/render-videos.yml`, and paste the file's contents.
4. Commit.

Final layout:

```
your-repo/
├─ .github/workflows/render-videos.yml
└─ video-worker/
   ├─ engine.py
   ├─ registry.py
   ├─ render.py
   ├─ upload.py
   ├─ requirements.txt
   └─ recipes/
      ├─ __init__.py
      └─ diff_checker.py
```

## 2. Supabase setup

1. In your Supabase project → **Storage** → **New bucket** → name it
   `videos` → tick **Public bucket** → create.
2. Grab **Project URL** and the **service_role** key from
   Settings → API. The service_role key is a full-access admin key —
   it goes in GitHub Secrets only, never in the dashboard or any
   client-side code.

## 3. GitHub Secrets

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Name | Value |
|---|---|
| `SUPABASE_URL` | `https://xxxx.supabase.co` |
| `SUPABASE_SERVICE_ROLE_KEY` | the `service_role` key |

No GitHub token is needed — Actions supplies its own.

## 4. Run it

Repo → **Actions** → **Render PursTech videos** → **Run workflow** →
enter a slug (e.g. `diff-checker`) → **Run**.

Takes roughly 8–12 minutes for all three cuts. When it finishes:

* the MP4s are in Supabase Storage (and linked from a new `runs` row),
* the tool is flipped to `done` in the `tools` table,
* the MP4s are also attached to the run as downloadable **Artifacts**.

Cost: free. Public repos get unlimited Actions minutes; private repos get
2,000 Linux minutes/month, and a daily render uses roughly 300.

To render just one cut while testing, put `9x16` in the *only* input.

---

## Adding a new tool

Each tool's demo is a **hand-authored scene** — that is the part that makes
these look bespoke rather than templated. The worker auto-renders any tool
that already has a recipe; it cannot invent one.

To add a tool:

1. Copy `recipes/diff_checker.py` to `recipes/<new_tool>.py`.
2. Set `SLUG`, `TAG`, `NAME`, `DUR`, and `AUDIO`.
3. Rewrite `CSS`, `build()`, and `STEP` for the new demo.
4. Register it in `registry.py`.

`python render.py --list` shows what's currently renderable.

### Recipe contract

| Name | What it is |
|---|---|
| `SLUG` | purstech tool slug |
| `TAG` | CamelCase name used in output filenames |
| `NAME` | human-readable name |
| `DUR` | clip length in seconds (14.6 standard) |
| `AUDIO` | mid-scene cues layered on the standard bed |
| `build(W,H,scale)` | returns the full HTML for one canvas size |
| `STEP` | **synchronous** JS `(t)=>{...}` that sets the scene to time `t` in ms |

Audio cue forms: `("pluck", at, freq, vol)`, `("keys", start, end)`,
`("scanhum", start, dur)`, `("whoosh", at)`. The standard bed (pad,
shimmer, whoosh at 3s, riser at 11s, CTA bell at 12s) is always added.

### Two rules that will bite you

* **`STEP` must be synchronous.** No `requestAnimationFrame` — headless
  Chromium throttles it and frames come out identical. End with
  `void document.body.offsetHeight; return true;`.
* **Never use Playwright's `record_video`.** Frame-by-frame screenshots
  only; anything else drops or duplicates frames.

Sizes in CSS are written as `P(120)` and are scaled per canvas; use
`@W@` / `@H@` for canvas dimensions. Square (1:1) automatically gets a
reserved header band so content doesn't collide with the wordmark.

---

## Local use (optional)

```bash
cd video-worker
pip install -r requirements.txt
python -m playwright install chromium
python render.py --slug diff-checker --skip-upload
```

Output lands in `out/`.

## Posting

Videos ship with a synthesized bed. For TikTok and Reels, layer a
trending in-app sound over the clip before posting — it materially
affects reach. The `runs` row carries a per-platform copy pack.
