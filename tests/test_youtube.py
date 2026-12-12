"""Offline tests for the YouTube resumable upload client: loopback HTTP only.

Nothing here contacts googleapis.com and nothing here counts as an upload or a
publication; the fake server records what the client would send.
"""

from __future__ import annotations

import http.client
import json
import re
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from trndsttr_media.clients import youtube
from trndsttr_media.clients.common import MediaFile, UploadError, media_file

TOKEN = "ya29.SECRET-TOKEN-123"
VIDEO_ID = "vid-MUSIC-01"
SESSION_PATH = "/upload/session"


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


def fake_youtube(create_status=200, create_body=None, location=None,
                 put_status=200, put_body=None, accept_first=None,
                 poll_status=200, poll_body=None):
    state = {"requests": [], "received": bytearray(), "ranges": [], "create_body": None, "total": None}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *args):
            pass

        def _reply(self, status, body=None, headers=None):
            data = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD" and data:
                self.wfile.write(data)

        def _record(self, body=b""):
            item = {"method": self.command, "path": self.path,
                    "headers": {key.lower(): value for key, value in self.headers.items()},
                    "body": body}
            state["requests"].append(item)
            return item

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._record(body)
            if create_status >= 400:
                return self._reply(create_status,
                                   create_body or {"error": {"code": create_status, "message": "denied"}})
            state["create_body"] = json.loads(body)
            where = location if location is not None else (
                f"http://{self.headers['Host']}{SESSION_PATH}?upload_id=capability")
            headers = {"Location": where} if where else {}
            self._reply(create_status, {"kind": "youtube#video", "id": VIDEO_ID}, headers)

        def do_PUT(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._record(body)
            if put_status >= 400:
                return self._reply(put_status,
                                   put_body or {"error": {"code": put_status, "message": "denied"}})
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", self.headers.get("Content-Range", ""))
            if not match:
                return self._reply(400, {"error": {"message": "bad Content-Range"}})
            start, end, total = (int(match.group(index)) for index in (1, 2, 3))
            if state["total"] is None:
                state["total"] = total
            if (total != state["total"] or len(body) != end - start + 1
                    or start != len(state["received"])):
                return self._reply(400, {"error": {"message": "inconsistent chunk"}})
            first = not state["ranges"]
            chunk = body[:accept_first] if accept_first is not None and first else body
            state["received"] += chunk
            state["ranges"].append({"start": start, "end": end, "total": total,
                                    "sent": len(body), "accepted": len(chunk),
                                    "authorized": "authorization" in self.headers})
            if len(state["received"]) < total:
                return self._reply(308, headers={"Range": f"bytes=0-{len(state['received']) - 1}"})
            payload = put_body or {"kind": "youtube#video", "id": VIDEO_ID,
                                   "status": {"uploadStatus": "uploaded", "privacyStatus": "private"}}
            self._reply(put_status, payload)

        def do_GET(self):
            self._record()
            if poll_status >= 400:
                return self._reply(poll_status,
                                   poll_body or {"error": {"code": poll_status, "message": "denied"}})
            self._reply(200, poll_body or {
                "kind": "youtube#videoListResponse",
                "items": [{"id": VIDEO_ID,
                           "status": {"uploadStatus": "processed", "privacyStatus": "private"},
                           "processingDetails": {"processingStatus": "succeeded"}}],
            })

    return Handler, state


def point_at(monkeypatch, base):
    monkeypatch.setattr(youtube, "UPLOAD_URL",
                        f"{base}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status")
    monkeypatch.setattr(youtube, "STATUS_URL", f"{base}/youtube/v3/videos")


@pytest.fixture
def media(tmp_path):
    path = tmp_path / "ost track.mp4"
    path.write_bytes(bytes(range(256)) * 1024)  # 262_144 bytes: one 256 KiB block
    return media_file(str(path))


# ----------------------------------------------------------------------------- metadata

def test_build_metadata_defaults_to_music_private_and_explicit_false():
    assert youtube.TOKEN_ENV == "YOUTUBE_ACCESS_TOKEN"
    assert youtube.build_metadata("Ol' Fan") == {
        "snippet": {"title": "Ol' Fan", "categoryId": "10"},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": False},
    }


def test_build_metadata_carries_optional_fields():
    meta = youtube.build_metadata("T", description="D", tags=["lofi", "ost"], category_id="22",
                                  privacy="unlisted", made_for_kids=True,
                                  contains_synthetic_media=True)
    assert meta["snippet"] == {"title": "T", "categoryId": "22", "description": "D",
                               "tags": ["lofi", "ost"]}
    assert meta["status"] == {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": True,
                              "containsSyntheticMedia": True}


@pytest.mark.parametrize("title", ["", "   ", "x" * 101, "a < b", "a > b", "line\nbreak"])
def test_build_metadata_rejects_bad_titles(title):
    with pytest.raises(UploadError) as err:
        youtube.build_metadata(title)
    assert err.value.code == "invalid_arguments"


def test_build_metadata_accepts_a_hundred_character_title():
    assert youtube.build_metadata("x" * 100)["snippet"]["title"] == "x" * 100


def test_build_metadata_rejects_unknown_privacy():
    with pytest.raises(UploadError) as err:
        youtube.build_metadata("T", privacy="friends")
    assert err.value.code == "invalid_arguments" and "private" in err.value.message


def test_build_metadata_publish_at_requires_private():
    with pytest.raises(UploadError) as err:
        youtube.build_metadata("T", privacy="unlisted", publish_at="2027-01-01T00:00:00Z")
    assert err.value.code == "invalid_arguments" and "private" in err.value.message
    meta = youtube.build_metadata("T", publish_at="2027-01-01T00:00:00Z")
    assert meta["status"]["publishAt"] == "2027-01-01T00:00:00Z"


@pytest.mark.parametrize("value", ["tomorrow", "2027-01-01T00:00:00", ""])
def test_build_metadata_publish_at_must_be_zoned_iso(value):
    with pytest.raises(UploadError) as err:
        youtube.build_metadata("T", publish_at=value)
    assert err.value.code == "invalid_arguments"


def test_build_metadata_limits():
    with pytest.raises(UploadError) as err:
        youtube.build_metadata("T", tags=["x" * 250, "y" * 251])
    assert err.value.code == "invalid_arguments" and "500" in err.value.message
    with pytest.raises(UploadError):
        youtube.build_metadata("T", tags=["a<b"])
    with pytest.raises(UploadError) as err:
        youtube.build_metadata("T", description="d" * 5001)
    assert err.value.code == "invalid_arguments" and "5000" in err.value.message
    with pytest.raises(UploadError):
        youtube.build_metadata("T", category_id="music")


def test_plan_redacts_the_token():
    medium = MediaFile(path=Path("song.mp4"), size=1024)
    steps = youtube.plan(medium, youtube.build_metadata("T"), "YT_ACCESS_TOKEN")
    assert steps[0]["method"] == "POST"
    assert steps[0]["headers"]["Authorization"] == "Bearer <from $YT_ACCESS_TOKEN>"
    assert steps[0]["body"]["status"]["containsSyntheticMedia"] is False
    assert steps[1]["method"] == "PUT" and "authorization" not in steps[1]["headers"]
    assert "ya29" not in json.dumps(steps)


# ----------------------------------------------------------------------------- session + upload

def test_upload_posts_documented_session_body(monkeypatch, media):
    handler, state = fake_youtube(create_status=200)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        result = youtube.upload(media, youtube.build_metadata("Ol' Fan"), TOKEN)

    post = state["requests"][0]
    assert post["method"] == "POST"
    assert post["path"].startswith("/upload/youtube/v3/videos?")
    assert "uploadType=resumable" in post["path"] and "part=snippet,status" in post["path"]
    assert post["headers"]["authorization"] == f"Bearer {TOKEN}"
    assert post["headers"]["content-type"].startswith("application/json")
    assert post["headers"]["x-upload-content-length"] == str(media.size)
    assert post["headers"]["x-upload-content-type"] == "video/mp4"
    assert state["create_body"] == {
        "snippet": {"title": "Ol' Fan", "categoryId": "10"},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": False},
    }
    assert bytes(state["received"]) == media.path.read_bytes()
    assert state["ranges"] == [{"start": 0, "end": media.size - 1, "total": media.size,
                                "sent": media.size, "accepted": media.size, "authorized": False}]

    assert result["video_id"] == VIDEO_ID
    assert result["upload_status"] == "uploaded"
    assert result["publication"] == "not_asserted"
    assert result["evidence"] == "upload_bytes_accepted"
    assert TOKEN not in json.dumps(result)
    assert all(TOKEN not in request["path"] for request in state["requests"])
    assert TOKEN not in state["requests"][0]["body"].decode()


@pytest.mark.parametrize("create_status,put_status", [(200, 200), (201, 201), (200, 201), (202, 202)])
def test_upload_accepts_two_xx_replies(monkeypatch, media, create_status, put_status):
    handler, state = fake_youtube(create_status=create_status, put_status=put_status)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        result = youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert result["video_id"] == VIDEO_ID
    assert bytes(state["received"]) == media.path.read_bytes()


def test_upload_resumes_at_the_308_range_offset(monkeypatch, tmp_path):
    monkeypatch.setattr(youtube, "CHUNK", 256 * 1024)
    path = tmp_path / "long track.mp4"
    data = (bytes(range(256)) * 2344)[:600_000]
    path.write_bytes(data)
    medium = media_file(str(path))

    handler, state = fake_youtube(accept_first=100_000)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        result = youtube.upload(medium, youtube.build_metadata("T"), TOKEN)

    assert bytes(state["received"]) == data
    assert [entry["start"] for entry in state["ranges"]] == [0, 100_000, 362_144]
    assert result["resumed"] is True and result["chunks"] == 3
    assert result["bytes"] == 600_000


def test_upload_rejects_an_untrusted_session_uri(monkeypatch, media):
    handler, state = fake_youtube(location="https://evil.example/upload/session")
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "api_error" and "untrusted" in err.value.message
    assert [request["method"] for request in state["requests"]] == ["POST"]


def test_upload_requires_a_session_location(monkeypatch, media):
    handler, _ = fake_youtube(location="")
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "api_error" and "session URI" in err.value.message


def test_upload_rejects_oversize_before_any_connection(tmp_path):
    def refuse(*args):
        raise AssertionError("oversize file opened a connection")

    medium = MediaFile(path=tmp_path / "huge.mp4", size=youtube.MAX_BYTES + 1)
    with pytest.raises(UploadError) as err:
        youtube.upload(medium, youtube.build_metadata("T"), TOKEN, connect=refuse)
    assert err.value.code == "invalid_arguments"
    assert err.value.details["max_bytes"] == youtube.MAX_BYTES


def test_upload_rejects_foreign_metadata_before_any_connection(media):
    def refuse(*args):
        raise AssertionError("invalid metadata opened a connection")

    with pytest.raises(UploadError) as err:
        youtube.upload(media, {"snippet": {"title": "T"}}, TOKEN, connect=refuse)
    assert err.value.code == "invalid_arguments" and "status" in err.value.message


def test_upload_requires_a_token(media):
    with pytest.raises(UploadError) as err:
        youtube.upload(media, youtube.build_metadata("T"), "")
    assert err.value.code == "auth_failed"


def test_upload_rejects_a_header_unsafe_token(media):
    def refuse(*args):
        raise AssertionError("unsafe token opened a connection")

    with pytest.raises(UploadError) as err:
        youtube.upload(media, youtube.build_metadata("T"), "ya29.secret\r\nX-Injected: 1", connect=refuse)
    assert err.value.code == "auth_failed" and "whitespace" in err.value.message


# ----------------------------------------------------------------------------- error mapping

def test_401_is_auth_failed(monkeypatch, media):
    handler, _ = fake_youtube(create_status=401)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "auth_failed"
    assert err.value.details["http_status"] == 401
    assert TOKEN not in str(err.value) and TOKEN not in json.dumps(err.value.details)


def test_403_quota_is_quota_exceeded(monkeypatch, media):
    body = {"error": {"code": 403, "message": "The request cannot be completed because you have "
                                               "exceeded your quota.",
                      "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}]}}
    handler, _ = fake_youtube(create_status=403, create_body=body)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "quota_exceeded"
    assert err.value.details["reason"] == "quotaExceeded"
    assert "quota" in err.value.details["api_message"]
    assert TOKEN not in json.dumps(err.value.details)


def test_403_without_a_reason_is_quota_exceeded(monkeypatch, media):
    handler, _ = fake_youtube(create_status=403)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "quota_exceeded"


def test_403_forbidden_is_operator_required(monkeypatch, media):
    body = {"error": {"code": 403, "message": "The user is not allowed to upload videos.",
                      "errors": [{"reason": "forbidden"}]}}
    handler, _ = fake_youtube(create_status=403, create_body=body)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.upload(media, youtube.build_metadata("T"), TOKEN)
    assert err.value.code == "operator_required" and err.value.details["reason"] == "forbidden"


@pytest.mark.parametrize("failure", [OSError("offline"), http.client.BadStatusLine("bad")])
def test_network_failure_is_unavailable(media, failure):
    def connect(*args):
        raise failure

    with pytest.raises(UploadError) as err:
        youtube.upload(media, youtube.build_metadata("T"), TOKEN, connect=connect)
    assert err.value.code == "unavailable"
    assert TOKEN not in str(err.value)


def test_chunk_size_is_a_multiple_of_256_kib():
    assert youtube.CHUNK == 8 * 1024 * 1024
    assert youtube.CHUNK % (256 * 1024) == 0


# ----------------------------------------------------------------------------- status poll

def test_poll_status_reads_processing_details(monkeypatch):
    handler, state = fake_youtube()
    with serve(handler) as base:
        point_at(monkeypatch, base)
        result = youtube.poll_status(VIDEO_ID, TOKEN)
    request = state["requests"][0]
    assert request["method"] == "GET"
    assert request["path"].startswith("/youtube/v3/videos?part=status,processingDetails&id=")
    assert request["headers"]["authorization"] == f"Bearer {TOKEN}"
    assert result["video_id"] == VIDEO_ID
    assert result["upload_status"] == "processed"
    assert result["privacy_status"] == "private"
    assert result["processing_status"] == "succeeded"
    assert TOKEN not in json.dumps(result)


def test_poll_status_maps_401(monkeypatch):
    handler, _ = fake_youtube(poll_status=401)
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.poll_status(VIDEO_ID, TOKEN)
    assert err.value.code == "auth_failed"


def test_poll_status_rejects_an_empty_item_list(monkeypatch):
    handler, _ = fake_youtube(poll_body={"kind": "youtube#videoListResponse", "items": []})
    with serve(handler) as base:
        point_at(monkeypatch, base)
        with pytest.raises(UploadError) as err:
            youtube.poll_status(VIDEO_ID, TOKEN)
    assert err.value.code == "api_error" and "no video" in err.value.message
