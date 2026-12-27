"""Offline tests for clips brought in from the Muse app."""

from __future__ import annotations

import json
import subprocess

import pytest

from trndsttr_media import cli, generate, media


@pytest.fixture(scope="session")
def clip(tmp_path_factory) -> bytes:
    path = tmp_path_factory.mktemp("muse") / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=72x128:rate=24:duration=1",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path.read_bytes()


def test_an_app_clip_gets_a_manifest_that_reaches_the_disclosure(clip, tmp_path, capsys):
    saved, out = tmp_path / "from-app.mp4", tmp_path / "work.mp4"
    saved.write_bytes(clip)
    assert cli.main(["generate", "import", str(saved), "--out", str(out), "--platform", "youtube",
                     "--prompt", "a calm ocean", "--json"]) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert out.read_bytes() == clip == saved.read_bytes()
    assert (manifest["provider"], manifest["synthetic"], manifest["provider_task_id"]) == ("muse-app", True, None)
    assert manifest["output"]["sha256"] == media.sha256_file(out)
    document = tmp_path / "metadata.json"
    cli.main(["metadata", str(out), "--platform", "youtube", "--title", "Calm ocean",
              "--generated", f"{out}.generation.json", "--out", str(document)])
    declared = json.loads(document.read_text())["synthetic_media"]
    assert declared["declared"] is True and declared["assets"][0]["model"] == "muse-video-2.0"


def test_an_import_never_overwrites_or_renames_the_container(clip, tmp_path):
    saved = tmp_path / "from-app.mp4"
    saved.write_bytes(clip)
    with pytest.raises(media.MediaError, match="refusing to overwrite"):
        generate.import_clip(None, saved, saved)
    with pytest.raises(media.MediaError, match="must end in .mp4"):
        generate.import_clip(None, saved, tmp_path / "clip.mov")
    (tmp_path / "text.mp4").write_text("not a video")
    with pytest.raises(media.MediaError):
        generate.import_clip(None, tmp_path / "text.mp4", tmp_path / "out.mp4")
    assert sorted(path.name for path in tmp_path.iterdir()) == ["from-app.mp4", "text.mp4"]


def test_an_import_refuses_the_provider_key(clip, tmp_path, monkeypatch):
    monkeypatch.setenv("AMR_API_KEY", "inert-import-marker")
    saved = tmp_path / "from-app.mp4"
    saved.write_bytes(clip)
    with pytest.raises(media.MediaError, match="must not contain AMR_API_KEY"):
        generate.import_clip(None, saved, tmp_path / "out.mp4", prompt="inert-import-marker")
    assert not (tmp_path / "out.mp4").exists()
