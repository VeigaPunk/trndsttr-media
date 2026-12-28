"""Cut a recorded take into a showcase: footage, captions, and the pad with its buttons lit.

    python edit.py plan-linux.json TAKE_DIR ART_DIR OUT_DIR [--cut wide] [--still SECONDS]

Everything on the pad and in the action list comes from the take's events.jsonl.
Needs Pillow, NumPy and FFmpeg.
"""

import argparse
import functools
import json
import pathlib
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS, RATE = 30, 48000
BG, TEXT, MUTED, ACCENT, CARD = (11, 11, 13), (244, 244, 242), (154, 154, 147), (77, 124, 255), (28, 30, 38)
FONTS = "/usr/share/fonts/opentype/inter/InterDisplay-%s.otf"
SYMBOL = {"triangle": "△", "circle": "○", "cross": "×", "square": "□", "dpad_up": "D-pad ↑", "dpad_down": "D-pad ↓",
          "dpad_left": "D-pad ←", "dpad_right": "D-pad →", "ps": "PS", "touchpad": "Touchpad"}
STICKS = {"l": (232, 256), "r": (408, 256)}


@functools.cache
def font(size, weight="Bold"):
    return ImageFont.truetype(FONTS % weight, size)


class Take:
    """The pad's state at any moment of a take."""

    def __init__(self, folder, plan):
        self.events = [json.loads(line) for line in open(folder / "events.jsonl")]
        self.video = next(p for p in (folder / "linux.mp4", folder / "windows.mkv") if p.exists())
        self.offset = plan["offset"]
        self.marks = {e["text"]: e["t"] for e in self.events if e["kind"] == "mark"}
        self.end = self.events[-1]["t"]
        self.presses, self.actions, profile, started = [], [], 0, {}
        self.profiles = [(-1.0, 0)]
        for e in self.events:
            if e["kind"] == "down":
                started[e["button"]] = e["t"]
                self.actions.append((e["t"], e["button"], profile))
                if e["button"] == "ps" and len(plan["maps"]) > 1:
                    profile = (profile + 1) % len(plan["maps"])
                    self.profiles.append((e["t"], profile))
            elif e["kind"] == "up":
                self.presses.append((started[e["button"]], e["t"], e["button"]))
        for i, (t, b, p) in enumerate(self.actions):
            held = next(up - down for down, up, name in self.presses if down == t and name == b)
            self.actions[i] = (t, b, p, held)
        for side, name in (("l", "stick_l"), ("r", "stick_r")):
            moves = [e for e in self.events if e["kind"] == "stick" and e["side"] == side]
            last = -9
            for e in moves:
                if (e["x"], e["y"]) != (128, 128) and e["t"] - last > 1.5:
                    self.actions.append((e["t"], name, 0, 0))
                last = e["t"]
        touching = False
        for e in self.events:
            if e["kind"] == "touch" and not touching:
                if not any(a[1] == "touch" and e["t"] - a[0] < 3 for a in self.actions):
                    self.actions.append((e["t"], "touch", 0, 0))
                touching = True
            elif e["kind"] == "untouch":
                touching = False
        self.actions.sort()

    def lit(self, t):
        return tuple(sorted({b for down, up, b in self.presses if down <= t < max(up, down + 0.2)}))

    def stick(self, t, side):
        x = y = 128
        for e in self.events:
            if e["t"] > t:
                break
            if e["kind"] == "stick" and e["side"] == side:
                x, y = e["x"], e["y"]
        return x, y

    def finger(self, t):
        point = None
        for e in self.events:
            if e["t"] > t:
                break
            if e["kind"] == "touch":
                point = (int(e["x"]), int(e["y"]))
            elif e["kind"] == "untouch":
                point = None
        return point

    def profile(self, t):
        return [p for at, p in self.profiles if at <= t][-1]


class Pad:
    def __init__(self, art, kind, bars, width):
        self.bars, self.k = bars, width / 640
        self.size = (width, round(440 * self.k))
        self.art = {p.stem: Image.open(p).convert("RGBA").resize(self.size, Image.LANCZOS) for p in (art / kind).glob("*.png")}

    @functools.lru_cache(512)
    def draw(self, lit, left, right, finger, profile):
        im = Image.new("RGBA", self.size, BG + (255,))
        im.alpha_composite(self.art["base"])
        im.alpha_composite(self.art[self.bars[profile]])
        k = self.k
        for side, (x, y) in (("l", left), ("r", right)):
            on = (x, y) != (128, 128) or side + "3" in lit
            cx, cy = STICKS[side]
            dx, dy = (cx - 320 + (x - 128) / 9) * k, (cy - 220 + (y - 128) / 9) * k
            im.alpha_composite(self.art["stick_on" if on else "stick"].transform(self.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy)))
        for name in lit:
            if name in self.art:
                im.alpha_composite(self.art[name])
        if finger:
            x, y = (232 + finger[0] / 1920 * 176) * k, (112 + finger[1] / 1080 * 92) * k
            r = 11 * k
            ImageDraw.Draw(im).ellipse((x - r, y - r, x + r, y + r), fill=ACCENT, outline=(255, 255, 255), width=2)
        return np.asarray(im.convert("RGB"))


def wrap(text, f, width):
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if f.getlength(trial) > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def name_of(button):
    return {"stick_l": "Left stick", "stick_r": "Right stick", "touch": "Touchpad"}.get(button) or SYMBOL.get(button, button.upper() if len(button) == 2 else button.capitalize())


class Cut:
    def __init__(self, plan, take, art, name):
        self.plan, self.take, self.name = plan, take, name
        self.spec = plan["cuts"][name]
        self.tall = self.spec["shape"] == "vertical"
        self.w, self.h = (1080, 1920) if self.tall else (1920, 1080)
        self.pad = Pad(art, plan["pad"], plan["bars"], 660 if self.tall else 310)
        self.big = Pad(art, plan["pad"], plan["bars"], 760 if self.tall else 700)
        marks = sorted(take.marks.items(), key=lambda m: m[1])
        after = {m: (marks[i + 1][1] if i + 1 < len(marks) else take.end) for i, (m, _) in enumerate(marks)}
        self.segments = []
        for item in self.spec["scenes"]:
            scene, skip, trim = (item + [0, 0])[:3] if isinstance(item, list) else (item, 0, 0)
            self.segments.append((scene, take.marks[scene] + skip, after[scene] - trim))
        self.length = sum(round((b - a) * FPS) for _, a, b in self.segments)
        self.card = round(plan["end_seconds"] * FPS)

    def label(self, action):
        t, button, profile, held = action
        table = {**self.plan["maps"][0], **self.plan["maps"][profile]} if profile else self.plan["maps"][0]
        return table.get(button + "_long" if held > 0.75 and button + "_long" in table else button, "")

    @functools.lru_cache(64)
    def headline(self, scene):
        title, sub = self.plan["scenes"][scene][:2]
        if self.tall:
            im = Image.new("RGB", (1080, 320), BG)
            d = ImageDraw.Draw(im)
            lines = wrap(title, font(66), 980)[:2]
            y = 222 - 76 * (len(lines) - 1)
            d.text((54, y - 46), f"omegaG on {self.plan['os']}", font=font(34, "SemiBold"), fill=ACCENT)
            for i, line in enumerate(lines):
                d.text((54, y + i * 76), line, font=font(66), fill=TEXT)
        else:
            im = Image.new("RGB", (1568, 160), BG)
            d = ImageDraw.Draw(im)
            d.text((0, 20), title, font=font(56), fill=TEXT)
            d.text((0, 94), sub, font=font(33, "Medium"), fill=MUTED)
        return np.asarray(im)

    @functools.lru_cache(256)
    def feed(self, rows, hot):
        """The last actions, newest on top (wide), or only the newest one (vertical)."""
        if self.tall:
            im = Image.new("RGB", (1080, 92), BG)
            if rows:
                d = ImageDraw.Draw(im)
                key, text = rows[0]
                f, g = font(40), font(40, "Medium")
                kw, tw = f.getlength(key) + 44, g.getlength(text)
                x = (1080 - kw - 22 - tw) / 2
                d.rounded_rectangle((x, 14, x + kw, 78), 16, fill=ACCENT if hot else CARD)
                d.text((x + kw / 2, 46), key, font=f, fill=TEXT, anchor="mm")
                d.text((x + kw + 22, 46), text, font=g, fill=TEXT, anchor="lm")
            return np.asarray(im)
        im = Image.new("RGB", (320, 690), BG)
        d = ImageDraw.Draw(im)
        y = 8
        for i, (key, text) in enumerate(rows):
            f, g = font(27), font(25, "Medium")
            lines = wrap(text, g, 262)
            if y + 50 + 31 * len(lines) > 690:
                break
            fresh = i == 0 and hot
            kw = f.getlength(key) + 28
            d.rounded_rectangle((32, y, 32 + kw, y + 42), 11, fill=ACCENT if fresh else CARD)
            d.text((32 + kw / 2, y + 21), key, font=f, fill=TEXT if i == 0 else MUTED, anchor="mm")
            for j, line in enumerate(lines):
                d.text((32, y + 50 + j * 31), line, font=g, fill=TEXT if i == 0 else MUTED)
            y += 50 + 31 * len(lines) + 22
        return np.asarray(im)

    def frame(self, picture, scene, start, t, canvas):
        take = self.take
        done = [a for a in take.actions if start - 0.05 <= a[0] <= t and self.label(a)][::-1]
        rows = tuple((self.plan.get("names", {}).get(a[1]) or name_of(a[1]), self.label(a)) for a in done[: 1 if self.tall else 7])
        hot = bool(done) and t - done[0][0] < 0.5
        pad = self.pad.draw(take.lit(t), take.stick(t, "l"), take.stick(t, "r"), take.finger(t), take.profile(t))
        if self.tall:
            fx, fy = self.plan["scenes"][scene][2]
            x, y = int(fx * (1600 - 1080)), int(fy * (900 - 810))
            canvas[0:320] = self.headline(scene)
            canvas[320:1130] = picture[y : y + 810, x : x + 1080]
            canvas[1146:1238] = self.feed(rows, hot)
            canvas[1244 : 1244 + pad.shape[0], 210 : 210 + pad.shape[1]] = pad
        else:
            canvas[0:900, 320:1920] = picture
            canvas[112:802, 0:320] = self.feed(rows, hot)
            canvas[910:1070, 352:1920] = self.headline(scene)
            canvas[846 : 846 + pad.shape[0], 5 : 5 + pad.shape[1]] = pad
        return canvas

    def blank(self):
        im = Image.new("RGB", (self.w, self.h), BG)
        if not self.tall:
            d = ImageDraw.Draw(im)
            d.text((32, 28), "omegaG", font=font(46), fill=TEXT)
            d.text((32, 80), f"on {self.plan['os']}", font=font(25, "SemiBold"), fill=ACCENT)
        return np.array(im)

    def end_card(self, i):
        order = ["l1", "r1", "triangle", "circle", "cross", "square", "dpad_up", "dpad_right", "dpad_down", "dpad_left", "options", "ps"]
        pad = self.big.draw((order[i // 4 % len(order)],), (128, 128), (128, 128), None, i // 30 % len(self.plan["bars"]))
        im = self.end_text().copy()
        y = 330 if self.tall else 90
        x = (self.w - pad.shape[1]) // 2
        im[y : y + pad.shape[0], x : x + pad.shape[1]] = pad
        return im

    @functools.lru_cache(1)
    def end_text(self):
        im = Image.new("RGB", (self.w, self.h), BG)
        d = ImageDraw.Draw(im)
        title, lines = self.plan["end"]
        y = 930 if self.tall else 640
        d.text((self.w / 2, y), title, font=font(104 if self.tall else 100), fill=TEXT, anchor="mm")
        y += 100
        for i, line in enumerate(lines):
            f = font(42 if self.tall else 40, "SemiBold" if i == len(lines) - 1 else "Medium")
            for part in wrap(line, f, self.w - 120):
                d.text((self.w / 2, y), part, font=f, fill=ACCENT if i == len(lines) - 1 else MUTED, anchor="mm")
                y += 58
            y += 8
        f, y = font(30, "Medium"), self.h - (430 if self.tall else 70)
        for part in wrap(self.plan["note"], f, self.w - 160):
            d.text((self.w / 2, y), part, font=f, fill=MUTED, anchor="mm")
            y += 40
        return np.asarray(im)

    def pictures(self, start, frames):
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, start + self.take.offset):.3f}", "-i", str(self.take.video),
               "-vf", f"fps={FPS},scale=1600:900:flags=lanczos", "-frames:v", str(frames), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1600 * 900 * 3)
        last = None
        for _ in range(frames):
            raw = proc.stdout.read(1600 * 900 * 3)
            last = np.frombuffer(raw, np.uint8).reshape(900, 1600, 3) if len(raw) == 1600 * 900 * 3 else last
            yield last
        proc.stdout.close()
        proc.wait()

    def frames(self):
        canvas = self.blank()
        for scene, a, b in self.segments:
            n = round((b - a) * FPS)
            for i, picture in enumerate(self.pictures(a, n)):
                yield self.frame(picture, scene, self.run_start(scene, a), a + i / FPS, canvas)
        for i in range(self.card):
            yield self.end_card(i)

    def run_start(self, scene, a):
        """Scenes that follow each other without a cut share one action list."""
        for i, (s, start, _) in enumerate(self.segments):
            if s == scene and start == a:
                while i and abs(self.segments[i - 1][2] - self.segments[i][1]) < 0.01:
                    i -= 1
                return self.segments[i][1]

    def clicks(self):
        """Output times of every press."""
        at = 0.0
        for _, a, b in self.segments:
            for t, button, *_ in self.take.actions:
                if a <= t < b:
                    yield at + t - a, button
            at += round((b - a) * FPS) / FPS


def soundtrack(cut, path):
    """A quiet synthesized loop, with one click per press."""
    seconds = (cut.length + cut.card) / FPS
    n = int(seconds * RATE)
    rng = np.random.default_rng(4)
    mix = np.zeros((n + RATE * 3, 2), np.float32)

    def tone(freq, length, attack, release, shape="sine"):
        t = np.arange(int(length * RATE)) / RATE
        w = np.sin(2 * np.pi * freq * t)
        if shape == "soft":
            w = w + 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)
        return (w * np.minimum(1, t / attack) * np.exp(-t / release)).astype(np.float32)

    def put(sound, at, gain, pan=0.0):
        i = int(at * RATE)
        if 0 <= i < n:
            mix[i : i + len(sound), 0] += sound[: len(mix) - i] * gain * (1 - max(0, pan))
            mix[i : i + len(sound), 1] += sound[: len(mix) - i] * gain * (1 + min(0, pan))

    beat = 60 / 112
    chords = [(45, 57, 60, 64, 67), (41, 53, 57, 60, 64), (48, 55, 60, 64, 71), (43, 55, 59, 62, 69)]
    hz = lambda note: 440 * 2 ** ((note - 69) / 12)
    t = np.arange(int(0.3 * RATE)) / RATE
    kick = (np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 34)))) * np.exp(-t * 13)).astype(np.float32)
    hat = (np.diff(rng.standard_normal(int(0.05 * RATE) + 1)) * np.exp(-np.arange(int(0.05 * RATE)) / RATE * 90)).astype(np.float32)
    noise = rng.standard_normal(int(0.16 * RATE)) * np.exp(-np.arange(int(0.16 * RATE)) / RATE * 28)
    snare = np.convolve(noise, [0.25, 0.5, 0.25], "same").astype(np.float32)
    plucks = {m: tone(hz(m + 12), 0.5, 0.004, 0.13, "soft") for c in chords for m in c[1:]}
    basses = {c[0]: tone(hz(c[0] - 12 + 12), 0.42, 0.006, 0.2, "soft") for c in chords}
    pads = {c: sum(tone(hz(m), beat * 4 + 0.6, 0.5, 3.0) for m in c[1:]) for c in chords}
    stop = seconds - cut.card / FPS
    for b in range(int(seconds / beat)):
        at, chord, last = b * beat, chords[b // 4 % 4], b * beat > stop
        if b % 4 == 0:
            put(pads[chord], at, 0.045)
        if last:
            continue
        put(kick, at, 0.5)
        put(basses[chord[0]], at + beat / 2, 0.16)
        if b % 2:
            put(snare, at, 0.09)
        for q in range(4):
            put(hat, at + q * beat / 4, 0.022 if q % 2 else 0.035, 0.3)
            put(plucks[chord[1 + (b * 4 + q * 3) % 4]], at + q * beat / 4, 0.055, (-0.4, 0.4)[q % 2])
    ct = np.arange(int(0.045 * RATE)) / RATE
    click = ((np.sin(2 * np.pi * 1900 * ct) + 0.6 * np.sin(2 * np.pi * 3100 * ct)) * np.exp(-ct * 160)).astype(np.float32)
    for at, button in cut.clicks():
        if not button.startswith(("stick", "touch")):
            put(click, at, 0.2)
    mix = mix[:n]
    fade = int(1.2 * RATE)
    mix[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    mix *= 0.8 / np.abs(mix).max()
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=pathlib.Path)
    ap.add_argument("take", type=pathlib.Path)
    ap.add_argument("art", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--cut", action="append")
    ap.add_argument("--still", type=float, action="append", help="write a PNG at this output second instead of the video")
    opts = ap.parse_args()
    plan = json.loads(opts.plan.read_text())
    take = Take(opts.take, plan)
    opts.out.mkdir(parents=True, exist_ok=True)
    for name in opts.cut or plan["cuts"]:
        cut = Cut(plan, take, opts.art, name)
        stem = opts.out / f"{plan['name']}-{name}"
        if opts.still:
            canvas = cut.blank()
            for second in opts.still:
                left = round(second * FPS)
                image = cut.end_card(max(0, left - cut.length))
                for scene, a, b in cut.segments:
                    n = round((b - a) * FPS)
                    if left < n:
                        t = a + left / FPS
                        image = cut.frame(next(cut.pictures(t, 1)), scene, cut.run_start(scene, a), t, canvas)
                        break
                    left -= n
                Image.fromarray(image).save(f"{stem}-{second:g}.png")
            continue
        sound = stem.with_suffix(".wav")
        soundtrack(cut, sound)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{cut.w}x{cut.h}", "-r", str(FPS), "-i", "-",
             "-i", str(sound), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(RATE), "-c:a", "aac", "-b:a", "192k",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", "-movflags", "+faststart", "-shortest", f"{stem}.mp4"],
            stdin=subprocess.PIPE)
        for image in cut.frames():
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("encoding failed")
        sound.unlink()
        print(f"{stem}.mp4 {(cut.length + cut.card) / FPS:.1f}s")


if __name__ == "__main__":
    main()
