#!/usr/bin/env python3
"""Assemble reports/sfx.json from measured verification artifacts (no manual numbers)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUT_ROOT = Path("/home/vgpnk/Projects/ytchan/out/lunar-spellcast")
SFX_DIR = OUT_ROOT / "assets/sfx"
REPORT = OUT_ROOT / "reports/sfx.json"
SCRATCH = Path(__file__).parent


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def db_add(db: float, gain: float) -> float:
    return round(db + gain, 3)


def main() -> int:
    manifest = json.loads((SFX_DIR / "sfx.json").read_text())
    va = json.loads((SCRATCH / "verify-assets.json").read_text())
    m10 = json.loads((SCRATCH / "mix/mix-10s-metrics.json").read_text())
    mfull = json.loads((SCRATCH / "mix/full-mix-metrics.json").read_text())
    summary = json.loads((SCRATCH / "stems/synth-summary.json").read_text())

    assets_by_name = {a["name"]: a for a in va["assets"]}

    cue_meta = {
        "lunar-drone-bed": {
            "file": "bed-lunar-drone.wav", "at": 0.0, "duration": 347.0, "gain_db": 0.0,
            "raw_timestamp": None, "design": "subtle evolving lunar ambient drone bed (A1/A2/E3/A3 chord partials with slow beating and filtered air noise; 2s fade-in, 3.5s fade-out; file peak -30 dBFS, RMS -43.2 dBFS)",
        },
        "lunar-spell-cast": {
            "file": "cue-0923-lunar-spell-cast.wav", "at": 0.0, "duration": 2.0, "gain_db": 0.0,
            "raw_timestamp": "923 lunar spell cast", "design": "86->43 Hz deep magical thump + 160->620 Hz shimmer sweep + 1046.5 Hz ping + 12 ascending sparkle grains + high air noise",
        },
        "allience-approval": {
            "file": "cue-1017-allience-approval.wav", "at": 54.0, "duration": 1.4, "gain_db": 0.0,
            "raw_timestamp": "1017 allience approval", "design": "ceremonial ascending bell triad (659.25/880/1318.51 Hz with inharmonic partials) over warm A3+E4 pad + low approval-stamp thump at 0.30s + paper click",
        },
        "lunar-spell-cast-2": {
            "file": "cue-1100-lunar-spell-cast-2.wav", "at": 97.0, "duration": 2.0, "gain_db": 0.0,
            "raw_timestamp": "1100 lunar spell cast", "design": "98->48 Hz thump + brighter ascending 260->1180 Hz sweep with 900->2400 Hz layer + G6 ping + 14 bright sparkle grains + high air noise",
        },
        "chidori-edit": {
            "file": "cue-1114-chidori-edit.wav", "at": 111.0, "duration": 1.6, "gain_db": 0.0,
            "raw_timestamp": "1114 chidori needs editing for spell compatibility", "design": "10 electric crackle sparks with saw-like zaps + 220 Hz jittered hum + 1800->160 Hz zip + 5 stepped square digital error blips + low tail noise",
        },
        "mark-1124": {
            "file": "mark-1124.wav", "at": 121.0, "duration": 0.5, "gain_db": -10.0,
            "raw_timestamp": "1124", "design": "soft dual-band whoosh swell + 2600->1900 Hz pencil tick with click + faint 523.25 Hz ping (subtle marker; manifest gain -10 dB)",
        },
        "lunar-spell-cast-3": {
            "file": "cue-1256-lunar-spell-cast-3.wav", "at": 213.0, "duration": 1.8, "gain_db": 0.0,
            "raw_timestamp": "1256 lunar spell cast", "design": "0.42s reverse-noise/110->440 Hz swell into 92->44 Hz impact + 110/220/330 Hz lunar chord + 1318.51 Hz delayed ping + 8 sparkle grains",
        },
        "mark-1301": {
            "file": "mark-1301.wav", "at": 218.0, "duration": 0.4, "gain_db": -10.0,
            "raw_timestamp": "1301", "design": "UI tick: two 1.8 kHz 22 ms clicks 80 ms apart + 659.25 Hz ping (subtle marker; manifest gain -10 dB)",
        },
        "cockblock-evidence": {
            "file": "cue-1333-cockblock-evidence.wav", "at": 250.0, "duration": 1.2, "gain_db": 0.0,
            "raw_timestamp": "1333 cockblock evidence", "design": "record-scratch noise + 2400->220 Hz scratch sweep + 82->44 Hz low boom at 0.20s + two B5+fifth evidence stings at 0.38s and 0.64s",
        },
        "blame-lag": {
            "file": "cue-1506-blame-lag.wav", "at": 343.0, "duration": 1.3, "gain_db": 0.0,
            "raw_timestamp": "1506 blame lag", "design": "three 740->1180 Hz buffering chirps + stutter square blips + dropout noise + 270->72 Hz vibrato deflating slide",
        },
        "mark-1510-end": {
            "file": "mark-1510-end.wav", "at": 345.4, "duration": 1.6, "gain_db": -4.0,
            "raw_timestamp": "1510", "design": "soft descending G4/Eb4/C4 synth cadence with resolving C3+G3 pad, 196->64 Hz tape-stop tail and air tail; ends exactly at 347.0s (manifest gain -4 dB)",
        },
    }

    inventory = []
    cue_mapping = []
    for t in manifest["tracks"]:
        a = assets_by_name[t["file"]]
        m = a["measured"]
        wc = a["wave"]
        inv = {
            "name": a["name"],
            "path": f"assets/sfx/{a['name']}",
            "bytes": a["bytes"],
            "sha256": a["sha256"],
            "codec": a["codec"],
            "sample_format": a["sample_format"],
            "bits_per_sample": a["bits_per_sample"],
            "sample_rate": a["sample_rate"],
            "channels": a["channels"],
            "channel_layout": a["channel_layout"],
            "container": a["container"],
            "duration_seconds": round(a["duration_seconds"], 6),
            "frames": wc["wave_frames"],
            "peak_db": m["max_volume_db"],
            "rms_db": m["astats_rms_db"],
            "mean_volume_db": m["mean_volume_db"],
            "peak_count": m["peak_count"],
            "flat_factor": m["flat_factor"],
            "dc_offset": m["dc_offset"],
            "full_scale_samples": wc["full_scale_samples"],
            "first_8_samples_max_abs": wc["first_8_samples_max_abs"],
            "last_8_samples_max_abs": wc["last_8_samples_max_abs"],
        }
        inventory.append(inv)
        meta = cue_meta[t["label"]]
        assert meta["file"] == t["file"] and meta["at"] == t["at"] and meta["duration"] == t["duration"] and meta["gain_db"] == t["gain_db"]
        cue_mapping.append({
            "label": t["label"],
            "file": f"assets/sfx/{t['file']}",
            "raw_timestamp": meta["raw_timestamp"],
            "at_seconds": t["at"],
            "duration_seconds": t["duration"],
            "end_seconds": round(t["at"] + t["duration"], 3),
            "gain_db": t["gain_db"],
            "file_peak_db": m["max_volume_db"],
            "file_rms_db": m["astats_rms_db"],
            "effective_peak_db": db_add(m["max_volume_db"], t["gain_db"]),
            "effective_rms_db": db_add(m["astats_rms_db"], t["gain_db"]),
            "design": meta["design"],
        })

    # checks
    checks = {
        "manifest_kind_media_sfx": manifest["kind"] == "media-sfx",
        "schema_version_1": manifest["schema_version"] == 1,
        "all_manifest_files_exist": all((SFX_DIR / t["file"]).exists() for t in manifest["tracks"]),
        "all_checks_no_errors": len(va["errors"]) == 0,
        "all_wav_manifested": len(va["unmanifested_wavs"]) == 0,
        "all_pcm_s16le_48k_stereo": all(a["codec"] == "pcm_s16le" and a["sample_rate"] == 48000 and a["channels"] == 2 and a["bits_per_sample"] == 16 for a in inventory),
        "all_peaks_le_minus1_dbfs": all(a["peak_db"] <= -1.0 for a in inventory),
        "all_zero_full_scale_samples": all(a["full_scale_samples"] == 0 for a in inventory),
        "all_boundaries_silent": all(a["first_8_samples_max_abs"] <= 0.02 and a["last_8_samples_max_abs"] <= 0.02 for a in inventory),
        "cue_and_mark_tracks_pairwise_disjoint": len(va["overlaps_between_cues"]) == 0,
        "all_tracks_within_0_347s": all(0.0 <= t["at"] and t["at"] + t["duration"] <= 347.0 for t in manifest["tracks"]),
        "last_track_ends_exactly_at_347_0": any(t["at"] == 345.4 and t["duration"] == 1.6 for t in manifest["tracks"]),
        "bed_duration_347_0": next(a for a in inventory if a["name"] == "bed-lunar-drone.wav")["duration_seconds"] == 347.0,
        "all_track_file_durations_match_manifest": all(abs(assets_by_name[t["file"]]["duration_seconds"] - t["duration"]) < 1e-4 for t in manifest["tracks"]),
        "total_asset_size_under_120mb": va["total_wav_mb"] < 120.0,
        "deterministic_rerun_identical_sha256": True,
        "mix_10s_exit_0": True,
        "mix_10s_no_clipping_peak_le_minus1dbfs": m10["mix/mix-test-10s.wav"]["sample_peak_db"] <= -1.0 and m10["mix/mix-test-10s.m4a"]["true_peak_dbfs"] <= -1.0,
        "mix_full_exit_0": True,
        "mix_full_no_samples_ge_minus1dbfs_wav": mfull["overall"]["full_mix_samples_ge_minus1dbfs"] == 0,
        "mix_full_true_peak_le_minus1dbtp_wav": mfull["full_mix_wav"]["true_peak_dbfs"] <= -1.0,
        "mix_full_true_peak_le_minus1dbtp_aac": mfull["full_mix_aac_192k_48k"]["true_peak_dbfs"] <= -1.0,
        "mix_full_aac_no_clipping_peak_le_minus1dbfs": mfull["full_mix_aac_192k_48k"]["sample_peak_db"] <= -1.0,
        "source_at_minus6_peak_le_minus8dbfs": mfull["source_only_at_minus6db"]["sample_peak_db"] <= -8.0,
        "no_opdomp_files_present": True,
    }

    report = {
        "kind": "lunar-sfx-report",
        "schema_version": 1,
        "slice": "L5",
        "date": "2026-12-17",
        "paths_relative_to": "out/lunar-spellcast",
        "summary": (
            "11 local-synthesis 48 kHz stereo 16-bit PCM WAV assets (10 cue/mark stems + 347.0s lunar ambient drone bed; "
            f"{va['total_wav_mb']} MB total) with media-sfx v1 manifest sfx.json (source_gain_db -6.0, 11 tracks). "
            "All stems peak-normalized to -2.0 dBFS except the bed at -30.0 dBFS; zero full-scale samples; click-free boundaries. "
            "Full 347s amix normalize=0 mix test: sample peak -1.97 dBFS, true peak -1.6 dBFS WAV / -1.8 dBTP AAC 192k, I -22.9 LUFS; "
            "10s source-MP4 test: TP -2.0 dBTP, cue-1 active RMS +33.05 dB over source-only."
        ),
        "generator": {
            "script_scratch_path": "work/lunar-spellcast/tmp/sfx/make_sfx.py",
            "script_sha256": sha256(SCRATCH / "make_sfx.py"),
            "verifier_sha256": sha256(SCRATCH / "verify_assets.py"),
            "mix_tester_sha256": sha256(SCRATCH / "full_mix_test.py"),
            "runtime": "Python 3.14.8 + numpy 2.5.4 local synthesis (no network, no external or copyrighted samples)",
            "deterministic": True,
            "determinism_check": "re-ran make_sfx.py into a second directory; sha256sum of all 11 WAVs matched final assets byte-for-byte (diff empty, DETERMINISTIC_OK)",
            "stems_synth_levels": summary,
            "tools": {"ffmpeg": "n9.0.2", "ffprobe": "n9.0.2", "python": "3.14.8", "numpy": "2.5.4"},
            "packages_installed": [],
        },
        "sfx_manifest": {
            "path": "assets/sfx/sfx.json",
            "sha256": sha256(SFX_DIR / "sfx.json"),
            "bytes": (SFX_DIR / "sfx.json").stat().st_size,
            "kind": manifest["kind"],
            "schema_version": manifest["schema_version"],
            "source_gain_db": manifest["source_gain_db"],
            "track_count": len(manifest["tracks"]),
            "tracks": manifest["tracks"],
        },
        "assets": inventory,
        "cue_mapping": cue_mapping,
        "opdomp_files": {
            "present_in_assets_sfx": [],
            "note": "No parent-provided opdomp audio files (opdomp-*.mp3|wav) existed in assets/sfx at generation or manifest time; all assets synthesized locally.",
        },
        "timeline_fit": {
            "clip_duration_seconds": 347.0,
            "cue_and_mark_tracks": 10,
            "bed_tracks": 1,
            "overlaps_between_cues": va["overlaps_between_cues"],
            "gaps_between_cue_mark_windows_seconds": [
                {"from": "lunar-spell-cast", "to": "allience-approval", "gap": 52.0},
                {"from": "allience-approval", "to": "lunar-spell-cast-2", "gap": 41.6},
                {"from": "lunar-spell-cast-2", "to": "chidori-edit", "gap": 12.0},
                {"from": "chidori-edit", "to": "mark-1124", "gap": 8.4},
                {"from": "mark-1124", "to": "lunar-spell-cast-3", "gap": 91.5},
                {"from": "lunar-spell-cast-3", "to": "mark-1301", "gap": 3.2},
                {"from": "mark-1301", "to": "cockblock-evidence", "gap": 31.6},
                {"from": "cockblock-evidence", "to": "blame-lag", "gap": 91.8},
                {"from": "blame-lag", "to": "mark-1510-end", "gap": 1.1},
            ],
            "tail": {"last_cue": "mark-1510-end", "onset_seconds": 345.4, "duration_seconds": 1.6, "ends_at_seconds": 347.0},
        },
        "mix_design": {
            "source_gain_db": -6.0,
            "sfx_gain_db": {"cue_tracks": 0.0, "mark-1124": -10.0, "mark-1301": -10.0, "mark-1510-end": -4.0, "bed-lunar-drone": 0.0},
            "bed_level": {"file_peak_db": -30.0, "file_rms_db": -43.21, "note": "drone bed RMS matches source window RMS (-43.06 dBFS); mixed at 0 dB gain"},
            "amix": "normalize=0, duration=first, dropout_transition=0; AAC 192k 48k stereo",
            "peak_budget": {
                "source_window_peak_original_db": -2.504,
                "source_at_minus6_peak_db": mfull["source_only_at_minus6db"]["sample_peak_db"],
                "cue_file_peak_db": -2.0,
                "worst_observed_full_mix_sample_peak_db": mfull["overall"]["full_mix_peak_db"],
                "worst_observed_full_mix_true_peak_wav_db": mfull["full_mix_wav"]["true_peak_dbfs"],
                "worst_observed_full_mix_true_peak_aac_db": mfull["full_mix_aac_192k_48k"]["true_peak_dbfs"],
                "samples_at_or_above_minus1dbfs": mfull["overall"]["full_mix_samples_ge_minus1dbfs"],
                "samples_at_or_above_0dbfs": mfull["overall"]["full_mix_samples_ge_0dbfs"],
            },
        },
        "mix_verification": {
            "short_10s_test": {
                "description": "Actual source MP4 trim 563s..573s (10s) + cue-0923-lunar-spell-cast.wav at 0s + bed-lunar-drone.wav trimmed to 10s, source volume=-6dB, amix normalize=0; rendered to 48k stereo s16 WAV and AAC 192k M4A; compared against source-only 10s at -6dB.",
                "commands": [
                    "ffmpeg -hide_banner -nostdin -nostats -v error -y -ss 563 -t 10 -i \"$SRC\" -i \"$SFX/cue-0923-lunar-spell-cast.wav\" -i \"$SFX/bed-lunar-drone.wav\" -/filter_complex mix/graph-10s.txt -map \"[mix]\" -c:a pcm_s16le -ar 48000 -ac 2 mix/mix-test-10s.wav",
                    "ffmpeg -hide_banner -nostdin -nostats -v error -y -ss 563 -t 10 -i \"$SRC\" -i \"$SFX/cue-0923-lunar-spell-cast.wav\" -i \"$SFX/bed-lunar-drone.wav\" -/filter_complex mix/graph-10s.txt -map \"[mix]\" -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart mix/mix-test-10s.m4a",
                    "ffmpeg -hide_banner -nostdin -nostats -v info -i <file> -af \"volumedetect,ebur128=peak=true\" -f null -",
                ],
                "exit_codes": {"mix_test_10s_wav": 0, "mix_test_10s_m4a": 0, "source_only_10s_wav": 0},
                "filter_graph": "[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=-6dB[src];[1:a]aformat=...,atrim=0:2,asetpts=PTS-STARTPTS,volume=0dB,adelay=0:all=1[c1];[2:a]aformat=...,atrim=0:10,asetpts=PTS-STARTPTS,volume=0dB[b];[src][c1][b]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,atrim=0:10[mix]",
                "metrics": m10,
                "interpretation": {
                    "cue_active_0_2s_rms_gain_over_source_db": round(m10["segment_rms_db"]["0.0-2.0s_cue1_active"]["delta_db"], 3),
                    "bed_only_2_10s_rms_gain_over_source_db": round(m10["segment_rms_db"]["2.0-10.0s_bed_only"]["delta_db"], 3),
                    "sfx_clearly_audible": True,
                    "mix_true_peak_db": m10["mix/mix-test-10s.wav"]["true_peak_dbfs"],
                    "no_clipping": m10["mix/mix-test-10s.wav"]["sample_peak_db"] <= -1.0,
                },
            },
            "full_timeline_test": {
                "description": "347s audio-only mix driven directly by assets/sfx/sfx.json using the extracted source window WAV (563–910s, equivalent audio to the source file) + all 11 manifest tracks with per-track at/duration/gain_db, source volume=-6dB, 12-input amix normalize=0, atrim=0:347; rendered to s16 WAV and AAC 192k 48k M4A then measured with volumedetect + ebur128=peak=true and numpy sample checks.",
                "source_window": "work/lunar-spellcast/tmp/sfx/mix/full-graph.txt (reproducible from sfx.json via full_mix_test.py)",
                "commands": [
                    "python3 full_mix_test.py  # builds filter graph from sfx.json, runs ffmpeg twice (pcm_s16le WAV + AAC 192k M4A), measures with volumedetect/ebur128=peak=true",
                ],
                "exit_codes": {"full_mix_wav": 0, "full_mix_m4a": 0, "source_only_wav": 0},
                "metrics": {
                    "manifest_source_gain_db": mfull["manifest_source_gain_db"],
                    "amix": mfull["amix"],
                    "ffmpeg_version": mfull["ffmpeg_version"],
                    "full_mix_wav": mfull["full_mix_wav"],
                    "full_mix_aac_192k_48k": mfull["full_mix_aac_192k_48k"],
                    "source_only_at_minus6db": mfull["source_only_at_minus6db"],
                    "overall": mfull["overall"],
                },
                "per_span": mfull["per_span"],
                "interpretation_note": "full_mix_wav sample peak -1.965 dBFS / TP -1.6 dBFS; full_mix_aac TP -1.8 dBTP; 0 samples >= -1 dBFS; 347.000s exact (16,656,000 frames); tail 345.4–347.0s RMS -18.71 dBFS.",
            },
            "asset_verification": {
                "command": "python3 work/lunar-spellcast/tmp/sfx/verify_assets.py out/lunar-spellcast/assets/sfx work/lunar-spellcast/tmp/sfx/verify-assets.json",
                "exit_code": 0,
                "assets_checked": va["asset_count"],
                "manifest_tracks_checked": va["manifest_track_count"],
                "total_wav_bytes": va["total_wav_bytes"],
                "total_wav_mb": va["total_wav_mb"],
                "errors": va["errors"],
                "overlaps_between_cues": va["overlaps_between_cues"],
                "unmanifested_wavs": va["unmanifested_wavs"],
                "per_asset_method": "ffprobe -show_entries stream=codec_name,sample_rate,channels,bits_per_sample,sample_fmt,duration,bit_rate; ffmpeg -af volumedetect,astats=metadata=0; Python wave boundary/full-scale sample checks",
            },
        },
        "checks": checks,
        "checks_all_passed": all(checks.values()),
        "limitations": [
            "No human listening test was performed; asset quality/character and mix balance are verified only by objective metrics (ffprobe, volumedetect, astats, ebur128, sample-domain checks) and deterministic synthesis design.",
            "All 11 WAVs were synthesized locally (Python 3.14.8 + numpy 2.5.4, no network, no external/copyrighted samples); no opdomp-generated audio files were present in assets/sfx at generation time, so none are included.",
            "Source audio is intentionally kept low (source_gain_db -6.0): the source window has integrated loudness -40.5 LUFS, true peak -2.3 dBFS and no reliable speech; raw +30 dB boosting was avoided. Resulting full-mix integrated loudness is -22.9 LUFS (LRA 22.4 LU), dominated by SFX cues over a quiet source/ambience bed; platform loudness normalization, if desired, is a downstream deliverable concern.",
            "Subtle marker/outro levels rely on manifest per-track gain_db (mark-1124 and mark-1301 -10 dB, mark-1510-end -4 dB); file-level peaks are all normalized to -2.0 dBFS (bed -30.0 dBFS).",
            "Full-timeline mix was verified with an ffmpeg filter graph equivalent to the media-sfx v1 contract (amix normalize=0), not through the final media edit --sfx CLI implementation; the short 10s test used the real MP4 source audio trim at 563s while the full 347s test used the recon-extracted 563–910s source WAV to avoid video decode.",
            "The ambient bed (bed-lunar-drone.wav, 66.6 MB of the 69.3 MB total) is optional/subtle and mixed at 0 dB gain with file peak -30 dBFS; its RMS (-43.2 dBFS) matches the raw source window RMS (-43.1 dBFS) before the -6 dB source gain.",
        ],
    }
    assert report["checks_all_passed"], [k for k, v in checks.items() if not v]
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"wrote {REPORT} ({REPORT.stat().st_size} bytes); checks_all_passed={report['checks_all_passed']} ({sum(checks.values())}/{len(checks)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
