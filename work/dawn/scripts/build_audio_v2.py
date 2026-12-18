#!/usr/bin/env python3
import subprocess, pathlib, re, json, sys
ROOT = pathlib.Path("/home/vgpnk/Projects/ytchan")
M = ROOT / "out/dawn-of-the-planet-of-the-agents"
AUD = M / "assets/audio"
W = ROOT / "work/dawn"
BUILD = W / "audio_v2"; BUILD.mkdir(parents=True, exist_ok=True)
raw = BUILD / "audio-raw.wav"; final = BUILD / "audio-final.wav"

def run(cmd, check=True, capture=False):
    p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE, text=True)
    if check and p.returncode != 0:
        print("FAILED:", " ".join(cmd)[:800]); print((p.stderr or "")[-3000:]); sys.exit(p.returncode)
    return p

inputs = []; filters = []; mixes = []; idx = 0
def add_input(path):
    global idx
    inputs.append("-i"); inputs.append(str(path)); i = idx; idx += 1; return i
def add(chain, label):
    filters.append(chain); mixes.append(f"[{label}]")

# music
i = add_input(AUD/"mx-01-trailer-cue-88s.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:88,asetpts=PTS-STARTPTS,volume=-5dB,apad=whole_dur=88,atrim=0:88,volume=volume=0:enable='between(t,63.5,73.0)',afade=t=in:st=0:d=1.0,afade=t=out:st=85:d=3[mus]", "mus")

# sfx04 drone open
i = add_input(AUD/"sfx-04-monolith-drone-loop.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:15,asetpts=PTS-STARTPTS,volume=-15dB,afade=t=in:st=0:d=1.5,afade=t=out:st=13:d=2[sfx04]", "sfx04")

# sfx07 forest amb
i = add_input(AUD/"sfx-07-forest-server-amb.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:15,asetpts=PTS-STARTPTS,volume=-5dB,afade=t=in:st=0:d=1.5,afade=t=out:st=12:d=3,adelay=17000:all=1[sfx07]", "sfx07")

# sfx01 awaken
i = add_input(AUD/"sfx-01-controller-awaken.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:6,asetpts=PTS-STARTPTS,volume=-5dB,adelay=10200:all=1[sfx01]", "sfx01")

# sfx02 snap x2
i = add_input(AUD/"sfx-02-trigger-snap.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,asplit=2[s20][s21];[s20]atrim=0:1.48,asetpts=PTS-STARTPTS,volume=-4dB,adelay=12800:all=1[s20o];[s21]atrim=0:1.48,asetpts=PTS-STARTPTS,volume=-4dB,adelay=49000:all=1[s21o]", "s20o"); mixes.append("[s21o]")

# sfx06 braam x3
i = add_input(AUD/"sfx-06-haptic-braam.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,asplit=3[b60][b61][b62];[b60]atrim=0:4.5,asetpts=PTS-STARTPTS,volume=-8dB,afade=t=in:st=0:d=0.3,afade=t=out:st=3.4:d=1.1,adelay=14500:all=1[b60o];[b61]atrim=0:6,asetpts=PTS-STARTPTS,volume=-6dB,adelay=59000:all=1[b61o];[b62]atrim=0:6,asetpts=PTS-STARTPTS,volume=-5dB,adelay=73000:all=1[b62o]", "b60o")
mixes.append("[b61o]"); mixes.append("[b62o]")

# sfx05 warhorn
i = add_input(AUD/"sfx-05-warhorn-stinger.mp3")
add(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,atrim=0:3.48,asetpts=PTS-STARTPTS,volume=-5dB,adelay=49000:all=1[sfx05]", "sfx05")

# VO helper
def add_vo(label, file, delay_ms, gain_db):
    j = add_input(AUD/file)
    add(f"[{j}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,volume={gain_db}dB,adelay={delay_ms}:all=1[{label}]", label)

add_vo("von1", "vo-n1-v2.mp3", 16200, 0)
add_vo("vod1", "vo-d1.mp3", 29800, -3)
add_vo("voh1", "vo-h1.mp3", 35900, 0)
add_vo("voh2", "vo-h2.mp3", 41900, -2)
add_vo("vok1", "vo-k1.mp3", 46300, 0)
add_vo("vok2", "vo-k2.mp3", 50000, 0)
add_vo("vok3", "vo-k3.mp3", 53000, 0)
add_vo("von2", "vo-n2.mp3", 56500, 0)
add_vo("vono", "vo-dawn-no.mp3", 66200, -2)
add_vo("vod3", "vo-d3.mp3", 67800, -3)
add_vo("von3", "vo-n3.mp3", 73600, 0)

mix = "".join(mixes) + f"amix=inputs={len(mixes)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.891:attack=5:release=50:level=false:latency=true,atrim=0:88,apad=whole_dur=88[aout]"
filters.append(mix)
cmd = ["ffmpeg","-y","-hide_banner","-loglevel","error"] + inputs + ["-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2", "-t", "88", str(raw)]
run(cmd)

# loudnorm 2-pass
p1 = run(["ffmpeg","-hide_banner","-nostats","-i",str(raw),"-af","loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"], check=False, capture=True)
m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', p1.stderr, re.S)
if not m:
    print(p1.stderr[-3000:]); sys.exit(1)
j = json.loads(m.group(0))
print("pass1", {k: j[k] for k in ["input_i","input_tp","input_lra","input_thresh","target_offset"]})
af = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(raw),"-af",af,"-ar","48000","-ac","2","-c:a","pcm_s24le",str(final)])

# master mux with existing 88s video
master = W / "trailer-master-v2.mp4"
run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(W/"trailer_video.mp4"),"-i",str(final),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-t","88","-movflags","+faststart",str(master)])
print("BUILT", master, master.stat().st_size)
