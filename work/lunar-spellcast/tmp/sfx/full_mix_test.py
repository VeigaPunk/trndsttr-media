#!/usr/bin/env python3
"""End-to-end ffmpeg mix test driven directly by out/.../sfx.json.

Mixes the extracted 347 s source audio window (gain -6 dB) with every manifest
track (at/duration/gain_db) via amix normalize=0, measures loudness/peaks before
and after AAC 192k/48k encoding, and checks peak budget per cue span."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
import wave

SFX_DIR = Path("/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/sfx")
SOURCE_WINDOW = Path("/fast/scratch/lunar/recon/02-source-audio/window-563-910.wav")
WORK = Path(__file__).parent / "mix"
CLIP = 347.0
SR = 48000


def run(cmd: list[str]) -> tuple[int, str, str]:
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def measure(path: Path) -> dict:
    rc, _, err = run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "info", "-i", str(path),
                      "-af", "volumedetect,ebur128=peak=true", "-f", "null", "-"])
    if rc != 0:
        raise RuntimeError(err[-1000:])
    res = {"sample_peak_db": float(re.search(r"max_volume:\s*(-?[\d.]+)", err).group(1)),
           "mean_volume_db": float(re.search(r"mean_volume:\s*(-?[\d.]+)", err).group(1))}
    summary = err[err.rfind("Summary:"):]
    for key, pat in (("integrated_lufs", r"I:\s*(-?[\d.]+) LUFS"), ("lra_lu", r"LRA:\s*(-?[\d.]+) LU"),
                     ("true_peak_dbfs", r"Peak:\s*(-?[\d.]+) dBFS")):
        m = re.search(pat, summary)
        res[key] = float(m.group(1)) if m else None
    return res


def read_wav(path: Path) -> np.ndarray:
    w = wave.open(str(path), "rb")
    n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
    raw = w.readframes(n)
    w.close()
    if sw == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 4:
        x = np.frombuffer(raw, dtype="<f4").astype(np.float64)
    else:
        raise ValueError(sw)
    return x.reshape(-1, ch)


def db(v: float) -> float:
    return round(float(20 * np.log10(v + 1e-12)), 3)


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((SFX_DIR / "sfx.json").read_text())
    tracks = manifest["tracks"]
    src_gain = float(manifest["source_gain_db"])
    inputs = ["-i", str(SOURCE_WINDOW)]
    lines = [
        f"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        f"atrim=0:{CLIP},asetpts=PTS-STARTPTS,volume={src_gain}dB[s0];"
    ]
    labels = ["[s0]"]
    for i, t in enumerate(tracks, start=1):
        f = SFX_DIR / t["file"]
        assert f.exists(), f
        inputs += ["-i", str(f)]
        ms = int(round(float(t["at"]) * 1000))
        lines.append(
            f"[{i}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{float(t['duration'])},asetpts=PTS-STARTPTS,volume={float(t['gain_db'])}dB,"
            f"adelay={ms}:all=1,atrim=0:{CLIP}[s{i}];"
        )
        labels.append(f"[s{i}]")
    n_inputs = len(labels)
    lines.append(
        f"{''.join(labels)}amix=inputs={n_inputs}:duration=first:dropout_transition=0:normalize=0,"
        f"atrim=0:{CLIP}[mix]"
    )
    graph = WORK / "full-graph.txt"
    graph.write_text("\n".join(lines) + "\n")
    wav_path = WORK / "full-mix-test.wav"
    m4a_path = WORK / "full-mix-test.m4a"
    base = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y", *inputs,
            "-/filter_complex", str(graph), "-map", "[mix]"]
    rc, out, err = run(base + ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(wav_path)])
    if rc != 0:
        print(err)
        return 1
    rc, out, err = run(base + ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(m4a_path)])
    if rc != 0:
        print(err)
        return 1
    m_wav = measure(wav_path)
    m_m4a = measure(m4a_path)

    # numpy analysis on source window and full mix
    src = read_wav(SOURCE_WINDOW)
    mix = read_wav(wav_path)
    n = int(CLIP * SR)
    src = src[:n]
    mix = mix[:n]
    spans = [("source_window", 0.0, 347.0)]
    for t in tracks:
        if t["file"] == "bed-lunar-drone.wav":
            continue
        spans.append((t["label"], float(t["at"]), float(t["at"]) + float(t["duration"])))
    per_span = []
    for label, a, b in spans:
        i0, i1 = int(round(a * SR)), int(round(b * SR))
        s_seg = src[i0:i1]
        m_seg = mix[i0:i1]
        per_span.append({
            "label": label, "start_s": a, "end_s": b,
            "source_peak_db": db(np.max(np.abs(s_seg))),
            "source_rms_db": db(np.sqrt(np.mean(s_seg ** 2))),
            "mix_peak_db": db(np.max(np.abs(m_seg))),
            "mix_rms_db": db(np.sqrt(np.mean(m_seg ** 2))),
            "mix_samples_ge_minus1dbfs": int(np.sum(np.abs(m_seg) >= 10 ** (-1.0 / 20.0))),
        })
    overall = {
        "source_at_minus6_peak_db": db(np.max(np.abs(src)) * 10 ** (src_gain / 20)),
        "full_mix_peak_db": db(np.max(np.abs(mix))),
        "full_mix_rms_db": db(np.sqrt(np.mean(mix ** 2))),
        "full_mix_samples_ge_minus1dbfs": int(np.sum(np.abs(mix) >= 10 ** (-1.0 / 20.0))),
        "full_mix_samples_ge_0dbfs": int(np.sum(np.abs(mix) >= 1.0)),
        "frames": int(len(mix)), "duration_s": len(mix) / SR,
        "first_sample_abs": float(np.max(np.abs(mix[:4]))),
        "last_4_samples_abs": float(np.max(np.abs(mix[-4:]))),
        "tail_345_4_347_0_rms_db": db(np.sqrt(np.mean(mix[int(345.4 * SR):] ** 2))),
    }
    # source-only baseline loudness at -6dB for reference
    src_only_path = WORK / "full-source-only.wav"
    run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-y", "-i", str(SOURCE_WINDOW),
         "-af", f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:{CLIP},asetpts=PTS-STARTPTS,volume={src_gain}dB",
         "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(src_only_path)])
    m_src = measure(src_only_path)
    res = {
        "manifest_source_gain_db": src_gain,
        "amix": f"inputs={n_inputs}:duration=first:dropout_transition=0:normalize=0",
        "ffmpeg_version": "n9.0.2",
        "full_mix_wav": m_wav,
        "full_mix_aac_192k_48k": m_m4a,
        "source_only_at_minus6db": m_src,
        "overall": overall,
        "per_span": per_span,
    }
    (WORK / "full-mix-metrics.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))
    # cleanup big intermediates, keep metrics + graph
    for p in (wav_path, m4a_path, src_only_path):
        p.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
