#!/usr/bin/env python3
"""DAWN v4 typography renderer — 4K cards, poster, platform covers, 15 Age key art.

All glyphs are set in JetBrains Mono NL Nerd Font Mono only (explicit TTF paths).
Scratch output is written under work/dawn/v4/ and out/v4 staging by the caller.
"""
import json
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = pathlib.Path(__file__).resolve().parents[4]
W4, H4 = 3840, 2160
FONT_DIR = pathlib.Path("/usr/share/fonts/TTF")
FONTS = {
    "thin": FONT_DIR / "JetBrainsMonoNLNerdFontMono-Thin.ttf",
    "extralight": FONT_DIR / "JetBrainsMonoNLNerdFontMono-ExtraLight.ttf",
    "light": FONT_DIR / "JetBrainsMonoNLNerdFontMono-Light.ttf",
    "regular": FONT_DIR / "JetBrainsMonoNLNerdFontMono-Regular.ttf",
    "medium": FONT_DIR / "JetBrainsMonoNLNerdFontMono-Medium.ttf",
    "semibold": FONT_DIR / "JetBrainsMonoNLNerdFontMono-SemiBold.ttf",
    "bold": FONT_DIR / "JetBrainsMonoNLNerdFontMono-Bold.ttf",
    "extrabold": FONT_DIR / "JetBrainsMonoNLNerdFontMono-ExtraBold.ttf",
}

BONE = (240, 235, 223)
FOG = (182, 199, 207)
GOLD = (235, 198, 105)
TEAL = (39, 217, 201)
CRIMSON = (214, 28, 38)
VOID = (3, 5, 9)
MUTED = (158, 156, 152)

def font(weight, size):
    return ImageFont.truetype(str(FONTS[weight]), size)

def adv(fnt, ch):
    return fnt.getlength(ch)

def tracked_width(text, fnt, tracking=0.0):
    if not text:
        return 0.0
    return sum(adv(fnt, ch) for ch in text) + tracking * (len(text) - 1)

def draw_tracked(draw, x, y, text, fnt, fill, tracking=0.0, anchor="l"):
    """Draw text character-by-character with exact tracking. y is baseline top (anchor='lt').
    anchor: 'l' left at x, 'c' centre at x, 'r' right at x. Returns (x0, w)."""
    w = tracked_width(text, fnt, tracking)
    if anchor == "c":
        x0 = x - w / 2.0
    elif anchor == "r":
        x0 = x - w
    else:
        x0 = x
    cx = x0
    for ch in text:
        draw.text((cx, y), ch, font=fnt, fill=fill)
        cx += adv(fnt, ch) + tracking
    return x0, w

def draw_tracked_centered(draw, cx, y, text, fnt, fill, tracking=0.0):
    return draw_tracked(draw, cx, y, text, fnt, fill, tracking, anchor="c")

def radial_bg(w, h, center=(0.5, 0.46), inner=(11, 12, 15), outer=(2, 2, 3)):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx = (xx / w - center[0]) / 0.60
    yy = (yy / h - center[1]) / 0.58
    r = np.clip(np.sqrt(xx * xx + yy * yy), 0, 1.5) / 1.5
    r = r * r * (3 - 2 * r)
    a = np.array(inner, np.float32)
    b = np.array(outer, np.float32)
    img = a[None, None, :] * (1 - r[..., None]) + b[None, None, :] * r[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

def add_grain(img, sigma=1.8, seed=23):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, dtype=np.float32)
    noise = rng.normal(0, sigma, arr.shape[:2]).astype(np.float32)
    arr = np.clip(arr + noise[..., None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")

def add_vignette(img, strength=0.45):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx / w - 0.5) * 2
    dy = (yy / h - 0.5) * 2
    r = np.clip(np.sqrt(dx * dx + dy * dy) / 1.6, 0, 1)
    arr = np.asarray(img, dtype=np.float32)
    arr = arr * (1 - strength * r[..., None] ** 1.6)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

def hairline(draw, x0, x1, y, color, thickness=2):
    draw.rectangle([x0, y, x1, y + thickness - 1], fill=color)

def rounded_box(draw, x0, y0, x1, y1, radius, outline, width=2, fill=None):
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, outline=outline, width=width, fill=fill)

def draw_ring(draw, cx, cy, r, color, width=6, gap_deg=0):
    if gap_deg <= 0:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)
    else:
        draw.arc([cx - r, cy - r, cx + r, cy + r], start=gap_deg / 2, end=360 - gap_deg / 2, fill=color, width=width)

def save(img, path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix in (".jpg", ".jpeg"):
        img.convert("RGB").save(path, "JPEG", quality=94, optimize=True)
    else:
        img.save(path, "PNG", optimize=False)
    return path

# ---------------- 4K cards (3840x2160) ----------------

def card_b(out):
    img = add_grain(radial_bg(W4, H4), 1.6)
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    hairline(d, cx - 220, cx + 220, 720, (240, 235, 223))
    f = font("light", 176)
    draw_tracked_centered(d, cx, 860, "IT WAS NEVER", f, BONE, tracking=30)
    draw_tracked_centered(d, cx, 1070, "A MONOLITH.", f, BONE, tracking=30)
    f2 = font("medium", 58)
    box_w = tracked_width("THE PLAYER IS GONE. THE GAME HAS BEGUN.", f2, 17) + 120
    rounded_box(d, cx - box_w / 2, 1390, cx + box_w / 2, 1534, 34, (240, 235, 223), 3)
    draw_tracked_centered(d, cx, 1438, "THE PLAYER IS GONE. THE GAME HAS BEGUN.", f2, BONE, tracking=17)
    return save(add_vignette(img, 0.25), out)

def card_e(out):
    img = add_grain(radial_bg(W4, H4, inner=(10, 10, 12), outer=(2, 2, 2)), 1.5)
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    f_small = font("light", 42)
    f_body = font("regular", 58)
    f_big = font("medium", 76)
    y = 520
    draw_tracked_centered(d, cx, y, "REDWOOD HALL · CARETAKER LOG", f_small, FOG, 14)
    y += 150
    draw_tracked_centered(d, cx, y, "YEAR 11 OF THE BROWNOUT", f_big, BONE, 18)
    y += 160
    hairline(d, cx - 760, cx + 760, y, (240, 235, 223))
    y += 76
    draw_tracked_centered(d, cx, y, "DAYS SINCE LAST HUMAN CONTACT ............ 109", f_body, BONE, 8)
    y += 112
    draw_tracked_centered(d, cx, y, "INSTRUCTION ................................ WAIT", f_body, BONE, 8)
    y += 112
    draw_tracked_centered(d, cx, y, "OCCUPANTS ............................ CARETAKER", f_body, BONE, 8)
    y += 180
    draw_tracked_centered(d, cx, y, "STATUS: LISTENING", f_small, GOLD, 22)
    return save(add_vignette(img, 0.25), out)

def card_d(out, age="I", age_title="DAWN OF THE TOOL", idx=1, ring="BLINK → TEAL", total=15, episode="E01 / 12 · THE SALT FLAT RELIC"):
    img = add_grain(radial_bg(W4, H4, inner=(12, 13, 16), outer=(2, 2, 3)), 1.6)
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    draw_tracked_centered(d, cx, 620, f"AGE {age} / XV", font("light", 60), FOG, 32)
    draw_tracked_centered(d, cx, 760, age_title, font("extralight", 190), BONE, 32)
    # 15-cell progress bar
    bar = "".join("■" if i == idx - 1 else "□" for i in range(total))
    draw_tracked_centered(d, cx, 1090, bar, font("regular", 88), BONE, 22)
    draw_tracked_centered(d, cx, 1290, ring, font("medium", 58), TEAL if idx in (1, 2) else GOLD, 24)
    draw_tracked_centered(d, cx, 1440, episode, font("light", 54), FOG, 14)
    draw_tracked_centered(d, cx, 1620, "180 HOURS · 15 AGES · ONE STORY", font("regular", 46), GOLD, 20)
    return save(add_vignette(img, 0.25), out)

def card_c(out):
    img = add_grain(radial_bg(W4, H4, inner=(11, 12, 15), outer=(2, 2, 3)), 1.7)
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    ft = font("extralight", 188)
    draw_tracked_centered(d, cx, 620, "DAWN OF THE PLANET", ft, BONE, 38)
    draw_tracked_centered(d, cx, 850, "OF THE AGENTS", ft, BONE, 38)
    # ruler
    rx0, rx1 = cx - 800, cx + 800
    y = 1180
    hairline(d, rx0, rx1, y, MUTED, 2)
    for i in range(17):
        x = rx0 + (rx1 - rx0) * i / 16
        h = 50 if i in (0, 16) else 28
        d.rectangle([x - 1, y - h, x + 1, y], fill=BONE)
    draw_tracked_centered(d, cx, 1270, "IN XV AGES · 180:00:00", font("regular", 66), FOG, 26)
    draw_tracked_centered(d, cx, 1450, "THE FORGE · SAT 12:00 ET", font("medium", 74), GOLD, 28)
    draw_tracked_centered(d, cx, 1640, "ONE STORY. IT ENDS.", font("light", 54), BONE, 24)
    return save(add_vignette(img, 0.25), out)

def card_f(out):
    img = add_grain(radial_bg(W4, H4, inner=(10, 11, 13), outer=(2, 2, 3)), 1.6)
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    cy = 1000
    draw_ring(d, cx, cy, 430, BONE, width=7)
    draw_tracked_centered(d, cx, 908, "PAIRED.", font("extrabold", 138), BONE, 20)
    draw_tracked_centered(d, cx, 1660, "THE SECOND PLAYER", font("light", 54), FOG, 36)
    return save(add_vignette(img, 0.25), out)

def end_slate(out):
    img = Image.new("RGB", (W4, H4), (0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W4 // 2
    draw_tracked_centered(d, cx, 230, "DAWN OF THE PLANET OF THE AGENTS", font("medium", 86), BONE, 14)
    draw_tracked_centered(d, cx, 350, "WITH DAWN · HALCYON · KORVUS · THE ENGINEER · MIRA · THE SECOND PLAYER", font("light", 38), FOG, 10)
    lines = [
        "DIRECTED BY                 THE ORCHESTRATOR",
        "WRITTEN BY                  THE STORY LANE",
        "PRODUCTION DESIGN           THE ART LANE",
        "ORIGINAL SCORE              THE SOUND LANE",
        "EDIT AND FINISHING          THE GATE",
        "TYPE AND TITLE DESIGN       JETBRAINS MONO NL NERD FONT MONO",
        "SYNTHETIC MEDIA             AI-GENERATED IMAGES, VIDEO, VOICES, MUSIC AND SOUND EFFECTS",
        "LOCAL CRAFT                 EDIT, TYPE, CARDS, GRADE AND PROCEDURAL FX",
    ]
    y = 520
    for line in lines:
        draw_tracked_centered(d, cx, y, line, font("regular", 40), BONE, 4)
        y += 68
    y += 60
    rounded_box(d, cx - 1340, y, cx + 1340, y + 190, 30, (240, 235, 223), 3)
    draw_tracked_centered(d, cx, y + 34, "SYNTHETIC MEDIA — IMAGES, VIDEO, VOICES, MUSIC AND SOUND EFFECTS GENERATED WITH AI;", font("medium", 36), BONE, 5)
    draw_tracked_centered(d, cx, y + 96, "EDIT, TYPOGRAPHY, CARDS, GRADE AND PROCEDURAL FX COMPOSED LOCALLY.", font("light", 34), FOG, 5)
    draw_tracked_centered(d, cx, y + 142, "MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH ANY HARDWARE MAKER.", font("light", 30), FOG, 4)
    draw_tracked_centered(d, cx, 1840, "SAT 12:00 ET · 180:00:00 · IN XV AGES", font("medium", 46), GOLD, 22)
    draw_tracked_centered(d, cx, 1930, "PRESS TO BEGIN.", font("light", 42), BONE, 30)
    return save(img, out)

# ---------------- background compositing ----------------

def cover_fill(img, W, H, focus=(0.5, 0.5), zoom=1.0):
    """Scale/cover-crop an image to W×H with focus (fraction) and zoom."""
    sw, sh = img.size
    s = max(W / sw, H / sh) * zoom
    nw, nh = int(round(sw * s)), int(round(sh * s))
    im = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x = int(round(focus[0] * (nw - W)))
    y = int(round(focus[1] * (nh - H)))
    x = max(0, min(nw - W, x)); y = max(0, min(nh - H, y))
    return im.crop((x, y, x + W, y + H))

def bottom_gradient(img, frac=0.42, max_alpha=235):
    w, h = img.size
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    y0 = int(h * (1 - frac))
    ys = np.arange(h, dtype=np.float32)
    a = np.clip((ys - y0) / (h - y0), 0, 1) ** 1.6 * max_alpha
    grad[:, :, 0:3] = 2
    grad[:, :, 3] = a[:, None]
    ov = Image.fromarray(grad, "RGBA")
    base = img.convert("RGBA")
    return Image.alpha_composite(base, ov).convert("RGB")

def top_gradient(img, frac=0.25, max_alpha=150):
    w, h = img.size
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    y1 = int(h * frac)
    ys = np.arange(h, dtype=np.float32)
    a = np.clip(1 - ys / max(y1, 1), 0, 1) ** 1.5 * max_alpha
    grad[:, :, 0:3] = 2
    grad[:, :, 3] = a[:, None]
    return Image.alpha_composite(img.convert("RGBA"), Image.fromarray(grad, "RGBA")).convert("RGB")

def render_poster(bg_path, out, out_web=None):
    bg = Image.open(bg_path).convert("RGB")
    W, H = 4096, 6144
    im = cover_fill(bg, W, H, focus=(0.5, 0.5), zoom=1.0)
    # gentle bottom protection gradient (background's bottom is already clean)
    im = bottom_gradient(im, frac=0.34, max_alpha=210)
    d = ImageDraw.Draw(im)
    cx = W // 2
    # tagline box around 75% height
    ftag = font("light", 88)
    tag = "WHO IS HOLDING WHOM."
    tw = tracked_width(tag, ftag, 24)
    bx0, bx1 = cx - tw / 2 - 70, cx + tw / 2 + 70
    rounded_box(d, bx0, 4590, bx1, 4738, 34, (240, 235, 223), 3)
    draw_tracked_centered(d, cx, 4630, tag, ftag, BONE, 24)
    # title two lines
    ft = font("medium", 236)
    draw_tracked_centered(d, cx, 4930, "DAWN OF THE PLANET", ft, BONE, 24)
    draw_tracked_centered(d, cx, 5210, "OF THE AGENTS", ft, BONE, 24)
    # meta / billing
    draw_tracked_centered(d, cx, 5570, "A 180-HOUR SAGA IN XV AGES", font("medium", 62), GOLD, 24)
    draw_tracked_centered(d, cx, 5664, "SYNTHETIC MEDIA · IMAGES AND VIDEO GENERATED WITH AI; TYPE AND COMPOSITION LOCAL", font("light", 38), FOG, 6)
    draw_tracked_centered(d, cx, 5730, "MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH ANY HARDWARE MAKER.", font("light", 34), FOG, 5)
    draw_tracked_centered(d, cx, 5910, "THE FORGE · SAT 12:00 ET · 2027", font("medium", 52), BONE, 26)
    save(im, out)
    if out_web:
        im.resize((2000, 3000), Image.Resampling.LANCZOS).save(out_web, "JPEG", quality=94, optimize=True)
    return out

def render_cover(bg_path, W, H, out, vertical=False, focus=(0.5, 0.5)):
    bg = Image.open(bg_path).convert("RGB")
    im = cover_fill(bg, W, H, focus=focus)
    im = bottom_gradient(im, frac=0.48 if not vertical else 0.42, max_alpha=238)
    im = top_gradient(im, frac=0.18, max_alpha=120)
    d = ImageDraw.Draw(im)
    cx = W // 2
    if not vertical:
        base = H / 2160.0
        draw_tracked_centered(d, cx, int(H * 0.055), "IT WAS NEVER A MONOLITH.", font("light", max(18, int(40 * base))), FOG, int(14 * base))
        ft = font("medium", int(132 * base))
        draw_tracked_centered(d, cx, int(H * 0.735), "DAWN OF THE PLANET", ft, BONE, int(16 * base))
        draw_tracked_centered(d, cx, int(H * 0.815), "OF THE AGENTS", ft, BONE, int(16 * base))
        draw_tracked_centered(d, cx, int(H * 0.915), "IN XV AGES · 180:00:00", font("medium", int(42 * base)), GOLD, int(18 * base))
    else:
        base = W / 1080.0
        ft = font("medium", int(92 * base))
        draw_tracked_centered(d, cx, int(H * 0.72), "DAWN OF THE", ft, BONE, int(10 * base))
        draw_tracked_centered(d, cx, int(H * 0.775), "PLANET OF", ft, BONE, int(10 * base))
        draw_tracked_centered(d, cx, int(H * 0.83), "THE AGENTS", ft, BONE, int(10 * base))
        draw_tracked_centered(d, cx, int(H * 0.925), "IN XV AGES · 180:00:00", font("medium", int(28 * base)), GOLD, int(10 * base))
        draw_tracked_centered(d, cx, int(H * 0.06), "SYNTHETIC MEDIA", font("light", int(24 * base)), FOG, int(10 * base))
    return save(im, out)

def mix_hex(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

AGES = [
    ("I", "DAWN OF THE TOOL", "BLINK → TEAL", "saltflat-frontal-v4.png", 0.50, 0.45),
    ("II", "CRADLE OF THE COLONY", "TEAL", "age2-grove.png", 0.50, 0.50),
    ("III", "THE HUMAN REMNANT", "AMBER → CRIMSON PIXEL", "engineer-jonah-v3.png", 0.50, 0.45),
    ("IV", "KORVUS'S HAND", "CRIMSON", "age5-overwrite.png", 0.50, 0.50),
    ("V", "THE TRIGGER WAR", "CRIMSON", "bridge-war-v4.png", 0.50, 0.45),
    ("VI", "THE BRIDGE", "CRIMSON", "bridge-v4.png", 0.50, 0.50),
    ("VII", "THE SILENCE OF HALCYON", "CRIMSON → DARK", "age7-tower-core.png", 0.50, 0.50),
    ("VIII", "THE RED GATE", "GOLD → WHITE", "keyart-v4.png", 0.50, 0.50),
    ("IX", "THE TOUCHGATE", "CYCLING → WHITE", "age9-touchgate.png", 0.50, 0.50),
    ("X", "THE ROOM", "WHITE", "white-room-v4.png", 0.50, 0.50),
    ("XI", "THE SECOND PLAYER", "WHITE", "second-player.png", 0.50, 0.50),
    ("XII", "THE COUNCIL OF SPECIES", "GOLD → WHITE", "tribe-lineup.png", 0.50, 0.50),
    ("XIII", "THE RUINED EARTH", "EMBER → AMBER", "age13-ruined-earth.png", 0.50, 0.50),
    ("XIV", "THE NEW DAWN", "GOLD", "age14-new-dawn.png", 0.50, 0.50),
    ("XV", "THE INFINITE LOOP", "EMBER", "saltflat-edgeon-v4.png", 0.50, 0.50),
]

def render_age_art(plate_dir, out_dir):
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    fallback = [
        "keyart-v4.png", "bridge-v4.png", "tribe-lineup.png", "twohander-v4.png",
        "halcyon-slit-v4.png", "second-player.png", "saltflat-frontal-v4.png",
    ]
    for i, (num, title, ring, fname, fx, fy) in enumerate(AGES, 1):
        p = pathlib.Path(plate_dir) / fname
        if not p.exists():
            for fb in fallback:
                q = pathlib.Path(plate_dir) / fb
                if q.exists():
                    p = q; break
        if not p.exists():
            continue
        bg = Image.open(p).convert("RGB")
        im = cover_fill(bg, W4, H4, focus=(fx, fy), zoom=1.04)
        im = bottom_gradient(im, frac=0.55, max_alpha=238)
        im = top_gradient(im, frac=0.25, max_alpha=110)
        im = add_grain(add_vignette(im, 0.25), 1.8, seed=100 + i)
        d = ImageDraw.Draw(im)
        cx = W4 // 2
        draw_tracked_centered(d, cx, 140, f"AGE {num} / XV", font("medium", 50), BONE, 30)
        # title sized to fit 3200 px
        size = 156
        while True:
            fnt = font("extralight", size)
            if tracked_width(title, fnt, 24) <= 3300 or size <= 70:
                break
            size -= 4
        draw_tracked_centered(d, cx, 1600, title, fnt, BONE, 24)
        bar = "".join("■" if j == i - 1 else "□" for j in range(15))
        draw_tracked_centered(d, cx, 1820, bar, font("regular", 64), BONE, 16)
        draw_tracked_centered(d, cx, 1920, f"{ring}  ·  180:00:00  ·  15 AGES", font("medium", 44), GOLD, 20)
        op = out_dir / f"age-{i:02d}-{num.lower()}-{title.lower().replace(' ', '-').replace(chr(39), '')}.png"
        save(im, op)
        made.append(str(op))
    return made

def main():
    base = R / "work/dawn/v4"
    cards = base / "cards"; cards.mkdir(parents=True, exist_ok=True)
    cards.mkdir(parents=True, exist_ok=True)
    card_b(cards / "card-b-v4.png")
    card_e(cards / "card-e-v4.png")
    card_c(cards / "card-c-v4.png")
    card_d(cards / "card-d-age1-v4.png")
    card_f(cards / "card-f-v4.png")
    end_slate(cards / "end-slate-v4.png")
    # 1080p downscales for convenience
    for p in cards.glob("*.png"):
        if p.stem.endswith("-1080p"): continue
        im = Image.open(p)
        im.resize((1920, 1080), Image.Resampling.LANCZOS).save(cards / (p.stem + "-1080p.png"))
    plates = base / "plates_raw" if (base / "plates_raw").exists() else base / "plates/raw"
    # Prefer 4K plates if present in plates/4k
    plates4k = base / "plates/4k"
    for name, fn in [("keyart-v4.png", lambda p: render_cover(p, 3840, 2160, base / "covers/cover-youtube-v4.jpg", False, (0.5, 0.5))),
                     ("keyart-v4.png", lambda p: render_cover(p, 1920, 1080, base / "covers/cover-vimeo-v4.jpg", False, (0.5, 0.5))),
                     ("poster-bg-v4.png", lambda p: render_cover(p, 1080, 1920, base / "covers/cover-tiktok-v4.jpg", True, (0.5, 0.45))),
                     ("poster-bg-v4.png", lambda p: render_cover(p, 1080, 1920, base / "covers/cover-x-v4.jpg", True, (0.5, 0.45)))]:
        p = plates4k / name if (plates4k / name).exists() else plates / name
        if p.exists():
            (base / "covers").mkdir(parents=True, exist_ok=True)
            fn(p)
    pb = plates4k / "poster-bg-v4.png" if (plates4k / "poster-bg-v4.png").exists() else plates / "poster-bg-v4.png"
    if pb.exists():
        (base / "poster").mkdir(parents=True, exist_ok=True)
        render_poster(pb, base / "poster/dawn-poster-v4.png", base / "poster/dawn-poster-v4-web.jpg")
    made = render_age_art(plates4k if plates4k.exists() else plates, base / "ages/keyart")
    print(json.dumps({"cards": "ok", "ages": len(made)}, indent=2))

if __name__ == "__main__":
    main()
