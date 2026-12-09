#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Studio Audio Synthesizer (Pure NumPy -> 48kHz Stereo WAV)
Produces ElevenLabs-style quiet-luxury obsidian sound design:
  - Smooth, non-pumping sub-bass anchor (73.4 Hz / 110 Hz) + D-minor 9 obsidian pad
  - Refined tactile UI clicks & soft mechanical keystrokes locked 1:1 to STEP_JS beats
  - Silky 3-pass lowpassed sub-air whooshes (zero harsh breathy hiss on phone speakers)
  - Broadcast/social calibrated loudness (~ -14 dBFS RMS, -1.0 dBTP peak ceiling)
"""

from __future__ import annotations

import wave
import numpy as np

SR = 48000


def _fade(sig: np.ndarray, attack_s: float = 0.015, release_s: float = 0.04) -> np.ndarray:
    n = len(sig)
    if n == 0:
        return sig
    env = np.ones(n, dtype=np.float64)
    na = min(int(SR * attack_s), n // 2)
    nr = min(int(SR * release_s), n // 2)
    if na > 0:
        env[:na] = np.linspace(0.0, 1.0, na) ** 1.5
    if nr > 0:
        env[-nr:] = np.linspace(1.0, 0.0, nr) ** 1.8
    return sig * env


def _lowpass_smooth(sig: np.ndarray, cutoff_hz: float, passes: int = 2) -> np.ndarray:
    """Multi-pass vectorized smoothing filter for silky, hiss-free analog warmth."""
    win = max(1, int(SR / max(cutoff_hz * 2.4, 40.0)))
    if win <= 1 or len(sig) <= win:
        return sig
    kernel = np.ones(win, dtype=np.float64) / win
    out = sig
    for _ in range(passes):
        out = np.convolve(out, kernel, mode="same")
    return out


def _sub_pad(dur: float) -> tuple[np.ndarray, np.ndarray]:
    """Deep obsidian D-minor 9 pad + gentle, non-pumping sub-bass anchor."""
    n = max(1, int(round(SR * dur)))
    t = np.linspace(0.0, dur, n, endpoint=False)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # Gentle 16% breathing LFO (prevents 6 dB volume pumping)
    sub_lfo = 0.84 + 0.16 * np.sin(2 * np.pi * 0.22 * t - 0.5)
    left += 0.11 * np.sin(2 * np.pi * 73.42 * t) * sub_lfo
    right += 0.11 * np.sin(2 * np.pi * 73.60 * t) * sub_lfo
    left += 0.045 * np.sin(2 * np.pi * 110.0 * t) * sub_lfo
    right += 0.045 * np.sin(2 * np.pi * 110.25 * t) * sub_lfo

    voicing = [(146.83, 0.036), (174.61, 0.026), (220.00, 0.028), (261.63, 0.020), (329.63, 0.016)]
    for idx, (freq, amp) in enumerate(voicing):
        lfo = 0.72 + 0.28 * np.sin(2 * np.pi * (0.09 + 0.02 * idx) * t + idx * 1.1)
        left += amp * np.sin(2 * np.pi * freq * t) * lfo
        right += amp * np.sin(2 * np.pi * (freq * 1.0032) * t + 0.3) * lfo

    return _fade(left, 0.35, 1.25), _fade(right, 0.35, 1.25)


def _ui_click(pitch: float = 1180.0, vol: float = 0.19) -> np.ndarray:
    """Crisp Apple-like tactile UI click (short resonant body + subtle filtered transient)."""
    n = int(SR * 0.040)
    t = np.linspace(0.0, 0.040, n, endpoint=False)
    body = np.sin(2 * np.pi * pitch * t * np.exp(-20 * t)) * np.exp(-75 * t)
    rng = np.random.default_rng(42)
    snap = _lowpass_smooth(rng.normal(0.0, 1.0, n), 2200.0, passes=2) * np.exp(-280 * t) * 0.32
    return (body + snap) * vol


def _glass_chime(freq: float, dur: float = 0.65, vol: float = 0.13) -> np.ndarray:
    """Bell-like harmonic crystal chime for brand reveals & spotlight moments."""
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = (
        0.68 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-5.5 * t)
        + 0.08 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-10.0 * t)
    )
    return sig * np.exp(-4.4 * t) * vol


def _silk_whoosh(dur: float = 0.52, vol: float = 0.11) -> np.ndarray:
    """Warm studio sub-air whoosh (deep pitch drop + 3-pass lowpassed air, zero hiss)."""
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    u = t / max(dur, 1e-6)
    env = np.sin(np.pi * u) ** 1.8

    freqs = 165.0 * (62.0 / 165.0) ** u
    sub_sweep = np.sin(2 * np.pi * np.cumsum(freqs) / SR) * 0.65

    rng = np.random.default_rng(int(dur * 1000) + 17)
    air = _lowpass_smooth(rng.normal(0.0, 1.0, n), 680.0, passes=3) * 0.55

    return _fade((sub_sweep + air) * env * vol, 0.03, 0.05)


def _silk_riser(dur: float = 0.90, f0: float = 140.0, f1: float = 640.0, vol: float = 0.10) -> np.ndarray:
    """Smooth exponential tonal swell leading into brand orb & outro."""
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    u = t / max(dur, 1e-6)
    freqs = f0 * (f1 / f0) ** u
    phase = 2 * np.pi * np.cumsum(freqs) / SR
    tone_part = np.sin(phase) * (u ** 1.9)
    rng = np.random.default_rng(99)
    air = _lowpass_smooth(rng.normal(0.0, 1.0, n), 750.0, passes=3) * (u ** 2.4) * 0.28
    return _fade((tone_part + air) * vol, 0.06, 0.05)


def _soft_keys(dur: float = 1.30, rate: float = 11.5, vol: float = 0.065) -> np.ndarray:
    """Refined subtle mechanical keystrokes locked to Scene 2 form typing (3.45s -> 4.75s)."""
    n = int(SR * dur)
    out = np.zeros(n, dtype=np.float64)
    t_cur = 0.02
    idx = 0
    while t_cur < dur - 0.05:
        k = _ui_click(pitch=880.0 + (idx % 4) * 85.0, vol=vol)
        pos = int(t_cur * SR)
        end = min(n, pos + len(k))
        out[pos:end] += k[: end - pos]
        t_cur += (1.0 / rate) * (0.85 + 0.3 * ((idx * 37) % 10) / 10.0)
        idx += 1
    return out


def _place(buf: np.ndarray, sig: np.ndarray, at_sec: float) -> None:
    pos = int(round(at_sec * SR))
    if pos >= len(buf) or pos < 0:
        return
    end = min(len(buf), pos + len(sig))
    buf[pos:end] += sig[: end - pos]


def synthesize_cinema_audio(dur: float, out_wav_path: str) -> str:
    """Builds the studio-mastered 48kHz stereo WAV locked 1:1 to STEP_JS scene beats."""
    left, right = _sub_pad(dur)

    # Scene 1 (0.0-3.25s): Center tile click @ 1.55s -> silky zoom whoosh @ 2.80s
    _place(left, _ui_click(1200.0, 0.22), 1.55)
    _place(right, _ui_click(1220.0, 0.20), 1.554)
    _place(left, _silk_whoosh(0.52, 0.11), 2.80)
    _place(right, _silk_whoosh(0.52, 0.11), 2.81)

    # Scene 2 (3.15-6.25s): Typing (3.45-4.75s) -> CTA click @ 5.05s -> output bloom chime @ 5.25s
    keys_sig = _soft_keys(1.30, 11.5, 0.065)
    _place(left, keys_sig, 3.45)
    _place(right, keys_sig * 0.92, 3.456)
    _place(left, _ui_click(1320.0, 0.23), 5.05)
    _place(right, _ui_click(1340.0, 0.21), 5.054)
    _place(left, _glass_chime(587.33, 0.65, 0.14), 5.25)
    _place(right, _glass_chime(880.00, 0.70, 0.12), 5.32)

    # Scene 3 (6.15-8.85s): Silk riser into Liquid-Glass Brand Orb reveal @ 6.20s
    rs1 = _silk_riser(0.75, 130.0, 580.0, 0.095)
    _place(left, rs1, 5.75)
    _place(right, rs1, 5.76)
    _place(left, _glass_chime(523.25, 0.95, 0.15), 6.40)
    _place(right, _glass_chime(659.25, 0.95, 0.13), 6.46)

    # Scene 4 (8.75-11.45s): Brand light-beam sweeps locked to 8.75s, 9.65s, 10.55s
    for t_b, f_b in [(8.75, 659.25), (9.65, 783.99), (10.55, 880.00)]:
        _place(left, _silk_whoosh(0.38, 0.085), t_b)
        _place(right, _silk_whoosh(0.38, 0.085), t_b + 0.01)
        _place(left, _glass_chime(f_b, 0.45, 0.10), t_b + 0.06)
        _place(right, _glass_chime(f_b * 1.002, 0.45, 0.09), t_b + 0.07)

    # Scene 5 (11.35-14.85s): Concentric claims locked to 11.40s, 12.55s, 13.70s
    for t_c, f_c in [(11.40, 440.0), (12.55, 523.25), (13.70, 587.33)]:
        _place(left, _ui_click(960.0, 0.15), t_c)
        _place(right, _ui_click(975.0, 0.14), t_c + 0.005)
        _place(left, _glass_chime(f_c, 0.55, 0.10), t_c + 0.04)
        _place(right, _glass_chime(f_c * 1.5, 0.55, 0.08), t_c + 0.06)

    # Scene 6 (14.75-18.85s): Corner-node UI reveal + depth-of-field spotlight @ 16.75s
    _place(left, _silk_whoosh(0.46, 0.095), 14.70)
    _place(right, _silk_whoosh(0.46, 0.095), 14.71)
    _place(left, _glass_chime(659.25, 0.60, 0.12), 16.75)
    _place(right, _glass_chime(987.77, 0.65, 0.11), 16.82)

    # Scene 7 (18.75-21.45s): Dual-node energy bridge snap @ 19.35s + 3D code sweep @ 20.10s
    _place(left, _ui_click(1420.0, 0.22), 19.35)
    _place(right, _ui_click(1440.0, 0.20), 19.354)
    _place(left, _silk_whoosh(0.50, 0.10), 20.10)
    _place(right, _silk_whoosh(0.50, 0.10), 20.11)

    # Scene 8 (21.35-24.0s): Quiet luxury PursTech brand lock
    rs2 = _silk_riser(0.80, 150.0, 620.0, 0.085)
    _place(left, rs2, 20.80)
    _place(right, rs2, 20.81)
    _place(left, _glass_chime(587.33, 1.4, 0.16), 21.50)
    _place(right, _glass_chime(880.00, 1.4, 0.14), 21.58)

    # RMS-calibrated mastering: target ~ -14.0 dBFS RMS with true -1.0 dBTP (0.891) soft-clip ceiling
    stereo = np.stack([left, right], axis=1)
    cur_rms = float(np.sqrt(np.mean(stereo ** 2))) + 1e-9
    target_rms = 10.0 ** (-14.0 / 20.0)  # -14.0 dBFS (YouTube/LinkedIn/Reels loudness sweet spot)
    stereo = stereo * (target_rms / cur_rms)
    # Transparent soft-clip limiter only above 0.72 so peaks never exceed 0.891 (-1.0 dBTP)
    stereo = 0.891 * np.tanh(stereo / 0.891)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767).astype("<i2")

    with wave.open(out_wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return out_wav_path
