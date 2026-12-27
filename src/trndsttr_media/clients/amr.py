"""OpenDesign AMR: OpenAI-compatible model discovery and native media jobs.

The generation routes are siblings of /v1, not /v1/images or /v1/videos.
See https://open-design.ai/help/cloud-api/ (accessed 2026-12-11).
"""

from __future__ import annotations

import base64
import http.client
import json
import math
import os
import re
import shutil
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ..media import MediaError
from .common import EXIT_FAILED, EXIT_INVALID, EXIT_STOPPED, STOP_CODES

DEFAULT_BASE_URL = "https://amr-link.open-design.ai/v1"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
MODALITIES = {"text", "image", "video", "audio"}
JSON_LIMIT = 64 * 1024 * 1024  # Includes synchronous base64 images.


class AMRError(MediaError):
    """Safe to display; never include an upstream body, signed URL or headers."""

    def __init__(self, code: str, message: str, *, status: int | None = None) -> None:
        exit_code = EXIT_STOPPED if code in STOP_CODES else EXIT_FAILED
        super().__init__(f"AMR {code}: {message}", EXIT_INVALID if code == "invalid_arguments" else exit_code)
        self.code = code
        self.status = status


@contextmanager
def trace_task(task_id: str | None):
    """Keep an accepted job traceable if download or local processing fails."""
    try:
        yield
    except (MediaError, OSError) as exc:
        if task_id is None:
            raise
        if isinstance(exc, AMRError):
            # AMR errors are safe to display. FFmpeg and filesystem failures
            # below may contain absolute paths or other untrusted diagnostics.
            exc.args = (f"{exc} (provider_task_id={task_id})",)
            raise
        raise AMRError("asset_error", f"local processing failed (provider_task_id={task_id})") from None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _http_error(error: HTTPError, step: str) -> AMRError:
    status = error.code
    code = {401: "auth_failed", 403: "auth_failed", 402: "quota_exceeded",
            429: "rate_limited"}.get(status, "api_error")
    try:
        payload = json.loads(error.read(65536))
    except ValueError:
        payload = None
    detail = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(detail, dict):
        detail = detail.get("code") or detail.get("type")
    if detail in ("tier_limit_exceeded", "insufficient_quota", "quota_exceeded", "insufficient_balance"):
        code = "quota_exceeded"
    elif detail == "model_not_found" or (status == 404 and step in ("image submit", "video submit")):
        code = "model_not_found"
    return AMRError(code, f"{step} failed (HTTP {status})", status=status)


def _url_parts(url: str, *, allow_loopback: bool):
    try:
        parts = urlsplit(url)
        local = allow_loopback and parts.hostname in LOOPBACK
        if (parts.hostname and parts.username is None and not parts.fragment and
                (parts.scheme == "https" or (parts.scheme == "http" and local)) and
                not any(c.isspace() for c in url)):
            return parts
    except ValueError:
        pass
    raise AMRError("api_error", "expected an HTTPS URL without credentials")


def _resolution(value: str) -> float:
    # Image profiles use 1K, 1.5K, …; video profiles use 480p, 720p, …
    try:
        return float(value.rstrip("Kp"))
    except (AttributeError, ValueError):
        raise AMRError("api_error", "invalid resolution in media catalogue") from None


class AMRClient:
    def __init__(self, *, timeout: float = 120, poll_timeout: float = 720, poll_interval: float = 2) -> None:
        self._key = os.environ.get("AMR_API_KEY", "").strip()
        if not self._key:
            raise AMRError("auth_failed", "AMR_API_KEY is not set")
        self.base_url = (os.environ.get("AMR_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        parts = _url_parts(self.base_url, allow_loopback=True)
        if parts.query:
            raise AMRError("invalid_arguments", "AMR_BASE_URL cannot contain a query")
        self._loopback = parts.hostname in LOOPBACK
        self._native = self.base_url.removesuffix("/v1") + "/api/v1/media"
        self._opener = build_opener(_NoRedirect())
        if not all(math.isfinite(v) and v > 0 for v in (timeout, poll_timeout, poll_interval)):
            raise AMRError("invalid_arguments", "timeouts and poll interval must be positive and finite")
        self.timeout, self.poll_timeout, self.poll_interval = timeout, poll_timeout, poll_interval

    def _storage(self, url: str, **kwargs) -> Request:
        if not isinstance(url, str) or self._key in url:
            raise AMRError("api_error", "invalid storage URL")
        _url_parts(url, allow_loopback=self._loopback)
        return Request(url, **kwargs)  # Never attach API credentials to storage requests.

    @contextmanager
    def _open(self, request: Request, step: str, *, auth=True, redirect=False, timeout=None):
        if auth:
            request.add_unredirected_header("Authorization", f"Bearer {self._key}")
        try:
            try:
                response = self._opener.open(request, timeout=timeout or self.timeout)
            except HTTPError as exc:
                location = exc.headers.get("Location")
                if not (redirect and exc.code in (301, 302, 303, 307, 308) and location):
                    raise
                exc.close()
                # Only the authenticated video content endpoint may redirect, once.
                target = self._storage(urljoin(request.full_url, location))
                response = self._opener.open(target, timeout=self.timeout)
            with response:
                yield response
        except HTTPError as exc:
            with exc:
                raise _http_error(exc, step) from None
        except (OSError, http.client.HTTPException) as exc:
            reason = exc.reason if isinstance(exc, URLError) else exc
            code = "timeout" if isinstance(reason, TimeoutError) else "network_error"
            raise AMRError(code, f"{step} interrupted") from None
        except ValueError:
            raise AMRError("api_error", f"invalid URL or headers during {step}") from None

    def _json(self, url: str, step: str, payload: dict | None = None, *, timeout=None) -> dict:
        request = Request(url, headers={"Accept": "application/json"})
        if payload is not None:
            request.data = json.dumps(payload, allow_nan=False).encode()
            request.add_header("Content-Type", "application/json")
            request.add_header("Idempotency-Key", str(uuid.uuid4()))  # POSTs are never retried.
        with self._open(request, step, timeout=timeout) as response:
            raw = response.read(JSON_LIMIT + 1)
        if len(raw) > JSON_LIMIT:
            raise AMRError("api_error", f"{step} response too large")
        try:
            value = json.loads(raw)
        except ValueError:
            raise AMRError("api_error", f"invalid JSON during {step}") from None
        if not isinstance(value, dict):
            raise AMRError("api_error", f"expected an object during {step}")
        return value

    def _download(self, request: Request, out: Path, *, video=False) -> None:
        with self._open(request, "asset download", auth=video, redirect=video) as response, out.open("wb") as file:
            length = response.headers.get("Content-Length")
            shutil.copyfileobj(response, file, 1 << 20)
            if not file.tell() or (length and str(file.tell()) != length):
                raise AMRError("network_error", "incomplete asset download")

    def list_models(self, kind: str | None = None) -> list[dict[str, Any]]:
        """Filter on output modalities, not vision/video understanding support."""
        if kind not in (None, "image", "video"):
            raise AMRError("invalid_arguments", "expected image or video")
        rows = self._json(self.base_url + "/models", "model listing").get("data")
        if not isinstance(rows, list):
            raise AMRError("api_error", "invalid model listing")
        kinds = (kind,) if kind else ("image", "video")
        models = []
        for row in rows:
            if not isinstance(row, dict) or row.get("enabled") is False:
                continue
            model, arch = row.get("id"), row.get("architecture")
            if not isinstance(model, str) or self._key in model or not isinstance(arch, dict):
                continue
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", model):
                continue
            entry: dict[str, Any] = {"id": model}
            for field in ("input_modalities", "output_modalities"):
                values = arch.get(field)
                entry[field] = ([v for v in values if isinstance(v, str) and v in MODALITIES]
                                if isinstance(values, list) else [])
            if any(m in entry["output_modalities"] for m in kinds):
                models.append(entry)
        return models

    def _capabilities(self, model: str, kind: str, count: int) -> dict:
        rows = self._json(self._native + "/models?expand=schema", "media catalogue").get("models")
        if not isinstance(rows, list):
            raise AMRError("api_error", "invalid media catalogue")
        for row in rows:
            if not isinstance(row, dict) or row.get("model") != model or row.get("kind") != kind:
                continue
            if row.get("enabled") is False:
                break
            caps = row.get("capabilities") or {}
            if count and (count > caps.get("max_input_images", 0) or (kind == "image" and not caps.get("edits"))):
                raise AMRError("invalid_arguments", "reference images exceed model capabilities")
            return caps
        raise AMRError("model_not_found", f"requested model unavailable for {kind} generation")

    def _id(self, obj: dict, field: str) -> str:
        value = obj.get(field)
        if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,180}", value) or self._key in value:
            raise AMRError("api_error", f"missing or invalid {field}")
        return value

    def _upload(self, path: Path) -> str:
        with path.open("rb") as file:
            head = file.read(12)
            file.seek(0)
            if head.startswith(b"\x89PNG\r\n\x1a\n"):
                mime = "image/png"
            elif head.startswith(b"\xff\xd8\xff"):
                mime = "image/jpeg"
            elif head[:4] == b"RIFF" and head[8:] == b"WEBP":
                mime = "image/webp"
            else:
                raise AMRError("invalid_arguments", "expected a PNG, JPEG or WebP reference")
            size = os.fstat(file.fileno()).st_size
            created = self._json(self._native + "/uploads", "reference upload", {"size_bytes": size, "mime_type": mime})
            asset_id = self._id(created, "asset_id")
            put = self._storage(created.get("upload_url"), method="PUT", data=file,
                                headers={"Content-Type": mime, "Content-Length": str(size)})
            with self._open(put, "reference transfer", auth=False):
                pass
        committed = self._json(f"{self._native}/uploads/{asset_id}/commit", "reference commit", {})
        if committed.get("status") != "ready":
            raise AMRError("api_error", "reference upload was not accepted")
        return asset_id

    def _poll(self, url: str) -> dict:
        deadline = time.monotonic() + self.poll_timeout
        delay = self.poll_interval
        while (remaining := deadline - time.monotonic()) > 0:
            data = self._json(url, "task status", timeout=min(self.timeout, remaining))
            status = data.get("status")
            if status == "succeeded":
                return data
            if status in ("failed", "error", "cancelled", "canceled", "expired"):
                raise AMRError("job_failed", "generation task failed or was cancelled")
            if status not in ("queued", "pending", "running", "processing", "submitted", "in_progress"):
                raise AMRError("api_error", "unrecognized task status")
            time.sleep(max(0, min(delay, deadline - time.monotonic())))
            delay = min(delay * 2, 10)
        raise AMRError("timeout", "generation task did not finish before the deadline")

    def generate_image(self, model: str, prompt: str, out: Path, *, width=None, height=None,
                       references=(), seed=None) -> str | None:
        caps = self._capabilities(model, "image", len(references))
        operation = "edits" if references else "generations"
        body: dict[str, Any] = {"model": model, "prompt": prompt}
        if width and height:
            divisor = math.gcd(width, height)
            aspect = f"{width // divisor}:{height // divisor}"
            profiles = caps.get("profiles", {}).get(operation, {}).get("profiles", [])
            options = [p["resolution"] for p in profiles if p.get("aspect_ratio") == aspect]
            if options:
                body["output"] = {"aspect_ratio": aspect, "resolution": min(options, key=_resolution)}
        if seed is not None:
            body["seed"] = seed
        if references:
            body["images"] = [self._upload(path) for path in references]
        result = self._json(f"{self._native}/images/{operation}", "image submit", body)
        task_id = self._id(result, "task_id") if "task_id" in result else None
        with trace_task(task_id):
            if task_id:
                result = self._poll(f"{self._native}/images/tasks/{task_id}")
            entries = result.get("assets" if task_id else "data")
            if not isinstance(entries, list) or not entries or not isinstance(entries[0], dict):
                raise AMRError("api_error", "no generated image returned")
            encoded = entries[0].get("b64_json")
            if isinstance(encoded, str) and encoded:
                try:
                    out.write_bytes(base64.b64decode(encoded, validate=True))
                except ValueError:
                    raise AMRError("api_error", "invalid base64 image") from None
            else:
                self._download(self._storage(entries[0].get("url")), out)
        return task_id

    def generate_video(self, model: str, prompt: str, out: Path, *, duration_seconds: float,
                       aspect=None, references=(), seed=None) -> str:
        if not float(duration_seconds).is_integer() or duration_seconds <= 0:
            raise AMRError("invalid_arguments", "duration must be a positive whole number of seconds")
        caps = self._capabilities(model, "video", len(references))
        durations = caps.get("durations", {}).get("values")
        if durations and duration_seconds not in durations:
            raise AMRError("invalid_arguments", "duration not supported by the selected model")
        body: dict[str, Any] = {"model": model, "prompt": prompt, "duration": int(duration_seconds)}
        resolutions = caps.get("resolutions", {}).get("values")
        if resolutions:
            body["resolution"] = min(resolutions, key=_resolution)
        if seed is not None:
            body["seed"] = seed
        if references:
            role = "first_frame" if len(references) == 1 else "reference"
            body["images"] = [{"asset_id": self._upload(path), "role": role} for path in references]
        # Send the target ratio with references too: a first frame does not set the output
        # aspect (magi-2 falls back to its 16:9 default even for a 9:16 first frame).
        if aspect:
            body["ratio"] = aspect
        result = self._json(self._native + "/videos/tasks", "video submit", body)
        task_id = self._id(result, "task_id")
        url = f"{self._native}/videos/tasks/{task_id}"
        with trace_task(task_id):
            self._poll(url)
            self._download(Request(url + "/content"), out, video=True)
        return task_id
