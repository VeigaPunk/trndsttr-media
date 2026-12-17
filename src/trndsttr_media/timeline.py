"""Deterministic parser for the compact lunar timestamp script grammar.

Grammar (whitespace-tokenized):
- A timestamp token is either a compact 3-4 digit ``[M]M:SS`` token
  (leading 1-2 digits = minutes, final 2 digits = seconds 00-59) or an
  explicit colon time matching :func:`media.chapter_seconds` (``MM:SS`` or
  ``HH:MM:SS``). Compact 4-digit tokens are NEVER hours: ``1510`` = 15:10.
- Every timestamp opens a span; all non-timestamp tokens until the next
  timestamp are its label words (joined by single spaces, spelling kept).
- An interior span with zero label words is an unlabeled marker.
- A final timestamp with zero label words is the terminal end sentinel.
- First timestamp = trim start; terminal sentinel (or ``clip_end``) = trim end.
- Cue/marker relative seconds are source seconds minus trim start.
"""

from __future__ import annotations

import math
import re
from typing import Any

from . import media
from .music import slugify

_EXPLICIT_TIME_RE = re.compile(r"^(?:([0-9]{1,2}):)?([0-9]{1,2}):([0-9]{2})$")
_COMPACT_TIME_RE = re.compile(r"^[0-9]{3,4}$")


class ScriptGrammarError(media.MediaError):
    """Grammar/validation failure with a stable code and token location (exit 2)."""

    def __init__(self, code: str, message: str, *, token: str | None = None,
                 token_index: int | None = None) -> None:
        self.code = code
        self.token = token
        self.token_index = token_index
        location = ""
        if token_index is not None:
            location = f" at token {token_index} ({token!r})"
        super().__init__(f"[{code}] {message}{location}", exit_code=2)


def format_time(seconds: int) -> str:
    """Format nonnegative seconds as MM:SS, or HH:MM:SS once the value reaches an hour."""
    hours, rem = divmod(int(seconds), 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _ascii_digits(text: str) -> bool:
    return bool(text) and all("0" <= ch <= "9" for ch in text)


def _parse_token(token: str, index: int) -> int | None:
    """Return seconds for a timestamp token, None for a label word."""
    # Explicit colon time: numeric/colon-only tokens must match the time grammar.
    if ":" in token and all(("0" <= ch <= "9") or ch == ":" for ch in token):
        if not _EXPLICIT_TIME_RE.match(token):
            raise ScriptGrammarError(
                "invalid_timestamp",
                "expected MM:SS or HH:MM:SS with 2-digit seconds",
                token=token, token_index=index,
            )
        try:
            return media.chapter_seconds(token)
        except media.MediaError:
            raise ScriptGrammarError(
                "invalid_timestamp", "minutes/seconds out of range",
                token=token, token_index=index,
            ) from None

    if _ascii_digits(token):
        if _COMPACT_TIME_RE.match(token):
            minutes, seconds = int(token[:-2]), int(token[-2:])
            if seconds >= 60:
                raise ScriptGrammarError(
                    "invalid_timestamp", "compact timestamp seconds must be 00-59",
                    token=token, token_index=index,
                )
            return minutes * 60 + seconds
        if len(token) >= 3:
            # All-digit 3-4 digit tokens are reserved timestamps; 5+ digits are
            # rejected rather than silently becoming label text.
            raise ScriptGrammarError(
                "invalid_timestamp",
                "numeric time token must be 3-4 compact digits or explicit colon time",
                token=token, token_index=index,
            )
        # 1-2 digit numeric tokens are ordinary label words.
        return None

    return None


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_script(
    text: Any,
    *,
    clip_end: int | None = None,
    include_unlabeled_chapters: bool = False,
    strict: bool = True,
) -> dict[str, Any]:
    """Parse a lunar script string into a deterministic ``media-timeline`` manifest.

    ``clip_end`` closes the final cue when no terminal sentinel timestamp is
    present (and must equal the sentinel when both exist). With ``strict=True``
    (default), an unclosed script raises ``missing_end_boundary``.
    """
    if not isinstance(text, str):
        raise ScriptGrammarError("invalid_input", "script must be a string")
    tokens = text.split()
    if not tokens:
        raise ScriptGrammarError("empty_script", "script is empty")

    first_seconds = _parse_token(tokens[0], 0)
    if first_seconds is None:
        raise ScriptGrammarError(
            "text_before_first_timestamp", "script must start with a timestamp",
            token=tokens[0], token_index=0,
        )

    events: list[dict[str, Any]] = []
    previous: int | None = None
    for index, token in enumerate(tokens):
        seconds = _parse_token(token, index)
        if seconds is not None:
            if previous is not None and seconds <= previous:
                kind = "duplicate" if seconds == previous else "decreasing"
                raise ScriptGrammarError(
                    "non_increasing_timestamp",
                    f"timestamps must strictly increase; {kind} timestamp",
                    token=token, token_index=index,
                )
            events.append({"raw": token, "seconds": seconds, "words": []})
            previous = seconds
        else:
            events[-1]["words"].append(token)

    # Terminal timestamp with no following words is the end sentinel.
    end_event: dict[str, Any] | None = None
    if not events[-1]["words"]:
        end_event = events.pop()
    if not events:
        raise ScriptGrammarError("no_labeled_cues", "script contains no labeled cue")

    if clip_end is not None:
        if not _is_int(clip_end) or clip_end < 0:
            raise ScriptGrammarError("invalid_clip_end", "clip_end must be a non-negative integer")
        if end_event is not None and clip_end != end_event["seconds"]:
            raise ScriptGrammarError(
                "invalid_clip_end",
                f"clip_end {clip_end}s conflicts with terminal sentinel "
                f"{end_event['raw']!r} ({end_event['seconds']}s)",
            )

    if end_event is not None:
        trim_end: int | None = end_event["seconds"]
    elif clip_end is not None:
        last_seconds = events[-1]["seconds"]
        if clip_end <= last_seconds:
            raise ScriptGrammarError(
                "invalid_clip_end",
                f"clip_end {clip_end}s must be after last timestamp {last_seconds}s",
            )
        trim_end = clip_end
    elif strict:
        raise ScriptGrammarError(
            "missing_end_boundary",
            "script needs a terminal empty-label timestamp or explicit clip_end",
        )
    else:
        trim_end = None

    trim_start = events[0]["seconds"]

    # Classify spans and assign unique normalized slugs in chronological order.
    spans: list[dict[str, Any]] = []
    used_slugs: set[str] = set()
    cue_count = marker_count = 0
    for i, event in enumerate(events):
        start = event["seconds"]
        end = events[i + 1]["seconds"] if i + 1 < len(events) else trim_end
        raw = event["raw"]
        label = " ".join(event["words"])
        is_cue = bool(label)
        if is_cue:
            base = slugify(label) or f"cue-{raw}"
        else:
            base = f"unlabeled-{raw}"
        slug = base
        suffix = 2
        while slug in used_slugs:
            slug = f"{base}-{suffix}"
            suffix += 1
        used_slugs.add(slug)

        span: dict[str, Any] = {
            "index": cue_count if is_cue else marker_count,
            "timestamp_index": i,
            "raw_timestamp": raw,
            "source_time": format_time(start),
            "source_seconds": start,
            "relative_time": format_time(start - trim_start),
            "relative_seconds": start - trim_start,
            "end_source_seconds": end,
            "end_relative_seconds": None if end is None else end - trim_start,
            "duration_seconds": None if end is None else end - start,
            "slug": slug,
        }
        if is_cue:
            span["label"] = label
            cue_count += 1
            event["role"] = "cue"
        else:
            span["reason"] = "unlabeled"
            marker_count += 1
            event["role"] = "unlabeled"
        spans.append(span)
    if end_event is not None:
        end_event["role"] = "end"

    cues = [s for s in spans if "label" in s]
    markers = [s for s in spans if "reason" in s]
    if not cues:
        raise ScriptGrammarError("no_labeled_cues", "script contains no labeled cue")

    # Timestamp inventory includes the end sentinel for traceability.
    all_events = list(events)
    if end_event is not None:
        all_events.append(end_event)
    timestamps = []
    for idx, event in enumerate(all_events):
        timestamps.append({
            "index": idx,
            "raw": event["raw"],
            "source_time": format_time(event["seconds"]),
            "source_seconds": event["seconds"],
            "relative_time": format_time(event["seconds"] - trim_start),
            "relative_seconds": event["seconds"] - trim_start,
            "role": event["role"],
        })

    chapters: list[dict[str, str]] = []
    for span in spans:
        if "label" in span:
            chapters.append({"time": span["relative_time"], "title": span["label"]})
        elif include_unlabeled_chapters:
            chapters.append({
                "time": span["relative_time"],
                "title": f"Untitled {span['relative_time']}",
            })
    if chapters[0]["time"] != "00:00":
        raise ScriptGrammarError(
            "chapters_must_start_at_zero",
            f"first chapter starts at {chapters[0]['time']}; media chapters must start at 00:00 "
            "(use include_unlabeled_chapters=True if the start is an unlabeled marker)",
        )

    trim = {
        "source_start_seconds": trim_start,
        "source_end_seconds": trim_end,
        "duration_seconds": None if trim_end is None else trim_end - trim_start,
        "source_start_time": format_time(trim_start),
        "source_end_time": None if trim_end is None else format_time(trim_end),
        "duration_time": None if trim_end is None else format_time(trim_end - trim_start),
    }
    duration = trim["duration_seconds"]
    validated_chapters = media.validate_chapters(chapters, duration)
    checks = [
        {
            "name": "trim",
            "ok": True,
            "detail": (
                f"source {trim['source_start_time']}..{trim['source_end_time']} = "
                f"{trim['duration_time']} ({duration}s)"
                if duration is not None else
                f"source {trim['source_start_time']}..open (non-strict)"
            ),
        },
        {
            "name": "chapters",
            "ok": True,
            "detail": (
                f"{len(validated_chapters)} chapters start at 00:00 and strictly increase "
                f"(last {chapters[-1]['time']})"
            ),
        },
    ]

    return {
        "kind": "media-timeline",
        "schema_version": 1,
        "source": " ".join(tokens),
        "trim": trim,
        "timestamps": timestamps,
        "cues": cues,
        "markers": markers,
        "chapters": chapters,
        "checks": checks,
    }


# --------------------------------------------------------------------------- timeline validation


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


def _span_end(item: dict[str, Any], start: float, label: str) -> float:
    if item.get("end_relative_seconds") is not None:
        end = _number(item["end_relative_seconds"], f"{label}.end_relative_seconds", minimum=0)
    elif item.get("duration_seconds") is not None:
        duration = _number(item["duration_seconds"], f"{label}.duration_seconds",
                           minimum=0, strict_minimum=True)
        end = start + duration
    else:
        raise media.MediaError(f"{label} needs end_relative_seconds or duration_seconds")
    if end <= start:
        raise media.MediaError(f"{label} end {end:g}s must be after start {start:g}s")
    return end


def validate_timeline(data: Any) -> dict[str, Any]:
    """Validate a ``media-timeline`` manifest for edit (fail closed, exit 2)."""
    if not isinstance(data, dict):
        raise media.MediaError("timeline must be a JSON object")
    if data.get("kind") != "media-timeline":
        raise media.MediaError(f"timeline kind must be 'media-timeline', got {data.get('kind')!r}")
    if data.get("schema_version") != 1:
        raise media.MediaError(f"timeline schema_version must be 1, got {data.get('schema_version')!r}")
    trim = data.get("trim")
    if not isinstance(trim, dict):
        raise media.MediaError("timeline.trim must be an object")
    start = _number(trim.get("source_start_seconds"), "timeline.trim.source_start_seconds", minimum=0)
    end = _number(trim.get("source_end_seconds"), "timeline.trim.source_end_seconds", minimum=0)
    duration = _number(trim.get("duration_seconds"), "timeline.trim.duration_seconds",
                       minimum=0, strict_minimum=True)
    if end < start or abs((end - start) - duration) > 1e-6:
        raise media.MediaError(
            f"timeline.trim is inconsistent: end {end:g} - start {start:g} != duration {duration:g}"
        )

    cues = data.get("cues")
    if not isinstance(cues, list) or not cues:
        raise media.MediaError("timeline.cues must be a non-empty list")
    seen_slugs: set[str] = set()
    previous = -1.0
    for i, cue in enumerate(cues):
        label = f"timeline.cues[{i}]"
        if not isinstance(cue, dict):
            raise media.MediaError(f"{label} must be an object")
        slug = cue.get("slug")
        if not isinstance(slug, str) or not slug.strip():
            raise media.MediaError(f"{label}.slug must be a non-empty string")
        if slug in seen_slugs:
            raise media.MediaError(f"{label}.slug {slug!r} is duplicated")
        seen_slugs.add(slug)
        raw = cue.get("raw_timestamp")
        if not isinstance(raw, str) or not raw:
            raise media.MediaError(f"{label}.raw_timestamp must be a non-empty string")
        cue_start = _number(cue.get("relative_seconds"), f"{label}.relative_seconds", minimum=0)
        if cue_start <= previous:
            raise media.MediaError(f"{label}.relative_seconds must strictly increase")
        previous = cue_start
        cue_end = _span_end(cue, cue_start, label)
        if cue_end > duration + 1e-6:
            raise media.MediaError(f"{label} ends at {cue_end:g}s beyond timeline duration {duration:g}s")
        label_text = cue.get("label")
        if label_text is not None and not isinstance(label_text, str):
            raise media.MediaError(f"{label}.label must be a string")

    markers = data.get("markers", [])
    if not isinstance(markers, list):
        raise media.MediaError("timeline.markers must be a list")
    for i, marker in enumerate(markers):
        label = f"timeline.markers[{i}]"
        if not isinstance(marker, dict):
            raise media.MediaError(f"{label} must be an object")
        raw = marker.get("raw_timestamp")
        if not isinstance(raw, str) or not raw:
            raise media.MediaError(f"{label}.raw_timestamp must be a non-empty string")
        marker_start = _number(marker.get("relative_seconds"), f"{label}.relative_seconds", minimum=0)
        marker_end = _span_end(marker, marker_start, label)
        if marker_end > duration + 1e-6:
            raise media.MediaError(f"{label} ends at {marker_end:g}s beyond timeline duration {duration:g}s")

    timestamps = data.get("timestamps", [])
    if not isinstance(timestamps, list):
        raise media.MediaError("timeline.timestamps must be a list")
    for i, stamp in enumerate(timestamps):
        label = f"timeline.timestamps[{i}]"
        if not isinstance(stamp, dict):
            raise media.MediaError(f"{label} must be an object")
        raw = stamp.get("raw")
        if not isinstance(raw, str) or not raw:
            raise media.MediaError(f"{label}.raw must be a non-empty string")
        _number(stamp.get("relative_seconds"), f"{label}.relative_seconds", minimum=0)

    if "chapters" not in data:
        raise media.MediaError("timeline.chapters is required")
    try:
        media.validate_chapters(data["chapters"], duration)
    except media.MediaError as exc:
        raise media.MediaError(f"timeline.chapters: {exc}") from None
    return data
