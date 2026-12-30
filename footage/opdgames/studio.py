"""Films OPD Studio making the ads of the games.   python studio.py OUT PLAN SCENE...

Needs the app installed on a phone with adb and the key in OPD_AMR_KEY. PLAN names each generation: its kind, model,
prompt, reference pictures and the most it may cost. Nothing is bought when the price on the sheet is above that.
Scenes: key, add:NAME (a file of the phone's Downloads goes into the library), make:NAME (NOWAIT=1 leaves it to the app), watch:KIND, library.
Gives OUT/<scene>-<part>.mp4 and OUT/events.json. The key is entered while nothing records.
"""
import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

import uiautomator2 as u2

OUT, PLAN = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
KEY = os.environ["OPD_AMR_KEY"]
FORM = (330, 1880)  # between the tabs and the bar with the button
scene, part, began, recorder, shots = "setup", 0, time.time(), None, 0
OUT.mkdir(parents=True, exist_ok=True)
log = OUT / "events.json"
events = json.loads(log.read_text()) if log.exists() else {}
d = u2.connect()
d.jsonrpc.setConfigurator({"waitForIdleTimeout": 0, "waitForSelectorTimeout": 0, "actionAcknowledgmentTimeout": 100, "scrollAcknowledgmentTimeout": 200})


def sh(command):
    return subprocess.run(["adb", "shell", command], capture_output=True, timeout=90).stdout.decode(errors="replace")


def mark(what):
    what = re.sub(r"…\w+", "…", what).replace(KEY, "[key]")
    if recorder:
        events.setdefault(f"{scene}-{part}", []).append([round(time.time() - began, 2), what])
        log.write_text(json.dumps(events, indent=1, ensure_ascii=False))
    print(f"{scene}-{part} {time.time() - began:6.1f} {what}", flush=True)


def rec():
    global recorder, part, began
    stop()
    part += 1
    recorder = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", "175", f"/sdcard/{scene}-{part}.mp4"])
    began = time.time()
    time.sleep(1.2)


def stop():
    global recorder
    if not recorder:
        return
    sh("pkill -INT screenrecord")
    try:
        recorder.wait(20)
    except subprocess.TimeoutExpired:
        recorder.kill()
    recorder = None
    time.sleep(1.2)
    subprocess.run(["adb", "pull", f"/sdcard/{scene}-{part}.mp4", str(OUT / f"{scene}-{part}.mp4")], capture_output=True, timeout=300)
    sh(f"rm /sdcard/{scene}-{part}.mp4")


def shot(name):
    global shots
    shots += 1
    (OUT / "shots").mkdir(exist_ok=True)
    png = subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout
    (OUT / "shots" / f"{int(time.time())}-{scene}-{name}.png").write_bytes(png)


def nodes():
    found = []
    for tag in re.findall(r"<node [^>]*>", d.dump_hierarchy()):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        box = list(map(int, re.findall(r"-?\d+", at.get("bounds", ""))[:4]))
        if len(box) == 4 and box[3] > box[1]:
            found.append({"says": [t.replace("&amp;", "&") for t in (at.get("text", ""), at.get("content-desc", "")) if t], "class": at.get("class", "").split(".")[-1],
                          "box": box, "x": (box[0] + box[2]) // 2, "y": (box[1] + box[3]) // 2})
    return found


def find(label, wait=15, inside=(0, 2400)):
    end = time.time() + wait
    while True:
        for n in nodes():
            if inside[0] < n["y"] < inside[1] and any(re.fullmatch(label, t, re.S) for t in n["says"]):
                return n
        if time.time() > end:
            return None
        time.sleep(0.3)


def press(label, wait=15, then=1.0, inside=(0, 2400)):
    at = find(label, wait, inside)
    if not at:
        shot("missing")
        raise RuntimeError(f"not on the screen: {label}")
    mark(f"tap {label}")
    sh(f"input tap {at['x']} {at['y']}")
    time.sleep(then)
    return at


def swipe(up=600, ms=450, y=1400):
    sh(f"input swipe 1062 {y} 1062 {y - up} {ms}")
    time.sleep(0.8)


def reach(label, tries=12, up=500):
    for _ in range(tries):
        at = find(label, 0.6)
        if at and FORM[0] < at["y"] < FORM[1]:
            return at
        swipe(-up if at and at["y"] <= FORM[0] else up)
    shot("not-reached")
    raise RuntimeError(f"cannot be reached: {label}")


def top():
    for _ in range(4):
        swipe(-1100, 180, y=500)


def write(text):
    """Text arrives a few words at a time, the way it looks when a person types."""
    mark("type")
    field = d(className="android.widget.EditText", instance=0)
    step = max(3, len(text) // 16)
    for end in range(step, len(text) + step, step):
        field.set_text(text[:end])
    mark("typed")
    time.sleep(0.8)


def key():
    sh("pm clear com.opdapk")
    sh("pm grant com.opdapk android.permission.POST_NOTIFICATIONS")
    sh("am start -W -n com.opdapk/.MainActivity")
    find("Use an Open Design key", 40)
    rec()
    time.sleep(2)
    press("Use an Open Design key", then=2)
    stop()
    d(className="android.widget.EditText", instance=0).set_text(KEY)
    time.sleep(1)
    rec()
    press("Connect", then=1)
    if not find("Describe the picture", 40):
        raise RuntimeError("the key was not accepted")
    mark("studio")
    time.sleep(3)


def add(name):
    """A screenshot of the finished game goes from the phone's files into the library."""
    press("Library", then=1.5, inside=(2150, 2400))
    press("Add a file|Upload files", then=2)
    if not find(re.escape(name), 1.5):
        press("Show roots", then=1.2)
        press("Downloads", then=1.5)
    press(re.escape(name), then=1)
    if not find("Added to the library", 40):
        raise RuntimeError("the file was not added")
    mark("added")
    time.sleep(1.5)
    sh("input keyevent 4")
    time.sleep(2.5)
    shot("added")


def pick_model(name):
    at = reach("Change the model")
    mark("tap Change")
    sh(f"input tap {at['x']} {at['y']}")
    time.sleep(1.8)
    for _ in range(16):
        at = find(re.escape(name), 0.5, (150, 2250))
        if at:
            mark(f"tap {name}")
            time.sleep(0.7)
            sh(f"input tap {at['x']} {at['y']}")
            time.sleep(1.6)
            return
        swipe(620, 500, y=1900)
    raise RuntimeError(f"no such model: {name}")


def length(seconds):
    """Taps along the slider until it shows the wanted number of seconds."""
    reach("Length")
    shown = lambda: next(int(m.group(1)) for n in nodes() for t in n["says"] for m in [re.fullmatch(r"(\d+) seconds?", t)] if m)
    bar = next(n for n in nodes() if n["class"] == "SeekBar")
    left, right, was = bar["box"][0] + 26, bar["box"][2] - 26, shown()
    x, got = left + (right - left) * (seconds - 3) / 42, was
    for _ in range(12):
        sh(f"input tap {int(x)} {bar['y']}")
        time.sleep(0.8)
        got = shown()
        mark(f"length {got}")
        if got == seconds:
            return
        x += (seconds - got) * (right - left) / 42
    raise RuntimeError(f"the clip would be {got} seconds long")


def options(wanted):
    reach("More options")
    if not find("Resolution|Generate audio", 0.6) or not find("Resolution", 0.6, FORM):
        at = find("More options", 1)
        if not any(n["y"] > at["y"] + 60 and n["class"] == "EditText" for n in nodes()):
            under = [t for n in nodes() for t in n["says"] if 0 < n["y"] - at["y"] < 70 and "," in t]
            if under:
                mark("tap More options")
                sh(f"input tap {at['x']} {at['y']}")
                time.sleep(1.2)
    for label, choice in wanted.items():
        head = reach(label, up=350)
        if head["y"] > 1700:
            swipe(300)
            head = reach(label)
        at = next(n for n in nodes() if choice in n["says"] and 40 < n["y"] - head["y"] < 260)
        mark(f"tap {label}: {choice}")
        sh(f"input tap {at['x']} {at['y']}")
        time.sleep(1)


def make(name):
    """One generation: words, references, model and options, then the price, the wait and the result."""
    want = PLAN[name]
    press("Studio", then=1, inside=(2150, 2400))
    if find("Back to jobs", 0.8):
        press("Back to jobs", then=1)
    press("Generate", then=1.2, inside=(230, 350))
    top()
    press(want["kind"], then=1.2, inside=(400, 620))
    write(want["prompt"])
    shot("prompt")
    pick_model(want["model"])
    for n in range(9):  # references left over from the last form
        old = find("Remove .*", 0.6)
        if not old:
            break
        sh(f"input tap {old['x']} {old['y']}")
        time.sleep(0.8)
    if want.get("pictures"):
        at = reach("Choose")
        mark("tap Choose")
        sh(f"input tap {at['x']} {at['y']}")
        time.sleep(1.8)
        shot("references")
        for picture in want["pictures"]:
            press(picture, 8, then=0.9)
        press("Done", then=1.5)
    if want.get("shape"):
        row = reach("1 by 1|Let the model choose the shape")
        for _ in range(6):  # the shapes are a row that scrolls sideways
            at = find(re.escape(want["shape"]), 0.6)
            if at and at["x"] < 1000:
                break
            sh(f"input swipe 900 {row['y']} 380 {row['y']} 350")
            time.sleep(0.8)
        mark("tap shape")
        sh(f"input tap {at['x']} {at['y']}")
        time.sleep(1)
    if want.get("seconds"):
        length(want["seconds"])
        shot("length")
    if want.get("options"):
        options(want["options"])
        shot("options")
    press("Generate " + want["kind"].lower(), then=1, inside=(1800, 2150))  # an option can be called "Generate audio"
    if not find("Confirm generation", 20):
        shot("no-price")
        raise RuntimeError("no price sheet")
    time.sleep(1.5)
    said = " / ".join(t for n in nodes() for t in n["says"])
    mark("price: " + said[:500])
    shot("price")
    quote = re.search(r"Estimate(?: range)? / ([^/]*)", said)  # one price, or the lowest and the highest
    cost = max(map(float, re.findall(r"\$(\d+(?:\.\d+)?)", quote.group(1))), default=None) if quote else None
    if cost and "tokens" in quote.group(1):
        cost *= want["million_tokens"]
    if cost is None or cost > want["at_most"]:
        raise RuntimeError(f"it would cost {cost}, at most {want['at_most']}: not bought")
    mark(f"cost {cost:.2f}")
    if os.environ.get("DRY"):
        sh("input keyevent 4")
        return
    time.sleep(1.5)
    press("Confirm", then=1)
    mark("confirmed")
    if os.environ.get("NOWAIT"):  # watch:KIND shows the result later
        time.sleep(12)
        shot("sent")
        return
    end, first = time.time() + want.get("wait", 900), True
    while time.time() < end:
        said = [t for n in nodes() for t in n["says"]]
        if "Done" in said and "Back to jobs" in said:
            break
        if any(w in said for w in ("Failed", "Error", "Refused", "Timed out", "Cancelled", "Canceled")):
            shot("failed")
            raise RuntimeError("stopped: " + " / ".join(said)[:400])
        if first and time.time() - began > 120:
            stop()  # the wait itself is not worth filming
            first = False
        time.sleep(2)
    else:
        shot("late")
        raise RuntimeError("still running")
    if not recorder:
        rec()
    mark("done")
    time.sleep(3)
    shot("done")
    if want["kind"] != "Image":
        at = find("Play", 2)
        sh(f"input tap {at['x']} {at['y']}" if at else "input tap 540 1000")
        mark("tap Play")
        time.sleep(8)
        shot("played")


def watch(kind):
    """The newest finished video or audio, played from the list of jobs."""
    press("Studio", then=1, inside=(2150, 2400))
    if find("Back to jobs", 0.8):
        press("Back to jobs", then=1)
    press("Jobs", then=1.5, inside=(230, 350))
    shot("jobs")
    press(kind + " generation", 8, then=2)
    at = find("Play", 8)
    sh(f"input tap {at['x']} {at['y']}" if at else "input tap 540 1000")
    mark("tap Play")
    time.sleep(10)
    shot("watched")


def library():
    if find("Back to jobs", 1):
        press("Back to jobs", then=1)
    press("Library", then=3, inside=(2150, 2400))
    shot("library")
    time.sleep(3)


failed = 0
for step in sys.argv[3:]:
    what, _, name = step.partition(":")
    scene, part = step.replace(":", "-").replace(".jpg", "").replace(".png", ""), 0
    try:
        if what != "key":
            rec()
        {"key": key, "add": add, "make": make, "watch": watch, "library": library}[what](*([name] if name else []))
    except Exception as e:
        failed += 1
        print(f"!! {step}: {e}".replace(KEY, "[key]"), flush=True)
        traceback.print_exc()
        shot("failed")
        stop()
        break
    stop()
sys.exit(failed)
