# The film's music bed: a four-chord pad, a bell arpeggio and a noise riser, all computed here.
import numpy as np, wave, sys, json
CFG = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
R = 48000; LEN = CFG.get('len', 67.5); END = CFG.get('end', 65.2); N = int(R * LEN); t = np.arange(N) / R
rng = np.random.default_rng(2027)
L = np.zeros(N); Rr = np.zeros(N)
BEAT = 0.6; BAR = 4 * BEAT; CH = 2 * BAR
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
CHORDS = [(50, [62, 66, 69, 74]), (49, [61, 64, 69, 73]), (47, [59, 62, 66, 71]), (43, [59, 62, 67, 71])]  # D, A/C#, Bm, G
def place(buf, sig, t0):
    i = int(t0 * R)
    if i >= N: return
    n = min(len(sig), N - i); buf[i:i + n] += sig[:n]
def level(x, pts):  # piecewise-linear automation
    return np.interp(x, [p[0] for p in pts], [p[1] for p in pts])
nch = int(np.ceil(LEN / CH))
for k in range(nch):
    root, notes = CHORDS[k % 4]; t0 = k * CH; d = CH + 1.6; n = int(d * R); tt = np.arange(n) / R
    env = np.clip(tt / 1.4, 0, 1) * np.clip((d - tt) / 1.6, 0, 1); env = env * env * (3 - 2 * env)
    for side, buf in ((-1, L), (1, Rr)):
        s = np.zeros(n)
        for j, m in enumerate(notes):
            for det in (-0.07, 0.06):
                f = hz(m + det * side + 0.03 * j) / 2
                for h in range(1, 7): s += np.sin(2 * np.pi * f * h * tt + rng.random() * 6.28) / (h ** 1.7)
        s *= 1 + 0.12 * np.sin(2 * np.pi * 0.23 * tt + k)
        place(buf, s * env * 0.03, t0)
    b = np.sin(2 * np.pi * hz(root - 12) * tt) * env * 0.16 + np.sin(2 * np.pi * hz(root) * tt) * env * 0.04
    place(L, b, t0); place(Rr, b, t0)
# bell arpeggio on eighth notes, ping-pong
step = BEAT / 2; arp_gain = CFG.get('arp') or [(0, 0.35), (7.5, 0.45), (11, 0.25), (16.5, 0.6), (30, 0.8), (31, 0.6), (54, 0.75), (58, 1.0), (63, 0.9), (64.5, 0)]
pat = [0, 2, 1, 3, 2, 1, 3, 2]
i = 0; x = 0.0
while x < END - 1.0:
    k = int(x / CH); notes = CHORDS[k % 4][1]; m = notes[pat[i % 8]] + (12 if (i // 8) % 2 == 0 else 24 if i % 8 in (3, 6) else 12)
    f = hz(m); d = 1.8; tt = np.arange(int(d * R)) / R
    s = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 6) + 0.12 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 10)) * np.exp(-tt * 3.2) * np.clip(tt * 400, 0, 1)
    g = 0.055 * float(level(x, arp_gain)) * (1.0 if i % 4 == 0 else 0.72)
    pan = -0.5 if i % 2 == 0 else 0.5
    place(L, s * g * (1 - max(0, pan)), x); place(Rr, s * g * (1 + min(0, pan)), x)
    place(Rr if pan < 0 else L, s * g * 0.35, x + step * 1.5)  # echo on the other side
    i += 1; x += step
# soft pulse from the time-lapse on
PULSE = CFG.get('pulse', 16.5); x = PULSE
while x < END - 2.2:
    tt = np.arange(int(0.5 * R)) / R; f = 52 * (1 + 2.2 * np.exp(-tt * 28))
    s = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-tt * 9) * 0.22 * float(level(x, [(PULSE, 0.0), (PULSE + 2.5, 0.8), (END, 1.0)]))
    place(L, s, x); place(Rr, s, x); x += BEAT * 2
# noise riser for the climb off the beach (7.5 s to 11.1 s) and a short one into the finale
def riser(t0, d, gain):
    n = int(d * R); tt = np.arange(n) / R; w = rng.standard_normal(n); u = tt / d
    out = np.zeros(n); lp = 0.0; bp = 0.0; cut = 0.004 + 0.12 * u ** 2.2
    for j in range(n):
        lp += (w[j] - lp) * cut[j]; bp += (lp - bp) * 0.5; out[j] = lp - bp * 0.6
    env = u ** 1.8 * np.clip((1 - u) * 14, 0, 1)
    sL = out * env * gain * (0.8 + 0.2 * np.sin(6.28 * 3 * u)); place(L, sL, t0); place(Rr, out * env * gain * (0.8 + 0.2 * np.cos(6.28 * 3 * u)), t0)
for r0, rd, rg in CFG.get('risers', [(7.3, 3.9, 0.9), (52.4, 1.8, 0.5)]): riser(r0, rd, rg)
# master: fade in and out
m = np.clip(t / 0.4, 0, 1) * np.clip((END - t) / 2.2, 0, 1)
L *= m; Rr *= m
pk = max(np.abs(L).max(), np.abs(Rr).max()); print('peak', pk)
L = np.tanh(L / pk * 1.2) * 0.85; Rr = np.tanh(Rr / pk * 1.2) * 0.85
a = np.empty(N * 2, dtype=np.int16); a[0::2] = (L * 32767).astype(np.int16); a[1::2] = (Rr * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes(a.tobytes())
