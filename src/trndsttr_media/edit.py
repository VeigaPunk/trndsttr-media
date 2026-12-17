"""Timeline/style/SFX-driven edit renderer for the ``media edit`` verb.

Composes a single FFmpeg pass:
- optional window (``--clip`` overrides the timeline trim window) with input ``-ss``;
- optional crop in displayed source coordinates, then platform frame/fit geometry;
- per-cue captions rendered with drawtext ``textfile=`` + ``expansion=none``
  (caption text is never interpolated into the filtergraph), box/border/shadow,
  per-caption accent border color, alpha fade and optional full-frame flash;
- optional still-image overlays (fade + enable) resolved relative to the style JSON;
- optional SFX mix (amix normalize=0, source gain, delay/trim, alimiter, anullsrc
  when the source has no audio), encoded AAC 192k 48 kHz stereo;
- libx264 yuv420p CRF 20 medium + AAC 192k 48 kHz + faststart, written atomically
  with a ``<out>.manifest.json`` manifest (kind ``media-edit``).
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Sequence

from . import media
from .timeline import validate_timeline

FITS = media.FITS
FONT_SIZE_DEFAULT = 48
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_CROP_RE = re.compile(r"^\s*([0-9]+)\s*:\s*([0-9]+)\s*:\s*([0-9]+)\s*:\s*([0-9]+)\s*$")
_STYLE_DEFAULTS: dict[str, Any] = {
    "font_size": FONT_SIZE_DEFAULT,
    "fg": "#ffffff",
    "bg": "#070506",
    "box_alpha": 0.62,
    "border": "#f07dec",
    "border_width": 3,
    "shadow": "#000000",
    "caption_y": 0.34,
    "display_seconds": 1.8,
    "fade_seconds": 0.18,
}
_VIDEO_CONTAINERS = {".mp4": "mp4", ".m4v": "mp4", ".mov": "mov"}
_VIDEO_MUXERS = frozenset({"mp4", "mov"})


# --------------------------------------------------------------------------- validation helpers


def _fmt(value: float | int) -> str:
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"


def _number(value: Any, label: str, *, minimum: float | None = None,
            strict_minimum: bool = False, maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise media.MediaError(f"{label} must be a number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise media.MediaError(f"{label} must be finite, got {value!r}")
    if minimum is not None and (number <= minimum if strict_minimum else number < minimum):
        relation = "greater than" if strict_minimum else "at least"
        raise media.MediaError(f"{label} must be {relation} {minimum:g}, got {value!r}")
    if maximum is not None and number > maximum:
        raise media.MediaError(f"{label} must be at most {maximum:g}, got {value!r}")
    return number


def _integer(value: Any, label: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise media.MediaError(f"{label} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise media.MediaError(f"{label} must be at least {minimum}, got {value!r}")
    return value


def _color(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _HEX_COLOR_RE.match(value):
        raise media.MediaError(f"{label} must be a #rrggbb color, got {value!r}")
    return value.lower()


def _ff_color(color: str, alpha: float | None = None) -> str:
    base = "0x" + color[1:]
    return base if alpha is None else f"{base}@{_fmt(alpha)}"


def _escape_filter_value(value: str) -> str:
    """Escape a literal path for use as an unquoted filtergraph option value.

    FFmpeg parses filtergraph option values at two levels: option-value escaping
    (``\\ ' :``) and graph-description escaping (``\\ ' [ ] , ;``). Applying both
    in order keeps spaces, commas, colons, quotes and brackets intact.
    """
    level_one = []
    for char in value:
        if char in "\\':":
            level_one.append("\\" + char)
        else:
            level_one.append(char)
    level_two = []
    for char in "".join(level_one):
        if char in "\\'[],;":
            level_two.append("\\" + char)
        else:
            level_two.append(char)
    return "".join(level_two)


def parse_crop(text: str) -> dict[str, int]:
    """Parse ``X:Y:W:H`` (non-negative integers, positive width/height)."""
    if not isinstance(text, str):
        raise media.MediaError(f"invalid --crop {text!r}: expected X:Y:W:H integers")
    match = _CROP_RE.match(text)
    if not match:
        raise media.MediaError(f"invalid --crop {text!r}: expected X:Y:W:H non-negative integers")
    x, y, width, height = (int(part) for part in match.groups())
    if width <= 0 or height <= 0:
        raise media.MediaError(f"invalid --crop {text!r}: W and H must be positive")
    return {"x": x, "y": y, "width": width, "height": height}


def _validate_crop_bounds(crop: dict[str, int], width: int, height: int) -> None:
    x, y, w, h = crop["x"], crop["y"], crop["width"], crop["height"]
    if w <= 0 or h <= 0 or x < 0 or y < 0:
        raise media.MediaError(f"invalid crop {x}:{y}:{w}:{h}: X,Y must be nonnegative and W,H positive")
    if x + w > width or y + h > height:
        raise media.MediaError(
            f"crop {w}:{h}:{x}:{y} exceeds input display dimensions {width}x{height}"
        )


def _read_json(path: Path, label: str) -> Any:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise media.MediaError(f"{label} file not found: {path}") from None
    except OSError as exc:
        raise media.MediaError(f"cannot read {label} file {path}: {exc}") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise media.MediaError(f"{label} file is not valid JSON: {exc}") from None


def _known_caption_keys(timeline: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    for cue in timeline["cues"]:
        keys.add(cue["slug"])
        keys.add(cue["raw_timestamp"])
    for marker in timeline.get("markers") or []:
        raw = marker["raw_timestamp"]
        slug = marker.get("slug") or f"unlabeled-{raw}"
        keys.add(slug)
        keys.add(raw)
    for stamp in timeline.get("timestamps") or []:
        keys.add(stamp["raw"])
    return keys


def validate_style(data: Any, timeline: dict[str, Any], style_dir: Path) -> dict[str, Any]:
    """Validate and normalize a ``media-style`` document (fail closed, exit 2)."""
    if not isinstance(data, dict):
        raise media.MediaError("style must be a JSON object")
    if data.get("kind") != "media-style":
        raise media.MediaError(f"style kind must be 'media-style', got {data.get('kind')!r}")
    if data.get("schema_version") != 1:
        raise media.MediaError(f"style schema_version must be 1, got {data.get('schema_version')!r}")
    if "font" not in data:
        raise media.MediaError("style.font is required")
    font_raw = data["font"]
    if not isinstance(font_raw, str) or not font_raw.strip():
        raise media.MediaError("style.font must be a non-empty path string")
    font_path = Path(font_raw)
    if not font_path.is_absolute():
        font_path = Path(style_dir) / font_path
    font_path = font_path.resolve()
    if not font_path.is_file():
        raise media.MediaError(f"style font not found: {font_path}")

    font_size = _integer(data.get("font_size", _STYLE_DEFAULTS["font_size"]),
                         "style.font_size", minimum=1)
    fg = _color(data.get("fg", _STYLE_DEFAULTS["fg"]), "style.fg")
    bg = _color(data.get("bg", _STYLE_DEFAULTS["bg"]), "style.bg")
    box_alpha = _number(data.get("box_alpha", _STYLE_DEFAULTS["box_alpha"]),
                        "style.box_alpha", minimum=0, maximum=1)
    border = _color(data.get("border", _STYLE_DEFAULTS["border"]), "style.border")
    border_width = _integer(data.get("border_width", _STYLE_DEFAULTS["border_width"]),
                            "style.border_width", minimum=0)
    shadow = _color(data.get("shadow", _STYLE_DEFAULTS["shadow"]), "style.shadow")
    caption_y = _number(data.get("caption_y", _STYLE_DEFAULTS["caption_y"]),
                        "style.caption_y", minimum=0, maximum=1)
    display_seconds = _number(data.get("display_seconds", _STYLE_DEFAULTS["display_seconds"]),
                              "style.display_seconds", minimum=0, strict_minimum=True)
    fade_seconds = _number(data.get("fade_seconds", _STYLE_DEFAULTS["fade_seconds"]),
                           "style.fade_seconds", minimum=0)

    captions_raw = data.get("captions", {})
    if not isinstance(captions_raw, dict):
        raise media.MediaError("style.captions must be an object")
    known_keys = _known_caption_keys(timeline)
    captions: dict[str, dict[str, Any]] = {}
    for key, entry in captions_raw.items():
        if not isinstance(key, str) or not key:
            raise media.MediaError("style caption keys must be non-empty strings")
        label = f"style.captions[{key!r}]"
        if key not in known_keys:
            raise media.MediaError(
                f"{label} does not match any timeline cue slug, marker or timestamp"
            )
        if not isinstance(entry, dict):
            raise media.MediaError(f"{label} must be an object")
        text = entry.get("text")
        if not isinstance(text, str) or not text.strip():
            raise media.MediaError(f"{label}.text must be a non-empty string")
        accent = None
        if entry.get("accent") is not None:
            accent = _color(entry["accent"], f"{label}.accent")
        cap_display = None
        if entry.get("display_seconds") is not None:
            cap_display = _number(entry["display_seconds"], f"{label}.display_seconds",
                                  minimum=0, strict_minimum=True)
        flash = None
        if entry.get("flash") is not None:
            raw_flash = entry["flash"]
            if not isinstance(raw_flash, dict):
                raise media.MediaError(f"{label}.flash must be an object")
            for required in ("color", "alpha", "seconds"):
                if required not in raw_flash:
                    raise media.MediaError(f"{label}.flash.{required} is required")
            flash = {
                "color": _color(raw_flash["color"], f"{label}.flash.color"),
                "alpha": _number(raw_flash["alpha"], f"{label}.flash.alpha", minimum=0, maximum=1),
                "seconds": _number(raw_flash["seconds"], f"{label}.flash.seconds",
                                   minimum=0, strict_minimum=True),
            }
        captions[key] = {
            "text": text,
            "accent": accent,
            "display_seconds": cap_display,
            "flash": flash,
        }

    overlays_raw = data.get("overlays", [])
    if not isinstance(overlays_raw, list):
        raise media.MediaError("style.overlays must be a list")
    overlays: list[dict[str, Any]] = []
    for index, entry in enumerate(overlays_raw):
        label = f"style.overlays[{index}]"
        if not isinstance(entry, dict):
            raise media.MediaError(f"{label} must be an object")
        for required in ("file", "at", "duration", "width", "x", "y"):
            if required not in entry:
                raise media.MediaError(f"{label}.{required} is required")
        file_raw = entry["file"]
        if not isinstance(file_raw, str) or not file_raw.strip():
            raise media.MediaError(f"{label}.file must be a non-empty path string")
        file_path = Path(file_raw)
        if not file_path.is_absolute():
            file_path = Path(style_dir) / file_path
        file_path = file_path.resolve()
        if not file_path.is_file():
            raise media.MediaError(f"{label} file not found: {file_path}")
        at = _number(entry["at"], f"{label}.at", minimum=0)
        duration = _number(entry["duration"], f"{label}.duration", minimum=0, strict_minimum=True)
        width = _integer(entry["width"], f"{label}.width", minimum=1)
        x_value = entry["x"]
        if x_value == "center":
            x: Any = "center"
        elif isinstance(x_value, int) and not isinstance(x_value, bool):
            x = x_value
        else:
            raise media.MediaError(f"{label}.x must be 'center' or an integer px value, got {x_value!r}")
        y = _integer(entry["y"], f"{label}.y", minimum=0)
        alpha = _number(entry.get("alpha", 1.0), f"{label}.alpha", minimum=0, maximum=1)
        overlays.append({
            "file": file_path,
            "file_raw": file_raw,
            "at": at,
            "duration": duration,
            "width": width,
            "x": x,
            "y": y,
            "alpha": alpha,
        })

    return {
        "font": str(font_path),
        "font_size": font_size,
        "fg": fg,
        "bg": bg,
        "box_alpha": box_alpha,
        "border": border,
        "border_width": border_width,
        "shadow": shadow,
        "caption_y": caption_y,
        "display_seconds": display_seconds,
        "fade_seconds": fade_seconds,
        "captions": captions,
        "overlays": overlays,
    }


def validate_sfx(data: Any, sfx_dir: Path) -> dict[str, Any]:
    """Validate and normalize a ``media-sfx`` document; every track file must exist."""
    if not isinstance(data, dict):
        raise media.MediaError("sfx must be a JSON object")
    if data.get("kind") != "media-sfx":
        raise media.MediaError(f"sfx kind must be 'media-sfx', got {data.get('kind')!r}")
    if data.get("schema_version") != 1:
        raise media.MediaError(f"sfx schema_version must be 1, got {data.get('schema_version')!r}")
    source_gain_db = _number(data.get("source_gain_db", 0.0), "sfx.source_gain_db")
    tracks_raw = data.get("tracks")
    if not isinstance(tracks_raw, list):
        raise media.MediaError("sfx.tracks must be a list")
    tracks: list[dict[str, Any]] = []
    for index, entry in enumerate(tracks_raw):
        label = f"sfx.tracks[{index}]"
        if not isinstance(entry, dict):
            raise media.MediaError(f"{label} must be an object")
        for required in ("file", "at"):
            if required not in entry:
                raise media.MediaError(f"{label}.{required} is required")
        file_raw = entry["file"]
        if not isinstance(file_raw, str) or not file_raw.strip():
            raise media.MediaError(f"{label}.file must be a non-empty path string")
        file_path = Path(file_raw)
        if not file_path.is_absolute():
            file_path = Path(sfx_dir) / file_path
        file_path = file_path.resolve()
        if not file_path.is_file():
            raise media.MediaError(f"{label} file not found: {file_path}")
        at = _number(entry["at"], f"{label}.at", minimum=0)
        duration = None
        if entry.get("duration") is not None:
            duration = _number(entry["duration"], f"{label}.duration",
                               minimum=0, strict_minimum=True)
        gain_db = _number(entry.get("gain_db", 0.0), f"{label}.gain_db")
        track_label = entry.get("label")
        if track_label is not None and not isinstance(track_label, str):
            raise media.MediaError(f"{label}.label must be a string")
        tracks.append({
            "file": file_path,
            "file_raw": file_raw,
            "at": at,
            "duration": duration,
            "gain_db": gain_db,
            "label": track_label,
        })
    return {"source_gain_db": source_gain_db, "tracks": tracks}


# --------------------------------------------------------------------------- caption schedule


def _timeline_anchors(timeline: dict[str, Any], duration: float) -> list[dict[str, Any]]:
    anchors: list[dict[str, Any]] = []
    mapped_raw: set[str] = set()
    for cue in timeline["cues"]:
        start = float(cue["relative_seconds"])
        if cue.get("end_relative_seconds") is not None:
            end = float(cue["end_relative_seconds"])
        else:
            end = start + float(cue["duration_seconds"])
        anchors.append({"kind": "cue", "slug": cue["slug"], "raw": cue["raw_timestamp"],
                        "start": start, "end": end})
        mapped_raw.add(cue["raw_timestamp"])
    for marker in timeline.get("markers") or []:
        raw = marker["raw_timestamp"]
        start = float(marker["relative_seconds"])
        if marker.get("end_relative_seconds") is not None:
            end = float(marker["end_relative_seconds"])
        else:
            end = start + float(marker["duration_seconds"])
        anchors.append({"kind": "marker", "slug": marker.get("slug") or f"unlabeled-{raw}",
                        "raw": raw, "start": start, "end": end})
        mapped_raw.add(raw)
    stamps = []
    for stamp in timeline.get("timestamps") or []:
        raw = stamp.get("raw") or stamp.get("raw_timestamp")
        if raw:
            stamps.append((float(stamp["relative_seconds"]), raw))
    stamps.sort(key=lambda item: item[0])
    for index, (start, raw) in enumerate(stamps):
        if raw in mapped_raw:
            continue
        if index + 1 < len(stamps):
            end = min(stamps[index + 1][0], duration)
        else:
            end = duration
        anchors.append({"kind": "timestamp", "slug": None, "raw": raw, "start": start, "end": end})
    anchors.sort(key=lambda item: (item["start"], item["raw"]))
    return anchors


def resolve_caption_schedule(style: dict[str, Any], timeline: dict[str, Any],
                             duration: float) -> list[dict[str, Any]]:
    """Resolve style captions to timed cue/marker/timestamp entries on the output timeline.

    Anchors at or beyond the output duration (e.g. the end sentinel) are accepted as
    known keys but produce no caption because no frame remains to draw on.
    """
    captions = style["captions"]
    schedule: list[dict[str, Any]] = []
    used_keys: set[str] = set()
    for anchor in _timeline_anchors(timeline, duration):
        key = None
        entry = None
        if anchor["slug"] and anchor["slug"] in captions:
            key = anchor["slug"]
            entry = captions[key]
        elif anchor["raw"] in captions:
            key = anchor["raw"]
            entry = captions[key]
        if entry is None:
            continue
        if key in used_keys:
            raise media.MediaError(f"style caption key {key!r} matches multiple timeline entries")
        used_keys.add(key)
        start = anchor["start"]
        if start >= duration or start < 0:
            continue
        base_display = (entry["display_seconds"] if entry["display_seconds"] is not None
                        else style["display_seconds"])
        end = min(start + base_display, duration)
        if end <= start:
            continue
        fade = min(style["fade_seconds"], (end - start) / 2.0) if style["fade_seconds"] > 0 else 0.0
        item: dict[str, Any] = {
            "key": key,
            "kind": anchor["kind"],
            "slug": anchor["slug"],
            "raw_timestamp": anchor["raw"],
            "start": start,
            "end": end,
            "fade": fade,
            "text": entry["text"],
            "accent": entry["accent"] or style["border"],
            "flash": None,
        }
        raw_flash = entry["flash"]
        if raw_flash is not None:
            span = min(raw_flash["seconds"], duration - start)
            if span > 0:
                fade_in = min(style["fade_seconds"], span / 2.0) if style["fade_seconds"] > 0 else 0.0
                item["flash"] = {
                    "color": raw_flash["color"],
                    "alpha": raw_flash["alpha"],
                    "start": start,
                    "seconds": span,
                    "fade_in": fade_in,
                    "fade_out": span - fade_in,
                }
        schedule.append(item)
    return schedule


# --------------------------------------------------------------------------- filtergraph / argv


def build_filtergraph(prepared: dict[str, Any], caption_files: Sequence[Path]) -> str:
    """Assemble the FFmpeg filtergraph text for a prepared edit plan."""
    width = prepared["target"]["width"]
    height = prepared["target"]["height"]
    duration = prepared["duration"]
    style = prepared.get("style")
    fade_seconds = float(style["fade_seconds"]) if style else 0.0
    chains: list[str] = []

    base_filters = []
    crop = prepared.get("crop")
    if crop:
        base_filters.append(
            f"crop={crop['width']}:{crop['height']}:{crop['x']}:{crop['y']}"
        )
    # Convert full-range (yuvj*) sources to limited range, then frame/fit geometry.
    base_filters.append("scale=out_range=tv")
    base_filters.append(media.geometry_filter(width, height, prepared["fit"]))
    chains.append(f"[0:v]{','.join(base_filters)}[vbase]")
    current = "vbase"

    for index, overlay in enumerate(prepared.get("overlays") or []):
        span = float(overlay["span"])
        at = float(overlay["at"])
        fade = min(fade_seconds, span / 2.0) if fade_seconds > 0 else 0.0
        filters = [
            f"scale={overlay['width']}:-2",
            "format=rgba",
            f"colorchannelmixer=aa={_fmt(overlay['alpha'])}",
        ]
        if fade > 0:
            filters.append(f"fade=t=in:st=0:d={_fmt(fade)}:alpha=1")
            filters.append(f"fade=t=out:st={_fmt(span - fade)}:d={_fmt(fade)}:alpha=1")
        filters.append(f"setpts=PTS+{_fmt(at)}/TB")
        chains.append(f"[{1 + index}:v]{','.join(filters)}[ov{index}]")
        x_expr = "(W-w)/2" if overlay["x"] == "center" else str(int(overlay["x"]))
        chains.append(
            f"[{current}][ov{index}]overlay=x={x_expr}:y={int(overlay['y'])}:"
            f"enable='between(t,{_fmt(at)},{_fmt(at + span)})'[vov{index}]"
        )
        current = f"vov{index}"

    captions = prepared.get("captions") or []
    for index, caption in enumerate(captions):
        flash = caption.get("flash")
        if not flash:
            continue
        start = float(flash["start"])
        span = float(flash["seconds"])
        fade_in = float(flash["fade_in"])
        fade_out = float(flash["fade_out"])
        filters = [
            f"color=c={_ff_color(flash['color'])}:s={width}x{height}:r=30:d={_fmt(span)}",
            "format=rgba",
            f"colorchannelmixer=aa={_fmt(flash['alpha'])}",
        ]
        if fade_in > 0:
            filters.append(f"fade=t=in:st=0:d={_fmt(fade_in)}:alpha=1")
        if fade_in > 0 and fade_out > 0:
            filters.append(f"fade=t=out:st={_fmt(fade_in)}:d={_fmt(fade_out)}:alpha=1")
        filters.append(f"setpts=PTS+{_fmt(start)}/TB")
        chains.append(f"{','.join(filters)}[flash{index}]")
        chains.append(
            f"[{current}][flash{index}]overlay="
            f"enable='between(t,{_fmt(start)},{_fmt(start + span)})'[vfl{index}]"
        )
        current = f"vfl{index}"

    if len(caption_files) != len(captions):
        raise media.MediaError("caption file list does not match prepared captions")
    for index, (caption, textfile) in enumerate(zip(captions, caption_files)):
        if style is None:
            raise media.MediaError("caption schedule requires a style")
        padding = max(8, int(style["font_size"]) // 3)
        start = float(caption["start"])
        end = float(caption["end"])
        fade = float(caption["fade"])
        options = [
            f"fontfile={_escape_filter_value(style['font'])}",
            f"textfile={_escape_filter_value(str(textfile))}",
            "expansion=none",
            f"fontsize={int(style['font_size'])}",
            f"fontcolor={_ff_color(style['fg'])}",
            "box=1",
            f"boxcolor={_ff_color(style['bg'], float(style['box_alpha']))}",
            f"boxborderw={padding}",
            f"borderw={int(style['border_width'])}",
            f"bordercolor={_ff_color(caption['accent'])}",
            "shadowx=3",
            "shadowy=3",
            f"shadowcolor={_ff_color(style['shadow'])}",
            "x=(w-text_w)/2",
            f"y=h*{_fmt(float(style['caption_y']))}+{padding}",
        ]
        if fade > 0:
            alpha = (
                f"if(lt(t,{_fmt(start)}),0,"
                f"if(lt(t,{_fmt(start + fade)}),(t-{_fmt(start)})/{_fmt(fade)},"
                f"if(lt(t,{_fmt(end - fade)}),1,"
                f"if(lt(t,{_fmt(end)}),({_fmt(end)}-t)/{_fmt(fade)},0))))"
            )
            options.append(f"alpha='{alpha}'")
        else:
            options.append("alpha=1")
        options.append(f"enable='between(t,{_fmt(start)},{_fmt(end)})'")
        chains.append(f"[{current}]drawtext={':'.join(options)}[vt{index}]")
        current = f"vt{index}"

    chains.append(f"[{current}]format=yuv420p[vout]")
    chains.extend(_audio_chains(prepared))
    return ";\n".join(chains) + "\n"


def _audio_chains(prepared: dict[str, Any]) -> list[str]:
    duration = float(prepared["duration"])
    d = _fmt(duration)
    has_audio = bool(prepared.get("has_audio"))
    sfx = prepared.get("sfx")
    chains: list[str] = []
    if sfx is None:
        if has_audio:
            chains.append(
                f"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"atrim=0:{d},asetpts=PTS-STARTPTS,apad=whole_dur={d},atrim=0:{d}[aout]"
            )
        else:
            chains.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d},asetpts=PTS-STARTPTS[aout]")
        return chains

    source_gain = float(sfx["source_gain_db"])
    if has_audio:
        bed = (
            f"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{d},asetpts=PTS-STARTPTS"
        )
        if abs(source_gain) > 1e-9:
            bed += f",volume={_fmt(source_gain)}dB"
        bed += f",apad=whole_dur={d},atrim=0:{d}[bed]"
        chains.append(bed)
    else:
        chains.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d},asetpts=PTS-STARTPTS[bed]")

    labels = ["bed"]
    for index, track in enumerate(prepared.get("active_tracks") or []):
        filters = [
            "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo",
        ]
        if track.get("duration") is not None:
            trim_end = min(float(track["duration"]), duration)
            filters.append(f"atrim=0:{_fmt(trim_end)}")
        filters.append("asetpts=PTS-STARTPTS")
        gain = float(track.get("gain_db", 0.0))
        if abs(gain) > 1e-9:
            filters.append(f"volume={_fmt(gain)}dB")
        delay_ms = int(round(float(track["at"]) * 1000.0))
        if delay_ms > 0:
            filters.append(f"adelay={delay_ms}:all=1")
        filters.append(f"atrim=0:{d}")
        chains.append(f"[{int(track['input_index'])}:a]{','.join(filters)}[t{index}]")
        labels.append(f"t{index}")

    if len(labels) == 1:
        chains.append(
            f"[bed]alimiter=limit=0.891:attack=5:release=50:level=false:latency=true[aout]"
        )
    else:
        inputs = "".join(f"[{label}]" for label in labels)
        chains.append(
            f"{inputs}amix=inputs={len(labels)}:duration=first:dropout_transition=0:normalize=0,"
            f"atrim=0:{d},alimiter=limit=0.891:attack=5:release=50:level=false:latency=true[aout]"
        )
    return chains


def build_edit_args(prepared: dict[str, Any], input_path: Path | str, output_path: Path | str,
                    graph_path: Path | str, muxer: str) -> list[str]:
    """FFmpeg arguments (without the program name) for a prepared edit plan."""
    args = ["-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y"]
    window = prepared.get("window")
    if window is not None and float(window["start"]) > 0:
        args += ["-ss", _fmt(float(window["start"]))]
    args += ["-i", str(input_path)]
    for overlay in prepared.get("overlays") or []:
        args += [
            "-loop", "1", "-framerate", "30", "-t", _fmt(float(overlay["span"])),
            "-i", str(overlay["file"]),
        ]
    for track in prepared.get("active_tracks") or []:
        args += ["-i", str(track["file"])]
    args += ["-/filter_complex", str(graph_path)]
    args += ["-map", "[vout]", "-map", "[aout]"]
    # Output -t after the output mappings keeps the AAC stream at the full duration.
    args += ["-t", _fmt(float(prepared["duration"]))]
    args += [
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-crf", media.CRF, "-preset", media.PRESET,
        "-c:a", "aac", "-b:a", media.AUDIO_BITRATE, "-ar", media.AUDIO_RATE, "-ac", "2",
        "-map_metadata", "0",
    ]
    args += ["-movflags", "+faststart", "-f", muxer, str(output_path)]
    return args


# --------------------------------------------------------------------------- edit render


def _error_tail(result: Any) -> str:
    stderr = getattr(result, "stderr", None)
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", "replace")
    if not isinstance(stderr, str):
        return ""
    lines = [line.strip() for line in stderr.strip().splitlines() if line.strip()]
    if not lines:
        return ""
    text = " | ".join(lines[-3:])
    return text[:500]


def _video_allowed_containers(platform: dict[str, Any]) -> set[str]:
    music = media.music_block(platform)
    if music is not None and music.get("role") == "distributor":
        return set()
    accepted = media.known_set(platform.get("accepted_containers") or [], media.normalize_container)
    if accepted is None:
        return set(_VIDEO_MUXERS)
    return accepted & set(_VIDEO_MUXERS)


def edit_media(
    input_path: Path | str,
    output_path: Path | str,
    platform: dict[str, Any],
    *,
    frame: str | None = None,
    fit: str = "contain",
    crop: str | dict[str, int] | None = None,
    clip: dict[str, float] | None = None,
    timeline: Path | str | None = None,
    style: Path | str | None = None,
    sfx: Path | str | None = None,
    poster_at: float | None = None,
    poster_out: Path | str | None = None,
    overwrite: bool = False,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
    runner: media.Runner = media.run_argv,
) -> tuple[int, dict[str, Any]]:
    """Render an edited deliverable and manifest. Returns (exit_code, report)."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    poster_out_path = Path(poster_out) if poster_out is not None else None
    timeline_path = Path(timeline) if timeline is not None else None
    style_path = Path(style) if style is not None else None
    sfx_path = Path(sfx) if sfx is not None else None

    if fit not in FITS:
        raise media.MediaError(f"invalid fit {fit!r}; expected one of {', '.join(FITS)}")
    if poster_out_path is not None and poster_at is None:
        raise media.MediaError("--poster-out requires --poster-at")
    if style_path is not None and timeline_path is None:
        raise media.MediaError("--style requires --timeline")

    container = _VIDEO_CONTAINERS.get(output_path.suffix.lower())
    allowed = _video_allowed_containers(platform)
    if container not in allowed:
        raise media.MediaError(
            f"--out extension {output_path.suffix or '(none)'} is not a renderable video container "
            f"for {platform['id']}; use one of {sorted(allowed) or 'none'}"
        )
    if input_path.resolve() == output_path.resolve() and input_path.exists():
        raise media.MediaError("--out must differ from INPUT")
    if poster_out_path is not None and poster_out_path.resolve() == output_path.resolve():
        raise media.MediaError("--poster-out must differ from --out")
    for target in (output_path, poster_out_path, media.manifest_path(output_path)):
        if target is not None and target.exists() and not overwrite:
            raise media.MediaError(f"refusing to overwrite existing {target}; pass --overwrite")

    crop_rect = None
    if crop is not None:
        if isinstance(crop, str):
            crop_rect = parse_crop(crop)
        elif isinstance(crop, dict):
            missing = {"x", "y", "width", "height"} - set(crop)
            if missing:
                raise media.MediaError(f"crop is missing keys: {sorted(missing)}")
            crop_rect = {
                "x": _integer(crop["x"], "crop.x", minimum=0),
                "y": _integer(crop["y"], "crop.y", minimum=0),
                "width": _integer(crop["width"], "crop.width", minimum=1),
                "height": _integer(crop["height"], "crop.height", minimum=1),
            }
        else:
            raise media.MediaError(f"invalid crop {crop!r}: expected X:Y:W:H string")

    if clip is not None:
        if isinstance(clip, str):
            clip = media.parse_clip(clip)
        if not isinstance(clip, dict):
            raise media.MediaError("clip must be an object with start and duration")
        clip_start = _number(clip.get("start"), "clip.start", minimum=0)
        clip_duration = _number(clip.get("duration"), "clip.duration", minimum=0, strict_minimum=True)
        clip = {"start": clip_start, "duration": clip_duration}
    if poster_at is not None:
        poster_at = _number(poster_at, "--poster-at", minimum=0)

    # Validate every JSON input and every referenced file before running FFmpeg.
    timeline_data = validate_timeline(_read_json(timeline_path, "timeline")) if timeline_path else None
    style_norm = (validate_style(_read_json(style_path, "style"), timeline_data, style_path.parent)
                  if style_path is not None else None)
    sfx_norm = validate_sfx(_read_json(sfx_path, "sfx"), sfx_path.parent) if sfx_path is not None else None

    info = media.probe(input_path, ffprobe, runner)
    video = media.video_stream(info)
    if video is None:
        raise media.MediaError("input has no video stream")
    has_audio = media.audio_stream(info) is not None
    input_duration = media.media_duration(info)
    in_width, in_height = media.display_dims(video)
    if crop_rect is not None:
        _validate_crop_bounds(crop_rect, in_width, in_height)

    frame = frame or platform["default_frame"]
    if frame not in platform["profiles"]:
        raise media.MediaError(
            f"platform {platform['id']} has no {frame!r} profile; available: "
            f"{', '.join(platform['profiles'])}"
        )
    target = platform["profiles"][frame]
    target_w, target_h = int(target["width"]), int(target["height"])

    # Window: --clip overrides the timeline trim window; no window means whole input.
    window_source: str | None
    if clip is not None:
        window_source = "clip"
        start = float(clip["start"])
        requested_duration = float(clip["duration"])
        if input_duration is not None and start >= input_duration:
            raise media.MediaError(
                f"clip start {start:g}s is beyond input duration {input_duration:g}s"
            )
    elif timeline_data is not None:
        window_source = "timeline"
        trim = timeline_data["trim"]
        start = float(trim["source_start_seconds"])
        requested_duration = float(trim["duration_seconds"])
        if input_duration is not None and start >= input_duration:
            raise media.MediaError(
                f"timeline start {start:g}s is beyond input duration {input_duration:g}s"
            )
    else:
        window_source = None
        start = 0.0
        if input_duration is None:
            raise media.MediaError("input duration unknown; pass --clip or --timeline")
        requested_duration = float(input_duration)

    if window_source is not None and input_duration is not None:
        effective = min(requested_duration, input_duration - start)
    else:
        effective = requested_duration
    if effective <= 0:
        raise media.MediaError("effective output duration must be positive")
    if poster_at is not None and poster_at >= effective:
        raise media.MediaError(f"--poster-at {poster_at:g}s is beyond output duration {effective:g}s")

    captions = resolve_caption_schedule(style_norm, timeline_data, effective) if style_norm else []
    skipped_overlays: list[str] = []
    active_overlays: list[dict[str, Any]] = []
    for overlay in (style_norm["overlays"] if style_norm else []):
        if overlay["at"] >= effective:
            skipped_overlays.append(overlay["file_raw"])
            continue
        span = min(overlay["duration"], effective - overlay["at"])
        if span <= 0:
            skipped_overlays.append(overlay["file_raw"])
            continue
        active_overlays.append({**overlay, "span": span})
    skipped_tracks: list[str] = []
    active_tracks: list[dict[str, Any]] = []
    if sfx_norm is not None:
        base_index = 1 + len(active_overlays)
        for track in sfx_norm["tracks"]:
            if track["at"] >= effective:
                skipped_tracks.append(track["file_raw"])
                continue
            prepared_track = dict(track)
            prepared_track["input_index"] = base_index + len(active_tracks)
            active_tracks.append(prepared_track)

    prepared: dict[str, Any] = {
        "target": {"width": target_w, "height": target_h},
        "fit": fit,
        "crop": crop_rect,
        "duration": effective,
        "window": {"start": start, "duration": effective} if window_source is not None else None,
        "has_audio": has_audio,
        "style": style_norm,
        "captions": captions,
        "overlays": active_overlays,
        "sfx": sfx_norm,
        "active_tracks": active_tracks,
    }

    decisions: dict[str, Any] = {
        "frame": frame,
        "fit": fit,
        "target": {"width": target_w, "height": target_h},
        "crop": crop_rect,
        "clip": {"start": start, "duration": effective} if window_source is not None else None,
        "window_source": window_source or "input",
        "timeline": None,
        "style": None,
        "sfx": None,
        "audio": {
            "source": has_audio,
            "output": f"aac {media.AUDIO_BITRATE} {media.AUDIO_RATE} Hz stereo",
        },
        "poster_at": poster_at,
    }
    if timeline_data is not None:
        trim = timeline_data["trim"]
        decisions["timeline"] = {
            "file": timeline_path.name,
            "source_start_seconds": trim["source_start_seconds"],
            "source_end_seconds": trim["source_end_seconds"],
            "duration_seconds": trim["duration_seconds"],
            "cues": len(timeline_data["cues"]),
            "markers": len(timeline_data.get("markers") or []),
            "chapters": len(timeline_data.get("chapters") or []),
        }
    if style_norm is not None:
        used_keys = {item["key"] for item in captions}
        decisions["style"] = {
            "file": style_path.name,
            "captions": [
                {
                    "key": item["key"],
                    "kind": item["kind"],
                    "slug": item["slug"],
                    "raw_timestamp": item["raw_timestamp"],
                    "start": item["start"],
                    "end": item["end"],
                    "text": item["text"],
                    "flash": item["flash"] is not None,
                }
                for item in captions
            ],
            "unused_caption_keys": sorted(set(style_norm["captions"]) - used_keys),
            "overlays": [
                {
                    "file": overlay["file_raw"],
                    "at": overlay["at"],
                    "duration": overlay["duration"],
                    "width": overlay["width"],
                    "x": overlay["x"],
                    "y": overlay["y"],
                    "alpha": overlay["alpha"],
                }
                for overlay in active_overlays
            ],
            "skipped_overlays": skipped_overlays,
        }
    if sfx_norm is not None:
        decisions["sfx"] = {
            "file": sfx_path.name,
            "source_gain_db": sfx_norm["source_gain_db"],
            "tracks": [
                {
                    "file": track["file_raw"],
                    "at": track["at"],
                    "duration": track["duration"],
                    "gain_db": track["gain_db"],
                    "label": track["label"],
                }
                for track in active_tracks
            ],
            "skipped_tracks": skipped_tracks,
        }

    fd, tmp = media.sibling_temp(output_path, output_path.suffix)
    os.close(fd)
    graph_tmp: Path | None = None
    caption_tmp: list[Path] = []
    poster_tmp: Path | None = None
    try:
        caption_tmp = []
        for item in captions:
            cfd, cpath = media.sibling_temp(output_path, ".caption.txt")
            with os.fdopen(cfd, "w", encoding="utf-8") as handle:
                handle.write(item["text"])
            caption_tmp.append(cpath)
        graph = build_filtergraph(prepared, caption_tmp)
        gfd, graph_tmp = media.sibling_temp(output_path, ".filtergraph.txt")
        with os.fdopen(gfd, "w", encoding="utf-8") as handle:
            handle.write(graph)
        args = build_edit_args(prepared, input_path, tmp, graph_tmp, container)

        result = runner([ffmpeg, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            tail = _error_tail(result)
            detail = f": {tail}" if tail else ""
            raise media.MediaError(f"ffmpeg exited {result.returncode}{detail}", exit_code=1)

        out_info = media.probe(tmp, ffprobe, runner)
        size = tmp.stat().st_size
        plan_stub = {
            "expected": {
                "width": target_w,
                "height": target_h,
                "video_codec": "h264",
                "audio_codec": "aac",
                "duration": effective,
            },
            "decisions": {"kind": "video"},
        }
        checks = media._plan_checks(out_info, plan_stub)
        audio_out = media.audio_stream(out_info)
        checks.append({
            "name": "audio_stream",
            "ok": audio_out is not None,
            "detail": "audio stream present" if audio_out else "no audio stream",
        })
        sample_rate = audio_out.get("sample_rate") if audio_out else None
        channels = audio_out.get("channels") if audio_out else None
        checks.append({
            "name": "audio_sample_rate",
            "ok": sample_rate == int(media.AUDIO_RATE),
            "detail": f"{sample_rate} == {media.AUDIO_RATE} Hz",
        })
        checks.append({
            "name": "audio_channels",
            "ok": channels == 2,
            "detail": f"{channels} == 2 channels",
        })
        checks += media.verify_probe(out_info, platform, size, audio_only=False)
        if not all(check["ok"] for check in checks):
            return 1, {
                "kind": "media-edit",
                "schema_version": 1,
                "ok": False,
                "platform": platform["id"],
                "decisions": decisions,
                "checks": checks,
            }

        poster = None
        if poster_out_path is not None and poster_at is not None:
            pfd, poster_tmp = media.sibling_temp(poster_out_path, ".png")
            os.close(pfd)
            poster_args = [
                "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y",
                "-ss", _fmt(poster_at), "-i", str(tmp), "-map", "0:v:0",
                "-frames:v", "1", "-update", "1", "-f", "image2", "-c:v", "png", str(poster_tmp),
            ]
            pres = runner([ffmpeg, *poster_args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if pres.returncode != 0 or poster_tmp.stat().st_size == 0:
                raise media.MediaError(
                    f"poster extraction failed (ffmpeg exit {pres.returncode})", exit_code=1
                )
            pinfo = media.probe(poster_tmp, ffprobe, runner)
            pvideo = media.video_stream(pinfo)
            pdims = (pvideo["width"], pvideo["height"]) if pvideo else None
            want = (target_w, target_h)
            if pdims != want:
                raise media.MediaError(
                    f"poster dimensions {pdims} differ from output {want}", exit_code=1
                )
            poster = {
                "name": poster_out_path.name,
                "at": poster_at,
                "width": pdims[0],
                "height": pdims[1],
                "sha256": media.sha256_file(poster_tmp),
                "command": {
                    "program": Path(ffmpeg).name,
                    "args": media._relativize(
                        poster_args,
                        {str(tmp): output_path.name, str(poster_tmp): poster_out_path.name},
                    ),
                },
            }

        os.replace(tmp, output_path)
        if poster_tmp is not None:
            os.replace(poster_tmp, poster_out_path)
            poster_tmp = None

        replacements = {
            str(input_path): input_path.name,
            str(tmp): output_path.name,
            str(graph_tmp): "filtergraph.txt",
        }
        for overlay in active_overlays:
            replacements[str(overlay["file"])] = overlay["file"].name
        for track in active_tracks:
            replacements[str(track["file"])] = track["file"].name
        rel_args = media._relativize(args, replacements)
        manifest_graph = graph
        for i, path in enumerate(caption_tmp):
            replacement = f"caption-{i}.txt"
            for old in (str(path), _escape_filter_value(str(path))):
                manifest_graph = manifest_graph.replace(old, replacement)

        manifest: dict[str, Any] = {
            "kind": "media-edit",
            "schema_version": 1,
            "command": {
                "program": Path(ffmpeg).name,
                "argv": rel_args,
                "args": rel_args,
                "filtergraph": manifest_graph,
            },
            "input": {
                "name": input_path.name,
                "sha256": media.sha256_file(input_path),
                "probe": info,
            },
            "output": {
                "name": output_path.name,
                "sha256": media.sha256_file(output_path),
                "probe": out_info,
            },
            "platform": platform["id"],
            "decisions": decisions,
            "checks": checks,
            "ffmpeg_version": media.ffmpeg_version(ffmpeg, runner),
            "evidence": "empirically_tested",
        }
        if poster is not None:
            manifest["poster"] = poster
        media.write_json_atomic(media.manifest_path(output_path), manifest)
        return 0, manifest
    finally:
        tmp.unlink(missing_ok=True)
        if graph_tmp is not None:
            graph_tmp.unlink(missing_ok=True)
        for path in caption_tmp:
            path.unlink(missing_ok=True)
        if poster_tmp is not None:
            poster_tmp.unlink(missing_ok=True)
