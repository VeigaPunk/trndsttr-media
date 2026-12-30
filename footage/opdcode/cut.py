"""Cut the video of a game made in OPD Code: full-frame gameplay, the app at work, captions, voice and game sound.

python cut.py STORY.json LANG FRAME OUT.mp4 --voice DIR --take DIR --plays DIR --music WAV [--fonts DIR] [--draft]

FRAME is tall (1080x1920) or wide (1920x1080). STORY.json holds, for each language, the shots in order. A shot has a
`name` (its voice is DIR/LANG/<name>.mp3, with word timings in <name>.json), what it says, and what it shows:

  {"play": "hero", "from": 12}                          gameplay, PLAYS/LANG-hero-FRAME.mp4, at its own speed
  {"play": "old", "from": 4, "wipe": "hero", "at": 9}   the same frame, wiped from one version of the game to another
  {"card": "cost", "from": ["tokens"]}                  a drawn card, PLAYS/LANG-cost-FRAME.mp4, going on after a shot
  {"app": "art-1", "from": ["tap Send", -1], "to": ["building", 4], "focus": 0.6}
                                                        the phone; `from` and `to` are seconds, or a mark of the take

`share` weighs the pieces of a shot against each other. The voice sets how long a shot is, and phone footage is sped up
to fit, which the picture says. Gameplay brings its own effects from PLAYS/LANG-<play>-FRAME.wav, or PLAYS/LANG-<play>.wav for both frames.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

FPS, LEAD, TAIL = 60, 0.08, 0.22
FRAMES = {"tall": (1080, 1920), "wide": (1920, 1080)}
FASTER = {"pt": "{}× mais rápido", "en": "{}× faster"}


def run(*command):
    subprocess.run([str(c) for c in command], check=True)


def length(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout.strip())


def loudness(path):
    said = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", said)[-1])


class Cut:
    def __init__(self, args):
        self.a, self.w, self.h = args, *FRAMES[args.frame]
        self.tall = args.frame == "tall"
        self.story = json.loads(args.story.read_text())[args.lang]
        self.marks = json.loads((args.take / "events.json").read_text())
        self.work = args.out.parent / f".{args.out.stem}"
        self.work.mkdir(parents=True, exist_ok=True)
        self.lines, self.sounds, self.count, self.spans = [], [], 0, {}

    # ---- pictures
    def at(self, clip, point):
        if not isinstance(point, list):
            return point if point >= 0 else length(self.a.take / f"{clip}.mp4") + point
        pattern, after, which = (*point, 0, 0)[:3]
        hits = [t for t, what in self.marks[clip] if re.search(pattern, what)]
        if not hits:
            raise SystemExit(f"{clip}: no mark matches {pattern!r}")
        return hits[which] + after

    def encode(self, seconds, *inputs, graph):
        self.count += 1
        made = self.work / f"{self.count:03d}.mp4"
        run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-frames:v", round(seconds * FPS),
            "-r", FPS, "-c:v", "libx264", "-crf", 24 if self.a.draft else 13, "-preset", "ultrafast" if self.a.draft else "veryfast",
            "-pix_fmt", "yuv420p", "-video_track_timescale", 60000, made)
        return made

    def fill(self, label=""):
        return (f"fps={FPS},scale={self.w}:{self.h}:force_original_aspect_ratio=increase:flags=lanczos,crop={self.w}:{self.h},"
                f"setsar=1,format=yuv420p{label}")

    def plays(self, name):
        return self.a.plays / f"{self.a.lang}-{name}-{self.a.frame}.mp4"

    def piece(self, piece, seconds, start):
        """One piece as a file of exactly `seconds`, and its sound."""
        dim = "gblur=sigma=5,eq=brightness=-0.26:saturation=0.85," if piece.get("dim") else ""
        hold = f"tpad=stop_mode=clone:stop_duration={seconds:.3f}"
        if "app" in piece:
            return self.phone(piece, seconds, start)
        name, begin = piece.get("play") or piece["card"], piece.get("from", 0)
        if isinstance(begin, list):  # a card that goes on from the shots named
            begin = sum(self.spans[shot] for shot in begin)
        source = self.plays(name)
        sound = source.with_suffix(".wav")  # the player's run can differ between the frames, and its sounds with it
        if not sound.exists():
            sound = self.a.plays / f"{self.a.lang}-{name}.wav"
        if sound.exists() and not piece.get("mute"):
            self.sounds.append((sound, begin, seconds, start, piece.get("gain", 0)))
        if "wipe" in piece:
            when = piece.get("share_old", 0.45) * seconds
            return self.encode(seconds, "-ss", begin, "-i", source, "-ss", piece.get("at", 0), "-i", self.plays(piece["wipe"]), graph=(
                f"[0:v]{self.fill()},{hold},trim=duration={when + 0.5:.3f},settb=1/{FPS},setpts=N[a];[1:v]{self.fill()},{hold},settb=1/{FPS},setpts=N[b];"
                f"[a][b]xfade=transition=wiperight:duration=0.5:offset={when:.3f}[v]"))
        return self.encode(seconds, "-ss", begin, "-i", source, graph=f"[0:v]{self.fill()},{dim}{hold}[v]")

    def phone(self, piece, seconds, start):
        clip = piece["app"]
        path = self.a.take / f"{clip}.mp4"
        begin, end = max(self.at(clip, piece["from"]), 0), min(self.at(clip, piece["to"]), length(path) - 0.05)
        if end - begin < 0.2:
            raise SystemExit(f"{clip}: only {end - begin:.1f} s between {piece['from']} and {piece['to']}")
        speed, focus = (end - begin) / seconds, piece.get("focus", 0)
        # Without the status bar on top and the home bar at the bottom: 1080x2230 of 1080x2400.
        w, h = (1080, 1500) if self.tall else (1080, 1440)
        top = 84 + round((2230 - h) * focus)
        pw, ph = (1080, 1500) if self.tall else (750, 1000)
        x, y = (0, 420) if self.tall else (1000, 40)
        back = self.plays("hero")
        shape = f"[2:v]format=gray,scale={pw}:{ph}[m];"
        graph = (f"[0:v]fps={FPS},scale={self.w // 8}:{self.h // 8}:force_original_aspect_ratio=increase,crop={self.w // 8}:{self.h // 8},"
                 f"gblur=sigma=9,scale={self.w}:{self.h}:flags=bicubic,eq=brightness=-0.14:saturation=1.1,setsar=1[b];"
                 f"[1:v]setpts=(PTS-STARTPTS)/{speed:.6f},fps={FPS},crop={w}:{h}:0:{top},scale={pw}:{ph}:flags=lanczos,setsar=1,"
                 f"tpad=stop_mode=clone:stop_duration=4,format=yuva420p[p];{shape}[p][m]alphamerge[c];"
                 f"[b][c]overlay={x}:{y}:format=auto,format=yuv420p[v]")
        if speed >= 1.6:
            tag = FASTER[self.a.lang].format(round(speed) if speed >= 3 else f"{speed:.1f}".replace(".", "," if self.a.lang == "pt" else "."))
            self.say(start, start + seconds, "Speed", tag, (self.w // 2, 1846) if self.tall else (x + pw // 2, 1004))
        return self.encode(seconds, "-stream_loop", -1, "-ss", 8, "-i", back, "-ss", f"{begin:.2f}", "-t", f"{end - begin:.2f}", "-i", path,
                           "-loop", 1, "-i", self.mask(pw, ph), graph=graph)

    def mask(self, w, h):
        path = self.work / f"mask-{w}x{h}.png"
        if not path.exists():
            from PIL import Image, ImageDraw
            image = Image.new("L", (w * 2, h * 2), 0)
            ImageDraw.Draw(image).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1 + (120 if self.tall else 0)), 72, fill=255)
            image.resize((w, h), Image.LANCZOS).save(path)
        return path

    # ---- words
    def say(self, start, end, style, text, spot=None, extra=""):
        def stamp(t):
            cs = max(round(t * 100), 0)
            return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"
        put = f"{{\\pos({spot[0]},{spot[1]}){extra}}}" if spot or extra else ""
        self.lines.append(f"Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{put}{text}")

    def captions(self, shot, words, start, app, room):
        """A few words at a time, the one being said in the accent colour. They are gone when the layout changes, at `room`."""
        wide_app = app == "app" and not self.tall
        limit, rows = (19, 2) if self.tall else (17, 3) if wide_app else (40, 1)
        def lines_of(group):
            made = [[]]
            for w in group:
                if made[-1] and len(" ".join(x["text"] for x in [*made[-1], w])) > limit:
                    made.append([])
                made[-1].append(w)
            return made

        groups, row = [], []
        for word in words:
            text = " ".join(w["text"] for w in [*row, word])
            if row and (len(lines_of([*row, word])) > rows or row[-1]["text"][-1] in ".?!:…" or (row[-1]["text"][-1] == "," and len(text) > limit)):
                groups.append(row)
                row = []
            row.append(word)
        groups.append(row)
        for before, last in zip(groups, groups[1:]):  # no caption of one short word left over from the one before
            while len(" ".join(w["text"] for w in last)) < 9 and len(before) > 2 and before[-1]["text"][-1] not in ".,?!:…":
                last.insert(0, before.pop())
        spot = (self.w // 2, 300 if app else 530) if self.tall else (500, 540) if wide_app else (self.w // 2, 1000)
        for index, group in enumerate(groups):
            until = groups[index + 1][0]["start"] if index + 1 < len(groups) else min(group[-1]["end"] + 0.25, room)
            for n, word in enumerate(group):
                begin, stop = word["start"], group[n + 1]["start"] if n + 1 < len(group) else until
                if n == 0 and index == 0:
                    begin = max(begin - 0.05, 0)
                said = "\\N".join(" ".join("{\\c&H%s&}%s{\\c&HFFFFFF&}" % (self.accent, w["text"]) if w is word else w["text"] for w in line) for line in lines_of(group))
                pop = "\\fscx104\\fscy104\\t(0,90,\\fscx100\\fscy100)" if n == 0 else ""
                self.say(start + begin, start + stop, "WideApp" if wide_app else "Words", said, spot, pop)

    def ass(self, path):
        size, side, tag = (74, 58, 40) if self.tall else (66, 92, 34)
        style = ("Style: {},{},{},&H00FFFFFF,&H00FFFFFF,{},{},{},0,0,0,100,100,{},0,{},{},{},{},40,40,40,1").format
        path.write_text("\n".join([
            "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {self.w}", f"PlayResY: {self.h}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
            "[V4+ Styles]",
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
            style("Words", "Archivo SemiExpanded ExtraBold", size, "&H00140A0A", "&H80000000", 0, 0, 1, 7, 2, 5 if self.tall else 2),
            style("WideApp", "Archivo SemiExpanded ExtraBold", side, "&H00140A0A", "&H80000000", 0, 0, 1, 7, 2, 5),
            style("Step", "Archivo ExtraBold", tag + 6, "&H00201612", "&H00201612", 0, 0, 3, 14, 0, 5),
            style("Speed", "Archivo ExtraBold", 34 if self.tall else 28, "&H50201612", "&H50201612", 0, 0, 3, 10, 0, 5),
            style("Big", "Archivo SemiExpanded ExtraBold", 108 if self.tall else 120, "&H00140A0A", "&H80000000", 0, -1, 1, 8, 3, 5),
            style("Small", "Archivo ExtraBold", 54 if self.tall else 52, "&H00140A0A", "&H80000000", 0, 0, 1, 6, 2, 5), "",
            "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text", *self.lines]) + "\n", encoding="utf-8")

    @staticmethod
    def joined(spans):
        """Neighbouring pieces with the same layout as one, so that a caption does not break at a plain cut."""
        out = []
        for a, b, app in spans:
            if out and out[-1][2] == app:
                out[-1] = (out[-1][0], b, app)
            else:
                out.append((a, b, app))
        return out

    # ---- the whole
    def build(self):
        self.accent = self.story.get("accent", "2FD1FF")  # blue, green, red
        clock, files, voices, subtitles = 0.0, [], [], []
        for shot in self.story["shots"]:
            if self.a.frame not in shot.get("frames", ["tall", "wide"]):
                continue
            voice = self.a.voice / self.a.lang / f"{shot['name']}.mp3"
            spoken = length(voice)
            seconds = round((LEAD + spoken + TAIL + shot.get("more", 0)) * FPS) / FPS
            words = [dict(w) for w in json.loads(voice.with_suffix(".json").read_text())["words"] if w.get("type", "word") == "word"]
            for w in words:
                for old, new in self.story.get("spell", {}).items():
                    w["text"] = re.sub(old, new, w["text"])
            words = [w for w in words if w["text"]]
            self.spans[shot["name"]] = seconds
            show = shot["show"] if isinstance(shot["show"], list) else shot["show"][self.a.frame]
            weight, begun, inner = sum(p.get("share", 1) for p in show), clock, 0.0
            spans = []
            for n, piece in enumerate(show):
                part = round(seconds * piece.get("share", 1) / weight * FPS) / FPS if n + 1 < len(show) else seconds - inner
                files.append(self.piece(piece, part, begun + inner))
                spans.append((inner, inner + part, "app" if "app" in piece else "card" if "card" in piece else ""))
                step = piece.get("step", shot.get("step"))
                if step:
                    app = "app" in piece and not self.tall
                    self.say(begun + inner, begun + inner + part, "Step", step, (self.w // 2, 168 if "app" in piece else 668) if self.tall else (500, 300) if app else (1660, 900))
                inner += part
            if shot.get("captions", True):
                # A caption sits where the piece under it leaves room, so words are split by piece.
                for a, b, app in self.joined(spans):
                    mine = [w for w in words if a <= w["start"] + LEAD < b]
                    if mine:
                        self.captions(shot, mine, begun + LEAD, app, b - LEAD)
            for text, style, spot in shot.get("text", {}).get(self.a.frame, []):
                self.say(begun + 0.1, begun + seconds, style, text, spot, "\\fad(180,0)")
            voices.append((voice, begun + LEAD))
            row = []
            for w in words:  # the .srt: a sentence or a clause at a time
                row.append(w)
                if w is words[-1] or w["text"][-1] in ".?!:" or len(" ".join(x["text"] for x in row)) > 38 or (w["text"][-1] == "," and len(" ".join(x["text"] for x in row)) > 24):
                    subtitles.append((begun + LEAD + row[0]["start"], begun + LEAD + w["end"] + 0.1, " ".join(x["text"] for x in row)))
                    row = []
            clock += seconds
        self.render(files, voices, clock)
        self.srt(subtitles)
        print(f"{self.a.out.name}: {clock:.1f} s, {len(files)} pieces")

    def srt(self, rows):
        def stamp(t):
            ms = round(t * 1000)
            return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
        rows = [(a, min(b, rows[n + 1][0]) if n + 1 < len(rows) else b, text) for n, (a, b, text) in enumerate(rows)]
        self.a.out.with_suffix(".srt").write_text("\n".join(f"{n + 1}\n{stamp(a)} --> {stamp(b)}\n{text}\n" for n, (a, b, text) in enumerate(rows)), encoding="utf-8")

    def render(self, files, voices, total):
        words, listed = self.work / "words.ass", self.work / "files.txt"
        self.ass(words)
        listed.write_text("".join(f"file '{path.resolve()}'\n" for path in files))
        # Every sound is brought to a loudness of its own first; the voice then holds the other two down while it speaks.
        level = {path: target - loudness(path) for path, target in [(self.a.music, -21 + self.a.music_gain), *((v, -16) for v, _ in voices), *((s[0], -21 + self.a.fx_gain) for s in self.sounds)]}
        inputs, chains = ["-f", "concat", "-safe", 0, "-i", listed, "-stream_loop", -1, "-i", self.a.music], []
        for path, start in voices:
            inputs += ["-i", path]
        for path, begin, seconds, start, _ in self.sounds:
            inputs += ["-ss", f"{begin:.3f}", "-t", f"{seconds:.3f}", "-i", path]
        n = 2
        for path, start in voices:
            chains.append(f"[{n}:a]aresample=48000,volume={level[path]:.2f}dB,aformat=channel_layouts=stereo,adelay={round(start * 1000)}:all=1[v{n}]")
            n += 1
        chains.append("".join(f"[v{i}]" for i in range(2, n)) + f"amix=inputs={n - 2}:normalize=0,apad,atrim=duration={total:.3f},asplit=3[voice][key1][key2]")
        first = n
        for path, _, seconds, start, gain in self.sounds:
            chains.append(f"[{n}:a]aresample=48000,volume={gain + level[path]:.2f}dB,afade=t=in:d=0.04,afade=t=out:st={max(seconds - 0.12, 0):.3f}:d=0.12,adelay={round(start * 1000)}:all=1[v{n}]")
            n += 1
        chains.append("".join(f"[v{i}]" for i in range(first, n)) + f"amix=inputs={n - first}:normalize=0,apad,atrim=duration={total:.3f}[fx]"
                      if n > first else f"anullsrc=r=48000:cl=stereo,atrim=duration={total:.3f}[fx]")
        chains += [f"[1:a]aresample=48000,volume={level[self.a.music]:.2f}dB,atrim=duration={total:.3f},afade=t=out:st={total - 1.2:.3f}:d=1.2[song]",
                   "[song][key1]sidechaincompress=threshold=0.03:ratio=3:attack=15:release=350[low]",
                   "[fx][key2]sidechaincompress=threshold=0.05:ratio=2:attack=10:release=250[fxlow]",
                   "[voice][low][fxlow]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
                   f"[0:v]ass={words}{':fontsdir=' + str(self.a.fonts) if self.a.fonts else ''},format=yuv420p[v]"]
        run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
            "-c:v", "libx264", "-crf", 27 if self.a.draft else 19, "-preset", "ultrafast" if self.a.draft else "medium", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", self.a.out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("story", type=Path)
    parser.add_argument("lang")
    parser.add_argument("frame", choices=FRAMES)
    parser.add_argument("out", type=Path)
    for name in ("voice", "take", "plays", "music"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--fonts", type=Path)
    parser.add_argument("--music-gain", type=float, default=0)
    parser.add_argument("--fx-gain", type=float, default=0)
    parser.add_argument("--draft", action="store_true", help="quick and rough")
    Cut(parser.parse_args()).build()
