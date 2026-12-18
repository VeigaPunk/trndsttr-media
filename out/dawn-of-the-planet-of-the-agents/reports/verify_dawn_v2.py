#!/usr/bin/env python3
"""DAWN OF THE PLANET OF THE AGENTS — verification harness v2 (14 checks).

Fork of the v1 harness (verify_dawn.py, 9 checks) plus checks 10-14 from the r30
design (docs/recon-v2/30-verification-harness.md). The script only reads the target.
It emits manifest.json, SHA256SUMS and reports/verification.json only when asked:
  --emit-dir DIR   write the three outputs to DIR (read-only test mode)
  --finalize       write them into the package root itself (final lane only)
Without either flag nothing is written. Use --json PATH for the raw report.

v2 changes against v1 (checks 1-9 keep their ids and order):
  * sidecar kind may be image/video/audio/3d/world. `synthetic` must be a bool, and
    false is allowed only for local-compose renders with no provider task.
  * brand gate is split in two. G1a HARD: trade-dress and franchise marks in sidecar
    prompts or public text fail the check. G1b WARN: homage style references
    (kubrick, 2001) are listed in verification.json brand_gate.homage_warnings with
    file names. They never fail the check.
  * trailers are discovered only under deliverables/ (deliverables/*/video/*.mp4 and
    deliverables/**/*trailer*.mp4). Covers include assets/v3/covers/. Posters
    include the v3 posters.
  * --skip-trailers marks the trailer-dependent checks as PENDING. They are
    reported but excluded from pass/fail. Use it while the edit is not staged.

Checks (ids are stable):
   1 sidecars_sha256_bytes_synthetic   every *.generation.json vs its sibling (sha256, bytes, bool synthetic,
                                       kind, schema, output.name, G1a prompt gate) + reference hashes
   2 ffprobe_all_media                 ffprobe of every image/video/audio file
   3 final_trailer_media_cli           media probe/verify/plan on deliverables trailers         [trailer]
   4 cover_probe_and_platform_target   probe + platforms/<id>.json cover target (assets/v3/covers, deliverables)
   5 trailer_mix_loudness              media loudness on the shipped mix / master trailer audio  [trailer]
   6 jetbrains_only_typography         HTML templates JetBrains-only + sidecar template sha links
   7 public_text_clean                 G1a brand marks / CJK / PUA / fonts in public text (G1b warns)
   8 core_deliverables_present         slot discovery (trailer slots pending under --skip-trailers)
   9 poster_2x3_aspect                 every poster |w/h - 2/3| <= 0.002
  10 v3_assets_present_probed          --expect v3_assets rows (globs, dims, fps, codecs, durations)
  11 spatial_artifacts                 GLB/zip/ply sniff + sidecar + assets/spatial/status.json consistency
  12 digital_silence_beat              silencedetect span >= min_duration, inner peak <= max_peak_db [trailer]
  13 title_card_ocr                    tesseract per DOM line box (psm 7, psm 6 fallback), digit-exact rule
  14 new_file_sidecar_coverage         files new vs the v1 baseline need a sidecar or a derived-lineage entry;
                                       sidecar/lineage synthetic flags must agree; required-lineage globs

Usage:
  python3 verify_dawn_v2.py [TARGET_DIR] [--repo REPO] [--expect EXPECT.json]
         [--baseline BASELINE.json] [--emit-dir DIR | --finalize] [--skip-trailers]
         [--ocr off|auto|require] [--json OUT] [--allow-missing] [--quiet]

Exit codes: 0 = all checks pass and core deliverables present;
            1 = any check failed or core deliverable missing;
            2 = harness usage/IO error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import fnmatch
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_REPO = Path("/home/vgpnk/Projects/ytchan")
DEFAULT_TARGET = DEFAULT_REPO / "out" / "dawn-of-the-planet-of-the-agents"
JETBRAINS_FAMILY = "JetBrainsMonoNL Nerd Font Mono"
JETBRAINS_TTF_GLOB = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf"
JETBRAINS_TTF_RE = re.compile(r"^/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-[A-Za-z]+\.ttf$")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".opus"}
MEDIA_EXTS = IMAGE_EXTS | VIDEO_EXTS | AUDIO_EXTS
SPATIAL_EXTS = {".glb", ".gltf", ".obj", ".fbx", ".usdz", ".ply", ".spz", ".splat", ".stl"}
COVERAGE_EXTS = MEDIA_EXTS | SPATIAL_EXTS | {".zip"}
SPATIAL_DIRS = ("assets/3d", "assets/world", "assets/spatial")
SIDECAR_KINDS = ("image", "video", "audio", "3d", "world")
LOCAL_PROVIDERS = ("local-compose",)

# G1a HARD: trade dress / franchise marks. Any hit in public text or in a sidecar prompt fails.
BANNED_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(sony|playstation|ps5|dualsense|planet of the apes|golden gate|hal ?9000)(?![A-Za-z0-9])"
)
# G1b WARN: homage style references. They are listed with file names and never fail.
HOMAGE_RE = re.compile(r"(?i)(?<![A-Za-z0-9])(kubrick|2001)(?![A-Za-z0-9])")
CJK_RE = re.compile(r"[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\uFF00-\uFFEF]")
PUA_RE = re.compile(r"[\uE000-\uF8FF\U000F0000-\U000FFFFD\U00100000-\U0010FFFD]")
FORBIDDEN_FONT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(noto|dejavu|liberation|ibm\s+plex|cinzel|nimbus|urw|"
    r"ia\s+writer|adwaita|sans-serif|serif|monospace|fontawesome|font\s+awesome)(?![A-Za-z0-9])"
)
FONT_FAMILY_RE = re.compile(r"(?<![-A-Za-z0-9_])font-family\s*:\s*([^;}\n]+)", re.I)
FONT_SHORTHAND_RE = re.compile(r"(?<![-A-Za-z0-9_])font\s*:\s*([^;}\n]+)", re.I)
CSS_VAR_RE = re.compile(r"(--[A-Za-z0-9_-]+)\s*:\s*([^;}\n]+)")


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


TEMP_SUFFIXES = (".tmp", ".part", ".partial", ".swp")


def is_temp_file(path: Path) -> bool:
    return path.name.endswith(TEMP_SUFFIXES) or path.name.startswith(".")


def rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def run_cmd(argv: list[str], *, cwd: Path | None = None, timeout: int = 300) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            argv, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout
        )
        return {
            "command": argv,
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": argv,
            "exit_code": None,
            "stdout": exc.stdout or "",
            "stderr": f"timeout after {timeout}s",
        }
    except OSError as exc:
        return {"command": argv, "exit_code": None, "stdout": "", "stderr": str(exc)}


def parse_json_stdout(run: dict[str, Any]) -> tuple[Any, str | None]:
    text = (run.get("stdout") or "").strip()
    if not text:
        return None, (run.get("stderr") or "").strip() or "empty stdout"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc}"


# --------------------------------------------------------------------------- 1. sidecars


def validate_sidecars(root: Path, all_files: list[Path]) -> dict[str, Any]:
    by_name: dict[str, list[Path]] = {}
    for p in all_files:
        by_name.setdefault(p.name, []).append(p)

    sidecars = [p for p in all_files if p.name.endswith(".generation.json")]
    results = []
    referenced_templates = []
    provenance_warnings = []
    ok_all = True

    for sc in sidecars:
        sc_rel = rel(root, sc)
        errors: list[str] = []
        warnings: list[str] = []
        data: Any = None
        try:
            data = load_json(sc)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"sidecar JSON parse failed: {exc}")
            ok_all = False
            results.append({"relative_path": sc_rel, "ok": False, "errors": errors, "warnings": warnings})
            continue
        if not isinstance(data, dict):
            errors.append("sidecar root is not a JSON object")
            data = {}

        asset = Path(str(sc)[: -len(".generation.json")])
        out_obj = data.get("output") if isinstance(data.get("output"), dict) else {}
        declared_name = out_obj.get("name")
        declared_sha = out_obj.get("sha256")
        declared_bytes = out_obj.get("bytes")

        if data.get("schema_version") != 1:
            errors.append(f"schema_version={data.get('schema_version')!r} (expected 1)")
        syn = data.get("synthetic")
        if not isinstance(syn, bool):
            errors.append(f"synthetic={syn!r} (must be a bool)")
        elif syn is False and (data.get("provider") not in LOCAL_PROVIDERS or data.get("provider_task_id")):
            errors.append(
                f"synthetic=false only allowed for {LOCAL_PROVIDERS} renders without a provider task "
                f"(provider={data.get('provider')!r}, provider_task_id={data.get('provider_task_id')!r})"
            )
        kind = data.get("kind")
        if kind not in SIDECAR_KINDS:
            errors.append(f"kind={kind!r} not in {SIDECAR_KINDS}")
        if not isinstance(declared_name, str) or not declared_name:
            errors.append("output.name missing")
        elif declared_name != asset.name:
            errors.append(f"output.name={declared_name!r} != sibling asset {asset.name!r}")
        if not isinstance(declared_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", declared_sha):
            errors.append(f"output.sha256 invalid: {declared_sha!r}")

        actual_sha = actual_bytes = None
        if not asset.is_file():
            errors.append(f"SIBLING ASSET MISSING: {rel(root, asset)}")
        else:
            try:
                actual_sha, actual_bytes = sha256_file(asset)
            except FileNotFoundError:
                errors.append(f"asset vanished during hashing: {rel(root, asset)}")
                actual_sha = actual_bytes = None
        if actual_sha is not None:
            if isinstance(declared_sha, str) and actual_sha != declared_sha:
                errors.append(f"sha256 mismatch: declared {declared_sha} actual {actual_sha}")
            if declared_bytes != actual_bytes:
                errors.append(f"bytes mismatch: declared {declared_bytes!r} actual {actual_bytes}")

        # references (template / background provenance)
        refs_out = []
        req = data.get("request") if isinstance(data.get("request"), dict) else {}
        refs = req.get("references") if isinstance(req.get("references"), list) else []
        for ref in refs:
            if not isinstance(ref, dict):
                continue
            rname = ref.get("name")
            rsha = ref.get("sha256")
            entry: dict[str, Any] = {"name": rname, "role": ref.get("role"), "sha256": rsha}
            if isinstance(rname, str) and isinstance(rsha, str):
                matches = by_name.get(rname, [])
                if matches:
                    try:
                        msha, _ = sha256_file(matches[0])
                    except FileNotFoundError:
                        msha = None
                    entry["resolved_path"] = rel(root, matches[0])
                    entry["sha256_matches"] = msha == rsha
                    if msha != rsha:
                        warnings.append(f"reference {rname} sha256 mismatch ({rsha} != {msha})")
                else:
                    entry["resolved_path"] = None
                    entry["sha256_matches"] = None
                    warnings.append(f"reference {rname} not found under target root")
                is_template = ref.get("role") == "template" or (
                    isinstance(rname, str) and rname.lower().endswith(".html")
                )
                if is_template:
                    entry["is_template"] = True
                    referenced_templates.append(
                        {
                            "sidecar": sc_rel,
                            "template_name": rname,
                            "declared_sha256": rsha,
                            "resolved_path": entry.get("resolved_path"),
                            "sha256_matches": entry.get("sha256_matches"),
                        }
                    )
            refs_out.append(entry)

        # brand gate on internal prompts. G1a hard marks fail (withdrawal rule); G1b homage terms warn.
        # A negative prompt that names a mark keeps it OUT of the output, so it only warns.
        for field in ("prompt", "negative_prompt"):
            text = req.get(field)
            if not isinstance(text, str):
                continue
            hard = sorted({m.group(0).lower() for m in BANNED_RE.finditer(text)})
            homage = sorted({m.group(0).lower() for m in HOMAGE_RE.finditer(text)})
            if hard and field == "prompt":
                errors.append(f"G1a hard brand mark in request.prompt: {hard}")
            if hard or homage:
                provenance_warnings.append(
                    {
                        "sidecar": sc_rel,
                        "field": f"request.{field}",
                        "gate": "G1a" if hard and field == "prompt" else "G1b",
                        "terms": hard + homage,
                        "note": "internal provenance only; must not enter public text",
                    }
                )

        ok = not errors
        if not ok:
            ok_all = False
        results.append(
            {
                "relative_path": sc_rel,
                "asset": rel(root, asset),
                "ok": ok,
                "errors": errors,
                "warnings": warnings,
                "kind": kind,
                "provider": data.get("provider"),
                "model": data.get("model"),
                "synthetic": data.get("synthetic"),
                "declared": {"sha256": declared_sha, "bytes": declared_bytes, "name": declared_name},
                "actual": {"sha256": actual_sha, "bytes": actual_bytes},
                "references": refs_out,
            }
        )

    # media assets without a sidecar (e.g. locally composed poster)
    sidecar_asset_paths = {Path(str(sc)[: -len(".generation.json")]) for sc in sidecars}
    without = []
    for p in all_files:
        if p.suffix.lower() in MEDIA_EXTS and p not in sidecar_asset_paths:
            without.append(rel(root, p))

    return {
        "ok": ok_all,
        "count": len(results),
        "valid": sum(1 for r in results if r["ok"]),
        "results": results,
        "assets_without_sidecar": without,
        "referenced_templates": referenced_templates,
        "provenance_warnings": provenance_warnings,
    }


# --------------------------------------------------------------------------- 2. ffprobe


def summarize_probe(raw: dict[str, Any], kind: str) -> dict[str, Any]:
    streams = raw.get("streams") if isinstance(raw.get("streams"), list) else []
    fmt = raw.get("format") if isinstance(raw.get("format"), dict) else {}
    vstream = next(
        (s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")),
        None,
    )
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    info: dict[str, Any] = {
        "kind": kind,
        "container": fmt.get("format_name"),
        "format_duration": _float(fmt.get("duration")),
        "format_size": fmt.get("size"),
        "ffprobe_stream_count": len(streams),
        "width": None,
        "height": None,
        "codec": None,
        "pix_fmt": None,
        "avg_frame_rate": None,
        "duration": None,
        "audio_codec": None,
        "sample_rate": None,
        "channels": None,
        "channel_layout": None,
    }
    if vstream is not None:
        width, height = vstream.get("width"), vstream.get("height")
        rotation = None
        for sd in vstream.get("side_data_list") or []:
            if isinstance(sd, dict) and "rotation" in sd:
                rotation = sd.get("rotation")
        if rotation is None and isinstance(vstream.get("tags"), dict):
            rot = vstream["tags"].get("rotate")
            if rot is not None:
                try:
                    rotation = int(rot)
                except ValueError:
                    pass
        info.update(
            {
                "width": width,
                "height": height,
                "codec": vstream.get("codec_name"),
                "pix_fmt": vstream.get("pix_fmt"),
                "avg_frame_rate": vstream.get("avg_frame_rate"),
                "duration": _float(vstream.get("duration")) or _float(fmt.get("duration")),
                "rotation": rotation,
            }
        )
        if rotation in (90, 270) and isinstance(width, int) and isinstance(height, int):
            info["display_width"], info["display_height"] = height, width
        else:
            info["display_width"], info["display_height"] = width, height
    if astream is not None:
        info.update(
            {
                "audio_codec": astream.get("codec_name"),
                "sample_rate": _int(astream.get("sample_rate")),
                "channels": astream.get("channels"),
                "channel_layout": astream.get("channel_layout"),
                "audio_duration": _float(astream.get("duration")) or _float(fmt.get("duration")),
            }
        )
        if info["duration"] is None:
            info["duration"] = info["audio_duration"]
    if info["duration"] is None and kind == "image":
        info["duration"] = info["format_duration"]
    return info


def _float(value: Any) -> float | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        out = float(value)
        return out if out == out else None  # NaN guard
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def probe_all_media(root: Path, all_files: list[Path], ffprobe: str) -> dict[str, Any]:
    media_files = [p for p in all_files if p.suffix.lower() in MEDIA_EXTS]
    results = []
    ok_all = True
    for p in media_files:
        ext = p.suffix.lower()
        kind = "image" if ext in IMAGE_EXTS else ("video" if ext in VIDEO_EXTS else "audio")
        run = run_cmd(
            [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)],
            timeout=120,
        )
        raw, err = parse_json_stdout(run) if run["exit_code"] == 0 else (None, (run["stderr"] or "").strip())
        entry: dict[str, Any] = {
            "relative_path": rel(root, p),
            "kind": kind,
            "ffprobe_exit": run["exit_code"],
            "ok": run["exit_code"] == 0 and raw is not None,
            "error": None if run["exit_code"] == 0 and raw is not None else (err or f"exit {run['exit_code']}"),
        }
        if raw is not None:
            entry.update(summarize_probe(raw, kind))
        if not entry["ok"]:
            ok_all = False
        results.append(entry)
    return {"ok": ok_all, "count": len(results), "results": results}


# --------------------------------------------------------------------------- 3. media CLI


def load_platforms(repo: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    pdir = repo / "platforms"
    if pdir.is_dir():
        for p in sorted(pdir.glob("*.json")):
            try:
                data = load_json(p)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(data, dict) and isinstance(data.get("id"), str):
                out[data["id"]] = data
    return out


def guess_platform(text: str, platforms: dict[str, Any], default: str | None = None) -> str | None:
    low = text.lower()
    for pid in sorted(platforms, key=len, reverse=True):
        if re.search(rf"(?<![a-z0-9]){re.escape(pid)}(?![a-z0-9])", low):
            return pid
    return default


def discover_trailers(root: Path, platforms: dict[str, Any]) -> list[dict[str, Any]]:
    found: dict[Path, str] = {}
    for p in sorted(root.glob("deliverables/*/video/*")):
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS:
            parts = p.relative_to(root).parts
            plat = parts[1] if len(parts) > 2 and parts[1] in platforms else None
            found[p] = plat or guess_platform(p.name, platforms, "youtube")
    for p in sorted(root.glob("deliverables/**/*")):
        if not p.is_file() or p.suffix.lower() not in VIDEO_EXTS:
            continue
        low = p.name.lower()
        if "trailer" in low and "shot-" not in low and p not in found:
            plat = None
            rp = rel(root, p)
            parts = Path(rp).parts
            if parts and parts[0] == "deliverables" and len(parts) > 2 and parts[1] in platforms:
                plat = parts[1]
            found[p] = plat or guess_platform(rp, platforms, "youtube")
    return [
        {"path": p, "relative_path": rel(root, p), "platform": plat}
        for p, plat in sorted(found.items(), key=lambda kv: kv[0].as_posix())
    ]


def discover_covers(root: Path, platforms: dict[str, Any]) -> list[dict[str, Any]]:
    found: dict[Path, str] = {}
    for p in sorted(root.glob("deliverables/*/cover/*")):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            parts = p.relative_to(root).parts
            plat = parts[1] if len(parts) > 2 and parts[1] in platforms else None
            found[p] = plat or guess_platform(p.name, platforms, "youtube")
    for p in sorted(list(root.glob("assets/covers/*")) + list(root.glob("assets/v3/covers/*"))):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p not in found:
            sidecar = Path(str(p) + ".generation.json")
            plat = None
            if sidecar.is_file():
                try:
                    data = load_json(sidecar)
                    if isinstance(data, dict) and isinstance(data.get("platform"), str):
                        plat = data["platform"]
                except Exception:  # noqa: BLE001
                    pass
            found[p] = plat or guess_platform(p.name, platforms, "youtube")
    return [
        {"path": p, "relative_path": rel(root, p), "platform": plat}
        for p, plat in sorted(found.items(), key=lambda kv: kv[0].as_posix())
    ]


def media_cli_call(media_bin: Path, repo: Path, args: list[str], timeout: int = 180) -> dict[str, Any]:
    run = run_cmd([str(media_bin), *args], cwd=repo, timeout=timeout)
    parsed, err = parse_json_stdout(run)
    return {
        "command": ["media", *args],
        "exit_code": run["exit_code"],
        "parsed": parsed,
        "error": err if err else None,
        "stderr": (run["stderr"] or "").strip()[:1200] if run["exit_code"] != 0 else None,
    }


def cover_target_checks(cover: dict[str, Any], probe_entry: dict[str, Any] | None, root: Path, platforms: dict[str, Any]) -> dict[str, Any]:
    pid = cover["platform"]
    plat = platforms.get(pid) or {}
    target = ((plat.get("generation") or {}).get("targets") or {}).get("cover") or {}
    checks: list[dict[str, Any]] = []
    if not target:
        checks.append({"name": "cover_target_defined", "ok": False, "detail": f"platform {pid!r} has no generation.targets.cover"})
    else:
        if probe_entry and probe_entry.get("ok"):
            w, h = probe_entry.get("width"), probe_entry.get("height")
            tw, th = target.get("width"), target.get("height")
            checks.append({"name": "cover_dimensions", "ok": (w, h) == (tw, th), "detail": f"{w}x{h} == target {tw}x{th}"})
            ext = cover["path"].suffix.lower().lstrip(".")
            norm_ext = "jpg" if ext == "jpeg" else ext
            fmts = [("jpg" if f.lower() in ("jpeg", "jpg") else f.lower()) for f in (target.get("formats") or [])]
            if fmts:
                checks.append({"name": "cover_format", "ok": norm_ext in fmts, "detail": f"{norm_ext} in {fmts}"})
            size = cover["path"].stat().st_size
            max_bytes = target.get("max_bytes")
            if max_bytes is None:
                checks.append({"name": "cover_max_bytes", "ok": True, "skipped": True, "detail": f"{size} bytes; {pid} cover max_bytes null"})
            else:
                checks.append({"name": "cover_max_bytes", "ok": size <= max_bytes, "detail": f"{size} <= {max_bytes} bytes"})
        else:
            checks.append({"name": "cover_probe", "ok": False, "detail": "cover ffprobe failed; dimensions unverified"})
    sidecar = Path(str(cover["path"]) + ".generation.json")
    sidecar_info: dict[str, Any] = {"present": sidecar.is_file(), "path": rel(root, sidecar)}
    if sidecar.is_file():
        try:
            sc = load_json(sidecar)
            sidecar_info["synthetic"] = sc.get("synthetic")
            sidecar_info["platform"] = sc.get("platform")
            sidecar_info["provider"] = sc.get("provider")
            sidecar_info["model"] = sc.get("model")
            if sc.get("synthetic") is not True:
                checks.append({"name": "cover_sidecar_synthetic", "ok": False, "detail": "synthetic is not true"})
            elif sc.get("platform") not in (None, pid):
                checks.append({"name": "cover_sidecar_platform", "ok": False, "detail": f"sidecar platform {sc.get('platform')!r} != {pid!r}"})
        except Exception as exc:  # noqa: BLE001
            sidecar_info["error"] = str(exc)
    else:
        checks.append({"name": "cover_sidecar_present", "ok": False, "detail": "missing .generation.json beside cover"})
    return {
        "platform": pid,
        "target": target,
        "checks": checks,
        "ok": all(c["ok"] for c in checks),
        "sidecar": sidecar_info,
    }


def run_media_cli(
    root: Path,
    repo: Path,
    media_bin: Path,
    platforms: dict[str, Any],
    trailers: list[dict[str, Any]],
    covers: list[dict[str, Any]],
    probed_by_rel: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    trailer_results = []
    for t in trailers:
        pid = t["platform"]
        probe = media_cli_call(media_bin, repo, ["probe", "--json", str(t["path"])])
        verify = media_cli_call(media_bin, repo, ["verify", "--platform", pid, "--json", str(t["path"])])
        plan = media_cli_call(media_bin, repo, ["plan", "--platform", pid, "--json", str(t["path"])])
        verify_ok = verify["exit_code"] == 0 and isinstance(verify["parsed"], dict) and verify["parsed"].get("ok") is True
        plan_ok = plan["exit_code"] == 0 and isinstance(plan["parsed"], dict)
        probe_ok = probe["exit_code"] == 0 and isinstance(probe["parsed"], dict)
        trailer_results.append(
            {
                "relative_path": t["relative_path"],
                "platform": pid,
                "media_probe": probe,
                "media_verify": verify,
                "media_plan": plan,
                "checks": {
                    "probe": probe_ok,
                    "verify": verify_ok,
                    "plan": plan_ok,
                },
                "ok": probe_ok and verify_ok and plan_ok,
            }
        )

    cover_results = []
    for c in covers:
        probe = media_cli_call(media_bin, repo, ["probe", "--json", str(c["path"])])
        probe_ok = probe["exit_code"] == 0 and isinstance(probe["parsed"], dict)
        target = cover_target_checks(c, probed_by_rel.get(c["relative_path"]), root, platforms)
        cover_results.append(
            {
                "relative_path": c["relative_path"],
                "platform": c["platform"],
                "media_probe": probe,
                "media_verify_plan": {
                    "applicable": False,
                    "reason": (
                        "media verify/plan require a video stream (media verify_probe checks "
                        "container/codecs/duration; plan_media raises 'input has no video stream'); "
                        f"still cover validated against platforms/{c['platform']}.json "
                        "generation.targets.cover instead."
                    ),
                },
                "cover_target": target,
                "checks": {"probe": probe_ok, "cover_target": target["ok"]},
                "ok": probe_ok and target["ok"],
            }
        )
    return {
        "trailers": trailer_results,
        "covers": cover_results,
        "ok": all(r["ok"] for r in trailer_results) and all(r["ok"] for r in cover_results),
    }


# --------------------------------------------------------------------------- 4. loudness


def discover_trailer_mix(root: Path, trailers: list[dict[str, Any]]) -> dict[str, Any] | None:
    # v2: only a shipped mix (deliverables/ or assets/audio-master/) or the master trailer's own audio counts.
    # Music cues under assets/ are not mixes, so v1's cue fallback is gone.
    explicit: list[Path] = []
    for base in ("deliverables", "assets/audio-master"):
        for pattern in ("**/*trailer*mix*", "**/*mix*trailer*", "**/*mixdown*", "**/*audio-final*", "**/*final-mix*", "**/*print*.wav"):
            for p in sorted((root / base).glob(pattern)):
                if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p not in explicit:
                    explicit.append(p)
    if explicit:
        return {"path": explicit[0], "relative_path": rel(root, explicit[0]), "source": "mix_file", "final": True}
    if trailers:
        yt = [t for t in trailers if t["platform"] == "youtube"] or trailers
        t = yt[0]
        return {"path": t["path"], "relative_path": t["relative_path"], "source": "trailer_audio_stream", "final": True}
    return None


def run_loudness(root: Path, repo: Path, media_bin: Path, selection: dict[str, Any] | None) -> dict[str, Any]:
    if selection is None:
        return {"ok": False, "error": "no trailer mix or audio candidate found", "result": None}
    run = media_cli_call(media_bin, repo, ["loudness", "--json", str(selection["path"])], timeout=300)
    parsed = run["parsed"]
    ok = run["exit_code"] == 0 and isinstance(parsed, dict) and parsed.get("kind") == "media-loudness"
    out = {
        "relative_path": selection["relative_path"],
        "source": selection["source"],
        "final_mix": selection["final"],
        "command": run["command"],
        "exit_code": run["exit_code"],
        "ok": ok,
        "error": run["error"],
        "result": parsed,
    }
    if ok and not selection["final"]:
        # try to find a better candidate? selection already picked best available
        out["note"] = "final trailer mix absent; measured nearest available trailer cue"
    return out


# --------------------------------------------------------------------------- 5. typography / text audit


def strip_html_to_text(html: str) -> str:
    text = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    text = re.sub(r"<style\b.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<script\b.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return text


def audit_html(text: str) -> dict[str, Any]:
    errors: list[str] = []
    details: dict[str, Any] = {}
    css_vars = {k: v.strip() for k, v in CSS_VAR_RE.findall(text)}
    mono_var = css_vars.get("--mono")
    mono_norm = mono_var.strip().strip("\"'").strip() if mono_var else None
    details["css_vars"] = {"--mono": mono_var}
    if mono_norm != JETBRAINS_FAMILY:
        errors.append(f"CSS --mono must be {JETBRAINS_FAMILY!r}, got {mono_var!r}")
    if re.search(r"@font-face", text, re.I):
        errors.append("@font-face present (CSP font-src 'none' blocks it; forbidden)")

    family_decls = [m.strip() for m in FONT_FAMILY_RE.findall(text)]
    details["font_family_declarations"] = family_decls
    if not family_decls:
        errors.append("no font-family declaration found")
    for val in family_decls:
        if "," in val:
            errors.append(f"font-family '{val}' is a fallback stack (comma); must be JetBrains-only single family")
        elif re.fullmatch(r"\s*var\(\s*--mono\s*\)\s*", val, re.I):
            if mono_norm != JETBRAINS_FAMILY:
                errors.append(f"font-family var(--mono) unresolved/non-JetBrains (--mono={mono_var!r})")
        elif val.strip().strip("\"'").strip() != JETBRAINS_FAMILY:
            errors.append(f"font-family '{val}' is not {JETBRAINS_FAMILY!r}")

    shorthand_decls = [m.strip() for m in FONT_SHORTHAND_RE.findall(text)]
    details["font_shorthand_declarations"] = shorthand_decls
    for val in shorthand_decls:
        if val.strip().lower() in ("inherit", "initial", "unset", "revert"):
            continue  # CSS-wide keyword: inherits the JetBrains-only family, introduces none
        if "," in val or JETBRAINS_FAMILY not in val:
            errors.append(f"font shorthand '{val}' must reference only {JETBRAINS_FAMILY!r}")

    forbidden = sorted({m.group(0) for m in FORBIDDEN_FONT_RE.finditer(text)})
    if forbidden:
        errors.append(f"forbidden font/generic names present: {forbidden}")

    cjk = sorted({m.group(0) for m in CJK_RE.finditer(text)})
    if cjk:
        errors.append(f"CJK characters present: {cjk[:12]}")
    pua = sorted({f"U+{ord(ch):04X}" for ch in PUA_RE.findall(text)})
    if pua:
        errors.append(f"PUA glyphs present: {pua[:12]}")
    banned = sorted({m.group(0).lower() for m in BANNED_RE.finditer(text)})
    if banned:
        errors.append(f"banned brand words present in HTML: {banned}")

    visible = strip_html_to_text(text)
    details["visible_text_chars"] = len(visible.strip())
    details["has_csp_meta"] = "Content-Security-Policy" in text
    return {"ok": not errors, "errors": errors, "details": details}


def walk_json_strings(obj: Any, path: str = "$") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(walk_json_strings(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.extend(walk_json_strings(v, f"{path}[{i}]"))
    elif isinstance(obj, str):
        out.append((path, obj))
    return out


def audit_public_text_file(path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"read failed: {exc}"], "warnings": []}
    font_fields: list[dict[str, Any]] = []

    if path.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            return {"ok": False, "errors": [f"JSON parse failed: {exc}"], "warnings": []}
        for jpath, value in walk_json_strings(data):
            key = jpath.rsplit(".", 1)[-1]
            if ".ttf" in value and not JETBRAINS_TTF_RE.match(value):
                errors.append(f"non-JetBrains .ttf reference at {jpath}: {value!r}")
            if re.search(r"(?i)^font(_?file|_?family)?$", key):
                font_fields.append({"path": jpath, "value": value})
                norm = value.strip().strip("\"'")
                ok_font = norm == JETBRAINS_FAMILY or bool(JETBRAINS_TTF_RE.match(value))
                if not ok_font:
                    errors.append(f"font field {jpath}={value!r} is not JetBrainsMonoNL Nerd Font Mono")
                elif value.startswith("/") and not Path(value).is_file():
                    errors.append(f"font file {value!r} does not exist")
            banned = sorted({m.group(0).lower() for m in BANNED_RE.finditer(value)})
            if banned:
                errors.append(f"banned brand words at {jpath}: {banned}")
            homage = sorted({m.group(0).lower() for m in HOMAGE_RE.finditer(value)})
            if homage:
                warnings.append(f"G1b homage terms at {jpath}: {homage}")
            if CJK_RE.search(value):
                errors.append(f"CJK characters at {jpath}")
            if PUA_RE.search(value):
                errors.append(f"PUA glyph at {jpath}")
    else:
        banned = sorted({m.group(0).lower() for m in BANNED_RE.finditer(text)})
        if banned:
            errors.append(f"banned brand words: {banned}")
        homage = sorted({m.group(0).lower() for m in HOMAGE_RE.finditer(text)})
        if homage:
            warnings.append(f"G1b homage terms: {homage}")
        if CJK_RE.search(text):
            errors.append("CJK characters present")
        if PUA_RE.search(text):
            errors.append("PUA glyph present")
        for m in re.finditer(r"[^\s\"']*\.ttf", text):
            if not re.search(r"JetBrainsMonoNLNerdFontMono-[A-Za-z]+\.ttf$", m.group(0)):
                errors.append(f"non-JetBrains font file reference: {m.group(0)}")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "font_fields": font_fields}


def audit_text_artifacts(root: Path, all_files: list[Path], emit_dir: Path) -> dict[str, Any]:
    import_roots = ("assets", "deliverables", "timeline", "release")

    def included(p: Path) -> bool:
        rp = p.relative_to(root).parts
        if rp and rp[0] == "reports":
            return False
        try:
            p.relative_to(emit_dir)
            if emit_dir != root:
                return False
        except ValueError:
            pass
        if p.suffix.lower() == ".html":
            return True
        if not rp or rp[0] not in import_roots:
            return False
        if p.name.endswith(".generation.json"):
            return False
        if p.suffix.lower() in (".json", ".txt", ".srt", ".vtt", ".ass", ".csv", ".md"):
            return True
        return False

    html_files = [p for p in all_files if p.suffix.lower() == ".html" and included(p)]
    other_files = [p for p in all_files if p.suffix.lower() != ".html" and included(p)]

    html_results = []
    ok_all = True
    for p in html_files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
            res = audit_html(text)
        except Exception as exc:  # noqa: BLE001
            res = {"ok": False, "errors": [f"read failed: {exc}"], "details": {}}
        if not res["ok"]:
            ok_all = False
        html_results.append({"relative_path": rel(root, p), **res})

    text_results = []
    for p in other_files:
        res = audit_public_text_file(p)
        if not res["ok"]:
            ok_all = False
        text_results.append({"relative_path": rel(root, p), **res})

    # font environment evidence
    import glob

    ttfs = sorted(glob.glob(JETBRAINS_TTF_GLOB))
    fc = run_cmd(["fc-match", JETBRAINS_FAMILY], timeout=30)
    fc_out = (fc.get("stdout") or "").strip()
    font_env = {
        "ttf_glob": JETBRAINS_TTF_GLOB,
        "ttf_count": len(ttfs),
        "ttf_files": [Path(t).name for t in ttfs],
        "regular_present": any(t.endswith("JetBrainsMonoNLNerdFontMono-Regular.ttf") for t in ttfs),
        "fc_match_exit": fc["exit_code"],
        "fc_match": fc_out,
        "fc_match_ok": fc["exit_code"] == 0
        and "JetBrainsMonoNLNerdFontMono-" in fc_out
        and JETBRAINS_FAMILY in fc_out,
    }
    font_env["ok"] = font_env["ttf_count"] >= 1 and font_env["regular_present"] and font_env["fc_match_ok"]

    return {
        "ok": ok_all and font_env["ok"],
        "html_ok": all(r["ok"] for r in html_results),
        "text_ok": all(r["ok"] for r in text_results),
        "html_templates": html_results,
        "public_text_artifacts": text_results,
        "font_environment": font_env,
        "note": (
            "Typography evidence is template CSS/text plus fontconfig env; rendered raster "
            "artifacts inherit it via sidecar template sha256 references when present."
        ),
    }


def evaluate_template_links(root: Path, all_files: list[Path], sidecars: dict[str, Any], html_results: dict[str, bool], emit_dir: Path) -> dict[str, Any]:
    links = []
    ok_all = True
    for ref in sidecars.get("referenced_templates", []):
        template_ok = None
        if ref.get("resolved_path"):
            template_ok = html_results.get(ref["resolved_path"])
        ok = bool(ref.get("sha256_matches")) and template_ok is True
        if not ok:
            ok_all = False
        links.append({**ref, "template_font_ok": template_ok, "ok": ok})
    # unlinked rendered images (e.g. composed poster without sidecar)
    linked_render_names = set()
    for r in sidecars.get("results", []):
        if r.get("references"):
            linked_render_names.add(Path(r["asset"]).name)
    template_files = sorted(p for p in all_files if p.suffix.lower() == ".html" and rel(root, p).startswith("assets/templates/"))
    unlinked = []
    for p in all_files:
        if p.suffix.lower() not in IMAGE_EXTS:
            continue
        rp = rel(root, p)
        if rp.startswith(("assets/poster/", "deliverables/poster/")) or (
            rp.startswith("assets/images/") and ("poster" in p.name.lower() or "cover" in p.name.lower())
        ):
            if p.name not in linked_render_names and not Path(str(p) + ".generation.json").is_file():
                keyword = "poster" if "poster" in p.name.lower() or "poster" in rp else "cover"
                inferred = [
                    {"relative_path": rel(root, t), "font_ok": html_results.get(rel(root, t))}
                    for t in template_files
                    if keyword in t.name.lower()
                ]
                unlinked.append(
                    {
                        "relative_path": rp,
                        "has_sidecar": False,
                        "inferred_templates": inferred,
                        "evidence": "INFERENCE: rendered image has no sidecar template sha link; matched by name",
                    }
                )
    return {"ok": ok_all, "template_links": links, "unlinked_rendered_images": unlinked}


# --------------------------------------------------------------------------- 6. deliverables, manifest, sums


def discover_deliverables(root: Path, trailers: list[dict[str, Any]], covers: list[dict[str, Any]], mix: dict[str, Any] | None) -> dict[str, Any]:
    details: list[dict[str, Any]] = []

    def add(slot: str, label: str, core: bool, patterns: list[str], found: list[str], note: str | None = None) -> None:
        details.append(
            {
                "slot": slot,
                "label": label,
                "core": core,
                "patterns": patterns,
                "found": found,
                "present": bool(found),
                "note": note,
            }
        )

    poster_files = sorted(rel(root, p) for p in poster_paths(root))
    trailer_files = [t["relative_path"] for t in trailers]
    yt_cover_direct = sorted(
        str(p.relative_to(root).as_posix()) for p in root.glob("deliverables/youtube/cover/*")
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )
    yt_covers = yt_cover_direct or [c["relative_path"] for c in covers if c["platform"] == "youtube"]
    yt_cover_note = None
    if yt_cover_direct == [] and yt_covers:
        yt_cover_note = "final deliverables/youtube/cover/ absent; verified cover from assets/v3/covers/"
    mix_found = [mix["relative_path"]] if mix and mix.get("final") else []
    mix_note = None
    if mix and not mix.get("final"):
        mix_note = f"final trailer mix missing; nearest available cue: {mix['relative_path']}"

    add("final_trailer", "final trailer video", True, ["deliverables/*/video/*.mp4", "deliverables/**/*trailer*.mp4"], trailer_files)
    add("youtube_cover", "YouTube 4K cover", True, ["deliverables/youtube/cover/*.jpg", "assets/v3/covers/cover-youtube-*.jpg"], yt_covers, yt_cover_note)
    add("poster", "8K 2:3 poster", True, ["deliverables/poster/*poster*", "assets/v3/cards/dawn-poster-v3*"], poster_files)
    add("trailer_mix", "final trailer audio mix", True, ["**/*trailer*mix*", "**/*mixdown*", "**/*audio-final*"], mix_found, mix_note)

    for pid in ("vimeo", "tiktok", "x"):
        vfiles = sorted(
            str(p.relative_to(root).as_posix()) for p in root.glob(f"deliverables/{pid}/video/*")
            if p.is_file() and p.suffix.lower() in VIDEO_EXTS
        )
        add(f"{pid}_video", f"{pid} trailer video", False, [f"deliverables/{pid}/video/*.mp4"], vfiles)
        cfiles = sorted(
            str(p.relative_to(root).as_posix()) for p in root.glob(f"deliverables/{pid}/cover/*")
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS
        )
        cnote = None
        if not cfiles:
            asset_covers = sorted(
                str(p.relative_to(root).as_posix())
                for p in list(root.glob(f"assets/covers/cover-{pid}*")) + list(root.glob(f"assets/v3/covers/cover-{pid}*"))
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS
            )
            if asset_covers:
                cfiles = asset_covers
                cnote = f"final deliverables/{pid}/cover/ absent; cover exists in assets/"
        add(f"{pid}_cover", f"{pid} cover image", False, [f"deliverables/{pid}/cover/*.jpg"], cfiles, cnote)
    for pid in ("youtube", "vimeo", "tiktok", "x"):
        files = sorted(str(p.relative_to(root).as_posix()) for p in root.glob(f"deliverables/{pid}/metadata/*.json"))
        add(f"{pid}_metadata", f"{pid} metadata JSON", False, [f"deliverables/{pid}/metadata/*.json"], files)
    stills = sorted(
        str(p.relative_to(root).as_posix()) for p in root.glob("deliverables/stills/*")
        if p.is_file() and not p.name.endswith(".generation.json")
    )
    stills_note = None
    if not stills:
        alt = sorted(str(p.relative_to(root).as_posix()) for p in root.glob("assets/stills/*") if p.is_file())
        if alt:
            stills_note = f"intermediate assets/stills present ({len(alt)} files) but final deliverables/stills/ missing"
    add("stills", "deliverable 4K stills", False, ["deliverables/stills/*"], stills, stills_note)
    spotify = sorted(
        str(p.relative_to(root).as_posix())
        for p in list(root.glob("release/spotify*/release.*")) + list(root.glob("release/spotify*/**/*.flac"))
        if p.is_file()
    )
    add("spotify_release", "Spotify release package", False, ["release/spotify*/{release.json,release.csv,audio/*.flac}"], spotify)
    spotify_cover = sorted(
        str(p.relative_to(root).as_posix())
        for p in list(root.glob("assets/covers-spotify/*")) + list(root.glob("assets/covers-ost/*"))
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )
    add("spotify_cover", "Spotify 3000x3000 cover", False, ["assets/covers-ost/*.jpg"], spotify_cover)
    yt_ost = sorted(str(p.relative_to(root).as_posix()) for p in root.glob("release/youtube*/video/*.mp4") if p.is_file())
    add("youtube_ost_release", "YouTube OST wrap videos", False, ["release/youtube*/video/*.mp4"], yt_ost)
    timeline = sorted(str(p.relative_to(root).as_posix()) for p in root.glob("timeline/*.json") if p.is_file())
    add("timeline", "trailer timeline / EDL manifest", False, ["timeline/*.json"], timeline)
    opentv = sorted(str(p.relative_to(root).as_posix()) for p in root.glob("opentv/*") if p.is_file())
    add("opentv", "OpenTV export", False, ["opentv/*"], opentv)
    style = sorted(str(p.relative_to(root).as_posix()) for p in [root / "assets/style.json"] if p.is_file())
    add("style", "caption style json", False, ["assets/style.json"], style)
    spatial_files = sorted(
        str(p.relative_to(root).as_posix())
        for d in SPATIAL_DIRS for p in root.glob(f"{d}/*") if p.is_file()
    )
    add("spatial", "3D/world assets + status", False, [f"{d}/*" for d in SPATIAL_DIRS], spatial_files)
    vfx = sorted(
        str(p.relative_to(root).as_posix())
        for p in list(root.glob("assets/v3/cards/*.png")) + list(root.glob("assets/v3/fx/*.mp4"))
        if p.is_file()
    )
    add("vfx", "v3 title cards + FX", False, ["assets/v3/cards/*.png", "assets/v3/fx/*.mp4"], vfx)
    lineage = sorted(str(p.relative_to(root).as_posix()) for p in root.glob("reports/derived-lineage.json") if p.is_file())
    add("derived_lineage", "reports/derived-lineage.json", False, ["reports/derived-lineage.json"], lineage)

    missing_core = [d["slot"] for d in details if d["core"] and not d["present"]]
    missing_other = [d["slot"] for d in details if not d["core"] and not d["present"]]
    return {
        "details": details,
        "found": [d["slot"] for d in details if d["present"]],
        "missing_core": missing_core,
        "missing_other": missing_other,
        "missing_deliverables": [
            {"slot": d["slot"], "label": d["label"], "core": d["core"], "expected": d["patterns"]}
            for d in details
            if not d["present"]
        ],
    }


def write_outputs(
    root: Path,
    emit_dir: Path,
    repo: Path,
    all_files: list[Path],
    verification: dict[str, Any],
    assets_manifest: dict[str, Any],
    sidecars: dict[str, Any],
    media_cli: dict[str, Any],
    loudness: dict[str, Any],
    text_audit: dict[str, Any],
    template_links: dict[str, Any],
    deliverables: dict[str, Any],
    checks: list[dict[str, Any]],
) -> dict[str, Any]:
    reports_dir = emit_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    verification_path = reports_dir / "verification.json"
    verification_path.write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ver_sha, ver_bytes = sha256_file(verification_path)

    try:
        root_display = root.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        root_display = str(root)

    manifest = {
        "kind": "dawn-production-manifest",
        "schema_version": 2,
        "generated_at": verification["generated_at"],
        "root": root_display,
        "paths_relative_to": root_display,
        "statement": "POC package only; the 180-hour saga is blueprint, not rendered.",
        "brand_gate": verification.get("brand_gate"),
        "pending_checks": verification["summary"].get("checks_pending", []),
        "emission": {
            "target_root": str(root),
            "emit_dir": str(emit_dir),
            "same_location": root.resolve() == emit_dir.resolve(),
            "manifest": "manifest.json",
            "sha256sums": "SHA256SUMS",
            "verification": "reports/verification.json",
        },
        "summary": verification["summary"],
        "environment": verification["environment"],
        "fonts": text_audit["font_environment"],
        "deliverables": {
            "core_missing": deliverables["missing_core"],
            "missing": deliverables["missing_deliverables"],
            "details": deliverables["details"],
        },
        "sidecars": {
            "count": sidecars["count"],
            "valid": sidecars["valid"],
            "ok": sidecars["ok"],
            "assets_without_sidecar": sidecars["assets_without_sidecar"],
            "referenced_templates": template_links["template_links"],
            "provenance_warnings": sidecars["provenance_warnings"],
        },
        "assets": assets_manifest,
        "media_cli": {
            "trailers": [
                {
                    "relative_path": t["relative_path"],
                    "platform": t["platform"],
                    "checks": t["checks"],
                    "ok": t["ok"],
                    "probe_summary": (t["media_probe"].get("parsed") or {}).get("format")
                    if isinstance(t["media_probe"].get("parsed"), dict)
                    else None,
                    "verify_ok": t["checks"]["verify"],
                    "plan_action": ((t["media_plan"].get("parsed") or {}).get("action"))
                    if isinstance(t["media_plan"].get("parsed"), dict)
                    else None,
                }
                for t in media_cli["trailers"]
            ],
            "covers": [
                {
                    "relative_path": c["relative_path"],
                    "platform": c["platform"],
                    "checks": c["checks"],
                    "ok": c["ok"],
                    "cover_target_checks": c["cover_target"]["checks"],
                }
                for c in media_cli["covers"]
            ],
        },
        "loudness": {
            "relative_path": loudness.get("relative_path"),
            "source": loudness.get("source"),
            "final_mix": loudness.get("final_mix"),
            "ok": loudness.get("ok"),
            "integrated_lufs": (loudness.get("result") or {}).get("integrated_lufs"),
            "loudness_range_lu": (loudness.get("result") or {}).get("loudness_range_lu"),
            "true_peak_dbfs": (loudness.get("result") or {}).get("true_peak_dbfs"),
        },
        "text_audit": {
            "ok": text_audit["ok"],
            "html_templates": [
                {"relative_path": h["relative_path"], "ok": h["ok"], "errors": h["errors"]}
                for h in text_audit["html_templates"]
            ],
            "public_text_artifacts": [
                {"relative_path": t["relative_path"], "ok": t["ok"], "errors": t["errors"]}
                for t in text_audit["public_text_artifacts"]
            ],
            "template_links": template_links["template_links"],
            "unlinked_rendered_images": template_links["unlinked_rendered_images"],
            "provenance_warnings": sidecars["provenance_warnings"],
        },
        "checks": checks,
        "reports": {
            "verification": {
                "relative_path": "reports/verification.json",
                "sha256": ver_sha,
                "bytes": ver_bytes,
            },
            # SHA256SUMS lists manifest.json, so the manifest cannot carry its hash; it is written last.
            "sha256sums": {"relative_path": "SHA256SUMS", "scope": "full tree minus ./SHA256SUMS (nested sums included)"},
        },
    }
    manifest_path = emit_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # SHA256SUMS last, over the full tree minus ./SHA256SUMS. The emitted manifest.json and
    # reports/verification.json stand in for the package copies (identical under --finalize).
    emitted = {"manifest.json": manifest_path, "reports/verification.json": verification_path}
    entries: dict[str, Path] = {
        rel(root, p): p for p in all_files if rel(root, p) != "SHA256SUMS" and rel(root, p) not in emitted
    }
    entries.update(emitted)
    sums_lines = []
    for rp in sorted(entries):
        try:
            sha, _ = sha256_file(entries[rp])
        except FileNotFoundError:
            continue  # concurrent writer replaced/removed a transient file
        sums_lines.append(f"{sha}  ./{rp}")
    sums_path = emit_dir / "SHA256SUMS"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    return {
        "manifest": str(manifest_path),
        "sha256sums": str(sums_path),
        "verification": str(verification_path),
        "manifest_sha256": sha256_file(manifest_path)[0],
    }


# --------------------------------------------------------------------------- 7. v2 checks (10-14)
# Ported from the r30 prototype (/fast/scratch/dawn-v2/tmp/r30/proto/v2_checks.py) and adapted to the v2/v3 tree.

TRAILER_CHECK_IDS = ("final_trailer_media_cli", "trailer_mix_loudness")
TRAILER_SLOTS = ("final_trailer", "trailer_mix")


def poster_paths(root: Path) -> list[Path]:
    out: set[Path] = set()
    for pat in ("deliverables/poster/*", "assets/poster/*", "assets/v3/cards/dawn-poster-v3*"):
        out.update(p for p in root.glob(pat) if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    return sorted(out)


def _resolve(root: Path, p: str) -> Path:
    q = Path(p)
    return q if q.is_absolute() else root / q


def _sha(p: Path, cache: dict[Path, str] = {}) -> str:  # noqa: B006 - per-run memo
    if p not in cache:
        cache[p] = sha256_file(p)[0]
    return cache[p]


def ffprobe_json(path: Path) -> dict[str, Any]:
    r = run_cmd(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], timeout=120)
    raw, _ = parse_json_stdout(r) if r["exit_code"] == 0 else (None, None)
    return raw if isinstance(raw, dict) else {}


def _fps(s: str | None) -> float | None:
    if not s or "/" not in s:
        return None
    n, d = s.split("/")
    return float(n) / float(d) if float(d) else None


def _expect_paths(root: Path, e: dict[str, Any]) -> list[Path]:
    if "path" in e:
        paths = [_resolve(root, e["path"])]
    else:
        globs = e["glob"] if isinstance(e["glob"], list) else [e["glob"]]
        paths = sorted({p for g in globs for p in root.glob(g)})
    return [p for p in paths if p.is_file() and not p.name.endswith((".generation.json", ".manifest.json", ".metrics.json"))]


# 10 ------------------------------------------------------------------ v3 assets present + probed


def check_v3_assets(root: Path, spec: list[dict[str, Any]], skip_trailers: bool) -> dict[str, Any]:
    rows, ok_all = [], True
    for e in spec:
        required = e.get("required", True)
        if e.get("trailer") and skip_trailers:
            rows.append({"id": e["id"], "required": required, "ok": None, "pending": True, "errors": [], "files": []})
            continue
        paths = _expect_paths(root, e)
        errs: list[str] = []
        if len(paths) < e.get("min_count", 1):
            errs.append(f"present {len(paths)} < min_count {e.get('min_count', 1)}")
        if "max_count" in e and len(paths) > e["max_count"]:
            errs.append(f"present {len(paths)} > max_count {e['max_count']}")
        probes = []
        for p in paths:
            info: dict[str, Any] = {"path": rel(root, p), "bytes": p.stat().st_size}
            pe: list[str] = []
            if p.suffix.lower() in MEDIA_EXTS:
                raw = ffprobe_json(p)
                v = next((s for s in raw.get("streams", []) if s.get("codec_type") == "video"), {})
                a = next((s for s in raw.get("streams", []) if s.get("codec_type") == "audio"), {})
                dur = _float((raw.get("format") or {}).get("duration"))
                info.update({"width": v.get("width"), "height": v.get("height"), "vcodec": v.get("codec_name"),
                             "pix_fmt": v.get("pix_fmt"), "fps": _fps(v.get("avg_frame_rate")),
                             "acodec": a.get("codec_name"), "sample_rate": _int(a.get("sample_rate")),
                             "channels": a.get("channels"), "duration": dur})
                if not raw:
                    pe.append("ffprobe failed")
                for k in ("width", "height", "sample_rate", "channels", "vcodec", "acodec", "pix_fmt"):
                    if k in e and info[k] != e[k]:
                        pe.append(f"{k}={info[k]} != {e[k]}")
                if "fps" in e and (info["fps"] is None or abs(info["fps"] - e["fps"]) > 0.01):
                    pe.append(f"fps={info['fps']} != {e['fps']}")
                if "aspect" in e and info["width"] and info["height"]:
                    num, den = (float(x) for x in e["aspect"].split(":"))
                    if abs(info["width"] / info["height"] - num / den) > 0.002:
                        pe.append(f"aspect {info['width']}x{info['height']} != {e['aspect']}")
                if "min_width" in e and (info["width"] or 0) < e["min_width"]:
                    pe.append(f"width {info['width']} < {e['min_width']}")
                if "duration" in e and (dur is None or not (e["duration"][0] <= dur <= e["duration"][1])):
                    pe.append(f"duration {dur} not in {e['duration']}")
                if e.get("audio") and not a:
                    pe.append("no audio stream")
            if "max_bytes" in e and info["bytes"] > e["max_bytes"]:
                pe.append(f"bytes {info['bytes']} > {e['max_bytes']}")
            info["errors"] = pe
            errs += [f"{info['path']}: {x}" for x in pe]
            probes.append(info)
        row_ok = not errs
        if required and not row_ok:
            ok_all = False
        rows.append({"id": e["id"], "required": required, "ok": row_ok, "pending": False, "errors": errs, "files": probes})
    return {"ok": ok_all, "rows": rows, "pending": [r["id"] for r in rows if r["pending"]]}


# 11 ------------------------------------------------------------------ 3D / world artifacts


def sniff_spatial(p: Path) -> dict[str, Any]:
    with p.open("rb") as fh:
        head = fh.read(64)
    ext = p.suffix.lower()
    out: dict[str, Any] = {"format": None, "valid": False}
    if head[:4] == b"glTF":
        _, ver, length = struct.unpack("<4sII", head[:12])
        clen, ctype = struct.unpack("<II", head[12:20])
        out.update(format="glb", version=ver, declared_length=length)
        ok = ver == 2 and length == p.stat().st_size and ctype == 0x4E4F534A
        if ok:
            with p.open("rb") as fh:
                fh.seek(20)
                gj = json.loads(fh.read(clen))
            out.update(asset_version=(gj.get("asset") or {}).get("version"), meshes=len(gj.get("meshes", [])),
                       materials=len(gj.get("materials", [])), images=len(gj.get("images", [])),
                       nodes=len(gj.get("nodes", [])))
            ok = out["asset_version"] == "2.0" and out["meshes"] >= 1
        out["valid"] = ok
    elif head[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            out.update(format="usdz" if ext == ".usdz" else "zip", members=len(names),
                       valid=z.testzip() is None and bool(names), sample=names[:8])
    elif head[:4] == b"ply\n" or head[:5] == b"ply\r\n":
        with p.open("rb") as fh:
            out.update(format="ply", valid=b"element vertex" in fh.read(4096))
    elif head[:2] == b"\x1f\x8b":
        out.update(format="gzip/spz", valid=p.stat().st_size > 1024)
    elif ext in IMAGE_EXTS | VIDEO_EXTS:
        out.update(format="ffprobe", valid=bool(ffprobe_json(p).get("streams")))
    elif ext == ".obj":
        with p.open("rb") as fh:
            out.update(format="obj", valid=b"\nv " in fh.read(1 << 16))
    return out


def check_spatial(root: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    files = sorted(p for d in cfg.get("dirs", SPATIAL_DIRS) for p in _resolve(root, d).rglob("*")
                   if p.is_file() and p.suffix.lower() in COVERAGE_EXTS)
    status_path = _resolve(root, cfg.get("status", "assets/spatial/status.json"))
    status = load_json(status_path) if status_path.is_file() else {}
    rows, ok_all = [], True
    for p in files:
        s = sniff_spatial(p)
        sc = p.with_name(p.name + ".generation.json")
        errs = [] if s["valid"] else [f"content invalid ({s['format']})"]
        if sc.is_file():
            d = load_json(sc)
            if d.get("kind") not in ("3d", "world", "image", "video"):
                errs.append(f"sidecar kind={d.get('kind')!r}")
            if d.get("synthetic") is not True:
                errs.append("sidecar synthetic!=true")
            if (d.get("output") or {}).get("sha256") != _sha(p):
                errs.append("sidecar sha256 mismatch")
            if not d.get("provider_task_id"):
                errs.append("sidecar provider_task_id missing")
        else:
            errs.append("sidecar missing")
        ok_all &= not errs
        rows.append({"path": rel(root, p), "bytes": p.stat().st_size, **s, "sidecar": sc.is_file(), "errors": errs})
    produced = len(rows)
    declared = {f.get("path"): f.get("sha256") for f in ((status.get("3d") or {}).get("files") or [])}
    declared_ok = all(_resolve(root, k).is_file() and _sha(_resolve(root, k)) == v for k, v in declared.items())
    status_consistent = (status.get("assets_produced", produced) == produced) and (
        (status.get("status") == "unavailable") == (produced == 0)) and declared_ok
    if cfg.get("require_recovered") and produced == 0:
        ok_all = False
    ok_all &= status_consistent
    return {"ok": ok_all, "produced": produced, "status": status.get("status"),
            "status_assets_produced": status.get("assets_produced"), "status_consistent": status_consistent,
            "status_declared_files_ok": declared_ok, "canon": status.get("canon"),
            "world": status.get("world"), "glb_count": sum(r["format"] == "glb" for r in rows), "rows": rows}


# 12 ------------------------------------------------------------------ digital-silence beat

SIL_RE = re.compile(r"silence_start: ([0-9.]+)|silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+)")


def silencedetect(path: Path, noise_db: float, min_d: float) -> list[tuple[float, float]]:
    r = run_cmd(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0",
                 "-af", f"silencedetect=noise={noise_db}dB:d={min_d}", "-f", "null", "-"], timeout=300)
    spans, start = [], None
    for m in SIL_RE.finditer(r["stderr"] or ""):
        if m.group(1):
            start = float(m.group(1))
        elif start is not None:
            spans.append((start, float(m.group(2))))
            start = None
    if start is not None:  # silence running to EOF
        dur = _float((ffprobe_json(path).get("format") or {}).get("duration")) or start
        spans.append((start, dur))
    return spans


def window_peak_db(path: Path, t0: float, t1: float) -> float | None:
    r = run_cmd(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", str(path),
                 "-map", "0:a:0", "-af", "astats=measure_perchannel=none", "-f", "null", "-"], timeout=120)
    vals = re.findall(r"Peak level dB: (-?[0-9.]+|-inf)", r["stderr"] or "")
    return None if not vals else (float("-inf") if vals[-1] == "-inf" else float(vals[-1]))


def check_silence(root: Path, beats: list[dict[str, Any]], skip_trailers: bool) -> dict[str, Any]:
    rows, ok_all = [], True
    for b in beats:
        required = b.get("required", True)
        label = b.get("id") or b.get("file") or b.get("glob")
        if b.get("trailer") and skip_trailers:
            rows.append({"id": label, "required": required, "ok": None, "pending": True, "errors": []})
            continue
        paths = _expect_paths(root, {"path": b["file"]} if "file" in b else b)
        if not paths:
            rows.append({"id": label, "required": required, "ok": False, "pending": False, "errors": ["file missing"]})
            ok_all &= not required
            continue
        for p in paths:
            errs: list[str] = []
            noise = b.get("noise_db", -70)
            spans = silencedetect(p, noise, 0.25)
            w0, w1 = b.get("window") or (0.0, float("inf"))
            inwin = [(max(s, w0), min(e, w1)) for s, e in spans if e > w0 and s < w1]
            best = max(inwin, key=lambda x: x[1] - x[0], default=None)
            best_d = round(best[1] - best[0], 3) if best else 0.0
            trim = b.get("edge_trim_s", 0.1)  # span edges sit at the noise crossing by definition
            peak = window_peak_db(p, best[0] + trim, best[1] - trim) if best and best_d > 2 * trim else None
            if best_d < b.get("min_duration", 1.5):
                errs.append(f"longest silence in {b.get('window')} @ {noise} dB = {best_d}s < {b.get('min_duration', 1.5)}s")
            if "max_peak_db" in b and (peak is None or peak > b["max_peak_db"]):
                errs.append(f"inner peak {peak} dB > {b['max_peak_db']}")
            if "next_onset_by" in b and best and best[1] > b["next_onset_by"]:
                errs.append(f"silence ends {round(best[1], 3)} after required onset {b['next_onset_by']}")
            ok = not errs
            ok_all &= ok or not required
            rows.append({"id": label, "file": rel(root, p), "required": required, "pending": False,
                         "window": b.get("window"), "noise_db": noise,
                         "spans_all": [(round(s, 3), round(e, 3)) for s, e in spans],
                         "best_span": [round(best[0], 3), round(best[1], 3)] if best else None,
                         "best_duration": best_d, "inner_peak_db": peak, "ok": ok, "errors": errs})
    return {"ok": ok_all, "rows": rows, "pending": [r["id"] for r in rows if r.get("pending")]}


# 13 ------------------------------------------------------------------ OCR title cards


def _norm(s: str) -> str:
    # dot leaders ("....") are decoration; "×" reads as X
    s = re.sub(r"\.{2,}", " ", s.replace("×", "X").replace("…", " "))
    return re.sub(r"[^A-Z0-9:/.\-]", "", s.upper().replace("0", "O").replace("|", "I"))


def _words(s: str) -> list[str]:
    return [w for w in (_norm(x) for x in s.split()) if len(w) >= 2]


def ocr_match(expected: str, got: str) -> dict[str, Any]:
    overall = difflib.SequenceMatcher(None, _norm(expected), _norm(got)).ratio()
    ow = _words(got)
    worst = min((max((difflib.SequenceMatcher(None, w, o).ratio() for o in ow), default=0.0)
                 for w in _words(expected)), default=1.0)
    # digit-exact rule: the digit sequence must match exactly when the line has digits
    digits_ok = re.findall(r"\d", expected) == re.findall(r"\d", got) if re.search(r"\d", expected) else True
    return {"overall": round(overall, 3), "worst_word": round(worst, 3), "digits_ok": digits_ok,
            "pass": overall >= 0.88 and worst >= 0.6 and digits_ok}


def ocr_crop(img: Path, rect: dict[str, float] | None, th: int, tmp: Path, psm: str, idx: int, chan: str = "luma") -> str:
    vf = []
    if rect:
        pad = 16
        x, y = max(0, int(rect["x"]) - pad), max(0, int(rect["y"]) - pad)
        vf.append(f"crop=min(iw-{x}\\,{int(rect['w']) + 2 * pad}):min(ih-{y}\\,{int(rect['h']) + 2 * pad}):{x}:{y}")
        scale = max(0.5, min(6.0, 192.0 / max(rect["h"], 1.0)))  # ~190 px line box for tesseract
    else:
        scale = 2.0
    if chan == "red":  # red-weighted gray lifts red accent words (e.g. "WAR") above the threshold
        vf.append("format=rgb24,colorchannelmixer=.6:.3:.1:0:.6:.3:.1:0:.6:.3:.1")
    vf += ["format=gray", f"scale=iw*{scale:.3f}:ih*{scale:.3f}:flags=lanczos",
           f"lutyuv=y='if(gt(val,{th}*255/100),0,255)'"]
    out = tmp / f"ocr-{idx}.png"
    run_cmd(["ffmpeg", "-v", "error", "-y", "-i", str(img), "-vf", ",".join(vf), "-frames:v", "1", str(out)], timeout=60)
    r = run_cmd(["tesseract", str(out), "-", "--psm", psm, "-l", "eng"], timeout=60)
    return (r["stdout"] or "").strip()


def check_ocr(root: Path, cards: list[dict[str, Any]], mode: str, tmp_root: Path | None) -> dict[str, Any]:
    if mode == "off":
        return {"ok": True, "skipped": "--ocr off", "rows": []}
    if not shutil.which("tesseract"):
        if mode == "require":
            return {"ok": False, "skipped": "tesseract not on PATH (--ocr require)", "rows": []}
        return {"ok": True, "skipped": "tesseract not on PATH", "rows": []}
    ver = (run_cmd(["tesseract", "--version"])["stdout"] or "").splitlines()[0]
    rows, ok_all, n = [], True, 0
    with tempfile.TemporaryDirectory(prefix="dawn-ocr-", dir=str(tmp_root) if tmp_root else None) as td:
        tmp = Path(td)
        for c in cards:
            img = _resolve(root, c["image"])
            required = c.get("required", True)
            if not img.is_file():
                rows.append({"image": c["image"], "required": required, "ok": False, "errors": ["image missing"]})
                ok_all &= not required
                continue
            items: list[dict[str, Any]]
            if "metrics" in c:  # DOM metrics from the HTML render: items[].text + rect
                m = load_json(_resolve(root, c["metrics"]))
                iw = (ffprobe_json(img).get("streams") or [{}])[0].get("width") or (m.get("viewport") or {}).get("w")
                sx = iw / ((m.get("viewport") or {}).get("w") or iw)
                items = [{"text": it["text"], "rect": {k: it["rect"][k] * sx for k in ("x", "y", "w", "h")}}
                         for it in m["items"]]
            else:
                items = [{"text": t, "rect": None} for t in c["lines"]]
            lines = []
            for it in items:
                if not _words(it["text"]):  # glyph-only rows (progress pips etc.) carry no OCR-able text
                    lines.append({"expected": it["text"], "skipped": "no alphanumeric words", "pass": True})
                    continue
                best: dict[str, Any] = {"overall": -1}
                # crop per line box; psm 7 (single line) first, psm 6 (block) accepted as a fallback;
                # first passing read wins (thresholds x channel sweep)
                sweep = [(psm, chan, th) for psm in (("7", "6") if it["rect"] else ("11",))
                         for chan in ("luma", "red") for th in (30, 40, 50, 65)]
                for psm, chan, th in sweep:
                    n += 1
                    got = ocr_crop(img, it["rect"], th, tmp, psm, n, chan)
                    mm = ocr_match(it["text"], got)
                    if (mm["pass"], mm["overall"]) > (best.get("pass", False), best["overall"]):
                        best = {**mm, "ocr": got, "threshold": th, "psm": psm, "channel": chan}
                    if mm["pass"]:
                        break
                lines.append({"expected": it["text"], **best})
            ok = all(line["pass"] for line in lines)
            ok_all &= ok or not required
            rows.append({"image": rel(root, img), "required": required, "ok": ok, "lines": lines})
    return {"ok": ok_all, "tesseract": ver, "rows": rows}


# 14 ------------------------------------------------------------------ sidecar / lineage coverage of new files


def _sidecar_valid(p: Path, sha: str) -> tuple[dict[str, Any] | None, str | None]:
    sc = p.with_name(p.name + ".generation.json")
    if not sc.is_file():
        return None, None
    d = load_json(sc)
    out = d.get("output") or {}
    if d.get("schema_version") == 1 and isinstance(d.get("synthetic"), bool) and out.get("sha256") == sha \
            and out.get("name") == p.name and d.get("kind") in SIDECAR_KINDS:
        return d, None
    return d, "sidecar present but invalid (schema/synthetic/sha/name/kind)"


def _check_lineage_entry(root: Path, rp: str, ent: dict[str, Any], sha: str, lineage: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    if ent.get("sha256") not in (None, sha):
        errs.append("lineage sha256 stale")
    srcs = ent.get("sources") or []
    any_syn = False
    for s in srcs:
        sp = s.get("path") if isinstance(s, dict) else s
        if not sp:
            errs.append(f"lineage source not in package: {s.get('name') if isinstance(s, dict) else s}")
            continue
        q = _resolve(root, sp)
        if not q.is_file():
            errs.append(f"lineage source missing: {sp}")
            continue
        if isinstance(s, dict) and s.get("sha256") and s["sha256"] != _sha(q):
            errs.append(f"lineage source sha256 stale: {sp}")
        sd, _ = _sidecar_valid(q, _sha(q))
        src_syn = sd.get("synthetic") if sd else (lineage.get(sp) or {}).get("synthetic",
                                                                          s.get("synthetic") if isinstance(s, dict) else None)
        if isinstance(s, dict) and s.get("synthetic") is not None and src_syn is not None and s["synthetic"] != src_syn:
            errs.append(f"lineage source synthetic flag {s['synthetic']} != its sidecar/lineage {src_syn}: {sp}")
        if src_syn is True:
            any_syn = True
            if sd is None and sp not in lineage:
                errs.append(f"synthetic source has neither sidecar nor lineage: {sp}")
    if ent.get("synthetic") is True and not srcs:
        errs.append("synthetic lineage entry lists no sources")
    if any_syn and ent.get("synthetic") is not True:
        errs.append("disclosure: a source is synthetic but the entry is not synthetic:true")
    if ent.get("synthetic") is False and not ent.get("reason"):
        errs.append("non-synthetic lineage entry without reason")
    return errs


def check_coverage(root: Path, baseline: dict[str, Any], lineage_doc: dict[str, Any], expect: dict[str, Any]) -> dict[str, Any]:
    base = baseline.get("assets", {})
    lineage = lineage_doc.get("derived", {})
    req_lineage = expect.get("lineage_required_globs", [])
    req_synth = expect.get("require_synthetic_globs", [])
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in COVERAGE_EXTS
                   and not is_temp_file(p))
    new, legacy_uncovered, rows, ok_all = [], [], [], True
    coverage_by_path: dict[str, str | None] = {}
    for p in files:
        rp = rel(root, p)
        sha = _sha(p)
        b = base.get(rp)
        is_new = b is None or b.get("sha256") != sha
        cover: str | None = None
        errs: list[str] = []
        sd, sc_err = _sidecar_valid(p, sha)
        ent = lineage.get(rp)
        if sc_err:
            errs.append(sc_err)
        elif sd is not None:
            cover = "sidecar"
        if ent is not None:
            lerrs = _check_lineage_entry(root, rp, ent, sha, lineage)
            errs += lerrs
            if sd is not None and not sc_err and ent.get("synthetic") is not None and sd["synthetic"] != ent["synthetic"]:
                errs.append(f"disclosure mismatch: sidecar synthetic={sd['synthetic']} vs lineage synthetic={ent['synthetic']}")
            if cover is None and not lerrs:
                cover = "lineage:synthetic" if ent.get("synthetic") else "lineage:non-synthetic"
            elif cover == "sidecar" and not lerrs:
                cover = "sidecar+lineage"
        if any(fnmatch.fnmatch(rp, g) for g in req_lineage) and ent is None:
            errs.append("derived render requires a derived-lineage.json entry")
        if any(fnmatch.fnmatch(rp, g) for g in req_synth):
            syn = ent.get("synthetic") if ent else (sd or {}).get("synthetic")
            if syn is not True:
                errs.append(f"must be disclosed synthetic:true (got {syn!r})")
        if cover is None and not errs:
            errs.append("no sidecar and no lineage entry")
        coverage_by_path[rp] = cover if not errs else None
        if is_new:
            new.append(rp)
            ok_all &= not errs
            rows.append({"path": rp, "new": True, "coverage": cover, "errors": errs})
        elif errs:
            legacy_uncovered.append({"path": rp, "errors": errs})
    return {"ok": ok_all, "baseline_assets": len(base), "scanned": len(files), "new_files": len(new),
            "new_covered": sum(1 for r in rows if not r["errors"]), "rows": rows,
            "legacy_uncovered": legacy_uncovered, "coverage_by_path": coverage_by_path,
            "lineage_entries": len(lineage), "lineage_unresolved": lineage_doc.get("unresolved", []),
            "trailers_status": lineage_doc.get("trailers_status")}


def run_v2_checks(root: Path, expect: dict[str, Any], baseline: dict[str, Any], *, skip_trailers: bool,
                  ocr_mode: str, tmp_root: Path | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    a = check_v3_assets(root, expect.get("v3_assets", []), skip_trailers)
    b = check_spatial(root, expect.get("spatial", {}))
    c = check_silence(root, expect.get("silence_beats", []), skip_trailers)
    d = check_ocr(root, expect.get("title_cards", []), ocr_mode, tmp_root)
    lp = _resolve(root, expect.get("lineage", "reports/derived-lineage.json"))
    e = check_coverage(root, baseline, load_json(lp) if lp.is_file() else {}, expect)

    def tag(r: dict[str, Any]) -> str:
        if r.get("pending"):
            return "PENDING"
        return "PASS" if r["ok"] else ("FAIL" if r.get("required", True) else "WARN")

    silence_pending = bool(c["rows"]) and all(r.get("pending") for r in c["rows"])
    checks = [
        {"id": "v3_assets_present_probed", "ok": a["ok"],
         "detail": "; ".join(f"{r['id']}={tag(r)}({len(r['files'])})" + (f" {r['errors'][:2]}" if r["errors"] else "")
                             for r in a["rows"]),
         "evidence": [f["path"] for r in a["rows"] for f in r["files"]],
         "pending_rows": a["pending"]},
        {"id": "spatial_artifacts", "ok": b["ok"],
         "detail": f"status={b['status']} produced={b['produced']} glb={b['glb_count']} canon={b['canon']} "
                   f"status_consistent={b['status_consistent']} world_attempted={(b['world'] or {}).get('attempted')}"
                   + "".join(f"; {r['path']}: {r['errors']}" for r in b["rows"] if r["errors"]),
         "evidence": [r["path"] for r in b["rows"]]},
        {"id": "digital_silence_beat", "ok": None if silence_pending else c["ok"], "pending": silence_pending,
         "detail": "; ".join(f"{r['id']}: " + (tag(r) if r.get("pending") else
                             f"{r.get('file')} best={r.get('best_span')} {r.get('best_duration')}s "
                             f"inner_peak={r.get('inner_peak_db')} {tag(r)} {r['errors'] or ''}") for r in c["rows"]),
         "evidence": [r.get("file") for r in c["rows"] if r.get("file")]},
        {"id": "title_card_ocr", "ok": d["ok"],
         "detail": d.get("skipped") or "; ".join(
             f"{r['image']} {tag(r)}: " + ", ".join(
                 f"{line['expected']!r}={line.get('overall', 'skip')}" for line in r.get("lines", []))
             for r in d["rows"]),
         "evidence": [r["image"] for r in d["rows"]]},
        {"id": "new_file_sidecar_coverage", "ok": e["ok"],
         "detail": f"{e['new_covered']}/{e['new_files']} new files covered (sidecar and/or derived-lineage); "
                   f"baseline={e['baseline_assets']}; lineage_entries={e['lineage_entries']}; "
                   f"trailers={e['trailers_status']}; legacy_uncovered={len(e['legacy_uncovered'])} (warn)"
                   + "".join(f"; {r['path']}: {r['errors']}" for r in e["rows"] if r["errors"]),
         "evidence": [r["path"] for r in e["rows"] if r["errors"]]},
    ]
    return checks, {"v3_assets": a, "spatial": b, "silence": c, "ocr": d, "coverage": e}


# --------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", nargs="?", default=str(DEFAULT_TARGET), help="output directory to verify")
    ap.add_argument("--repo", default=str(DEFAULT_REPO), help="repo root (for .venv/bin/media and platforms/)")
    ap.add_argument("--expect", default=None, help="v2 expectations JSON (default <target>/reports/verify-expect-v3.json)")
    ap.add_argument("--baseline", default=None, help="frozen v1 file snapshot (default <target>/reports/baseline-files-v1.json)")
    out = ap.add_mutually_exclusive_group()
    out.add_argument("--emit-dir", default=None, help="write manifest.json, SHA256SUMS, reports/verification.json here")
    out.add_argument("--finalize", action="store_true", help="write the three outputs into the package root")
    ap.add_argument("--skip-trailers", action="store_true", help="mark trailer-dependent checks PENDING (edit not staged)")
    ap.add_argument("--ocr", choices=("off", "auto", "require"), default="auto")
    ap.add_argument("--json", default=None, help="also write the full verification report to this path")
    ap.add_argument("--allow-missing", action="store_true", help="exit 0 if only core deliverables are missing (checks must still pass)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.target).resolve()
    repo = Path(args.repo).resolve()
    emit_dir = Path(args.emit_dir).resolve() if args.emit_dir else (root if args.finalize else None)
    media_bin = repo / ".venv" / "bin" / "media"
    expect_path = Path(args.expect).resolve() if args.expect else root / "reports" / "verify-expect-v3.json"
    baseline_path = Path(args.baseline).resolve() if args.baseline else root / "reports" / "baseline-files-v1.json"

    def die(msg: str) -> int:
        print(f"verify_dawn_v2: {msg}", file=sys.stderr)
        return 2

    if not root.is_dir():
        return die(f"target directory not found: {root}")
    if not media_bin.is_file():
        return die(f"media CLI not found: {media_bin}")
    if emit_dir is not None and emit_dir != root and root in emit_dir.parents:
        return die("--emit-dir must be outside target root (read-only test mode); use --finalize to write in place")
    if args.finalize and args.skip_trailers:
        return die("--finalize refuses --skip-trailers: a shipped verification must not have pending checks")
    if not expect_path.is_file():
        return die(f"expectations file not found: {expect_path}")
    if not baseline_path.is_file():
        return die(f"baseline not found: {baseline_path}")
    if emit_dir is not None and baseline_path == (emit_dir / "manifest.json").resolve():
        return die("--baseline must not be the manifest.json this run overwrites")
    expect = load_json(expect_path)
    baseline = load_json(baseline_path)  # loaded before any write

    text_scope = emit_dir or root
    all_files = sorted(p for p in root.rglob("*") if p.is_file() and not is_temp_file(p))

    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    ffprobe = shutil.which("ffprobe") or "ffprobe"

    def tool_version(cmd: list[str]) -> str | None:
        r = run_cmd(cmd, timeout=20)
        text = ((r.get("stdout") or "") + (r.get("stderr") or "")).strip()
        return text.splitlines()[0] if text and r["exit_code"] == 0 else None

    platforms = load_platforms(repo)
    environment = {
        "host_os": f"{os.uname().sysname} {os.uname().release} {os.uname().machine}",
        "python": sys.version.split()[0],
        "ffmpeg": tool_version([ffmpeg, "-version"]),
        "ffprobe": tool_version([ffprobe, "-version"]),
        "tesseract": tool_version(["tesseract", "--version"]) if shutil.which("tesseract") else None,
        "media_cli": {
            "path": str(media_bin),
            "version": ((run_cmd([str(media_bin), "--version"], cwd=repo, timeout=20).get("stdout") or "").strip() or None),
        },
        "platforms": sorted(platforms),
        "target_root": str(root),
        "target_files": len(all_files),
        "target_bytes": sum(p.stat().st_size for p in all_files),
        "expect": str(expect_path),
        "baseline": str(baseline_path),
        "skip_trailers": args.skip_trailers,
    }

    # 1. sidecars
    sidecars = validate_sidecars(root, all_files)
    sidecar_check = {
        "id": "sidecars_sha256_bytes_synthetic",
        "ok": sidecars["ok"],
        "detail": f"{sidecars['valid']}/{sidecars['count']} *.generation.json valid (sha256, bytes, bool synthetic "
                  f"[false only for local-compose], kind in {SIDECAR_KINDS}, schema_version=1, output.name, G1a prompt gate)",
        "evidence": [f"{r['relative_path']}: {r['errors']}" for r in sidecars["results"] if not r["ok"]],
    }

    # 2. ffprobe
    probes = probe_all_media(root, all_files, ffprobe)
    probed_by_rel = {r["relative_path"]: r for r in probes["results"]}
    probe_check = {
        "id": "ffprobe_all_media",
        "ok": probes["ok"],
        "detail": f"{probes['count']} media assets probed with ffprobe (images/video/audio); width/height/codec/duration recorded",
        "evidence": [r["relative_path"] for r in probes["results"] if not r["ok"]],
    }

    # 3. media CLI
    trailers = discover_trailers(root, platforms)
    covers = discover_covers(root, platforms)
    media_cli = run_media_cli(root, repo, media_bin, platforms, [] if args.skip_trailers else trailers, covers, probed_by_rel)

    trailer_check = {
        "id": "final_trailer_media_cli",
        "ok": bool(trailers) and all(t["ok"] for t in media_cli["trailers"]),
        "detail": (
            f"{len(trailers)} final trailer(s): "
            + ", ".join(f"{t['relative_path']} [{t['platform']}] probe={t['checks']['probe']} verify={t['checks']['verify']} plan={t['checks']['plan']}" for t in media_cli["trailers"])
            if trailers
            else "MISSING final trailer (no deliverables/*/video/*.mp4 or deliverables/**/*trailer*.mp4 found)"
        ),
        "evidence": [t["relative_path"] for t in trailers],
    }
    cover_check = {
        "id": "cover_probe_and_platform_target",
        "ok": bool(covers) and all(c["ok"] for c in media_cli["covers"]),
        "detail": (
            f"{len(covers)} cover(s): "
            + ", ".join(
                f"{c['relative_path']} [{c['platform']}] probe={c['checks']['probe']} target={c['checks']['cover_target']} ("
                + "; ".join(f"{x['name']}={'PASS' if x['ok'] else 'FAIL'}" for x in c["cover_target"]["checks"])
                + ")"
                for c in media_cli["covers"]
            )
            if covers
            else "MISSING cover"
        ),
        "evidence": [c["relative_path"] for c in covers],
    }

    # 4. loudness
    mix = discover_trailer_mix(root, trailers)
    loudness = (
        {"ok": None, "pending": True, "error": "--skip-trailers", "result": None}
        if args.skip_trailers
        else run_loudness(root, repo, media_bin, mix)
    )
    loud_check = {
        "id": "trailer_mix_loudness",
        "ok": bool(loudness.get("ok")),
        "detail": (
            f"media loudness on {loudness.get('relative_path')} (source={loudness.get('source')}, final_mix={loudness.get('final_mix')}): "
            f"integrated={((loudness.get('result') or {}).get('integrated_lufs'))} LUFS, "
            f"LRA={((loudness.get('result') or {}).get('loudness_range_lu'))} LU, "
            f"true_peak={((loudness.get('result') or {}).get('true_peak_dbfs'))} dBFS"
            if loudness.get("ok")
            else f"loudness failed: {loudness.get('error')}"
        ),
        "evidence": [loudness.get("relative_path")] if loudness.get("relative_path") else [],
    }

    # 5. text / typography
    text_audit = audit_text_artifacts(root, all_files, text_scope)
    html_ok_map = {h["relative_path"]: h["ok"] for h in text_audit["html_templates"]}
    template_links = evaluate_template_links(root, all_files, sidecars, html_ok_map, text_scope)
    html_errors = {h["relative_path"]: h["errors"] for h in text_audit["html_templates"] if not h["ok"]}
    bad_links = [f"{t['sidecar']} -> {t['template_name']}" for t in template_links["template_links"] if not t["ok"]]
    template_check = {
        "id": "jetbrains_only_typography",
        "ok": text_audit["html_ok"] and text_audit["font_environment"]["ok"] and template_links["ok"],
        "detail": (
            f"{len(text_audit['html_templates'])} HTML template(s), {sum(h['ok'] for h in text_audit['html_templates'])} JetBrains-only; "
            f"font env: {text_audit['font_environment']['ttf_count']} TTF files, fc-match={text_audit['font_environment']['fc_match']!r}; "
            f"template sidecar links ok={template_links['ok']} ({len(template_links['template_links'])} links)"
            + (f"; bad links: {bad_links}" if bad_links else "")
            + (f"; HTML errors: {html_errors}" if html_errors else "")
        ),
        "evidence": [h["relative_path"] for h in text_audit["html_templates"]],
    }
    public_text_check = {
        "id": "public_text_clean",
        "ok": text_audit["text_ok"],
        "detail": (
            f"{len(text_audit['public_text_artifacts'])} public text artifact(s) scanned for G1a brand marks / CJK / PUA / non-JetBrains fonts: "
            f"violations={[t['relative_path'] for t in text_audit['public_text_artifacts'] if not t['ok']]}"
        ),
        "evidence": [t["relative_path"] for t in text_audit["public_text_artifacts"]],
    }

    # 6. deliverables
    deliverables = discover_deliverables(root, trailers, covers, mix)
    missing_core = [s for s in deliverables["missing_core"] if not (args.skip_trailers and s in TRAILER_SLOTS)]
    deliverables_check = {
        "id": "core_deliverables_present",
        "ok": not missing_core,
        "detail": (
            "all core deliverables present"
            + (" (trailer slots PENDING: --skip-trailers)" if args.skip_trailers else "")
            if not missing_core
            else f"MISSING core deliverables: {missing_core}; missing other: {deliverables['missing_other']}"
        ),
        "evidence": deliverables["missing_deliverables"],
    }

    # 9. poster check (aspect 2:3)
    poster_entries = []
    poster_ratio_ok = True
    for p in poster_paths(root):
        pe = probed_by_rel.get(rel(root, p)) or {}
        w, h = pe.get("width"), pe.get("height")
        ratio_ok = bool(w and h and abs((w / h) - (2 / 3)) <= 0.002)
        if not ratio_ok:
            poster_ratio_ok = False
        poster_entries.append({"relative_path": rel(root, p), "width": w, "height": h, "aspect": round(w / h, 5) if w and h else None, "aspect_2_3_ok": ratio_ok})
    poster_check = {
        "id": "poster_2x3_aspect",
        "ok": bool(poster_entries) and poster_ratio_ok,
        "detail": f"poster files: {poster_entries}" if poster_entries else "MISSING poster image",
        "evidence": [p["relative_path"] for p in poster_entries],
    }

    # 10-14. v2 checks
    v2_checks, v2_payload = run_v2_checks(
        root, expect, baseline, skip_trailers=args.skip_trailers, ocr_mode=args.ocr,
        tmp_root=Path(expect["tmp_dir"]) if expect.get("tmp_dir") else None,
    )

    checks = [
        sidecar_check, probe_check, trailer_check, cover_check, loud_check,
        template_check, public_text_check, deliverables_check, poster_check, *v2_checks,
    ]
    if args.skip_trailers:
        for c in checks:
            if c["id"] in TRAILER_CHECK_IDS:
                c.update(ok=None, pending=True, detail="PENDING (--skip-trailers): " + c["detail"])
    pending = [c["id"] for c in checks if c.get("pending")]
    evaluated = [c for c in checks if not c.get("pending")]
    checks_ok = all(c["ok"] for c in evaluated)

    # brand gate summary (G1a hard / G1b homage warnings) with file names
    hard_hits = [f"{r['relative_path']}: {e}" for r in sidecars["results"] for e in r["errors"] if e.startswith("G1a")]
    hard_hits += [f"{t['relative_path']}: {e}" for t in text_audit["public_text_artifacts"] for e in t["errors"] if "banned brand" in e]
    hard_hits += [f"{h['relative_path']}: {e}" for h in text_audit["html_templates"] for e in h["errors"] if "banned brand" in e]
    homage = [
        {"file": w["sidecar"], "where": w["field"], "terms": w["terms"]}
        for w in sidecars["provenance_warnings"] if w.get("gate") == "G1b"
    ] + [
        {"file": t["relative_path"], "where": "public text", "terms": w}
        for t in text_audit["public_text_artifacts"] for w in t.get("warnings", []) if w.startswith("G1b")
    ]
    brand_gate = {
        "G1a_hard_pattern": BANNED_RE.pattern,
        "G1b_homage_pattern": HOMAGE_RE.pattern,
        "hard": hard_hits,
        "hard_ok": not hard_hits,
        "homage_warnings": homage,
        "note": "G1a hits fail checks 1/6/7; G1b homage references are warnings only (operator decision 2026-12-18).",
    }

    # assets manifest map (v2: spatial + zip included, coverage recorded)
    assets_manifest = {}
    sidecar_by_asset = {r["asset"]: r for r in sidecars["results"]}
    coverage_by_path = v2_payload["coverage"]["coverage_by_path"]
    for p in all_files:
        rp = rel(root, p)
        if p.suffix.lower() not in COVERAGE_EXTS:
            continue
        try:
            sha, size = sha256_file(p)
        except FileNotFoundError:
            continue
        pe = probed_by_rel.get(rp, {})
        sc = sidecar_by_asset.get(rp)
        assets_manifest[rp] = {
            "sha256": sha,
            "bytes": size,
            "kind": pe.get("kind") or ("3d" if p.suffix.lower() in SPATIAL_EXTS else p.suffix.lower().lstrip(".")),
            "width": pe.get("width"),
            "height": pe.get("height"),
            "codec": pe.get("codec") or pe.get("audio_codec"),
            "duration": pe.get("duration"),
            "sidecar": (sc["relative_path"] if sc else None),
            "sidecar_valid": (sc["ok"] if sc else None),
            "coverage": coverage_by_path.get(rp),
        }

    generated_at = utcnow()
    cov = v2_payload["coverage"]
    summary = {
        "ok": checks_ok and not pending,
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in evaluated if c["ok"]),
        "checks_failed": [c["id"] for c in evaluated if not c["ok"]],
        "checks_pending": pending,
        "sidecars": {"count": sidecars["count"], "valid": sidecars["valid"], "ok": sidecars["ok"]},
        "media_probed": probes["count"],
        "media_probe_ok": probes["ok"],
        "trailers_found": len(trailers),
        "covers_found": len(covers),
        "missing_core_deliverables": deliverables["missing_core"],
        "missing_other_deliverables": deliverables["missing_other"],
        "provenance_warnings": len(sidecars["provenance_warnings"]),
        "brand_gate": {"hard": len(hard_hits), "homage_warnings": len(homage)},
        "v2": {
            "v3_assets_rows": len(v2_payload["v3_assets"]["rows"]),
            "v3_assets_pending": v2_payload["v3_assets"]["pending"],
            "spatial_produced": v2_payload["spatial"]["produced"],
            "silence_best_s": [r.get("best_duration") for r in v2_payload["silence"]["rows"]],
            "ocr_lines_passed": sum(1 for r in v2_payload["ocr"]["rows"] for line in r.get("lines", []) if line.get("pass")),
            "ocr_lines_total": sum(len(r.get("lines", [])) for r in v2_payload["ocr"]["rows"]),
            "new_files": cov["new_files"],
            "new_covered": cov["new_covered"],
            "legacy_uncovered": len(cov["legacy_uncovered"]),
        },
    }

    verification = {
        "kind": "dawn-verification-report",
        "schema_version": 2,
        "generated_at": generated_at,
        "harness": "verify_dawn_v2.py",
        "root": str(root),
        "paths_relative_to": "target root",
        "environment": environment,
        "summary": summary,
        "checks": checks,
        "brand_gate": brand_gate,
        "sidecars": sidecars,
        "inventory": probes["results"],
        "media_cli": media_cli,
        "loudness": loudness,
        "text_audit": text_audit,
        "template_links": template_links,
        "deliverables": deliverables,
        "v2": {k: v for k, v in v2_payload.items()},
    }
    verification["v2"]["coverage"] = {k: v for k, v in cov.items() if k != "coverage_by_path"}

    emitted = None
    if emit_dir is not None:
        emitted = write_outputs(
            root, emit_dir, repo, all_files, verification, assets_manifest, sidecars,
            media_cli, loudness, text_audit, template_links, deliverables, checks,
        )
    if args.json:
        Path(args.json).write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not args.quiet:
        for c in checks:
            state = "PENDING" if c.get("pending") else ("PASS" if c["ok"] else "FAIL")
            print(f"{state} {c['id']}: {c['detail']}")
        if homage:
            print(f"WARN G1b homage references ({len(homage)}): " + "; ".join(f"{h['file']} {h['terms']}" for h in homage))
        if emitted:
            print(f"emitted: {emitted['manifest']}, {emitted['sha256sums']}, {emitted['verification']}")
        else:
            print("emitted: nothing (pass --emit-dir DIR or --finalize)")
        print(f"overall: {'OK' if checks_ok and not pending else ('OK-PENDING ' + str(pending) if checks_ok else 'FAILED')}")

    if checks_ok:
        return 0
    if args.allow_missing:
        tolerated = ("final_trailer_media_cli", "trailer_mix_loudness", "core_deliverables_present", "v3_assets_present_probed")
        if all(c["ok"] for c in evaluated if c["id"] not in tolerated):
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
