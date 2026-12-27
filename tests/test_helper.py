"""The token helper: asked only for what the environment lacks, once, and never echoed."""

from __future__ import annotations

import io
import json
import stat
import subprocess
import sys
from contextlib import redirect_stdout

import pytest

from test_upload import parse
from trndsttr_media import cli, helper as tokens, ledger, upload

SECRET = "ya29.helper-secret-value"


def script(tmp_path, body: str) -> str:
    """A helper script; its calls are appended to ``calls.log`` beside it."""
    path = tmp_path / "helper.py"
    path.write_text(f"import sys\nopen({str(tmp_path / 'calls.log')!r}, 'a').write(sys.argv[1] + '\\n')\n{body}\n",
                    encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return f"{sys.executable} {path}"


def calls(tmp_path) -> list[str]:
    log = tmp_path / "calls.log"
    return log.read_text(encoding="utf-8").split() if log.exists() else []


PRINTS = f"print({SECRET!r}) if sys.argv[1] == 'YOUTUBE_ACCESS_TOKEN' else sys.exit('not connected: ' + sys.argv[1])"


def test_helper_fills_a_missing_token_once_and_only_known_names(tmp_path):
    env = tokens.environment({"YOUTUBE_ACCESS_TOKEN", "X_USER_ACCESS_TOKEN"},
                             base={tokens.HELPER_ENV: script(tmp_path, PRINTS), "PATH": "/usr/bin"})
    assert env.get("YOUTUBE_ACCESS_TOKEN") == SECRET
    assert env.get("YOUTUBE_ACCESS_TOKEN") == SECRET
    assert env.get("PATH") == "/usr/bin" and env.get("HOME") is None and env.get("OTHER_TOKEN", "") == ""
    assert calls(tmp_path) == ["YOUTUBE_ACCESS_TOKEN"]
    assert env.from_helper == {"YOUTUBE_ACCESS_TOKEN"}


def test_the_environment_wins_and_the_helper_is_not_asked(tmp_path):
    env = tokens.environment({"YOUTUBE_ACCESS_TOKEN"},
                             base={tokens.HELPER_ENV: script(tmp_path, PRINTS), "YOUTUBE_ACCESS_TOKEN": "from-env"})
    assert env.get("YOUTUBE_ACCESS_TOKEN") == "from-env"
    assert calls(tmp_path) == [] and env.from_helper == set()


def test_without_a_helper_nothing_runs():
    def never(*args, **kwargs):
        raise AssertionError("no helper is configured")

    env = tokens.environment({"YOUTUBE_ACCESS_TOKEN"}, base={}, run=never)
    assert env.get("YOUTUBE_ACCESS_TOKEN") is None and env.get("YOUTUBE_ACCESS_TOKEN", "") == ""


@pytest.mark.parametrize("body, reason", [
    ("sys.exit('TikTok is not connected')", "exited 1: TikTok is not connected"),
    ("print('')", "printed no single value"),
    ("print('one'); print('two')", "printed no single value"),
])
def test_a_helper_that_refuses_leaves_the_variable_unset_and_is_asked_once(tmp_path, body, reason):
    env = tokens.environment({"TIKTOK_ACCESS_TOKEN"}, base={tokens.HELPER_ENV: script(tmp_path, body)})
    assert env.get("TIKTOK_ACCESS_TOKEN") is None and env.get("TIKTOK_ACCESS_TOKEN", "") == ""
    assert calls(tmp_path) == ["TIKTOK_ACCESS_TOKEN"]
    assert reason in env.refused["TIKTOK_ACCESS_TOKEN"]


def test_a_helper_that_cannot_start_or_hangs_is_not_fatal():
    env = tokens.environment({"X_USER_ACCESS_TOKEN"}, base={tokens.HELPER_ENV: "/nonexistent/afg-token"})
    assert env.get("X_USER_ACCESS_TOKEN") is None
    assert "did not run" in env.refused["X_USER_ACCESS_TOKEN"]

    def hangs(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    slow = tokens.environment({"X_USER_ACCESS_TOKEN"}, base={tokens.HELPER_ENV: "helper"}, run=hangs)
    assert slow.get("X_USER_ACCESS_TOKEN") is None and "TimeoutExpired" in slow.refused["X_USER_ACCESS_TOKEN"]


def test_the_helper_gets_the_name_as_an_argument_and_no_shell(tmp_path):
    seen = {}

    def run(argv, **kwargs):
        seen.update(argv=argv, kwargs=kwargs)
        return subprocess.CompletedProcess(argv, 0, stdout="value\n", stderr="")

    env = tokens.environment({"X_USER_ACCESS_TOKEN"}, base={tokens.HELPER_ENV: "afg-token --quiet"}, run=run)
    assert env.get("X_USER_ACCESS_TOKEN") == "value"
    assert seen["argv"] == ["afg-token", "--quiet", "X_USER_ACCESS_TOKEN"]
    assert seen["kwargs"]["stdin"] is subprocess.DEVNULL and "shell" not in seen["kwargs"]


def test_channels_shows_what_the_helper_supplied_and_never_the_value(tmp_path, monkeypatch, capsys):
    for name in upload.TOKEN_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(tokens.HELPER_ENV, script(tmp_path, PRINTS))
    assert cli.main(["channels"]) == 0
    text = capsys.readouterr().out
    rows = {row["platform"]: row for row in json.loads(text)}
    assert SECRET not in text
    assert rows["youtube"]["ready"] and rows["youtube"]["from_token_helper"] == ["YOUTUBE_ACCESS_TOKEN"]
    assert not rows["x"]["ready"] and rows["x"]["missing"] == ["X_USER_ACCESS_TOKEN"]
    assert "not connected: X_USER_ACCESS_TOKEN" in rows["x"]["token_helper"]["X_USER_ACCESS_TOKEN"]
    assert "from_token_helper" not in rows["x"]


def test_a_dry_run_reports_the_helper_token_as_present_without_printing_it(tmp_path, monkeypatch):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"\x00" * 64)
    monkeypatch.delenv("VIMEO_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv(tokens.HELPER_ENV, script(tmp_path, f"print({SECRET!r})"))
    deps = upload.Deps()
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = upload.run_upload(parse("api", "--platform", "vimeo", "--file", str(video), "--kind", "video",
                                       "--title", "T", "--privacy", "nobody"), deps)
    result = json.loads(buffer.getvalue())
    assert (code, result["code"], result.get("token_env_present")) == (0, "dry_run", True), result
    assert SECRET not in buffer.getvalue() and calls(tmp_path) == ["VIMEO_ACCESS_TOKEN"]


def test_posts_of_the_gateway_import_into_the_ledger(tmp_path, monkeypatch):
    """The gateway's ``/v1/ledger`` documents, as ``afg-token --ledger`` writes them."""
    monkeypatch.setenv(ledger.STATE_ENV, str(tmp_path / "state"))
    document = {"kind": "afg-posts", "schema_version": 1, "post": "p1", "published_at": "2026-12-27T15:00:00.000Z",
                "platforms": {
                    "youtube": {"status": "published", "url": "https://youtu.be/dQw4w9WgXcQ",
                                "video": {"sha256": "a" * 64, "bytes": 5, "name": "clip.mp4"}},
                    "x": {"status": "published", "url": "https://x.com/i/status/2127166566772990138",
                          "video": {"sha256": "a" * 64, "bytes": 5, "name": "clip.mp4"}}}}
    path = tmp_path / "afg-p1.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    book = ledger.Ledger()
    assert ledger.import_evidence(book, [path]) == {"found": 2, "added": 2, "unchanged": 0}
    entries = {entry["platform"]: entry for entry in book.entries().values()}
    assert entries["youtube"]["remote_id"] == "dQw4w9WgXcQ" and entries["x"]["remote_id"] == "2127166566772990138"
    assert all(entry["state"] == "published" and entry["sha256"] == "a" * 64 for entry in entries.values())
