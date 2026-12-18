#!/usr/bin/env python3
"""DAWN v3 trailer: 16:9 master (104.2 s) + 9:16 vertical cut (~51 s). Local only, zero paid calls.

  python3 work/dawn/v3/edit/build_v3.py            # audio print + all segments + both masters + edl.json
  python3 work/dawn/v3/edit/build_v3.py --no-audio # reuse build/trailer-v3-print.wav

Picture cuts are snapped to the r25 heartbeat event map (build/stems/beats.json):
ignition 11.005 / H4#1 31.564 / drum 50.578 / pad A->Bb 67.817 / silence 72.0-73.5 / "No." 73.5 /
ignition 74.6 / title 90.1 / H4#3 97.37.  Stills are rendered with sub-pixel Ken Burns (PIL affine).
"""
import json, os, subprocess, sys, math, pathlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

R = pathlib.Path("/home/vgpnk/Projects/ytchan")
ED = R / "work/dawn/v3/edit"
B = ED / "build"
FPS = 30
IMG = R / "out/dawn-of-the-planet-of-the-agents/assets/images"
PL = R / "work/dawn/v3/plates"
CD = R / "work/dawn/v3/cards"
FX = R / "work/dawn/v3/fx"
SH = R / "work/dawn/v3/shots"
REVEAL = R / "work/dawn/segments/01_reveal.mp4"
HALD = FX / "hald-dawn.png"
PRINT = B / "trailer-v3-print.wav"
MASTER = ED / "trailer-v3-master-1080p30.mp4"
VERT = ED / "trailer-v3-vertical-1080x1920-30.mp4"
X264_INT = ["-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]

def fr(t):
    return int(round(t * FPS))

# ---------------------------------------------------------------- EDL (16:9 master, 104.2 s)
# Audio clock = r25 event map up to 84.3; audio_mix.sh splices out 4 heartbeats [84.388, 90.1) so the title lands at 84.388
# (all later r25 events -5.712 s). Grey-background plates are NOT used as narrative shots (Main 2026-12-18):
# monolith1-plate-v3 appears once, as a 2.6 s design-lock beat of the edge-on sliver on its native black.
# still rects: (cx, cy, w) as fractions of source width/height/width; h follows the output aspect.
# "v" = 9:16 variant: rect for stills, crop/letterbox for video and cards.
SPLICE = 5.712
TITLE = round(90.1 - SPLICE, 3)          # 84.388
H4_3 = round(97.37 - SPLICE, 3)          # 91.658
END = 104.2
EDL = [
    dict(id="black-open", t0=0.0, t1=2.0, kind="black", beat="0 heartbeat alone"),
    dict(id="plate-edgeon", t0=2.0, t1=4.6, kind="still", src=PL / "monolith1-plate-v3.png",
         r0=(0.502, 0.36, 0.270), r1=(0.502, 0.52, 0.250), fade_in=0.8, grade=False,
         v=dict(r0=(0.502, 0.50, 0.290), r1=(0.502, 0.48, 0.260)),
         beat="0 design lock: edge-on sliver of Monolith-1 on native black (drone in 6.0)"),
    dict(id="reveal-edgeon", t0=4.6, t1=6.2, kind="video", src=REVEAL, s0=0.0, beat="0 shot-02 edge-on 0.00-1.60"),
    dict(id="flash", t0=6.2, t1=6.3, kind="black", beat="0 3-frame black flash (hides 1.6-6.2 morph)"),
    dict(id="reveal-hold", t0=6.3, t1=11.0, kind="video", src=REVEAL, s0=6.2, stretch=4.7 / 0.8, interp=True,
         beat="0 frontal reveal pre-ignition src 6.20-7.00, x5.9 motion-interpolated slow-mo (held breath)"),
    dict(id="reveal-ignite", t0=11.0, t1=13.0, kind="video", src=REVEAL, s0=7.0,
         beat="0 ring ignites src 7.0 = 11.0 (ignition click 11.005); hum hard-cut 13.0"),
    dict(id="card-b", t0=13.0, t1=15.5, kind="card", src=CD / "card-b-v3.png", v=dict(cw=0.70),
         beat="0 IT WAS NEVER A MONOLITH. (HB only)"),
    dict(id="keyart", t0=15.5, t1=21.5, kind="still", src=IMG / "keyart-01-v2-4k.png", grade=True,
         r0=(0.500, 0.50, 1.000), r1=(0.500, 0.60, 0.420),
         v=dict(r0=(0.500, 0.50, 0.316), r1=(0.500, 0.55, 0.250)), beat="1 hero key art: push to the figure in the arch"),
    dict(id="dawn-cu", t0=21.5, t1=27.6, kind="still", src=IMG / "character-dawn-v2-4k.png", grade=True,
         r0=(0.420, 0.46, 0.560), r1=(0.415, 0.43, 0.400),
         v=dict(r0=(0.430, 0.50, 0.316), r1=(0.425, 0.45, 0.260)), beat="1 DAWN cinematic close-up (forest)"),
    dict(id="card-e", t0=27.6, t1=fr(31.564) / FPS, kind="card", src=CD / "card-e-halcyon.png", v=dict(cw=0.74),
         beat="2 HALCYON directive card"),
    dict(id="halcyon", t0=fr(31.564) / FPS, t1=fr(41.6) / FPS, kind="video", src=SH / "v3-04-halcyon-kling.mp4", s0=0.0,
         v=dict(cw=0.45), beat="2 v3-04 slit opens on H4#1 31.564; 'Dawn. Please put it down.' 35.5; H4#2 40.33"),
    dict(id="cathedral", t0=fr(41.6) / FPS, t1=fr(44.833) / FPS, kind="still", src=IMG / "poster-bg-v2-8k.jpg", grade=True,
         r0=(0.500, 0.36, 1.000), r1=(0.500, 0.42, 0.860),
         v=dict(r0=(0.500, 0.40, 1.000), r1=(0.500, 0.42, 0.880)), beat="2 cathedral: the controller under the arch (clusters in 44.0)"),
    dict(id="stargate", t0=fr(44.833) / FPS, t1=56.9, kind="video", src=SH / "v3-07-stargate-seedance.mp4", s0=0.0,
         beat="3 v3-07 gas giant + moons; corridor from src 5.75 = 50.58 drum hit"),
    dict(id="touchgate", t0=56.9, t1=67.8, kind="video", src=FX / "touchgate-slit-scan-1080p24.mp4", s0=0.0,
         stretch=10.9 / 10.0, beat="3 Touchgate slit-scan (x1.09), K3 59.0"),
    dict(id="white-room", t0=67.8, t1=72.0, kind="video", src=FX / "white-room-1080p24.mp4", s0=0.8,
         beat="3 white room on pad A->Bb 67.817; smash to black 72.0"),
    dict(id="black-no", t0=72.0, t1=74.6, kind="black", beat="3 DIGITAL SILENCE 72.0-73.5, 'No.' 73.5 over black"),
    dict(id="ring-flare", t0=74.6, t1=76.4, kind="video", src=REVEAL, s0=7.0,
         v=dict(cw=0.3164), beat="3 ring flares (src 7.0-8.8) on ignition #2 74.6"),
    dict(id="dawn-hero", t0=76.4, t1=fr(TITLE) / FPS, kind="still", src=IMG / "character-dawn-v2-4k.png", grade=True,
         r0=(0.500, 0.50, 1.000), r1=(0.470, 0.47, 0.760),
         v=dict(r0=(0.470, 0.50, 0.360), r1=(0.440, 0.48, 0.330)),
         beat="3 DAWN wide emotional hero; narrator 78.0-82.6 ('Ours was made to be held.'); splice 84.3"),
    dict(id="card-c", t0=fr(TITLE) / FPS, t1=fr(TITLE + 3.9) / FPS, kind="card", src=CD / "card-c-v3.png", v=dict(cw=0.62),
         beat="3 TITLE on ignition #3 + braam (r25 90.1 -> 84.388)"),
    dict(id="card-d", t0=fr(TITLE + 3.9) / FPS, t1=fr(H4_3) / FPS, kind="card", src=CD / "card-d-age1.png", v=dict(cw=0.72),
         beat="3 AGE I"),
    dict(id="card-f", t0=fr(H4_3) / FPS, t1=95.0, kind="card", src=CD / "card-f-end.png", v=dict(cw=0.50),
         beat="3 PAIRED. on H4#3 (r25 97.37 -> 91.658, stops on Bb)"),
    dict(id="keyart-hold", t0=95.0, t1=100.0, kind="still", src=IMG / "keyart-01-v2-4k.png", grade=True,
         r0=(0.500, 0.52, 0.800), r1=(0.500, 0.50, 1.000), fade_out=0.5,
         v=dict(r0=(0.500, 0.50, 0.270), r1=(0.500, 0.50, 0.316)), beat="3 hero hold (pull-out), last heartbeat 97.58"),
    dict(id="end-slate", t0=100.0, t1=END, kind="card", src=CD / "end-slate-v3.png", fade_in=0.5, v=dict(cw=0.84),
         beat="3 end slate + synthetic-media disclosure (digital silence from 102.29)"),
]

# ---------------------------------------------------------------- vertical cut: (picture range, audio range) on the master clock
VCUT = [
    ("reveal", 4.6, 13.0, 4.6),        # edge-on -> flash -> frontal reveal + ignition #1
    ("dawn-cu", 21.6, 25.6, 21.6),     # DAWN close-up
    ("keyart", 16.0, 19.0, 16.0),      # key art crop
    ("halcyon", 33.5, 38.3, 33.5),     # HALCYON + line
    ("space", 47.3, 53.3, 47.3),       # planet -> corridor, drum hit
    ("no", 66.0, 82.9, 66.0),          # touchgate tail, white room, silence, "No.", flare, DAWN, narrator
    ("title", fr(TITLE) / FPS, fr(TITLE + 3.9) / FPS, fr(TITLE) / FPS),   # card-c title + ignition #3
    ("slate", END - 4.0, END, round(H4_3 - 0.25, 3)),                         # end slate over H4#3 (stops on Bb)
]
XF = 0.25  # audio crossfade, placed entirely before each cut
REDO = set(os.environ.get("REDO", "").split(","))  # with --reuse: segment ids to re-render anyway

def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-3000:]}")
    return r

# ---------------------------------------------------------------- grade (fx/README rule: bypass if >=45% px < 8% luma)
GRADE_LOG = {}
def graded(src):
    im = Image.open(src).convert("RGB")
    sm = np.asarray(im.resize((480, int(480 * im.height / im.width))), dtype=np.float32) / 255
    luma = 0.2126 * sm[..., 0] + 0.7152 * sm[..., 1] + 0.0722 * sm[..., 2]
    dark = float((luma < 0.08).mean())
    if dark >= 0.45:
        GRADE_LOG[src.name] = f"bypass (void-native, {dark:.0%} dark)"
        return src
    out = B / "graded" / (src.stem + "-dawn.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", HALD, "-filter_complex",
             "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=rgb48le", "-frames:v", "1", out])
    GRADE_LOG[src.name] = f"graded hald-dawn ({dark:.0%} dark)"
    return out

# ---------------------------------------------------------------- renderers
def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)

def enc_pipe(out, W, H, n, fade_in=0.0, fade_out=0.0):
    f = ([f"fade=t=in:st=0:d={fade_in}"] if fade_in else []) + \
        ([f"fade=t=out:st={n / FPS - fade_out:.4f}:d={fade_out}"] if fade_out else [])
    vf = ",".join(f) or "null"
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-vf", vf, "-frames:v", str(n), *X264_INT, str(out)],
                            stdin=subprocess.PIPE)

def render_still(seg, W, H, n, out, vertical):
    src = graded(seg["src"]) if seg.get("grade") else seg["src"]
    if not seg.get("grade"):
        GRADE_LOG.setdefault(seg["src"].name, "not graded (plate / non-daylight)")
    im = Image.open(src).convert("RGB")
    SW, SHh = im.size
    spec = seg["v"] if vertical else seg
    rects = []
    for (cx, cy, w) in (spec["r0"], spec["r1"]):
        wp = w * SW; hp = wp * H / W
        if hp > SHh:  # clamp to source height
            hp = SHh; wp = hp * W / H
        x0 = min(max(cx * SW - wp / 2, 0), SW - wp); y0 = min(max(cy * SHh - hp / 2, 0), SHh - hp)
        rects.append((x0, y0, wp, hp))
    # prescale so the widest crop maps to <= 1.15x output (no aliasing in the affine resample)
    s = min(1.0, 1.15 * W / max(r[2] for r in rects))
    if s < 1.0:
        im = im.resize((round(SW * s), round(SHh * s)), Image.LANCZOS)
    p = enc_pipe(out, W, H, n, seg.get("fade_in", 0.0), seg.get("fade_out", 0.0))
    for i in range(n):
        k = ease(i / max(n - 1, 1))
        x0, y0, wp, hp = [(a + (b - a) * k) * s for a, b in zip(*rects)]
        fimg = im.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + wp, y0 + hp), resample=Image.BICUBIC)
        p.stdin.write(fimg.tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit(f"encode failed {out}")

def vcrop_filter(v, W, H):
    """9:16 from a 1920x1080 frame: crop width cw (fraction of 1920), full height, scale to W, letterbox on black."""
    cw = v.get("cw", 0.3164) if v else 0.3164
    cx = v.get("cx", 0.5) if v else 0.5
    pw = round(cw * 1920 / 2) * 2
    x = min(max(round(cx * 1920 - pw / 2), 0), 1920 - pw)
    sh = round(1080 * W / pw / 2) * 2
    if sh >= H - 4:  # (near) full 9:16: fill the frame
        return f"crop={pw}:1080:{x}:0,scale={W}:{H}:flags=lanczos"
    return f"crop={pw}:1080:{x}:0,scale={W}:{sh}:flags=lanczos,pad={W}:{H}:0:(oh-ih)/2:black"

def render(seg, vertical):
    W, H = (1080, 1920) if vertical else (1920, 1080)
    n = fr(seg["t1"]) - fr(seg["t0"])
    out = B / ("segv" if vertical else "seg16") / f"{EDL.index(seg):02d}-{seg['id']}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    k = seg["kind"]
    if out.exists() and seg["id"] not in REDO and "--reuse" in sys.argv:
        if k == "still":
            if seg.get("grade"): graded(seg["src"])
            else: GRADE_LOG.setdefault(seg["src"].name, "not graded (plate / non-daylight)")
        return out
    if k == "still":
        render_still(seg, W, H, n, out, vertical)
        return out
    pre = []; vf = []
    if k == "black":
        pre = ["-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}"]
    elif k == "card":
        pre = ["-loop", "1", "-framerate", str(FPS), "-i", seg["src"]]
        vf.append(vcrop_filter(seg.get("v"), W, H) if vertical else "scale=1920:1080")
    else:  # video: conform to 30 fps, strip audio
        pre = ["-ss", f"{seg['s0']:.3f}", "-i", seg["src"]]
        if seg.get("stretch"):
            vf.append(f"setpts=PTS*{seg['stretch']:.6f}")
        if seg.get("interp"):  # motion-compensated slow-mo instead of frame repeats
            vf.append(f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
        vf += [f"fps={FPS}", "tpad=stop_mode=clone:stop_duration=1"]
        vf.append(vcrop_filter(seg.get("v"), W, H) if vertical else "scale=1920:1080:flags=lanczos")
    if seg.get("fade_in"):
        vf.append(f"fade=t=in:st=0:d={seg['fade_in']}")
    vf += ["setsar=1", "format=yuv420p"]
    run(["ffmpeg", "-y", "-v", "error", *pre, "-an", "-vf", ",".join(vf), "-frames:v", n, *X264_INT, out])
    return out

def concat(paths, out_list):
    out_list.write_text("".join(f"file '{p}'\n" for p in paths))

def measure_I(path, extra_af=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"{extra_af}ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    I = [l for l in r.stderr.splitlines() if l.strip().startswith("I:")][-1].split()[1]
    return float(I)

# ---------------------------------------------------------------- vertical audio
def vertical_audio():
    """Excerpt the master print, 0.25 s crossfades before each cut, re-master: 2-pass linear loudnorm + 4x limiter."""
    S = B / "vert"; S.mkdir(parents=True, exist_ok=True)
    parts = []; vt = 0.0; hole = None
    for i, (name, p0, p1, a0) in enumerate(VCUT):
        d = p1 - p0
        pre = XF if i else 0.0
        o = S / f"a{i}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a0 - pre:.4f}", "-t", f"{d + pre:.4f}", "-i", PRINT,
             "-c:a", "pcm_f32le", o])
        parts.append(o)
        if a0 <= 72.0 and a0 + d >= 73.5:
            hole = (vt + 72.0 - a0, vt + 73.5 - a0)
        vt += d
    # chain acrossfades (curve qsin) -> total length = sum of picture durations
    inputs = sum([["-i", p] for p in parts], [])
    fc = []; last = "[0]"
    for i in range(1, len(parts)):
        lab = f"[x{i}]"
        fc.append(f"{last}[{i}]acrossfade=d={XF}:c1=qsin:c2=qsin{lab}")
        last = lab
    total = vt
    fc.append(f"{last}afade=t=in:d=0.4,afade=t=out:st={total - 1.2:.3f}:d=1.2,atrim=0:{total:.4f}[o]")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "pcm_f32le",
         S / "vsum.wav"])
    I0 = measure_I(S / "vsum.wav")
    G = -10.6 - I0
    run(["ffmpeg", "-y", "-v", "error", "-i", S / "vsum.wav", "-af",
         f"volume={G:.2f}dB,aresample=192000,alimiter=limit=0.75:attack=2:release=120:level=false:asc=1,aresample=48000",
         "-c:a", "pcm_f32le", S / "vpre.wav"])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(S / "vpre.wav"), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true:print_format=json")
    hz = f",volume=0:enable='between(t,{hole[0]:.4f},{hole[1]:.4f})'" if hole else ""
    r = run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", S / "vpre.wav", "-af", f"{ln},aresample=48000{hz}",
             "-c:a", "pcm_s24le", B / "vertical-print.wav"])
    j2 = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return dict(sum_I=I0, stage_gain=round(G, 2), loudnorm=j2, hole=hole, duration=total)

# ---------------------------------------------------------------- main
def main():
    if "--no-audio" not in sys.argv:
        r = run(["bash", ED / "audio_mix.sh"]); print(r.stdout.strip())
    for s in EDL:
        s["t0"] = fr(s["t0"]) / FPS; s["t1"] = fr(s["t1"]) / FPS
    assert abs(EDL[-1]["t1"] - END) < 1e-9 and all(a["t1"] == b["t0"] for a, b in zip(EDL, EDL[1:]))
    with ThreadPoolExecutor(16) as ex:
        segs16 = list(ex.map(lambda s: render(s, False), EDL))
        segsv = list(ex.map(lambda s: render(s, True), EDL))
    concat(segs16, B / "seg16.txt"); concat(segsv, B / "segv.txt")
    # 16:9 master
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", B / "seg16.txt", "-i", PRINT,
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
         "-r", FPS, "-g", 60, "-c:a", "aac", "-b:a", "256k", "-ar", 48000, "-ac", 2, "-t", f"{END}", "-movflags", "+faststart", MASTER])
    # vertical: full-length 9:16 mezzanine, then cut the VCUT picture ranges
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", B / "segv.txt", *X264_INT, B / "vert-mezz.mp4"])
    va = vertical_audio()
    def vcut(i):
        name, p0, p1, a0 = VCUT[i]
        o = B / "vcut" / f"{i:02d}-{name}.mp4"; o.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-y", "-v", "error", "-i", B / "vert-mezz.mp4", "-vf",
             f"trim=start_frame={fr(p0)}:end_frame={fr(p1)},setpts=PTS-STARTPTS", "-frames:v", fr(p1) - fr(p0), *X264_INT, o])
        return o
    with ThreadPoolExecutor(8) as ex:
        concat(list(ex.map(vcut, range(len(VCUT)))), B / "vcut.txt")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", B / "vcut.txt", "-i", B / "vertical-print.wav",
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", FPS,
         "-g", 60, "-c:a", "aac", "-b:a", "256k", "-ar", 48000, "-ac", 2, "-movflags", "+faststart", VERT])
    edl = dict(
        fps=FPS, master=str(MASTER.relative_to(R)), vertical=str(VERT.relative_to(R)),
        audio=dict(print=str(PRINT.relative_to(R)), recipe="work/dawn/v3/edit/audio_mix.sh (r25 mix.sh + v3 VO swap)",
                   events_r25=json.loads((B / "stems/beats.json").read_text())["events"],
                   splice=dict(removed="[84.388, 90.100) r25 clock = 4 heartbeats", shift=-SPLICE, duration=END,
                               note="events >= 90.1 on the r25 clock land SPLICE s earlier on the master clock"),
                   events_master={k: (round(v - SPLICE, 3) if v >= 90.1 else v)
                                  for k, v in json.loads((B / "stems/beats.json").read_text())["events"].items()},
                   vo=dict(halcyon=dict(stem="work/dawn/v3/audio/stems/vo-h4-v3.wav", at=35.5),
                           dawn_no=dict(stem="work/dawn/v3/audio/stems/vo-dawn-no-v3.wav", at=73.5),
                           narrator=dict(stem="work/dawn/v3/audio/stems/vo-n4-v3.wav", at=78.0),
                           korvus_k3=dict(stem="out/dawn-of-the-planet-of-the-agents/assets/audio/vo-k3.mp3", at=59.0))),
        segments=[dict(n=i, id=s["id"], t0=s["t0"], t1=s["t1"], dur=round(s["t1"] - s["t0"], 4), kind=s["kind"],
                       src=str(s["src"].relative_to(R)) if "src" in s else None,
                       src_in=s.get("s0"), src_out=(round(s["s0"] + (s["t1"] - s["t0"]) / s.get("stretch", 1), 4)
                                                     if "s0" in s else None),
                       stretch=s.get("stretch"), grade=GRADE_LOG.get(s["src"].name) if "src" in s and s["kind"] == "still" else None,
                       beat=s["beat"]) for i, s in enumerate(EDL)],
        vertical_cut=[dict(name=n, pic_in=p0, pic_out=p1, audio_in=a0, dur=round(p1 - p0, 4)) for n, p0, p1, a0 in VCUT],
        vertical_audio=va, grade_log=GRADE_LOG,
    )
    (ED / "edl.json").write_text(json.dumps(edl, indent=1))
    print(json.dumps(dict(grade=GRADE_LOG, vertical_audio=va), indent=1))

if __name__ == "__main__":
    main()
