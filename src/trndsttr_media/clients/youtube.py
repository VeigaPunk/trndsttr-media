"""YouTube Data API v3 resumable ``videos.insert`` over stdlib ``http.client``.

Sources (accessed 2026-12-12):
- https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol
- https://developers.google.com/youtube/v3/docs/videos/insert

1. ``POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status``
   with the metadata body creates a resumable session and returns its URI in
   the ``Location`` header.
2. ``PUT {session}`` streams the file in 8 MiB blocks with
   ``Content-Range: bytes first-last/total``. ``308 Resume Incomplete`` carries
   ``Range: bytes=0-last``; the next PUT continues after ``last``.
   An interrupted session is continued by an empty ``PUT`` with
   ``Content-Range: bytes */total``: ``308`` reports the stored range, ``200``/``201``
   means the video already exists, ``404`` means the session expired.
3. ``GET https://www.googleapis.com/youtube/v3/videos?part=status,processingDetails&id=...``
   reports upload and processing state. Publication is asynchronous and is
   never asserted by this client.

The access token is passed per call: it lives in the caller's argument and in
the ``Authorization`` header of the API requests, and is never logged, returned
or stored on a long-lived object.
"""

from __future__ import annotations

import http.client
import json
import mimetypes
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import quote, urlsplit

from .common import MediaFile, UploadError, bounded_text

API_BASE = "https://www.googleapis.com"
UPLOAD_URL = f"{API_BASE}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
STATUS_URL = f"{API_BASE}/youtube/v3/videos"
STATUS_FIELDS = "status,processingDetails"
TOKEN_ENV = "YOUTUBE_ACCESS_TOKEN"
CATEGORY_MUSIC = "10"
PRIVACY = ("public", "unlisted", "private")
MAX_TITLE = 100
MAX_DESCRIPTION = 5000
MAX_TAGS_CHARS = 500
CHUNK = 8 * 1024 * 1024  # resumable PUT block; YouTube requires multiples of 256 KiB
MAX_BYTES = 256 * 1024**3  # 256 GiB
MAX_JSON = 1024 * 1024
MAX_STALLS = 3
DOCS = "https://developers.google.com/youtube/v3/docs/videos/insert"
UPLOAD_DOCS = "https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
NETWORK_ERRORS = (OSError, http.client.HTTPException)

Connect = Callable[[str, str, int | None, float], http.client.HTTPConnection]


def default_connect(scheme: str, host: str, port: int | None, timeout: float) -> http.client.HTTPConnection:
    if scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout)
    return http.client.HTTPConnection(host, port, timeout=timeout)


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes


@dataclass
class Transport:
    """One request sequence; ``log`` holds no headers and no query strings."""

    connect: Connect = default_connect
    timeout: float = 60.0
    log: list[dict[str, Any]] = field(default_factory=list)

    def request(self, method: str, url: str, headers: dict[str, str],
                body: bytes | None = None) -> Response:
        scheme, host, port, path = _target(url)
        conn = None
        try:
            conn = self.connect(scheme, host, port, self.timeout)
            conn.putrequest(method, path, skip_accept_encoding=True)
            for key, value in headers.items():
                conn.putheader(key, value)
            if body is not None:
                conn.putheader("Content-Length", str(len(body)))
            conn.endheaders()
            if body is not None:
                conn.send(body)
            raw = conn.getresponse()
            data = raw.read(MAX_JSON)
            resp = Response(raw.status, {k.lower(): v for k, v in raw.getheaders()}, data)
        except NETWORK_ERRORS as exc:
            self.log.append({"method": method, "host": host, "error": type(exc).__name__})
            raise UploadError(
                "unavailable", f"YouTube {method} {host} unavailable: {type(exc).__name__}"
            ) from None
        finally:
            if conn is not None:
                conn.close()
        self.log.append({"method": method, "host": host, "path": path.split("?")[0], "status": resp.status})
        return resp


def _target(url: str) -> tuple[str, str, int | None, str]:
    parts = urlsplit(url)
    host = parts.hostname or ""
    loopback = host in LOOPBACK_HOSTS
    if parts.scheme != "https" and not (loopback and parts.scheme == "http"):
        raise UploadError("invalid_arguments", "refusing a non-https YouTube URL", host=host)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return parts.scheme, host, parts.port, path


def _session_url(url: str) -> str:
    """The session URI must stay on Google (or on loopback for offline tests)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme == "http" and host in LOOPBACK_HOSTS:
        return url
    trusted = host == "googleapis.com" or host.endswith(".googleapis.com")
    if parts.scheme != "https" or not trusted:
        raise UploadError("api_error", "YouTube returned an untrusted resumable session URI", host=host)
    return url


def _mime(name: str) -> str:
    guessed, _ = mimetypes.guess_type(name)
    return guessed or "application/octet-stream"


def _check_token(value: Any) -> str:
    """Reject an empty or header-unsafe token before it reaches http.client."""
    token = (value or "").strip() if isinstance(value, str) else ""
    if not token:
        raise UploadError("auth_failed", "a YouTube access token is required")
    if any(char.isspace() or ord(char) < 32 for char in token):
        raise UploadError("auth_failed",
                          "the YouTube access token contains whitespace or control characters")
    return token


def _check_title(title: Any) -> str:
    if not isinstance(title, str) or not title.strip():
        raise UploadError("invalid_arguments", "a title is required")
    if len(title) > MAX_TITLE:
        raise UploadError("invalid_arguments", f"title exceeds YouTube's {MAX_TITLE}-character limit",
                          length=len(title), max_length=MAX_TITLE)
    if "<" in title or ">" in title:
        raise UploadError("invalid_arguments", "title must not contain '<' or '>'")
    if any(ord(char) < 32 for char in title):
        raise UploadError("invalid_arguments", "title must not contain control characters")
    return title


def _check_tags(tags: Any) -> list[str]:
    if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag for tag in tags):
        raise UploadError("invalid_arguments", "tags must be a list of non-empty strings")
    if any("<" in tag or ">" in tag for tag in tags):
        raise UploadError("invalid_arguments", "tags must not contain '<' or '>'")
    if len(",".join(tags)) > MAX_TAGS_CHARS:
        raise UploadError("invalid_arguments", f"tags exceed YouTube's {MAX_TAGS_CHARS}-character total",
                          length=len(",".join(tags)), max_length=MAX_TAGS_CHARS)
    return tags


def _check_publish_at(value: Any, privacy: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise UploadError("invalid_arguments", "publish_at must be an ISO 8601 timestamp")
    if privacy != "private":
        raise UploadError("invalid_arguments", "publish_at requires privacy 'private'")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise UploadError("invalid_arguments", "publish_at must be an ISO 8601 timestamp") from None
    if parsed.tzinfo is None:
        raise UploadError("invalid_arguments", "publish_at must include a timezone offset")
    return value


def build_metadata(title: str, description: str | None = None, tags: list[str] | None = None,
                   category_id: str = CATEGORY_MUSIC, privacy: str = "private",
                   made_for_kids: bool = False, contains_synthetic_media: bool = False,
                   publish_at: str | None = None) -> dict[str, Any]:
    """Build the ``videos.insert`` body from documented fields only."""
    _check_title(title)
    if description is not None:
        if not isinstance(description, str):
            raise UploadError("invalid_arguments", "description must be a string")
        if len(description) > MAX_DESCRIPTION:
            raise UploadError("invalid_arguments",
                              f"description exceeds YouTube's {MAX_DESCRIPTION}-character limit",
                              length=len(description), max_length=MAX_DESCRIPTION)
    if not isinstance(category_id, str) or not category_id.isdigit():
        raise UploadError("invalid_arguments", "category_id must be a numeric string such as '10'")
    if privacy not in PRIVACY:
        raise UploadError("invalid_arguments", f"privacy must be one of {', '.join(PRIVACY)}")
    if type(made_for_kids) is not bool:
        raise UploadError("invalid_arguments", "made_for_kids must be true or false")
    if type(contains_synthetic_media) is not bool:
        raise UploadError("invalid_arguments", "contains_synthetic_media must be true or false")

    snippet: dict[str, Any] = {"title": title, "categoryId": category_id}
    if description is not None:
        snippet["description"] = description
    if tags is not None:
        snippet["tags"] = _check_tags(tags)
    status: dict[str, Any] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": made_for_kids,
        "containsSyntheticMedia": contains_synthetic_media,
    }
    if publish_at is not None:
        status["publishAt"] = _check_publish_at(publish_at, privacy)
    return {"snippet": snippet, "status": status}


def _validated(metadata: dict[str, Any]) -> dict[str, Any]:
    """Re-check a caller-supplied body before it goes on the wire."""
    if not isinstance(metadata, dict):
        raise UploadError("invalid_arguments", "metadata must be a JSON object")
    snippet, status = metadata.get("snippet"), metadata.get("status")
    if not isinstance(snippet, dict) or not isinstance(status, dict):
        raise UploadError("invalid_arguments", "metadata needs 'snippet' and 'status' objects")
    _check_title(snippet.get("title"))
    if status.get("privacyStatus") not in PRIVACY:
        raise UploadError("invalid_arguments", f"status.privacyStatus must be one of {', '.join(PRIVACY)}")
    if type(status.get("selfDeclaredMadeForKids", False)) is not bool:
        raise UploadError("invalid_arguments", "status.selfDeclaredMadeForKids must be true or false")
    if type(status.get("containsSyntheticMedia", False)) is not bool:
        raise UploadError("invalid_arguments", "status.containsSyntheticMedia must be true or false")
    if "publishAt" in status:
        _check_publish_at(status["publishAt"], status["privacyStatus"])
    return metadata


def _api_error(resp: Response, step: str) -> UploadError:
    """Sanitized error: only the documented reason and message, never headers."""
    info: dict[str, Any] = {"http_status": resp.status, "step": step}
    reason = message = None
    try:
        payload = json.loads(resp.body[:MAX_JSON] or b"null")
    except ValueError:
        payload = None
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            if isinstance(error.get("message"), str):
                message = bounded_text(error["message"])
            errors = error.get("errors")
            if isinstance(errors, list) and errors and isinstance(errors[0], dict):
                reason = errors[0].get("reason")
    if reason:
        info["reason"] = reason
    if message:
        info["api_message"] = message
    if resp.status == 401:
        return UploadError("auth_failed", f"YouTube rejected the access token during {step}", **info)
    if resp.status == 403:
        if reason in ("forbidden", "insufficientPermissions"):
            return UploadError("operator_required",
                               f"YouTube refused {step}; check the channel's upload permission and API access",
                               **info)
        if reason == "rateLimitExceeded":
            return UploadError("rate_limited", "YouTube rate limited the request; retry later", **info)
        return UploadError("quota_exceeded", "YouTube API quota exhausted", **info)
    if resp.status == 429:
        return UploadError("rate_limited", f"YouTube rate limited {step}; stop and retry later", **info)
    return UploadError("api_error", f"YouTube {step} failed with HTTP {resp.status}", **info)


def _json(resp: Response, step: str) -> dict[str, Any]:
    try:
        payload = json.loads(resp.body)
    except ValueError:
        raise UploadError("api_error", f"YouTube {step} returned non-JSON",
                          http_status=resp.status) from None
    if not isinstance(payload, dict):
        raise UploadError("api_error", f"YouTube {step} returned unexpected JSON",
                          http_status=resp.status)
    return payload


def _resume_offset(resp: Response, sent: int, size: int) -> int:
    """Next byte to send from a ``308 Resume Incomplete`` ``Range`` header."""
    value = resp.headers.get("range")
    if not value:
        return sent
    match = re.fullmatch(r"\s*bytes=(\d+)-(\d+)\s*", value)
    if not match:
        return sent
    first, last = int(match.group(1)), int(match.group(2))
    if last < first or last >= size or last + 1 <= sent:
        return sent
    return last + 1


def _accepted(resp: Response, file: MediaFile, chunks: int, resumed: bool,
              transport: Transport) -> dict[str, Any]:
    """The result for a 2xx reply, which carries the created video resource."""
    payload = _json(resp, "video upload")
    video_id = payload.get("id")
    if not isinstance(video_id, str) or not video_id:
        raise UploadError("api_error", "YouTube upload reply lacks a video id",
                          http_status=resp.status, requests=transport.log)
    state = payload.get("status") if isinstance(payload.get("status"), dict) else {}
    return {
        "video_id": video_id,
        "upload_status": state.get("uploadStatus"),
        "privacy_status": state.get("privacyStatus"),
        "bytes": file.size,
        "chunks": chunks,
        "resumed": resumed,
        "evidence": "upload_bytes_accepted",
        "publication": "not_asserted",
        "requests": transport.log,
    }


def _open_session(transport: Transport, file: MediaFile, metadata: dict[str, Any], token: str) -> str:
    try:
        body = json.dumps(metadata, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError):
        raise UploadError("invalid_arguments", "metadata is not JSON-serializable") from None
    resp = transport.request("POST", UPLOAD_URL, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept": "application/json",
        "X-Upload-Content-Length": str(file.size),
        "X-Upload-Content-Type": _mime(file.name),
    }, body=body)
    if not 200 <= resp.status < 300:
        raise _api_error(resp, "resumable session creation")
    session = resp.headers.get("location")
    if not session:
        raise UploadError("api_error", "YouTube did not return a resumable session URI",
                          http_status=resp.status)
    return _session_url(session)


def upload(file: MediaFile, metadata: dict[str, Any], token: str, *,
           connect: Connect = default_connect, timeout: float = 60.0,
           session: str | None = None,
           on_session: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Create a resumable session, stream ``file`` in chunks, return the video id.

    ``session`` continues an interrupted upload: YouTube is asked what it already holds, and a
    session that already produced a video returns that video instead of sending a second copy.
    An expired session stops: its last request may have completed the video, and only the channel
    can tell. ``on_session`` receives the new session URI before any byte is sent.

    ``308`` replies resume at the server's ``Range`` offset; a 308 that reports
    no progress is retried at most ``MAX_STALLS`` times. Publication is not
    asserted: the reply only proves YouTube accepted the bytes.
    """
    token = _check_token(token)
    if not isinstance(file, MediaFile):
        raise UploadError("invalid_arguments", "file must be a common.MediaFile")
    if file.size <= 0:
        raise UploadError("invalid_arguments", "file is empty")
    if file.size > MAX_BYTES:
        raise UploadError("invalid_arguments", "file exceeds YouTube's 256 GiB resumable-upload maximum",
                          bytes=file.size, max_bytes=MAX_BYTES)
    _validated(metadata)

    transport = Transport(connect=connect, timeout=timeout)
    sent = 0
    resumed = False
    if session is not None:
        session = _session_url(session)
        resp = transport.request("PUT", session, headers={"Content-Range": f"bytes */{file.size}"}, body=b"")
        if 200 <= resp.status < 300:
            return _accepted(resp, file, 0, True, transport)
        if resp.status == 308:
            sent = _resume_offset(resp, 0, file.size)
            resumed = True
        elif resp.status == 404:
            raise UploadError("reconcile_required", "the interrupted YouTube session expired; check the channel "
                              "for this video before sending it again", http_status=resp.status)
        else:
            raise _api_error(resp, "resumable session check")
    else:
        session = _open_session(transport, file, metadata, token)
        if on_session is not None:
            on_session(session)

    chunks = 0
    stalls = 0
    try:
        handle = file.path.open("rb")
    except OSError as exc:
        raise UploadError("invalid_arguments", f"cannot open the file: {type(exc).__name__}") from None
    with handle:
        while sent < file.size:
            handle.seek(sent)
            block = handle.read(min(CHUNK, file.size - sent))
            if not block:
                raise UploadError("file_changed", "file shrank while uploading")
            end = sent + len(block) - 1
            resp = transport.request("PUT", session, headers={
                "Content-Type": _mime(file.name),
                "Content-Range": f"bytes {sent}-{end}/{file.size}",
            }, body=block)
            chunks += 1
            if resp.status == 308:
                new_offset = _resume_offset(resp, sent, file.size)
                if new_offset <= sent:
                    stalls += 1
                    if stalls >= MAX_STALLS:
                        raise UploadError("upload_incomplete",
                                          "YouTube accepted no bytes across repeated 308 replies",
                                          offset=sent, chunks=chunks, requests=transport.log)
                    continue
                sent = new_offset
                resumed = True
                continue
            if not 200 <= resp.status < 300:
                raise _api_error(resp, "video upload")
            return _accepted(resp, file, chunks, resumed, transport)
    raise UploadError("upload_incomplete", "upload loop ended before the file was sent",
                      bytes=file.size, requests=transport.log)


def poll_status(video_id: str, token: str, *, connect: Connect = default_connect,
                timeout: float = 60.0) -> dict[str, Any]:
    """Read ``status`` and ``processingDetails`` for one video; never asserts publication."""
    if not isinstance(video_id, str) or not video_id.strip():
        raise UploadError("invalid_arguments", "a video id is required")
    token = _check_token(token)
    transport = Transport(connect=connect, timeout=timeout)
    url = f"{STATUS_URL}?part={STATUS_FIELDS}&id={quote(video_id, safe='')}"
    resp = transport.request("GET", url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    })
    if resp.status != 200:
        raise _api_error(resp, "status poll")
    payload = _json(resp, "status poll")
    items = payload.get("items")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise UploadError("api_error", "YouTube returned no video for the requested id",
                          video_id=video_id)
    item = items[0]
    state = item.get("status") if isinstance(item.get("status"), dict) else {}
    processing = item.get("processingDetails") if isinstance(item.get("processingDetails"), dict) else {}
    return {
        "video_id": item.get("id", video_id),
        "upload_status": state.get("uploadStatus"),
        "privacy_status": state.get("privacyStatus"),
        "failure_reason": state.get("failureReason"),
        "rejection_reason": state.get("rejectionReason"),
        "processing_status": processing.get("processingStatus"),
        "processing_failure_reason": processing.get("processingFailureReason"),
        "evidence": "api_polled",
        "requests": transport.log,
    }


def plan(media: MediaFile, metadata: dict[str, Any], token_env: str = TOKEN_ENV,
         check_status: bool = False) -> list[dict[str, Any]]:
    """Dry-run description; the token is shown only as its environment variable."""
    auth = f"Bearer <from ${token_env}>"
    steps = [
        {"method": "POST", "url": UPLOAD_URL, "purpose": "create resumable session",
         "headers": {"Authorization": auth, "Content-Type": "application/json; charset=UTF-8",
                     "X-Upload-Content-Length": str(media.size),
                     "X-Upload-Content-Type": _mime(media.name)},
         "body": metadata},
        {"method": "PUT", "url": "{session}", "purpose": f"send bytes in {CHUNK // (1024 * 1024)} MiB chunks",
         "headers": {"Content-Type": _mime(media.name),
                     "Content-Range": f"bytes 0-{min(CHUNK, media.size) - 1}/{media.size}"}},
    ]
    if check_status:
        steps.append({"method": "GET", "url": f"{STATUS_URL}?part={STATUS_FIELDS}&id={{video_id}}",
                      "purpose": "read native upload/processing status", "headers": {"Authorization": auth}})
    return steps
