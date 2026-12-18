#!/usr/bin/env python3
"""Generate manifest.json and SHA256SUMS for out/lunar-spellcast (relative paths only)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/vgpnk/Projects/ytchan/out/lunar-spellcast")
PLATFORMS = ["youtube", "vimeo", "tiktok", "x", "pornhub"]


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def ffprobe(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)]
    )
    return json.loads(out)


def parse_fps(rate: str | None) -> float | None:
    if not rate or rate in ("0/0", "0/1"):
        return None
    if "/" in rate:
        n, d = rate.split("/", 1)
        return round(float(n) / float(d), 3) if float(d) else None
    return round(float(rate), 3)


def video_entry(path: Path, *, manifest: Path | None = None, verify: Path | None = None,
                loudness: Path | None = None, probe: Path | None = None, extra: dict | None = None) -> dict:
    probe = probe or (ROOT / "reports" / "__missing__")
    info = load(probe)
    v = next(s for s in info["streams"] if s.get("codec_type") == "video")
    a = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    vverify = load(verify) if verify else None
    entry = {
        "relative_path": rel(path),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": parse_fps(v.get("r_frame_rate")),
        "avg_frame_rate": v.get("avg_frame_rate"),
        "duration_sec": round(float(info["format"]["duration"]), 3),
        "codecs": {
            "video": v.get("codec_name"),
            "video_profile": v.get("profile"),
            "pix_fmt": v.get("pix_fmt"),
            "audio": a.get("codec_name") if a else None,
            "audio_profile": a.get("profile") if a else None,
            "sample_rate": a.get("sample_rate") if a else None,
            "channels": a.get("channels") if a else None,
        },
        "manifest": rel(manifest) if manifest else None,
        "verify_ok": bool(vverify["ok"]) if vverify else None,
        "verify_report": rel(verify) if verify else None,
        "probe_report": rel(probe) if probe else None,
        "loudness_report": rel(loudness) if loudness else None,
    }
    if extra:
        entry.update(extra)
    return entry


def cover_entry(path: Path, sidecar: Path | None) -> dict:
    info = ffprobe(path)
    v = next(s for s in info["streams"] if s.get("codec_type") == "video")
    e = {
        "relative_path": rel(path),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "width": v.get("width"),
        "height": v.get("height"),
        "sidecar": rel(sidecar) if sidecar else None,
    }
    if sidecar:
        sc = load(sidecar)
        e["synthetic"] = sc.get("synthetic")
        e["provider"] = sc.get("provider")
        e["model"] = sc.get("model")
        e["sidecar_kind"] = sc.get("kind")
        e["sidecar_role"] = sc.get("role")
        e["sidecar_platform"] = sc.get("platform")
        e["sidecar_sha256_matches"] = sc.get("output", {}).get("sha256") == e["sha256"]
        e["sidecar_sha256_declared"] = sc.get("output", {}).get("sha256")
    else:
        e["synthetic"] = None
        e["sidecar_note"] = "frame extracted from final video at output t=250s (source 13:33); no generation sidecar"
    return e


def metadata_entry(path: Path) -> dict:
    doc = load(path)
    sm = doc.get("synthetic_media")
    return {
        "relative_path": rel(path),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "title": doc.get("title"),
        "title_chars": len(doc.get("title") or ""),
        "description_chars": len(doc.get("description") or "") if doc.get("description") is not None else None,
        "tags_count": len(doc.get("tags") or []) if doc.get("tags") is not None else None,
        "tags_joined_chars": len(",".join(doc.get("tags") or [])) if doc.get("tags") is not None else None,
        "chapters": len(doc.get("chapters") or []),
        "chapters_count": len(doc.get("chapters") or []),
        "limits": doc.get("limits"),
        "synthetic_media": None if sm is None else {
            "declared": sm.get("declared"),
            "field": sm.get("field"),
            "value": sm.get("value"),
            "surface": sm.get("surface"),
            "assets_count": len(sm.get("assets") or []),
            "operator_required": sm.get("operator_required"),
        },
        "checks_ok": all(c.get("ok") for c in doc.get("checks", [])),
        "checks": doc.get("checks"),
    }


def upload_entry(p: str, surface: str) -> dict | None:
    f = ROOT / "reports" / p / f"upload-{surface}-dryrun.json"
    if not f.exists():
        return None
    wrap = load(f)
    res = wrap.get("result", {})
    return {
        "report": rel(f),
        "exit_code": wrap.get("exit_code"),
        "success": res.get("success"),
        "code": res.get("code"),
        "message": res.get("message"),
        "synthetic_media": res.get("synthetic_media"),
    }


def main() -> int:
    platforms: dict = {}
    for p in PLATFORMS:
        vdir = ROOT / "deliverables" / p
        video = vdir / "video" / f"lunar-spellcast-{p}.mp4"
        manifest = vdir / "video" / f"lunar-spellcast-{p}.mp4.manifest.json"
        cover_dir = vdir / "cover"
        if p == "pornhub":
            cover = cover_dir / "pornhub-thumb-640x360.jpg"
            sidecar = None
        else:
            cover = cover_dir / f"{p}-cover.jpg"
            sidecar = cover_dir / f"{p}-cover.jpg.generation.json"
        meta = vdir / "metadata" / f"{p}.metadata.json"
        extra = {}
        if p == "x":
            extra["source_copy"] = "deliverables/tiktok/video/lunar-spellcast-tiktok.mp4"
            extra["note"] = "byte-identical copy of the tiktok portrait master"
            xt_manifest = ROOT / "deliverables" / "tiktok" / "video" / "lunar-spellcast-tiktok.mp4.manifest.json"
            ve = video_entry(
                video, manifest=None, verify=ROOT / "reports" / "x" / "verify.json",
                loudness=ROOT / "reports" / "x" / "loudness.json",
                probe=ROOT / "reports" / "x" / "ffprobe.json", extra=extra,
            )
            ve["borrowed_edit_manifest"] = rel(xt_manifest)
            ve["borrowed_edit_manifest_platform"] = "tiktok"
            ve["borrowed_edit_manifest_checks_ok"] = all(c["ok"] for c in load(xt_manifest)["checks"])
            fb = video / ".." / "lunar-spellcast-x-720x1280.mp4"
            fb = (ROOT / "deliverables" / "x" / "video" / "lunar-spellcast-x-720x1280.mp4").resolve()
            platforms[p] = {
                "video": ve,
                "fallback": video_entry(
                    fb, manifest=None, verify=ROOT / "reports" / "x" / "verify-720x1280.json",
                    loudness=ROOT / "reports" / "x" / "loudness-720x1280.json",
                    probe=ROOT / "reports" / "x" / "ffprobe-720x1280.json",
                    extra={"note": "720x1280 H.264/AAC fallback re-encoded from the 1080x1920 master",
                           "command": "ffmpeg -i <tiktok master> -vf scale=720:1280:flags=lanczos -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart"},
                ),
                "cover": cover_entry(cover, sidecar),
                "metadata": metadata_entry(meta),
                "reports": {
                    "ffprobe": f"reports/{p}/ffprobe.json",
                    "verify": f"reports/{p}/verify.json",
                    "loudness": f"reports/{p}/loudness.json",
                    "fallback_ffprobe": f"reports/{p}/ffprobe-720x1280.json",
                    "fallback_verify": f"reports/{p}/verify-720x1280.json",
                    "fallback_loudness": f"reports/{p}/loudness-720x1280.json",
                    "upload_api_dryrun": f"reports/{p}/upload-api-dryrun.json",
                    "upload_webbridge_attach_dryrun": f"reports/{p}/upload-webbridge-attach-dryrun.json",
                    "upload_agent_browser_attach_dryrun": f"reports/{p}/upload-agent-browser-attach-dryrun.json",
                },
                "uploads": {
                    "api": upload_entry(p, "api"),
                    "webbridge": upload_entry(p, "webbridge-attach"),
                    "agent-browser": upload_entry(p, "agent-browser-attach"),
                },
            }
            continue
        reports = {
            "ffprobe": f"reports/{p}/ffprobe.json",
            "verify": f"reports/{p}/verify.json",
            "loudness": f"reports/{p}/loudness.json",
            "upload_api_dryrun": f"reports/{p}/upload-api-dryrun.json",
            "upload_webbridge_attach_dryrun": f"reports/{p}/upload-webbridge-attach-dryrun.json",
            "upload_agent_browser_attach_dryrun": f"reports/{p}/upload-agent-browser-attach-dryrun.json",
        }
        if p == "tiktok":
            reports["poster"] = f"reports/{p}/poster-1333.png"
        platforms[p] = {
            "video": video_entry(
                video, manifest=manifest if manifest.exists() else None,
                verify=ROOT / "reports" / p / "verify.json",
                loudness=ROOT / "reports" / p / "loudness.json",
                probe=ROOT / "reports" / p / "ffprobe.json",
                extra={"edit_manifest_checks_ok": all(c["ok"] for c in load(manifest)["checks"]) if manifest.exists() else None},
            ),
            "cover": cover_entry(cover, sidecar),
            "metadata": metadata_entry(meta),
            "reports": reports,
            "uploads": {
                "api": upload_entry(p, "api"),
                "webbridge": upload_entry(p, "webbridge-attach"),
                "agent-browser": upload_entry(p, "agent-browser-attach"),
            },
        }

    asset_specs = [
        ("style", "assets/style.json"),
        ("sfx_manifest", "assets/sfx/sfx.json"),
        ("vfx_lunar_sigil", "assets/vfx/lunar-sigil.png"),
        ("vfx_chidori_bolt", "assets/vfx/chidori-bolt.png"),
        ("palette", "assets/palette/palette.json"),
        ("cover_background_tiktok", "assets/images/lunar-cover-tiktok.jpg"),
        ("cover_background_tiktok_sidecar", "assets/images/lunar-cover-tiktok.jpg.generation.json"),
        ("cover_background_youtube", "assets/images/lunar-cover-youtube.png"),
        ("cover_background_youtube_sidecar", "assets/images/lunar-cover-youtube.png.generation.json"),
        ("chapters", "assets/chapters.json"),
    ]
    for wav in sorted((ROOT / "assets" / "sfx").glob("*.wav")):
        asset_specs.append((f"sfx_{wav.stem}", rel(wav)))
    for p in PLATFORMS:
        asset_specs.append((f"tags_{p}", f"assets/tags-{p}.json"))
    assets = []
    for role, r in asset_specs:
        f = ROOT / r
        assets.append({"role": role, "relative_path": r, "sha256": sha256(f), "bytes": f.stat().st_size})

    # cue frames
    frames = sorted((ROOT / "reports" / "frames").glob("*.png"))
    frame_entries = [{"relative_path": rel(f), "sha256": sha256(f), "bytes": f.stat().st_size} for f in frames]

    all_ok = True
    problems = []
    for p in PLATFORMS:
        pe = platforms[p]
        if pe["video"]["verify_ok"] is not True:
            all_ok = False
            problems.append(f"{p}: video verify not ok")
        if pe["video"].get("edit_manifest_checks_ok") is False:
            all_ok = False
            problems.append(f"{p}: edit manifest checks failed")
        if pe["metadata"]["checks_ok"] is not True:
            all_ok = False
            problems.append(f"{p}: metadata checks failed")
        if pe["cover"].get("sidecar") and pe["cover"].get("sidecar_sha256_matches") is False:
            all_ok = False
            problems.append(f"{p}: cover sidecar sha256 mismatch")
        if pe["video"]["bytes"] != pe["video"]["bytes"] or pe["video"]["sha256"] != sha256(ROOT / pe["video"]["relative_path"]):
            all_ok = False
            problems.append(f"{p}: video hash mismatch")
        if pe["cover"]["sha256"] != sha256(ROOT / pe["cover"]["relative_path"]):
            all_ok = False
            problems.append(f"{p}: cover hash mismatch")
    x_fb = platforms["x"]["fallback"]
    if x_fb["verify_ok"] is not True:
        all_ok = False
        problems.append("x fallback verify not ok")

    summary = {
        "platforms": len(PLATFORMS),
        "videos": sum(1 for p in PLATFORMS if platforms[p].get("video")) + 1,
        "videos_verified": sum(1 for p in PLATFORMS if platforms[p]["video"]["verify_ok"]) + (1 if x_fb["verify_ok"] else 0),
        "covers": len(PLATFORMS),
        "metadata": len(PLATFORMS),
        "synthetic_declared_platforms": [p for p in PLATFORMS if (platforms[p]["metadata"]["synthetic_media"] or {}).get("declared")],
        "synthetic_null_platforms": [p for p in PLATFORMS if platforms[p]["metadata"]["synthetic_media"] is None],
        "assets": len(assets),
        "cue_frames": len(frame_entries),
        "total_deliverable_bytes": sum(
            platforms[p]["video"]["bytes"] + platforms[p]["cover"]["bytes"] + platforms[p]["metadata"]["bytes"]
            for p in PLATFORMS
        ) + x_fb["bytes"],
        "all_checks_ok": all_ok,
        "problems": problems,
    }

    manifest = {
        "kind": "lunar-production-manifest",
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": "out/lunar-spellcast",
        "paths_relative_to": "out/lunar-spellcast",
        "source_clip": {
            "name": "lunaticspellcasting.mp4",
            "sha256": "2c5f4ff6a907dcfb7d835deda20df6eeadcb74a6a7323cb2829d8954c068f477",
            "trim": {"source_start_seconds": 563, "source_end_seconds": 910, "duration_seconds": 347,
                     "source_start_time": "09:23", "source_end_time": "15:10"},
        },
        "timeline": {"relative_path": "timeline/lunar-timeline.json",
                     "sha256": sha256(ROOT / "timeline" / "lunar-timeline.json")},
        "platforms": platforms,
        "assets": assets,
        "cue_frames": frame_entries,
        "reports": {
            "production": "reports/production.json",
            "uploads_dry_run": "reports/uploads-dry-run.json",
        },
        "summary": summary,
        "evidence": {"manifest": "MEASURED", "verification": "MEASURED"},
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # SHA256SUMS: deliverables/ all files (non-hidden) + assets/ used
    sums_paths = set()
    for f in (ROOT / "deliverables").rglob("*"):
        if f.is_file() and not f.name.startswith("."):
            sums_paths.add(f)
    for a in assets:
        sums_paths.add(ROOT / a["relative_path"])
    sums = sorted((sha256(f), rel(f)) for f in sums_paths)
    (ROOT / "SHA256SUMS").write_text("".join(f"{h}  {r}\n" for h, r in sums), encoding="utf-8")
    print(json.dumps({"ok": all_ok, "problems": problems, "summary": summary, "sha256sums_entries": len(sums)}, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
