"""The one publish protocol every direct platform client follows.

A client splits its platform's API into two steps:

``upload``   moves the bytes and continues from saved state. Nothing is visible to anyone yet, so it
             may be repeated, resumed or started over at will.
``publish``  the single request that creates the post. It is sent once. When its answer is lost,
             ``recover`` asks the platform what happened; a client that cannot ask leaves the
             ledger entry at ``creating`` and the operator looks first.

:func:`send` drives both and writes each transition to the publish ledger before acting on it.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar
from urllib.parse import urlsplit

from .common import MediaFile, UploadError, bounded_text
from .http import NetworkFailure, Response, Transport, multipart

if TYPE_CHECKING:
    from ..ledger import Attempt

MIME = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}
GONE = (404, 409, 410, 416)  # answers of an upload session that no longer continues


@dataclass(frozen=True)
class Post:
    """What the operator asked for, already checked against the platform's limits."""

    file: MediaFile
    title: str
    text: str
    description: str | None
    privacy: str
    tags: tuple[str, ...] = ()
    synthetic: bool | None = None
    made_for_kids: bool | None = None
    width: int | None = None
    height: int | None = None

    @property
    def mime(self) -> str:
        return MIME.get(self.file.path.suffix.lower(), "video/mp4")

    def digest(self) -> str:
        """Identity of everything but the bytes, so changed text never reuses a session opened with the old."""
        words = {key: value for key, value in asdict(self).items() if key != "file"}
        return hashlib.sha256(json.dumps(words, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Sent:
    """The platform acknowledged the post, or holds it as a draft for the operator to finish."""

    remote_id: str
    url: str | None = None
    draft: bool = False
    notes: tuple[str, ...] = ()


class MediaRejected(UploadError):
    """The platform gave up on the uploaded media, so the next run has to start over."""


def step(method: str, url: str, purpose: str, **details: Any) -> dict[str, Any]:
    return {"method": method, "url": url, "purpose": purpose, **details}


@dataclass(kw_only=True)
class Channel(Transport):
    """Base of the platform clients; the class attributes are the platform's component map."""

    platform: ClassVar[str]
    token_env: ClassVar[str]
    token_help: ClassVar[str]
    target_env: ClassVar[str | None] = None
    target_help: ClassVar[str | None] = None
    privacy: ClassVar[tuple[str, ...]]
    text_limit: ClassVar[int | None] = None
    docs: ClassVar[tuple[str, ...]]
    api: ClassVar[str] = ""
    recovers: ClassVar[bool] = False
    needs_kids_answer: ClassVar[bool] = False

    token: str = ""
    target: str = ""
    timeout: float = 300.0
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.time
    save: Callable[[dict[str, Any]], None] = field(default=lambda state: None)

    # -- the platform's part ---------------------------------------------
    def check_target(self) -> None:
        """Raise when the target is not of the documented form."""

    def measure(self, text: str) -> int:
        """Length of ``text`` the way the platform counts it."""
        return len(text)

    def needs_synthetic_answer(self, post: Post) -> bool:
        return False

    def steps(self, post: Post) -> list[dict[str, Any]]:
        """The requests of a live run, for the dry-run plan."""
        raise NotImplementedError

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        raise NotImplementedError

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        raise NotImplementedError

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        """What became of an unanswered publish; None when it certainly did not happen."""
        raise NotImplementedError

    # -- shared plumbing -------------------------------------------------
    def _loggable(self, host: str, path: str) -> str | None:
        return path if host == urlsplit(self.api).hostname else None

    def auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def call(self, method: str, url: str, what: str, *, ok: Iterable[int] = (200, 201), body: Any = None,
             headers: dict[str, str] | None = None, **request: Any) -> Response:
        """One request with a JSON ``body`` when given; any status outside ``ok`` raises."""
        headers = self.auth() if headers is None else dict(headers)
        if body is not None:
            headers["Content-Type"] = "application/json; charset=UTF-8"
            request["body"] = json.dumps(body, ensure_ascii=False).encode()
        try:
            resp = self._request(method, url, headers, **request)
        except NetworkFailure as exc:
            raise UploadError("network_error", f"network failure during {what}: {exc}",
                              request_sent=exc.sent) from None
        if resp.status not in ok:
            raise self.error(resp, what)
        return resp

    def json(self, method: str, url: str, what: str, **kw: Any) -> dict[str, Any]:
        resp = self.call(method, url, what, **kw)
        payload = resp.json()
        if not isinstance(payload, dict):
            raise UploadError("api_error", f"{self.platform} {what} returned unexpected JSON",
                              response_status=resp.status)
        return payload

    def send_file(self, method: str, url: str, what: str, post: Post, *, headers: dict[str, str],
                  offset: int = 0, length: int | None = None, form: dict[str, str] | None = None,
                  part: str = "file", **kw: Any) -> Response:
        """Stream a byte range of the file, raw or as the last part of a multipart ``form``."""
        length = post.file.size - offset if length is None else length
        wrap = (b"", b"")
        headers = dict(headers)
        if form is not None:
            framing, wrap = multipart(form, part, post.file.name, post.mime, secrets.token_hex(16))
            headers |= framing
        else:
            headers.setdefault("Content-Type", post.mime)
        with post.file.path.open("rb") as handle:
            handle.seek(offset)
            return self.call(method, url, what, headers=headers, stream=(handle, length), wrap=wrap, **kw)

    def error(self, resp: Response, what: str) -> UploadError:
        info: dict[str, Any] = {"http_status": resp.status, "step": what}
        reason = _reason(resp.json())
        if reason:
            info["platform_message"] = bounded_text(self.redact(reason))
        name = self.platform
        if resp.status == 401:
            return UploadError("auth_failed", f"{name} rejected the credentials during {what}", **info)
        if resp.status == 429:
            return UploadError("rate_limited", f"{name} rate limited {what}; stop and retry later", **info)
        if resp.status == 403:
            return UploadError("operator_required", f"{name} refused {what}", **info)
        return UploadError("api_error", f"{name} {what} failed with HTTP {resp.status}", **info)

    def redact(self, text: str) -> str:
        return text.replace(self.token, "<token>") if self.token else text

    def trusted(self, url: Any, *domains: str) -> str:
        """An upload URL the platform handed out, refused unless it stays on the platform."""
        host = (urlsplit(url).hostname or "") if isinstance(url, str) else ""
        if not any(host == domain or host.endswith(f".{domain}") for domain in domains):
            raise UploadError("api_error", f"{self.platform} returned an upload URL on an unexpected host", host=host)
        return url

    def wait(self, what: str, delays: Iterable[float]) -> Iterator[None]:
        """Yield after each delay; when they run out, stop with a code that asks for a rerun."""
        for delay in delays:
            self.sleep(delay)
            yield
        raise UploadError("still_processing", f"{self.platform} is still processing {what}; rerun the same "
                          "command later, nothing is sent twice")


def _reason(payload: Any) -> str | None:
    """The human-readable reason in the error shapes these platforms document."""
    if isinstance(payload, list) and payload:
        return _reason(payload[0])
    if not isinstance(payload, dict):
        return None
    for key in ("detail", "description", "message", "error_description", "error"):
        value = payload.get(key)
        if isinstance(value, dict):
            value = _reason(value)
        if isinstance(value, str) and value:
            return value
    return _reason(payload.get("errors"))


def poll_delays(first: float = 2.0, limit: float = 600.0, longest: float = 30.0) -> Iterator[float]:
    """Growing pauses that add up to about ``limit`` seconds."""
    spent = 0.0
    while spent < limit:
        yield first
        spent += first
        first = min(first * 1.5, longest)


def compose_text(channel: Channel, title: str, description: str | None, limit: int | None
                 ) -> tuple[str, list[str]]:
    """Title and description as one post text, or the title alone when both do not fit."""
    if limit is None:
        limit = 10**9
    if channel.measure(title) > limit:
        raise UploadError("invalid_arguments", f"the title is longer than {channel.platform}'s post text limit",
                          length=channel.measure(title), limit=limit)
    if not description:
        return title, []
    both = f"{title}\n\n{description}"
    if channel.measure(both) <= limit:
        return both, []
    return title, [f"title and description exceed {channel.platform}'s {limit} characters; only the title is posted"]


def send(channel: Channel, post: Post, attempt: Attempt, *, target: str | None) -> Sent:
    """Upload and publish ``post`` exactly once, continuing whatever an earlier run left."""
    state: dict[str, Any] = dict(attempt.resume or {})
    unanswered = bool(state) and (attempt.previous or {}).get("state") == "creating"

    def save(phase: str, **fields: Any) -> None:
        attempt.save(phase, resume=state, target=target, **fields)

    channel.save = lambda _state: save("partial")
    try:
        sent = channel.recover(post, state) if unanswered else None
    except MediaRejected:
        attempt.clear()
        raise
    if sent is None:
        if state.get("post") != post.digest():
            unanswered = False  # nothing was posted, so changed text starts over
        if not unanswered and (state.get("post") != post.digest() or state.get("expires", 0) < channel.clock()):
            state.clear()
        state.setdefault("post", post.digest())
        state.setdefault("expires", channel.clock() + 3600)
        try:
            if not unanswered:
                _upload(channel, post, state)
            state.setdefault("sent_at", channel.clock())
            save("creating")
            sent = channel.publish(post, state)
        except MediaRejected:
            attempt.clear()
            raise
        except UploadError as exc:
            status = exc.details.get("http_status")
            if (isinstance(status, int) and 400 <= status < 500) or exc.details.get("request_sent") is False:
                # Refused or never sent, so there is no post. Keep the uploaded media, if any, for the next run.
                state.pop("sent_at", None)
                if state.keys() <= {"post", "expires"} or status in GONE:
                    attempt.clear()
                else:
                    save("partial")
            raise
    attempt.save("handed_off" if sent.draft else "uploaded", remote_id=sent.remote_id, url=sent.url, target=target)
    return sent


def _upload(channel: Channel, post: Post, state: dict[str, Any]) -> None:
    """Upload with one more try: after a dropped connection it continues, after a lost session it restarts."""
    try:
        channel.upload(post, state)
    except MediaRejected:
        raise
    except UploadError as exc:
        fresh = {key: state[key] for key in ("post", "expires")}
        if exc.code == "api_error" and exc.details.get("http_status") in GONE and state != fresh:
            state.clear()
            state.update(fresh, expires=channel.clock() + 3600)
        elif exc.code != "network_error":
            raise
        channel.upload(post, state)
