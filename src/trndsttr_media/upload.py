"""``media upload``: native API upload plus explicit WebBridge, agent-browser and ADB handoffs.

Every live step needs ``--execute --yes``; without them each command prints a
dry-run plan and sends nothing. Output is one JSON object rooted at
``{"success", "code", "message"}``. Browser and Android paths stop at attaching
or sharing the file: publication is always left to the operator, and no command
here claims a published video.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .clients import agent_browser as ab
from .clients import android as droid
from .clients import vimeo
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

HANDOFF = ("operator reviews the attached file, sets title/privacy/audience in the platform UI and "
           "publishes; this tool never clicks publish and does not assert publication")
ANDROID_HANDOFF = ("user selects or confirms the app, authorizes in its UI, completes details and "
                   "confirms processing; the share intent alone is not an upload")
FILE_INPUT = "input[type=file]"

# Native APIs this tool does not drive. Each entry is an upstream capability or gate,
# not a placeholder; docs/FALLBACKS.md has the documented curl lifecycle.
API_UNAVAILABLE: dict[str, dict[str, Any]] = {
    "youtube": {
        "reason": "YouTube Data API videos.insert needs a Google OAuth client and user consent for "
                  "the youtube.upload scope; not implemented locally",
        "docs": ["https://developers.google.com/youtube/v3/docs/videos/insert",
                 "https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol"],
    },
    "tiktok": {
        "reason": "TikTok Content Posting API needs an approved app with the video.publish scope; "
                  "content from unaudited clients is restricted to private viewing; not implemented locally",
        "docs": ["https://developers.tiktok.com/doc/content-posting-api-get-started",
                 "https://developers.tiktok.com/doc/content-posting-api-reference-direct-post"],
    },
    "x": {
        "reason": "X API v2 chunked media upload plus POST /2/tweets needs a user-context token with "
                  "media.write and tweet.write; not implemented locally (official CLI: xurl media upload)",
        "docs": ["https://docs.x.com/x-api/media/quickstart/media-upload-chunked",
                 "https://github.com/xdevplatform/xurl"],
    },
    "pornhub": {
        "reason": "no public upload API is documented; use the operator-driven browser flow",
        "docs": [],
    },
}


@dataclass
class Deps:
    """Injectable side-effect boundaries (tests replace these; defaults touch the real host)."""

    env: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    vimeo_connect: vimeo.Connect = vimeo.default_connect
    vimeo_api_base: str = vimeo.API_BASE
    vimeo_allow_loopback_http: bool = False
    webbridge_opener: wb.Opener = wb.default_opener
    runner: ab.Runner = ab.default_runner
    sleep: Callable[[float], None] = droid.time.sleep


# --------------------------------------------------------------------------- parser

def _live_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--execute", action="store_true", help="perform the live step (default: dry run)")
    parser.add_argument("--yes", action="store_true", help="confirm the live step; required with --execute")
    parser.add_argument("--metadata-file",
                        help="media metadata JSON; only its synthetic_media declaration is read")
    parser.add_argument("--ack-disclosure", action="store_true",
                        help="acknowledge the synthetic-media operator step; does not set the platform field")


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(
        "upload", help="native API upload or explicit browser/Android handoff",
        description="Upload via a native API (Vimeo tus) or attach/share a file through WebBridge, "
                    "agent-browser or ADB. Dry run unless --execute --yes. See docs/FALLBACKS.md.")
    surfaces = parser.add_subparsers(dest="upload_surface", metavar="SURFACE", required=True)

    api = surfaces.add_parser("api", help="native platform API (Vimeo implemented)",
                              description="Native API upload. Only Vimeo tus is implemented; other "
                                          "platforms report 'unavailable' with their upstream docs.")
    api.add_argument("--platform", required=True, choices=PLATFORMS)
    api.add_argument("--file", required=True, help="local media file")
    api.add_argument("--title", help="video title (Vimeo 'name')")
    api.add_argument("--description")
    api.add_argument("--privacy", choices=vimeo.PRIVACY_VIEWS,
                     help="Vimeo privacy.view; required with --execute unless set in --metadata-json")
    api.add_argument("--metadata-json", help="JSON object with documented keys: name, description, "
                                             "privacy{view,embed,download}, password")
    api.add_argument("--token-env", default="VIMEO_ACCESS_TOKEN",
                     help="environment variable holding the access token (never printed)")
    api.add_argument("--check-status", action="store_true",
                     help="after a verified transfer, GET the video once for upload/transcode status")
    _live_flags(api)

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

    an = surfaces.add_parser("android", help="ADB share-intent handoff",
                             description="status (read-only) or share: push the file to "
                                         "/sdcard/Download/trndsttr-media, resolve its MediaStore content "
                                         "URI and start ACTION_SEND. The user completes the upload in the app.")
    an.add_argument("action", choices=("status", "share"))
    an.add_argument("--file", help="local video file (share)")
    an.add_argument("--package", default=droid.YOUTUBE_PACKAGE, help="target app package")
    an.add_argument("--any-app", action="store_true", help="do not pin a package; Android shows its resolver")
    an.add_argument("--device", help="adb serial; required when several devices are ready")
    an.add_argument("--adb", default="adb")
    an.add_argument("--andypip", help="andypip executable for status (default: andypip on PATH)")
    _live_flags(an)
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


def execute_upload(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    handlers = {"api": _api, "webbridge": _webbridge, "agent-browser": _agent_browser, "android": _android}
    disclosure = None
    try:
        disclosure = _load_disclosure(args)
        if disclosure is not None and args.execute and not args.ack_disclosure:
            raise UploadError(
                "disclosure_unacknowledged",
                "the metadata file declares synthetic media; pass --ack-disclosure to confirm the "
                "operator step (it does not set the platform field)",
            )
        result = handlers[args.upload_surface](args, deps)
    except UploadError as exc:
        result = exc.result()
    if disclosure is not None:
        result["synthetic_media"] = disclosure
        if result.get("code") == "dry_run" and not disclosure.get("acknowledged"):
            result["message"] += "; add --ack-disclosure to acknowledge the synthetic-media operator step"
    return result


# --------------------------------------------------------------------------- API

def _load_metadata(path: str, flag: str) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UploadError("invalid_arguments", f"{flag} unreadable: {type(exc).__name__}") from None
    if not isinstance(data, dict):
        raise UploadError("invalid_arguments", f"{flag} must hold a JSON object")
    return data


def _api(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    if args.platform != "vimeo":
        info = API_UNAVAILABLE[args.platform]
        return failure("unavailable", f"{args.platform} API upload is not implemented by this tool",
                       platform=args.platform, evidence="unavailable", reason=info["reason"],
                       upstream_docs=info["docs"], see=FALLBACKS_DOC)
    media = media_file(args.file)
    if media.size > vimeo.MAX_BYTES:
        raise UploadError("invalid_arguments", "file exceeds Vimeo's documented 300 GB maximum")
    live = require_confirmation(args.execute, args.yes)
    extra = _load_metadata(args.metadata_json, "--metadata-json") if args.metadata_json else None
    metadata = vimeo.build_metadata(args.title, args.description, args.privacy, extra)
    token_present = bool(deps.env.get(args.token_env))
    if not live:
        return success("dry_run", "no request sent; rerun with --execute --yes to upload",
                       platform="vimeo", file={"name": media.name, "bytes": media.size},
                       token_env=args.token_env, token_env_present=token_present,
                       requests=vimeo.plan(media, metadata, args.token_env, args.check_status),
                       docs=vimeo.DOCS)
    if "view" not in (metadata.get("privacy") or {}):
        raise UploadError("invalid_arguments", "--execute needs an explicit --privacy (or privacy.view)")
    token = deps.env.get(args.token_env)
    if not token:
        raise UploadError("operator_required", f"environment variable {args.token_env} is not set")
    client = vimeo.VimeoClient(token=token, api_base=deps.vimeo_api_base, connect=deps.vimeo_connect,
                               allow_loopback_http=deps.vimeo_allow_loopback_http)
    video_uri = None
    try:
        scopes = client.verify_scopes()
        video_uri, link = client.create(media, metadata)
        transfer = client.transfer(link, media)
    except UploadError as exc:
        exc.details.setdefault("requests", client.log)
        if video_uri:
            exc.details["placeholder_uri"] = video_uri
            exc.details["note"] = "Vimeo created a placeholder; resume or delete it in the account"
        raise
    result = success("transfer_verified",
                     "Vimeo reported Upload-Offset equal to the file size; processing is asynchronous",
                     platform="vimeo", video_uri=video_uri, bytes=media.size, transfer=transfer,
                     granted_scopes=scopes, privacy_view=metadata["privacy"]["view"],
                     evidence="transfer_verified_by_upload_offset", publication="not_asserted",
                     requests=client.log)
    if scopes is None:
        result["warnings"] = ["/oauth/verify reply had no 'scope' field; upload+edit scopes were not confirmed"]
    if args.check_status:
        try:
            result["native_status"] = client.status(video_uri)
        except UploadError as exc:
            result["native_status"] = exc.result()
    return result


# --------------------------------------------------------------------------- WebBridge

def _attach_gate(args: argparse.Namespace) -> tuple[Any, bool]:
    if args.action != "attach":
        if args.execute or args.yes:
            raise UploadError("invalid_arguments", "--execute/--yes only apply to attach")
        return None, False
    return media_file(args.file), require_confirmation(args.execute, args.yes)


def _webbridge(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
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
            entry_url=ENTRY_URLS[args.platform], navigation="none")
    media, live = _attach_gate(args)
    url = entry_url(args.platform, args.entry_url)
    if args.action == "attach" and not live:
        return success("dry_run", "nothing sent; rerun with --execute --yes to attach the file",
                       platform=args.platform, session=args.session, entry_url=url,
                       file={"name": media.name, "bytes": media.size},
                       steps=["find_tab or navigate(newTab) in the owned session",
                              "snapshot + read-only file-input probe",
                              f"upload(selector, files=[file]) with --selector or the single {FILE_INPUT}"],
                       handoff_required=HANDOFF)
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
                       page=page, file_inputs=inputs, selector=selector, session=args.session)
    data = client.command("upload", {"selector": selector, "files": [str(media.path)]}) or {}
    if not data.get("success") or data.get("fileCount") != 1:
        raise UploadError("transport_error", "WebBridge upload did not report exactly one attached file",
                          daemon_data={"success": data.get("success"), "fileCount": data.get("fileCount")})
    # Upload widgets often consume and clear the input on its change event, so an
    # empty input afterwards is reported, not treated as failure.
    attached = client.attached_files(selector)
    holds = attached == [{"name": media.name, "size": media.size}]
    return success("attached", "file set on the page's file input; the platform UI now owns the upload",
                   platform=args.platform, page=page, selector=selector, file_count=1,
                   input_after_attach=attached, input_holds_file=holds,
                   evidence="attach_reported_by_webbridge", publication="not_asserted",
                   handoff_required=HANDOFF)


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

def _agent_browser(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    session = f"trndsttr-media-{args.platform}"
    browser = ab.AgentBrowser(session=session, binary=args.agent_browser_bin, headed=args.headed,
                              executable_path=args.executable_path, runner=deps.runner)
    media, live = _attach_gate(args)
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
                       commands=browser.commands)
    if args.action == "attach" and not live:
        return success("dry_run", "nothing launched; rerun with --execute --yes to attach the file",
                       platform=args.platform, session=session, entry_url=url,
                       file={"name": media.name, "bytes": media.size},
                       commands=[browser._argv("open", url), browser._argv("get", "count", FILE_INPUT),
                                 browser._argv("upload", args.selector or FILE_INPUT, str(media.path))],
                       handoff_required=HANDOFF)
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
                       close_command=close_cmd, commands=browser.commands)
    browser.run("upload", selector, str(media.path))
    return success("attached", "agent-browser set the file on the input; the platform UI owns the upload",
                   platform=args.platform, session=session, page=page, selector=selector,
                   evidence="attach_reported_by_agent_browser", publication="not_asserted",
                   handoff_required=HANDOFF, close_command=close_cmd, commands=browser.commands)


# --------------------------------------------------------------------------- Android

def _android(args: argparse.Namespace, deps: Deps) -> dict[str, Any]:
    adb = droid.Adb(binary=args.adb, device=args.device, runner=deps.runner, sleep=deps.sleep)
    adb.resolve()
    package = None if args.any_app else args.package
    if args.action == "status":
        if args.execute or args.yes:
            raise UploadError("invalid_arguments", "--execute/--yes only apply to share")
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
                       handoff_required=ANDROID_HANDOFF, commands=adb.commands)
    remote = adb.push(media, name)
    uri = adb.content_uri(name)
    if uri is None:
        raise UploadError("content_uri_unresolved", "MediaStore did not index the pushed file; no intent "
                          "was started (file:// is not sent)", remote_path=remote, commands=adb.commands)
    started = adb.start_send(uri, mime, package)
    if not started["started"]:
        raise UploadError("transport_error", "am start did not report Status: ok", intent=started,
                          remote_path=remote, commands=adb.commands)
    return success("share_started", "ACTION_SEND started with a MediaStore content URI", device=device,
                   package=package, content_uri=uri, remote_path=remote, intent=started,
                   evidence="intent_started", publication="not_asserted",
                   handoff_required=ANDROID_HANDOFF, commands=adb.commands)
