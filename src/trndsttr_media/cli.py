"""`media` command-line interface (argparse, stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__, compose, edit, generate, ledger, media, opentv, release, showcase, timeline
from .clients.amr import AMRClient
from .clients.common import PLATFORMS, UploadError, exit_code_for, media_file
from .platforms import FRAMES, PlatformError, load_platform

try:
    from . import publish, upload
except ImportError as exc:  # the uploader module is optional and owned by another writer
    if exc.name not in (__package__, f"{__package__}.upload"):
        raise
    publish = upload = None


def _emit(data: Any) -> None:
    json.dump(data, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


def _seconds(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if value < 0:
        raise argparse.ArgumentTypeError("seconds must be nonnegative")
    return value


def _read_json_file(path: str, label: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise media.MediaError(f"{label} file not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise media.MediaError(f"{label} file is not valid JSON: {exc}") from None


def _add_tools(parser: argparse.ArgumentParser, ffmpeg: bool = True) -> None:
    if ffmpeg:
        parser.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: ffmpeg on PATH)")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable (default: ffprobe on PATH)")


def _add_generate_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "generate", help="generate images or videos with AMR models",
        description="Generate media through the AMR router and write the asset plus a "
                    "<asset>.generation.json provenance manifest.")
    surfaces = parser.add_subparsers(dest="generate_kind", metavar="KIND", required=True)

    p = surfaces.add_parser("models", help="list models with image or video output",
                            description="List enabled AMR models that output images or videos.")
    p.add_argument("--kind", choices=("image", "video"), help="only models with this output kind")
    p.add_argument("--json", action="store_true", help="JSON output")

    def add_generation_options(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--prompt", required=True, help="generation prompt")
        sp.add_argument("--model", required=True, help="AMR model id (see 'generate models')")
        sp.add_argument("--out", required=True, type=Path, metavar="PATH", help="output asset path")
        sp.add_argument("--platform", help="platform id for target dimensions/format")
        sp.add_argument("--ref", dest="refs", type=Path, action="append", default=[], metavar="PATH",
                        help="reference image path (repeatable)")
        sp.add_argument("--seed", type=int, help="sampling seed")
        sp.add_argument("--json", action="store_true", help="JSON output")

    p = surfaces.add_parser("image", help="generate an image asset")
    add_generation_options(p)
    p.add_argument("--role", choices=("cover",), default="cover", help="asset role (default: cover)")

    p = surfaces.add_parser("video", help="generate a video asset")
    add_generation_options(p)
    p.add_argument("--duration", required=True, type=_seconds, metavar="SECONDS",
                   help="clip duration in seconds")

    p = surfaces.add_parser("import", help="bring in a clip made in the Muse app",
                            description="Copy a clip that the operator made in the Muse app and write the "
                                        "<asset>.generation.json manifest that the disclosure gate reads. No key, "
                                        "no request.")
    p.add_argument("clip", type=Path, metavar="CLIP", help="the file saved from the app")
    p.add_argument("--out", required=True, type=Path, metavar="PATH", help="output asset path")
    p.add_argument("--prompt", help="the prompt used in the app")
    p.add_argument("--model", default="muse-video-2.0", help="model used in the app (default: muse-video-2.0)")
    p.add_argument("--platform", help="platform id for target dimensions")
    p.add_argument("--json", action="store_true", help="JSON output")


def _add_compose_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "compose", help="compose a cover from a background and a local HTML template",
        description="Compose a platform cover from a background image and a local HTML template "
                    "rendered by headless Chromium, then write the asset plus a "
                    "<asset>.generation.json provenance manifest.")
    surfaces = parser.add_subparsers(dest="compose_kind", metavar="KIND", required=True)
    p = surfaces.add_parser("cover", help="compose a cover image")
    p.add_argument("--background", required=True, type=Path, metavar="PATH", help="background image path")
    p.add_argument("--title", required=True, help="cover title")
    p.add_argument("--subtitle", help="optional cover subtitle")
    p.add_argument("--template", default=compose.DEFAULT_TEMPLATE, metavar="NAME|PATH",
                   help=f"cover template name or .html path (default: {compose.DEFAULT_TEMPLATE})")
    p.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    p.add_argument("--out", required=True, type=Path, metavar="PATH", help="output cover path")
    p.add_argument("--chromium", help="chromium executable (default: first of "
                                      + ", ".join(compose.CHROMIUM_CANDIDATES) + ")")
    p.add_argument("--json", action="store_true", help="JSON output")


def _add_showcase_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "showcase", help="edit one set of recordings into a different video for each platform",
        description="Read a media-showcase spec and write one MP4 per cut: the app fills the frame, captions stay "
                    "clear of the platform's own buttons, and a voice line sets the length of its shot. "
                    "Warns when a cut misses its platform's length or opens on a still.")
    p.add_argument("spec", type=Path, metavar="SPEC", help="spec JSON; its files resolve beside it")
    p.add_argument("--out", required=True, type=Path, metavar="DIR", help="output directory, one <cut>.mp4 each")
    p.add_argument("--only", action="append", metavar="CUT", help="build only this cut; repeatable")
    p.add_argument("--chromium", help="chromium executable (default: first of "
                                      + ", ".join(compose.CHROMIUM_CANDIDATES) + ")")
    p.add_argument("--json", action="store_true", help="JSON output")
    p.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable")
    p.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable")


def _add_release_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "release", help="build a music release package for a platform",
        description="Discover audio files, title them from tags or file names, compose 3000px-class "
                    "covers and render either distributor audio or a static-cover MP4 per track. "
                    "Writes release.json, release.csv and SHA256SUMS; never uploads or publishes.")
    parser.add_argument("--source", required=True, type=Path, metavar="DIR",
                        help="folder with audio files (direct children unless --recursive)")
    parser.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    parser.add_argument("--out", required=True, type=Path, metavar="DIR", help="output package directory")
    _add_release_options(parser)
    _add_tools(parser)


def _add_release_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--artist", help="artist name written to release.csv")
    parser.add_argument("--background", metavar="PATH|auto",
                        help="cover background image, or 'auto' for a deterministic ffmpeg gradient")
    parser.add_argument("--cover-dir", type=Path, metavar="DIR",
                        help="folder of <title-slug>.jpg|png covers used before composing")
    parser.add_argument("--normalize", action="store_true", help="apply EBU R128 loudnorm per track")
    parser.add_argument("--recursive", action="store_true", help="include audio files in subdirectories")
    parser.add_argument("--overwrite", action="store_true", help="replace existing deliverables and covers")
    parser.add_argument("--json", action="store_true", help="JSON output")


def _add_metadata_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--platform", required=True, help="platform id")
    parser.add_argument("--title", required=True)
    parser.add_argument("--description")
    parser.add_argument("--chapters", metavar="FILE.json", help="JSON list of {time: 'MM:SS'|'HH:MM:SS', title}")
    parser.add_argument("--tags", metavar="FILE.json", help="JSON list of tag strings")
    parser.add_argument("--generated", action="append", default=[], metavar="MANIFEST",
                        help="generation manifest to declare (repeatable)")
    parser.add_argument("--out", required=True, metavar="FILE")
    parser.add_argument("--overwrite", action="store_true", help="replace an existing output file")


def _add_opentv_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "opentv", help="inspect, deliver and export OpenTV projects",
        description="Read OpenTV project folders or .opentv.zip archives (never executing or trusting "
                    "their paths), deliver their final video or audio through plan/render/verify/"
                    "metadata/release, and package an MP4 as an importable OpenTV project.")
    kinds = parser.add_subparsers(dest="opentv_kind", required=True, metavar="ACTION")
    source_help = "OpenTV project folder or .opentv.zip archive"
    asset_help = "project asset (relative path, asset id, name or file name; default: the final video)"

    p = kinds.add_parser("inspect", help="describe a project without extracting it")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    p.add_argument("--json", action="store_true", help="JSON output")

    p = kinds.add_parser("extract", help="safely extract an OpenTV archive")
    p.add_argument("source", metavar="SOURCE", help="OpenTV .zip archive")
    p.add_argument("--out", required=True, type=Path, metavar="DIR", help="destination project folder")
    p.add_argument("--overwrite", action="store_true", help="replace an existing non-empty destination")
    p.add_argument("--json", action="store_true", help="JSON output")

    p = kinds.add_parser("plan", help="plan a platform deliverable from a project asset")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    _add_opentv_plan_options(p, asset_help)
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = kinds.add_parser("render", help="render a verified deliverable from a project asset")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    _add_opentv_plan_options(p, asset_help)
    p.add_argument("--out", required=True, metavar="FILE", help="output file (.mp4 or .mov)")
    p.add_argument("--poster-out", metavar="PNG", help="also extract one poster frame (requires --poster-at)")
    p.add_argument("--overwrite", action="store_true", help="replace existing output files")
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p)

    p = kinds.add_parser("verify", help="check a project asset against a platform profile")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    p.add_argument("--platform", required=True, help="platform id")
    p.add_argument("--asset", metavar="NAME", help=asset_help)
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = kinds.add_parser("metadata", help="write validated platform metadata for a project asset")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    _add_metadata_options(p)
    p.add_argument("--asset", metavar="NAME", help=asset_help)
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = kinds.add_parser("release", help="build a music release package from project audio")
    p.add_argument("source", metavar="SOURCE", help=source_help)
    p.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    p.add_argument("--out", required=True, type=Path, metavar="DIR", help="output package directory")
    p.add_argument("--asset", metavar="NAME", help="one audio asset (default: every project audio asset)")
    _add_release_options(p)
    _add_tools(p)

    p = kinds.add_parser("export", help="package an MP4 or project final video as an OpenTV project")
    p.add_argument("input", metavar="INPUT", help="MP4 file, OpenTV project folder or .opentv.zip archive")
    p.add_argument("--out", required=True, type=Path, metavar="PATH",
                   help="output project folder, or a .zip path for an archive")
    p.add_argument("--name", help="project name (default: source project name or input file name)")
    p.add_argument("--description", help="project description")
    p.add_argument("--project-id", metavar="ID", help="project id (letters, digits, '-' and '_')")
    p.add_argument("--kind", choices=opentv.PROJECT_KINDS, help="project kind (default: video)")
    p.add_argument("--aspect-ratio", metavar="RATIO",
                   help=f"one of {', '.join(opentv.ASPECT_RATIOS)} (default: from the video dimensions)")
    p.add_argument("--asset", metavar="NAME", help=asset_help)
    p.add_argument("--overwrite", action="store_true", help="replace an existing output")
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)


def _add_opentv_plan_options(parser: argparse.ArgumentParser, asset_help: str) -> None:
    parser.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    parser.add_argument("--asset", metavar="NAME", help=asset_help)
    parser.add_argument("--frame", choices=FRAMES, help="output frame (default: the platform's default_frame)")
    parser.add_argument("--fit", choices=media.FITS, default="contain", help="geometry fit (default: contain)")
    parser.add_argument("--clip", metavar="START:DURATION", help="clip window in seconds, e.g. 2.5:30")
    parser.add_argument("--poster-at", type=_seconds, metavar="SECONDS",
                        help="poster frame time on the output timeline")


def _add_timeline_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "timeline", help="parse a timestamp script into a media-timeline manifest",
        description="Parse a compact [M]M:SS / HH:MM:SS timestamp script into a deterministic "
                    "media-timeline JSON document and optionally write it atomically.")
    parser.add_argument("script", metavar="SCRIPT", help="timestamp script text")
    parser.add_argument("--clip-end", type=int, metavar="SECONDS",
                        help="source end second for a script without a terminal sentinel timestamp")
    parser.add_argument("--include-unlabeled-chapters", action="store_true",
                        help="emit 'Untitled MM:SS' chapters for unlabeled marker spans")
    parser.add_argument("--out", metavar="FILE", help="write the timeline JSON atomically to FILE")
    parser.add_argument("--overwrite", action="store_true", help="replace an existing --out file")
    parser.add_argument("--json", action="store_true", help="JSON output (always JSON)")


def _add_edit_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "edit", help="render a timeline/style/SFX-driven edit of a video for a platform",
        description="Crop, fit, caption, flash, overlay and mix SFX in one FFmpeg pass and "
                    "write the deliverable plus <out>.manifest.json.")
    parser.add_argument("input", metavar="INPUT")
    parser.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    parser.add_argument("--out", required=True, metavar="FILE", help="output file (.mp4 or .mov)")
    parser.add_argument("--timeline", metavar="FILE", help="media-timeline JSON file")
    parser.add_argument("--style", metavar="FILE", help="media-style JSON file (requires --timeline)")
    parser.add_argument("--sfx", metavar="FILE", help="media-sfx JSON file")
    parser.add_argument("--crop", metavar="X:Y:W:H",
                        help="crop rectangle in displayed source coordinates")
    parser.add_argument("--frame", choices=FRAMES, help="output frame (default: the platform's default_frame)")
    parser.add_argument("--fit", choices=media.FITS, default="contain", help="geometry fit (default: contain)")
    parser.add_argument("--clip", metavar="START:DURATION", help="clip window in seconds; overrides timeline trim")
    parser.add_argument("--poster-at", type=_seconds, metavar="SECONDS",
                        help="poster frame time on the output timeline")
    parser.add_argument("--poster-out", metavar="PNG", help="also extract one poster frame (requires --poster-at)")
    parser.add_argument("--overwrite", action="store_true", help="replace existing output files")
    _add_tools(parser)


def _add_plan_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    parser.add_argument("--cover", type=Path, metavar="IMAGE",
                        help="cover image; its dimensions override the platform music cover target")
    parser.add_argument("--frame", choices=FRAMES, help="output frame (default: the platform's default_frame)")
    parser.add_argument("--fit", choices=media.FITS, default="contain", help="geometry fit (default: contain)")
    parser.add_argument("--clip", metavar="START:DURATION", help="clip window in seconds, e.g. 2.5:30")
    parser.add_argument("--poster-at", type=_seconds, metavar="SECONDS",
                        help="poster frame time on the output timeline")


def _add_publish_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "publish", help="render, describe and upload one source to every platform in a job file",
        description="Bring every platform of a media-publish-job up to date. Finished work is skipped, "
                    "interrupted uploads continue and one platform never blocks another, so rerun the "
                    "same command until it exits 0. Dry run unless --execute --yes. See docs/PUBLISH.md.")
    parser.add_argument("job", type=Path, metavar="JOB.json")
    parser.add_argument("--only", action="append", choices=PLATFORMS, metavar="PLATFORM",
                        help="only this platform (repeatable)")
    parser.add_argument("--execute", action="store_true", help="perform the uploads (default: dry run)")
    parser.add_argument("--yes", action="store_true", help="confirm the uploads; required with --execute")
    parser.add_argument("--ack-disclosure", action="store_true",
                        help="acknowledge the synthetic-media operator step on every platform")
    parser.add_argument("--again", action="store_true",
                        help="send a second copy although the publish ledger already records it")
    _add_tools(parser)


def _add_channels_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "channels", help="show what each platform needs for direct publishing and whether it is set",
        description="Print, for every platform, its token and target variables, privacy values, text limit and "
                    "documentation, and which variables this shell still lacks. Values are never printed.")
    parser.add_argument("--platform", choices=upload.PLATFORMS)


def _add_ledger_parser(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "ledger", help="show and maintain the record of what was uploaded where",
        description="The publish ledger keeps uploads idempotent. It lives in $TRNDSTTR_MEDIA_STATE, "
                    "else the XDG state directory, and always prints JSON without resume links.")
    actions = parser.add_subparsers(dest="ledger_action", required=True, metavar="ACTION")
    p = actions.add_parser("list", help="print the entries")
    p.add_argument("--platform", choices=PLATFORMS)
    p = actions.add_parser("import", help="seed the ledger from evidence files")
    p.add_argument("evidence", nargs="+", type=Path, metavar="EVIDENCE.json")
    p.add_argument("--account", default=ledger.DEFAULT_ACCOUNT, metavar="LABEL")
    for name, helptext in (("record", "record that a file is published at a URL"),
                           ("forget", "drop the entry of a file")):
        p = actions.add_parser(name, help=helptext)
        p.add_argument("--platform", required=True, choices=PLATFORMS)
        p.add_argument("--file", required=True)
        p.add_argument("--account", default=ledger.DEFAULT_ACCOUNT, metavar="LABEL")
        if name == "record":
            p.add_argument("--url", required=True, help="public permalink of the video")
    p = actions.add_parser("verify", help="check signed out that recorded URLs open")
    p.add_argument("--platform", choices=PLATFORMS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="media",
        description="Probe, plan, render, verify and describe platform media deliverables with FFmpeg.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("probe", help="print sanitized ffprobe stream/format fields")
    p.add_argument("input", metavar="INPUT")
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = sub.add_parser("plan", help="decide passthrough/remux/transcode for a platform")
    p.add_argument("input", metavar="INPUT")
    _add_plan_options(p)
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = sub.add_parser("render", help="render a verified deliverable and its manifest")
    p.add_argument("input", metavar="INPUT")
    _add_plan_options(p)
    p.add_argument("--out", required=True, metavar="FILE", help="output file (.mp4 or .mov)")
    p.add_argument("--poster-out", metavar="PNG", help="also extract one poster frame (requires --poster-at)")
    p.add_argument("--overwrite", action="store_true", help="replace existing output files")
    p.add_argument("--reuse", action="store_true",
                   help="do nothing when --out already is this exact render; replace it when it is outdated")
    p.add_argument("--normalize", action="store_true",
                   help="apply EBU R128 loudnorm to an audio deliverable")
    _add_tools(p)

    p = sub.add_parser("verify", help="check a file against a platform profile")
    p.add_argument("input", metavar="INPUT")
    p.add_argument("--platform", required=True, help="platform id")
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p, ffmpeg=False)

    p = sub.add_parser("loudness", help="measure EBU R128 loudness (ebur128 peak=true)")
    p.add_argument("input", metavar="INPUT")
    p.add_argument("--json", action="store_true", help="JSON output")
    _add_tools(p)

    p = sub.add_parser("metadata", help="write validated platform metadata JSON")
    p.add_argument("input", metavar="INPUT")
    _add_metadata_options(p)
    _add_tools(p, ffmpeg=False)

    _add_timeline_parser(sub)
    _add_edit_parser(sub)
    _add_compose_parser(sub)
    _add_showcase_parser(sub)
    _add_generate_parser(sub)
    _add_release_parser(sub)
    _add_opentv_parser(sub)
    if upload is not None:
        upload.add_parser(sub)
        _add_publish_parser(sub)
        _add_channels_parser(sub)
    _add_ledger_parser(sub)
    return parser


_IMAGE_CODECS = frozenset({"mjpeg", "png", "webp", "bmp", "gif", "tiff"})


def _cover_dims(path: Path, ffprobe: str) -> tuple[int, int]:
    info = media.probe(path, ffprobe)
    stream = media.video_stream(info)
    if stream is None or stream.get("codec_name") not in _IMAGE_CODECS:
        raise media.MediaError(f"--cover is not a still image: {path.name}")
    width, height = media.display_dims(stream)
    if width <= 0 or height <= 0:
        raise media.MediaError(f"--cover has no usable dimensions: {path.name}")
    return width, height


def _plan(args: argparse.Namespace) -> dict[str, Any]:
    platform = load_platform(args.platform)
    clip = media.parse_clip(args.clip) if args.clip is not None else None
    info = media.probe(Path(args.input), args.ffprobe)
    options: dict[str, Any] = {"frame": args.frame, "fit": args.fit, "clip": clip,
                               "poster_at": args.poster_at, "input_name": Path(args.input).name}
    if args.cover is not None:
        options["cover_dims"] = _cover_dims(Path(args.cover), args.ffprobe)
    return media.plan_media(info, platform, **options)


def cmd_probe(args: argparse.Namespace) -> int:
    info = media.probe(Path(args.input), args.ffprobe)
    if args.json:
        _emit(info)
        return 0
    fmt = info["format"]
    print(f"{Path(args.input).name}: {fmt.get('container')} ({fmt.get('format_name')}), "
          f"{fmt.get('duration')}s, {fmt.get('size')} bytes")
    for s in info["streams"]:
        if s.get("codec_type") == "video":
            print(f"  #{s.get('index')} video {s.get('codec_name')} {s.get('width')}x{s.get('height')} "
                  f"{s.get('pix_fmt')} {s.get('avg_frame_rate')} fps")
        elif s.get("codec_type") == "audio":
            print(f"  #{s.get('index')} audio {s.get('codec_name')} {s.get('sample_rate')} Hz "
                  f"{s.get('channels')} ch {s.get('channel_layout') or ''}".rstrip())
        else:
            print(f"  #{s.get('index')} {s.get('codec_type')} {s.get('codec_name')}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    plan = _plan(args)
    if args.json:
        _emit(plan)
        return 0
    _print_plan(plan)
    return 0


def _print_plan(plan: dict[str, Any]) -> None:
    d = plan["decisions"]
    print(f"action: {plan['action']}")
    print(f"frame: {d['frame']} {d['target']['width']}x{d['target']['height']} fit={d['fit']}")
    print(f"clip: {d['clip'] if d['clip'] else 'none'}")
    for reason in plan["reasons"]:
        print(f"  - {reason}")
    for warning in plan["warnings"]:
        print(f"  ! {warning}")
    for note in plan["skipped"]:
        print(f"  ? {note}")


def cmd_timeline(args: argparse.Namespace) -> int:
    doc = timeline.parse_script(
        args.script,
        clip_end=args.clip_end,
        include_unlabeled_chapters=args.include_unlabeled_chapters,
    )
    if args.out:
        out = Path(args.out)
        if out.exists() and not args.overwrite:
            raise media.MediaError(f"refusing to overwrite existing {out}; pass --overwrite")
        media.write_json_atomic(out, doc)
    _emit(doc)
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    clip = media.parse_clip(args.clip) if args.clip is not None else None
    code, report = edit.edit_media(
        Path(args.input), Path(args.out), platform,
        frame=args.frame, fit=args.fit, crop=args.crop, clip=clip,
        timeline=Path(args.timeline) if args.timeline else None,
        style=Path(args.style) if args.style else None,
        sfx=Path(args.sfx) if args.sfx else None,
        poster_at=args.poster_at,
        poster_out=Path(args.poster_out) if args.poster_out else None,
        overwrite=args.overwrite, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe,
    )
    _emit(report)
    if code != 0:
        print("media: error: edited output failed verification; no manifest written", file=sys.stderr)
    return code


def cmd_render(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    clip = media.parse_clip(args.clip) if args.clip is not None else None
    options: dict[str, Any] = {
        "frame": args.frame, "fit": args.fit, "clip": clip, "poster_at": args.poster_at,
        "poster_out": Path(args.poster_out) if args.poster_out else None,
        "overwrite": args.overwrite, "ffmpeg": args.ffmpeg, "ffprobe": args.ffprobe,
    }
    if args.cover is not None:
        options["cover"] = Path(args.cover)
    if args.normalize:
        options["normalize"] = True
    if args.reuse:
        options["reuse"] = True
    code, report = media.render(Path(args.input), Path(args.out), platform, **options)
    _emit(report)
    if code != 0:
        print("media: error: rendered output failed verification; no manifest written", file=sys.stderr)
    return code


def cmd_verify(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    info = media.probe(Path(args.input), args.ffprobe)
    role = (platform.get("music") or {}).get("role")
    audio_only = media.video_stream(info) is None
    if audio_only and role != "distributor":
        raise media.MediaError(
            "input has no video stream; this platform needs a rendered video "
            f"(media render INPUT --platform {platform['id']} --cover ART --out OUT.mp4)"
        )
    checks = media.verify_probe(info, platform, audio_only=audio_only)
    ok = all(c["ok"] for c in checks)
    if args.json:
        _emit({"kind": "media-verify", "schema_version": 1, "platform": platform["id"],
               "input": {"name": Path(args.input).name}, "ok": ok, "checks": checks})
    else:
        _print_checks(checks, ok)
    return 0 if ok else 1


def _print_checks(checks: list[dict[str, Any]], ok: bool) -> None:
    for c in checks:
        status = "SKIP" if c.get("skipped") else ("PASS" if c["ok"] else "FAIL")
        print(f"{status} {c['name']}: {c['detail']}")
    print("ok" if ok else "FAILED")


def cmd_loudness(args: argparse.Namespace) -> int:
    result = media.loudness(Path(args.input), args.ffmpeg, args.ffprobe)
    if args.json:
        _emit(result)
        return 0
    def fmt(value: Any, unit: str) -> str:
        return "-inf" if value is None else f"{value:.1f} {unit}"
    print(f"integrated: {fmt(result['integrated_lufs'], 'LUFS')}")
    print(f"range:      {fmt(result['loudness_range_lu'], 'LU')}")
    print(f"true peak:  {fmt(result['true_peak_dbfs'], 'dBFS')}")
    return 0


def _metadata_inputs(args: argparse.Namespace) -> tuple[Path, Any, Any, list[dict[str, Any]]]:
    out = Path(args.out)
    if out.exists() and not args.overwrite:
        raise media.MediaError(f"refusing to overwrite existing {out}; pass --overwrite")
    chapters = _read_json_file(args.chapters, "chapters") if args.chapters else None
    tags = _read_json_file(args.tags, "tags") if args.tags else None
    generated = [_read_json_file(path, "generation manifest") for path in args.generated]
    for path, manifest in zip(args.generated, generated):
        if not isinstance(manifest, dict):
            raise media.MediaError(f"generation manifest must be a JSON object: {path}")
    return out, chapters, tags, generated


def cmd_metadata(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    out, chapters, tags, generated = _metadata_inputs(args)
    info = media.probe(Path(args.input), args.ffprobe)
    options: dict[str, Any] = {"input_name": Path(args.input).name, "title": args.title,
                               "description": args.description, "chapters": chapters, "tags": tags}
    if generated:
        options["generated"] = generated
    doc = media.build_metadata(info, platform, **options)
    media.write_json_atomic(out, doc)
    _emit(doc)
    return 0


def cmd_compose(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    manifest = compose.compose_cover(
        platform, args.background, args.title, args.out,
        subtitle=args.subtitle, template=args.template, chromium=args.chromium,
    )
    if args.json:
        _emit(manifest)
        return 0
    output = manifest["output"]
    print(f"cover: {args.out} {output['width']}x{output['height']}")
    print(f"template: {manifest['model']}  synthetic: {manifest['synthetic']}  "
          f"sidecar: {args.out}.generation.json")
    return 0


def cmd_showcase(args: argparse.Namespace) -> int:
    report = showcase.build(args.spec, args.out, only=args.only, chromium=args.chromium,
                            ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
    if args.json:
        _emit(report)
        return 0
    for cut in report["cuts"]:
        print(f"{cut['cut']}: {args.out / cut['file']} {cut['seconds']:.1f}s for {cut['platform']}")
        for warning in cut["warnings"]:
            print(f"  warning: {warning}")
    return 0


def _background(args: argparse.Namespace) -> Path | str | None:
    background: Path | str | None = args.background
    if background is not None and background != release.AUTO_BACKGROUND:
        background = Path(background)
    return background


def cmd_release(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    code, report = release.build_release(
        args.source, platform, args.out,
        artist=args.artist, background=_background(args), cover_dir=args.cover_dir,
        normalize=args.normalize, recursive=args.recursive, overwrite=args.overwrite,
        ffmpeg=args.ffmpeg, ffprobe=args.ffprobe,
    )
    return _report_release(args, report, code)


def _report_release(args: argparse.Namespace, report: dict[str, Any], code: int) -> int:
    if args.json:
        _emit(report)
        return code
    print(f"release: {args.platform} -> {args.out}")
    for track in report["tracks"]:
        status = "OK" if track["ok"] else "FAIL"
        line = f"  {status} {track['deliverable']}"
        if not track["ok"]:
            line += f": {track['error']}"
        print(line)
    ok = sum(1 for track in report["tracks"] if track["ok"])
    print(f"tracks: {ok}/{len(report['tracks'])} ok; report: {Path(args.out) / 'release.json'}")
    return code


def _print_inspect(report: dict[str, Any]) -> None:
    project = report["project"]
    print(f"{report['source']['name']} ({report['source']['type']}): {project['name']} [{project['id']}] "
          f"{project['kind']} {project['aspectRatio']}")
    print(f"canvases: {project['canvasCount']}, nodes: {project['nodeCount']}, assets: {report['assetCount']}")
    for canvas in report["canvases"]:
        kinds = ", ".join(f"{kind}={count}" for kind, count in sorted(canvas["kinds"].items()))
        print(f"  canvas {canvas['id']} {canvas['file']}: {canvas['nodes']} nodes ({kinds})")
    print(f"final video: {report['finalVideo'] or 'none'}")
    for path in report["outputVideos"]:
        print(f"  output {path}")
    for path in report["missingAssets"]:
        print(f"  ! missing {path}")


def cmd_opentv(args: argparse.Namespace) -> int:
    kind = args.opentv_kind
    if kind == "inspect":
        report = opentv.inspect_project(args.source)
        if args.json:
            _emit(report)
        else:
            _print_inspect(report)
        return 0
    if kind == "extract":
        report = opentv.extract_zip(args.source, args.out, overwrite=args.overwrite)
        if args.json:
            _emit(report)
        else:
            print(f"extracted {len(report['entries'])} files -> {report['projectRoot']}")
        return 0
    if kind == "export":
        report = opentv.export_project(
            args.input, args.out, name=args.name, description=args.description,
            project_id=args.project_id, kind=args.kind, aspect_ratio=args.aspect_ratio,
            asset=args.asset, overwrite=args.overwrite, ffprobe=args.ffprobe)
        if args.json:
            _emit(report)
        else:
            project = report["project"]
            print(f"export: {project['name']} [{project['id']}] {project['aspectRatio']} -> "
                  f"{report['out']} ({report['format']})")
        return 0
    platform = load_platform(args.platform)
    if kind == "plan":
        clip = media.parse_clip(args.clip) if args.clip is not None else None
        plan = opentv.plan(args.source, platform, asset=args.asset, frame=args.frame, fit=args.fit,
                           clip=clip, poster_at=args.poster_at, ffprobe=args.ffprobe)
        if args.json:
            _emit(plan)
        else:
            _print_plan(plan)
        return 0
    if kind == "render":
        clip = media.parse_clip(args.clip) if args.clip is not None else None
        code, report = opentv.render(
            args.source, Path(args.out), platform, asset=args.asset, frame=args.frame, fit=args.fit,
            clip=clip, poster_at=args.poster_at,
            poster_out=Path(args.poster_out) if args.poster_out else None,
            overwrite=args.overwrite, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
        _emit(report)
        if code != 0:
            print("media: error: rendered output failed verification; no manifest written", file=sys.stderr)
        return code
    if kind == "verify":
        code, report = opentv.verify(args.source, platform, asset=args.asset, ffprobe=args.ffprobe)
        if args.json:
            _emit(report)
        else:
            _print_checks(report["checks"], report["ok"])
        return code
    if kind == "metadata":
        out, chapters, tags, generated = _metadata_inputs(args)
        doc = opentv.metadata(args.source, platform, title=args.title, description=args.description,
                              chapters=chapters, tags=tags, generated=generated or None,
                              asset=args.asset, ffprobe=args.ffprobe)
        media.write_json_atomic(out, doc)
        _emit(doc)
        return 0
    code, report = opentv.release(
        args.source, platform, args.out, asset=args.asset, artist=args.artist,
        background=_background(args), cover_dir=args.cover_dir, normalize=args.normalize,
        recursive=args.recursive, overwrite=args.overwrite, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
    return _report_release(args, report, code)


def cmd_generate(args: argparse.Namespace) -> int:
    if args.generate_kind == "models":
        models = AMRClient().list_models(kind=args.kind)
        if args.json:
            _emit(models)
        else:
            for model in models:
                print(model["id"])
        return 0
    platform = load_platform(args.platform) if args.platform else None
    if args.generate_kind == "image":
        manifest = generate.generate_image(
            platform, args.role, args.prompt, args.model, args.out,
            references=args.refs, seed=args.seed,
        )
    elif args.generate_kind == "import":
        manifest = generate.import_clip(platform, args.clip, args.out, prompt=args.prompt, model=args.model)
    else:
        manifest = generate.generate_video(
            platform, args.prompt, args.model, args.out,
            duration_seconds=args.duration, references=args.refs, seed=args.seed,
        )
    if args.json:
        _emit(manifest)
        return 0
    output = manifest["output"]
    print(f"{manifest['kind']}: {args.out} {output['width']}x{output['height']}")
    print(f"model: {manifest['model']}  sidecar: {args.out}.generation.json")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    if args.execute != args.yes:
        raise media.MediaError("--execute and --yes go together")
    code, report = publish.run_job(args.job, live=args.execute, ack=args.ack_disclosure, again=args.again,
                                   only=args.only, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
    _emit(report)
    return code


def cmd_ledger(args: argparse.Namespace) -> int:
    book = ledger.Ledger()
    try:
        if args.ledger_action == "list":
            _emit([ledger.public_entry(entry) for entry in book.entries().values()
                   if args.platform in (None, entry.get("platform"))])
        elif args.ledger_action == "import":
            _emit(ledger.import_evidence(book, args.evidence, args.account))
        elif args.ledger_action == "record":
            file = media_file(args.file).path
            _emit(ledger.public_entry(ledger.record(book, args.platform, args.account, file, args.url)))
        elif args.ledger_action == "forget":
            key = ledger.entry_key(args.platform, args.account, media.sha256_file(media_file(args.file).path))
            known = key in book.entries()
            book.update({key: None})
            _emit({"forgotten": known})
        else:
            results = ledger.verify(book, args.platform)
            _emit(results)
            return 0 if all(result["reach"] == "reachable" for result in results) else 1
    except UploadError as exc:
        _emit(exc.result())
        return exit_code_for(exc.result())
    return 0


def cmd_channels(args: argparse.Namespace) -> int:
    _emit([row for row in upload.channel_map(upload.environment()) if args.platform in (None, row["platform"])])
    return 0


COMMANDS = {
    "channels": cmd_channels,
    "publish": cmd_publish,
    "ledger": cmd_ledger,
    "probe": cmd_probe,
    "plan": cmd_plan,
    "render": cmd_render,
    "timeline": cmd_timeline,
    "edit": cmd_edit,
    "verify": cmd_verify,
    "loudness": cmd_loudness,
    "metadata": cmd_metadata,
    "generate": cmd_generate,
    "compose": cmd_compose,
    "showcase": cmd_showcase,
    "release": cmd_release,
    "opentv": cmd_opentv,
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 2)
    try:
        if args.command == "upload" and upload is not None:
            return int(upload.run_upload(args))
        return COMMANDS[args.command](args)
    except (media.MediaError, PlatformError) as exc:
        print(f"media: error: {exc}", file=sys.stderr)
        return getattr(exc, "exit_code", 2)
    except OSError as exc:
        print(f"media: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
