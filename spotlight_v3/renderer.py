#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.0 Agency Motion Engine) — Deterministic Chromium -> FFmpeg Renderer
- Primary: Playwright Chromium (used in GitHub Actions where playwright==1.56.0 is installed)
- Automatic Fallback: Direct headless /usr/bin/chromium via Chrome DevTools Protocol (CDP WebSocket)
  so local/sandbox previews render identically with zero extra installs.
- Pipes PNG frames directly to FFmpeg image2pipe (no temp frame bloat on disk).
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from typing import Any
from urllib.request import urlopen

from .html_scene_builder import build_thumbnail_html, build_video_html

RATIO_CONFIGS = {
    "9x16": (1080, 1920, 24),
    "1x1": (1080, 1080, 24),
    "16x9": (1920, 1080, 24),
}


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _find_chromium_bin() -> str:
    for cand in ("chromium", "google-chrome", "chromium-browser", "/usr/bin/chromium", "/usr/bin/google-chrome"):
        path = shutil.which(cand) if not cand.startswith("/") else (cand if os.path.exists(cand) else None)
        if path:
            return path
    raise RuntimeError("No Chromium/Chrome binary found for CDP rendering.")


def _spawn_ffmpeg(width: int, height: int, fps: int, audio_m4a: str, out_mp4: str, is_long: bool) -> subprocess.Popen:
    cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-i", audio_m4a,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
    ]
    if is_long:
        cmd += ["-crf", "24", "-maxrate", "4M", "-bufsize", "8M"]
    else:
        cmd += ["-crf", "19"]
    cmd += ["-c:a", "copy", "-movflags", "+faststart", "-shortest", out_mp4]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _render_via_playwright(
    html_path: str,
    width: int,
    height: int,
    fps: int,
    duration_s: float,
    audio_m4a: str,
    out_mp4: str,
    is_long: bool,
) -> None:
    _sandbox = "/opt/pw-browsers"
    if os.path.isdir(_sandbox):
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", _sandbox)

    from playwright.sync_api import sync_playwright

    total_frames = max(1, int(round(duration_s * fps)))
    ff = _spawn_ffmpeg(width, height, fps, audio_m4a, out_mp4, is_long)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                ],
            )
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(f"file://{os.path.abspath(html_path)}", wait_until="load")
            for f in range(total_frames):
                t = f / float(fps)
                page.evaluate("t => window.setTime(t)", t)
                png_bytes = page.screenshot(type="jpeg", quality=95)
                assert ff.stdin is not None
                ff.stdin.write(png_bytes)
            browser.close()
    finally:
        if ff.stdin:
            ff.stdin.close()
        stderr = ff.stderr.read().decode("utf-8", errors="ignore") if ff.stderr else ""
        try:
            rc = ff.wait(timeout=60)
        except subprocess.TimeoutExpired:
            ff.kill()
            rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}: {stderr[-600:]}")


async def _cdp_capture_loop(
    html_path: str,
    width: int,
    height: int,
    fps: int,
    total_frames: int,
    ff: subprocess.Popen,
) -> None:
    import websockets

    port = _find_free_port()
    chrome_bin = _find_chromium_bin()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof_dir:
        proc = subprocess.Popen(
            [
                chrome_bin,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                f"--remote-debugging-port={port}",
                f"--user-data-dir={prof_dir}",
                f"--window-size={width},{height}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            ws_url = None
            for _ in range(50):
                try:
                    with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                        targets = json.loads(r.read().decode("utf-8"))
                    page_t = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
                    if page_t:
                        ws_url = page_t["webSocketDebuggerUrl"]
                        break
                except Exception:
                    time.sleep(0.12)
            if not ws_url:
                raise RuntimeError("Chromium CDP endpoint did not start in time.")

            msg_id = 0
            async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
                async def call(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
                    nonlocal msg_id
                    msg_id += 1
                    cur = msg_id
                    await ws.send(json.dumps({"id": cur, "method": method, "params": params or {}}))
                    while True:
                        raw = await ws.recv()
                        obj = json.loads(raw)
                        if obj.get("id") == cur:
                            if "error" in obj:
                                raise RuntimeError(f"CDP {method} error: {obj['error']}")
                            return obj.get("result", {})

                await call("Page.enable")
                await call("Emulation.setDeviceMetricsOverride", {
                    "width": width, "height": height, "deviceScaleFactor": 1, "mobile": False
                })
                await call("Page.navigate", {"url": f"file://{os.path.abspath(html_path)}"})
                await asyncio.sleep(0.55)

                for f in range(total_frames):
                    t = f / float(fps)
                    await call("Runtime.evaluate", {"expression": f"window.setTime({t:.4f});", "awaitPromise": False})
                    res = await call("Page.captureScreenshot", {"format": "jpeg", "quality": 95, "fromSurface": True})
                    png_bytes = base64.b64decode(res["data"])
                    assert ff.stdin is not None
                    ff.stdin.write(png_bytes)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()


def _render_via_cdp(
    html_path: str,
    width: int,
    height: int,
    fps: int,
    duration_s: float,
    audio_m4a: str,
    out_mp4: str,
    is_long: bool,
) -> None:
    total_frames = max(1, int(round(duration_s * fps)))
    ff = _spawn_ffmpeg(width, height, fps, audio_m4a, out_mp4, is_long)
    try:
        asyncio.run(_cdp_capture_loop(html_path, width, height, fps, total_frames, ff))
    finally:
        if ff.stdin:
            ff.stdin.close()
        stderr = ff.stderr.read().decode("utf-8", errors="ignore") if ff.stderr else ""
        try:
            rc = ff.wait(timeout=60)
        except subprocess.TimeoutExpired:
            ff.kill()
            rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}: {stderr[-600:]}")


def render_video_ratio(
    storyboard: dict[str, Any],
    style: dict[str, Any],
    act_timings: list[dict[str, Any]],
    audio_m4a: str,
    out_mp4: str,
    ratio: str = "1x1",
    is_long: bool = False,
) -> str:
    """Renders a single aspect ratio (9x16, 1x1, or 16x9) using deterministic Chromium frame stepping."""
    width, height, fps = RATIO_CONFIGS.get(ratio, RATIO_CONFIGS["1x1"])
    if is_long:
        fps = 20
    duration_s = act_timings[-1]["end"] if act_timings else 35.0
    html_doc = build_video_html(storyboard, style, act_timings, width, height)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_doc)
        html_path = tf.name

    try:
        try:
            import playwright  # noqa: F401
            _render_via_playwright(html_path, width, height, fps, duration_s, audio_m4a, out_mp4, is_long)
        except ImportError:
            _render_via_cdp(html_path, width, height, fps, duration_s, audio_m4a, out_mp4, is_long)
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)

    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"[RENDER OK] {ratio} ({width}x{height}@{fps}fps, {duration_s:.1f}s) -> {out_mp4} ({size_mb:.2f} MB)")
    return out_mp4


def render_thumbnail(storyboard: dict[str, Any], style: dict[str, Any], out_png: str) -> str:
    """Renders a crisp 1280x720 YouTube thumbnail via Chromium."""
    html_doc = build_thumbnail_html(storyboard, style)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_doc)
        html_path = tf.name

    try:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                page.goto(f"file://{os.path.abspath(html_path)}", wait_until="load")
                page.screenshot(path=out_png, type="png")
                browser.close()
        except ImportError:
            async def _snap_cdp() -> None:
                import websockets
                port = _find_free_port()
                chrome_bin = _find_chromium_bin()
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof_dir:
                    proc = subprocess.Popen(
                        [
                            chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu",
                            "--disable-dev-shm-usage", f"--remote-debugging-port={port}",
                            f"--user-data-dir={prof_dir}", "--window-size=1280,720", "about:blank",
                        ],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                    try:
                        ws_url = None
                        for _ in range(50):
                            try:
                                with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                                    targets = json.loads(r.read().decode("utf-8"))
                                page_t = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
                                if page_t:
                                    ws_url = page_t["webSocketDebuggerUrl"]
                                    break
                            except Exception:
                                time.sleep(0.1)
                        if not ws_url:
                            raise RuntimeError("Chromium CDP did not start for thumbnail.")
                        async with websockets.connect(ws_url, max_size=25 * 1024 * 1024) as ws:
                            mid = 0
                            async def call(m, p=None):
                                nonlocal mid
                                mid += 1
                                cur = mid
                                await ws.send(json.dumps({"id": cur, "method": m, "params": p or {}}))
                                while True:
                                    obj = json.loads(await ws.recv())
                                    if obj.get("id") == cur:
                                        return obj.get("result", {})
                            await call("Page.enable")
                            await call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False})
                            await call("Page.navigate", {"url": f"file://{os.path.abspath(html_path)}"})
                            await asyncio.sleep(0.4)
                            res = await call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
                            with open(out_png, "wb") as out_f:
                                out_f.write(base64.b64decode(res["data"]))
                    finally:
                        proc.terminate()
                        try:
                            proc.wait(timeout=3)
                        except Exception:
                            proc.kill()
            asyncio.run(_snap_cdp())
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)
    print(f"[THUMBNAIL OK] 1280x720 -> {out_png}")
    return out_png
