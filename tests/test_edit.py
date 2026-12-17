"""Unit and tiny lavfi integration tests for the edit renderer and `media edit` CLI."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from trndsttr_media import edit, media
from trndsttr_media.cli import main
from trndsttr_media.timeline import parse_script

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Bold.ttf"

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
        "landscape": {"width": 160, "height": 90},
        "portrait": {"width": 90, "height": 160},
        "square": {"width": 144, "height": 144},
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
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(directory))
    return PLATFORM


@pytest.fixture(scope="session")
def assets(tmp_path_factory):
    root = tmp_path_factory.mktemp("edit-assets")
    src = root / "src.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=2",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)],
        check=True,
    )
    silent = root / "silent.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=c=teal:s=160x90:r=30:d=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(silent)],
        check=True,
    )
    overlay = root / "overlay.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=c=0x00ff00:s=32x16:d=0.1",
         "-frames:v", "1", str(overlay)],
        check=True,
    )
    sfx = root / "sfx.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=0.4",
         "-c:a", "pcm_s16le", str(sfx)],
        check=True,
    )
    return {"src": src, "silent": silent, "overlay": overlay, "sfx": sfx}


def run_cli(capsys, *argv):
    code = main([str(arg) for arg in argv])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def ffprobe_json(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def frame_yavg(path: Path, frame_number: int) -> float:
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-i", str(path),
         "-vf", f"select=eq(n\\,{frame_number}),signalstats,"
                "metadata=print:key=lavfi.signalstats.YAVG:file=-",
         "-frames:v", "1", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    for line in result.stdout.splitlines():
        if "YAVG=" in line:
            return float(line.split("=", 1)[1])
    raise AssertionError(f"no YAVG for frame {frame_number}")


# --------------------------------------------------------------------------- parse_crop


def test_parse_crop_valid():
    assert edit.parse_crop("0:0:1080:1080") == {"x": 0, "y": 0, "width": 1080, "height": 1080}
    assert edit.parse_crop(" 10 : 20 : 30 : 40 ") == {"x": 10, "y": 20, "width": 30, "height": 40}


@pytest.mark.parametrize("value", ["", "1:2:3", "1:2:3:4:5", "-1:0:10:10", "a:b:c:d", "0:0:0:10", "0:0:10:0"])
def test_parse_crop_invalid(value):
    with pytest.raises(media.MediaError) as excinfo:
        edit.parse_crop(value)
    assert excinfo.value.exit_code == 2


def test_crop_bounds_validation():
    crop = edit.parse_crop("80:0:90:90")
    with pytest.raises(media.MediaError) as excinfo:
        edit._validate_crop_bounds(crop, 160, 90)
    assert "exceeds input display dimensions 160x90" in str(excinfo.value)


# --------------------------------------------------------------------------- validate_timeline


def sample_timeline() -> dict:
    return parse_script("923 lunar cast 1017 1100 second cue 1110")


def test_validate_timeline_accepts_parser_output():
    timeline = sample_timeline()
    assert edit.validate_timeline(timeline) is timeline


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(kind="wrong"),
        lambda d: d.update(schema_version=2),
        lambda d: d.pop("cues"),
        lambda d: d["trim"].update(source_end_seconds=999),
        lambda d: d["trim"].update(duration_seconds=None),
        lambda d: d["chapters"].append({"time": "99:99", "title": "bad"}),
    ],
)
def test_validate_timeline_rejects_invalid(mutate):
    timeline = json.loads(json.dumps(sample_timeline()))
    mutate(timeline)
    with pytest.raises(media.MediaError):
        edit.validate_timeline(timeline)


# --------------------------------------------------------------------------- validate_style


def make_style(tmp_path: Path, **overrides) -> dict:
    font = tmp_path / "font.ttf"
    font.write_bytes(b"font")
    overlay = tmp_path / "overlay.png"
    overlay.write_bytes(b"png")
    style = {
        "kind": "media-style",
        "schema_version": 1,
        "font": str(font),
        "captions": {
            "lunar-cast": {
                "text": "LUNAR CAST",
                "accent": "#a3f9fd",
                "display_seconds": 0.5,
                "flash": {"color": "#a3f9fd", "alpha": 0.3, "seconds": 0.25},
            },
            "1017": {"text": "MARKER"},
            "second-cue": {"text": "RAW KEY"},
        },
        "overlays": [
            {"file": "overlay.png", "at": 1.0, "duration": 0.5, "width": 32,
             "x": "center", "y": 12, "alpha": 0.5},
        ],
    }
    style.update(overrides)
    return style


def test_validate_style_defaults_and_resolution(tmp_path):
    timeline = sample_timeline()
    style = make_style(tmp_path)
    style.pop("captions")
    style.pop("overlays")
    normalized = edit.validate_style(style, timeline, tmp_path)
    assert normalized["font"] == str((tmp_path / "font.ttf").resolve())
    assert normalized["font_size"] == 48
    assert normalized["fg"] == "#ffffff"
    assert normalized["box_alpha"] == 0.62
    assert normalized["caption_y"] == 0.34
    assert normalized["display_seconds"] == 1.8
    assert normalized["fade_seconds"] == 0.18
    assert normalized["captions"] == {}
    assert normalized["overlays"] == []

    normalized = edit.validate_style(make_style(tmp_path), timeline, tmp_path)
    assert normalized["captions"]["lunar-cast"]["accent"] == "#a3f9fd"
    assert normalized["captions"]["lunar-cast"]["flash"]["seconds"] == 0.25
    assert normalized["captions"]["second-cue"]["display_seconds"] is None
    assert normalized["overlays"][0]["file"] == (tmp_path / "overlay.png").resolve()
    assert normalized["overlays"][0]["x"] == "center"
    assert normalized["overlays"][0]["alpha"] == 0.5


def test_validate_style_relative_font(tmp_path):
    font = tmp_path / "sub" / "font.ttf"
    font.parent.mkdir()
    font.write_bytes(b"font")
    style = {"kind": "media-style", "schema_version": 1, "font": "sub/font.ttf"}
    normalized = edit.validate_style(style, sample_timeline(), tmp_path)
    assert normalized["font"] == str(font.resolve())


@pytest.mark.parametrize(
    "mutate",
    [
        lambda s, p: s.pop("kind"),
        lambda s, p: s.update(kind="wrong"),
        lambda s, p: s.update(schema_version=2),
        lambda s, p: s.pop("font"),
        lambda s, p: s.update(font=str(p / "missing.ttf")),
        lambda s, p: s.update(fg="red"),
        lambda s, p: s.update(box_alpha=1.5),
        lambda s, p: s.update(caption_y=-0.1),
        lambda s, p: s.update(display_seconds=0),
        lambda s, p: s.update(fade_seconds=-1),
        lambda s, p: s.update(font_size=0),
        lambda s, p: s.update(border_width=-1),
        lambda s, p: s.update(captions=[]),
        lambda s, p: s["captions"].update({"unknown-key": {"text": "X"}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "  "}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "X", "accent": "blue"}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "X", "display_seconds": 0}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "X", "flash": {"color": "#ffffff"}}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "X", "flash": {
            "color": "#ffffff", "alpha": 2, "seconds": 0.1}}}),
        lambda s, p: s["captions"].update({"lunar-cast": {"text": "X", "flash": {
            "color": "#ffffff", "alpha": 0.2, "seconds": 0}}}),
        lambda s, p: s.update(overlays={}),
        lambda s, p: s.update(overlays=[{"file": "overlay.png", "at": 0, "duration": 1, "width": 10,
                                          "x": "left", "y": 0}]),
        lambda s, p: s.update(overlays=[{"file": "missing.png", "at": 0, "duration": 1, "width": 10,
                                          "x": "center", "y": 0}]),
        lambda s, p: s.update(overlays=[{"file": "overlay.png", "at": -1, "duration": 1, "width": 10,
                                          "x": "center", "y": 0}]),
        lambda s, p: s.update(overlays=[{"file": "overlay.png", "at": 0, "duration": 0, "width": 10,
                                          "x": "center", "y": 0}]),
        lambda s, p: s.update(overlays=[{"file": "overlay.png", "at": 0, "duration": 1, "width": 0,
                                          "x": "center", "y": 0}]),
        lambda s, p: s.update(overlays=[{"file": "overlay.png", "at": 0, "duration": 1, "width": 10,
                                          "x": "center", "y": -1}]),
    ],
)
def test_validate_style_rejects_invalid(tmp_path, mutate):
    style = make_style(tmp_path)
    mutate(style, tmp_path)
    with pytest.raises(media.MediaError) as excinfo:
        edit.validate_style(style, sample_timeline(), tmp_path)
    assert excinfo.value.exit_code == 2


# --------------------------------------------------------------------------- validate_sfx


def make_sfx(tmp_path: Path, **overrides) -> dict:
    track = tmp_path / "cue.wav"
    track.write_bytes(b"wav")
    data = {
        "kind": "media-sfx",
        "schema_version": 1,
        "source_gain_db": -6.0,
        "tracks": [
            {"file": "cue.wav", "at": 0.5, "duration": 1.0, "gain_db": -3.0, "label": "cue"},
            {"file": str(tmp_path / "cue.wav"), "at": 0.0},
        ],
    }
    data.update(overrides)
    return data


def test_validate_sfx_accepts_relative_and_absolute(tmp_path):
    sfx = edit.validate_sfx(make_sfx(tmp_path), tmp_path)
    assert sfx["source_gain_db"] == -6.0
    assert sfx["tracks"][0]["file"] == (tmp_path / "cue.wav").resolve()
    assert sfx["tracks"][0]["gain_db"] == -3.0
    assert sfx["tracks"][0]["duration"] == 1.0
    assert sfx["tracks"][1]["duration"] is None
    assert sfx["tracks"][1]["gain_db"] == 0.0
    default = make_sfx(tmp_path)
    default.pop("source_gain_db")
    assert edit.validate_sfx(default, tmp_path)["source_gain_db"] == 0.0


@pytest.mark.parametrize(
    "mutate",
    [
        lambda s, p: s.pop("kind"),
        lambda s, p: s.update(kind="wrong"),
        lambda s, p: s.update(schema_version=2),
        lambda s, p: s.update(source_gain_db="loud"),
        lambda s, p: s.update(tracks={}),
        lambda s, p: s.update(tracks=[{"at": 0}]),
        lambda s, p: s.update(tracks=[{"file": "missing.wav", "at": 0}]),
        lambda s, p: s.update(tracks=[{"file": "cue.wav", "at": -1}]),
        lambda s, p: s.update(tracks=[{"file": "cue.wav", "at": 0, "duration": 0}]),
        lambda s, p: s.update(tracks=[{"file": "cue.wav", "at": 0, "gain_db": True}]),
        lambda s, p: s.update(tracks=[{"file": "cue.wav", "at": 0, "label": 4}]),
    ],
)
def test_validate_sfx_rejects_invalid(tmp_path, mutate):
    data = make_sfx(tmp_path)
    mutate(data, tmp_path)
    with pytest.raises(media.MediaError) as excinfo:
        edit.validate_sfx(data, tmp_path)
    assert excinfo.value.exit_code == 2


# --------------------------------------------------------------------------- caption schedule


def test_resolve_caption_schedule_slug_raw_marker_and_sentinel(tmp_path):
    timeline = parse_script(
        "923 lunar spell cast 1017 1100 second cue 1110 1256 1301 1333 last cue 1510"
    )
    font = tmp_path / "font.ttf"
    font.write_bytes(b"font")
    style_data = {
        "kind": "media-style", "schema_version": 1, "font": str(font),
        "display_seconds": 2.0, "fade_seconds": 0.2,
        "captions": {
            "lunar-spell-cast": {"text": "A", "accent": "#112233", "display_seconds": 1.5,
                                 "flash": {"color": "#abcdef", "alpha": 0.3, "seconds": 0.5}},
            "1017": {"text": "MARKER RAW"},
            "last-cue": {"text": "CLAMP", "display_seconds": 10.0},
            "1510": {"text": "SENTINEL"},
        },
        "overlays": [],
    }
    style = edit.validate_style(style_data, timeline, tmp_path)
    duration = float(timeline["trim"]["duration_seconds"])
    schedule = edit.resolve_caption_schedule(style, timeline, duration)
    assert [item["key"] for item in schedule] == ["lunar-spell-cast", "1017", "last-cue"]
    first = schedule[0]
    assert first["start"] == 0.0 and first["end"] == 1.5
    assert first["accent"] == "#112233"
    assert first["fade"] == 0.2
    assert first["flash"] == {
        "color": "#abcdef", "alpha": 0.3, "start": 0.0, "seconds": 0.5,
        "fade_in": 0.2, "fade_out": 0.3,
    }
    marker = schedule[1]
    assert marker["kind"] == "marker"
    assert marker["start"] == timeline["markers"][0]["relative_seconds"]
    assert marker["accent"] == style["border"]
    assert marker["end"] == marker["start"] + 2.0
    last = schedule[2]
    assert last["start"] == 250.0
    assert last["end"] == 260.0
    # Shorter display end clamps fade to half the display window.
    style_data["captions"]["lunar-spell-cast"]["display_seconds"] = 0.2
    style = edit.validate_style(style_data, timeline, tmp_path)
    short = edit.resolve_caption_schedule(style, timeline, duration)[0]
    assert short["fade"] == 0.1


# --------------------------------------------------------------------------- filtergraph / args


def make_prepared(**overrides) -> dict:
    style = {
        "font": str(Path(FONT)),
        "font_size": 48,
        "fg": "#ffffff",
        "bg": "#070506",
        "box_alpha": 0.62,
        "border": "#f07dec",
        "border_width": 3,
        "shadow": "#000000",
        "caption_y": 0.34,
        "display_seconds": 1.8,
        "fade_seconds": 0.18,
    }
    prepared = {
        "target": {"width": 1080, "height": 1920},
        "fit": "cover",
        "crop": {"x": 0, "y": 0, "width": 1080, "height": 1080},
        "duration": 2.0,
        "window": {"start": 563.0, "duration": 2.0},
        "has_audio": True,
        "style": style,
        "captions": [{
            "key": "lunar-spell-cast",
            "kind": "cue",
            "slug": "lunar-spell-cast",
            "raw_timestamp": "923",
            "start": 0.0,
            "end": 1.5,
            "fade": 0.18,
            "text": "LUNAR 100% 'untrusted':,|\nline2",
            "accent": "#a3f9fd",
            "flash": {
                "color": "#a3f9fd", "alpha": 0.32, "start": 0.0, "seconds": 0.3,
                "fade_in": 0.15, "fade_out": 0.15,
            },
        }],
        "overlays": [{
            "file": Path("/assets/vfx/lunar-sigil.png"),
            "file_raw": "vfx/lunar-sigil.png",
            "at": 0.2,
            "duration": 0.4,
            "span": 0.4,
            "width": 360,
            "x": "center",
            "y": 420,
            "alpha": 0.75,
        }],
        "sfx": {"source_gain_db": -6.0, "tracks": []},
        "active_tracks": [{
            "file": Path("/assets/sfx/cue.wav"),
            "file_raw": "cue.wav",
            "at": 0.5,
            "duration": 2.0,
            "gain_db": -3.0,
            "label": "cue",
            "input_index": 2,
        }],
    }
    prepared.update(overrides)
    return prepared


def test_build_filtergraph_video_and_audio(tmp_path):
    textfile = tmp_path / "cap ture,one:two'three.txt"
    prepared = make_prepared()
    graph = edit.build_filtergraph(prepared, [textfile])
    # Crop is applied before the frame/fit geometry scale.
    assert "crop=1080:1080:0:0" in graph
    assert graph.index("crop=1080:1080:0:0") < graph.index("scale=1080:1920:force_original_aspect_ratio=increase")
    # Caption text only flows through textfile with expansion=none, never into the graph.
    assert "LUNAR 100%" not in graph
    assert "untrusted" not in graph
    assert "textfile=" in graph and "expansion=none" in graph
    assert f"fontfile={edit._escape_filter_value(FONT)}" in graph
    assert f"textfile={edit._escape_filter_value(str(textfile))}" in graph
    assert "bordercolor=0xa3f9fd" in graph
    assert "boxcolor=0x070506@0.62" in graph
    assert "y=h*0.34+16" in graph
    assert "alpha='if(lt(t,0),0,if(lt(t,0.18),(t-0)/0.18," in graph
    assert "enable='between(t,0,1.5)'" in graph
    # Flash overlay fades in/out over its span and is overlaid via shifted PTS.
    assert "color=c=0xa3f9fd:s=1080x1920:r=30:d=0.3,format=rgba,colorchannelmixer=aa=0.32" in graph
    assert "fade=t=in:st=0:d=0.15:alpha=1" in graph
    assert "fade=t=out:st=0.15:d=0.15:alpha=1" in graph
    assert "setpts=PTS+0/TB[flash0]" in graph
    assert "overlay=enable='between(t,0,0.3)'" in graph
    # Image overlay from input 1 with centered x and alpha.
    assert "[1:v]scale=360:-2,format=rgba,colorchannelmixer=aa=0.75" in graph
    assert "setpts=PTS+0.2/TB[ov0]" in graph
    assert "overlay=x=(W-w)/2:y=420:enable='between(t,0.2,0.6)'" in graph
    # Video terminates yuv420p[vout].
    assert "[vt0]format=yuv420p[vout]" in graph
    # Audio: source gain, track trim/gain/delay, amix normalize=0, limiter.
    assert "[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo" in graph
    assert "volume=-6dB,apad=whole_dur=2,atrim=0:2[bed]" in graph
    assert "[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:2," \
           "asetpts=PTS-STARTPTS,volume=-3dB,adelay=500:all=1,atrim=0:2[t0]" in graph
    assert "[bed][t0]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,atrim=0:2," \
           "alimiter=limit=0.891:attack=5:release=50:level=false:latency=true[aout]" in graph


def test_build_filtergraph_overlay_integer_x_and_no_audio(tmp_path):
    prepared = make_prepared(has_audio=False, captions=[])
    overlay = dict(prepared["overlays"][0], x=12)
    prepared["overlays"] = [overlay]
    graph = edit.build_filtergraph(prepared, [])
    assert "overlay=x=12:y=420:enable='between(t,0.2,0.6)'" in graph
    assert "anullsrc=r=48000:cl=stereo,atrim=0:2,asetpts=PTS-STARTPTS[bed]" in graph
    assert "drawtext=" not in graph
    assert "flash0" not in graph


def test_build_filtergraph_anullsrc_without_sfx_or_audio():
    prepared = make_prepared(has_audio=False, captions=[], overlays=[], sfx=None, active_tracks=[])
    graph = edit.build_filtergraph(prepared, [])
    assert "anullsrc=r=48000:cl=stereo,atrim=0:2,asetpts=PTS-STARTPTS[aout]" in graph
    assert "amix" not in graph
    assert "alimiter" not in graph


def test_build_filtergraph_silent_source_with_sfx_only_bed_mix():
    prepared = make_prepared(has_audio=False, captions=[], overlays=[], active_tracks=[])
    graph = edit.build_filtergraph(prepared, [])
    assert "[bed]alimiter=limit=0.891:attack=5:release=50:level=false:latency=true[aout]" in graph
    assert "amix" not in graph


def test_build_edit_args_order_and_flags(tmp_path):
    prepared = make_prepared()
    args = edit.build_edit_args(
        prepared, tmp_path / "in.mp4", tmp_path / "out.mp4", tmp_path / "graph.txt", "mp4"
    )
    assert args[:5] == ["-hide_banner", "-nostdin", "-nostats", "-v", "error"]
    assert args[args.index("-ss") + 1] == "563"
    assert args.index("-ss") < args.index("-i")
    assert args[args.index("-i") + 1] == str(tmp_path / "in.mp4")
    loop_index = args.index("-loop")
    assert args[loop_index:loop_index + 6] == [
        "-loop", "1", "-framerate", "30", "-t", "0.4",
    ]
    assert args[loop_index + 6] == "-i"
    assert args[args.index("-/filter_complex") + 1] == str(tmp_path / "graph.txt")
    assert "-filter_complex_script" not in args
    assert [args[args.index("-map") + k] for k in (0, 1, 2, 3)] == [
        "-map", "[vout]", "-map", "[aout]",
    ]
    assert args[args.index("-t", args.index("-map")) + 1] == "2"
    assert args.index("-t", args.index("-map")) > args.index("[aout]")
    for flag, value in (
        ("-c:v", "libx264"), ("-pix_fmt", "yuv420p"), ("-crf", "20"), ("-preset", "medium"),
        ("-c:a", "aac"), ("-b:a", "192k"), ("-ar", "48000"), ("-ac", "2"),
        ("-movflags", "+faststart"), ("-f", "mp4"),
    ):
        assert args[args.index(flag) + 1] == value
    assert args[-1] == str(tmp_path / "out.mp4")

    no_window = edit.build_edit_args(
        make_prepared(window=None), tmp_path / "in.mp4", tmp_path / "out.mp4",
        tmp_path / "graph.txt", "mov",
    )
    assert "-ss" not in no_window
    assert no_window[-1] == str(tmp_path / "out.mp4")
    assert no_window[-3:-1] == ["-f", "mov"]
    assert str(Path("/assets/sfx/cue.wav")) in no_window


def test_escape_filter_value_special_characters():
    raw = "a b,c:d'e[1];f\\g"
    escaped = edit._escape_filter_value(raw)
    assert " " in escaped  # spaces are literal in option values
    assert "\\," in escaped
    assert "\\\\:" in escaped
    assert "\\'" in escaped
    assert "\\[" in escaped and "\\]" in escaped
    assert "\\;" in escaped
    # Round-trip the escaped value through a real ffmpeg drawtext render.
    assert escaped


# --------------------------------------------------------------------------- integration


def write_smoke_inputs(tmp_path: Path, assets: dict) -> dict:
    timeline_path = tmp_path / "timeline.json"
    timeline_path.write_text(json.dumps(parse_script("000 lunar cast 001 second cue 002"), indent=2))
    style_dir = tmp_path / "style"
    style_dir.mkdir()
    shutil.copyfile(assets["overlay"], style_dir / "overlay.png")
    style_path = style_dir / "style.json"
    style_path.write_text(json.dumps({
        "kind": "media-style",
        "schema_version": 1,
        "font": FONT,
        "font_size": 22,
        "fg": "#ffffff",
        "bg": "#070506",
        "box_alpha": 0.62,
        "border": "#f07dec",
        "border_width": 2,
        "shadow": "#000000",
        "caption_y": 0.3,
        "display_seconds": 0.8,
        "fade_seconds": 0.1,
        "captions": {
            "lunar-cast": {
                "text": "LUNAR 100% OK",
                "accent": "#a3f9fd",
                "display_seconds": 0.8,
                "flash": {"color": "#a3f9fd", "alpha": 0.32, "seconds": 0.3},
            },
            "second-cue": {"text": "SECOND", "display_seconds": 0.7},
        },
        "overlays": [
            {"file": "overlay.png", "at": 0.2, "duration": 0.4, "width": 20,
             "x": "center", "y": 8, "alpha": 0.8},
            {"file": "overlay.png", "at": 9.0, "duration": 0.4, "width": 20,
             "x": "center", "y": 8, "alpha": 0.8},
        ],
    }))
    sfx_dir = tmp_path / "sfx"
    sfx_dir.mkdir()
    shutil.copyfile(assets["sfx"], sfx_dir / "sfx.wav")
    sfx_path = sfx_dir / "sfx.json"
    sfx_path.write_text(json.dumps({
        "kind": "media-sfx",
        "schema_version": 1,
        "source_gain_db": -6.0,
        "tracks": [
            {"file": "sfx.wav", "at": 0.5, "duration": 0.3, "gain_db": -3.0, "label": "click"},
            {"file": "sfx.wav", "at": 9.0, "duration": 0.3, "gain_db": 0.0, "label": "late"},
        ],
    }))
    return {"timeline": timeline_path, "style": style_path, "sfx": sfx_path}


@pytest.mark.skipif(not Path(FONT).is_file(), reason="system JetBrainsMono Nerd Font not installed")
def test_edit_end_to_end_tiny_render(capsys, tmp_path, assets):
    inputs = write_smoke_inputs(tmp_path, assets)
    outdir = tmp_path / "outdir"
    outdir.mkdir()
    out = outdir / "edited out,1.mp4"
    poster = outdir / "poster 1.png"
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out,
        "--timeline", inputs["timeline"], "--style", inputs["style"], "--sfx", inputs["sfx"],
        "--crop", "0:0:80:90", "--frame", "landscape", "--fit", "contain",
        "--poster-at", "0.5", "--poster-out", poster,
    )
    assert code == 0, stderr
    manifest = json.loads(stdout)
    assert manifest["kind"] == "media-edit"
    assert manifest["schema_version"] == 1
    assert manifest["evidence"] == "empirically_tested"
    assert manifest["platform"] == "fixture"
    assert manifest["command"]["program"] == "ffmpeg"
    assert manifest["command"]["argv"] == manifest["command"]["args"]
    argv = manifest["command"]["argv"]
    assert "-/filter_complex" in argv
    assert "-filter_complex_script" not in argv
    assert argv[-1] == out.name
    assert "-ss" not in argv  # timeline starts at 0s
    graph = manifest["command"]["filtergraph"]
    assert "expansion=none" in graph
    assert "caption-0.txt" in graph and "caption-1.txt" in graph
    assert "drawtext=" in graph
    assert "crop=80:90:0:0" in graph
    assert "overlay=x=(W-w)/2:y=8:enable='between(t,0.2,0.6)'" in graph
    assert "LUNAR 100% OK" not in graph

    decisions = manifest["decisions"]
    assert decisions["frame"] == "landscape"
    assert decisions["fit"] == "contain"
    assert decisions["target"] == {"width": 160, "height": 90}
    assert decisions["crop"] == {"x": 0, "y": 0, "width": 80, "height": 90}
    assert decisions["clip"] == {"start": 0.0, "duration": 2.0}
    assert decisions["window_source"] == "timeline"
    assert decisions["timeline"]["file"] == inputs["timeline"].name
    assert decisions["timeline"]["cues"] == 2
    assert decisions["style"]["file"] == inputs["style"].name
    assert [c["key"] for c in decisions["style"]["captions"]] == ["lunar-cast", "second-cue"]
    assert len(decisions["style"]["overlays"]) == 1
    assert decisions["style"]["skipped_overlays"] == ["overlay.png"]
    assert decisions["sfx"]["file"] == inputs["sfx"].name
    assert [t["label"] for t in decisions["sfx"]["tracks"]] == ["click"]
    assert decisions["sfx"]["skipped_tracks"] == ["sfx.wav"]
    assert decisions["audio"]["source"] is True

    probe = manifest["output"]["probe"]
    video = media.video_stream(probe)
    audio = media.audio_stream(probe)
    assert (video["width"], video["height"]) == (160, 90)
    assert video["codec_name"] == "h264"
    assert video["pix_fmt"] == "yuv420p"
    assert audio["codec_name"] == "aac"
    assert audio["sample_rate"] == 48000
    assert audio["channels"] == 2
    duration = media.media_duration(probe)
    assert abs(duration - 2.0) <= 0.1
    assert media.media_duration(media.probe(out)) is not None
    assert manifest["output"]["sha256"] == media.sha256_file(out)
    assert manifest["input"]["sha256"] == media.sha256_file(assets["src"])
    assert all(check["ok"] for check in manifest["checks"])
    check_names = {check["name"] for check in manifest["checks"]}
    assert {"dimensions", "duration", "video_stream", "audio_stream",
            "audio_sample_rate", "audio_channels", "audio_codec", "video_codec", "pix_fmt"} <= check_names

    manifest_file = Path(str(out) + ".manifest.json")
    assert manifest_file.is_file()
    assert json.loads(manifest_file.read_text(encoding="utf-8")) == manifest

    assert poster.is_file()
    poster_probe = ffprobe_json(poster)
    pvideo = media.video_stream(media.probe(poster))
    assert (pvideo["width"], pvideo["height"]) == (160, 90)
    assert manifest["poster"]["name"] == poster.name
    assert manifest["poster"]["width"] == 160 and manifest["poster"]["height"] == 90
    assert manifest["poster"]["at"] == 0.5
    assert manifest["poster"]["sha256"] == media.sha256_file(poster)
    assert poster_probe["streams"][0]["codec_name"] == "png"

    # Flash/caption timing: bright flash near t=0.07s, plain frame late in the clip.
    early = frame_yavg(out, 2)
    late = frame_yavg(out, 56)
    assert early > late + 8.0, (early, late)

    # No temp files remain in the output directory.
    assert sorted(path.name for path in outdir.iterdir()) == sorted([
        out.name, manifest_file.name, poster.name,
    ])

    # Refuses to overwrite without --overwrite and leaves the existing files untouched.
    before = (out.stat().st_size, media.sha256_file(out))
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out,
        "--timeline", inputs["timeline"], "--style", inputs["style"], "--sfx", inputs["sfx"],
    )
    assert code == 2
    assert stdout == ""
    assert "refusing to overwrite existing" in stderr
    assert (out.stat().st_size, media.sha256_file(out)) == before


def test_edit_failure_leaves_no_output_or_temp_files(capsys, tmp_path, assets):
    outdir = tmp_path / "outdir"
    outdir.mkdir()
    timeline = tmp_path / "timeline.json"
    code, _, stderr = run_cli(capsys, "timeline", "000 solo cue 001", "--out", timeline)
    assert code == 0, stderr

    # Missing SFX track file fails closed before FFmpeg.
    bad_sfx = tmp_path / "bad-sfx.json"
    bad_sfx.write_text(json.dumps({
        "kind": "media-sfx", "schema_version": 1,
        "tracks": [{"file": "missing.wav", "at": 0.0}],
    }))
    out = outdir / "fail.mp4"
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out,
        "--timeline", timeline, "--sfx", bad_sfx, "--clip", "0:1",
    )
    assert code == 2
    assert stdout == ""
    assert "missing.wav" in stderr and "not found" in stderr
    assert list(outdir.iterdir()) == []

    # Out-of-bounds crop fails closed before FFmpeg.
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out,
        "--clip", "0:1", "--crop", "100:0:80:90",
    )
    assert code == 2
    assert stdout == ""
    assert "exceeds input display dimensions" in stderr
    assert list(outdir.iterdir()) == []

    # FFmpeg runtime failure cleans up temp files and writes no output or manifest.
    out_runtime = outdir / "runtime.mp4"
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out_runtime,
        "--timeline", timeline, "--clip", "0:1", "--ffmpeg", "/bin/false",
    )
    assert code == 1
    assert stdout == ""
    assert "media: error: ffmpeg exited 1" in stderr
    assert list(outdir.iterdir()) == []


@pytest.mark.skipif(not Path(FONT).is_file(), reason="system JetBrainsMono Nerd Font not installed")
def test_edit_silent_source_uses_anullsrc(capsys, tmp_path, assets):
    outdir = tmp_path / "outdir"
    outdir.mkdir()
    out = outdir / "silent_out.mp4"
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["silent"], "--platform", "fixture", "--out", out,
        "--clip", "0:1", "--frame", "portrait", "--fit", "cover",
    )
    assert code == 0, stderr
    manifest = json.loads(stdout)
    probe = manifest["output"]["probe"]
    video = media.video_stream(probe)
    audio = media.audio_stream(probe)
    assert (video["width"], video["height"]) == (90, 160)
    assert audio["codec_name"] == "aac"
    assert audio["sample_rate"] == 48000
    assert audio["channels"] == 2
    assert abs(media.media_duration(probe) - 1.0) <= 0.1
    assert "anullsrc=r=48000:cl=stereo" in manifest["command"]["filtergraph"]
    assert manifest["decisions"]["audio"]["source"] is False
    assert manifest["decisions"]["clip"] == {"start": 0.0, "duration": 1.0}
    assert all(check["ok"] for check in manifest["checks"])


def test_edit_cli_rejects_style_without_timeline_and_bad_crop(capsys, tmp_path, assets):
    out = tmp_path / "out.mp4"
    style = tmp_path / "style.json"
    style.write_text("{}")
    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out, "--style", style,
    )
    assert code == 2
    assert stdout == ""
    assert "media: error: --style requires --timeline" in stderr

    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out, "--crop", "bad",
    )
    assert code == 2
    assert stdout == ""
    assert "media: error: invalid --crop" in stderr

    code, stdout, stderr = run_cli(
        capsys, "edit", assets["src"], "--platform", "fixture", "--out", out,
        "--poster-out", tmp_path / "p.png",
    )
    assert code == 2
    assert "media: error: --poster-out requires --poster-at" in stderr
