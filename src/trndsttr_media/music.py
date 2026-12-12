"""Music-release catalog helpers: tags, filename titles, slugs, identifiers, loudness.

Everything here is stdlib-only. FFprobe is reached through the injected ``runner``
boundary, exactly like :mod:`trndsttr_media.media`.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

from .media import MediaError, run_argv

AUDIO_SUFFIXES = frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})

_ISRC = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}\d{7}$")
_UPC = re.compile(r"^\d{12,13}$")
_SLUG_SEPARATORS = re.compile(r"[^a-z0-9]+")
_SPACES = re.compile(r"\s+")


def read_tags(path: Path | str, *, ffprobe: str = "ffprobe", runner: Any = run_argv) -> dict[str, str]:
    """Format-level tags from ffprobe with lowercased keys; an untagged file yields ``{}``."""
    path = Path(path)
    if not path.is_file():
        raise MediaError(f"input not found: {path}")
    argv = [ffprobe, "-v", "error", "-show_entries", "format_tags", "-of", "json", str(path)]
    result = runner(argv, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or "").strip() or f"exit {result.returncode}"
        raise MediaError(f"ffprobe failed on {path.name}: {detail}", exit_code=1)
    try:
        raw = json.loads(result.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise MediaError(f"ffprobe returned invalid JSON: {exc}", exit_code=1) from None
    fmt = raw.get("format") if isinstance(raw, dict) else None
    tags = fmt.get("tags") if isinstance(fmt, dict) else None
    if not isinstance(tags, dict):
        return {}
    return {
        key.strip().lower(): value.strip()
        for key, value in tags.items()
        if isinstance(key, str) and isinstance(value, str) and value.strip()
    }


def title_from_filename(path: Path | str) -> str:
    """Human title from a file stem: separators become spaces, spacing collapses, case is kept."""
    text = Path(path).stem.replace("_", " ").replace("-", " ")
    return _SPACES.sub(" ", text).strip()


def slugify(text: str) -> str:
    """ASCII lowercase ``[a-z0-9-]`` slug; non-ASCII text can slugify to an empty string."""
    if not isinstance(text, str):
        raise MediaError("title must be a string")
    folded = unicodedata.normalize("NFKD", text)
    ascii_text = folded.encode("ascii", "ignore").decode("ascii").lower()
    return _SLUG_SEPARATORS.sub("-", ascii_text).strip("-")


def isrc_valid(value: str) -> bool:
    """ISRC: two uppercase letters, three uppercase alphanumerics and seven digits."""
    return isinstance(value, str) and _ISRC.fullmatch(value) is not None


def upc_valid(value: str) -> bool:
    """UPC-A (12 digits) or EAN-13 (13 digits) with a correct GS1 mod-10 check digit."""
    if not isinstance(value, str) or _UPC.fullmatch(value) is None:
        return False
    body, check = value[:-1], int(value[-1])
    total = sum(int(digit) * (3 if index % 2 == 0 else 1) for index, digit in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def loudness_filter(lufs: float = -14.0, true_peak: float = -1.0, lra: float = 11.0) -> str:
    """FFmpeg ``loudnorm`` audio filter for one-pass EBU R128 normalization."""
    parts = []
    for name, value in (("I", lufs), ("TP", true_peak), ("LRA", lra)):
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise MediaError(f"loudness {name} must be a number, got {value!r}") from None
        if not math.isfinite(number):
            raise MediaError(f"loudness {name} must be finite, got {value!r}")
        parts.append(f"{name}={number:g}")
    return "loudnorm=" + ":".join(parts)
