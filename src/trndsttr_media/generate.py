"""Generate AMR images/videos, or import an app's clip, with a provenance manifest beside each asset.

Runs are transactional: an existing asset or manifest is never overwritten and
a failed provider, probe, FFmpeg or manifest step leaves no temporary or partial
file behind.
"""

from __future__ import annotations

import math
import os
import re
import shutil
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

from . import media
from .clients.amr import AMRClient, trace_task

SUFFIX = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}
CODEC = {"png": "png", "jpeg": "mjpeg"}
# FFmpeg may select image2 rather than jpeg_pipe for a named JPEG.
IMAGE_FORMATS = "image2,png_pipe,jpeg_pipe,webp_pipe"
VIDEO_FORMATS = "mov,matroska,webm"
_URI = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise media.MediaError(f"{label} must be a non-empty string")
    return value


def _absent(path, label):
    if path.is_symlink() or path.exists():
        raise media.MediaError(f"refusing to overwrite existing {label}: {path.name}")


def _temp(path, suffix):
    fd, tmp = media.sibling_temp(path, suffix)
    os.close(fd)
    return tmp


def _probe(path, formats):
    def runner(argv, **kwargs):
        safe = list(argv)
        safe[1:1] = ["-protocol_whitelist", "file", "-format_whitelist", formats]
        return media.run_argv(safe, **kwargs)
    return media.probe(path, runner=runner)


def _image_info(path):
    stream = media.video_stream(_probe(path, IMAGE_FORMATS))
    if stream is None or stream.get("codec_name") not in ("png", "mjpeg", "webp"):
        raise media.MediaError(f"{path.name} is not a supported still image", exit_code=1)
    width, height = media.display_dims(stream)
    if width <= 0 or height <= 0:
        raise media.MediaError(f"{path.name} has no usable dimensions", exit_code=1)
    return width, height, str(stream.get("codec_name") or "")


def _video_info(path):
    info = _probe(path, VIDEO_FORMATS)
    stream = media.video_stream(info)
    if stream is None:
        raise media.MediaError(f"{path.name} has no video stream", exit_code=1)
    width, height = media.display_dims(stream)
    duration = media.media_duration(info)
    if width <= 0 or height <= 0 or duration is None or not math.isfinite(duration) or duration <= 0:
        raise media.MediaError(f"{path.name} has no usable video dimensions/duration", exit_code=1)
    return width, height, duration


def _references(raw_refs, key):
    files, entries = [], []
    for raw in raw_refs:
        if key and key in str(raw):
            raise media.MediaError("reference paths must not contain AMR_API_KEY")
        if isinstance(raw, str) and _URI.match(raw):
            raise media.MediaError("reference must be a local path, not a URI")
        if not isinstance(raw, (str, Path)):
            raise media.MediaError("references must be local paths")
        path = Path(raw).expanduser()
        if not path.is_file() or path.stat().st_size <= 0:
            raise media.MediaError(f"reference image missing or empty: {path.name}")
        try:
            _image_info(path)
        except media.MediaError as exc:
            raise media.MediaError(f"reference is not a readable image: {path.name} ({exc})") from None
        files.append(path)
        entries.append({"name": path.name, "sha256": media.sha256_file(path)})
    return tuple(files), entries


def _format_name(value):
    name = value.strip().lower().lstrip(".")
    return "jpeg" if name in ("jpg", "jpeg") else name


def _normalize(raw, stage, fmt, dims):
    args = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y",
            "-protocol_whitelist", "file", "-format_whitelist", IMAGE_FORMATS, "-i", str(raw)]
    if dims is not None:
        args += ["-vf", media.geometry_filter(dims[0], dims[1], "cover")]
    args += ["-frames:v", "1", "-map_metadata", "-1", "-c:v", CODEC[fmt],
             "-update", "1", "-f", "image2", str(stage)]
    result = media.run_argv(args, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or "").strip() or f"exit {result.returncode}"
        raise media.MediaError(f"ffmpeg normalization failed: {detail}", exit_code=1)
    return f"ffmpeg scale+crop {dims[0]}x{dims[1]}" if dims else f"ffmpeg convert {fmt}"


def _commit(asset, out, sidecar, manifest):
    """Publish the asset and its manifest together, or neither."""
    try:
        os.link(asset, out)
    except FileExistsError:
        raise media.MediaError(f"refusing to overwrite existing output: {out.name}") from None
    try:
        _absent(sidecar, "generation manifest")
        media.write_json_atomic(sidecar, manifest)
    except BaseException:
        out.unlink(missing_ok=True)
        raise


def _generate(kind, platform, role, prompt, model, out, target, duration, raw_refs, seed, client, fmt):
    prompt = _text(prompt, "prompt")
    model = _text(model, "model")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise media.MediaError("seed must be an integer")
    # The prompt and basenames are intentionally public provenance fields.
    key = os.environ.get("AMR_API_KEY", "").strip()
    if key and any(key in value for value in (model, prompt, str(out), (platform or {}).get("id", ""))):
        raise media.MediaError("generation inputs must not contain AMR_API_KEY")
    sidecar = out.with_name(out.name + ".generation.json")
    _absent(out, "output")
    _absent(sidecar, "generation manifest")
    refs, entries = _references(raw_refs, key)
    target_width = target.get("width") if target else None
    target_height = target.get("height") if target else None
    started = _now()
    amr = client if client is not None else AMRClient()
    with ExitStack() as stack:
        raw = _temp(out, ".raw")
        stack.callback(raw.unlink, missing_ok=True)
        if kind == "image":
            task_id = amr.generate_image(
                model, prompt, raw, width=target_width, height=target_height, references=refs, seed=seed)
            stack.enter_context(trace_task(task_id))
            expected = CODEC[fmt]
            dims = (target_width, target_height) if target else None
            asset, postprocess = raw, []
            if dims is None:
                width, height, codec = _image_info(raw)
            if dims is not None or codec != expected:
                asset = _temp(out, out.suffix)
                stack.callback(asset.unlink, missing_ok=True)
                postprocess = [_normalize(raw, asset, fmt, dims)]
                width, height, codec = _image_info(asset)
            if codec != expected:
                raise media.MediaError(f"image codec {codec or 'unknown'} does not match {out.suffix}", 1)
            if dims is not None and (width, height) != dims:
                raise media.MediaError(f"image is {width}x{height}, expected {dims[0]}x{dims[1]}", 1)
            max_bytes = target.get("max_bytes") if target else None
            if max_bytes is not None and asset.stat().st_size > max_bytes:
                raise media.MediaError(f"image is {asset.stat().st_size} bytes, over {max_bytes}", 1)
            out_duration = None
        else:
            task_id = amr.generate_video(
                model, prompt, raw, duration_seconds=duration,
                aspect=target.get("aspect") if target else None, references=refs, seed=seed)
            stack.enter_context(trace_task(task_id))
            width, height, out_duration = _video_info(raw)
            asset, postprocess = raw, []
        manifest = {
            "schema_version": 1, "kind": kind, "role": role,
            "platform": platform.get("id") if platform else None,
            "provider": "amr", "model": model,
            "request": {"prompt": prompt, "negative_prompt": None,
                        "width": target_width, "height": target_height, "duration_seconds": duration,
                        "seed": seed, "references": entries},
            "provider_task_id": None if task_id is None else str(task_id),
            "output": {"name": out.name, "sha256": media.sha256_file(asset),
                       "bytes": asset.stat().st_size, "width": width, "height": height,
                       "duration_seconds": out_duration, "postprocess": postprocess},
            "synthetic": True, "started_at": started, "finished_at": _now(),
            "evidence": "empirically_tested",
        }
        _commit(asset, out, sidecar, manifest)
        return manifest


def generate_image(platform: dict | None, role: str, prompt: str, model: str, out: Path,
                   *, references=(), seed=None, client=None) -> dict:
    """Write a cover and its manifest, fitting the requested platform when present."""
    if role != "cover":
        raise media.MediaError("image role must be 'cover'")
    out = Path(out)
    target = (platform or {}).get("generation", {}).get("targets", {}).get(role)
    if platform is not None and target is None:
        raise media.MediaError(f"platform has no generation target for role {role!r}")
    fmt = SUFFIX.get(out.suffix.lower())
    if fmt is None:
        raise media.MediaError(f"image output must end in .png, .jpg or .jpeg: {out.name}")
    formats = target.get("formats") if target else None
    if formats and fmt not in {_format_name(value) for value in formats}:
        raise media.MediaError(f"{out.suffix} is not accepted by the {role} target")
    return _generate("image", platform, role, prompt, model, out, target, None,
                     references, seed, client, fmt)


def generate_video(platform: dict | None, prompt: str, model: str, out: Path,
                   *, duration_seconds: float, references=(), seed=None, client=None) -> dict:
    """Write the raw provider clip and manifest; delivery transforms belong to render."""
    if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, (int, float)):
        raise media.MediaError("duration_seconds must be a finite positive number")
    duration = float(duration_seconds)
    if not math.isfinite(duration) or duration <= 0:
        raise media.MediaError("duration_seconds must be a finite positive number")
    target = (platform or {}).get("generation", {}).get("targets", {}).get("clip")
    return _generate("video", platform, "clip", prompt, model, Path(out), target,
                     duration, references, seed, client, None)


def import_clip(platform: dict | None, source: Path, out: Path, *, prompt: str | None = None,
                model: str = "muse-video-2.0") -> dict:
    """Bring in a clip the operator made in the Muse app with the same manifest.

    The file is copied unchanged. What only the app knows (the job, its times) stays null, and the
    model and prompt are the operator's word.
    """
    source, out = Path(source), Path(out)
    if prompt is not None:
        prompt = _text(prompt, "prompt")
    model = _text(model, "model")
    key = os.environ.get("AMR_API_KEY", "").strip()
    if key and any(key in value for value in (model, prompt or "", str(out), str(source))):
        raise media.MediaError("generation inputs must not contain AMR_API_KEY")
    if not source.is_file():
        raise media.MediaError(f"clip not found: {source.name}")
    sidecar = out.with_name(out.name + ".generation.json")
    if out.suffix.lower() != source.suffix.lower():
        raise media.MediaError(f"the clip is copied unchanged, so --out must end in {source.suffix}")
    _absent(out, "output")
    _absent(sidecar, "generation manifest")
    target = (platform or {}).get("generation", {}).get("targets", {}).get("clip") or {}
    with ExitStack() as stack:
        copy = _temp(out, out.suffix)
        stack.callback(copy.unlink, missing_ok=True)
        shutil.copyfile(source, copy)
        width, height, duration = _video_info(copy)
        manifest = {
            "schema_version": 1, "kind": "video", "role": "clip",
            "platform": platform.get("id") if platform else None,
            "provider": "muse-app", "model": model,
            "request": {"prompt": prompt, "negative_prompt": None,
                        "width": target.get("width"), "height": target.get("height"),
                        "duration_seconds": None, "seed": None, "references": []},
            "provider_task_id": None,
            "output": {"name": out.name, "sha256": media.sha256_file(copy),
                       "bytes": copy.stat().st_size, "width": width, "height": height,
                       "duration_seconds": duration, "postprocess": []},
            "synthetic": True, "started_at": None, "finished_at": None, "imported_at": _now(),
            "evidence": "operator_required",
        }
        _commit(copy, out, sidecar, manifest)
    return manifest
