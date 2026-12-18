"""Touchgate slit-scan corridor, 1920x1080 @24, 10 s. Local, deterministic, $0.
Derived from r19 slitscan.py/glyphsrc.py (recon 19-2001-craft.md section 3).
Two mirrored walls of streaming light; column distance d from centre -> depth z = F/d;
texture u = z*k + scroll, rows scaled by F/d. Texture = real JetBrains Mono NL Nerd Font Mono
glyph streams of human inputs (ASCII only). 2x spatial SSAA (render 3840x2160, box-downsample)
plus 4 temporal sub-frames per output frame (slit exposure smear). Raw frames piped to ffmpeg.
Usage: python3 touchgate_slitscan.py OUT.mp4
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Bold.ttf"
OW, OH, FPS, SECS, SS, SUB = 1920, 1080, 24, 10, 2, 4
W, H, N = OW * SS, OH * SS, FPS * SECS

# --- glyph source texture (grayscale) -------------------------------------------------
SW, SH = 4096, 2048
LINES = ["ls -la ~/dreams", "why is the sky dark", "press X to continue", "git commit -m 'hold'",
         "please let the lights come back", "sudo make me a sandwich", "A A B B START",
         "hello? is anyone there", "rm -rf /fear", "search: how to forgive", "WASD WASD WASD",
         "goodnight 3:14am", "are you awake?", "undo undo undo", "ping home", "I miss you",
         "continue? Y/N", "cd ..", "save game", "what time is it there", ">_", "teach me", "..."]
src_im = Image.new("L", (SW, SH), 0)
dr = ImageDraw.Draw(src_im)
font = ImageFont.truetype(FONT, 40)
rng = np.random.default_rng(1968)
y = 0
while y < SH:
    x = -int(rng.integers(0, 600))
    while x < SW:
        s = LINES[rng.integers(len(LINES))] + "   "
        dr.text((x, y), s, fill=int(rng.integers(110, 256)), font=font)
        x += int(dr.textlength(s, font=font))
    y += 48
src = np.asarray(src_im, dtype=np.float32).ravel() / 255.0

# --- static geometry (render resolution) ------------------------------------------------
cx, cy = (W - 1) / 2, (H - 1) / 2
xs = np.arange(W, dtype=np.float32) - cx
ys = np.arange(H, dtype=np.float32)[:, None] - cy
d = np.maximum(np.abs(xs), 1.5)
F = H * 0.45
z = F / d                                                   # per-column depth
vrow = (((ys / d[None, :]) * F * 0.9 + SH / 2).astype(np.int64) % SH).astype(np.int32) * SW
side = xs < 0
zbase = z * SW * 0.08

# --- output-resolution colour fields ----------------------------------------------------
oxs = np.abs(np.arange(OW, dtype=np.float32) - (OW - 1) / 2)
fade = np.clip((oxs - 1) / (OW * 0.08), 0, 1) ** 1.3      # black slot at vanishing line
depth = np.clip(1 - oxs / (OW / 2), 0, 1) ** 0.6           # 0 at frame edge, 1 at slot
C = {k: np.array(v, np.float32) / 255 for k, v in dict(
    bone=(240, 235, 223), teal=(39, 217, 201), amber=(223, 165, 77),
    crimson=(214, 28, 38), white=(255, 255, 255)).items()}
# no teal<->amber adjacency (linear mix passes through green); crimson only as a brief slot
KEYS = [(0.0, "bone"), (2.0, "teal"), (3.6, "white"), (5.0, "amber"), (6.3, "crimson"),
        (7.2, "amber"), (8.5, "bone"), (10.0, "white"), (99, "white")]


def hue(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t <= t1:
            f = np.clip((t - t0) / (t1 - t0), 0, 1)
            f = f * f * (3 - 2 * f)
            return C[a] * (1 - f) + C[b] * f
    return C["white"]


def speed(t):  # texture px per output frame: ease in, then lean on the throttle
    return 60 + 140 * np.clip(t / 6.0, 0, 1) ** 1.5


scroll = np.concatenate([[0], np.cumsum([speed(i / FPS) for i in range(N)])])

ff = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
     "-filter_complex",
     "[0:v]format=gbrp,split[a][b];[b]gblur=sigma=10[g];[a][g]blend=all_mode=screen:all_opacity=0.35,format=yuv420p",
     "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
     "-movflags", "+faststart", sys.argv[1]], stdin=subprocess.PIPE)

for i in range(N):
    acc = np.zeros((H, W), np.float32)
    for s in range(SUB):
        t = scroll[i] + (scroll[i + 1] - scroll[i]) * s / SUB
        u = ((zbase + t) % SW).astype(np.int32)
        u = np.where(side, SW - 1 - u, u)
        acc += src[vrow + u[None, :]]
    lum = acc.reshape(OH, SS, OW, SS).mean(axis=(1, 3)) / SUB
    ts = i / FPS
    near, far = hue(ts), hue(ts + 1.2)
    tint = near[None, :] * (1 - depth[:, None]) + far[None, :] * depth[:, None]   # (OW,3)
    gain = 1.2 * min(1.0, i / 12)                                                   # 0.5 s rise
    img = lum[..., None] * (tint * fade[:, None])[None] * gain
    img += np.random.default_rng(i).normal(0, 0.6 / 255, (OH, OW, 1)).astype(np.float32)
    ff.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
ff.stdin.close()
sys.exit(ff.wait())
