"""
PursTech video render engine.

Renders a "recipe" (a hand-authored animated HTML scene) into three
platform cuts with an embedded synthesized audio bed.

Technique (locked standard — do not change):
  * Frame-by-frame ONLY. All CSS animations are paused, then each frame's
    currentTime is scrubbed via a SYNCHRONOUS STEP function and screenshotted.
    Never use Playwright's record_video (it drops/duplicates frames).
  * ffmpeg stitches the PNG sequence at crf 18, then muxes the WAV bed to AAC.

Cuts:
  9x16  1080x1920 @30fps   YouTube Shorts / Reels / TikTok / FB
  2x3   1000x1500 @24fps   Pinterest
  1x1   1080x1080 @24fps   LinkedIn  (rendered at scale=0.82)
"""

import os
import re
import shutil
import subprocess
import wave

import numpy as np

# Some sandboxes ship Chromium at a fixed path. On CI (and most machines)
# Playwright manages its own cache — never force a path that isn't there,
# or launch fails with "Executable doesn't exist".
_SANDBOX_BROWSERS = "/opt/pw-browsers"
if os.path.isdir(_SANDBOX_BROWSERS):
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", _SANDBOX_BROWSERS)

from playwright.sync_api import sync_playwright  # noqa: E402

SR = 44100

# 9x16 is the master; the others are separate renders, not crops.
RATIOS = {
    "9x16": dict(w=1080, h=1920, fps=30, scale=None, prefix="PursTech_Short"),
    "2x3":  dict(w=1000, h=1500, fps=24, scale=None, prefix="PursTech_Pin"),
    "1x1":  dict(w=1080, h=1080, fps=24, scale=0.82, prefix="PursTech_LI"),
}

EXTRA_RATIOS = {
    "16x9": dict(w=1920, h=1080, fps=30, scale=0.68, prefix="PursTech_Wide"),
}

CHROMIUM_ARGS = [
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--disable-backgrounding-occluded-windows",
]


# --------------------------------------------------------------------------
# CSS helper — recipes write sizes as P(120) and dims as @W@ / @H@
# --------------------------------------------------------------------------
def scale_css(css: str, w: int, h: int, scale=None) -> str:
    """
    Resolve P(n) scaled-pixel tokens and @W@/@H@ canvas dims.

    Square (1:1) note: scenes are authored for a 9:16 canvas and are
    vertically centred. On a 1080x1080 canvas the content rides up into
    the top wordmark, so square gets a reserved header band and a tighter
    wordmark. Applied here so every recipe inherits the fix.
    """
    s = scale if scale else h / 1920.0
    css = re.sub(
        r"P\((-?\d+(?:\.\d+)?)\)",
        lambda m: f"{round(float(m.group(1)) * s)}px",
        css,
    )
    css = css.replace("@W@", str(w)).replace("@H@", str(h))

    if w == h:  # 1:1 LinkedIn cut
        css += (
            f"\n/* --- square-format overrides --- */\n"
            f".brandtop{{top:{round(30*s)}px;font-size:{round(40*s)}px;}}\n"
            f".scene{{padding-top:{round(120*s)}px;padding-bottom:{round(40*s)}px;}}\n"
            f".cap{{margin-top:{round(22*s)}px;font-size:{round(34*s)}px;}}\n"
            f".eyebrow{{margin-bottom:{round(22*s)}px;}}\n"
        )
    return css


# --------------------------------------------------------------------------
# Audio primitives
# --------------------------------------------------------------------------
def _env(n, a=0.02, d=0.05):
    e = np.ones(n)
    na, nd = int(SR * a), int(SR * d)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)
    if nd > 0:
        e[-nd:] = np.linspace(1, 0, nd)
    return e


def tone(freq, dur, vol):
    t = np.linspace(0, dur, int(SR * dur), False)
    return np.sin(2 * np.pi * freq * t) * _env(len(t)) * vol


def pluck(freq, dur, vol):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, False)
    dec = np.exp(-t * 7.0)
    return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * 2 * freq * t)) * dec * vol


def whoosh(dur=0.5, vol=0.15):
    n = int(SR * dur)
    w = np.random.randn(n)
    e = (np.linspace(0, 1, n) ** 2) * np.linspace(1, 0.15, n)
    return w * e * vol


def riser(dur, vol):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, False)
    nz = np.random.randn(n) * (np.linspace(0, 1, n) ** 2)
    sw = np.sin(2 * np.pi * (200 + 400 * (t / dur)) * t) * (np.linspace(0, 1, n) ** 2)
    return (0.6 * nz + 0.7 * sw) * vol


def scanhum(dur, vol):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, False)
    base = 0.5 * np.sin(2 * np.pi * 180 * t) + 0.4 * np.sin(2 * np.pi * 240 * t) + 0.3 * np.random.randn(n)
    trem = 0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)
    amp = np.minimum(np.linspace(0, 1, n) * 3, 1) * np.minimum(np.linspace(1, 0, n) * 3, 1)
    return base * trem * amp * vol


def keys(dur, vol=0.05, rate=13.0):
    """Soft keystroke texture for typewriter scenes."""
    n = int(SR * dur)
    out = np.zeros(n)
    step = SR / rate
    i = 0.0
    while i < n:
        k = int(i)
        ln = int(SR * 0.035)
        if k + ln < n:
            click = np.random.randn(ln) * np.exp(-np.linspace(0, 1, ln) * 22)
            out[k:k + ln] += click
        i += step * (0.75 + 0.5 * np.random.rand())
    return out * vol


def _place(track, sig, at):
    i = int(SR * at)
    if i >= len(track):
        return
    j = min(len(track), i + len(sig))
    track[i:j] += sig[: j - i]


def build_audio(dur, out_path, cues=None, standard_cues=True):
    """
    Build the standard PursTech bed:
      ambient pad + shimmer, transition whoosh @3.0s, riser @11.0s, CTA bell @12.0s
    plus any recipe-specific mid cues.

    cues is a list of tuples:
      ("pluck",   at, freq, vol)
      ("keys",    start, end)
      ("scanhum", start, dur)
      ("whoosh",  at)
    """
    cues = cues or []
    N = int(SR * dur)
    L = np.zeros(N)
    R = np.zeros(N)
    tl = np.linspace(0, dur, N, False)

    # ambient pad
    for f0, v in [(110, 0.05), (110.4, 0.05), (164.8, 0.035), (220, 0.03)]:
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * tl)
        L += tone(f0, dur, v)[:N] * lfo
        R += tone(f0 * 1.003, dur, v)[:N] * lfo
    # shimmer
    for f0, v in [(440, 0.012), (660, 0.010)]:
        lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * tl + 1.0)
        L += tone(f0, dur, v)[:N] * lfo
        R += tone(f0 * 1.004, dur, v)[:N] * lfo

    # standard 14.6s structure (recipes with custom timelines can set STANDARD_AUDIO = False)
    if standard_cues:
        _place(L, whoosh(), 3.0)
        _place(R, whoosh(), 3.0)
        rs = riser(0.85, 0.10)
        _place(L, rs, 11.0)
        _place(R, rs, 11.0)
        _place(L, pluck(1046.5, 0.6, 0.12), 12.0)
        _place(R, pluck(1318.5, 0.7, 0.11), 12.18)

    # recipe cues
    for c in cues:
        kind = c[0]
        if kind == "pluck":
            _, at, fr, vol = c
            _place(L, pluck(fr, 0.45, vol), at)
            _place(R, pluck(fr * 1.002, 0.45, vol * 0.92), at + 0.004)
        elif kind == "keys":
            _, st, en = c
            k = keys(en - st)
            _place(L, k, st)
            _place(R, k * 0.9, st + 0.006)
        elif kind == "scanhum":
            _, st, d = c
            sh = scanhum(d, 0.05)
            _place(L, sh, st)
            _place(R, sh, st)
        elif kind == "whoosh":
            _place(L, whoosh(), c[1])
            _place(R, whoosh(), c[1])
        elif kind == "riser":
            _, st, d, vol = c
            rs_c = riser(d, vol)
            _place(L, rs_c, st)
            _place(R, rs_c, st)

    peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-6)
    g = 0.72 / peak
    st = np.clip(np.stack([L * g, R * g], axis=1), -1, 1)
    pcm = (st * 32767).astype("<i2")
    with wave.open(out_path, "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_path


# --------------------------------------------------------------------------
# Video render
# --------------------------------------------------------------------------
def render_cut(recipe, w, h, fps, out_mp4, work, scale=None, dur=None):
    """Render one ratio: frames -> silent mp4."""
    dur = dur or getattr(recipe, "DUR", 14.6)
    work = os.path.abspath(work)
    os.makedirs(work, exist_ok=True)
    html_path = os.path.join(work, "scene.html")
    with open(html_path, "w") as f:
        f.write(recipe.build(w, h, scale))

    frames = os.path.join(work, "frames")
    shutil.rmtree(frames, ignore_errors=True)
    os.makedirs(frames)

    n = int(dur * fps)
    with sync_playwright() as p:
        b = p.chromium.launch(args=CHROMIUM_ARGS)
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.goto("file://" + html_path)
        pg.wait_for_timeout(600)
        pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
        for k in range(n):
            pg.evaluate(recipe.STEP, k * 1000.0 / fps)
            pg.screenshot(path=f"{frames}/f{k:04d}.png")
        b.close()

    subprocess.run(
        ["ffmpeg", "-y", "-framerate", str(fps), "-i", f"{frames}/f%04d.png",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
         "-movflags", "+faststart", out_mp4],
        capture_output=True, check=True,
    )
    shutil.rmtree(frames, ignore_errors=True)
    return out_mp4


def mux(video_mp4, wav, out_mp4):
    """Mux the audio bed onto a silent cut."""
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_mp4, "-i", wav,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-shortest", "-movflags", "+faststart", out_mp4],
        capture_output=True, check=True,
    )
    return out_mp4


def render_all(recipe, outdir, work="_work", only=None, dur=None):
    """
    Render every ratio for a recipe, with audio.
    Returns {"9x16": path, "2x3": path, "1x1": path}
    """
    outdir = os.path.abspath(outdir)
    work = os.path.abspath(work)
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    dur = dur or getattr(recipe, "DUR", 14.6)

    wav = os.path.join(work, f"bed_{recipe.SLUG}.wav")
    build_audio(dur, wav, getattr(recipe, "AUDIO", []), standard_cues=getattr(recipe, "STANDARD_AUDIO", True))

    results = {}
    ratio_pool = {**RATIOS, **EXTRA_RATIOS} if only else RATIOS
    for key, cfg in ratio_pool.items():
        if only and key not in only:
            continue
        silent = os.path.join(work, f"{recipe.TAG}_{key}_silent.mp4")
        final = os.path.join(outdir, f"{cfg['prefix']}_{recipe.TAG}_{key}_aud.mp4")
        print(f"  [{key}] rendering {cfg['w']}x{cfg['h']} @{cfg['fps']}fps ...", flush=True)
        render_cut(recipe, cfg["w"], cfg["h"], cfg["fps"], silent, work,
                   scale=cfg["scale"], dur=dur)
        mux(silent, wav, final)
        os.remove(silent)
        size = os.path.getsize(final)
        print(f"  [{key}] done -> {final} ({size/1e6:.2f} MB)", flush=True)
        results[key] = final
    return results
