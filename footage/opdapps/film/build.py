"""Turns a story into a film.   python build.py STORY.json LANG wide|tall OUT.mp4 --takes DIR --voice DIR --music FILE [--plan] [--jobs N]

STORY.json lists shots; each is as long as its spoken line, and its parts change what is on the stage at a word of that
line. A clip is given with the seconds it starts and ends at and runs as fast as the part needs, so both languages share
one story. The frames of every clip are taken out once and kept in DIR/.frames. stage.html draws, render.js films.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
ask = argparse.ArgumentParser()
for name in ("story", "lang", "form", "out"):
    ask.add_argument(name)
ask.add_argument("--takes", type=Path, required=True)
ask.add_argument("--voice", type=Path, required=True)
ask.add_argument("--music", type=Path)
ask.add_argument("--jobs", type=int, default=3)
ask.add_argument("--plan", action="store_true", help="write the plan and the sound, draw nothing")
a = ask.parse_args()
story, FPS, tall = json.loads(Path(a.story).read_text()), 30, a.form == "tall"
W, H = (1080, 1920) if tall else (1920, 1080)
SIZE = {"phone": [500, 1082], "iphone": [500, 1055], "browser": [1400, 838], "term": [980, 640], "photo": [600, 800], "note": [820, 900], "label": [420, 90]}
WIDTH = {"phone": 760, "iphone": 760, "browser": 1600}
work = Path(a.out).with_suffix("")
work.mkdir(parents=True, exist_ok=True)


def say(x):
    return x.get(a.lang, x.get("pt")) if isinstance(x, dict) and ("pt" in x or "en" in x) else x


def seconds(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout or 0)


jobs = {}


def frames(src, start, length, speed, width, crop=None):
    """A folder with the frames of a clip, 30 for each second of film."""
    path = a.takes / src
    key = hashlib.sha1(f"{src}|{path.stat().st_mtime_ns}|{start:.3f}|{length:.3f}|{speed:.4f}|{width}|{crop}".encode()).hexdigest()[:16]
    folder = a.takes / ".frames" / key
    count = max(1, round(length * FPS))
    if key not in jobs and not (folder / "done").exists():
        view = f"setpts=(PTS-STARTPTS)/{speed:.5f}," + (f"crop={crop}," if crop else "") + f"fps={FPS}:round=near,scale={width}:-2:flags=lanczos"
        jobs[key] = (folder, ["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", str(path), "-t", f"{length * speed + .5:.3f}", "-vf", view, "-frames:v", str(count), "-q:v", "2", str(folder / "%05d.jpg")])
    return str(folder), count


def extract(job):
    folder, command = job
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(command, check=True)
    (folder / "done").write_text("")


shots, says, voice, t, last = [], [], [], story.get("lead", 0.0), {}
for shot in story["shots"]:
    if shot.get("only") and a.form not in shot["only"]:
        continue
    line = shot.get("line")
    words = json.loads((a.voice / f"{line}.json").read_text())["words"] if line else []
    spoken = seconds(a.voice / f"{line}.mp3") if line else 0
    before, length = shot.get("before", 0.0), max(spoken + shot.get("before", 0.0) + shot.get("after", .28), shot.get("least", 0))
    if line:
        voice.append((t + before, a.voice / f"{line}.mp3"))
        # Phrases of a size that fits: broken after punctuation, or when they grow too long.
        most, row = (9 if tall else 17), []
        strong = {w.lower().strip(".,:;!?…") for w in say(shot.get("strong", {"pt": [], "en": []})) or []}
        for n, w in enumerate(words):
            row.append({"text": w["text"], "start": t + before + w["start"], "end": t + before + w["end"], **({"key": 1} if w["text"].lower().strip(".,:;!?…") in strong else {})})
            left = len(words) - n - 1
            if (re.search(r"[.!?…:]$", w["text"]) and len(row) >= (3 if tall else 7) and left > 1) or (w["text"].endswith(",") and len(row) >= most * .6 and left > 2) or len(row) >= most + 3 or not left:
                says.append({"words": row, "t0": row[0]["start"]})
                row = []
    parts = shot["parts"]
    at = []
    for p in parts:
        x = say(p.get("at", 0))
        if isinstance(x, str):  # the word it changes at, with #2 for the second time it is said
            want, _, nth = x.partition("#")
            hits = [w["start"] for w in words if w["text"].lower().strip(".,:;!?…\"") == want.lower()]
            if len(hits) < int(nth or 1):
                sys.exit(f"{line}: the word {x} is not said: " + " ".join(w["text"] for w in words))
            x = before + hits[int(nth or 1) - 1] - .12
        elif x and x < 1:
            x = x * length
        at.append(x + p.get("lag", 0))  # a part may wait a moment after its word
    for n, p in enumerate(parts):
        t0, t1 = t + at[n], t + (at[n + 1] if n + 1 < len(parts) else length)
        slots = []
        for raw in p["slots"]:
            slot = {k: say(v) for k, v in raw.items()}
            slot = {k: v.replace("LANG", a.lang) if k in ("src", "log") else v for k, v in slot.items()}
            kind = slot["kind"]
            slot.setdefault("key", kind)
            slot["size"] = slot.get("size") or SIZE[kind]
            spot = slot.pop("place")
            spot = spot[a.form] if isinstance(spot, dict) else story["places"][a.form][spot] if isinstance(spot, str) else spot
            slot["place"] = spot
            if isinstance(slot.get("push"), dict):
                slot["push"] = slot["push"].get(a.form)
            if slot["key"] in last:
                slot["from"] = last[slot["key"]]
            length_here = t1 - t0 - slot.get("delay", 0)
            if "src" in slot and kind != "photo":
                start, end = slot.pop("start", slot.pop("from_s", 0)), slot.pop("end", None)
                speed = (end - start) / length_here if end is not None else slot.pop("speed", 1)
                if speed < 1 and not slot.get("slow"):  # never slower than life: the clip plays on, or holds its last frame
                    speed = 1
                slot["frames"], slot["count"] = frames(slot.pop("src"), start, length_here, speed, slot.pop("width", WIDTH[kind]), slot.pop("crop", None))
                slot["speed"] = round(speed, 2)
            elif kind == "photo":
                slot["src"] = str((a.takes / slot["src"]).resolve())
            if kind == "term":
                rows = [l.split("\t", 1) for l in (a.takes / slot.pop("log")).read_text().splitlines() if "\t" in l]
                rows = [[float(x), y] for x, y in rows]
                zero = rows[0][0]
                rows = [[x - zero, y] for x, y in rows]
                start, end = slot.pop("begin", -.4), slot.pop("until", rows[-1][0])
                slot.update(lines=rows, start=start, speed=(end - start) / max(length_here - slot.pop("hold", 1.2), .5), fits=int((slot["size"][1] - 82) // 30.8))
            slots.append(slot)
        last = {s["key"]: s["place"] for s in slots}
        head = {k: say(p.get(k, shot.get(k))) for k in ("theme", "rail", "step", "brand", "chip", "clock", "foot", "bare", "quiet", "p0", "p1")}
        box = p.get("says", shot.get("says"))
        if isinstance(box, dict):
            box = box.get(a.form)
        shots.append({**{k: v for k, v in head.items() if v is not None}, "says": box, "t0": round(t0, 4), "t1": round(t1, 4), "slots": slots})
    t += length
end = t + story.get("tail", .6)
shots[-1]["t1"] = end
for one, two in zip(says, says[1:] + [None]):
    one["t1"] = min(two["t0"] - .12, one["words"][-1]["end"] + 1.2) if two else end

todo = list(jobs.values())
print(f"{a.lang} {a.form}: {end:.1f} s, {len(shots)} parts, {len(todo)} clips to take apart", flush=True)
with ThreadPoolExecutor(4) as pool:
    list(pool.map(extract, todo))
for s in shots:
    for slot in s["slots"]:
        if "frames" in slot:  # a clip that ends early holds its last frame
            slot["count"] = min(slot["count"], len(list(Path(slot["frames"]).glob("*.jpg"))))
brands = {k: {"name": say(v["name"]), "icon": v.get("icon") and str((a.takes / v["icon"]).resolve())} for k, v in story["brands"].items()}
for s in shots:
    for slot in s["slots"]:
        if slot.get("html"):
            slot["html"] = slot["html"].replace("TAKES/", str(a.takes.resolve()) + "/")
film = {"width": W, "height": H, "fps": FPS, "end": end, "themes": story["themes"], "steps": {k: say(v) for k, v in story["steps"].items()}, "brands": brands, "shots": shots, "says": says}
(work / "film.json").write_text(json.dumps(film, ensure_ascii=False))


def stamp(x):
    return f"{int(x // 3600):02d}:{int(x // 60 % 60):02d}:{int(x % 60):02d},{int(x * 1000 % 1000):03d}"


Path(a.out).with_suffix(".srt").write_text("".join(f"{n}\n{stamp(s['t0'])} --> {stamp(min(s['t1'], s['words'][-1]['end'] + .35))}\n{' '.join(w['text'] for w in s['words'])}\n\n" for n, s in enumerate(says, 1)))

# The sound: the voice in front, the music under it and louder where nobody speaks.
sound = work / "sound.wav"
inputs = sum((["-i", str(p)] for _, p in voice), [])
levels = [-18 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1]) for _, p in voice]
graph = "".join(f"[{n}]volume={levels[n]:.1f}dB,aresample=48000,aformat=channel_layouts=stereo,adelay={int(x * 1000)}|{int(x * 1000)}[v{n}];" for n, (x, _) in enumerate(voice))
graph += "".join(f"[v{n}]" for n in range(len(voice))) + f"amix=inputs={len(voice)}:normalize=0,apad=whole_dur={end},atrim=0:{end},highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2[voice];"
if a.music:
    much = seconds(a.music) / end  # a tune of about the film's length is fitted to it, so that both end together
    inputs += ["-i", str(a.music)] if .94 < much < 1.06 else ["-stream_loop", "-1", "-i", str(a.music)]
    graph += (f"[voice]asplit[voice][key];[{len(voice)}]aresample=48000,aformat=channel_layouts=stereo,{f'atempo={much:.4f},' if .94 < much < 1.06 else ''}atrim=0:{end},volume={story.get('music', 0.42)},afade=t=out:st={end - 2.2}:d=2.2[m];"
              "[m][key]sidechaincompress=threshold=0.018:ratio=7:attack=60:release=520:makeup=1[bed];[voice][bed]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[a]")
else:
    graph += "[voice]loudnorm=I=-14:TP=-1.2:LRA=9[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[a]", "-ar", "48000", str(sound)], check=True)
for s in shots:
    print(f"  {s['t0']:7.2f} {s.get('brand', ''):8} " + "  ".join(f"{x['key']}{'' if not x.get('speed') else ' x' + str(round(x['speed'], 1))}" for x in s["slots"]))
if a.plan:
    sys.exit()

cuts = [round(end * n / a.jobs * FPS) / FPS for n in range(a.jobs + 1)]
running = [subprocess.Popen(["node", str(here / "render.js"), str(work / "film.json"), str(work / f"part{n}.mp4"), str(x), str(y)], stdout=(work / f"part{n}.log").open("w")) for n, (x, y) in enumerate(zip(cuts, cuts[1:]))]
if any([p.wait() for p in running]):
    sys.exit("a part was not drawn")
(work / "parts.txt").write_text("".join(f"file 'part{n}.mp4'\n" for n in range(a.jobs)))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", str(work / "parts.txt"), "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", a.out], check=True)
print(a.out, f"{seconds(a.out):.1f} s")
