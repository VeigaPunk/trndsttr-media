"""Direct platform clients against a loopback stand-in that answers with the documented shapes.

The stand-in receives every request whatever host it was meant for, checks the bytes it is sent and
counts the posts it creates, so each test can assert the one thing that matters: exactly one post.
"""

from __future__ import annotations

import json
import re
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from test_upload import TOKEN, run
from trndsttr_media import cli, ledger, upload
from trndsttr_media.clients import direct, http, social, video_hosts

DATA = bytes(range(256)) * 90  # 23,040 bytes
TARGETS = {
    "instagram": "17841400000000000", "facebook": "1000200030004", "linkedin": "urn:li:organization:42",
    "bluesky": "demo.bsky.social", "mastodon": "https://social.example", "telegram": "@demochannel",
    "dailymotion": "xprofile", "peertube": "https://tube.example#3",
}
PRIVACY = {"telegram": "chat", "tiktok": "PUBLIC_TO_EVERYONE"}
DIRECT = tuple(upload.CHANNELS)
RECOVERS = tuple(name for name, channel in upload.CHANNELS.items() if channel.recovers)


class Platforms:
    """All platforms at once. ``faults`` maps a purpose to what goes wrong the next times it is requested."""

    def __init__(self):
        self.lock = threading.Lock()
        self.requests, self.faults, self.posts = [], {}, {}
        self.stored: dict[str, bytes] = {}
        self.keys: dict[str, str] = {}
        self.opened: dict[str, dict] = {}  # what each platform was told when its upload began
        self.video_state = "ready"

    def named(self, purpose):
        return [item for item in self.requests if item["purpose"] == purpose]

    def keep(self, name, body):
        self.stored[name] = self.stored.get(name, b"") + body

    def post(self, name, body):
        self.posts.setdefault(name, []).append(body)

    # Each route: purpose, method, host, path pattern.
    ROUTES = [
        ("x.init", "POST", "api.x.com", r"/2/media/upload/initialize"),
        ("x.append", "POST", "api.x.com", r"/2/media/upload/77/append"),
        ("x.finalize", "POST", "api.x.com", r"/2/media/upload/77/finalize"),
        ("x.status", "GET", "api.x.com", r"/2/media/upload"),
        ("x.post", "POST", "api.x.com", r"/2/tweets"),
        ("bluesky.session", "POST", "bsky.social", r"/xrpc/com.atproto.server.createSession"),
        ("bluesky.auth", "GET", "pds.example", r"/xrpc/com.atproto.server.getServiceAuth"),
        ("bluesky.limits", "GET", "video.bsky.app", r"/xrpc/app.bsky.video.getUploadLimits"),
        ("bluesky.file", "POST", "video.bsky.app", r"/xrpc/app.bsky.video.uploadVideo"),
        ("bluesky.job", "GET", "video.bsky.app", r"/xrpc/app.bsky.video.getJobStatus"),
        ("bluesky.post", "POST", "pds.example", r"/xrpc/com.atproto.repo.createRecord"),
        ("bluesky.lookup", "GET", "pds.example", r"/xrpc/com.atproto.repo.getRecord"),
        ("mastodon.instance", "GET", "social.example", r"/api/v2/instance"),
        ("mastodon.file", "POST", "social.example", r"/api/v2/media"),
        ("mastodon.media", "GET", "social.example", r"/api/v1/media/5"),
        ("mastodon.post", "POST", "social.example", r"/api/v1/statuses"),
        ("telegram.post", "POST", "api.telegram.org", rf"/bot{re.escape(TOKEN)}/sendVideo"),
        ("linkedin.videos", "POST", "api.linkedin.com", r"/rest/videos"),
        ("linkedin.part", "PUT", "www.linkedin.com", r"/part/\d"),
        ("linkedin.status", "GET", "api.linkedin.com", r"/rest/videos/.+"),
        ("linkedin.post", "POST", "api.linkedin.com", r"/rest/posts"),
        ("instagram.container", "POST", "graph.facebook.com", r"/v27.0/17841400000000000/media"),
        ("instagram.file", "POST", "rupload.facebook.com", r"/ig-api-upload/v27.0/900"),
        ("instagram.status", "GET", "graph.facebook.com", r"/v27.0/900"),
        ("instagram.post", "POST", "graph.facebook.com", r"/v27.0/17841400000000000/media_publish"),
        ("instagram.link", "GET", "graph.facebook.com", r"/v27.0/901"),
        ("facebook.reels", "POST", "graph.facebook.com", r"/v27.0/1000200030004/video_reels"),
        ("facebook.file", "POST", "rupload.facebook.com", r"/video-upload/v27.0/800"),
        ("facebook.status", "GET", "graph.facebook.com", r"/v27.0/800"),
        ("tiktok.creator", "POST", "open.tiktokapis.com", r"/v2/post/publish/creator_info/query/"),
        ("tiktok.init", "POST", "open.tiktokapis.com", r"/v2/post/publish/(inbox/)?video/init/"),
        ("tiktok.chunk", "PUT", "open-upload.tiktokapis.com", r"/video/"),
        ("tiktok.status", "POST", "open.tiktokapis.com", r"/v2/post/publish/status/fetch/"),
        ("dailymotion.session", "POST", "api.dailymotion.com", r"/v2/files/upload_sessions"),
        ("dailymotion.file", "POST", "upload-01.dailymotion.com", r"/upload"),
        ("dailymotion.post", "POST", "api.dailymotion.com", r"/v2/profiles/xprofile/videos"),
        ("peertube.start", "POST", "tube.example", r"/api/v1/videos/upload-resumable"),
        ("peertube.chunk", "PUT", "tube.example", r"/api/v1/videos/upload-resumable"),
    ]

    def answer(self, method, host, target, headers, body):
        parts = urlsplit(target)
        purpose = next((name for name, verb, where, path in self.ROUTES
                        if (verb, where) == (method, host) and re.fullmatch(path, parts.path)), None)
        assert purpose, f"undocumented request {method} {host}{parts.path}"
        with self.lock:
            request = {"purpose": purpose, "headers": headers, "body": body,
                       "query": {key: value[0] for key, value in parse_qs(parts.query).items()}}
            if headers.get("content-type", "").startswith("application/json"):
                request["json"] = json.loads(body)
            self.requests.append(request)
            fault = self.faults.get(purpose, []).pop(0) if self.faults.get(purpose) else None
            if fault == "drop":
                return None
            if isinstance(fault, int):
                return fault, {}, {"error": {"message": f"refused {TOKEN}"}}
            status, extra, payload = getattr(self, purpose.replace(".", "_"))(request, parts)
            return None if fault == "lose answer" else (status, extra, payload)

    @staticmethod
    def file_part(request):
        boundary = request["headers"]["content-type"].split("boundary=")[1].encode()
        part = request["body"].split(b"--" + boundary)[-2]
        return part.split(b"\r\n\r\n", 1)[1][:-2]

    # X
    def x_init(self, request, _):
        assert request["json"] == {"media_type": "video/mp4", "total_bytes": len(DATA), "media_category": "tweet_video"}
        return 200, {}, {"data": {"id": "77", "expires_after_secs": 86400}}

    def x_append(self, request, _):
        self.keep("x", self.file_part(request))
        return 200, {}, {"data": {}}

    def x_finalize(self, *_):
        return 200, {}, {"data": {"id": "77", "processing_info": {"state": "pending", "check_after_secs": 1}}}

    def x_status(self, *_):
        state = "succeeded" if self.video_state == "ready" else self.video_state
        return 200, {}, {"data": {"processing_info": {"state": state}}}

    def x_post(self, request, _):
        self.post("x", request["json"])
        return 201, {}, {"data": {"id": "1999"}}

    # Bluesky
    def bluesky_session(self, request, _):
        assert request["json"] == {"identifier": "demo.bsky.social", "password": TOKEN}
        return 200, {}, {"did": "did:plc:abc", "accessJwt": "jwt", "didDoc": {"service": [
            {"id": "#atproto_pds", "serviceEndpoint": "https://pds.example"}]}}

    def bluesky_auth(self, request, _):
        return 200, {}, {"token": f"service-{request['query']['lxm']}"}

    def bluesky_limits(self, *_):
        return 200, {}, {"canUpload": True}

    def bluesky_file(self, request, _):
        assert request["headers"]["authorization"] == "Bearer service-com.atproto.repo.uploadBlob"
        self.stored["bluesky"] = request["body"]
        return 200, {}, {"jobId": "j1", "state": "JOB_STATE_CREATED"}

    def bluesky_job(self, *_):
        if self.video_state != "ready":
            return 200, {}, {"jobStatus": {"state": "JOB_STATE_FAILED", "message": "bad video"}}
        return 200, {}, {"jobStatus": {"state": "JOB_STATE_COMPLETED", "blob": {"ref": {"$link": "cid"}}}}

    def bluesky_post(self, request, _):
        self.keys[request["json"]["rkey"]] = "post"
        self.post("bluesky", request["json"])
        return 200, {}, {"uri": "at://x"}

    def bluesky_lookup(self, request, _):
        if request["query"]["rkey"] in self.keys:
            return 200, {}, {"uri": "at://x"}
        return 400, {}, {"error": "RecordNotFound"}

    # Mastodon
    def mastodon_instance(self, *_):
        return 200, {}, {"configuration": {"media_attachments": {"video_size_limit": 99_000_000},
                                           "statuses": {"max_characters": 500}}}

    def mastodon_file(self, request, _):
        self.stored["mastodon"] = self.file_part(request)
        return 202, {}, {"id": "5"}

    def mastodon_media(self, *_):
        return (200 if len(self.named("mastodon.media")) > 1 else 206), {}, {"id": "5"}

    def mastodon_post(self, request, _):
        key = request["headers"]["idempotency-key"]
        if key not in self.keys:
            self.keys[key] = "31"
            self.post("mastodon", request["json"])
        return 200, {}, {"id": "31", "url": "https://social.example/@demo/31"}

    # Telegram
    def telegram_post(self, request, _):
        self.stored["telegram"] = self.file_part(request)
        self.post("telegram", request["body"])
        return 200, {}, {"ok": True, "result": {"message_id": 12, "chat": {"username": "demochannel"}}}

    # LinkedIn
    def linkedin_videos(self, request, _):
        assert request["headers"]["linkedin-version"] == "202611"
        if request["query"]["action"] == "initializeUpload":
            half = len(DATA) // 2
            return 200, {}, {"value": {"video": "urn:li:video:V1", "uploadToken": "", "uploadInstructions": [
                {"firstByte": 0, "lastByte": half - 1, "uploadUrl": "https://www.linkedin.com/part/0"},
                {"firstByte": half, "lastByte": len(DATA) - 1, "uploadUrl": "https://www.linkedin.com/part/1"}]}}
        assert request["json"]["finalizeUploadRequest"]["uploadedPartIds"] == ["e0", "e1"]
        self.stored["linkedin"] = self.stored["part0"] + self.stored["part1"]
        return 200, {}, {}

    def linkedin_part(self, request, parts):
        self.stored[f"part{parts.path[-1]}"] = request["body"]
        return 200, {"ETag": f"e{parts.path[-1]}"}, {}

    def linkedin_status(self, *_):
        return 200, {}, {"status": "AVAILABLE" if self.video_state == "ready" else "PROCESSING_FAILED"}

    def linkedin_post(self, request, _):
        self.post("linkedin", request["json"])
        return 201, {"x-restli-id": "urn:li:share:55"}, {}

    # Instagram
    def instagram_container(self, request, _):
        self.opened["instagram"] = request["json"]
        return 200, {}, {"id": "900", "uri": "https://rupload.facebook.com/ig-api-upload/v27.0/900"}

    def instagram_file(self, request, _):
        assert request["headers"]["file_size"] == str(len(request["body"]))
        self.stored["instagram"] = request["body"]
        return 200, {}, {"success": True}

    def instagram_status(self, *_):
        done = "PUBLISHED" if self.posts.get("instagram") else "FINISHED"
        return 200, {}, {"status_code": done if self.video_state == "ready" else "ERROR"}

    def instagram_post(self, request, _):
        assert request["json"] == {"creation_id": "900"}
        self.post("instagram", self.opened["instagram"])
        return 200, {}, {"id": "901"}

    def instagram_link(self, *_):
        return 200, {}, {"permalink": "https://www.instagram.com/reel/abc/"}

    # Facebook
    def facebook_reels(self, request, _):
        if request["json"]["upload_phase"] == "start":
            return 200, {}, {"video_id": "800", "upload_url": "https://rupload.facebook.com/video-upload/v27.0/800"}
        self.post("facebook", request["json"])
        return 200, {}, {"success": True}

    def facebook_file(self, request, _):
        offset = int(request["headers"]["offset"])
        self.stored["facebook"] = self.stored.get("facebook", b"")[:offset] + request["body"]
        return 200, {}, {"success": True}

    def facebook_status(self, request, _):
        if request["query"]["fields"] == "permalink_url":
            return 200, {}, {"permalink_url": "/reel/800/"}
        return 200, {}, {"status": {
            "video_status": "ready" if self.video_state == "ready" else "error",
            "uploading_phase": {"bytes_transfered": len(self.stored.get("facebook", b""))},
            "publishing_phase": {"status": "complete" if self.posts.get("facebook") else "not_started"}}}

    # TikTok
    def tiktok_creator(self, *_):
        return 200, {}, {"data": {"creator_username": "demo", "privacy_level_options": ["PUBLIC_TO_EVERYONE"]},
                         "error": {"code": "ok"}}

    def tiktok_init(self, request, parts):
        self.inbox = "inbox" in parts.path
        self.opened["tiktok"] = request["json"]
        return 200, {}, {"data": {"publish_id": "p1", "upload_url": "https://open-upload.tiktokapis.com/video/?u=1"},
                         "error": {"code": "ok"}}

    def tiktok_chunk(self, request, _):
        first, last, size = map(int, re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",
                                                  request["headers"]["content-range"]).groups())
        assert last - first + 1 == len(request["body"]) and first == len(self.stored.get("tiktok", b""))
        self.keep("tiktok", request["body"])
        if last == size - 1:
            self.post("tiktok", self.opened["tiktok"])
        return 201 if last == size - 1 else 206, {}, {}

    def tiktok_status(self, *_):
        if not self.posts.get("tiktok"):
            state = {"status": "PROCESSING_UPLOAD", "uploaded_bytes": 0}
        elif self.video_state != "ready":
            state = {"status": "FAILED", "fail_reason": "file_format_check_failed"}
        elif self.inbox:
            state = {"status": "SEND_TO_USER_INBOX"}
        else:
            state = {"status": "PUBLISH_COMPLETE", "publicaly_available_post_id": [66]}
        return 200, {}, {"data": state, "error": {"code": "ok"}}

    # Dailymotion
    def dailymotion_session(self, *_):
        return 200, {}, {"upload_url": "https://upload-01.dailymotion.com/upload?uuid=1"}

    def dailymotion_file(self, request, _):
        self.stored["dailymotion"] = self.file_part(request)
        return 200, {}, {"url": "https://upload-01.dailymotion.com/files/f1"}

    def dailymotion_post(self, request, _):
        self.post("dailymotion", request["json"])
        return 201, {}, {"video_id": "x9abc"}

    # PeerTube
    def peertube_start(self, request, _):
        self.opened["peertube"] = request["json"]
        return 201, {"Location": "//tube.example/api/v1/videos/upload-resumable?upload_id=u1"}, {}

    def peertube_chunk(self, request, _):
        last, size = map(int, re.fullmatch(r"bytes \d+-(\d+)/(\d+)", request["headers"]["content-range"]).groups())
        self.keep("peertube", request["body"])
        if last < size - 1:
            return 308, {}, {}
        self.post("peertube", self.opened["peertube"])
        return 200, {}, {"video": {"uuid": "9c9de5e8-0a1e-484a-b099-e80766180a6d",
                                   "shortUUID": "kkGMgK9ZtnKfYAgnEtQxbv"}}


class Routed(HTTPConnection):
    """A connection to the stand-in that tells it which host the client meant."""

    meant = ""

    def putrequest(self, *args, **kwargs):
        super().putrequest(*args, **kwargs)
        self.putheader("X-Meant-For", self.meant)


@contextmanager
def platforms():
    world = Platforms()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def handle_any(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            headers = {key.lower(): value for key, value in self.headers.items()}
            try:
                reply = world.answer(self.command, headers["x-meant-for"], self.path, headers, body)
            except AssertionError as exc:
                reply = 599, {}, {"error": f"stand-in: {exc}"}
            if reply is None:
                self.close_connection = True
                return
            status, extra, payload = reply
            data = json.dumps(payload).encode()
            self.send_response(status)
            for key, value in {**extra, "Content-Length": str(len(data))}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = handle_any

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def connect(scheme, host, port, timeout):
        assert scheme == "https"
        conn = Routed("127.0.0.1", server.server_port, timeout=timeout)
        conn.meant = host
        return conn
    world.connect = connect
    try:
        yield world
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def world():
    with platforms() as made:
        yield made


@pytest.fixture
def video(tmp_path):
    path = tmp_path / "clip.mp4"
    path.write_bytes(DATA)
    return path


@pytest.fixture(autouse=True)
def small_chunks(monkeypatch):
    """Several chunks per file, so an interruption can fall between two of them."""
    monkeypatch.setattr(social.X, "SEGMENT", 10_000)
    monkeypatch.setattr(video_hosts.TikTok, "CHUNK", 10_000)
    monkeypatch.setattr(video_hosts.PeerTube, "CHUNK", 10_000)


class Clock:
    """Time that only moves when the client waits."""

    now = 1_800_000_000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def deps_for(world, env=None, clock=None):
    clock = clock or Clock()
    env = env if env is not None else {
        name: TOKEN for name in upload.DEFAULT_TOKEN_ENV.values()} | {
        upload.CHANNELS[platform].target_env: target for platform, target in TARGETS.items()}
    return upload.Deps(env=env, direct_connect=world.connect, sleep=clock.sleep, clock=clock)


def argv(platform, video, *extra, live=True):
    channel = upload.CHANNELS[platform]
    disclosure = ["--synthetic-media", "true"] if platform in (
        "x", "tiktok", "instagram", "facebook", "dailymotion") else []
    kids = ["--made-for-kids", "false"] if channel.needs_kids_answer else []
    return ["api", "--platform", platform, "--file", str(video), "--title", "Demo", "--kind", "video",
            "--privacy", PRIVACY.get(platform, "public"), *disclosure, *kids, *extra,
            *(["--execute", "--yes"] if live else [])]


URLS = {
    "tiktok": "https://www.tiktok.com/@demo/video/66", "x": "https://x.com/i/status/1999",
    "instagram": "https://www.instagram.com/reel/abc/", "facebook": "https://www.facebook.com/reel/800/",
    "linkedin": "https://www.linkedin.com/feed/update/urn:li:share:55/",
    "mastodon": "https://social.example/@demo/31", "telegram": "https://t.me/demochannel/12",
    "dailymotion": "https://www.dailymotion.com/video/x9abc",
    "peertube": "https://tube.example/w/kkGMgK9ZtnKfYAgnEtQxbv",
}
PUBLISH_STEP = {"tiktok": "tiktok.chunk", "facebook": "facebook.reels", "peertube": "peertube.chunk"}


@pytest.mark.parametrize("platform", DIRECT)
def test_one_run_publishes_and_the_next_sends_nothing(world, video, platform):
    deps = deps_for(world)
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and out["code"] == "published", out
    assert world.stored[platform] == DATA and len(world.posts[platform]) == 1
    if platform == "bluesky":
        assert re.fullmatch(r"https://bsky\.app/profile/did:plc:abc/post/[2-7a-z]{13}", out["url"])
    else:
        assert out["url"] == URLS[platform]
    assert ledger.remote_id(platform, out["url"])  # `media ledger record` takes the same link
    assert TOKEN not in json.dumps(out)
    count = len(world.requests)
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and out["code"] == "already_uploaded" and len(world.requests) == count


@pytest.mark.parametrize("platform", DIRECT)
def test_dry_run_plans_every_request_and_sends_none(world, video, platform):
    code, out = run(deps_for(world), *argv(platform, video, live=False))
    assert code == 0 and out["code"] == "dry_run" and out["requests"] and world.requests == []
    assert TOKEN not in json.dumps(out)
    hosts = {urlsplit(item["url"]).hostname for item in out["requests"] if item["url"].startswith("https://")}
    assert hosts <= {host for _, _, host, _ in Platforms.ROUTES}


@pytest.mark.parametrize("platform", DIRECT)
def test_missing_token_or_target_stops_before_any_request(world, video, platform):
    code, out = run(deps_for(world, env={}), *argv(platform, video))
    assert code == 3 and out["code"] == "operator_required" and out["needs"]
    if platform in TARGETS:
        code, out = run(deps_for(world, env={upload.DEFAULT_TOKEN_ENV[platform]: TOKEN}), *argv(platform, video))
        assert code == 3 and upload.CHANNELS[platform].target_env in out["message"]
    assert world.requests == []


def lose_publish_answer(world, platform):
    """The platform creates the post and the connection breaks before its answer arrives."""
    step = PUBLISH_STEP.get(platform, f"{platform}.post")
    before = {"tiktok": 1, "facebook": 1, "peertube": 2}.get(platform, 0)
    world.faults[step] = [None] * before + ["lose answer"]


@pytest.mark.parametrize("platform", DIRECT)
def test_lost_publish_answer_never_creates_a_second_post(world, video, platform):
    deps = deps_for(world)
    lose_publish_answer(world, platform)
    code, out = run(deps, *argv(platform, video))
    assert code == 1 and out["code"] == "network_error" and len(world.posts[platform]) == 1
    code, out = run(deps, *argv(platform, video))
    assert len(world.posts[platform]) == 1
    if platform in RECOVERS:
        assert code == 0 and out["code"] == "published"
    else:
        assert code == 3 and out["code"] == "reconcile_required"


@pytest.mark.parametrize("platform", RECOVERS)
def test_publish_request_that_never_arrived_is_sent_again(world, video, platform):
    deps = deps_for(world)
    lose_publish_answer(world, platform)
    step = PUBLISH_STEP.get(platform, f"{platform}.post")
    world.faults[step][-1] = "drop"
    code, out = run(deps, *argv(platform, video))
    assert code == 1 and not world.posts.get(platform)
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and out["code"] == "published" and len(world.posts[platform]) == 1
    assert world.stored[platform] == DATA


@pytest.mark.parametrize("platform", DIRECT)
def test_refused_post_can_be_repeated_after_the_cause_is_fixed(world, video, platform):
    deps = deps_for(world)
    lose_publish_answer(world, platform)
    world.faults[PUBLISH_STEP.get(platform, f"{platform}.post")][-1] = 403
    code, out = run(deps, *argv(platform, video))
    assert code == 3 and out["code"] == "operator_required" and TOKEN not in json.dumps(out)
    assert not world.posts.get(platform)
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and len(world.posts[platform]) == 1 and world.stored[platform] == DATA


@pytest.mark.parametrize("platform, step", [("x", "x.append"), ("peertube", "peertube.chunk"),
                                            ("linkedin", "linkedin.part")])
def test_interrupted_upload_continues_with_the_missing_part(world, video, platform, step):
    deps = deps_for(world)
    world.faults[step] = [None, "drop", "drop", "drop"]
    code, out = run(deps, *argv(platform, video))
    assert code == 1 and out["code"] == "network_error" and not world.posts.get(platform)
    world.faults.clear()
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and world.stored[platform] == DATA and len(world.posts[platform]) == 1
    opened = {"x": "x.init", "peertube": "peertube.start", "linkedin": "linkedin.videos"}[platform]
    assert len(world.named(opened)) == (2 if platform == "linkedin" else 1)  # LinkedIn finalizes there too


@pytest.mark.parametrize("platform", ["x", "bluesky", "linkedin", "instagram"])
def test_rejected_video_starts_over_next_time(world, video, platform):
    deps = deps_for(world)
    world.video_state = "failed"
    code, out = run(deps, *argv(platform, video))
    assert code == 1 and out["code"] == "media_rejected" and not world.posts.get(platform)
    world.video_state, world.stored = "ready", {}
    code, out = run(deps, *argv(platform, video))
    assert code == 0 and world.stored[platform] == DATA and len(world.posts[platform]) == 1


def test_expired_session_and_changed_text_open_a_new_upload(world, video):
    clock = Clock()
    deps = deps_for(world, clock=clock)
    world.faults["x.append"] = [None, "drop", "drop"]
    run(deps, *argv("x", video))
    clock.now += 90_000
    world.stored.clear()
    world.faults["x.append"] = [None, "drop", "drop"]
    run(deps, *argv("x", video))
    assert len(world.named("x.init")) == 2
    world.stored.clear()
    code, out = run(deps, *argv("x", video, "--description", "new"))
    assert code == 0 and len(world.named("x.init")) == 3
    assert world.posts["x"] == [{"text": "Demo\n\nnew", "media": {"media_ids": ["77"]}, "made_with_ai": True}]


def test_mastodon_asks_the_operator_once_its_key_has_expired(world, video):
    clock = Clock()
    deps = deps_for(world, clock=clock)
    lose_publish_answer(world, "mastodon")
    run(deps, *argv("mastodon", video))
    code, out = run(deps, *argv("mastodon", video, "--description", "changed"))
    assert code == 3 and out["code"] == "reconcile_required"
    clock.now += 4000
    code, out = run(deps, *argv("mastodon", video))
    assert code == 3 and out["code"] == "reconcile_required" and len(world.posts["mastodon"]) == 1


def test_tiktok_and_facebook_drafts_wait_for_the_operator(world, video):
    deps = deps_for(world)
    for platform in ("tiktok", "facebook"):
        command = argv(platform, video)
        command[command.index("--privacy") + 1] = "draft"
        code, out = run(deps, *command)
        assert code == 0 and out["code"] == "draft_sent" and out["warnings"]
        code, out = run(deps, *command)
        assert code == 3 and out["code"] == "already_handed_off"
        assert len(world.posts[platform]) == 1
    assert "post_info" not in world.posts["tiktok"][0] and world.posts["facebook"][0]["video_state"] == "DRAFT"


def test_one_account_label_stands_for_one_target(world, video):
    deps = deps_for(world)
    assert run(deps, *argv("telegram", video))[0] == 0
    code, out = run(deps, *argv("telegram", video, "--target", "@otherchannel"))
    assert code == 2 and "--account" in out["message"]
    assert run(deps, *argv("telegram", video, "--target", "@otherchannel", "--account", "other"))[0] == 0
    assert len(world.posts["telegram"]) == 2


@pytest.mark.parametrize("platform, change, code", [
    ("instagram", ("--privacy", None), "invalid_arguments"),
    ("instagram", ("--privacy", "friends"), "invalid_arguments"),
    ("instagram", ("--synthetic-media", None), "disclosure_unacknowledged"),
    ("dailymotion", ("--made-for-kids", None), "invalid_arguments"),
    ("bluesky", ("--title", "x" * 301), "invalid_arguments"),
    ("peertube", ("--target", "tube.example"), "invalid_arguments"),
])
def test_unanswered_or_invalid_choices_stop_before_any_request(world, video, platform, change, code):
    command, (flag, value) = argv(platform, video), change
    if flag in command:
        at = command.index(flag)
        command[at:at + 2] = [flag, value] if value else []
    else:
        command += [flag, value]
    assert run(deps_for(world), *command)[1]["code"] == code
    assert world.requests == []


def test_upload_urls_outside_the_platform_are_refused():
    channel = video_hosts.TikTok(token=TOKEN)
    assert channel.trusted("https://open-upload.tiktokapis.com/v", "tiktokapis.com")
    for url in ("https://tiktokapis.com.evil.example/v", "https://evil.example/tiktokapis.com", None):
        with pytest.raises(upload.UploadError, match="unexpected host"):
            channel.trusted(url, "tiktokapis.com")


def test_text_rules_of_each_platform():
    assert social.X().measure("a https://example.com/long/path 日") == 1 + 1 + 23 + 1 + 2
    assert social.Mastodon().measure("https://example.com/a/b/c x") == 25
    assert social.LinkedIn._little("Hi (you) #tag a_b") == "Hi \\(you\\) #tag a\\_b"
    text, notes = direct.compose_text(social.X(), "Title", "d" * 300, 280)
    assert text == "Title" and "only the title" in notes[0]
    record = social.Bluesky()._record(direct.Post(None, "t", "é https://a.example b", None, "public"), {}, "now")
    assert record["facets"][0]["index"] == {"byteStart": 3, "byteEnd": 20}
    assert len(social.Bluesky()._tid(1_800_000_000.0)) == 13


def test_multipart_file_name_cannot_break_out_of_its_header():
    _, (head, _) = http.multipart({}, "file", 'a"\r\nX: y.mp4', "video/mp4", "b")
    assert b'filename="a___X: y.mp4"' in head


def test_channels_lists_every_platform_and_no_secret(monkeypatch, capsys):
    monkeypatch.setenv("BLUESKY_APP_PASSWORD", TOKEN)
    assert cli.main(["channels"]) == 0
    text = capsys.readouterr().out
    rows = {row["platform"]: row for row in json.loads(text)}
    assert set(rows) == set(upload.PLATFORMS) and TOKEN not in text
    assert rows["bluesky"]["missing"] == ["BLUESKY_HANDLE"] and not rows["bluesky"]["ready"]
    assert {name for name, row in rows.items() if not row["direct"]} == {"spotify", "pornhub"}
