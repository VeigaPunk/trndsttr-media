"""Build a music release package for a platform profile.

A release is discovered from audio files, titled from tags (falling back to the
file name), given a cover, and rendered through :func:`trndsttr_media.media.render`
as either distributor FLAC (``audio/NN - Title.flac``; FFmpeg's 24-bit WAV is
WAVE_FORMAT_EXTENSIBLE, which distributors reject) or a static-cover video
(``video/NN - Title.mp4``). Track failures never stop the run: the report always
records every track, and the caller exits 1 when any track failed.

The package is built in a staging directory under ``--out`` and moved into place
only when it is complete, ``SHA256SUMS`` last. A run that is refused, fails or is
interrupted leaves an existing package as it was.

Nothing here uploads or publishes; publication stays operator-only.
"""

from __future__ import annotations

import contextlib
import csv
import fcntl
import filecmp
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence

from . import compose, media, music

SCHEMA_VERSION = 1
AUTO_BACKGROUND = "auto"
ROLES = ("distributor", "wrap_video", "unsupported")
CSV_COLUMNS = ("file", "title", "artist", "duration_seconds", "isrc", "upc", "explicit", "language", "genre")
AUTO_BACKGROUND_SIZE = 1920

_UNSAFE = re.compile(r"[/\\\x00]")
_SPACES = re.compile(r"\s+")
_COVER_SUFFIXES = (".jpg", ".jpeg", ".png")
_RECORDS = ("release.csv", "release.json", "SHA256SUMS")
_TRUE = frozenset({"1", "true", "yes"})


# --------------------------------------------------------------------------- profile


def _music_block(platform: dict[str, Any]) -> dict[str, Any]:
    block = platform.get("music")
    if not isinstance(block, dict):
        raise media.MediaError(f"platform {platform.get('id')} has no music deliverable profile")
    role = block.get("role")
    if role not in ROLES:
        raise media.MediaError(
            f"platform {platform.get('id')} music.role must be one of {', '.join(ROLES)}, got {role!r}"
        )
    if role == "unsupported":
        raise media.MediaError(f"{platform.get('id')} does not accept music deliverables")
    return block


def _accepted(platform: dict[str, Any], block: dict[str, Any] | None = None) -> set[str]:
    values = list(platform.get("accepted_containers", []))
    if block is not None and isinstance(block.get("accepted_containers"), list):
        values += block["accepted_containers"]
    return {media.normalize_container(str(value)) for value in values}


def _distributor_settings(platform: dict[str, Any], block: dict[str, Any]) -> None:
    accepted = _accepted(platform, block)
    if accepted and "flac" not in accepted:
        raise media.MediaError(
            f"{platform.get('id')} does not accept flac audio deliverables; "
            f"accepted_containers is {sorted(accepted)}"
        )


def _wrap_settings(platform: dict[str, Any], block: dict[str, Any]) -> dict[str, Any]:
    wrap = block.get("wrap")
    if not isinstance(wrap, dict):
        raise media.MediaError(f"platform {platform.get('id')} music.role wrap_video requires a music.wrap object")
    frame = wrap.get("frame")
    if frame not in platform.get("profiles", {}):
        raise media.MediaError(
            f"platform {platform.get('id')} music.wrap.frame {frame!r} has no entry in profiles"
        )
    container = media.normalize_container(str(wrap.get("container") or ""))
    if container != "mp4":
        raise media.MediaError(
            f"platform {platform.get('id')} music.wrap.container must be mp4, got {wrap.get('container')!r}"
        )
    accepted = _accepted(platform, block)
    if accepted and "mp4" not in accepted:
        raise media.MediaError(
            f"platform {platform.get('id')} does not accept mp4 deliverables; "
            f"accepted_containers is {sorted(accepted)}"
        )
    return wrap


def _cover_target(platform: dict[str, Any]) -> dict[str, Any]:
    generation = platform.get("generation") or {}
    targets = generation.get("targets") or {}
    target = targets.get("cover")
    if not isinstance(target, dict):
        raise media.MediaError(
            f"platform {platform.get('id')} has no generation.targets.cover target; "
            "supply covers with --cover-dir"
        )
    return target


def _cover_extension(platform: dict[str, Any], block: dict[str, Any]) -> str:
    target = _cover_target(platform)
    formats = target.get("formats")
    if not formats:
        formats = (block.get("cover") or {}).get("formats")
    allowed = [str(value).strip().lower().lstrip(".") for value in (formats or [])]
    if not allowed or "jpg" in allowed or "jpeg" in allowed:
        return ".jpg"
    if "png" in allowed:
        return ".png"
    raise media.MediaError(f"platform {platform.get('id')} cover target accepts no jpg/png format: {formats}")


# --------------------------------------------------------------------------- discovery


def _discover(source: Path, recursive: bool) -> list[Path]:
    iterator = source.rglob("*") if recursive else source.iterdir()
    files = [path for path in iterator if path.is_file() and path.suffix.lower() in music.AUDIO_SUFFIXES]
    return sorted(files, key=lambda path: path.relative_to(source).as_posix())


def _safe_title(title: str, index: int) -> str:
    text = _UNSAFE.sub("-", title)
    text = _SPACES.sub(" ", text).strip().strip(".").strip()
    text = text[:120].rstrip()
    return text or f"track-{index:02d}"


def _deliverable(out: Path, role: str, index: int, title: str) -> tuple[str, Path]:
    folder, suffix = ("audio", ".flac") if role == "distributor" else ("video", ".mp4")
    relative = f"{folder}/{index:02d} - {_safe_title(title, index)}{suffix}"
    return relative, out / relative


def _inspect(files: Sequence[Path], source: Path, ffprobe: str,
             runner: Callable[..., Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for index, path in enumerate(files, start=1):
        entry: dict[str, Any] = {
            "index": index,
            "path": path,
            "source": path.relative_to(source).as_posix(),
            "info": None,
            "tags": {},
            "error": None,
            "title": "",
            "slug": "",
        }
        try:
            info = media.probe(path, ffprobe=ffprobe, runner=runner)
            if media.audio_stream(info) is None:
                raise media.MediaError("input has no audio stream")
            entry["info"] = info
        except media.MediaError as exc:
            entry["error"] = str(exc)
        try:
            entry["tags"] = music.read_tags(path, ffprobe=ffprobe, runner=runner)
        except media.MediaError:
            entry["tags"] = {}
        title = entry["tags"].get("title") or music.title_from_filename(path)
        entry["title"] = title
        entry["slug"] = music.slugify(title) or f"track-{index:02d}"
        entries.append(entry)
    return entries


# --------------------------------------------------------------------------- covers


def _cover_from_dir(directory: Path | None, slug: str) -> Path | None:
    if directory is None:
        return None
    for suffix in _COVER_SUFFIXES:
        candidate = directory / f"{slug}{suffix}"
        if candidate.is_file():
            return candidate
    return None


def _gradient_argv(ffmpeg: str, output: Path, seed_text: str, size: int = AUTO_BACKGROUND_SIZE) -> list[str]:
    """Deterministic lavfi gradient: the same seed text always yields the same pixels."""
    digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
    colors = ["0x" + digest[offset:offset + 3].hex().upper() for offset in (0, 3)]
    seed = int.from_bytes(digest[6:10], "big") % (2 ** 32)
    return [
        ffmpeg, "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y",
        "-f", "lavfi", "-i",
        f"gradients=s={size}x{size}:c0={colors[0]}:c1={colors[1]}"
        f":x0=0:y0=0:x1={size}:y1={size}:d=1:r=1:seed={seed}:speed=0:type=linear",
        "-frames:v", "1", "-update", "1", "-f", "image2", str(output),
    ]


def _auto_background(output: Path, seed_text: str, ffmpeg: str, runner: Callable[..., Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    check = runner(_gradient_argv(ffmpeg, output, seed_text), capture_output=True, text=True)
    if check.returncode != 0:
        detail = (check.stderr or "").strip() or f"exit {check.returncode}"
        raise media.MediaError(f"auto background failed: {detail}", exit_code=1)
    if not output.is_file() or output.stat().st_size == 0:
        raise media.MediaError("auto background wrote no image", exit_code=1)


def _sidecar(cover: Path) -> Path:
    return cover.with_name(cover.name + ".generation.json")


def _resolve_covers(entries: Sequence[dict[str, Any]], role: str, platform: dict[str, Any],
                    block: dict[str, Any], cover_dir: Path | None, background: Any,
                    stage: Path, work: Path) -> tuple[dict[str, Path], dict[str, str]]:
    titles = {entry["slug"]: entry["title"] for entry in entries if entry["error"] is None}
    covers: dict[str, Path] = {}
    errors: dict[str, str] = {}
    for slug, title in titles.items():
        found = _cover_from_dir(cover_dir, slug)
        try:
            if found is not None:
                if role == "distributor":
                    destination = stage / "covers" / f"{slug}{found.suffix.lower()}"
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(found, destination)
                    if _sidecar(found).is_file():
                        shutil.copyfile(_sidecar(found), _sidecar(destination))
                    covers[slug] = destination
                else:
                    covers[slug] = found
                continue
            suffix = _cover_extension(platform, block)
            destination = (stage / "covers" / f"{slug}{suffix}") if role == "distributor" \
                else (work / f"cover-{slug}{suffix}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            compose.compose_cover(platform, background, title, destination)
            covers[slug] = destination
        except (media.MediaError, OSError) as exc:
            errors[slug] = str(exc)
    return covers, errors


# --------------------------------------------------------------------------- report


def _row(relative: str, entry: dict[str, Any], artist: str | None) -> list[str]:
    tags = entry["tags"]
    duration = media.media_duration(entry["info"]) if entry["info"] is not None else None
    isrc = tags.get("isrc", "")
    if isrc and not music.isrc_valid(isrc):
        isrc = ""
    upc = tags.get("upc") or tags.get("barcode") or ""
    if upc and not music.upc_valid(upc):
        upc = ""
    explicit = "true" if tags.get("explicit", "").strip().lower() in _TRUE else "false"
    return [
        relative,
        entry["title"],
        artist or "",
        "" if duration is None else f"{duration:.3f}",
        isrc,
        upc,
        explicit,
        tags.get("language", ""),
        tags.get("genre", ""),
    ]


def _write_text(path: Path, text: str) -> None:
    fd, tmp = media.sibling_temp(path, ".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _csv_text(rows: Sequence[Sequence[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    writer.writerows(rows)
    return buffer.getvalue()


def _checksums(root: Path, files: Sequence[Path]) -> str:
    lines = []
    for path in files:
        if not path.is_file():
            continue
        lines.append(f"{media.sha256_file(path)}  {path.relative_to(root).as_posix()}")
    return "".join(f"{line}\n" for line in sorted(lines, key=lambda item: item.split("  ", 1)[1]))


def _render_failure(manifest: Any) -> str:
    checks = manifest.get("checks") if isinstance(manifest, dict) else None
    failed = [check for check in (checks or []) if not check.get("ok") and not check.get("skipped")]
    detail = "; ".join(f"{check.get('name')}: {check.get('detail')}" for check in failed) or "render did not verify"
    return f"deliverable failed verification ({detail})"


# --------------------------------------------------------------------------- publish


@contextlib.contextmanager
def _locked(directory: Path) -> Iterator[None]:
    """Hold an exclusive lock on ``directory`` itself, so no lock file ends up in the package."""
    fd = os.open(directory, os.O_RDONLY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise media.MediaError(f"another release run is writing to {directory}", exit_code=1) from None
        except OSError:
            pass  # some network filesystems cannot lock a directory; run unlocked there
        yield
    finally:
        os.close(fd)


def _refuse_existing(entries: Sequence[dict[str, Any]], role: str, out: Path, cover_dir: Path | None) -> None:
    """Refuse before any work when the run would replace a file that is already in ``out``."""
    targets = [out / name for name in _RECORDS]
    for entry in entries:
        _, deliverable = _deliverable(out, role, entry["index"], entry["title"])
        targets += [deliverable, media.manifest_path(deliverable)]
        if role != "distributor":
            continue
        found = _cover_from_dir(cover_dir, entry["slug"])
        for suffix in _COVER_SUFFIXES if found is None else (found.suffix.lower(),):
            cover = out / "covers" / f"{entry['slug']}{suffix}"
            if found is None or not cover.exists() or not cover.samefile(found):
                targets += [cover, _sidecar(cover)]
    for target in targets:
        if os.path.lexists(target):
            raise media.MediaError(
                f"refusing to overwrite existing {target.relative_to(out).as_posix()}; pass --overwrite")


def _delivered_before(out: Path) -> set[str]:
    """Sources the package now in ``out`` records as delivered."""
    try:
        document = json.loads((out / "release.json").read_text(encoding="utf-8"))
        return {track["source"] for track in document["tracks"] if track["ok"]}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def _keep_provenance(staged: Path, existing: Path) -> None:
    """Reuse an existing cover sidecar that differs from the new one only in when it was made."""
    def facts(path: Path) -> dict[str, Any]:
        document = json.loads(path.read_text(encoding="utf-8"))
        return {key: value for key, value in document.items() if key not in ("started_at", "finished_at")}

    with contextlib.suppress(OSError, ValueError, AttributeError):
        if facts(staged) == facts(existing):
            shutil.copyfile(existing, staged)


def _publish(stage: Path, out: Path, files: Sequence[Path], stale: Sequence[Path], backup: Path) -> None:
    """Move ``files`` from ``stage`` into ``out`` and drop ``stale``; undo everything if a step fails."""
    moves = [(path, out / path.relative_to(stage)) for path in files]
    undo: list[tuple[Path, Path | None]] = []
    try:
        for staged, target in [*((None, path) for path in stale), *moves]:
            saved: Path | None = None
            if os.path.lexists(target):
                if staged is not None and target.is_file() and filecmp.cmp(staged, target, shallow=False):
                    continue
                saved = backup / target.relative_to(out)
                saved.parent.mkdir(parents=True, exist_ok=True)
                os.link(target, saved, follow_symlinks=False)
            undo.append((target, saved))
            if staged is None:
                target.unlink(missing_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staged, target)
    except BaseException:
        for target, saved in reversed(undo):
            if saved is None:
                target.unlink(missing_ok=True)
            else:
                os.replace(saved, target)
        raise


# --------------------------------------------------------------------------- build


def build_release(source: Path | str, platform: dict[str, Any], out: Path | str, *,
                  artist: str | None = None, background: Path | str | None = None,
                  cover_dir: Path | str | None = None, normalize: bool = False,
                  recursive: bool = False, overwrite: bool = False,
                  source_label: Path | str | None = None,
                  ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
                  runner: Callable[..., Any] = media.run_argv) -> tuple[int, dict[str, Any]]:
    """Build the release package and return ``(exit_code, report)``; exit 1 if any track failed.

    ``source_label`` is recorded instead of ``source`` when the audio was unpacked to a temporary path.
    """
    source, out = Path(source), Path(out)
    label = source if source_label is None else Path(source_label)
    cover_dir = Path(cover_dir) if cover_dir is not None else None
    if isinstance(background, str) and background != AUTO_BACKGROUND:
        background = Path(background)

    block = _music_block(platform)
    role = block["role"]
    if role == "distributor":
        _distributor_settings(platform, block)
    else:
        _wrap_settings(platform, block)

    if not source.is_dir():
        raise media.MediaError(f"source directory not found: {source}")
    if out.exists() and not out.is_dir():
        raise media.MediaError(f"--out must be a directory: {out}")
    if cover_dir is not None and not cover_dir.is_dir():
        raise media.MediaError(f"--cover-dir not found: {cover_dir}")

    files = _discover(source, recursive)
    if not files:
        raise media.MediaError(f"no audio files found in {source}")

    out.mkdir(parents=True, exist_ok=True)
    with _locked(out), tempfile.TemporaryDirectory(
            dir=out, prefix=".release-work-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        stage = work / "package"
        stage.mkdir()
        entries = _inspect(files, source, ffprobe, runner)
        if not overwrite:
            _refuse_existing(entries, role, out, cover_dir)
        composing = [
            entry["slug"] for entry in entries
            if entry["error"] is None and _cover_from_dir(cover_dir, entry["slug"]) is None
        ]
        if composing and background is None:
            raise media.MediaError(
                "cover composition requires --background PATH or --background auto "
                "(or supply every cover with --cover-dir)"
            )
        if composing and background != AUTO_BACKGROUND and not background.is_file():
            raise media.MediaError(f"--background not found: {background}")
        auto_background: Path | None = None
        if composing and background == AUTO_BACKGROUND:
            auto_background = work / "background.png"
            _auto_background(auto_background, f"{platform.get('id')}|{artist or ''}|{label.name}",
                             ffmpeg, runner)
        covers, cover_errors = _resolve_covers(
            entries, role, platform, block, cover_dir,
            auto_background if background == AUTO_BACKGROUND else background,
            stage, work,
        )

        tracks: list[dict[str, Any]] = []
        rows: list[list[str]] = []
        package: list[Path] = []
        for entry in entries:
            relative, deliverable = _deliverable(stage, role, entry["index"], entry["title"])
            record: dict[str, Any] = {
                "index": entry["index"],
                "source": entry["source"],
                "title": entry["title"],
                "sha256": "",
                "deliverable": relative,
                "ok": False,
            }
            error = entry["error"]
            if error is None:
                try:
                    record["sha256"] = media.sha256_file(entry["path"])
                except OSError as exc:
                    error = f"cannot hash source: {exc}"
            if error is None and entry["slug"] not in covers:
                error = cover_errors.get(entry["slug"], "no cover resolved")
            if error is None:
                try:
                    code, manifest = media.render(
                        entry["path"], deliverable, platform,
                        cover=covers[entry["slug"]], normalize=normalize,
                        ffmpeg=ffmpeg, ffprobe=ffprobe, runner=runner,
                    )
                except (media.MediaError, OSError) as exc:
                    error = str(exc)
                else:
                    if code != 0:
                        error = _render_failure(manifest)
            if error is None:
                record["ok"] = True
                package.append(deliverable)
                sidecar = media.manifest_path(deliverable)
                if sidecar.is_file():
                    package.append(sidecar)
                rows.append(_row(relative, entry, artist))
            else:
                record["error"] = error
            tracks.append(record)

        ok_count = sum(1 for track in tracks if track["ok"])
        stale: list[Path] = []
        if role == "distributor":
            used = {entry["slug"] for entry, track in zip(entries, tracks) if track["ok"]}
            for slug, cover in covers.items():
                if slug not in used:
                    continue
                package.append(cover)
                sidecar, existing = _sidecar(cover), _sidecar(out / cover.relative_to(stage))
                if sidecar.is_file():
                    _keep_provenance(sidecar, existing)
                    package.append(sidecar)
                elif existing.is_file():
                    stale.append(existing)

        csv_path = stage / "release.csv"
        json_path = stage / "release.json"
        _write_text(csv_path, _csv_text(rows))
        report = {
            "kind": "media-release",
            "schema_version": SCHEMA_VERSION,
            "platform": platform["id"],
            "artist": artist,
            "source": str(label),
            "out": str(out),
            "normalize": bool(normalize),
            "tracks": tracks,
            "checks": [
                {"name": "music_role", "ok": True,
                 "detail": f"{platform['id']} music.role={role} ingestion={block.get('ingestion')} "
                           f"deliverable={'flac' if role == 'distributor' else 'mp4'}"},
                {"name": "audio_files", "ok": True,
                 "detail": f"{len(entries)} audio file(s) under {label.name}"},
                {"name": "covers", "ok": not cover_errors,
                 "detail": f"{len(covers)} cover(s) ready"
                           + (f"; {len(cover_errors)} failed" if cover_errors else "")},
                {"name": "deliverables", "ok": ok_count == len(entries),
                 "detail": f"{ok_count}/{len(entries)} deliverable(s) verified"},
            ],
            "evidence": "empirically_tested" if ok_count else "unavailable",
        }
        delivered = _delivered_before(out)
        lost = [track for track in tracks if not track["ok"]
                and (track["source"] in delivered or (out / track["deliverable"]).exists())]
        if lost:
            for track in lost:
                track["error"] += "; the existing package was left unchanged"
            report["checks"].append({
                "name": "package", "ok": False,
                "detail": f"not replaced: {len(lost)} track(s) it already delivers failed in this run"})
            return 1, report
        media.write_json_atomic(json_path, report)
        sums_path = stage / "SHA256SUMS"
        package += [csv_path, json_path]
        _write_text(sums_path, _checksums(stage, package))
        _publish(stage, out, [*package, sums_path], stale, work / "previous")
        return (0 if ok_count == len(tracks) else 1), report
