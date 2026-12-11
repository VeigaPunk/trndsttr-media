"""Offline tests for the AMR client and the generation orchestrators.

Every HTTP request goes to a loopback ``ThreadingHTTPServer`` started here;
nothing contacts OpenDesign, AMR or another network service.
"""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import threading
from contextlib import contextmanager
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from trndsttr_media import generate, media
from trndsttr_media.clients.amr import AMRClient, AMRError

# Deliberately not key-shaped: it proves redaction without looking like a credential.
MARKER = "inert-http-test-marker"

IMAGE_CAPABILITIES = {
    "edits": True, "max_input_images": 10,
    "profiles": {"generations": {"profiles": [{"aspect_ratio": "1:1", "resolution": "1K"}]}},
}
NATIVE_CATALOG = {"models": [
    {"model": "seedream-5.5", "kind": "image", "capabilities": IMAGE_CAPABILITIES},
    {"model": "nano-banana-3", "kind": "image", "capabilities": IMAGE_CAPABILITIES},
    {"model": "happywan-lite", "kind": "video", "capabilities": {
        "max_input_images": 1, "resolutions": {"values": ["720p", "480p"]},
        "durations": {"values": [1, 2]}}},
]}


def platform(*, cover=True, formats=("jpg", "png")):
    target = {"width": 200, "height": 200, "formats": list(formats), "max_bytes": 5_000_000}
    return {"id": "fixture", "generation": {"targets": {
        "cover": target if cover else None,
        "clip": {"width": 160, "height": 90, "aspect": "16:9"},
    }}}


def make_image(path: Path) -> bytes:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "color=c=0x336699:s=96x64", "-frames:v", "1", str(path)], check=True)
    return path.read_bytes()


def make_video(path: Path) -> bytes:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=size=160x90:rate=10:duration=1.0", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path.read_bytes()


@contextmanager
def serve(handler_cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


class FakeAMR:
    """One loopback server playing the router and its signed asset host."""

    def __init__(self, image: bytes, video: bytes):
        self.image, self.video = image, video
        self.calls: list[dict] = []
        self.download_auth: list[dict] = []
        self.upload_auth: list[dict] = []
        self.models = [
            {"id": model["model"], "enabled": True, "architecture": {
                "input_modalities": ["text", "image"], "output_modalities": [model["kind"]]}}
            for model in NATIVE_CATALOG["models"]
        ] + [
            {"id": "img-disabled", "enabled": False,
             "architecture": {"input_modalities": ["text"], "output_modalities": ["image"]}},
            {"id": "chat-only", "enabled": True,
             "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]}},
        ]
        self.image_mode = "b64"      # b64 | sync_url | task_url
        self.redirect = False
        self.video_status: str | None = None
        self.fail: tuple[int, dict] | None = None
        self.polls = 0
        self.base = ""

    def handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def reply(self, status, payload=None, *, body=None, headers=None):
                data = body if body is not None else (json.dumps(payload).encode() if payload is not None else b"")
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                if data:
                    self.wfile.write(data)

            def record(self, body=b""):
                entry = {"method": self.command, "path": self.path.split("?", 1)[0],
                         "raw_path": self.path,
                         "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body}
                fake.calls.append(entry)
                return entry

            def do_GET(self):
                entry = self.record()
                path = entry["path"]
                if path == "/v1/models":
                    return self.reply(200, {"data": fake.models})
                if path == "/api/v1/media/models":
                    return self.reply(200, NATIVE_CATALOG)
                if path.endswith("/content"):
                    if fake.redirect:
                        return self.reply(302, headers={"Location": fake.base + "/download/video"})
                    return self.reply(200, body=fake.video)
                if path.endswith("/asset.png") or path.endswith("/download/video"):
                    fake.download_auth.append(entry["headers"])
                    return self.reply(200, body=fake.image if path.endswith(".png") else fake.video)
                if "/images/tasks/" in path:
                    return self.reply(200, {"status": "succeeded",
                                            "assets": [{"url": fake.base + "/asset.png"}]})
                if "/videos/tasks/" in path:
                    fake.polls += 1
                    if fake.video_status:
                        return self.reply(200, {"status": fake.video_status})
                    return self.reply(200, {"status": "succeeded" if fake.polls >= 2 else "running"})
                return self.reply(404, {"error": "not_found"})

            def body(self):
                return self.rfile.read(int(self.headers.get("Content-Length") or 0))

            def do_POST(self):
                entry = self.record(self.body())
                path = entry["path"]
                if fake.fail:
                    return self.reply(*fake.fail)
                if path.endswith("/images/generations"):
                    if fake.image_mode == "b64":
                        return self.reply(200, {"data": [
                            {"b64_json": base64.b64encode(fake.image).decode()}]})
                    if fake.image_mode == "sync_url":
                        return self.reply(200, {"data": [{"url": fake.base + "/asset.png"}]})
                    return self.reply(202, {"task_id": "img-task"})
                if path.endswith("/images/edits"):
                    return self.reply(202, {"task_id": "img-task"})
                if path.endswith("/videos/tasks"):
                    return self.reply(202, {"task_id": "vid-task"})
                if path.endswith("/uploads"):
                    return self.reply(201, {"asset_id": "asset-1",
                                            "upload_url": fake.base + "/upload/asset-1"})
                if "/uploads/" in path and path.endswith("/commit"):
                    return self.reply(200, {"status": "ready"})
                return self.reply(404, {"error": "not_found"})

            def do_PUT(self):
                fake.upload_auth.append(self.record(self.body())["headers"])
                self.reply(200, {})

        return Handler

    @contextmanager
    def run(self):
        with serve(self.handler()) as base:
            self.base = base
            yield self


@pytest.fixture(scope="session")
def assets(tmp_path_factory):
    root = tmp_path_factory.mktemp("generate-assets")
    return {"image": make_image(root / "source.png"), "video": make_video(root / "source.mp4")}


@pytest.fixture(autouse=True)
def amr_key(monkeypatch):
    monkeypatch.setenv("AMR_API_KEY", MARKER)


@pytest.fixture
def fast_client(amr):
    return AMRClient(poll_interval=0.005)


@pytest.fixture
def amr(assets, monkeypatch):
    fake = FakeAMR(assets["image"], assets["video"])
    with fake.run():
        monkeypatch.setenv("AMR_BASE_URL", fake.base + "/v1")
        yield fake


def calls(fake: FakeAMR, method: str, path: str) -> list[dict]:
    return [c for c in fake.calls if c["method"] == method and c["path"] == path]


def posts(fake: FakeAMR, path: str) -> list[dict]:
    return calls(fake, "POST", path)


def body_of(call: dict) -> dict:
    return json.loads(call["body"] or b"{}")


# --------------------------------------------------------------------------- client


def test_list_models_filters_enabled_image_and_video(amr):
    client = AMRClient()
    models = client.list_models()
    assert {m["id"] for m in models} == {"seedream-5.5", "nano-banana-3", "happywan-lite"}
    assert all(set(m) == {"id", "input_modalities", "output_modalities"} for m in models)
    assert [m["id"] for m in client.list_models(kind="video")] == ["happywan-lite"]
    listing = calls(amr, "GET", "/v1/models")
    assert listing and listing[0]["headers"]["authorization"] == f"Bearer {MARKER}"


@pytest.mark.parametrize("status,body,code", [
    (401, {"error": {"message": f"bad credential: {MARKER}"}}, "auth_failed"),
    (402, {"error": {"message": "credits exhausted"}}, "quota_exceeded"),
    (403, {"error": {"message": "forbidden"}}, "auth_failed"),
    (404, {"error": {"message": "unknown model"}}, "model_not_found"),
    (429, {"error": {"message": "rate limited"}}, "rate_limited"),
    (429, {"error": "tier_limit_exceeded"}, "quota_exceeded"),
    (500, {"error": {"message": "boom"}}, "api_error"),
])
def test_client_maps_http_failures_to_stable_codes(amr, tmp_path, status, body, code):
    amr.fail = (status, body)
    out = tmp_path / "out.png"
    out.touch()
    with pytest.raises(AMRError) as exc:
        AMRClient().generate_image("seedream-5.5", "prompt", out)
    assert exc.value.code == code
    assert MARKER not in str(exc.value)


def test_missing_key_fails_on_the_first_request(monkeypatch):
    with FakeAMR(b"image", b"video").run() as fake:
        monkeypatch.setenv("AMR_BASE_URL", fake.base + "/v1")
        monkeypatch.delenv("AMR_API_KEY", raising=False)
        with pytest.raises(AMRError) as exc:
            AMRClient().list_models()
    assert exc.value.code == "auth_failed" and exc.value.exit_code == 3


def test_network_failure_is_typed(monkeypatch):
    monkeypatch.setenv("AMR_BASE_URL", "http://127.0.0.1:1/v1")
    with pytest.raises(AMRError) as exc:
        AMRClient(timeout=2).list_models()
    assert exc.value.code == "network_error"


def test_poll_timeout_is_typed(amr, tmp_path):
    amr.video_status = "running"
    out = tmp_path / "clip.mp4"
    out.touch()
    with pytest.raises(AMRError) as exc:
        AMRClient(poll_timeout=0.3, poll_interval=0.005).generate_video(
            "happywan-lite", "slow", out, duration_seconds=1)
    assert exc.value.code == "timeout"


def test_failed_remote_task_is_typed(amr, tmp_path):
    amr.video_status = "failed"
    out = tmp_path / "clip.mp4"
    out.touch()
    with pytest.raises(AMRError) as exc:
        AMRClient(poll_interval=0.005).generate_video(
            "happywan-lite", "fail", out, duration_seconds=1)
    assert exc.value.code == "job_failed" and "provider_task_id=vid-task" in str(exc.value)


# --------------------------------------------------------------------------- image


@pytest.mark.parametrize("suffix,codec", [("png", "png"), ("jpg", "mjpeg")])
def test_generate_image_sync_base64_normalizes_to_cover(amr, tmp_path, suffix, codec):
    out = tmp_path / f"cover.{suffix}"
    manifest = generate.generate_image(platform(formats=[suffix]), "cover", "a ceramic cup",
                                       "seedream-5.5", out)
    stream = media.video_stream(media.probe(out))
    assert (stream["width"], stream["height"], stream["codec_name"]) == (200, 200, codec)
    assert (manifest["kind"], manifest["role"], manifest["platform"]) == ("image", "cover", "fixture")
    assert manifest["provider_task_id"] is None and manifest["synthetic"] is True
    request = manifest["request"]
    assert (request["prompt"], request["width"], request["height"]) == ("a ceramic cup", 200, 200)
    output = manifest["output"]
    assert output["name"] == out.name
    assert output["bytes"] == out.stat().st_size
    assert output["sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert (output["width"], output["height"]) == (200, 200)
    assert any("scale" in step and "crop" in step for step in output["postprocess"])
    started, finished = (datetime.fromisoformat(manifest[key]) for key in ("started_at", "finished_at"))
    assert started <= finished
    sidecar = tmp_path / f"{out.name}.generation.json"
    assert json.loads(sidecar.read_text()) == manifest
    text = sidecar.read_text()
    assert MARKER not in text and str(tmp_path) not in text and "Authorization" not in text
    catalog = next(c for c in amr.calls if c["path"] == "/api/v1/media/models")
    assert "expand=schema" in catalog["raw_path"]
    submitted = posts(amr, "/api/v1/media/images/generations")[-1]
    assert submitted["headers"].get("idempotency-key")
    body = body_of(submitted)
    assert (body["model"], body["prompt"]) == ("seedream-5.5", "a ceramic cup")
    assert body["output"] == {"aspect_ratio": "1:1", "resolution": "1K"}


def test_large_named_jpeg_probes_as_youtube_cover(amr, tmp_path, fast_client):
    target = platform()
    target["generation"]["targets"]["cover"].update(width=3840, height=2160)
    amr.image_mode = "task_url"
    amr.image = make_image(tmp_path / "source.jpg")
    out = tmp_path / "youtube.jpg"
    manifest = generate.generate_image(target, "cover", "lake", "seedream-5.5", out, client=fast_client)
    stream = media.video_stream(media.probe(out))
    assert (stream["width"], stream["height"], stream["codec_name"]) == (3840, 2160, "mjpeg")
    assert manifest["provider_task_id"] == "img-task"


@pytest.mark.parametrize("mode,task_id", [("sync_url", None), ("task_url", "img-task")])
def test_image_url_download_never_sends_the_api_key(amr, tmp_path, fast_client, mode, task_id):
    amr.image_mode = mode
    out = tmp_path / "image.png"
    manifest = generate.generate_image(None, "cover", "no platform", "nano-banana-3", out,
                                       client=fast_client)
    stream = media.video_stream(media.probe(out))
    assert (stream["width"], stream["height"]) == (96, 64)
    assert manifest["platform"] is None and manifest["provider_task_id"] == task_id
    assert amr.download_auth and all("authorization" not in h for h in amr.download_auth)
    if mode == "task_url":
        assert calls(amr, "GET", "/api/v1/media/images/tasks/img-task")
    generated = posts(amr, "/api/v1/media/images/generations")[-1]
    assert generated["headers"]["authorization"] == f"Bearer {MARKER}"


def test_references_upload_edit_id_and_seed_are_recorded(amr, tmp_path, fast_client):
    ref_bytes = amr.image
    ref = tmp_path / "reference one.png"
    ref.write_bytes(ref_bytes)
    out = tmp_path / "image.png"
    manifest = generate.generate_image(None, "cover", "with a reference", "seedream-5.5", out,
                                       references=[ref], seed=4242, client=fast_client)
    assert manifest["request"]["references"] == [
        {"name": "reference one.png", "sha256": hashlib.sha256(ref_bytes).hexdigest()}]
    assert manifest["request"]["seed"] == 4242
    upload = posts(amr, "/api/v1/media/uploads")[-1]
    assert body_of(upload) == {"size_bytes": len(ref_bytes), "mime_type": "image/png"}
    assert calls(amr, "PUT", "/upload/asset-1")[-1]["body"] == ref_bytes and amr.upload_auth
    assert all("authorization" not in headers for headers in amr.upload_auth)
    assert posts(amr, "/api/v1/media/uploads/asset-1/commit")
    edit = posts(amr, "/api/v1/media/images/edits")[-1]
    body = body_of(edit)
    assert body["images"] == ["asset-1"] and body["seed"] == 4242


def test_secret_in_prompt_is_rejected_before_submission(amr, tmp_path):
    with pytest.raises(media.MediaError) as exc:
        generate.generate_image(None, "cover", f"accidental paste: {MARKER}", "seedream-5.5", tmp_path / "x.png")
    assert MARKER not in str(exc.value)
    assert not amr.calls and list(tmp_path.iterdir()) == []


def test_image_rejects_null_cover_and_unsupported_format(amr, tmp_path):
    for target, name in [(platform(cover=False), "a.png"), (platform(formats=["webp"]), "b.png")]:
        with pytest.raises(media.MediaError):
            generate.generate_image(target, "cover", "x", "seedream-5.5", tmp_path / name)
    assert not posts(amr, "/api/v1/media/images/generations")
    assert not (tmp_path / "a.png").exists() and not (tmp_path / "b.png").exists()


# --------------------------------------------------------------------------- video


def test_generate_video_polls_downloads_raw_bytes_and_records_task(amr, tmp_path, fast_client):
    out = tmp_path / "clip.mp4"
    manifest = generate.generate_video(platform(), "slow pan", "happywan-lite", out,
                                       duration_seconds=1, seed=7, client=fast_client)
    assert out.read_bytes() == amr.video
    stream = media.video_stream(media.probe(out))
    assert (stream["width"], stream["height"]) == (160, 90)
    assert (manifest["kind"], manifest["role"], manifest["provider_task_id"]) == (
        "video", "clip", "vid-task")
    assert manifest["request"]["duration_seconds"] == 1 and manifest["request"]["seed"] == 7
    assert manifest["output"]["sha256"] == hashlib.sha256(amr.video).hexdigest()
    assert manifest["output"]["bytes"] == len(amr.video)
    assert manifest["output"]["duration_seconds"] == pytest.approx(1.0, abs=0.2)
    assert calls(amr, "GET", "/api/v1/media/videos/tasks/vid-task")
    content = calls(amr, "GET", "/api/v1/media/videos/tasks/vid-task/content")[-1]
    assert content["headers"]["authorization"] == f"Bearer {MARKER}"
    submitted = posts(amr, "/api/v1/media/videos/tasks")[-1]
    assert submitted["headers"].get("idempotency-key")
    body = body_of(submitted)
    assert (body["duration"], body["ratio"], body["resolution"]) == (1, "16:9", "480p")
    text = (tmp_path / "clip.mp4.generation.json").read_text()
    assert MARKER not in text and str(tmp_path) not in text


def test_video_reference_uses_first_frame_instead_of_fixed_ratio(amr, tmp_path, fast_client):
    ref = tmp_path / "start.png"
    ref.write_bytes(amr.image)
    generate.generate_video(platform(), "pan", "happywan-lite", tmp_path / "clip.mp4",
                            references=[ref], duration_seconds=1, client=fast_client)
    body = body_of(posts(amr, "/api/v1/media/videos/tasks")[-1])
    assert body["images"] == [{"asset_id": "asset-1", "role": "first_frame"}]
    assert "ratio" not in body


def test_unsupported_duration_is_not_silently_changed_or_billed(amr, tmp_path, fast_client):
    with pytest.raises(AMRError) as exc:
        generate.generate_video(None, "pan", "happywan-lite", tmp_path / "clip.mp4",
                                duration_seconds=3, client=fast_client)
    assert exc.value.code == "invalid_arguments"
    assert not posts(amr, "/api/v1/media/videos/tasks")


def test_video_content_redirect_is_downloaded_without_the_api_key(amr, tmp_path, fast_client):
    amr.redirect = True
    out = tmp_path / "clip.mp4"
    generate.generate_video(None, "redirected", "happywan-lite", out,
                            duration_seconds=1, client=fast_client)
    assert out.read_bytes() == amr.video
    assert amr.download_auth and all("authorization" not in h for h in amr.download_auth)


# --------------------------------------------------------------------------- failures


@pytest.mark.parametrize("suffix", ["", ".generation.json"])
def test_existing_asset_or_sidecar_prevents_paid_request(amr, tmp_path, suffix):
    existing = tmp_path / f"cover.png{suffix}"
    existing.write_bytes(b"keep")
    with pytest.raises(media.MediaError):
        generate.generate_image(None, "cover", "x", "seedream-5.5", tmp_path / "cover.png")
    assert existing.read_bytes() == b"keep"
    assert not amr.calls


def test_failed_manifest_write_removes_unattributed_asset(amr, tmp_path, monkeypatch):
    def fail_write(*args):
        raise OSError("disk full")

    monkeypatch.setattr(media, "write_json_atomic", fail_write)
    with pytest.raises(OSError, match="disk full"):
        generate.generate_image(None, "cover", "x", "seedream-5.5", tmp_path / "cover.png")
    assert list(tmp_path.iterdir()) == []


def test_failed_generation_leaves_no_partial_output(amr, tmp_path):
    amr.fail = (429, {"error": {"message": "slow down"}})
    work = tmp_path / "work"
    work.mkdir()
    with pytest.raises(AMRError) as exc:
        generate.generate_image(None, "cover", "x", "seedream-5.5", work / "cover.png")
    assert exc.value.code == "rate_limited"
    assert list(work.iterdir()) == []


def test_paid_job_processing_failure_reports_id_without_host_path(amr, tmp_path, fast_client):
    amr.image = b"invalid still image"
    amr.image_mode = "task_url"
    with pytest.raises(AMRError) as exc:
        generate.generate_image(None, "cover", "x", "seedream-5.5", tmp_path / "cover.png", client=fast_client)
    message = str(exc.value)
    assert "provider_task_id=img-task" in message and MARKER not in message and str(tmp_path) not in message
    assert list(tmp_path.iterdir()) == []


def test_invalid_provider_image_is_cleaned_up(amr, tmp_path):
    amr.image = b"this is not a still image"
    work = tmp_path / "bad"
    work.mkdir()
    with pytest.raises(media.MediaError):
        generate.generate_image(None, "cover", "x", "seedream-5.5", work / "cover.png")
    assert list(work.iterdir()) == []
