"""`media` command-line interface (argparse, stdlib only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__, media
from .platforms import FRAMES, PlatformError, load_platform

try:
    from . import upload
except ImportError as exc:  # the uploader module is optional and owned by another writer
    if exc.name not in (__package__, f"{__package__}.upload"):
        raise
    upload = None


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


def _add_plan_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--platform", required=True, help="platform id (platforms/<id>.json)")
    parser.add_argument("--frame", choices=FRAMES, help="output frame (default: the platform's default_frame)")
    parser.add_argument("--fit", choices=media.FITS, default="contain", help="geometry fit (default: contain)")
    parser.add_argument("--clip", metavar="START:DURATION", help="clip window in seconds, e.g. 2.5:30")
    parser.add_argument("--poster-at", type=_seconds, metavar="SECONDS",
                        help="poster frame time on the output timeline")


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
    p.add_argument("--platform", required=True, help="platform id")
    p.add_argument("--title", required=True)
    p.add_argument("--description")
    p.add_argument("--chapters", metavar="FILE.json", help="JSON list of {time: 'MM:SS'|'HH:MM:SS', title}")
    p.add_argument("--tags", metavar="FILE.json", help="JSON list of tag strings")
    p.add_argument("--out", required=True, metavar="FILE")
    p.add_argument("--overwrite", action="store_true", help="replace an existing output file")
    _add_tools(p, ffmpeg=False)

    if upload is not None:
        upload.add_parser(sub)
    return parser


def _plan(args: argparse.Namespace) -> dict[str, Any]:
    platform = load_platform(args.platform)
    clip = media.parse_clip(args.clip) if args.clip is not None else None
    info = media.probe(Path(args.input), args.ffprobe)
    return media.plan_media(info, platform, frame=args.frame, fit=args.fit, clip=clip,
                            poster_at=args.poster_at, input_name=Path(args.input).name)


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
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    clip = media.parse_clip(args.clip) if args.clip is not None else None
    code, report = media.render(
        Path(args.input), Path(args.out), platform,
        frame=args.frame, fit=args.fit, clip=clip, poster_at=args.poster_at,
        poster_out=Path(args.poster_out) if args.poster_out else None,
        overwrite=args.overwrite, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe,
    )
    _emit(report)
    if code != 0:
        print("media: error: rendered output failed verification; no manifest written", file=sys.stderr)
    return code


def cmd_verify(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    info = media.probe(Path(args.input), args.ffprobe)
    checks = media.verify_probe(info, platform)
    ok = all(c["ok"] for c in checks)
    if args.json:
        _emit({"kind": "media-verify", "schema_version": 1, "platform": platform["id"],
               "input": {"name": Path(args.input).name}, "ok": ok, "checks": checks})
    else:
        for c in checks:
            status = "SKIP" if c.get("skipped") else ("PASS" if c["ok"] else "FAIL")
            print(f"{status} {c['name']}: {c['detail']}")
        print("ok" if ok else "FAILED")
    return 0 if ok else 1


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


def cmd_metadata(args: argparse.Namespace) -> int:
    platform = load_platform(args.platform)
    out = Path(args.out)
    if out.exists() and not args.overwrite:
        raise media.MediaError(f"refusing to overwrite existing {out}; pass --overwrite")
    chapters = _read_json_file(args.chapters, "chapters") if args.chapters else None
    tags = _read_json_file(args.tags, "tags") if args.tags else None
    info = media.probe(Path(args.input), args.ffprobe)
    doc = media.build_metadata(info, platform, input_name=Path(args.input).name, title=args.title,
                               description=args.description, chapters=chapters, tags=tags)
    media.write_json_atomic(out, doc)
    _emit(doc)
    return 0


COMMANDS = {
    "probe": cmd_probe,
    "plan": cmd_plan,
    "render": cmd_render,
    "verify": cmd_verify,
    "loudness": cmd_loudness,
    "metadata": cmd_metadata,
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
