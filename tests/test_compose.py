"""Offline tests for `media compose cover`: templates, wrapping, Chromium, provenance, CLI."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from trndsttr_media import compose, media
from trndsttr_media.cli import main
from trndsttr_media.platforms import load_platform

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = ROOT / "platforms"
CLOSERS = "、。，．・：；？！）」』】〕〉》”’ー…"
OPENERS = "（「『【〔〈《“‘"
CHROMIUM = next((path for name in compose.CHROMIUM_CANDIDATES if (path := shutil.which(name))), None)
needs_chromium = pytest.mark.skipif(CHROMIUM is None, reason="no Chromium browser on PATH")

MALICIOUS_TITLE = '<script>alert("x")</script> & \'q\''
MALICIOUS_SUBTITLE = '</style><script>alert("sub")</script>'


def platform(width: int = 640, height: int = 360, formats=("jpg", "png"), pid: str = "fixture") -> dict:
    return {"schema_version": 1, "id": pid, "generation": {"targets": {"cover": {
        "width": width, "height": height, "formats": list(formats), "max_bytes": None}}}}


def image(path: Path, size: str = "640x360") -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}",
                    "-frames:v", "1", str(path)], check=True)
    return path


@pytest.fixture(scope="session")
def background(tmp_path_factory) -> Path:
    return image(tmp_path_factory.mktemp("compose-fixtures") / "bg.png")


def probe(path: Path) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
                            capture_output=True, text=True, check=True)
    return next(s for s in json.loads(result.stdout)["streams"] if s["codec_type"] == "video")


def write_background_manifest(bg: Path, *, sha: str | None = None, synthetic: bool = True) -> Path:
    data = {
        "schema_version": 1, "kind": "image", "role": "cover", "platform": None,
        "provider": "amr", "model": "fake-model",
        "request": {"prompt": None, "negative_prompt": None, "width": 640, "height": 360,
                    "duration_seconds": None, "seed": None, "references": []},
        "provider_task_id": None,
        "output": {"name": bg.name, "sha256": sha or media.sha256_file(bg), "bytes": bg.stat().st_size,
                   "width": 640, "height": 360, "duration_seconds": None, "postprocess": []},
        "synthetic": synthetic, "started_at": "2026-01-01T00:00:00Z",
        "finished_at": "2026-01-01T00:00:00Z", "evidence": "empirically_tested",
    }
    path = bg.with_name(bg.name + ".generation.json")
    path.write_text(json.dumps(data))
    return path


def ref(manifest: dict, role: str) -> dict:
    return next(item for item in manifest["request"]["references"] if item["role"] == role)


def assert_no_temp_dirs(out: Path) -> None:
    assert [p.name for p in out.parent.iterdir() if ".compose-" in p.name] == []


def test_templates_escape_title_subtitle_and_carry_csp():
    names = compose.available_templates()
    assert {"title-band", "lower-third"} <= set(names)
    for name in names:
        got_name, text, params = compose.load_template(name)
        assert got_name == name
        for forbidden in ("http://", "https://", "<script", "<link", "@import"):
            assert forbidden not in text
        html = compose.render_html(text, title=MALICIOUS_TITLE, subtitle=MALICIOUS_SUBTITLE,
                                   background_uri="data:image/png;base64,AAAA",
                                   width=1280, height=720, params=params)
        assert "<script" not in html and "<img" not in html
        assert html.count("&lt;script&gt;") >= 2
        assert "{{" not in html and "}}" not in html
        assert compose.CSP in html
        assert 'http-equiv="Content-Security-Policy"' in html
        assert '<span class="line">' in html
        literal = compose.render_html(text, title="{{CSP}} {{WIDTH}}", subtitle=None,
                                      background_uri="data:image/png;base64,AAAA",
                                      width=1280, height=720, params=params)
        assert "{{CSP}} {{WIDTH}}" in literal


def lines_of(text: str, capacity: float) -> list[str]:
    lines = compose.wrap_title(text, capacity)
    assert lines
    for line in lines:
        assert line and line == line.strip()
    return lines


def test_wrap_never_overflows_capacity_and_preserves_characters():
    texts = ["A fairly long cover title that needs several lines and more words to wrap",
             "今天天氣很好我們去公園玩明天再來看看"]
    for capacity in (3.0, 5.5, 9.0):
        for text in texts:
            lines = lines_of(text, capacity)
            assert "".join("".join(lines).split()) == "".join(text.split())
            for line in lines:
                assert compose.text_units(line) <= capacity + 1e-9 or len(line) == 1


def test_wrap_keeps_latin_words_whole_and_hard_splits_overlong_words():
    words = "A fairly long cover title needs several lines"
    lines = lines_of(words, 6.0)
    assert len(lines) > 1
    assert [word for line in lines for word in line.split()] == words.split()
    word = "Supercalifragilisticexpialidocious"
    split = lines_of(word, 3.0)
    assert len(split) > 1 and "".join(split) == word
    assert all(compose.text_units(line) <= 3.0 + 1e-9 for line in split)


def test_wrap_kinsoku_never_starts_with_closing_or_ends_with_opening():
    text = "今天「天氣」很好。我們去公園玩」明天再來"
    lines = lines_of(text, 3.0)
    assert "".join(lines) == text
    for line in lines:
        assert line[0] not in CLOSERS
        assert line[-1] not in OPENERS


def test_wrap_permits_a_single_character_wider_than_capacity():
    lines = lines_of("漢字", 0.5)
    assert all(len(line) == 1 for line in lines)


def test_fit_title_shrinks_the_font_then_rejects_absurd_text():
    params = compose.load_template("title-band")[2]
    width, height = 3840, 2160
    start = round(params["title_size"] * min(width, height))
    floor = round(params["min_title_size"] * min(width, height))
    text = ("This is a deliberately long cover title that must shrink " * 2).strip()
    lines, font = compose.fit_title(text, width, height, params)
    assert len(lines) <= params["max_lines"]
    assert floor - 1 <= font < start
    with pytest.raises(media.MediaError):
        compose.fit_title("word " * 5000, width, height, params)


def test_chromium_lookup_failures_are_typed(tmp_path, monkeypatch):
    assert issubclass(compose.ChromiumNotFound, media.MediaError)
    with pytest.raises(compose.ChromiumNotFound) as exc:
        compose.find_chromium("definitely-not-a-browser-xyz")
    assert exc.value.exit_code == 1
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    with pytest.raises(compose.ChromiumNotFound):
        compose.find_chromium(None)


def test_compose_without_chromium_leaves_the_out_dir_clean(background, tmp_path):
    outdir = tmp_path / "out"
    outdir.mkdir()
    out = outdir / "cover.png"
    with pytest.raises(compose.ChromiumNotFound):
        compose.compose_cover(platform(), background, "No browser", out,
                              chromium="definitely-not-a-browser-xyz")
    assert list(outdir.iterdir()) == []


@needs_chromium
@pytest.mark.parametrize("pid,suffix,template,subtitle", [
    ("youtube", ".png", "title-band", "A synthetic cover"), ("tiktok", ".jpg", "lower-third", None)])
def test_compose_cover_renders_each_platform_target(background, tmp_path, pid, suffix, template, subtitle):
    data = load_platform(pid, PLATFORMS)
    target = data["generation"]["targets"]["cover"]
    out = tmp_path / f"cover{suffix}"
    manifest = compose.compose_cover(data, background, "Launch day for the new series",
                                     out, subtitle=subtitle, template=template)
    stream = probe(out)
    assert (stream["width"], stream["height"]) == (target["width"], target["height"])
    assert stream["codec_name"] == ("png" if suffix == ".png" else "mjpeg")
    sidecar = out.with_name(out.name + ".generation.json")
    assert json.loads(sidecar.read_text()) == manifest
    assert manifest["provider"] == "local-compose" and manifest["role"] == "cover"
    assert manifest["model"] == template
    assert media.generated_cover(data, [manifest])["ok"] is True
    assert manifest["synthetic"] is False
    assert ref(manifest, "background")["synthetic"] is False
    assert_no_temp_dirs(out)


@needs_chromium
def test_provenance_chain_records_background_and_template(background, tmp_path):
    bg = tmp_path / "bg.png"
    shutil.copy(background, bg)
    sha = media.sha256_file(bg)
    write_background_manifest(bg, sha=sha)
    out = tmp_path / "cover.png"
    manifest = compose.compose_cover(platform(), bg, "Provenance", out, template="lower-third")
    assert manifest["synthetic"] is True
    background_ref = ref(manifest, "background")
    assert background_ref["name"] == bg.name
    assert background_ref["sha256"] == sha
    assert background_ref["synthetic"] is True
    assert (background_ref["provider"], background_ref["model"]) == ("amr", "fake-model")
    template_ref = ref(manifest, "template")
    assert template_ref["name"] == "lower-third.html"
    postprocess = manifest["output"]["postprocess"]
    assert any(sha in entry for entry in postprocess)
    assert any("lower-third" in entry for entry in postprocess)
    assert_no_temp_dirs(out)


def test_background_manifest_with_wrong_sha_is_rejected(background, tmp_path):
    bg = tmp_path / "bg.png"
    shutil.copy(background, bg)
    write_background_manifest(bg, sha="0" * 64)
    out = tmp_path / "cover.png"
    with pytest.raises(media.MediaError, match="sha256"):
        compose.compose_cover(platform(), bg, "Mismatch", out)
    assert not out.exists()
    assert not out.with_name(out.name + ".generation.json").exists()


@needs_chromium
def test_cli_compose_cover_json_render(background, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(PLATFORMS))
    out = tmp_path / "cover.jpg"
    code = main(["compose", "cover", "--background", str(background), "--title", "CLI cover",
                 "--platform", "tiktok", "--out", str(out), "--template", "lower-third", "--json"])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    manifest = json.loads(captured.out)
    assert manifest["role"] == "cover" and manifest["provider"] == "local-compose"
    assert out.is_file()
    assert out.with_name(out.name + ".generation.json").is_file()


def test_cli_compose_cover_reports_missing_chromium(background, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(PLATFORMS))
    out = tmp_path / "cover.jpg"
    code = main(["compose", "cover", "--background", str(background), "--title", "No browser",
                 "--platform", "tiktok", "--out", str(out), "--chromium", "/nonexistent/chrome"])
    assert code == 1
    assert not out.exists()
    assert capsys.readouterr().err
