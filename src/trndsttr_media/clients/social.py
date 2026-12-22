"""Direct publishing to X, Bluesky, Mastodon, Telegram and LinkedIn over their documented APIs.

Sources, accessed 2026-12-22:
https://docs.x.com/x-api/media/quickstart/media-upload-chunked,
https://docs.bsky.app/docs/tutorials/video, https://docs.joinmastodon.org/methods/media/,
https://docs.joinmastodon.org/methods/statuses/, https://core.telegram.org/bots/api#sendvideo,
https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api,
https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
"""

from __future__ import annotations

import re
import secrets
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlencode, urlsplit

from .common import UploadError
from .direct import Channel, MediaRejected, Post, Sent, poll_delays, step

URL = re.compile(r"https?://[^\s<>\"]+")


class X(Channel):
    platform = "x"
    token_env = "X_USER_ACCESS_TOKEN"
    token_help = "user token with media.write, tweet.read, tweet.write and users.read"
    privacy = ("public",)
    text_limit = 280
    docs = ("https://docs.x.com/x-api/media/quickstart/media-upload-chunked",
            "https://docs.x.com/x-api/posts/create-post")
    api = "https://api.x.com"
    SEGMENT = 8_000_000  # "Each segment can be up to 8 MB"

    def measure(self, text: str) -> int:
        """Weighted length: a URL counts 23, Latin-range characters 1, everything else 2."""
        text = unicodedata.normalize("NFC", text)
        rest = URL.sub("", text)
        narrow = sum(ord(char) <= 0x10FF or 0x2000 <= ord(char) <= 0x200D or 0x2010 <= ord(char) <= 0x201F
                     or 0x2032 <= ord(char) <= 0x2037 for char in rest)
        return 23 * len(URL.findall(text)) + 2 * len(rest) - narrow

    def needs_synthetic_answer(self, post: Post) -> bool:
        return True

    def steps(self, post: Post) -> list[dict[str, Any]]:
        media = f"{self.api}/2/media/upload"
        return [step("POST", f"{media}/initialize", "open the media session", body=self._opening(post)),
                step("POST", f"{media}/{{id}}/append", "send segments",
                     count=-(-post.file.size // self.SEGMENT), segment_bytes=self.SEGMENT),
                step("POST", f"{media}/{{id}}/finalize", "close the media session"),
                step("GET", f"{media}?command=STATUS&media_id={{id}}", "wait until processing succeeded"),
                step("POST", f"{self.api}/2/tweets", "create the post", body=self._post(post, "{id}"))]

    @staticmethod
    def _opening(post: Post) -> dict[str, Any]:
        return {"media_type": post.mime, "total_bytes": post.file.size, "media_category": "tweet_video"}

    @staticmethod
    def _post(post: Post, media_id: str) -> dict[str, Any]:
        return {"text": post.text, "media": {"media_ids": [media_id]}, "made_with_ai": bool(post.synthetic)}

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        media = f"{self.api}/2/media/upload"
        if "media_id" not in state:
            data = self.json("POST", f"{media}/initialize", "media initialize", body=self._opening(post)).get("data")
            if not isinstance(data, dict) or not data.get("id"):
                raise UploadError("api_error", "X returned no media id")
            state |= {"media_id": str(data["id"]), "segments": 0,
                      "expires": self.clock() + int(data.get("expires_after_secs") or 3600) - 300}
            self.save(state)
        media = f"{media}/{quote(state['media_id'], safe='')}"
        while state["segments"] * self.SEGMENT < post.file.size:
            offset = state["segments"] * self.SEGMENT
            self.send_file("POST", f"{media}/append", "media append", post, headers=self.auth(), offset=offset,
                           length=min(self.SEGMENT, post.file.size - offset), part="media",
                           form={"segment_index": str(state["segments"])}, ok=(200, 201, 204))
            state["segments"] += 1
            self.save(state)
        if not state.get("finalized"):
            info = self._processing(self.json("POST", f"{media}/finalize", "media finalize"))
            state["finalized"] = True
            self.save(state)
        else:
            info = self._status(state["media_id"])
        waited = 0.0
        while info.get("state", "succeeded") != "succeeded":
            delay = max(float(info.get("check_after_secs") or 5), 1.0)
            waited += delay
            for _ in self.wait("the video", [delay] if waited < 1800 else []):
                info = self._status(state["media_id"])
                break

    def _status(self, media_id: str) -> dict[str, Any]:
        query = urlencode({"command": "STATUS", "media_id": media_id})
        return self._processing(self.json("GET", f"{self.api}/2/media/upload?{query}", "media status"))

    def _processing(self, payload: dict[str, Any]) -> dict[str, Any]:
        info = (payload.get("data") or {}).get("processing_info") or {}
        if info.get("state") == "failed":
            raise MediaRejected("media_rejected", "X could not process the video",
                                platform_message=str((info.get("error") or {}).get("message") or "")[:400])
        return info

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        data = self.json("POST", f"{self.api}/2/tweets", "post creation", body=self._post(post, state["media_id"]))
        post_id = (data.get("data") or {}).get("id")
        if not post_id:
            raise UploadError("api_error", "X returned no post id")
        return Sent(str(post_id), f"https://x.com/i/status/{post_id}")


class Bluesky(Channel):
    platform = "bluesky"
    token_env = "BLUESKY_APP_PASSWORD"
    token_help = "app password from Settings > Privacy and security > App passwords"
    target_env = "BLUESKY_HANDLE"
    target_help = "handle or DID of a Bluesky-hosted account, e.g. name.bsky.social"
    privacy = ("public",)
    text_limit = 300
    docs = ("https://docs.bsky.app/docs/tutorials/video",)
    api = "https://bsky.social"
    video = "https://video.bsky.app"
    recovers = True
    _ALPHABET = "234567abcdefghijklmnopqrstuvwxyz"

    def measure(self, text: str) -> int:
        """Code points, combining marks aside: never less than the graphemes Bluesky counts."""
        return max(sum(not unicodedata.combining(char) for char in text), -(-len(text.encode()) // 10))

    def check_target(self) -> None:
        if not re.fullmatch(r"did:[a-z]+:[A-Za-z0-9._:%-]+|[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", self.target):
            raise UploadError("invalid_arguments", f"{self.target_env} must be a handle such as name.bsky.social")

    def steps(self, post: Post) -> list[dict[str, Any]]:
        return [step("POST", f"{self.api}/xrpc/com.atproto.server.createSession", "sign in with the app password"),
                step("GET", "{pds}/xrpc/com.atproto.server.getServiceAuth", "token for the video service"),
                step("GET", f"{self.video}/xrpc/app.bsky.video.getUploadLimits", "check the daily video quota"),
                step("POST", f"{self.video}/xrpc/app.bsky.video.uploadVideo", "send the file"),
                step("GET", f"{self.video}/xrpc/app.bsky.video.getJobStatus", "wait for the processed blob"),
                step("POST", "{pds}/xrpc/com.atproto.repo.createRecord", "create the post under a key chosen here",
                     body={"collection": "app.bsky.feed.post", "record": self._record(post, {}, "{now}")})]

    def _record(self, post: Post, blob: dict[str, Any], created: str) -> dict[str, Any]:
        embed: dict[str, Any] = {"$type": "app.bsky.embed.video", "video": blob, "alt": post.title}
        if post.width and post.height:
            embed["aspectRatio"] = {"width": post.width, "height": post.height}
        record: dict[str, Any] = {"$type": "app.bsky.feed.post", "text": post.text, "createdAt": created,
                                  "embed": embed}
        # Links are only clickable with a facet, whose offsets count UTF-8 bytes.
        facets = [{"index": {"byteStart": len(post.text[:match.start()].encode()),
                             "byteEnd": len(post.text[:match.end()].encode())},
                   "features": [{"$type": "app.bsky.richtext.facet#link", "uri": match.group()}]}
                  for match in URL.finditer(post.text)]
        return record | ({"facets": facets} if facets else {})

    def _sign_in(self) -> tuple[str, str, dict[str, str]]:
        """The account's DID, the server that holds it, and its session header."""
        session = self.json("POST", f"{self.api}/xrpc/com.atproto.server.createSession", "sign-in", headers={},
                            body={"identifier": self.target, "password": self.token})
        did, jwt = session.get("did"), session.get("accessJwt")
        if not isinstance(did, str) or not isinstance(jwt, str):
            raise UploadError("auth_failed", "Bluesky returned no session")
        services = (session.get("didDoc") or {}).get("service") or []
        pds = next((item.get("serviceEndpoint") for item in services
                    if str(item.get("id", "")).endswith("#atproto_pds")), None)
        if not isinstance(pds, str) or urlsplit(pds).scheme != "https":
            raise UploadError("api_error", "Bluesky did not say which server holds the account")
        return did, pds.rstrip("/"), {"Authorization": f"Bearer {jwt}"}

    def _service_token(self, pds: str, session: dict[str, str], audience: str, method: str) -> dict[str, str]:
        query = urlencode({"aud": f"did:web:{audience}", "lxm": method, "exp": int(self.clock()) + 1800})
        token = self.json("GET", f"{pds}/xrpc/com.atproto.server.getServiceAuth?{query}", "service token",
                          headers=session).get("token")
        return {"Authorization": f"Bearer {token}"}

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        did, pds, session = self._sign_in()
        if "job" not in state:
            limits = self.json("GET", f"{self.video}/xrpc/app.bsky.video.getUploadLimits", "video quota check",
                               headers=self._service_token(pds, session, urlsplit(self.video).hostname or "",
                                                           "app.bsky.video.getUploadLimits"))
            if limits.get("canUpload") is False:
                raise UploadError("quota_exceeded", "Bluesky does not accept a video from this account now",
                                  platform_message=str(limits.get("message") or limits.get("error") or "")[:400])
            query = urlencode({"did": did, "name": f"{state['post'][:16]}{post.file.path.suffix.lower()}"})
            upload = self._service_token(pds, session, urlsplit(pds).hostname or "", "com.atproto.repo.uploadBlob")
            # 409 "already_exists" names the finished job of the same bytes.
            job = self.send_file("POST", f"{self.video}/xrpc/app.bsky.video.uploadVideo?{query}", "video upload",
                                 post, headers=upload, ok=(200, 409)).json()
            job = job.get("jobStatus", job) if isinstance(job, dict) else {}
            if not job.get("jobId"):
                raise UploadError("api_error", "Bluesky returned no video job", platform_message=str(
                    job.get("message") or job.get("error") or "")[:400])
            state |= {"job": job["jobId"], "expires": self.clock() + 3600}
            self.save(state)
        if "blob" not in state:
            query = urlencode({"jobId": state["job"]})
            for _ in self.wait("the video", poll_delays()):
                job = self.json("GET", f"{self.video}/xrpc/app.bsky.video.getJobStatus?{query}", "video status",
                                headers={}).get("jobStatus") or {}
                if job.get("blob"):
                    break
                if job.get("state") == "JOB_STATE_FAILED":
                    raise MediaRejected("media_rejected", "Bluesky could not process the video",
                                        platform_message=str(job.get("message") or job.get("error") or "")[:400])
            now = self.clock()
            state |= {"blob": job["blob"], "rkey": self._tid(now),
                      "created": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}
            self.save(state)

    def _tid(self, now: float) -> str:
        """A timestamp record key: 53 bits of microseconds and 10 random bits in sortable base32."""
        value = int(now * 1_000_000) << 10 | secrets.randbelow(1024)
        return "".join(self._ALPHABET[value >> shift & 31] for shift in range(60, -1, -5))

    def _sent(self, did: str, state: dict[str, Any]) -> Sent:
        return Sent(f"at://{did}/app.bsky.feed.post/{state['rkey']}",
                    f"https://bsky.app/profile/{did}/post/{state['rkey']}")

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        did, pds, session = self._sign_in()
        self.json("POST", f"{pds}/xrpc/com.atproto.repo.createRecord", "post creation", headers=session,
                  body={"repo": did, "collection": "app.bsky.feed.post", "rkey": state["rkey"],
                        "record": self._record(post, state["blob"], state["created"])})
        return self._sent(did, state)

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        did, pds, session = self._sign_in()
        query = urlencode({"repo": did, "collection": "app.bsky.feed.post", "rkey": state["rkey"]})
        resp = self.call("GET", f"{pds}/xrpc/com.atproto.repo.getRecord?{query}", "post lookup", headers=session,
                         ok=(200, 400, 404))
        if resp.status == 200:
            return self._sent(did, state)
        if resp.status == 404 or (resp.json() or {}).get("error") == "RecordNotFound":
            return None
        raise self.error(resp, "post lookup")


class Mastodon(Channel):
    platform = "mastodon"
    token_env = "MASTODON_ACCESS_TOKEN"
    token_help = "user token with write:media and write:statuses"
    target_env = "MASTODON_INSTANCE"
    target_help = "address of the account's server, e.g. https://mastodon.social"
    privacy = ("public", "unlisted", "private", "direct")
    text_limit = 500
    docs = ("https://docs.joinmastodon.org/methods/media/", "https://docs.joinmastodon.org/methods/statuses/")
    recovers = True
    KEY_LIFETIME = 3000  # idempotency keys are stored "for up to 1 hour"

    def measure(self, text: str) -> int:
        return 23 * len(URL.findall(text)) + len(URL.sub("", text))

    def check_target(self) -> None:
        self.target = _origin(self.target, self.target_env)

    def _loggable(self, host: str, path: str) -> str | None:
        return path

    def steps(self, post: Post) -> list[dict[str, Any]]:
        return [step("GET", f"{self.target}/api/v2/instance", "read the server's size limit"),
                step("POST", f"{self.target}/api/v2/media", "send the file"),
                step("GET", f"{self.target}/api/v1/media/{{id}}", "wait until processed (200 instead of 206)"),
                step("POST", f"{self.target}/api/v1/statuses", "create the post with an Idempotency-Key",
                     body={"status": post.text, "media_ids": ["{id}"], "visibility": post.privacy})]

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        if "media_id" not in state:
            limits = self.json("GET", f"{self.target}/api/v2/instance", "server limits").get("configuration") or {}
            largest = (limits.get("media_attachments") or {}).get("video_size_limit")
            longest = (limits.get("statuses") or {}).get("max_characters")
            if isinstance(largest, int) and post.file.size > largest:
                raise UploadError("invalid_arguments", "the file is larger than this Mastodon server accepts",
                                  bytes=post.file.size, limit=largest)
            if isinstance(longest, int) and self.measure(post.text) > longest:
                raise UploadError("invalid_arguments", "the text is longer than this Mastodon server accepts",
                                  length=self.measure(post.text), limit=longest)
            media = self.send_file("POST", f"{self.target}/api/v2/media", "media upload", post, headers=self.auth(),
                                   form={"description": post.title}, ok=(200, 202)).json()
            if not isinstance(media, dict) or not media.get("id"):
                raise UploadError("api_error", "Mastodon returned no media id")
            state |= {"media_id": str(media["id"]), "key": secrets.token_hex(16)}
            self.save(state)
        for _ in self.wait("the video", poll_delays()):
            resp = self.call("GET", f"{self.target}/api/v1/media/{quote(state['media_id'], safe='')}", "media status",
                             ok=(200, 206))
            if resp.status == 200:
                return

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        status = self.json("POST", f"{self.target}/api/v1/statuses", "post creation",
                           headers={**self.auth(), "Idempotency-Key": state["key"]},
                           body={"status": post.text, "media_ids": [state["media_id"]], "visibility": post.privacy})
        if not status.get("id"):
            raise UploadError("api_error", "Mastodon returned no status id")
        return Sent(str(status["id"]), status.get("url"))

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        # Within the key's lifetime the same request returns the first status instead of a second one.
        if self.clock() - state["sent_at"] < self.KEY_LIFETIME and state["post"] == post.digest():
            return None
        raise UploadError("reconcile_required", "Mastodon never answered the post request, and its idempotency "
                          "key has expired or the text changed since; check the account, then run "
                          "`media ledger record` or pass --again")


class Telegram(Channel):
    platform = "telegram"
    token_env = "TELEGRAM_BOT_TOKEN"
    token_help = "bot token from @BotFather; the bot must be allowed to post in the chat"
    target_env = "TELEGRAM_CHAT_ID"
    target_help = "@channelname or numeric chat id"
    privacy = ("chat",)
    text_limit = 1024
    docs = ("https://core.telegram.org/bots/api#sendvideo",)
    api = "https://api.telegram.org"

    def measure(self, text: str) -> int:
        return len(text.encode("utf-16-le")) // 2

    def check_target(self) -> None:
        if not re.fullmatch(r"@[A-Za-z0-9_]{4,}|-?\d+", self.target):
            raise UploadError("invalid_arguments", f"{self.target_env} must be @channelname or a numeric chat id")

    def _loggable(self, host: str, path: str) -> str | None:
        return self.redact(path)

    def steps(self, post: Post) -> list[dict[str, Any]]:
        return [step("POST", f"{self.api}/bot<token>/sendVideo", "send the file and its caption in one request",
                     body={"chat_id": self.target or f"<from ${self.target_env}>", "caption": post.text})]

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        """Telegram has no separate upload; ``sendVideo`` carries the file."""

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        form = {"chat_id": self.target, "caption": post.text, "supports_streaming": "true"}
        if post.width and post.height:
            form |= {"width": str(post.width), "height": str(post.height)}
        payload = self.send_file("POST", f"{self.api}/bot{quote(self.token, safe=':')}/sendVideo", "sendVideo", post,
                                 headers={}, form=form, part="video").json()
        message = payload.get("result") if isinstance(payload, dict) and payload.get("ok") else None
        if not isinstance(message, dict) or not message.get("message_id"):
            raise UploadError("api_error", "Telegram did not return the sent message")
        name = (message.get("chat") or {}).get("username")
        return Sent(str(message["message_id"]), f"https://t.me/{name}/{message['message_id']}" if name else None)


class LinkedIn(Channel):
    platform = "linkedin"
    token_env = "LINKEDIN_ACCESS_TOKEN"
    token_help = "token with w_member_social (person) or w_organization_social (company page)"
    target_env = "LINKEDIN_AUTHOR_URN"
    target_help = "urn:li:person:ID or urn:li:organization:ID"
    privacy = ("public", "connections")
    text_limit = 3000
    docs = ("https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api",
            "https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api")
    api = "https://api.linkedin.com"
    VERSION = "202611"
    WORKERS = 4

    def check_target(self) -> None:
        if not re.fullmatch(r"urn:li:(person|organization):[A-Za-z0-9_-]+", self.target):
            raise UploadError("invalid_arguments", f"{self.target_env} must be {self.target_help}")

    def auth(self) -> dict[str, str]:
        return {**super().auth(), "Linkedin-Version": self.VERSION, "X-Restli-Protocol-Version": "2.0.0"}

    def steps(self, post: Post) -> list[dict[str, Any]]:
        videos = f"{self.api}/rest/videos"
        return [step("POST", f"{videos}?action=initializeUpload", "get one upload URL per 4 MB part"),
                step("PUT", "{uploadUrl}", "send the parts, several at a time"),
                step("POST", f"{videos}?action=finalizeUpload", "join the parts"),
                step("GET", f"{videos}/{{urn}}", "wait until AVAILABLE"),
                step("POST", f"{self.api}/rest/posts", "create the post", body=self._post(post, "{urn}"))]

    @staticmethod
    def _little(text: str) -> str:
        """Escape LinkedIn's reserved characters, keeping plain #hashtags."""
        return re.sub(r"[|{}@\[\]()<>\\*_~]|#(?!\w)|(?<=\w)#", lambda match: "\\" + match.group(), text)

    def _post(self, post: Post, video: str) -> dict[str, Any]:
        return {"author": self.target or f"<from ${self.target_env}>", "commentary": self._little(post.text),
                "visibility": post.privacy.upper(),
                "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                                 "thirdPartyDistributionChannels": []},
                "content": {"media": {"title": post.title, "id": video}},
                "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False}

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        videos = f"{self.api}/rest/videos"
        if "video" not in state:
            opened = self.json("POST", f"{videos}?action=initializeUpload", "upload initialize", body={
                "initializeUploadRequest": {"owner": self.target, "fileSizeBytes": post.file.size,
                                            "uploadCaptions": False, "uploadThumbnail": False}}).get("value") or {}
            parts = [[int(item["firstByte"]), int(item["lastByte"]), self.trusted(item["uploadUrl"], "linkedin.com")]
                     for item in opened.get("uploadInstructions") or []]
            if not opened.get("video") or not parts or parts[-1][1] != post.file.size - 1:
                raise UploadError("api_error", "LinkedIn returned no complete upload plan")
            state |= {"video": opened["video"], "token": opened.get("uploadToken") or "", "parts": parts, "etags": {},
                      "expires": self.clock() + 23 * 3600}
            self.save(state)
        if not state.get("finalized"):
            self._send_parts(post, state)
            self.call("POST", f"{videos}?action=finalizeUpload", "upload finalize", body={"finalizeUploadRequest": {
                "video": state["video"], "uploadToken": state["token"],
                "uploadedPartIds": [state["etags"][str(index)] for index in range(len(state["parts"]))]}})
            state["finalized"] = True
            self.save(state)
        for _ in self.wait("the video", poll_delays()):
            resp = self.call("GET", f"{videos}/{quote(state['video'], safe='')}", "video status", ok=(200, 403))
            status = (resp.json() or {}).get("status")
            if status == "AVAILABLE" or resp.status == 403:
                return  # a token that may post but not read learns from the post request itself
            if status == "PROCESSING_FAILED":
                raise MediaRejected("media_rejected", "LinkedIn could not process the video")

    def _send_parts(self, post: Post, state: dict[str, Any]) -> None:
        """Send the missing parts in parallel; every finished part is saved, also when another one fails."""
        def one(index: int) -> tuple[int, str | None]:
            first, last, url = state["parts"][index]
            resp = self.send_file("PUT", url, "part upload", post, offset=first, length=last - first + 1,
                                  headers={"Content-Type": "application/octet-stream"})
            return index, resp.headers.get("etag")

        missing = [index for index in range(len(state["parts"])) if str(index) not in state["etags"]]
        problem = None
        with ThreadPoolExecutor(self.WORKERS) as pool:
            for future in [pool.submit(one, index) for index in missing]:
                try:
                    index, etag = future.result()
                    if not etag:
                        raise UploadError("api_error", "LinkedIn returned no ETag for an uploaded part")
                    state["etags"][str(index)] = etag.strip('"')
                    self.save(state)
                except UploadError as exc:
                    problem = problem or exc
        if problem:
            raise problem

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        resp = self.call("POST", f"{self.api}/rest/posts", "post creation", body=self._post(post, state["video"]))
        urn = resp.headers.get("x-restli-id")
        if not urn:
            raise UploadError("api_error", "LinkedIn returned no post id")
        return Sent(urn, f"https://www.linkedin.com/feed/update/{urn}/")


def _origin(url: str, name: str | None) -> str:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.path.strip("/") or parts.query or parts.fragment:
        raise UploadError("invalid_arguments", f"{name} must be an https address without a path")
    return f"https://{parts.netloc}"
