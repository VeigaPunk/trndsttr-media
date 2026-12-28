"""FFmpeg/ffprobe-backed media operations: probe, plan, render, verify, loudness, metadata.

Every external program runs through :func:`run_argv` with an argv list and
``shell=False``; nothing is ever interpolated into a shell string.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from statistics import median
from typing import Any, Callable, Sequence

FITS = ("contain", "cover", "stretch")
# The opening check: the first seconds are quiet when they move under this share of what follows.
OPENING_SECONDS = 3
OPENING_FPS = 10
OPENING_SAMPLE_SECONDS = 45.0
OPENING_QUIET_RATIO = 0.5
DURATION_TOLERANCE = 0.1
CRF = "20"
PRESET = "medium"
AUDIO_BITRATE = "192k"
AUDIO_RATE = "48000"
DEFAULT_SAMPLE_RATE = 44100
LOUDNESS_LRA = 11.0
_DEFAULT_LOUDNESS = {"lufs": -14.0, "true_peak": -1.0, "lra": LOUDNESS_LRA}
_AUDIO_CODECS = {"wav": "pcm_s24le", "flac": "flac"}
_SAMPLE_FMT_DEPTH = {
    "u8": 8, "u8p": 8,
    "s16": 16, "s16p": 16,
    "s32": 32, "s32p": 32,
    "flt": 32, "fltp": 32,
    "dbl": 64, "dblp": 64,
    "s64": 64, "s64p": 64,
}
_PCM_CODEC_DEPTH = re.compile(r"^pcm_[a-z]*?(\d+)")

_STREAM_FIELDS = (
    "index",
    "codec_name",
    "codec_type",
    "profile",
    "width",
    "height",
    "pix_fmt",
    "sample_aspect_ratio",
    "color_range",
    "color_space",
    "color_transfer",
    "color_primaries",
    "r_frame_rate",
    "avg_frame_rate",
    "sample_rate",
    "sample_fmt",
    "bits_per_sample",
    "bits_per_raw_sample",
    "channels",
    "channel_layout",
    "duration",
    "bit_rate",
)
_FORMAT_FIELDS = ("format_name", "duration", "size", "bit_rate")
_INT_FIELDS = {"sample_rate", "bit_rate", "size", "bits_per_sample", "bits_per_raw_sample"}
_FLOAT_FIELDS = {"duration"}
_CONTAINER_ALIASES = {
    "matroska": "mkv", "quicktime": "mov", "m4v": "mp4", "mpegts": "ts",
    "mpg": "mpeg", "mpegps": "mpeg", "asf": "wmv",
}
_CODEC_ALIASES = {"avc": "h264", "h265": "hevc", "x264": "h264", "x265": "hevc"}
_EXT_CONTAINERS = {".mp4": "mp4", ".m4v": "mp4", ".mov": "mov", ".mkv": "mkv", ".webm": "webm",
                   ".wav": "wav", ".flac": "flac"}
_FICLONE = 0x40049409  # linux/fs.h: share extents instead of copying bytes
_MUXERS = {"mp4": "mp4", "mov": "mov", "wav": "wav", "flac": "flac"}


class MediaError(Exception):
    """User-facing failure; ``exit_code`` 2 for invalid requests, 1 for runtime failures."""

    def __init__(self, message: str, exit_code: int = 2):
        super().__init__(message)
        self.exit_code = exit_code


Runner = Callable[..., subprocess.CompletedProcess]


def run_argv(argv: Sequence[str], **kwargs: Any) -> subprocess.CompletedProcess:
    """Run an external program from an argv list, never through a shell."""
    if isinstance(argv, (str, bytes)) or not all(isinstance(a, str) for a in argv):
        raise TypeError("argv must be a sequence of str")
    kwargs.pop("shell", None)
    try:
        return subprocess.run(list(argv), shell=False, check=False, **kwargs)
    except FileNotFoundError:
        raise MediaError(f"executable not found: {argv[0]}", exit_code=1) from None


# --------------------------------------------------------------------------- helpers


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(chunk):
            digest.update(block)
    return digest.hexdigest()


def sibling_temp(path: Path, suffix: str) -> tuple[int, Path]:
    """Create a temp file beside ``path`` (same filesystem, for atomic rename) with umask permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=suffix)
    umask = os.umask(0)
    os.umask(umask)
    os.fchmod(fd, 0o666 & ~umask)
    return fd, Path(name)


def write_json_atomic(path: Path, data: Any) -> None:
    fd, tmp = sibling_temp(path, ".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def normalize_container(name: str) -> str:
    name = name.lower()
    return _CONTAINER_ALIASES.get(name, name)


def known_set(values: list[str], normalize: Callable[[str], Any]) -> set[str] | None:
    """Normalized accepted names, or None when the profile leaves the list empty (undocumented)."""
    return {normalize(v) for v in values} if values else None


def normalize_codec(name: str | None) -> str | None:
    if name is None:
        return None
    name = name.lower()
    return _CODEC_ALIASES.get(name, name)


def _number(value: Any, integer: bool) -> Any:
    try:
        return int(value) if integer else float(value)
    except (TypeError, ValueError):
        return value


def _rotation(stream: dict[str, Any]) -> int:
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            try:
                return int(round(float(side["rotation"]))) % 360
            except (TypeError, ValueError):
                return 0
    return 0


def _container_from_probe(fmt: dict[str, Any], path: Path) -> str | None:
    names = [n.strip() for n in (fmt.get("format_name") or "").split(",") if n.strip()]
    if "mp4" in names or "mov" in names:
        brand = ((fmt.get("tags") or {}).get("major_brand") or "").strip().lower()
        if brand == "qt":
            return "mov"
        if brand.startswith("3g"):
            return "3gp"
        if brand:
            return "mp4"
        return _EXT_CONTAINERS.get(path.suffix.lower(), "mp4")
    if "matroska" in names or "webm" in names:
        return "webm" if path.suffix.lower() == ".webm" else "mkv"
    return normalize_container(names[0]) if names else None


# --------------------------------------------------------------------------- probe


def sanitize_probe(raw: dict[str, Any], path: Path) -> dict[str, Any]:
    streams = []
    for stream in raw.get("streams") or []:
        clean = {}
        for key in _STREAM_FIELDS:
            if key in stream:
                value = stream[key]
                if key in _INT_FIELDS:
                    value = _number(value, integer=True)
                elif key in _FLOAT_FIELDS:
                    value = _number(value, integer=False)
                clean[key] = value
        if stream.get("disposition", {}).get("attached_pic"):
            clean["attached_pic"] = True
        rotation = _rotation(stream)
        if rotation:
            clean["rotation"] = rotation
        streams.append(clean)
    raw_format = raw.get("format") or {}
    fmt = {}
    for key in _FORMAT_FIELDS:
        if key in raw_format:
            value = raw_format[key]
            if key in _INT_FIELDS:
                value = _number(value, integer=True)
            elif key in _FLOAT_FIELDS:
                value = _number(value, integer=False)
            fmt[key] = value
    fmt["container"] = _container_from_probe(raw_format, path)
    return {"streams": streams, "format": fmt}


def probe(path: Path | str, ffprobe: str = "ffprobe", runner: Runner = run_argv) -> dict[str, Any]:
    path = Path(path)
    if not path.is_file():
        raise MediaError(f"input not found: {path}")
    argv = [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    result = runner(argv, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or "").strip() or f"exit {result.returncode}"
        raise MediaError(f"ffprobe failed on {path.name}: {detail}", exit_code=1)
    try:
        raw = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaError(f"ffprobe returned invalid JSON: {exc}", exit_code=1) from None
    return sanitize_probe(raw, path)


def video_stream(info: dict[str, Any]) -> dict[str, Any] | None:
    for stream in info["streams"]:
        if stream.get("codec_type") == "video" and not stream.get("attached_pic"):
            return stream
    return None


def audio_stream(info: dict[str, Any]) -> dict[str, Any] | None:
    for stream in info["streams"]:
        if stream.get("codec_type") == "audio":
            return stream
    return None


def audio_bit_depth(stream: dict[str, Any] | None) -> int | None:
    """Bits per sample of an audio stream, from ffprobe fields or the codec/sample_fmt name."""
    if not stream:
        return None
    for key in ("bits_per_raw_sample", "bits_per_sample"):
        value = stream.get(key)
        if isinstance(value, bool) or value is None:
            continue
        try:
            depth = int(value)
        except (TypeError, ValueError):
            continue
        if depth > 0:
            return depth
    match = _PCM_CODEC_DEPTH.match((stream.get("codec_name") or "").lower())
    if match:
        return int(match.group(1))
    return _SAMPLE_FMT_DEPTH.get(stream.get("sample_fmt") or "")


def media_duration(info: dict[str, Any]) -> float | None:
    value = info["format"].get("duration")
    if isinstance(value, (int, float)) and math.isfinite(value):
        return float(value)
    stream = video_stream(info)
    if stream and isinstance(stream.get("duration"), (int, float)):
        return float(stream["duration"])
    return None


def display_dims(stream: dict[str, Any]) -> tuple[int, int]:
    width, height = int(stream["width"]), int(stream["height"])
    if stream.get("rotation") in (90, 270):
        return height, width
    return width, height


def _square_pixels(stream: dict[str, Any]) -> bool:
    sar = stream.get("sample_aspect_ratio")
    if not sar or sar in ("0:1", "N/A"):
        return True
    try:
        num, den = (int(x) for x in sar.split(":"))
    except ValueError:
        return True
    return num == den


# --------------------------------------------------------------------------- plan


def reward_warning(platform: dict[str, Any], duration: float | None) -> str | None:
    """Why a video of this length earns nothing on a platform that pays only for longer ones."""
    over = (platform.get("rewards") or {}).get("over_seconds")
    if over is None or duration is None or duration > over:
        return None
    return f"{duration:g}s earns no {platform['id']} creator rewards; they need a video over {over:g}s"


def opening_motion(path: Path, clip: dict[str, float] | None = None, ffmpeg: str = "ffmpeg",
                   runner: Runner = run_argv) -> tuple[float, float] | None:
    """Typical change between frames in the opening seconds and in the footage after them.

    Medians, so a hard cut counts as one frame and not as motion. None when the video is too short
    to compare or cannot be read; a render reports unreadable files itself.
    """
    window = clip or {"start": 0.0, "duration": OPENING_SAMPLE_SECONDS}
    result = runner(
        [ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-ss", f"{window['start']:g}",
         "-t", f"{min(window['duration'], OPENING_SAMPLE_SECONDS):g}", "-i", str(path), "-map", "0:v:0", "-an", "-vf",
         f"fps={OPENING_FPS},scale=160:160,format=gray,tblend=all_mode=difference,signalstats,"
         "metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    changes = [float(value) for value in re.findall(r"YAVG=([\d.]+)", result.stdout or "")]
    first = OPENING_SECONDS * OPENING_FPS
    if result.returncode != 0 or len(changes) < 2 * first - 1:
        return None
    return median(changes[:first]), median(changes[first:])


def opening_warning(motion: tuple[float, float] | None) -> str | None:
    """Why viewers may leave at once: the video opens on something that moves far less than the rest."""
    if motion is None or motion[0] >= motion[1] * OPENING_QUIET_RATIO:
        return None
    return (f"the first {OPENING_SECONDS}s move far less than the rest, like a title or menu screen; "
            "open on the action, or skip the still part with clip")


def parse_clip(text: str) -> dict[str, float]:
    match = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*:\s*([-+]?\d+(?:\.\d+)?)\s*", text or "")
    if not match:
        raise MediaError(f"invalid --clip {text!r}: expected START:DURATION in seconds, e.g. 1.5:10")
    start, duration = float(match.group(1)), float(match.group(2))
    if start < 0:
        raise MediaError(f"invalid --clip {text!r}: START must be nonnegative")
    if duration <= 0:
        raise MediaError(f"invalid --clip {text!r}: DURATION must be positive")
    return {"start": start, "duration": duration}


def music_block(platform: dict[str, Any]) -> dict[str, Any] | None:
    """The optional `music` profile block, or None for a video-only profile."""
    music = platform.get("music")
    return music if isinstance(music, dict) else None


def _audio_targets(music: dict[str, Any], platform_id: str,
                   cover_dims: tuple[int, int] | None) -> tuple[int, int]:
    cover = music.get("cover") or {}
    source: Any = cover_dims if cover_dims is not None else (cover.get("width"), cover.get("height"))
    try:
        width, height = int(source[0]), int(source[1])
    except (TypeError, ValueError, IndexError, KeyError):
        raise MediaError(f"{platform_id} music.cover width/height are required") from None
    if width <= 0 or height <= 0:
        raise MediaError(f"{platform_id} music.cover width/height must be positive, got {width}x{height}")
    return width, height


def _loudness_targets(music: dict[str, Any], platform_id: str) -> dict[str, float]:
    targets = {}
    for key, default in (("loudness_lufs", _DEFAULT_LOUDNESS["lufs"]),
                         ("true_peak_dbtp", _DEFAULT_LOUDNESS["true_peak"])):
        value = music.get(key)
        try:
            targets["lufs" if key == "loudness_lufs" else "true_peak"] = float(
                default if value is None else value
            )
        except (TypeError, ValueError):
            raise MediaError(f"{platform_id} music.{key} must be a number, got {value!r}") from None
    targets["lra"] = LOUDNESS_LRA
    return targets


def _channels_target(music: dict[str, Any], platform_id: str) -> int | None:
    value = music.get("channels")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise MediaError(f"{platform_id} music.channels must be a positive integer, got {value!r}")
    return value


def _plan_audio(
    info: dict[str, Any],
    platform: dict[str, Any],
    music: dict[str, Any],
    *,
    fit: str,
    clip: dict[str, float] | None,
    poster_at: float | None,
    input_name: str | None,
    cover_dims: tuple[int, int] | None,
) -> dict[str, Any]:
    pid = platform["id"]
    if clip is not None:
        raise MediaError("--clip is not supported for audio deliverables")
    if poster_at is not None:
        raise MediaError("--poster-at is not supported for audio deliverables")
    audio = audio_stream(info)
    if audio is None:
        raise MediaError("input has no audio stream")
    width, height = _audio_targets(music, pid, cover_dims)
    duration = media_duration(info)
    warnings: list[str] = []
    skipped: list[str] = []
    reasons: list[str] = []
    codec = normalize_codec(audio.get("codec_name"))
    container = info["format"].get("container")
    sample_rate = audio.get("sample_rate")
    bit_depth = audio_bit_depth(audio)
    channels = audio.get("channels")
    target_channels = _channels_target(music, pid)

    codecs = known_set(music.get("audio_codecs") or [], normalize_codec)
    if codecs is None:
        skipped.append(f"{pid} music.audio_codecs undocumented; audio codec acceptance not checked")
    elif codec not in codecs:
        reasons.append(f"audio codec {codec} not in {pid} music.audio_codecs")
    containers = known_set(music.get("accepted_containers") or [], normalize_container)
    if containers is None:
        skipped.append(f"{pid} music.accepted_containers undocumented; container acceptance not checked")
    elif container not in containers:
        reasons.append(f"container {container} not in {pid} music.accepted_containers")
    target_rate = music.get("sample_rate")
    if target_rate is None:
        skipped.append(f"{pid} music.sample_rate undocumented; sample rate not checked")
    elif sample_rate != target_rate:
        reasons.append(f"sample rate {sample_rate} != {pid} music.sample_rate {target_rate}")
    target_depth = music.get("bit_depth")
    if target_depth is None:
        skipped.append(f"{pid} music.bit_depth undocumented; bit depth not checked")
    elif bit_depth != target_depth:
        reasons.append(f"bit depth {bit_depth} != {pid} music.bit_depth {target_depth}")
    if target_channels is None:
        skipped.append(f"{pid} music.channels undocumented; channel count not checked")
    elif channels != target_channels:
        reasons.append(f"channels {channels} != {pid} music.channels {target_channels}")
    passthrough = not reasons
    if passthrough:
        if target_channels is None:
            reasons.append("audio codec, container, sample rate and bit depth already accepted")
        else:
            reasons.append("audio codec, container, sample rate, bit depth and channels already accepted")

    documented_cover = music.get("cover") or {}
    if cover_dims is not None and (documented_cover.get("width"), documented_cover.get("height")) != cover_dims:
        warnings.append(
            f"cover {width}x{height} differs from {pid} music.cover "
            f"{documented_cover.get('width')}x{documented_cover.get('height')}"
        )
    max_duration = platform.get("max_duration_seconds")
    if max_duration is None:
        skipped.append(f"{pid} max_duration_seconds unknown (null); duration not checked")
    elif duration is not None and duration > max_duration:
        raise MediaError(f"effective duration {duration:g}s exceeds {pid} max_duration_seconds {max_duration:g}")
    if platform.get("max_bytes") is None:
        skipped.append(f"{pid} max_bytes unknown (null); size not checked")

    return {
        "kind": "media-plan",
        "schema_version": 1,
        "platform": pid,
        "input": {"name": input_name, "duration": duration, "width": None, "height": None,
                  "video_codec": None, "audio_codec": codec, "container": container,
                  "channels": channels},
        "action": "audio_passthrough" if passthrough else "audio_transcode",
        "reasons": reasons,
        "warnings": warnings,
        "skipped": skipped,
        "decisions": {
            "kind": "audio",
            "wrap": False,
            "cover": {"width": width, "height": height},
            "frame": None,
            "fit": fit,
            "clip": None,
            "poster_at": None,
            "target": {"width": width, "height": height},
            "scale": False,
            "sample_rate": target_rate if target_rate is not None else DEFAULT_SAMPLE_RATE,
            "bit_depth": target_depth,
            "channels": target_channels,
            "loudness": _loudness_targets(music, pid),
        },
        "expected": {"width": None, "height": None, "video_codec": None, "audio_codec": None,
                     "duration": duration,
                     "channels": target_channels if target_channels is not None else channels},
    }


def _plan_wrap(
    info: dict[str, Any],
    platform: dict[str, Any],
    music: dict[str, Any],
    *,
    fit: str,
    clip: dict[str, float] | None,
    poster_at: float | None,
    input_name: str | None,
    cover_dims: tuple[int, int] | None,
) -> dict[str, Any]:
    pid = platform["id"]
    if clip is not None:
        raise MediaError("--clip is not supported for audio deliverables")
    if poster_at is not None:
        raise MediaError("--poster-at is not supported for audio deliverables")
    audio = audio_stream(info)
    if audio is None:
        raise MediaError("input has no audio stream")
    wrap = music.get("wrap") or {}
    frame = wrap.get("frame") or platform.get("default_frame")
    if frame not in platform["profiles"]:
        raise MediaError(
            f"{pid} music.wrap.frame {frame!r} has no profile; available: {', '.join(platform['profiles'])}"
        )
    target = platform["profiles"][frame]
    target_w, target_h = target["width"], target["height"]
    cover_w, cover_h = _audio_targets(music, pid, cover_dims)
    duration = media_duration(info)
    skipped: list[str] = []
    max_duration = platform.get("max_duration_seconds")
    if max_duration is None:
        skipped.append(f"{pid} max_duration_seconds unknown (null); duration not checked")
    elif duration is not None and duration > max_duration:
        raise MediaError(f"effective duration {duration:g}s exceeds {pid} max_duration_seconds {max_duration:g}")
    if platform.get("max_bytes") is None:
        skipped.append(f"{pid} max_bytes unknown (null); size not checked")

    scale = (cover_w, cover_h) != (target_w, target_h)
    reasons = ["audio-only input wrapped on a still cover image"]
    if scale:
        reasons.append(f"cover {cover_w}x{cover_h} -> {frame} {target_w}x{target_h} ({fit})")
    return {
        "kind": "media-plan",
        "schema_version": 1,
        "platform": pid,
        "input": {"name": input_name, "duration": duration, "width": None, "height": None,
                  "video_codec": None, "audio_codec": normalize_codec(audio.get("codec_name")),
                  "container": info["format"].get("container")},
        "action": "transcode",
        "reasons": reasons,
        "warnings": [],
        "skipped": skipped,
        "decisions": {
            "kind": "wrap",
            "wrap": True,
            "cover": {"width": target_w, "height": target_h},
            "frame": frame,
            "fit": fit,
            "clip": None,
            "poster_at": None,
            "target": {"width": target_w, "height": target_h},
            "scale": scale,
            "sample_rate": int(AUDIO_RATE),
            "bit_depth": music.get("bit_depth"),
            "loudness": _loudness_targets(music, pid),
        },
        "expected": {"width": target_w, "height": target_h, "video_codec": "h264",
                     "audio_codec": "aac", "duration": duration},
    }


def plan_media(
    info: dict[str, Any],
    platform: dict[str, Any],
    *,
    frame: str | None = None,
    fit: str = "contain",
    clip: dict[str, float] | None = None,
    poster_at: float | None = None,
    input_name: str | None = None,
    cover_dims: tuple[int, int] | None = None,
) -> dict[str, Any]:
    if fit not in FITS:
        raise MediaError(f"invalid fit {fit!r}; expected one of {', '.join(FITS)}")
    video = video_stream(info)
    music = music_block(platform)
    if music is not None:
        role = music.get("role")
        if video is None:
            if role == "unsupported":
                raise MediaError(f"{platform['id']} does not accept music deliverables")
            if role not in ("distributor", "wrap_video"):
                raise MediaError(
                    f"{platform['id']} has unknown music.role {role!r}; "
                    "expected distributor, wrap_video or unsupported"
                )
            common = {"fit": fit, "clip": clip, "poster_at": poster_at,
                      "input_name": input_name, "cover_dims": cover_dims}
            if role == "distributor":
                return _plan_audio(info, platform, music, **common)
            return _plan_wrap(info, platform, music, **common)
        if role == "distributor":
            raise MediaError(f"{platform['id']} accepts audio deliverables, not video")
    if video is None:
        raise MediaError("input has no video stream")
    audio = audio_stream(info)
    frame = frame or platform["default_frame"]
    if frame not in platform["profiles"]:
        raise MediaError(
            f"platform {platform['id']} has no {frame!r} profile; available: {', '.join(platform['profiles'])}"
        )
    target = platform["profiles"][frame]
    target_w, target_h = target["width"], target["height"]
    in_w, in_h = display_dims(video)
    input_duration = media_duration(info)

    effective = input_duration
    if clip is not None:
        if input_duration is not None and clip["start"] >= input_duration:
            raise MediaError(
                f"clip start {clip['start']:g}s is beyond input duration {input_duration:g}s"
            )
        effective = clip["duration"]
        if input_duration is not None:
            effective = min(effective, input_duration - clip["start"])
    max_duration = platform.get("max_duration_seconds")
    if max_duration is not None and effective is not None and effective > max_duration:
        raise MediaError(
            f"effective duration {effective:g}s exceeds {platform['id']} max_duration_seconds {max_duration:g}"
        )
    if poster_at is not None:
        if poster_at < 0:
            raise MediaError("--poster-at must be nonnegative")
        if effective is not None and poster_at >= effective:
            raise MediaError(f"--poster-at {poster_at:g}s is beyond output duration {effective:g}s")

    reasons: list[str] = []
    transcode = False
    geometry_change = (in_w, in_h) != (target_w, target_h) or not _square_pixels(video)
    if geometry_change:
        transcode = True
        reasons.append(f"geometry {in_w}x{in_h} -> {frame} {target_w}x{target_h} ({fit})")
    if clip is not None:
        transcode = True
        reasons.append(f"clip start={clip['start']:g}s duration={clip['duration']:g}s requires re-encode")
    skipped: list[str] = []
    v_codec = normalize_codec(video.get("codec_name"))
    video_codecs = known_set(platform["video_codecs"], normalize_codec)
    if video_codecs is None:
        skipped.append(f"{platform['id']} video_codecs undocumented; video codec acceptance not checked")
    elif v_codec not in video_codecs:
        transcode = True
        reasons.append(f"video codec {v_codec} not in {platform['id']} video_codecs")
    if not transcode and v_codec == "h264" and video.get("pix_fmt") != "yuv420p":
        transcode = True
        reasons.append(f"h264 pix_fmt {video.get('pix_fmt')} is not yuv420p")
    a_codec = normalize_codec(audio.get("codec_name")) if audio else None
    audio_codecs = known_set(platform["audio_codecs"], normalize_codec)
    if audio and audio_codecs is None:
        skipped.append(f"{platform['id']} audio_codecs undocumented; audio codec acceptance not checked")
    elif audio and a_codec not in audio_codecs:
        transcode = True
        reasons.append(f"audio codec {a_codec} not in {platform['id']} audio_codecs")

    accepted = known_set(platform["accepted_containers"], normalize_container)
    container = info["format"].get("container")
    if accepted is None:
        skipped.append(f"{platform['id']} accepted_containers undocumented; container acceptance not checked")
    if transcode:
        action = "transcode"
    else:
        extra = [s for s in info["streams"] if s is not video and s is not audio]
        container_ok = accepted is None or container in accepted
        if container_ok and not extra:
            action = "passthrough"
            reasons.append("codecs, pixel format, container and geometry already accepted; no clip")
        else:
            action = "remux"
            if not container_ok:
                reasons.append(f"container {container} not in {platform['id']} accepted_containers")
            if extra:
                reasons.append(f"dropping {len(extra)} extra stream(s); stream copy of first video/audio")

    warnings = []
    max_bytes = platform.get("max_bytes")
    size = info["format"].get("size")
    if max_bytes is None:
        skipped.append(f"{platform['id']} max_bytes unknown (null); size not checked")
    elif action != "transcode" and isinstance(size, int) and size > max_bytes:
        warnings.append(f"input size {size} bytes exceeds {platform['id']} max_bytes {max_bytes}")
    if max_duration is None:
        skipped.append(f"{platform['id']} max_duration_seconds unknown (null); duration not checked")
    if warning := reward_warning(platform, effective):
        warnings.append(warning)

    return {
        "kind": "media-plan",
        "schema_version": 1,
        "platform": platform["id"],
        "input": {"name": input_name, "duration": input_duration, "width": in_w, "height": in_h,
                  "video_codec": v_codec, "audio_codec": a_codec, "container": container},
        "action": action,
        "reasons": reasons,
        "warnings": warnings,
        "skipped": skipped,
        "decisions": {
            "kind": "video",
            "wrap": False,
            "cover": None,
            "frame": frame,
            "fit": fit,
            "clip": dict(clip) if clip is not None else None,
            "poster_at": poster_at,
            "target": {"width": target_w, "height": target_h},
            "scale": geometry_change,
        },
        "expected": {
            "width": target_w if geometry_change else in_w,
            "height": target_h if geometry_change else in_h,
            "video_codec": "h264" if transcode else v_codec,
            "audio_codec": ("aac" if transcode else a_codec) if audio else None,
            "duration": effective,
        },
    }


# --------------------------------------------------------------------------- render


def geometry_filter(width: int, height: int, fit: str) -> str:
    if fit == "contain":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        )
    if fit == "cover":
        return f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1"
    if fit == "stretch":
        return f"scale={width}:{height},setsar=1"
    raise MediaError(f"invalid fit {fit!r}")


def _loudnorm_filter(decisions: dict[str, Any]) -> str:
    loudness = dict(_DEFAULT_LOUDNESS)
    loudness.update(decisions.get("loudness") or {})

    def number(key: str) -> str:
        return f"{float(loudness[key]):g}"

    return f"loudnorm=I={number('lufs')}:TP={number('true_peak')}:LRA={number('lra')}"


def build_render_args(plan: dict[str, Any], input_path: str, output_path: str, muxer: str,
                      *, cover_path: str | None = None, normalize: bool = False) -> list[str]:
    """FFmpeg arguments (without the program name) for a planned render."""
    args = ["-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y"]
    decisions = plan["decisions"]
    clip = decisions["clip"]
    kind = decisions.get("kind", "video")
    if kind == "audio":
        codec = _AUDIO_CODECS.get(muxer)
        if codec is None:
            raise MediaError(f"audio deliverable container {muxer!r} is not supported; use wav or flac")
        args += ["-i", input_path, "-map", "0:a:0", "-vn"]
        if normalize:
            args += ["-af", _loudnorm_filter(decisions)]
        args += ["-c:a", codec,
                 "-ar", str(decisions.get("sample_rate") or DEFAULT_SAMPLE_RATE)]
        channels = decisions.get("channels")
        if channels is not None:
            args += ["-ac", str(channels)]
        bit_depth = decisions.get("bit_depth")
        if muxer == "flac" and isinstance(bit_depth, int) and bit_depth > 16:
            # The FLAC encoder follows the input sample format; s32 stores 24-bit FLAC.
            args += ["-sample_fmt", "s32"]
        args += ["-f", muxer, output_path]
        return args
    if kind == "wrap":
        if not cover_path:
            raise MediaError("wrap render requires a cover image")
        args += ["-loop", "1", "-framerate", "30", "-i", cover_path, "-i", input_path,
                 "-map", "0:v:0", "-map", "1:a:0"]
        # Convert full-range (yuvj*) sources to limited range; relabelling pix_fmt alone keeps
        # the full-range tag, which probes as yuvj420p and fails the yuv420p check.
        video_filter = "scale=out_range=tv"
        if decisions["scale"]:
            target = decisions["target"]
            video_filter += "," + geometry_filter(target["width"], target["height"], decisions["fit"])
        args += ["-vf", video_filter]
        args += [
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-crf", CRF, "-preset", PRESET,
        ]
        if normalize:
            args += ["-af", _loudnorm_filter(decisions)]
        # Cap the looped still at the audio duration on every path: -shortest alone lets the
        # looped cover overrun the audio on ffmpeg 9 (and loudnorm buffering makes it worse).
        duration = plan.get("expected", {}).get("duration")
        if duration is not None:
            args += ["-t", f"{duration:g}"]
        args += ["-c:a", "aac", "-b:a", AUDIO_BITRATE, "-ar", AUDIO_RATE, "-shortest",
                 "-map_metadata", "1"]
        args += ["-movflags", "+faststart", "-f", muxer, output_path]
        return args
    if normalize:
        raise MediaError("--normalize is only supported for music deliverables")
    if plan["action"] in ("passthrough", "remux"):
        args += ["-i", input_path, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy"]
    else:
        if clip is not None:
            args += ["-ss", f"{clip['start']:g}"]
        args += ["-i", input_path]
        if clip is not None:
            args += ["-t", f"{clip['duration']:g}"]
        args += ["-map", "0:v:0", "-map", "0:a:0?"]
        # Convert full-range (yuvj*) sources to limited range; relabelling pix_fmt alone keeps
        # the full-range tag, which probes as yuvj420p and fails the yuv420p check.
        video_filter = "scale=out_range=tv"
        if decisions["scale"]:
            target = decisions["target"]
            video_filter += "," + geometry_filter(target["width"], target["height"], decisions["fit"])
        args += ["-vf", video_filter]
        args += [
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-crf", CRF, "-preset", PRESET,
            "-c:a", "aac", "-b:a", AUDIO_BITRATE, "-ar", AUDIO_RATE,
            "-map_metadata", "0",
        ]
    args += ["-movflags", "+faststart", "-f", muxer, output_path]
    return args


def ffmpeg_version(ffmpeg: str = "ffmpeg", runner: Runner = run_argv) -> str | None:
    result = runner([ffmpeg, "-hide_banner", "-version"], capture_output=True, text=True)
    if result.returncode != 0 or not result.stdout:
        return None
    return result.stdout.splitlines()[0].strip()


def verify_probe(info: dict[str, Any], platform: dict[str, Any], size: int | None = None,
                 *, audio_only: bool = False) -> list[dict[str, Any]]:
    """Checks of a probed deliverable against decisive documented platform constraints.

    Unknown constraints (empty lists, null limits) produce ``skipped`` checks that never fail.
    ``audio_only`` verifies a music deliverable: it requires an audio stream instead of a video
    stream and never checks video codecs or pixel format.
    """
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    def skip(name: str, detail: str) -> None:
        checks.append({"name": name, "ok": True, "skipped": True, "detail": detail})

    pid = platform["id"]
    video = video_stream(info)
    audio = audio_stream(info)
    if audio_only:
        check("audio_stream", audio is not None, "audio stream present" if audio else "no audio stream")
    else:
        check("video_stream", video is not None, "video stream present" if video else "no video stream")
    music = music_block(platform) if audio_only else None
    label = "music." if music is not None else ""
    accepted_values = music.get("accepted_containers") if music is not None else platform["accepted_containers"]
    audio_codec_values = music.get("audio_codecs") if music is not None else platform["audio_codecs"]
    container = info["format"].get("container")
    accepted = known_set(accepted_values or [], normalize_container)
    if accepted is None:
        skip("container", f"{container}; {pid} {label}accepted_containers undocumented")
    else:
        check("container", container in accepted,
              f"{container} in {pid} {label}accepted_containers {sorted(accepted)}")
    if not audio_only and video is not None:
        codec = normalize_codec(video.get("codec_name"))
        codecs = known_set(platform["video_codecs"], normalize_codec)
        if codecs is None:
            skip("video_codec", f"{codec}; {pid} video_codecs undocumented")
        else:
            check("video_codec", codec in codecs, f"{codec} in {sorted(codecs)}")
        if codec == "h264":
            pix_fmt = video.get("pix_fmt")
            check("pix_fmt", pix_fmt == "yuv420p", f"h264 pix_fmt {pix_fmt} (require yuv420p)")
    if audio is not None:
        codec = normalize_codec(audio.get("codec_name"))
        codecs = known_set(audio_codec_values or [], normalize_codec)
        if codecs is None:
            skip("audio_codec", f"{codec}; {pid} {label}audio_codecs undocumented")
        else:
            check("audio_codec", codec in codecs, f"{codec} in {pid} {label}audio_codecs {sorted(codecs)}")
        if music is not None:
            target_channels = _channels_target(music, pid)
            if target_channels is None:
                skip("channels", f"{audio.get('channels')} channels; {pid} music.channels undocumented")
            else:
                channels = audio.get("channels")
                check("channels", channels == target_channels,
                      f"{channels} channels == {pid} music.channels {target_channels}")
    max_bytes = platform.get("max_bytes")
    if size is None:
        size = info["format"].get("size")
    if max_bytes is None:
        skip("max_bytes", f"{size} bytes; {pid} max_bytes unknown (null)")
    else:
        check("max_bytes", isinstance(size, int) and size <= max_bytes, f"{size} <= {max_bytes} bytes")
    max_duration = platform.get("max_duration_seconds")
    duration = media_duration(info)
    if max_duration is None:
        skip("max_duration", f"{duration}s; {pid} max_duration_seconds unknown (null)")
    else:
        check("max_duration", duration is not None and duration <= max_duration, f"{duration}s <= {max_duration}s")
    return checks


def _plan_checks(info: dict[str, Any], plan: dict[str, Any]) -> list[dict[str, Any]]:
    checks = []
    expected = plan["expected"]
    video = video_stream(info)
    if video is not None and expected["width"] is not None and expected["height"] is not None:
        dims = display_dims(video)
        want = (expected["width"], expected["height"])
        checks.append({"name": "dimensions", "ok": dims == want,
                       "detail": f"{dims[0]}x{dims[1]} == planned {want[0]}x{want[1]}"})
    if video is not None and expected["video_codec"] is not None:
        codec = normalize_codec(video.get("codec_name"))
        checks.append({"name": "planned_video_codec", "ok": codec == expected["video_codec"],
                       "detail": f"{codec} == {expected['video_codec']}"})
    if expected["audio_codec"] is not None:
        audio = audio_stream(info)
        codec = normalize_codec(audio.get("codec_name")) if audio else None
        checks.append({"name": "planned_audio_codec", "ok": codec == expected["audio_codec"],
                       "detail": f"{codec} == {expected['audio_codec']}"})
    duration = media_duration(info)
    if expected["duration"] is not None:
        ok = duration is not None and abs(duration - expected["duration"]) <= DURATION_TOLERANCE
        checks.append({"name": "duration", "ok": ok,
                       "detail": f"{duration}s within {DURATION_TOLERANCE}s of planned {expected['duration']:g}s"})
    return checks


def _deliverable_checks(info: dict[str, Any], plan: dict[str, Any], muxer: str) -> list[dict[str, Any]]:
    """Codec/sample-rate checks of the actual rendered music deliverable."""
    kind = plan["decisions"].get("kind")
    audio = audio_stream(info)
    rate = audio.get("sample_rate") if audio else None
    checks: list[dict[str, Any]] = []
    if kind == "audio":
        want = _AUDIO_CODECS.get(muxer)
        codec = normalize_codec(audio.get("codec_name")) if audio else None
        if want is not None:
            checks.append({"name": "deliverable_audio_codec", "ok": codec == want, "detail": f"{codec} == {want}"})
        expected_rate = int(plan["decisions"].get("sample_rate") or DEFAULT_SAMPLE_RATE)
        checks.append({"name": "deliverable_sample_rate", "ok": rate == expected_rate,
                       "detail": f"{rate} == {expected_rate} Hz"})
    elif kind == "wrap":
        checks.append({"name": "deliverable_sample_rate", "ok": rate == int(AUDIO_RATE),
                       "detail": f"{rate} == {AUDIO_RATE} Hz"})
    return checks


def _renderable_containers(platform: dict[str, Any]) -> set[str]:
    """Containers render() may write: the video upload list, narrowed or widened by the music block."""
    accepted = known_set(platform["accepted_containers"], normalize_container)
    music = music_block(platform)
    role = music.get("role") if music is not None else None
    if role == "distributor":
        music_accepted = known_set(music.get("accepted_containers") or [], normalize_container)
        allowed = set(_AUDIO_CODECS) if music_accepted is None else music_accepted
        return allowed & set(_AUDIO_CODECS)
    if role == "wrap_video":
        wrap_container = normalize_container((music.get("wrap") or {}).get("container") or "")
        if wrap_container and accepted is not None:
            accepted = accepted | {wrap_container}
    return set(_MUXERS) if accepted is None else accepted & set(_MUXERS)


def _relativize(args: list[str], replacements: dict[str, str]) -> list[str]:
    return [replacements.get(a, a) for a in args]


def _recipe(args: Sequence[str], input_sha256: str, cover_sha256: str | None, version: str | None) -> str:
    """Identity of an encode: the same recipe yields the same picture and sound.

    ``args`` must already have its host paths replaced, so the recipe survives a move.
    """
    return hashlib.sha256(json.dumps([list(args), input_sha256, cover_sha256, version]).encode()).hexdigest()


def _own_manifest(output_path: Path, recipe: str | None = None) -> dict[str, Any] | None:
    """The manifest beside a deliverable, if it still describes the bytes on disk (and ``recipe``)."""
    try:
        manifest = json.loads(manifest_path(output_path).read_text(encoding="utf-8"))
        recorded = manifest["output"]["sha256"]
        if recipe is not None and manifest.get("recipe") != recipe:
            return None
        return manifest if recorded == sha256_file(output_path) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _poster_current(manifest: dict[str, Any], poster_out: Path | None, poster_at: float | None) -> bool:
    if poster_out is None:
        return True
    poster = manifest.get("poster") or {}
    return (poster.get("at") == poster_at and poster_out.is_file()
            and poster.get("sha256") == sha256_file(poster_out))


def _copy_file(source: Path, target: Path) -> None:
    """Copy-on-write where the filesystem offers it, otherwise a plain copy."""
    with open(source, "rb") as src, open(target, "wb") as dst:
        try:
            fcntl.ioctl(dst, _FICLONE, src.fileno())
        except OSError:
            shutil.copyfileobj(src, dst, 1 << 20)


def render(
    input_path: Path,
    output_path: Path,
    platform: dict[str, Any],
    *,
    frame: str | None = None,
    fit: str = "contain",
    clip: dict[str, float] | None = None,
    poster_at: float | None = None,
    poster_out: Path | None = None,
    overwrite: bool = False,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
    cover: Path | str | None = None,
    normalize: bool = False,
    reuse: bool = False,
    donors: Sequence[Path] = (),
    runner: Runner = run_argv,
) -> tuple[int, dict[str, Any]]:
    """Render a deliverable. Returns (exit_code, report); the manifest is written only on success.

    ``reuse`` makes the call idempotent: an output whose manifest matches this exact request is
    returned as is, an outdated output this tool wrote is replaced, and an output somebody else
    wrote or edited still needs ``overwrite``. ``donors`` are deliverables made for other
    platforms; one encoded by the same recipe is copied instead of encoded again. A copy goes
    through every check a fresh encode does.

    Music profiles render either an audio deliverable (``portable`` wav/flac, no video) or a
    still-cover wrapped video; video-only profiles keep the original behavior.
    """
    input_path, output_path = Path(input_path), Path(output_path)
    cover_path = Path(cover) if cover is not None else None
    if poster_out is not None and poster_at is None:
        raise MediaError("--poster-out requires --poster-at")
    container = _EXT_CONTAINERS.get(output_path.suffix.lower())
    renderable = _renderable_containers(platform)
    if container not in renderable:
        raise MediaError(
            f"--out extension {output_path.suffix or '(none)'} is not a renderable {platform['id']} container; "
            f"use one of {sorted(renderable) or 'none (no renderable container accepted)'}"
        )
    if input_path.exists() and output_path.exists() and input_path.resolve() == output_path.resolve():
        raise MediaError("--out must differ from INPUT")
    if cover_path is not None and cover_path.resolve() == output_path.resolve():
        raise MediaError("--cover must differ from --out")
    current = _own_manifest(output_path) if reuse and output_path.exists() else None
    ours = set() if current is None else {current["output"]["sha256"], (current.get("poster") or {}).get("sha256")}
    for target in (output_path, poster_out):
        if target is not None and target.exists() and not overwrite and not (ours and sha256_file(target) in ours):
            raise MediaError(f"refusing to overwrite existing {target}; pass --overwrite")

    info = probe(input_path, ffprobe, runner)
    cover_dims = None
    if cover_path is not None:
        if not cover_path.is_file():
            raise MediaError(f"cover image not found: {cover_path}")
        cover_stream = video_stream(probe(cover_path, ffprobe, runner))
        if cover_stream is None:
            raise MediaError(f"cover is not a readable image: {cover_path}")
        cover_dims = display_dims(cover_stream)
    plan = plan_media(info, platform, frame=frame, fit=fit, clip=clip, poster_at=poster_at,
                      input_name=input_path.name, cover_dims=cover_dims)
    kind = plan["decisions"].get("kind", "video")
    if kind == "video":
        if cover_path is not None:
            raise MediaError("--cover is only used for audio-only deliverables")
        if normalize:
            raise MediaError("--normalize is only supported for music deliverables")
    elif kind == "wrap" and cover_path is None:
        raise MediaError(f"{platform['id']} wraps audio on a still cover image; pass --cover IMAGE")
    input_sha256 = sha256_file(input_path)
    cover_sha256 = sha256_file(cover_path) if cover_path is not None else None
    version = ffmpeg_version(ffmpeg, runner)
    recipe = _recipe(build_render_args(plan, "INPUT", "OUTPUT", _MUXERS[container],
                                       cover_path="COVER" if cover_path is not None else None,
                                       normalize=normalize), input_sha256, cover_sha256, version)
    if (current is not None and current.get("recipe") == recipe and current.get("platform") == platform["id"]
            and current.get("decisions") == json.loads(json.dumps(plan["decisions"]))
            and _poster_current(current, poster_out, poster_at)):
        # The bytes are known; the platform's limits may have changed since, so check them again.
        checks = verify_probe(current["output"]["probe"], platform, output_path.stat().st_size,
                              audio_only=kind == "audio")
        if all(c["ok"] for c in checks):
            return 0, {**current, "reused": output_path.name}
    donor = next((path for path in donors if _own_manifest(path, recipe)), None)
    fd, tmp = sibling_temp(output_path, output_path.suffix)
    os.close(fd)
    poster_tmp: Path | None = None
    try:
        args = build_render_args(plan, str(input_path), str(tmp), _MUXERS[container],
                                 cover_path=str(cover_path) if cover_path is not None else None,
                                 normalize=normalize)
        if donor is not None:
            _copy_file(donor, tmp)
        else:
            result = runner([ffmpeg, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            if result.returncode != 0:
                raise MediaError(f"ffmpeg exited {result.returncode}", exit_code=1)
        out_info = probe(tmp, ffprobe, runner)
        size = tmp.stat().st_size
        checks = (_plan_checks(out_info, plan) + _deliverable_checks(out_info, plan, _MUXERS[container])
                  + verify_probe(out_info, platform, size, audio_only=kind == "audio"))
        if not all(c["ok"] for c in checks):
            return 1, {"kind": "media-render", "ok": False, "platform": platform["id"],
                       "decisions": plan["decisions"], "checks": checks}

        poster = None
        if poster_out is not None:
            fd, poster_tmp = sibling_temp(poster_out, ".png")
            os.close(fd)
            poster_args = ["-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y",
                           "-ss", f"{poster_at:g}", "-i", str(tmp), "-map", "0:v:0",
                           "-frames:v", "1", "-update", "1", "-f", "image2", "-c:v", "png", str(poster_tmp)]
            pres = runner([ffmpeg, *poster_args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            if pres.returncode != 0 or poster_tmp.stat().st_size == 0:
                raise MediaError(f"poster extraction failed (ffmpeg exit {pres.returncode})", exit_code=1)
            pinfo = probe(poster_tmp, ffprobe, runner)
            pvideo = video_stream(pinfo)
            pdims = (pvideo["width"], pvideo["height"]) if pvideo else None
            want = (plan["expected"]["width"], plan["expected"]["height"])
            if pdims != want:
                raise MediaError(f"poster dimensions {pdims} differ from output {want}", exit_code=1)
            poster = {"name": poster_out.name, "at": poster_at, "width": pdims[0], "height": pdims[1],
                      "sha256": sha256_file(poster_tmp),
                      "command": {"program": Path(ffmpeg).name,
                                  "args": _relativize(poster_args, {str(tmp): output_path.name,
                                                                    str(poster_tmp): poster_out.name})}}

        os.replace(tmp, output_path)
        if poster_tmp is not None:
            os.replace(poster_tmp, poster_out)
            poster_tmp = None
        replacements = {str(input_path): input_path.name, str(tmp): output_path.name}
        if cover_path is not None:
            replacements[str(cover_path)] = cover_path.name
        manifest = {
            "kind": "media-render",
            "schema_version": 1,
            "command": {
                "program": Path(ffmpeg).name,
                "args": _relativize(args, replacements),
            },
            "recipe": recipe,
            "input": {"name": input_path.name, "sha256": input_sha256, "probe": info},
            "output": {"name": output_path.name, "sha256": sha256_file(output_path), "probe": out_info},
            "platform": platform["id"],
            "action": plan["action"],
            "reasons": plan["reasons"],
            "decisions": plan["decisions"],
            "checks": checks,
            "ffmpeg_version": version,
            "evidence": "empirically_tested",
        }
        if donor is not None:
            manifest["encoded_as"] = donor.name
        if poster is not None:
            manifest["poster"] = poster
        if cover_path is not None:
            manifest["cover"] = {"name": cover_path.name, "width": cover_dims[0], "height": cover_dims[1],
                                 "sha256": cover_sha256}
        if normalize:
            loudness = plan["decisions"].get("loudness") or _DEFAULT_LOUDNESS
            manifest["normalize"] = {"lufs": loudness["lufs"], "true_peak": loudness["true_peak"]}
        write_json_atomic(manifest_path(output_path), manifest)
        return 0, manifest
    finally:
        tmp.unlink(missing_ok=True)
        if poster_tmp is not None:
            poster_tmp.unlink(missing_ok=True)


def manifest_path(output_path: Path) -> Path:
    return output_path.with_name(output_path.name + ".manifest.json")


# --------------------------------------------------------------------------- loudness

_SUMMARY_PATTERNS = {
    "integrated_lufs": r"Integrated loudness:\s*I:\s*(\S+)\s*LUFS\s*Threshold:\s*(\S+)\s*LUFS",
    "loudness_range_lu": r"Loudness range:\s*LRA:\s*(\S+)\s*LU\s*Threshold:\s*(\S+)\s*LUFS"
                         r"\s*LRA low:\s*(\S+)\s*LUFS\s*LRA high:\s*(\S+)\s*LUFS",
    "true_peak_dbfs": r"True peak:\s*Peak:\s*(\S+)\s*dBFS",
}


def _db(value: str) -> float | None:
    number = float(value)
    return number if math.isfinite(number) else None


def parse_ebur128_summary(stderr: str) -> dict[str, Any]:
    """Parse the final ebur128 ``Summary:`` block (peak=true) from FFmpeg stderr."""
    anchor = stderr.rfind("Summary:")
    if anchor < 0:
        raise MediaError("ebur128 Summary block not found in ffmpeg output", exit_code=1)
    block = stderr[anchor:]
    found = {}
    for key, pattern in _SUMMARY_PATTERNS.items():
        match = re.search(pattern, block)
        if not match:
            raise MediaError(f"could not parse {key} from ebur128 Summary block", exit_code=1)
        found[key] = match
    try:
        integrated = found["integrated_lufs"]
        lra = found["loudness_range_lu"]
        return {
            "integrated_lufs": _db(integrated.group(1)),
            "integrated_threshold_lufs": _db(integrated.group(2)),
            "loudness_range_lu": _db(lra.group(1)),
            "lra_threshold_lufs": _db(lra.group(2)),
            "lra_low_lufs": _db(lra.group(3)),
            "lra_high_lufs": _db(lra.group(4)),
            "true_peak_dbfs": _db(found["true_peak_dbfs"].group(1)),
        }
    except ValueError as exc:
        raise MediaError(f"non-numeric value in ebur128 Summary block: {exc}", exit_code=1) from None


def loudness(path: Path, ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
             runner: Runner = run_argv) -> dict[str, Any]:
    path = Path(path)
    info = probe(path, ffprobe, runner)
    if audio_stream(info) is None:
        raise MediaError("input has no audio stream")
    args = ["-hide_banner", "-nostdin", "-nostats", "-i", str(path), "-map", "0:a:0",
            "-af", "ebur128=peak=true", "-f", "null", "-"]
    result = runner([ffmpeg, *args], capture_output=True, text=True)
    if result.returncode != 0:
        tail = "\n".join((result.stderr or "").strip().splitlines()[-5:])
        raise MediaError(f"ffmpeg ebur128 failed (exit {result.returncode}): {tail}", exit_code=1)
    summary = parse_ebur128_summary(result.stderr or "")
    return {
        "kind": "media-loudness",
        "schema_version": 1,
        "input": {"name": path.name},
        "filter": "ebur128=peak=true",
        "command": {"program": Path(ffmpeg).name, "args": _relativize(args, {str(path): path.name})},
        **summary,
        "note": "measurement only; no platform loudness target is asserted",
    }


# --------------------------------------------------------------------------- metadata

_TIME_RE = re.compile(r"^(?:(\d{1,2}):)?(\d{1,2}):(\d{2})$")


def chapter_seconds(text: Any) -> int:
    if not isinstance(text, str):
        raise MediaError(f"chapter time must be a string 'MM:SS' or 'HH:MM:SS', got {text!r}")
    match = _TIME_RE.match(text)
    if not match:
        raise MediaError(f"chapter time {text!r} is not 'MM:SS' or 'HH:MM:SS'")
    hours = int(match.group(1) or 0)
    minutes, seconds = int(match.group(2)), int(match.group(3))
    if seconds >= 60 or (match.group(1) is not None and minutes >= 60):
        raise MediaError(f"chapter time {text!r} has out-of-range minutes/seconds")
    return hours * 3600 + minutes * 60 + seconds


def validate_chapters(chapters: Any, duration: float | None = None) -> list[dict[str, Any]]:
    if not isinstance(chapters, list) or not chapters:
        raise MediaError("chapters must be a non-empty JSON list of {time, title}")
    out = []
    previous = -1
    for i, chapter in enumerate(chapters):
        if not isinstance(chapter, dict) or set(chapter) - {"time", "title"}:
            raise MediaError(f"chapter {i}: expected an object with only 'time' and 'title'")
        title = chapter.get("title")
        if not isinstance(title, str) or not title.strip():
            raise MediaError(f"chapter {i}: title must be a non-empty string")
        seconds = chapter_seconds(chapter.get("time"))
        if i == 0 and seconds != 0:
            raise MediaError(f"first chapter must start at 00:00, got {chapter['time']}")
        if seconds <= previous:
            raise MediaError(f"chapter {i} time {chapter['time']} is not strictly after the previous chapter")
        if duration is not None and seconds >= duration:
            raise MediaError(f"chapter {i} time {chapter['time']} is at or beyond input duration {duration:g}s")
        previous = seconds
        out.append({"time": chapter["time"], "seconds": seconds, "title": title})
    return out


def validate_tags(tags: Any) -> list[str]:
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
        raise MediaError("tags must be a JSON list of non-empty strings")
    return tags


def _manifest_output(manifest: Any) -> dict[str, Any]:
    """Minimal shape check of a `<asset>.generation.json` manifest; returns its `output` object."""
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise MediaError("generation manifest must be an object with schema_version 1")
    if not isinstance(manifest.get("synthetic"), bool):
        raise MediaError("generation manifest synthetic must be true or false")
    output = manifest.get("output")
    if not isinstance(output, dict) or not isinstance(output.get("name"), str) or not output["name"]:
        raise MediaError("generation manifest output.name is required")
    return output


def _synthetic_media(platform: dict[str, Any], generated: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, dict]:
    """The `synthetic_media` declaration and its check for any manifest with synthetic: true."""
    synthetic = [m for m in generated if _manifest_output(m) and m["synthetic"]]
    if not synthetic:
        return None, {"name": "synthetic_media", "ok": True, "detail": "no synthetic generated assets"}
    disclosure = (platform.get("generation") or {}).get("disclosure")
    if disclosure is None:
        raise MediaError(f"{platform['id']} profile has no generation.disclosure; cannot declare synthetic media")
    surface = disclosure["surface"]
    if surface == "none":
        operator = (
            f"{platform['id']} has no documented synthetic-media disclosure control ({disclosure['evidence']}); "
            f"the operator must disclose AI-generated content manually (e.g. in the description) per "
            f"{disclosure['source']}"
        )
    elif surface == "web":
        operator = (
            f"{platform['id']} exposes '{disclosure['field']}' only in its web/app UI; the operator must set it "
            f"to {json.dumps(disclosure['value'])} when publishing"
        )
    else:
        operator = None
    section = {
        "declared": True,
        "field": disclosure["field"],
        "value": disclosure["value"],
        "surface": surface,
        "assets": [
            {"role": m.get("role"), "model": m.get("model"), "sha256": m["output"].get("sha256")} for m in synthetic
        ],
        "operator_required": operator,
    }
    detail = f"{len(synthetic)} synthetic asset(s); {surface} disclosure"
    detail += f" {disclosure['field']}={json.dumps(disclosure['value'])}" if surface != "none" else "; operator_required"
    return section, {"name": "synthetic_media", "ok": True, "detail": detail}


def generated_cover(platform: dict[str, Any], manifests: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Select the generated cover for `platform` and check it against `generation.targets.cover`.

    Returns None when no manifest has role cover. Manifests bound to another platform are ignored;
    more than one candidate is ambiguous and rejected.
    """
    candidates = [
        m for m in manifests
        if _manifest_output(m) and m.get("role") == "cover" and m.get("platform") in (None, platform["id"])
    ]
    if not candidates:
        return None
    if len(candidates) > 1:
        names = ", ".join(m["output"]["name"] for m in candidates)
        raise MediaError(f"{len(candidates)} generated covers match {platform['id']} ({names}); pass exactly one")
    manifest = candidates[0]
    output = manifest["output"]
    target = (platform.get("generation") or {}).get("targets", {}).get("cover")
    checks = []
    if target is None:
        checks.append({"name": "cover_slot", "ok": False,
                       "detail": f"{platform['id']} has no custom cover upload (generation.targets.cover is null)"})
    else:
        want = (target["width"], target["height"])
        got = (output.get("width"), output.get("height"))
        checks.append({"name": "cover_dimensions", "ok": got == want,
                       "detail": f"{got[0]}x{got[1]} vs target {want[0]}x{want[1]}"})
        ext = Path(output["name"]).suffix.lower().lstrip(".")
        formats = {f.lower() for f in target["formats"]}
        if not formats:
            checks.append({"name": "cover_format", "ok": True, "detail": f".{ext}; formats unknown (empty), not enforced"})
        else:
            if {"jpg", "jpeg"} & formats:
                formats |= {"jpg", "jpeg"}
            checks.append({"name": "cover_format", "ok": ext in formats,
                           "detail": f".{ext} vs {', '.join(target['formats'])}"})
        size, maximum = output.get("bytes"), target.get("max_bytes")
        if maximum is None:
            checks.append({"name": "cover_bytes", "ok": True, "detail": f"{size} bytes; max_bytes unknown (null), not enforced"})
        else:
            ok = isinstance(size, int) and not isinstance(size, bool) and 0 < size <= maximum
            checks.append({"name": "cover_bytes", "ok": ok, "detail": f"{size} vs max {maximum} bytes"})
    return {
        "name": output["name"],
        "sha256": output.get("sha256"),
        "api_field": target.get("api_field") if target else None,
        "manifest": manifest,
        "checks": checks,
        "ok": all(c["ok"] for c in checks),
    }


def build_metadata(
    info: dict[str, Any],
    platform: dict[str, Any],
    *,
    input_name: str,
    title: str,
    description: str | None = None,
    chapters: Any = None,
    tags: Any = None,
    generated: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    limits = platform["metadata"]
    checks = []

    def limit(name: str, key: str, length: int) -> None:
        maximum = limits.get(key)
        if maximum is None:
            checks.append({"name": name, "ok": True, "detail": f"{length} chars; {key} unknown (null), not enforced"})
            return
        if length > maximum:
            raise MediaError(f"{name} is {length} chars; {platform['id']} {key} is {maximum}")
        checks.append({"name": name, "ok": True, "detail": f"{length} <= {maximum} chars"})

    if not title.strip():
        raise MediaError("--title must not be empty")
    limit("title", "title_max_chars", len(title))
    if description is not None:
        limit("description", "description_max_chars", len(description))
    tag_list = validate_tags(tags) if tags is not None else None
    if tag_list is not None:
        limit("tags", "tags_max_chars", len(",".join(tag_list)))
    chapter_list = validate_chapters(chapters, media_duration(info)) if chapters is not None else None
    synthetic_media = None
    if generated:
        synthetic_media, check = _synthetic_media(platform, generated)
        checks.append(check)
    return {
        "kind": "media-metadata",
        "schema_version": 1,
        "platform": platform["id"],
        "input": {"name": input_name, "duration": media_duration(info)},
        "title": title,
        "description": description,
        "tags": tag_list,
        "chapters": chapter_list,
        "limits": {k: limits.get(k) for k in ("title_max_chars", "description_max_chars", "tags_max_chars")},
        "tags_length_rule": "comma-joined character count",
        "synthetic_media": synthetic_media,
        "checks": checks,
    }
