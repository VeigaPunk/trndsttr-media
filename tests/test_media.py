"""Unit and microfixture tests for trndsttr_media.media and platforms (FFmpeg lavfi fixtures, <2 s each)."""

from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path

import pytest

from trndsttr_media import media
from trndsttr_media.platforms import PlatformError, list_platforms, load_platform, validate_platform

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


# ---------------------------------------------------------------- generation

ROOT = Path(__file__).resolve().parents[1]
INFO = {"format": {"duration": 2.0}, "streams": []}

_GENERATION_TEMPLATE = {
    "disclosure": {
        "surface": "api",
        "field": "status.containsSyntheticMedia",
        "value": True,
        "evidence": "documented",
        "notes": "API flag documented by the platform.",
        "source": "https://example.com/docs/synthetic-media",
    },
    "targets": {
        "cover": {
            "width": 1280,
            "height": 720,
            "formats": ["png", "jpg"],
            "max_bytes": 2_000_000,
            "api_field": "thumbnail",
            "evidence": "documented",
            "source": "https://example.com/docs/covers",
        },
        "clip": {"width": 1920, "height": 1080, "aspect": "16:9", "max_seconds": None, "evidence": "documented"},
    },
}


def generation_block(**overrides) -> dict:
    """A valid `generation` block; each call is independent and top-level sections can be replaced."""
    block = copy.deepcopy(_GENERATION_TEMPLATE)
    block.update(overrides)
    return block


def generated_manifest(*, synthetic: bool = True, role: str = "cover", platform: str | None = "fixture",
                       name: str = "cover.png", sha256: str = "ab" * 32, size: int = 12345,
                       width: int = 1280, height: int = 720, model: str = "seedream-5.0",
                       schema_version: int = 1) -> dict:
    """A generation manifest matching the `<asset>.generation.json` contract."""
    return {
        "schema_version": schema_version,
        "kind": "image" if role == "cover" else "video",
        "role": role,
        "platform": platform,
        "provider": "amr",
        "model": model,
        "request": {"prompt": "a cover"},
        "provider_task_id": None,
        "output": {
            "name": name,
            "sha256": sha256,
            "bytes": size,
            "width": width,
            "height": height,
            "duration_seconds": None,
            "postprocess": [],
        },
        "synthetic": synthetic,
        "started_at": "2026-12-11T00:00:00Z",
        "finished_at": "2026-12-11T00:00:05Z",
        "evidence": "empirically_tested",
    }


def platform_with(generation: dict | None = None, platform_id: str = "fixture") -> dict:
    data = copy.deepcopy(BASE_PLATFORM)
    data["id"] = platform_id
    if generation is not None:
        data["generation"] = generation
    return data


def platform_for_surface(surface: str) -> dict:
    gen = generation_block()
    if surface == "none":
        gen["disclosure"].update(surface="none", field=None, value=None, evidence="unavailable")
    elif surface == "web":
        gen["disclosure"].update(surface="web", field="altered_content", value="Yes")
    return validate_platform(platform_with(gen), "fixture")


def metadata_with(platform: dict, generated: list[dict] | None = None) -> dict:
    return media.build_metadata(INFO, platform, input_name="clip.mp4", title="T", generated=generated)


def _set_disclosure(**fields):
    def mutate(gen):
        gen["disclosure"].update(fields)
    return mutate


def _set_cover(**fields):
    def mutate(gen):
        gen["targets"]["cover"].update(fields)
    return mutate


def _set_clip(**fields):
    def mutate(gen):
        gen["targets"]["clip"].update(fields)
    return mutate


@pytest.mark.parametrize("surface", ["api", "web", "none"])
def test_validate_platform_accepts_generation(surface):
    gen = generation_block()
    if surface == "web":
        gen["disclosure"].update(surface="web", field="altered_content", value="Yes")
    elif surface == "none":
        gen["disclosure"].update(surface="none", field=None, value=None, evidence="unavailable")
        gen["targets"]["cover"] = None
    data = validate_platform(platform_with(gen), "fixture")
    assert data["generation"] == gen


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(_set_disclosure(surface="mobile"), id="unknown-surface"),
        pytest.param(_set_disclosure(surface="none", field="flag"), id="none-with-field"),
        pytest.param(_set_disclosure(field=None), id="api-with-null-field"),
        pytest.param(_set_disclosure(value=None), id="api-with-null-value"),
        pytest.param(_set_disclosure(evidence="rumored"), id="bad-evidence-label"),
        pytest.param(_set_disclosure(source="http://example.com/docs"), id="non-https-source"),
        pytest.param(_set_cover(width=0), id="cover-width-zero"),
        pytest.param(_set_cover(width=True), id="cover-width-bool"),
        pytest.param(_set_cover(width="1280"), id="cover-width-str"),
        pytest.param(_set_cover(formats=[""]), id="cover-formats-blank-name"),
        pytest.param(_set_cover(formats="jpg"), id="cover-formats-not-list"),
        pytest.param(_set_cover(max_bytes=-1), id="cover-max-bytes-negative"),
        pytest.param(lambda gen: gen["targets"].pop("cover"), id="cover-key-missing"),
        pytest.param(_set_clip(width=1921), id="clip-odd-width"),
        pytest.param(_set_clip(width=1080, height=1920), id="clip-aspect-mismatch"),
        pytest.param(_set_clip(max_seconds=0), id="clip-max-seconds-zero"),
        pytest.param(lambda gen: gen.update(disclosure="api"), id="disclosure-not-object"),
    ],
)
def test_validate_platform_rejects_bad_generation(mutate):
    gen = generation_block()
    mutate(gen)
    with pytest.raises(PlatformError):
        validate_platform(platform_with(gen), "fixture")


def test_build_metadata_declares_synthetic_api_asset():
    platform = platform_for_surface("api")
    result = metadata_with(platform, [generated_manifest()])
    assert result["synthetic_media"] == {
        "declared": True,
        "field": "status.containsSyntheticMedia",
        "value": True,
        "surface": "api",
        "assets": [{"role": "cover", "model": "seedream-5.0", "sha256": "ab" * 32}],
        "operator_required": None,
    }
    check = next(c for c in result["checks"] if c["name"] == "synthetic_media")
    assert check["ok"] is True


def test_surface_none_requires_manual_operator_disclosure():
    result = metadata_with(platform_for_surface("none"), [generated_manifest()])
    section = result["synthetic_media"]
    assert section["declared"] is True
    assert section["field"] is None
    assert isinstance(section["operator_required"], str) and section["operator_required"].strip()
    assert all(c["ok"] for c in result["checks"])


def test_surface_web_operator_instruction_names_the_field():
    result = metadata_with(platform_for_surface("web"), [generated_manifest()])
    assert "altered_content" in result["synthetic_media"]["operator_required"]


def test_no_synthetic_assets_yields_no_declaration():
    platform = platform_for_surface("api")
    assert metadata_with(platform, [generated_manifest(synthetic=False)])["synthetic_media"] is None
    assert metadata_with(platform, None)["synthetic_media"] is None


def test_synthetic_asset_without_generation_block_is_rejected():
    platform = validate_platform(platform_with(), "fixture")
    with pytest.raises(media.MediaError, match="generation.disclosure"):
        metadata_with(platform, [generated_manifest()])


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda manifest: manifest.update(schema_version=2), id="schema-version-2"),
        pytest.param(lambda manifest: manifest.pop("synthetic"), id="synthetic-missing"),
    ],
)
def test_malformed_generation_manifest_is_rejected(mutate):
    manifest = generated_manifest()
    mutate(manifest)
    with pytest.raises(media.MediaError):
        metadata_with(platform_for_surface("api"), [manifest])


@pytest.mark.parametrize(
    "manifest_kwargs,mutate_target,check_name,expected_ok",
    [
        pytest.param({}, None, None, True, id="png-within-target"),
        pytest.param({"width": 1920, "height": 1080}, None, "cover_dimensions", False, id="wrong-dimensions"),
        pytest.param({"name": "cover.webp"}, None, "cover_format", False, id="wrong-format"),
        pytest.param({"size": 2_000_001}, None, "cover_bytes", False, id="over-max-bytes"),
        pytest.param({"size": 9_999_999}, lambda cover: cover.update(max_bytes=None), "cover_bytes", True,
                     id="max-bytes-null"),
        pytest.param({"name": "cover.jpeg"}, lambda cover: cover.update(formats=["jpg"]), "cover_format", True,
                     id="jpeg-alias-accepted"),
        pytest.param({"name": "cover.webp"}, lambda cover: cover.update(formats=[]), "cover_format", True,
                     id="formats-unknown-not-enforced"),
    ],
)
def test_generated_cover_check_matrix(manifest_kwargs, mutate_target, check_name, expected_ok):
    gen = generation_block()
    if mutate_target is not None:
        mutate_target(gen["targets"]["cover"])
    platform = validate_platform(platform_with(gen), "fixture")
    result = media.generated_cover(platform, [generated_manifest(**manifest_kwargs)])
    assert result["ok"] is expected_ok
    assert result["api_field"] == "thumbnail"
    if check_name is None:
        assert [c["name"] for c in result["checks"]] == ["cover_dimensions", "cover_format", "cover_bytes"]
        assert all(c["ok"] for c in result["checks"])
    else:
        check = next(c for c in result["checks"] if c["name"] == check_name)
        assert check["ok"] is expected_ok


@pytest.mark.parametrize(
    "manifests",
    [
        pytest.param([], id="no-manifests"),
        pytest.param([generated_manifest(role="clip")], id="no-cover-role"),
        pytest.param([generated_manifest(platform="youtube")], id="bound-to-another-platform"),
    ],
)
def test_generated_cover_none_cases(manifests):
    assert media.generated_cover(platform_for_surface("api"), manifests) is None


def test_generated_cover_ambiguous_is_rejected():
    manifests = [generated_manifest(), generated_manifest(name="cover-2.png")]
    with pytest.raises(media.MediaError, match="2 generated covers"):
        media.generated_cover(platform_for_surface("api"), manifests)


def test_generated_cover_without_upload_slot_fails():
    gen = generation_block()
    gen["targets"]["cover"] = None
    platform = validate_platform(platform_with(gen), "fixture")
    result = media.generated_cover(platform, [generated_manifest()])
    assert result["ok"] is False
    slot = next(c for c in result["checks"] if c["name"] == "cover_slot")
    assert slot["ok"] is False
    assert "no custom cover upload" in slot["detail"]


def test_shipped_platforms_declare_generation_block():
    """Every shipped profile carries the block and metadata declares its native disclosure field."""
    ids = list_platforms(ROOT / "platforms")
    assert ids
    for pid in ids:
        data = load_platform(pid, ROOT / "platforms")
        assert "generation" in data, f"{pid}.json lacks a generation block"
        result = metadata_with(data, [generated_manifest(platform=pid)])
        assert result["synthetic_media"]["field"] == data["generation"]["disclosure"]["field"]
