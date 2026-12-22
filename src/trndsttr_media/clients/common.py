"""Shared result envelope, validation and platform tables for upload clients.

Every upload command prints one JSON object whose root is always
``{"success": bool, "code": str, "message": str, ...}``. Transport replies
(WebBridge daemon envelopes, agent-browser JSON, adb output) are nested under
their own keys and never merged into the root, so a daemon ``ok:true`` cannot be
mistaken for a completed upload.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ..platforms import load_platform

# Exit codes shared by every upload subcommand.
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_INVALID = 2
EXIT_STOPPED = 3  # operator_required / selector_required / unavailable gates

STOP_CODES = frozenset({
    "already_handed_off", "ledger_unavailable", "reconcile_required", "upload_in_progress",
    "disclosure_unacknowledged",
    "operator_required", "selector_required", "still_processing", "unavailable",
    "auth_failed", "insufficient_scope", "rate_limited", "quota_exceeded",
})

PLATFORMS = ("youtube", "vimeo", "tiktok", "x", "pornhub", "spotify", "instagram", "facebook", "linkedin",
             "bluesky", "mastodon", "telegram", "dailymotion", "peertube")

# Official browser entry points. ``None`` means no exact upload route was
# verified; the operator must pass --entry-url explicitly.
ENTRY_URLS: dict[str, str | None] = {
    "youtube": "https://studio.youtube.com/",
    "vimeo": "https://vimeo.com/upload",
    "tiktok": "https://www.tiktok.com/tiktokstudio/upload",
    "x": "https://x.com/compose/post",
    "pornhub": None,
    # No upload input: this is Spotify's distributor/label onboarding console.
    "spotify": "https://artists.spotify.com/providers",
    # Published through their APIs; no browser upload route has been verified.
    **dict.fromkeys(("instagram", "facebook", "linkedin", "bluesky", "mastodon", "telegram", "dailymotion",
                     "peertube")),
}

# Hosts an entry URL (and the page it lands on) may live on, per platform.
ALLOWED_HOSTS: dict[str, frozenset[str]] = {
    "youtube": frozenset({"studio.youtube.com", "www.youtube.com", "youtube.com"}),
    "vimeo": frozenset({"vimeo.com", "www.vimeo.com"}),
    "tiktok": frozenset({"www.tiktok.com", "tiktok.com"}),
    "x": frozenset({"x.com", "twitter.com"}),
    "pornhub": frozenset({"www.pornhub.com", "pornhub.com"}),
    "spotify": frozenset({"artists.spotify.com"}),
    "instagram": frozenset({"www.instagram.com", "instagram.com"}),
    "facebook": frozenset({"www.facebook.com", "facebook.com", "business.facebook.com"}),
    "linkedin": frozenset({"www.linkedin.com", "linkedin.com"}),
    "bluesky": frozenset({"bsky.app"}),
    "telegram": frozenset({"t.me", "web.telegram.org"}),
    "dailymotion": frozenset({"www.dailymotion.com", "dailymotion.com", "studio.dailymotion.com"}),
    # Anyone can run a server, so there is no fixed host to trust.
    "mastodon": frozenset(),
    "peertube": frozenset(),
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
            ways = [] if platform == "pornhub" else ["use the api surface"]
            if ALLOWED_HOSTS[platform]:
                ways.append(f"pass --entry-url with an https URL on {', '.join(sorted(ALLOWED_HOSTS[platform]))}")
            raise UploadError("operator_required", f"no verified upload URL for {platform}; {' or '.join(ways)}",
                              docs=FALLBACKS_DOC)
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


def _nested_payload(field: str, value: Any) -> dict[str, Any]:
    """Nest a dotted native field into an API body fragment."""
    payload: Any = value
    for part in reversed(field.split(".")):
        payload = {part: payload}
    return payload


def _disclosure_step(platform: str, surface: str, field: str | None, value: Any) -> str:
    """The operator's imperative step: the actual control or the manual disclosure route."""
    if surface == "none":
        return ("No synthetic-media field is declared; describe the AI-generated content in the description "
                "or caption and confirm it in the upload form before publishing.")
    rendered = json.dumps(value, ensure_ascii=False)
    if platform == "youtube":
        return ("In YouTube Studio, open Attributes and set 'AI use' to 'Yes' (Altered or synthetic content) "
                f"before publishing. The Data API upload sends {field} when --synthetic-media is passed; "
                "browser handoffs leave the Studio control to the operator. See "
                "https://support.google.com/youtube/answer/14328491")
    if platform == "vimeo":
        return (f"In Vimeo video settings open Content and tick '{field}', then choose Audio and/or Visuals; "
                "the API cannot set it, so confirm before publishing.")
    if platform == "tiktok":
        return (f"A direct post through the API sends {field}={rendered}. For an inbox draft or a browser handoff, "
                "turn on More options > AI-generated content in the TikTok app before publishing.")
    if platform == "x":
        return (f"The API upload sends {field}={rendered}. A browser handoff has no documented toggle, so disclose "
                "AI use in the post text there and verify it before publishing.")
    if platform == "pornhub":
        return (f"In the Pornhub upload form find '{field}' and select the option for {rendered}; the exact "
                "label is unpublished, so verify it before publishing.")
    if surface == "api":
        return f"The API upload sends {field}={rendered}; verify the label on the published post."
    return f"Set '{field}' to {rendered} in the platform UI and verify it before publishing."


def build_disclosure(
    metadata: dict[str, Any],
    platform: str | None,
    acknowledged: bool,
) -> dict[str, Any] | None:
    """Validate a metadata file's ``synthetic_media`` section for an upload result.

    None means no declaration. A declared section is checked against the platform profile;
    its field/value are never trusted as-is. Callers gate ``--execute`` on ``acknowledged``.
    """
    if "kind" in metadata and metadata["kind"] != "media-metadata":
        raise UploadError("invalid_arguments", "metadata kind must be 'media-metadata'")
    section = metadata.get("synthetic_media")
    if section is None:
        return None
    if not isinstance(section, dict):
        raise UploadError("invalid_arguments", "metadata synthetic_media must be an object or null")
    declared = section.get("declared")
    if not isinstance(declared, bool):
        raise UploadError("invalid_arguments", "metadata synthetic_media.declared must be true or false")
    if not declared:
        return None

    platform_id = metadata.get("platform", platform)
    if (not isinstance(platform_id, str) or platform_id not in PLATFORMS
            or platform not in (None, platform_id)):
        raise UploadError("invalid_arguments", "declared synthetic media needs a known, matching platform")

    api_payload = None
    if section.get("surface") == "none":
        if section.get("field") is not None or section.get("value") is not None:
            raise UploadError("invalid_arguments", "synthetic_media surface 'none' requires null field and value")
        surface, field, value = "none", None, None
    else:
        try:
            disclosure = load_platform(platform_id)["generation"]["disclosure"]
        except (KeyError, ValueError, OSError):
            raise UploadError(
                "invalid_arguments", f"cannot load the {platform_id} disclosure profile"
            ) from None
        surface, field, value = disclosure["surface"], disclosure["field"], disclosure["value"]
        if (section.get("surface") != surface or section.get("field") != field
                or section.get("value") != value or type(section.get("value")) is not type(value)):
            raise UploadError(
                "invalid_arguments", f"metadata synthetic_media does not match the {platform_id} disclosure profile"
            )
        if surface == "api":
            api_payload = _nested_payload(field, value)

    evidence: dict[str, Any] = {
        "declared": True,
        "platform": platform_id,
        "surface": surface,
        "field": field,
        "value": value,
        "operator_step": _disclosure_step(platform_id, surface, field, value),
        "acknowledged": acknowledged,
        "evidence": "operator_required",
    }
    if api_payload is not None:
        evidence["planned_api_payload"] = api_payload
    if platform_id == "youtube" and surface != "none":
        evidence["control_evidence"] = "documented"
    return evidence
