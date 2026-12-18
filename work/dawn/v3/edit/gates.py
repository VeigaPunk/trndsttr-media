#!/usr/bin/env python3
"""G6 + delivery gates for the DAWN v3 masters. Writes build/gates.json. python3 work/dawn/v3/edit/gates.py"""
import json, re, subprocess, pathlib
R = pathlib.Path("/home/vgpnk/Projects/ytchan"); ED = R / "work/dawn/v3/edit"; B = ED / "build"
MEDIA = R / ".venv/bin/media"
M = ED / "trailer-v3-master-1080p30.mp4"; V = ED / "trailer-v3-vertical-1080x1920-30.mp4"
edl = json.loads((ED / "edl.json").read_text())
VHOLE = edl["vertical_audio"]["hole"]

def sh(cmd):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True)

def ebur(path, ss=None, t=None, af=""):
    pre = (["-ss", f"{ss}"] if ss is not None else []) + (["-t", f"{t}"] if t is not None else [])
    e = sh(["ffmpeg", "-hide_banner", "-nostats", *pre, "-i", path, "-af", f"{af}ebur128=peak=true:framelog=info",
            "-f", "null", "-"]).stderr
    Ms = [float(x) for x in re.findall(r" M:\s*(-?[\d.]+)", e)]
    summ = e[e.rindex("Summary:"):]
    g = lambda k: float(re.search(rf"{k}:\s*(-?[\d.]+)", summ).group(1))
    return dict(I=g("I"), LRA=g("LRA"), TP=g("Peak"), M_max=max(Ms) if Ms else None)

def silences(path, ss, t, n=-70, d=1.5):
    e = sh(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{ss}", "-t", f"{t}", "-i", path, "-af",
            f"silencedetect=n={n}dB:d={d}", "-f", "null", "-"]).stderr
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e)]
    en = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", e)]
    return [(round(ss + a, 3), round(ss + b, 3), round(b - a, 3)) for a, b in zip(st, en)]

def peak_db(path, ss, t):
    e = sh(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{ss}", "-t", f"{t}", "-i", path, "-af",
            "astats=measure_overall=Peak_level:measure_perchannel=none", "-f", "null", "-"]).stderr
    m = re.findall(r"Peak level dB:\s*(-?[\w.]+)", e)
    return m[-1] if m else None

out = {}
for name, path, plats in (("master", M, ["youtube", "vimeo"]), ("vertical", V, ["tiktok", "x"])):
    o = out[name] = {}
    o["probe"] = json.loads(sh(["ffprobe", "-v", "error", "-show_entries",
        "format=duration,bit_rate:stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,bit_rate",
        "-of", "json", path]).stdout)
    o["verify"] = {p: sh([MEDIA, "verify", "--platform", p, path]).stdout.strip() for p in plats}
    o["media_loudness"] = sh([MEDIA, "loudness", path]).stdout.strip()
    o["ebur128_aac"] = ebur(path)
    dec = sh(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"])
    o["decode_errors"] = dec.stderr.strip() or "none"
    o["freeze_gt4s"] = re.findall(r"freeze_duration: ([\d.]+)", sh(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf",
        "freezedetect=n=0.003:d=4.0", "-an", "-f", "null", "-"]).stderr)
    o["black_ge1.2s"] = re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", sh(["ffmpeg",
        "-hide_banner", "-nostats", "-i", path, "-vf", "blackdetect=d=1.2:pix_th=0.05", "-an", "-f", "null", "-"]).stderr)
    o["dead_audio_gt2s_-50dB"] = silences(path, 0, 200, n=-50, d=2.0)

# silence beat before "No." (master 72.0-73.5; vertical hole from edl)
out["master"]["silence_-70dB"] = silences(M, 70.0, 5.0)
out["master"]["silence_inner_peak_dB"] = peak_db(M, 72.05, 1.40)
out["vertical"]["silence_-70dB"] = silences(V, VHOLE[0] - 2.0, 5.0)
out["vertical"]["silence_inner_peak_dB"] = peak_db(V, VHOLE[0] + 0.05, 1.40)
out["master"]["print_wav"] = ebur(B / "trailer-v3-print.wav")
out["master"]["dx_stem"] = ebur(B / "stems/T1_DX_spliced.wav")

# "No." vs heartbeat bed (r25 method): HB contribution = SY_HB momentary max scaled by the measured HB-only gain
hb = B / "stems/SY_HB.wav"
gain = ebur(M, 0.5, 5.4)["M_max"] - ebur(hb, 0.5, 5.4)["M_max"]       # 0.5-5.9 s: heartbeat alone in the mix
hb_post = ebur(hb, 74.6, 5.4)["M_max"] + gain                           # bed around "No.": the beats 74.6-80.0 after the hole
no_m = ebur(M, 73.5, 0.9)["M_max"]
out["master"]["no_vs_hb"] = dict(no_M_max=no_m, hb_gain_dB=round(gain, 2), hb_bed_M_max=round(hb_post, 2),
                                 margin_LU=round(no_m - hb_post, 2))
out["master"]["no_vs_hb"]["margin_LU_wide_74.6-84.3"] = round(no_m - (ebur(hb, 74.6, 9.7)["M_max"] + gain), 2)
# vertical: heartbeat-only stretch (master 5.2-6.5 == vertical 0.6-1.9) gives the vertical re-master's low-level gain
vg = ebur(V, 0.6, 1.3)["M_max"] - ebur(M, 5.2, 1.3)["M_max"]
vno = ebur(V, VHOLE[1], 0.9)["M_max"]; vbed = hb_post + vg
out["vertical"]["no_vs_hb"] = dict(no_M_max=vno, low_level_gain_vs_master_dB=round(vg, 2), hb_bed_M_max=round(vbed, 2),
                                   margin_LU=round(vno - vbed, 2))
(B / "gates.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
