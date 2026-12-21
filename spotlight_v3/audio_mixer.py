#!/usr/bin/env python3
"""
PursTech Spotlight v3 — Audio Mixer (Sidechain-Ducked Music + Voiceover)
Uses upbeat instrumental files from ../music/ with a smooth synthesized fallback
pad/groove so every rendered video always has polished broadcast audio.
"""

from __future__ import annotations

import hashlib
import subprocess
import wave
from pathlib import Path

import numpy as np


def _pick_music_file(music_dir: Path, seed: str) -> Path | None:
    if not music_dir.exists():
        return None
    tracks = sorted(
        p for p in music_dir.iterdir()
        if p.is_file() and p.suffix.lower() in (".mp3", ".wav", ".m4a", ".mp4", ".ogg")
    )
    if not tracks:
        return None
    idx = int(hashlib.md5(seed.encode("utf-8")).hexdigest(), 16) % len(tracks)
    return tracks[idx]


def _synth_fallback_music(n_total: int, sr: int = 48000, bpm: float = 118.0) -> np.ndarray:
    """Clean, warm electronic chord pulse fallback when no music/ file is present."""
    t = np.arange(n_total, dtype=np.float32) / sr
    # Warm Dm9 -> Bbmaj7 -> Fmaj7 -> C6 ambient progression (8 beats per chord)
    chords = [
        [293.66, 349.23, 440.00, 523.25],
        [233.08, 293.66, 349.23, 440.00],
        [261.63, 329.63, 392.00, 440.00],
        [220.00, 261.63, 329.63, 392.00],
    ]
    bar_sec = (60.0 / bpm) * 4.0
    left = np.zeros(n_total, dtype=np.float32)
    right = np.zeros(n_total, dtype=np.float32)

    for i, ch in enumerate(chords):
        mask = (np.floor(t / bar_sec).astype(np.int32) % len(chords)) == i
        tm = t[mask]
        pad_l = sum(np.sin(2 * np.pi * f * tm) for f in ch) * 0.045
        pad_r = sum(np.sin(2 * np.pi * (f * 1.002) * tm) for f in ch) * 0.045
        left[mask] += pad_l
        right[mask] += pad_r

    # Subtle rhythmic pluck pulse on quarter notes
    beat_pos = (t * (bpm / 60.0)) % 1.0
    pluck_env = np.exp(-beat_pos * 10.0) * 0.06
    pulse = np.sin(2 * np.pi * 146.83 * t) * pluck_env
    return np.stack([left + pulse, right + pulse], axis=1)


def mix_voiceover_and_music(
    vo_wav: str | Path,
    out_wav: str | Path,
    total_duration: float,
    music_dir: str | Path,
    seed: str = "purstech",
    sr: int = 48000,
    vo_offset_sec: float = 0.25,
) -> Path:
    out_path = Path(out_wav)
    vo_48 = out_path.with_name(out_path.stem + "_vo48.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(vo_wav), "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(vo_48)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    with wave.open(str(vo_48), "rb") as wf:
        vo = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

    n_total = int(round(total_duration * sr))
    vo_pad = np.zeros(n_total, dtype=np.float32)
    off = int(round(vo_offset_sec * sr))
    copy_len = min(len(vo), max(0, n_total - off))
    vo_pad[off:off + copy_len] = vo[:copy_len]

    track = _pick_music_file(Path(music_dir), seed)
    if track:
        mus_48 = out_path.with_name(out_path.stem + "_mus48.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(track), "-vn", "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le", str(mus_48)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(mus_48), "rb") as wf:
            mus = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
        if len(mus) < n_total:
            mus = np.tile(mus, ((n_total // len(mus)) + 1, 1))[:n_total]
        else:
            mus = mus[:n_total]
        mus_48.unlink(missing_ok=True)
    else:
        mus = _synth_fallback_music(n_total, sr=sr)

    # Smooth sidechain ducking
    win = int(sr * 0.14)
    smooth_env = np.convolve(np.abs(vo_pad), np.ones(win, dtype=np.float32) / win, mode="same")
    speech_active = np.clip(smooth_env / 0.045, 0.0, 1.0)
    mus_gain = 0.34 - 0.18 * speech_active

    fi = min(n_total // 4, int(0.4 * sr))
    fo = min(n_total // 4, int(1.1 * sr))
    mus_gain[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    mus_gain[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    vo_peak = float(np.max(np.abs(vo_pad))) + 1e-6
    vo_norm = vo_pad * (0.86 / vo_peak)

    mix = np.zeros((n_total, 2), dtype=np.float32)
    mix[:, 0] = vo_norm + mus[:, 0] * mus_gain
    mix[:, 1] = vo_norm + mus[:, 1] * mus_gain

    peak = float(np.max(np.abs(mix)))
    if peak > 0.96:
        mix = np.tanh(mix * (0.95 / peak) * 1.15) * 0.94

    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    vo_48.unlink(missing_ok=True)
    return out_path
