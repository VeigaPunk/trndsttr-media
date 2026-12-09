"""Shared result envelope, validation and platform tables for upload clients.

Every upload command prints one JSON object whose root is always
``{"success": bool, "code": str, "message": str, ...}``. Transport replies
(WebBridge daemon envelopes, agent-browser JSON, adb output) are nested under
their own keys and never merged into the root, so a daemon ``ok:true`` cannot be
mistaken for a completed upload.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

# Exit codes shared by every upload subcommand.
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_INVALID = 2
EXIT_STOPPED = 3  # operator_required / selector_required / unavailable gates

STOP_CODES = frozenset({
    "operator_required", "selector_required", "unavailable",
    "auth_failed", "insufficient_scope", "rate_limited", "quota_exceeded",
})

PLATFORMS = ("youtube", "vimeo", "tiktok", "x", "pornhub")

# Official browser entry points. ``None`` means no exact upload route was
# verified; the operator must pass --entry-url explicitly.
ENTRY_URLS: dict[str, str | None] = {
    "youtube": "https://studio.youtube.com/",
    "vimeo": "https://vimeo.com/upload",
    "tiktok": "https://www.tiktok.com/tiktokstudio/upload",
    "x": "https://x.com/compose/post",
    "pornhub": None,
}

# Hosts an entry URL (and the page it lands on) may live on, per platform.
ALLOWED_HOSTS: dict[str, frozenset[str]] = {
    "youtube": frozenset({"studio.youtube.com", "www.youtube.com", "youtube.com"}),
    "vimeo": frozenset({"vimeo.com", "www.vimeo.com"}),
    "tiktok": frozenset({"www.tiktok.com", "tiktok.com"}),
    "x": frozenset({"x.com", "twitter.com"}),
    "pornhub": frozenset({"www.pornhub.com", "pornhub.com"}),
}

FALLBACKS_DOC = "docs/FALLBACKS.md"


class UploadError(Exception):
    """A gated or failed step with a stable machine code and safe message."""

    def __init__(self, code: str, message: str, **details: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details

    def result(self) -> dict[str, Any]:
        return failure(self.code, self.message, **self.details)


def success(code: str, message: str, **fields: Any) -> dict[str, Any]:
    return {"success": True, "code": code, "message": message, **fields}


def failure(code: str, message: str, **fields: Any) -> dict[str, Any]:
    return {"success": False, "code": code, "message": message, **fields}


def exit_code_for(result: dict[str, Any]) -> int:
    if result.get("success"):
        return EXIT_OK
    code = result.get("code")
    if code == "invalid_arguments":
        return EXIT_INVALID
    if code in STOP_CODES:
        return EXIT_STOPPED
    return EXIT_FAILED


@dataclass(frozen=True)
class MediaFile:
    path: Path
    size: int

    @property
    def name(self) -> str:
        return self.path.name


def media_file(raw: str | None) -> MediaFile:
    """Resolve a local regular file. URIs and remote paths are rejected."""
    if not raw:
        raise UploadError("invalid_arguments", "--file is required")
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", raw):
        raise UploadError("invalid_arguments", "--file must be a local path, not a URI")
    path = Path(raw).expanduser().resolve()
    if not path.is_file():
        raise UploadError("invalid_arguments", "--file does not name a regular file", file=raw)
    size = path.stat().st_size
    if size <= 0:
        raise UploadError("invalid_arguments", "--file is empty", file=raw)
    if not os.access(path, os.R_OK):
        raise UploadError("invalid_arguments", "--file is not readable", file=raw)
    return MediaFile(path=path, size=size)


def require_confirmation(execute: bool, yes: bool) -> bool:
    """Return True for a live run; raise if only one of the two flags is set."""
    if execute and not yes:
        raise UploadError("invalid_arguments", "--execute requires --yes to confirm the live step")
    if yes and not execute:
        raise UploadError("invalid_arguments", "--yes is only meaningful together with --execute")
    return execute


def entry_url(platform: str, override: str | None) -> str:
    """Return the official entry URL, validating any override against the host map."""
    if override is None:
        url = ENTRY_URLS[platform]
        if url is None:
            raise UploadError(
                "operator_required",
                f"no verified upload URL for {platform}; pass --entry-url with an https URL on "
                + ", ".join(sorted(ALLOWED_HOSTS[platform])),
                docs=FALLBACKS_DOC,
            )
        return url
    parts = urlsplit(override)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS[platform]:
        raise UploadError(
            "invalid_arguments",
            f"--entry-url must be https on one of: {', '.join(sorted(ALLOWED_HOSTS[platform]))}",
        )
    return override


def host_allowed(platform: str, url: str | None) -> bool:
    if not url:
        return False
    parts = urlsplit(url)
    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS[platform]


def safe_host(url: str | None) -> str | None:
    """Host only: page URLs can carry session tokens in their query."""
    return urlsplit(url).hostname if url else None


def bounded_text(value: Any, limit: int = 400) -> str:
    text = str(value)
    return text if len(text) <= limit else text[:limit] + "…"
