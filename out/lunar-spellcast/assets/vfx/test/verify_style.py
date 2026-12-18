#!/usr/bin/env python3
"""Empirical verification of assets/style.json on short real source segments.

Implements the media-style v1 contract with FFmpeg 9 (drawtext textfile +
expansion=none + fontfile validation, overlay images with enable window,
flash color overlay with alpha fades) and checks:
  - ffprobe of each portrait render (1080x1920 h264 yuv420p 30fps)
  - changed-pixel bbox vs the same frame from the unmodified source
  - safe-rect containment in portrait (x 40..1040, y 220..760)
  - visibility + containment after landscape crop 1080:608:0:180 -> 1920x1080
  - square crop 1080:1080:0:0 sample on seg_0923
  - signalstats YAVG: baseline vs flash peak vs cue hold

Test frames and verification.json are written next to this script.
Videos + filtergraphs live in a scratch directory (not in out/).
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

TEST_DIR = Path(__file__).resolve().parent
ASSETS_DIR = TEST_DIR.parent.parent            # .../assets
STYLE_PATH = ASSETS_DIR / "style.json"
VFX_DIR = ASSETS_DIR / "vfx"
SCRATCH = Path("/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/vfx/style_test")
SOURCE = Path("/home/vgpnk/Downloads/lunaticspellcasting.mp4")
FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"

W, H = 1080, 1920
SAFE = {"x0": 40, "x1": 1040, "y0": 220, "y1": 760}
LAND_CROP = (1080, 608, 0, 180)  # w h x y
LAND_OUT = (1920, 1080)
SQUARE_CROP = (1080, 1080, 0, 0)

BOX_BORDER = 18
LINE_SPACING = 10
OVERLAY_FADE = 0.15

# Timeline (relative seconds on trimmed output 0..347)
CUES = [
    {"key": "lunar-spell-cast", "rel": 0, "window_end": 54},
    {"key": "allience-approval", "rel": 54, "window_end": 97},
    {"key": "lunar-spell-cast-2", "rel": 97, "window_end": 111},
    {"key": "chidori-needs-editing-for-spell-compatibility", "rel": 111, "window_end": 121},
    {"key": "1124", "rel": 121, "window_end": 213},
    {"key": "lunar-spell-cast-3", "rel": 213, "window_end": 218},
    {"key": "1301", "rel": 218, "window_end": 250},
    {"key": "cockblock-evidence", "rel": 250, "window_end": 343},
    {"key": "blame-lag", "rel": 343, "window_end": 347},
    {"key": "1510", "rel": 347, "window_end": 347},
]
DURATION = 347

SEGMENTS = [
    {"id": "seg_0923", "src_start": 563.0, "rel_start": 0, "dur": 12.0,
     "frames": [("flash_peak", 4), ("cue_hold", 18), ("clean_tail", 60)]},
    {"id": "seg_1017", "src_start": 617.0, "rel_start": 54, "dur": 6.0,
     "frames": [("flash_peak", 4), ("cue_hold", 17)]},
    {"id": "seg_1100", "src_start": 660.0, "rel_start": 97, "dur": 6.0,
     "frames": [("flash_peak", 4), ("cue_hold", 17)]},
    {"id": "seg_1114", "src_start": 674.0, "rel_start": 111, "dur": 10.0,
     "frames": [("flash_peak", 4), ("cue_hold", 17), ("clean_tail", 105)]},
    {"id": "seg_1124", "src_start": 684.0, "rel_start": 121, "dur": 8.0,
     "frames": [("cue_hold", 15), ("clean_tail", 90)]},
    {"id": "seg_1256", "src_start": 776.0, "rel_start": 213, "dur": 5.0,
     "frames": [("flash_peak", 4), ("cue_hold", 24)]},
    {"id": "seg_1301", "src_start": 781.0, "rel_start": 218, "dur": 5.0,
     "frames": [("cue_hold", 17)]},
    {"id": "seg_1333", "src_start": 813.0, "rel_start": 250, "dur": 8.0,
     "frames": [("flash_peak", 4), ("cue_hold", 17)]},
    {"id": "seg_1506", "src_start": 906.0, "rel_start": 343, "dur": 4.0,
     "frames": [("flash_peak", 3), ("cue_hold", 17), ("end_sigil", 90)]},
]


def run(cmd, *, cwd=None, timeout=600):
    env = os.environ.copy()
    env["TMPDIR"] = str(SCRATCH)
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, timeout=timeout)
    return {"cmd": [str(c) for c in cmd], "exit_code": p.returncode,
            "stdout": p.stdout[-2000:], "stderr": p.stderr[-3000:],
            "seconds": round(time.time() - t0, 3)}


def ffprobe_json(path: Path) -> dict:
    p = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       text=True, capture_output=True, check=True)
    d = json.loads(p.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return {
        "codec_name": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
        "pix_fmt": v.get("pix_fmt"), "r_frame_rate": v.get("r_frame_rate"),
        "avg_frame_rate": v.get("avg_frame_rate"), "nb_frames": int(v.get("nb_frames", 0)),
        "duration": float(d["format"].get("duration", 0.0)),
        "size_bytes": int(d["format"].get("size", 0)),
        "has_audio": any(s["codec_type"] == "audio" for s in d["streams"]),
    }


def validate_style(style: dict) -> dict:
    checks = {}
    errs = []
    checks["kind"] = style.get("kind") == "media-style"
    checks["schema_version"] = style.get("schema_version") == 1
    font = Path(style.get("font", ""))
    if not font.is_absolute():
        font = (STYLE_PATH.parent / font).resolve()
    checks["font_exists"] = font.is_file()
    if not checks["font_exists"]:
        errs.append(f"font missing: {font}")
    hex_re = re.compile(r"^#[0-9a-fA-F]{6}$")
    colors = {}
    for k in ("fg", "bg", "border", "shadow"):
        ok = isinstance(style.get(k), str) and bool(hex_re.match(style[k]))
        checks[f"color_{k}"] = ok
        colors[k] = style.get(k)
        if not ok:
            errs.append(f"invalid color {k}={style.get(k)!r}")
    checks["font_size"] = isinstance(style.get("font_size"), int) and style["font_size"] > 0
    checks["box_alpha"] = isinstance(style.get("box_alpha"), (int, float)) and 0 < style["box_alpha"] <= 1
    checks["border_width"] = isinstance(style.get("border_width"), int) and style["border_width"] >= 0
    checks["caption_y"] = isinstance(style.get("caption_y"), (int, float)) and 0 <= style["caption_y"] <= 1
    checks["display_seconds"] = isinstance(style.get("display_seconds"), (int, float)) and style["display_seconds"] > 0
    checks["fade_seconds"] = isinstance(style.get("fade_seconds"), (int, float)) and style["fade_seconds"] >= 0

    expected_keys = {c["key"] for c in CUES}
    captions = style.get("captions", {})
    checks["caption_keys_exact_10"] = set(captions.keys()) == expected_keys
    if not checks["caption_keys_exact_10"]:
        errs.append(f"caption key mismatch: {sorted(set(captions) ^ expected_keys)}")
    cue_map = {c["key"]: c for c in CUES}
    caption_checks = {}
    for key, cap in captions.items():
        c_ok = True
        txt = cap.get("text")
        if not isinstance(txt, str) or not txt.strip():
            c_ok = False
            errs.append(f"{key}: empty text")
        accent = cap.get("accent")
        if not (isinstance(accent, str) and hex_re.match(accent)):
            c_ok = False
            errs.append(f"{key}: invalid accent {accent!r}")
        ds = cap.get("display_seconds", style.get("display_seconds"))
        if not (isinstance(ds, (int, float)) and ds > 0):
            c_ok = False
            errs.append(f"{key}: invalid display_seconds")
        flash = cap.get("flash")
        if flash is not None:
            if not (isinstance(flash, dict) and isinstance(flash.get("color"), str) and hex_re.match(flash["color"])
                    and isinstance(flash.get("alpha"), (int, float)) and 0 < flash["alpha"] <= 1
                    and isinstance(flash.get("seconds"), (int, float)) and flash["seconds"] > 0):
                c_ok = False
                errs.append(f"{key}: invalid flash {flash!r}")
        cue = cue_map[key]
        end_rel = cue["rel"] + ds
        fits = cue["rel"] >= DURATION or end_rel <= min(cue["window_end"], DURATION) + 1e-9
        if not fits:
            c_ok = False
            errs.append(f"{key}: caption {cue['rel']}+{ds}={end_rel} exceeds window {cue['window_end']}")
        caption_checks[key] = {
            "text": txt, "lines": txt.split("\n"), "accent": accent,
            "display_seconds": ds, "rel_start": cue["rel"], "rel_end": min(end_rel, DURATION),
            "fits_window": fits, "flash": flash,
            "renders_in_strict_trim": cue["rel"] < DURATION,
            "safe_charset_ascii": all(ord(ch) < 128 for ch in txt.replace("\n", "")),
        }
    checks["all_captions_valid"] = all(v["fits_window"] for v in caption_checks.values()) and len(caption_checks) == 10

    overlays = style.get("overlays", [])
    overlay_checks = []
    for i, ov in enumerate(overlays):
        f = Path(ov.get("file", ""))
        resolved = (STYLE_PATH.parent / f).resolve()
        ok = resolved.is_file() and isinstance(ov.get("width"), int) and ov["width"] > 0 \
            and isinstance(ov.get("y"), int) and isinstance(ov.get("at"), (int, float)) \
            and isinstance(ov.get("duration"), (int, float)) and ov["duration"] > 0 \
            and isinstance(ov.get("alpha"), (int, float)) and 0 <= ov["alpha"] <= 1 \
            and (ov.get("x") == "center" or isinstance(ov.get("x"), int))
        if not ok:
            errs.append(f"overlay {i}: invalid or missing file {ov.get('file')!r} -> {resolved}")
        overlay_checks.append({
            "index": i, "file": ov.get("file"), "resolved": str(resolved), "exists": resolved.is_file(),
            "at": ov.get("at"), "duration": ov.get("duration"), "width": ov.get("width"),
            "x": ov.get("x"), "y": ov.get("y"), "alpha": ov.get("alpha"),
            "within_timeline": ov.get("at", 0) + ov.get("duration", 0) <= DURATION + 1e-9,
        })
    checks["all_overlays_valid"] = all(o["exists"] and o["within_timeline"] for o in overlay_checks)

    # safe rect check for caption box top-left (top = caption_y*H) and two-line height estimate
    caption_top = round(style["caption_y"] * H)
    est_line_h = round(style["font_size"] * 1.25)
    est_max_h = 2 * est_line_h + LINE_SPACING + 2 * BOX_BORDER
    checks["caption_box_inside_safe_rect"] = caption_top >= SAFE["y0"] and caption_top + est_max_h <= SAFE["y1"]
    checks["no_error"] = len(errs) == 0
    return {
        "checks": checks, "errors": errs, "colors": colors,
        "caption_checks": caption_checks, "overlay_checks": overlay_checks,
        "estimated_caption_box": {"top": caption_top, "max_height": est_max_h,
                                  "bottom": caption_top + est_max_h, "safe_y": [SAFE["y0"], SAFE["y1"]]},
        "overlay_geometry_portrait": [
            {"at": o["at"], "duration": o["duration"], "width": o["width"], "y": o["y"],
             "bottom_estimate": o["y"] + round(o["width"] * (1.0 if "sigil" in o["file"] else 0.375))}
            for o in overlays
        ],
    }


def esc_graph_value(v: str) -> str:
    # single-quoted filtergraph value; paths in our workspace contain no single quotes
    return "'" + v.replace("'", "") + "'"


def build_segment(style: dict, seg: dict, graph_path: Path, out_mp4: Path, inputs_dir: Path) -> dict:
    rel0 = seg["rel_start"]
    dur = seg["dur"]
    rel1 = rel0 + dur
    fade_default = float(style["fade_seconds"])
    textfiles = []
    graph = [f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1[vbase]"]
    cur = "vbase"
    extra_inputs = []

    # overlays active in window
    active_overlays = []
    for ov in style["overlays"]:
        s, e = ov["at"], ov["at"] + ov["duration"]
        if s < rel1 and e > rel0:
            active_overlays.append((max(s, rel0) - rel0, ov, e - max(s, rel0)))
    # active flashes
    active_flashes = []
    for key, cap in style["captions"].items():
        cue = next(c for c in CUES if c["key"] == key)
        flash = cap.get("flash")
        if not flash or cue["rel"] >= DURATION:
            continue
        s, e = cue["rel"], cue["rel"] + flash["seconds"]
        if s < rel1 and e > rel0:
            active_flashes.append((s - rel0, flash, key))
    # active captions
    active_captions = []
    for key, cap in style["captions"].items():
        cue = next(c for c in CUES if c["key"] == key)
        if cue["rel"] >= DURATION:
            continue
        ds = float(cap.get("display_seconds", style["display_seconds"]))
        s = cue["rel"]
        e = min(s + ds, DURATION)
        if s < rel1 and e > rel0:
            active_captions.append((max(s, rel0) - rel0, e - max(s, rel0), key, cap))

    n = 1
    for at_local, ov, dur_local in active_overlays:
        src = (STYLE_PATH.parent / ov["file"]).resolve()
        extra_inputs += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", str(src)]
        fade = min(OVERLAY_FADE, dur_local / 2)
        shift = at_local
        graph.append(
            f"[{n}:v]scale={ov['width']}:-2,format=rgba,colorchannelmixer=aa={ov['alpha']},"
            f"fade=t=in:st=0:d={fade}:alpha=1,fade=t=out:st={max(0.0, dur_local - fade):.3f}:d={fade}:alpha=1,"
            f"setpts=PTS+{shift:.3f}/TB[ov{n}]"
        )
        nxt = f"v{n}"
        graph.append(
            f"[{cur}][ov{n}]overlay=x=(W-w)/2:y={ov['y']}:"
            f"enable='between(t,{at_local:.3f},{at_local + dur_local:.3f})'[{nxt}]"
        )
        cur = nxt
        n += 1

    fi = 0
    for st, flash, key in active_flashes:
        sec = float(flash["seconds"])
        half = sec / 2.0
        graph.append(
            f"color=c=0x{flash['color'].lstrip('#')}:s={W}x{H}:r=30:d={sec},format=rgba,"
            f"colorchannelmixer=aa={flash['alpha']},fade=t=in:st=0:d={half}:alpha=1,"
            f"fade=t=out:st={half}:d={sec - half}:alpha=1,setpts=PTS+{st:.3f}/TB[flash{fi}]"
        )
        nxt = f"vf{fi}"
        graph.append(
            f"[{cur}][flash{fi}]overlay=enable='between(t,{st:.3f},{st + sec:.3f})'[{nxt}]"
        )
        cur = nxt
        fi += 1

    for st, dur_c, key, cap in active_captions:
        fade = min(fade_default, dur_c / 2.0)
        txt_path = inputs_dir / f"cap_{seg['id']}_{len(textfiles)}.txt"
        txt_path.write_text(cap["text"], encoding="utf-8")
        textfiles.append(str(txt_path))
        en = st + dur_c
        alpha_expr = (
            f"if(lt(t,{st:.3f}),0,if(lt(t,{st + fade:.3f}),(t-{st:.3f})/{fade:.3f},"
            f"if(lt(t,{en - fade:.3f}),1,if(lt(t,{en:.3f}),({en:.3f}-t)/{fade:.3f},0))))"
        )
        accent = cap["accent"]
        y_expr = f"h*{style['caption_y']}+{BOX_BORDER}"
        dfilter = (
            f"drawtext=fontfile={esc_graph_value(style['font'])}:textfile={esc_graph_value(str(txt_path))}:"
            f"expansion=none:fontsize={style['font_size']}:fontcolor={style['fg']}:"
            f"box=1:boxcolor={style['bg']}@{style['box_alpha']}:boxborderw={BOX_BORDER}:"
            f"borderw={style['border_width']}:bordercolor={accent}:shadowx=3:shadowy=3:shadowcolor={style['shadow']}:"
            f"line_spacing={LINE_SPACING}:x=(w-text_w)/2:y={y_expr}:alpha='{alpha_expr}':"
            f"enable='between(t,{st:.3f},{en:.3f})'"
        )
        nxt = f"vt{len(textfiles)}"
        graph.append(f"[{cur}]{dfilter}[{nxt}]")
        cur = nxt

    graph.append(f"[{cur}]format=yuv420p[vout]")
    graph_path.write_text(";\n".join(graph) + "\n", encoding="utf-8")

    src_args = ["-ss", f"{seg['src_start']:.3f}", "-t", f"{dur:.3f}", "-i", str(SOURCE)]
    cmd = [
        FFMPEG, "-hide_banner", "-y",
        *src_args,
        *extra_inputs,
        "-/filter_complex", str(graph_path),
        "-map", "[vout]", "-t", f"{dur:.3f}", "-r", "30", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out_mp4),
    ]
    res = run(cmd)
    return {
        "graph_path": str(graph_path), "graph_text": graph_path.read_text(encoding="utf-8"),
        "input_args": src_args + extra_inputs,
        "textfiles": textfiles, "command": res, "out_mp4": str(out_mp4),
        "active_captions": [k for _, _, k, _ in active_captions],
        "active_overlays": [ov["file"] for _, ov, _ in active_overlays],
        "active_flashes": [k for _, _, k in active_flashes],
    }


def extract_graph_frame(input_args: list[str], graph_text: str, n: int, out_png: Path, work: Path) -> dict:
    """Extract frame n as lossless RGB24 PNG directly from the filtergraph (no x264 noise)."""
    graph_n = graph_text.replace(
        "format=yuv420p[vout]",
        f"format=yuv420p,select=eq(n\\,{n}),format=rgb24[vout]",
    )
    assert graph_n != graph_text, "graph missing format=yuv420p[vout] tail"
    gpath = work / f"graph_frame_{n}.txt"
    gpath.write_text(graph_n, encoding="utf-8")
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        *input_args,
        "-/filter_complex", str(gpath),
        "-map", "[vout]", "-frames:v", "1", "-pix_fmt", "rgb24", str(out_png),
    ]
    return run(cmd)


def render_baseline(seg: dict, graph_path: Path, baseline_mp4: Path) -> dict:
    """Render the same source window with the same encoder settings and no VFX."""
    graph_text = f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p[vout]\n"
    graph_path.write_text(graph_text, encoding="utf-8")
    src_args = ["-ss", f"{seg['src_start']:.3f}", "-t", f"{seg['dur']:.3f}", "-i", str(SOURCE)]
    cmd = [
        FFMPEG, "-hide_banner", "-y",
        *src_args,
        "-/filter_complex", str(graph_path),
        "-map", "[vout]", "-t", f"{seg['dur']:.3f}", "-r", "30", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(baseline_mp4),
    ]
    return {"command": run(cmd), "graph_text": graph_text, "input_args": src_args}


def transform_png(in_png: Path, out_png: Path, vf: str) -> dict:
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(in_png),
           "-vf", vf, "-frames:v", "1", "-pix_fmt", "rgb24", str(out_png)]
    return run(cmd)


def signalstats(png: Path) -> dict:
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(png),
           "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"]
    p = subprocess.run(cmd, text=True, capture_output=True)
    vals = {}
    for line in p.stdout.splitlines():
        if "=" in line and line.startswith("lavfi.signalstats."):
            k, v = line.split("=", 1)
            vals[k.split(".", 2)[2]] = float(v)
    return {"exit_code": p.returncode, "YAVG": round(vals.get("YAVG", float("nan")), 3),
            "YMIN": round(vals.get("YMIN", float("nan")), 3), "YMAX": round(vals.get("YMAX", float("nan")), 3),
            "YSTD": round(vals.get("YSTD", float("nan")), 3)}


def diff_bbox(a_png: Path, b_png: Path, threshold: int = 16) -> dict:
    a = np.asarray(Image.open(a_png).convert("RGB")).astype(np.int16)
    b = np.asarray(Image.open(b_png).convert("RGB")).astype(np.int16)
    if a.shape != b.shape:
        return {"error": f"shape mismatch {a.shape} vs {b.shape}"}
    d = np.abs(a - b).max(axis=2)
    mask = d > threshold
    ys, xs = np.where(mask)
    h, w = mask.shape
    if len(xs) == 0:
        return {"threshold": threshold, "changed_pixels": 0, "changed_fraction": 0.0, "bbox": None}
    return {
        "threshold": threshold, "changed_pixels": int(len(xs)),
        "changed_fraction": round(float(len(xs)) / (w * h), 6),
        "bbox": {"x0": int(xs.min()), "y0": int(ys.min()), "x1": int(xs.max()), "y1": int(ys.max())},
    }


def bbox_in_rect(bbox: dict | None, rect: dict) -> bool:
    if not bbox:
        return True
    return (bbox["x0"] >= rect["x0"] and bbox["x1"] <= rect["x1"]
            and bbox["y0"] >= rect["y0"] and bbox["y1"] <= rect["y1"])


def map_rect_to_landscape(rect: dict) -> dict:
    xf = LAND_OUT[0] / W
    yf = LAND_OUT[1] / LAND_CROP[1]
    cy, cx = LAND_CROP[3], LAND_CROP[2]
    return {
        "x0": round((rect["x0"] - cx) * xf), "x1": round((rect["x1"] - cx) * xf),
        "y0": round((rect["y0"] - cy) * yf), "y1": round((rect["y1"] - cy) * yf),
    }


def main() -> int:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    style = json.loads(STYLE_PATH.read_text(encoding="utf-8"))
    validation = validate_style(style)
    if not validation["checks"]["no_error"]:
        print("STYLE VALIDATION FAILED:", validation["errors"], file=sys.stderr)
        return 2

    results = {
        "kind": "lunar-style-verification",
        "schema_version": 1,
        "generated_by": "assets/vfx/test/verify_style.py",
        "frame_source": "lossless RGB24 PNG extracted directly from the filtergraph before x264; encoded portrait mp4 probed separately",
        "style_path": str(STYLE_PATH),
        "source": str(SOURCE),
        "env": {
            "ffmpeg": subprocess.run([FFMPEG, "-hide_banner", "-version"], text=True, capture_output=True).stdout.splitlines()[0],
            "ffprobe": subprocess.run([FFPROBE, "-hide_banner", "-version"], text=True, capture_output=True).stdout.splitlines()[0],
            "tmpdir": str(SCRATCH),
        },
        "style_validation": validation,
        "test_geometry": {
            "portrait": [W, H], "safe_rect_portrait": SAFE,
            "landscape_crop": {"crop": f"{LAND_CROP[0]}:{LAND_CROP[1]}:{LAND_CROP[2]}:{LAND_CROP[3]}",
                               "scale": f"{LAND_OUT[0]}:{LAND_OUT[1]}",
                               "mapped_safe_rect": map_rect_to_landscape(SAFE)},
            "square_crop": f"{SQUARE_CROP[0]}:{SQUARE_CROP[1]}:{SQUARE_CROP[2]}:{SQUARE_CROP[3]}",
            "box_border": BOX_BORDER, "line_spacing": LINE_SPACING, "overlay_fade": OVERLAY_FADE,
        },
        "segments": [],
        "summary": {},
    }

    for seg in SEGMENTS:
        sid = seg["id"]
        sdir = SCRATCH / sid
        sdir.mkdir(parents=True, exist_ok=True)
        out_mp4 = sdir / f"{sid}_portrait.mp4"
        baseline_mp4 = sdir / f"{sid}_baseline.mp4"
        t0 = time.time()
        build = build_segment(style, seg, sdir / "graph.txt", out_mp4, sdir)
        baseline_build = render_baseline(seg, sdir / "graph_baseline.txt", baseline_mp4)
        baseline_cmd = baseline_build["command"]
        seg_res = {
            "id": sid, "source_start": seg["src_start"], "rel_start": seg["rel_start"],
            "duration": seg["dur"], "render": build,
            "baseline_render": {"command": baseline_cmd, "graph_path": str(sdir / "graph_baseline.txt")},
            "seconds_total": None, "probe": None, "baseline_probe": None, "frames": {},
        }
        if build["command"]["exit_code"] == 0 and out_mp4.is_file() and baseline_cmd["exit_code"] == 0 and baseline_mp4.is_file():
            seg_res["probe"] = ffprobe_json(out_mp4)
            seg_res["baseline_probe"] = ffprobe_json(baseline_mp4)
            for label, n in seg["frames"]:
                t = n / 30.0
                base_p = TEST_DIR / f"{sid}_{label}_baseline.png"
                port_p = TEST_DIR / f"{sid}_{label}_portrait.png"
                land_p = TEST_DIR / f"{sid}_{label}_landscape.png"
                sq_p = TEST_DIR / f"{sid}_{label}_square.png"
                extract_graph_frame(baseline_build["input_args"], baseline_build["graph_text"], n, base_p, sdir)
                extract_graph_frame(build["input_args"], build["graph_text"], n, port_p, sdir)
                transform_png(port_p, land_p, "crop=1080:608:0:180,scale=1920:1080:flags=lanczos")
                land_base_p = TEST_DIR / f"{sid}_{label}_baseline_landscape.png"
                transform_png(base_p, land_base_p, "crop=1080:608:0:180,scale=1920:1080:flags=lanczos")
                fr = {
                    "frame_index": n, "time_local": round(t, 4), "rel_time": round(seg["rel_start"] + t, 4),
                    "portrait_png": port_p.name, "baseline_png": base_p.name,
                    "landscape_png": land_p.name, "landscape_baseline_png": land_base_p.name,
                    "portrait_diff": diff_bbox(port_p, base_p),
                    "landscape_diff": diff_bbox(land_p, land_base_p),
                }
                # optional square on first cue_hold of seg_0923
                if sid == "seg_0923" and label == "cue_hold":
                    sq_base_p = TEST_DIR / f"{sid}_{label}_baseline_square.png"
                    transform_png(port_p, sq_p, "crop=1080:1080:0:0")
                    transform_png(base_p, sq_base_p, "crop=1080:1080:0:0")
                    fr["square_png"] = sq_p.name
                    fr["square_baseline_png"] = sq_base_p.name
                    fr["square_diff"] = diff_bbox(sq_p, sq_base_p)
                # YAVG stats
                fr["signalstats"] = {
                    "rendered_portrait": signalstats(port_p),
                    "baseline_portrait": signalstats(base_p),
                }
                fr["yavg_delta"] = round(fr["signalstats"]["rendered_portrait"]["YAVG"]
                                         - fr["signalstats"]["baseline_portrait"]["YAVG"], 3)
                # containment checks
                fr["portrait_safe_rect_ok"] = bbox_in_rect(fr["portrait_diff"].get("bbox"), SAFE)
                land_safe = map_rect_to_landscape(SAFE)
                fr["landscape_safe_rect_ok"] = bbox_in_rect(fr["landscape_diff"].get("bbox"), land_safe)
                fr["landscape_changed_visible"] = fr["landscape_diff"].get("changed_pixels", 0) > 500
                fr["full_frame_flash"] = (label == "flash_peak")
                # expected visibility per frame label
                expect = (label in ("cue_hold", "end_sigil") or label == "flash_peak")
                fr["expected_vfx_visible"] = expect
                seg_res["frames"][label] = fr
        seg_res["seconds_total"] = round(time.time() - t0, 3)
        results["segments"].append(seg_res)
        print(f"{sid}: exit={build['command']['exit_code']} {seg_res['seconds_total']}s probe={seg_res['probe']}", flush=True)

    # Summary checks
    sum_cues = {}
    for seg in results["segments"]:
        if not seg["probe"]:
            continue
        for label, fr in seg["frames"].items():
            key = f"{seg['id']}:{label}"
            sum_cues[key] = {
                "portrait_safe_rect_ok": fr["portrait_safe_rect_ok"],
                "landscape_safe_rect_ok": fr["landscape_safe_rect_ok"],
                "landscape_changed_visible": fr["landscape_changed_visible"],
                "yavg_delta": fr["yavg_delta"],
                "portrait_changed_pixels": fr["portrait_diff"].get("changed_pixels", 0),
                "landscape_changed_pixels": fr["landscape_diff"].get("changed_pixels", 0),
                "portrait_bbox": fr["portrait_diff"].get("bbox"),
                "landscape_bbox": fr["landscape_diff"].get("bbox"),
                "square_diff": fr.get("square_diff"),
            }
    results["summary"] = {
        "segments_rendered": sum(1 for s in results["segments"] if s["probe"]),
        "segments_total": len(results["segments"]),
        "all_setup_ok": sum_cues,
        "all_safe_rect_ok": all(
            v["portrait_safe_rect_ok"] and v["landscape_safe_rect_ok"]
            for k, v in sum_cues.items() if "flash_peak" not in k),
        "all_clean_tail_no_change": all(
            v["portrait_changed_pixels"] == 0 and v["landscape_changed_pixels"] == 0
            for k, v in sum_cues.items() if "clean_tail" in k),
        "all_expected_landscape_visible": all(
            v["landscape_changed_visible"] for k, v in sum_cues.items()
            if "flash_peak" not in k and "clean_tail" not in k),
    }
    out_json = TEST_DIR / "verification.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("WROTE", out_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
