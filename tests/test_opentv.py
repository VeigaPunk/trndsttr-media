"""End-to-end tests for `media opentv` on synthetic OpenTV projects and FFmpeg lavfi microfixtures (<1 s)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from trndsttr_media import cli, opentv
from trndsttr_media.cli import main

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
        "landscape": {"width": 320, "height": 180},
        "portrait": {"width": 180, "height": 320},
        "square": {"width": 240, "height": 240},
    },
    "default_frame": "landscape",
    "api": {"documented": False, "docs_url": ""},
    "notes": [],
}

WRAP = {
    **PLATFORM,
    "id": "wrap",
    "metadata": {"title_max_chars": 200, "description_max_chars": 500, "tags_max_chars": 500},
    "default_frame": "portrait",
    "music": {
        "role": "wrap_video",
        "ingestion": "upload",
        "accepted_containers": ["mp4"],
        "audio_codecs": ["aac"],
        "sample_rate": 48000,
        "bit_depth": None,
        "loudness_lufs": None,
        "true_peak_dbtp": None,
        "cover": {"width": 180, "height": 320, "formats": ["png", "jpg"], "max_bytes": None},
        "wrap": {"frame": "portrait", "container": "mp4"},
        "notes": [],
        "sources": [],
    },
}

STAMP = "2026-12-15T00:00:00.000Z"
FINAL = "assets/videos/final-abc.mp4"
CLIP = "assets/videos/clip.mp4"
TRACK = "assets/audio/track.wav"
MISSING = "assets/images/missing.png"
PROJECT_FILES = {"project.json", "canvases/canvas-1.canvas.json", "assets-index.json", FINAL, CLIP, TRACK,
                 "final.mp4"}
EXPORT_FILES = {"project.json", "canvases/canvas-1.canvas.json", "assets-index.json", "assets/videos/final.mp4",
                "final.mp4"}
PRESERVED_FILES = {"project.json", "canvases/canvas-1.canvas.json", "assets-index.json", FINAL, CLIP, TRACK}


@pytest.fixture(autouse=True)
def platforms_env(tmp_path, monkeypatch):
    directory = tmp_path / "platforms"
    directory.mkdir()
    (directory / "fixture.json").write_text(json.dumps(PLATFORM))
    (directory / "short.json").write_text(json.dumps({**PLATFORM, "id": "short", "max_duration_seconds": 0.5}))
    (directory / "wrap.json").write_text(json.dumps(WRAP))
    monkeypatch.setenv("TRNDSTTR_MEDIA_PLATFORMS", str(directory))
    return directory


def ffmpeg(*args) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


@pytest.fixture(scope="session")
def files(tmp_path_factory) -> dict[str, Path]:
    """clip: 180x320 portrait 1 s, other: 320x180 landscape 1 s (h264/aac), track: 0.6 s wav, png still."""
    root = tmp_path_factory.mktemp("opentv-fixtures")
    out = {name: root / name for name in ("clip.mp4", "other.mp4", "track.wav", "track.png")}
    for name, size in (("clip.mp4", "180x320"), ("other.mp4", "320x180")):
        ffmpeg("-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25:duration=1",
               "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out[name])
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=0.6",
           "-ac", "2", "-c:a", "pcm_s16le", out["track.wav"])
    ffmpeg("-f", "lavfi", "-i", "color=c=blue:s=180x320", "-frames:v", "1", out["track.png"])
    return {name.split(".")[0] if name != "track.png" else "png": path for name, path in out.items()}


# ---------------------------------------------------------------- project builders


def asset_ref(path: str, kind: str, category: str, role: str) -> dict:
    return {"relativePath": path, "kind": kind, "category": category, "role": role, "name": Path(path).name}


def asset_item(path: str, kind: str, category: str, role: str, mime: str) -> dict:
    return {
        "id": hashlib.sha256(path.encode()).hexdigest()[:12],
        "projectId": "demo-project",
        "projectName": "Demo Project",
        "relativePath": path,
        "kind": kind,
        "category": category,
        "role": role,
        "mimeType": mime,
        "name": Path(path).name,
        "source": "generated",
        "createdAt": STAMP,
    }


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def make_project(root: Path, files: dict[str, Path], *, missing: bool = False) -> Path:
    project = root / "demo-project"
    write_json(project / "project.json", {
        "schemaVersion": 1,
        "id": "demo-project",
        "name": "Demo Project",
        "description": "Demo description",
        "kind": "short-drama",
        "aspectRatio": "9:16",
        "activeCanvasId": "canvas-1",
        "canvases": [{"id": "canvas-1", "name": "Canvas 1", "file": "canvases/canvas-1.canvas.json", "order": 0,
                      "nodeCount": 2, "updatedAt": STAMP}],
        "totalCostUsd": 0,
        "tags": ["demo"],
        "createdAt": STAMP,
        "updatedAt": STAMP,
    })
    write_json(project / "canvases" / "canvas-1.canvas.json", {
        "schemaVersion": 1,
        "id": "canvas-1",
        "projectId": "demo-project",
        "name": "Canvas 1",
        "nodes": [
            {"id": "editor-1", "type": "editor", "position": {"x": 0, "y": 0},
             "data": {"label": "Editor", "nodeType": "editor", "status": "completed",
                      "outputAssets": [asset_ref(FINAL, "video", "final", "final")],
                      "editorTimeline": {"aspectRatio": "9:16", "fps": 25, "resolution": "720p", "clips": [],
                                         "subtitles": [], "burnSubtitles": False, "keepClipAudio": True,
                                         "lastRenderedAssetPath": FINAL}}},
            {"id": "clip-1", "type": "video", "position": {"x": 300, "y": 0},
             "data": {"label": "Clip", "nodeType": "video", "status": "completed",
                      "outputAssets": [asset_ref(CLIP, "video", "video", "clip")]}},
        ],
        "edges": [],
        "viewport": {"x": 0, "y": 0, "zoom": 1},
        "createdAt": STAMP,
        "updatedAt": STAMP,
    })
    index = {
        "schemaVersion": 1,
        FINAL: asset_item(FINAL, "video", "final", "final", "video/mp4"),
        CLIP: asset_item(CLIP, "video", "video", "clip", "video/mp4"),
        TRACK: asset_item(TRACK, "audio", "audio", "voiceover", "audio/wav"),
    }
    if missing:
        index[MISSING] = asset_item(MISSING, "image", "image", "reference", "image/png")
    write_json(project / "assets-index.json", index)
    for rel, source in ((FINAL, files["clip"]), (CLIP, files["other"]), (TRACK, files["track"]),
                        ("final.mp4", files["clip"])):
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, project / rel)
    return project


def zip_project(project: Path, out: Path, prefix: str | None = "demo-project") -> Path:
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in project.rglob("*") if p.is_file()):
            rel = path.relative_to(project).as_posix()
            archive.write(path, f"{prefix}/{rel}" if prefix else rel)
    return out


@pytest.fixture
def project(tmp_path, files) -> Path:
    return make_project(tmp_path / "src", files)


@pytest.fixture
def project_zip(tmp_path, project) -> Path:
    return zip_project(project, tmp_path / "demo-project.opentv.zip")


# ---------------------------------------------------------------- helpers


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def run_json(capsys, *argv):
    code, out, err = run(capsys, *argv)
    assert code == 0, err
    return json.loads(out)


def ffprobe(path: Path) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def stream(probe: dict, kind: str) -> dict:
    return next(s for s in probe["streams"] if s["codec_type"] == kind)


def tree(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def entry_names(entries) -> set[str]:
    return {e if isinstance(e, str) else e["path"] for e in entries}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- surface


def test_help_and_dispatch(capsys):
    assert "opentv" in cli.COMMANDS
    code, out, _ = run(capsys, "opentv", "--help")
    assert code == 0
    for sub in ("inspect", "extract", "plan", "render", "verify", "metadata", "release", "export"):
        assert sub in out
        code, sub_out, _ = run(capsys, "opentv", sub, "--help")
        assert code == 0 and f"opentv {sub}" in sub_out


@pytest.mark.parametrize("path", ["assets/videos/x.mp4", "final.mp4", "project.json", "canvases/c-1.canvas.json"])
def test_safe_rel_path_accepts(path):
    assert opentv.is_safe_rel_path(path)


@pytest.mark.parametrize("path", ["", "/abs", "a/../b", "..", "a\\b", "C:\\x", "C:x", "a//b", ".", "a/./b",
                                  "a/\x00b", "a/b ", "a/b.", "a/", "a:b", "assets/file:stream"])
def test_safe_rel_path_rejects(path):
    assert not opentv.is_safe_rel_path(path)


# ---------------------------------------------------------------- inspect


def check_inspect(report: dict, source_type: str) -> None:
    assert report["kind"] == "opentv-inspect" and report["schema_version"] == 1
    assert report["source"]["type"] == source_type
    proj = report["project"]
    assert proj["id"] == "demo-project" and proj["name"] == "Demo Project"
    assert proj["description"] == "Demo description" and proj["kind"] == "short-drama"
    assert proj["aspectRatio"] == "9:16" and proj["activeCanvasId"] == "canvas-1"
    assert proj["schemaVersion"] == 1 and proj["canvasCount"] == 1 and proj["nodeCount"] == 2
    assert proj["tags"] == ["demo"]
    [canvas] = report["canvases"]
    assert canvas["id"] == "canvas-1" and canvas["name"] == "Canvas 1"
    assert canvas["file"] == "canvases/canvas-1.canvas.json"
    nodes = canvas["nodes"]
    assert (nodes if isinstance(nodes, int) else len(nodes)) == 2
    assert {"editor", "video"} <= set(canvas["kinds"])
    assert report["finalVideo"] == FINAL
    assert {FINAL, "final.mp4"} <= set(report["outputVideos"])


def test_inspect_folder(capsys, tmp_path, files, project):
    report = run_json(capsys, "opentv", "inspect", project, "--json")
    check_inspect(report, "folder")
    assets = {a["path"]: a for a in report["assets"]}
    assert {FINAL, CLIP, TRACK} <= set(assets)
    assert report["assetCount"] == len(report["assets"])
    for rel, kind, category, role in ((FINAL, "video", "final", "final"), (CLIP, "video", "video", "clip"),
                                      (TRACK, "audio", "audio", "voiceover")):
        asset = assets[rel]
        assert (asset["kind"], asset["category"], asset["role"]) == (kind, category, role)
        assert asset["name"] == Path(rel).name and asset["indexed"] is True and asset["present"] is True
    assert "schemaVersion" not in assets
    assert report["missingAssets"] == []
    assert opentv.inspect_project(project)["finalVideo"] == FINAL

    broken = make_project(tmp_path / "broken", files, missing=True)
    report = run_json(capsys, "opentv", "inspect", broken, "--json")
    assert report["missingAssets"] == [MISSING]
    missing = next(a for a in report["assets"] if a["path"] == MISSING)
    assert missing["present"] is False and missing["indexed"] is True

    code, out, _ = run(capsys, "opentv", "inspect", project)
    assert code == 0 and "demo-project" in out


def test_inspect_zip_prefixed_and_root(capsys, tmp_path, project, project_zip):
    report = run_json(capsys, "opentv", "inspect", project_zip, "--json")
    check_inspect(report, "zip")
    assert report["source"]["name"] == project_zip.name
    assert report["missingAssets"] == []
    assert all(a["present"] for a in report["assets"])

    flat = zip_project(project, tmp_path / "flat.opentv.zip", prefix=None)
    report = run_json(capsys, "opentv", "inspect", flat, "--json")
    check_inspect(report, "zip")


# ---------------------------------------------------------------- unsafe / malformed archives


def build_bad_zip(path: Path, project: Path, case: str) -> Path:
    good = case in ("traversal", "absolute", "symlink", "nested-traversal", "colon", "outside-prefix")
    with zipfile.ZipFile(path, "w") as archive:
        if good:
            for file in sorted(p for p in project.rglob("*") if p.is_file()):
                archive.write(file, f"demo-project/{file.relative_to(project).as_posix()}")
        if case == "absolute":
            info = zipfile.ZipInfo("x")
            info.filename = "/escape.txt"
            archive.writestr(info, "escape")
        elif case == "traversal":
            archive.writestr("../escape.txt", "escape")
        elif case == "nested-traversal":
            archive.writestr("demo-project/../../escape.txt", "escape")
        elif case == "symlink":
            info = zipfile.ZipInfo("demo-project/link")
            info.external_attr = 0o120777 << 16
            archive.writestr(info, "../../escape.txt")
        elif case == "no-project":
            archive.writestr("readme.txt", "hello")
        elif case == "malformed":
            archive.writestr("demo-project/project.json", "{not json")
        elif case == "multiple":
            for folder in ("one", "two"):
                archive.writestr(f"{folder}/project.json", (project / "project.json").read_text())
        elif case == "colon":
            archive.writestr("demo-project/assets/file:stream", "x")
        elif case == "outside-prefix":
            archive.writestr("unrelated/escape.txt", "escape")
    if case == "encrypted":
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as archive:
            archive.writestr("demo-project/project.json", (project / "project.json").read_text())
        raw = bytearray(path.read_bytes())
        local = raw.find(b"PK\x03\x04")
        central = raw.find(b"PK\x01\x02")
        raw[local + 6] |= 1
        raw[central + 8] |= 1
        path.write_bytes(bytes(raw))
    return path


@pytest.mark.parametrize("case", ["traversal", "nested-traversal", "absolute", "symlink", "no-project",
                                  "malformed", "multiple", "encrypted", "colon", "outside-prefix"])
def test_bad_archives_rejected(capsys, tmp_path, project, case):
    bad = build_bad_zip(tmp_path / f"{case}.opentv.zip", project, case)
    with pytest.raises(opentv.OpenTVError):
        opentv.inspect_project(bad)
    code, out, err = run(capsys, "opentv", "inspect", bad, "--json")
    assert code == 2 and not out and err.startswith("media: error:")

    out_dir = tmp_path / "work" / "extracted"
    with pytest.raises(opentv.OpenTVError):
        opentv.extract_zip(bad, out_dir)
    code, _, err = run(capsys, "opentv", "extract", bad, "--out", out_dir)
    assert code == 2 and err.startswith("media: error:")
    for escaped in (tmp_path / "escape.txt", tmp_path / "work" / "escape.txt", Path("/escape.txt")):
        assert not escaped.exists()
    assert not out_dir.exists() or not any(out_dir.iterdir())


def test_bad_folder_rejected(capsys, tmp_path, project):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run(capsys, "opentv", "inspect", empty)[0] == 2
    (project / "project.json").write_text("{not json")
    code, _, err = run(capsys, "opentv", "inspect", project, "--json")
    assert code == 2 and err.startswith("media: error:")
    assert run(capsys, "opentv", "inspect", tmp_path / "nope")[0] == 2


@pytest.mark.parametrize("field,value", [
    ("outputAssets", True),
    ("takeHistory", 1),
    ("editorTimeline", {"clips": 42}),
    ("stage3d", "bad"),
    ("stage3d", {"props": 7}),
])
def test_malformed_canvas_fields_rejected(capsys, tmp_path, project, field, value):
    broken = tmp_path / "broken"
    shutil.copytree(project, broken)
    canvas_path = broken / "canvases" / "canvas-1.canvas.json"
    canvas = json.loads(canvas_path.read_text())
    canvas["nodes"][0]["data"][field] = value
    write_json(canvas_path, canvas)
    code, out, err = run(capsys, "opentv", "inspect", broken, "--json")
    assert code == 2 and not out and err.startswith("media: error:")
    assert "Traceback" not in err


def test_inspect_stage3d_refs_and_ignores_foreign_refs(capsys, tmp_path, project):
    broken = tmp_path / "stage"
    shutil.copytree(project, broken)
    canvas_path = broken / "canvases" / "canvas-1.canvas.json"
    canvas = json.loads(canvas_path.read_text())
    canvas["nodes"].append({
        "id": "stage-1", "type": "stage3d", "position": {"x": 0, "y": 0},
        "data": {
            "label": "Stage", "nodeType": "stage3d", "status": "completed",
            "stage3d": {
                "glbRelativePath": "assets/models/hero.glb",
                "cameras": [
                    {"lastCapturePath": "assets/images/cam.png"},
                    {"lastCapturePath": "assets/images/ext.png", "lastCaptureUrl": "https://example.com/ext.png"},
                ],
            },
            "outputAssets": [
                {"relativePath": "assets/shared/other/foo.mp4", "sourceProjectId": "other"},
                {"relativePath": "assets/images/remote.png", "url": "https://example.com/remote.png"},
            ],
        },
    })
    write_json(canvas_path, canvas)
    (broken / "assets/models").mkdir(parents=True, exist_ok=True)
    (broken / "assets/models/hero.glb").write_text("glb")
    report = run_json(capsys, "opentv", "inspect", broken, "--json")
    assets = {a["path"]: a for a in report["assets"]}
    assert assets["assets/models/hero.glb"]["present"] is True
    assert "assets/images/cam.png" in report["missingAssets"]
    assert "assets/images/ext.png" not in report["missingAssets"]
    assert "assets/shared/other/foo.mp4" not in assets
    assert "assets/images/remote.png" not in assets


# ---------------------------------------------------------------- extract


def test_extract(capsys, tmp_path, project_zip, files):
    out = tmp_path / "extracted"
    report = run_json(capsys, "opentv", "extract", project_zip, "--out", out, "--json")
    assert report["kind"] == "opentv-extract" and report["schema_version"] == 1
    assert report["source"]["type"] == "zip" and report["source"]["name"] == project_zip.name
    assert tree(out) == PROJECT_FILES
    assert PROJECT_FILES <= entry_names(report["entries"])
    assert Path(report["projectRoot"]).resolve() == out.resolve()
    assert sha(out / FINAL) == sha(files["clip"]) and sha(out / CLIP) == sha(files["other"])
    assert json.loads((out / "project.json").read_text())["id"] == "demo-project"

    (out / "project.json").write_text("junk")
    code, _, err = run(capsys, "opentv", "extract", project_zip, "--out", out)
    assert code == 2 and "overwrite" in err
    assert (out / "project.json").read_text() == "junk"

    run_json(capsys, "opentv", "extract", project_zip, "--out", out, "--overwrite", "--json")
    assert json.loads((out / "project.json").read_text())["id"] == "demo-project"
    assert tree(out) == PROJECT_FILES


# ---------------------------------------------------------------- render / verify / plan


def test_render_folder_default_final(capsys, tmp_path, project, files):
    out = tmp_path / "rendered" / "out.mp4"
    report = run_json(capsys, "opentv", "render", project, "--platform", "fixture", "--out", out)
    assert report["kind"] == "media-render" and report.get("ok", True) is True
    assert all(c["ok"] for c in report["checks"])
    assert report["action"] == "transcode"
    assert report["input"]["sha256"] == sha(files["clip"])
    assert report["decisions"]["target"] == {"width": 320, "height": 180}
    manifest = Path(f"{out}.manifest.json")
    assert json.loads(manifest.read_text()) == report
    probe = ffprobe(out)
    v = stream(probe, "video")
    assert (v["codec_name"], v["width"], v["height"]) == ("h264", 320, 180)
    assert stream(probe, "audio")["codec_name"] == "aac"


def test_render_zip_asset_and_cleanup(capsys, tmp_path, project_zip, files):
    out_dir = tmp_path / "rendered"
    out = out_dir / "clip.mp4"
    report = run_json(capsys, "opentv", "render", project_zip, "--platform", "fixture", "--out", out,
                      "--asset", "clip.mp4", "--frame", "portrait")
    assert report["kind"] == "media-render"
    assert report["input"]["sha256"] == sha(files["other"])
    v = stream(ffprobe(out), "video")
    assert (v["width"], v["height"]) == (180, 320)
    assert sorted(p.name for p in out_dir.iterdir()) == ["clip.mp4", "clip.mp4.manifest.json"]
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(["platforms", "src", project_zip.name, "rendered"])

    code, out_text, err = run(capsys, "opentv", "render", project_zip, "--platform", "fixture",
                              "--out", out_dir / "none.mp4", "--asset", "nonexistent.mp4")
    assert code == 2 and "nonexistent.mp4" in err and "clip.mp4" in err
    assert not (out_dir / "none.mp4").exists()


def test_verify(capsys, project, project_zip):
    code, out, _ = run(capsys, "opentv", "verify", project, "--platform", "fixture")
    assert code == 0 and "ok" in out
    report = run_json(capsys, "opentv", "verify", project, "--platform", "fixture", "--json")
    assert report["kind"] == "media-verify" and report["schema_version"] == 1
    assert report["platform"] == "fixture" and report["ok"] is True
    assert report["input"]["name"] == "final-abc.mp4"
    assert {"container", "video_codec", "pix_fmt", "audio_codec"} <= {c["name"] for c in report["checks"]}

    report = run_json(capsys, "opentv", "verify", project_zip, "--platform", "fixture", "--asset", "clip.mp4",
                      "--json")
    assert report["ok"] is True and report["input"]["name"] == "clip.mp4"

    code, out, _ = run(capsys, "opentv", "verify", project, "--platform", "short", "--json")
    report = json.loads(out)
    assert code == 1 and report["ok"] is False
    assert [c["name"] for c in report["checks"] if not c["ok"]] == ["max_duration"]


def test_plan(capsys, project, project_zip):
    plan = run_json(capsys, "opentv", "plan", project, "--platform", "fixture", "--frame", "square",
                    "--fit", "cover", "--json")
    assert plan["action"] == "transcode"
    decisions = plan["decisions"]
    assert decisions["frame"] == "square" and decisions["fit"] == "cover"
    assert decisions["target"] == {"width": 240, "height": 240}
    assert {"reasons", "warnings", "skipped"} <= set(plan)

    plan = run_json(capsys, "opentv", "plan", project_zip, "--platform", "fixture", "--asset", "clip.mp4",
                    "--json")
    assert plan["decisions"]["frame"] == "landscape"
    assert plan["decisions"]["target"] == {"width": 320, "height": 180}


# ---------------------------------------------------------------- metadata / release


def test_metadata(capsys, tmp_path, project):
    chapters = tmp_path / "chapters.json"
    chapters.write_text(json.dumps([{"time": "00:00", "title": "Start"}]))
    tags = tmp_path / "tags.json"
    tags.write_text(json.dumps(["a", "b"]))
    out = tmp_path / "meta" / "meta.json"
    doc = run_json(capsys, "opentv", "metadata", project, "--platform", "fixture", "--title", "Hello",
                   "--description", "Desc", "--tags", tags, "--chapters", chapters, "--out", out)
    assert json.loads(out.read_text(encoding="utf-8")) == doc
    assert doc["kind"] == "media-metadata" and doc["platform"] == "fixture"
    assert doc["title"] == "Hello" and doc["description"] == "Desc" and doc["tags"] == ["a", "b"]
    assert [c["seconds"] for c in doc["chapters"]] == [0]
    assert doc["input"]["name"] == "final-abc.mp4"
    assert doc["input"]["duration"] == pytest.approx(1.0, abs=0.1)

    long_out = tmp_path / "long.json"
    code, _, err = run(capsys, "opentv", "metadata", project, "--platform", "fixture", "--title", "x" * 21,
                       "--out", long_out)
    assert code == 2 and "title_max_chars" in err and not long_out.exists()

    before = out.read_bytes()
    code, _, err = run(capsys, "opentv", "metadata", project, "--platform", "fixture", "--title", "Other",
                       "--out", out)
    assert code == 2 and out.read_bytes() == before
    run_json(capsys, "opentv", "metadata", project, "--platform", "fixture", "--title", "Other",
             "--out", out, "--overwrite")
    assert json.loads(out.read_text())["title"] == "Other"


def test_release_wrap(capsys, tmp_path, project, files):
    covers = tmp_path / "covers"
    covers.mkdir()
    shutil.copyfile(files["png"], covers / "track.png")
    out = tmp_path / "pkg"
    report = run_json(capsys, "opentv", "release", project, "--platform", "wrap", "--asset", "track.wav",
                      "--out", out, "--cover-dir", covers, "--json")
    assert report["kind"] == "media-release"
    [track] = report["tracks"]
    assert track["ok"] is True and track["deliverable"] == "video/01 - track.mp4"
    deliverable = out / "video" / "01 - track.mp4"
    assert deliverable.is_file()
    for name in ("release.json", "release.csv", "SHA256SUMS"):
        assert (out / name).is_file()
    v = stream(ffprobe(deliverable), "video")
    assert (v["width"], v["height"]) == (180, 320)
    assert sorted(p.name for p in covers.iterdir()) == ["track.png"]

    before = {rel: sha(out / rel) for rel in tree(out)}
    again = run_json(capsys, "opentv", "release", project, "--platform", "wrap", "--asset", "track.wav",
                     "--out", out, "--cover-dir", covers, "--overwrite", "--json")
    assert again == report and report["source"] == str(project)
    assert {rel: sha(out / rel) for rel in tree(out)} == before


def test_archive_scratch_never_uses_the_system_temp_dir(capsys, tmp_path, project_zip, files, monkeypatch):
    covers = tmp_path / "covers"
    covers.mkdir()
    shutil.copyfile(files["png"], covers / "track.png")
    cache = tmp_path / "cache"
    monkeypatch.delenv("TMPDIR", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path / "no-such-tmp"))  # any default use fails
    out = tmp_path / "out"
    run_json(capsys, "opentv", "plan", project_zip, "--platform", "fixture", "--json")
    run_json(capsys, "opentv", "release", project_zip, "--platform", "wrap", "--asset", "track.wav",
             "--out", out / "pkg", "--cover-dir", covers, "--json")
    run_json(capsys, "opentv", "export", project_zip, "--out", out / "exported", "--json")
    assert sorted(path.name for path in out.iterdir()) == ["exported", "pkg"]
    assert list((cache / "trndsttr-media").iterdir()) == []


# ---------------------------------------------------------------- export


def test_export_video_to_folder(capsys, tmp_path, files):
    out = tmp_path / "exported"
    report = run_json(capsys, "opentv", "export", files["clip"], "--out", out, "--name", "My Show",
                      "--project-id", "my-show", "--description", "About", "--kind", "short-drama", "--json")
    assert report["kind"] == "opentv-export" and report["schema_version"] == 1 and report["ok"] is True
    assert report["format"] == "folder"
    assert report["project"] == {"id": "my-show", "name": "My Show", "kind": "short-drama",
                                 "aspectRatio": "9:16", "schemaVersion": 1}
    assert report["files"] == sorted(report["files"]) and set(report["files"]) == EXPORT_FILES
    assert tree(out) == EXPORT_FILES

    clip_sha = sha(files["clip"])
    size = files["clip"].stat().st_size
    video = report["video"]
    assert video["sha256"] == clip_sha and video["sizeBytes"] == size
    assert (video["width"], video["height"]) == (180, 320)
    assert video["duration"] == pytest.approx(1.0, abs=0.1)
    assert sha(out / "assets/videos/final.mp4") == clip_sha == sha(out / "final.mp4")

    project = json.loads((out / "project.json").read_text(encoding="utf-8"))
    assert project["schemaVersion"] == 1 and project["id"] == "my-show" and project["name"] == "My Show"
    assert project["description"] == "About" and project["kind"] == "short-drama"
    assert project["aspectRatio"] == "9:16" and "rootDir" not in project
    assert project["activeCanvasId"] == "canvas-1"
    assert project["canvases"][0]["id"] == "canvas-1"
    assert project["canvases"][0]["file"] == "canvases/canvas-1.canvas.json"

    canvas = json.loads((out / "canvases/canvas-1.canvas.json").read_text(encoding="utf-8"))
    assert canvas["schemaVersion"] == 1 and canvas["id"] == "canvas-1" and canvas["projectId"] == "my-show"
    editor = next(n for n in canvas["nodes"] if n["type"] == "editor")
    assert editor["data"]["nodeType"] == "editor"
    assert [a["relativePath"] for a in editor["data"]["outputAssets"]] == ["assets/videos/final.mp4"]
    assert editor["data"]["editorTimeline"]["lastRenderedAssetPath"] == "assets/videos/final.mp4"
    assert editor["data"]["editorTimeline"]["aspectRatio"] == "9:16"

    index = json.loads((out / "assets-index.json").read_text(encoding="utf-8"))
    assert index["schemaVersion"] == 1
    item = index["assets/videos/final.mp4"]
    assert item["projectId"] == "my-show" and item["projectName"] == "My Show"
    assert (item["kind"], item["category"], item["role"]) == ("video", "final", "final")
    assert item["relativePath"] == "assets/videos/final.mp4"
    assert item["sha256"] == clip_sha and item["sizeBytes"] == size
    assert (item["width"], item["height"]) == (180, 320)
    assert item["durationSec"] == pytest.approx(1.0, abs=0.1)

    report = run_json(capsys, "opentv", "inspect", out, "--json")
    assert report["finalVideo"] == "assets/videos/final.mp4" and report["missingAssets"] == []


def test_export_project_zip_to_zip(capsys, tmp_path, project_zip, files):
    out = tmp_path / "exp" / "renamed.opentv.zip"
    report = run_json(capsys, "opentv", "export", project_zip, "--out", out, "--name", "Renamed",
                      "--project-id", "renamed-demo", "--json")
    assert report["format"] == "zip"
    assert report["project"]["id"] == "renamed-demo" and report["project"]["name"] == "Renamed"
    assert report["project"]["aspectRatio"] == "9:16"
    assert report["video"]["sha256"] == sha(files["clip"])
    assert report["preserved"] is True and set(report["files"]) == PRESERVED_FILES
    with zipfile.ZipFile(out) as archive:
        names = [n for n in archive.namelist() if not n.endswith("/")]
        roots = {n.split("/", 1)[0] for n in names}
        assert len(roots) == 1 and all("/" in n for n in names)
        root = roots.pop()
        assert root == "renamed-demo"
        assert {n.split("/", 1)[1] for n in names} == PRESERVED_FILES
        assert all(opentv.is_safe_rel_path(n) for n in names)
        assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in archive.infolist())
        assert hashlib.sha256(archive.read(f"{root}/{FINAL}")).hexdigest() == sha(files["clip"])
        assert hashlib.sha256(archive.read(f"{root}/{CLIP}")).hexdigest() == sha(files["other"])
        project = json.loads(archive.read(f"{root}/project.json"))
        assert "rootDir" not in project and project["id"] == "renamed-demo"
        canvas = json.loads(archive.read(f"{root}/canvases/canvas-1.canvas.json"))
        assert [(n["id"], n["type"]) for n in canvas["nodes"]] == [("editor-1", "editor"), ("clip-1", "video")]
        assert canvas["edges"] == [] and canvas["projectId"] == "renamed-demo"

    report = run_json(capsys, "opentv", "inspect", out, "--json")
    assert report["finalVideo"] == FINAL and report["project"]["id"] == "renamed-demo"
    assert report["missingAssets"] == [] and report["project"]["nodeCount"] == 2
    rendered = tmp_path / "exp-render" / "out.mp4"
    run_json(capsys, "opentv", "render", out, "--platform", "fixture", "--out", rendered)
    v = stream(ffprobe(rendered), "video")
    assert (v["width"], v["height"]) == (320, 180)

    landscape = tmp_path / "exp" / "landscape.opentv.zip"
    report = run_json(capsys, "opentv", "export", project_zip, "--out", landscape, "--asset", "clip.mp4",
                      "--json")
    assert report["project"]["aspectRatio"] == "16:9"
    assert report["video"]["sha256"] == sha(files["other"])
    assert (report["video"]["width"], report["video"]["height"]) == (320, 180)
    assert run_json(capsys, "opentv", "inspect", landscape, "--json")["finalVideo"] == CLIP


def add_graph_extras(project: Path) -> None:
    """An edge, extra node data and project metadata that a preserving export must carry over."""
    doc = json.loads((project / "project.json").read_text())
    doc.update(rootDir="/home/someone/OpenTV/demo-project", totalCostUsd=1.25, videoOrders={"x": 1},
               coverAssetPath=CLIP, entities=[{"id": "e1", "name": "Hero", "kind": "character", "description": "",
                                                "visualPrompt": "", "refAssetPath": CLIP},
                                               {"id": "e2", "name": "Gone", "kind": "prop", "description": "",
                                                "visualPrompt": "", "refAssetPath": MISSING}],
               customField={"keep": True})
    write_json(project / "project.json", doc)
    canvas = json.loads((project / "canvases/canvas-1.canvas.json").read_text())
    canvas["edges"] = [{"id": "edge-1", "source": "clip-1", "target": "editor-1"}]
    canvas["nodes"][1]["data"]["prompt"] = "rainy street"
    canvas["nodes"][1]["position"] = {"x": 300, "y": 40}
    write_json(project / "canvases/canvas-1.canvas.json", canvas)


def read_out(root: Path) -> tuple[dict, dict, dict]:
    return tuple(json.loads((root / rel).read_text(encoding="utf-8"))
                 for rel in ("project.json", "canvases/canvas-1.canvas.json", "assets-index.json"))


def test_export_project_folder_preserves_graph(capsys, tmp_path, project, files):
    add_graph_extras(project)
    source_canvas = json.loads((project / "canvases/canvas-1.canvas.json").read_text())
    out = tmp_path / "preserved"
    report = run_json(capsys, "opentv", "export", project, "--out", out, "--name", "Kept", "--json")
    assert report["format"] == "folder" and report["preserved"] is True
    assert tree(out) == PRESERVED_FILES == set(report["files"])
    assert sha(out / FINAL) == sha(files["clip"]) and sha(out / TRACK) == sha(files["track"])

    doc, canvas, index = read_out(out)
    assert doc["id"] == "Kept" and doc["name"] == "Kept" and doc["kind"] == "short-drama"
    assert doc["description"] == "Demo description" and doc["aspectRatio"] == "9:16"
    assert "rootDir" not in doc and "videoOrders" not in doc and doc["linkedExternal"] is False
    assert doc["tags"] == ["demo"] and doc["totalCostUsd"] == 1.25 and doc["createdAt"] == STAMP
    assert doc["customField"] == {"keep": True} and doc["coverAssetPath"] == CLIP
    assert [e.get("refAssetPath") for e in doc["entities"]] == [CLIP, None]
    assert doc["activeCanvasId"] == "canvas-1"
    assert doc["canvases"] == [{"id": "canvas-1", "name": "Canvas 1", "file": "canvases/canvas-1.canvas.json",
                                "order": 0, "nodeCount": 2, "updatedAt": STAMP}]

    assert canvas["projectId"] == "Kept"
    assert {k: v for k, v in canvas.items() if k != "projectId"} == \
        {k: v for k, v in source_canvas.items() if k != "projectId"}
    assert set(index) == {"schemaVersion", FINAL, CLIP, TRACK}
    assert all(item["projectId"] == "Kept" and item["projectName"] == "Kept"
               for key, item in index.items() if key != "schemaVersion")
    assert (index[FINAL]["category"], index[FINAL]["role"]) == ("final", "final")
    assert (index[CLIP]["category"], index[CLIP]["role"]) == ("video", "clip")

    inspected = run_json(capsys, "opentv", "inspect", out, "--json")
    assert inspected["finalVideo"] == FINAL and inspected["missingAssets"] == []
    assert inspected["project"]["nodeCount"] == 2


def test_export_project_explicit_asset_becomes_final(capsys, tmp_path, project, files):
    add_graph_extras(project)
    out = tmp_path / "clip-final"
    report = run_json(capsys, "opentv", "export", project, "--out", out, "--asset", "clip.mp4", "--json")
    assert report["project"]["aspectRatio"] == "16:9" and report["video"]["sha256"] == sha(files["other"])
    assert tree(out) == PRESERVED_FILES

    doc, canvas, index = read_out(out)
    assert doc["aspectRatio"] == "16:9" and doc["canvases"][0]["nodeCount"] == 2
    assert (index[CLIP]["kind"], index[CLIP]["category"], index[CLIP]["role"]) == ("video", "final", "final")
    assert (index[FINAL]["category"], index[FINAL]["role"]) == ("video", "clip")
    assert [(n["id"], n["type"]) for n in canvas["nodes"]] == [("editor-1", "editor"), ("clip-1", "video")]
    assert canvas["edges"] == [{"id": "edge-1", "source": "clip-1", "target": "editor-1"}]
    editor = canvas["nodes"][0]["data"]
    assert editor["editorTimeline"]["lastRenderedAssetPath"] == CLIP
    assert editor["editorTimeline"]["aspectRatio"] == "16:9"
    assert [a["relativePath"] for a in editor["outputAssets"]] == [FINAL, CLIP]
    assert canvas["nodes"][1]["data"]["prompt"] == "rainy street"

    inspected = run_json(capsys, "opentv", "inspect", out, "--json")
    assert inspected["finalVideo"] == CLIP and inspected["missingAssets"] == []


def test_export_project_root_final_is_mapped(capsys, tmp_path, files):
    project = tmp_path / "root-final"
    write_json(project / "project.json", {
        "schemaVersion": 1, "id": "root-final", "name": "Root Final", "kind": "video", "aspectRatio": "9:16",
        "activeCanvasId": "main", "coverAssetPath": "final.mp4", "totalCostUsd": 0, "createdAt": STAMP,
        "updatedAt": STAMP,
        "canvases": [{"id": "main", "name": "Main", "file": "canvases/main.canvas.json", "order": 0,
                      "nodeCount": 1, "updatedAt": STAMP}]})
    write_json(project / "canvases/main.canvas.json", {
        "schemaVersion": 1, "id": "main", "projectId": "root-final", "name": "Main", "edges": [],
        "viewport": {"x": 0, "y": 0, "zoom": 1}, "createdAt": STAMP, "updatedAt": STAMP,
        "nodes": [{"id": "shot-1", "type": "video", "position": {"x": 0, "y": 0},
                   "data": {"label": "Shot", "nodeType": "video", "status": "completed",
                            "outputAssets": [{"relativePath": "final.mp4", "kind": "video"}]}}]})
    write_json(project / "assets-index.json", {"schemaVersion": 1})
    shutil.copyfile(files["clip"], project / "final.mp4")
    assert opentv.inspect_project(project)["finalVideo"] == "final.mp4"

    out = tmp_path / "root-final.opentv.zip"
    report = run_json(capsys, "opentv", "export", project, "--out", out, "--json")
    assert set(report["files"]) == {"project.json", "canvases/main.canvas.json", "assets-index.json",
                                    "assets/videos/final.mp4"}
    extracted = tmp_path / "root-final-out"
    run_json(capsys, "opentv", "extract", out, "--out", extracted, "--json")
    assert sha(extracted / "assets/videos/final.mp4") == sha(files["clip"])
    assert not (extracted / "final.mp4").exists()
    doc = json.loads((extracted / "project.json").read_text())
    canvas = json.loads((extracted / "canvases/main.canvas.json").read_text())
    index = json.loads((extracted / "assets-index.json").read_text())
    assert doc["coverAssetPath"] == "assets/videos/final.mp4" and doc["activeCanvasId"] == "main"
    assert [n["id"] for n in canvas["nodes"]] == ["shot-1"]
    assert canvas["nodes"][0]["data"]["outputAssets"][0]["relativePath"] == "assets/videos/final.mp4"
    item = index["assets/videos/final.mp4"]
    assert (item["kind"], item["category"], item["role"]) == ("video", "final", "final")
    assert item["sha256"] == sha(files["clip"]) and item["projectId"] == "root-final"

    inspected = run_json(capsys, "opentv", "inspect", out, "--json")
    assert inspected["finalVideo"] == "assets/videos/final.mp4" and inspected["missingAssets"] == []


def test_export_project_adds_editor_node_without_timeline(capsys, tmp_path, files):
    project = tmp_path / "no-editor"
    write_json(project / "project.json", {
        "schemaVersion": 1, "id": "no-editor", "name": "No Editor", "kind": "video", "aspectRatio": "16:9",
        "activeCanvasId": "canvas-1", "createdAt": STAMP, "updatedAt": STAMP,
        "canvases": [{"id": "canvas-1", "name": "Canvas 1", "file": "canvases/canvas-1.canvas.json", "order": 0}]})
    write_json(project / "canvases/canvas-1.canvas.json", {
        "schemaVersion": 1, "id": "canvas-1", "name": "Canvas 1", "edges": [],
        "nodes": [{"id": "final-video", "type": "video", "position": {"x": 120, "y": 80}, "data": {
            "label": "Shot", "nodeType": "video", "outputAssets": [asset_ref(CLIP, "video", "video", "clip")]}}]})
    write_json(project / "assets-index.json", {"schemaVersion": 1, FINAL: asset_item(FINAL, "video", "final",
                                                                                      "final", "video/mp4")})
    for rel, src in ((FINAL, files["clip"]), (CLIP, files["other"])):
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, project / rel)

    out = tmp_path / "no-editor-out"
    run_json(capsys, "opentv", "export", project, "--out", out, "--asset", CLIP, "--json")
    doc, canvas, index = read_out(out)
    added = canvas["nodes"][-1]
    assert [n["id"] for n in canvas["nodes"]] == ["final-video", "final-video-2"]
    assert added["type"] == "editor" and added["position"] == {"x": 480, "y": 80}
    assert added["data"]["editorTimeline"]["lastRenderedAssetPath"] == CLIP
    assert doc["canvases"][0]["nodeCount"] == 2 and index[FINAL]["role"] == "clip"
    assert run_json(capsys, "opentv", "inspect", out, "--json")["finalVideo"] == CLIP


def test_export_video_wide_project_ratio(capsys, tmp_path, files):
    out = tmp_path / "wide"
    report = run_json(capsys, "opentv", "export", files["other"], "--out", out, "--aspect-ratio", "21:9", "--json")
    assert report["project"]["aspectRatio"] == "21:9"
    doc, canvas, _ = read_out(out)
    assert doc["aspectRatio"] == "21:9"
    assert canvas["nodes"][0]["data"]["editorTimeline"]["aspectRatio"] == "16:9"
    assert run_json(capsys, "opentv", "inspect", out, "--json")["project"]["aspectRatio"] == "21:9"


@pytest.mark.parametrize("ratio", ["21:9", "2.39:1", "auto"])
def test_export_project_keeps_wide_ratio(capsys, tmp_path, project, files, ratio):
    doc = json.loads((project / "project.json").read_text())
    doc["aspectRatio"] = ratio
    write_json(project / "project.json", doc)
    out = tmp_path / "wide-project"
    report = run_json(capsys, "opentv", "export", project, "--out", out, "--asset", "clip.mp4", "--json")
    assert report["project"]["aspectRatio"] == ratio
    doc, canvas, index = read_out(out)
    assert doc["aspectRatio"] == ratio and index[CLIP]["relativePath"] == CLIP
    assert canvas["nodes"][0]["data"]["editorTimeline"]["aspectRatio"] == "16:9"
    assert run_json(capsys, "opentv", "inspect", out, "--json")["finalVideo"] == CLIP


def test_inspect_reports_stage3d_and_cover_missing(capsys, tmp_path, project):
    doc = json.loads((project / "project.json").read_text())
    doc["coverAssetPath"] = "assets/images/cover.png"
    write_json(project / "project.json", doc)
    canvas = json.loads((project / "canvases/canvas-1.canvas.json").read_text())
    canvas["nodes"].append({"id": "stage", "type": "stage3d", "position": {"x": 600, "y": 0}, "data": {
        "label": "Stage", "nodeType": "stage3d",
        "outputAssets": [{"relativePath": "assets/shared/other/x.png", "sourceProjectId": "other"},
                         {"url": "https://example.com/x.png"}],
        "stage3d": {"glbRelativePath": "assets/models/set.glb", "cameras": [
            {"id": "c1", "lastCapturePath": "assets/images/capture.png"},
            {"id": "c2", "lastCapturePath": "assets/images/remote.png", "lastCaptureUrl": "https://x/y.png"}],
            "actors": [], "snapshots": [{"id": "s1", "assetPath": "assets/images/snap.png"}]}}})
    write_json(project / "canvases/canvas-1.canvas.json", canvas)
    report = run_json(capsys, "opentv", "inspect", project, "--json")
    assert report["missingAssets"] == ["assets/images/capture.png", "assets/images/cover.png",
                                       "assets/images/snap.png", "assets/models/set.glb"]


def test_export_overwrite_and_bad_inputs(capsys, tmp_path, files):
    out = tmp_path / "out.opentv.zip"
    out.write_bytes(b"keep")
    code, _, err = run(capsys, "opentv", "export", files["clip"], "--out", out)
    assert code == 2 and "overwrite" in err and out.read_bytes() == b"keep"
    report = run_json(capsys, "opentv", "export", files["clip"], "--out", out, "--overwrite", "--json")
    assert report["format"] == "zip" and zipfile.is_zipfile(out)

    folder = tmp_path / "folder-out"
    folder.mkdir()
    (folder / "existing.txt").write_text("keep")
    code, _, _ = run(capsys, "opentv", "export", files["clip"], "--out", folder)
    assert code == 2 and (folder / "existing.txt").read_text() == "keep"

    empty = tmp_path / "empty"
    empty.mkdir()
    text = tmp_path / "notes.txt"
    text.write_text("not a project")
    for bad in (tmp_path / "missing.mp4", empty, text, files["track"]):
        target = tmp_path / f"bad-{bad.name}"
        code, out_text, err = run(capsys, "opentv", "export", bad, "--out", target)
        assert code == 2 and err.startswith("media: error:"), bad
        assert not target.exists()


def test_export_4_3_video_keeps_aspect(capsys, tmp_path):
    video = tmp_path / "classic.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=1",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video)
    out = tmp_path / "classic-project"
    report = run_json(capsys, "opentv", "export", video, "--out", out, "--json")
    assert report["project"]["aspectRatio"] == "4:3"
    project = json.loads((out / "project.json").read_text(encoding="utf-8"))
    assert project["aspectRatio"] == "4:3"
    canvas = json.loads((out / "canvases/canvas-1.canvas.json").read_text(encoding="utf-8"))
    assert canvas["nodes"][0]["data"]["editorTimeline"]["aspectRatio"] == "4:3"


def test_export_zip_enforces_opentv_archive_limit(capsys, tmp_path, files, monkeypatch):
    monkeypatch.setattr(opentv, "MAX_IMPORT_ARCHIVE_BYTES", 1024)
    out_dir = tmp_path / "limited"
    out_dir.mkdir()
    out = out_dir / "too-big.opentv.zip"
    code, out_text, err = run(capsys, "opentv", "export", files["clip"], "--out", out, "--json")
    assert code == 2 and not out_text and err.startswith("media: error:")
    assert "import limit" in err
    assert not out.exists() and list(out_dir.iterdir()) == []
