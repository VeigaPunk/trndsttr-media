#!/usr/bin/env python3
"""Local, deterministic synthesis of the lunar-spellcast cue SFX + ambient drone bed.

All sounds are procedurally generated (sine/FM-style sweeps, band-limited noise,
gated glitch blips); no external or copyrighted samples are used.
Output: 48 kHz stereo 16-bit PCM WAV, per-cue peaks normalized to -2.0 dBFS,
ambient drone peak normalized to -30.0 dBFS. Usage: python3 make_sfx.py OUT_DIR
"""
from __future__ import annotations

import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
CUE_PEAK_DB = -2.0
BED_PEAK_DB = -30.0

# name -> exact duration (seconds); durations match the output-timeline cue design.
CUES: dict[str, float] = {
    "cue-0923-lunar-spell-cast": 2.0,
    "cue-1017-allience-approval": 1.4,
    "cue-1100-lunar-spell-cast-2": 2.0,
    "cue-1114-chidori-edit": 1.6,
    "mark-1124": 0.5,
    "cue-1256-lunar-spell-cast-3": 1.8,
    "mark-1301": 0.4,
    "cue-1333-cockblock-evidence": 1.2,
    "cue-1506-blame-lag": 1.3,
    "mark-1510-end": 1.6,
}


def db_to_amp(db: float) -> float:
    return 10.0 ** (db / 20.0)


def add(buf: np.ndarray, sig: np.ndarray, start: float = 0.0) -> None:
    """Add stereo sig into buf at start seconds (clipped to buffer bounds)."""
    i0 = max(0, int(round(start * SR)))
    if i0 >= len(buf):
        return
    n = min(len(buf) - i0, len(sig))
    if n > 0:
        buf[i0:i0 + n] += sig[:n]


def tone(dur: float, f0: float, f1: float, amp: float, *, attack: float = 0.005,
         release: float = 0.08, decay: float = 2.5, harmonics: tuple[tuple[float, float], ...] = ((1.0, 1.0),),
         pan: float = 0.0, vibrato: float = 0.0, vibrato_rate: float = 5.5,
         curve: str = "exp", swell: bool = False) -> np.ndarray:
    """Swept harmonic tone with attack/release envelope, exponential decay and pan."""
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur
    if curve == "exp" and f0 > 0 and f1 > 0:
        f = f0 * (f1 / f0) ** u
    else:
        f = f0 + (f1 - f0) * u
    if vibrato:
        f = f * (1.0 + vibrato * np.sin(2.0 * np.pi * vibrato_rate * t))
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    sig = np.zeros(n, dtype=np.float64)
    for h, g in harmonics:
        sig += np.sin(phase * h) * g
    if attack > 0:
        a = np.minimum(1.0, t / attack)
    else:
        a = np.ones(n)
    if release > 0:
        r = np.clip((dur - t) / release, 0.0, 1.0)
    else:
        r = np.ones(n)
    if swell:
        # reverse-swell: rise to 1 at (dur - release), sharp drop over release
        rise_end = max(1e-4, dur - release)
        a = np.clip(t / rise_end, 0.0, 1.0) ** 2.2
        r = np.clip((dur - t) / release, 0.0, 1.0) if release > 0 else 1.0
        env = a * r
    else:
        env = a * r * np.exp(-decay * t)
    sig *= amp * env
    s = math.pi / 4.0 * (pan + 1.0)
    out = np.empty((n, 2), dtype=np.float64)
    out[:, 0] = sig * math.cos(s)
    out[:, 1] = sig * math.sin(s)
    return out


def band_noise(dur: float, lo: float, hi: float, rms: float, *, attack: float = 0.002,
               release: float = 0.05, decay: float = 4.0, pan: float = 0.0,
               seed: int = 1, swell: bool = False, env_shape: str = "decay") -> np.ndarray:
    """FFT band-limited noise burst with envelope, panned."""
    n = max(1, int(round(dur * SR)))
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    width = max(20.0, 0.15 * (hi - lo))
    lo_edge = np.clip((freqs - (lo - width)) / width, 0.0, 1.0)
    hi_edge = np.clip(((hi + width) - freqs) / width, 0.0, 1.0)
    mask = (lo_edge ** 2) * (hi_edge ** 2)
    y = np.fft.irfft(spec * mask, n)
    r = np.sqrt(np.mean(y ** 2)) + 1e-12
    y /= r
    t = np.arange(n, dtype=np.float64) / SR
    if env_shape == "swell":
        rise_end = max(1e-4, dur - release)
        env = (np.clip(t / rise_end, 0.0, 1.0) ** 2.2) * np.clip((dur - t) / release, 0.0, 1.0)
    else:
        a = np.minimum(1.0, t / attack) if attack > 0 else 1.0
        rel = np.clip((dur - t) / release, 0.0, 1.0) if release > 0 else 1.0
        env = a * rel * (np.exp(-decay * t) if not swell else 1.0)
    y *= rms * env
    s = math.pi / 4.0 * (pan + 1.0)
    out = np.empty((n, 2), dtype=np.float64)
    out[:, 0] = y * math.cos(s)
    out[:, 1] = y * math.sin(s)
    return out


def echo(buf: np.ndarray, delay: float, gain: float, taps: int = 2) -> np.ndarray:
    """Damped multi-tap echo (returns new buffer)."""
    out = buf.copy()
    n = len(buf)
    d = int(round(delay * SR))
    for k in range(1, taps + 1):
        shift = d * k
        if shift >= n:
            break
        out[shift:] += buf[:n - shift] * (gain ** k)
    return out


def finish(buf: np.ndarray, dur: float, peak_db: float) -> np.ndarray:
    """Trim/pad to exact dur, micro-fade ends, normalize sample peak to peak_db."""
    n = int(round(dur * SR))
    out = np.zeros((n, 2), dtype=np.float64)
    m = min(n, len(buf))
    out[:m] = buf[:m]
    # 8 ms cosine fade-in and 30 ms cosine fade-out guarantee click-free boundaries
    fi = int(0.008 * SR)
    fo = int(0.030 * SR)
    if m > fi + fo:
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fi) / fi)
        out[:fi] *= ramp[:, None]
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fo)[::-1] / fo)
        out[-fo:] *= ramp[:, None]
    peak = float(np.max(np.abs(out)))
    if peak > 0:
        out *= db_to_amp(peak_db) / peak
    return out


def write_wav(path: Path, buf: np.ndarray) -> None:
    pcm = np.clip(np.round(buf * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- cue builders

def build_cue_0923() -> np.ndarray:
    """0.000s lunar spell cast: lunar shimmer + deep magical thump (2.0s)."""
    b = np.zeros((int(2.0 * SR), 2))
    add(b, tone(0.95, 86.0, 43.0, 0.62, attack=0.004, release=0.25, decay=3.8,
                harmonics=((1, 1), (2, 0.24), (3, 0.08))), 0.0)
    add(b, tone(1.65, 160.0, 620.0, 0.20, attack=0.08, release=0.35, decay=1.0,
                harmonics=((1, 1), (2, 0.35), (3, 0.12)), vibrato=0.006), 0.04)
    add(b, tone(0.9, 1046.5, 1046.5, 0.07, attack=0.002, release=0.25, decay=3.5,
                harmonics=((1, 1), (2, 0.25)), pan=0.15), 0.03)
    add(b, band_noise(1.55, 3500, 9000, 0.065, attack=0.10, release=0.35, decay=1.6,
                      pan=-0.15, seed=101), 0.05)
    rng = np.random.default_rng(102)
    for k in range(12):
        st = 0.10 + 0.115 * k + rng.uniform(-0.02, 0.02)
        f = 1450.0 + 160.0 * k + rng.uniform(-80, 80)
        add(b, tone(0.22, f, f * 1.04, 0.055, attack=0.002, release=0.04, decay=12.0,
                    pan=float(rng.uniform(-0.65, 0.65))), st)
    b = echo(b, 0.11, 0.22, taps=2)
    return finish(b, 2.0, CUE_PEAK_DB)


def build_cue_1017() -> np.ndarray:
    """54.000s allience approval: ceremonial chimes + approval stamp (1.4s)."""
    b = np.zeros((int(1.4 * SR), 2))
    add(b, tone(1.30, 110.0, 110.0, 0.16, attack=0.01, release=0.25, decay=2.0,
                harmonics=((1, 1), (2, 0.3), (3, 0.1))), 0.0)
    # warm open-fifth pad under the chimes (A3 + E4)
    add(b, tone(1.18, 220.0, 220.0, 0.10, attack=0.04, release=0.30, decay=1.3,
                harmonics=((1, 1), (2, 0.25)), pan=-0.2), 0.0)
    add(b, tone(1.18, 329.63, 329.63, 0.085, attack=0.05, release=0.30, decay=1.3,
                harmonics=((1, 1), (2, 0.2)), pan=0.2), 0.04)
    # ceremonial bell triad E5-A5-E6 with inharmonic bell partials
    for idx, (st, f) in enumerate(((0.0, 659.25), (0.10, 880.0), (0.20, 1318.51))):
        add(b, tone(0.85, f, f, 0.26, attack=0.002, release=0.15, decay=3.0,
                    harmonics=((1, 1), (2, 0.32), (3, 0.12), (4.2, 0.06)),
                    pan=-0.3 + 0.3 * idx), st)
    # approval stamp: low thump + damped thud + tiny paper click
    add(b, tone(0.55, 78.0, 50.0, 0.34, attack=0.003, release=0.12, decay=5.0,
                harmonics=((1, 1), (2, 0.2))), 0.30)
    add(b, band_noise(0.22, 60, 600, 0.15, attack=0.002, release=0.06, decay=11.0,
                      seed=201), 0.31)
    add(b, band_noise(0.03, 1500, 5000, 0.10, attack=0.001, release=0.01, decay=18.0,
                      seed=202, pan=0.1), 0.30)
    b = echo(b, 0.13, 0.16, taps=2)
    return finish(b, 1.4, CUE_PEAK_DB)


def build_cue_1100() -> np.ndarray:
    """97.000s lunar spell cast 2: brighter ascending lunar shimmer (2.0s)."""
    b = np.zeros((int(2.0 * SR), 2))
    add(b, tone(0.80, 98.0, 48.0, 0.55, attack=0.004, release=0.20, decay=4.2,
                harmonics=((1, 1), (2, 0.2))), 0.0)
    add(b, tone(1.60, 260.0, 1180.0, 0.22, attack=0.07, release=0.30, decay=1.0,
                harmonics=((1, 1), (2, 0.42), (3, 0.18)), vibrato=0.004), 0.03)
    add(b, tone(1.25, 900.0, 2400.0, 0.075, attack=0.12, release=0.32, decay=2.0,
                harmonics=((1, 1), (2, 0.22)), pan=0.1), 0.25)
    add(b, band_noise(1.40, 4500, 11000, 0.085, attack=0.10, release=0.32, decay=2.2,
                      pan=-0.1, seed=301), 0.15)
    rng = np.random.default_rng(302)
    for k in range(14):
        st = 0.08 + 0.095 * k + rng.uniform(-0.018, 0.018)
        f = 1800.0 + 160.0 * k + rng.uniform(-70, 70)
        add(b, tone(0.18, f, f * 1.06, 0.052, attack=0.002, release=0.03, decay=14.0,
                    pan=float(rng.uniform(-0.7, 0.7))), st)
    add(b, tone(0.85, 1567.98, 1567.98, 0.06, attack=0.003, release=0.25, decay=4.0,
                harmonics=((1, 1), (2, 0.2)), pan=-0.2), 0.55)
    b = echo(b, 0.10, 0.20, taps=2)
    return finish(b, 2.0, CUE_PEAK_DB)


def build_cue_1114() -> np.ndarray:
    """111.000s chidori edit: electric crackle + short digital glitch/error zip (1.6s)."""
    b = np.zeros((int(1.6 * SR), 2))
    rng = np.random.default_rng(401)
    # electric crackle sparks (high band noise + saw-like zap)
    for k in range(10):
        st = 0.02 + 0.105 * k + float(rng.uniform(-0.015, 0.015))
        pan = -0.5 if k % 2 == 0 else 0.5
        add(b, band_noise(0.075, 2500, 12000, 0.22, attack=0.001, release=0.015,
                          decay=8.0, pan=pan, seed=400 + k), st)
        add(b, tone(0.07, 520.0 + 60.0 * k, 320.0 - 20.0 * k, 0.24, attack=0.001,
                    release=0.015, decay=7.0,
                    harmonics=((1, 0.5), (3, 0.35), (5, 0.15), (7, 0.08)), pan=pan), st)
    # electric hum with jitter
    add(b, tone(1.15, 220.0, 220.0, 0.13, attack=0.01, release=0.28, decay=2.2,
                harmonics=((1, 0.6), (2, 0.25), (3, 0.15)), vibrato=0.01, vibrato_rate=12.0), 0.0)
    # downward zip
    add(b, tone(0.80, 1800.0, 160.0, 0.26, attack=0.01, release=0.16, decay=2.0,
                harmonics=((1, 1), (2, 0.35), (3, 0.2)), pan=-0.1), 0.52)
    # short digital glitch/error blips (stepped square-ish chirps)
    for st, f, pan in ((0.74, 1760.0, -0.35), (0.81, 1320.0, 0.35), (0.88, 2200.0, -0.2),
                       (0.95, 880.0, 0.2), (1.03, 1100.0, 0.0)):
        add(b, tone(0.055, f, f * 0.94, 0.15, attack=0.001, release=0.007, decay=3.5,
                    harmonics=((1, 1), (3, 0.33), (5, 0.2), (7, 0.14)), pan=pan, curve="lin"), st)
    # tail low noise
    add(b, band_noise(0.32, 100, 900, 0.20, attack=0.002, release=0.05, decay=9.0,
                      seed=402), 1.25)
    b = echo(b, 0.07, 0.15, taps=2)
    return finish(b, 1.6, CUE_PEAK_DB)


def build_mark_1124() -> np.ndarray:
    """121.000s marker: soft whoosh + pencil tick (0.5s, subtle via manifest gain)."""
    b = np.zeros((int(0.5 * SR), 2))
    add(b, band_noise(0.42, 400, 2200, 0.30, attack=0.12, release=0.22, decay=0.0,
                      pan=-0.2, seed=111, env_shape="swell"), 0.02)
    add(b, band_noise(0.35, 1200, 4500, 0.14, attack=0.10, release=0.18, decay=0.0,
                      pan=0.2, seed=112, env_shape="swell"), 0.06)
    add(b, tone(0.10, 2600.0, 1900.0, 0.28, attack=0.002, release=0.03, decay=14.0,
                harmonics=((1, 1), (2.2, 0.15))), 0.05)
    add(b, band_noise(0.025, 2000, 6000, 0.12, attack=0.001, release=0.01, decay=18.0,
                      seed=113), 0.05)
    add(b, tone(0.32, 523.25, 523.25, 0.10, attack=0.004, release=0.10, decay=8.0,
                harmonics=((1, 1), (2, 0.15)), pan=0.1), 0.10)
    b = echo(b, 0.06, 0.10, taps=1)
    return finish(b, 0.5, CUE_PEAK_DB)


def build_cue_1256() -> np.ndarray:
    """213.000s lunar spell cast 3: compact lunar shimmer swell + impact (1.8s)."""
    b = np.zeros((int(1.8 * SR), 2))
    # 0.42s reverse swell into impact
    add(b, band_noise(0.42, 800, 7000, 0.15, attack=0.0, release=0.025, decay=0.0,
                      pan=0.0, seed=501, env_shape="swell"), 0.0)
    add(b, tone(0.42, 110.0, 440.0, 0.20, attack=0.0, release=0.03, decay=0.0,
                harmonics=((1, 1), (2, 0.3), (3, 0.1)), swell=True), 0.0)
    # impact at 0.42s
    add(b, tone(0.95, 92.0, 44.0, 0.62, attack=0.003, release=0.25, decay=4.0,
                harmonics=((1, 1), (2, 0.24), (3, 0.08))), 0.42)
    add(b, band_noise(0.40, 60, 700, 0.18, attack=0.002, release=0.10, decay=10.0,
                      seed=502), 0.42)
    # low lunar chord 110 + 220 + 330 Hz
    for f, amp, pan in ((110.0, 0.17, 0.0), (220.0, 0.14, -0.15), (330.0, 0.11, 0.15)):
        add(b, tone(1.20, f, f, amp, attack=0.006, release=0.35, decay=1.7,
                    harmonics=((1, 1), (2, 0.22), (3, 0.06)), pan=pan), 0.42)
    add(b, tone(1.20, 230.0, 1040.0, 0.17, attack=0.08, release=0.35, decay=1.1,
                harmonics=((1, 1), (2, 0.38), (3, 0.14)), vibrato=0.005), 0.03)
    add(b, tone(0.85, 1318.51, 1318.51, 0.085, attack=0.003, release=0.28, decay=4.0,
                harmonics=((1, 1), (2, 0.22)), pan=0.25), 0.64)
    add(b, band_noise(0.6, 3500, 9000, 0.065, attack=0.02, release=0.25, decay=5.0,
                      pan=-0.15, seed=503), 0.42)
    rng = np.random.default_rng(504)
    for k in range(8):
        st = 0.06 + 0.11 * k + rng.uniform(-0.015, 0.015)
        f = 1900.0 + 130.0 * k + rng.uniform(-70, 70)
        add(b, tone(0.20, f, f * 1.03, 0.05, attack=0.002, release=0.035, decay=13.0,
                    pan=float(rng.uniform(-0.6, 0.6))), st)
    b = echo(b, 0.12, 0.20, taps=2)
    return finish(b, 1.8, CUE_PEAK_DB)


def build_mark_1301() -> np.ndarray:
    """218.000s marker: UI tick (0.4s, subtle via manifest gain)."""
    b = np.zeros((int(0.4 * SR), 2))
    for st, pan in ((0.02, -0.15), (0.10, 0.15)):
        add(b, band_noise(0.018, 1800, 6500, 0.38, attack=0.001, release=0.008,
                          decay=16.0, pan=pan, seed=1301 + int(st * 100)), st)
        add(b, tone(0.022, 1800.0, 1800.0, 0.32, attack=0.001, release=0.008,
                    decay=14.0, harmonics=((1, 1), (2, 0.2)), pan=pan), st)
    add(b, tone(0.28, 659.25, 659.25, 0.25, attack=0.002, release=0.09, decay=6.5,
                harmonics=((1, 1), (2, 0.25)), pan=0.05), 0.10)
    return finish(b, 0.4, CUE_PEAK_DB)


def build_cue_1333() -> np.ndarray:
    """250.000s cockblock evidence: record-scratch stop + low boom + stings (1.2s)."""
    b = np.zeros((int(1.2 * SR), 2))
    # record-scratch stop
    add(b, band_noise(0.18, 1500, 9000, 0.38, attack=0.002, release=0.03, decay=1.0,
                      pan=-0.15, seed=601), 0.0)
    add(b, tone(0.22, 2400.0, 220.0, 0.32, attack=0.001, release=0.04, decay=2.0,
                harmonics=((1, 0.7), (2, 0.3), (3, 0.2), (4, 0.1)), pan=-0.15), 0.01)
    add(b, band_noise(0.14, 1200, 7000, 0.18, attack=0.002, release=0.03, decay=3.0,
                      pan=0.2, seed=602), 0.12)
    add(b, tone(0.16, 1500.0, 260.0, 0.18, attack=0.002, release=0.04, decay=3.0,
                harmonics=((1, 0.7), (2, 0.25)), pan=0.2), 0.12)
    # low boom
    add(b, tone(0.75, 82.0, 44.0, 0.65, attack=0.002, release=0.20, decay=4.5,
                harmonics=((1, 1), (2, 0.22))), 0.20)
    add(b, band_noise(0.30, 60, 600, 0.20, attack=0.002, release=0.08, decay=10.0,
                      seed=603), 0.20)
    # two evidence stings (B5 + fifth)
    for st, f, amp, pan in ((0.38, 987.77, 0.26, -0.25), (0.64, 987.77, 0.23, 0.25)):
        add(b, tone(0.32, f, f, amp, attack=0.002, release=0.04, decay=5.0,
                    harmonics=((1, 1), (2, 0.45), (3, 0.18)), pan=pan), st)
        add(b, tone(0.32, f * 1.5, f * 1.5, amp * 0.48, attack=0.002, release=0.04,
                    decay=6.0, harmonics=((1, 1), (2, 0.2)), pan=pan), st)
    b = echo(b, 0.09, 0.14, taps=2)
    return finish(b, 1.2, CUE_PEAK_DB)


def build_cue_1506() -> np.ndarray:
    """343.000s blame lag: stuttering glitch/buffering chirps + descending slide (1.3s)."""
    b = np.zeros((int(1.3 * SR), 2))
    for idx, st in enumerate((0.02, 0.20, 0.38)):
        add(b, tone(0.11, 740.0, 1180.0, 0.20, attack=0.003, release=0.03, decay=3.0,
                    harmonics=((1, 0.7), (2, 0.2)), pan=(-0.35 if idx % 2 == 0 else 0.35)), st)
    # stutter blips (buffering retries)
    for st, pan in ((0.50, -0.3), (0.56, 0.3), (0.61, -0.1)):
        add(b, tone(0.04, 520.0, 500.0, 0.14, attack=0.001, release=0.008, decay=5.0,
                    harmonics=((1, 1), (3, 0.33), (5, 0.2)), pan=pan, curve="lin"), st)
    for st in (0.17, 0.62):
        add(b, band_noise(0.08, 2500, 9000, 0.20, attack=0.001, release=0.02, decay=10.0,
                          seed=700 + int(st * 100)), st)
    add(b, tone(0.72, 270.0, 72.0, 0.44, attack=0.01, release=0.20, decay=2.2,
                harmonics=((1, 1), (2, 0.45), (3, 0.22)), vibrato=0.028, vibrato_rate=8.0), 0.55)
    add(b, band_noise(0.70, 80, 800, 0.08, attack=0.02, release=0.2, decay=2.0,
                      seed=702), 0.55)
    b = echo(b, 0.08, 0.12, taps=2)
    return finish(b, 1.3, CUE_PEAK_DB)


def build_mark_1510() -> np.ndarray:
    """345.400s end stinger: soft outro synth cadence (1.6s, ends exactly at 347.0s)."""
    b = np.zeros((int(1.6 * SR), 2))
    # descending cadence G4 -> Eb4 -> C4, last note longer
    for st, f, dur, amp, pan in ((0.0, 392.0, 0.75, 0.26, -0.2),
                                 (0.22, 311.13, 0.75, 0.24, 0.0),
                                 (0.44, 261.63, 1.10, 0.25, 0.2)):
        add(b, tone(dur, f, f * 0.985, amp, attack=0.008, release=0.25, decay=2.3,
                    harmonics=((1, 1), (2, 0.3), (3, 0.12)), pan=pan), st)
    # soft resolving C3+G3 pad
    add(b, tone(1.12, 130.81, 130.81, 0.14, attack=0.05, release=0.40, decay=1.4,
                harmonics=((1, 1), (2, 0.2))), 0.44)
    add(b, tone(1.12, 196.0, 196.0, 0.10, attack=0.05, release=0.40, decay=1.4,
                harmonics=((1, 1), (2, 0.2)), pan=0.15), 0.44)
    # tape-stop tail
    add(b, tone(0.90, 196.0, 64.0, 0.18, attack=0.03, release=0.45, decay=1.6,
                harmonics=((1, 1), (2, 0.25))), 0.58)
    add(b, band_noise(0.60, 2500, 7000, 0.045, attack=0.25, release=0.28, decay=3.0,
                      pan=-0.1, seed=801), 0.85)
    b = echo(b, 0.14, 0.18, taps=2)
    return finish(b, 1.6, CUE_PEAK_DB)


BUILDERS = {
    "cue-0923-lunar-spell-cast": build_cue_0923,
    "cue-1017-allience-approval": build_cue_1017,
    "cue-1100-lunar-spell-cast-2": build_cue_1100,
    "cue-1114-chidori-edit": build_cue_1114,
    "mark-1124": build_mark_1124,
    "cue-1256-lunar-spell-cast-3": build_cue_1256,
    "mark-1301": build_mark_1301,
    "cue-1333-cockblock-evidence": build_cue_1333,
    "cue-1506-blame-lag": build_cue_1506,
    "mark-1510-end": build_mark_1510,
}


# ---------------------------------------------------------------- ambient bed

def build_bed(dur: float = 347.0) -> np.ndarray:
    """Subtle evolving lunar ambient drone bed, 48k stereo, peak -30 dBFS."""
    n = int(round(dur * SR))
    out = np.zeros((n, 2), dtype=np.float64)
    # partial: (freq Hz, amp, pan, lfo Hz, lfo phase, detune Hz, stereo phase)
    partials = [
        (55.0, 0.40, 0.0, 0.031, 0.3, 0.11, 0.0),
        (82.407, 0.16, -0.25, 0.047, 1.1, 0.17, 0.8),
        (110.0, 0.30, 0.15, 0.053, 2.3, 0.19, 1.7),
        (164.814, 0.20, -0.15, 0.067, 0.7, 0.23, 2.4),
        (220.0, 0.16, 0.20, 0.079, 4.1, 0.27, 0.4),
        (261.626, 0.09, -0.2, 0.043, 5.0, 0.31, 1.2),
        (329.628, 0.07, 0.25, 0.091, 2.9, 0.37, 2.9),
        (440.0, 0.045, -0.1, 0.057, 1.9, 0.41, 0.9),
        (659.255, 0.020, 0.15, 0.083, 3.7, 0.53, 2.1),
        (880.0, 0.010, -0.2, 0.071, 0.2, 0.61, 1.5),
    ]
    chunk = 480000  # 10 s chunks to bound memory
    params = np.array(partials, dtype=np.float64)
    # band-limited air noise: 12 s looped with crossfade
    air_dur = 12.0
    na = int(air_dur * SR)
    rng = np.random.default_rng(9001)
    for ch in range(2):
        spec = np.fft.rfft(rng.standard_normal(na))
        freqs = np.fft.rfftfreq(na, 1.0 / SR)
        # pink-ish band 250..1400 Hz with smooth edges
        mask = np.clip((freqs - 100.0) / 300.0, 0, 1) * np.clip((2000.0 - freqs) / 900.0, 0, 1)
        mask /= np.sqrt(np.maximum(freqs, 20.0) / 100.0)
        y = np.fft.irfft(spec * mask, na)
        air = y / (np.sqrt(np.mean(y ** 2)) + 1e-12)
        loop = np.zeros(n, dtype=np.float64)
        pos = 0
        xf = int(1.5 * SR)
        prev_tail = None
        while pos < n:
            take = min(na, n - pos)
            seg = air[:take].copy()
            if prev_tail is not None:
                m = min(len(prev_tail), take)
                ramp = np.linspace(0.0, 1.0, m)
                seg[:m] = prev_tail[:m] * np.sqrt(1 - ramp) + seg[:m] * np.sqrt(ramp)
            loop[pos:pos + take] += seg
            prev_tail = air[-xf:]
            pos += na - xf
        loop /= (np.sqrt(np.mean(loop ** 2)) + 1e-12)
        out[:, ch] = 0.0
        # stash air per channel in list
        if ch == 0:
            air_l = loop
        else:
            air_r = loop
    # apply slow air LFO (period ~31s and 37s)
    t_all_idx = np.arange(n, dtype=np.float64) / SR
    out[:, 0] += air_l * 0.055 * (0.65 + 0.35 * np.sin(2 * np.pi * t_all_idx / 31.0))
    out[:, 1] += air_r * 0.055 * (0.65 + 0.35 * np.sin(2 * np.pi * t_all_idx / 37.0 + 1.3))
    out[:, 0] += air_l * 0.006 * (0.5 + 0.5 * np.sin(2 * np.pi * t_all_idx / 23.0 + 0.5))
    out[:, 1] += air_r * 0.006 * (0.5 + 0.5 * np.sin(2 * np.pi * t_all_idx / 19.0 + 2.0))
    del t_all_idx, air_l, air_r
    for start in range(0, n, chunk):
        end = min(n, start + chunk)
        t = (np.arange(start, end, dtype=np.float64)) / SR
        acc_l = np.zeros(end - start, dtype=np.float64)
        acc_r = np.zeros(end - start, dtype=np.float64)
        for f, amp, pan, lfo, lphi, detune, sp in params:
            s = math.pi / 4.0 * (pan + 1.0)
            gl, gr = math.cos(s), math.sin(s)
            lfo_mod = 0.56 + 0.44 * np.sin(2 * np.pi * lfo * t + lphi)
            # detuned pair for slow beating, slight L/R phase offset for width
            v1 = np.sin(2 * np.pi * (f + detune * 0.5) * t + sp)
            v2 = np.sin(2 * np.pi * (f - detune * 0.5) * t + sp + 0.9)
            voice_l = 0.62 * v1 + 0.38 * np.sin(2 * np.pi * (f + detune * 0.5) * t + sp + 0.5)
            voice_r = 0.62 * v2 + 0.38 * np.sin(2 * np.pi * (f - detune * 0.5) * t + sp + 1.4)
            acc_l += amp * lfo_mod * voice_l * gl
            acc_r += amp * lfo_mod * voice_r * gr
        out[start:end, 0] += acc_l
        out[start:end, 1] += acc_r
    # fade in 2.0 s, fade out 3.5 s (zero at both boundaries)
    fi = int(2.0 * SR)
    fo = int(3.5 * SR)
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fi) / fi)
    out[:fi] *= ramp[:, None]
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fo)[::-1] / fo)
    out[-fo:] *= ramp[:, None]
    peak = float(np.max(np.abs(out)))
    out *= db_to_amp(BED_PEAK_DB) / peak
    return out


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name, dur in CUES.items():
        buf = BUILDERS[name]()
        assert buf.shape == (int(round(dur * SR)), 2), (name, buf.shape)
        path = out_dir / f"{name}.wav"
        write_wav(path, buf)
        pk = float(np.max(np.abs(buf)))
        rms = float(np.sqrt(np.mean(buf ** 2)))
        summary[name] = {"duration": dur, "peak_db": round(20 * math.log10(pk), 3),
                         "rms_db": round(20 * math.log10(rms + 1e-12), 3)}
        print(f"{path.name}: {dur:.3f}s peak {summary[name]['peak_db']:.2f} dBFS rms {summary[name]['rms_db']:.2f} dBFS")
    bed_path = out_dir / "bed-lunar-drone.wav"
    bed = build_bed(347.0)
    write_wav(bed_path, bed)
    pk = float(np.max(np.abs(bed)))
    rms = float(np.sqrt(np.mean(bed ** 2)))
    summary["bed-lunar-drone"] = {"duration": 347.0, "peak_db": round(20 * math.log10(pk), 3),
                                  "rms_db": round(20 * math.log10(rms + 1e-12), 3)}
    print(f"{bed_path.name}: 347.000s peak {summary['bed-lunar-drone']['peak_db']:.2f} dBFS rms {summary['bed-lunar-drone']['rms_db']:.2f} dBFS")
    (out_dir / "synth-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
