#!/usr/bin/env python3
"""Finish v4 raw plates into 4K / 6K deliverables.

Uses Real-ESRGAN 4x masters when present (valid >10 MB), otherwise Lanczos + CAS + grain.
Writes work/dawn/v4/plates/4k/*.png and 2.39:1 crops for cinematic plates.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

R = pathlib.Path(__file__).resolve().parents[4]
BASE = R / "work/dawn/v4"
RAW = BASE / "plates/raw"
UP = pathlib.Path(__file__).resolve().parent.parent / "plates" / "esrgan-4x"
OUT = BASE / "plates/4k"
OUT21 = BASE / "plates/21x9"

PORTRAIT = {"poster-bg-v4": (4096, 6144)}
DEFAULT = (3840, 2160)

ESRGAN = {
    "korvus-head-v4-openai": UP / "korvus-head-4x.png",
    "korvus-body-v4-openai": UP / "korvus-body-v4-openai-4x.png",
    "tribe-lineup": UP / "tribe-lineup-4x.png",
    "bridge-v4": UP / "bridge-v4-4x.png",
    "twohander-v4": UP / "twohander-v4-4x.png",
    "second-player": UP / "second-player-4x.png",
    "keyart-v4": UP / "keyart-v4-4x.png",
}

def unsharp(img, amount=0.55, radius=1.2):
    arr = np.asarray(img, dtype=np.float32) / 255.0
    blur = cv2.GaussianBlur(arr, (0, 0), radius)
    sharp = np.clip(arr + amount * (arr - blur), 0, 1)
    return Image.fromarray((sharp * 255).astype(np.uint8), "RGB")

def add_grain(img, sigma=1.2, seed=17):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, dtype=np.float32)
    arr = np.clip(arr + rng.normal(0, sigma, arr.shape[:2])[..., None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")

def cover_crop(img, W, H):
    sw, sh = img.size
    s = max(W / sw, H / sh)
    nw, nh = int(round(sw * s)), int(round(sh * s))
    im = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x = (nw - W) // 2
    y = (nh - H) // 2
    return im.crop((x, y, x + W, y + H))

def finish(name):
    raw = RAW / f"{name}.png"
    if not raw.exists():
        return None
    W, H = PORTRAIT.get(name, DEFAULT)
    src = ESRGAN.get(name, UP / f"{name}-4x.png")
    origin = "lanczos+cas"
    if src and src.exists() and src.stat().st_size > 10_000_000:
        img = Image.open(src).convert("RGB")
        origin = "realesrgan-x4plus->lanczos"
    else:
        img = Image.open(raw).convert("RGB")
        # Lanczos resize then unsharp (CAS-like), works well for 2.3x
        img = img.resize((W, H), Image.Resampling.LANCZOS)
    if img.size != (W, H):
        img = cover_crop(img, W, H) if name != "poster-bg-v4" else img.resize((W, H), Image.Resampling.LANCZOS)
    if "lanczos" in origin:
        img = unsharp(img, 0.50, 1.1)
    img = add_grain(img, 0.9 if "realesrgan" in origin else 1.1)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.png"
    img.save(out, "PNG", compress_level=3)
    # 2.39:1 center crop for 16:9 hero plates
    if name not in PORTRAIT and name not in ("halcyon-slit-v4",):
        w21 = 3840
        h21 = int(round(3840 / 2.39 / 2)) * 2
        c = cover_crop(img, w21, h21)
        OUT21.mkdir(parents=True, exist_ok=True)
        c.save(OUT21 / f"{name}-239.png", "PNG", compress_level=3)
    return {"name": name, "size": list(img.size), "origin": origin, "path": str(out)}

def main():
    names = sys.argv[1:] or sorted(p.stem for p in RAW.glob("*.png"))
    res = []
    for n in names:
        r = finish(n)
        if r:
            res.append(r)
            print(f"OK {n} {r['size']} {r['origin']}", flush=True)
        else:
            print(f"SKIP {n} (missing raw)", flush=True)
    meta = BASE / "plates/4k/_finish_manifest.json"
    prev = {}
    if meta.exists():
        try:
            prev = {x["name"]: x for x in json.loads(meta.read_text())}
        except Exception:
            prev = {}
    for r in res:
        prev[r["name"]] = r
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps(sorted(prev.values(), key=lambda x: x["name"]), indent=2))

if __name__ == "__main__":
    main()
