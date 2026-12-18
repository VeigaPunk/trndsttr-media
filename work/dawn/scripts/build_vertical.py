#!/usr/bin/env python3
import subprocess, pathlib, sys
ROOT = pathlib.Path("/home/vgpnk/Projects/ytchan")
M = ROOT / "out/dawn-of-the-planet-of-the-agents"
W = ROOT / "work/dawn"
SEG = W / "vseg"
SEG.mkdir(parents=True, exist_ok=True)

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        print("FAILED:", " ".join(cmd)[:600]); print(p.stderr[-3000:]); sys.exit(p.returncode)

def still9x16(out, img, dur, crop_filter=None, zoom=True, fade=False):
    vf = []
    if crop_filter:
        vf.append(crop_filter)
    vf.append("scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840")
    if zoom:
        vf.append("zoompan=z='min(1+0.00035*on,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30")
    else:
        vf.append("scale=1080:1920")
    vf.append("format=yuv420p")
    if fade:
        vf.append("fade=t=in:st=0:d=0.5")
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate","30","-t",str(dur),"-i",str(img),
         "-vf",",".join(vf),"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)])

def video9x16(out, src, dur):
    # crop center 9:16 from 16:9 or 21:9, scale to 1080x1920
    vf = "fps=30,crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920,setsar=1,format=yuv420p"
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(src),"-vf",vf,"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)])

def card9x16(out, img, dur, fade=0.25):
    vf = f"scale=1080:1920,format=yuv420p,fade=t=in:st=0:d={fade},fade=t=out:st={max(0,dur-fade)}:d={fade}"
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate","30","-t",str(dur),"-i",str(img),
         "-vf",vf,"-an","-c:v","libx264","-preset","fast","-crf","15","-r","30","-t",str(dur),str(out)])

segs = []
still9x16(SEG/"v00.mp4", M/"assets/images/monolith-edgeon-saltflat-4k.png", 4.0, "crop=1215:2160:1312:0", True, True); segs.append(SEG/"v00.mp4")
video9x16(SEG/"v01.mp4", M/"assets/video/shot-02-reveal-kling.mp4", 10.0); segs.append(SEG/"v01.mp4")
still9x16(SEG/"v02.mp4", M/"assets/images/poster-bg-v2-8k.jpg", 9.0, "crop=5616:9984:520:0", True); segs.append(SEG/"v02.mp4")
video9x16(SEG/"v03.mp4", M/"assets/video/shot-01-monolith-push-kling.mp4", 7.0); segs.append(SEG/"v03.mp4")
still9x16(SEG/"v04.mp4", M/"assets/images/character-dawn-v2-4k.png", 5.0, None, True); segs.append(SEG/"v04.mp4")
video9x16(SEG/"v05.mp4", M/"assets/video/shot-03-halcyon-magi.mp4", 5.0); segs.append(SEG/"v05.mp4")
card9x16(SEG/"v06.mp4", M/"assets/covers/cover-tiktok-1080x1920.jpg", 5.0, 0.3); segs.append(SEG/"v06.mp4")
concat = SEG/"concat.txt"
concat.write_text("".join(f"file '{p}'\n" for p in segs))
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",str(concat),
     "-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p","-r","30","-an",str(W/"vertical_video.mp4")])
# audio: first 45s of trailer mix, fade out
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(W/"trailer_mix.wav"),
     "-af","atrim=0:45,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.15,afade=t=out:st=42:d=3",
     "-ar","48000","-ac","2","-c:a","pcm_s24le",str(W/"vertical_mix.wav")])
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(W/"vertical_video.mp4"),"-i",str(W/"vertical_mix.wav"),
     "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-t","45","-movflags","+faststart",str(W/"vertical-master.mp4")])
print("BUILT", W/"vertical-master.mp4")
