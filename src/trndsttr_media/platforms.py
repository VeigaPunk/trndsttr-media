"""Load and validate machine-readable platform profiles (`platforms/<id>.json`)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
ENV_DIR = "TRNDSTTR_MEDIA_PLATFORMS"
FRAMES = ("landscape", "portrait", "square")
METADATA_KEYS = ("title_max_chars", "description_max_chars", "tags_max_chars")
DISCLOSURE_SURFACES = ("api", "web", "none")
EVIDENCE_LABELS = ("documented", "environment_observed", "empirically_tested", "unavailable")
_ASPECT_RE = re.compile(r"^([1-9][0-9]*):([1-9][0-9]*)$")
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class PlatformError(ValueError):
    """A platform id is unknown or its profile violates the schema."""


def platforms_dir() -> Path:
    override = os.environ.get(ENV_DIR)
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "platforms"


def list_platforms(directory: Path | None = None) -> list[str]:
    directory = directory or platforms_dir()
    if not directory.is_dir():
        return []
    return sorted(p.stem for p in directory.glob("*.json") if _ID_RE.match(p.stem))


def _positive_or_null(value: Any, key: str, integer: bool) -> None:
    if value is None:
        return
    kinds = (int,) if integer else (int, float)
    if isinstance(value, bool) or not isinstance(value, kinds) or value <= 0:
        kind = "integer" if integer else "number"
        raise PlatformError(f"{key} must be null or a positive {kind}, got {value!r}")


def _string_list(value: Any, key: str) -> list[str]:
    """A list of names; an empty list means the constraint is undocumented (checks are skipped)."""
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise PlatformError(f"{key} must be a list of strings (empty = unknown)")
    return [v.lower() for v in value]


def _positive_int(value: Any, key: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise PlatformError(f"{key} must be a positive integer, got {value!r}")


def _evidence(value: Any, key: str) -> None:
    if value not in EVIDENCE_LABELS:
        raise PlatformError(f"{key} must be one of {', '.join(EVIDENCE_LABELS)}, got {value!r}")


def _object(value: Any, key: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PlatformError(f"{key} must be an object")
    return value


def _validate_generation(gen: Any) -> None:
    """The `generation` block: synthetic-media disclosure plus cover/clip targets for generated assets."""
    gen = _object(gen, "generation")
    disclosure = _object(gen.get("disclosure"), "generation.disclosure")
    surface = disclosure.get("surface")
    if surface not in DISCLOSURE_SURFACES:
        raise PlatformError(
            f"generation.disclosure.surface must be one of {', '.join(DISCLOSURE_SURFACES)}, got {surface!r}"
        )
    field = disclosure.get("field")
    if surface == "none":
        if field is not None:
            raise PlatformError("generation.disclosure.field must be null when surface is none")
    elif not isinstance(field, str) or not field.strip():
        raise PlatformError(f"generation.disclosure.field must be a non-empty string for surface {surface}")
    if "value" not in disclosure:
        raise PlatformError("generation.disclosure.value is required (null when no field exists)")
    if surface != "none" and disclosure["value"] is None:
        raise PlatformError(f"generation.disclosure.value must not be null for surface {surface}")
    _evidence(disclosure.get("evidence"), "generation.disclosure.evidence")
    for key in ("notes", "source"):
        if not isinstance(disclosure.get(key), str) or not disclosure[key].strip():
            raise PlatformError(f"generation.disclosure.{key} must be a non-empty string")
    if not disclosure["source"].startswith("https://"):
        raise PlatformError("generation.disclosure.source must be an https URL")

    targets = _object(gen.get("targets"), "generation.targets")
    if "cover" not in targets:
        raise PlatformError("generation.targets.cover is required (null when there is no custom cover upload)")
    cover = targets["cover"]
    if cover is not None:
        cover = _object(cover, "generation.targets.cover")
        for axis in ("width", "height"):
            _positive_int(cover.get(axis), f"generation.targets.cover.{axis}")
        _string_list(cover.get("formats"), "generation.targets.cover.formats")
        _positive_or_null(cover.get("max_bytes"), "generation.targets.cover.max_bytes", integer=True)
        api_field = cover.get("api_field")
        if api_field is not None and (not isinstance(api_field, str) or not api_field.strip()):
            raise PlatformError("generation.targets.cover.api_field must be null or a non-empty string")
        _evidence(cover.get("evidence"), "generation.targets.cover.evidence")
    clip = _object(targets.get("clip"), "generation.targets.clip")
    for axis in ("width", "height"):
        value = clip.get(axis)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value % 2:
            raise PlatformError(f"generation.targets.clip.{axis} must be a positive even integer")
    aspect = clip.get("aspect")
    match = _ASPECT_RE.match(aspect) if isinstance(aspect, str) else None
    if not match or int(match[1]) * clip["height"] != int(match[2]) * clip["width"]:
        raise PlatformError(
            f"generation.targets.clip.aspect {aspect!r} must be 'W:H' matching "
            f"{clip['width']}x{clip['height']}"
        )
    _positive_or_null(clip.get("max_seconds"), "generation.targets.clip.max_seconds", integer=False)
    _evidence(clip.get("evidence"), "generation.targets.clip.evidence")


def validate_platform(data: Any, platform_id: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise PlatformError(f"platform {platform_id}: profile must be a JSON object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise PlatformError(
            f"platform {platform_id}: schema_version must be {SCHEMA_VERSION}, got {data.get('schema_version')!r}"
        )
    if data.get("id") != platform_id:
        raise PlatformError(f"platform {platform_id}: id field is {data.get('id')!r}")
    try:
        data["accepted_containers"] = _string_list(data.get("accepted_containers"), "accepted_containers")
        data["video_codecs"] = _string_list(data.get("video_codecs"), "video_codecs")
        data["audio_codecs"] = _string_list(data.get("audio_codecs"), "audio_codecs")
        _positive_or_null(data.get("max_bytes"), "max_bytes", integer=True)
        _positive_or_null(data.get("max_duration_seconds"), "max_duration_seconds", integer=False)
        metadata = data.get("metadata")
        if not isinstance(metadata, dict):
            raise PlatformError("metadata must be an object")
        for key in METADATA_KEYS:
            _positive_or_null(metadata.get(key), f"metadata.{key}", integer=True)
        profiles = data.get("profiles")
        if not isinstance(profiles, dict) or not profiles:
            raise PlatformError("profiles must be a non-empty object")
        for frame, dims in profiles.items():
            if frame not in FRAMES:
                raise PlatformError(f"profiles.{frame}: unknown frame (expected one of {', '.join(FRAMES)})")
            if not isinstance(dims, dict):
                raise PlatformError(f"profiles.{frame} must be an object")
            for axis in ("width", "height"):
                value = dims.get(axis)
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value % 2:
                    raise PlatformError(f"profiles.{frame}.{axis} must be a positive even integer")
        if data.get("default_frame") not in profiles:
            raise PlatformError(f"default_frame {data.get('default_frame')!r} has no entry in profiles")
        if "generation" in data:
            _validate_generation(data["generation"])
    except PlatformError as exc:
        raise PlatformError(f"platform {platform_id}: {exc}") from None
    return data


def load_platform(platform_id: str, directory: Path | None = None) -> dict[str, Any]:
    directory = directory or platforms_dir()
    available = list_platforms(directory)
    if platform_id not in available:
        listing = ", ".join(available) if available else f"none found in {directory}"
        raise PlatformError(f"unknown platform {platform_id!r}; available: {listing}")
    path = directory / f"{platform_id}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PlatformError(f"platform {platform_id}: invalid JSON: {exc}") from None
    return validate_platform(data, platform_id)
