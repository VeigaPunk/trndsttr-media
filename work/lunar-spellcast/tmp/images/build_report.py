#!/usr/bin/env python3
"""Assemble out/lunar-spellcast/reports/image-gen.json from measured artifacts."""
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path("/home/vgpnk/Projects/ytchan")
OUT = ROOT / "out" / "lunar-spellcast"
WORK = ROOT / "work" / "lunar-spellcast" / "tmp" / "images"
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+[A-Za-z0-9._-]+|authorization|(?<!AMR_)api_key|(?<![A-Za-z0-9._-])/(?:home|fast|tmp)/)", re.I)

def clean_pixel(item: dict) -> dict:
    out = {k: v for k, v in item.items() if k != "png"}
    return out

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def probe(path: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name,width,height,pix_fmt", "-of", "json", str(path)],
        capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["streams"][0]

def platform_target(pid: str) -> dict:
    data = json.loads((ROOT / "platforms" / f"{pid}.json").read_text())
    return data["generation"]["targets"]["cover"]

def target_checks(path: Path, pid: str, info: dict, size: int) -> dict:
    tgt = platform_target(pid)
    ext = path.suffix.lower().lstrip(".")
    norm = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png"}.get(ext, ext)
    formats = {("jpeg" if f in ("jpg", "jpeg") else f) for f in (tgt.get("formats") or [])}
    max_bytes = tgt.get("max_bytes")
    return {
        "target": {"width": tgt["width"], "height": tgt["height"],
                   "formats": tgt.get("formats"), "max_bytes": max_bytes},
        "dims_ok": (info["width"], info["height"]) == (tgt["width"], tgt["height"]),
        "format_ok": (norm in formats) if formats else True,
        "format_enforced": bool(formats),
        "max_bytes_ok": (size <= max_bytes) if max_bytes is not None else True,
        "max_bytes_enforced": max_bytes is not None,
    }

def sidecar_checks(asset: Path, sidecar_path: Path, actual_sha: str, actual_bytes: int,
                   actual_w: int, actual_h: int, expect_platform: str,
                   expect_synthetic: bool = True) -> dict:
    raw = sidecar_path.read_text()
    data = json.loads(raw)
    out = data["output"]
    checks = {
        "sidecar_path": str(sidecar_path.relative_to(OUT)),
        "kind": data["kind"], "role": data["role"], "platform": data["platform"],
        "provider": data["provider"], "model": data["model"],
        "synthetic": data["synthetic"],
        "provider_task_id": data.get("provider_task_id"),
        "request": data["request"],
        "output": out,
        "started_at": data.get("started_at"), "finished_at": data.get("finished_at"),
        "evidence": data.get("evidence"),
        "checks": {
            "kind_image": data["kind"] == "image",
            "role_cover": data["role"] == "cover",
            "platform_matches": data["platform"] == expect_platform,
            "synthetic_matches": data["synthetic"] is expect_synthetic,
            "output_name_matches": out["name"] == asset.name,
            "output_sha256_matches_file": out["sha256"] == actual_sha,
            "output_bytes_matches_file": out["bytes"] == actual_bytes,
            "output_dims_match_file": (out["width"], out["height"]) == (actual_w, actual_h),
            "no_secrets_or_abs_paths": SECRET_RE.search(raw) is None,
            "evidence_empirically_tested": data.get("evidence") == "empirically_tested",
        },
    }
    return checks

pixels = {i["name"]: clean_pixel(i) for i in json.loads((WORK / "pixels.json").read_text())["items"]}

models = [line.strip() for line in (WORK / "models.out").read_text().splitlines() if line.strip()]

# --- generated assets ---
gen_specs = [
    ("assets/images/lunar-cover-tiktok.jpg", "tiktok"),
    ("assets/images/lunar-cover-youtube.png", "youtube"),
]
generated = []
for rel, pid in gen_specs:
    path = OUT / rel
    info = probe(path)
    size = path.stat().st_size
    digest = sha256(path)
    sidecar_path = path.with_name(path.name + ".generation.json")
    sc = sidecar_checks(path, sidecar_path, digest, size, info["width"], info["height"], pid)
    px = pixels[rel]
    generated.append({
        "path": rel,
        "platform": pid,
        "provider": "amr",
        "model": "gpt-image-2.6-flare",
        "provider_task_id": sc["provider_task_id"],
        "codec": info["codec_name"], "format": "jpeg" if info["codec_name"] == "mjpeg" else info["codec_name"],
        "width": info["width"], "height": info["height"], "pix_fmt": info["pix_fmt"],
        "bytes": size, "sha256": digest,
        "sidecar": sc,
        "target_checks": target_checks(path, pid, info, size),
        "pixel_parser": px,
    })

# --- covers ---
cover_specs = [
    ("youtube", "deliverables/youtube/cover/youtube-cover.jpg", True),
    ("vimeo", "deliverables/vimeo/cover/vimeo-cover.jpg", True),
    ("tiktok", "deliverables/tiktok/cover/tiktok-cover.jpg", True),
    ("x", "deliverables/x/cover/x-cover.jpg", True),
    ("pornhub", "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg", False),
]
covers = []
for pid, rel, has_sidecar in cover_specs:
    path = OUT / rel
    info = probe(path)
    size = path.stat().st_size
    digest = sha256(path)
    px = pixels[rel]
    entry = {
        "platform": pid,
        "path": rel,
        "codec": info["codec_name"], "format": "jpeg" if info["codec_name"] == "mjpeg" else info["codec_name"],
        "width": info["width"], "height": info["height"], "pix_fmt": info["pix_fmt"],
        "bytes": size, "sha256": digest,
        "target_checks": target_checks(path, pid, info, size),
        "pixel_parser": px,
    }
    if has_sidecar:
        sidecar_path = path.with_name(path.name + ".generation.json")
        sc = sidecar_checks(path, sidecar_path, digest, size, info["width"], info["height"], pid)
        bg = sc["request"]["references"][0]
        entry["provenance"] = {
            "type": "composed",
            "provider": sc["provider"],
            "template": sc["model"],
            "synthetic": sc["synthetic"],
            "background": {"asset": "assets/images/" + bg["name"], "name": bg["name"],
                           "sha256": bg["sha256"], "synthetic": bg["synthetic"],
                           "provider": bg["provider"], "model": bg["model"]},
            "title": sc["request"]["title"], "subtitle": sc["request"]["subtitle"],
            "sidecar": sc["sidecar_path"],
        }
        entry["sidecar"] = sc
    else:
        entry["provenance"] = {
            "type": "source_frame",
            "synthetic": False,
            "source": {"basename": "lunaticspellcasting.mp4",
                       "window": {"source_start_seconds": 563, "source_end_seconds": 910},
                       "cue": "13:33 (cockblock evidence)", "source_seconds": 813,
                       "relative_seconds": 250},
            "filter": "crop=1080:608:0:180,scale=640:360:flags=lanczos,setsar=1",
            "sidecar": None,
            "reason": "pornhub platform rule: custom thumbnail must be a frame from the video/production set; no independently generated cover used",
        }
        entry["sidecar"] = None
    covers.append(entry)

attempts = [
    {
        "id": "generate-models-image",
        "cwd": "ytchan repo root",
        "command": "TMPDIR=work/lunar-spellcast/tmp/images AMR_API_KEY=\"$(omp token amr)\" PYTHONPATH=src .venv/bin/python -m trndsttr_media generate models --kind image",
        "exit_code": 0, "outcome": "ok", "paid_call": False,
        "models": models,
    },
    {
        "id": "generate-image-tiktok-png",
        "cwd": "ytchan repo root",
        "command": "TMPDIR=work/lunar-spellcast/tmp/images PYTHONPATH=src .venv/bin/python -m trndsttr_media generate image --role cover --model gpt-image-2.6-flare --platform tiktok --prompt \"Mystical lunar spell poster: silver crescent moon, neon pink/cyan rim light, arcane sigil circle, bold editorial composition, no text\" --out out/lunar-spellcast/assets/images/lunar-cover-tiktok.png",
        "exit_code": 2, "outcome": "rejected_local_validation",
        "error": "media: error: .png is not accepted by the cover target",
        "paid_call": False,
        "note": "tiktok cover target formats=[\"jpg\"] only; validation runs before AMRClient/paid request and no file was created. The assigned .png path was kept as a failure-path probe; the real generation used .jpg.",
    },
    {
        "id": "generate-image-tiktok-jpg",
        "cwd": "ytchan repo root",
        "command": "TMPDIR=work/lunar-spellcast/tmp/images AMR_API_KEY=\"$(omp token amr)\" PYTHONPATH=src .venv/bin/python -m trndsttr_media generate image --role cover --model gpt-image-2.6-flare --platform tiktok --prompt \"Mystical lunar spell poster: silver crescent moon, neon pink/cyan rim light, arcane sigil circle, bold editorial composition, no text\" --out out/lunar-spellcast/assets/images/lunar-cover-tiktok.jpg",
        "exit_code": 0, "outcome": "ok", "paid_call": True, "paid_call_index": 1,
        "wall_seconds_observed": 36.2,
        "provider_task_id": "mit_zvbcpargqp9tcy09iomqrh5d",
        "output": "assets/images/lunar-cover-tiktok.jpg",
    },
    {
        "id": "generate-image-youtube-png",
        "cwd": "ytchan repo root",
        "command": "TMPDIR=work/lunar-spellcast/tmp/images AMR_API_KEY=\"$(omp token amr)\" PYTHONPATH=src .venv/bin/python -m trndsttr_media generate image --role cover --model gpt-image-2.6-flare --platform youtube --prompt \"Mystical lunar spell poster, landscape 16:9 composition: silver crescent moon over a dark cosmic horizon, neon pink/cyan rim light, arcane sigil circle, bold editorial composition, no text\" --out out/lunar-spellcast/assets/images/lunar-cover-youtube.png",
        "exit_code": 0, "outcome": "ok", "paid_call": True, "paid_call_index": 2,
        "wall_seconds_observed": 26.13,
        "provider_task_id": "mit_xyf7apnq9bvksslijk512d1x",
        "output": "assets/images/lunar-cover-youtube.png",
    },
]
compose_cmds = [
    ("compose-youtube", "youtube", "assets/images/lunar-cover-youtube.png", "deliverables/youtube/cover/youtube-cover.jpg"),
    ("compose-vimeo", "vimeo", "assets/images/lunar-cover-youtube.png", "deliverables/vimeo/cover/vimeo-cover.jpg"),
    ("compose-tiktok", "tiktok", "assets/images/lunar-cover-tiktok.jpg", "deliverables/tiktok/cover/tiktok-cover.jpg"),
    ("compose-x", "x", "assets/images/lunar-cover-tiktok.jpg", "deliverables/x/cover/x-cover.jpg"),
]
for cid, pid, bg, outp in compose_cmds:
    attempts.append({
        "id": cid, "cwd": "ytchan repo root",
        "command": f"TMPDIR=work/lunar-spellcast/tmp/images PYTHONPATH=src .venv/bin/python -m trndsttr_media compose cover --background out/lunar-spellcast/{bg} --title \"LUNAR SPELLCAST\" --subtitle \"923 → 1510 · 347s\" --template title-band --platform {pid} --out out/lunar-spellcast/{outp}",
        "exit_code": 0, "outcome": "ok", "paid_call": False,
        "output": outp,
    })
attempts.append({
    "id": "pornhub-thumb-frame-extract", "cwd": "ytchan repo root",
    "command": "ffmpeg -hide_banner -loglevel error -y -ss 813 -i <source:lunaticspellcasting.mp4> -frames:v 1 -an -vf \"crop=1080:608:0:180,scale=640:360:flags=lanczos,setsar=1\" -q:v 2 out/lunar-spellcast/deliverables/pornhub/cover/pornhub-thumb-640x360.jpg",
    "exit_code": 0, "outcome": "ok", "paid_call": False,
    "output": "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg",
    "note": "source path abbreviated; frame at 813s (13:33 cue, relative 250s) inside the 563..910s window",
})
attempts.append({
    "id": "pixel-verify-rosebutton", "cwd": "ytchan repo root",
    "command": "node work/lunar-spellcast/tmp/images/pixel-verify.mjs work/lunar-spellcast/tmp/images/pixel-manifest.json work/lunar-spellcast/tmp/images/pixels.json",
    "exit_code": 0, "outcome": "ok", "paid_call": False,
    "note": "JPEG assets decoded to lossless PNG copies under work/ scratch with ffmpeg before readPngPixel; youtube PNG parsed directly.",
})

report = {
    "schema_version": 1,
    "kind": "lunar-image-gen-report",
    "date": "2026-12-17",
    "evidence": "empirically_tested",
    "worktree": {"branch": "tower/lunar/images", "head": "482b00f", "tracked_edits": False,
                 "note": "No repo tracked edits were needed; CLI run from ytchan repo root using PYTHONPATH=src and .venv python."},
    "environment": {
        "ffmpeg": "n9.0.2", "ffprobe": "n9.0.2",
        "chromium": "Chromium 155.0.8059.84 Arch Linux",
        "node": "v24.23.0 (fnm default)",
        "python": "3.15.0 (.venv)",
        "rosebuttonxxt_ref": "fc23f24 (tools/png.mjs and src/color/index.js unmodified at that commit)",
        "model": "gpt-image-2.6-flare",
        "provider": "amr",
    },
    "summary": {
        "paid_calls": 2,
        "paid_call_limit": 2,
        "models_listed": len(models),
        "generated_assets": len(generated),
        "covers": len(covers),
        "all_target_checks_ok": all(
            all(v for k, v in item["target_checks"].items() if k.endswith("_ok"))
            for item in generated + covers),
        "all_sidecar_checks_ok": all(
            all(item["sidecar"]["checks"].values()) for item in generated + covers if item.get("sidecar")),
        "all_pixel_parse_checks_ok": all(
            item["pixel_parser"]["readPngPixel_vs_readPng_center_match"] and
            all(all(s["parse_checks"].values()) for s in item["pixel_parser"]["samples"])
            for item in generated + covers),
        "note": "tiktok-cover.jpg and x-cover.jpg are byte-identical (same 1080x1920 target, same background/title/template); both verified independently by pixel parser.",
    },
    "attempts": attempts,
    "generated_assets": generated,
    "covers": covers,
    "pixel_parser_method": {
        "tools": ["rosebuttonxxt/tools/png.mjs (pngSize, readPngPixel, readPng)",
                  "rosebuttonxxt/src/color/index.js (fromRgba8, formatAll, parseColor)"],
        "sample_points": ["center", "top_left", "top_right", "bottom_left", "bottom_right"],
        "per_pixel": ["rgba8", "hex6 via formatAll", "rgb via formatAll", "oklch via formatAll",
                      "nearest-name via formatAll", "parseColor(hex6) ok+roundtrip",
                      "parseColor(oklch) ok", "parseColor(nearest_name) ok"],
        "jpeg_handling": "readPngPixel accepts PNG only; JPEG assets were decoded once with ffmpeg to PNG in work/ scratch (pixel-exact decode, no resize) and sampled from the PNG copies.",
        "cross_check": "center pixel from readPngPixel equals center pixel from full readPng for every image.",
    },
    "limitations": [
        "Only 2 paid image generations were allowed and used (one tiktok 1080x1920 JPG, one youtube 3840x2160 PNG); vimeo/tiktok/x covers reuse those generated backgrounds via local compose, not separate generations.",
        "The assigned tiktok .png command fails local validation (exit 2) because platforms/tiktok.json cover formats is [\"jpg\"]; generation succeeded only after changing the output extension to .jpg.",
        "The youtube 3840x2160 PNG (10,324,509 bytes) was produced by AMR generation plus CLI ffmpeg scale+crop from the provider's smaller native 16:9 profile (postprocess recorded in sidecar); it is an upscaled/reframed output, not a native 4K render from the provider.",
        "tiktok-cover.jpg and x-cover.jpg are byte-identical (ab944c7f...) because both targets are 1080x1920 and share the same background, title, subtitle and template; if distinct art per platform is desired, use a different background or template for x.",
        "Pixel sampling is 5 points per image (center + 4 corners); corners are dark/black by design of the poster art, so they do not prove full-frame non-blankness. Visual inspection of the tiktok generated cover and youtube composed cover confirmed the moon/sigil art and title band.",
        "Pornhub thumbnail has no .generation.json sidecar because it is a non-synthetic source-video frame (813s) cropped to 640x360, not a generated/composed image; it is a frame from the source recording rather than a frame extracted from the rendered 347s clip (same crop filter as the planned landscape render, relative time 250s).",
        "Source frames for the source recording are phone-filmed monitors; pornhub thumbnail content quality follows the source footage.",
        "Cover files are JPEG (mjpeg, yuvj444p for composed/background covers; yuvj420p for pornhub thumb) and were verified with ffprobe dimensions/codec and target format/bytes checks; live platform upload/acceptance was not tested (no live uploads).",
    ],
    "not_claimed": [
        "No live uploads, publishing, or platform-side validation of any cover.",
        "No claim that the generated artwork matches any specific visual semantics beyond the observed moon/sigil imagery in visual inspection.",
        "No claim of AMR quota remaining after the 2 paid calls.",
        "No claim that x 1080x1920 covers are accepted by X (platform JSON notes dimensions are INFERENCE).",
    ],
}

raw = json.dumps(report, indent=2, ensure_ascii=False)
bad = SECRET_RE.findall(raw)
if bad:
    raise SystemExit(f"report contains forbidden pattern: {set(bad)}")
dest = OUT / "reports" / "image-gen.json"
tmp = dest.with_name(dest.name + ".tmp")
tmp.write_text(raw + "\n", encoding="utf-8")
os.replace(tmp, dest)
print(f"wrote {dest.relative_to(ROOT)} ({len(raw)} bytes)")
print(json.dumps(report["summary"], indent=2))
