"""Films Blood Browser on a connected Android device or emulator, one recording per scene.

python film.py OUT [SCENE...]   needs adb, and the app installed

Taps what a person would tap, found by its label. Each scene gives OUT/<scene>.mp4, and
OUT/events.json tells at which second of its recording each step happened.
"""

import json
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

APP = "app.bloodbrowser"
OUT = Path(sys.argv[1])
events = {}
scene_name, began = "", 0.0


def adb(*args, **more):
    return subprocess.run(["adb", *args], capture_output=True, timeout=90, **more).stdout


def sh(command):
    return adb("shell", command).decode(errors="replace")


def mark(what):
    events.setdefault(scene_name, []).append([round(time.time() - began, 2), what])
    print(f"{scene_name} {time.time() - began:6.1f} {what}", flush=True)


def shot(name):
    (OUT / f"{scene_name}-{name}.png").write_bytes(adb("exec-out", "screencap", "-p"))


def nodes():
    tree = adb("exec-out", "uiautomator", "dump", "/dev/tty").decode(errors="replace")
    found = []
    for tag in re.findall(r"<node [^>]*>", tree):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", at["bounds"])[:4])
        found.append((at.get("text", ""), at.get("content-desc", ""), at.get("class", ""), (x1 + x2) // 2, (y1 + y2) // 2))
    return found


def find(label, wait=25, kind=None):
    end = time.time() + wait
    while time.time() < end:
        for text, says, cls, x, y in nodes():
            if (kind and cls.endswith(kind)) or (label and re.fullmatch(label, text or says)):
                return x, y
        for text, _, _, x, y in nodes():
            if text == "Wait":  # an emulator's own app that hangs
                tap(x, y)
    return None


def tap(x, y):
    sh(f"input tap {x} {y}")


def press(label, wait=25, then=1.0):
    at = find(label, wait)
    if not at:
        shot("missing")
        print([n[:2] for n in nodes() if n[0] or n[1]])
        raise RuntimeError(f"not on the screen: {label}")
    mark(f"tap {label}")
    tap(*at)
    time.sleep(then)


def type_in(text):
    for part in re.findall(r".{1,6}", text):
        sh("input text '" + part.replace(" ", "%s").replace("'", "'\\''") + "'")


def go(url, then=9):
    mark(f"open {url}")
    sh(f"am start -n {APP}/.MainActivity -a android.intent.action.VIEW -d '{url}'")
    time.sleep(then)
    mark("page")


def fresh():
    """The start page of an app without extensions, scripts or history."""
    sh(f"pm clear {APP}")
    sh(f"pm grant {APP} android.permission.POST_NOTIFICATIONS")
    sh(f"am start -W -n {APP}/.MainActivity")
    time.sleep(6)
    if not find("Add an extension", 40):
        raise RuntimeError("the start page didn't come")


def install(address, label="Add an extension"):
    press(label, then=1.5)
    field = find(None, kind="EditText")
    tap(*field)
    mark("type")
    type_in(address)
    time.sleep(0.6)
    press("Get it", then=0.5)
    if not find("Install this\\?", 60):
        shot("no-offer")
        raise RuntimeError("nothing was offered")
    mark("offer")
    time.sleep(2.5)
    press("Install", then=0.3)
    mark("installed")
    time.sleep(2)


def search():
    install("VeigaPunk/searchxxt")
    shot("ready")
    go(PAGE)
    press("Extensions and scripts")
    press("Search.*", then=5)
    shot("panel")
    time.sleep(2)


def rose():
    install("VeigaPunk/rosebuttonxxt")
    go(PAGE)
    press("Extensions and scripts")
    press("rosebutton.*", then=3)
    shot("panel")
    for i, (x, y) in enumerate(((420, 520), (660, 325), (980, 585), (560, 955))):
        mark(f"pick {x},{y}")
        if i == 3:  # a word is selected first, and then its font is asked for
            sh(f"input swipe {x} {y} {x} {y} 900")
            time.sleep(1.5)
            shot("word")
            mark("ask font")
        tap(x, y)
        time.sleep(4)
        shot(f"pick{i}")
    sh("input swipe 540 2000 540 1300 500")
    time.sleep(2)
    shot("report")


def amazon():
    install("VeigaPunk/amazing-amazon")
    go("https://www.amazon.com/dp/0486284735", 16)
    shot("page")
    time.sleep(8)
    shot("later")


def script():
    go(PAGE)
    press("Extensions and scripts")
    press("Add from a link", then=1.5)
    press("Write a script", then=1.5)
    mark("type")
    type_in("document.body.style.filter = 'hue-rotate(200deg)'")
    mark("typed")
    time.sleep(1)
    press("Continue", then=2)
    shot("offer")
    press("Install", then=2)
    go(PAGE, 7)
    shot("result")


def video():
    go(CLIP, 9)
    press("Menu")
    press("Open in Chromium", then=9)
    mark("chromium")
    shot("page")


def play(name="play"):
    x, y = PLAY
    mark("tap play")
    tap(x, y)
    time.sleep(13)
    shot(f"{name}-playing")
    mark("leave")
    sh("input keyevent 3")
    time.sleep(5)
    shot(f"{name}-home")
    mark("shade")
    sh("cmd statusbar expand-notifications")
    time.sleep(5)
    shot(f"{name}-shade")
    (OUT / f"{name}-session.txt").write_text(sh("dumpsys media_session | grep -A12 bloodbrowser"))
    time.sleep(6)
    (OUT / f"{name}-session-later.txt").write_text(sh("dumpsys media_session | grep -A12 bloodbrowser"))
    sh("cmd statusbar collapse")
    time.sleep(1.5)
    mark("back")
    sh(f"am start -n {APP}/.MainActivity")
    time.sleep(3)
    tap(x, 1050)
    time.sleep(1)
    shot(f"{name}-back")
    time.sleep(3)


def background():
    video()
    play()


def youtube():
    install("https://raw.githubusercontent.com/AdguardTeam/userscripts/47921c64d49d1f7cf2c6d2b2ad7ae64f0ab34d2a/youtubeBackgroundPlay/youtube-background-play.user.js")
    go("https://m.youtube.com/watch?v=aqz-KE-bpKQ", 14)
    shot("page")
    play("youtube")


PAGE = "https://ds4cc.com"
CLIP = "https://commons.m.wikimedia.org/wiki/File:Big_Buck_Bunny_4K.webm"
PLAY = (540, 847)


def film(run):
    global scene_name, began
    scene_name = run.__name__
    try:
        fresh()
    except Exception:
        traceback.print_exc()
    remote = f"/sdcard/{scene_name}.mp4"
    recorder = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "20000000", remote])
    began = time.time()
    time.sleep(1.5)
    try:
        run()
    except Exception:
        traceback.print_exc()
        shot("failed")
    sh("pkill -INT screenrecord")
    recorder.wait(20)
    time.sleep(1.5)
    adb("pull", remote, str(OUT / f"{scene_name}.mp4"))
    (OUT / "events.json").write_text(json.dumps(events, indent=1))


OUT.mkdir(parents=True, exist_ok=True)
SCENES = [search, rose, amazon, script, background, youtube]
for scene in SCENES:
    if not sys.argv[2:] or scene.__name__ in sys.argv[2:]:
        film(scene)
