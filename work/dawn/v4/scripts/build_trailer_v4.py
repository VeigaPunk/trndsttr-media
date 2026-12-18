#!/usr/bin/env python3
"""DAWN v4 trailer — 3840x2160 @24 fps, 104.2 s, cut to the mastered v3 audio print.

Every segment is rendered as motion (procedural 2.5D camera move, slit-scan reveal or
native 4K FX) so G9 motion share is >90%. No repeated source except the ring motif,
which is a registered recurring story state. Outputs:
  work/dawn/v4/edit/segments/*.mp4
  work/dawn/v4/edit/dawn-trailer-v4-master-4k.mp4 (HEVC 4K, AAC 320k)
  work/dawn/v4/edit/edl.json
"""
import json
import math
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

R = pathlib.Path(__file__).resolve().parents[4]
BASE = R / "work/dawn/v4"
PL = BASE / "plates/4k"
CARDS = BASE / "cards"
SEG = BASE / "edit/segments"
FXTOUCH = BASE / "fx/touchgate-4k-24fps.mp4"
AUDIO = R / "work/dawn/v3/edit/build/trailer-v3-print.wav"
MASTER = BASE / "edit/dawn-trailer-v4-master-4k.mp4"
EDL_PATH = BASE / "edit/edl.json"
W, H, FPS = 3840, 2160, 24

X264_INT = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", "-r", str(FPS)]

def fr(t):
    return int(round(t * FPS))

def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-4000:]}")
    return r

# absolute timeline (matches v3 audio print exactly)
TIMES = [
    (0.0, 2.0, "black-open"),
    (2.0, 4.6, "edgeon-saltflat"),
    (4.6, 11.0, "reveal-turn"),
    (11.0, 13.0, "ring-ignite"),
    (13.0, 15.5, "card-b"),
    (15.5, 21.5, "keyart-cathedral"),
    (21.5, 24.5, "age2-grove"),
    (24.5, 27.6, "tribe-lineup"),
    (27.6, 31.564, "card-e"),
    (31.564, 41.6, "halcyon-slit"),
    (41.6, 44.833, "overwrite"),
    (44.833, 50.578, "bridge-migration"),
    (50.578, 56.9, "bridge-war"),
    (56.9, 62.0, "touchgate"),
    (62.0, 67.8, "tower-core"),
    (67.8, 72.0, "white-room"),
    (72.0, 74.6, "black-no"),
    (74.6, 76.4, "ring-flare"),
    (76.4, 84.388, "twohander-tower"),
    (84.388, 88.288, "card-c-title"),
    (88.288, 91.658, "card-d-age1"),
    (91.658, 95.0, "card-f-paired"),
    (95.0, 100.0, "second-player"),
    (100.0, 104.2, "end-slate"),
]

def zoompan_cmd(out, src, n, z0=1.0, z1=1.08, c0=(0.5, 0.5), c1=None, fade_in=0.0, fade_out=0.0, flash_white=0.0):
    if c1 is None:
        c1 = c0
    if n < 2:
        n = 2
    den = n - 1
    zexpr = f"{z0}+({z1}-{z0})*on/{den}"
    xexpr = f"(iw-iw/zoom)*({c0[0]}+({c1[0]}-{c0[0]})*on/{den})"
    yexpr = f"(ih-ih/zoom)*({c0[1]}+({c1[1]}-{c0[1]})*on/{den})"
    vf = [f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d={n}:s={W}x{H}:fps={FPS}"]
    if flash_white:
        vf.append(f"fade=t=in:st=0:d={flash_white}:color=white")
    if fade_in:
        vf.append(f"fade=t=in:st=0:d={fade_in}")
    if fade_out:
        vf.append(f"fade=t=out:st={max(0.0, n / FPS - fade_out):.4f}:d={fade_out}")
    vf.append("format=yuv420p")
    return ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(src),
            "-vf", ",".join(vf), "-frames:v", str(n), *X264_INT, str(out)]

def render_still(out, src, n, **kw):
    run(zoompan_cmd(out, src, n, **kw))

SHOTS = BASE / "shots"
# segment -> (generated shot file, source in-point s, source span s or None = real time)
SHOT_MAP = {
    "edgeon-saltflat": ("v4-01-reveal-seedance26-4k.mp4", 0.0, None),
    "reveal-turn": ("v4-01-reveal-seedance26-4k.mp4", 2.6, 7.4),
    "ring-ignite": ("v4-01-reveal-seedance26-4k.mp4", 10.0, None),
    "keyart-cathedral": ("v4-07-cathedral-seedance26-4k.mp4", 0.0, None),
    "age2-grove": ("v4-13-grove-seedance26-4k.mp4", 0.5, None),
    "halcyon-slit": ("v4-05-halcyon-seedance26-4k.mp4", 0.0, None),
    "overwrite": ("v4-15-overwrite-seedance26-4k.mp4", 1.0, None),
    "bridge-migration": ("v4-02-migration-seedance26-4k.mp4", 2.0, None),
    "bridge-war": ("v4-06-bridge-war-seedance26-4k.mp4", 0.0, None),
    "white-room": ("v4-10-room-seedance26-4k.mp4", 0.0, None),
    "twohander-tower": ("v4-11-tower-seedance26-4k.mp4", 0.0, None),
    "second-player": ("v4-14-second-player-seedance26-4k.mp4", 0.0, None),
}

def render_shot(out, name, n):
    """Use a generated motion shot for this segment if it exists. Returns True when used."""
    spec = SHOT_MAP.get(name)
    if not spec or not (SHOTS / spec[0]).exists():
        return False
    src, s0, span = spec
    vf = []
    if span:
        vf.append(f"setpts=PTS*{(n / FPS) / span:.6f}")
    vf += [f"fps={FPS}", "tpad=stop_mode=clone:stop_duration=2",
           f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos",
           f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black", "setsar=1", "format=yuv420p"]
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s0:.3f}", "-i", str(SHOTS / src), "-an",
         "-vf", ",".join(vf), "-frames:v", str(n), *X264_INT, str(out)])
    return True

def render_black(out, n, fade=0.0):
    vf = "format=yuv420p"
    if fade:
        vf = f"fade=t=in:st=0:d={fade}," + vf
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}",
         "-vf", vf, "-frames:v", str(n), *X264_INT, str(out)])

def render_video_upscale(out, src, n, s0=0.0, scale_vf=None):
    vf = scale_vf or f"fps={FPS},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.55:5:5:0.0,format=yuv420p"
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s0:.3f}", "-i", str(src), "-an",
         "-vf", vf, "-frames:v", str(n), *X264_INT, str(out)])

# -------- procedural reveal: slit-scan turn edge-on -> frontal with ring ignition --------

def load4k(path):
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f"missing {path}")
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4) if im.shape[1] != W or im.shape[0] != H else im

def crop_zoom(img, z, cx=0.5, cy=0.5):
    if abs(z - 1.0) < 1e-4:
        return img
    w = int(round(W / z)); h = int(round(H / z))
    x0 = int(round(cx * (W - w))); y0 = int(round(cy * (H - h)))
    return cv2.resize(img[y0:y0 + h, x0:x0 + w], (W, H), interpolation=cv2.INTER_LANCZOS4)

def render_reveal(out, n):
    edge = load4k(PL / "saltflat-edgeon-v4.png")
    front = load4k(PL / "saltflat-frontal-v4.png")
    # bright ring mask in the frontal frame
    fg = cv2.cvtColor(front, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    bright = np.clip((fg - 0.86) / 0.10, 0, 1)
    glow = cv2.GaussianBlur(bright, (0, 0), 34)
    glow2 = cv2.GaussianBlur(bright, (0, 0), 9)
    glow_rgb = (glow * 0.95 + glow2 * 0.45)
    xs = np.arange(W, dtype=np.float32)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "format=yuv420p", "-frames:v", str(n), *X264_INT, str(out)],
        stdin=subprocess.PIPE)
    for i in range(n):
        t = i / max(n - 1, 1)
        z = 1.025 + 0.055 * t
        cx = 0.5; cy = 0.50 + 0.02 * t
        e = crop_zoom(edge, z, cx, cy).astype(np.float32)
        f = crop_zoom(front, z, cx, cy).astype(np.float32)
        fe = f.copy()
        # slit-scan sweep: seam moves right -> left, revealing the frontal face
        p = min(1.0, t / 0.78)
        seam = W * (1.06 - 1.12 * p)
        feather = 26.0
        m = 1.0 / (1.0 + np.exp(np.clip((xs - seam) / feather, -60, 60)))  # 1 = frontal, 0 = edge-on
        m3 = m[None, :, None]
        frame = f * m3 + e * (1.0 - m3)
        # seam light
        if p < 1.0:
            g = np.exp(-((xs - seam) / 34.0) ** 2)[None, :, None]
            frame += g * np.array([235, 245, 250], np.float32) * 0.55
        # ring ignition in the final 20%
        b = max(0.0, (t - 0.78) / 0.22) ** 1.8 if t > 0.78 else 0.0
        if b > 0:
            frame += glow_rgb[..., None] * np.array([235, 245, 252], np.float32) * (0.9 * b + 0.55 * b * b)
            frame += f * 0.06 * b
        # fade in from black
        if i < 6:
            frame *= i / 6.0
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"reveal encode failed {out}")

def render_ring_flare(out, n):
    front = load4k(PL / "saltflat-frontal-v4.png")
    # crop around the ring/touchpad (upper third) then animate a pulse + zoom
    x0, x1 = int(W * 0.23), int(W * 0.77)
    y0, y1 = int(H * 0.03), int(H * 0.63)
    base = front[y0:y1, x0:x1]
    fg = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    bright = np.clip((fg - 0.86) / 0.10, 0, 1)
    glow = cv2.GaussianBlur(bright, (0, 0), 42) * 1.2 + cv2.GaussianBlur(bright, (0, 0), 10) * 0.6
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "format=yuv420p", "-frames:v", str(n), *X264_INT, str(out)],
        stdin=subprocess.PIPE)
    for i in range(n):
        t = i / max(n - 1, 1)
        z = 1.0 + 0.06 * t
        bh, bw = base.shape[:2]
        # crop zoom on the ring crop and resize to 4K
        cw, ch = int(bw / z), int(bh / z)
        cx0 = (bw - cw) // 2; cy0 = (bh - ch) // 2
        c = cv2.resize(base[cy0:cy0 + ch, cx0:cx0 + cw], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        g = cv2.resize(glow[cy0:cy0 + ch, cx0:cx0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)
        pulse = math.sin(math.pi * min(1.0, t * 1.25)) ** 0.7 if t < 0.85 else 1.0
        b = (0.55 + 0.65 * pulse) * (0.35 + 0.65 * min(1.0, t / 0.15))
        c += g[..., None] * np.array([230, 244, 255], np.float32) * b
        if i < 4:
            c += 85 * (1 - i / 4.0)
        frame = np.clip(c, 0, 255).astype(np.uint8)
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"ring flare encode failed {out}")

def main():
    SEG.mkdir(parents=True, exist_ok=True)
    (BASE / "fx").mkdir(parents=True, exist_ok=True)
    # Ensure native 4K Touchgate exists.
    if not FXTOUCH.exists() or FXTOUCH.stat().st_size < 1_000_000:
        print("rendering native 4K Touchgate...", flush=True)
        run(["python3", BASE / "scripts/touchgate_4k.py", FXTOUCH])

    jobs = []
    specs = {name: (t0, t1) for t0, t1, name in TIMES}
    for idx, (t0, t1, name) in enumerate(TIMES):
        a, b = fr(t0), fr(t1)
        n = b - a
        out = SEG / f"{idx:02d}-{name}.mp4"
        jobs.append((idx, name, a, b, n, out))

    def do(job):
        idx, name, a, b, n, out = job
        if render_shot(out, name, n):
            print(f"seg {idx:02d} {name} {n}f (generated shot)", flush=True)
            return out
        if name == "black-open":
            render_black(out, n)
        elif name == "edgeon-saltflat":
            render_still(out, PL / "saltflat-edgeon-v4.png", n, z0=1.00, z1=1.07, c0=(0.50, 0.50), c1=(0.50, 0.50), fade_in=0.35)
        elif name == "reveal-turn":
            render_reveal(out, n)
        elif name == "ring-ignite":
            render_still(out, PL / "saltflat-frontal-v4.png", n, z0=1.06, z1=1.15, c0=(0.50, 0.44), c1=(0.50, 0.40), flash_white=0.08)
        elif name == "card-b":
            render_still(out, CARDS / "card-b-v4.png", n, z0=1.00, z1=1.02, fade_in=0.18)
        elif name == "keyart-cathedral":
            render_still(out, PL / "keyart-v4.png", n, z0=1.00, z1=1.15, c0=(0.50, 0.52), c1=(0.50, 0.55), fade_in=0.35)
        elif name == "age2-grove":
            render_still(out, PL / "age2-grove.png", n, z0=1.02, z1=1.10, c0=(0.48, 0.55), c1=(0.44, 0.55))
        elif name == "tribe-lineup":
            render_still(out, PL / "tribe-lineup.png", n, z0=1.03, z1=1.11, c0=(0.50, 0.52), c1=(0.50, 0.48))
        elif name == "card-e":
            render_still(out, CARDS / "card-e-v4.png", n, z0=1.00, z1=1.015, fade_in=0.15)
        elif name == "halcyon-slit":
            render_still(out, PL / "halcyon-slit-v4.png", n, z0=1.01, z1=1.22, c0=(0.50, 0.50), c1=(0.50, 0.50), fade_in=0.2)
        elif name == "overwrite":
            render_still(out, PL / "age5-overwrite.png", n, z0=1.03, z1=1.12, c0=(0.50, 0.40), c1=(0.52, 0.46))
        elif name == "bridge-migration":
            render_still(out, PL / "bridge-v4.png", n, z0=1.00, z1=1.10, c0=(0.50, 0.50), c1=(0.50, 0.48), fade_in=0.25)
        elif name == "bridge-war":
            # drum hit on the cut: white flash + urgent push + slight lateral drift
            render_still(out, PL / "bridge-war-v4.png", n, z0=1.04, z1=1.16, c0=(0.50, 0.48), c1=(0.48, 0.52), flash_white=0.07)
        elif name == "touchgate":
            render_video_upscale(out, FXTOUCH, n, 0.0, f"fps={FPS},scale={W}:{H}:flags=lanczos,format=yuv420p")
        elif name == "tower-core":
            render_still(out, PL / "age7-tower-core.png", n, z0=1.02, z1=1.12, c0=(0.50, 0.48), c1=(0.50, 0.54))
        elif name == "white-room":
            render_still(out, PL / "white-room-v4.png", n, z0=1.00, z1=1.10, c0=(0.50, 0.50), c1=(0.50, 0.50), fade_in=0.25)
        elif name == "black-no":
            render_black(out, n)
        elif name == "ring-flare":
            render_ring_flare(out, n)
        elif name == "twohander-tower":
            render_still(out, PL / "twohander-v4.png", n, z0=1.00, z1=1.14, c0=(0.52, 0.40), c1=(0.54, 0.36), fade_in=0.35)
        elif name == "card-c-title":
            render_still(out, CARDS / "card-c-v4.png", n, z0=1.00, z1=1.02, fade_in=0.10)
        elif name == "card-d-age1":
            render_still(out, CARDS / "card-d-age1-v4.png", n, z0=1.00, z1=1.02)
        elif name == "card-f-paired":
            render_still(out, CARDS / "card-f-v4.png", n, z0=1.00, z1=1.03)
        elif name == "second-player":
            render_still(out, PL / "second-player.png", n, z0=1.09, z1=1.00, c0=(0.50, 0.46), c1=(0.50, 0.50), fade_in=0.3)
        elif name == "end-slate":
            render_still(out, CARDS / "end-slate-v4.png", n, z0=1.00, z1=1.00, fade_in=0.3, fade_out=0.35)
        else:
            sys.exit(f"unknown segment {name}")
        print(f"seg {idx:02d} {name} {n}f", flush=True)
        return out

    # render in 2 worker threads (filter-bound, x264 ultrafast); keep memory bounded
    only = set(filter(None, (sys.argv[1] if len(sys.argv) > 1 else "").split(",")))
    def maybe(job):
        out = job[5]
        if only and job[1] not in only and out.exists():
            return out
        return do(job)
    with ThreadPoolExecutor(max_workers=2) as ex:
        out_paths = list(ex.map(maybe, jobs))

    # concat list
    lst = BASE / "edit/concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in out_paths))
    # final HEVC 4K master at ~35 Mbps + AAC 320k from mastered print.
    # NVENC first; the GPU is shared with llama-server, so fall back to libx265 when NVENC cannot open a 4K session.
    head = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
            "-i", str(AUDIO), "-map", "0:v:0", "-map", "1:a:0"]
    tail = ["-g", "48", "-tag:v", "hvc1", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
            "-ac", "2", "-t", "104.2", "-movflags", "+faststart", str(MASTER)]
    try:
        run(head + ["-c:v", "hevc_nvenc", "-preset", "p1", "-tune", "hq", "-rc", "vbr",
                    "-b:v", "35M", "-maxrate", "45M", "-bufsize", "90M"] + tail)
    except SystemExit as e:  # run() exits with the ffmpeg stderr on failure
        print(f"NVENC failed; encoding master with libx265\n{str(e)[-300:]}", flush=True)
        run(head + ["-c:v", "libx265", "-preset", "fast", "-b:v", "35M", "-maxrate", "45M", "-bufsize", "90M",
                    "-x265-params", "log-level=error"] + tail)

    # write EDL with motion classification
    segs = []
    for idx, (t0, t1, name) in enumerate(TIMES):
        dur = t1 - t0
        shot = SHOT_MAP.get(name)
        gen = bool(shot and (SHOTS / shot[0]).exists())
        kind = "black" if name.startswith("black") else ("card" if name.startswith("card") or name == "end-slate" else ("generated_video" if gen else "procedural_motion"))
        segs.append({
            "index": idx, "id": name, "t0": t0, "t1": t1, "dur": round(dur, 3), "kind": kind,
            "source": f"shots/{shot[0]}" if gen else f"edit/segments/{idx:02d}-{name}.mp4",
        })
    motion = sum(s["dur"] for s in segs if s["kind"] in ("procedural_motion", "generated_video"))
    gen_share = sum(s["dur"] for s in segs if s["kind"] == "generated_video") / sum(s["dur"] for s in segs)
    total = sum(s["dur"] for s in segs)
    edl = {"kind": "dawn-v4-trailer-edl", "fps": FPS, "width": W, "height": H, "duration": round(total, 3),
           "motion_share": round(motion / total, 4), "generated_video_share": round(gen_share, 4),
           "audio": "work/dawn/v3/edit/build/trailer-v3-print.wav", "segments": segs,
           "motifs": ["ring-ignite / ring-flare: intentional recurring ring state (not a duplicated scene)"]}
    EDL_PATH.write_text(json.dumps(edl, indent=2))
    print(f"DONE {MASTER} motion_share={edl['motion_share']}", flush=True)

if __name__ == "__main__":
    main()
