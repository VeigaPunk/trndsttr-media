"""End-to-end tests for the `media` CLI on FFmpeg lavfi microfixtures (<2 s each)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from trndsttr_media import __version__
from trndsttr_media.cli import main

PLATFORM = {
    "schema_version": 1,
    "id": "fixture",
    "sources": [],
    "accepted_containers": ["mp4", "mov"],
    "video_codecs": ["h264"],
    "audio_codecs": ["aac"],
    "max_bytes": None,
    "max_duration_seconds": None,
    "metadata": {"title_max_chars": 20, "description_max_chars": 50, "tags_max_chars": None},
    "profiles": {
        "landscape": {"width": 320, "height": 180},
        "portrait": {"width": 180, "height": 320},
        "square": {"width": 240, "height": 240},
    },
    "default_frame": "landscape",
    "api": {"documented": False, "docs_url": ""},
    "notes": [],
}


@pytest.fixture(autouse=True)
def platforms_env(tmp_path, monkeypatch):
    directory = tmp_path / "platforms"
    directory.mkdir()
    (directory / "fixture.json").write_text(json.dumps(PLATFORM))
    (directory / "short.json").write_text(json.dumps({**PLATFORM, "id": "short", "max_duration_seconds": 1.0}))
    (directory / "tiny.json").write_text(json.dumps({**PLATFORM, "id": "tiny", "max_bytes": 1000}))
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(directory))
    return directory


@pytest.fixture(scope="session")
def src(tmp_path_factory):
    """2 s 320x240 (4:3) h264/aac mp4: compatible codecs, but not any fixture frame."""
    out = tmp_path_factory.mktemp("cli-fixtures") / "src.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=2",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)],
        check=True,
    )
    return out


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def run_json(capsys, *argv):
    code, out, err = run(capsys, *argv)
    assert code == 0, err
    return json.loads(out)


def ffprobe(path: Path) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def video(probe: dict) -> dict:
    return next(s for s in probe["streams"] if s["codec_type"] == "video")


# ---------------------------------------------------------------- surface


def test_version(capsys):
    code, out, _ = run(capsys, "--version")
    assert code == 0 and __version__ in out


@pytest.mark.parametrize("command", ["probe", "plan", "render", "verify", "loudness", "metadata", "generate",
                                     "release"])
def test_help_for_every_subcommand(capsys, command):
    code, out, _ = run(capsys, command, "--help")
    assert code == 0 and f"media {command}" in out


def test_python_dash_m_entrypoint():
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    result = subprocess.run([sys.executable, "-m", "trndsttr_media", "--version"], capture_output=True, text=True,
                            env=env)
    assert result.returncode == 0 and __version__ in result.stdout


def test_unknown_platform_lists_ids(capsys, src):
    code, _, err = run(capsys, "plan", src, "--platform", "nope")
    assert code == 2 and "available: fixture, short, tiny" in err


def test_missing_input(capsys, tmp_path):
    code, _, err = run(capsys, "probe", tmp_path / "missing.mp4", "--json")
    assert code != 0 and "input not found" in err


def test_probe_keeps_ffprobe_layout(capsys, src):
    data = run_json(capsys, "probe", src, "--json")
    assert set(data) == {"streams", "format"}
    v = video(data)
    assert (v["codec_name"], v["width"], v["height"], v["pix_fmt"]) == ("h264", 320, 240, "yuv420p")
    audio = next(s for s in data["streams"] if s["codec_type"] == "audio")
    assert audio["sample_rate"] == 48000
    assert data["format"]["duration"] == pytest.approx(2.0, abs=0.1)
    assert "filename" not in data["format"]


# ---------------------------------------------------------------- plan


def test_plan_echoes_decisions(capsys, src):
    plan = run_json(capsys, "plan", src, "--platform", "fixture", "--frame", "square", "--fit", "cover",
                    "--clip", "0.25:1.5", "--poster-at", "0.5", "--json")
    assert plan["action"] == "transcode"
    decisions = plan["decisions"]
    assert decisions["frame"] == "square"
    assert decisions["fit"] == "cover"
    assert decisions["clip"] == {"start": 0.25, "duration": 1.5}
    assert decisions["poster_at"] == 0.5
    assert decisions["target"] == {"width": 240, "height": 240}
    assert decisions["scale"] is True
    # Music support adds kind/wrap/cover; video plans keep their meaning.
    assert decisions.get("kind", "video") == "video"
    assert decisions.get("wrap", False) is False
    assert decisions.get("cover") is None


@pytest.mark.parametrize("clip", ["abc", "-1:1", "0:0", "0:-1", "3:1"])
def test_plan_rejects_bad_clip(capsys, src, clip):
    code, _, err = run(capsys, "plan", src, "--platform", "fixture", f"--clip={clip}")
    assert code == 2 and "clip" in err


def test_plan_max_duration(capsys, src):
    code, _, err = run(capsys, "plan", src, "--platform", "short")
    assert code == 2 and "max_duration_seconds" in err
    assert run(capsys, "plan", src, "--platform", "short", "--clip", "0:0.8")[0] == 0
    assert run(capsys, "plan", src, "--platform", "fixture")[0] == 0


# ---------------------------------------------------------------- render


def test_render_remux_manifest(capsys, tmp_path):
    source = tmp_path / "land.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=1",
                    "-f", "lavfi", "-i", "sine=duration=1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(source)], check=True)
    out = tmp_path / "deep" / "dir" / "out.mp4"
    manifest = run_json(capsys, "render", source, "--platform", "fixture", "--out", out)
    assert manifest["action"] == "remux"
    args = manifest["command"]["args"]
    for flag in (["-map", "0:v:0"], ["-map", "0:a:0?"], ["-c", "copy"], ["-movflags", "+faststart"]):
        assert any(args[i:i + 2] == flag for i in range(len(args)))
    on_disk = json.loads((tmp_path / "deep" / "dir" / "out.mp4.manifest.json").read_text())
    assert on_disk == manifest
    assert manifest["kind"] == "media-render" and manifest["schema_version"] == 1
    assert manifest["evidence"] == "empirically_tested"
    assert manifest["command"]["program"] == "ffmpeg"
    assert manifest["input"]["name"] == "land.mkv" and manifest["output"]["name"] == "out.mp4"
    assert manifest["output"]["sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert manifest["input"]["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert manifest["platform"] == "fixture"
    assert manifest["decisions"]["frame"] == "landscape" and manifest["decisions"]["clip"] is None
    assert manifest["ffmpeg_version"].startswith("ffmpeg version")
    assert str(tmp_path) not in json.dumps(manifest)
    assert not [p for p in out.parent.iterdir() if p.name.startswith(".")]


@pytest.mark.parametrize("fit", ["contain", "cover", "stretch"])
def test_render_geometry_exact(capsys, src, tmp_path, fit):
    out = tmp_path / f"{fit}.mp4"
    manifest = run_json(capsys, "render", src, "--platform", "fixture", "--frame", "portrait", "--fit", fit,
                        "--out", out)
    assert manifest["action"] == "transcode"
    v = video(ffprobe(out))
    assert (v["width"], v["height"], v["codec_name"], v["pix_fmt"]) == (180, 320, "h264", "yuv420p")
    assert v.get("sample_aspect_ratio", "1:1") in ("1:1", "0:1")
    args = manifest["command"]["args"]
    assert "-vf" in args and args[args.index("-vf") + 1].endswith("setsar=1")
    assert {"libx264", "aac", "192k", "48000", "+faststart"} <= set(args)


def test_render_full_range_source_verifies(capsys, tmp_path):
    source = tmp_path / "full.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=1",
                    "-f", "lavfi", "-i", "sine=duration=1", "-c:v", "libx264", "-pix_fmt", "yuvj420p",
                    "-c:a", "aac", "-shortest", str(source)], check=True)
    assert video(ffprobe(source))["pix_fmt"] == "yuvj420p"
    out = tmp_path / "limited.mp4"
    manifest = run_json(capsys, "render", source, "--platform", "fixture", "--out", out)
    assert manifest["action"] == "transcode"
    v = video(ffprobe(out))
    assert v["pix_fmt"] == "yuv420p" and v.get("color_range") != "pc"
    assert run(capsys, "verify", out, "--platform", "fixture")[0] == 0


def test_render_clip_exact(capsys, src, tmp_path):
    out = tmp_path / "clip.mp4"
    manifest = run_json(capsys, "render", src, "--platform", "fixture", "--clip", "0.5:1", "--out", out)
    args = manifest["command"]["args"]
    assert args.index("-ss") < args.index("-i") < args.index("-t")
    assert float(ffprobe(out)["format"]["duration"]) == pytest.approx(1.0, abs=0.1)
    assert manifest["decisions"]["clip"] == {"start": 0.5, "duration": 1.0}


def test_render_refuses_overwrite(capsys, src, tmp_path):
    out = tmp_path / "out.mp4"
    out.write_bytes(b"keep")
    code, _, err = run(capsys, "render", src, "--platform", "fixture", "--out", out)
    assert code == 2 and "--overwrite" in err and out.read_bytes() == b"keep"
    assert not (tmp_path / "out.mp4.manifest.json").exists()
    run_json(capsys, "render", src, "--platform", "fixture", "--out", out, "--overwrite")
    assert out.read_bytes() != b"keep"


def test_render_verification_failure_writes_no_manifest(capsys, src, tmp_path):
    out = tmp_path / "render" / "big.mp4"
    code, stdout, err = run(capsys, "render", src, "--platform", "tiny", "--out", out)
    assert code == 1 and "verification" in err
    report = json.loads(stdout)
    assert report["ok"] is False and "evidence" not in report
    assert not out.exists() and not (out.parent / "big.mp4.manifest.json").exists()
    assert list(out.parent.iterdir()) == []


def test_render_poster(capsys, src, tmp_path):
    out, poster = tmp_path / "o.mp4", tmp_path / "p" / "poster.png"
    manifest = run_json(capsys, "render", src, "--platform", "fixture", "--frame", "square", "--out", out,
                        "--poster-at", "0.5", "--poster-out", poster)
    v = video(ffprobe(poster))
    assert (v["width"], v["height"]) == (240, 240)
    assert manifest["poster"]["sha256"] == hashlib.sha256(poster.read_bytes()).hexdigest()


def test_render_without_video_fails(capsys, tmp_path):
    audio = tmp_path / "a.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=0.5", "-c:a", "aac", str(audio)],
                   check=True)
    code, _, err = run(capsys, "render", audio, "--platform", "fixture", "--out", tmp_path / "x.mp4")
    assert code == 2 and "no video stream" in err


# ---------------------------------------------------------------- generate


MODELS = [
    {"id": "img-only", "input_modalities": ["text"], "output_modalities": ["image"]},
    {"id": "vid-only", "input_modalities": ["text"], "output_modalities": ["video"]},
]


def test_generate_models_json_and_plain(capsys):
    with mock.patch("trndsttr_media.cli.AMRClient") as client:
        client.return_value.list_models.return_value = MODELS
        assert run_json(capsys, "generate", "models", "--json") == MODELS
        client.return_value.list_models.assert_called_once_with(kind=None)
        client.return_value.list_models.return_value = MODELS[1:]
        code, out, err = run(capsys, "generate", "models", "--kind", "video")
    assert code == 0 and not err and "vid-only" in out and "img-only" not in out
    assert client.return_value.list_models.call_args.kwargs == {"kind": "video"}


def test_generate_models_reports_missing_key(capsys, monkeypatch):
    monkeypatch.delenv("AMR_API_KEY", raising=False)
    code, out, err = run(capsys, "generate", "models", "--json")
    assert code != 0 and not out and err.startswith("media: error:")


def test_generate_image_args(capsys, tmp_path):
    refs = [tmp_path / "one.png", tmp_path / "two.png"]
    out = tmp_path / "cover.png"
    with mock.patch("trndsttr_media.generate.generate_image", return_value={"kind": "image"}) as image:
        data = run_json(capsys, "generate", "image", "--prompt", "p", "--model", "seedream-5.0",
                        "--out", out, "--platform", "fixture", "--ref", refs[0], "--ref", refs[1],
                        "--seed", "7", "--json")
    assert data == {"kind": "image"}
    platform, role, prompt, model, passed_out = image.call_args.args
    assert (platform["id"], role, prompt, model) == ("fixture", "cover", "p", "seedream-5.0")
    assert passed_out == out and image.call_args.kwargs == {"references": refs, "seed": 7}


def test_generate_video_args(capsys, tmp_path):
    ref, out = tmp_path / "start.png", tmp_path / "clip.mp4"
    with mock.patch("trndsttr_media.generate.generate_video", return_value={"kind": "video"}) as video:
        data = run_json(capsys, "generate", "video", "--prompt", "p", "--model", "happywan-lite",
                        "--out", out, "--duration", "5", "--platform", "fixture", "--ref", ref,
                        "--seed", "3", "--json")
    assert data == {"kind": "video"}
    platform, prompt, model, passed_out = video.call_args.args
    assert (platform["id"], prompt, model) == ("fixture", "p", "happywan-lite")
    assert passed_out == out and video.call_args.kwargs == {"duration_seconds": 5.0,
                                                            "references": [ref], "seed": 3,
                                                            "continue_from": None, "edit_from": None}


def test_generate_video_requires_duration(capsys, tmp_path):
    code, _, err = run(capsys, "generate", "video", "--prompt", "p", "--model", "m",
                       "--out", tmp_path / "v.mp4")
    assert code == 2 and "--duration" in err and "required" in err


# ---------------------------------------------------------------- verify / loudness / metadata


def test_verify(capsys, src):
    report = run_json(capsys, "verify", src, "--platform", "fixture", "--json")
    assert report["ok"] is True
    assert {c["name"] for c in report["checks"]} >= {"container", "video_codec", "pix_fmt", "audio_codec"}
    code, out, _ = run(capsys, "verify", src, "--platform", "tiny", "--json")
    failed = [c["name"] for c in json.loads(out)["checks"] if not c["ok"]]
    assert code == 1 and failed == ["max_bytes"]


def test_verify_distributor_audio(capsys, tmp_path, platforms_env):
    profile = {
        **PLATFORM, "id": "music", "accepted_containers": ["flac"], "video_codecs": [],
        "audio_codecs": ["flac"], "profiles": {"square": {"width": 3000, "height": 3000}},
        "default_frame": "square",
        "music": {"role": "distributor", "ingestion": "distributor",
                  "accepted_containers": ["flac"], "audio_codecs": ["flac"],
                  "sample_rate": 44100, "bit_depth": 24, "loudness_lufs": -14,
                  "true_peak_dbtp": -1,
                  "cover": {"width": 3000, "height": 3000, "formats": ["jpg"], "max_bytes": None},
                  "wrap": None, "notes": [], "sources": []},
    }
    (platforms_env / "music.json").write_text(json.dumps(profile))
    track = tmp_path / "a.flac"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=0.5:sample_rate=44100",
                    "-c:a", "flac", str(track)], check=True)
    report = run_json(capsys, "verify", track, "--platform", "music", "--json")
    assert report["ok"] is True
    names = {c["name"] for c in report["checks"]}
    assert "audio_stream" in names and "video_stream" not in names


def test_verify_audio_on_video_platform_fails(capsys, tmp_path):
    track = tmp_path / "a.flac"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=0.5",
                    "-c:a", "flac", str(track)], check=True)
    code, _, err = run(capsys, "verify", track, "--platform", "fixture", "--json")
    assert code == 2 and "no video stream" in err


def test_loudness_json(capsys, src):
    data = run_json(capsys, "loudness", src, "--json")
    for key in ("integrated_lufs", "loudness_range_lu", "true_peak_dbfs", "integrated_threshold_lufs",
                "lra_threshold_lufs"):
        assert key in data
    assert isinstance(data["integrated_lufs"], float)


def test_metadata_written(capsys, src, tmp_path):
    chapters = tmp_path / "ch.json"
    chapters.write_text(json.dumps([{"time": "00:00", "title": "Start"}, {"time": "00:01", "title": "End"}]))
    tags = tmp_path / "tags.json"
    tags.write_text(json.dumps(["a", "b"]))
    out = tmp_path / "meta" / "m.json"
    doc = run_json(capsys, "metadata", src, "--platform", "fixture", "--title", "Hello", "--description", "Desc",
                   "--chapters", chapters, "--tags", tags, "--out", out)
    assert json.loads(out.read_text()) == doc
    assert doc["description"] == "Desc"
    assert [c["seconds"] for c in doc["chapters"]] == [0, 1]
    assert doc["tags"] == ["a", "b"]


@pytest.mark.parametrize(
    "extra,match",
    [
        (["--title", "x" * 21], "title_max_chars"),
        (["--title", "ok", "--description", "y" * 51], "description_max_chars"),
        (["--title", "ok", "--chapters", "BAD"], "strictly"),
    ],
)
def test_metadata_rejects(capsys, src, tmp_path, extra, match):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"time": "00:00", "title": "a"}, {"time": "00:00", "title": "b"}]))
    extra = [str(bad) if a == "BAD" else a for a in extra]
    out = tmp_path / "m.json"
    code, _, err = run(capsys, "metadata", src, "--platform", "fixture", *extra, "--out", out)
    assert code == 2 and match in err and not out.exists()


def test_metadata_passes_generated_manifests(capsys, src, tmp_path):
    manifests = [{"kind": "image"}, {"kind": "video"}]
    paths = []
    for index, manifest in enumerate(manifests):
        paths.append(tmp_path / f"gen{index}.json")
        paths[-1].write_text(json.dumps(manifest))
    captured = {}

    def fake_build(info, platform, **kwargs):
        captured.update(kwargs)
        return {"kind": "media-metadata"}

    with mock.patch("trndsttr_media.cli.media.build_metadata", side_effect=fake_build):
        doc = run_json(capsys, "metadata", src, "--platform", "fixture", "--title", "T",
                       "--generated", paths[0], "--generated", paths[1], "--out", tmp_path / "m.json")
    assert captured["generated"] == manifests and doc == {"kind": "media-metadata"}


@pytest.mark.parametrize("payload,match", [(None, "not found"), ("[]", "JSON object")])
def test_metadata_generated_rejects(capsys, src, tmp_path, payload, match):
    path = tmp_path / "gen.json"
    if payload is not None:
        path.write_text(payload)
    out = tmp_path / "m.json"
    code, _, err = run(capsys, "metadata", src, "--platform", "fixture", "--title", "T",
                       "--generated", path, "--out", out)
    assert code == 2 and match in err and not out.exists()


# ---------------------------------------------------------------- music: release / cover


def write_platform(platforms_env, platform_id):
    (platforms_env / f"{platform_id}.json").write_text(json.dumps({**PLATFORM, "id": platform_id}))


def test_release_help_lists_contract_flags(capsys):
    code, out, _ = run(capsys, "release", "--help")
    assert code == 0
    for flag in ("--source", "--platform", "--out", "--artist", "--background", "--cover-dir",
                 "--normalize", "--recursive", "--overwrite", "--json", "--ffmpeg", "--ffprobe"):
        assert flag in out


def test_release_passes_arguments(capsys, tmp_path, platforms_env):
    write_platform(platforms_env, "sound")
    source, out, covers = tmp_path / "src", tmp_path / "out", tmp_path / "covers"
    report = {"kind": "media-release", "tracks": [], "checks": []}
    with mock.patch("trndsttr_media.cli.release.build_release", return_value=(0, report)) as build:
        data = run_json(capsys, "release", "--source", source, "--platform", "sound", "--out", out,
                        "--artist", "Artist", "--background", "auto", "--cover-dir", covers,
                        "--normalize", "--recursive", "--overwrite",
                        "--ffmpeg", "ffmpeg-x", "--ffprobe", "ffprobe-x", "--json")
    assert data == report
    assert build.call_args.args[:3] == (source, mock.ANY, out)
    assert build.call_args.args[1]["id"] == "sound"
    kwargs = build.call_args.kwargs
    assert kwargs["artist"] == "Artist" and kwargs["background"] == "auto"
    assert kwargs["cover_dir"] == covers
    assert kwargs["normalize"] is True and kwargs["recursive"] is True and kwargs["overwrite"] is True
    assert kwargs["ffmpeg"] == "ffmpeg-x" and kwargs["ffprobe"] == "ffprobe-x"


def test_release_background_path_is_a_path(capsys, tmp_path, platforms_env):
    write_platform(platforms_env, "sound")
    background = tmp_path / "bg.png"
    with mock.patch("trndsttr_media.cli.release.build_release",
                    return_value=(0, {"tracks": [], "checks": []})) as build:
        run(capsys, "release", "--source", tmp_path / "src", "--platform", "sound",
            "--out", tmp_path / "out", "--background", background)
    assert build.call_args.kwargs["background"] == background


def test_release_json_keeps_failure_exit_code(capsys, tmp_path, platforms_env):
    write_platform(platforms_env, "sound")
    report = {"tracks": [{"deliverable": "audio/01 - A.flac", "ok": False, "error": "boom"}], "checks": []}
    with mock.patch("trndsttr_media.cli.release.build_release", return_value=(1, report)):
        code, stdout, _ = run(capsys, "release", "--source", tmp_path / "src", "--platform", "sound",
                              "--out", tmp_path / "out", "--json")
    assert code == 1 and json.loads(stdout) == report


def test_release_human_output_shows_every_track(capsys, tmp_path, platforms_env):
    write_platform(platforms_env, "sound")
    report = {"tracks": [
        {"deliverable": "audio/01 - A.flac", "ok": True},
        {"deliverable": "audio/02 - B.flac", "ok": False, "error": "boom"},
    ], "checks": []}
    with mock.patch("trndsttr_media.cli.release.build_release", return_value=(1, report)):
        code, stdout, _ = run(capsys, "release", "--source", tmp_path / "src", "--platform", "sound",
                              "--out", tmp_path / "out")
    assert code == 1
    assert "OK audio/01 - A.flac" in stdout
    assert "FAIL audio/02 - B.flac: boom" in stdout
    assert "tracks: 1/2 ok" in stdout


def test_release_unknown_platform_exit_2(capsys, tmp_path):
    code, _, err = run(capsys, "release", "--source", tmp_path / "src", "--platform", "nope",
                       "--out", tmp_path / "out")
    assert code == 2 and "available:" in err


def test_plan_cover_probes_dimensions(capsys, tmp_path):
    cover = tmp_path / "cover.jpg"
    input_info = {"format": {}, "streams": [{"codec_type": "video", "codec_name": "h264",
                                             "width": 320, "height": 240}]}
    cover_info = {"format": {}, "streams": [{"codec_type": "video", "codec_name": "mjpeg",
                                             "width": 3000, "height": 3000}]}

    def probe(path, ffprobe):
        return cover_info if Path(path) == cover else input_info

    plan = {"kind": "media-plan", "decisions": {}, "reasons": []}
    with mock.patch("trndsttr_media.cli.media.probe", side_effect=probe), \
         mock.patch("trndsttr_media.cli.media.plan_media", return_value=plan) as build_plan:
        data = run_json(capsys, "plan", "in.mp4", "--platform", "fixture", "--cover", cover, "--json")
    assert data == plan
    assert build_plan.call_args.kwargs["cover_dims"] == (3000, 3000)


def test_plan_without_cover_keeps_old_call(capsys):
    with mock.patch("trndsttr_media.cli.media.probe", return_value={"format": {}, "streams": []}), \
         mock.patch("trndsttr_media.cli.media.plan_media",
                    return_value={"kind": "media-plan"}) as build_plan:
        run_json(capsys, "plan", "in.mp4", "--platform", "fixture", "--json")
    assert "cover_dims" not in build_plan.call_args.kwargs


def test_plan_cover_rejects_non_image(capsys, tmp_path):
    cover = tmp_path / "cover.mp3"
    audio_info = {"format": {}, "streams": [{"codec_type": "audio", "codec_name": "mp3"}]}
    with mock.patch("trndsttr_media.cli.media.probe", return_value=audio_info):
        code, _, err = run(capsys, "plan", "in.mp4", "--platform", "fixture", "--cover", cover)
    assert code == 2 and "not a still image" in err


def test_render_cover_and_normalize_pass_through(capsys, tmp_path):
    cover, out = tmp_path / "cover.png", tmp_path / "out.mp4"
    report = {"kind": "media-render", "ok": True}
    with mock.patch("trndsttr_media.cli.media.render", return_value=(0, report)) as render:
        code, stdout, _ = run(capsys, "render", "in.mp4", "--platform", "fixture", "--out", out,
                              "--cover", cover, "--normalize")
    assert code == 0 and json.loads(stdout) == report
    assert render.call_args.args == (Path("in.mp4"), out, mock.ANY)
    kwargs = render.call_args.kwargs
    assert kwargs["cover"] == cover and kwargs["normalize"] is True


def test_render_without_music_flags_keeps_kwargs(capsys, tmp_path):
    out = tmp_path / "out.mp4"
    with mock.patch("trndsttr_media.cli.media.render",
                    return_value=(0, {"kind": "media-render"})) as render:
        run(capsys, "render", "in.mp4", "--platform", "fixture", "--out", out)
    kwargs = render.call_args.kwargs
    assert "cover" not in kwargs and "normalize" not in kwargs
