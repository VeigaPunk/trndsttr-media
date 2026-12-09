"""Unit and microfixture tests for trndsttr_media.media and platforms (FFmpeg lavfi fixtures, <2 s each)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from trndsttr_media import media
from trndsttr_media.platforms import PlatformError, list_platforms, load_platform

BASE_PLATFORM = {
    "schema_version": 1,
    "sources": [],
    "accepted_containers": ["mp4", "mov"],
    "video_codecs": ["h264"],
    "audio_codecs": ["aac"],
    "max_bytes": None,
    "max_duration_seconds": None,
    "metadata": {"title_max_chars": 20, "description_max_chars": None, "tags_max_chars": 12},
    "profiles": {
        "landscape": {"width": 320, "height": 180},
        "portrait": {"width": 180, "height": 320},
        "square": {"width": 240, "height": 240},
    },
    "default_frame": "landscape",
    "api": {"documented": False, "docs_url": ""},
    "notes": [],
}


def write_platforms(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    variants = {
        "fixture": {},
        "short": {"max_duration_seconds": 1.0},
        "unknown": {"video_codecs": [], "audio_codecs": [], "surfaces": {"extra": True}},
        "tiny": {"max_bytes": 1000},
    }
    for pid, overrides in variants.items():
        (directory / f"{pid}.json").write_text(json.dumps({**BASE_PLATFORM, "id": pid, **overrides}))
    return directory


def lavfi(out: Path, *, size: str = "320x180", duration: float = 2.0, vcodec: str = "libx264",
          audio: bool = True) -> Path:
    argv = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25:duration={duration}"]
    if audio:
        argv += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={duration}"]
    argv += ["-c:v", vcodec, "-pix_fmt", "yuv420p"]
    if audio:
        argv += ["-c:a", "aac", "-shortest"]
    subprocess.run(argv + [str(out)], check=True)
    return out


@pytest.fixture(scope="session")
def fixtures(tmp_path_factory):
    root = tmp_path_factory.mktemp("media-fixtures")
    return {
        "mp4": lavfi(root / "land.mp4"),
        "mkv": lavfi(root / "land.mkv"),
        "mpeg4": lavfi(root / "mpeg4.mp4", vcodec="mpeg4"),
        "silent": lavfi(root / "silent.mp4", audio=False),
    }


@pytest.fixture(autouse=True)
def platforms_env(tmp_path, monkeypatch):
    directory = write_platforms(tmp_path / "platforms")
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(directory))
    return directory


def plan_for(path: Path, platform_id: str = "fixture", **kwargs):
    return media.plan_media(media.probe(path), load_platform(platform_id), input_name=path.name, **kwargs)


# ---------------------------------------------------------------- platforms


def test_unknown_platform_lists_available():
    with pytest.raises(PlatformError, match="available: fixture, short, tiny, unknown"):
        load_platform("nope")
    assert list_platforms() == ["fixture", "short", "tiny", "unknown"]


def test_platform_schema_version_required(platforms_env):
    (platforms_env / "old.json").write_text(json.dumps({**BASE_PLATFORM, "id": "old", "schema_version": 2}))
    with pytest.raises(PlatformError, match="schema_version"):
        load_platform("old")


# ---------------------------------------------------------------- plan


@pytest.mark.parametrize("text", ["1", "a:b", "-1:2", "1:0", "1:-2", ""])
def test_parse_clip_rejects(text):
    with pytest.raises(media.MediaError):
        media.parse_clip(text)


def test_parse_clip_accepts():
    assert media.parse_clip("0.5:1.25") == {"start": 0.5, "duration": 1.25}


def test_passthrough_when_compatible(fixtures):
    plan = plan_for(fixtures["mp4"])
    assert plan["action"] == "passthrough"
    assert plan["decisions"]["scale"] is False


def test_remux_when_only_container_differs(fixtures):
    plan = plan_for(fixtures["mkv"])
    assert plan["action"] == "remux"
    assert any("container mkv" in r for r in plan["reasons"])


def test_transcode_on_frame_change(fixtures):
    plan = plan_for(fixtures["mp4"], frame="portrait", fit="cover")
    assert plan["action"] == "transcode"
    assert plan["expected"]["width"] == 180 and plan["expected"]["height"] == 320


def test_transcode_on_codec(fixtures):
    plan = plan_for(fixtures["mpeg4"])
    assert plan["action"] == "transcode"
    assert any("mpeg4" in r for r in plan["reasons"])


def test_empty_codec_lists_are_skipped_not_rejected(fixtures):
    plan = plan_for(fixtures["mpeg4"], "unknown")
    assert plan["action"] == "passthrough"
    assert any("video_codecs undocumented" in s for s in plan["skipped"])
    checks = media.verify_probe(media.probe(fixtures["mpeg4"]), load_platform("unknown"))
    codec = next(c for c in checks if c["name"] == "video_codec")
    assert codec["ok"] and codec["skipped"]


def test_clip_echoed_and_forces_transcode(fixtures):
    plan = plan_for(fixtures["mp4"], clip={"start": 0.5, "duration": 1.0})
    assert plan["action"] == "transcode"
    assert plan["decisions"]["clip"] == {"start": 0.5, "duration": 1.0}
    assert plan["expected"]["duration"] == pytest.approx(1.0)


def test_clip_start_beyond_input_rejected(fixtures):
    with pytest.raises(media.MediaError, match="beyond input duration"):
        plan_for(fixtures["mp4"], clip={"start": 5.0, "duration": 1.0})


def test_max_duration_rejected_when_known(fixtures):
    with pytest.raises(media.MediaError, match="max_duration_seconds"):
        plan_for(fixtures["mp4"], "short")
    assert plan_for(fixtures["mp4"], "short", clip={"start": 0, "duration": 0.5})["action"] == "transcode"


def test_max_duration_null_not_enforced(fixtures):
    plan = plan_for(fixtures["mp4"], "fixture")
    assert any("max_duration_seconds unknown" in s for s in plan["skipped"])


def test_no_video_stream_rejected(tmp_path):
    audio = tmp_path / "a.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=0.5", "-c:a", "aac", str(audio)],
                   check=True)
    with pytest.raises(media.MediaError, match="no video stream"):
        plan_for(audio)


# ---------------------------------------------------------------- argv safety


def test_run_argv_never_uses_shell(monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    media.run_argv(["ffprobe", "x; rm -rf /"], shell=True)
    argv, kwargs = calls[0]
    assert argv == ["ffprobe", "x; rm -rf /"] and kwargs["shell"] is False
    with pytest.raises(TypeError):
        media.run_argv("ffprobe x")


def test_render_args_keep_hostile_path_as_one_argument(fixtures, tmp_path):
    hostile = tmp_path / "we ird; $(echo x) 'q'.mkv"
    hostile.write_bytes(fixtures["mkv"].read_bytes())
    calls = []

    def recording_runner(argv, **kwargs):
        calls.append(argv)
        return media.run_argv(argv, **kwargs)

    code, manifest = media.render(hostile, tmp_path / "o" / "out.mp4", load_platform("fixture"),
                                  runner=recording_runner)
    assert code == 0
    render_argv = next(a for a in calls if a[0] == "ffmpeg" and "-i" in a and "copy" in a)
    assert str(hostile) in render_argv
    assert all(isinstance(a, list) for a in calls)
    assert manifest["command"]["args"][manifest["command"]["args"].index("-i") + 1] == hostile.name
    assert manifest["command"]["args"][manifest["command"]["args"].index("-c") + 1] == "copy"


# ---------------------------------------------------------------- loudness

SUMMARY = """[Parsed_ebur128_0 @ 0x1] t: 1.9 TARGET:-23 LUFS M: -21.8 S:-120.7 I: -21.8 LUFS
[Parsed_ebur128_0 @ 0x1] Summary:

  Integrated loudness:
    I:         -{i} LUFS
    Threshold: -31.8 LUFS

  Loudness range:
    LRA:         2.5 LU
    Threshold:  -41.0 LUFS
    LRA low:    -23.0 LUFS
    LRA high:   -20.5 LUFS

  True peak:
    Peak:      {peak} dBFS
"""


def test_parse_ebur128_uses_final_summary():
    text = SUMMARY.format(i="30.0", peak="-1.0") + SUMMARY.format(i="21.8", peak="-16.1")
    parsed = media.parse_ebur128_summary(text)
    assert parsed["integrated_lufs"] == -21.8
    assert parsed["loudness_range_lu"] == 2.5
    assert parsed["true_peak_dbfs"] == -16.1
    assert parsed["integrated_threshold_lufs"] == -31.8
    assert parsed["lra_low_lufs"] == -23.0 and parsed["lra_high_lufs"] == -20.5


def test_parse_ebur128_inf_peak_is_null():
    assert media.parse_ebur128_summary(SUMMARY.format(i="70.0", peak="-inf"))["true_peak_dbfs"] is None


@pytest.mark.parametrize("text", ["no summary here", "Summary:\n  Integrated loudness:\n    I: -20 LUFS\n"])
def test_parse_ebur128_failure(text):
    with pytest.raises(media.MediaError):
        media.parse_ebur128_summary(text)


def test_loudness_measures_sine(fixtures):
    result = media.loudness(fixtures["mp4"])
    assert -30 < result["integrated_lufs"] < -10
    assert result["true_peak_dbfs"] < 0


# ---------------------------------------------------------------- metadata


def test_chapters_valid():
    chapters = media.validate_chapters(
        [{"time": "00:00", "title": "Intro"}, {"time": "0:45", "title": "A"}, {"time": "01:00:00", "title": "B"}]
    )
    assert [c["seconds"] for c in chapters] == [0, 45, 3600]


@pytest.mark.parametrize(
    "chapters,match",
    [
        ([{"time": "00:05", "title": "late"}], "00:00"),
        ([{"time": "00:00", "title": "a"}, {"time": "00:00", "title": "b"}], "strictly"),
        ([{"time": "00:00", "title": "a"}, {"time": "00:10", "title": "b"}, {"time": "00:09", "title": "c"}],
         "strictly"),
        ([{"time": "00:00", "title": "a"}, {"time": "00:61", "title": "b"}], "out-of-range"),
        ([{"time": "0", "title": "a"}], "MM:SS"),
        ([{"time": "00:00", "title": ""}], "title"),
        ([], "non-empty"),
    ],
)
def test_chapters_invalid(chapters, match):
    with pytest.raises(media.MediaError, match=match):
        media.validate_chapters(chapters)


def test_chapter_beyond_duration_rejected():
    with pytest.raises(media.MediaError, match="beyond input duration"):
        media.validate_chapters([{"time": "00:00", "title": "a"}, {"time": "00:03", "title": "b"}], duration=2.0)
