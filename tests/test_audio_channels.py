"""Real-FFmpeg tests for Spotify stereo channel compliance."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from trndsttr_media import media
from trndsttr_media.platforms import load_platform

ROOT = Path(__file__).resolve().parents[1]


def spotify() -> dict:
    return load_platform("spotify", ROOT / "platforms")


def synth_wav(path: Path, channels: int) -> Path:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", "sine=frequency=440:sample_rate=44100:duration=1.0",
         "-ac", str(channels), "-c:a", "pcm_s24le", str(path)],
        check=True,
    )
    return path


def test_shipped_spotify_profile_requires_stereo():
    platform = spotify()
    assert platform["music"]["role"] == "distributor"
    assert platform["music"]["channels"] == 2


def test_spotify_plan_flags_mono_and_accepts_stereo(tmp_path):
    platform = spotify()
    mono_plan = media.plan_media(media.probe(synth_wav(tmp_path / "mono.wav", 1)), platform,
                                 input_name="mono.wav")
    assert mono_plan["action"] == "audio_transcode"
    assert any("channels 1 != spotify music.channels 2" in reason for reason in mono_plan["reasons"])
    assert mono_plan["input"]["channels"] == 1
    assert mono_plan["decisions"]["channels"] == 2
    assert mono_plan["expected"]["channels"] == 2

    stereo_plan = media.plan_media(media.probe(synth_wav(tmp_path / "stereo.wav", 2)), platform,
                                   input_name="stereo.wav")
    assert stereo_plan["action"] == "audio_passthrough"
    assert stereo_plan["input"]["channels"] == 2
    assert stereo_plan["decisions"]["channels"] == 2
    assert stereo_plan["expected"]["channels"] == 2


@pytest.mark.parametrize("source_channels", [1, 2])
def test_spotify_render_flac_is_stereo_44100_24bit(tmp_path, source_channels):
    platform = spotify()
    source = synth_wav(tmp_path / f"src-{source_channels}ch.wav", source_channels)
    out = tmp_path / f"out-{source_channels}ch.flac"
    code, manifest = media.render(source, out, platform, overwrite=True)
    assert code == 0 and out.is_file()
    stream = media.audio_stream(manifest["output"]["probe"])
    assert stream["codec_name"] == "flac"
    assert stream["sample_rate"] == 44100
    assert media.audio_bit_depth(stream) == 24
    assert stream["channels"] == 2
    assert manifest["command"]["args"][manifest["command"]["args"].index("-ac") + 1] == "2"
    channels = next(check for check in manifest["checks"] if check["name"] == "channels")
    assert channels["ok"] is True and not channels.get("skipped")
    probes = media.verify_probe(media.probe(out), platform, out.stat().st_size, audio_only=True)
    assert all(check["ok"] for check in probes)
    assert next(check for check in probes if check["name"] == "channels")["detail"] == \
        "2 channels == spotify music.channels 2"
    if source_channels == 2:
        assert manifest["action"] == "audio_passthrough"
    else:
        assert manifest["action"] == "audio_transcode"


def test_spotify_verify_rejects_mono_flac(tmp_path):
    platform = spotify()
    mono = tmp_path / "mono.flac"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(synth_wav(tmp_path / "mono.wav", 1)),
         "-c:a", "flac", "-sample_fmt", "s32", str(mono)],
        check=True,
    )
    checks = media.verify_probe(media.probe(mono), platform, mono.stat().st_size, audio_only=True)
    channels = next(check for check in checks if check["name"] == "channels")
    assert channels["ok"] is False and not channels.get("skipped")
    assert channels["detail"] == "1 channels == spotify music.channels 2"
    assert any(not check["ok"] for check in checks)
