"""Offline tests for `media showcase`: the spec, the captions, the layout and one real build."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from trndsttr_media import compose, media, showcase
from trndsttr_media.cli import main
from trndsttr_media.platforms import PlatformError, load_platform, validate_platform

CHROMIUM = next((path for name in compose.CHROMIUM_CANDIDATES if (path := shutil.which(name))), None)
needs_chromium = pytest.mark.skipif(CHROMIUM is None, reason="no Chromium browser on PATH")


def make(target: Path, *source: str) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *source, str(target)], check=True)
    return target


@pytest.fixture(scope="module")
def footage(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("showcase")
    make(folder / "app.mp4", "-f", "lavfi", "-i", "testsrc2=size=216x468:rate=30:duration=2", "-pix_fmt", "yuv420p")
    make(folder / "line.wav", "-f", "lavfi", "-i", "sine=frequency=300:duration=0.6")
    return folder


def write(folder: Path, name: str = "spec.json", **changes) -> Path:
    spec = {"kind": "media-showcase", "schema_version": 1, "name": "Demo & Co", "clips": {"app": "app.mp4"},
            "end": ["Demo", "*example.org"],
            "cuts": {"reel": {"platform": "instagram", "shots": [{"clip": "app", "seconds": 1, "text": "Hi"}]}}}
    spec.update(changes)
    path = folder / name
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path


def shots(*items: dict) -> dict:
    return {"cuts": {"reel": {"platform": "instagram", "shots": list(items)}}}


@pytest.mark.parametrize(("changes", "message"), [
    ({"kind": "other"}, "needs kind"),
    ({"colour": "red"}, "unknown keys: colour"),
    ({"accent": "red"}, "must be a color"),
    ({"clips": {"app": "missing.mp4"}}, "not found: missing.mp4"),
    (shots({"clip": "other", "seconds": 1}), "unknown clip 'other'"),
    (shots({"clip": "app"}), "needs seconds or a voice"),
    (shots({"clip": "app", "seconds": True}), "wrong type"),
    (shots({"clip": "app", "seconds": 1, "from": 2, "to": 1}), "from must come before to"),
    (shots({"clip": "app", "seconds": 1, "zoom": 0.5}), "zoom is at least 1"),
    (shots({"end": True, "seconds": 1}), "cannot open a cut"),
    ({"cuts": {"Bad Name": {"platform": "tiktok", "shots": [{"clip": "app", "seconds": 1}]}}}, "must be lowercase"),
])
def test_a_broken_spec_is_refused_before_any_work(footage, changes, message):
    with pytest.raises(media.MediaError, match=message):
        showcase.load_spec(write(footage, "broken.json", **changes))


def test_captions_break_at_clauses_and_never_end_on_a_stray_word():
    told = showcase.phrases("It plays. The app does all of that on your phone.", 5)
    assert [text for text, _ in told] == ["It plays.", "The app does all", "of that on your phone."]
    assert " ".join(text for text, _ in told) == "It plays. The app does all of that on your phone."
    assert sum(seconds for _, seconds in told) == pytest.approx(5)


@pytest.mark.parametrize("name", ["tiktok", "instagram", "youtube"])
def test_portrait_captions_stay_inside_the_free_area(name):
    platform = load_platform(name)
    safe, place = platform["cut"]["safe"], showcase.layout(platform, "portrait")
    assert place["name_y"] >= safe["top"]
    assert place["x"] >= safe["left"]
    assert place["x"] + place["tw"] <= place["w"] - safe["right"]
    assert place["ty"] + place["th"] <= place["h"] - safe["bottom"]
    assert place["pw"] > 0.9 * place["w"]  # the app fills the frame, it is not a small phone in the middle


@pytest.mark.parametrize(("focus", "zoom", "top"), [(0, 1, 0), (1, 1, 1340), (0, 2, 0)])
def test_crop_keeps_the_panel_shape_and_stays_in_the_recording(focus, zoom, top):
    w, h, x, y = showcase.crop((1080, 2340), {"pw": 1000, "ph": 926}, focus, zoom)
    assert w / h == pytest.approx(1000 / 926, abs=0.01)
    assert x >= 0 and x + w <= 1080 and y + h <= 2340
    assert y == pytest.approx(top, abs=2)


def test_the_length_comes_from_the_platform_unless_the_cut_says_otherwise():
    tiktok = load_platform("tiktok")
    assert showcase.check_cut(tiktok, 70) == []
    assert "outside the 65 to 90s" in showcase.check_cut(tiktok, 30)[0]
    assert showcase.check_cut(tiktok, 30, [20, 40]) == []


@pytest.mark.parametrize("change", [
    {"seconds": [9, 3]}, {"seconds": [3]}, {"safe": {"top": 1}}, {"source": "http://x.org"}, {"evidence": "hearsay"},
    {"safe": {"top": -1, "bottom": 0, "left": 0, "right": 0}}])
def test_a_platform_with_a_broken_cut_block_is_refused(change):
    profile = load_platform("tiktok")
    profile["cut"].update(change)
    with pytest.raises(PlatformError, match="cut."):
        validate_platform(profile, "tiktok")


@needs_chromium
def test_one_spec_builds_a_cut_per_platform(footage, tmp_path, capsys):
    voiced = {"clip": "app", "voice": "line.wav", "say": "It plays."}
    spec = write(footage, cuts={
        "short": {"platform": "youtube", "length": [1, 5],
                  "shots": [{"clip": "app", "to": 1, "seconds": 1, "text": "Hi"}, voiced, {"end": True, "seconds": 0.5}]},
        "wide": {"platform": "youtube", "frame": "landscape", "shots": [{"clip": "app", "seconds": 0.5, "text": "Hi"}]}})
    assert main(["showcase", str(spec), "--out", str(tmp_path), "--json"]) == 0
    short, wide = json.loads(capsys.readouterr().out)["cuts"]
    # The voice line is 0.6s and gets its lead and tail, so the shot is 0.95s.
    assert [shot["at"] for shot in short["shots"]] == pytest.approx([0, 1, 1.95], abs=0.05)
    assert short["seconds"] == pytest.approx(2.45, abs=0.1)
    assert not any("outside" in warning for warning in short["warnings"])
    assert any("outside" in warning for warning in wide["warnings"])
    for cut, size in ((short, (1080, 1920)), (wide, (1920, 1080))):
        info = media.probe(tmp_path / cut["file"])
        assert media.display_dims(media.video_stream(info)) == size
    assert sorted(path.name for path in tmp_path.iterdir()) == ["short.mp4", "wide.mp4"]


def test_an_unknown_cut_is_refused(footage, tmp_path, capsys):
    assert main(["showcase", str(write(footage)), "--out", str(tmp_path), "--only", "nope"]) == 2
    assert "the spec has reel" in capsys.readouterr().err
