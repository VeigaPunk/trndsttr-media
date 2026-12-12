"""Operator handoff to music distributors (no API, no credentials).

Spotify ingests audio only through distributors and labels: its public artist
surface exposes no audio-upload API. Source:
https://support.spotify.com/us/artists/article/getting-music-on-spotify
(accessed 2026-12-12).

This module therefore models the *operator handoff*, not an API. It names the
official distributor portals, the fields the operator must supply in each web
dashboard, and echoes the local ``release.json`` produced by ``media release``.
It never contacts a network, never reads tokens or secrets, and never claims a
delivery: :func:`handoff` always returns the shared envelope with
``code="operator_required"`` (exit code 3).

Portal roots (accessed 2026-12-12, https and official host confirmed by a direct
request from this workstation; DistroKid answers 403 to non-browser clients but
is the official https site). Provider pricing, review times and catalog terms are
deliberately absent: they change and are not modeled here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .common import UploadError, failure

INGESTION_DOC = "https://support.spotify.com/us/artists/article/getting-music-on-spotify"
SOURCE_ACCESSED = "2026-12-12"

# Fields every distributor dashboard asks the operator for. ISRC and UPC are
# optional because the distributor can assign them when the operator has none.
REQUIRED_FIELDS = (
    "artist",
    "title",
    "cover",
    "audio",
    "explicit",
    "language",
    "genre",
    "release_date",
    "territory",
    "rights",
)
OPTIONAL_FIELDS = ("isrc", "upc")

NOTE = (
    "Delivery happens by hand in the signed-in web dashboard; this module models no "
    "distributor API and sends nothing."
)

PROVIDERS: dict[str, dict[str, str]] = {
    "cdbaby": {
        "id": "cdbaby",
        "name": "CD Baby",
        "portal": "https://cdbaby.com/",
        "handoff": "web",
        "note": NOTE,
    },
    "distrokid": {
        "id": "distrokid",
        "name": "DistroKid",
        "portal": "https://distrokid.com/",
        "handoff": "web",
        "note": NOTE,
    },
    "routenote": {
        "id": "routenote",
        "name": "RouteNote",
        "portal": "https://routenote.com/",
        "handoff": "web",
        "note": NOTE,
    },
    "tunecore": {
        "id": "tunecore",
        "name": "TuneCore",
        "portal": "https://www.tunecore.com/",
        "handoff": "web",
        "note": NOTE,
    },
}


def providers() -> list[dict[str, str]]:
    """Return the known distributors, sorted by id, as fresh dicts."""
    return [dict(PROVIDERS[key]) for key in sorted(PROVIDERS)]


def validate_provider(provider: str) -> dict[str, str]:
    """Return the entry for a known provider id; raise ``invalid_arguments`` otherwise."""
    if not isinstance(provider, str) or not provider:
        raise UploadError(
            "invalid_arguments",
            "provider is required",
            providers=sorted(PROVIDERS),
        )
    entry = PROVIDERS.get(provider)
    if entry is None:
        raise UploadError(
            "invalid_arguments",
            f"unknown distributor provider: {provider}",
            providers=sorted(PROVIDERS),
        )
    return dict(entry)


def _package_echo(package: str | Path | None) -> dict[str, Any]:
    """Read a release report and echo only its path, platform and track count."""
    if package is None or (isinstance(package, str) and not package.strip()):
        raise UploadError("invalid_arguments", "package is required: a release.json or its directory")
    if not isinstance(package, (str, Path)):
        raise UploadError("invalid_arguments", "package must be a path to a release.json or its directory")
    path = Path(package).expanduser()
    if path.is_dir():
        path = path / "release.json"
    if not path.is_file():
        raise UploadError("invalid_arguments", f"release report not found: {path}", package=str(package))
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise UploadError(
            "invalid_arguments",
            f"cannot read release report {path}: {exc.strerror or exc}",
        ) from None
    except json.JSONDecodeError as exc:
        raise UploadError("invalid_arguments", f"release report is not valid JSON: {exc}") from None
    if not isinstance(report, dict) or report.get("kind") != "media-release":
        raise UploadError("invalid_arguments", "release report kind must be 'media-release'")
    if report.get("schema_version") != 1:
        raise UploadError("invalid_arguments", "release report schema_version must be 1")
    platform_id = report.get("platform")
    if not isinstance(platform_id, str) or not platform_id:
        raise UploadError("invalid_arguments", "release report needs a platform id")
    tracks = report.get("tracks")
    if not isinstance(tracks, list):
        raise UploadError("invalid_arguments", "release report needs a tracks list")
    return {"path": str(path.resolve()), "platform": platform_id, "tracks": len(tracks)}


def handoff(provider: str, package: str | Path | None = None) -> dict[str, Any]:
    """Return the operator handoff envelope for delivering a release package.

    Always ``operator_required``: no distributor ingest API is modeled, so the
    operator signs in at the provider's official portal and delivers by hand.
    """
    entry = validate_provider(provider)
    echo = _package_echo(package)
    message = (
        f"{entry['name']} delivery is an operator handoff: sign in at {entry['portal']} and "
        "upload the release package by hand; Spotify ingests audio only through distributors "
        "and labels, and this tool contacts no distributor."
    )
    return failure(
        "operator_required",
        message,
        provider=entry["id"],
        provider_name=entry["name"],
        portal=entry["portal"],
        required_fields=list(REQUIRED_FIELDS),
        optional_fields=list(OPTIONAL_FIELDS),
        package=echo,
        docs=INGESTION_DOC,
        evidence="operator_required",
    )
