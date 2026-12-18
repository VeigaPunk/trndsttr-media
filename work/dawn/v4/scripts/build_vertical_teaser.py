#!/usr/bin/env python3
"""DAWN v4 derived cuts from the 4K master.

- 9:16 vertical 1080x1920 @24, 51.0 s, cut on the master clock, audio = mastered v3 vertical print.
  Cards use native 9:16 renders (JetBrains Mono NL only) instead of letterboxed 16:9 cards.
- 15 s teaser, 16:9 4K and 9:16, from master 0.0-15.0 s with audio fade.
"""
import json
import pathlib
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

R = pathlib.Path(__file__).resolve().parents[4]
BASE = R / "work/dawn/v4"
MASTER = BASE / "edit/dawn-trailer-v4-master-4k.mp4"
VPRINT = R / "work/dawn/v3/edit/build/vertical-print.wav"
OUTV = BASE / "edit/dawn-trailer-v4-vertical-1080x1920.mp4"
TEASE16 = BASE / "edit/dawn-teaser-v4-15s-4k.mp4"
TEASE9 = BASE / "edit/dawn-teaser-v4-15s-1080x1920.mp4"
TMP = BASE / "edit/vert"
FPS = 24
FD = pathlib.Path("/usr/share/fonts/TTF")
BONE, FOG, GOLD = (240, 235, 223), (182, 199, 207), (235, 198, 105)

TITLE = 84.388
H4_3 = 91.658
END = 104.2
# (name, p0, p1, mode) on the master clock; mode: crop | card-title | card-slate
VCUT = [
    ("reveal", 4.6, 13.0, "crop"),
    ("grove", 21.6, 25.6, "crop"),
    ("keyart", 16.0, 19.0, "crop"),
    ("halcyon", 33.5, 38.3, "crop"),
    ("bridge", 47.3, 53.3, "crop"),
    ("no", 66.0, 82.9, "crop"),
    ("title", TITLE, TITLE + 3.9, "card-title"),
    ("slate", END - 4.0, END, "card-slate"),
]

def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-3000:]}")
    return r

def f(w, s):
    return ImageFont.truetype(str(FD / f"JetBrainsMonoNLNerdFontMono-{w}.ttf"), s)

def centred(d, y, text, fnt, fill, tr):
    w = sum(fnt.getlength(c) for c in text) + tr * (len(text) - 1)
    x = (1080 - w) / 2
    for c in text:
        d.text((x, y), c, font=fnt, fill=fill)
        x += fnt.getlength(c) + tr

def render_vertical_cards():
    TMP.mkdir(parents=True, exist_ok=True)
    t = Image.new("RGB", (1080, 1920), (3, 4, 6))
    d = ImageDraw.Draw(t)
    ft = f("ExtraLight", 92)
    for i, line in enumerate(["DAWN OF THE", "PLANET OF", "THE AGENTS"]):
        centred(d, 640 + i * 132, line, ft, BONE, 14)
    centred(d, 1110, "IN XV AGES · 180:00:00", f("Regular", 40), FOG, 10)
    centred(d, 1200, "THE FORGE · SAT 12:00 ET", f("Medium", 44), GOLD, 10)
    t.save(TMP / "card-title-9x16.png")
    s = Image.new("RGB", (1080, 1920), (0, 0, 0))
    d = ImageDraw.Draw(s)
    for i, line in enumerate(["DAWN OF THE", "PLANET OF", "THE AGENTS"]):
        centred(d, 420 + i * 86, line, f("Medium", 62), BONE, 8)
    centred(d, 740, "IN XV AGES · 180:00:00", f("Medium", 38), GOLD, 8)
    d.rounded_rectangle([70, 900, 1010, 1300], radius=24, outline=BONE, width=2)
    lines = ["SYNTHETIC MEDIA", "IMAGES, VIDEO, VOICES, MUSIC AND", "SOUND EFFECTS GENERATED WITH AI;",
             "EDIT, TYPE, CARDS, GRADE AND", "PROCEDURAL FX COMPOSED LOCALLY."]
    for i, line in enumerate(lines):
        centred(d, 940 + i * 66, line, f("Medium" if i == 0 else "Light", 34), BONE if i == 0 else FOG, 3)
    centred(d, 1360, "MONOLITH-1 IS AN ORIGINAL DESIGN,", f("Light", 28), FOG, 3)
    centred(d, 1404, "NOT AFFILIATED WITH ANY HARDWARE MAKER.", f("Light", 28), FOG, 3)
    centred(d, 1600, "PRESS TO BEGIN.", f("Light", 40), BONE, 14)
    s.save(TMP / "card-slate-9x16.png")

def main():
    if not MASTER.exists():
        sys.exit("master missing")
    render_vertical_cards()
    parts = []
    for i, (name, p0, p1, mode) in enumerate(VCUT):
        n = int(round((p1 - p0) * FPS))
        out = TMP / f"v{i:02d}-{name}.mp4"
        if mode == "crop":
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{p0:.3f}", "-i", MASTER, "-an",
                 "-vf", f"crop=1215:2160:(iw-1215)/2:0,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p",
                 "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-r", str(FPS), out])
        else:
            src = TMP / ("card-title-9x16.png" if mode == "card-title" else "card-slate-9x16.png")
            vf = "zoompan=z='1+0.02*on/%d':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=%d:s=1080x1920:fps=%d,format=yuv420p" % (max(n - 1, 1), n, FPS)
            run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", src,
                 "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "12", out])
        parts.append(out)
    lst = TMP / "concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", VPRINT,
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
         "-t", "51.0", "-movflags", "+faststart", OUTV])
    # teaser 16:9 4K and 9:16: two-pass linear loudnorm to -14 LUFS / -1.5 dBTP on the 15 s excerpt
    pre = "atrim=0:15,asetpts=N/SR/TB,afade=t=out:st=13.8:d=1.2"
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(MASTER), "-vn",
                           "-af", f"{pre},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    af = (f"{pre},aresample=192000,loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
          f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample=48000")
    run(["ffmpeg", "-y", "-v", "error", "-i", MASTER, "-t", "15.0", "-vf", "fade=t=out:st=14.2:d=0.8,format=yuv420p",
         "-af", af, "-c:v", "libx265", "-preset", "medium", "-b:v", "35M", "-maxrate", "45M", "-bufsize", "90M",
         "-x265-params", "log-level=error", "-tag:v", "hvc1", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
         "-movflags", "+faststart", TEASE16])
    run(["ffmpeg", "-y", "-v", "error", "-i", MASTER, "-t", "15.0",
         "-vf", "crop=1215:2160:(iw-1215)/2:0,scale=1080:1920:flags=lanczos,setsar=1,fade=t=out:st=14.2:d=0.8,format=yuv420p",
         "-af", af, "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
         "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", TEASE9])
    print("DONE", OUTV, TEASE16, TEASE9)

if __name__ == "__main__":
    main()
