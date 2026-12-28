"""``media publish``: one job file, every platform, safe to run any number of times.

For each platform in the job this renders the deliverable, writes its metadata and drives the
upload surface. Renders run one after another so that platforms needing the same encode share it;
then every direct API upload runs at the same time, while browser handoffs, which share one
window, take turns. Nothing is done twice: a current deliverable is kept, and the publish ledger
stops bytes a platform already holds. A platform that stops or fails never holds back the others,
so the way to continue is to run the same command again.

Without ``--execute --yes`` nothing leaves the machine. The disclosure, confirmation and login
gates are the ones in :mod:`upload`; this module only builds that command and reads its result.
"""

from __future__ import annotations

import argparse
import json
import shlex
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import media, upload
from .clients.common import EXIT_FAILED, EXIT_INVALID, EXIT_OK, EXIT_STOPPED, PLATFORMS, exit_code_for
from .platforms import FRAMES, PlatformError, load_platform

KIND = "media-publish-job"
SCHEMA_VERSION = 1
SURFACES = ("api", "webbridge", "agent-browser", "none")
SHARED = {"title": str, "description": str, "tags": list, "chapters": list, "generated": list, "cover": str,
          "frame": str, "fit": str, "clip": str, "normalize": bool}
PER_PLATFORM = {**SHARED, "source": str, "surface": str, "account": str, "privacy": str, "category_id": str,
                "synthetic_media": bool, "made_for_kids": bool, "target": str, "token_env": str,
                "entry_url": str, "selector": str}
TOP = {**SHARED, "kind": str, "schema_version": int, "source": str, "out": str, "platforms": dict}
API_ONLY = ("privacy", "category_id", "synthetic_media", "made_for_kids", "target", "token_env")
TIMED = ("clip", "chapters")  # times in the shared source, wrong for any other cut
TAGGED = ("youtube", "dailymotion", "peertube")  # their APIs have a tag field


def _check(block: Any, allowed: dict[str, type], label: str) -> dict[str, Any]:
    if not isinstance(block, dict):
        raise media.MediaError(f"{label} must be an object")
    unknown = sorted(set(block) - set(allowed))
    if unknown:
        raise media.MediaError(f"{label} has unknown keys: {', '.join(unknown)}")
    for key, value in block.items():
        if type(value) is not allowed[key]:
            raise media.MediaError(f"{label}.{key} must be of type {allowed[key].__name__}")
    return block


def _default_surface(name: str, block: dict[str, Any], env: Mapping[str, str]) -> str:
    """Direct publishing wherever it exists; TikTok and X keep the browser until a token is there."""
    if name not in upload.DEFAULT_TOKEN_ENV:
        return "webbridge"
    if upload.ENTRY_URLS[name] is None or name in ("youtube", "vimeo"):
        return "api"
    return "api" if env.get(upload.DEFAULT_TOKEN_ENV[name]) or any(key in block for key in API_ONLY) else "webbridge"


def load_job(path: Path, env: Mapping[str, str]) -> dict[str, Any]:
    """Read and validate a job completely before any work starts; paths resolve beside the job file."""
    try:
        job = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise media.MediaError(f"job file unreadable: {path} ({type(exc).__name__})") from None
    _check(job, TOP, "job")
    if job.get("kind") != KIND or job.get("schema_version") != SCHEMA_VERSION:
        raise media.MediaError(f"job needs kind {KIND!r} and schema_version {SCHEMA_VERSION}")
    if not job.get("source") or not job.get("platforms"):
        raise media.MediaError("job needs a source and at least one platform")
    base = path.resolve().parent
    shared = {key: job[key] for key in SHARED if key in job}
    targets = {}
    for name, block in job["platforms"].items():
        if name not in PLATFORMS:
            raise media.MediaError(f"unknown platform {name!r}; available: {', '.join(PLATFORMS)}")
        _check(block, PER_PLATFORM, f"platforms.{name}")
        if not block.get("source", job["source"]):
            raise media.MediaError(f"platforms.{name}.source must not be empty")
        inherited = {key: value for key, value in shared.items() if "source" not in block or key not in TIMED}
        target = {**inherited, **block, "source": base / block.get("source", job["source"])}
        target.setdefault("surface", _default_surface(name, block, env))
        if target["surface"] not in SURFACES:
            raise media.MediaError(f"platforms.{name}.surface must be one of {', '.join(SURFACES)}")
        if target.get("frame", FRAMES[0]) not in FRAMES or target.get("fit", media.FITS[0]) not in media.FITS:
            raise media.MediaError(f"platforms.{name} has an invalid frame or fit")
        if not target.get("title", "").strip():
            raise media.MediaError(f"platforms.{name} needs a title")
        if target["surface"] != "api" and any(key in block for key in API_ONLY):
            raise media.MediaError(f"platforms.{name}: {', '.join(API_ONLY)} apply only to the api surface")
        channel = upload.CHANNELS.get(name)
        if channel and target.get("privacy") not in (None, *channel.privacy):
            raise media.MediaError(f"platforms.{name}.privacy must be one of {', '.join(channel.privacy)}")
        targets[name] = target
    return {"base": base, "source": base / job["source"], "targets": targets,
            "out": base / job.get("out", f"{path.stem}.out")}


def _write_if_changed(path: Path, data: Any) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        media.write_json_atomic(path, data)


def _deliverable(job: dict[str, Any], name: str, target: dict[str, Any], platform: dict[str, Any],
                 donors: list[Path], tools: dict[str, str]) -> tuple[Path, dict[str, Any]]:
    role = (platform.get("music") or {}).get("role")
    out = job["out"] / f"{target['source'].stem}.{name}{'.flac' if role == 'distributor' else '.mp4'}"
    code, report = media.render(
        target["source"], out, platform, frame=target.get("frame"), fit=target.get("fit", "contain"),
        clip=media.parse_clip(target["clip"]) if "clip" in target else None,
        cover=job["base"] / target["cover"] if "cover" in target else None,
        normalize=target.get("normalize", False), reuse=True, donors=donors, **tools)
    if code != 0:
        failed = [check["name"] for check in report["checks"] if not check["ok"]]
        raise media.MediaError(f"deliverable failed verification: {', '.join(failed)}", exit_code=1)
    work = "reused" if report.get("reused") else "copied" if report.get("encoded_as") else "encoded"
    return out, {"file": out.name, "work": work, "sha256": report["output"]["sha256"],
                 "manifest": report}


def _upload_argv(name: str, target: dict[str, Any], file: Path, metadata: Path, tags: Path | None,
                 live: bool, ack: bool, again: bool) -> list[str]:
    surface = target["surface"]
    argv = [surface, *([] if surface == "api" else ["attach"]), "--platform", name, "--file", str(file),
            "--metadata-file", str(metadata)]
    options = {"--account": target.get("account")}
    if surface == "api":
        options |= {"--title": target["title"], "--description": target.get("description"),
                    "--privacy": target.get("privacy"), "--category-id": target.get("category_id"),
                    "--tags": str(tags) if tags and name in TAGGED else None,
                    "--target": target.get("target"), "--token-env": target.get("token_env")}
        for flag, key in (("--synthetic-media", "synthetic_media"), ("--made-for-kids", "made_for_kids")):
            options[flag] = str(target[key]).lower() if key in target else None
    else:
        options |= {"--entry-url": target.get("entry_url"), "--selector": target.get("selector")}
    # One token per option, so a title that starts with a dash stays a value.
    argv += [f"{flag}={value}" for flag, value in options.items() if value is not None]
    return argv + ["--execute", "--yes"] * live + ["--ack-disclosure"] * ack + ["--again"] * again


def _upload(argv: list[str], deps: upload.Deps) -> dict[str, Any]:
    root = argparse.ArgumentParser(prog="media")
    upload.add_parser(root.add_subparsers(dest="command"))
    return upload.execute_upload(root.parse_args(["upload", *argv]), deps)


def _prepare(job: dict[str, Any], name: str, target: dict[str, Any], donors: list[Path], tools: dict[str, str],
             flags: dict[str, bool], openings: dict[Any, str | None]) -> tuple[dict[str, Any], list[str] | None]:
    """Render and describe one deliverable; returns its report and the upload command, if one follows."""
    platform = load_platform(name)
    file, made = _deliverable(job, name, target, platform, donors, tools)
    donors.append(file)
    generated = []
    for entry in target.get("generated", []):
        try:
            generated.append(json.loads((job["base"] / entry).read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError) as exc:
            raise media.MediaError(f"generation manifest unreadable: {entry} ({type(exc).__name__})") from None
    document = media.build_metadata(
        made.pop("manifest")["output"]["probe"], platform, input_name=file.name, title=target["title"],
        description=target.get("description"), chapters=target.get("chapters"), tags=target.get("tags"),
        generated=generated or None)
    metadata = job["out"] / f"{file.stem}.metadata.json"
    _write_if_changed(metadata, document)
    tags = None
    if document["tags"]:
        tags = job["out"] / f"{file.stem}.tags.json"
        _write_if_changed(tags, document["tags"])
    result: dict[str, Any] = {"platform": name, "surface": target["surface"], "deliverable": made,
                              "metadata": metadata.name}
    cut = (target["source"], target.get("clip"))
    if cut not in openings:  # platforms that share a cut share the measurement
        clip = media.parse_clip(target["clip"]) if "clip" in target else None
        openings[cut] = media.opening_warning(media.opening_motion(target["source"], clip, tools["ffmpeg"]))
    warnings = [text for text in (media.reward_warning(platform, document["input"]["duration"]), openings[cut]) if text]
    if warnings:
        result["warnings"] = warnings
    if target["surface"] == "none":
        return {**result, "success": True, "code": "packaged", "message": "deliverable and metadata are ready"}, None
    return result, _upload_argv(name, target, file, metadata, tags, **flags)


def _publish(argv: list[str], deps: upload.Deps) -> dict[str, Any]:
    sent = _upload(argv, deps)
    result = {"success": sent["success"], "code": sent["code"], "message": sent["message"], "upload": sent}
    if not sent["success"] or sent["code"] == "dry_run":
        result["command"] = shlex.join(["media", "upload", *argv])
    return result


def _guarded(work: Callable[[], Any]) -> tuple[Any, dict[str, Any] | None]:
    """The result of ``work``, or the failure to report for this platform alone."""
    try:
        return work(), None
    except (media.MediaError, PlatformError, OSError) as exc:
        invalid = getattr(exc, "exit_code", 2 if isinstance(exc, PlatformError) else 1) == 2
        return None, {"success": False, "code": "invalid_arguments" if invalid else "local_failure",
                      "message": str(exc)}
    except Exception as exc:  # a bug in one client must not hide what the other platforms did
        return None, {"success": False, "code": "local_failure",
                      "message": f"unexpected {type(exc).__name__}; run the same command again"}


def run_job(path: Path, *, live: bool = False, ack: bool = False, again: bool = False,
            only: list[str] | None = None, ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
            deps: upload.Deps | None = None) -> tuple[int, dict[str, Any]]:
    """Bring every platform of the job up to date; returns ``(exit_code, report)``."""
    deps = deps or upload.Deps()
    job = load_job(path, deps.env)
    missing = sorted(set(only or ()) - set(job["targets"]))
    if missing:
        raise media.MediaError(f"--only names platforms the job does not have: {', '.join(missing)}")
    donors: list[Path] = []
    openings: dict[Any, str | None] = {}
    results: dict[str, dict[str, Any]] = {}
    commands: dict[str, list[str]] = {}
    for name, target in job["targets"].items():
        if only and name not in only:
            continue
        ready, failed = _guarded(lambda: _prepare(job, name, target, donors, {"ffmpeg": ffmpeg, "ffprobe": ffprobe},
                                                  {"live": live, "ack": ack, "again": again}, openings))
        if failed:
            results[name] = {"platform": name, "surface": target["surface"], **failed}
            continue
        results[name], argv = ready
        if argv:
            commands[name] = argv

    def lane(names: list[str]) -> None:
        for name in names:
            sent, failed = _guarded(lambda: _publish(commands[name], deps))
            results[name] |= sent or failed or {}

    direct = [[name] for name in commands if job["targets"][name]["surface"] == "api"]
    lanes = [*direct, [name for name in commands if [name] not in direct]]
    with ThreadPoolExecutor(max_workers=len(lanes)) as pool:
        list(pool.map(lane, lanes))
    codes = {exit_code_for(result) for result in results.values()}
    code = next((value for value in (EXIT_FAILED, EXIT_INVALID, EXIT_STOPPED) if value in codes), EXIT_OK)
    report = {"kind": "media-publish", "schema_version": 1, "live": live, "source": job["source"].name,
              "out": str(job["out"]), "ok": code == EXIT_OK, "platforms": list(results.values())}
    if job["out"].is_dir():
        media.write_json_atomic(job["out"] / "publish.json", report)
    return code, report
