"""``media publish`` end to end: real FFmpeg renders, loopback platforms, no network."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from test_upload import TOKEN, fake_daemon, fake_vimeo, serve
from test_youtube import fake_youtube, point_at
from trndsttr_media import cli, media, publish, upload

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not on PATH")


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("source") / "master.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=1",
                    "-f", "lavfi", "-i", "sine=duration=1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


@pytest.fixture
def job(tmp_path, clip):
    shutil.copy(clip, tmp_path / "master.mp4")

    def write(platforms, **shared):
        path = tmp_path / "job.json"
        path.write_text(json.dumps({"kind": "media-publish-job", "schema_version": 1, "source": "master.mp4",
                                    "title": "Demo", "platforms": platforms, **shared}))
        return path
    return write


@pytest.fixture
def encodes(monkeypatch):
    """Counts the FFmpeg encodes behind media.render."""
    calls = []
    original = media.run_argv

    def counting(argv, **kwargs):
        if "libx264" in argv:
            calls.append(argv)
        return original(argv, **kwargs)
    monkeypatch.setitem(media.render.__kwdefaults__, "runner", counting)
    return calls


def by_platform(report):
    return {item["platform"]: item for item in report["platforms"]}


PACKAGED = {"surface": "none"}


def test_platforms_share_encodes_and_a_second_run_encodes_nothing(job, encodes):
    path = job({name: PACKAGED for name in ("youtube", "vimeo", "pornhub", "tiktok", "x")})
    code, report = publish.run_job(path)
    assert code == 0 and len(encodes) == 2  # one landscape, one portrait
    assert [item["deliverable"]["work"] for item in report["platforms"]] == [
        "encoded", "copied", "copied", "encoded", "copied"]
    before = {file: file.stat().st_mtime_ns for file in (path.parent / "job.out").iterdir()
              if file.name != "publish.json"}
    code, report = publish.run_job(path)
    assert code == 0 and len(encodes) == 2
    assert {item["deliverable"]["work"] for item in report["platforms"]} == {"reused"}
    assert before == {file: file.stat().st_mtime_ns for file in before}


def test_changed_source_is_encoded_again_but_an_edited_file_is_kept(job, encodes, tmp_path):
    path = job({"vimeo": PACKAGED})
    publish.run_job(path)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=30:duration=1",
                    "-pix_fmt", "yuv420p", str(tmp_path / "master.mp4")], check=True)
    code, report = publish.run_job(path)
    assert code == 0 and report["platforms"][0]["deliverable"]["work"] == "encoded" and len(encodes) == 2
    output = tmp_path / "job.out" / "master.vimeo.mp4"
    output.write_bytes(b"edited by hand")
    code, report = publish.run_job(path)
    assert code == 2 and "refusing to overwrite" in report["platforms"][0]["message"]
    assert output.read_bytes() == b"edited by hand"


def test_live_run_is_idempotent_across_platforms(job, monkeypatch):
    vimeo_handler, vimeo_state = fake_vimeo()
    tube_handler, tube_state = fake_youtube()
    daemon, calls = fake_daemon(page_url=upload.ENTRY_URLS["x"], inputs=1)
    path = job({"youtube": {"privacy": "private", "synthetic_media": False},
                "vimeo": {"privacy": "nobody"}, "x": {}}, title="-Demo", tags=["a", "b"], description="D")
    with serve(vimeo_handler) as vimeo_base, serve(tube_handler) as tube_base, serve(daemon) as daemon_base:
        point_at(monkeypatch, tube_base)
        monkeypatch.setattr(upload.wb, "DEFAULT_DAEMON", daemon_base)
        deps = upload.Deps(env={"YOUTUBE_ACCESS_TOKEN": TOKEN, "VIMEO_ACCESS_TOKEN": TOKEN},
                           vimeo_api_base=vimeo_base, vimeo_allow_loopback_http=True)
        code, report = publish.run_job(path, live=True, deps=deps)
        assert code == 0
        assert {name: item["code"] for name, item in by_platform(report).items()} == {
            "youtube": "upload_accepted", "vimeo": "transfer_verified", "x": "attached"}
        assert tube_state["create_body"]["snippet"] == {
            "title": "-Demo", "description": "D", "tags": ["a", "b"], "categoryId": "10"}
        assert vimeo_state["create_body"]["name"] == "-Demo"
        sent = (len(tube_state["requests"]), len(vimeo_state["requests"]), len(calls))
        code, report = publish.run_job(path, live=True, deps=deps)
    assert (len(tube_state["requests"]), len(vimeo_state["requests"]), len(calls)) == sent
    assert code == 3  # X still waits for the operator to finish the handoff
    assert {name: item["code"] for name, item in by_platform(report).items()} == {
        "youtube": "already_uploaded", "vimeo": "already_uploaded", "x": "already_handed_off"}
    assert TOKEN not in (path.parent / "job.out" / "publish.json").read_text()


def test_one_stopped_platform_does_not_hold_back_the_next(job):
    handler, state = fake_vimeo()
    path = job({"youtube": {"synthetic_media": False}, "vimeo": {"privacy": "nobody"}})
    with serve(handler) as base:
        deps = upload.Deps(env={"VIMEO_ACCESS_TOKEN": TOKEN}, vimeo_api_base=base, vimeo_allow_loopback_http=True)
        code, report = publish.run_job(path, live=True, deps=deps)
    items = by_platform(report)
    assert code == 3 and items["youtube"]["code"] == "unavailable" and items["vimeo"]["success"]


def test_dry_run_sends_nothing_and_prints_the_command(job):
    def refuse(*_):
        raise AssertionError("dry run opened a connection")
    deps = upload.Deps(env={}, vimeo_connect=refuse)
    code, report = publish.run_job(job({"vimeo": {"privacy": "nobody"}, "tiktok": {}}), deps=deps)
    items = by_platform(report)
    assert code == 0 and {item["code"] for item in items.values()} == {"dry_run"}
    assert items["tiktok"]["command"].startswith("media upload webbridge attach --platform tiktok")


@pytest.mark.parametrize("change, message", [
    ({"platforms": {"myspace": {}}}, "unknown platform"),
    ({"platforms": {"vimeo": {"titel": "x"}}}, "unknown keys: titel"),
    ({"platforms": {"tiktok": {"privacy": "nobody"}}}, "apply only to the api surface"),
    ({"platforms": {"vimeo": {"synthetic_media": "false"}}}, "must be of type bool"),
    ({"title": " "}, "needs a title"),
    ({"schema_version": 2}, "schema_version 1"),
])
def test_job_errors_surface_before_any_work(job, encodes, change, message):
    path = job({"vimeo": {}})
    path.write_text(json.dumps({**json.loads(path.read_text()), **change}))
    with pytest.raises(media.MediaError, match=message):
        publish.run_job(path)
    assert encodes == [] and not (path.parent / "job.out").exists()


def test_cli_requires_both_confirmations(job, capsys):
    path = str(job({"vimeo": PACKAGED}))
    assert cli.main(["publish", path, "--execute"]) == 2
    assert cli.main(["publish", path, "--only", "vimeo"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


def test_render_reuse_is_opt_in(clip, tmp_path, capsys):
    argv = ["render", str(clip), "--platform", "vimeo", "--out", str(tmp_path / "o.mp4")]
    assert cli.main(argv) == 0 and cli.main(argv) == 2
    capsys.readouterr()
    assert cli.main([*argv, "--reuse"]) == 0
    assert json.loads(capsys.readouterr().out)["reused"] == "o.mp4"


def test_reuse_never_replaces_a_foreign_poster(clip, tmp_path):
    platform = publish.load_platform("vimeo")
    out, poster = tmp_path / "o.mp4", tmp_path / "p.png"
    assert media.render(clip, out, platform)[0] == 0
    poster.write_bytes(b"mine")
    with pytest.raises(media.MediaError, match="p.png"):
        media.render(clip, out, platform, poster_at=0.5, poster_out=poster, reuse=True)
    poster.unlink()
    assert media.render(clip, out, platform, poster_at=0.5, poster_out=poster, reuse=True)[0] == 0
    code, report = media.render(clip, out, platform, poster_at=0.5, poster_out=poster, reuse=True)
    assert code == 0 and report["reused"] == "o.mp4"
