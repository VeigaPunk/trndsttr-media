"""Kimi WebBridge local daemon client (``POST {daemon}/command``, ``GET {daemon}/status``).

Every command carries one fixed top-level ``session`` so all tabs this tool opens
land in one tab group; tabs the user already has open are never navigated.
Replies are ``{"ok": true, "data": ...}`` or ``{"ok": false, "error": {code, message}}``.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from .common import UploadError, bounded_text

DEFAULT_DAEMON = "http://127.0.0.1:10086"
DEFAULT_SESSION = "trndsttr-media"
MAX_REPLY = 4 * 1024 * 1024

# Read-only: lists file inputs with their attributes; never sets values or clicks.
FILE_INPUT_PROBE = (
    "(() => Array.from(document.querySelectorAll('input[type=file]')).map(e => "
    "({id: e.id || null, name: e.getAttribute('name'), accept: e.getAttribute('accept'), "
    "multiple: e.multiple})))()"
)

Opener = Callable[[urllib.request.Request, float], Any]


def default_opener(request: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.urlopen(request, timeout=timeout)


@dataclass
class WebBridgeClient:
    daemon_url: str = DEFAULT_DAEMON
    session: str = DEFAULT_SESSION
    opener: Opener = default_opener
    timeout: float = 60.0

    def __post_init__(self) -> None:
        parts = urlsplit(self.daemon_url)
        if parts.scheme != "http" or parts.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise UploadError("invalid_arguments", "--daemon-url must be http on a loopback host")
        self.daemon_url = self.daemon_url.rstrip("/")

    def _send(self, request: urllib.request.Request) -> Any:
        try:
            with self.opener(request, self.timeout) as resp:
                raw = resp.read(MAX_REPLY)
        except urllib.error.HTTPError as exc:
            raw = exc.read(MAX_REPLY)
        except (urllib.error.URLError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise UploadError("unavailable", f"WebBridge daemon unreachable: {bounded_text(reason, 200)}",
                              hint="~/.kimi-webbridge/bin/kimi-webbridge start") from None
        try:
            return json.loads(raw)
        except ValueError:
            raise UploadError("unavailable", "reply is not a WebBridge JSON envelope; "
                              "another program may own the port") from None

    def status(self) -> dict[str, Any]:
        reply = self._send(urllib.request.Request(f"{self.daemon_url}/status", method="GET"))
        if not isinstance(reply, dict):
            raise UploadError("unavailable", "unexpected /status reply")
        return reply

    def command(self, action: str, args: dict[str, Any] | None = None) -> Any:
        body = json.dumps({"action": action, "args": args or {}, "session": self.session}).encode()
        request = urllib.request.Request(f"{self.daemon_url}/command", data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
        reply = self._send(request)
        if not isinstance(reply, dict) or "ok" not in reply:
            raise UploadError("unavailable", "reply is not a WebBridge envelope", action=action)
        if not reply["ok"]:
            error = reply.get("error") or {}
            code = error.get("code")
            message = bounded_text(error.get("message", "unknown error"))
            gate = "operator_required" if code == "extension_not_connected" else "transport_error"
            raise UploadError(gate, f"WebBridge {action} failed: {message}",
                              action=action, daemon_error={"code": code, "message": message})
        return reply.get("data")

    def file_inputs(self) -> list[dict[str, Any]]:
        data = self.command("evaluate", {"code": FILE_INPUT_PROBE})
        value = (data or {}).get("value")
        if not isinstance(value, list):
            raise UploadError("transport_error", "file input probe returned no list")
        return value

    def _probe(self, selector: str, body: str) -> Any:
        # json.dumps makes the selector a JS string literal; the code only reads the DOM.
        code = f"(() => {{ const els = Array.from(document.querySelectorAll({json.dumps(selector)})); {body} }})()"
        return (self.command("evaluate", {"code": code}) or {}).get("value")

    def selector_count(self, selector: str) -> int:
        """Number of elements the selector matches that are file inputs (hidden ones included).

        Not ``wait``: observed 2026-12-09, WebBridge ``wait`` treats a hidden
        input as unmatched (``timedOut`` with ``selectorMatches: 1``).
        """
        value = self._probe(selector, "return els.filter(e => e.matches('input[type=file]')).length;")
        return value if isinstance(value, int) else 0

    def attached_files(self, selector: str) -> list[dict[str, Any]]:
        value = self._probe(selector, "const e = els[0]; return e && e.files ? "
                                      "Array.from(e.files).map(f => ({name: f.name, size: f.size})) : [];")
        return value if isinstance(value, list) else []
