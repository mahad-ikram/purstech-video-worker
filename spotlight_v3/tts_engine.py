#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.9 Single-Call Master TTS Engine)
- Primary: Gemini 2.5 Flash Preview TTS via x-goog-api-key header in ONE single master call per video!
  * Uses 1 API request instead of 5-9 (eliminates 3-RPM 429 errors & gives 9x more daily videos!)
  * Guarantees 100% single-voice consistency and continuous human emotional storytelling flow.
  * Aligns exact visual act/beat transitions to real silence valleys in the synthesized waveform.
- Fallback: Microsoft Edge Neural TTS (single-call) -> local sandbox timed preview track (blocked on CI
  so GitHub Actions can never silently publish a mute video).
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
    "Puck": {"edge": "en-US-AndrewNeural", "desc": "Warm, upbeat, conversational creator energy"},
    "Aoede": {"edge": "en-US-AvaNeural", "desc": "Breezy, natural, warm modern storyteller"},
    "Fenrir": {"edge": "en-US-BrianNeural", "desc": "Confident, punchy, engaging promo tone"},
    "Leda": {"edge": "en-US-EmmaNeural", "desc": "Bright, clear, design-savvy narrator"},
    "Zephyr": {"edge": "en-US-AndrewNeural", "desc": "Crisp, friendly, tutorial-clear voice"},
    "Kore": {"edge": "en-US-AvaNeural", "desc": "Firm, trustworthy, founder clarity"},
}

TARGET_SR = 24000


def _read_wav_float(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw[: len(raw) - (len(raw) % 2)], dtype=np.int16).astype(np.float32) / 32768.0
    else:
        arr = np.frombuffer(raw[: len(raw) - (len(raw) % 4)], dtype=np.int32).astype(np.float32) / 2147483648.0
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


def _trim_silence(samples: np.ndarray, sr: int, thresh: float = 0.008, pad_s: float = 0.08) -> np.ndarray:
    mask = np.abs(samples) > thresh
    if not np.any(mask):
        return samples
    idx = np.where(mask)[0]
    pad = int(pad_s * sr)
    start = max(0, idx[0] - pad)
    end = min(len(samples), idx[-1] + pad)
    return samples[start:end]


def _decode_gemini_audio(audio_b64: str) -> tuple[np.ndarray, int]:
    raw_pcm = base64.b64decode(audio_b64)
    if raw_pcm[:4] == b"RIFF":
        with wave.open(io.BytesIO(raw_pcm), "rb") as wf:
            sr_in = wf.getframerate()
            nch_in = wf.getnchannels()
            pcm_bytes = wf.readframes(wf.getnframes())
        samples = (
            np.frombuffer(pcm_bytes[: len(pcm_bytes) - (len(pcm_bytes) % 2)], dtype=np.int16).astype(np.float32)
            / 32768.0
        )
        if nch_in > 1:
            samples = samples.reshape(-1, nch_in).mean(axis=1)
        return _trim_silence(samples, sr_in), sr_in
    raw_pcm = raw_pcm[: len(raw_pcm) - (len(raw_pcm) % 2)]
    samples = np.frombuffer(raw_pcm, dtype=np.int16).astype(np.float32) / 32768.0
    return _trim_silence(samples, TARGET_SR), TARGET_SR


def _synthesize_gemini_master(full_script: str, voice_name: str, style_desc: str) -> tuple[np.ndarray, int]:
    """Synthesizes the entire multi-act script in ONE single Gemini 2.5 Flash TTS API call."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")
    voice = voice_name if voice_name in GEMINI_VOICES else "Puck"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_TTS_MODEL}:generateContent"
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    styled_prompt = (
        f"Style direction: {style_desc}. Speak naturally like an engaging human tech creator with genuine warmth, "
        f"subtle emphasis, and crisp modern pacing. Leave a brief natural breath pause between each paragraph. "
        f"Read ONLY the following script verbatim:\n\n{full_script}"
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
    backoffs = [10.0, 22.0, 40.0]
    for attempt in range(3):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
            if resp.status_code in (429, 500, 502, 503, 504):
                ra = resp.headers.get("Retry-After")
                wait_s = float(ra) if (ra and ra.isdigit()) else backoffs[min(attempt, len(backoffs) - 1)]
                print(f"[TTS RETRY] Gemini master HTTP {resp.status_code}; backing off {wait_s:.1f}s (attempt {attempt + 1}/3)")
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
            return _decode_gemini_audio(audio_b64)
        except Exception as exc:
            last_err = exc
            if attempt < 2:
                time.sleep(4.0 * (attempt + 1))
    raise RuntimeError(f"Gemini master TTS failed after 3 attempts: {last_err}")


def _synthesize_edge_master(full_script: str, voice_name: str, tmpdir: str) -> tuple[np.ndarray, int]:
    edge_voice = GEMINI_VOICES.get(voice_name, GEMINI_VOICES["Puck"])["edge"]
    mp3_path = os.path.join(tmpdir, "edge_master.mp3")
    wav_path = os.path.join(tmpdir, "edge_master.wav")
    cmd = [
        "edge-tts",
        "--voice", edge_voice,
        "--rate=+4%",
        "--text", full_script,
        "--write-media", mp3_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    subprocess.run(
        ["ffmpeg", "-y", "-i", mp3_path, "-ar", str(TARGET_SR), "-ac", "1", wav_path],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=45,
    )
    samples, sr = _read_wav_float(wav_path)
    return _trim_silence(samples, sr), sr


def _align_single_track_to_acts(
    acts: list[dict[str, Any]],
    samples: np.ndarray,
    sr: int,
    out_wav: str,
) -> tuple[list[dict[str, Any]], float]:
    """
    Wraps the master voice track with clean lead-in & outro tail, then locks every act/beat boundary
    to the nearest natural silence valley around its proportional word-count timestamp.
    """
    lead_in = 0.28
    tail_pad = 1.15
    speech_dur = len(samples) / float(sr)

    padded = np.concatenate([
        np.zeros(int(lead_in * sr), dtype=np.float32),
        samples,
        np.zeros(int(tail_pad * sr), dtype=np.float32),
    ])
    total_dur = _write_wav_float(out_wav, padded, sr)

    n = len(acts)
    if n == 0:
        return [], total_dur

    # Compute 50ms RMS energy envelope on the speech region to snap cuts to natural pauses
    hop = max(1, int(0.05 * sr))
    n_frames = max(1, len(samples) // hop)
    trimmed = samples[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)

    weights = [max(4, len(str(a.get("voiceover") or "").split())) for a in acts]
    total_w = float(sum(weights))

    cuts: list[float] = [0.0]
    cum_w = 0.0
    for idx in range(n - 1):
        cum_w += weights[idx]
        est_speech_t = speech_dur * (cum_w / total_w)
        # Search +/- 1.15s around estimated boundary for the quietest silence valley
        lo_f = max(0, int((est_speech_t - 1.15) / 0.05))
        hi_f = min(n_frames - 1, int((est_speech_t + 1.15) / 0.05))
        if hi_f > lo_f:
            best_f = lo_f + int(np.argmin(rms[lo_f : hi_f + 1]))
            snapped_t = lead_in + best_f * 0.05
        else:
            snapped_t = lead_in + est_speech_t
        # Enforce strictly monotonic minimum 2.0s per beat
        min_t = cuts[-1] + 2.0
        max_t = total_dur - tail_pad - 2.0 * (n - 1 - idx)
        cuts.append(round(min(max(snapped_t, min_t), max(min_t, max_t)), 3))
    cuts.append(round(total_dur, 3))

    timings: list[dict[str, Any]] = []
    for idx, act in enumerate(acts):
        s_t = cuts[idx]
        e_t = cuts[idx + 1]
        timings.append(
            {
                "id": act.get("id", f"act_{idx}"),
                "start": round(s_t, 3),
                "end": round(e_t, 3),
                "duration": round(max(0.5, e_t - s_t), 3),
                "voice_start": round(s_t + (lead_in if idx == 0 else 0.05), 3),
                "voice_end": round(max(s_t + 0.4, e_t - (tail_pad if idx == n - 1 else 0.05)), 3),
            }
        )
    return timings, total_dur


def _build_offline_preview(acts: list[dict[str, Any]], out_wav: str) -> tuple[list[dict[str, Any]], float]:
    cursor = 0.25
    timings: list[dict[str, Any]] = []
    for idx, act in enumerate(acts):
        words = max(8, len(str(act.get("voiceover") or "").split()))
        dur = max(3.5, round(words / 2.65, 2))
        gap = 1.15 if idx == len(acts) - 1 else 0.35
        start_t = 0.0 if idx == 0 else cursor
        end_t = cursor + dur + gap
        timings.append(
            {
                "id": act.get("id", f"act_{idx}"),
                "start": round(start_t, 3),
                "end": round(end_t, 3),
                "duration": round(end_t - start_t, 3),
                "voice_start": round(cursor, 3),
                "voice_end": round(cursor + dur, 3),
            }
        )
        cursor = end_t
    total_dur = _write_wav_float(out_wav, np.zeros(int(cursor * TARGET_SR), dtype=np.float32), TARGET_SR)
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
    Synthesizes the full video narration in ONE single master API call:
      1. Gemini 2.5 Flash Preview TTS (1 call total -> zero 3-RPM 429s, 9x daily quota!)
      2. Microsoft Edge Neural fallback (1 call total)
      3. Local offline timed preview track (sandbox only; blocked on GitHub Actions CI)
    """
    paragraphs = [
        str(a.get("voiceover") or "").strip() or "Try it free at PursTech dot com."
        for a in acts
    ]
    full_script = "\n\n".join(paragraphs)
    voice_meta = GEMINI_VOICES.get(voice_name, GEMINI_VOICES["Puck"])
    style_desc = voice_meta["desc"]
    edge_voice = voice_meta["edge"]
    is_ci = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"

    with tempfile.TemporaryDirectory() as tmpdir:
        # 1. Primary: Single-call Gemini 2.5 Flash Preview TTS
        try:
            samples, sr = _synthesize_gemini_master(full_script, voice_name, style_desc)
            timings, total_dur = _align_single_track_to_acts(acts, samples, sr, out_wav)
            print(f"[TTS OK] engine=gemini_tts:{voice_name} (1-call master) total={total_dur:.2f}s acts={len(timings)}")
            return f"gemini_tts:{voice_name}", timings, total_dur
        except Exception as exc:
            print(f"[TTS FALLBACK] gemini_tts:{voice_name} unavailable ({exc}); switching to Edge Neural.")

        # 2. Fallback: Single-call Microsoft Edge Neural
        try:
            samples, sr = _synthesize_edge_master(full_script, voice_name, tmpdir)
            timings, total_dur = _align_single_track_to_acts(acts, samples, sr, out_wav)
            print(f"[TTS OK] engine=edge_tts:{edge_voice} (1-call master) total={total_dur:.2f}s acts={len(timings)}")
            return f"edge_tts:{edge_voice}", timings, total_dur
        except Exception as exc:
            print(f"[TTS FALLBACK] edge_tts:{edge_voice} unavailable ({exc}).")

    if is_ci:
        raise RuntimeError(
            "Both Gemini TTS and Edge TTS failed in GitHub Actions; aborting to prevent publishing a mute video."
        )

    timings, total_dur = _build_offline_preview(acts, out_wav)
    print(f"[TTS OK] engine=timed_preview_track total={total_dur:.2f}s acts={len(timings)}")
    return "timed_preview_track", timings, total_dur
