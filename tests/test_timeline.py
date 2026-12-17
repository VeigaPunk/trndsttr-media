"""Tests for the lunar script timeline parser and `media timeline` CLI."""

from __future__ import annotations

import json

import pytest

from trndsttr_media import media
from trndsttr_media.cli import main
from trndsttr_media.timeline import ScriptGrammarError, format_time, parse_script, validate_timeline

RAW = (
    "923 lunar spell cast 1017 allience approval 1100 lunar spell cast "
    "1114 chidori needs editing for spell compatibility 1124 "
    "1256 lunar spell cast 1301 1333 cockblock evidence 1506 blame lag 1510"
)


def test_exact_lunar_script_trim_window():
    manifest = parse_script(RAW)
    assert manifest["kind"] == "media-timeline"
    assert manifest["schema_version"] == 1
    assert manifest["source"] == RAW
    assert manifest["trim"] == {
        "source_start_seconds": 563,
        "source_end_seconds": 910,
        "duration_seconds": 347,
        "source_start_time": "09:23",
        "source_end_time": "15:10",
        "duration_time": "05:47",
    }
    assert [check["ok"] for check in manifest["checks"]] == [True, True]


def test_exact_lunar_script_timestamps():
    manifest = parse_script(RAW)
    assert [t["raw"] for t in manifest["timestamps"]] == [
        "923", "1017", "1100", "1114", "1124", "1256", "1301", "1333", "1506", "1510",
    ]
    assert [t["source_seconds"] for t in manifest["timestamps"]] == [
        563, 617, 660, 674, 684, 776, 781, 813, 906, 910,
    ]
    assert [t["relative_seconds"] for t in manifest["timestamps"]] == [
        0, 54, 97, 111, 121, 213, 218, 250, 343, 347,
    ]
    assert [t["role"] for t in manifest["timestamps"]] == [
        "cue", "cue", "cue", "cue", "unlabeled", "cue", "unlabeled", "cue", "cue", "end",
    ]


def test_exact_lunar_script_cues():
    manifest = parse_script(RAW)
    assert [
        (c["raw_timestamp"], c["relative_time"], c["duration_seconds"], c["label"], c["slug"])
        for c in manifest["cues"]
    ] == [
        ("923", "00:00", 54, "lunar spell cast", "lunar-spell-cast"),
        ("1017", "00:54", 43, "allience approval", "allience-approval"),
        ("1100", "01:37", 14, "lunar spell cast", "lunar-spell-cast-2"),
        ("1114", "01:51", 10, "chidori needs editing for spell compatibility",
         "chidori-needs-editing-for-spell-compatibility"),
        ("1256", "03:33", 5, "lunar spell cast", "lunar-spell-cast-3"),
        ("1333", "04:10", 93, "cockblock evidence", "cockblock-evidence"),
        ("1506", "05:43", 4, "blame lag", "blame-lag"),
    ]
    assert [c["relative_seconds"] for c in manifest["cues"]] == [0, 54, 97, 111, 213, 250, 343]
    assert [c["end_relative_seconds"] for c in manifest["cues"]] == [54, 97, 111, 121, 218, 343, 347]
    assert all(set(c) == {
        "index", "timestamp_index", "raw_timestamp", "source_time", "source_seconds",
        "relative_time", "relative_seconds", "end_source_seconds", "end_relative_seconds",
        "duration_seconds", "slug", "label",
    } for c in manifest["cues"])


def test_exact_lunar_script_markers():
    manifest = parse_script(RAW)
    assert [
        (m["raw_timestamp"], m["relative_time"], m["end_relative_seconds"], m["slug"], m["reason"])
        for m in manifest["markers"]
    ] == [
        ("1124", "02:01", 213, "unlabeled-1124", "unlabeled"),
        ("1301", "03:38", 250, "unlabeled-1301", "unlabeled"),
    ]


def test_exact_lunar_script_default_chapters():
    manifest = parse_script(RAW)
    assert manifest["chapters"] == [
        {"time": "00:00", "title": "lunar spell cast"},
        {"time": "00:54", "title": "allience approval"},
        {"time": "01:37", "title": "lunar spell cast"},
        {"time": "01:51", "title": "chidori needs editing for spell compatibility"},
        {"time": "03:33", "title": "lunar spell cast"},
        {"time": "04:10", "title": "cockblock evidence"},
        {"time": "05:43", "title": "blame lag"},
    ]


def test_include_unlabeled_chapters():
    manifest = parse_script(RAW, include_unlabeled_chapters=True)
    assert [(c["time"], c["title"]) for c in manifest["chapters"]] == [
        ("00:00", "lunar spell cast"),
        ("00:54", "allience approval"),
        ("01:37", "lunar spell cast"),
        ("01:51", "chidori needs editing for spell compatibility"),
        ("02:01", "Untitled 02:01"),
        ("03:33", "lunar spell cast"),
        ("03:38", "Untitled 03:38"),
        ("04:10", "cockblock evidence"),
        ("05:43", "blame lag"),
    ]


def test_chapters_compatible_with_media_validate_chapters():
    for include in (False, True):
        manifest = parse_script(RAW, include_unlabeled_chapters=include)
        validated = media.validate_chapters(manifest["chapters"], duration=manifest["trim"]["duration_seconds"])
        assert validated[0]["seconds"] == 0
        assert validated[-1]["seconds"] == 343
        if include:
            assert [c["seconds"] for c in validated] == [0, 54, 97, 111, 121, 213, 218, 250, 343]
        else:
            assert [c["seconds"] for c in validated] == [0, 54, 97, 111, 213, 250, 343]


def test_chapters_compatible_with_media_build_metadata():
    from trndsttr_media import platforms

    manifest = parse_script(RAW)
    platform = platforms.load_platform("youtube")
    document = media.build_metadata(
        {"format": {"duration": 347.0}, "streams": []},
        platform,
        input_name="lunaticspellcasting_trim.mp4",
        title="lunar spell casting",
        chapters=manifest["chapters"],
    )
    assert document["chapters"][0]["seconds"] == 0
    assert len(document["chapters"]) == 7
    assert document["chapters"][-1]["title"] == "blame lag"


def test_manifest_validate_timeline_roundtrip():
    manifest = parse_script(RAW)
    assert validate_timeline(manifest) is manifest


def test_deterministic_output():
    assert json.dumps(parse_script(RAW), sort_keys=True) == json.dumps(parse_script(RAW), sort_keys=True)


def test_compact_4_digit_is_mm_ss_not_hours():
    manifest = parse_script("1510 start 1600 end 1610")
    assert manifest["trim"]["source_start_seconds"] == 910
    assert manifest["trim"]["source_end_seconds"] == 970
    assert manifest["cues"][0]["source_time"] == "15:10"
    assert manifest["cues"][0]["relative_seconds"] == 0


def test_explicit_colon_and_hours():
    manifest = parse_script("1:00:00 start 1:00:05 end 1:00:10")
    assert manifest["trim"]["source_start_seconds"] == 3600
    assert manifest["trim"]["source_end_seconds"] == 3610
    assert manifest["trim"]["duration_time"] == "00:10"
    assert manifest["cues"][0]["relative_time"] == "00:00"
    assert manifest["chapters"] == [
        {"time": "00:00", "title": "start"},
        {"time": "00:05", "title": "end"},
    ]


def test_mixed_colon_and_compact_are_equivalent():
    first = parse_script("9:23 lunar spell cast 10:17 allience approval 15:10")
    second = parse_script("923 lunar spell cast 1017 allience approval 1510")
    assert first["trim"] == second["trim"]
    assert [c["relative_seconds"] for c in first["cues"]] == [0, 54]
    assert first["chapters"] == second["chapters"]


def test_whitespace_normalization():
    manifest = parse_script("  923\tlunar   spell\ncast 1017 allience approval 1510  ")
    assert manifest["source"] == "923 lunar spell cast 1017 allience approval 1510"
    assert manifest["cues"][0]["label"] == "lunar spell cast"


def test_short_numeric_tokens_stay_in_labels():
    manifest = parse_script("923 part 2 1017 part 3 1100")
    assert [c["label"] for c in manifest["cues"]] == ["part 2", "part 3"]


def test_slug_unicode_punctuation_and_collisions():
    manifest = parse_script("923 Héllo, Wörld! 1017 日本語 1100 日本語 1110")
    assert [c["slug"] for c in manifest["cues"]] == ["hello-world", "cue-1017", "cue-1100"]
    assert [c["label"] for c in manifest["cues"]] == ["Héllo, Wörld!", "日本語", "日本語"]
    other = parse_script("923 cue-1017 1017 日本語 1100 日本語 1110")
    assert [c["slug"] for c in other["cues"]] == ["cue-1017", "cue-1017-2", "cue-1100"]


def test_unlabeled_marker_between_cues():
    manifest = parse_script("923 a 1017 1100 b 1110")
    assert [manifest["cues"][0]["end_source_seconds"], manifest["cues"][1]["source_seconds"]] == [617, 660]
    assert manifest["markers"][0]["relative_seconds"] == 54
    assert manifest["markers"][0]["end_relative_seconds"] == 97


def test_one_timestamp_with_label_needs_clip_end():
    with pytest.raises(ScriptGrammarError) as excinfo:
        parse_script("923 lunar spell cast")
    assert excinfo.value.code == "missing_end_boundary"
    manifest = parse_script("923 lunar spell cast", clip_end=590)
    assert manifest["trim"]["duration_seconds"] == 27
    assert manifest["cues"][0]["duration_seconds"] == 27


def test_clip_end_closes_last_cue_without_sentinel():
    manifest = parse_script("923 lunar spell cast 1017 allience approval", clip_end=1050)
    assert manifest["trim"]["source_end_seconds"] == 1050
    assert manifest["cues"][-1]["duration_seconds"] == 433
    assert manifest["chapters"] == [
        {"time": "00:00", "title": "lunar spell cast"},
        {"time": "00:54", "title": "allience approval"},
    ]


def test_clip_end_matches_sentinel():
    manifest = parse_script("923 a 1017 b 1100", clip_end=660)
    assert manifest["trim"]["source_end_seconds"] == 660


def test_nonstrict_open_end():
    manifest = parse_script("923 lunar spell cast 1017 allience approval", strict=False)
    assert manifest["trim"]["source_end_seconds"] is None
    assert manifest["trim"]["duration_seconds"] is None
    assert manifest["cues"][-1]["duration_seconds"] is None


def test_clip_end_conflicting_with_sentinel():
    with pytest.raises(ScriptGrammarError) as excinfo:
        parse_script("923 a 1017", clip_end=1020)
    assert excinfo.value.code == "invalid_clip_end"


def test_clip_end_not_after_last():
    with pytest.raises(ScriptGrammarError) as excinfo:
        parse_script("923 a", clip_end=563)
    assert excinfo.value.code == "invalid_clip_end"


def test_unlabeled_start_chapters_need_placeholder():
    with pytest.raises(ScriptGrammarError) as excinfo:
        parse_script("923 1017 foo 1100")
    assert excinfo.value.code == "chapters_must_start_at_zero"
    manifest = parse_script("923 1017 foo 1100", include_unlabeled_chapters=True)
    assert manifest["chapters"] == [
        {"time": "00:00", "title": "Untitled 00:00"},
        {"time": "00:54", "title": "foo"},
    ]


def assert_code(code: str, *args, **kwargs) -> ScriptGrammarError:
    with pytest.raises(ScriptGrammarError) as excinfo:
        parse_script(*args, **kwargs)
    assert excinfo.value.code == code
    assert f"[{code}]" in str(excinfo.value)
    assert excinfo.value.exit_code == 2
    assert isinstance(excinfo.value, media.MediaError)
    return excinfo.value


def test_invalid_input():
    assert_code("invalid_input", 923)
    assert_code("invalid_input", None)


def test_empty_script():
    assert_code("empty_script", "")
    assert_code("empty_script", " \n\t ")


def test_text_before_first_timestamp():
    error = assert_code("text_before_first_timestamp", "intro 923 foo 1017")
    assert error.token == "intro"
    assert error.token_index == 0


def test_invalid_compact_seconds():
    error = assert_code("invalid_timestamp", "923 a 1060 b")
    assert error.token == "1060"
    assert error.token_index == 2
    assert_code("invalid_timestamp", "999 a 1017 b")


def test_long_digit_timestamp_rejected():
    assert_code("invalid_timestamp", "923 a 12345 b 1017 c")


@pytest.mark.parametrize("token", ["9:3", "9:60", "1:60:00", "1:00:60", ":30", "10:17:5", "100:00"])
def test_malformed_colon_times(token):
    assert_code("invalid_timestamp", f"923 a {token} 1017 b")


def test_non_increasing_timestamps():
    error = assert_code("non_increasing_timestamp", "923 a 923 b 1017")
    assert "duplicate" in str(error)
    error = assert_code("non_increasing_timestamp", "1017 a 923 b 1100")
    assert "decreasing" in str(error)


def test_no_labeled_cues():
    assert_code("no_labeled_cues", "923 1017 1100")
    assert_code("no_labeled_cues", "923")
    assert_code("no_labeled_cues", "923 1017")


@pytest.mark.parametrize("clip_end", [-1, True, "1050"])
def test_invalid_clip_end_types(clip_end):
    assert_code("invalid_clip_end", "923 a 1017 b", clip_end=clip_end)


def test_format_time():
    assert format_time(0) == "00:00"
    assert format_time(347) == "05:47"
    assert format_time(3600) == "01:00:00"
    assert format_time(3605) == "01:00:05"
    assert format_time(3661) == "01:01:01"
    assert format_time(5999) == "01:39:59"


def test_validate_timeline_rejects_bad_shapes():
    manifest = parse_script(RAW)
    for mutate in (
        lambda d: d.update(kind="other"),
        lambda d: d.update(schema_version=2),
        lambda d: d["trim"].update(duration_seconds=1),
        lambda d: d["cues"][0].update(slug=d["cues"][1]["slug"]),
        lambda d: d["cues"][0].update(end_relative_seconds=0),
        lambda d: d["cues"][0].update(relative_seconds=999),
        lambda d: d["cues"][0].update(relative_seconds="0"),
        lambda d: d.pop("chapters"),
    ):
        broken = json.loads(json.dumps(manifest))
        mutate(broken)
        with pytest.raises(media.MediaError):
            validate_timeline(broken)


def run_cli(capsys, *argv):
    code = main([str(arg) for arg in argv])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_cli_timeline_writes_json_and_refuses_overwrite(capsys, tmp_path):
    out = tmp_path / "timeline" / "lunar-timeline.json"
    code, stdout, stderr = run_cli(capsys, "timeline", RAW, "--out", out, "--json")
    assert code == 0, stderr
    document = json.loads(stdout)
    assert document["kind"] == "media-timeline"
    assert json.loads(out.read_text(encoding="utf-8")) == document
    assert len(document["chapters"]) == 7

    code, stdout, stderr = run_cli(capsys, "timeline", RAW, "--out", out)
    assert code == 2
    assert stdout == ""
    assert "media: error: refusing to overwrite" in stderr

    code, stdout, stderr = run_cli(capsys, "timeline", RAW, "--out", out, "--overwrite",
                                   "--include-unlabeled-chapters")
    assert code == 0, stderr
    assert len(json.loads(stdout)["chapters"]) == 9


def test_cli_timeline_grammar_error_and_clip_end(capsys):
    code, stdout, stderr = run_cli(capsys, "timeline", "923 a 1060 b")
    assert code == 2
    assert stdout == ""
    assert "media: error: [invalid_timestamp]" in stderr

    code, stdout, stderr = run_cli(capsys, "timeline", "923 lunar spell cast", "--clip-end", "1000")
    assert code == 0, stderr
    document = json.loads(stdout)
    assert document["trim"]["source_end_seconds"] == 1000
    assert document["trim"]["duration_seconds"] == 437
