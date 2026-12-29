"""Cut the OPD Code showcase for one language.

python3 edit.py LANG OUT --voice DIR --music FILE --take NAME=DIR ...

Takes are the decrypted folders the footage workflow uploads. The story below names them: `site` (Android: templates,
site, refine), `habits` (Android: app), `game` and `code` (iPhone). A voice line sets the length of its shot, and the
footage under it is cut from the take's own marks and sped up to fit, so a new take needs no hand timing.
OUT gets parts/, spec.json and LANG.srt; `media showcase OUT/spec.json --out OUT` renders the cuts.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

WIDE, TALL, FPS = 1080, 1566, 30   # the part of a phone screen the panel shows, in both frames
LEAD, TAIL = 0.1, 0.25             # the showcase's own pause around a voice line

parser = argparse.ArgumentParser()
parser.add_argument("lang")
parser.add_argument("out", type=Path)
parser.add_argument("--voice", type=Path, required=True)
parser.add_argument("--music", type=Path, required=True)
parser.add_argument("--take", action="append", default=[], metavar="NAME=DIR")
args = parser.parse_args()
lang, out = args.lang, args.out.resolve()
takes = {name: Path(folder).resolve() for name, folder in (item.split("=", 1) for item in args.take)}
lines = json.loads((Path(__file__).parent / "lines.json").read_text())[lang]
(out / "parts").mkdir(parents=True, exist_ok=True)


def length(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True, check=True).stdout.strip())


def marks(take, clip):
    """The marks of one recording as (seconds into it, what)."""
    folder = takes[take]
    if (folder / "events.json").exists():
        return [(t, what) for t, what in json.loads((folder / "events.json").read_text())[clip]]
    found, start = [], None
    for row in (folder / "rec" / "marks.tsv").read_text().splitlines():
        scene, when, what = row.split("\t")
        if scene == clip and what == "rec":
            start = float(when)
        elif scene == clip and start is not None:
            found.append((float(when) - start, what))
    return found


def film(take, clip):
    folder = takes[take]
    return folder / f"{clip}.mp4" if (folder / "events.json").exists() else folder / "rec" / f"{clip}.mp4"


def at(take, clip, point):
    """A point in a recording: seconds, or (mark pattern, seconds after it, which match, wait for the picture to move)."""
    if isinstance(point, (int, float)):
        return float(point) if point >= 0 else length(film(take, clip)) + point
    pattern, after, which, moving = (*point, 0, 0, False)[:4]
    hits = [t for t, what in marks(take, clip) if re.search(pattern, what)]
    if not hits:
        raise SystemExit(f"{take} {clip}: no mark matches {pattern!r}")
    return moved(film(take, clip), hits[which] + after) if moving else hits[which] + after


def moved(path, after):
    """The first moment after `after` at which the picture changes: where a scroll starts."""
    seen = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{after:.2f}", "-t", "30", "-copyts", "-i", str(path), "-vf",
                           "select='gt(scene,0.004)',showinfo", "-f", "null", "-"], capture_output=True, text=True).stderr
    times = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", seen) if float(t) > after + 0.3]
    return times[0] - 0.25 if times else after


def part(name, pieces):
    """One clip for a voice line: its pieces one after another, each sped up to its share of the line."""
    spoken = length(args.voice / lang / f"{name}.mp3")
    total = round((spoken + LEAD + TAIL) * FPS) / FPS
    weight = sum(piece[4] for piece in pieces)
    inputs, chains = [], []
    cut = []
    for take, clip, start, stop, share, focus in pieces:
        path = film(take, clip)
        begin = max(at(take, clip, start), 0)
        finish = min(at(take, clip, stop), length(path) - 0.05)
        if finish - begin < 0.2:
            raise SystemExit(f"{name}: only {finish - begin:.1f}s of {take} {clip} between {start} and {stop}")
        cut.append((path, begin, finish, share, focus))
    for index, (path, begin, finish, share, focus) in enumerate(cut):
        seconds = total * share / weight
        inputs += ["-ss", f"{begin:.2f}", "-t", f"{finish - begin:.2f}", "-i", str(path)]
        chains.append(f"[{index}:v]setpts=(PTS-STARTPTS)*{seconds / (finish - begin):.6f},fps={FPS},"
                      f"crop=iw:trunc(iw*{TALL}/{WIDE}/2)*2:0:trunc((ih-iw*{TALL}/{WIDE})*{focus}/2)*2,"
                      f"scale={WIDE}:{TALL}:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=3,"
                      f"trim=duration={seconds:.4f},setpts=PTS-STARTPTS[p{index}]")
    chains.append("".join(f"[p{index}]" for index in range(len(pieces))) + f"concat=n={len(pieces)}:v=1:a=0[v]")
    made = out / "parts" / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "[v]",
                    "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(made)],
                   check=True)
    return {"clip": name, "from": 0, "to": round(total, 3), "focus": 0,
            "voice": str(args.voice / lang / f"{name}.mp3"), "say": lines[name]}, spoken


# take, recording, from, to, share of the line, which part of the tall screen (0 top, 1 bottom).
# A name with @LANG replaces the line for that language, where its take was filmed differently.
STORY = {
    "hook": [("site", "site-2", ("tap Full screen", 4.5, 0, True), ("tap Full screen", 21), 1, 0)],
    "app": [("site", "start-2", ("home", 0.3), -0.1, 1.2, 0),
            ("site", "site-1", ("^type", 0), ("typed", 1.5), 2.6, 0),
            ("site", "site-1", ("tap Design system", -0.5), ("tap Linear", 1.6), 1.4, 0),
            ("site", "site-1", ("tap Build it", -2.6), ("tap Build it", -0.1), 1.2, 0)],
    "plan": [("site", "site-1", ("tap model", 0.5), ("tap deepseek", 1.0), 1, 0),
             ("site", "refine-1", 0.2, ("tap kimi", 1.2), 1, 0)],
    "site": [("site", "site-1", ("building", 3), -0.2, 1.1, 0.25),
             ("site", "site-2", ("tap See the page", 3.6), ("tap Full screen", 5.5), 1, 0)],
    "result": [("site", "site-2", ("tap page", 1.5), ("tap page", 24), 1, 0),
               ("site", "site-2", ("tap page", 1.5, -1), -0.2, 1, 0),
               ("site", "widths-1", ("tap Shown at", -0.5), ("tap Phone", 1.5), 1, 0)],
    "switch": [("site", "refine-1", ("tap kimi", 1.5), ("building", 2), 1.3, 1),
               ("site", "refine-1", ("building", 25), ("building", 85), 1, 0.6),
               ("site", "menu-1", ("tap Versions", -3.0), ("tap Versions", -0.2), 0.5, 0),
               ("site", "menu-1", -0.4, -0.05, 1, 0)],
    "habit": [("habits", "app-2", ("tap Full screen", 0.6), ("tap Full screen", 14), 1, 0)],
    "habit@pt": [("habits", "app-2", ("tap Full screen", 0.6), ("tap Full screen", 17), 1.6, 0),
                 ("habits", "app-2", -6.5, -0.3, 1, 0)],
    "game": [("game", "game", ("building", 2), -0.3, 1, 0.3),
             ("game", "play", ("play", 0.8), ("play", 10.5), 2.6, 0.2)],
    "python": [("code", "code", ("building", 2), -0.3, 1, 0.3),
               ("code", "run", ("tap run", -1.5), -0.3, 1.7, 0.45)],
    "templates": [("code", "home", -41.0, -16.0, 1.4, 0), ("code", "home", -12.5, -0.3, 1, 0)],
    "files": [("site", "widths-1", ("tap Code", 0.3), -0.2, 1, 0),
              ("site", "menu-1", ("tap Project menu", -1.5), ("tap Versions", -1.0), 1, 0)],
}

clips, shots, spoken, clock, subtitles = {}, [], {}, 0.0, []
for name, pieces in STORY.items():
    if "@" in name:
        continue
    shot, said = part(name, STORY.get(f"{name}@{lang}", pieces))
    clips[name] = f"parts/{name}.mp4"
    shots.append(shot)
    spoken[name] = said
shots.append({"end": True, "voice": str(args.voice / lang / "get.mp3")})


def groups(words):
    """Word timings as subtitle lines: a sentence each, and a long one in even parts, broken at a comma where it can."""
    def size(row):
        return len(" ".join(w["text"] for w in row))

    sentences, row = [], []
    for word in words:
        row.append(word)
        if word["text"][-1] in ".?!:":
            sentences.append(row)
            row = []
    if row:
        sentences.append(row)
    made = []
    for row in sentences:
        parts = -(-size(row) // 42)
        while parts > 1 and len(row) > 2:
            aim = size(row) / parts
            cut = min(range(1, len(row)), key=lambda i: abs(size(row[:i]) - aim) - (14 if row[i - 1]["text"][-1] == "," else 0))
            made.append(row[:cut])
            row, parts = row[cut:], parts - 1
        made.append(row)
    return made


for shot in shots:
    name = "get" if shot.get("end") else shot["clip"]
    said = length(args.voice / lang / f"{name}.mp3")
    words = [w for w in json.loads((args.voice / lang / f"{name}.json").read_text())["words"] if w["type"] == "word"]
    rows = groups(words)
    for index, row in enumerate(rows):
        start = clock + LEAD + max(row[0]["start"] - 0.05, 0)
        stop = clock + LEAD + (rows[index + 1][0]["start"] - 0.08 if index + 1 < len(rows) else said + 0.1)
        text = " ".join(w["text"] for w in row)
        for old, new in ((r" (dot|ponto) dev", ".dev"), ("veiga punk", "veigapunk")):
            text = re.sub(old, new, text, flags=re.I)
        subtitles.append((start, stop, text))
    clock += round((said + LEAD + TAIL) * FPS) / FPS


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


(out / f"{lang}.srt").write_text("\n".join(f"{n + 1}\n{stamp(a)} --> {stamp(b)}\n{text}\n"
                                           for n, (a, b, text) in enumerate(subtitles)), encoding="utf-8")
spec = {
    "kind": "media-showcase", "schema_version": 1, "name": "OPD Code", "accent": "#86dfc9", "background": "#0d1114",
    "clips": clips, "music": str(args.music.resolve()), "music_gain_db": -13, "end": lines["end"],
    "cuts": {
        "tiktok": {"platform": "tiktok", "shots": shots},
        "youtube-wide": {"platform": "youtube", "frame": "landscape", "length": [60, 120], "shots": shots},
    },
}
(out / "spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))
print(f"{lang}: {clock:.1f}s, {len(subtitles)} subtitle lines")
