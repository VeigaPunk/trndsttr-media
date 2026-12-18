#!/usr/bin/env python3
"""Acceptance gate for THE 180 — VIGIL EDITION: ffprobe asserts, media verify, contact sheet.

Writes build/verify.json and the contact sheet to /fast/scratch/dawn-v4/tmp/180h/contact.jpg.
"""
import concurrent.futures as cf
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
AGES = OUT / "ages"
SHEET = Path("/fast/scratch/dawn-v4/tmp/180h")
TIMES = (0, 300, 21600, 43199)


def probe(f):
    return json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-show_chapters",
                                      "-of", "json", f], capture_output=True, text=True, check=True).stdout)


def check(n):
    f = AGES / f"age-{n:02d}-12h.mp4"
    p = probe(f)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = next(s for s in p["streams"] if s["codec_type"] == "audio")
    dur = float(p["format"]["duration"])
    ch = p["chapters"]
    res = dict(
        duration=abs(dur - 43200) <= 0.05,
        video=(v["codec_name"], v["profile"], v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"])
        == ("h264", "High", 1920, 1080, "24/1", "yuv420p"),
        audio=(a["codec_name"], a["profile"], a["sample_rate"], a["channels"]) == ("aac", "LC", "48000", 2),
        audio_bitrate=192000 <= int(a["bit_rate"]) <= 256000 * 1.02,
        chapters=len(ch) == 12 and float(ch[0]["start_time"]) == 0 and float(ch[11]["start_time"]) == 39600,
        title="VIGIL EDITION" in p["format"]["tags"].get("title", ""),
        comment="Not the narrative film" in p["format"]["tags"].get("comment", ""),
    )
    mv = json.loads(subprocess.run([str(ROOT / ".venv/bin/media"), "verify", str(f), "--platform", "youtube",
                                    "--json"], capture_output=True, text=True).stdout)
    res["media_verify"] = mv["ok"]
    for i, t in enumerate(TIMES):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f, "-frames:v", "1",
                        "-vf", "scale=384:216:flags=lanczos", SHEET / f"cs-{n:02d}-{i}.png"], check=True)
    return n, dict(ok=all(res.values()), duration_s=dur, video_kbps=int(v["bit_rate"]) // 1000,
                   audio_kbps=int(a["bit_rate"]) // 1000, size=int(p["format"]["size"]), checks=res)


def main():
    SHEET.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(5) as ex:
        results = dict(ex.map(check, range(1, 16)))
    for n, r in results.items():
        print(n, "OK" if r["ok"] else "FAIL", r["duration_s"], r["video_kbps"], r["audio_kbps"], r["size"],
              "" if r["ok"] else r["checks"])
    json.dump(results, open(OUT / "build/verify.json", "w"), indent=1)
    inputs = [x for n in range(1, 16) for i in range(4) for x in ("-i", str(SHEET / f"cs-{n:02d}-{i}.png"))]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                    "".join(f"[{k}]" for k in range(60)) + "xstack=inputs=60:grid=4x15", "-q:v", "4",
                    SHEET / "contact.jpg"], check=True)
    for p in SHEET.glob("cs-*.png"):
        p.unlink()
    sys.exit(0 if all(r["ok"] for r in results.values()) else 1)


if __name__ == "__main__":
    main()
