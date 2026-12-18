"""White room, 1920x1080 @24, 6 s. Local, deterministic, $0, text-free.
Luminous ivory void; floating obsidian 4:9 slab silhouette drifting slowly; one thin closed
bone-white ring orbiting it (back arc occluded by the slab, front arc crossing it); soft floor
shadow; slow push-in. Shapes are analytic signed-distance fields with 1-px coverage AA,
graded in float, then monochrome grain + triangular dither before 8-bit (no banding).
Usage: python3 white_room.py OUT.mp4
"""
import subprocess, sys
import numpy as np

OW, OH, FPS, SECS = 1920, 1080, 24, 6
N = FPS * SECS
HX = OH  # scene unit = frame height

ys, xs = np.mgrid[0:OH, 0:OW].astype(np.float32)
X0, Y0 = (xs - (OW - 1) / 2) / HX, (ys - (OH - 1) / 2) / HX   # centred, height units
PX = 1.0 / HX

BONE = np.array([240, 235, 223], np.float32) / 255
OBS = np.array([10, 10, 12], np.float32) / 255
TOP = np.array([255, 255, 253], np.float32) / 255
LOW = np.array([246, 243, 235], np.float32) / 255


def ease(f):
    f = np.clip(f, 0, 1)
    return f * f * (3 - 2 * f)


def cover(sd, px):  # signed distance (negative inside) -> coverage
    return np.clip(0.5 - sd / px, 0, 1)


ff = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "grain", "-pix_fmt", "yuv420p",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
     "-movflags", "+faststart", sys.argv[1]], stdin=subprocess.PIPE)

for i in range(N):
    t = i / FPS
    p = i / (N - 1)
    zoom = 1.0 + 0.055 * ease(p)                  # slow push
    X, Y = X0 / zoom, Y0 / zoom + 0.004 * p       # camera tilts a hair down as it pushes
    px = PX / zoom

    # --- void: luminous top, ivory floor band with a very soft horizon ---------------------
    hz = 0.19
    g = ease((Y - (hz - 0.30)) / 0.60)
    img = TOP * (1 - g[..., None]) + LOW * g[..., None]
    vig = 1 - 0.035 * np.clip((X * X * 0.55 + Y * Y) / 0.45, 0, 1)
    img = img * vig[..., None]

    # --- slab: 4:9, floating, slow lateral drift and breath ------------------------------
    sh = 0.44
    sw = sh * 4 / 9
    scx = -0.028 + 0.050 * ease(p)
    scy = -0.035 + 0.006 * np.sin(2 * np.pi * t / 6.0)
    # floor contact shadow (soft gaussian ellipse, tracks slab)
    lift = (hz + 0.06) - (scy + sh / 2)
    shx, shy = (X - scx) / (sw * 1.6), (Y - (hz + 0.06)) / 0.018
    shadow = 0.16 * np.exp(-(shx * shx + shy * shy)) * (1 - 2.5 * lift) * ease((t - 0.15) / 1.1)
    img = img * (1 - np.clip(shadow, 0, 0.2))[..., None]

    # ring geometry: tilted circle around the slab's upper third
    rcx, rcy = scx, scy - sh * 0.08
    ra = 0.30
    rb = 0.062 + 0.010 * np.sin(2 * np.pi * (t / 6.0) + 0.6)
    qx, qy = (X - rcx) / ra, (Y - rcy) / rb
    q = np.sqrt(qx * qx + qy * qy) + 1e-6
    grad = np.sqrt((qx / ra) ** 2 + (qy / rb) ** 2) / q + 1e-6
    rdist = np.abs(q - 1) / grad - 0.85 * px     # ~1.7 px line
    ring = cover(rdist, px) * ease((t - 0.4) / 1.2)
    # soft feather so the hand-off at the ring's extremes is not a hard step
    front = np.clip(0.5 + (Y - rcy) / (rb * 0.08), 0, 1)

    # back arc (behind slab)
    img = img * (1 - (ring * (1 - front))[..., None]) + BONE * (ring * (1 - front))[..., None] * 0.985

    # slab silhouette with a faint top-lit sheen (mass, not flatness)
    dx, dy = np.abs(X - scx) - sw / 2, np.abs(Y - scy) - sh / 2
    sd = np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) + np.minimum(np.maximum(dx, dy), 0)
    a = cover(sd, px) * ease((t - 0.15) / 1.1)   # slab resolves out of the white
    sheen = 0.020 * np.clip(1 - (Y - (scy - sh / 2)) / sh, 0, 1) + 0.010 * np.clip((X - scx) / sw + 0.5, 0, 1)
    slab = OBS + sheen[..., None]
    img = img * (1 - a[..., None]) + slab * a[..., None]

    # front arc (over slab)
    rf = (ring * front)[..., None]
    img = img * (1 - rf) + BONE * rf

    # grain (monochrome, gentle) + TPDF dither
    rng = np.random.default_rng(7000 + i)
    img = img + rng.normal(0, 1.3 / 255, (OH, OW, 1)).astype(np.float32)
    img = img + (rng.random((OH, OW, 1), np.float32) - rng.random((OH, OW, 1), np.float32)) / 255
    ff.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
ff.stdin.close()
sys.exit(ff.wait())
