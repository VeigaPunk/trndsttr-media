"""Offline tests for ``media upload``: local loopback servers and fake runners only.

Nothing here contacts Vimeo, a real WebBridge daemon, a browser or a device, and
nothing here counts as a platform upload.
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
import threading
from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from trndsttr_media import media, platforms, upload

TOKEN = "tok-SECRET-123"


def parse(*argv: str) -> argparse.Namespace:
    root = argparse.ArgumentParser(prog="media")
    upload.add_parser(root.add_subparsers(dest="command"))
    return root.parse_args(["upload", *argv])


def run(deps: upload.Deps, *argv: str) -> tuple[int, dict]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = upload.run_upload(parse(*argv), deps)
    out = buf.getvalue()
    assert TOKEN not in out
    return code, json.loads(out)


@pytest.fixture
def video(tmp_path):
    path = tmp_path / "clip one.mp4"
    path.write_bytes(bytes(range(256)) * 9000)  # 2_304_000 bytes: several 1 MiB stream blocks
    return path


@contextmanager
def serve(handler_cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


# ----------------------------------------------------------------------------- Vimeo

def fake_vimeo(scope="public private upload edit", drop_first_patch=False, short_offset=False,
               create_status=200, create_body=None):
    state = {"requests": [], "received": b"", "patches": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _reply(self, status, body=None, headers=None):
            data = json.dumps(body).encode() if body is not None else b""
            self.send_response(status)
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _record(self, body=b""):
            state["requests"].append({"method": self.command, "path": self.path,
                                      "headers": dict(self.headers), "body_len": len(body)})

        def do_GET(self):
            self._record()
            if self.path == "/oauth/verify":
                return self._reply(200, {"scope": scope})
            if self.path.startswith("/videos/42?fields="):
                return self._reply(200, {"uri": "/videos/42", "status": "transcoding",
                                         "upload": {"status": "complete"},
                                         "transcode": {"status": "in_progress"}})
            self._reply(404, {"error": "nope"})

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            self._record(body)
            state["create_body"] = json.loads(body)
            if create_status != 200:
                return self._reply(create_status, create_body)
            host = self.headers["Host"]
            self._reply(200, create_body or {"uri": "/videos/42", "upload": {
                "approach": "tus", "upload_link": f"http://{host}/tus/abc?sig=capability"}})

        def do_PATCH(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            self._record(body)
            state["patches"] += 1
            if drop_first_patch and state["patches"] == 1:
                state["received"] = body[: len(body) // 2]
                self.close_connection = True
                self.connection.shutdown(2)
                return
            assert int(self.headers["Upload-Offset"]) == len(state["received"])
            state["received"] += body
            offset = len(state["received"]) - (1 if short_offset else 0)
            self._reply(204, headers={"Upload-Offset": str(offset), "Tus-Resumable": "1.0.0"})

        def do_HEAD(self):
            self._record()
            self._reply(200, headers={"Upload-Offset": str(len(state["received"])),
                                      "Upload-Length": str(state.get("create_body", {})
                                                           .get("upload", {}).get("size", 0))})

    return Handler, state


def vimeo_deps(base):
    return upload.Deps(env={"VIMEO_ACCESS_TOKEN": TOKEN}, vimeo_api_base=base,
                       vimeo_allow_loopback_http=True)


def test_api_dry_run_sends_nothing(video):
    def refuse(*a):
        raise AssertionError("dry run opened a connection")

    deps = upload.Deps(env={"VIMEO_ACCESS_TOKEN": TOKEN}, vimeo_connect=refuse)
    code, out = run(deps, "api", "--platform", "vimeo", "--file", str(video), "--title", "T",
                    "--privacy", "nobody")
    assert code == 0 and out["code"] == "dry_run" and out["token_env_present"] is True
    assert [r["method"] for r in out["requests"]] == ["GET", "POST", "PATCH", "HEAD"]
    assert out["requests"][1]["body"]["upload"] == {"approach": "tus", "size": video.stat().st_size}


def test_api_execute_streams_whole_file_and_verifies_offset(video):
    handler, state = fake_vimeo()
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "unlisted", "--check-status", "--execute", "--yes")
    assert code == 0 and out["code"] == "transfer_verified", out
    assert state["received"] == video.read_bytes()
    assert out["video_uri"] == "/videos/42" and out["publication"] == "not_asserted"
    assert out["native_status"]["transcode_status"] == "in_progress"
    assert state["create_body"] == {"upload": {"approach": "tus", "size": video.stat().st_size},
                                    "name": "T", "privacy": {"view": "unlisted"}}
    patch = next(r for r in state["requests"] if r["method"] == "PATCH")
    assert patch["headers"]["Tus-Resumable"] == "1.0.0"
    assert patch["headers"]["Content-Type"] == "application/offset+octet-stream"
    assert "Authorization" not in patch["headers"]
    assert all("capability" not in json.dumps(r) for r in out["requests"])


def test_api_resumes_once_from_server_offset(video):
    handler, state = fake_vimeo(drop_first_patch=True)
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "nobody", "--execute", "--yes")
    assert code == 0 and out["transfer"]["resumed"] is True, out
    assert state["received"] == video.read_bytes()
    patches = [r for r in state["requests"] if r["method"] == "PATCH"]
    assert [int(p["headers"]["Upload-Offset"]) for p in patches] == [0, video.stat().st_size // 2]


def test_api_short_offset_is_not_success(video):
    handler, _ = fake_vimeo(short_offset=True)
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "nobody", "--execute", "--yes")
    assert code == 1 and out["code"] == "transfer_incomplete"
    assert out["placeholder_uri"] == "/videos/42"


def test_api_absent_scope_field_warns_but_proceeds(video):
    handler, _ = fake_vimeo(scope=None)
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "nobody", "--execute", "--yes")
    assert code == 0 and out["granted_scopes"] is None and "scope" in out["warnings"][0]


def test_api_missing_scope_stops_before_create(video):
    handler, state = fake_vimeo(scope="public private")
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "nobody", "--execute", "--yes")
    assert code == 3 and out["code"] == "insufficient_scope"
    assert out["required_scopes"] == ["upload", "edit"]
    assert [r["method"] for r in state["requests"]] == ["GET"]


def test_api_quota_error_is_sanitized(video):
    handler, _ = fake_vimeo(create_status=403, create_body={
        "developer_message": "Basic users have limited disk space", "error_code": 4102, "x": "drop"})
    with serve(handler) as base:
        code, out = run(vimeo_deps(base), "api", "--platform", "vimeo", "--file", str(video),
                        "--title", "T", "--privacy", "nobody", "--execute", "--yes")
    assert code == 3 and out["code"] == "quota_exceeded" and out["error_code"] == 4102
    assert "x" not in out and "headers" not in json.dumps(out)


@pytest.mark.parametrize("argv, message", [
    (("--execute",), "--yes"),
    (("--execute", "--yes"), "--privacy"),
    (("--privacy", "password", "--execute", "--yes"), "password"),
])
def test_api_live_gates(video, argv, message):
    code, out = run(upload.Deps(env={}), "api", "--platform", "vimeo", "--file", str(video), "--title", "T", *argv)
    assert code == 2 and out["code"] == "invalid_arguments" and message in out["message"]


def test_api_metadata_rejects_undocumented_keys(video, tmp_path):
    meta = tmp_path / "m.json"
    meta.write_text(json.dumps({"name": "N", "privacy": {"view": "nobody"}, "content_rating": ["safe"]}))
    code, out = run(upload.Deps(env={}), "api", "--platform", "vimeo", "--file", str(video),
                    "--metadata-json", str(meta))
    assert code == 2 and "content_rating" in out["message"]


@pytest.mark.parametrize("platform", ["youtube", "tiktok", "x", "pornhub"])
def test_api_other_platforms_unavailable(video, platform):
    code, out = run(upload.Deps(env={}), "api", "--platform", platform, "--file", str(video))
    assert code == 3 and out["code"] == "unavailable" and out["evidence"] == "unavailable"


def test_file_uri_rejected():
    code, out = run(upload.Deps(env={}), "api", "--platform", "vimeo", "--file", "file:///etc/hosts", "--title", "T")
    assert code == 2 and "URI" in out["message"]


# ----------------------------------------------------------------------------- WebBridge

def fake_daemon(page_url="https://vimeo.com/upload", inputs=1, has_tab=False):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, obj):
            data = json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send({"running": True, "extension_connected": True, "version": "v2.0.36", "port": 10086})

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(req)
            action, args = req["action"], req["args"]
            if action == "list_tabs":
                return self._send({"ok": True, "data": {"success": True, "tabs": [
                    {"tabId": 1, "url": "https://studio.youtube.com/channel/x?token=1", "borrowed": False}]}})
            if action == "find_tab":
                if has_tab:
                    return self._send({"ok": True, "data": {"success": True, "url": page_url, "borrowed": False}})
                return self._send({"ok": False, "error": {"code": "extension_error", "message": "no tab matching"}})
            if action == "navigate":
                return self._send({"ok": True, "data": {"success": True, "url": page_url, "tabId": 7}})
            if action == "snapshot":
                return self._send({"ok": True, "data": {"url": page_url, "title": "Upload", "tree": []}})
            if action == "evaluate":
                code = args["code"]
                if "map(e => ({id" in code:
                    value = [{"id": f"file-{i}", "name": None, "accept": "video/*", "multiple": True}
                             for i in range(inputs)]
                elif ".length" in code:
                    value = 1 if "#pick" in code else 0
                else:
                    value = [{"name": "clip one.mp4", "size": 2304000}]
                return self._send({"ok": True, "data": {"type": "object", "value": value}})
            if action == "upload":
                return self._send({"ok": True, "data": {"success": True, "fileCount": len(args["files"])}})
            self._send({"ok": False, "error": {"code": "tool_error", "message": "unexpected"}})

    return Handler, calls


def wb_run(base, *argv):
    return run(upload.Deps(env={}), "webbridge", *argv, "--daemon-url", base)


def test_webbridge_status_is_read_only_and_hides_urls():
    handler, calls = fake_daemon()
    with serve(handler) as base:
        code, out = wb_run(base, "status", "--platform", "youtube")
    assert code == 0 and out["code"] == "ready" and out["navigation"] == "none"
    assert out["session_tabs"] == [{"host": "studio.youtube.com", "borrowed": False}]
    assert [c["action"] for c in calls] == ["list_tabs"]
    assert {c["session"] for c in calls} == {"trndsttr-media"}


def test_webbridge_attach_dry_run_contacts_nothing(video):
    handler, calls = fake_daemon()
    with serve(handler) as base:
        code, out = wb_run(base, "attach", "--platform", "vimeo", "--file", str(video))
    assert code == 0 and out["code"] == "dry_run" and calls == []


def test_webbridge_attach_single_input(video):
    handler, calls = fake_daemon(inputs=1)
    with serve(handler) as base:
        code, out = wb_run(base, "attach", "--platform", "vimeo", "--file", str(video), "--execute", "--yes")
    assert code == 0 and out["code"] == "attached", out
    assert out["publication"] == "not_asserted" and out["input_holds_file"] is True
    actions = [c["action"] for c in calls]
    assert actions[:3] == ["find_tab", "navigate", "snapshot"]
    nav = calls[1]["args"]
    assert nav["newTab"] is True and nav["url"] == "https://vimeo.com/upload"
    upload_call = next(c for c in calls if c["action"] == "upload")
    assert upload_call["args"] == {"selector": "input[type=file]", "files": [str(video.resolve())]}
    assert not {"click", "mouse_click", "fill", "send_keys"} & set(actions)


@pytest.mark.parametrize("inputs, selector, code_", [(0, None, "selector_required"),
                                                     (2, None, "selector_required"),
                                                     (2, "#missing", "selector_required"),
                                                     (2, "#pick", "attached")])
def test_webbridge_selector_rules(video, inputs, selector, code_):
    handler, calls = fake_daemon(inputs=inputs, has_tab=True)
    extra = ("--selector", selector) if selector else ()
    with serve(handler) as base:
        code, out = wb_run(base, "attach", "--platform", "vimeo", "--file", str(video), *extra, "--execute", "--yes")
    assert code == {"attached": 0}.get(code_, 3)
    assert out["code"] == code_
    assert ("upload" in [c["action"] for c in calls]) == (code_ == "attached")
    assert "navigate" not in [c["action"] for c in calls]


def test_webbridge_login_redirect_stops(video):
    handler, _ = fake_daemon(page_url="https://accounts.google.com/signin?continue=secret")
    with serve(handler) as base:
        code, out = wb_run(base, "inspect", "--platform", "youtube")
    assert code == 3 and out["code"] == "operator_required"
    assert out["page"]["host"] == "accounts.google.com" and "secret" not in json.dumps(out)


def test_entry_url_rules(video):
    code, out = wb_run("http://127.0.0.1:9", "inspect", "--platform", "pornhub")
    assert code == 3 and out["code"] == "operator_required"
    code, out = wb_run("http://127.0.0.1:9", "inspect", "--platform", "vimeo", "--entry-url", "https://evil.example/upload")
    assert code == 2


def test_webbridge_unreachable_daemon():
    code, out = wb_run("http://127.0.0.1:9", "status", "--platform", "vimeo")
    assert code == 3 and out["code"] == "unavailable"


# ----------------------------------------------------------------------------- fake CLIs

class FakeRunner:
    def __init__(self, table):
        self.table, self.calls = table, []

    def __call__(self, argv, timeout):
        argv = list(argv)
        self.calls.append(argv)
        for key, (rc, stdout) in self.table.items():
            if key in " ".join(argv):
                return subprocess.CompletedProcess(argv, rc, stdout, "")
        return subprocess.CompletedProcess(argv, 0, "", "")


def ab_json(data):
    return 0, json.dumps({"success": True, "data": data, "error": None})


def test_agent_browser_attach(video):
    runner = FakeRunner({
        " open ": ab_json({"url": "https://vimeo.com/video-uploader", "title": "Upload"}),
        " get count ": ab_json({"count": 1}),
        " upload ": ab_json({}),
    })
    code, out = run(upload.Deps(runner=runner), "agent-browser", "attach", "--platform", "vimeo",
                    "--file", str(video), "--agent-browser", sys.executable,
                    "--executable-path", "/usr/bin/chromium", "--execute", "--yes")
    assert code == 0 and out["code"] == "attached", out
    up = runner.calls[-1]
    assert up[:4] == [sys.executable, "--session", "trndsttr-media-vimeo", "--json"]
    assert up[-3:] == ["upload", "input[type=file]", str(video.resolve())]
    flat = " ".join(" ".join(c) for c in runner.calls)
    assert "--profile" not in flat and "--auto-connect" not in flat and "--cdp" not in flat


def test_agent_browser_missing_binary(video):
    code, out = run(upload.Deps(runner=FakeRunner({})), "agent-browser", "inspect", "--platform", "vimeo",
                    "--agent-browser", "definitely-not-installed-ab")
    assert code == 3 and out["code"] == "unavailable"


DEVICES = "List of devices attached\nemulator-5590\tdevice\n"
TARGETS = ("2 activities found:\n  Activity #0:\n    com.google.android.youtube/.UploadActivity\n"
           "  Activity #1:\n    com.google.android.gms/.nearby.sharing.send.SendActivity\n")


def droid_run(runner, *argv):
    return run(upload.Deps(runner=runner, sleep=lambda s: None), "android", *argv, "--adb", sys.executable)


def test_android_ambiguous_device():
    runner = FakeRunner({" devices": (0, DEVICES + "emulator-5592\tdevice\n")})
    code, out = droid_run(runner, "status")
    assert code == 3 and out["code"] == "operator_required" and len(out["devices"]) == 2


def test_android_no_send_handler_pushes_nothing(video):
    runner = FakeRunner({" devices": (0, DEVICES), "pm path": (0, "package:/product/app/YouTube.apk\n"),
                         "query-activities": (0, "1 activities found:\n    com.google.android.gms/.Send\n")})
    code, out = droid_run(runner, "share", "--file", str(video), "--execute", "--yes")
    assert code == 3 and out["code"] == "unavailable"
    assert not any("push" in c for c in runner.calls)


def test_android_share_uses_content_uri(video):
    size = str(video.stat().st_size)
    runner = FakeRunner({" devices": (0, DEVICES), "pm path": (0, "package:/x.apk\n"),
                         "query-activities": (0, TARGETS), "stat -c": (0, size + "\n"),
                         "content query": (0, "Row: 0 _id=77\n"),
                         "am start": (0, "Starting: Intent { act=android.intent.action.SEND }\nStatus: ok\n")})
    code, out = droid_run(runner, "share", "--file", str(video), "--execute", "--yes")
    assert code == 0 and out["code"] == "share_started", out
    assert out["content_uri"] == "content://media/external/video/media/77"
    assert out["remote_path"].endswith("/clip_one.mp4") and out["publication"] == "not_asserted"
    push = next(c for c in runner.calls if "push" in c)
    assert push[-2:] == [str(video.resolve()), "/sdcard/Download/trndsttr-media/clip_one.mp4"]
    start = next(c for c in runner.calls if "am start" in c[-1])
    assert "file://" not in start[-1] and "-p com.google.android.youtube" in start[-1]


def test_android_share_dry_run(video):
    runner = FakeRunner({" devices": (0, DEVICES), "pm path": (0, "package:/x.apk\n"), "query-activities": (0, TARGETS)})
    code, out = droid_run(runner, "share", "--file", str(video))
    assert code == 0 and out["code"] == "dry_run"
    assert not any("push" in c or "am start" in c[-1] for c in runner.calls)

# ----------------------------------------------------------------------------- synthetic-media disclosure

PLANNED = {"youtube": {"status": {"containsSyntheticMedia": True}},
           "tiktok": {"post_info": {"is_aigc": True}},
           "x": {"made_with_ai": True}}
TRANSPORTS = ("api", "webbridge", "agent-browser", "android")
RESULT_CODES = {"api": "transfer_verified", "webbridge": "attached", "agent-browser": "attached",
                "android": "share_started"}
PLAN_CASES = ([(t, "vimeo", s) for t in TRANSPORTS for s in ("web", "none")]
              + [(t, "youtube", "api") for t in ("webbridge", "agent-browser", "android")])


def declared_metadata(tmp_path, platform, surface=None):
    """Real media metadata; TOKEN is arbitrary input noise that must not be echoed."""
    profile = platforms.load_platform(platform)
    if surface == "none":
        profile["generation"]["disclosure"].update(surface="none", field=None, value=None, evidence="unavailable")
    manifest = {"schema_version": 1, "kind": "video", "role": "clip", "platform": platform,
                "provider": "amr", "model": TOKEN, "synthetic": True,
                "output": {"name": "clip.mp4", "sha256": "ab" * 32, "bytes": 123}}
    data = media.build_metadata({"streams": [], "format": {"duration": 1.0}}, profile,
                                input_name="clip.mp4", title="Generated clip",
                                description=TOKEN, generated=[manifest])
    data["synthetic_media"]["operator_required"] = TOKEN
    path = tmp_path / f"declared-{platform}-{surface or 'native'}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@contextmanager
def transport_case(name, video, platform):
    if name == "api":
        handler, state = fake_vimeo()
        with serve(handler) as base:
            yield (vimeo_deps(base),
                   ("api", "--platform", "vimeo", "--file", str(video),
                    "--title", "T", "--privacy", "nobody"), state["requests"])
            if "create_body" in state:
                body = state["create_body"]
                assert body == {"upload": {"approach": "tus", "size": video.stat().st_size},
                                "name": "T", "privacy": {"view": "nobody"}}
                assert TOKEN not in json.dumps(body)
    elif name == "webbridge":
        handler, calls = fake_daemon(page_url=upload.ENTRY_URLS[platform], inputs=1)
        with serve(handler) as base:
            yield (upload.Deps(env={}),
                   ("webbridge", "attach", "--platform", platform, "--file", str(video),
                    "--daemon-url", base), calls)
    elif name == "agent-browser":
        runner = FakeRunner({" open ": ab_json({"url": upload.ENTRY_URLS[platform], "title": "Upload"}),
                             " get count ": ab_json({"count": 1}), " upload ": ab_json({})})
        yield (upload.Deps(runner=runner),
               ("agent-browser", "attach", "--platform", platform, "--file", str(video),
                "--agent-browser", sys.executable, "--executable-path", "/usr/bin/chromium"), runner.calls)
    else:
        runner = FakeRunner({
            " devices": (0, DEVICES), "pm path": (0, "package:/x.apk\n"),
            "query-activities": (0, TARGETS), "stat -c": (0, str(video.stat().st_size) + "\n"),
            "content query": (0, "Row: 0 _id=77\n"),
            "am start": (0, "Starting: Intent { act=android.intent.action.SEND }\nStatus: ok\n")})
        extra = () if platform == "youtube" else ("--any-app",)
        yield (upload.Deps(runner=runner, sleep=lambda s: None),
               ("android", "share", "--file", str(video), *extra, "--adb", sys.executable), runner.calls)


@pytest.mark.parametrize("transport, platform, surface", PLAN_CASES)
def test_disclosure_plan_refusal_and_ack(video, tmp_path, transport, platform, surface):
    meta = declared_metadata(tmp_path, platform, surface)
    with transport_case(transport, video, platform) as (deps, argv, calls):
        base = (*argv, "--metadata-file", str(meta))
        # Refusal first: an Android dry run reads the device, so no action may precede the gate.
        code, out = run(deps, *base, "--execute", "--yes")
        assert code == 3 and out["code"] == "disclosure_unacknowledged" and calls == []
        code, dry = run(deps, *base)
        assert code == 0 and dry["code"] == "dry_run"
        dry_plan = dry["synthetic_media"]
        assert dry_plan["acknowledged"] is False and dry_plan["operator_step"].strip()
        code, out = run(deps, *base, "--execute", "--ack-disclosure")
        assert code == 2 and out["code"] == "invalid_arguments"  # --yes is still required
        code, out = run(deps, *base, "--execute", "--yes", "--ack-disclosure")
        assert code == 0 and out["code"] == RESULT_CODES[transport]
        plan = out["synthetic_media"]
        assert plan["acknowledged"] is True and plan["evidence"] == "operator_required"
        assert plan["platform"] == platform and plan["surface"] == surface
        assert plan["operator_step"] == dry_plan["operator_step"]
        assert dry_plan.get("planned_api_payload") == PLANNED.get(platform)
        if platform == "youtube":
            assert dry_plan["control_evidence"] == "documented" and all(
                p in dry_plan["operator_step"] for p in ("Altered or synthetic content", "AI use", "Yes"))
        if surface == "none":
            assert dry_plan["field"] is None and dry_plan["value"] is None
            assert "description or caption" in dry_plan["operator_step"]
        else:
            assert dry_plan["field"] in dry_plan["operator_step"]
        if transport == "webbridge":
            actions = [c["action"] for c in calls]
            assert "upload" in actions and not {"click", "mouse_click", "fill", "send_keys"} & set(actions)
        if transport == "agent-browser":
            assert not any("click" in c for c in calls)


@pytest.mark.parametrize("platform, payload", PLANNED.items())
def test_native_api_declaration_is_planned_not_sent(video, tmp_path, platform, payload):
    meta = declared_metadata(tmp_path, platform)
    argv = ("api", "--platform", platform, "--file", str(video), "--metadata-file", str(meta), "--execute", "--yes")
    deps = upload.Deps(env={})
    code, out = run(deps, *argv)
    assert code == 3 and out["code"] == "disclosure_unacknowledged"
    code, out = run(deps, *argv, "--ack-disclosure")
    assert code == 3 and out["code"] == "unavailable" and out["evidence"] == "unavailable"
    plan = out["synthetic_media"]
    assert plan["acknowledged"] is True and plan["planned_api_payload"] == payload
    assert "video_uri" not in out
    if platform == "youtube":
        assert plan["control_evidence"] == "documented"


@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize("section", ["missing", "null", "false"])
def test_no_declaration_needs_no_ack(video, tmp_path, transport, section):
    platform = "vimeo" if transport == "api" else "youtube"
    data = {"kind": "media-metadata", "platform": platform}
    if section == "null":
        data["synthetic_media"] = None
    elif section == "false":
        data["synthetic_media"] = {"declared": False}
    meta = tmp_path / f"{section}.json"
    meta.write_text(json.dumps(data), encoding="utf-8")
    with transport_case(transport, video, platform) as (deps, argv, calls):
        code, out = run(deps, *argv, "--metadata-file", str(meta), "--execute", "--yes")
        assert code == 0 and out["code"] == RESULT_CODES[transport]
        assert "synthetic_media" not in out and calls


@pytest.mark.parametrize("invalid", ["{not json", "[]", {"kind": "other"}, {"platform": "youtube"},
                                     {"declared": "true"}, {"field": TOKEN}, {"value": False}, {"value": 1}])
def test_metadata_file_rejects_bad_declaration(video, tmp_path, invalid):
    path = tmp_path / "bad.json"
    if isinstance(invalid, dict):
        section = {"declared": True, "surface": "web", "field": "Includes AI-generated content that appears real",
                   "value": True}
        doc = {"platform": "vimeo", "synthetic_media": section}
        if "kind" in invalid or "platform" in invalid:
            doc.update(invalid)
        else:
            section.update(invalid)
        invalid = json.dumps(doc)
    path.write_text(invalid, encoding="utf-8")
    with transport_case("api", video, "vimeo") as (deps, argv, calls):
        code, out = run(deps, *argv, "--metadata-file", str(path), "--execute", "--yes", "--ack-disclosure")
        assert code == 2 and out["code"] == "invalid_arguments" and calls == []
