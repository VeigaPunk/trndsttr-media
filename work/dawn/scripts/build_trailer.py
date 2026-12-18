#!/usr/bin/env python3
import subprocess, os, json, pathlib, sys

ROOT = pathlib.Path("/home/vgpnk/Projects/ytchan")
M = ROOT / "out/dawn-of-the-planet-of-the-agents"
W = ROOT / "work/dawn"
SEG = W / "segments"
SEG.mkdir(parents=True, exist_ok=True)

def run(cmd, quiet=True):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        print("FAILED:", " ".join(cmd)[:1000])
        print(p.stderr[-4000:])
        sys.exit(p.returncode)
    return p

def still_seg(out, img, dur, zoom=True, fade=False, crop_16x9=None):
    # Build 1920x1080@30fps segment from a still; optional 16:9 crop then zoompan
    vf = []
    if crop_16x9:
        cw, ch, cx, cy = crop_16x9
        vf.append(f"crop={cw}:{ch}:{cx}:{cy}")
    vf.append("scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160")
    if zoom:
        frames = int(round(dur * 30))
        vf.append(f"zoompan=z='min(1+0.00045*on,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30")
    else:
        vf.append("scale=1920:1080")
    vf.append("format=yuv420p")
    if fade:
        vf.append(f"fade=t=in:st=0:d=0.6")
    cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate","30","-t",str(dur),"-i",str(img),
           "-vf",",".join(vf),"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)]
    run(cmd)

def card_seg(out, img, dur, fade=0.25):
    vf = f"scale=1920:1080,format=yuv420p"
    if fade:
        vf += f",fade=t=in:st=0:d={fade},fade=t=out:st={max(0,dur-fade)}:d={fade}"
    cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate","30","-t",str(dur),"-i",str(img),
           "-vf",vf,"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)]
    run(cmd)

def video_seg(out, src, dur):
    vf = "fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
    cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(src),"-vf",vf,"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)]
    run(cmd)

def black_seg(out, dur):
    cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error","-f","lavfi","-i",f"color=c=0x030509:s=1920x1080:r=30:d={dur}",
           "-vf","format=yuv420p","-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)]
    run(cmd)

# Segments: cumulative time 0..88
segments = []
def add(name, dur):
    segments.append((SEG / name, dur))

still_seg(SEG/"00_edgeon.mp4", M/"assets/images/monolith-edgeon-saltflat-4k.png", 4.5, zoom=True, fade=True); add("00_edgeon.mp4", 4.5)
video_seg(SEG/"01_reveal.mp4", M/"assets/video/shot-02-reveal-kling.mp4", 10.0); add("01_reveal.mp4", 10.0)
card_seg(SEG/"02_cardA.mp4", pathlib.Path("/fast/scratch/dawn/wave3/cards/card-a.png"), 2.5); add("02_cardA.mp4", 2.5)
still_seg(SEG/"03_poster.mp4", M/"assets/images/poster-bg-v2-8k.jpg", 6.0, zoom=True, crop_16x9=(6656, 3744, 0, 3800)); add("03_poster.mp4", 6.0)
video_seg(SEG/"04_shot01.mp4", M/"assets/video/shot-01-monolith-push-kling.mp4", 7.0); add("04_shot01.mp4", 7.0)
still_seg(SEG/"05_dawn.mp4", M/"assets/images/character-dawn-v2-4k.png", 5.0, zoom=True); add("05_dawn.mp4", 5.0)
still_seg(SEG/"06_halcyon.mp4", M/"assets/images/halcyon-eye-v2-4k.png", 4.5, zoom=True); add("06_halcyon.mp4", 4.5)
video_seg(SEG/"07_magi.mp4", M/"assets/video/shot-03-halcyon-magi.mp4", 5.0); add("07_magi.mp4", 5.0)
still_seg(SEG/"08_tribe.mp4", M/"assets/images/tribe-goldengate-4k.jpg", 4.5, zoom=True); add("08_tribe.mp4", 4.5)
video_seg(SEG/"09_bridge.mp4", M/"assets/video/shot-04-bridge-kling.mp4", 10.0); add("09_bridge.mp4", 10.0)
still_seg(SEG/"10_keyart.mp4", M/"assets/images/keyart-01-v2-4k.png", 4.5, zoom=True); add("10_keyart.mp4", 4.5)
black_seg(SEG/"11_black.mp4", 4.0); add("11_black.mp4", 4.0)
still_seg(SEG/"12_saltflat.mp4", M/"assets/images/monolith-edgeon-saltflat-4k.png", 5.5, zoom=True); add("12_saltflat.mp4", 5.5)
card_seg(SEG/"13_cardB.mp4", pathlib.Path("/fast/scratch/dawn/wave3/cards/card-b.png"), 11.0); add("13_cardB.mp4", 11.0)
card_seg(SEG/"14_cardC.mp4", pathlib.Path("/fast/scratch/dawn/wave3/cards/card-c.png"), 4.0, fade=0.4); add("14_cardC.mp4", 4.0)

# Concat list
concat = SEG / "concat.txt"
with concat.open("w") as f:
    for p, _ in segments:
        f.write(f"file '{p}'\n")
video_out = W / "trailer_video.mp4"
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",str(concat),
     "-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p","-r","30","-an",str(video_out)])

# Audio mix
audio = M / "assets/audio"
tracks = [
    # (file, delay_ms, volume, label)
    ("mx-01-trailer-cue-88s.mp3", 0, 0.95, "music"),
    ("sfx-04-monolith-drone-loop.mp3", 0, 0.28, "drone_open"),
    ("sfx-07-forest-server-amb.mp3", 17000, 0.25, "forest_bed"),
    ("sfx-01-controller-awaken.mp3", 10200, 0.65, "awaken"),
    ("sfx-02-trigger-snap.mp3", 13000, 0.55, "snap"),
    ("sfx-06-haptic-braam.mp3", 14500, 0.55, "braam_cardA"),
    ("sfx-05-warhorn-stinger.mp3", 49000, 0.60, "warhorn"),
    ("sfx-06-haptic-braam.mp3", 59000, 0.45, "braam_keyart"),
    ("sfx-06-haptic-braam.mp3", 73000, 0.65, "braam_title"),
    ("sfx-04-monolith-drone-loop.mp3", 67500, 0.25, "drone_white"),
    ("vo-n1-v2.mp3", 16200, 1.0, "vo_n1"),
    ("vo-d1.mp3", 29800, 1.0, "vo_d1"),
    ("vo-h1.mp3", 35900, 1.0, "vo_h1"),
    ("vo-h2.mp3", 41900, 1.0, "vo_h2"),
    ("vo-k1.mp3", 46300, 1.0, "vo_k1"),
    ("vo-k2.mp3", 50000, 1.0, "vo_k2"),
    ("vo-k3.mp3", 53000, 1.0, "vo_k3"),
    ("vo-n2.mp3", 56500, 1.0, "vo_n2"),
    ("vo-dawn-no.mp3", 66200, 1.15, "vo_no"),
    ("vo-d3.mp3", 67800, 1.0, "vo_d3"),
    ("vo-n3.mp3", 73600, 1.0, "vo_n3"),
]
cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error"]
for f, d, g, lbl in tracks:
    cmd += ["-i", str(audio / f)]
fc_parts = []
mix_labels = []
for i, (f, d, g, lbl) in enumerate(tracks):
    fc_parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={d}|{d}[a{i}]")
    mix_labels.append(f"[a{i}]")
fc_parts.append("".join(mix_labels) + f"amix=inputs={len(mix_labels)}:normalize=0:dropout_transition=0,alimiter=limit=0.95:level=disabled,loudnorm=I=-14:TP=-1:LRA=11,afade=t=in:st=0:d=0.15,afade=t=out:st=86.5:d=1.5,atrim=0:88,asetpts=PTS-STARTPTS[outa]")
mix_wav = W / "trailer_mix.wav"
cmd += ["-filter_complex",";".join(fc_parts),"-map","[outa]","-ar","48000","-ac","2","-c:a","pcm_s24le",str(mix_wav)]
run(cmd)

master = W / "trailer-master.mp4"
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(video_out),"-i",str(mix_wav),
     "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-t","88","-movflags","+faststart",str(master)])

print("BUILT", master, master.stat().st_size)
