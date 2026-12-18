#!/usr/bin/env python3
"""r25 trailer-v3 local synth stems: HB (38 Hz heartbeat 52->40 bpm), H4 music box, PAD (D-A -> Bb).
Writes 48 kHz float32 stereo WAVs + beats.json into the cwd-independent OUT dir."""
import json, numpy as np, scipy.io.wavfile as wf, pathlib
import os
OUT = pathlib.Path(os.environ.get("STEMS", "/home/vgpnk/Projects/ytchan/work/dawn/v3/edit/build/stems")); OUT.mkdir(parents=True, exist_ok=True)
SR, T = 48000, 110.0
N = int(SR * T)
SIL0, SIL1 = 72.0, 73.5          # digital-silence beat
HB_END = 103.5                    # last heartbeat allowed
RAMP_END = 104.0                  # tempo 52 -> 40 bpm linear over 0..RAMP_END

def bpm(t): return 52.0 - 12.0 * min(t, RAMP_END) / RAMP_END

# ---- beat grid --------------------------------------------------------------
beats, t = [], 0.50
while t < SIL0 - 0.9:                      # heart before the hole
    beats.append(round(t, 3)); t += 60.0 / bpm(t)
t = 74.60                                  # re-phased: the ring flare restarts the heart
while t < HB_END:
    beats.append(round(t, 3)); t += 60.0 / bpm(t)
def snap(x): return min(beats, key=lambda b: abs(b - x))

EV = {  # design targets -> snapped to heartbeat grid (picture cuts follow the heart)
    "ignition_1": snap(11.0), "h4_1": snap(32.0), "h4_2": snap(40.5), "drum_hit": snap(51.0),
    "pad_res": snap(68.0), "title": snap(90.0), "h4_3": snap(97.0)}
EV.update({"silence_in": SIL0, "silence_out": SIL1, "no": SIL1, "ignition_2": 74.60})
HB_BEATS = list(beats)

def env_seg(tt, att, tau): return (1 - np.exp(-tt / att)) * np.exp(-tt / tau)

# ---- HB: 38 Hz lub-dub + 76/114 Hz harmonics for phone speakers -------------
hb = np.zeros(N)
def thump(t0, amp, f0, f1):
    n = int(0.9 * SR); i0 = int(t0 * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.10 * np.sin(3 * ph)) * env_seg(tt, 0.006, 0.16)
    e = min(N, i0 + n); hb[i0:e] += amp * s[: e - i0]
rng = np.random.default_rng(38)
def hb_amp(b):
    a = min(1.0, 0.35 + b / 6.0)              # fade-in over first beats
    if b >= 74.6: a *= 0.25 + 0.45 * min(1.0, (b - 74.6) / 15.5)   # weak heart after the hole: -12 dB -> -3 dB by the title (r25)
    return a
for b in HB_BEATS:
    a = hb_amp(b)
    thump(b, a, 42, 38); thump(b + 0.30, 0.55 * a, 41, 38)
# sub rumble bed (lowpassed noise around the beats)
from scipy.signal import lfilter
nz = rng.standard_normal(N); al = np.exp(-2 * np.pi * 70 / SR)
y = lfilter([1 - al], [1, -al], lfilter([1 - al], [1, -al], nz)) * 8.0
rum = np.zeros(N)
for b in HB_BEATS:
    i0 = int(b * SR); n = int(0.7 * SR); tt = np.arange(n) / SR; e = min(N, i0 + n)
    rum[i0:e] += hb_amp(b) / min(1.0, 0.35 + b / 6.0) * env_seg(tt, 0.01, 0.2)[: e - i0]   # v3: rumble follows the post-hole weak heart
hb += 0.9 * y * rum
hb[int(SIL0 * SR): int(74.6 * SR)] = 0.0
hb *= 0.5 / np.max(np.abs(hb))

# ---- H4 music box: A5 D6 Bb5 A5 (fifth up, flat-sixth neighbour, home) ------
F = {"A5": 880.0, "D6": 1174.66, "Bb5": 932.33}
box = np.zeros(N)
def tine(t0, f, amp, detune_c=0.0):
    f = f * 2 ** (detune_c / 1200); n = int(3.0 * SR); i0 = int(t0 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) * np.exp(-tt / 1.1)
         + 0.25 * np.sin(2 * np.pi * 2.0 * f * tt) * np.exp(-tt / 0.5)
         + 0.07 * np.sin(2 * np.pi * 5.4 * f * tt) * np.exp(-tt / 0.08))
    s *= (1 - np.exp(-tt / 0.0015))
    e = min(N, i0 + n); box[i0:e] += amp * s[: e - i0]
def figure(t0, amp, slow=1.0, die=False):
    p = 60.0 / bpm(t0)                       # locked to the heart
    notes = [("A5", 0), ("D6", 0.5), ("Bb5", 1.0), ("A5", 2.0)]
    t = t0
    for k, (nm, off) in enumerate(notes):
        if die and nm == "A5" and k == 3: break          # never resolves: spring dies on Bb
        tt = t0 + off * p * (slow ** k if die else 1.0)
        tine(tt, F[nm], amp * (0.85 ** k if die else 1.0), detune_c=(-18 * k if die else 0))
figure(EV["h4_1"], 0.5); figure(EV["h4_2"], 0.28); figure(EV["h4_3"], 0.42, slow=1.35, die=True)
box *= 0.5 / np.max(np.abs(box))

# ---- PAD: open fifth D2 A2 D3 A3 -> A3 glides to Bb3 (flat sixth) -----------
pad = np.zeros(N)
def voice(f_fn, t0, t1, amp):
    i0, i1 = int(t0 * SR), int(t1 * SR); tt = np.arange(i1 - i0) / SR + t0
    f = f_fn(tt); ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum((1 / k ** 1.6) * np.sin(k * ph + 0.3 * np.sin(2 * np.pi * 0.11 * k * tt)) for k in range(1, 10))
    pad[i0:i1] += amp * s
def const(f): return lambda tt: np.full_like(tt, f)
def glide(fa, fb, tg, d=0.45): return lambda tt: fa + (fb - fa) * np.clip((tt - tg) / d, 0, 1)
R = EV["pad_res"]
for f in (73.42, 110.0, 146.83): voice(const(f), 58.0, SIL0, 0.30)
voice(glide(220.0, 233.08, R), 58.0, SIL0, 0.22)
for f in (73.42, 110.0, 146.83): voice(const(f), 75.0, 108.0, 0.30)
voice(glide(220.0, 233.08, EV["title"]), 75.0, 108.0, 0.22)
tt = np.arange(N) / SR
envp = np.zeros(N)
m1 = (tt >= 58) & (tt < SIL0); envp[m1] = ((tt[m1] - 58) / (SIL0 - 58)) ** 1.8          # crescendo into the hole
m2 = (tt >= 75) & (tt < EV["title"]); envp[m2] = 0.35 * np.clip((tt[m2] - 75) / 4, 0, 1)
m3 = (tt >= EV["title"]) & (tt < 108); envp[m3] = 0.9 * np.exp(-(tt[m3] - EV["title"]) / 6.0)
pad *= envp; pad[int(SIL0 * SR): int(SIL1 * SR)] = 0.0
pad *= 0.5 / np.max(np.abs(pad))

def save(name, x, width=0.0):
    st = np.stack([x, x], 1).astype(np.float32)
    if width:  # tiny Haas for box/pad only (mono-safe: 0.4 ms)
        d = int(0.0004 * SR); st[d:, 1] = x[:-d]
    wf.write(OUT / f"{name}.wav", SR, st)
save("SY_HB", hb); save("SY_H4", box, 1); save("SY_PAD", pad, 1)
json.dump({"events": EV, "beats": beats, "hb_beats": HB_BEATS,
           "bpm_at": {str(k): round(bpm(k), 2) for k in (0, 30, 60, 90, 104)}},
          open(OUT / "beats.json", "w"), indent=1)
print(json.dumps(EV), len(beats), "beats; last", beats[-1])
