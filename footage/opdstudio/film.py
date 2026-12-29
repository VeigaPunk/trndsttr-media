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
    shots += 1
    stem = OUT / "shots" / f"{shots:03d}-{scene_name}-{name}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    stem.with_suffix(".png").write_bytes(adb("exec-out", "screencap", "-p"))
    if tree:
        lines = [f"{n['box']} {n['class']}{' ON' if n['on'] else ''}{'' if n['can'] else ' OFF'} | {n['text']} | {n['says']}"
                 for n in nodes() if n["text"] or n["says"] or n["class"] == "EditText"]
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
    for piece in re.findall(r".{1,7}", text):
        sh("input text '" + piece.replace(" ", "%s").replace("'", "") + "'")
    if not quiet:
        mark("typed")


def swipe(up=900, ms=450, x=1062, y=1500):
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
    for i in range(6):
        time.sleep(2)
        print("alive" if alive() else "gone", round(time.time() - began, 1), flush=True)
        shot(f"after-connect-{i}", tree=False)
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


def pages(name, count=4):
    for i in range(count):
        shot(f"{name}-{i}")
        swipe(850)
    top()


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
    first = reach("1 by 1")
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


def more(name):
    at = reach("More options")
    if at:
        tap(at["x"], at["y"])
        time.sleep(1.5)
        swipe(500)
        pages(name, 5)


def quote(name):
    """Opens the price sheet and leaves it without buying."""
    press("Generate (image|video|audio)", then=2.5)
    shot(f"{name}-confirm")
    swipe(500, x=540, y=1900)
    shot(f"{name}-confirm-more")
    press("Dismiss", then=1.5)


def stage(run):
    try:
        run()
    except Exception:
        traceback.print_exc()
        shot(f"{run.__name__}-failed")
        for _ in range(2):
            if find("Close sheet|Dismiss|Done", 1):
                back()


def explore():
    """Not for a video: makes one cheap picture and writes down every screen on the way."""

    def picture():
        press("Image", then=1.5)
        press("", kind="EditText", then=1)
        type_in("A tiny glowing paper lantern boat drifting down a rain-slick neon canal at night, cinematic")
        sh("input keyevent 111")
        time.sleep(1)
        shape("9 by 16")
        shot("shape")
        pick_model("Nano Banana 3", look=True)
        pages("picture-form", 3)
        more("picture-more")
        press("Generate image", then=2.5)
        shot("picture-confirm")
        press("Confirm", then=0.5)
        for i, wait in enumerate((1, 3, 5, 8, 10, 15, 20, 30)):
            shot(f"picture-after-{i}")
            time.sleep(wait)
        shot("picture-settled")
        pages("picture-settled-page", 3)

    def job():
        press("Jobs", then=2)
        shot("jobs")
        head = find("Finished recently|Running now", 3)
        rows = [n for n in nodes() if n["text"] and head and n["y"] > head["y"] + 40 and n["y"] < 2150]
        tap(rows[0]["x"], rows[0]["y"])
        time.sleep(3)
        for i in range(5):
            shot(f"job-{i}")
            swipe(850)
        at = reach("Use as a reference", up=-600) or reach("Use as a reference")
        tap(at["x"], at["y"])
        time.sleep(2.5)
        shot("referenced")

    def seedance():
        if not find("Generate (image|video|audio)", 1):
            press("Back to jobs", wait=2, then=1.5) if find("Back to jobs", 1) else None
            press("Generate", then=2)
        top()
        press("Video", then=2)
        shot("video-top")
        pages("video-referenced", 3)
        pick_model("Seedance 2.6 Flash", look=True)
        pages("seedance-form", 4)
        more("seedance-more")
        quote("seedance")

    def kling():
        top()
        pick_model("Kling 4.5 Preview")
        pages("kling-form", 5)
        quote("kling")

    def music():
        top()
        press("Audio", then=2)
        pick_model("ElevenLabs Music V2", look=True)
        pages("music-form", 4)
        more("music-more")
        top()
        press("", kind="EditText", then=1)
        type_in("Dreamy synthwave, slow pulse, warm analog pads, night city rain")
        sh("input keyevent 111")
        time.sleep(1)
        quote("music")

    def library():
        press("Library", then=3)
        shot("library")
        cards = [n for n in nodes() if 500 < n["y"] < 2100 and (n["text"] or n["says"])]
        tap(cards[0]["x"], cards[0]["y"])
        time.sleep(3)
        for i in range(5):
            shot(f"asset-{i}")
            swipe(850)
        share = reach("Share or download", up=-600) or reach("Share or download")
        tap(share["x"], share["y"])
        time.sleep(2.5)
        shot("share")
        ok = find("Acknowledge|Continue|Share|OK", 2)
        if ok:
            tap(ok["x"], ok["y"])
            time.sleep(3)
            shot("share-next")
        back()
        back()

    for run in (picture, job, seedance, kling, music, library):
        stage(run)
        rec_cut()
    # Settings is left out: it names the account by the end of its key.


SCENES = {f.__name__: f for f in (key, explore)}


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
