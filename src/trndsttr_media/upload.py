"""``media upload``: direct API publishing plus explicit WebBridge, agent-browser and ADB handoffs.

Every live step needs ``--execute --yes``; without them each command prints a
dry-run plan and sends nothing. Output is one JSON object rooted at
``{"success", "code", "message"}``. Browser and Android paths stop at attaching
or sharing the file: publication is always left to the operator, and no command
here claims a published video. The API surface publishes what the operator asked for with
an explicit ``--privacy`` and reports the platform's own answer.

Live steps are idempotent. Each one passes through the publish ledger
(``ledger.py``), keyed on platform, account and the sha256 of the file: bytes a
platform already acknowledged are not sent again, an interrupted API upload
continues in its open session, and an unknown outcome stops for the operator.
``--again`` is the explicit way to send a second copy.

Audio-only deliverables are recognised (``--kind audio``, or ffprobe for
``--kind auto``): wrap platforms refuse them with a wrapped-MP4 hint, and
Spotify audio is distributor/label-only, so it stops as ``operator_required``
and points at ``media release``. The YouTube Data API path is token-gated and
never asserts publication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import helper, ledger, media
from .clients import agent_browser as ab
from .clients import android as droid
from .clients import direct, meta, social, video_hosts, vimeo
from .clients import webbridge as wb
from .clients.common import (
    ENTRY_URLS,
    FALLBACKS_DOC,
    PLATFORMS,
    UploadError,
    build_disclosure,
    entry_url,
    exit_code_for,
    failure,
    host_allowed,
    media_file,
    require_confirmation,
    safe_host,
    success,
)
from .clients.http import Connect, default_connect
from .platforms import PlatformError, load_platform

try:  # optional: the YouTube Data API client lives in its own module (clients/youtube.py)
    from .clients import youtube
except ImportError as exc:  # the uploader still works; api --platform youtube reports unavailable
    if exc.name not in (f"{__package__}.clients", f"{__package__}.clients.youtube"):
        raise
    youtube = None

HANDOFF = ("operator reviews the attached file, sets title/privacy/audience in the platform UI and "
           "publishes; this tool never clicks publish and does not assert publication")
ANDROID_HANDOFF = ("user selects or confirms the app, authorizes in its UI, completes details and "
                   "confirms processing; the share intent alone is not an upload")
FILE_INPUT = "input[type=file]"

KINDS = ("auto", "video", "audio")
CHANNELS: dict[str, type[direct.Channel]] = {channel.platform: channel for channel in (
    video_hosts.TikTok, social.X, meta.Instagram, meta.Facebook, social.LinkedIn, social.Bluesky, social.Mastodon,
    social.Telegram, video_hosts.Dailymotion, video_hosts.PeerTube)}
DEFAULT_TOKEN_ENV = {"youtube": "YOUTUBE_ACCESS_TOKEN", "vimeo": "VIMEO_ACCESS_TOKEN",
                     **{name: channel.token_env for name, channel in CHANNELS.items()}}
TOKEN_VARIABLES = frozenset(DEFAULT_TOKEN_ENV.values()) | {
    channel.target_env for channel in CHANNELS.values() if channel.target_env}


def environment() -> helper.Environment:
    """The process environment; a token or target variable it lacks is asked of the token helper."""
    return helper.environment(TOKEN_VARIABLES)


YOUTUBE_CATEGORY_MUSIC = "10"
YOUTUBE_CHUNK_BYTES = 8 * 1024 * 1024
YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
YOUTUBE_DOCS = ["https://developers.google.com/youtube/v3/docs/videos/insert",
                "https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol"]
WRAP_HINT = "media render SONG --platform {platform} --cover ART --out OUT.mp4"
RELEASE_HINT = "media release --source DIR --platform {platform} --out DIR"
SPOTIFY_AUDIO_DOCS = ["https://support.spotify.com/us/artists/article/getting-music-on-spotify"]
DISTRIBUTOR_DOCS = {"spotify": SPOTIFY_AUDIO_DOCS}

# Music roles documented here for profiles that do not carry a `music` block yet. A
# profile's own `music.role` always wins; the fallback keeps audio gates truthful
# before every profile ships the block.
DOCUMENTED_MUSIC_ROLES = {
    "spotify": "distributor",
    "youtube": "wrap_video",
    "vimeo": "wrap_video",
    "pornhub": "unsupported",
    **{name: "wrap_video" for name in CHANNELS},
}

# Native APIs this tool does not drive. Each entry is an upstream capability or gate,
# not a placeholder; docs/FALLBACKS.md has the documented curl lifecycle.
API_UNAVAILABLE: dict[str, dict[str, Any]] = {
    "spotify": {
        "message": "Spotify ingests music only through distributors and labels; there is no public "
                   "audio upload API",
        "reason": "artist- and label-facing ingestion is distributor-only; build a distributor-ready "
                  "package with `media release` (audio, 3000x3000 cover, metadata CSV)",
        "docs": SPOTIFY_AUDIO_DOCS,
    },
    "pornhub": {
        "reason": "no public upload API is documented; use the operator-driven browser flow",
        "docs": [],
    },
}


@dataclass
class Deps:
    """Injectable side-effect boundaries (tests replace these; defaults touch the real host)."""

    env: dict[str, str] = field(default_factory=environment)
    vimeo_connect: Connect = default_connect
    vimeo_api_base: str = vimeo.API_BASE
    vimeo_allow_loopback_http: bool = False
    direct_connect: Connect = default_connect
    webbridge_opener: wb.Opener = wb.default_opener
    runner: ab.Runner = ab.default_runner
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.time
    ledger: ledger.Ledger = field(default_factory=ledger.Ledger)


@dataclass(frozen=True)
class Kind:
    """Resolved deliverable kind: the flag, or ffprobe's answer for ``--kind auto``."""

    kind: str
    source: str
    probe: dict[str, Any] | None = None

    def fields(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"kind": self.kind, "kind_source": self.source}
        if self.probe is not None:
            payload["probe"] = self.probe
        return payload


def _music_role(platform: str) -> str | None:
    """The optional ``music.role`` of the platform profile, else the documented mirror."""
    try:
        music = load_platform(platform).get("music")
    except (PlatformError, OSError):
        music = None
    if isinstance(music, dict) and music.get("role") in ("distributor", "wrap_video", "unsupported"):
        return str(music["role"])
    return DOCUMENTED_MUSIC_ROLES.get(platform)


def _music_advisory(platform: str) -> dict[str, Any]:
    """Status/inspect context: what a platform can ingest, without gating a read-only call."""
    role = _music_role(platform)
    if role is None:
        return {}
    music: dict[str, Any] = {"role": role,
                             "audio_ingestion": "distributor" if role == "distributor" else "none"}
    if role == "distributor":
        music["release_hint"] = RELEASE_HINT.format(platform=platform)
    elif role == "wrap_video":
        music["wrap_hint"] = WRAP_HINT.format(platform=platform)
    return {"music": music}


def _resolve_kind(args: argparse.Namespace, *, probe: bool) -> Kind:
    """Resolve ``--kind``. ``auto`` probes the file; an unprobeable file keeps the video path."""
    if args.kind != "auto":
        return Kind(args.kind, "flag")
    if not probe or not args.file:
        return Kind("video", "unverified")
    try:
        info = media.probe(Path(args.file).expanduser())
    except (media.MediaError, OSError):
        return Kind("video", "unverified")
    boxes = {"has_video": media.video_stream(info) is not None,
             "has_audio": media.audio_stream(info) is not None}
    kind = "video" if boxes["has_video"] or not boxes["has_audio"] else "audio"
    return Kind(kind, "probe", boxes)


def _music_gate(platform: str, kind: Kind) -> None:
    """Refuse a deliverable the platform cannot ingest, before any page or process is touched."""
    role = _music_role(platform)
    if role == "distributor":
        if kind.kind == "audio":
            details: dict[str, Any] = {"platform": platform,
                                       "release_hint": RELEASE_HINT.format(platform=platform),
                                       **kind.fields()}
            docs = DISTRIBUTOR_DOCS.get(platform)
            if docs:
                details["docs"] = docs
            raise UploadError(
                "operator_required",
                f"{platform} ingests audio only through distributors and labels; no upload input exists "
                "on this surface", **details)
        raise UploadError("invalid_arguments", f"{platform} accepts audio deliverables, not video",
                          platform=platform, **kind.fields())
    if role == "wrap_video" and kind.kind == "audio":
        raise UploadError(
            "invalid_arguments",
            f"{platform} has no audio-only upload input; publish audio as a video wrapped on a still cover",
            platform=platform, hint=WRAP_HINT.format(platform=platform), **kind.fields())
    if role == "unsupported" and kind.kind == "audio":
        raise UploadError("invalid_arguments", f"{platform} does not accept music deliverables",
                          platform=platform, **kind.fields())


# --------------------------------------------------------------------------- parser

def _deliverable_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--kind", choices=KINDS, default="auto",
                        help="deliverable kind; auto probes the file and infers audio when it has no "
                             "video stream")
    parser.add_argument("--json", action="store_true", help="JSON output (upload always prints JSON)")


def _live_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--execute", action="store_true", help="perform the live step (default: dry run)")
    parser.add_argument("--yes", action="store_true", help="confirm the live step; required with --execute")
    parser.add_argument("--metadata-file",
                        help="media metadata JSON; only its synthetic_media declaration is read")
    parser.add_argument("--ack-disclosure", action="store_true",
                        help="acknowledge the synthetic-media operator step; does not set the platform field")
    parser.add_argument("--account", default=ledger.DEFAULT_ACCOUNT, metavar="LABEL",
                        help="label of the channel or account, so one file can go to several (default: "
                             f"{ledger.DEFAULT_ACCOUNT})")
    parser.add_argument("--again", action="store_true",
                        help="send a second copy although the publish ledger already records this file")


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(
        "upload", help="native API upload or explicit browser/Android handoff",
        description="Upload via a native API (Vimeo tus) or attach/share a file through WebBridge, "
                    "agent-browser or ADB. Dry run unless --execute --yes. See docs/FALLBACKS.md.")
    surfaces = parser.add_subparsers(dest="upload_surface", metavar="SURFACE", required=True)

    api = surfaces.add_parser("api", help="native platform API: every platform but Pornhub and Spotify",
                              description="Native API upload. `media channels` lists the token, target and "
                                          "privacy values of each platform. Pornhub and Spotify have no upload "
                                          "API and report 'unavailable'.")
    api.add_argument("--platform", required=True, choices=PLATFORMS)
    api.add_argument("--file", required=True, help="local media file")
    api.add_argument("--title", help="video title, or the first line of the post")
    api.add_argument("--description")
    api.add_argument("--privacy",
                     help="Vimeo privacy.view (anybody/contacts/disable/nobody/password/unlisted/users) "
                          "or YouTube public|unlisted|private; the other platforms' values are in "
                          "`media channels`")
    api.add_argument("--metadata-json", help="JSON object with documented keys: name, description, "
                                             "privacy{view,embed,download}, password")
    api.add_argument("--token-env",
                     help="environment variable holding the access token (never printed); `media channels` "
                          "shows the default, e.g. VIMEO_ACCESS_TOKEN")
    api.add_argument("--target", help="where on the platform to post: page, chat, server or author id; "
                                      "default from the variable `media channels` shows")
    api.add_argument("--tags", metavar="FILE.json",
                     help="JSON list of strings, for YouTube, Dailymotion and PeerTube")
    api.add_argument("--category-id",
                     help=f"YouTube categoryId (default {YOUTUBE_CATEGORY_MUSIC}: Music)")
    api.add_argument("--synthetic-media", choices=("true", "false"),
                     help="answer the platform's AI disclosure field; required wherever the API has one, so "
                          "the operator, not the tool, answers it")
    api.add_argument("--made-for-kids", choices=("true", "false"),
                     help="answer Dailymotion's required audience question")
    api.add_argument("--check-status", action="store_true",
                     help="after a verified transfer, read the native upload/transcode status once")
    _live_flags(api)
    _deliverable_flags(api)

    for name, helptext in (("webbridge", "Kimi WebBridge daemon (user's browser)"),
                           ("agent-browser", "agent-browser CLI (isolated session)")):
        sp = surfaces.add_parser(name, help=helptext,
                                 description=f"{helptext}: status (read-only), inspect (open the official "
                                             "upload page in an owned tab and report file inputs), attach "
                                             "(set the file on the input; needs --execute --yes).")
        sp.add_argument("action", choices=("status", "inspect", "attach"))
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--file", help="local media file (attach)")
        sp.add_argument("--entry-url", help="override the official upload URL (https, platform host only)")
        sp.add_argument("--selector", help="explicit file-input selector observed by 'inspect'")
        if name == "webbridge":
            sp.add_argument("--daemon-url", default=wb.DEFAULT_DAEMON)
            sp.add_argument("--session", default=wb.DEFAULT_SESSION)
        else:
            sp.add_argument("--agent-browser", dest="agent_browser_bin", default="agent-browser")
            sp.add_argument("--headed", action="store_true", help="show the window for manual login")
            sp.add_argument("--executable-path", help="browser binary, e.g. /usr/bin/chromium")
        _live_flags(sp)
        _deliverable_flags(sp)

    an = surfaces.add_parser("android", help="ADB share-intent handoff",
                             description="status (read-only) or share: push the file to "
                                         "/sdcard/Download/trndsttr-media, resolve its MediaStore content "
                                         "URI and start ACTION_SEND. The user completes the upload in the app.")
    an.add_argument("action", choices=("status", "share"))
    an.add_argument("--file", help="local media file (share); audio-only files are rejected")
    an.add_argument("--package", default=droid.YOUTUBE_PACKAGE, help="target app package")
    an.add_argument("--any-app", action="store_true", help="do not pin a package; Android shows its resolver")
    an.add_argument("--device", help="adb serial; required when several devices are ready")
    an.add_argument("--adb", default="adb")
    an.add_argument("--andypip", help="andypip executable for status (default: andypip on PATH)")
    _live_flags(an)
    _deliverable_flags(an)
    return parser


# --------------------------------------------------------------------------- entry points

def run_upload(args: argparse.Namespace, deps: Deps | None = None) -> int:
    result = execute_upload(args, deps or Deps())
    json.dump(result, sys.stdout, indent=2, sort_keys=False)
    sys.stdout.write("\n")
    return exit_code_for(result)


def _disclosure_platform(args: argparse.Namespace) -> str | None:
    """The platform whose disclosure profile applies to this surface."""
    if args.upload_surface == "android":
        if not args.any_app and args.package == droid.YOUTUBE_PACKAGE:
            return "youtube"
        return None
    return args.platform


def _load_disclosure(args: argparse.Namespace) -> dict[str, Any] | None:
    """Read --metadata-file and build the sanitized declaration, if one is declared."""
    if args.metadata_file is None:
        return None
    metadata = _load_metadata(args.metadata_file, "--metadata-file")
    return build_disclosure(metadata, _disclosure_platform(args), args.ack_disclosure)


def _ledger_platform(args: argparse.Namespace) -> str:
    if args.upload_surface == "android":
        return _disclosure_platform(args) or f"android:{'any' if args.any_app else args.package}"
    return args.platform


def _settled(entry: dict[str, Any], surface: str) -> dict[str, Any] | None:
    """The result for a file whose earlier attempt leaves nothing to send, else None."""
    state = entry.get("state")
    shown = ledger.public_entry(entry)
    if state in ledger.DONE:
        return success("already_uploaded", "these exact bytes are already on the platform; nothing was sent",
                       platform=entry.get("platform"), url=entry.get("url"), remote_id=entry.get("remote_id"),
                       ledger=shown)
    if state == "partial" and (entry.get("surface") == surface or entry.get("platform") in CHANNELS):
        return None  # continue it; a direct client's unfinished upload is not visible to anyone
    if state == "creating" and entry.get("surface") == surface and entry.get("resume"):
        channel = CHANNELS.get(str(entry.get("platform")))
        if channel is not None and channel.recovers:
            return None  # the client asks the platform what happened
    if state == "handed_off":
        return failure("already_handed_off", "this file was already handed to the platform UI; finish it there "
                       "and run `media ledger record`, or pass --again if that handoff was abandoned",
                       platform=entry.get("platform"), ledger=shown)
    return failure("reconcile_required", "an earlier upload ended without a clear answer and may exist on the "
                   "platform; check the account, then run `media ledger record` or pass --again",
                   platform=entry.get("platform"), remote_id=entry.get("remote_id"), ledger=shown)


def _run_surface(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    """Run one surface; a live step holds the file's ledger slot and may settle without sending."""
    handler = {"api": _api, "webbridge": _webbridge, "agent-browser": _agent_browser,
               "android": _android}[args.upload_surface]
    sends = (args.platform in DEFAULT_TOKEN_ENV if args.upload_surface == "api"
             else args.action in ("attach", "share"))
    if not sends:
        return handler(args, deps, None)
    file, platform = media_file(args.file), _ledger_platform(args)
    if not require_confirmation(args.execute, args.yes):
        result = handler(args, deps, None)
        entry = deps.ledger.peek(platform, args.account, file.path, file.size)
        if entry is not None:
            result["ledger"] = ledger.public_entry(entry)
        return result
    with deps.ledger.attempt(platform, args.account, file.path, file.size, args.upload_surface,
                             again=args.again) as attempt:
        if attempt.previous:
            _same_target(args, deps, attempt.previous)
        settled = _settled(attempt.previous, args.upload_surface) if attempt.previous else None
        return settled or handler(args, deps, attempt)


def _same_target(args: argparse.Namespace, deps: Deps, entry: dict[str, Any]) -> None:
    """One account label stands for one page, chat or server; a second one needs its own label."""
    if args.upload_surface != "api" or args.platform not in CHANNELS:
        return
    before, target = entry.get("target"), _target(args, deps)
    if before and target and before != target:
        raise UploadError("invalid_arguments", f"account {args.account!r} already stands for another target on "
                          f"{args.platform}; pass a different --account for this one",
                          recorded_target=before, target=target)


def _target(args: argparse.Namespace, deps: Deps) -> str:
    return (args.target or deps.env.get(CHANNELS[args.platform].target_env or "") or "").strip()


def _was_refused(exc: UploadError) -> bool:
    """True when the platform answered with a definite refusal, so nothing was created."""
    status = exc.details.get("http_status")
    return isinstance(status, int) and 400 <= status < 500


def _digest(metadata: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()


def _resume_warnings(attempt: ledger.Attempt, metadata: dict[str, Any]) -> list[str]:
    previous = attempt.previous or {}
    if attempt.resume and previous.get("metadata_sha256") != _digest(metadata):
        return ["resumed an upload that was opened with different metadata; the platform keeps the earlier "
                "title, description and privacy, so edit them there"]
    return []


def execute_upload(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    disclosure = None
    try:
        disclosure = _load_disclosure(args)
        if disclosure is not None and args.execute and not args.ack_disclosure:
            raise UploadError(
                "disclosure_unacknowledged",
                "the metadata file declares synthetic media; pass --ack-disclosure to confirm the "
                "operator step (it does not set the platform field)",
            )
        result = _run_surface(args, deps)
    except UploadError as exc:
        result = exc.result()
    if disclosure is not None:
        result["synthetic_media"] = disclosure
        if result.get("code") == "dry_run" and not disclosure.get("acknowledged"):
            result["message"] += "; add --ack-disclosure to acknowledge the synthetic-media operator step"
    return result


# --------------------------------------------------------------------------- API

def _load_json(path: str, flag: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UploadError("invalid_arguments", f"{flag} unreadable: {type(exc).__name__}") from None


def _load_metadata(path: str, flag: str) -> dict[str, Any]:
    data = _load_json(path, flag)
    if not isinstance(data, dict):
        raise UploadError("invalid_arguments", f"{flag} must hold a JSON object")
    return data


def _synthetic_choice(args: argparse.Namespace) -> bool | None:
    """--synthetic-media, or the declaration the operator acknowledged; the two may not disagree."""
    flag = None if args.synthetic_media is None else args.synthetic_media == "true"
    declared = _load_disclosure(args) is not None
    if declared and flag is False:
        raise UploadError("invalid_arguments", "the metadata file declares synthetic media, but "
                          "--synthetic-media is false", field="status.containsSyntheticMedia")
    return True if declared and args.ack_disclosure else flag


def _api(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    if args.platform == "youtube":
        return _youtube_api(args, deps, attempt)
    if args.platform in CHANNELS:
        return _direct_api(args, deps, attempt)
    if args.platform != "vimeo":
        info = API_UNAVAILABLE[args.platform]
        return failure("unavailable",
                       info.get("message", f"{args.platform} API upload is not implemented by this tool"),
                       platform=args.platform, evidence="unavailable", reason=info["reason"],
                       upstream_docs=info["docs"], see=FALLBACKS_DOC)
    media = media_file(args.file)
    kind = _resolve_kind(args, probe=True)
    _music_gate(args.platform, kind)
    if media.size > vimeo.MAX_BYTES:
        raise UploadError("invalid_arguments", "file exceeds Vimeo's documented 300 GB maximum")
    token_env = args.token_env or DEFAULT_TOKEN_ENV["vimeo"]
    live = require_confirmation(args.execute, args.yes)
    extra = _load_metadata(args.metadata_json, "--metadata-json") if args.metadata_json else None
    metadata = vimeo.build_metadata(args.title, args.description, args.privacy, extra)
    token_present = bool(deps.env.get(token_env))
    if not live:
        return success("dry_run", "no request sent; rerun with --execute --yes to upload",
                       platform="vimeo", file={"name": media.name, "bytes": media.size},
                       token_env=token_env, token_env_present=token_present,
                       requests=vimeo.plan(media, metadata, token_env, args.check_status),
                       docs=vimeo.DOCS, **kind.fields())
    if "view" not in (metadata.get("privacy") or {}):
        raise UploadError("invalid_arguments", "--execute needs an explicit --privacy (or privacy.view)")
    token = deps.env.get(token_env)
    if not token:
        raise UploadError("operator_required", f"environment variable {token_env} is not set")
    client = vimeo.VimeoClient(token=token, api_base=deps.vimeo_api_base, connect=deps.vimeo_connect,
                               allow_loopback_http=deps.vimeo_allow_loopback_http)
    resume = attempt.resume
    video_uri = attempt.previous["remote_id"] if resume else None
    warnings = _resume_warnings(attempt, metadata)
    try:
        scopes = client.verify_scopes()
        if resume:
            link = resume["link"]
        else:
            attempt.save("creating")
            try:
                video_uri, link = client.create(media, metadata)
            except UploadError as exc:
                if _was_refused(exc):
                    attempt.clear()
                raise
            attempt.save("partial", remote_id=video_uri, resume={"link": link},
                         metadata_sha256=_digest(metadata))
        transfer = client.transfer(link, media, resume=bool(resume))
        attempt.save("uploaded", remote_id=video_uri, url=f"https://vimeo.com/{video_uri.rsplit('/', 1)[-1]}")
    except UploadError as exc:
        exc.details.setdefault("requests", client.log)
        if video_uri:
            exc.details["placeholder_uri"] = video_uri
            exc.details["note"] = "Vimeo created a placeholder; rerun the same command to continue it"
        if resume and exc.details.get("http_status") in (404, 410):
            exc.code, exc.message = "reconcile_required", "the interrupted Vimeo upload link is gone"
            exc.details["note"] = "check the placeholder in the account, then pass --again to start over"
        raise
    result = success("transfer_verified",
                     "Vimeo reported Upload-Offset equal to the file size; processing is asynchronous",
                     platform="vimeo", video_uri=video_uri, bytes=media.size, transfer=transfer,
                     granted_scopes=scopes, privacy_view=metadata["privacy"]["view"],
                     evidence="transfer_verified_by_upload_offset", publication="not_asserted",
                     requests=client.log, **kind.fields())
    if scopes is None:
        warnings.append("/oauth/verify reply had no 'scope' field; upload+edit scopes were not confirmed")
    if warnings:
        result["warnings"] = warnings
    if args.check_status:
        try:
            result["native_status"] = client.status(video_uri)
        except UploadError as exc:
            result["native_status"] = exc.result()
    return result


def _youtube_api(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    """YouTube Data API v3 resumable videos.insert, gated on an OAuth token."""
    media = media_file(args.file)
    kind = _resolve_kind(args, probe=True)
    _music_gate("youtube", kind)
    live = require_confirmation(args.execute, args.yes)
    if youtube is None:
        return failure("unavailable",
                       "the YouTube Data API client (clients.youtube) is not installed; nothing was sent",
                       platform="youtube", evidence="unavailable",
                       reason="videos.insert needs the optional clients.youtube module and an OAuth "
                              "token with the youtube.upload scope",
                       upstream_docs=YOUTUBE_DOCS, see=FALLBACKS_DOC)
    token_env = args.token_env or DEFAULT_TOKEN_ENV["youtube"]
    token = deps.env.get(token_env)
    if not token:
        return failure("unavailable", f"environment variable {token_env} is not set; nothing was sent",
                       platform="youtube", token_env=token_env, token_env_present=False,
                       evidence="unavailable",
                       reason="videos.insert needs an OAuth access token with the youtube.upload scope",
                       upstream_docs=YOUTUBE_DOCS, see=FALLBACKS_DOC)
    synthetic = _synthetic_choice(args)
    if synthetic is None:
        raise UploadError("disclosure_unacknowledged",
                          "YouTube needs an explicit containsSyntheticMedia declaration; pass "
                          "--synthetic-media true|false (true for realistic altered or synthetic "
                          "content, false only when the operator confirms it is not)",
                          field="status.containsSyntheticMedia", see=FALLBACKS_DOC)
    fields: dict[str, Any] = {"category_id": args.category_id or YOUTUBE_CATEGORY_MUSIC,
                              "contains_synthetic_media": synthetic}
    if args.tags is not None:
        fields["tags"] = _load_json(args.tags, "--tags")
    if args.privacy is not None:
        fields["privacy"] = args.privacy
    metadata = youtube.build_metadata(args.title, args.description, **fields)
    request = {"method": "POST", "url": YOUTUBE_UPLOAD_URL,
               "query": {"uploadType": "resumable", "part": "snippet,status"},
               "chunk_bytes": YOUTUBE_CHUNK_BYTES,
               "headers": {"Authorization": f"Bearer <from ${token_env}>"}}
    if not live:
        return success("dry_run", "no request sent; rerun with --execute --yes to upload",
                       platform="youtube", file={"name": media.name, "bytes": media.size},
                       token_env=token_env, token_env_present=True, metadata=metadata,
                       request=request, docs=YOUTUBE_DOCS, **kind.fields())
    warnings = _resume_warnings(attempt, metadata)
    uploaded = youtube.upload(
        media, metadata, token, session=(attempt.resume or {}).get("session"),
        on_session=lambda session: attempt.save("partial", resume={"session": session},
                                                metadata_sha256=_digest(metadata)))
    video_id = uploaded.get("video_id") if isinstance(uploaded, dict) else None
    if not video_id:
        raise UploadError("transfer_incomplete",
                          "YouTube returned no video id; the upload is not verified",
                          response={k: uploaded.get(k) for k in ("video_id", "upload_status")})
    attempt.save("uploaded", remote_id=video_id, url=f"https://www.youtube.com/watch?v={video_id}")
    result = success("upload_accepted",
                     "YouTube accepted the resumable upload and returned a video id; processing and "
                     "publication are not asserted",
                     platform="youtube", video_id=video_id,
                     upload_status=uploaded.get("upload_status"), bytes=media.size,
                     metadata=metadata, token_env=token_env, evidence="upload_accepted_by_api",
                     publication="not_asserted", **kind.fields())
    if warnings:
        result["warnings"] = warnings
    if args.check_status:
        try:
            result["native_status"] = youtube.poll_status(video_id, token)
        except UploadError as exc:
            result["native_status"] = exc.result()
    return result


def _direct_post(args: argparse.Namespace, channel: direct.Channel, file: Any, live: bool
                 ) -> tuple[direct.Post, list[str]]:
    """Check the request against the platform before anything is sent."""
    name, profile = args.platform, load_platform(args.platform)
    title = (args.title or "").strip()
    if not title:
        raise UploadError("invalid_arguments", "a title is required (--title)")
    if profile["max_bytes"] and file.size > profile["max_bytes"]:
        raise UploadError("invalid_arguments", f"the file is larger than {name} accepts",
                          bytes=file.size, limit=profile["max_bytes"])
    if args.privacy not in (None, *channel.privacy):
        raise UploadError("invalid_arguments", f"--privacy for {name} must be one of {', '.join(channel.privacy)}")
    if live and args.privacy is None:
        raise UploadError("invalid_arguments",
                          f"--execute needs an explicit --privacy: {', '.join(channel.privacy)}")
    tags = _load_json(args.tags, "--tags") if args.tags else []
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise UploadError("invalid_arguments", "--tags must hold a JSON list of strings")
    text, warnings = direct.compose_text(channel, title, args.description, channel.text_limit)
    try:
        info = media.probe(file.path)
        stream = media.video_stream(info) or {}
        longest, seconds = profile["max_duration_seconds"], (info.get("format") or {}).get("duration")
    except (media.MediaError, OSError):
        stream, longest, seconds = {}, None, None
    if longest and seconds and float(seconds) > longest:
        raise UploadError("invalid_arguments", f"the video is longer than {name} accepts",
                          seconds=float(seconds), limit=longest)
    synthetic = _synthetic_choice(args)
    post = direct.Post(file=file, title=title, text=text, description=args.description or None,
                       privacy=args.privacy or channel.privacy[0], tags=tuple(tags), synthetic=synthetic,
                       made_for_kids=None if args.made_for_kids is None else args.made_for_kids == "true",
                       width=stream.get("width"), height=stream.get("height"))
    if synthetic is None and live and channel.needs_synthetic_answer(post):
        raise UploadError("disclosure_unacknowledged", f"{name} has an AI disclosure field; pass "
                          "--synthetic-media true|false", see=FALLBACKS_DOC,
                          field=profile["generation"]["disclosure"]["field"])
    if synthetic and not channel.needs_synthetic_answer(post):
        warnings.append(f"this {name} upload carries no AI disclosure field; say it in the post text")
    if post.made_for_kids is None and live and channel.needs_kids_answer:
        raise UploadError("invalid_arguments", f"{name} requires an answer to --made-for-kids true|false")
    return post, warnings


def _direct_api(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    """Publish through a platform client that follows ``clients/direct.py``."""
    file = media_file(args.file)
    kind = _resolve_kind(args, probe=True)
    _music_gate(args.platform, kind)
    live = require_confirmation(args.execute, args.yes)
    token_env = args.token_env or DEFAULT_TOKEN_ENV[args.platform]
    channel = CHANNELS[args.platform](token=deps.env.get(token_env, ""), target=_target(args, deps),
                                      connect=deps.direct_connect, sleep=deps.sleep, clock=deps.clock)
    if channel.target:
        channel.check_target()
    post, warnings = _direct_post(args, channel, file, live)
    common: dict[str, Any] = {"platform": args.platform, "privacy": args.privacy, "text": post.text}
    if warnings:
        common["warnings"] = warnings
    if not live:
        return success("dry_run", "no request sent; rerun with --execute --yes to publish", **common,
                       file={"name": file.name, "bytes": file.size}, token_env=token_env,
                       token_env_present=bool(channel.token), target_env=channel.target_env,
                       target=channel.target or None, privacy_values=list(channel.privacy),
                       requests=channel.steps(post), docs=list(channel.docs), **kind.fields())
    if not channel.token:
        raise UploadError("operator_required", f"environment variable {token_env} is not set", platform=args.platform,
                          needs=channel.token_help, docs=list(channel.docs))
    if channel.target_env and not channel.target:
        raise UploadError("operator_required", f"--target or {channel.target_env} is needed", platform=args.platform,
                          needs=channel.target_help)
    try:
        sent = direct.send(channel, post, attempt, target=channel.target or None)
    except UploadError as exc:
        exc.details.setdefault("platform", args.platform)
        exc.details.setdefault("requests", channel.log)
        raise
    notes = [*warnings, *sent.notes]
    if notes:
        common["warnings"] = notes
    return success("draft_sent" if sent.draft else "published",
                   "the platform holds a draft; finish it there, then run `media ledger record`" if sent.draft else
                   "the platform accepted the post", **common, remote_id=sent.remote_id, url=sent.url,
                   bytes=file.size, evidence="accepted_by_api",
                   publication="draft" if sent.draft else "accepted_by_platform",
                   requests=channel.log, **kind.fields())


def channel_map(env: dict[str, str]) -> list[dict[str, Any]]:
    """What each platform needs for direct publishing, and whether this shell already has it."""
    rows = []
    for name in PLATFORMS:
        if name in API_UNAVAILABLE:
            rows.append({"platform": name, "direct": False, "ready": False,
                         "reason": API_UNAVAILABLE[name]["reason"], "docs": API_UNAVAILABLE[name]["docs"]})
            continue
        channel, token_env = CHANNELS.get(name), DEFAULT_TOKEN_ENV[name]
        target_env = channel.target_env if channel else None
        missing = [key for key in (token_env, target_env) if key and not env.get(key)]
        row: dict[str, Any] = {"platform": name, "direct": True, "ready": not missing, "missing": missing,
                               "token_env": token_env}
        helped = sorted(key for key in (token_env, target_env) if key in getattr(env, "from_helper", ()))
        refused = {key: getattr(env, "refused", {}).get(key) for key in missing if key in getattr(env, "refused", {})}
        if helped:
            row["from_token_helper"] = helped
        if refused:
            row["token_helper"] = refused
        if channel is None:
            row |= {"privacy": list(vimeo.PRIVACY_VIEWS if name == "vimeo" else ("public", "unlisted", "private")),
                    "after_lost_answer": "resume", "docs": [vimeo.DOCS] if name == "vimeo" else YOUTUBE_DOCS}
        else:
            row |= {"token": channel.token_help, "target_env": target_env, "target": channel.target_help,
                    "privacy": list(channel.privacy), "text_limit": channel.text_limit,
                    "after_lost_answer": "ask the platform" if channel.recovers else "stop for the operator",
                    "docs": list(channel.docs)}
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- WebBridge

def _attach_gate(args: argparse.Namespace) -> tuple[Any, bool]:
    if args.action != "attach":
        if args.execute or args.yes:
            raise UploadError("invalid_arguments", "--execute/--yes only apply to attach")
        return None, False
    return media_file(args.file), require_confirmation(args.execute, args.yes)


def _webbridge(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    client = wb.WebBridgeClient(daemon_url=args.daemon_url, session=args.session, opener=deps.webbridge_opener)
    if args.action == "status":
        if args.execute or args.yes:
            raise UploadError("invalid_arguments", "--execute/--yes only apply to attach")
        raw = client.status()
        daemon = {k: raw.get(k) for k in ("running", "extension_connected", "version", "port",
                                          "update_available") if k in raw}
        tabs = (client.command("list_tabs") or {}).get("tabs", [])
        ready = bool(raw.get("running")) and bool(raw.get("extension_connected"))
        return (success if ready else failure)(
            "ready" if ready else "operator_required",
            "WebBridge daemon and extension connected" if ready else "WebBridge extension not connected",
            platform=args.platform, session=args.session, daemon=daemon,
            session_tabs=[{"host": safe_host(t.get("url")), "borrowed": t.get("borrowed")} for t in tabs],
            entry_url=ENTRY_URLS[args.platform], navigation="none", **_music_advisory(args.platform))
    media, live = _attach_gate(args)
    kind = _resolve_kind(args, probe=args.action == "attach")
    if args.action == "attach":
        _music_gate(args.platform, kind)
    url = entry_url(args.platform, args.entry_url)
    if args.action == "attach" and not live:
        return success("dry_run", "nothing sent; rerun with --execute --yes to attach the file",
                       platform=args.platform, session=args.session, entry_url=url,
                       file={"name": media.name, "bytes": media.size},
                       steps=["find_tab or navigate(newTab) in the owned session",
                              "snapshot + read-only file-input probe",
                              f"upload(selector, files=[file]) with --selector or the single {FILE_INPUT}"],
                       handoff_required=HANDOFF, **kind.fields())
    try:
        tab = client.command("find_tab", {"url": url})
        opened = "reused_session_tab"
    except UploadError as exc:
        if exc.code != "transport_error":
            raise
        tab = client.command("navigate", {"url": url, "newTab": True, "group_title": "trndsttr-media upload"})
        opened = "new_tab"
    snap = client.command("snapshot") or {}
    page = {"host": safe_host(snap.get("url") or (tab or {}).get("url")), "title": snap.get("title"),
            "tab": opened, "borrowed": bool((tab or {}).get("borrowed"))}
    if not host_allowed(args.platform, snap.get("url")):
        raise UploadError("operator_required", "page left the platform host (login, consent or redirect); "
                          "complete it in the browser, then rerun", page=page)
    inputs = client.file_inputs()
    selector = _choose_selector(args.selector, len(inputs), lambda s: client.selector_count(s) == 1,
                                page=page, file_inputs=inputs)
    if args.action == "inspect":
        return success("inspected", f"one usable file input: {selector}", platform=args.platform,
                       page=page, file_inputs=inputs, selector=selector, session=args.session,
                       **_music_advisory(args.platform))
    data = client.command("upload", {"selector": selector, "files": [str(media.path)]}) or {}
    if not data.get("success") or data.get("fileCount") != 1:
        raise UploadError("transport_error", "WebBridge upload did not report exactly one attached file",
                          daemon_data={"success": data.get("success"), "fileCount": data.get("fileCount")})
    attempt.save("handed_off")
    # Upload widgets often consume and clear the input on its change event, so an
    # empty input afterwards is reported, not treated as failure.
    attached = client.attached_files(selector)
    holds = attached == [{"name": media.name, "size": media.size}]
    return success("attached", "file set on the page's file input; the platform UI now owns the upload",
                   platform=args.platform, page=page, selector=selector, file_count=1,
                   input_after_attach=attached, input_holds_file=holds,
                   evidence="attach_reported_by_webbridge", publication="not_asserted",
                   handoff_required=HANDOFF, **kind.fields())


def _choose_selector(explicit: str | None, count: int, present: Callable[[str], bool], **context: Any) -> str:
    if explicit:
        if not present(explicit):
            raise UploadError("selector_required", "--selector matched nothing on the page", **context)
        return explicit
    if count == 1:
        return FILE_INPUT
    reason = ("no file input on the page; open the upload dialog in the browser, then inspect again"
              if count == 0 else f"{count} file inputs; pass --selector for the intended one")
    raise UploadError("selector_required", reason, **context)


# --------------------------------------------------------------------------- agent-browser

def _agent_browser(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    session = f"trndsttr-media-{args.platform}"
    browser = ab.AgentBrowser(session=session, binary=args.agent_browser_bin, headed=args.headed,
                              executable_path=args.executable_path, runner=deps.runner)
    media, live = _attach_gate(args)
    kind = _resolve_kind(args, probe=args.action == "attach")
    if args.action == "attach":
        _music_gate(args.platform, kind)
    url = entry_url(args.platform, args.entry_url)
    browser.resolve()
    close_cmd = [args.agent_browser_bin, "--session", session, "close"]
    if args.action == "status":
        version = browser.version()
        read = browser.run("read", url, "--max-output", "2000")
        content = str(read.get("content", ""))
        return success("ready", "agent-browser present; entry page fetched over HTTP (no browser launch)",
                       platform=args.platform, session=session, version=version, entry_url=url,
                       entry_read={"chars": len(content), "first_line": content.split("\n", 1)[0][:200]},
                       commands=browser.commands, **_music_advisory(args.platform))
    if args.action == "attach" and not live:
        return success("dry_run", "nothing launched; rerun with --execute --yes to attach the file",
                       platform=args.platform, session=session, entry_url=url,
                       file={"name": media.name, "bytes": media.size},
                       commands=[browser._argv("open", url), browser._argv("get", "count", FILE_INPUT),
                                 browser._argv("upload", args.selector or FILE_INPUT, str(media.path))],
                       handoff_required=HANDOFF, **kind.fields())
    opened = browser.run("open", url)
    page = {"host": safe_host(opened.get("url")), "title": opened.get("title")}
    if not host_allowed(args.platform, opened.get("url")):
        raise UploadError("operator_required", "page left the platform host (login or redirect); rerun with "
                          "--headed, sign in manually in that window, then inspect again",
                          page=page, close_command=close_cmd, commands=browser.commands)
    count = int(browser.run("get", "count", FILE_INPUT).get("count", 0))
    selector = _choose_selector(args.selector, count,
                                lambda s: int(browser.run("get", "count", s).get("count", 0)) == 1,
                                page=page, file_input_count=count, commands=browser.commands)
    if args.action == "inspect":
        return success("inspected", f"one usable file input: {selector}", platform=args.platform,
                       session=session, page=page, file_input_count=count, selector=selector,
                       close_command=close_cmd, commands=browser.commands, **_music_advisory(args.platform))
    browser.run("upload", selector, str(media.path))
    attempt.save("handed_off")
    return success("attached", "agent-browser set the file on the input; the platform UI owns the upload",
                   platform=args.platform, session=session, page=page, selector=selector,
                   evidence="attach_reported_by_agent_browser", publication="not_asserted",
                   handoff_required=HANDOFF, close_command=close_cmd, commands=browser.commands,
                   **kind.fields())


# --------------------------------------------------------------------------- Android

def _android(args: argparse.Namespace, deps: Deps, attempt: ledger.Attempt | None) -> dict[str, Any]:
    adb = droid.Adb(binary=args.adb, device=args.device, runner=deps.runner, sleep=deps.sleep)
    package = None if args.any_app else args.package
    if args.action == "status":
        if args.execute or args.yes:
            raise UploadError("invalid_arguments", "--execute/--yes only apply to share")
        adb.resolve()
        andypip = droid.andypip_status(args.andypip, deps.runner)
        try:
            device = adb.select_device()
        except UploadError as exc:
            exc.details["andypip"] = andypip
            raise
        targets = adb.send_targets("video/mp4")
        return success("ready", "device reachable (read-only checks)", device=device, sdk=adb.sdk(),
                       package=package, package_installed=bool(package and adb.package_path(package)),
                       send_targets_video_mp4=targets,
                       package_accepts_send=bool(package and any(t.startswith(package + "/") for t in targets)),
                       andypip=andypip, commands=adb.commands)
    media = media_file(args.file)
    kind = _resolve_kind(args, probe=True)
    if kind.kind == "audio":
        pinned = None if args.any_app else args.package
        target = "youtube" if pinned == droid.YOUTUBE_PACKAGE else "<id>"
        details = dict(kind.fields(), hint=WRAP_HINT.format(platform=target))
        if target != "<id>":
            details["platform"] = target
        raise UploadError("invalid_arguments",
                          "audio-only files have no music upload surface through ACTION_SEND; the ADB "
                          "handoff targets a video app", **details)
    adb.resolve()
    mime = droid.video_mime(media)
    live = require_confirmation(args.execute, args.yes)
    device = adb.select_device()
    if package and not adb.package_path(package):
        raise UploadError("unavailable", f"{package} is not installed on {device}", commands=adb.commands)
    targets = adb.send_targets(mime)
    if package and not any(t.startswith(package + "/") for t in targets):
        raise UploadError("unavailable", f"{package} registers no ACTION_SEND activity for {mime} on this "
                          "device; nothing was pushed", send_targets=targets, commands=adb.commands)
    if not targets:
        raise UploadError("unavailable", f"no app accepts ACTION_SEND for {mime}", commands=adb.commands)
    name = droid.remote_name(media)
    if not live:
        return success("dry_run", "nothing pushed; rerun with --execute --yes to push and share",
                       device=device, package=package, mime=mime, send_targets=targets,
                       remote_path=f"{droid.REMOTE_DIR}/{name}",
                       steps=["adb push", "MEDIA_SCANNER_SCAN_FILE broadcast", "content query for MediaStore _id",
                              "am start ACTION_SEND with content:// EXTRA_STREAM"],
                       handoff_required=ANDROID_HANDOFF, commands=adb.commands, **kind.fields())
    remote = adb.push(media, name)
    uri = adb.content_uri(name)
    if uri is None:
        raise UploadError("content_uri_unresolved", "MediaStore did not index the pushed file; no intent "
                          "was started (file:// is not sent)", remote_path=remote, commands=adb.commands)
    started = adb.start_send(uri, mime, package)
    if not started["started"]:
        raise UploadError("transport_error", "am start did not report Status: ok", intent=started,
                          remote_path=remote, commands=adb.commands)
    attempt.save("handed_off")
    return success("share_started", "ACTION_SEND started with a MediaStore content URI", device=device,
                   package=package, content_uri=uri, remote_path=remote, intent=started,
                   evidence="intent_started", publication="not_asserted",
                   handoff_required=ANDROID_HANDOFF, commands=adb.commands, **kind.fields())
