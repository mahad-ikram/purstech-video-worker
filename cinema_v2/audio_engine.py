#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Studio Audio Synthesizer (Pure NumPy -> 48kHz Stereo WAV)
Produces ElevenLabs-style quiet-luxury obsidian sound design:
  - Warm sub-bass pulse (73.4 Hz / 110 Hz) with breathing envelope
  - Stereo-detuned D-minor 9 atmospheric synth pad
  - Precision 2ms UI click/tap foley locked to exact STEP_JS beat timestamps
  - Silk-smooth exponential air risers & soft transition whooshes
  - True -1.0 dBTP warm tanh mastering limiter (~ -14 dBFS RMS, zero clipping)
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


def _lowpass_1pole(sig: np.ndarray, cutoff_hz: float) -> np.ndarray:
    """Fast vectorized smoothing filter for warm analog tone."""
    win = max(1, int(SR / max(cutoff_hz * 2.5, 40.0)))
    if win <= 1 or len(sig) <= win:
        return sig
    kernel = np.ones(win, dtype=np.float64) / win
    return np.convolve(sig, kernel, mode="same")


def _sub_pad(dur: float) -> tuple[np.ndarray, np.ndarray]:
    """Deep obsidian D-minor 9 pad + warm sub-bass heartbeat."""
    n = max(1, int(round(SR * dur)))
    t = np.linspace(0.0, dur, n, endpoint=False)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # Sub-bass anchor (D2=73.42Hz, A2=110Hz) with slow breathing LFO
    sub_lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.25 * t - 0.6)
    left += 0.14 * np.sin(2 * np.pi * 73.42 * t) * sub_lfo
    right += 0.14 * np.sin(2 * np.pi * 73.60 * t) * sub_lfo
    left += 0.06 * np.sin(2 * np.pi * 110.0 * t) * sub_lfo
    right += 0.06 * np.sin(2 * np.pi * 110.25 * t) * sub_lfo

    # Atmospheric Dm9 chord shimmer (D3, F3, A3, C4, E4)
    voicing = [(146.83, 0.045), (174.61, 0.032), (220.00, 0.036), (261.63, 0.025), (329.63, 0.020)]
    for idx, (freq, amp) in enumerate(voicing):
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * (0.09 + 0.02 * idx) * t + idx * 1.1)
        left += amp * np.sin(2 * np.pi * freq * t) * lfo
        right += amp * np.sin(2 * np.pi * (freq * 1.0032) * t + 0.3) * lfo

    return _fade(left, 0.35, 1.25), _fade(right, 0.35, 1.25)


def _ui_click(pitch: float = 1180.0, vol: float = 0.22) -> np.ndarray:
    """Crisp Apple-like tactile UI click (short transient + resonant body)."""
    n = int(SR * 0.045)
    t = np.linspace(0.0, 0.045, n, endpoint=False)
    body = np.sin(2 * np.pi * pitch * t * np.exp(-18 * t)) * np.exp(-65 * t)
    rng = np.random.default_rng(42)
    snap = _lowpass_1pole(rng.normal(0.0, 1.0, n), 3200.0) * np.exp(-260 * t) * 0.45
    return (body + snap) * vol


def _glass_chime(freq: float, dur: float = 0.65, vol: float = 0.14) -> np.ndarray:
    """Bell-like harmonic crystal chime for brand reveals & spotlight moments."""
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = (
        0.65 * np.sin(2 * np.pi * freq * t)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-5.0 * t)
        + 0.10 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-9.0 * t)
    )
    return sig * np.exp(-4.2 * t) * vol


def _air_whoosh(dur: float = 0.55, vol: float = 0.14) -> np.ndarray:
    """Soft filtered air sweep for camera zoom-throughs and scene cuts."""
    n = int(SR * dur)
    rng = np.random.default_rng(int(dur * 1000) + 7)
    noise = _lowpass_1pole(rng.normal(0.0, 1.0, n), 1400.0)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 1.6
    return noise * env * vol


def _silk_riser(dur: float = 0.95, f0: float = 140.0, f1: float = 720.0, vol: float = 0.11) -> np.ndarray:
    """Smooth exponential pitch + air swell leading into hero orb & outro."""
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    freqs = f0 * (f1 / f0) ** (t / dur)
    phase = 2 * np.pi * np.cumsum(freqs) / SR
    tone_part = np.sin(phase) * (t / dur) ** 1.8
    rng = np.random.default_rng(99)
    air = _lowpass_1pole(rng.normal(0.0, 1.0, n), 1800.0) * (t / dur) ** 2.2 * 0.35
    return _fade((tone_part + air) * vol, 0.05, 0.04)


def _soft_keys(dur: float = 1.30, rate: float = 11.5, vol: float = 0.09) -> np.ndarray:
    """Subtle mechanical keystrokes locked to Scene 2 form typing (3.45s -> 4.75s)."""
    n = int(SR * dur)
    out = np.zeros(n, dtype=np.float64)
    t_cur = 0.02
    idx = 0
    while t_cur < dur - 0.05:
        k = _ui_click(pitch=920.0 + (idx % 4) * 95.0, vol=vol)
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

    # Scene 1 (0.0-3.25s): Center tile click @ 1.55s -> zoom whoosh @ 2.80s
    _place(left, _ui_click(1240.0, 0.24), 1.55)
    _place(right, _ui_click(1260.0, 0.22), 1.554)
    _place(left, _air_whoosh(0.55, 0.14), 2.80)
    _place(right, _air_whoosh(0.55, 0.14), 2.81)

    # Scene 2 (3.15-6.25s): Typing (3.45-4.75s) -> CTA click @ 5.05s -> output bloom chime @ 5.25s
    keys_sig = _soft_keys(1.30, 11.5, 0.09)
    _place(left, keys_sig, 3.45)
    _place(right, keys_sig * 0.92, 3.456)
    _place(left, _ui_click(1380.0, 0.25), 5.05)
    _place(right, _ui_click(1400.0, 0.23), 5.054)
    _place(left, _glass_chime(587.33, 0.65, 0.14), 5.25)
    _place(right, _glass_chime(880.00, 0.70, 0.12), 5.32)

    # Scene 3 (6.15-8.85s): Silk riser into Conic Orb reveal @ 6.20s
    rs1 = _silk_riser(0.75, 130.0, 620.0, 0.10)
    _place(left, rs1, 5.75)
    _place(right, rs1, 5.76)
    _place(left, _glass_chime(523.25, 0.95, 0.15), 6.40)
    _place(right, _glass_chime(659.25, 0.95, 0.13), 6.46)

    # Scene 4 (8.75-11.45s): Cyan light-beam sweeps locked to 8.75s, 9.65s, 10.55s
    for t_b, f_b in [(8.75, 659.25), (9.65, 783.99), (10.55, 880.00)]:
        _place(left, _air_whoosh(0.40, 0.10), t_b)
        _place(right, _air_whoosh(0.40, 0.10), t_b + 0.01)
        _place(left, _glass_chime(f_b, 0.45, 0.10), t_b + 0.06)
        _place(right, _glass_chime(f_b * 1.002, 0.45, 0.09), t_b + 0.07)

    # Scene 5 (11.35-14.85s): Concentric claims locked to 11.40s, 12.55s, 13.70s
    for t_c, f_c in [(11.40, 440.0), (12.55, 523.25), (13.70, 587.33)]:
        _place(left, _ui_click(980.0, 0.15), t_c)
        _place(right, _ui_click(995.0, 0.14), t_c + 0.005)
        _place(left, _glass_chime(f_c, 0.55, 0.10), t_c + 0.04)
        _place(right, _glass_chime(f_c * 1.5, 0.55, 0.08), t_c + 0.06)

    # Scene 6 (14.75-18.85s): Corner-node UI reveal + depth-of-field spotlight @ 16.75s
    _place(left, _air_whoosh(0.48, 0.12), 14.70)
    _place(right, _air_whoosh(0.48, 0.12), 14.71)
    _place(left, _glass_chime(659.25, 0.60, 0.12), 16.75)
    _place(right, _glass_chime(987.77, 0.65, 0.11), 16.82)

    # Scene 7 (18.75-21.45s): Dual-node energy bridge snap @ 19.35s + 3D code sweep @ 20.10s
    _place(left, _ui_click(1480.0, 0.24), 19.35)
    _place(right, _ui_click(1500.0, 0.22), 19.354)
    _place(left, _air_whoosh(0.55, 0.13), 20.10)
    _place(right, _air_whoosh(0.55, 0.13), 20.11)

    # Scene 8 (21.35-24.0s): Quiet luxury outro brand lock
    rs2 = _silk_riser(0.80, 150.0, 680.0, 0.09)
    _place(left, rs2, 20.80)
    _place(right, rs2, 20.81)
    _place(left, _glass_chime(587.33, 1.4, 0.16), 21.50)
    _place(right, _glass_chime(880.00, 1.4, 0.14), 21.58)

    # Warm soft-clip saturation followed by exact -1.0 dBTP (0.891) peak ceiling normalization
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    sat_l = np.tanh((left / peak) * 1.25)
    sat_r = np.tanh((right / peak) * 1.25)
    sat_peak = max(float(np.max(np.abs(sat_l))), float(np.max(np.abs(sat_r))), 1e-6)
    target_ceiling = 0.891  # -1.0 dBTP
    stereo = np.stack([sat_l * (target_ceiling / sat_peak), sat_r * (target_ceiling / sat_peak)], axis=1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767).astype("<i2")

    with wave.open(out_wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return out_wav_path
