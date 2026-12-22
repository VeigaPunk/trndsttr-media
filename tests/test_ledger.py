"""The publish ledger: repeated, interrupted and concurrent live steps never duplicate an upload."""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest

from test_upload import (DEVICES, TARGETS, TOKEN, FakeRunner, fake_daemon, fake_vimeo, run, serve, video,  # noqa: F401
                         vimeo_deps)
from trndsttr_media import cli, ledger, upload
from trndsttr_media.clients import youtube
from trndsttr_media.clients.common import UploadError

LIVE = ("--execute", "--yes")
EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"


def vimeo_argv(path, *extra):
    return ("api", "--platform", "vimeo", "--file", str(path), "--title", "T", "--privacy", "nobody", *extra)


def youtube_argv(path, *extra):
    return ("api", "--platform", "youtube", "--file", str(path), "--title", "T", "--synthetic-media", "false",
            *extra)


def methods(state):
    return [request["method"] for request in state["requests"]]


def only_entry():
    (entry,) = ledger.Ledger().entries().values()
    return entry


# ----------------------------------------------------------------------------- Vimeo

def test_vimeo_second_run_sends_nothing(video):
    handler, state = fake_vimeo()
    with serve(handler) as base:
        code, first = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
        assert code == 0 and first["code"] == "transfer_verified"
        sent = len(state["requests"])
        code, second = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 0 and second["code"] == "already_uploaded"
    assert second["url"] == "https://vimeo.com/42" and len(state["requests"]) == sent


def test_a_renamed_copy_is_the_same_upload_and_an_account_is_not(video, tmp_path):
    copy = tmp_path / "renamed.mp4"
    copy.write_bytes(video.read_bytes())
    handler, state = fake_vimeo()
    with serve(handler) as base:
        run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
        assert run(vimeo_deps(base), *vimeo_argv(copy, *LIVE))[1]["code"] == "already_uploaded"
        state["received"] = b""
        code, other = run(vimeo_deps(base), *vimeo_argv(copy, "--account", "second", *LIVE))
        assert code == 0 and other["code"] == "transfer_verified"
        state["received"] = b""
        assert run(vimeo_deps(base), *vimeo_argv(video, "--again", *LIVE))[1]["code"] == "transfer_verified"
    assert methods(state).count("POST") == 3


def test_vimeo_interrupted_upload_continues_in_the_same_placeholder(video, monkeypatch):
    handler, state = fake_vimeo()
    original = handler.do_PATCH

    def die_halfway(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        state["received"] += body[: len(body) // 2]
        self.close_connection = True
        self.connection.shutdown(2)

    with serve(handler) as base:
        handler.do_PATCH = die_halfway
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
        assert code == 1 and out["code"] == "network_error" and out["placeholder_uri"] == "/videos/42"
        assert only_entry()["state"] == "partial"
        stored = len(state["received"])
        assert 0 < stored < video.stat().st_size

        handler.do_PATCH = original
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 0 and out["code"] == "transfer_verified" and out["transfer"]["resumed"] is True
    assert state["received"] == video.read_bytes() and methods(state).count("POST") == 1
    assert state["requests"][-2]["headers"]["Upload-Offset"] == str(stored)


def test_vimeo_unanswered_create_stops_until_the_operator_decides(video):
    handler, state = fake_vimeo()

    def vanish(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self._record()
        self.close_connection = True
        self.connection.shutdown(2)

    handler.do_POST = vanish
    with serve(handler) as base:
        assert run(vimeo_deps(base), *vimeo_argv(video, *LIVE))[1]["code"] == "network_error"
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 3 and out["code"] == "reconcile_required" and methods(state).count("POST") == 1


def test_vimeo_definite_refusal_leaves_no_entry(video):
    handler, _ = fake_vimeo(create_status=403, create_body={"error": "quota", "error_code": 4104})
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 3 and out["code"] == "quota_exceeded" and ledger.Ledger().entries() == {}


def test_vimeo_dead_upload_link_asks_for_reconciliation(video):
    handler, state = fake_vimeo()
    with serve(handler) as base:
        book = ledger.Ledger()
        with book.attempt("vimeo", "default", video, video.stat().st_size, "api") as attempt:
            attempt.save("partial", remote_id="/videos/42", resume={"link": f"{base}/tus/gone"})
        handler.do_HEAD = lambda self: self._reply(404)
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 3 and out["code"] == "reconcile_required" and "POST" not in methods(state)


# ----------------------------------------------------------------------------- YouTube

def youtube_server(monkeypatch, base):
    from test_youtube import point_at
    point_at(monkeypatch, base)
    return upload.Deps(env={"YOUTUBE_ACCESS_TOKEN": TOKEN})


def resumable_youtube(fail_after=None, lose_reply=False, expired=False):
    """A resumable endpoint that answers status queries; it can drop a chunk or the final reply."""
    from test_youtube import VIDEO_ID, fake_youtube
    handler, state = fake_youtube()
    state.update(puts=0, armed=True)
    original = handler.do_PUT

    def do_PUT(self):
        if self.headers["Content-Range"].startswith("bytes */"):
            self._record()
            if expired:
                return self._reply(404)
            if state["total"] is not None and len(state["received"]) == state["total"]:
                return self._reply(201, {"id": VIDEO_ID, "status": {"uploadStatus": "uploaded"}})
            stored = len(state["received"])
            return self._reply(308, headers={"Range": f"bytes=0-{stored - 1}"} if stored else {})
        state["puts"] += 1
        if state["armed"] and state["puts"] == fail_after:
            state["armed"] = False
            if lose_reply:
                self._reply = lambda *a, **k: None
                original(self)
            self.close_connection = True
            self.connection.shutdown(2)
            return
        original(self)

    handler.do_PUT = do_PUT
    return handler, state


@pytest.mark.parametrize("lose_reply", [False, True], ids=["dropped-chunk", "lost-final-reply"])
def test_youtube_interruption_never_creates_a_second_video(monkeypatch, video, lose_reply):
    monkeypatch.setattr(youtube, "CHUNK", 1024 * 1024)
    handler, state = resumable_youtube(fail_after=3 if lose_reply else 2, lose_reply=lose_reply)
    with serve(handler) as base:
        deps = youtube_server(monkeypatch, base)
        code, out = run(deps, *youtube_argv(video, *LIVE))
        assert code == 3 and out["code"] == "unavailable" and only_entry()["state"] == "partial"
        code, out = run(deps, *youtube_argv(video, *LIVE))
        assert code == 0 and out["code"] == "upload_accepted"
        assert run(deps, *youtube_argv(video, *LIVE))[1]["code"] == "already_uploaded"
    assert bytes(state["received"]) == video.read_bytes()
    assert methods(state).count("POST") == 1 and only_entry()["state"] == "uploaded"


def test_youtube_expired_session_stops(monkeypatch, video):
    monkeypatch.setattr(youtube, "CHUNK", 1024 * 1024)
    handler, state = resumable_youtube(fail_after=1, expired=True)
    with serve(handler) as base:
        deps = youtube_server(monkeypatch, base)
        run(deps, *youtube_argv(video, *LIVE))
        code, out = run(deps, *youtube_argv(video, *LIVE))
    assert code == 3 and out["code"] == "reconcile_required" and methods(state).count("POST") == 1


def test_youtube_resume_reports_metadata_it_cannot_change(monkeypatch, video):
    monkeypatch.setattr(youtube, "CHUNK", 1024 * 1024)
    handler, _ = resumable_youtube(fail_after=1)
    with serve(handler) as base:
        deps = youtube_server(monkeypatch, base)
        run(deps, *youtube_argv(video, *LIVE))
        code, out = run(deps, *youtube_argv(video, "--privacy", "unlisted", *LIVE))
    assert code == 0 and "different metadata" in out["warnings"][0]


# ----------------------------------------------------------------------------- handoffs

def test_browser_handoff_is_not_repeated_until_recorded(video):
    handler, calls = fake_daemon(page_url=upload.ENTRY_URLS["x"], inputs=1)
    argv = ("webbridge", "attach", "--platform", "x", "--file", str(video))
    with serve(handler) as base:
        argv += ("--daemon-url", base)
        assert run(upload.Deps(), *argv, *LIVE)[1]["code"] == "attached"
        seen = len(calls)
        code, out = run(upload.Deps(), *argv, *LIVE)
        assert code == 3 and out["code"] == "already_handed_off" and len(calls) == seen
        ledger.record(ledger.Ledger(), "x", "default", video, "https://x.com/someone/status/2133701454997413942")
        code, out = run(upload.Deps(), *argv, *LIVE)
    assert code == 0 and out["code"] == "already_uploaded" and out["url"].endswith("2133701454997413942")


def test_dry_run_shows_the_entry_without_its_resume_link(video):
    with ledger.Ledger().attempt("vimeo", "default", video, video.stat().st_size, "api") as attempt:
        attempt.save("partial", remote_id="/videos/42", resume={"link": f"https://vimeo.com/{TOKEN}"})
    code, out = run(upload.Deps(env={}), *vimeo_argv(video))  # run() fails if TOKEN is printed
    assert code == 0 and out["code"] == "dry_run"
    assert out["ledger"]["state"] == "partial" and out["ledger"]["resumable"] is True


# ----------------------------------------------------------------------------- the file itself

def test_parallel_process_is_turned_away(video):
    book = ledger.Ledger()
    size = video.stat().st_size
    with book.attempt("vimeo", "default", video, size, "api"):
        with pytest.raises(UploadError) as caught:
            with book.attempt("vimeo", "default", video, size, "api"):
                pass
    assert caught.value.code == "upload_in_progress"


def test_parallel_updates_all_survive():
    threads = [threading.Thread(target=ledger.Ledger().update, args=({f"k{i}": {"state": "uploaded"}},))
               for i in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(ledger.Ledger().entries()) == 12


@pytest.mark.parametrize("text", ["{", "[]", '{"schema_version": 9}', '{"schema_version": 1, "entries": [1]}'])
def test_unusable_ledger_stops_before_sending(video, isolated_ledger, text):
    (isolated_ledger / ledger.FILE_NAME).write_text(text)
    handler, state = fake_vimeo()
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), *vimeo_argv(video, *LIVE))
    assert code == 3 and out["code"] == "ledger_unavailable" and state["requests"] == []


def test_ledger_is_private(video, isolated_ledger):
    ledger.record(ledger.Ledger(), "vimeo", "default", video, "https://vimeo.com/7")
    assert (isolated_ledger / ledger.FILE_NAME).stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("platform, url, expected", [
    ("youtube", "https://youtu.be/RBD5lHL7S9M", "RBD5lHL7S9M"),
    ("youtube", "https://www.youtube.com/watch?v=RBD5lHL7S9M&t=3", "RBD5lHL7S9M"),
    ("youtube", "https://www.youtube.com/shorts/RBD5lHL7S9M", "RBD5lHL7S9M"),
    ("youtube", "https://www.youtube.com/@channel", None),
    ("youtube", "https://evil.example/watch?v=RBD5lHL7S9M", None),
    ("vimeo", "https://vimeo.com/1256037858", "1256037858"),
    ("tiktok", "https://www.tiktok.com/@a.b/video/772", "772"),
    ("x", "http://x.com/a/status/1", None),
    ("spotify", "https://open.spotify.com/episode/1", None),
])
def test_remote_id(platform, url, expected):
    assert ledger.remote_id(platform, url) == expected


def test_repo_evidence_seeds_the_ledger_once():
    paths = sorted(EVIDENCE.glob("*.json"))
    first = ledger.import_evidence(ledger.Ledger(), paths)
    second = ledger.import_evidence(ledger.Ledger(), paths)
    assert first["added"] >= 13 and second["added"] == 0
    found = {(entry["platform"], entry["remote_id"]) for entry in ledger.Ledger().entries().values()}
    assert {("youtube", "Pd6ME7fgB1I"), ("vimeo", "1256328712"), ("x", "2133406922275700815")} <= found
    assert not any(platform in ("pornhub", "spotify") for platform, _ in found)


def test_x_evidence_records_the_file_that_was_really_posted():
    entry = next(item for item in ledger.published_records(
        json.loads((EVIDENCE / "lunar-publish-2026-12-17.json").read_text())) if item["platform"] == "x")
    assert entry["name"] == "lunar-spellcast-x-720x1280.mp4" and entry["bytes"] == 315201712


def test_verify_only_trusts_clear_answers(tmp_path):
    book = ledger.Ledger()
    urls = {"youtube": "https://youtu.be/RBD5lHL7S9M", "vimeo": "https://vimeo.com/1", "x": "https://x.com/a/status/1",
            "tiktok": "https://www.tiktok.com/@a/video/1"}
    for name, url in urls.items():
        book.update({name: {"platform": name, "url": url, "state": "published"}})
    answers = {"www.youtube.com": 200, "vimeo.com": 404, "publish.x.com": 404, "www.tiktok.com": None}
    results = ledger.verify(book, fetch=lambda url: answers[url.split("/")[2]])
    assert {r["platform"]: r["reach"] for r in results} == {
        "youtube": "reachable", "vimeo": "unreachable", "x": "unknown", "tiktok": "unknown"}
    assert "reach" not in book.entries()["tiktok"] and book.entries()["vimeo"]["reach"] == "unreachable"


def test_cli_record_list_forget(video, capsys):
    base = ["--platform", "vimeo", "--file", str(video)]
    assert cli.main(["ledger", "record", *base, "--url", "https://vimeo.com/7"]) == 0
    assert cli.main(["ledger", "record", *base, "--url", "https://example.com/7"]) == 2
    capsys.readouterr()
    assert cli.main(["ledger", "list"]) == 0
    assert [entry["remote_id"] for entry in json.loads(capsys.readouterr().out)] == ["7"]
    assert cli.main(["ledger", "forget", *base]) == 0 and ledger.Ledger().entries() == {}


# ----------------------------------------------------------------------------- disclosure

def test_declared_synthetic_media_cannot_be_uploaded_as_false(monkeypatch, video, tmp_path):
    from test_upload import declared_metadata
    meta = str(declared_metadata(tmp_path, "youtube"))
    deps = upload.Deps(env={"YOUTUBE_ACCESS_TOKEN": TOKEN})
    code, out = run(deps, *youtube_argv(video, "--metadata-file", meta, "--ack-disclosure", *LIVE))
    assert code == 2 and "declares synthetic media" in out["message"]
    argv = ("api", "--platform", "youtube", "--file", str(video), "--title", "T", "--metadata-file", meta)
    code, out = run(deps, *argv, "--ack-disclosure")
    assert code == 0 and out["metadata"]["status"]["containsSyntheticMedia"] is True
