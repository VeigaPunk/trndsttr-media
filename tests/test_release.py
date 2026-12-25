"""Unit tests for release.build_release; every external boundary is mocked."""

from __future__ import annotations

import csv
import fcntl
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
from unittest import mock

import pytest

from trndsttr_media import media, release

AUDIO_INFO = {
    "format": {"container": "mp3", "duration": 123.456, "size": 4},
    "streams": [{"index": 0, "codec_type": "audio", "codec_name": "mp3",
                 "sample_rate": 44100, "channels": 2}],
}


def distributor_platform() -> dict:
    music_block = {
        "role": "distributor",
        "ingestion": "distributor",
        "accepted_containers": ["wav", "flac"],
        "audio_codecs": ["pcm_s24le", "flac"],
        "sample_rate": 44100,
        "bit_depth": 24,
        "loudness_lufs": -14,
        "true_peak_dbtp": -1,
        "cover": {"width": 3000, "height": 3000, "formats": ["jpg", "png"], "max_bytes": None},
        "wrap": None,
        "notes": [],
        "sources": [],
    }
    return {
        "id": "spotifytest",
        "accepted_containers": ["wav", "flac"],
        "video_codecs": [],
        "audio_codecs": ["pcm_s24le", "flac"],
        "profiles": {"square": {"width": 3000, "height": 3000}},
        "default_frame": "square",
        "generation": {"targets": {"cover": {
            "width": 3000, "height": 3000, "formats": ["jpg", "png"], "max_bytes": None,
            "evidence": "documented",
        }}},
        "music": music_block,
    }


def wrap_platform() -> dict:
    platform = distributor_platform()
    platform["id"] = "youtubetest"
    platform["accepted_containers"] = ["mp4"]
    platform["audio_codecs"] = ["aac"]
    platform["music"] = {
        **platform["music"],
        "role": "wrap_video",
        "ingestion": "upload",
        "accepted_containers": ["mp4"],
        "audio_codecs": ["aac"],
        "wrap": {"frame": "square", "container": "mp4"},
    }
    return platform


def make_source(root: Path, names=("Alpha.mp3", "beta_song.ogg")) -> Path:
    source = root / "ost"
    source.mkdir()
    for name in names:
        (source / name).write_bytes(f"audio:{name}".encode())
    return source


def render_success(input_path, output_path, platform, **kwargs):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(f"deliverable:{Path(input_path).name}".encode())
    return 0, {"kind": "media-render", "ok": True, "checks": []}


@pytest.fixture(autouse=True)
def audio_probe():
    with mock.patch("trndsttr_media.release.media.probe", return_value=AUDIO_INFO) as probe:
        yield probe


@pytest.fixture(autouse=True)
def no_tags():
    with mock.patch("trndsttr_media.release.music.read_tags", return_value={}) as patched:
        yield patched


@pytest.fixture(autouse=True)
def compose_cover():
    calls: list[dict] = []

    def compose(platform, background, title, out, **kwargs):
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(f"cover:{title}".encode())
        calls.append({"platform": platform, "background": Path(background), "title": title,
                      "out": out, "kwargs": kwargs})
        return {"kind": "image", "role": "cover"}

    with mock.patch("trndsttr_media.release.compose.compose_cover", side_effect=compose) as patched:
        yield calls, patched


@pytest.fixture
def rendered():
    calls: list[dict] = []

    def render(input_path, output_path, platform, **kwargs):
        calls.append({"input": Path(input_path), "output": Path(output_path),
                      "platform": platform, "kwargs": kwargs})
        return render_success(input_path, output_path, platform, **kwargs)

    with mock.patch("trndsttr_media.release.media.render", side_effect=render) as patched:
        yield calls, patched


@pytest.fixture
def background(tmp_path):
    path = tmp_path / "background.png"
    path.write_bytes(b"png")
    return path


# ---------------------------------------------------------------- distributor


def test_distributor_package_and_report(tmp_path, background, rendered):
    calls, patched = rendered
    source = make_source(tmp_path)
    out = tmp_path / "package"
    code, report = release.build_release(
        source, distributor_platform(), out, artist="Tester", background=background,
    )

    assert code == 0
    assert report["kind"] == "media-release" and report["schema_version"] == 1
    assert report["platform"] == "spotifytest"
    assert report["artist"] == "Tester"
    assert report["source"] == str(source) and report["out"] == str(out)
    assert report["normalize"] is False
    assert report["evidence"] == "empirically_tested"
    assert [track["source"] for track in report["tracks"]] == ["Alpha.mp3", "beta_song.ogg"]
    assert [track["deliverable"] for track in report["tracks"]] == [
        "audio/01 - Alpha.flac", "audio/02 - beta song.flac",
    ]
    for track in report["tracks"]:
        assert set(track) == {"index", "source", "title", "sha256", "deliverable", "ok"}
        assert track["ok"] is True
    assert report["tracks"][0]["sha256"] == hashlib.sha256((source / "Alpha.mp3").read_bytes()).hexdigest()
    assert [check["name"] for check in report["checks"]] == [
        "music_role", "audio_files", "covers", "deliverables",
    ]
    assert all(check["ok"] for check in report["checks"])

    for track in report["tracks"]:
        assert (out / track["deliverable"]).is_file()
    assert (out / "covers" / "alpha.jpg").is_file()
    assert (out / "covers" / "beta-song.jpg").is_file()
    assert (out / "release.json").is_file()
    assert (out / "release.csv").is_file()
    assert (out / "SHA256SUMS").is_file()
    assert not list(out.glob(".release-work-*"))

    assert patched.call_count == 2
    kwargs = calls[0]["kwargs"]
    assert kwargs["cover"].parts[-2:] == ("covers", "alpha.jpg")
    assert kwargs["normalize"] is False
    assert kwargs["ffmpeg"] == "ffmpeg" and kwargs["ffprobe"] == "ffprobe"
    assert calls[0]["input"] == source / "Alpha.mp3"


def test_wrap_package_uses_temp_cover_and_cleans_it(tmp_path, background, rendered):
    calls, _ = rendered
    source = make_source(tmp_path, ("One.mp3",))
    out = tmp_path / "youtube"
    code, report = release.build_release(source, wrap_platform(), out, background=background)

    assert code == 0
    assert report["tracks"][0]["deliverable"] == "video/01 - One.mp4"
    cover = calls[0]["kwargs"]["cover"]
    assert cover.parent.name.startswith(".release-work-")
    assert not cover.exists()
    assert not (out / "covers").exists()
    assert not list(out.glob(".release-work-*"))
    assert (out / report["tracks"][0]["deliverable"]).is_file()


def test_normalize_is_forwarded(tmp_path, background, rendered):
    calls, _ = rendered
    source = make_source(tmp_path, ("One.mp3",))
    code, _ = release.build_release(
        source, distributor_platform(), tmp_path / "package",
        background=background, normalize=True,
    )
    assert code == 0
    kwargs = calls[0]["kwargs"]
    assert kwargs["normalize"] is True


# ---------------------------------------------------------------- covers


def test_cover_dir_covers_are_reused_and_copied(tmp_path, background, compose_cover, rendered):
    compose_calls, _ = compose_cover
    calls, _ = rendered
    source = make_source(tmp_path, ("Chill_Ol'_Fan.mp3", "Other.mp3"))
    cover_dir = tmp_path / "cover-dir"
    cover_dir.mkdir()
    (cover_dir / "chill-ol-fan.png").write_bytes(b"artwork")
    out = tmp_path / "package"

    code, report = release.build_release(
        source, distributor_platform(), out, background=background, cover_dir=cover_dir,
    )

    assert code == 0
    assert report["tracks"][0]["title"] == "Chill Ol' Fan"
    assert (out / "covers" / "chill-ol-fan.png").read_bytes() == b"artwork"
    assert [call["title"] for call in compose_calls] == ["Other"]
    assert calls[0]["kwargs"]["cover"].name == "chill-ol-fan.png"
    assert calls[1]["kwargs"]["cover"].name == "other.jpg"
    assert (out / "covers" / "other.jpg").is_file()


def test_slug_collisions_share_one_cover(tmp_path, background, compose_cover, rendered):
    compose_calls, patched = compose_cover
    calls, _ = rendered
    source = make_source(tmp_path, (
        "Fiesta  del-Sombrerero Loco.mp3",
        "Fiesta_del_Sombrerero_Loco.mp3",
    ))
    out = tmp_path / "package"
    code, report = release.build_release(source, distributor_platform(), out, background=background)

    assert code == 0
    assert patched.call_count == 1
    assert len(compose_calls) == 1
    covers = {call["kwargs"]["cover"].name for call in calls}
    assert covers == {"fiesta-del-sombrerero-loco.jpg"}
    assert [path.name for path in (out / "covers").iterdir()] == ["fiesta-del-sombrerero-loco.jpg"]
    assert len({track["deliverable"] for track in report["tracks"]}) == 2


def test_composition_requires_a_background(tmp_path):
    source = make_source(tmp_path, ("One.mp3",))
    out = tmp_path / "package"
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, distributor_platform(), out)
    assert exc.value.exit_code == 2
    assert "--background" in str(exc.value)
    assert not (out / "release.json").exists()
    assert not list(out.glob(".release-work-*"))


def test_missing_background_file_errors(tmp_path):
    source = make_source(tmp_path, ("One.mp3",))
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, distributor_platform(), tmp_path / "package",
                              background=tmp_path / "missing.png")
    assert exc.value.exit_code == 2 and "--background not found" in str(exc.value)


def test_auto_background_is_generated_once_and_reused(tmp_path, compose_cover, rendered):
    compose_calls, _ = compose_cover
    source = make_source(tmp_path)

    def auto(path, seed_text, ffmpeg, runner):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"auto")

    with mock.patch("trndsttr_media.release._auto_background", side_effect=auto) as patched:
        code, report = release.build_release(
            source, distributor_platform(), tmp_path / "package",
            artist="Tester", background="auto",
        )

    assert code == 0 and len(report["tracks"]) == 2
    patched.assert_called_once()
    assert patched.call_args.args[1] == "spotifytest|Tester|ost"
    backgrounds = {call["background"] for call in compose_calls}
    assert len(backgrounds) == 1
    assert next(iter(backgrounds)).name == "background.png"


def test_gradient_argv_is_deterministic():
    first = release._gradient_argv("ffmpeg", Path("a.png"), "seed")
    second = release._gradient_argv("ffmpeg", Path("b.png"), "seed")
    other = release._gradient_argv("ffmpeg", Path("a.png"), "other")
    assert first[first.index("-i") + 1] == second[second.index("-i") + 1]
    assert first[first.index("-i") + 1] != other[other.index("-i") + 1]
    assert "s=1920x1920" in first[first.index("-i") + 1]


# ---------------------------------------------------------------- failures


def test_failed_track_exits_1_with_complete_report(tmp_path, background):
    source = make_source(tmp_path, ("Alpha.mp3", "Bad.mp3"))
    out = tmp_path / "package"

    def render(input_path, output_path, platform, **kwargs):
        if Path(input_path).name == "Bad.mp3":
            raise media.MediaError("ffmpeg exploded", exit_code=1)
        return render_success(input_path, output_path, platform, **kwargs)

    with mock.patch("trndsttr_media.release.media.render", side_effect=render):
        code, report = release.build_release(source, distributor_platform(), out, background=background)

    assert code == 1
    assert len(report["tracks"]) == 2
    assert report["tracks"][0]["ok"] is True
    failed = report["tracks"][1]
    assert failed["ok"] is False and "ffmpeg exploded" in failed["error"]
    assert not (out / failed["deliverable"]).exists()
    assert report["checks"][-1] == {"name": "deliverables", "ok": False,
                                    "detail": "1/2 deliverable(s) verified"}
    document = json.loads((out / "release.json").read_text(encoding="utf-8"))
    assert document["tracks"][1]["error"] == "ffmpeg exploded"
    rows = list(csv.reader(io.StringIO((out / "release.csv").read_text(encoding="utf-8"))))
    assert [row[0] for row in rows[1:]] == ["audio/01 - Alpha.flac"]
    sums = (out / "SHA256SUMS").read_text(encoding="utf-8")
    assert "audio/01 - Alpha.flac" in sums and "audio/02 - Bad.flac" not in sums


def test_failed_render_leaves_no_partial_deliverable(tmp_path, background):
    source = make_source(tmp_path, ("One.mp3",))
    out = tmp_path / "package"

    def render(input_path, output_path, platform, **kwargs):
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"partial")
        return 1, {"checks": [{"name": "audio_stream", "ok": False, "detail": "no audio stream"}]}

    with mock.patch("trndsttr_media.release.media.render", side_effect=render):
        code, report = release.build_release(source, distributor_platform(), out, background=background)

    assert code == 1
    assert report["tracks"][0]["ok"] is False
    assert not (out / "audio" / "01 - One.flac").exists()
    assert not (out / "audio" / "01 - One.flac.manifest.json").exists()


def test_verification_failure_is_reported(tmp_path, background):
    source = make_source(tmp_path, ("One.mp3",))
    manifest = {"checks": [{"name": "audio_stream", "ok": False, "detail": "no audio stream"}]}
    with mock.patch("trndsttr_media.release.media.render", return_value=(1, manifest)):
        code, report = release.build_release(source, distributor_platform(),
                                             tmp_path / "package", background=background)
    assert code == 1
    error = report["tracks"][0]["error"]
    assert "deliverable failed verification" in error and "audio_stream" in error


def test_probe_without_audio_stream_fails_the_track(tmp_path, background, rendered):
    video_info = {"format": {"duration": 1.0}, "streams": [
        {"index": 0, "codec_type": "video", "codec_name": "h264", "width": 320, "height": 240},
    ]}
    source = make_source(tmp_path, ("One.mp3",))
    with mock.patch("trndsttr_media.release.media.probe", return_value=video_info):
        code, report = release.build_release(source, distributor_platform(),
                                             tmp_path / "package", background=background)
    assert code == 1
    assert report["tracks"][0]["error"] == "input has no audio stream"


# ---------------------------------------------------------------- args


def test_platform_without_music_profile(tmp_path, background):
    source = make_source(tmp_path, ("One.mp3",))
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, {"id": "videoonly"}, tmp_path / "package", background=background)
    assert exc.value.exit_code == 2 and "no music deliverable profile" in str(exc.value)


def test_unsupported_role_is_rejected_upfront(tmp_path, background):
    source = make_source(tmp_path, ("One.mp3",))
    platform = distributor_platform()
    platform["music"] = {**platform["music"], "role": "unsupported", "ingestion": "none"}
    out = tmp_path / "package"
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, platform, out, background=background)
    assert exc.value.exit_code == 2 and "does not accept music deliverables" in str(exc.value)
    assert not out.exists()


def test_empty_source_is_rejected(tmp_path, background):
    source = tmp_path / "empty"
    source.mkdir()
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, distributor_platform(), tmp_path / "package", background=background)
    assert exc.value.exit_code == 2 and "no audio files found" in str(exc.value)


def test_distributor_requires_a_flac_container(tmp_path, background):
    platform = distributor_platform()
    platform["accepted_containers"] = ["wav"]
    platform["music"] = {**platform["music"], "accepted_containers": ["wav"]}
    with pytest.raises(media.MediaError) as exc:
        release.build_release(make_source(tmp_path, ("One.mp3",)), platform,
                              tmp_path / "package", background=background)
    assert exc.value.exit_code == 2 and "does not accept flac" in str(exc.value)


def test_wrap_profile_requires_mp4_container(tmp_path, background):
    source = make_source(tmp_path, ("One.mp3",))
    platform = wrap_platform()
    platform["music"] = {**platform["music"], "wrap": {"frame": "square", "container": "mov"}}
    with pytest.raises(media.MediaError) as exc:
        release.build_release(source, platform, tmp_path / "package", background=background)
    assert exc.value.exit_code == 2 and "must be mp4" in str(exc.value)


def test_recursive_discovers_subdirectories(tmp_path, background, rendered):
    source = tmp_path / "ost"
    source.mkdir()
    (source / "one.mp3").write_bytes(b"audio:one")
    originals = source / "original-ogg"
    originals.mkdir()
    (originals / "one.ogg").write_bytes(b"audio:original")

    flat_code, flat = release.build_release(
        source, distributor_platform(), tmp_path / "flat", background=background,
    )
    deep_code, deep = release.build_release(
        source, distributor_platform(), tmp_path / "deep", background=background, recursive=True,
    )

    assert flat_code == deep_code == 0
    assert [track["source"] for track in flat["tracks"]] == ["one.mp3"]
    assert [track["source"] for track in deep["tracks"]] == ["one.mp3", "original-ogg/one.ogg"]


# ---------------------------------------------------------------- csv and checksums


def test_csv_header_rows_and_tag_values(tmp_path, background, rendered):
    source = make_source(tmp_path, ("Chill_Ol'_Fan.mp3", "Untagged.mp3"))
    out = tmp_path / "package"

    def tags(path, **kwargs):
        if Path(path).name.startswith("Chill"):
            return {"title": "Chill Ol' Fan", "isrc": "USRC17607839", "upc": "036000291452",
                    "language": "eng", "genre": "Pop", "explicit": "yes"}
        return {"isrc": "bad-isrc", "upc": "123"}

    with mock.patch("trndsttr_media.release.music.read_tags", side_effect=tags):
        code, report = release.build_release(
            source, distributor_platform(), out, artist="Artist", background=background,
        )

    assert code == 0
    rows = list(csv.reader(io.StringIO((out / "release.csv").read_text(encoding="utf-8"))))
    assert rows[0] == list(release.CSV_COLUMNS)
    assert rows[1] == ["audio/01 - Chill Ol' Fan.flac", "Chill Ol' Fan", "Artist", "123.456",
                       "USRC17607839", "036000291452", "true", "eng", "Pop"]
    assert rows[2] == ["audio/02 - Untagged.flac", "Untagged", "Artist", "123.456", "", "", "false", "", ""]
    assert report["tracks"][0]["title"] == "Chill Ol' Fan"


def test_sha256sums_cover_every_package_file(tmp_path, background, rendered):
    source = make_source(tmp_path)
    out = tmp_path / "package"
    code, _ = release.build_release(source, distributor_platform(), out, background=background)
    assert code == 0

    lines = [line for line in (out / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if line]
    relative = [line.split("  ", 1)[1] for line in lines]
    assert relative == sorted(relative)
    for expected in ("audio/01 - Alpha.flac", "audio/02 - beta song.flac",
                     "covers/alpha.jpg", "covers/beta-song.jpg", "release.json", "release.csv"):
        assert expected in relative
    for line in lines:
        digest, name = line.split("  ", 1)
        assert digest == hashlib.sha256((out / name).read_bytes()).hexdigest()


# ---------------------------------------------------------------- re-runs


def snapshot(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def assert_sums_cover(out: Path) -> None:
    """SHA256SUMS lists every file in the package except itself, with the right digest."""
    lines = (out / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    listed = {name: digest for digest, name in (line.split("  ", 1) for line in lines)}
    assert listed == {name: hashlib.sha256(data).hexdigest()
                      for name, data in snapshot(out).items() if name != "SHA256SUMS"}


@pytest.fixture
def sidecars(compose_cover):
    """Compose covers the way the real one does: refuse leftovers and write a timestamped sidecar."""
    clock = itertools.count()

    def compose(platform, background, title, out, **kwargs):
        sidecar = Path(f"{out}.generation.json")
        assert not out.exists() and not sidecar.exists()
        out.write_bytes(f"cover:{title}".encode())
        now = next(clock)
        sidecar.write_text(json.dumps({"kind": "image", "request": {"background": Path(background).read_bytes().hex()},
                                       "started_at": now, "finished_at": now}), encoding="utf-8")

    compose_cover[1].side_effect = compose


@pytest.fixture
def package(tmp_path, background, rendered, sidecars):
    """A finished two-track package: ``(source, out, files)``."""
    source, out = make_source(tmp_path), tmp_path / "package"
    code, _ = release.build_release(source, distributor_platform(), out, background=background)
    assert code == 0
    assert_sums_cover(out)
    assert "covers/alpha.jpg.generation.json" in snapshot(out)
    return source, out, snapshot(out)


def test_overwrite_rerun_is_identical(package, background):
    source, out, before = package
    code, _ = release.build_release(source, distributor_platform(), out, background=background, overwrite=True)
    assert code == 0
    assert snapshot(out) == before


def test_overwrite_records_a_changed_cover_source(package, background):
    source, out, before = package
    background.write_bytes(b"another png")
    code, _ = release.build_release(source, distributor_platform(), out, background=background, overwrite=True)
    assert code == 0
    sidecar = "covers/alpha.jpg.generation.json"
    assert snapshot(out)[sidecar] != before[sidecar]
    assert_sums_cover(out)


def test_rerun_without_overwrite_is_refused_before_any_work(package, background, compose_cover, rendered):
    source, out, before = package
    compose_cover[1].reset_mock()
    rendered[1].reset_mock()
    with pytest.raises(media.MediaError, match="pass --overwrite") as exc:
        release.build_release(source, distributor_platform(), out, background=background)
    assert exc.value.exit_code == 2
    compose_cover[1].assert_not_called()
    rendered[1].assert_not_called()
    assert snapshot(out) == before


@pytest.mark.parametrize("existing", [
    "audio/01 - Alpha.flac", "covers/alpha.jpg", "covers/alpha.jpg.generation.json", "SHA256SUMS",
])
def test_any_existing_target_is_refused(tmp_path, background, rendered, existing):
    out = tmp_path / "package"
    (out / existing).parent.mkdir(parents=True)
    (out / existing).write_bytes(b"mine")
    with pytest.raises(media.MediaError, match="refusing to overwrite existing"):
        release.build_release(make_source(tmp_path), distributor_platform(), out, background=background)
    assert snapshot(out) == {existing: b"mine"}


def test_covers_already_in_the_package_can_be_the_cover_dir(tmp_path, rendered):
    out = tmp_path / "package"
    covers = out / "covers"
    covers.mkdir(parents=True)
    (covers / "alpha.png").write_bytes(b"artwork")
    (covers / "alpha.png.generation.json").write_text("{}")
    code, _ = release.build_release(make_source(tmp_path, ("Alpha.mp3",)), distributor_platform(), out,
                                    cover_dir=covers)
    assert code == 0
    assert (covers / "alpha.png").read_bytes() == b"artwork"
    assert_sums_cover(out)


def test_supplied_cover_replaces_a_composed_one_and_its_sidecar(tmp_path, package, background):
    source, out, _ = package
    supplied = tmp_path / "supplied"
    supplied.mkdir()
    (supplied / "alpha.jpg").write_bytes(b"artwork")
    code, _ = release.build_release(source, distributor_platform(), out, background=background,
                                    cover_dir=supplied, overwrite=True)
    assert code == 0
    assert (out / "covers" / "alpha.jpg").read_bytes() == b"artwork"
    assert not (out / "covers" / "alpha.jpg.generation.json").exists()
    assert_sums_cover(out)


@pytest.mark.parametrize("step", ["compose", "render"])
def test_failed_overwrite_keeps_the_existing_package(package, background, compose_cover, rendered, step):
    source, out, before = package
    (compose_cover if step == "compose" else rendered)[1].side_effect = media.MediaError("boom", exit_code=1)
    code, report = release.build_release(source, distributor_platform(), out, background=background,
                                         artist="New", overwrite=True)
    assert code == 1
    assert snapshot(out) == before
    assert report["checks"][-1]["name"] == "package" and report["checks"][-1]["ok"] is False
    assert all("existing package was left unchanged" in track["error"] for track in report["tracks"])


def test_track_that_never_delivered_does_not_block_an_overwrite(tmp_path, background):
    source, out = make_source(tmp_path, ("Alpha.mp3", "Bad.mp3")), tmp_path / "package"

    def render(input_path, output_path, platform, **kwargs):
        if Path(input_path).name == "Bad.mp3":
            raise media.MediaError("ffmpeg exploded", exit_code=1)
        return render_success(input_path, output_path, platform, **kwargs)

    with mock.patch("trndsttr_media.release.media.render", side_effect=render):
        for artist in ("Old", "New"):
            code, _ = release.build_release(source, distributor_platform(), out, background=background,
                                            artist=artist, overwrite=True)
            assert code == 1
            assert json.loads((out / "release.json").read_text(encoding="utf-8"))["artist"] == artist
    assert_sums_cover(out)


def test_interrupted_publish_is_rolled_back(tmp_path, package, background):
    source, out, before = package
    (source / "zulu.mp3").write_bytes(b"audio:new")
    supplied = tmp_path / "supplied"
    supplied.mkdir()
    (supplied / "alpha.jpg").write_bytes(b"artwork")
    replace = os.replace

    def failing(src, dst):
        if Path(dst) == out / "SHA256SUMS" and Path(src).parent.name == "package":
            raise KeyboardInterrupt
        replace(src, dst)

    with mock.patch("trndsttr_media.release.os.replace", side_effect=failing), pytest.raises(KeyboardInterrupt):
        release.build_release(source, distributor_platform(), out, background=background, artist="New",
                              cover_dir=supplied, overwrite=True)
    assert snapshot(out) == before


def test_concurrent_run_on_the_same_out_is_refused(package, background):
    source, out, before = package
    fd = os.open(out, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        with pytest.raises(media.MediaError, match="another release run") as exc:
            release.build_release(source, distributor_platform(), out, background=background, overwrite=True)
    finally:
        os.close(fd)
    assert exc.value.exit_code == 1
    assert snapshot(out) == before
