"""Cuts a film from a list of shots: the two games and their two ads (story.json), or the same games made twice (compare.json).

  python3 edit.py LANG OUT.mp4 --media DIR --voice DIR [--of DIR] [--story compare.json] [--frame portrait|landscape] [--only SHOT,SHOT]

story.json lists the shots in order. A shot has a voice line, which sets its length, or is an ad, which has its own.
  look   "app" keeps a strip for the words above the phone; "full" fills the frame with a game or an ad; "site" is a web page,
         like "app" in a tall film and a wide picture under a strip of words in a wide one;
         "split" shows two games next to each other, film being {"left": [...], "right": [...]}, with a line of "numbers" under each;
         "chart" draws the bars of the story's "charts" instead of footage
  chip   the small label: which app, which model, how long it took
  film   pieces of footage: [file, from, to, share of the shot, which part of a tall screen (0 top, 1 bottom)]
         LANG and FRAME (tall, wide) in a file name are filled in. A time may be a mark of the take: "sent+0.4" looks up "sent" in FILE.json
  bed    the music under it; the same music goes on into the next shot
--media holds the footage and the music, --voice has <line>.mp3 and <line>.json (word timings), see voice.py.
--of is the folder with the story.json and lines.json of another film.
"""
import argparse
import base64
import html
import io
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE, FPS, RATE = Path(__file__).parent, 30, 48000
LEAD, TAIL = 0.12, 0.28  # silence around a line
parser = argparse.ArgumentParser()
parser.add_argument("lang")
parser.add_argument("out", type=Path)
parser.add_argument("--media", type=Path, required=True)
parser.add_argument("--voice", type=Path, required=True)
parser.add_argument("--frame", choices=("portrait", "landscape"), default="portrait")
parser.add_argument("--story", default="story.json", help="its narration is the file it names in lines, or lines.json")
parser.add_argument("--only")
parser.add_argument("--of", type=Path, default=HERE)
parser.add_argument("--plain", action="store_true", help="leave out the chips: for an ad on its own")
args = parser.parse_args()
story = json.loads((args.of / args.story).read_text())
lines = json.loads((args.of / story.get("lines", "lines.json")).read_text())[args.lang]
wide = args.frame == "landscape"
W, H = (1920, 1080) if wide else (1080, 1920)
# Where the footage goes, and where the words go: clear of the buttons that TikTok and Instagram draw over a video.
PANEL = {"app": (1000, 0, 810, 1080) if wide else (30, 516, 1020, 1404), "full": (1101, 0, 608, 1080) if wide else (0, 0, 1080, 1920)}
PANEL["site"] = (136, 152, 1648, 928) if wide else PANEL["app"]
WORDS = {"app": (110, 0, 800, 1080) if wide else (60, 262, 900, 232), "full": (110, 0, 860, 1080) if wide else (60, 1290, 900, 290),
         "split": (100, 0, 760, 1080) if wide else (50, 226, 960, 226), "chart": (100, 0, 740, 1080) if wide else (50, 226, 960, 226)}
WORDS["site"] = (136, 18, 1200, 118) if wide else WORDS["app"]
SIDES = {"left": (920, 112, 456, 806) if wide else (28, 536, 502, 880), "right": (1396, 112, 456, 806) if wide else (550, 536, 502, 880)}
CHART = (930, 60, 900, 960) if wide else (60, 500, 940, 1040)
GROW = 0.6  # how long the bars take to reach their length
CSS = """*{margin:0;box-sizing:border-box}body{width:%dpx;height:%dpx;overflow:hidden;background:transparent;color:#fff;
font-family:"Inter Display",Inter,sans-serif}.w{position:absolute;display:flex;align-items:center;font-weight:900;
line-height:1.06;letter-spacing:-.022em;text-wrap:balance}.w.full{justify-content:center;text-align:center;
text-shadow:0 0 6px #000,0 3px 4px #000,0 0 26px #000c;-webkit-text-stroke:10px #0a0a0ccc;paint-order:stroke fill}
.w.wide{justify-content:flex-start;text-align:left}.w.wide.site{white-space:nowrap}.chip{position:absolute;display:flex;align-items:center;gap:14px;font-size:35px;
font-weight:700;letter-spacing:-.01em;padding:11px 20px 12px 18px;border-radius:14px;background:#0c0f12e6}
.chip i{width:13px;height:13px;border-radius:3px;background:var(--a)}
.title{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px;text-align:center}
.title b{font-weight:900;letter-spacing:-.035em;line-height:.92}.title span{font-size:40px;font-weight:700}
.end{position:absolute;inset:0;background:#0b0e11;display:flex;flex-direction:column;justify-content:center;gap:30px}
.end b{font-weight:900;letter-spacing:-.03em;line-height:1.02}.end i{font-style:normal;color:var(--a);font-weight:800}
.end span,.end i{font-size:46px;line-height:1.25}.pair{display:flex;gap:26px}.pair img{border-radius:26px;object-fit:cover;object-position:50%% 30%%}
.side{position:absolute;display:flex;align-items:center;gap:14px;font-size:40px;font-weight:800;letter-spacing:-.015em}
.side i,.key i{width:22px;height:22px;border-radius:5px}.sum{position:absolute;line-height:1.12;letter-spacing:-.02em}
.sum b{display:block;font-size:56px;font-weight:900}.sum span{font-size:36px;font-weight:600;color:#c5ccd6}
.chart{position:absolute;display:flex;flex-direction:column;justify-content:center}.chart h1{font-size:44px;font-weight:800;letter-spacing:-.02em}
.key{display:flex;gap:36px;margin:14px 0 6px;font-size:32px;font-weight:600;color:#dfe4ea}.key span{display:flex;align-items:center;gap:12px}
.chart h2{font-size:34px;font-weight:800;margin:20px 0 6px}.row{display:flex;align-items:center;padding:8px 0}.row>span{font-size:32px;font-weight:600;color:#dfe4ea;flex:none}
.bars{flex:1;border-left:2px solid #59616d;display:flex;flex-direction:column;gap:3px}.bars div{display:flex;align-items:center;gap:14px}
.bars i{border-radius:0 5px 5px 0}.bars b{font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}.chart p{font-size:28px;line-height:1.3;color:#aab2bd;margin-top:20px}""" % (W, H)


def run(command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{command[0]}: {done.stderr[-1500:]}")
    return done.stdout


def length(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


def sound(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def spoken(line):
    """The words of a line with their times; the file also says where each sentence starts."""
    return json.loads((args.voice / args.lang / f"{line}.json").read_text())


def chunks(words):
    """Short captions: a few words each, never across the end of a sentence."""
    made, row = [], []
    for word in words:
        row.append(word)
        size = len(" ".join(w["text"] for w in row))
        if word["text"][-1] in ".?!:" or (word["text"][-1] == "," and size > 12) or size > 24:
            made.append(row)
            row = []
    if row:
        if made and len(row) == 1 and made[-1][-1]["text"][-1] not in ".?!:":
            made[-1] += row
        else:
            made.append(row)
    return made


pages, work = [], Path(tempfile.mkdtemp(prefix="cut-", dir=args.out.resolve().parent))


def page(body, accent):
    pages.append(f'<!doctype html><meta charset=utf-8><style>{CSS}</style><body style="--a:{accent}">{body}')
    return work / f"p{len(pages) - 1}.png"


def small(path, tile):
    with Image.open(path) as picture:
        picture = picture.convert("RGB")
        picture.thumbnail((tile[0] * 2, tile[1] * 3))
        out = io.BytesIO()
        picture.save(out, "JPEG", quality=90)
    return out.getvalue()


def box(place):
    return "left:%dpx;top:%dpx;width:%dpx;height:%dpx" % place


def told(value):
    """Words of the story in the film's language; numbers as people read them: ["min", 130.2], ["tokens", 595922]."""
    if isinstance(value, dict):
        return value[args.lang]
    if isinstance(value, str):
        return value
    kind, number = value
    if kind == "min":
        whole = round(number)
        return f"{whole} min" if whole < 60 else f"{whole // 60} h {whole % 60:02} min"
    return f"{round(number / 1000)} mil tokens" if args.lang == "pt" else f"{round(number / 1000)}k tokens"


def chart(name, grown):
    """Bars: each group has rows, each row one value for each side. A bar's end says its number."""
    spec = story["charts"][name]
    colours = {side: story["sides"][side]["colour"] for side in SIDES}
    most = max(v for group in spec["groups"] for row in group["rows"] for v in row["values"].values())
    x, y, w, h = CHART
    names, room = spec["names"], w - spec["names"] - 190
    out = f'<h1>{html.escape(told(spec["title"]))}</h1>'
    if spec.get("key", True):
        out += "<div class=key>" + "".join(f'<span><i style="background:{colours[side]}"></i>{html.escape(story["sides"][side][args.lang])}</span>' for side in SIDES) + "</div>"
    for group in spec["groups"]:
        out += f'<h2>{html.escape(told(group["name"]))}</h2>' if group.get("name") else ""
        for row in group["rows"]:
            bars = ""
            for side, value in row["values"].items():
                number = f"{round(value)} min" if spec["unit"] == "min" else f"{value / 1000:.{spec.get('digits', 0)}f}".replace(".", "," if args.lang == "pt" else ".") + (" mil" if args.lang == "pt" else "k")
                bars += f'<div><i style="height:{spec["thick"]}px;width:{max(room * value / most * grown, 2):.1f}px;background:{colours.get(side, "#7d8794")}"></i><b style="font-size:{spec["text"]}px;line-height:{spec["thick"]}px">{number}</b></div>'
            out += f'<div class=row><span style="width:{names}px">{html.escape(told(row["name"]))}</span><div class=bars style="padding:3px 0">{bars}</div></div>'
    if spec.get("note"):
        out += f'<p>{html.escape(told(spec["note"]))}</p>'
    return f'<div class=chart style="{box(CHART)}">{out}</div>'


def captions(shot, words, seconds, accent):
    """Pages over a shot, one for each spoken word, and how long each stays."""
    look, chip = shot["look"], shot.get("chip")
    if isinstance(chip, dict):
        chip = chip[args.lang]
    label = "" if not chip or args.plain else f'<div class=chip style="{"right:136px;top:52px" if wide and look == "site" else f"left:{110 if wide else 60}px;top:{84 if wide else 196 if look in ('app', 'site') else 212}px"}"><i></i>{html.escape(chip)}</div>'
    if look == "split":
        for side, (x, y, w, h) in SIDES.items():
            mark, name = story["sides"][side]["colour"], story["sides"][side][args.lang]
            label += f'<div class=side style="left:{x + 6}px;top:{y - 62}px"><i style="background:{mark}"></i>{html.escape(name)}</div>'
            if shot.get("numbers"):
                big, less = shot["numbers"][side]
                label += f'<div class=sum style="left:{x + 6}px;top:{y + h + 14}px;width:{w}px"><b>{html.escape(told(big))}</b><span>{html.escape(told(less))}</span></div>'
    size = {"app": 78 if wide else 70, "full": 88 if wide else 82, "site": 62 if wide else 70, "split": 76 if wide else 66, "chart": 76 if wide else 66}[look]
    rows, track, clock = chunks(words), [], 0.0

    def put(body, until):
        nonlocal clock
        until = min(until, seconds)
        while look == "chart" and clock < GROW and until - clock > 0.001:
            stop = min(clock + 1 / FPS, until)
            track.append((page(label + chart(shot["chart"], 1 - (1 - min(stop / GROW, 1)) ** 3) + body, accent), stop - clock))
            clock = stop
        if until - clock > 0.001:
            track.append((page(label + (chart(shot["chart"], 1) if look == "chart" else "") + body, accent), until - clock))
            clock = until

    title = shot.get("title")
    for index, row in enumerate(rows):
        gap = row[0]["start"] - clock
        if gap > 0.5:
            put("", row[0]["start"] - 0.06)
        for n, word in enumerate(row):
            text = " ".join(f'<span style="color:{accent}">{html.escape(w["text"])}</span>' if k == n else html.escape(w["text"]) for k, w in enumerate(row))
            stop = row[n + 1]["start"] if n + 1 < len(row) else rows[index + 1][0]["start"] if index + 1 < len(rows) and rows[index + 1][0]["start"] - word["end"] < 0.6 else word["end"] + 0.35
            if title and word["start"] >= title["at"]:
                continue
            x, y, w, h = WORDS[look]
            shade = f'<div style="position:absolute;{box((0, y - 60, W, h + 120))};background:radial-gradient(closest-side,#000c 30%,#0000)"></div>' if shot.get("shade") and not wide else ""  # behind words that fall on a page full of text
            put(f'{shade}<div class="w {look} {"wide" if wide else ""}" style="{box(WORDS[look])};font-size:{size}px"><div>{text}</div></div>', stop)
    if title:
        put("", title["at"])
        x, y, w, h = PANEL["full"]
        big = min(w / 1080, 1)
        put(f'<div style="position:absolute;{box(PANEL["full"])};background:linear-gradient(#0000 0,#000a 55%,#000d)"></div>'
            f'<div class=title style="{box(PANEL["full"])};inset:auto;justify-content:flex-end;padding-bottom:{int(h * .2)}px">'
            f'<b style="font-size:{int(title["size"] * big)}px;color:{accent};text-shadow:0 6px 0 #0009">{title["name"]}</b>'
            f'<span style="font-size:{int(44 * big)}px">{html.escape(title[args.lang])}</span></div>', seconds)
    put("", seconds)
    return track


def named(name):
    return name.replace("LANG", args.lang).replace("FRAME", "wide" if wide else "tall")


def moment(value, path):
    """A time in seconds, or a mark of the take with an offset."""
    if not isinstance(value, str):
        return value
    mark, sign, more = re.fullmatch(r"([\w-]*\w)(?:([+-])([\d.]+))?", value).groups()
    return json.loads(path.with_suffix(".json").read_text())["marks"][mark] + (float(sign + more) if sign else 0)


def footage(shot, film, place, seconds, target):
    """The pieces of a film one after another, each sped up or slowed to its share."""
    x, y, w, h = place
    inputs, chains, weight = [], [], sum(p[3] for p in film)
    for n, (name, start, stop, share, focus) in enumerate(film):
        path, part = args.media / named(name), seconds * share / weight
        whole = length(path)
        start, stop = moment(start, path), moment(stop, path)
        start, stop = (v if v >= 0 else whole + v for v in (start, stop))
        stop = min(stop, whole)
        if stop - start < 0.2:
            raise SystemExit(f"{shot['line']}: nothing of {name} between {start} and {stop}")
        inputs += ["-ss", f"{start:.3f}", "-t", f"{stop - start:.3f}", "-i", str(path)]
        chains.append(f"[{n}:v]setpts=(PTS-STARTPTS)*{part / (stop - start):.6f},fps={FPS},"
                      f"crop='min(iw,ih*{w}/{h})':'min(ih,iw*{h}/{w})':'(iw-ow)/2':'(ih-oh)*{focus}',scale={w}:{h}:flags=lanczos,setsar=1,"
                      f"tpad=stop_mode=clone:stop_duration=4,trim=duration={part:.4f},setpts=PTS-STARTPTS[p{n}]")
    chains.append("".join(f"[p{n}]" for n in range(len(film))) + f"concat=n={len(film)}:v=1:a=0[v]")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "[v]", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(target)])


# How long everything is, and what is said when.
shots, clock, only = [], 0.0, args.only.split(",") if args.only else None
for shot in story["shots"]:
    if only and shot["line"] not in only:
        continue
    speech = spoken(shot["line"])
    said = length(args.voice / args.lang / f"{shot['line']}.mp3")
    words, pieces = [], []
    if shot.get("at"):  # an ad: its sentences wait for their pictures
        seconds = shot["seconds"]
        starts = shot["at"].get(args.lang) if isinstance(shot["at"], dict) else shot["at"]
        for n, (begin, end) in enumerate(speech["sentences"]):
            move = starts[n] - begin
            pieces.append((begin, end, starts[n]))
            words += [{**w, "start": w["start"] + move, "end": w["end"] + move} for w in speech["words"] if begin - 0.02 <= w["start"] < end]
    else:
        seconds = round((said + LEAD + TAIL + shot.get("hold", 0)) * FPS) / FPS
        pieces = [(0, said, LEAD)]
        words = [{**w, "start": w["start"] + LEAD, "end": w["end"] + LEAD} for w in speech["words"]]
    shots.append({**shot, "clock": clock, "seconds": seconds, "words": words, "pieces": pieces})
    clock += seconds
total = clock

for shot in shots:
    accent = shot.get("accent", story["accent"])
    if shot.get("end"):
        first, *rest = lines["end"]
        side = 110 if wide else 70
        tile = (400, 711) if wide else (457, 700)
        pair = "".join('<img width=%d height=%d src="data:image/jpeg;base64,%s">' % (*tile, base64.b64encode(small(args.media / named(p), tile)).decode()) for p in shot.get("pair", []))
        text = f'<b style="font-size:{104 if wide else 100}px">{html.escape(first).replace(" + ", "<br>+ ")}</b>' + "".join(
            f"<i>{html.escape(r[1:])}</i>" if r[0] == "*" else f"<span>{html.escape(r)}</span>" for r in rest)
        row = "flex-direction:row;align-items:center;justify-content:flex-start;gap:100px" if wide else ""
        body = f'<div class=end style="padding:0 {side}px;{row}">' + (f"<div class=pair>{pair}</div>" if pair else "") + f'<div style="display:flex;flex-direction:column;gap:30px">{text}</div></div>'
        shot["track"] = [(page(body, accent), shot["seconds"])]
    else:
        shot["track"] = captions(shot, shot["words"], shot["seconds"], accent)

# All the pages in one go.
(work / "pages.json").write_text(json.dumps(pages))
(work / "pages.js").write_text("""const {chromium}=require('playwright'),fs=require('fs');(async()=>{const dir=process.argv[2],all=JSON.parse(fs.readFileSync(dir+'/pages.json'));
const b=await chromium.launch(),tabs=await Promise.all(Array.from({length:4},()=>b.newPage({viewport:{width:%d,height:%d}})));let n=0;
await Promise.all(tabs.map(async t=>{while(n<all.length){const i=n++;await t.setContent(all[i]);await t.screenshot({path:`${dir}/p${i}.png`,omitBackground:true})}}));await b.close()})()""" % (W, H))
root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
subprocess.run(["node", str(work / "pages.js"), str(work)], check=True, env={**__import__("os").environ, "NODE_PATH": root})

for path, look, corner, below in ((work / "mask-app.png", "app", 0 if wide else 176, 800), (work / "mask-site.png", "site", 88 if wide else 176, 800), (work / "tile.png", None, 104, -1)):
    x, y, w, h = PANEL[look] if look else SIDES["left"]
    big = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 4 - 1, h * 4 + below), corner, 255)
    big.resize((w, h), Image.LANCZOS).save(path)


def render(n):
    shot = shots[n]
    listing = work / f"track-{n}.txt"
    listing.write_text("ffconcat version 1.0\n" + "".join(f"file '{p}'\nduration {d:.4f}\n" for p, d in shot["track"]) + f"file '{shot['track'][-1][0]}'\n")
    target, frames = work / f"shot-{n}.mp4", round(shot["seconds"] * FPS)
    over = ["-f", "concat", "-safe", "0", "-i", str(listing)]
    finish = f"fps={FPS},tpad=stop_mode=clone:stop_duration=2,trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[v]"
    encode = ["-map", "[v]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS), str(target)]
    if shot.get("end"):
        run(["ffmpeg", "-v", "error", "-y", *over, "-filter_complex", f"color=0x0b0e11:s={W}x{H}:r={FPS}:d={shot['seconds'] + 1}[b];[0:v]fps={FPS},format=rgba[o];[b][o]overlay=eof_action=repeat,{finish}", *encode])
        return
    sheet = f"color={story['background'].replace('#', '0x')}:s={W}x{H}:r={FPS}:d={shot['seconds'] + 1}[b]"
    if shot["look"] == "chart":
        run(["ffmpeg", "-v", "error", "-y", *over, "-filter_complex", f"{sheet};[0:v]fps={FPS},format=rgba[o];[b][o]overlay=eof_action=repeat,{finish}", *encode])
        return print(f"{shot['clock']:6.1f} {shot['seconds']:5.1f} s  {shot['line']}", flush=True)
    if shot["look"] == "split":
        films = []
        for side, place in SIDES.items():
            footage(shot, shot["film"][side], place, shot["seconds"], work / f"film-{n}-{side}.mp4")
            films += ["-i", str(work / f"film-{n}-{side}.mp4")]
        (a, b, _, _), (c, d, _, _) = SIDES.values()
        run(["ffmpeg", "-v", "error", "-y", *films, *over, "-i", str(work / "tile.png"), "-filter_complex",
             f"{sheet};[3:v]format=gray,loop=-1:1:0,fps={FPS},split[k][l];[0:v][k]alphamerge=shortest=1[p];[1:v][l]alphamerge=shortest=1[q];"
             f"[b][p]overlay={a}:{b}:eof_action=repeat[m];[m][q]overlay={c}:{d}:eof_action=repeat[n];[2:v]fps={FPS},format=rgba[o];[n][o]overlay=eof_action=repeat,{finish}", *encode])
        return print(f"{shot['clock']:6.1f} {shot['seconds']:5.1f} s  {shot['line']}", flush=True)
    footage(shot, shot["film"], PANEL[shot["look"]], shot["seconds"], work / f"film-{n}.mp4")
    x, y, w, h = PANEL[shot["look"]]
    if shot["look"] == "full" and wide:  # a tall picture on a wide frame stands on a blurred copy of itself
        base = f"[0:v]split[a][c];[c]scale=320:-2,crop=320:180,gblur=9,scale={W}:{H},eq=brightness=-.24:saturation=.85[b];[b][a]overlay={x}:{y}[m]"
    elif shot["look"] == "full":
        base = "[0:v]null[m]"
    else:
        base = f"{sheet};[2:v]format=gray,loop=-1:1:0,fps={FPS}[k];[0:v][k]alphamerge=shortest=1[a];[b][a]overlay={x}:{y}:eof_action=repeat[m]"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(work / f"film-{n}.mp4"), *over, "-i", str(work / f"mask-{'site' if shot['look'] == 'site' else 'app'}.png"), "-filter_complex",
         f"{base};[1:v]fps={FPS},format=rgba[o];[m][o]overlay=eof_action=repeat,{finish}", *encode])
    print(f"{shot['clock']:6.1f} {shot['seconds']:5.1f} s  {shot['line']}", flush=True)


with ThreadPoolExecutor(4) as pool:
    list(pool.map(render, range(len(shots))))

# The sound: voice, the ad's own sound, and music that steps back when somebody speaks.
size = int(total * RATE) + RATE
voice, music, own = (np.zeros((size, 2), np.float32) for _ in range(3))
fade = lambda n: np.linspace(0, 1, n, dtype=np.float32)[:, None]
for shot in shots:
    take = sound(args.voice / args.lang / f"{shot['line']}.mp3")
    for begin, end, at in shot["pieces"]:
        cut = take[int(max(begin - 0.04, 0) * RATE):int((end + 0.12) * RATE)].copy()
        edge = min(480, len(cut) // 2)
        cut[:edge] *= fade(edge)
        cut[-edge:] *= fade(edge)[::-1]
        where = int((shot["clock"] + at - min(begin, 0.04)) * RATE)
        voice[where:where + len(cut)] += cut[:size - where]
    if shot.get("own"):
        cut = sound(args.media / shot["film"][0][0])[:int(shot["seconds"] * RATE)] * 10 ** (shot["own"] / 20)
        cut[-RATE // 3:] *= fade(RATE // 3)[::-1]
        where = int(shot["clock"] * RATE)
        own[where:where + len(cut)] += cut
    film = shot.get("film", [])
    film = film[shot.get("hear", "right")] if isinstance(film, dict) else film  # of two games next to each other, one is heard
    part, weight = shot["clock"], sum(p[3] for p in film)
    for name, start, _, share, _ in film:  # a game brings its own sounds, recorded next to its picture
        long, heard = shot["seconds"] * share / weight, (args.media / named(name)).with_suffix(".wav")
        if heard.exists():
            cut = sound(heard)[int(start * RATE):int((start + long) * RATE)].copy()
            level = float(np.sqrt((cut ** 2).mean())) if len(cut) else 0
            if level > 1e-4:
                cut *= 0.06 / max(level, 0.02) * 10 ** (story.get("game_gain", 0) / 20)
                edge = min(RATE // 40, len(cut) // 2)
                cut[:edge] *= fade(edge)
                cut[-edge:] *= fade(edge)[::-1]
                where = int(part * RATE)
                own[where:where + len(cut)] += cut[:size - where]
        part += long
runs = []
for shot in shots:
    if runs and runs[-1][0] == shot.get("bed") and not shot.get("restart"):
        runs[-1][2] = shot["clock"] + shot["seconds"]
    else:
        runs.append([shot.get("bed"), shot["clock"], shot["clock"] + shot["seconds"]])
for bed, begin, end in runs:
    if not bed:
        continue
    song = story["beds"][bed]
    tune = sound(args.media / song["file"])[int(song.get("from", 0) * RATE):] * 10 ** (song.get("gain", 0) / 20)
    need = int((end - begin + 0.35) * RATE)
    while len(tune) < need:  # the loop meets itself in a short crossfade
        mix = min(RATE // 2, len(tune) // 4)
        again = sound(args.media / song["file"]) * 10 ** (song.get("gain", 0) / 20)
        tune[-mix:] = tune[-mix:] * fade(mix)[::-1] + again[:mix] * fade(mix)
        tune = np.concatenate([tune, again[mix:]])
    tune = tune[:need].copy()
    tune[:RATE // 50] *= fade(RATE // 50)
    tune[-int(0.35 * RATE):] *= fade(int(0.35 * RATE))[::-1]
    where = int(begin * RATE)
    tune = tune[:size - where]
    music[where:where + len(tune)] += tune
step = RATE // 100
loud = np.sqrt((voice[:len(voice) // step * step].reshape(-1, step, 2) ** 2).mean((1, 2)))
talk = np.convolve((loud > 0.01).astype(np.float32), np.ones(30) / 30, "same") > 0.02
gain, now = np.ones(len(talk), np.float32), 1.0
for n, busy in enumerate(talk):
    now += ((story["duck"] if busy else 1.0) - now) * (0.18 if busy else 0.045)
    gain[n] = now
gain = np.interp(np.arange(size), np.arange(len(gain)) * step, gain).astype(np.float32)[:, None]
mixed = (voice * 10 ** (story.get("voice_gain", 0) / 20) + (music + own) * gain)[:int(total * RATE)]
mixed[-RATE // 3:] *= fade(RATE // 3)[::-1]
(work / "mix.f32").write_bytes((mixed * 0.7).astype(np.float32).tobytes())
raw = ["-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", str(work / "mix.f32")]
probe = subprocess.run(["ffmpeg", "-hide_banner", *raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
got = json.loads(probe[probe.rindex("{"):])
norm = "loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:" + ":".join(f"measured_{k}={got[v]}" for k, v in (("I", "input_i"), ("TP", "input_tp"), ("LRA", "input_lra"), ("thresh", "input_thresh"))) + f":offset={got['target_offset']}"
(work / "shots.txt").write_text("".join(f"file 'shot-{n}.mp4'\n" for n in range(len(shots))))
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "shots.txt"), *raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"{norm},aresample=48000",
     "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.4f}", "-movflags", "+faststart", str(args.out)])


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


rows = []
for shot in shots:
    row = []
    for word in shot["words"]:
        row.append(word)
        if word["text"][-1] in ".?!:" or len(" ".join(w["text"] for w in row)) > 38:
            rows.append((shot["clock"] + row[0]["start"], shot["clock"] + row[-1]["end"] + 0.15, " ".join(w["text"] for w in row)))
            row = []
    if row:
        rows.append((shot["clock"] + row[0]["start"], shot["clock"] + row[-1]["end"] + 0.15, " ".join(w["text"] for w in row)))
args.out.with_suffix(".srt").write_text("\n".join(f"{n + 1}\n{stamp(a)} --> {stamp(min(b, rows[n + 1][0]) if n + 1 < len(rows) else b)}\n{t}\n" for n, (a, b, t) in enumerate(rows)), encoding="utf-8")
run(["rm", "-rf", str(work)])
print(f"{args.out}: {total:.1f} s")
