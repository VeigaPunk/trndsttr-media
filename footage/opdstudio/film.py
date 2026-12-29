"""Films OPD Studio on a connected Android device or emulator, one recording per scene.

python film.py OUT   needs adb, the app installed, and the key in OPD_AMR_KEY

Taps what a person would tap, found by its label. Each scene gives OUT/<scene>.mp4, and
OUT/events.json tells at which second of its recording each step happened. The key is typed while
nothing records, and it is never printed or written to a file.
"""

import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

APP = "com.opdapk"
HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
PLAN = json.loads((HERE / "plan.json").read_text())
KEY = os.environ.get("OPD_AMR_KEY", "")
REAL = os.environ.get("OPD_MODE") == "real"
events = {}
scene_name, began, recorder, part, shots = "setup", time.time(), None, 0, 0


def adb(*args, timeout=90):
    return subprocess.run(["adb", *args], capture_output=True, timeout=timeout).stdout


def alive():
    return adb("get-state", timeout=20).strip() == b"device"


def sh(command):
    return adb("shell", command).decode(errors="replace")


def mark(what):
    what = re.sub(r"…\w+", "…", what)  # the end of the key names the account
    events.setdefault(scene_name, []).append([part, round(time.time() - began, 2), what])
    print(f"{scene_name}.{part} {time.time() - began:6.1f} {what}", flush=True)


def nodes():
    tree = adb("exec-out", "uiautomator", "dump", "/dev/tty").decode(errors="replace")
    found = []
    if "<node" not in tree:
        print("no tree:", tree.strip()[:120].replace(KEY or "\0", "[key]"), flush=True)
    for tag in re.findall(r"<node [^>]*>", tree):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        box = list(map(int, re.findall(r"-?\d+", at.get("bounds", ""))[:4]))
        if len(box) == 4:
            found.append({"text": at.get("text", ""), "says": at.get("content-desc", ""), "class": at.get("class", "").split(".")[-1],
                          "box": box, "x": (box[0] + box[2]) // 2, "y": (box[1] + box[3]) // 2,
                          "on": at.get("checked") == "true" or at.get("selected") == "true", "can": at.get("enabled") == "true"})
    return found


def shot(name, tree=True):
    """A picture of the screen and, unless told not to, what is written on it."""
    global shots
    roll()
    seen = nodes() if tree else []
    if any("Open Design key" in n["text"] + n["says"] and "…" in n["text"] + n["says"] for n in seen):
        print(f"no picture of {name}: the screen names the account", flush=True)
        return
    shots += 1
    stem = OUT / "shots" / f"{shots:03d}-{scene_name}-{name}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    stem.with_suffix(".png").write_bytes(adb("exec-out", "screencap", "-p"))
    if tree:
        lines = [f"{n['box']} {n['class']}{' ON' if n['on'] else ''}{'' if n['can'] else ' OFF'} | {n['text']} | {n['says']}"
                 for n in seen if n["text"] or n["says"] or n["class"] == "EditText"]
        stem.with_suffix(".txt").write_text("\n".join(lines))


def find(label, wait=20, kind=None, last=False):
    end = time.time() + wait
    while True:
        seen = nodes()
        hits = [n for n in seen if (kind and n["class"] == kind and (not label or re.fullmatch(label, n["text"] or n["says"])))
                or (not kind and label and (re.fullmatch(label, n["text"]) or re.fullmatch(label, n["says"])))]
        if hits:
            return hits[-1] if last else hits[0]
        for n in seen:
            if n["text"] == "Wait":  # an emulator's own app that hangs
                tap(n["x"], n["y"])
        if time.time() > end:
            return None
        time.sleep(0.4)


def tap(x, y):
    sh(f"input tap {x} {y}")


def press(label, wait=20, then=1.0, kind=None, last=False):
    roll()
    at = find(label, wait, kind, last)
    if not at:
        shot(f"missing-{re.sub(r'[^a-z]+', '-', label.lower())[:30]}")
        raise RuntimeError(f"not on the screen: {label}")
    mark(f"tap {label}")
    tap(at["x"], at["y"])
    time.sleep(then)
    return at


def type_in(text, quiet=False):
    if not quiet:
        mark(f"type {text[:40]}")
    # A few letters at a time: an emulator loses some of a long line sent at once.
    for piece in re.findall(r".{1,7}", text):
        sh("input text '" + piece.replace(" ", "%s").replace("'", "") + "'")
    if not quiet:
        mark("typed")


def swipe(up=900, ms=450, x=1072, y=1500):
    """Moves the page up by so many pixels; a negative number moves it down."""
    sh(f"input swipe {x} {y} {x} {y - up} {ms}")
    time.sleep(0.9)


def back():
    sh("input keyevent 4")
    time.sleep(0.9)


def rec_start():
    global recorder, began, part
    part += 1
    recorder = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", f"/sdcard/{scene_name}-{part}.mp4"])
    began = time.time()
    time.sleep(1.5)


def rec_stop():
    global recorder
    if not recorder:
        return
    sh("pkill -INT screenrecord")
    try:
        recorder.wait(20)
    except subprocess.TimeoutExpired:
        recorder.kill()
    recorder = None
    time.sleep(1.5)
    adb("pull", f"/sdcard/{scene_name}-{part}.mp4", str(OUT / f"{scene_name}-{part}.mp4"), timeout=300)
    sh(f"rm /sdcard/{scene_name}-{part}.mp4")
    (OUT / "events.json").write_text(json.dumps(events, indent=1))


def rec_cut():
    """A recording ends by itself after three minutes, so a long scene is filmed in parts."""
    rec_stop()
    rec_start()


def roll():
    if recorder and time.time() - began > 140:
        rec_cut()


def key():
    """The first screen, the key, and the Studio that opens."""
    find("Use an Open Design key", 60)
    time.sleep(2.5)
    shot("start")
    press("Use an Open Design key", then=2)
    shot("form")
    field = press("", kind="EditText", then=1.2)
    rec_stop()  # the key is typed while nothing records
    type_in(KEY, quiet=True)
    time.sleep(1)
    sh("input keyevent 111")  # hides the keyboard, if one came
    rec_start()
    time.sleep(1)
    shot("typed", tree=not REAL)
    press("Connect", then=1)
    mark("checking")
    if not find("Generate", 60):
        shot("refused", tree=not REAL)
        raise RuntimeError("the key was not accepted")
    mark("studio")
    time.sleep(3)
    shot("studio")


AREA = (440, 1850)  # the part of a page between the tabs and the bar with the button


def reach(label, tries=14, up=600, kind=None):
    """Scrolls the page until the label is where a finger can reach it."""
    for _ in range(tries):
        at = find(label, 1.5, kind)
        if at and AREA[0] < at["y"] < AREA[1]:
            return at
        swipe(-up if at and at["y"] <= AREA[0] else up)
    return None


def top():
    for _ in range(7):
        swipe(-1300, ms=160)


def pick_model(name, look=False):
    at = reach("Change the model|Choose a model")
    if not at:
        raise RuntimeError("no model card")
    mark("tap Change the model")
    tap(at["x"], at["y"])
    time.sleep(2)
    for i in range(16):
        if look:
            shot(f"models-{i}")
        hit = find(re.escape(name) + "(, .*)?", 1)
        if hit and hit["y"] < 2260:
            mark(f"tap {name}")
            tap(hit["x"], hit["y"])
            time.sleep(2)
            return
        sh("input swipe 540 1900 540 1350 450")
        time.sleep(0.8)
    shot("model-missing")
    back()
    raise RuntimeError(f"no such model: {name}")


def shape(says):
    first = reach("1 by 1|Let the model choose the shape")
    for _ in range(5):
        at = find(says, 1)
        if at and at["x"] < 1000:
            mark(f"tap {says}")
            tap(at["x"], at["y"])
            time.sleep(1)
            return
        sh(f"input swipe 900 {first['y']} 350 {first['y']} 350")
        time.sleep(0.8)
    raise RuntimeError(f"no such shape: {says}")


def words():
    return [n["text"] or n["says"] for n in nodes() if n["text"] or n["says"]]


def option(label, choice):
    """Picks a choice under a heading of More options, when the model offers it."""
    if not reach(label, tries=8):
        print(f"no option {label}", flush=True)
        return False
    at = find(choice, 1.5)
    if not at or not AREA[0] < at["y"] < AREA[1] + 40:
        swipe(300)
        at = find(choice, 1.5)
    if not at:
        print(f"no choice {choice} under {label}", flush=True)
        return False
    mark(f"tap {choice}")
    tap(at["x"], at["y"])
    time.sleep(1)
    return True


def open_more():
    """Opens More options unless it is open: closed, its one-line summary sits right under the heading."""
    at = reach("More options")
    if not at:
        return None
    under = [n for n in nodes() if n["text"] and 0 <= n["box"][1] - at["box"][3] < 20 and abs(n["box"][0] - at["box"][0]) < 10]
    if under:
        mark("tap More options")
        tap(at["x"], at["y"])
        time.sleep(1.5)
    return at


def prompt(text):
    top()
    for attempt in range(2):
        clear = find("Clear", 1)
        if clear and clear["y"] < 1200:
            tap(clear["x"], clear["y"])
            time.sleep(1)
        press("", kind="EditText", then=1)
        type_in(text)
        sh("input keyevent 111")
        time.sleep(1.2)
        if any(n["text"] == text for n in nodes()):
            return
        mark("the line came out wrong, typing it again")
    raise RuntimeError("the prompt could not be typed")


def buy(limit):
    """Reads the price sheet, confirms, and films the job until it is done. True when it is."""
    press("Generate (image|video|audio)", then=2.5)
    mark("price: " + " / ".join(words())[:400])
    shot("confirm", tree=False)
    time.sleep(1.5)
    press("Confirm", then=1)
    mark("confirmed")
    started = time.time()
    while time.time() - started < limit:
        seen = words()
        if "Done" in seen and "Back to jobs" in seen:
            mark("done")
            time.sleep(2.5)
            shot("done", tree=False)
            return True
        if any(w in ("Failed", "Error", "Cancelled", "Canceled", "Refused", "Timed out") for w in seen):
            mark("stopped: " + " / ".join(seen)[:300])
            shot("stopped")
            return False
        roll()
        time.sleep(3)
    mark("still running")
    shot("late")
    return False


def play(seconds):
    at = find("Play", 3)
    if at:
        mark("tap Play")
        tap(at["x"], at["y"])
    else:  # a video shows its own controls on a tap
        mark("tap the clip")
        tap(540, 1100)
    time.sleep(seconds)
    mark("played")


def form(kind):
    """Back on the Generate form, at its top, with the kind chosen."""
    if find("Back to jobs", 1):
        press("Back to jobs", then=1.5)
    press("Generate", then=2)
    top()
    press(kind, then=1.5)


def length(seconds, low, high):
    """Moves the Length slider to a number of seconds by tapping along it. Returns what it shows."""
    bar = reach("Length", kind=None)
    track = next((n for n in nodes() if n["says"] == "Length"), None)
    if not track or not AREA[0] < track["y"] < AREA[1]:
        swipe(300)
        track = next((n for n in nodes() if n["says"] == "Length"), None)
    if not track:
        return None
    step = (track["box"][2] - track["box"][0] - 52) / (high - low)
    x, got = track["box"][0] + 26 + (seconds - low) * step, None
    for _ in range(7):
        tap(int(x), track["y"])
        time.sleep(1)
        shown = next((re.match(r"(\d+) seconds?", n["text"]) for n in nodes() if re.match(r"\d+ seconds?", n["text"])), None)
        got = int(shown.group(1)) if shown else None
        mark(f"length {got}")
        if got is None or got == seconds:
            break
        x += (seconds - got) * step
    return got


def seconds_shown():
    """The clip length the form shows, read again after the page was moved about."""
    if not reach("Length"):
        return None
    for n in nodes():
        shown = re.fullmatch(r"(\d+) seconds?", n["text"])
        if shown:
            return int(shown.group(1))
    return None


def picture():
    """A prompt, a shape, a model, the price, and the picture."""
    form("Image")
    time.sleep(1.5)
    prompt("A tiny glowing paper lantern boat on a rain-slick neon canal at night, cinematic")
    pick_model("Nano Banana 3")
    shape("9 by 16")
    shot("form")
    time.sleep(1)
    buy(240)
    time.sleep(4)
    # Where it came from, and the note that it is AI-generated.
    for _ in range(2):
        sh("input swipe 1072 1750 1072 900 1300")
        time.sleep(1.5)
    time.sleep(3)
    shot("provenance", tree=False)


def seedance():
    """The picture becomes the first frame of a clip made with Seedance 2.6 Flash."""
    form("Video")
    pick_model("Seedance 2.6 Flash")
    prompt("The paper boat drifts forward, the lantern flickers, neon reflections ripple, rain falls")
    choose = reach("Choose")
    mark("tap Choose")
    tap(choose["x"], choose["y"])
    time.sleep(2.5)
    tile = find("amr-.*", 5)
    mark("tap the picture")
    tap(tile["x"], tile["y"])
    time.sleep(1.5)
    press("Done", then=2)
    shot("with-picture")
    if open_more():
        option("Resolution", "720p")
    shot("options")
    if seconds_shown() != 5:
        raise RuntimeError("the clip is not 5 seconds long")
    top()
    time.sleep(1)
    buy(720)
    play(10)
    shot("played", tree=False)


def kling():
    """The same boat from words alone, with Kling 4.5 Preview."""
    form("Video")
    pick_model("Kling 4.5 Preview")
    gone = reach("Remove .*", tries=4)
    if gone:
        mark("tap Remove")
        tap(gone["x"], gone["y"])
        time.sleep(1)
    prompt("A glowing paper lantern boat sails down a flooded neon street at night, cinematic, rain")
    got = length(5, 3, 45)
    open_more()
    sharp = got is not None and got <= 6  # a long clip is only bought small
    option("Resolution", "1080p" if sharp else "480p")
    ratio = reach("Ratio", tries=8)
    if ratio:
        tap(ratio["x"], ratio["y"])
        time.sleep(1.5)
        tall = find("9:16", 2)
        if tall:
            mark("tap 9:16")
            tap(tall["x"], tall["y"])
            time.sleep(1)
        else:
            back()
    shot("options")
    again = seconds_shown()
    if again != got or got is None or got > (6 if sharp else 12):
        raise RuntimeError(f"the clip would be {again} seconds long")
    top()
    time.sleep(1)
    buy(900)
    play(10)
    shot("played", tree=False)


def music():
    """A soundtrack with ElevenLabs Music V2."""
    form("Audio")
    pick_model("ElevenLabs Music V2")
    prompt("Dreamy synthwave, slow pulse, warm analog pads, night city, instrumental")
    if open_more():
        field = reach("Length \\(milliseconds\\)", tries=6)
        if field:
            mark("tap Length")
            tap(field["x"], field["y"])
            time.sleep(1)
            sh("input keyevent 123 " + "67 " * 12)  # to the end, then rub out what is there
            sh("input text 30000")
            sh("input keyevent 111")
            time.sleep(1.2)
    shot("options")
    top()
    time.sleep(1)
    buy(420)
    play(12)
    shot("played", tree=False)


def library():
    """Everything that was made, kept on the phone and marked as AI-generated."""
    if find("Back to jobs", 1):
        press("Back to jobs", then=3)
    shot("jobs")
    press("History", then=3.5)
    shot("history")
    press("Library", then=4)
    shot("library")
    for kind in ("Videos", "Audio", "Images", "All"):
        press(kind, then=2.5)
    shot("filtered")
    time.sleep(2)


SCENES = {f.__name__: f for f in (key, picture, seedance, kling, music, library)}


def tidy():
    """Leaves a sheet that a failed scene left open."""
    for _ in range(2):
        if find("Close sheet|Drag handle", 1):
            back()


def film(run):
    global scene_name, part
    scene_name, part = run.__name__, 0
    rec_start()
    try:
        run()
    except Exception:
        traceback.print_exc()
        try:
            shot("failed", tree=not (REAL and scene_name == "key"))
            tidy()
        except Exception:
            traceback.print_exc()
    rec_stop()


OUT.mkdir(parents=True, exist_ok=True)
sh(f"pm clear {APP}")
sh(f"pm grant {APP} android.permission.POST_NOTIFICATIONS")
sh(f"am start -W -n {APP}/.MainActivity")
for name in PLAN["scenes"]:
    if not alive():
        print("the device is gone", flush=True)
        break
    film(SCENES[name])
(OUT / "events.json").write_text(json.dumps(events, indent=1))
