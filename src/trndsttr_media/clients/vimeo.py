"""Vimeo API v3.4 resumable (tus) upload over stdlib ``http.client``.

Source: https://developer.vimeo.com/api/upload/videos (accessed 2026-12-09).

1. ``POST https://api.vimeo.com/me/videos`` with ``upload.approach=tus`` and
   ``upload.size`` creates a placeholder and returns ``uri`` and
   ``upload.upload_link``.
2. ``PATCH {upload_link}`` with ``Tus-Resumable: 1.0.0``, ``Upload-Offset`` and
   ``Content-Type: application/offset+octet-stream`` sends the bytes; the reply's
   ``Upload-Offset`` equal to the file size means Vimeo received the whole file.
3. ``HEAD {upload_link}`` returns ``Upload-Length``/``Upload-Offset`` to verify
   completion or find the resume offset.

The file is streamed in 1 MiB blocks; it is never loaded into memory. Network
failures during the PATCH get exactly one resume (HEAD for the server offset,
then PATCH the remainder). No other step is retried.
"""

from __future__ import annotations

import http.client
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, BinaryIO
from urllib.parse import urlencode, urlsplit

from .common import MediaFile, UploadError, bounded_text

API_BASE = "https://api.vimeo.com"
ACCEPT = "application/vnd.vimeo.*+json;version=3.4"
TUS_VERSION = "1.0.0"
CHUNK = 1024 * 1024
MAX_BYTES = 300 * 1000**3  # "The maximum file size is 300 GB"
MAX_JSON = 1024 * 1024
REQUIRED_SCOPES = ("upload", "edit")
# privacy.view values listed in Table 5 of the upload guide.
PRIVACY_VIEWS = ("anybody", "contacts", "disable", "nobody", "password", "unlisted", "users")
PRIVACY_EMBED = ("private", "public", "whitelist")
METADATA_KEYS = frozenset({"name", "description", "privacy", "password"})
PRIVACY_KEYS = frozenset({"view", "embed", "download"})
STATUS_FIELDS = "uri,link,status,upload.status,upload.approach,transcode.status"
QUOTA_ERRORS = {4101: "yearly or lifetime", 4102: "weekly", 4104: "daily"}
DOCS = "https://developer.vimeo.com/api/upload/videos"

Connect = Callable[[str, str, int | None, float], http.client.HTTPConnection]
NETWORK_ERRORS = (OSError, http.client.HTTPException)


def default_connect(scheme: str, host: str, port: int | None, timeout: float) -> http.client.HTTPConnection:
    if scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout)
    return http.client.HTTPConnection(host, port, timeout=timeout)


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes


class NetworkFailure(Exception):
    pass


def build_metadata(title: str | None, description: str | None, privacy: str | None,
                   extra: dict[str, Any] | None) -> dict[str, Any]:
    """Merge documented metadata fields; reject anything outside the documented set."""
    meta: dict[str, Any] = {}
    if extra:
        unknown = set(extra) - METADATA_KEYS
        if unknown:
            raise UploadError("invalid_arguments",
                              f"unsupported metadata keys: {', '.join(sorted(unknown))}",
                              allowed=sorted(METADATA_KEYS))
        meta.update(extra)
    if title is not None:
        meta["name"] = title
    if description is not None:
        meta["description"] = description
    if privacy is not None:
        meta["privacy"] = {**(meta.get("privacy") or {}), "view": privacy}
    if "name" not in meta or not isinstance(meta["name"], str) or not meta["name"].strip():
        raise UploadError("invalid_arguments", "a title is required (--title or metadata name)")
    if "description" in meta and not isinstance(meta["description"], str):
        raise UploadError("invalid_arguments", "description must be a string")
    priv = meta.get("privacy")
    if priv is not None:
        if not isinstance(priv, dict) or set(priv) - PRIVACY_KEYS:
            raise UploadError("invalid_arguments",
                              "privacy must be an object with keys view, embed, download")
        if "view" in priv and priv["view"] not in PRIVACY_VIEWS:
            raise UploadError("invalid_arguments",
                              f"privacy.view must be one of {', '.join(PRIVACY_VIEWS)}")
        if "embed" in priv and priv["embed"] not in PRIVACY_EMBED:
            raise UploadError("invalid_arguments",
                              f"privacy.embed must be one of {', '.join(PRIVACY_EMBED)}")
        if "download" in priv and not isinstance(priv["download"], bool):
            raise UploadError("invalid_arguments", "privacy.download must be true or false")
        if priv.get("view") == "password" and not isinstance(meta.get("password"), str):
            raise UploadError("invalid_arguments",
                              "privacy.view=password needs a string 'password' in --metadata-json")
    if "password" in meta and (priv or {}).get("view") != "password":
        raise UploadError("invalid_arguments", "'password' is only valid with privacy.view=password")
    return meta


def redact_metadata(meta: dict[str, Any]) -> dict[str, Any]:
    return {k: ("<redacted>" if k == "password" else v) for k, v in meta.items()}


def api_error(resp: Response, step: str) -> UploadError:
    """Sanitized error: only documented JSON error fields, never headers."""
    info: dict[str, Any] = {"http_status": resp.status, "step": step}
    payload: Any = None
    try:
        payload = json.loads(resp.body[:MAX_JSON] or b"null")
    except ValueError:
        pass
    if isinstance(payload, dict):
        for key in ("error", "developer_message", "error_code"):
            if key in payload:
                info[key] = bounded_text(payload[key]) if isinstance(payload[key], str) else payload[key]
        if isinstance(payload.get("invalid_parameters"), list):
            info["invalid_parameters"] = [
                {k: p.get(k) for k in ("field", "error_code", "developer_message") if k in p}
                for p in payload["invalid_parameters"][:20] if isinstance(p, dict)
            ]
    error_code = info.get("error_code")
    if resp.status == 401:
        return UploadError("auth_failed", f"Vimeo rejected the access token during {step}", **info)
    if resp.status == 429:
        return UploadError("rate_limited", f"Vimeo rate limited {step}; stop and retry later", **info)
    if resp.status == 403 and error_code in QUOTA_ERRORS:
        return UploadError("quota_exceeded",
                           f"Vimeo {QUOTA_ERRORS[error_code]} upload quota reached", **info)
    if resp.status == 403:
        return UploadError("operator_required",
                           f"Vimeo refused {step}; the app may lack upload access", **info)
    return UploadError("api_error", f"Vimeo {step} failed with HTTP {resp.status}", **info)


@dataclass
class VimeoClient:
    token: str
    api_base: str = API_BASE
    connect: Connect = default_connect
    timeout: float = 60.0
    allow_loopback_http: bool = False
    log: list[dict[str, Any]] = field(default_factory=list)

    # -- transport -----------------------------------------------------
    def _target(self, url: str) -> tuple[str, str, int | None, str]:
        parts = urlsplit(url)
        loopback = parts.hostname in {"127.0.0.1", "localhost", "::1"}
        if parts.scheme != "https" and not (self.allow_loopback_http and loopback and parts.scheme == "http"):
            raise UploadError("api_error", "refusing a non-https Vimeo URL", host=parts.hostname)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        return parts.scheme, parts.hostname or "", parts.port, path

    def _request(self, method: str, url: str, headers: dict[str, str], body: bytes | None = None,
                 stream: tuple[BinaryIO, int] | None = None) -> Response:
        scheme, host, port, path = self._target(url)
        conn = self.connect(scheme, host, port, self.timeout)
        try:
            conn.putrequest(method, path, skip_accept_encoding=True)
            for key, value in headers.items():
                conn.putheader(key, value)
            if body is not None:
                conn.putheader("Content-Length", str(len(body)))
            elif stream is not None:
                conn.putheader("Content-Length", str(stream[1]))
            conn.endheaders()
            if body is not None:
                conn.send(body)
            elif stream is not None:
                handle, remaining = stream
                while remaining > 0:
                    block = handle.read(min(CHUNK, remaining))
                    if not block:
                        raise UploadError("file_changed", "file shrank while uploading")
                    conn.send(block)
                    remaining -= len(block)
            raw = conn.getresponse()
            data = raw.read(MAX_JSON) if method != "HEAD" else b""
            resp = Response(raw.status, {k.lower(): v for k, v in raw.getheaders()}, data)
        except NETWORK_ERRORS as exc:
            self.log.append({"method": method, "host": host, "error": type(exc).__name__})
            raise NetworkFailure(type(exc).__name__) from None
        finally:
            conn.close()
        # Path only for the API; tus links are capability URLs, so log the host alone.
        where = path.split("?")[0] if host == urlsplit(self.api_base).hostname else None
        self.log.append({"method": method, "host": host, "path": where, "status": resp.status})
        return resp

    def _api_headers(self, json_body: bool = False) -> dict[str, str]:
        headers = {"Authorization": f"bearer {self.token}", "Accept": ACCEPT}
        if json_body:
            headers["Content-Type"] = "application/json"
        return headers

    def _json(self, resp: Response, step: str) -> dict[str, Any]:
        try:
            payload = json.loads(resp.body)
        except ValueError:
            raise UploadError("api_error", f"Vimeo {step} returned non-JSON", http_status=resp.status) from None
        if not isinstance(payload, dict):
            raise UploadError("api_error", f"Vimeo {step} returned unexpected JSON", http_status=resp.status)
        return payload

    def _call(self, method: str, url: str, step: str, **kw: Any) -> Response:
        try:
            return self._request(method, url, **kw)
        except NetworkFailure as exc:
            raise UploadError("network_error", f"network failure during {step}: {exc}") from None

    # -- protocol steps --------------------------------------------------
    def verify_scopes(self) -> list[str] | None:
        """Granted scopes from ``GET /oauth/verify``; None when the reply omits ``scope``."""
        resp = self._call("GET", f"{self.api_base}/oauth/verify", "token verification",
                          headers=self._api_headers())
        if resp.status != 200:
            raise api_error(resp, "token verification")
        raw = self._json(resp, "token verification").get("scope")
        if not isinstance(raw, str):
            return None
        scopes = raw.split()
        missing = [s for s in REQUIRED_SCOPES if s not in scopes]
        if missing:
            raise UploadError("insufficient_scope",
                              f"token lacks required scopes: {', '.join(missing)}",
                              granted_scopes=scopes, required_scopes=list(REQUIRED_SCOPES), docs=DOCS)
        return scopes

    def create(self, media: MediaFile, metadata: dict[str, Any]) -> tuple[str, str]:
        body = json.dumps({"upload": {"approach": "tus", "size": media.size}, **metadata}).encode()
        resp = self._call("POST", f"{self.api_base}/me/videos", "video creation",
                          headers=self._api_headers(json_body=True), body=body)
        if resp.status not in (200, 201):
            raise api_error(resp, "video creation")
        payload = self._json(resp, "video creation")
        upload = payload.get("upload") or {}
        uri, link = payload.get("uri"), upload.get("upload_link")
        if upload.get("approach") != "tus":
            raise UploadError("api_error", "Vimeo did not return a tus upload approach",
                              approach=upload.get("approach"))
        if not isinstance(uri, str) or not uri.startswith("/videos/"):
            raise UploadError("api_error", "Vimeo response lacks a /videos/ uri")
        if not isinstance(link, str):
            raise UploadError("api_error", "Vimeo response lacks upload.upload_link", video_uri=uri)
        parts = urlsplit(link)
        host = parts.hostname or ""
        vimeo_host = host == "vimeo.com" or host.endswith(".vimeo.com")
        if not (vimeo_host or self.allow_loopback_http):
            raise UploadError("api_error", "upload_link is not on a vimeo.com host",
                              video_uri=uri, host=host)
        return uri, link

    def head_offset(self, link: str) -> tuple[int, int | None]:
        resp = self._call("HEAD", link, "tus offset check",
                          headers={"Tus-Resumable": TUS_VERSION, "Accept": ACCEPT})
        if resp.status not in (200, 204):
            raise api_error(resp, "tus offset check")
        offset = _int_header(resp, "upload-offset")
        if offset is None:
            raise UploadError("api_error", "HEAD response lacks Upload-Offset")
        return offset, _int_header(resp, "upload-length")

    def _patch(self, link: str, media: MediaFile, offset: int) -> int:
        with media.path.open("rb") as handle:
            handle.seek(offset)
            resp = self._request("PATCH", link, headers={
                "Tus-Resumable": TUS_VERSION,
                "Upload-Offset": str(offset),
                "Content-Type": "application/offset+octet-stream",
            }, stream=(handle, media.size - offset))
        if resp.status not in (200, 204):
            raise api_error(resp, "tus upload")
        new_offset = _int_header(resp, "upload-offset")
        if new_offset is None:
            raise UploadError("api_error", "PATCH response lacks Upload-Offset")
        return new_offset

    def transfer(self, link: str, media: MediaFile, *, resume: bool = False) -> dict[str, Any]:
        """Send the file, or with ``resume`` only the bytes an earlier run did not deliver."""
        resumed = resume
        try:
            offset = self.head_offset(link)[0] if resume else 0
            if offset > media.size:
                raise UploadError("transfer_mismatch", "server offset exceeds file size")
            if offset < media.size:
                offset = self._patch(link, media, offset)
        except NetworkFailure as first:
            resumed = True
            offset, _ = self.head_offset(link)
            if offset > media.size:
                raise UploadError("transfer_mismatch", "server offset exceeds file size") from None
            if offset < media.size:
                try:
                    offset = self._patch(link, media, offset)
                except NetworkFailure as second:
                    raise UploadError("network_error",
                                      f"tus upload failed twice ({first}, {second}); stopped after one resume",
                                      server_offset=offset) from None
        if offset != media.size:
            raise UploadError("transfer_incomplete", "Upload-Offset does not equal the file size",
                              upload_offset=offset, bytes=media.size)
        head_offset, head_length = self.head_offset(link)
        if head_offset != media.size or (head_length is not None and head_length != media.size):
            raise UploadError("transfer_incomplete", "HEAD verification disagrees with the file size",
                              upload_offset=head_offset, upload_length=head_length, bytes=media.size)
        return {"upload_offset": head_offset, "upload_length": head_length, "resumed": resumed}

    def status(self, uri: str) -> dict[str, Any]:
        url = f"{self.api_base}{uri}?{urlencode({'fields': STATUS_FIELDS})}"
        resp = self._call("GET", url, "status check", headers=self._api_headers())
        if resp.status != 200:
            raise api_error(resp, "status check")
        payload = self._json(resp, "status check")
        return {
            "status": payload.get("status"),
            "upload_status": (payload.get("upload") or {}).get("status"),
            "transcode_status": (payload.get("transcode") or {}).get("status"),
            "link": payload.get("link"),
        }


def _int_header(resp: Response, name: str) -> int | None:
    value = resp.headers.get(name)
    if value is None or not value.strip().isdigit():
        return None
    return int(value)


def plan(media: MediaFile, metadata: dict[str, Any], token_env: str, check_status: bool) -> list[dict[str, Any]]:
    auth = f"bearer <from ${token_env}>"
    steps = [
        {"method": "GET", "url": f"{API_BASE}/oauth/verify", "purpose": "confirm upload+edit scopes",
         "headers": {"Authorization": auth, "Accept": ACCEPT}},
        {"method": "POST", "url": f"{API_BASE}/me/videos", "purpose": "create placeholder",
         "headers": {"Authorization": auth, "Accept": ACCEPT, "Content-Type": "application/json"},
         "body": {"upload": {"approach": "tus", "size": media.size}, **redact_metadata(metadata)}},
        {"method": "PATCH", "url": "{upload.upload_link}", "purpose": "stream file bytes",
         "headers": {"Tus-Resumable": TUS_VERSION, "Upload-Offset": "0",
                     "Content-Type": "application/offset+octet-stream",
                     "Content-Length": str(media.size)}},
        {"method": "HEAD", "url": "{upload.upload_link}", "purpose": "verify Upload-Offset == Upload-Length",
         "headers": {"Tus-Resumable": TUS_VERSION, "Accept": ACCEPT}},
    ]
    if check_status:
        steps.append({"method": "GET", "url": f"{API_BASE}{{uri}}?fields={STATUS_FIELDS}",
                      "purpose": "read native upload/transcode status",
                      "headers": {"Authorization": auth, "Accept": ACCEPT}})
    return steps
