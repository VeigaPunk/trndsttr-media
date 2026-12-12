#!/usr/bin/env python3
"""Inventory the operator OST folder: sizes, hashes and ffprobe stream metadata.

The walk is deliberately shallow: the ``--source`` directory itself plus its
``original-ogg/`` child. Nothing outside that tree is read, symlinks are
skipped, and the only external program invoked is ffprobe. The output is a
deterministic JSON snapshot (fixed generated date, tracks sorted by relative
path, sorted keys, atomic replace), so a second run over unchanged bytes
reproduces a byte-identical file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
KIND = "ost-inventory"
GENERATED = "2026-12-12"
AUDIO_SUFFIXES = frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})
OGG_DIR = "original-ogg"


class InventoryError(Exception):
    """User-facing failure; main prints it and exits 1 without a partial file."""


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(chunk):
            digest.update(block)
    return digest.hexdigest()


def probe(ffprobe: str, path: Path) -> dict[str, Any]:
    """Run ffprobe JSON over one file and return the parsed payload."""
    argv = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        raise InventoryError(f"ffprobe not found: {ffprobe}") from None
    if proc.returncode != 0:
        detail = proc.stderr.strip().splitlines()
        reason = detail[0] if detail else f"ffprobe exited {proc.returncode}"
        raise InventoryError(f"ffprobe failed on {path.name}: {reason}")
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise InventoryError(f"ffprobe returned invalid JSON for {path.name}: {exc}") from None
    if not isinstance(payload, dict):
        raise InventoryError(f"ffprobe returned a non-object payload for {path.name}")
    return payload


def _audio_stream(payload: dict[str, Any], path: Path) -> dict[str, Any]:
    for stream in payload.get("streams") or []:
        if isinstance(stream, dict) and stream.get("codec_type") == "audio":
            return stream
    raise InventoryError(f"no audio stream in {path.name}")


def _int_or_none(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _seconds_or_none(value: Any) -> float | None:
    try:
        return round(float(value), 3)
    except (TypeError, ValueError):
        return None


def _tags(stream: dict[str, Any], fmt: dict[str, Any]) -> dict[str, str]:
    """Lowercased string tags; format tags win over stream tags on collisions."""
    tags: dict[str, str] = {}
    for source in (stream.get("tags") or {}, fmt.get("tags") or {}):
        if not isinstance(source, dict):
            continue
        for key, value in source.items():
            if isinstance(key, str) and key.strip() and isinstance(value, str) and value.strip():
                tags[key.strip().lower()] = value.strip()
    return tags


def audio_files(source: Path) -> list[Path]:
    """Regular, non-symlink audio files directly in source and source/original-ogg."""
    roots = [source, source / OGG_DIR]
    found: list[Path] = []
    for root in roots:
        if root is source:
            if not source.is_dir():
                raise InventoryError(f"source is not a directory: {source}")
        elif root.is_symlink() or not root.is_dir():
            continue
        for entry in root.iterdir():
            if entry.is_symlink() or not entry.is_file():
                continue
            if entry.suffix.lower() in AUDIO_SUFFIXES:
                found.append(entry)
    found.sort(key=lambda path: path.relative_to(source).as_posix())
    if not found:
        raise InventoryError(f"no audio files found under {source}")
    return found


def build_track(ffprobe: str, source: Path, path: Path) -> dict[str, Any]:
    payload = probe(ffprobe, path)
    stream = _audio_stream(payload, path)
    fmt = payload.get("format") or {}
    if not isinstance(fmt, dict):
        fmt = {}
    duration = fmt.get("duration", stream.get("duration"))
    bit_rate = stream.get("bit_rate", fmt.get("bit_rate"))
    return {
        "path": path.relative_to(source).as_posix(),
        "ext": path.suffix.lower().lstrip("."),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "duration_seconds": _seconds_or_none(duration),
        "codec_name": stream.get("codec_name"),
        "sample_rate": _int_or_none(stream.get("sample_rate")),
        "channels": _int_or_none(stream.get("channels")),
        "bit_rate": _int_or_none(bit_rate),
        "tags": _tags(stream, fmt),
    }


def build_inventory(source: Path, ffprobe: str) -> dict[str, Any]:
    tracks = [build_track(ffprobe, source, path) for path in audio_files(source)]
    durations = [track["duration_seconds"] for track in tracks]
    total_duration = round(sum(value for value in durations if value is not None), 3)
    return {
        "kind": KIND,
        "schema_version": SCHEMA_VERSION,
        "source": str(source),
        "generated": GENERATED,
        "summary": {
            "files": len(tracks),
            "mp3": sum(1 for track in tracks if track["ext"] == "mp3"),
            "ogg": sum(1 for track in tracks if track["ext"] == "ogg"),
            "total_bytes": sum(track["bytes"] for track in tracks),
            "total_duration_seconds": total_duration,
        },
        "tracks": tracks,
    }


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", required=True, type=Path, help="OST folder to inventory (required)")
    parser.add_argument("--out", required=True, type=Path, help="JSON snapshot path (required)")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args(argv)
    if shutil.which(args.ffprobe) is None:
        parser.error(f"executable not found: {args.ffprobe}")
    source = args.source.resolve()
    try:
        inventory = build_inventory(source, args.ffprobe)
        write_json_atomic(args.out, inventory)
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    summary = inventory["summary"]
    print(
        f"inventoried {summary['files']} files "
        f"({summary['mp3']} mp3, {summary['ogg']} ogg, "
        f"{summary['total_bytes']} bytes, {summary['total_duration_seconds']} s) -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
