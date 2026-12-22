"""Direct publishing to TikTok, Dailymotion and PeerTube over their documented APIs.

Sources, accessed 2026-12-22:
https://developers.tiktok.com/doc/content-posting-api-reference-upload-video,
https://developers.tiktok.com/doc/content-posting-api-reference-direct-post,
https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide,
https://developers.tiktok.com/doc/content-posting-api-reference-get-video-status,
https://developers.dailymotion.com/guides/upload/,
https://developers.dailymotion.com/reference/create-profile-video,
https://docs.joinpeertube.org/api-rest-reference/api/video.html
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from .common import UploadError
from .direct import Channel, MediaRejected, Post, Sent, poll_delays, step


class TikTok(Channel):
    platform = "tiktok"
    token_env = "TIKTOK_ACCESS_TOKEN"
    token_help = "user token with video.upload (draft) or video.publish (direct post)"
    privacy = ("draft", "SELF_ONLY", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "PUBLIC_TO_EVERYONE")
    text_limit = 2200
    docs = ("https://developers.tiktok.com/doc/content-posting-api-reference-upload-video",
            "https://developers.tiktok.com/doc/content-posting-api-reference-direct-post")
    api = "https://open.tiktokapis.com"
    recovers = True
    CHUNK = 32_000_000  # 5-64 MB; the remainder joins the last chunk

    def measure(self, text: str) -> int:
        return len(text.encode("utf-16-le")) // 2

    def needs_synthetic_answer(self, post: Post) -> bool:
        return post.privacy != "draft"

    def _chunks(self, size: int) -> tuple[int, int]:
        count = max(1, size // self.CHUNK)
        return (size if count == 1 else self.CHUNK), count

    def _init(self, post: Post) -> tuple[str, dict[str, Any]]:
        chunk, count = self._chunks(post.file.size)
        body: dict[str, Any] = {"source_info": {"source": "FILE_UPLOAD", "video_size": post.file.size,
                                                "chunk_size": chunk, "total_chunk_count": count}}
        if post.privacy == "draft":
            return f"{self.api}/v2/post/publish/inbox/video/init/", body
        body["post_info"] = {"title": post.text, "privacy_level": post.privacy, "is_aigc": bool(post.synthetic),
                             "brand_content_toggle": False, "brand_organic_toggle": False}
        return f"{self.api}/v2/post/publish/video/init/", body

    def steps(self, post: Post) -> list[dict[str, Any]]:
        url, body = self._init(post)
        first = [] if post.privacy == "draft" else [
            step("POST", f"{self.api}/v2/post/publish/creator_info/query/",
                 "check that the account allows this privacy")]
        return [*first, step("POST", url, "open the upload", body=body),
                step("PUT", "{upload_url}", "send the chunks in order", count=self._chunks(post.file.size)[1]),
                step("POST", f"{self.api}/v2/post/publish/status/fetch/", "wait for the inbox draft or the post")]

    def _api(self, path: str, what: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """TikTok can answer 200 with an error code in the body, so the code decides."""
        payload = self.json("POST", f"{self.api}/v2/post/publish/{path}", what, body=body or {})
        code = (payload.get("error") or {}).get("code")
        if code != "ok":
            raise UploadError("operator_required", f"TikTok refused {what}: {code}", platform_code=code)
        return payload.get("data") or {}

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        if "publish_id" not in state:
            if post.privacy != "draft":
                creator = self._api("creator_info/query/", "creator info")
                allowed = creator.get("privacy_level_options") or []
                if post.privacy not in allowed:
                    raise UploadError("invalid_arguments", "this TikTok account does not offer that privacy level",
                                      allowed=allowed)
                state["creator"] = creator.get("creator_username")
            url, body = self._init(post)
            opened = self._api(url.split("/v2/post/publish/")[1], "upload start", body)
            state |= {"publish_id": opened["publish_id"], "chunks": 0, "expires": self.clock() + 3300,
                      "url": self.trusted(opened.get("upload_url"), "tiktokapis.com", "tiktok.com")}
            self.save(state)
        while state["chunks"] < self._chunks(post.file.size)[1] - 1:
            self._put(post, state)
            state["chunks"] += 1
            self.save(state)

    def _put(self, post: Post, state: dict[str, Any]) -> None:
        size = post.file.size
        chunk, count = self._chunks(size)
        first = state["chunks"] * chunk
        last = size - 1 if state["chunks"] == count - 1 else first + chunk - 1
        self.send_file("PUT", state["url"], "chunk upload", post, offset=first, length=last - first + 1,
                       headers={"Content-Range": f"bytes {first}-{last}/{size}"}, ok=(200, 201, 206))

    def _status(self, state: dict[str, Any]) -> dict[str, Any]:
        status = self._api("status/fetch/", "post status", {"publish_id": state["publish_id"]})
        if status.get("status") == "FAILED":
            raise MediaRejected("media_rejected", f"TikTok could not take the video: {status.get('fail_reason')}")
        return status

    def _sent(self, post: Post, state: dict[str, Any], status: dict[str, Any]) -> Sent | None:
        done = status.get("status")
        if post.privacy == "draft" and done in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            return Sent(state["publish_id"], draft=True, notes=(
                "open the TikTok inbox notification to add the caption, choose the privacy and post",))
        if done == "PUBLISH_COMPLETE":
            posts = status.get("publicaly_available_post_id") or []
            url = None
            if posts and state.get("creator"):
                url = f"https://www.tiktok.com/@{state['creator']}/video/{posts[0]}"
            return Sent(str(posts[0]) if posts else state["publish_id"], url)
        return None

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        """The last chunk completes the file, which makes TikTok create the draft or the post."""
        self._put(post, state)
        for delay in poll_delays(limit=300):
            self.sleep(delay)
            try:
                sent = self._sent(post, state, self._status(state))
            except MediaRejected:
                raise
            except UploadError:
                break  # every byte is acknowledged, so a failed status read must not undo that
            if sent:
                return sent
        return Sent(state["publish_id"], draft=post.privacy == "draft",
                    notes=("TikTok has the file and is still processing it",))

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        status = self._status(state)
        if status.get("status") == "PROCESSING_UPLOAD" and int(status.get("uploaded_bytes") or 0) < post.file.size:
            return None
        return self._sent(post, state, status) or Sent(state["publish_id"], draft=post.privacy == "draft")


class Dailymotion(Channel):
    platform = "dailymotion"
    token_env = "DAILYMOTION_ACCESS_TOKEN"
    token_help = "API v2 token with video.manage; it lasts 30 minutes"
    target_env = "DAILYMOTION_PROFILE_ID"
    target_help = "profile id of the channel"
    privacy = ("public", "private")
    docs = ("https://developers.dailymotion.com/guides/upload/",
            "https://developers.dailymotion.com/reference/create-profile-video")
    api = "https://api.dailymotion.com"
    needs_kids_answer = True
    DESCRIPTION = 3000

    def needs_synthetic_answer(self, post: Post) -> bool:
        return True

    def check_target(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", self.target):
            raise UploadError("invalid_arguments", f"{self.target_env} must be a profile id")

    def steps(self, post: Post) -> list[dict[str, Any]]:
        return [step("POST", f"{self.api}/v2/files/upload_sessions", "get an upload URL"),
                step("POST", "{upload_url}", "send the file"),
                step("POST", f"{self.api}/v2/profiles/{self.target or '{profile id}'}/videos", "create the video",
                     body=self._video(post, "{url}"))]

    def _video(self, post: Post, url: str) -> dict[str, Any]:
        video = {"title": post.title, "visibility": post.privacy, "is_for_kids": post.made_for_kids,
                 "is_ai_altered": bool(post.synthetic), "source": {"file_url": url}}
        if post.description:
            video["description"] = post.description
        if post.tags:
            video["tags"] = list(post.tags)
        return video

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        if len(post.title) > 255 or len(post.description or "") > self.DESCRIPTION:
            raise UploadError("invalid_arguments", "Dailymotion takes 255 title and 3000 description characters")
        if "url" in state:
            return
        session = self.json("POST", f"{self.api}/v2/files/upload_sessions", "upload session")
        target = self.trusted(session.get("upload_url"), "dailymotion.com")
        stored = self.send_file("POST", target, "file upload", post, headers={}, form={}).json()
        if not isinstance(stored, dict) or not stored.get("url"):
            raise UploadError("api_error", "Dailymotion returned no file URL", platform_message=str(
                (stored or {}).get("error") or "")[:400])
        state["url"] = self.trusted(stored["url"], "dailymotion.com")
        self.save(state)

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        made = self.json("POST", f"{self.api}/v2/profiles/{self.target}/videos", "video creation",
                         body=self._video(post, state["url"]))
        video = made.get("video_id") or made.get("id")
        if not video:
            raise UploadError("api_error", "Dailymotion returned no video id")
        return Sent(str(video), f"https://www.dailymotion.com/video/{video}")


class PeerTube(Channel):
    platform = "peertube"
    token_env = "PEERTUBE_ACCESS_TOKEN"
    token_help = "OAuth token of an account on the instance; it lasts one day"
    target_env = "PEERTUBE_CHANNEL"
    target_help = "instance address and numeric channel id, e.g. https://peertube.example#3"
    privacy = ("public", "unlisted", "private", "internal")
    docs = ("https://docs.joinpeertube.org/api-rest-reference/api/video.html",)
    CHUNK = 16 * 1024 * 1024

    def check_target(self) -> None:
        parts = urlsplit(self.target)
        if parts.scheme != "https" or not parts.hostname or parts.path.strip("/") or not parts.fragment.isdigit():
            raise UploadError("invalid_arguments", f"{self.target_env} must be {self.target_help}")

    def _loggable(self, host: str, path: str) -> str | None:
        return path

    def _parts(self) -> tuple[str, int]:
        origin, _, channel = self.target.partition("#")
        return origin.rstrip("/"), int(channel or 0)

    def _chunk(self, size: int) -> int:
        return max(self.CHUNK, -(-size // 10_000))  # no chunk may be under 1/10,000 of the file

    def _video(self, post: Post) -> dict[str, Any]:
        video: dict[str, Any] = {"name": post.title, "channelId": self._parts()[1], "filename": post.file.name,
                                 "privacy": self.privacy.index(post.privacy) + 1}
        if post.description:
            video["description"] = post.description
        if post.tags:
            video["tags"] = list(post.tags)
        return video

    def steps(self, post: Post) -> list[dict[str, Any]]:
        url = f"{self._parts()[0] or '{instance}'}/api/v1/videos/upload-resumable"
        return [step("POST", url, "open the upload", body=self._video(post)),
                step("PUT", f"{url}?upload_id={{id}}", "send the chunks in order; the last one creates the video",
                     count=-(-post.file.size // self._chunk(post.file.size)))]

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        url = f"{self._parts()[0]}/api/v1/videos/upload-resumable"
        if "upload_id" not in state:
            opened = self.call("POST", url, "upload start", body=self._video(post), headers={
                **self.auth(), "X-Upload-Content-Length": str(post.file.size), "X-Upload-Content-Type": post.mime})
            upload_id = parse_qs(urlsplit(opened.headers.get("location", "")).query).get("upload_id", [""])[0]
            if not upload_id:
                raise UploadError("api_error", "PeerTube returned no upload id")
            state |= {"upload_id": upload_id, "chunks": 0}
            self.save(state)
        while (state["chunks"] + 1) * self._chunk(post.file.size) < post.file.size:
            self._put(post, state)
            # A session lives for an hour after its last chunk.
            state |= {"chunks": state["chunks"] + 1, "expires": self.clock() + 3300}
            self.save(state)

    def _put(self, post: Post, state: dict[str, Any]) -> Any:
        size, chunk = post.file.size, self._chunk(post.file.size)
        first = state["chunks"] * chunk
        last = min(first + chunk, size) - 1
        query = urlencode({"upload_id": state["upload_id"]})
        return self.send_file(
            "PUT", f"{self._parts()[0]}/api/v1/videos/upload-resumable?{query}", "chunk upload", post, offset=first,
            length=last - first + 1, ok=(200, 308), headers={
                **self.auth(), "Content-Type": "application/octet-stream",
                "Content-Range": f"bytes {first}-{last}/{size}"})

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        video = (self._put(post, state).json() or {}).get("video") or {}
        if not video.get("uuid"):
            raise UploadError("api_error", "PeerTube returned no video id")
        short = quote(video.get("shortUUID") or video["uuid"], safe="")
        return Sent(str(video["uuid"]), f"{self._parts()[0]}/w/{short}")
