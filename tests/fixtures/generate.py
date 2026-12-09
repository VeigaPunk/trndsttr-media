#!/usr/bin/env python3
"""Generate deterministic micro media fixtures with the host FFmpeg.

Stdlib only. Every fixture is synthesized from FFmpeg lavfi sources
(``testsrc2``/``testsrc``/``sine``); no real-world media is used or published.

Usage::

    python tests/fixtures/generate.py --out DIR [--overwrite] [--rgb24]
        [--ffmpeg PATH] [--ffprobe PATH]

Outputs in ``DIR``:

* ``fixture-landscape.mp4`` -- 160x90, 30 fps, 1 s H.264 (yuv420p) + 1000 Hz
  sine AAC-LC 48 kHz stereo.
* ``fixture-captions.srt`` -- two cues inside the fixture duration.
* ``fixture-rgb24.mov`` -- only with ``--rgb24``: 64x36 ``testsrc`` PNG rgb24
  video, no audio; a source that must not be stream-copied to an H.264
  delivery.
* ``fixtures.json`` -- manifest: FFmpeg version line, exact argv, sha256,
  byte size and ffprobe facts of each fixture. Paths are basenames only.

Existing outputs are refused unless ``--overwrite`` is given. Outputs are
written to a temporary sibling and renamed into place; a target that is a
symlink or not a regular file is always refused.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LANDSCAPE = "fixture-landscape.mp4"
CAPTIONS = "fixture-captions.srt"
RGB24 = "fixture-rgb24.mov"
MANIFEST = "fixtures.json"

DURATION = 1
CAPTION_TEXT = (
    "1\n00:00:00,000 --> 00:00:00,500\nFixture caption one\n\n"
    "2\n00:00:00,500 --> 00:00:01,000\nFixture caption two\n"
)

# Bit-exact flags plus single-threaded encoding keep output stable for a given
# FFmpeg/libx264 build. Hashes are recorded, not asserted across builds.
_COMMON_OUT = ["-map_metadata", "-1", "-fflags", "+bitexact", "-threads", "1"]


def landscape_args(out: Path) -> list[str]:
    return [
        "-f", "lavfi", "-i", f"testsrc2=size=160x90:rate=30:duration={DURATION}",
        "-f", "lavfi", "-i", f"sine=frequency=1000:sample_rate=48000:duration={DURATION}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-flags:v", "+bitexact",
        "-c:a", "aac", "-ac", "2", "-b:a", "96k", "-flags:a", "+bitexact",
        *_COMMON_OUT, "-movflags", "+faststart", "-f", "mp4", str(out),
    ]


def rgb24_args(out: Path) -> list[str]:
    return [
        "-f", "lavfi", "-i", f"testsrc=size=64x36:rate=30:duration={DURATION}",
        "-map", "0:v:0", "-c:v", "png", "-pix_fmt", "rgb24", "-flags:v", "+bitexact",
        *_COMMON_OUT, "-f", "mov", str(out),
    ]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def probe(ffprobe: str, path: Path) -> dict:
    proc = subprocess.run(
        [
            ffprobe, "-v", "error", "-of", "json",
            "-show_entries",
            "format=format_name,duration:stream=index,codec_type,codec_name,profile,"
            "width,height,pix_fmt,avg_frame_rate,sample_rate,channels",
            str(path),
        ],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(proc.stdout)
    return {"format": data.get("format", {}), "streams": data.get("streams", [])}


def ffmpeg_version(ffmpeg: str) -> str:
    proc = subprocess.run([ffmpeg, "-version"], check=True, capture_output=True, text=True)
    return proc.stdout.splitlines()[0].strip()


def check_target(path: Path, overwrite: bool) -> None:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SystemExit(f"refusing unsafe target (symlink or non-regular file): {path.name}")
    if path.exists() and not overwrite:
        raise SystemExit(f"refusing to overwrite existing {path.name}; pass --overwrite")


def staging(path: Path) -> Path:
    return path.with_name(f".{path.stem}.partial{path.suffix}")


def run_ffmpeg(ffmpeg: str, args: list[str]) -> None:
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args], check=True)


def write_text(path: Path, text: str) -> None:
    tmp = staging(path)
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def generate(out_dir: Path, *, overwrite: bool, rgb24: bool, ffmpeg: str, ffprobe: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [LANDSCAPE, CAPTIONS, MANIFEST] + ([RGB24] if rgb24 else [])
    for name in targets:
        check_target(out_dir / name, overwrite)

    builders = {LANDSCAPE: landscape_args}
    if rgb24:
        builders[RGB24] = rgb24_args

    entries = {}
    for name, build in builders.items():
        final = out_dir / name
        tmp = staging(final)
        args = build(tmp)
        try:
            run_ffmpeg(ffmpeg, args)
            os.replace(tmp, final)
        finally:
            tmp.unlink(missing_ok=True)
        recorded = [Path(ffmpeg).name, *args[:-1], name]
        entries[name] = {
            "argv": recorded,
            "sha256": sha256(final),
            "bytes": final.stat().st_size,
            "probe": probe(ffprobe, final),
        }

    write_text(out_dir / CAPTIONS, CAPTION_TEXT)
    entries[CAPTIONS] = {
        "sha256": sha256(out_dir / CAPTIONS),
        "bytes": (out_dir / CAPTIONS).stat().st_size,
        "cues": 2,
    }

    manifest = {
        "kind": "media-fixtures",
        "schema_version": 1,
        "evidence": "empirically_tested",
        "synthetic": True,
        "ffmpeg_version": ffmpeg_version(ffmpeg),
        "files": entries,
    }
    write_text(out_dir / MANIFEST, json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", required=True, type=Path, help="output directory (required, no default)")
    parser.add_argument("--overwrite", action="store_true", help="replace existing fixture files")
    parser.add_argument("--rgb24", action="store_true", help="also write the rgb24 PNG/MOV source")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args(argv)
    for tool in (args.ffmpeg, args.ffprobe):
        if shutil.which(tool) is None:
            parser.error(f"executable not found: {tool}")
    manifest = generate(
        args.out, overwrite=args.overwrite, rgb24=args.rgb24, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe
    )
    json.dump(manifest, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
