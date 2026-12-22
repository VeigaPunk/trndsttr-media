"""Streaming HTTP transport shared by the native API clients (stdlib ``http.client``).

Files are sent in 1 MiB blocks and never loaded into memory. Nothing is retried or redirected
here: a redirect would carry a token to another host, and whether a request may be repeated is
known only to the protocol above.
"""

from __future__ import annotations

import http.client
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, BinaryIO
from urllib.parse import urlsplit

from .common import UploadError

CHUNK = 1024 * 1024
MAX_JSON = 1024 * 1024
LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})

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

    def json(self) -> Any:
        """The decoded body, or None when it is not JSON."""
        try:
            return json.loads(self.body or b"null")
        except ValueError:
            return None


class NetworkFailure(Exception):
    """No answer. ``sent`` is False when not even a connection existed, so the request cannot have acted."""

    def __init__(self, reason: str, *, sent: bool = True) -> None:
        super().__init__(reason)
        self.sent = sent


@dataclass(kw_only=True)
class Transport:
    connect: Connect = default_connect
    timeout: float = 60.0
    allow_loopback_http: bool = False
    log: list[dict[str, Any]] = field(default_factory=list)

    def _loggable(self, host: str, path: str) -> str | None:
        """The path to log, or None when it is a capability. Queries are never logged."""
        return None

    def _target(self, url: str) -> tuple[str, str, int | None, str]:
        parts = urlsplit(url)
        loopback = self.allow_loopback_http and parts.hostname in LOOPBACK and parts.scheme == "http"
        if (parts.scheme != "https" and not loopback) or not parts.hostname:
            raise UploadError("api_error", "refusing a non-https upload URL", host=parts.hostname)
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        return parts.scheme, parts.hostname, parts.port, path

    def _request(self, method: str, url: str, headers: dict[str, str], body: bytes | None = None,
                 stream: tuple[BinaryIO, int] | None = None, wrap: tuple[bytes, bytes] = (b"", b"")) -> Response:
        """One request; ``stream`` sends ``(handle, byte count)``, framed by the two ``wrap`` parts."""
        scheme, host, port, path = self._target(url)
        conn = self.connect(scheme, host, port, self.timeout)
        connected = False
        try:
            conn.connect()
            connected = True
            conn.putrequest(method, path, skip_accept_encoding=True)
            for key, value in headers.items():
                conn.putheader(key, value)
            if body is not None:
                conn.putheader("Content-Length", str(len(body)))
            elif stream is not None:
                conn.putheader("Content-Length", str(len(wrap[0]) + stream[1] + len(wrap[1])))
            elif method in ("POST", "PUT"):
                conn.putheader("Content-Length", "0")
            conn.endheaders()
            if body is not None:
                conn.send(body)
            elif stream is not None:
                handle, remaining = stream
                if wrap[0]:
                    conn.send(wrap[0])
                while remaining > 0:
                    block = handle.read(min(CHUNK, remaining))
                    if not block:
                        raise UploadError("file_changed", "file shrank while uploading")
                    conn.send(block)
                    remaining -= len(block)
                if wrap[1]:
                    conn.send(wrap[1])
            raw = conn.getresponse()
            data = raw.read(MAX_JSON) if method != "HEAD" else b""
            resp = Response(raw.status, {k.lower(): v for k, v in raw.getheaders()}, data)
        except NETWORK_ERRORS as exc:
            self.log.append({"method": method, "host": host, "error": type(exc).__name__})
            raise NetworkFailure(type(exc).__name__, sent=connected) from None
        finally:
            conn.close()
        self.log.append({"method": method, "host": host, "path": self._loggable(host, path.split("?")[0]),
                         "status": resp.status})
        return resp


def multipart(fields: dict[str, str], name: str, filename: str, mime: str, boundary: str
              ) -> tuple[dict[str, str], tuple[bytes, bytes]]:
    """Headers and framing for a form whose last part is a streamed file."""
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'
             for key, value in fields.items()]
    safe = filename.replace("\\", "_").replace('"', "_").replace("\r", "_").replace("\n", "_")
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{safe}"\r\n'
                 f"Content-Type: {mime}\r\n\r\n")
    return ({"Content-Type": f"multipart/form-data; boundary={boundary}"},
            ("".join(parts).encode(), f"\r\n--{boundary}--\r\n".encode()))
