#!/usr/bin/env python3
"""
PursTech Spotlight v3 (v4.0 Agency Motion Engine) — Studio Audio Bed, UI SFX & Sidechain Ducking
Generates a warm, upbeat modern tech-pop electric-piano + soft groove bed (or loads repo music/*.mp3),
adds crisp UI transition pops + CTA mouse-click SFX timed to exact act boundaries, and mixes via
FFmpeg sidechaincompress so the music breathes naturally under the human voiceover.
"""

from __future__ import annotations

import glob
import os
import subprocess
import tempfile
import wave
from typing import Any

import numpy as np

SR = 44100

CHORD_BANKS = {
    "fmaj7_upbeat": [
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
        [164.81, 196.00, 246.94, 293.66],  # Em7
        [220.00, 261.63, 329.63, 392.00],  # Am7
    ],
    "dmaj7_crisp": [
        [146.83, 185.00, 220.00, 277.18],  # Dmaj7
        [164.81, 207.65, 246.94, 293.66],  # E7
        [138.59, 164.81, 207.65, 246.94],  # C#m7
        [185.00, 220.00, 277.18, 329.63],  # F#m7
    ],
    "am7_groove": [
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [130.81, 164.81, 196.00, 246.94],  # Cmaj7
        [196.00, 246.94, 293.66, 392.00],  # Gadd9
    ],
}


def _write_stereo_wav(path: str, left: np.ndarray, right: np.ndarray, sr: int = SR) -> None:
    l = np.clip(left, -0.96, 0.96)
    r = np.clip(right, -0.96, 0.96)
    interleaved = np.empty(len(l) * 2, dtype=np.int16)
    interleaved[0::2] = (l * 32767.0).astype(np.int16)
    interleaved[1::2] = (r * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())


def _synthesize_music_bed(duration_s: float, music_key: str, act_timings: list[dict[str, Any]], out_wav: str) -> None:
    n = int(duration_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    chords = CHORD_BANKS.get(music_key, CHORD_BANKS["fmaj7_upbeat"])

    bpm = 112.0
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0

    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    # 1. Warm Rhodes-style electric piano chords (smooth attack, gentle bell harmonic)
    num_bars = int(duration_s / bar_s) + 2
    for b in range(num_bars):
        start_s = b * bar_s
        if start_s >= duration_s:
            break
        chord = chords[b % len(chords)]
        # Play subtle rhythmic syncopation (beat 1 and beat 2.5)
        for offset_beats, vel in ((0.0, 1.0), (2.5, 0.55)):
            s0 = int((start_s + offset_beats * beat_s) * SR)
            note_len = int(min(bar_s * 0.72, duration_s - (start_s + offset_beats * beat_s)) * SR)
            if note_len <= 100 or s0 >= n:
                continue
            end_i = min(n, s0 + note_len)
            nt = np.arange(end_i - s0, dtype=np.float32) / SR
            env = np.minimum(1.0, nt / 0.025) * np.exp(-nt * 2.1)
            sig_l = np.zeros_like(nt)
            sig_r = np.zeros_like(nt)
            for ci, freq in enumerate(chord):
                pan = -0.35 + 0.23 * ci
                # Rhodes warmth: fundamental + soft 2nd harmonic + gentle tine decay
                tone = (
                    0.70 * np.sin(2.0 * np.pi * freq * nt)
                    + 0.22 * np.sin(2.0 * np.pi * freq * 2.0 * nt) * np.exp(-nt * 3.5)
                    + 0.08 * np.sin(2.0 * np.pi * freq * 3.0 * nt) * np.exp(-nt * 6.0)
                )
                sig_l += tone * (1.0 - pan * 0.5)
                sig_r += tone * (1.0 + pan * 0.5)
            gain = 0.075 * vel
            left[s0:end_i] += sig_l * env * gain
            right[s0:end_i] += sig_r * env * gain

        # Warm sub-bass root on beat 1
        s0 = int(start_s * SR)
        bass_len = int(min(bar_s * 0.85, duration_s - start_s) * SR)
        if bass_len > 100 and s0 < n:
            end_i = min(n, s0 + bass_len)
            bt = np.arange(end_i - s0, dtype=np.float32) / SR
            b_env = np.minimum(1.0, bt / 0.03) * np.exp(-bt * 1.4)
            bass = np.sin(2.0 * np.pi * (chord[0] * 0.5) * bt) * b_env * 0.14
            left[s0:end_i] += bass
            right[s0:end_i] += bass

    # 2. Soft modern muted kick & crisp shaker pulse
    rng = np.random.default_rng(42)
    num_beats = int(duration_s / beat_s) + 1
    for bi in range(num_beats):
        bs = bi * beat_s
        s0 = int(bs * SR)
        if s0 >= n:
            break
        # Soft kick on beats 1 and 3
        if bi % 2 == 0:
            k_len = min(int(0.11 * SR), n - s0)
            kt = np.arange(k_len, dtype=np.float32) / SR
            k_freq = 115.0 * np.exp(-kt * 28.0) + 46.0
            k_phase = 2.0 * np.pi * np.cumsum(k_freq) / SR
            kick = np.sin(k_phase) * np.exp(-kt * 24.0) * 0.16
            left[s0 : s0 + k_len] += kick
            right[s0 : s0 + k_len] += kick
        # Gentle hi-hat tick on off-beats
        off_s0 = int((bs + beat_s * 0.5) * SR)
        if off_s0 < n:
            h_len = min(int(0.035 * SR), n - off_s0)
            ht = np.arange(h_len, dtype=np.float32) / SR
            noise = rng.standard_normal(h_len).astype(np.float32)
            # High-pass via first difference
            hp = np.diff(noise, prepend=0.0)
            hat = hp * np.exp(-ht * 95.0) * 0.022
            left[off_s0 : off_s0 + h_len] += hat * 0.85
            right[off_s0 : off_s0 + h_len] += hat * 1.15

    # 3. Crisp UI transition whoosh & CTA mouse-click SFX synced to acts
    for i, act in enumerate(act_timings):
        if i > 0:
            # Subtle warm pop/whoosh at act cut
            s0 = int(act["start"] * SR)
            w_len = min(int(0.14 * SR), n - s0)
            if 0 <= s0 < n and w_len > 20:
                wt = np.arange(w_len, dtype=np.float32) / SR
                whoosh = np.sin(2.0 * np.pi * (280.0 + 520.0 * wt) * wt) * np.exp(-wt * 22.0) * 0.09
                left[s0 : s0 + w_len] += whoosh
                right[s0 : s0 + w_len] += whoosh

        if act.get("id") == "cta" or i == len(act_timings) - 1:
            # Crisp double-transient mouse click at 58% through CTA act
            click_t = act["start"] + act["duration"] * 0.58
            s0 = int(click_t * SR)
            c_len = min(int(0.045 * SR), n - s0)
            if 0 <= s0 < n and c_len > 20:
                ct = np.arange(c_len, dtype=np.float32) / SR
                click = (
                    np.sin(2.0 * np.pi * 1650.0 * ct) * np.exp(-ct * 140.0) * 0.24
                    + np.sin(2.0 * np.pi * 780.0 * ct) * np.exp(-ct * 90.0) * 0.16
                )
                left[s0 : s0 + c_len] += click
                right[s0 : s0 + c_len] += click

    # Smooth fade-in and fade-out
    fi = min(int(0.45 * SR), n)
    fo = min(int(1.20 * SR), n)
    left[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    right[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    left[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    right[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    _write_stereo_wav(out_wav, left, right, SR)


def mix_voice_and_music(
    voice_wav: str,
    out_m4a: str,
    duration_s: float,
    music_key: str = "fmaj7_upbeat",
    act_timings: list[dict[str, Any]] | None = None,
    music_dir: str = "music",
) -> str:
    """
    Mixes voiceover + upbeat music bed + UI SFX with FFmpeg sidechaincompress ducking.
    Automatically uses any custom .mp3/.wav found in repo `music/` if present.
    """
    act_timings = act_timings or []
    custom_tracks = sorted(glob.glob(os.path.join(music_dir, "*.mp3")) + glob.glob(os.path.join(music_dir, "*.wav")))

    with tempfile.TemporaryDirectory() as tmpdir:
        bed_wav = os.path.join(tmpdir, "bed.wav")
        if custom_tracks:
            # Loop custom track to exact duration
            subprocess.run(
                [
                    "ffmpeg", "-y", "-stream_loop", "-1", "-i", custom_tracks[0],
                    "-t", f"{duration_s:.3f}", "-ar", str(SR), "-ac", "2", bed_wav,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=45,
            )
        else:
            _synthesize_music_bed(duration_s, music_key, act_timings, bed_wav)

        # Sidechain ducking: music dips smoothly when narrator speaks, swells during transitions
        filter_complex = (
            "[0:a]aresample=44100,aformat=channel_layouts=stereo,highpass=f=75,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,asplit=2[vo_main][vo_sc];"
            "[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.42[mus];"
            "[mus][vo_sc]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=260[mus_duck];"
            "[vo_main][mus_duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", voice_wav,
                "-i", bed_wav,
                "-filter_complex", filter_complex,
                "-map", "[out]",
                "-t", f"{duration_s:.3f}",
                "-c:a", "aac", "-b:a", "192k",
                out_m4a,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=90,
        )
    return out_m4a
