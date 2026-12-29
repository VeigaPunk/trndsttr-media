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


def swipe(up=900, ms=450, x=540, y=1500):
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


def explore():
    """Not for a video: writes down every form, so the scenes below can be written."""
    for kind in ("Image", "Video", "Audio"):
        press(kind, then=2)
        shot(f"{kind}-top")
        change = find("Change the model|Choose a model|Change|Choose", 5)
        if change:
            tap(change["x"], change["y"])
            time.sleep(2)
            for i in range(5):
                shot(f"{kind}-models-{i}")
                swipe(700, y=1900)
            back()
        for i in range(4):
            swipe(1000)
            shot(f"{kind}-page-{i}")
        more = find("More options", 3)
        if more:
            tap(more["x"], more["y"])
            time.sleep(1.5)
            for i in range(4):
                shot(f"{kind}-more-{i}")
                swipe(1000)
        for _ in range(8):
            swipe(-1200, ms=200)
    press("Image", then=1.5)
    press("", kind="EditText", then=1)
    type_in("A paper boat on a neon canal at night")
    sh("input keyevent 111")
    time.sleep(1)
    shot("prompt")
    press("Generate image", then=2)
    shot("confirm")
    if REAL:  # a rehearsal buys nothing
        press("Dismiss", then=1)
    else:
        press("Confirm", then=0.5)
        for i in range(6):
            shot(f"after-{i}")
            time.sleep(2.5)
    press("Jobs", then=2)
    shot("jobs")
    press("History", then=2)
    shot("history")
    press("Library", then=3)
    shot("library")
    card = find(".*\\.(png|jpg|jpeg|mp4)", 5)
    if card:
        tap(card["x"], card["y"] - 200)
        time.sleep(3)
        for i in range(4):
            shot(f"asset-{i}")
            swipe(1000)
        share = find("Share or download|Share.*", 3)
        if share:
            tap(share["x"], share["y"])
            time.sleep(2)
            shot("share")
            back()
        back()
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
