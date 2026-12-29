"""``media publish`` end to end: real FFmpeg renders, loopback platforms, no network."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading

import pytest

from test_direct import TARGETS, Clock, platforms
from test_upload import TOKEN, fake_daemon, fake_vimeo, serve
from test_youtube import fake_youtube, point_at
from trndsttr_media import cli, media, publish, upload
from trndsttr_media.platforms import PlatformError, validate_platform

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
    path = job({name: PACKAGED for name in ("youtube", "vimeo", "linkedin", "tiktok", "x")})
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


def make_cut(path, seconds):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size=90x160:rate=1:duration={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def test_tiktok_gets_its_own_longer_cut(job, tmp_path):
    make_cut(tmp_path / "long.mp4", 61)
    path = job({"tiktok": {**PACKAGED, "source": "long.mp4"}, "instagram": PACKAGED},
               clip="0:0.5", chapters=[{"time": "00:00", "title": "Intro"}])
    code, report = publish.run_job(path)
    items = by_platform(report)
    assert code == 0 and not any("warnings" in item for item in items.values())
    assert {name: item["deliverable"]["file"] for name, item in items.items()} == {
        "tiktok": "long.tiktok.mp4", "instagram": "master.instagram.mp4"}
    out = {name: json.loads((tmp_path / "job.out" / item["metadata"]).read_text()) for name, item in items.items()}
    assert out["tiktok"]["input"]["duration"] == pytest.approx(61, abs=0.1) and out["tiktok"]["chapters"] is None
    assert out["instagram"]["input"]["duration"] == pytest.approx(0.5, abs=0.1) and out["instagram"]["chapters"]


def test_a_tiktok_too_short_to_earn_warns_but_is_ready(job):
    code, report = publish.run_job(job({"tiktok": PACKAGED, "instagram": PACKAGED}))
    items = by_platform(report)
    assert code == 0 and "over 60s" in items["tiktok"]["warnings"][0] and "warnings" not in items["instagram"]


@pytest.mark.parametrize("seconds, earns", [(40, False), (60, False), (60.1, True), (None, True)])
def test_rewards_need_more_than_a_minute(seconds, earns):
    assert (media.reward_warning(publish.load_platform("tiktok"), seconds) is None) == earns
    assert media.reward_warning(publish.load_platform("youtube"), seconds) is None


@pytest.mark.parametrize("change, message", [
    ({"over_seconds": None}, "over_seconds is required"), ({"over_seconds": -1}, "over_seconds"),
    ({"source": "a blog"}, "https URL"), ({"evidence": "heard"}, "evidence")])
def test_reward_rules_need_a_number_and_a_source(change, message):
    profile = publish.load_platform("tiktok")
    profile["rewards"].update(change)
    with pytest.raises(PlatformError, match=message):
        validate_platform(profile, "tiktok")


@pytest.fixture(scope="module")
def titled(tmp_path_factory):
    """Three seconds of a still title, then five of moving footage."""
    path = tmp_path_factory.mktemp("titled") / "titled.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=navy:size=160x90:rate=30:duration=3",
                    "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=5", "-filter_complex",
                    "[0:v][1:v]concat=n=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_a_cut_that_opens_on_a_title_warns_until_the_title_is_skipped(job, titled, tmp_path, monkeypatch):
    shutil.copy(titled, tmp_path / "titled.mp4")
    measured = []
    original = media.opening_motion
    monkeypatch.setattr(media, "opening_motion", lambda *args: measured.append(args) or original(*args))
    cut = {**PACKAGED, "source": "titled.mp4"}
    code, report = publish.run_job(job({"youtube": cut, "instagram": cut, "vimeo": {**cut, "clip": "3:5"}}))
    items = by_platform(report)
    assert code == 0 and len(measured) == 2  # the shared cut is measured once
    for name in ("youtube", "instagram"):
        assert len(items[name]["warnings"]) == 1 and "open on the action" in items[name]["warnings"][0]
    assert "warnings" not in items["vimeo"]


def test_opening_motion_needs_footage_to_compare(clip, titled, tmp_path):
    opening, rest = media.opening_motion(titled)
    assert opening < 0.1 < rest
    assert media.opening_motion(clip) is None  # one second
    (tmp_path / "broken.mp4").write_bytes(b"not a video")
    assert media.opening_motion(tmp_path / "broken.mp4") is None


@pytest.mark.parametrize("motion, warns", [(None, False), ((0, 0), False), ((0.17, 0.91), True), ((0.5, 1), False),
                                           ((2, 1), False)])
def test_only_an_opening_quieter_than_the_rest_warns(motion, warns):
    assert (media.opening_warning(motion) is not None) == warns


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


DIRECT_JOB = {
    "instagram": {"privacy": "public", "synthetic_media": False},
    "bluesky": {"privacy": "public"},
    "tiktok": {"privacy": "draft"},
    "telegram": {"privacy": "chat", "target": TARGETS["telegram"]},
    "peertube": {"privacy": "unlisted", "target": TARGETS["peertube"]},
    "dailymotion": {"privacy": "private", "synthetic_media": False, "made_for_kids": False},
}


def direct_deps(world, **extra):
    clock = Clock()
    return upload.Deps(env={"INSTAGRAM_ACCESS_TOKEN": TOKEN, "INSTAGRAM_USER_ID": TARGETS["instagram"],
                            "BLUESKY_APP_PASSWORD": TOKEN, "BLUESKY_HANDLE": TARGETS["bluesky"],
                            "TIKTOK_ACCESS_TOKEN": TOKEN, "TELEGRAM_BOT_TOKEN": TOKEN,
                            "PEERTUBE_ACCESS_TOKEN": TOKEN, "DAILYMOTION_ACCESS_TOKEN": TOKEN,
                            "DAILYMOTION_PROFILE_ID": TARGETS["dailymotion"], **extra},
                       direct_connect=world.connect, sleep=clock.sleep, clock=clock)


def test_one_command_publishes_directly_and_repeats_nothing(job, encodes):
    path = job(DIRECT_JOB, tags=["a"])
    with platforms() as world:
        code, report = publish.run_job(path, live=True, deps=direct_deps(world))
        items = by_platform(report)
        assert code == 0, [(i["platform"], i["code"], i["message"]) for i in report["platforms"]]
        assert list(items) == list(DIRECT_JOB) and len(encodes) == 2
        assert {name: item["code"] for name, item in items.items()} == {
            **dict.fromkeys(DIRECT_JOB, "published"), "tiktok": "draft_sent"}
        assert world.posts["dailymotion"][0]["tags"] == ["a"] and world.posts["peertube"][0]["tags"] == ["a"]
        assert world.posts["peertube"][0]["privacy"] == 2
        sent = len(world.requests)
        code, report = publish.run_job(path, live=True, deps=direct_deps(world))
        assert code == 3 and len(world.requests) == sent and len(encodes) == 2  # the TikTok draft waits
        assert all(len(posts) == 1 for posts in world.posts.values())


def test_direct_uploads_overlap_and_one_crash_stays_alone(job, monkeypatch):
    names = ("bluesky", "telegram", "peertube")
    together = threading.Barrier(2, timeout=30)

    def fake(argv, deps):
        name = argv[argv.index("--platform") + 1]
        if name == "peertube":
            raise KeyError("a reply nobody expected")
        together.wait()  # passes only when both uploads run at the same time
        return {"success": True, "code": "published", "message": name}
    monkeypatch.setattr(publish, "_upload", fake)
    code, report = publish.run_job(job({name: DIRECT_JOB[name] for name in names}), live=True, deps=upload.Deps(env={}))
    items = by_platform(report)
    assert code == 1 and items["peertube"]["code"] == "local_failure" and "KeyError" in items["peertube"]["message"]
    assert items["bluesky"]["success"] and items["telegram"]["success"]


@pytest.mark.parametrize("block, env, surface", [
    ({}, {}, "webbridge"), ({}, {"TIKTOK_ACCESS_TOKEN": TOKEN}, "api"), ({"privacy": "draft"}, {}, "api"),
    ({"surface": "webbridge"}, {"TIKTOK_ACCESS_TOKEN": TOKEN}, "webbridge")])
def test_tiktok_goes_direct_as_soon_as_it_can(job, block, env, surface):
    assert publish.load_job(job({"tiktok": block}), env)["targets"]["tiktok"]["surface"] == surface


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
    ({"platforms": {"tiktok": {"privacy": "draft", "surface": "webbridge"}}}, "apply only to the api surface"),
    ({"platforms": {"spotify": {"target": "me"}}}, "apply only to the api surface"),
    ({"platforms": {"tiktok": {"privacy": "nobody"}}}, "privacy must be one of draft"),
    ({"platforms": {"vimeo": {"synthetic_media": "false"}}}, "must be of type bool"),
    ({"platforms": {"tiktok": {"source": ""}}}, "source must not be empty"),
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
