#!/usr/bin/env python3
"""Deterministic local VFX overlay generator for the lunar spellcast slice.

No external assets, no text, no people, no paid calls. Pure numpy/PIL.
Outputs RGBA PNGs:
  - lunar-sigil.png  1024x1024  glowing ring + crescent + sigil ticks + stars
  - chidori-bolt.png 1024x384   horizontal electric bolt streaks
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent
CYAN = (0xA3, 0xF9, 0xFD)
MAGENTA = (0xF0, 0x7D, 0xEC)
WHITE = (0xFF, 0xFF, 0xFF)
BLUE = (0x6E, 0x89, 0xE5)
AMBER = (0xEE, 0xAC, 0x79)
RED = (0xDE, 0x56, 0x6A)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def over(dst: np.ndarray, color: tuple[int, int, int], alpha: np.ndarray) -> None:
    """Alpha-composite straight-color layer over RGBA float array (0..255 premult not used)."""
    a = np.clip(alpha, 0.0, 1.0)[..., None]
    src = np.array([color[0] / 255.0, color[1] / 255.0, color[2] / 255.0], dtype=np.float32)
    # straight alpha "over": out_a = sa + da*(1-sa); out_rgb = (src*sa + dst_rgb*da*(1-sa))/out_a
    da = dst[..., 3:4]
    out_a = a + da * (1.0 - a)
    rgb = (src * a + dst[..., :3] * da * (1.0 - a)) / np.maximum(out_a, 1e-6)
    dst[..., :3] = np.where(out_a > 1e-6, rgb, 0.0)
    dst[..., 3:4] = out_a


def blur_alpha(alpha: np.ndarray, radius: float) -> np.ndarray:
    img = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), mode="L")
    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(img, dtype=np.float32) / 255.0


def add_dark_halo(canvas: np.ndarray, blur_px: float, strength: float) -> np.ndarray:
    """Composite a soft dark halo behind the bright layer for contrast on white scenes."""
    halo = np.clip(blur_alpha(canvas[..., 3], blur_px) * strength, 0.0, 1.0)[..., None]
    src = np.array([0x07 / 255.0, 0x05 / 255.0, 0x06 / 255.0], dtype=np.float32)
    sa = canvas[..., 3:4]
    out_a = sa + halo * (1.0 - sa)
    rgb = (canvas[..., :3] * sa + src * halo * (1.0 - sa)) / np.maximum(out_a, 1e-6)
    out = np.zeros_like(canvas)
    out[..., :3] = np.where(out_a > 1e-6, rgb, 0.0)
    out[..., 3:4] = out_a
    return out


def make_sigil() -> None:
    # Draw at 2x (2048) then downsample to 1024 for AA.
    S = 2
    N = 1024 * S
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    dx = (xx - c) / S
    dy = (yy - c) / S
    r = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)
    canvas = np.zeros((N, N, 4), dtype=np.float32)

    def ring(radius: float, width: float, color, opacity: float, glow: float = 0.0, glow_radius: float = 0.0):
        line = np.abs(r - radius)
        core = 1.0 - smoothstep(width * 0.5 - 0.6, width * 0.5 + 0.6, line)
        # subtle inner falloff
        core = core * opacity
        if glow > 0:
            g = np.exp(-((line / max(glow_radius, 1e-3)) ** 2)) * glow
            over(canvas, color, g)
        over(canvas, color, core)

    # soft radial aura behind everything (bounded so outer margins stay transparent)
    aura = np.exp(-((r / 330.0) ** 2)) * 0.16 * (1.0 - smoothstep(440.0, 490.0, r))
    over(canvas, BLUE, aura)
    halo = np.exp(-((np.abs(r - 415.0) / 26.0) ** 2)) * 0.30
    over(canvas, CYAN, halo)
    halo2 = np.exp(-((np.abs(r - 370.0) / 16.0) ** 2)) * 0.18
    over(canvas, MAGENTA, halo2)

    ring(420.0, 7.0, CYAN, 0.95, glow=0.38, glow_radius=16.0)
    ring(420.0, 1.6, WHITE, 0.55)
    ring(374.0, 3.0, MAGENTA, 0.88, glow=0.18, glow_radius=10.0)
    ring(300.0, 1.8, CYAN, 0.50)
    ring(214.0, 2.2, MAGENTA, 0.60, glow=0.10, glow_radius=8.0)

    # dashed inner ring r=250: 24 arcs
    seg = 1.0 - smoothstep(2.3, 3.1, np.abs(r - 252.0))
    dash = (np.sin(theta * 24.0) > 0.15).astype(np.float32)
    over(canvas, CYAN, seg * dash * 0.65)

    # radial ticks outside outer ring
    ticks = np.zeros((N, N), dtype=np.float32)
    tick_r0, tick_r1 = 434.0, 456.0
    radial = (r >= tick_r0) & (r <= tick_r1)
    ang_step = 2 * math.pi / 72.0
    phase = (theta + math.pi) % ang_step
    for k in range(72):
        a = -math.pi + k * ang_step
        delta = np.abs(((theta - a + math.pi) % (2 * math.pi)) - math.pi)
        width_px = 2.4 if k % 6 else 4.0
        arc = (1.0 - smoothstep(width_px * 0.5 - 0.4, width_px * 0.5 + 0.4, delta * r))
        r_end = tick_r1 if k % 6 else 468.0
        band = smoothstep(tick_r0 - 1.0, tick_r0 + 1.0, r) * (1.0 - smoothstep(r_end - 1.0, r_end + 1.0, r))
        ticks = np.maximum(ticks, arc * band)
    over(canvas, CYAN, ticks * 0.85)
    # accent major ticks magenta
    major = np.zeros((N, N), dtype=np.float32)
    for k in range(0, 72, 6):
        a = -math.pi + k * ang_step
        delta = np.abs(((theta - a + math.pi) % (2 * math.pi)) - math.pi)
        arc = (1.0 - smoothstep(2.2, 3.2, delta * r))
        band = smoothstep(tick_r0 - 1.0, tick_r0 + 1.0, r) * (1.0 - smoothstep(467.0, 470.0, r))
        major = np.maximum(major, arc * band)
    over(canvas, MAGENTA, major * 0.9)

    # dots between ring 374 and 420
    dots = np.zeros((N, N), dtype=np.float32)
    for k in range(12):
        a = k * (2 * math.pi / 12) + math.pi / 12
        px, py = 398.0 * math.cos(a), 398.0 * math.sin(a)
        d = np.hypot(dx - px, dy - py)
        dots = np.maximum(dots, 1.0 - smoothstep(5.0, 6.8, d))
    over(canvas, WHITE, dots * 0.9)

    # Crescent moon: disc A minus offset disc B (coordinates are centered offsets)
    ax, ay, ar = -12.0, 0.0, 188.0
    bx, by, br = 44.0, -34.0, 166.0
    da = np.hypot(dx - ax, dy - ay)
    db = np.hypot(dx - bx, dy - by)
    disc_a = 1.0 - smoothstep(ar - 1.2, ar + 1.2, da)
    disc_b = 1.0 - smoothstep(br - 1.2, br + 1.2, db)
    crescent = np.clip(disc_a * (1.0 - disc_b), 0.0, 1.0)
    cres_glow = blur_alpha(crescent, 14.0 * S)
    over(canvas, CYAN, cres_glow * 0.55)
    # gradient-ish fill: white core to cyan rim via second mask
    over(canvas, CYAN, crescent * 0.96)
    inner_r = 1.0 - smoothstep(ar - 34.0, ar - 6.0, da)
    over(canvas, WHITE, crescent * inner_r * 0.65)
    # thin magenta crescent outline on outer edge
    rim = crescent * smoothstep(ar - 6.0, ar - 1.0, da)
    over(canvas, MAGENTA, rim * 0.75)

    # small full-moon dot in the crescent opening
    dx2, dy2 = 92.0, -66.0
    d2 = np.hypot(dx - dx2, dy - dy2)
    dot = 1.0 - smoothstep(30.0, 32.5, d2)
    over(canvas, MAGENTA, blur_alpha(dot, 10.0 * S) * 0.6)
    over(canvas, WHITE, dot * 0.95)
    over(canvas, CYAN, (1.0 - smoothstep(20.0, 26.0, d2)) * dot * 0.35)

    # orbital ellipse arcs (tilted)
    ang = math.radians(-28.0)
    ex = dx * math.cos(ang) - dy * math.sin(ang)
    ey = dx * math.sin(ang) + dy * math.cos(ang)
    ell = np.abs(np.sqrt((ex / 318.0) ** 2 + (ey / 118.0) ** 2) - 1.0)
    ell_line = (1.0 - smoothstep(0.0022, 0.0040, ell)) * 0.55
    # mask to keep only left/right arcs
    mask_arc = (np.abs(ex) > 90.0).astype(np.float32)
    over(canvas, CYAN, ell_line * mask_arc)

    # four-point sparkles scattered deterministically in annulus
    stars = [
        (0, -337, 24), (0, 337, 24),
        (-337, 0, 22), (337, 0, 22),
        (-238, -238, 15), (238, -238, 15),
        (-238, 238, 15), (238, 238, 15),
        (150, -250, 10), (-160, 245, 10),
    ]
    sparkle = np.zeros((N, N), dtype=np.float32)
    for sx, sy, size in stars:
        u = np.abs(dx - sx) / size
        v = np.abs(dy - sy) / size
        # 4-point star: |x|^0.55 + |y|^0.55 <= 1
        val = np.clip(1.0 - (np.power(u, 0.55) + np.power(v, 0.55)), 0.0, 1.0)
        sparkle = np.maximum(sparkle, np.clip(val * 4.0, 0.0, 1.0))
    over(canvas, CYAN, blur_alpha(sparkle, 5.0 * S) * 0.45)
    over(canvas, WHITE, sparkle * 0.92)

    # soft dark halo behind the luminous layer (visible mostly over white/bright scenes)
    canvas = add_dark_halo(canvas, blur_px=9.0 * S, strength=0.55)

    # convert to 8-bit RGBA and downsample
    rgba8 = np.zeros((N, N, 4), dtype=np.uint8)
    rgba8[..., :3] = np.clip(canvas[..., :3] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba8[..., 3] = np.clip(canvas[..., 3] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    # zero rgb where alpha is 0 for clean transparent PNG
    rgba8[rgba8[..., 3] == 0] = 0
    img = Image.fromarray(rgba8, mode="RGBA").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(img).copy()
    arr[arr[..., 3] < 2] = 0
    Image.fromarray(arr, mode="RGBA").save(OUT / "lunar-sigil.png", optimize=True)


def make_bolt() -> None:
    S = 3
    W, H = 1024 * S, 384 * S
    layers = []  # (color, list of polylines, width, opacity, blur)

    def zigzag(y0, x0, x1, amp, seed, steps):
        rng = np.random.default_rng(seed)
        pts = []
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            env = math.sin(math.pi * t) ** 0.6
            # jagged between alternating offsets, with occasional long spike
            jitter = rng.uniform(-1.0, 1.0)
            y = y0 + amp * env * (jitter if i % 2 else jitter * 0.35)
            pts.append((x * S, y * S))
        return pts

    def draw_layer(color, lines, width, blur=0.0, opacity=1.0):
        img = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(img)
        for pts in lines:
            d.line(pts, fill=255, width=int(round(width * S)), joint="curve")
            # spark dots at vertices
            for (px, py) in pts[:: max(1, len(pts) // 6)]:
                rr = width * S * 0.55
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=255)
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(radius=blur * S))
        a = (np.asarray(img, dtype=np.float32) / 255.0) * opacity
        return a

    canvas_alpha = np.zeros((H, W), dtype=np.float32)
    # composite on black using screen-like packing: just store premultiplied color
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    alpha = np.zeros((H, W), dtype=np.float32)

    def comp(color, a):
        nonlocal rgb, alpha
        col = np.array(color, dtype=np.float32) / 255.0
        # standard over with straight color
        out_a = np.clip(a + alpha * (1 - a), 0, 1)
        rgb = (col[None, None, :] * a[..., None] + rgb * alpha[..., None] * (1 - a[..., None])) / np.maximum(out_a[..., None], 1e-6)
        alpha = out_a

    # three main bolts
    bolt_specs = [
        (192, 40, 984, 96, 7, 22),
        (150, 70, 950, 70, 11, 26),
        (238, 60, 975, 82, 23, 24),
    ]
    glow_lines, core_lines, thin_lines = [], [], []
    for (y0, x0, x1, amp, seed, steps) in bolt_specs:
        pts = zigzag(y0, x0, x1, amp, seed, steps)
        glow_lines.append(pts)
        core_lines.append(pts)
    # branches
    rng = np.random.default_rng(99)
    for k in range(6):
        bx = 160 + k * 130 + rng.uniform(-25, 25)
        by = 192 + rng.uniform(-55, 55)
        ex = bx + rng.uniform(60, 150)
        ey = by + rng.uniform(-95, 95)
        ey = float(np.clip(ey, 55, 330))
        mid = ((bx + ex) / 2 + rng.uniform(-18, 18), (by + ey) / 2 + rng.uniform(-22, 22))
        thin_lines.append([(bx * S, by * S), (mid[0] * S, mid[1] * S), (ex * S, ey * S)])

    comp(BLUE, draw_layer(BLUE, glow_lines + thin_lines, 18, blur=14, opacity=0.55))
    comp(CYAN, draw_layer(CYAN, glow_lines, 9, blur=5, opacity=0.85))
    comp(MAGENTA, draw_layer(MAGENTA, thin_lines, 5, blur=2.2, opacity=0.55))
    comp(WHITE, draw_layer(WHITE, core_lines, 3, blur=0.35, opacity=0.95))
    comp(CYAN, draw_layer(CYAN, thin_lines, 1.6, blur=0.2, opacity=0.85))

    # a few spark dots
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(1234)
    for _ in range(28):
        x = rng.uniform(70, 954) * S
        y = rng.uniform(70, 314) * S
        rr = rng.uniform(2.0, 5.5) * S
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    comp(CYAN, (np.asarray(img.filter(ImageFilter.GaussianBlur(1.0 * S)), dtype=np.float32) / 255.0) * 0.7)

    canvas_b = np.zeros((H, W, 4), dtype=np.float32)
    canvas_b[..., :3] = rgb
    canvas_b[..., 3] = alpha
    canvas_b = add_dark_halo(canvas_b, blur_px=5.0 * S, strength=0.58)
    rgb = canvas_b[..., :3]
    alpha = canvas_b[..., 3]
    rgba8 = np.zeros((H, W, 4), dtype=np.uint8)
    rgba8[..., :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba8[..., 3] = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba8[rgba8[..., 3] == 0] = 0
    out = Image.fromarray(rgba8, mode="RGBA").resize((1024, 384), Image.LANCZOS)
    arr = np.asarray(out).copy()
    arr[arr[..., 3] == 0] = 0
    Image.fromarray(arr, mode="RGBA").save(OUT / "chidori-bolt.png", optimize=True)


if __name__ == "__main__":
    make_sigil()
    make_bolt()
    for name in ("lunar-sigil.png", "chidori-bolt.png"):
        p = OUT / name
        im = Image.open(p)
        print(name, im.size, im.mode, p.stat().st_size)
