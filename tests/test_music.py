"""Unit tests for trndsttr_media.music with an injected ffprobe runner."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from trndsttr_media import music
from trndsttr_media.media import MediaError


def result(payload, returncode: int = 0, stderr: str = "") -> subprocess.CompletedProcess:
    stdout = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.CompletedProcess(["ffprobe"], returncode, stdout=stdout, stderr=stderr)


# ---------------------------------------------------------------- titles and slugs


@pytest.mark.parametrize("filename,expected", [
    ("Chill_Ol'_Fan.mp3", "Chill Ol' Fan"),
    ("fiesta_del_sombrerero_loco.ogg", "fiesta del sombrerero loco"),
    ("Mad hatter's March.mp3", "Mad hatter's March"),
    ("good-ol-banger.mp3", "good ol banger"),
    ("stare-away-to-heaven.mp3", "stare away to heaven"),
    ("  double__space  name .flac", "double space name"),
])
def test_title_from_filename(filename, expected):
    assert music.title_from_filename(filename) == expected


def test_title_from_filename_accepts_paths():
    assert music.title_from_filename(Path("/music/ost/Ol'_Fan.mp3")) == "Ol' Fan"


@pytest.mark.parametrize("text,expected", [
    ("Chill Ol' Fan", "chill-ol-fan"),
    ("Fiesta del Sombrerero Loco", "fiesta-del-sombrerero-loco"),
    ("  --Hello, World!--  ", "hello-world"),
    ("Mad hatter's March", "mad-hatter-s-march"),
])
def test_slugify(text, expected):
    assert music.slugify(text) == expected


def test_slugify_collisions_are_deterministic():
    first = "Fiesta del Sombrerero Loco"
    second = "Fiesta  del - Sombrerero, Loco"
    assert first != second
    assert music.slugify(first) == music.slugify(second) == "fiesta-del-sombrerero-loco"


def test_slugify_drops_non_ascii():
    assert music.slugify("夜のフィエスタ") == ""


def test_slugify_rejects_non_string():
    with pytest.raises(MediaError):
        music.slugify(None)


# ---------------------------------------------------------------- tags


def test_read_tags_lowercases_and_strips(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"audio")
    runner = mock.Mock(return_value=result({"format": {"tags": {
        "TITLE": " Chill Ol' Fan ", "Artist": "Someone", "EMPTY": "   ",
    }}}))
    tags = music.read_tags(path, runner=runner)
    assert tags == {"title": "Chill Ol' Fan", "artist": "Someone"}
    assert runner.call_args.args[0][-1] == str(path)


def test_read_tags_empty_dict_for_untagged_file(tmp_path):
    path = tmp_path / "song.ogg"
    path.write_bytes(b"audio")
    assert music.read_tags(path, runner=mock.Mock(return_value=result({"format": {"tags": None}}))) == {}
    assert music.read_tags(path, runner=mock.Mock(return_value=result({"format": {}}))) == {}


def test_read_tags_missing_file(tmp_path):
    with pytest.raises(MediaError) as exc:
        music.read_tags(tmp_path / "missing.mp3")
    assert exc.value.exit_code == 2 and "input not found" in str(exc.value)


def test_read_tags_ffprobe_failure(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"audio")
    runner = mock.Mock(return_value=result("", returncode=1, stderr="invalid data"))
    with pytest.raises(MediaError) as exc:
        music.read_tags(path, runner=runner)
    assert exc.value.exit_code == 1 and "invalid data" in str(exc.value)


def test_read_tags_invalid_json(tmp_path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"audio")
    with pytest.raises(MediaError) as exc:
        music.read_tags(path, runner=mock.Mock(return_value=result("not json")))
    assert exc.value.exit_code == 1 and "invalid JSON" in str(exc.value)


# ---------------------------------------------------------------- identifiers


@pytest.mark.parametrize("value,valid", [
    ("USRC17607839", True),
    ("GBAYE0601498", True),
    ("GB1AA2300001", True),
    ("usrc17607839", False),
    ("USRC1760783", False),
    ("USRC176078390", False),
    ("USR17607839A", False),
    ("", False),
    (None, False),
])
def test_isrc_valid(value, valid):
    assert music.isrc_valid(value) is valid


@pytest.mark.parametrize("value,valid", [
    ("036000291452", True),      # UPC-A
    ("4006381333931", True),     # EAN-13
    ("036000291453", False),
    ("4006381333932", False),
    ("03600029145", False),
    ("40063813339311", False),
    ("03600029145X", False),
    ("", False),
])
def test_upc_valid_checks_gs1_digit(value, valid):
    assert music.upc_valid(value) is valid


# ---------------------------------------------------------------- loudness


def test_loudness_filter_defaults():
    assert music.loudness_filter() == "loudnorm=I=-14:TP=-1:LRA=11"


def test_loudness_filter_custom_values():
    assert music.loudness_filter(-16, -2, 9) == "loudnorm=I=-16:TP=-2:LRA=9"
    assert music.loudness_filter(lufs=-9.5, true_peak=-1.5, lra=7) == "loudnorm=I=-9.5:TP=-1.5:LRA=7"


@pytest.mark.parametrize("kwargs", [{"lufs": "loud"}, {"true_peak": float("inf")}, {"lra": float("nan")}])
def test_loudness_filter_rejects_bad_numbers(kwargs):
    with pytest.raises(MediaError):
        music.loudness_filter(**kwargs)


def test_audio_suffixes():
    assert music.AUDIO_SUFFIXES == {".mp3", ".wav", ".flac", ".ogg", ".m4a"}
