#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.1 Hardened Agency Motion Engine) — Expressive Human TTS Engine
- Primary: Gemini 2.5 Flash Preview TTS via x-goog-api-key header with per-act emotional direction
- Retry/Backoff: Exponential backoff on HTTP 429/500/503 transient errors
- Single-Voice Consistency Guarantee: Never mixes two different voices mid-video; if Gemini
  fails after retries on any act, cleanly falls back to Microsoft Edge Multilingual Neural for the full track.
- Act-by-act exact millisecond timing so every visual cut & CTA click locks to the voiceover.
"""

from __future__ import annotations

import base64
import io
import os
import subprocess
import tempfile
import time
import wave
from typing import Any

import numpy as np
import requests

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()

GEMINI_VOICES: dict[str, dict[str, str]] = {
    "Puck": {"edge": "en-US-AndrewMultilingualNeural", "desc": "Warm, upbeat, conversational creator energy"},
    "Aoede": {"edge": "en-US-AvaMultilingualNeural", "desc": "Breezy, natural, warm modern storyteller"},
    "Fenrir": {"edge": "en-US-BrianMultilingualNeural", "desc": "Confident, punchy, engaging promo tone"},
    "Leda": {"edge": "en-US-EmmaMultilingualNeural", "desc": "Bright, clear, design-savvy narrator"},
    "Zephyr": {"edge": "en-US-AndrewMultilingualNeural", "desc": "Crisp, friendly, tutorial-clear voice"},
    "Kore": {"edge": "en-US-AvaMultilingualNeural", "desc": "Firm, trustworthy, founder clarity"},
}

TARGET_SR = 24000


def _read_wav_float(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    return arr, sr


def _write_wav_float(path: str, samples: np.ndarray, sr: int = TARGET_SR) -> float:
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return len(pcm) / float(sr)


def _trim_silence(samples: np.ndarray, sr: int, thresh: float = 0.008, pad_s: float = 0.06) -> np.ndarray:
    mask = np.abs(samples) > thresh
    if not np.any(mask):
        return samples
    idx = np.where(mask)[0]
    pad = int(pad_s * sr)
    start = max(0, idx[0] - pad)
    end = min(len(samples), idx[-1] + pad)
    return samples[start:end]


def _synthesize_gemini_clip(text: str, voice_name: str, emotion: str, out_wav: str) -> float:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")
    voice = voice_name if voice_name in GEMINI_VOICES else "Puck"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_TTS_MODEL}:generateContent"
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    styled_prompt = (
        f"Style direction: {emotion}. Speak naturally like a real human creator with warmth, subtle emphasis, "
        f"and crisp conversational rhythm. Read ONLY the following script verbatim:\n\n{text}"
    )
    payload = {
        "contents": [{"parts": [{"text": styled_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice}
                }
            },
        },
    }

    last_err: Exception | None = None
    backoffs = [8.0, 18.0, 35.0, 45.0]
    for attempt in range(4):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=90)
            if resp.status_code in (429, 500, 502, 503, 504):
                ra = resp.headers.get("Retry-After")
                wait_s = float(ra) if (ra and ra.isdigit()) else backoffs[min(attempt, len(backoffs) - 1)]
                print(f"[TTS RETRY] Gemini HTTP {resp.status_code}; backing off {wait_s:.1f}s (attempt {attempt + 1}/4)")
                time.sleep(wait_s)
                last_err = RuntimeError(f"Gemini TTS HTTP {resp.status_code}")
                continue
            resp.raise_for_status()
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            audio_b64 = None
            for part in parts:
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    audio_b64 = inline["data"]
                    break
            if not audio_b64:
                raise RuntimeError("Gemini TTS response did not contain audio bytes.")
            raw_pcm = base64.b64decode(audio_b64)
            if raw_pcm[:4] == b"RIFF":
                with wave.open(io.BytesIO(raw_pcm), "rb") as wf:
                    sr_in = wf.getframerate()
                    nch_in = wf.getnchannels()
                    pcm_bytes = wf.readframes(wf.getnframes())
                samples = np.frombuffer(pcm_bytes[: len(pcm_bytes) - (len(pcm_bytes) % 2)], dtype=np.int16).astype(np.float32) / 32768.0
                if nch_in > 1:
                    samples = samples.reshape(-1, nch_in).mean(axis=1)
                samples = _trim_silence(samples, sr_in)
                return _write_wav_float(out_wav, samples, sr_in)
            raw_pcm = raw_pcm[: len(raw_pcm) - (len(raw_pcm) % 2)]
            samples = np.frombuffer(raw_pcm, dtype=np.int16).astype(np.float32) / 32768.0
            samples = _trim_silence(samples, TARGET_SR)
            return _write_wav_float(out_wav, samples, TARGET_SR)
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                time.sleep(3.0 * (attempt + 1))
    raise RuntimeError(f"Gemini TTS failed after 4 attempts: {last_err}")


def _synthesize_edge_clip(text: str, voice_name: str, out_wav: str) -> float:
    edge_voice = GEMINI_VOICES.get(voice_name, GEMINI_VOICES["Puck"])["edge"]
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_mp3:
        mp3_path = tmp_mp3.name
    try:
        cmd = [
            "edge-tts",
            "--voice", edge_voice,
            "--rate=+4%",
            "--text", text,
            "--write-media", mp3_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        subprocess.run(
            ["ffmpeg", "-y", "-i", mp3_path, "-ar", str(TARGET_SR), "-ac", "1", out_wav],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
        samples, sr = _read_wav_float(out_wav)
        samples = _trim_silence(samples, sr)
        return _write_wav_float(out_wav, samples, sr)
    finally:
        if os.path.exists(mp3_path):
            os.remove(mp3_path)


def _synthesize_offline_clip(text: str, out_wav: str) -> float:
    words = max(8, len(text.split()))
    dur = max(3.2, round(words / 2.65, 2))
    return _write_wav_float(out_wav, np.zeros(int(dur * TARGET_SR), dtype=np.float32), TARGET_SR)


def _build_stitched_track(
    acts: list[dict[str, Any]],
    clip_paths: list[str],
    out_wav: str,
) -> tuple[list[dict[str, Any]], float]:
    chunks: list[np.ndarray] = []
    timings: list[dict[str, Any]] = []
    lead_in = 0.25
    chunks.append(np.zeros(int(lead_in * TARGET_SR), dtype=np.float32))
    cursor = lead_in

    for idx, (act, clip_wav) in enumerate(zip(acts, clip_paths)):
        samples, _ = _read_wav_float(clip_wav)
        act_start = cursor - (lead_in if idx == 0 else 0.12)
        voice_start = cursor
        chunks.append(samples)
        cursor += len(samples) / float(TARGET_SR)
        voice_end = cursor

        gap = 1.15 if idx == len(acts) - 1 else (0.45 if act.get("id") == "demo" else 0.32)
        chunks.append(np.zeros(int(gap * TARGET_SR), dtype=np.float32))
        cursor += gap

        timings.append(
            {
                "id": act.get("id", f"act_{idx}"),
                "start": round(max(0.0, act_start), 3),
                "end": round(cursor, 3),
                "duration": round(cursor - max(0.0, act_start), 3),
                "voice_start": round(voice_start, 3),
                "voice_end": round(voice_end, 3),
            }
        )

    full = np.concatenate(chunks) if chunks else np.zeros(TARGET_SR, dtype=np.float32)
    total_dur = _write_wav_float(out_wav, full, TARGET_SR)
    if timings:
        timings[-1]["end"] = round(total_dur, 3)
        timings[-1]["duration"] = round(total_dur - timings[-1]["start"], 3)
    return timings, total_dur


def synthesize_act_synced_voiceover(
    acts: list[dict[str, Any]],
    out_wav: str,
    voice_name: str = "Puck",
) -> tuple[str, list[dict[str, Any]], float]:
    """
    Synthesizes all acts using ONE consistent voice engine (never mixing voices mid-video):
      1. Gemini 2.5 Flash Preview TTS (with 429/503 exponential backoff)
      2. Microsoft Edge Multilingual Neural fallback
      3. Offline timed preview track (sandbox only)
    """
    edge_voice = GEMINI_VOICES.get(voice_name, GEMINI_VOICES["Puck"])["edge"]
    providers = [
        (f"gemini_tts:{voice_name}", lambda t, e, p: _synthesize_gemini_clip(t, voice_name, e, p)),
        (f"edge_tts:{edge_voice}", lambda t, e, p: _synthesize_edge_clip(t, voice_name, p)),
        ("timed_preview_track", lambda t, e, p: _synthesize_offline_clip(t, p)),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        is_ci = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
        for engine_label, synth_fn in providers:
            if engine_label == "timed_preview_track" and is_ci:
                raise RuntimeError("Both Gemini TTS and Edge TTS failed in GitHub Actions; aborting to prevent publishing a mute video.")
            clip_paths: list[str] = []
            try:
                for idx, act in enumerate(acts):
                    if idx > 0 and engine_label.startswith("gemini_tts:"):
                        # Pace multi-beat calls cleanly under Gemini's RPM ceiling (especially 9-beat Long-Form)
                        time.sleep(4.2 if len(acts) > 5 else 1.2)
                    text = str(act.get("voiceover") or "").strip() or "Try it free at PursTech dot com."
                    emotion = str(act.get("voice_emotion") or "Warm, natural, upbeat human creator").strip()
                    clip_wav = os.path.join(tmpdir, f"{engine_label.replace(':', '_')}_{idx}.wav")
                    synth_fn(text, emotion, clip_wav)
                    clip_paths.append(clip_wav)
                timings, total_dur = _build_stitched_track(acts, clip_paths, out_wav)
                print(f"[TTS OK] engine={engine_label} total={total_dur:.2f}s acts={len(timings)} (100% voice-consistent)")
                return engine_label, timings, total_dur
            except Exception as exc:
                print(f"[TTS FALLBACK] {engine_label} unavailable ({exc}); switching full track to next provider.")

    raise RuntimeError("All TTS providers failed.")
