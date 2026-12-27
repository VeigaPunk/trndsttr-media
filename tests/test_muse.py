"""Offline tests for Muse Video: the Meta Model API client and clips brought in from the Muse app.

The API is a loopback server that follows https://dev.meta.ai/docs/muse-video; nothing contacts Meta.
"""

from __future__ import annotations

import base64
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from trndsttr_media import cli, generate, media
from trndsttr_media.clients.muse import MuseClient, MuseError

MARKER = "inert-muse-test-marker"
MODEL = "muse-video-2.0"
CLIP = {"id": "fixture", "generation": {"targets": {"clip": {"width": 1080, "height": 1920, "aspect": "9:16"}}}}


@pytest.fixture(scope="session")
def clip(tmp_path_factory) -> bytes:
    path = tmp_path_factory.mktemp("muse") / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=72x128:rate=24:duration=1",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path.read_bytes()


class FakeMuse:
    def __init__(self, video: bytes) -> None:
        self.video, self.calls, self.polls = video, [], 0
        self.refuse: tuple[int, dict] | None = None
        self.job_error: dict | None = None

    def server(self) -> ThreadingHTTPServer:
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, status, body):
                data = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def record(self, body=b""):
                fake.calls.append((self.command, self.path, self.headers.get("Authorization"),
                                   json.loads(body) if body else None))

            def do_POST(self):
                self.record(self.rfile.read(int(self.headers["Content-Length"])))
                self.reply(*(fake.refuse or (200, {"id": "video_abc123", "status": "queued"})))

            def do_GET(self):
                self.record()
                if self.path.endswith("/content"):
                    return self.reply(200, fake.video)
                fake.polls += 1
                if fake.job_error:
                    return self.reply(200, {"status": "failed", "error": fake.job_error})
                self.reply(200, {"status": "completed" if fake.polls > 1 else "in_progress"})

        return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


@pytest.fixture
def muse(clip, monkeypatch):
    fake = FakeMuse(clip)
    server = fake.server()
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    monkeypatch.delenv("AMR_API_KEY", raising=False)
    monkeypatch.setenv("MODEL_API_KEY", MARKER)
    monkeypatch.setenv("MODEL_API_BASE_URL", f"http://127.0.0.1:{server.server_address[1]}/v1")
    yield fake
    server.shutdown()
    server.server_close()


def video(out: Path, prompt: str = "slow pan", seconds: float = 8, **kwargs) -> dict:
    kwargs.setdefault("client", MuseClient(poll_interval=0.005))
    return generate.generate_video(CLIP, prompt, MODEL, out, duration_seconds=seconds, **kwargs)


def submitted(fake: FakeMuse) -> dict:
    return next(body for method, _path, _auth, body in fake.calls if method == "POST")


def test_the_clip_follows_the_documented_job_flow(muse, tmp_path):
    out = tmp_path / "clip.mp4"
    manifest = video(out)
    assert out.read_bytes() == muse.video
    assert [(method, path) for method, path, _auth, _body in muse.calls] == [
        ("POST", "/v1/videos"), ("GET", "/v1/videos/video_abc123"), ("GET", "/v1/videos/video_abc123"),
        ("GET", "/v1/videos/video_abc123/content")]
    assert {auth for _method, _path, auth, _body in muse.calls} == {f"Bearer {MARKER}"}
    assert submitted(muse) == {"model": MODEL, "prompt": "slow pan", "duration": 8, "resolution": "720p",
                               "ratio": "9:16"}
    assert (manifest["provider"], manifest["model"], manifest["provider_task_id"], manifest["synthetic"]) == (
        "muse", MODEL, "video_abc123", True)
    assert MARKER not in (tmp_path / "clip.mp4.generation.json").read_text()


def test_the_model_id_selects_the_provider(monkeypatch):
    monkeypatch.setenv("AMR_API_KEY", "a")
    monkeypatch.setenv("MODEL_API_KEY", "b")
    assert generate.client_for(MODEL).provider == "muse"
    assert generate.client_for("happywan").provider == "amr"


def test_reference_images_travel_inline_in_order(muse, tmp_path):
    images = []
    for name, color in (("one.png", "red"), ("two.jpg", "blue")):
        images.append(tmp_path / name)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=32x32",
                        "-frames:v", "1", str(images[-1])], check=True)
    video(tmp_path / "clip.mp4", "Open on @Image1, end on @Image2.", references=images)
    urls = [entry["image_url"] for entry in submitted(muse)["reference_images"]]
    assert [url.split(",")[0] for url in urls] == ["data:image/png;base64", "data:image/jpeg;base64"]
    assert [base64.b64decode(url.split(",")[1]) for url in urls] == [path.read_bytes() for path in images]


@pytest.mark.parametrize("change,said", [
    ({"seconds": 3}, "duration"), ({"seconds": 31}, "duration"), ({"seconds": 4.5}, "duration"),
    ({"seed": 7}, "seed"), ({"prompt": "the cat from @Image1"}, "@Image1"),
    ({"prompt": "restyle @Video1"}, "@Video1"),
])
def test_what_the_documentation_rules_out_is_never_submitted(muse, tmp_path, change, said):
    with pytest.raises(MuseError, match=said) as exc:
        video(tmp_path / "clip.mp4", **change)
    assert exc.value.code == "invalid_arguments" and exc.value.exit_code == 2
    assert not muse.calls and not list(tmp_path.iterdir())


def test_an_unnamed_reference_is_refused(muse, tmp_path):
    image = tmp_path / "one.png"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=32x32", "-frames:v", "1", str(image)],
                   check=True)
    with pytest.raises(MuseError, match="what each input is for: @Image1"):
        video(tmp_path / "clip.mp4", references=[image])
    assert not muse.calls


def test_an_unsupported_ratio_is_refused(muse, tmp_path):
    with pytest.raises(MuseError, match="ratio"):
        MuseClient().generate_video(MODEL, "pan", tmp_path / "x.mp4", duration_seconds=8, aspect="4:5")
    assert not muse.calls


@pytest.mark.parametrize("option,prompt,field", [
    ("continue_from", "Continue the previous video.", {"previous_video": {"video_id": "video_abc123"}}),
    ("edit_from", "Restyle @Video1.", {"reference_videos": [{"video_id": "video_abc123"}]}),
])
def test_an_earlier_clip_is_named_by_its_job(muse, tmp_path, option, prompt, field):
    first = tmp_path / "first.mp4"
    made = video(first)
    muse.calls.clear()
    manifest = video(tmp_path / "second.mp4", prompt, **{option: first})
    assert field.items() <= submitted(muse).items()
    assert manifest["request"]["references"] == [
        {"name": "first.mp4", "sha256": made["output"]["sha256"], "role": option.removesuffix("_from"),
         "provider_task_id": "video_abc123"}]


def test_only_a_muse_api_clip_can_be_continued(muse, clip, tmp_path):
    saved = tmp_path / "saved.mp4"
    saved.write_bytes(clip)
    with pytest.raises(media.MediaError, match="readable generation manifest"):
        video(tmp_path / "a.mp4", continue_from=saved)
    generate.import_clip(None, saved, tmp_path / "app.mp4")
    with pytest.raises(media.MediaError, match="generated by Muse"):
        video(tmp_path / "a.mp4", continue_from=tmp_path / "app.mp4")
    with pytest.raises(media.MediaError, match="needs a Muse video model"):
        generate.generate_video(None, "pan", "happywan", tmp_path / "a.mp4", duration_seconds=5, continue_from=saved)
    assert not muse.calls


@pytest.mark.parametrize("status,error,code,exit_code", [
    (400, {"code": "content_policy_violation", "message": MARKER}, "content_policy_violation", 1),
    (400, {"param": "duration", "message": MARKER}, "invalid_arguments", 2),
    (401, {"code": "invalid_api_key"}, "auth_failed", 3),
    (429, {"message": "slow down"}, "rate_limited", 3),
])
def test_refusals_have_stable_codes(muse, tmp_path, status, error, code, exit_code):
    muse.refuse = (status, {"error": error})
    with pytest.raises(MuseError) as exc:
        video(tmp_path / "clip.mp4")
    assert (exc.value.code, exc.value.exit_code) == (code, exit_code)
    assert MARKER not in str(exc.value) and str(exc.value).startswith("Muse ")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("error,code,advice", [
    ({"code": "service_overloaded", "message": MARKER, "retryable": True}, "service_overloaded", "sent again"),
    ({"code": "content_policy_violation", "retryable": False}, "content_policy_violation", "change the prompt"),
    ({"code": "Bad Code\n", "retryable": False}, "job_failed", "change the prompt"),
])
def test_a_failed_job_says_whether_to_send_it_again(muse, tmp_path, error, code, advice):
    muse.job_error = error
    with pytest.raises(MuseError, match=advice) as exc:
        video(tmp_path / "clip.mp4")
    assert exc.value.code == code and "provider_task_id=video_abc123" in str(exc.value)
    assert MARKER not in str(exc.value)
    assert len([call for call in muse.calls if call[0] == "POST"]) == 1


def test_models_are_listed_with_only_the_muse_key(muse, capsys):
    assert cli.main(["generate", "models", "--kind", "video"]) == 0
    assert capsys.readouterr().out.split() == [MODEL]
    assert not muse.calls


def test_an_app_clip_gets_a_manifest_that_reaches_the_disclosure(clip, tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    saved, out = tmp_path / "from-app.mp4", tmp_path / "work.mp4"
    saved.write_bytes(clip)
    assert cli.main(["generate", "import", str(saved), "--out", str(out), "--platform", "youtube",
                     "--prompt", "a calm ocean", "--json"]) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert out.read_bytes() == clip == saved.read_bytes()
    assert (manifest["provider"], manifest["synthetic"], manifest["provider_task_id"]) == ("muse-app", True, None)
    assert manifest["output"]["sha256"] == media.sha256_file(out)
    document = tmp_path / "metadata.json"
    cli.main(["metadata", str(out), "--platform", "youtube", "--title", "Calm ocean",
              "--generated", f"{out}.generation.json", "--out", str(document)])
    declared = json.loads(document.read_text())["synthetic_media"]
    assert declared["declared"] is True and declared["assets"][0]["model"] == MODEL


def test_an_import_never_overwrites_or_renames_the_container(clip, tmp_path):
    saved = tmp_path / "from-app.mp4"
    saved.write_bytes(clip)
    with pytest.raises(media.MediaError, match="refusing to overwrite"):
        generate.import_clip(None, saved, saved)
    with pytest.raises(media.MediaError, match="must end in .mp4"):
        generate.import_clip(None, saved, tmp_path / "clip.mov")
    (tmp_path / "text.mp4").write_text("not a video")
    with pytest.raises(media.MediaError):
        generate.import_clip(None, tmp_path / "text.mp4", tmp_path / "out.mp4")
    assert sorted(path.name for path in tmp_path.iterdir()) == ["from-app.mp4", "text.mp4"]
