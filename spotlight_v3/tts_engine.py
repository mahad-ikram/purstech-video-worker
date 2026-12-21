#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Hardened Gemini TTS Engine
Uses Gemini 2.5 Flash Preview TTS (Puck, Aoede, Fenrir, Leda, Zephyr, Kore)
with x-goog-api-key header auth (never leaks key in URLs/tracebacks) and
automatic edge-tts fallback.
"""

from __future__ import annotations

import asyncio
import base64
import os
import subprocess
import wave
from pathlib import Path
from typing import Any

import requests

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()

GEMINI_VOICES: dict[str, dict[str, str]] = {
    "Puck": {
        "style": "Upbeat, energetic, friendly, modern tech creator tone with crisp pacing and punchy enthusiasm",
        "edge_fallback": "en-US-AndrewNeural",
        "label": "Puck (Male · Upbeat & Punchy)",
    },
    "Aoede": {
        "style": "Warm, breezy, confident, encouraging tone with smooth natural flow and clear enunciation",
        "edge_fallback": "en-US-AvaNeural",
        "label": "Aoede (Female · Breezy & Warm)",
    },
    "Fenrir": {
        "style": "Bold, high-energy, motivating promo announcer tone, brisk rhythm, exciting CTA finish",
        "edge_fallback": "en-US-BrianNeural",
        "label": "Fenrir (Male · Bold & High-Energy)",
    },
    "Leda": {
        "style": "Youthful, bright, design-savvy creator voice with crisp clarity and encouraging optimism",
        "edge_fallback": "en-US-EmmaNeural",
        "label": "Leda (Female · Bright & Youthful)",
    },
    "Zephyr": {
        "style": "Crisp, bright, helpful tutorial narrator with upbeat warmth and crystal-clear diction",
        "edge_fallback": "en-US-AvaNeural",
        "label": "Zephyr (Bright · Tutorial & Clear)",
    },
    "Kore": {
        "style": "Authoritative yet approachable founder voice, steady modern pace, reassuring clarity",
        "edge_fallback": "en-US-EmmaNeural",
        "label": "Kore (Female · Firm & Clear)",
    },
}

ROTATION_ORDER = ["Puck", "Aoede", "Fenrir", "Leda", "Zephyr", "Kore"]


def pick_next_voice(recent_voices: list[str] | None = None, override: str = "") -> str:
    if override:
        for name in GEMINI_VOICES:
            if name.lower() == override.strip().lower():
                return name
    recent = [v for v in (recent_voices or []) if v in GEMINI_VOICES]
    if not recent:
        return ROTATION_ORDER[0]
    last = recent[0]
    idx = ROTATION_ORDER.index(last)
    return ROTATION_ORDER[(idx + 1) % len(ROTATION_ORDER)]


def _write_pcm_wav(pcm_bytes: bytes, out_wav: Path, sample_rate: int = 24000) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def _synthesize_gemini_tts(script: str, voice_name: str, style_hint: str, out_wav: Path) -> bool:
    if not GEMINI_API_KEY:
        return False
    # Pass API key strictly via header so public CI logs can never expose it in URLs
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_TTS_MODEL}:generateContent"
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    prompt = f"Read the following script in a {style_hint}:\n\n{script}"
    payload: dict[str, Any] = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_name,
                    }
                }
            },
        },
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=90)
        if not resp.ok:
            print(f"[TTS WARN] Gemini TTS HTTP {resp.status_code}")
            return False
        data = resp.json()
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        inline = next((p.get("inlineData") for p in parts if p.get("inlineData")), None)
        if not inline or not inline.get("data"):
            print("[TTS WARN] Gemini TTS returned no audio payload.")
            return False
        raw = base64.b64decode(inline["data"])
        if raw[:4] == b"RIFF":
            out_wav.parent.mkdir(parents=True, exist_ok=True)
            out_wav.write_bytes(raw)
        else:
            _write_pcm_wav(raw, out_wav, sample_rate=24000)
        return out_wav.exists() and out_wav.stat().st_size > 2048
    except Exception as exc:
        print(f"[TTS WARN] Gemini TTS failed: {type(exc).__name__}")
        return False


def _synthesize_edge_fallback(script: str, edge_voice: str, out_wav: Path) -> bool:
    try:
        import edge_tts

        tmp_mp3 = out_wav.with_suffix(".edge.mp3")

        async def _run() -> None:
            comm = edge_tts.Communicate(script, edge_voice, rate="+4%")
            await comm.save(str(tmp_mp3))

        asyncio.run(_run())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_mp3), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tmp_mp3.unlink(missing_ok=True)
        return out_wav.exists() and out_wav.stat().st_size > 2048
    except Exception as exc:
        print(f"[TTS ERROR] edge-tts fallback failed: {type(exc).__name__}")
        return False


def synthesize_voiceover(
    script: str,
    out_wav: str | Path,
    voice_name: str = "Puck",
    custom_style: str = "",
) -> dict[str, Any]:
    out_path = Path(out_wav)
    v_name = voice_name if voice_name in GEMINI_VOICES else "Puck"
    cfg = GEMINI_VOICES[v_name]
    style = custom_style.strip() or cfg["style"]

    clean_script = " ".join(script.strip().split())
    if _synthesize_gemini_tts(clean_script, v_name, style, out_path):
        provider = "gemini_tts"
    else:
        print(f"[TTS] Falling back to edge-tts ({cfg['edge_fallback']})...")
        if not _synthesize_edge_fallback(clean_script, cfg["edge_fallback"], out_path):
            raise RuntimeError("Both Gemini TTS and edge-tts fallback failed.")
        provider = "edge_tts"

    with wave.open(str(out_path), "rb") as wf:
        dur = wf.getnframes() / float(wf.getframerate() or 24000)

    print(f"[TTS OK] provider={provider} voice={v_name} dur={dur:.2f}s -> {out_path.name}")
    return {"path": str(out_path), "provider": provider, "voice": v_name, "duration_sec": round(dur, 2)}
