"""Publish ledger: the local memory that makes an upload safe to repeat.

One entry per ``platform / account / sha256`` of the exact bytes sent. Before a live
step the uploader asks the ledger what already happened to those bytes:

====================  ==========================================================
``creating``          the create request went out and no answer came back, so a remote
                      object may exist; ask the platform if it can tell, else stop
                      until the operator looks
``partial``           a resumable session is open; continue it instead of starting over
``uploaded``          the platform acknowledged every byte; never send them again
``handed_off``        a browser or app holds the file; the outcome is unknown here
``published``         a public URL is on record
====================  ==========================================================

The file is written atomically with mode 0600 because a resumable session URI is a
capability. ``public_entry`` is the only view that leaves this module, and it never
carries one.
"""

from __future__ import annotations

import fcntl
import hashlib
import http.client
import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

from . import media
from .clients.common import ALLOWED_HOSTS, PLATFORMS, UploadError

SCHEMA_VERSION = 1
STATE_ENV = "TRNDSTTR_MEDIA_STATE"
FILE_NAME = "publish.media-state.json"
DEFAULT_ACCOUNT = "default"
STATES = ("creating", "partial", "handed_off", "uploaded", "published")
DONE = frozenset({"uploaded", "published"})
_SHA256 = re.compile(r"[0-9a-f]{64}")
_PUBLIC_STATUS = frozenset({"published", "published_public", "verified_public"})
_VIDEO_PATHS = {
    "vimeo": re.compile(r"/(\d+)(?:/[0-9a-f]+)?/?"),
    "tiktok": re.compile(r"/@[^/]+/video/(\d+)/?"),
    "x": re.compile(r"/[^/]+/status/(\d+)/?"),
    "instagram": re.compile(r"/(?:[^/]+/)?(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)/?"),
    "facebook": re.compile(r"/(?:reel|[^/]+/videos(?:/[^/]+)?)/(\d+)/?"),
    "linkedin": re.compile(r"/feed/update/(urn:li:(?:share|ugcPost|activity):\d+)/?"),
    "bluesky": re.compile(r"/profile/[^/]+/post/([2-7a-z]{13})/?"),
    "telegram": re.compile(r"/(?:s/)?[A-Za-z0-9_]+/(\d+)/?"),
    "dailymotion": re.compile(r"/video/([A-Za-z0-9]+)/?"),
    "mastodon": re.compile(r"/@[^/]+/(\d+)/?"),
    "peertube": re.compile(r"/(?:w|videos/watch)/([A-Za-z0-9-]{22,36})/?"),
}


def state_dir() -> Path:
    override = os.environ.get(STATE_ENV)
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_STATE_HOME") or "~/.local/state"
    return Path(base).expanduser() / "trndsttr-media"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def entry_key(platform: str, account: str, sha256: str) -> str:
    return f"{platform}/{account}/{sha256}"


def public_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """An entry without its resume capability."""
    shown = {key: value for key, value in entry.items() if key != "resume"}
    if entry.get("resume"):
        shown["resumable"] = True
    return shown


def remote_id(platform: str, url: str) -> str | None:
    """The platform's object id when ``url`` is a permalink on that platform, else None."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        return None
    if platform == "youtube":
        if parts.hostname == "youtu.be":
            candidate = parts.path.strip("/")
        elif parts.hostname in ALLOWED_HOSTS["youtube"]:
            candidate = (parse_qs(parts.query).get("v", [""])[0] if parts.path == "/watch"
                         else parts.path.removeprefix("/shorts/") if parts.path.startswith("/shorts/") else "")
        else:
            return None
        return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate) else None
    pattern = _VIDEO_PATHS.get(platform)
    hosts = ALLOWED_HOSTS.get(platform)
    if pattern is None or not parts.hostname or (hosts and parts.hostname not in hosts):
        return None
    match = pattern.fullmatch(parts.path)
    return match.group(1) if match else None


@dataclass
class Ledger:
    """Entries on disk. Each change re-reads the file under a lock, so parallel uploads merge."""

    directory: Path = field(default_factory=state_dir)

    @property
    def path(self) -> Path:
        return self.directory / FILE_NAME

    def entries(self) -> dict[str, dict[str, Any]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as exc:
            raise self._broken(type(exc).__name__) from None
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            raise self._broken("unknown schema")
        entries = data.get("entries")
        if not isinstance(entries, dict) or not all(isinstance(item, dict) for item in entries.values()):
            raise self._broken("malformed entries")
        return entries

    def _broken(self, reason: str) -> UploadError:
        # Guessing here could send a duplicate, so an unusable ledger stops the live step.
        return UploadError("ledger_unavailable", f"the publish ledger is unusable ({reason}); nothing was "
                           "sent. Repair or move the file, then rerun", path=str(self.path))

    @contextmanager
    def _lock(self, name: str, *, wait: bool) -> Iterator[None]:
        try:
            self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd = os.open(self.directory / name, os.O_RDWR | os.O_CREAT, 0o600)
        except OSError as exc:
            raise self._broken(type(exc).__name__) from None
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
            except BlockingIOError:
                raise UploadError("upload_in_progress", "another process is already sending this file to this "
                                  "platform; nothing was sent") from None
            yield
        finally:
            os.close(fd)

    def _write(self, entries: dict[str, dict[str, Any]]) -> None:
        temp = self.directory / f".{FILE_NAME}.{os.getpid()}.tmp"
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"kind": "media-publish-ledger", "schema_version": SCHEMA_VERSION,
                           "entries": dict(sorted(entries.items()))}, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self.path)
        except OSError as exc:
            raise self._broken(type(exc).__name__) from None
        finally:
            temp.unlink(missing_ok=True)

    def update(self, changes: dict[str, dict[str, Any] | None]) -> None:
        """Replace or, with ``None``, drop entries in one locked read-modify-write."""
        with self._lock("ledger.lock", wait=True):
            entries = self.entries()
            before = dict(entries)
            for key, entry in changes.items():
                if entry is None:
                    entries.pop(key, None)
                else:
                    entries[key] = entry
            if entries != before:
                self._write(entries)

    @contextmanager
    def attempt(self, platform: str, account: str, file: Path, size: int, surface: str,
                *, again: bool = False) -> Iterator[Attempt]:
        """Hold this file's upload slot for one live step."""
        digest = media.sha256_file(file)
        key = entry_key(platform, account, digest)
        slot = hashlib.sha256(key.encode()).hexdigest()[:24]
        with self._lock(f"slot-{slot}.lock", wait=False):
            previous = None if again else self.entries().get(key)
            yield Attempt(self, key, {"platform": platform, "account": account, "sha256": digest,
                                      "bytes": size, "name": file.name, "surface": surface}, previous)

    def peek(self, platform: str, account: str, file: Path, size: int) -> dict[str, Any] | None:
        """The entry for a file, hashing it only when an entry of the same size exists."""
        candidates = [entry for entry in self.entries().values()
                      if (entry.get("platform"), entry.get("account")) == (platform, account)
                      and entry.get("bytes") in (None, size)]
        if not candidates:
            return None
        digest = media.sha256_file(file)
        return next((entry for entry in candidates if entry.get("sha256") == digest), None)


@dataclass
class Attempt:
    ledger: Ledger
    key: str
    identity: dict[str, Any]
    previous: dict[str, Any] | None

    @property
    def resume(self) -> dict[str, Any] | None:
        """The open session, when the same surface left one behind."""
        entry = self.previous or {}
        if entry.get("state") in ("partial", "creating") and entry.get("surface") == self.identity["surface"]:
            return entry.get("resume")
        return None

    def save(self, state: str, **fields: Any) -> None:
        self.ledger.update({self.key: {**self.identity, "state": state, "updated_at": now(), **fields}})

    def clear(self) -> None:
        self.ledger.update({self.key: None})


# --------------------------------------------------------------------------- evidence import


def published_records(document: Any) -> list[dict[str, Any]]:
    """Published files an evidence document ties to both a content hash and a permalink.

    Records without a deliverable hash are left out: a title or an index does not identify bytes.
    """
    if not isinstance(document, dict):
        return []
    blocks: list[tuple[Any, Any]] = []
    platforms = document.get("platforms")
    if isinstance(platforms, dict):
        blocks += platforms.items()
    uploads, packages = document.get("uploads"), (document.get("deliverables") or {})
    packages = packages.get("platforms") if isinstance(packages, dict) else None
    if isinstance(uploads, dict) and isinstance(packages, dict):
        blocks += [(name, {**block, "deliverable": (packages.get(name) or {}).get("video")})
                   for name, block in uploads.items() if isinstance(block, dict)]
    if document.get("kind") == "live-upload" and isinstance(document.get("result"), dict):
        visibility = (document.get("metadata") or {}).get("visibility")
        blocks.append((document.get("platform"), {
            "url": document["result"].get("url"), "deliverable": document.get("source"),
            "status": "published" if visibility == "public" else None}))

    records = []
    for platform, block in blocks:
        if platform not in PLATFORMS or not isinstance(block, dict):
            continue
        statuses = {block.get(name) for name in ("status", "publish_status", "verify_status")
                    if isinstance(block.get(name), str)}
        source = block.get("video") or block.get("deliverable")
        url = block.get("url")
        if not statuses & _PUBLIC_STATUS or not isinstance(source, dict) or not isinstance(url, str):
            continue
        digest, video = source.get("sha256"), remote_id(platform, url)
        if video is None or not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            continue
        records.append({"platform": platform, "sha256": digest, "bytes": source.get("bytes"),
                        "name": Path(str(source.get("relative_path") or source.get("path")
                                         or source.get("name") or "")).name,
                        "url": url, "remote_id": video})
    return records


def import_evidence(ledger: Ledger, paths: list[Path], account: str = DEFAULT_ACCOUNT) -> dict[str, Any]:
    """Seed the ledger from evidence files. Existing entries win, so a repeat changes nothing."""
    known = ledger.entries()
    changes: dict[str, dict[str, Any] | None] = {}
    found = 0
    for path in paths:
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UploadError("invalid_arguments", f"evidence unreadable: {path} ({type(exc).__name__})") from None
        for record in published_records(document):
            found += 1
            key = entry_key(record["platform"], account, record["sha256"])
            if key not in known and key not in changes:
                changes[key] = {**record, "account": account, "surface": "evidence", "state": "published",
                                "updated_at": now(), "evidence": path.name}
    if changes:
        ledger.update(changes)
    return {"found": found, "added": len(changes), "unchanged": found - len(changes)}


# --------------------------------------------------------------------------- operator commands

OEMBED = {
    "youtube": "https://www.youtube.com/oembed?format=json&url=",
    "vimeo": "https://vimeo.com/api/oembed.json?url=",
    "tiktok": "https://www.tiktok.com/oembed?url=",
    "x": "https://publish.x.com/oembed?url=",
    "bluesky": "https://embed.bsky.app/oembed?format=json&url=",
}


def fetch_status(url: str) -> int | None:
    """HTTP status of an anonymous GET, or None when no answer came back."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; media-cli)"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return exc.code
    except (OSError, http.client.HTTPException):
        return None


def record(ledger: Ledger, platform: str, account: str, file: Path, url: str) -> dict[str, Any]:
    """Close a handoff: these bytes are published at ``url``."""
    video = remote_id(platform, url)
    if video is None:
        raise UploadError("invalid_arguments", f"--url is not a {platform} video permalink")
    entry = {"platform": platform, "account": account, "sha256": media.sha256_file(file),
             "bytes": file.stat().st_size, "name": file.name, "surface": "operator", "state": "published",
             "updated_at": now(), "remote_id": video, "url": url}
    key = entry_key(platform, account, entry["sha256"])
    previous = ledger.entries().get(key) or {}
    if (previous.get("state"), previous.get("url")) == ("published", url):
        return previous
    ledger.update({key: entry})
    return entry


def verify(ledger: Ledger, platform: str | None = None,
           fetch: Callable[[str], int | None] = fetch_status) -> list[dict[str, Any]]:
    """Ask each platform's public oEmbed endpoint, signed out, whether recorded URLs resolve.

    200 means anyone with the link can open it; an unlisted video answers 200 too. Statuses other
    than 200, 401, 403, 404 and 410 say nothing about the video and are reported as unknown. So
    does any refusal from X, whose endpoint has answered 404 for a public post
    (evidence/opd-andypip-demo-2026-12-17.json).
    """
    results, changes = [], {}
    for key, entry in ledger.entries().items():
        name, url = entry.get("platform"), entry.get("url")
        if not url or name not in OEMBED or platform not in (None, name):
            continue
        status = fetch(OEMBED[name] + quote(url, safe=""))
        reach = ("reachable" if status == 200 else "unreachable" if name != "x" and status in (401, 403, 404, 410)
                 else "unknown")
        results.append({"platform": name, "url": url, "http_status": status, "reach": reach})
        if reach != "unknown":
            changes[key] = {**entry, "reach": reach, "checked_at": now()}
    if changes:
        ledger.update(changes)
    return results
