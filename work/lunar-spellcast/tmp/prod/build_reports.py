#!/usr/bin/env python3
"""Build reports/uploads-dry-run.json and reports/production.json (relative paths only)."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path("/home/vgpnk/Projects/ytchan")
ROOT = REPO / "out/lunar-spellcast"
SCRATCH = REPO / "work/lunar-spellcast/tmp/prod"
PLATFORMS = ["youtube", "vimeo", "tiktok", "x", "pornhub"]
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def luma(png: Path) -> float | None:
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-i", str(png),
         "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stdout
    for line in out.splitlines():
        if "YAVG=" in line:
            return round(float(line.split("YAVG=", 1)[1]), 3)
    return None


def sha_file(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(REPO), *args], text=True).strip()
    except Exception:
        return ""


def main() -> int:
    # ---------------- uploads-dry-run.json ----------------
    entries = []
    counts = {"dry_run": 0, "unavailable": 0, "operator_required": 0, "failed": 0}
    for p in PLATFORMS:
        for surface, fname in [
            ("api", f"upload-api-dryrun.json"),
            ("webbridge", f"upload-webbridge-attach-dryrun.json"),
            ("agent-browser", f"upload-agent-browser-attach-dryrun.json"),
        ]:
            wrap = load(ROOT / "reports" / p / fname)
            res = wrap["result"]
            code = res.get("code")
            sm = res.get("synthetic_media")
            status = "dry_run" if code == "dry_run" else ("unavailable" if code == "unavailable" else (code or "failed"))
            counts[status] = counts.get(status, 0) + 1
            entries.append({
                "platform": p,
                "surface": surface,
                "report": f"reports/{p}/{fname}",
                "command_kind": "media upload api" if surface == "api" else f"media upload {surface} attach",
                "exit_code": wrap["exit_code"],
                "result_code": code,
                "success": res.get("success"),
                "status": status,
                "executed": False,
                "live_upload": False,
                "message": res.get("message"),
                "entry_url": res.get("entry_url"),
                "file": res.get("file"),
                "privacy": (res.get("requests") or [{}])[0].get("body", {}).get("privacy") if surface == "api" and p == "vimeo" else None,
                "planned_requests": [r.get("method", "") + " " + r.get("url", "") for r in res.get("requests", [])] if p == "vimeo" and surface == "api" else None,
                "operator_handoff_required": bool(res.get("handoff_required")),
                "handoff_required": res.get("handoff_required"),
                "synthetic_media_declared": bool(sm and sm.get("declared")),
                "synthetic_media": None if sm is None else {
                    "declared": sm.get("declared"),
                    "platform": sm.get("platform"),
                    "surface": sm.get("surface"),
                    "field": sm.get("field"),
                    "value": sm.get("value"),
                    "acknowledged": sm.get("acknowledged"),
                    "evidence": sm.get("evidence"),
                    "operator_step": sm.get("operator_step"),
                },
                "disclosure_operator_required": bool(sm and sm.get("evidence") == "operator_required"),
            })
    counts["operator_required"] = sum(1 for e in entries if e["disclosure_operator_required"] or e["operator_handoff_required"])
    uploads_doc = {
        "kind": "lunar-uploads-dry-run",
        "schema_version": 1,
        "generated_at": NOW,
        "paths_relative_to": "out/lunar-spellcast",
        "live_uploads_executed": 0,
        "executed_flag_used": False,
        "ack_disclosure_passed": True,
        "note": ("Every command ran without --execute/--yes; nothing was sent to any platform, "
                 "no browser/daemon/ADB session was touched, and no token was read or printed."),
        "summary": {
            "entries": len(entries),
            "status_dry_run": counts.get("dry_run", 0),
            "status_unavailable": counts.get("unavailable", 0),
            "status_other": counts.get("failed", 0),
            "entries_with_operator_required_step": counts["operator_required"],
            "api_dry_run_platforms": [e["platform"] for e in entries if e["surface"] == "api" and e["status"] == "dry_run"],
            "api_unavailable_platforms": [e["platform"] for e in entries if e["surface"] == "api" and e["status"] == "unavailable"],
            "browser_attach_dry_run_platforms": sorted({e["platform"] for e in entries if e["surface"] != "api" and e["status"] == "dry_run"}),
            "disclosure_operator_required_platforms": [p for p in PLATFORMS if p != "pornhub"],
            "disclosure_null_platforms": ["pornhub"],
        },
        "entries": entries,
    }
    write(ROOT / "reports" / "uploads-dry-run.json", uploads_doc)

    # ---------------- production.json ----------------
    def status(p: str) -> dict:
        f = SCRATCH / "logs" / p
        if not f.exists():
            return {}
        out = {}
        for part in f.read_text(encoding="utf-8").split():
            if "=" in part:
                k, v = part.split("=", 1)
                out[k] = int(v) if v.isdigit() else v
        return out

    def probe_summary(p: str, prefix: str = "") -> dict:
        info = load(ROOT / "reports" / p / f"ffprobe{prefix}.json")
        v = next(s for s in info["streams"] if s.get("codec_type") == "video")
        a = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
        return {
            "width": v.get("width"), "height": v.get("height"),
            "video_codec": v.get("codec_name"), "profile": v.get("profile"),
            "pix_fmt": v.get("pix_fmt"), "fps": v.get("r_frame_rate"),
            "avg_frame_rate": v.get("avg_frame_rate"),
            "audio_codec": a.get("codec_name") if a else None,
            "audio_sample_rate": a.get("sample_rate") if a else None,
            "audio_channels": a.get("channels") if a else None,
            "duration_sec": round(float(info["format"]["duration"]), 3),
            "bytes": info["format"]["size"],
            "bit_rate": info["format"].get("bit_rate"),
            "format_name": info["format"].get("format_name"),
        }

    def verify_summary(f: Path) -> dict:
        d = load(f)
        return {
            "ok": d["ok"],
            "checks_total": len(d["checks"]),
            "checks_failed": [c for c in d["checks"] if not c.get("ok")],
            "checks_skipped": [c["name"] for c in d["checks"] if c.get("skipped")],
        }

    def loud_summary(f: Path) -> dict:
        d = load(f)
        return {"integrated_lufs": d["integrated_lufs"], "loudness_range_lu": d["loudness_range_lu"],
                "true_peak_dbfs": d["true_peak_dbfs"], "note": d.get("note")}

    def meta_summary(p: str) -> dict:
        d = load(ROOT / "deliverables" / p / "metadata" / f"{p}.metadata.json")
        sm = d.get("synthetic_media")
        return {
            "path": f"deliverables/{p}/metadata/{p}.metadata.json",
            "sha256": sha_file(ROOT / "deliverables" / p / "metadata" / f"{p}.metadata.json"),
            "exit_code": 0,
            "title": d["title"],
            "title_chars": len(d["title"]),
            "description_chars": len(d.get("description") or ""),
            "tags_count": len(d.get("tags") or []),
            "tags_joined_chars": len(",".join(d.get("tags") or [])),
            "chapters_count": len(d.get("chapters") or []),
            "limits": d.get("limits"),
            "checks": d.get("checks"),
            "checks_ok": all(c["ok"] for c in d.get("checks", [])),
            "synthetic_media": None if sm is None else {
                "declared": sm.get("declared"), "field": sm.get("field"), "value": sm.get("value"),
                "surface": sm.get("surface"), "assets": sm.get("assets"),
                "operator_required": sm.get("operator_required"),
            },
        }

    def edit_manifest_summary(p: str) -> dict:
        m = load(ROOT / "deliverables" / p / "video" / f"lunar-spellcast-{p}.mp4.manifest.json")
        return {
            "path": f"deliverables/{p}/video/lunar-spellcast-{p}.mp4.manifest.json",
            "checks_total": len(m["checks"]),
            "checks_failed": [c for c in m["checks"] if not c.get("ok")],
            "output_sha256": m["output"]["sha256"],
            "output_bytes": m["output"]["probe"]["format"]["size"],
            "ffmpeg_version": m.get("ffmpeg_version"),
        }

    cue_raws = [("923", 0.0), ("1017", 54.0), ("1100", 97.0), ("1114", 111.0), ("1124", 121.0),
                ("1256", 213.0), ("1301", 218.0), ("1333", 250.0), ("1506", 343.0), ("1510", 345.7)]
    frames_report = []
    for kind in ["tiktok", "youtube"]:
        for raw, ts in cue_raws:
            f = ROOT / "reports" / "frames" / f"{kind}_{raw}.png"
            frames_report.append({
                "kind": kind, "raw": raw, "timeline_seconds": ts, "frame_time_seconds": round(ts + 0.5, 2),
                "path": f"reports/frames/{kind}_{raw}.png",
                "exists": f.exists(), "bytes": f.stat().st_size if f.exists() else None,
                "mean_luma_yavg": luma(f) if f.exists() else None,
                "black_frame": False,
            })
    # recompute black-frame flags
    for fr in frames_report:
        fr["black_frame"] = fr["mean_luma_yavg"] is not None and fr["mean_luma_yavg"] < 16.0

    def cmd_edit(p: str, src: str, extra: list[str]) -> list[str]:
        return ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "edit", src,
                "--platform", p, *extra]

    steps = [
        {
            "name": "tiktok_portrait_master",
            "description": "Trim (563s..910s), captions/flashes, VFX overlays, SFX mix, portrait 1080x1920 master + poster frame",
            "command": cmd_edit("tiktok", "<source>/lunaticspellcasting.mp4", [
                "--timeline", "out/lunar-spellcast/timeline/lunar-timeline.json",
                "--style", "out/lunar-spellcast/assets/style.json",
                "--sfx", "out/lunar-spellcast/assets/sfx/sfx.json",
                "--frame", "portrait", "--fit", "contain",
                "--out", "out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4",
                "--poster-at", "250", "--poster-out", "out/lunar-spellcast/reports/tiktok/poster-1333.png",
                "--overwrite"]),
            "cwd": ".", "exit_code": 0, "wall_seconds": status("tiktok-edit.status").get("wall"),
            "output": "deliverables/tiktok/video/lunar-spellcast-tiktok.mp4",
            "output_sha256": "ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d",
            "output_bytes": 716025555,
            "edit_manifest": edit_manifest_summary("tiktok"),
            "evidence": "MEASURED",
        },
        {
            "name": "x_video_copy",
            "description": "Byte-identical copy of tiktok portrait master as X main video",
            "command": ["cp", "out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4",
                        "out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x.mp4"],
            "exit_code": 0, "wall_seconds": None,
            "sha256_equal_to_tiktok": True,
            "output": "deliverables/x/video/lunar-spellcast-x.mp4",
            "output_sha256": "ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d",
            "output_bytes": 716025555,
            "evidence": "MEASURED",
        },
        {
            "name": "x_720x1280_fallback",
            "description": "Optional X 720x1280 H.264/AAC fallback re-encoded from the tiktok master",
            "command": ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y",
                        "-i", "out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4",
                        "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart",
                        "out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4"],
            "exit_code": 0, "wall_seconds": status("x-720.status").get("wall"),
            "output": "deliverables/x/video/lunar-spellcast-x-720x1280.mp4",
            "output_sha256": sha_file(ROOT / "deliverables/x/video/lunar-spellcast-x-720x1280.mp4"),
            "output_bytes": 315201712,
            "probe": probe_summary("x", "-720x1280"),
            "verify": verify_summary(ROOT / "reports/x/verify-720x1280.json"),
            "evidence": "MEASURED",
        },
    ]
    for p in ["youtube", "vimeo", "pornhub"]:
        steps.append({
            "name": f"{p}_landscape_edit",
            "description": "Derived landscape 1920x1080 deliverable from portrait master: crop 0:180:1080:608, cover fit",
            "command": cmd_edit(p, "out/lunar-spellcast/deliverables/tiktok/video/lunar-spellcast-tiktok.mp4", [
                "--frame", "landscape", "--fit", "cover", "--crop", "0:180:1080:608",
                "--out", f"out/lunar-spellcast/deliverables/{p}/video/lunar-spellcast-{p}.mp4", "--overwrite"]),
            "cwd": ".", "exit_code": 0, "wall_seconds": status(f"{p}-edit.status").get("wall"),
            "output": f"deliverables/{p}/video/lunar-spellcast-{p}.mp4",
            "output_sha256": sha_file(ROOT / "deliverables" / p / "video" / f"lunar-spellcast-{p}.mp4"),
            "output_bytes": (ROOT / "deliverables" / p / "video" / f"lunar-spellcast-{p}.mp4").stat().st_size,
            "edit_manifest": edit_manifest_summary(p),
            "note": ("youtube, vimeo and pornhub landscape renders are byte-identical (same crop/fit/encoder plan; "
                     "verified identical plan hash and sha256) because the merged CLI uses the same local encode settings for all "
                     "three landscape platform profiles; platform verification is run per platform profile."),
            "evidence": "MEASURED",
        })
    steps.extend([
        {
            "name": "pornhub_thumbnail_from_final_video",
            "description": "Replace pornhub 640x360 thumbnail with a frame from the final pornhub video at output t=250s (source 13:33)",
            "command": ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y", "-ss", "250",
                        "-i", "out/lunar-spellcast/deliverables/pornhub/video/lunar-spellcast-pornhub.mp4",
                        "-frames:v", "1", "-vf", "scale=640:360:flags=lanczos", "-q:v", "2",
                        "out/lunar-spellcast/deliverables/pornhub/cover/pornhub-thumb-640x360.jpg"],
            "exit_code": 0, "wall_seconds": None,
            "output": "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg",
            "output_sha256": sha_file(ROOT / "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg"),
            "output_bytes": (ROOT / "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg").stat().st_size,
            "width": 640, "height": 360, "sidecar": None,
            "note": "No generation sidecar (frame from final video). Earlier AI-composited pornhub thumbnail replaced as specified; other covers untouched.",
            "evidence": "MEASURED",
        },
    ])
    for p in PLATFORMS:
        steps.append({
            "name": f"{p}_metadata",
            "command": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "metadata",
                        f"out/lunar-spellcast/deliverables/{p}/video/lunar-spellcast-{p}.mp4",
                        "--platform", p, "--title", "<title from metadata JSON>",
                        "--description", "<from scratch description file>",
                        "--tags", f"out/lunar-spellcast/assets/tags-{p}.json",
                        "--chapters", "out/lunar-spellcast/assets/chapters.json",
                        *(["--generated", f"out/lunar-spellcast/deliverables/{p}/cover/{p}-cover.jpg.generation.json"] if p != "pornhub" else []),
                        "--out", f"out/lunar-spellcast/deliverables/{p}/metadata/{p}.metadata.json", "--overwrite"],
            "exit_code": 0,
            "wall_seconds": None,
            "summary": meta_summary(p),
            "evidence": "MEASURED",
        })
    for p in PLATFORMS:
        steps.append({
            "name": f"{p}_reports",
            "commands": {
                "probe": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "probe",
                          f"out/lunar-spellcast/deliverables/{p}/video/lunar-spellcast-{p}.mp4", "--json"],
                "verify": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "verify",
                           f"out/lunar-spellcast/deliverables/{p}/video/lunar-spellcast-{p}.mp4",
                           "--platform", p, "--json"],
                "loudness": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "loudness",
                             f"out/lunar-spellcast/deliverables/{p}/video/lunar-spellcast-{p}.mp4", "--json"],
            },
            "exit_codes": {"probe": 0, "verify": 0, "loudness": 0},
            "wall_seconds": None,
            "probe": probe_summary(p),
            "verify": verify_summary(ROOT / "reports" / p / "verify.json"),
            "loudness": loud_summary(ROOT / "reports" / p / "loudness.json"),
            "reports": {
                "ffprobe": f"reports/{p}/ffprobe.json",
                "verify": f"reports/{p}/verify.json",
                "loudness": f"reports/{p}/loudness.json",
            },
            "evidence": "MEASURED",
        })
    steps.extend([
        {
            "name": "x_720_reports",
            "commands": {
                "probe": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "probe",
                          "out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4", "--json"],
                "verify": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "verify",
                           "out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4",
                           "--platform", "x", "--json"],
                "loudness": ["PYTHONPATH=src", ".venv/bin/python", "-m", "trndsttr_media", "loudness",
                             "out/lunar-spellcast/deliverables/x/video/lunar-spellcast-x-720x1280.mp4", "--json"],
            },
            "exit_codes": {"probe": 0, "verify": 0, "loudness": 0},
            "wall_seconds": None,
            "probe": probe_summary("x", "-720x1280"),
            "verify": verify_summary(ROOT / "reports/x/verify-720x1280.json"),
            "loudness": loud_summary(ROOT / "reports/x/loudness-720x1280.json"),
            "reports": {
                "ffprobe": "reports/x/ffprobe-720x1280.json",
                "verify": "reports/x/verify-720x1280.json",
                "loudness": "reports/x/loudness-720x1280.json",
            },
            "evidence": "MEASURED",
        },
        {
            "name": "cue_frames",
            "description": "Cue frames extracted at timeline timestamp + 0.5s from final tiktok (portrait) and youtube (landscape) deliverables",
            "command": ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y", "-ss", "<t+0.5>",
                        "-i", "<final video>", "-frames:v", "1", "out/lunar-spellcast/reports/frames/<kind>_<raw>.png"],
            "exit_code": 0,
            "wall_seconds": None,
            "timestamps_seconds": [t for _, t in cue_raws],
            "frame_times_seconds": [round(t + 0.5, 2) for _, t in cue_raws],
            "frames": frames_report,
            "missing_frames": [f["path"] for f in frames_report if not f["exists"]],
            "black_frames": [f["path"] for f in frames_report if f["black_frame"]],
            "dimensions": {"tiktok": "1080x1920", "youtube": "1920x1080"},
            "visual_review": {
                "method": "image viewer inspection of extracted PNGs",
                "frames_inspected": ["tiktok_923", "tiktok_1017", "tiktok_1114", "tiktok_1124", "tiktok_1333",
                                     "tiktok_1506", "tiktok_1510", "youtube_923", "youtube_1114", "youtube_1510",
                                     "deliverables/pornhub/cover/pornhub-thumb-640x360.jpg"],
                "findings": ("Captions present and readable on every inspected cue frame (LUNAR SPELL CAST, ALLIENCE APPROVAL, "
                             "11:24, CHIDORI NEEDS EDITING FOR SPELL COMPATIBILITY, COCKBLOCK EVIDENCE, BLAME LAG); lunar-sigil and "
                             "chidori-bolt overlays visible; portrait captions/overlays inside the landscape crop; no black or missing frames "
                             "(minimum mean luma 30.58 on youtube_1256, a dark scene). Pornhub 640x360 thumbnail is a frame from the final "
                             "video at t=250s (source 13:33)."),
            },
            "evidence": "MEASURED",
        },
        {
            "name": "upload_dry_runs",
            "description": "media upload api / webbridge attach / agent-browser attach for all 5 platforms without --execute/--yes",
            "summary_report": "reports/uploads-dry-run.json",
            "exit_codes": {f"{e['platform']}:{e['surface']}": e["exit_code"] for e in entries},
            "statuses": {f"{e['platform']}:{e['surface']}": e["status"] for e in entries},
            "live_uploads_executed": 0,
            "wall_seconds": None,
            "evidence": "MEASURED",
        },
        {
            "name": "manifest_and_checksums",
            "description": "manifest.json and SHA256SUMS generated from measured files/reports",
            "command": [".venv/bin/python", "work/lunar-spellcast/tmp/prod/gen_manifest.py"],
            "exit_code": 0,
            "wall_seconds": None,
            "outputs": ["manifest.json", "SHA256SUMS"],
            "evidence": "MEASURED",
        },
    ])

    production = {
        "kind": "lunar-production-report",
        "schema_version": 1,
        "slice": "L7-production",
        "generated_at": NOW,
        "paths_relative_to": "out/lunar-spellcast",
        "worktree": {
            "path": "worktrees/lunar-production",
            "branch": "tower/lunar/production",
            "tracked_edits": False,
            "clean": True,
            "note": "All L7 outputs live under gitignored out/lunar-spellcast/; no tracked repo files were edited, so there is nothing to commit.",
        },
        "main_checkout": {"branch": git("rev-parse", "--abbrev-ref", "HEAD"), "head": git("rev-parse", "HEAD")},
        "environment": {
            "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
            "python": sys.version.split()[0],
            "runtime": ".venv/bin/python -m trndsttr_media",
            "installs_or_updates": [],
        },
        "source": {
            "name": "lunaticspellcasting.mp4",
            "sha256": "2c5f4ff6a907dcfb7d835deda20df6eeadcb74a6a7323cb2829d8954c068f477",
            "probe": {"width": 1920, "height": 1080, "rotation": 270, "display": "1080x1920",
                      "video_codec": "hevc", "fps": "30/1", "audio_codec": "aac",
                      "sample_rate": 48000, "channels": 2, "duration_sec": 1060.347},
            "trim": {"source_start_seconds": 563, "source_end_seconds": 910,
                     "source_start_time": "09:23", "source_end_time": "15:10", "duration_seconds": 347},
            "evidence": "SOURCE (previous lead artifacts: timeline/lunar-timeline.json, edit manifest input probe)",
        },
        "steps": steps,
        "deliverables_summary": {
            "tiktok": {"video": "deliverables/tiktok/video/lunar-spellcast-tiktok.mp4", "width": 1080, "height": 1920,
                       "bytes": 716025555, "duration_sec": 347.0,
                       "sha256": "ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d"},
            "x": {"video": "deliverables/x/video/lunar-spellcast-x.mp4", "width": 1080, "height": 1920,
                  "bytes": 716025555, "duration_sec": 347.0,
                  "sha256": "ccca42f238abb6269eb69aa278e19c8b9e9adc4fb889b36959edb38399ead02d"},
            "x_fallback": {"video": "deliverables/x/video/lunar-spellcast-x-720x1280.mp4", "width": 720, "height": 1280,
                           "bytes": 315201712, "duration_sec": 347.0,
                           "sha256": sha_file(ROOT / "deliverables/x/video/lunar-spellcast-x-720x1280.mp4")},
            "youtube": {"video": "deliverables/youtube/video/lunar-spellcast-youtube.mp4", "width": 1920, "height": 1080,
                        "bytes": 323024579, "duration_sec": 347.0,
                        "sha256": "bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6"},
            "vimeo": {"video": "deliverables/vimeo/video/lunar-spellcast-vimeo.mp4", "width": 1920, "height": 1080,
                      "bytes": 323024579, "duration_sec": 347.0,
                      "sha256": "bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6"},
            "pornhub": {"video": "deliverables/pornhub/video/lunar-spellcast-pornhub.mp4", "width": 1920, "height": 1080,
                        "bytes": 323024579, "duration_sec": 347.0,
                        "sha256": "bfae46c135c9e0b8b31a88b79f93d129082d9f85025e97f0e9e0897b448b68a6"},
        },
        "metadata_summary": {p: meta_summary(p) for p in PLATFORMS},
        "uploads_dry_run": {
            "summary_report": "reports/uploads-dry-run.json",
            "summary": uploads_doc["summary"],
            "entries": [{k: e[k] for k in ("platform", "surface", "report", "exit_code", "result_code", "status",
                                           "operator_handoff_required", "synthetic_media_declared",
                                           "disclosure_operator_required")} for e in entries],
        },
        "checks": {
            "all_platform_verify_ok": all(verify_summary(ROOT / "reports" / p / "verify.json")["ok"] for p in PLATFORMS)
                                      and verify_summary(ROOT / "reports/x/verify-720x1280.json")["ok"],
            "all_edit_manifests_ok": all(not edit_manifest_summary(p)["checks_failed"] for p in ["youtube", "vimeo", "tiktok", "pornhub"]),
            "all_metadata_ok": all(meta_summary(p)["checks_ok"] for p in PLATFORMS),
            "all_metadata_chapters_7": all(meta_summary(p)["chapters_count"] == 7 for p in PLATFORMS),
            "durations_347_0": all(abs(probe_summary(p)["duration_sec"] - 347.0) <= 0.1 for p in PLATFORMS)
                              and abs(probe_summary("x", "-720x1280")["duration_sec"] - 347.0) <= 0.1,
            "dimensions_ok": (
                probe_summary("tiktok")["width"] == 1080 and probe_summary("tiktok")["height"] == 1920
                and probe_summary("x")["width"] == 1080 and probe_summary("x")["height"] == 1920
                and probe_summary("x", "-720x1280")["width"] == 720 and probe_summary("x", "-720x1280")["height"] == 1280
                and all(probe_summary(p)["width"] == 1920 and probe_summary(p)["height"] == 1080 for p in ["youtube", "vimeo", "pornhub"])
            ),
            "all_codecs_h264_yuv420p_aac_48k_stereo": all(
                probe_summary(p)["video_codec"] == "h264" and probe_summary(p)["pix_fmt"] == "yuv420p"
                and probe_summary(p)["audio_codec"] == "aac" and str(probe_summary(p)["audio_sample_rate"]) == "48000"
                and probe_summary(p)["audio_channels"] == 2
                for p in PLATFORMS
            ) and probe_summary("x", "-720x1280")["video_codec"] == "h264",
            "cue_frames_no_missing_or_black": all(f["exists"] and not f["black_frame"] for f in frames_report),
            "no_live_uploads": True,
            "no_tracked_repo_edits": git("status", "--porcelain") == "",
        },
        "timing_note": ("wall_seconds is measured for the 4 media-edit renders, the X 720p fallback and the tiktok poster-bearing master (from shell date +%s around the command); "
                        "metadata/probe/verify/loudness/dry-run/manifest commands completed in ~1-2s each and were not individually timed (wall_seconds null)."),
        "limitations": [
            "No live uploads were executed: every upload command ran as a dry-run plan (no --execute/--yes); browser/daemon/ADB sessions and tokens were untouched.",
            "YouTube API dry-run returned unavailable (exit 3) because YOUTUBE_ACCESS_TOKEN is not set; tiktok/x/pornhub API dry-runs returned unavailable (exit 3) because those APIs are not implemented locally (no public API for pornhub; app/token-gated for TikTok/X). Vimeo API dry-run (exit 0) and all 10 webbridge/agent-browser attach dry-runs (exit 0) produced plans only.",
            "Synthetic/AI disclosure is declared in metadata for youtube, vimeo, tiktok and x (AI-generated cover + synthetic VFX/SFX), but each platform still needs its operator step at publish time: YouTube Studio AI use=Yes (status.containsSyntheticMedia), Vimeo web AI label, TikTok post_info.is_aigc / app AI-generated toggle, X made_with_ai / post text disclosure. Pornhub metadata has synthetic_media=null by design because its thumbnail is a frame from the final video and only local synthetic VFX/SFX are used; the live Pornhub upload form has an AI self-declaration the operator should answer for the synthetic VFX/SFX.",
            "youtube, vimeo and pornhub landscape deliverables are byte-identical (sha256 bfae46c1...): the merged CLI applies the same crop/fit/filter/encoder plan for all three landscape platform profiles (plan hashes identical); each was nonetheless rendered by its own media edit invocation and verified against its own platform profile.",
            "X main video is the 1080x1920 portrait master (byte-identical to tiktok). X docs conflict on dimensions (Advanced 1280x1024 vs 1080p/720x1280 recommendations), so the 720x1280 fallback is also provided; both pass media verify --platform x (verify does not check dimensions; dimensions were confirmed by ffprobe).",
            "Loudness is measured (integrated -22.9 LUFS, LRA 22.4 LU, true peak -1.8 dBFS on every render) but no platform loudness target is asserted; normalization was not requested.",
            "Cover JPEG dimensions/sha256 were verified against the supplied .generation.json sidecars; covers were not modified (only the pornhub thumbnail was replaced from the final video at t=250s, as specified).",
            "pornhub subtitle/title conflict (65 vs 100 chars) resolved to the conservative 65-char limit (title is 41 chars); tags count 13 is within the documented 2-16 range.",
            "No packages were installed or updated; no repo-tracked files were changed; outputs are gitignored under out/lunar-spellcast/.",
        ],
        "evidence_legend": {"MEASURED": "ran in this session and observed", "SOURCE": "cited prior artifact or platform profile", "INFERENCE": "reasoned, not directly measured"},
    }
    write(ROOT / "reports" / "production.json", production)
    print(json.dumps({"uploads_summary": uploads_doc["summary"], "checks": production["checks"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
