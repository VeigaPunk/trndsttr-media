#!/usr/bin/env python3
"""Verify every WAV asset in the lunar SFX directory: ffprobe, volumedetect/astats,
sha256/bytes, boundary sample check, and manifest consistency."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SFX_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/sfx")
OUT_JSON = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("verify-assets.json")
CLIP_DURATION = 347.0
TIMELINE = {
    "cue-0923-lunar-spell-cast": (0.0, 2.0),
    "cue-1017-allience-approval": (54.0, 1.4),
    "cue-1100-lunar-spell-cast-2": (97.0, 2.0),
    "cue-1114-chidori-edit": (111.0, 1.6),
    "mark-1124": (121.0, 0.5),
    "cue-1256-lunar-spell-cast-3": (213.0, 1.8),
    "mark-1301": (218.0, 0.4),
    "cue-1333-cockblock-evidence": (250.0, 1.2),
    "cue-1506-blame-lag": (343.0, 1.3),
    "mark-1510-end": (345.4, 1.6),
    "bed-lunar-drone": (0.0, 347.0),
}


def run(cmd: list[str]) -> tuple[int, str, str]:
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def probe(path: Path) -> dict:
    rc, out, err = run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,sample_rate,channels,channel_layout,bits_per_sample,duration,sample_fmt,bit_rate",
                        "-show_entries", "format=format_name,duration,size,bit_rate",
                        "-of", "json", str(path)])
    if rc != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {err}")
    return json.loads(out)


def measure(path: Path) -> dict:
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "info", "-i", str(path),
           "-af", "volumedetect,astats=metadata=0", "-f", "null", "-"]
    rc, out, err = run(cmd)
    if rc != 0:
        raise RuntimeError(f"ffmpeg measure failed for {path}: {err[-500:]}")
    res = {}
    m = re.search(r"max_volume:\s*(-?[\d.]+|-inf)\s*dB", err)
    res["max_volume_db"] = float(m.group(1)) if m else None
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)\s*dB", err)
    res["mean_volume_db"] = float(m.group(1)) if m else None
    # astats Overall block
    idx = err.rfind("Overall")
    overall = err[idx:] if idx >= 0 else err
    m = re.search(r"Peak level dB:\s*(-?[\d.]+|-inf)", overall)
    res["astats_peak_db"] = float(m.group(1)) if m else None
    m = re.search(r"RMS level dB:\s*(-?[\d.]+|-inf)", overall)
    res["astats_rms_db"] = float(m.group(1)) if m else None
    m = re.search(r"Flat factor:\s*([\d.]+)", overall)
    res["flat_factor"] = float(m.group(1)) if m else None
    m = re.search(r"Peak count:\s*(\d+)", overall)
    res["peak_count"] = int(m.group(1)) if m else None
    m = re.search(r"DC offset:\s*(-?[\d.]+)", overall)
    res["dc_offset"] = float(m.group(1)) if m else None
    m = re.search(r"Max level:\s*(-?[\d.]+)", overall)
    res["astats_max_level_db"] = float(m.group(1)) if m else None
    return res


def wave_checks(path: Path) -> dict:
    w = wave.open(str(path), "rb")
    nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    x = np.frombuffer(raw, dtype="<i2").reshape(-1, nch).astype(np.float64) / 32768.0
    i16 = np.frombuffer(raw, dtype="<i2")
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    first = float(np.max(np.abs(x[:8])))
    last = float(np.max(np.abs(x[-8:])))
    full_scale_hits = int(np.sum(np.abs(i16.astype(np.int32)) >= 32767))
    return {
        "wave_channels": nch, "wave_sampwidth_bytes": sw, "wave_rate": sr,
        "wave_frames": n, "wave_duration_seconds": round(n / sr, 6),
        "sample_peak": round(peak, 6), "sample_peak_db": round(20 * np.log10(peak + 1e-12), 3),
        "sample_rms_db": round(20 * np.log10(rms + 1e-12), 3),
        "first_8_samples_max_abs": round(first, 6),
        "last_8_samples_max_abs": round(last, 6),
        "full_scale_samples": full_scale_hits,
    }


def main() -> int:
    manifest_path = SFX_DIR / "sfx.json"
    manifest = json.loads(manifest_path.read_text())
    errors: list[str] = []
    if manifest.get("kind") != "media-sfx":
        errors.append("kind != media-sfx")
    if manifest.get("schema_version") != 1:
        errors.append("schema_version != 1")
    if not isinstance(manifest.get("source_gain_db"), (int, float)):
        errors.append("source_gain_db missing")
    tracks = manifest.get("tracks", [])
    manifest_files = {t["file"] for t in tracks}
    wav_files = sorted(p.name for p in SFX_DIR.glob("*.wav"))
    extra_files = sorted(p.name for p in SFX_DIR.iterdir() if p.suffix not in (".wav", ".json"))
    for name in wav_files:
        if name not in manifest_files:
            errors.append(f"unmanifested wav: {name}")
    for t in tracks:
        for key in ("file", "at", "duration", "gain_db", "label"):
            if key not in t:
                errors.append(f"track missing {key}: {t}")
        f = SFX_DIR / t["file"]
        if not f.exists():
            errors.append(f"missing file {t['file']}")
            continue
        if "/" in t["file"] or t["file"].startswith("."):
            errors.append(f"non-relative/bare file name: {t['file']}")
        if t["at"] < 0 or t["at"] + t["duration"] > CLIP_DURATION + 1e-9:
            errors.append(f"track out of timeline: {t['file']} at={t['at']} dur={t['duration']}")

    # non-overlap among cue/mark tracks (bed excluded)
    cues = [t for t in tracks if t["file"] != "bed-lunar-drone.wav"]
    cues_sorted = sorted(cues, key=lambda t: t["at"])
    overlaps = []
    for a, b in zip(cues_sorted, cues_sorted[1:]):
        if a["at"] + a["duration"] > b["at"] + 1e-9:
            overlaps.append((a["file"], b["file"], a["at"] + a["duration"] - b["at"]))

    assets = []
    for name in sorted(wav_files):
        path = SFX_DIR / name
        stem = path.stem
        pr = probe(path)
        st = pr["streams"][0]
        fmt = pr["format"]
        meas = measure(path)
        wc = wave_checks(path)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        entry = {
            "name": name,
            "bytes": path.stat().st_size,
            "sha256": sha,
            "codec": st.get("codec_name"),
            "codec_long_name": "PCM signed 16-bit little-endian" if st.get("codec_name") == "pcm_s16le" else st.get("codec_name"),
            "sample_format": st.get("sample_fmt"),
            "bits_per_sample": st.get("bits_per_sample"),
            "sample_rate": int(st.get("sample_rate", 0)),
            "channels": int(st.get("channels", 0)),
            "channel_layout": st.get("channel_layout"),
            "container": fmt.get("format_name"),
            "duration_seconds": float(fmt.get("duration", 0)),
            "stream_duration_seconds": float(st.get("duration", 0)),
            "probe": pr,
            "measured": meas,
            "wave": wc,
            "expected_timeline": TIMELINE.get(stem),
        }
        if st.get("codec_name") != "pcm_s16le":
            errors.append(f"{name}: codec {st.get('codec_name')}")
        if int(st.get("sample_rate", 0)) != 48000:
            errors.append(f"{name}: sample_rate {st.get('sample_rate')}")
        if int(st.get("channels", 0)) != 2:
            errors.append(f"{name}: channels {st.get('channels')}")
        if meas["max_volume_db"] is None or meas["max_volume_db"] > -1.0:
            errors.append(f"{name}: peak exceeds -1 dBFS ({meas['max_volume_db']})")
        if wc["full_scale_samples"] != 0:
            errors.append(f"{name}: full-scale samples {wc['full_scale_samples']}")
        if wc["first_8_samples_max_abs"] > 0.02 or wc["last_8_samples_max_abs"] > 0.02:
            errors.append(f"{name}: boundary not silent first={wc['first_8_samples_max_abs']} last={wc['last_8_samples_max_abs']}")
        if stem in TIMELINE:
            exp = int(round(TIMELINE[stem][1] * 48000))
            if abs(wc["wave_frames"] - exp) > 0:
                errors.append(f"{name}: frames {wc['wave_frames']} != expected {exp}")
            if abs(float(fmt.get("duration", 0)) - TIMELINE[stem][1]) > 1e-4:
                errors.append(f"{name}: duration {fmt.get('duration')} != expected {TIMELINE[stem][1]}")
        assets.append(entry)

    # manifest track vs file duration consistency
    for t in tracks:
        a = next((a for a in assets if a["name"] == t["file"]), None)
        if a and abs(a["duration_seconds"] - t["duration"]) > 1e-4:
            errors.append(f"{t['file']}: manifest duration {t['duration']} != file {a['duration_seconds']}")

    out = {
        "sfx_dir": str(SFX_DIR),
        "manifest": manifest_path.name,
        "asset_count": len(assets),
        "manifest_track_count": len(tracks),
        "total_wav_bytes": sum(a["bytes"] for a in assets),
        "total_wav_mb": round(sum(a["bytes"] for a in assets) / 1e6, 3),
        "errors": errors,
        "overlaps_between_cues": overlaps,
        "unmanifested_wavs": [n for n in wav_files if n not in manifest_files],
        "extra_files": extra_files,
        "assets": assets,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n")
    print(f"assets={len(assets)} tracks={len(tracks)} total={out['total_wav_mb']} MB errors={len(errors)} overlaps={overlaps}")
    for e in errors:
        print("ERROR:", e)
    for a in assets:
        m = a["measured"]
        print(f"{a['name']:34s} {a['codec']} {a['sample_rate']}Hz {a['channels']}ch {a['bits_per_sample']}bit "
              f"dur={a['duration_seconds']:.4f}s peak={m['max_volume_db']:.2f} rms={m['astats_rms_db']:.2f} "
              f"first={a['wave']['first_8_samples_max_abs']:.4f} last={a['wave']['last_8_samples_max_abs']:.4f} "
              f"fs_hits={a['wave']['full_scale_samples']} bytes={a['bytes']}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
