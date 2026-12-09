"""End-to-end checks of the `media` CLI against synthetic micro fixtures.

The CLI is executed as a subprocess, never imported:

* ``MEDIA_CLI`` (shell-split) overrides the command prefix, e.g. ``media``.
* Default: ``<current python> -m trndsttr_media``; the package must be
  installed or on ``PYTHONPATH`` (e.g. ``PYTHONPATH=src``). A missing package
  fails these tests loudly; they are not skipped.

Real-sample checks run only when ``MEDIA_SAMPLE`` names a local media file.
Nothing here uploads or contacts a network service. Set ``TMPDIR`` to a
scratch directory so pytest's ``tmp_path`` stays off the host ``/tmp``.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATE = ROOT / "tests" / "fixtures" / "generate.py"
SAMPLE = os.environ.get("MEDIA_SAMPLE")
needs_sample = pytest.mark.skipif(not SAMPLE, reason="real-sample check: set MEDIA_SAMPLE=/path/to/media")

# Keys that would claim a remote platform action; a local plan/render must not emit them.
REMOTE_CLAIM_KEYS = {"video_id", "upload_id", "uploaded", "published", "publish_url", "watch_url", "upload_url"}


@functools.cache
def cli_prefix() -> tuple[str, ...]:
    """Resolve the CLI once and fail loudly if it cannot even print help.

    Without this, negative tests ("exits nonzero") would pass vacuously when
    the package is missing.
    """
    override = os.environ.get("MEDIA_CLI")
    prefix = tuple(shlex.split(override) if override else (sys.executable, "-m", "trndsttr_media"))
    proc = subprocess.run([*prefix, "--help"], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, f"media CLI unavailable via {prefix!r}:\n{proc.stderr}"
    return prefix


def media(*args: str, timeout: float = 120) -> subprocess.CompletedProcess[str]:
    return subprocess.run([*cli_prefix(), *args], capture_output=True, text=True, timeout=timeout)


def media_json(*args: str, timeout: float = 120):
    proc = media(*args, timeout=timeout)
    assert proc.returncode == 0, f"exit {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    return json.loads(proc.stdout)


def ffprobe(path: Path) -> dict:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-of", "json", "-show_format", "-show_streams", str(path)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(proc.stdout)


def streams(info: dict, kind: str) -> list[dict]:
    return [s for s in info["streams"] if s.get("codec_type") == kind]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def all_keys(node) -> set[str]:
    if isinstance(node, dict):
        return set(node) | {k for v in node.values() for k in all_keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in all_keys(v)}
    return set()


def stream_copied(args: list[str], selector: str) -> bool:
    flags = {"-c", f"-c:{selector}", f"-codec:{selector}", f"-{selector}codec"}
    return any(a in flags and b == "copy" for a, b in zip(args, args[1:]))


@pytest.fixture(scope="session")
def fixtures(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("fixtures")
    subprocess.run([sys.executable, str(GENERATE), "--out", str(out), "--rgb24"], check=True, capture_output=True)
    return out


@pytest.fixture(scope="session")
def landscape(fixtures) -> Path:
    return fixtures / "fixture-landscape.mp4"


# --- fixture self-checks: independent of the CLI -------------------------------------------


def test_fixture_manifest_matches_files(fixtures):
    manifest = json.loads((fixtures / "fixtures.json").read_text())
    assert manifest["kind"] == "media-fixtures" and manifest["synthetic"] is True
    for name, entry in manifest["files"].items():
        assert sha256(fixtures / name) == entry["sha256"]
        assert (fixtures / name).stat().st_size == entry["bytes"]
        for arg in entry.get("argv", []):
            assert str(fixtures) not in arg, "manifest must not record host paths"


def test_fixture_landscape_streams(landscape):
    info = ffprobe(landscape)
    (video,) = streams(info, "video")
    (audio,) = streams(info, "audio")
    assert (video["codec_name"], video["width"], video["height"], video["pix_fmt"]) == ("h264", 160, 90, "yuv420p")
    assert video["avg_frame_rate"] == "30/1"
    assert (audio["codec_name"], audio["sample_rate"], audio["channels"]) == ("aac", "48000", 2)
    assert abs(float(info["format"]["duration"]) - 1.0) < 0.05


def test_fixture_rgb24_and_captions(fixtures):
    (video,) = streams(ffprobe(fixtures / "fixture-rgb24.mov"), "video")
    assert (video["codec_name"], video["pix_fmt"], video["width"], video["height"]) == ("png", "rgb24", 64, 36)
    assert not streams(ffprobe(fixtures / "fixture-rgb24.mov"), "audio")
    (sub,) = streams(ffprobe(fixtures / "fixture-captions.srt"), "subtitle")
    assert sub["codec_name"] == "subrip"


def test_generator_refuses_overwrite(fixtures):
    before = sha256(fixtures / "fixture-landscape.mp4")
    proc = subprocess.run([sys.executable, str(GENERATE), "--out", str(fixtures)], capture_output=True, text=True)
    assert proc.returncode != 0 and "--overwrite" in proc.stderr
    assert sha256(fixtures / "fixture-landscape.mp4") == before


# --- CLI integration ------------------------------------------------------------------------


def test_probe_json(landscape):
    data = media_json("probe", str(landscape), "--json")
    (video,) = streams(data, "video")
    (audio,) = streams(data, "audio")
    assert (video["codec_name"], int(video["width"]), int(video["height"])) == ("h264", 160, 90)
    assert audio["codec_name"] == "aac"
    assert abs(float(data["format"]["duration"]) - 1.0) < 0.05


def test_plan_is_local_only(landscape):
    data = media_json("plan", str(landscape), "--platform", "youtube", "--clip", "0.25:0.5", "--json")
    assert not all_keys(data) & REMOTE_CLAIM_KEYS
    assert "0.25" in json.dumps(data) and "0.5" in json.dumps(data)


@pytest.mark.parametrize(
    "extra",
    [["--clip", "-1:0.5"], ["--clip", "0:0"], ["--clip", "0.25"], ["--fit", "squash"], ["--frame", "diagonal"]],
    ids=["negative-start", "zero-duration", "no-duration", "bad-fit", "bad-frame"],
)
def test_plan_rejects_invalid(landscape, extra):
    proc = media("plan", str(landscape), "--platform", "youtube", *extra, "--json")
    assert proc.returncode != 0, proc.stdout


def test_plan_rejects_unknown_platform(landscape):
    assert media("plan", str(landscape), "--platform", "no-such-platform", "--json").returncode != 0


def test_render_manifest_and_overwrite(landscape, tmp_path):
    out = tmp_path / "nested" / "landscape.mp4"
    record = media_json("render", str(landscape), "--platform", "youtube", "--frame", "landscape", "--out", str(out))
    manifest = json.loads(Path(f"{out}.manifest.json").read_text())
    for doc in (record, manifest):
        assert doc["kind"] == "media-render" and doc["schema_version"] == 1
    assert isinstance(manifest["command"]["args"], list) and isinstance(manifest["command"]["program"], str)
    assert manifest["input"]["sha256"] == sha256(landscape)
    assert manifest["output"]["sha256"] == sha256(out)
    assert manifest["evidence"] == "empirically_tested"
    assert set(manifest["decisions"]) >= {"frame", "fit", "clip"}
    assert not all_keys(manifest) & REMOTE_CLAIM_KEYS

    info = ffprobe(out)
    (video,) = streams(info, "video")
    (audio,) = streams(info, "audio")  # the fixture's only audio track is mapped, nothing invented
    assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
    assert audio["codec_name"] == "aac"

    before = sha256(out)
    assert media("render", str(landscape), "--platform", "youtube", "--out", str(out)).returncode != 0
    assert sha256(out) == before
    media_json("render", str(landscape), "--platform", "youtube", "--out", str(out), "--overwrite")


def test_render_portrait_contain(landscape, tmp_path):
    out = tmp_path / "portrait.mp4"
    started = time.monotonic()
    media_json("render", str(landscape), "--platform", "youtube", "--frame", "portrait", "--fit", "contain",
               "--out", str(out))
    assert time.monotonic() - started < 30
    (video,) = streams(ffprobe(out), "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert media("verify", str(out), "--platform", "youtube", "--json").returncode == 0


def test_render_clip_duration(landscape, tmp_path):
    out = tmp_path / "clip.mp4"
    media_json("render", str(landscape), "--platform", "youtube", "--clip", "0.25:0.5", "--out", str(out))
    assert abs(float(ffprobe(out)["format"]["duration"]) - 0.5) < 0.1


def test_render_rgb24_is_transcoded(fixtures, tmp_path):
    out = tmp_path / "rgb.mp4"
    manifest = media_json("render", str(fixtures / "fixture-rgb24.mov"), "--platform", "youtube", "--out", str(out))
    assert not stream_copied(manifest["command"]["args"], "v")
    (video,) = streams(ffprobe(out), "video")
    assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"


def test_loudness_json(landscape):
    data = media_json("loudness", str(landscape), "--json")
    assert any("integrated" in key.lower() for key in all_keys(data))


# --- real sample (opt-in via MEDIA_SAMPLE) --------------------------------------------------


@needs_sample
def test_sample_youtube_remux(tmp_path):
    source = Path(SAMPLE)
    out = tmp_path / "sample-youtube.mp4"
    started = time.monotonic()
    manifest = media_json("render", str(source), "--platform", "youtube", "--frame", "landscape", "--out", str(out),
                          timeout=300)
    elapsed = time.monotonic() - started
    src, dst = ffprobe(source), ffprobe(out)
    (sv,), (dv,) = streams(src, "video"), streams(dst, "video")
    if (sv["codec_name"], sv["width"], sv["height"], sv.get("pix_fmt")) == ("h264", 1920, 1080, "yuv420p"):
        assert stream_copied(manifest["command"]["args"], "v"), "compatible source must be stream-copied"
        assert elapsed < 60
    assert (dv["width"], dv["height"]) == (1920, 1080)
    assert len(streams(dst, "audio")) == len(streams(src, "audio"))
    assert abs(float(dst["format"]["duration"]) - float(src["format"]["duration"])) < 0.2


@needs_sample
def test_sample_portrait_clip(tmp_path):
    out = tmp_path / "sample-portrait.mp4"
    media_json("render", SAMPLE, "--platform", "youtube", "--frame", "portrait", "--fit", "contain",
               "--clip", "0:2", "--out", str(out), timeout=300)
    info = ffprobe(out)
    (video,) = streams(info, "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert abs(float(info["format"]["duration"]) - 2.0) < 0.2
