"""Direct publishing of Reels to Instagram and to a Facebook Page through the Graph API.

Sources, accessed 2026-12-22:
https://developers.facebook.com/docs/instagram-platform/content-publishing/,
https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media,
https://developers.facebook.com/docs/video-api/guides/reels-publishing/
"""

from __future__ import annotations

import re
from typing import Any

from .common import UploadError
from .direct import Channel, MediaRejected, Post, Sent, poll_delays, step

GRAPH = "https://graph.facebook.com/v27.0"
RUPLOAD = "rupload.facebook.com"


class GraphChannel(Channel):
    api = GRAPH
    recovers = True

    def needs_synthetic_answer(self, post: Post) -> bool:
        return True

    def check_target(self) -> None:
        if not re.fullmatch(r"\d+", self.target):
            raise UploadError("invalid_arguments", f"{self.target_env} must be the numeric id")

    def _transfer(self, url: str, post: Post, offset: int = 0) -> None:
        reply = self.send_file("POST", self.trusted(url, RUPLOAD), "video transfer", post, offset=offset, headers={
            "Authorization": f"OAuth {self.token}", "offset": str(offset), "file_size": str(post.file.size),
            "Content-Type": "application/octet-stream"}).json()
        if not isinstance(reply, dict) or reply.get("success") is not True:
            raise UploadError("transfer_incomplete", f"{self.platform} did not confirm the video transfer")

    def _permalink(self, object_id: str, field: str) -> str | None:
        """The public link when the platform already has one; a post without it is still a post."""
        try:
            link = self.json("GET", f"{GRAPH}/{object_id}?fields={field}", "permalink lookup").get(field)
        except UploadError:
            return None
        if not isinstance(link, str) or not link:
            return None
        return f"https://www.facebook.com{link}" if link.startswith("/") else link


class Instagram(GraphChannel):
    platform = "instagram"
    token_env = "INSTAGRAM_ACCESS_TOKEN"
    token_help = "Facebook Login token with instagram_basic, instagram_content_publish and pages_read_engagement"
    target_env = "INSTAGRAM_USER_ID"
    target_help = "numeric id of the Instagram professional account"
    privacy = ("public",)
    text_limit = 2200
    docs = ("https://developers.facebook.com/docs/instagram-platform/content-publishing/",)

    def steps(self, post: Post) -> list[dict[str, Any]]:
        user = f"{GRAPH}/{self.target or '{user id}'}"
        return [step("POST", f"{user}/media", "create the Reel container", body=self._container(post)),
                step("POST", f"https://{RUPLOAD}/ig-api-upload/v27.0/{{container}}", "send the file"),
                step("GET", f"{GRAPH}/{{container}}?fields=status_code", "wait until FINISHED"),
                step("POST", f"{user}/media_publish", "publish the container", body={"creation_id": "{container}"})]

    @staticmethod
    def _container(post: Post) -> dict[str, Any]:
        return {"media_type": "REELS", "upload_type": "resumable", "caption": post.text,
                "is_ai_generated": bool(post.synthetic)}

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        if not state.get("transferred"):
            # A container takes the file once, so an interrupted transfer gets a new one.
            made = self.json("POST", f"{GRAPH}/{self.target}/media", "container creation", body=self._container(post))
            if not made.get("id") or not made.get("uri"):
                raise UploadError("api_error", "Instagram returned no upload container")
            self._transfer(made["uri"], post)
            state |= {"container": str(made["id"]), "transferred": True, "expires": self.clock() + 23 * 3600}
            self.save(state)
        # Meta asks for at most one check a minute; short videos are ready before the first full minute.
        for _ in self.wait("the Reel", (10, 20, 30, *[60] * 10)):
            if self._status(state) == "FINISHED":
                return

    def _status(self, state: dict[str, Any]) -> Any:
        status = self.json("GET", f"{GRAPH}/{state['container']}?fields=status_code", "container status"
                           ).get("status_code")
        if status in ("ERROR", "EXPIRED"):
            raise MediaRejected("media_rejected", f"Instagram reports the container as {status}")
        return status

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        media = self.json("POST", f"{GRAPH}/{self.target}/media_publish", "publishing",
                          body={"creation_id": state["container"]}).get("id")
        if not media:
            raise UploadError("api_error", "Instagram returned no media id")
        return Sent(str(media), self._permalink(str(media), "permalink"))

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        if self._status(state) != "PUBLISHED":
            return None
        return Sent(state["container"], notes=("Instagram confirms the Reel is published but no longer says under "
                                               "which link; add it with `media ledger record`",))


class Facebook(GraphChannel):
    platform = "facebook"
    token_env = "FACEBOOK_PAGE_TOKEN"
    token_help = "Page access token with pages_show_list, pages_read_engagement and pages_manage_posts"
    target_env = "FACEBOOK_PAGE_ID"
    target_help = "numeric id of the Page"
    privacy = ("public", "draft")
    docs = ("https://developers.facebook.com/docs/video-api/guides/reels-publishing/",)

    def steps(self, post: Post) -> list[dict[str, Any]]:
        reels = f"{GRAPH}/{self.target or '{page id}'}/video_reels"
        return [step("POST", reels, "open the upload", body={"upload_phase": "start"}),
                step("POST", f"https://{RUPLOAD}/video-upload/v27.0/{{video}}", "send the file"),
                step("POST", reels, "publish the Reel", body=self._finish(post, "{video}")),
                step("GET", f"{GRAPH}/{{video}}?fields=permalink_url", "read the public link")]

    @staticmethod
    def _finish(post: Post, video: str) -> dict[str, Any]:
        return {"upload_phase": "finish", "video_id": video, "title": post.title, "description": post.text,
                "video_state": "DRAFT" if post.privacy == "draft" else "PUBLISHED",
                "is_ai_generated": bool(post.synthetic)}

    def _status(self, state: dict[str, Any]) -> dict[str, Any]:
        status = self.json("GET", f"{GRAPH}/{state['video']}?fields=status", "video status").get("status") or {}
        if status.get("video_status") in ("error", "expired"):
            raise MediaRejected("media_rejected", f"Facebook reports the video as {status['video_status']}")
        return status

    def upload(self, post: Post, state: dict[str, Any]) -> None:
        if state.get("transferred"):
            return
        offset = 0
        if "video" in state:
            phase = self._status(state).get("uploading_phase") or {}
            # Meta's reference spells the field this way.
            offset = int(phase.get("bytes_transfered") or phase.get("bytes_transferred") or 0)
        else:
            made = self.json("POST", f"{GRAPH}/{self.target}/video_reels", "upload start",
                             body={"upload_phase": "start"})
            if not made.get("video_id") or not made.get("upload_url"):
                raise UploadError("api_error", "Facebook returned no upload session")
            state |= {"video": str(made["video_id"]), "url": made["upload_url"], "expires": self.clock() + 23 * 3600}
            self.save(state)
        if offset < post.file.size:
            self._transfer(state["url"], post, offset)
        state["transferred"] = True
        self.save(state)

    def publish(self, post: Post, state: dict[str, Any]) -> Sent:
        reply = self.json("POST", f"{GRAPH}/{self.target}/video_reels", "publishing",
                          body=self._finish(post, state["video"]))
        if reply.get("success") is not True:
            raise UploadError("api_error", "Facebook did not confirm the Reel")
        return self._sent(post, state)

    def _sent(self, post: Post, state: dict[str, Any]) -> Sent:
        if post.privacy == "draft":
            return Sent(state["video"], draft=True, notes=("finish the draft in Meta Business Suite",))
        for delay in poll_delays(limit=20):
            link = self._permalink(state["video"], "permalink_url")
            if link:
                return Sent(state["video"], link)
            self.sleep(delay)
        return Sent(state["video"], notes=("Facebook is still processing the Reel and has no link yet",))

    def recover(self, post: Post, state: dict[str, Any]) -> Sent | None:
        phase = self._status(state).get("publishing_phase") or {}
        if phase.get("status") in (None, "not_started"):
            return None
        return self._sent(post, state)

