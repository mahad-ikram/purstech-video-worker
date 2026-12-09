#!/usr/bin/env python3
"""
PursTech Cinema Engine v2 — Multi-Key Studio Audio Synthesizer (48kHz Stereo WAV)
Supports 3 anti-repetition musical keys (dm9_obsidian, am9_midnight, fm9_kinetic),
dynamic arc-aware SFX scheduling, silky 3-pass lowpassed sub-air whooshes, and
broadcast-calibrated -14 dBFS RMS mastering with -1.0 dBTP peak ceiling.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import numpy as np

SR = 48000

MOOD_PALETTES = {
    "dm9_obsidian": {
        "sub": (73.42, 110.0),
        "pad": [(146.83, 0.036), (174.61, 0.026), (220.00, 0.028), (261.63, 0.020), (329.63, 0.016)],
        "chimes": (523.25, 587.33, 659.25, 783.99, 880.00),
    },
    "am9_midnight": {
        "sub": (55.00, 82.41),
        "pad": [(110.00, 0.036), (130.81, 0.026), (164.81, 0.028), (196.00, 0.020), (246.94, 0.016)],
        "chimes": (440.00, 523.25, 659.25, 783.99, 987.77),
    },
    "fm9_kinetic": {
        "sub": (87.31, 130.81),
        "pad": [(174.61, 0.034), (207.65, 0.024), (261.63, 0.026), (311.13, 0.019), (392.00, 0.015)],
        "chimes": (523.25, 622.25, 698.46, 783.99, 932.33),
    },
}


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
    win = max(1, int(SR / max(cutoff_hz * 2.4, 40.0)))
    if win <= 1 or len(sig) <= win:
        return sig
    kernel = np.ones(win, dtype=np.float64) / win
    out = sig
    for _ in range(passes):
        out = np.convolve(out, kernel, mode="same")
    return out


def _sub_pad(dur: float, mood: str) -> tuple[np.ndarray, np.ndarray]:
    pal = MOOD_PALETTES.get(mood, MOOD_PALETTES["dm9_obsidian"])
    n = max(1, int(round(SR * dur)))
    t = np.linspace(0.0, dur, n, endpoint=False)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    f1, f2 = pal["sub"]
    sub_lfo = 0.84 + 0.16 * np.sin(2 * np.pi * 0.22 * t - 0.5)
    left += 0.11 * np.sin(2 * np.pi * f1 * t) * sub_lfo
    right += 0.11 * np.sin(2 * np.pi * (f1 * 1.0024) * t) * sub_lfo
    left += 0.045 * np.sin(2 * np.pi * f2 * t) * sub_lfo
    right += 0.045 * np.sin(2 * np.pi * (f2 * 1.0022) * t) * sub_lfo

    for idx, (freq, amp) in enumerate(pal["pad"]):
        lfo = 0.72 + 0.28 * np.sin(2 * np.pi * (0.09 + 0.02 * idx) * t + idx * 1.1)
        left += amp * np.sin(2 * np.pi * freq * t) * lfo
        right += amp * np.sin(2 * np.pi * (freq * 1.0032) * t + 0.3) * lfo

    return _fade(left, 0.35, 1.25), _fade(right, 0.35, 1.25)


def _ui_click(pitch: float = 1180.0, vol: float = 0.19) -> np.ndarray:
    n = int(SR * 0.040)
    t = np.linspace(0.0, 0.040, n, endpoint=False)
    body = np.sin(2 * np.pi * pitch * t * np.exp(-20 * t)) * np.exp(-75 * t)
    rng = np.random.default_rng(42)
    snap = _lowpass_smooth(rng.normal(0.0, 1.0, n), 2200.0, passes=2) * np.exp(-280 * t) * 0.32
    return (body + snap) * vol


def _glass_chime(freq: float, dur: float = 0.65, vol: float = 0.13) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = (
        0.68 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-5.5 * t)
        + 0.08 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-10.0 * t)
    )
    return sig * np.exp(-4.4 * t) * vol


def _silk_whoosh(dur: float = 0.52, vol: float = 0.11) -> np.ndarray:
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



def _synthesize_voiceover_mono(
    script: str,
    voice_id: str,
    max_dur: float,
) -> np.ndarray | None:
    """
    Synthesizes an energetic neural voiceover via edge-tts ($0.00/mo) and decodes to 48kHz mono float64.
    Automatically applies a gentle tempo fit if narration exceeds max_dur, and falls back to None gracefully.
    """
    clean = " ".join(str(script or "").split()).strip()
    if not clean or not voice_id or voice_id == "none":
        return None
    if not shutil.which("ffmpeg"):
        return None

    with tempfile.TemporaryDirectory(prefix="cv2_vo_") as td:
        mp3_path = os.path.join(td, "vo.mp3")
        raw_wav = os.path.join(td, "vo_raw.wav")
        fit_wav = os.path.join(td, "vo_fit.wav")

        cmd = [
            sys.executable, "-m", "edge_tts",
            f"--voice={voice_id}",
            "--rate=+6%",
            f"--text={clean}",
            f"--write-media={mp3_path}",
        ]
        ok_tts = False
        last_err = ""
        for attempt in range(2):
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
                if res.returncode == 0 and os.path.exists(mp3_path) and os.path.getsize(mp3_path) >= 512:
                    ok_tts = True
                    break
                last_err = res.stderr.strip()[:120]
            except Exception as exc:
                last_err = str(exc)[:120]
            if attempt == 0:
                time.sleep(1.5)
        if not ok_tts:
            print(f"[WARN] edge-tts failed after 2 attempts ({last_err}); falling back to music-only.", flush=True)
            return None

        dec = subprocess.run(
            [
                "ffmpeg", "-y", "-i", mp3_path,
                "-af", "highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.0,acompressor=threshold=-18dB:ratio=3:attack=8:release=120",
                "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", raw_wav,
            ],
            capture_output=True, text=True, timeout=30,
        )
        if dec.returncode != 0 or not os.path.exists(raw_wav):
            return None

        with wave.open(raw_wav, "rb") as wf:
            vo_dur = wf.getnframes() / float(SR)

        use_wav = raw_wav
        if vo_dur > max_dur and max_dur > 4.0:
            tempo = min(1.32, max(1.0, vo_dur / max_dur))
            fit = subprocess.run(
                [
                    "ffmpeg", "-y", "-i", raw_wav,
                    "-af", f"atempo={tempo:.4f}",
                    "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", fit_wav,
                ],
                capture_output=True, text=True, timeout=30,
            )
            if fit.returncode == 0 and os.path.exists(fit_wav):
                use_wav = fit_wav

        with wave.open(use_wav, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
        if arr.size < SR // 4:
            return None
        active_mask = np.abs(arr) > 0.015
        v_rms = float(np.sqrt(np.mean(arr[active_mask] ** 2))) if np.any(active_mask) else float(np.sqrt(np.mean(arr ** 2)))
        if v_rms > 1e-6:
            arr = arr * ((10.0 ** (-14.0 / 20.0)) / v_rms)
        fi = min(int(0.015 * SR), arr.size // 4)
        fo = min(int(0.060 * SR), arr.size // 4)
        if fi > 1:
            arr[:fi] *= np.linspace(0.0, 1.0, fi)
        if fo > 1:
            arr[-fo:] *= np.linspace(1.0, 0.0, fo)
        return np.clip(arr, -0.92, 0.92)


def _apply_sidechain_voiceover(
    stereo: np.ndarray,
    vo_mono: np.ndarray,
    start_sec: float = 0.25,
) -> np.ndarray:
    """Smoothly ducks music bed by ~10 dB whenever narrator speaks, then swells back cleanly."""
    n = stereo.shape[0]
    vo_full = np.zeros(n, dtype=np.float64)
    start_i = max(0, int(start_sec * SR))
    avail = max(0, n - start_i)
    length = min(avail, vo_mono.shape[0])
    if length <= 0:
        return stereo
    seg = vo_mono[:length].copy()
    if length < vo_mono.shape[0]:
        tf = min(int(0.080 * SR), length // 4)
        if tf > 1:
            seg[-tf:] *= np.linspace(1.0, 0.0, tf)
    vo_full[start_i:start_i + length] = seg

    blk = int(0.020 * SR)
    n_blk = (n + blk - 1) // blk
    padded = np.pad(vo_full, (0, n_blk * blk - n))
    blk_rms = np.sqrt(np.mean(padded.reshape(n_blk, blk) ** 2, axis=1))
    speech_prob = np.clip((blk_rms - 0.012) / 0.045, 0.0, 1.0)

    env = np.zeros(n_blk, dtype=np.float64)
    cur = 0.0
    for i in range(n_blk):
        target = float(speech_prob[i])
        coeff = 0.65 if target > cur else 0.12
        cur += (target - cur) * coeff
        env[i] = cur

    gain_blk = 1.0 - 0.70 * env
    gain = np.repeat(gain_blk, blk)[:n]

    ducked = stereo * gain[:, None]
    mixed = np.empty_like(stereo)
    mixed[:, 0] = ducked[:, 0] + vo_full * 0.98
    mixed[:, 1] = ducked[:, 1] + vo_full * 0.98
    return mixed


def synthesize_cinema_audio(
    dur: float,
    out_wav_path: str,
    audio_mood: str = "dm9_obsidian",
    scene_windows: dict[str, tuple[float, float]] | None = None,
    voiceover_script: str = "",
    voice_id: str = "none",
) -> str:
    """Builds the studio-mastered 48kHz stereo WAV locked to the active arc's scene windows."""
    pal = MOOD_PALETTES.get(audio_mood, MOOD_PALETTES["dm9_obsidian"])
    c0, c1, c2, c3, c4 = pal["chimes"]
    left, right = _sub_pad(dur, audio_mood)

    w = scene_windows or {
        "s1": (0.0, 3.25),
        "s2": (3.15, 6.25),
        "s3": (6.15, 8.85),
        "s4": (8.75, 11.45),
        "s5": (11.35, 14.85),
        "s6": (14.75, 18.85),
        "s7": (18.75, 21.45),
        "s8": (21.35, 24.50),
    }

    # Scene 1: Grid click + zoom whoosh
    if "s1" in w:
        st, en = w["s1"]
        _place(left, _ui_click(1200.0, 0.22), st + 1.55)
        _place(right, _ui_click(1220.0, 0.20), st + 1.554)
        _place(left, _silk_whoosh(0.52, 0.11), max(0.0, en - 0.45))
        _place(right, _silk_whoosh(0.52, 0.11), max(0.0, en - 0.44))

    # Scene 2: Form typing + CTA click + output chime
    if "s2" in w:
        st, _ = w["s2"]
        keys_sig = _soft_keys(1.30, 11.5, 0.065)
        _place(left, keys_sig, st + 0.30)
        _place(right, keys_sig * 0.92, st + 0.306)
        _place(left, _ui_click(1320.0, 0.23), st + 1.90)
        _place(right, _ui_click(1340.0, 0.21), st + 1.904)
        _place(left, _glass_chime(c1, 0.65, 0.14), st + 2.10)
        _place(right, _glass_chime(c4, 0.70, 0.12), st + 2.17)

    # Scene 3: Brand orb riser + chime
    if "s3" in w:
        st, _ = w["s3"]
        rs1 = _silk_riser(0.75, 130.0, 580.0, 0.095)
        _place(left, rs1, max(0.0, st - 0.40))
        _place(right, rs1, max(0.0, st - 0.39))
        _place(left, _glass_chime(c0, 0.95, 0.15), st + 0.25)
        _place(right, _glass_chime(c2, 0.95, 0.13), st + 0.31)

    # Scene 4: 3 Light-beam sweeps
    if "s4" in w:
        st, en = w["s4"]
        seg_d = max(0.6, (en - st) / 3.0)
        for idx, fb in enumerate((c2, c3, c4)):
            tb = st + idx * seg_d
            _place(left, _silk_whoosh(0.38, 0.085), tb)
            _place(right, _silk_whoosh(0.38, 0.085), tb + 0.01)
            _place(left, _glass_chime(fb, 0.45, 0.10), tb + 0.06)
            _place(right, _glass_chime(fb * 1.002, 0.45, 0.09), tb + 0.07)

    # Scene 5: 3 Concentric contour claims
    if "s5" in w:
        st, en = w["s5"]
        seg_d = max(0.7, (en - st) / 3.0)
        for idx, fc in enumerate((c0, c1, c2)):
            tc = st + idx * seg_d + 0.05
            _place(left, _ui_click(960.0, 0.15), tc)
            _place(right, _ui_click(975.0, 0.14), tc + 0.005)
            _place(left, _glass_chime(fc, 0.55, 0.10), tc + 0.04)
            _place(right, _glass_chime(fc * 1.5, 0.55, 0.08), tc + 0.06)

    # Scene 6: Corner-node UI + spotlight chime
    if "s6" in w:
        st, _ = w["s6"]
        _place(left, _silk_whoosh(0.46, 0.095), max(0.0, st - 0.05))
        _place(right, _silk_whoosh(0.46, 0.095), max(0.0, st - 0.04))
        _place(left, _glass_chime(c2, 0.60, 0.12), st + 2.00)
        _place(right, _glass_chime(c4, 0.65, 0.11), st + 2.07)

    # Scene 7: Dual-node bridge snap + code horizon whoosh
    if "s7" in w:
        st, _ = w["s7"]
        _place(left, _ui_click(1420.0, 0.22), st + 0.60)
        _place(right, _ui_click(1440.0, 0.20), st + 0.604)
        _place(left, _silk_whoosh(0.50, 0.10), st + 1.35)
        _place(right, _silk_whoosh(0.50, 0.10), st + 1.36)

    # Scene 8: Outro brand lock
    if "s8" in w:
        st, _ = w["s8"]
        rs2 = _silk_riser(0.80, 150.0, 620.0, 0.085)
        _place(left, rs2, max(0.0, st - 0.55))
        _place(right, rs2, max(0.0, st - 0.54))
        _place(left, _glass_chime(c1, 1.4, 0.16), st + 0.15)
        _place(right, _glass_chime(c4, 1.4, 0.14), st + 0.23)

    # RMS-calibrated mastering (~ -14.0 dBFS music bed, sidechain-ducked if voiceover active)
    stereo = np.stack([left, right], axis=1)
    cur_rms = float(np.sqrt(np.mean(stereo ** 2))) + 1e-9
    target_rms = 10.0 ** (-14.0 / 20.0)
    stereo = stereo * (target_rms / cur_rms)

    if voiceover_script and voice_id and voice_id != "none":
        vo_mono = _synthesize_voiceover_mono(voiceover_script, voice_id, max_dur=max(6.0, dur - 1.6))
        if vo_mono is not None:
            # Keep music bed at -15.5 dBFS (-1.5 dB below voice) so outro never jumps louder than narrator
            bed_scale = 10.0 ** (-1.5 / 20.0)
            stereo = _apply_sidechain_voiceover(stereo * bed_scale, vo_mono, start_sec=0.25)
    stereo = 0.891 * np.tanh(stereo / 0.891)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767).astype("<i2")

    with wave.open(out_wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return out_wav_path
