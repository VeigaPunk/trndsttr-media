"""Meta Model API: Muse Video 2, one clip with sound per job.

The routes are POST /v1/videos, GET /v1/videos/{id} and GET /v1/videos/{id}/content.
See https://dev.meta.ai/docs/muse-video (accessed 2026-12-27).
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request

from .amr import AMRClient, AMRError, _http_error, trace_task

MODELS = ("muse-video-2.0",)
RATIOS = ("16:9", "9:16", "4:3", "3:4", "1:1", "21:9")
SECONDS = range(4, 31)
MAX_IMAGES = 20
PRICE_PER_SECOND_USD = 0.08  # Input video costs the same per second as generated video.
_WORD = re.compile(r"[a-z][a-z0-9_.\[\]]{0,63}")  # The only upstream text that reaches a message.


class MuseError(AMRError):
    label = "Muse"


def _mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise MuseError("invalid_arguments", "expected a PNG, JPEG or WebP reference")


def _word(value: Any) -> str | None:
    return value if isinstance(value, str) and _WORD.fullmatch(value) else None


def _check_tags(prompt: str, kind: str, count: int) -> None:
    """Muse learns what an input is for from its tag, and refuses a tag without an input."""
    named = {int(number) for number in re.findall(rf"@{kind}(\d+)", prompt)}
    wanted = set(range(1, count + 1))
    if named != wanted:
        tags = ", ".join(f"@{kind}{number}" for number in sorted(named ^ wanted))
        reason = "the prompt must say what each input is for" if wanted - named else "no such input was given"
        raise MuseError("invalid_arguments", f"{reason}: {tags}")


class MuseClient(AMRClient):
    provider = "muse"
    error = MuseError
    key_env, base_env, default_base = "MODEL_API_KEY", "MODEL_API_BASE_URL", "https://api.meta.ai/v1"
    done_status, max_poll_interval = "completed", 20.0

    def __init__(self, *, timeout: float = 120, poll_timeout: float = 1200, poll_interval: float = 10) -> None:
        super().__init__(timeout=timeout, poll_timeout=poll_timeout, poll_interval=poll_interval)

    def list_models(self, kind: str | None = None) -> list[dict[str, Any]]:
        """The documented video model; no request is made."""
        if kind not in (None, "image", "video"):
            raise MuseError("invalid_arguments", "expected image or video")
        return [] if kind == "image" else [
            {"id": model, "input_modalities": ["text", "image", "video", "audio"],
             "output_modalities": ["video", "audio"]} for model in MODELS]

    def generate_image(self, model: str, prompt: str, out: Path, **kwargs: Any) -> str | None:
        raise MuseError("model_not_found", "requested model unavailable for image generation")

    def _http_error(self, error: HTTPError, step: str) -> AMRError:
        if error.code != 400:
            return _http_error(error, step, MuseError)
        try:
            detail = json.loads(error.read(65536)).get("error")
        except (AttributeError, ValueError):
            detail = None
        detail = detail if isinstance(detail, dict) else {}
        if detail.get("code") == "content_policy_violation":
            return MuseError("content_policy_violation", f"{step} refused a reference or the prompt", status=400)
        param = _word(detail.get("param"))
        return MuseError("invalid_arguments", f"{step} refused" + (f" the field {param}" if param else ""), status=400)

    def _job_error(self, data: dict) -> AMRError:
        detail = data.get("error")
        detail = detail if isinstance(detail, dict) else {}
        advice = ("the same request may succeed if sent again" if detail.get("retryable") is True
                  else "change the prompt or the inputs before trying again")
        return MuseError(_word(detail.get("code")) or "job_failed", f"generation failed; {advice}")

    def generate_video(self, model: str, prompt: str, out: Path, *, duration_seconds: float, aspect=None,
                       references=(), seed=None, continue_from: str | None = None,
                       edit_from: str | None = None) -> str:
        # Everything the documentation rules out is refused here, before a job can be billed.
        if model not in MODELS:
            raise MuseError("model_not_found", "requested model unavailable for video generation")
        if duration_seconds not in SECONDS:
            raise MuseError("invalid_arguments", f"duration must be {SECONDS[0]} to {SECONDS[-1]} whole seconds")
        if aspect is not None and aspect not in RATIOS:
            raise MuseError("invalid_arguments", f"ratio must be one of {', '.join(RATIOS)}")
        if seed is not None:
            raise MuseError("invalid_arguments", "Muse Video has no seed")
        if len(references) > MAX_IMAGES:
            raise MuseError("invalid_arguments", f"at most {MAX_IMAGES} reference images")
        _check_tags(prompt, "Image", len(references))
        _check_tags(prompt, "Video", 1 if edit_from else 0)
        body: dict[str, Any] = {"model": model, "prompt": prompt, "duration": int(duration_seconds),
                                "resolution": "720p"}
        if aspect:
            body["ratio"] = aspect
        if references:
            images = [path.read_bytes() for path in references]
            body["reference_images"] = [
                {"image_url": f"data:{_mime(data)};base64,{base64.b64encode(data).decode()}"} for data in images]
        if continue_from:
            body["previous_video"] = {"video_id": self._id({"video_id": continue_from}, "video_id")}
        if edit_from:
            body["reference_videos"] = [{"video_id": self._id({"video_id": edit_from}, "video_id")}]
        task_id = self._id(self._json(self.base_url + "/videos", "video submit", body), "id")
        url = f"{self.base_url}/videos/{task_id}"
        with trace_task(task_id, MuseError):
            self._poll(url)
            self._download(Request(url + "/content"), out, video=True)
        return task_id
