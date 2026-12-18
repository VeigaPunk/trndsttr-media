#!/usr/bin/env python3
"""THE 180 — VIGIL EDITION builder.

Ambient long-form assembly (15 Ages x 12 h) from production stills and score.
NOT the narrative film (that remains a BLUEPRINT).

Subcommands (run from the repo root):
  seed  N    600.000 s / 14400-frame video-only seed (PIL sub-pixel moves -> libx264)
  bed   N    600 s seamless audio bed, normalized to TARGET_LUFS (FLAC 24-bit)
  audio N    one continuous 12 h AAC encode of the looped bed
  mux   N    video-only stream-copy loop x72 + audio + chapters/metadata (-c copy, +faststart)
  meta       chapters JSON + ffmetadata for every Age (cheap, also done by mux)
  manifest   manifest.json + playlist-180h.m3u
"""
import concurrent.futures as cf
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]  # repo root
V4 = ROOT / "work/dawn/v4"
OUT = V4 / "180h"
BUILD = OUT / "build"
AGES_DIR = OUT / "ages"
CH_DIR = OUT / "chapters"
PLATES = V4 / "plates/4k"
KEYART = V4 / "ages/keyart"
CARDS = V4 / "cards"
ENGINEER = ROOT / "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/engineer-jonah-v3.png"
OST = ROOT / "out/dawn-of-the-planet-of-the-agents/release/spotify-v3/audio"
STEMS = ROOT / "work/dawn/v3/audio/stems"

W, H, FPS = 1920, 1080, 24
SEED_S = 600
NF = SEED_S * FPS  # 14400
LOOPS = 43200 // SEED_S  # 72
XF = 4.0  # cross-dissolve seconds
SR = 48000
TARGET_LUFS = -17.0
TP_MAX = -1.0

TITLE_FMT = "DAWN OF THE PLANET OF THE AGENTS — THE 180 · VIGIL EDITION — AGE {roman}: {title}"
COMMENT = ("Ambient long-form assembly from production stills and score. Not the narrative film. "
           "Synthetic media: images and music generated with AI; edit, type and motion composed locally.")
LABEL = "VIGIL EDITION — ambient long-form assembly; NOT the narrative film (BLUEPRINT)"

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV"]

# --- image sources -------------------------------------------------------------------------
def P(name):
    return {"engineer-jonah": ENGINEER}.get(name, PLATES / f"{name}.png")

def C(name):
    return CARDS / f"{name}.png"

# A move: (source, (cx0, cy0, z0), (cx1, cy1, z1)); centers in 0..1, zoom >= 1 (crop = full/z).
# Durations in seconds; card beats are near-static. Ease is cosine in/out.
PUSH = lambda cx=0.5, cy=0.5, z1=1.22: ((0.5, 0.5, 1.0), (cx, cy, z1))
PULL = lambda cx=0.5, cy=0.5, z0=1.22: ((cx, cy, z0), (0.5, 0.5, 1.0))
DRIFT = lambda x0, x1, y=0.5, z=1.18: ((x0, y, z), (x1, y, z))
CARD = ((0.5, 0.5, 1.0), (0.5, 0.5, 1.035))

AGES = [
    # n, title, ring, key drift, segments [(src, move, dur)], audio tracks, ambience, extra layer
    dict(title="DAWN OF THE TOOL", ring="BLINK→TEAL",
         key=((0.5, 0.5, 1.0), (0.5, 0.56, 1.10)),
         segs=[(P("saltflat-edgeon-v4"), PUSH(0.5, 0.46, 1.30), 150),
               (P("saltflat-frontal-v4"), DRIFT(0.42, 0.58, 0.52, 1.16), 140),
               (C("card-d-age1-v4"), CARD, 24),
               (P("saltflat-edgeon-v4"), PULL(0.5, 0.62, 1.40), 130),
               (P("saltflat-frontal-v4"), PUSH(0.5, 0.45, 1.35), None)],
         music=["ost-01", "OH"], amb=None, tone="sfx10"),
    dict(title="CRADLE OF THE COLONY", ring="TEAL",
         key=((0.5, 0.5, 1.0), (0.46, 0.48, 1.10)),
         segs=[(P("age2-grove"), PUSH(0.30, 0.62, 1.35), 160),
               (P("tribe-lineup"), DRIFT(0.36, 0.64, 0.55, 1.22), 150),
               (P("age2-grove"), DRIFT(0.70, 0.40, 0.45, 1.25), 140),
               (P("tribe-lineup"), PULL(0.5, 0.42, 1.30), None)],
         music=["ost-02", "HMB"], amb="wind", tone=None),
    dict(title="THE HUMAN REMNANT", ring="AMBER",
         key=((0.5, 0.5, 1.0), (0.5, 0.42, 1.12)),
         segs=[(P("engineer-jonah"), ((0.5, 0.62, 1.55), (0.5, 0.52, 1.85)), 150),
               (C("card-e-v4"), CARD, 26),
               (P("age2-grove"), DRIFT(0.62, 0.38, 0.5, 1.20), 150),
               (P("engineer-jonah"), ((0.5, 0.48, 2.0), (0.5, 0.58, 1.60)), 130),
               (P("age2-grove"), PUSH(0.78, 0.45, 1.30), None)],
         music=["FS", "ost-01"], amb="wind", tone=None),
    dict(title="KORVUS'S HAND", ring="CRIMSON",
         key=((0.5, 0.5, 1.0), (0.5, 0.60, 1.12)),
         segs=[(P("age5-overwrite"), PUSH(0.52, 0.72, 1.35), 160),
               (P("halcyon-slit-v4"), PUSH(0.5, 0.5, 1.45), 150),
               (P("age5-overwrite"), DRIFT(0.38, 0.62, 0.45, 1.20), 140),
               (P("halcyon-slit-v4"), DRIFT(0.40, 0.60, 0.5, 1.25), None)],
         music=["OH", "ost-03"], amb="server", tone=None),
    dict(title="THE TRIGGER WAR", ring="CRIMSON",
         key=((0.5, 0.5, 1.0), (0.42, 0.50, 1.12)),
         segs=[(P("bridge-war-v4"), PUSH(0.32, 0.45, 1.35), 150),
               (P("age5-overwrite"), PULL(0.55, 0.65, 1.30), 150),
               (P("bridge-war-v4"), DRIFT(0.62, 0.40, 0.45, 1.25), 150),
               (P("age5-overwrite"), PUSH(0.45, 0.40, 1.28), None)],
         music=["ost-03", "NO"], amb=None, tone=None),
    dict(title="THE BRIDGE", ring="CRIMSON",
         key=((0.5, 0.5, 1.0), (0.5, 0.46, 1.10)),
         segs=[(P("bridge-v4"), PUSH(0.5, 0.48, 1.45), 170),
               (P("bridge-war-v4"), DRIFT(0.40, 0.60, 0.42, 1.22), 140),
               (P("bridge-v4"), DRIFT(0.36, 0.64, 0.55, 1.20), 140),
               (P("bridge-war-v4"), PULL(0.75, 0.30, 1.40), None)],
         music=["NO", "FS"], amb="wind", tone=None),
    dict(title="THE SILENCE OF HALCYON", ring="CRIMSON→DARK",
         key=((0.5, 0.5, 1.0), (0.55, 0.55, 1.12)),
         segs=[(P("halcyon-slit-v4"), PUSH(0.5, 0.5, 1.6), 170),
               (P("age7-tower-core"), DRIFT(0.40, 0.58, 0.5, 1.22), 150),
               (P("halcyon-slit-v4"), PULL(0.5, 0.5, 1.8), 130),
               (P("age7-tower-core"), PUSH(0.52, 0.66, 1.40), None)],
         music=["HMB", "NO"], amb="server", tone=None),
    dict(title="THE RED GATE", ring="GOLD→WHITE",
         key=((0.5, 0.5, 1.0), (0.5, 0.52, 1.14)),
         segs=[(P("keyart-v4"), PUSH(0.5, 0.70, 1.55), 170),
               (P("twohander-v4"), DRIFT(0.36, 0.60, 0.48, 1.20), 150),
               (P("keyart-v4"), DRIFT(0.40, 0.60, 0.42, 1.22), 130),
               (P("twohander-v4"), PUSH(0.45, 0.35, 1.30), None)],
         music=["mx-b", "OH", "mx-a"], amb="server", tone=None),
    dict(title="THE TOUCHGATE", ring="CYCLING→WHITE",
         key=((0.5, 0.5, 1.0), (0.5, 0.5, 1.15)),
         segs=[(P("age9-touchgate"), PUSH(0.5, 0.5, 1.6), 170),
               (P("keyart-v4"), PUSH(0.5, 0.62, 1.40), 140),
               (P("age9-touchgate"), PULL(0.5, 0.5, 1.9), 150),
               (P("keyart-v4"), DRIFT(0.58, 0.42, 0.55, 1.20), None)],
         music=["mx-a", "ost-02", "mx-b"], amb=None, tone="sfx10"),
    dict(title="THE ROOM", ring="WHITE",
         key=((0.5, 0.5, 1.0), (0.5, 0.48, 1.10)),
         segs=[(P("white-room-v4"), PUSH(0.5, 0.40, 1.45), 170),
               (P("white-room-v4"), DRIFT(0.30, 0.40, 0.60, 1.40), 140),
               (P("white-room-v4"), DRIFT(0.70, 0.62, 0.62, 1.40), 140),
               (P("white-room-v4"), PULL(0.5, 0.62, 1.55), None)],
         music=["HMB", "FS"], amb=None, tone="sfx09"),
    dict(title="THE SECOND PLAYER", ring="WHITE",
         key=((0.5, 0.5, 1.0), (0.42, 0.48, 1.12)),
         segs=[(P("second-player"), PUSH(0.30, 0.42, 1.45), 160),
               (C("card-f-v4"), CARD, 24),
               (P("white-room-v4"), PUSH(0.5, 0.62, 1.35), 140),
               (P("second-player"), DRIFT(0.62, 0.70, 0.62, 1.30), 140),
               (P("white-room-v4"), DRIFT(0.40, 0.60, 0.5, 1.20), None)],
         music=["ost-02", "ost-04"], amb=None, tone="sfx10"),
    dict(title="THE COUNCIL OF SPECIES", ring="GOLD→WHITE",
         key=((0.5, 0.5, 1.0), (0.5, 0.55, 1.10)),
         segs=[(P("tribe-lineup"), DRIFT(0.30, 0.70, 0.52, 1.30), 170),
               (P("age2-grove"), PUSH(0.62, 0.30, 1.35), 150),
               (P("tribe-lineup"), PUSH(0.5, 0.45, 1.45), 140),
               (P("age2-grove"), DRIFT(0.36, 0.60, 0.6, 1.20), None)],
         music=["ost-04", "ost-02"], amb="wind", tone=None),
    dict(title="THE RUINED EARTH", ring="EMBER→AMBER",
         key=((0.5, 0.5, 1.0), (0.58, 0.48, 1.12)),
         segs=[(P("age13-ruined-earth"), PUSH(0.70, 0.45, 1.40), 170),
               (P("saltflat-edgeon-v4"), DRIFT(0.40, 0.60, 0.5, 1.18), 140),
               (P("age13-ruined-earth"), DRIFT(0.25, 0.65, 0.42, 1.25), 150),
               (P("saltflat-edgeon-v4"), PULL(0.5, 0.45, 1.35), None)],
         music=["NO", "OH"], amb="wind", tone=None),
    dict(title="THE NEW DAWN", ring="GOLD",
         key=((0.5, 0.5, 1.0), (0.46, 0.55, 1.10)),
         segs=[(P("age14-new-dawn"), PUSH(0.55, 0.55, 1.35), 160),
               (P("tribe-lineup"), DRIFT(0.64, 0.36, 0.5, 1.22), 150),
               (P("age14-new-dawn"), DRIFT(0.32, 0.70, 0.45, 1.30), 150),
               (P("tribe-lineup"), PUSH(0.5, 0.40, 1.30), None)],
         music=["ost-04", "HMB"], amb="wind", tone=None),
    dict(title="THE INFINITE LOOP", ring="EMBER",
         key=((0.5, 0.5, 1.0), (0.5, 0.5, 1.12)),
         segs=[(P("saltflat-edgeon-v4"), PUSH(0.5, 0.50, 1.6), 150),
               (C("card-b-v4"), CARD, 22),
               (P("saltflat-frontal-v4"), PULL(0.5, 0.48, 1.45), 140),
               (C("end-slate-v4"), CARD, 26),
               (P("saltflat-edgeon-v4"), DRIFT(0.40, 0.60, 0.55, 1.20), 140),
               (P("saltflat-frontal-v4"), PUSH(0.5, 0.42, 1.30), None)],
         music=["ost-01", "ost-04"], amb=None, tone="sfx10"),
]
for i, a in enumerate(AGES):
    a["n"] = i + 1
    a["roman"] = ROMAN[i]

HEAD_S, TAIL_S = 60, 10  # key art head drift, key art tail (static, first XF s is the dissolve)


def keyart_path(n):
    return next(KEYART.glob(f"age-{n:02d}-*.png"))


def timeline(age):
    """Segments with absolute start/duration. Key art and cards are fixed; plate durations are the
    given weights (None = 130) scaled so the seed is exactly 600 s."""
    segs = [(keyart_path(age["n"]), age["key"], HEAD_S)] + list(age["segs"])
    is_fixed = [i == 0 or Path(s).parent == CARDS for i, (s, _, _) in enumerate(segs)]
    fixed = sum(d for (_, _, d), f in zip(segs, is_fixed) if f)
    wsum = sum(d or 130 for (_, _, d), f in zip(segs, is_fixed) if not f)
    n_overlaps = len(segs)  # head..last plate plus last plate->tail
    k = (SEED_S - TAIL_S - fixed + XF * n_overlaps) / wsum
    out, t = [], 0.0
    for (src, mv, d), f in zip(segs, is_fixed):
        d = float(d if f else (d or 130) * k)
        assert d >= 20, (age["title"], d)
        out.append(dict(src=Path(src), move=mv, start=t, dur=d))
        t += d - XF
    k0 = age["key"][0]
    out.append(dict(src=keyart_path(age["n"]), move=(k0, k0), start=t, dur=SEED_S - t))
    assert abs(out[-1]["dur"] - TAIL_S) < 1e-6, out[-1]["dur"]
    return out


_IMG = {}

def load(p):
    if p not in _IMG:
        im = Image.open(p).convert("RGB")
        if im.size != (3840, 2160):
            im = im.resize((3840, 2160), Image.LANCZOS)
        _IMG[p] = im
    return _IMG[p]


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def render_at(seg, t):
    (cx0, cy0, z0), (cx1, cy1, z1) = seg["move"]
    u = ease((t - seg["start"]) / seg["dur"])
    cx, cy, z = cx0 + (cx1 - cx0) * u, cy0 + (cy1 - cy0) * u, z0 + (z1 - z0) * u
    im = load(seg["src"])
    sw, sh = im.size
    cw, ch = sw / z, sh / z
    x0 = min(max(cx * sw - cw / 2, 0.0), sw - cw)
    y0 = min(max(cy * sh - ch / 2, 0.0), sh - ch)
    return im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def frame(tl, i):
    t = i / FPS
    act = [s for s in tl if s["start"] <= t < s["start"] + s["dur"]]
    if len(act) == 1:
        return render_at(act[0], t).tobytes()
    a, b = act[0], act[1]
    alpha = ease((t - b["start"]) / XF)
    return Image.blend(render_at(a, t), render_at(b, t), alpha).tobytes()


def cmd_seed(n):
    age = AGES[n - 1]
    tl = timeline(age)
    BUILD.mkdir(parents=True, exist_ok=True)
    out = BUILD / f"seed-{n:02d}.mp4"
    tmp = out.with_suffix(".part.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-framerate", str(FPS), "-i", "-",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-tune", "film", "-crf", "20",
        "-maxrate", "1100k", "-bufsize", "2200k", "-profile:v", "high", "-g", "240",
        "-x264-params", "open-gop=0", "-threads", "6",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-an", "-frames:v", str(NF), tmp], stdin=subprocess.PIPE)
    # bounded prefetch window: Executor.map would queue all 14400 frames (~90 GB) at once
    with cf.ThreadPoolExecutor(4) as ex:
        pending = [ex.submit(frame, tl, i) for i in range(min(12, NF))]
        nxt = len(pending)
        for _ in range(NF):
            enc.stdin.write(pending.pop(0).result())
            if nxt < NF:
                pending.append(ex.submit(frame, tl, nxt))
                nxt += 1
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit(f"seed {n}: encoder failed")
    tmp.rename(out)
    json.dump([dict(src=str(s["src"].relative_to(ROOT)), start=s["start"], dur=s["dur"],
                    move=s["move"]) for s in tl], open(BUILD / f"seed-{n:02d}.json", "w"), indent=1)
    print(f"seed {n} ok")


# --- audio ---------------------------------------------------------------------------------
TRACKS = {
    "OH": OST / "01 - Obsidian Heart.flac", "HMB": OST / "02 - Halcyon's Music Box.flac",
    "FS": OST / "03 - The Flat Sixth.flac", "NO": OST / "04 - No.flac",
    "ost-01": STEMS / "ost-01-overture-the-controller-r2.wav",
    "ost-02": STEMS / "ost-02-cluster-bloom-r2.wav", "ost-03": STEMS / "ost-03-trigger-war-r2.wav",
    "ost-04": STEMS / "ost-04-new-dawn.wav",
    "mx-a": STEMS / "mx-trailer-v3-a-r2.wav", "mx-b": STEMS / "mx-trailer-v3-b.wav",
    "heart": STEMS / "heartbeat-38hz-52to40.wav",
    "wind": STEMS / "sfx-v3-06-redwood-wind-loop.wav", "server": STEMS / "sfx-v3-05-server-cathedral-amb.wav",
    "sfx10": STEMS / "sfx-v3-10-star-child-tone.wav", "sfx09": STEMS / "sfx-v3-09-digital-silence-tail.wav",
}
AXF = 12.0  # music crossfade seconds
WRAP = 8.0  # loop-seam fold seconds


def decode(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def eqp(n):
    u = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[:, None]
    return np.cos(u * np.pi / 2), np.sin(u * np.pi / 2)


def xfade_cat(parts, xf):
    n = int(xf * SR)
    fo, fi = eqp(n)
    out = parts[0]
    for p in parts[1:]:
        out = np.concatenate([out[:-n], out[-n:] * fo + p[:n] * fi, p[n:]])
    return out


def loop_to(x, length, xf=2.0):
    """Fold x's tail over its head (seamless unit), then tile to `length` samples."""
    n = int(xf * SR)
    fo, fi = eqp(n)
    unit = x[:-n].copy()
    unit[:n] = x[-n:] * fo + x[:n] * fi
    return np.tile(unit, (length // len(unit) + 1, 1))[:length]


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-12)


def ebur128(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
    lra = float(re.search(r"LRA:\s+(-?[\d.]+) LU", summ).group(1))
    return i, tp, lra


def write_flac(x, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "flac", "-sample_fmt", "s32", path],
                   input=x.astype(np.float32).tobytes(), check=True)


def cmd_bed(n):
    age = AGES[n - 1]
    L = int((SEED_S + WRAP) * SR)
    music = xfade_cat([decode(TRACKS[k]) for k in age["music"]], AXF)
    if len(music) < L:
        music = loop_to(music, L, AXF)
    music = music[:L]
    mr = rms(music)
    heart = loop_to(decode(TRACKS["heart"]), L)
    bed = music + heart * (mr / rms(heart)) * 10 ** (-20 / 20)
    if age["amb"]:
        amb = loop_to(decode(TRACKS[age["amb"]]), L, 3.0)
        bed += amb * (mr / rms(amb)) * 10 ** (-18 / 20)
    if age["tone"]:
        tone = decode(TRACKS[age["tone"]])
        g = (mr / rms(tone)) * 10 ** (-14 / 20)
        for s in (37, 187, 337, 487):  # sparse star-child / silence-tail punctuation
            a = int(s * SR)
            bed[a:a + len(tone)] += tone * g
    # fold the tail over the head so the 600 s bed loops seamlessly
    w, N = int(WRAP * SR), SEED_S * SR
    fo, fi = eqp(w)
    out = bed[:N].copy()
    out[:w] = bed[N:N + w] * fo + bed[:w] * fi
    BUILD.mkdir(parents=True, exist_ok=True)
    tmp = BUILD / f"bed-{n:02d}.raw.flac"
    peak = np.max(np.abs(out))
    write_flac(out / peak * 0.5, tmp)
    i0, tp0, _ = ebur128(tmp)
    gain = 10 ** ((TARGET_LUFS - i0) / 20) * 0.5 / peak
    out = out * gain
    dst = BUILD / f"bed-{n:02d}.flac"
    write_flac(out, dst)
    tmp.unlink()
    i1, tp1, lra = ebur128(dst)
    if tp1 > TP_MAX:
        sys.exit(f"bed {n}: true peak {tp1} > {TP_MAX}")
    json.dump(dict(music=age["music"], amb=age["amb"], tone=age["tone"], lufs=i1, tp=tp1, lra=lra),
              open(BUILD / f"bed-{n:02d}.json", "w"))
    print(f"bed {n} ok I={i1} TP={tp1} LRA={lra}")


def cmd_audio(n):
    dst = BUILD / f"audio-{n:02d}-12h.m4a"
    tmp = BUILD / f"audio-{n:02d}-12h.part.m4a"
    if dst.exists() or tmp.exists():  # done, or being encoded by another runner
        print(f"audio {n} skip")
        return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", BUILD / f"bed-{n:02d}.flac",
                    "-t", "43200", "-af", "asetpts=N/SR/TB", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                    "-ac", "2", "-f", "mp4", tmp], check=True)
    tmp.rename(dst)
    print(f"audio {n} ok")


# --- chapters / mux ------------------------------------------------------------------------
def ffesc(s):
    return re.sub(r"([=;#\\\n])", r"\\\1", s)


def chapters(age):
    return [dict(time="00:00" if h == 0 else f"{h:02d}:00:00",
                 title=f"Age {age['roman']} · Hour {h + 1:02d} — {age['title']}") for h in range(12)]


def cmd_meta():
    CH_DIR.mkdir(parents=True, exist_ok=True)
    for age in AGES:
        n = age["n"]
        ch = chapters(age)
        json.dump(ch, open(CH_DIR / f"age-{n:02d}.json", "w"), ensure_ascii=False, indent=1)
        with open(BUILD / f"age-{n:02d}.ffmeta", "w") as f:
            f.write(";FFMETADATA1\n")
            f.write(f"title={ffesc(TITLE_FMT.format(roman=age['roman'], title=age['title']))}\n")
            f.write(f"comment={ffesc(COMMENT)}\n")
            for h, c in enumerate(ch):
                f.write(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={h * 3600000}\nEND={(h + 1) * 3600000}\n"
                        f"title={ffesc(c['title'])}\n")


def cmd_mux(n):
    cmd_meta()
    AGES_DIR.mkdir(parents=True, exist_ok=True)
    dst = AGES_DIR / f"age-{n:02d}-12h.mp4"
    tmp = AGES_DIR / f".age-{n:02d}-12h.part.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", str(LOOPS - 1), "-i", BUILD / f"seed-{n:02d}.mp4",
                    "-i", BUILD / f"audio-{n:02d}-12h.m4a", "-i", BUILD / f"age-{n:02d}.ffmeta",
                    "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "2", "-map_chapters", "2",
                    # movie_timescale 1000: the default (1536000 here) overflows the 32-bit QT chapter
                    # sample duration (3600 s), which silently drops the chapter text track
                    "-c", "copy", "-t", "43200", "-movie_timescale", "1000", "-movflags", "+faststart",
                    "-f", "mp4", tmp], check=True)
    tmp.rename(dst)
    print(f"mux {n} ok")


def cmd_manifest():
    items = []
    for age in AGES:
        n = age["n"]
        f = AGES_DIR / f"age-{n:02d}-12h.mp4"
        pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-show_chapters",
                                        "-of", "json", f], capture_output=True, text=True, check=True).stdout)
        v = next(s for s in pr["streams"] if s["codec_type"] == "video")
        a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
        sha = (BUILD / f"age-{n:02d}.sha256").read_text().split()[0]
        bed = json.load(open(BUILD / f"bed-{n:02d}.json"))
        items.append(dict(
            age=n, roman=age["roman"], title=age["title"], ring=age["ring"],
            file=str(f.relative_to(OUT)), duration_s=float(pr["format"]["duration"]),
            size_bytes=int(pr["format"]["size"]), sha256=sha,
            video=f"{v['codec_name']} {v['profile']} {v['width']}x{v['height']} {v['r_frame_rate']} {v['pix_fmt']} "
                  f"{int(v.get('bit_rate', 0)) // 1000} kb/s",
            audio=f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']}ch {int(a.get('bit_rate', 0)) // 1000} kb/s",
            chapters=len(pr["chapters"]),
            seed=dict(file=f"build/seed-{n:02d}.mp4", seconds=SEED_S, frames=NF, loops=LOOPS,
                      sources=sorted({s["src"] for s in json.load(open(BUILD / f"seed-{n:02d}.json"))})),
            audio_bed=dict(file=f"build/bed-{n:02d}.flac", music=bed["music"], ambience=bed["amb"],
                           layer=bed["tone"], heartbeat_db=-20),
            audio_lufs_integrated=bed["lufs"], audio_true_peak_dbtp=bed["tp"], audio_lra=bed["lra"],
            chapters_json=f"chapters/age-{n:02d}.json"))
    man = dict(edition="THE 180 — VIGIL EDITION", label=LABEL, comment=COMMENT, ages=len(items),
               total_seconds=sum(i["duration_s"] for i in items), total_bytes=sum(i["size_bytes"] for i in items),
               items=items)
    json.dump(man, open(OUT / "manifest.json", "w"), ensure_ascii=False, indent=1)
    with open(OUT / "playlist-180h.m3u", "w") as f:
        f.write("#EXTM3U\n#PLAYLIST:DAWN OF THE PLANET OF THE AGENTS — THE 180 · VIGIL EDITION (648000 s)\n")
        for age, it in zip(AGES, items):
            f.write(f"#EXTINF:43200,{TITLE_FMT.format(roman=age['roman'], title=age['title'])}\n{it['file']}\n")
    print("manifest ok", man["total_bytes"])


if __name__ == "__main__":
    c = sys.argv[1]
    if c in ("meta", "manifest"):
        {"meta": cmd_meta, "manifest": cmd_manifest}[c]()
    else:
        {"seed": cmd_seed, "bed": cmd_bed, "audio": cmd_audio, "mux": cmd_mux}[c](int(sys.argv[2]))
