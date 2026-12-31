"""Films OPD Code on a connected Android device or emulator.   python film.py OUT LANG [SCENE...]

A scene called `join:NAME` goes on with the build that is already running in the app, as scene NAME, in the same OUT.

Needs adb, uiautomator2, the app installed, and the key in OPD_AMR_KEY. Gives OUT/<scene>-<part>.mp4
and OUT/events.json, the second of its recording at which each step happened. Nothing records while
the key is entered, and it is never printed or written to a file.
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

from tell import tell

APP = "com.opdcode"
OUT, LANG = Path(sys.argv[1]), sys.argv[2]
PLAN = json.loads(Path(os.environ.get("FILM_PLAN") or Path(__file__).parent / "plan.json").read_text())
SAY, MODELS = PLAN[LANG], PLAN["models"]
NOBODY = {"pt": "Decida você, com bom gosto.", "en": "You decide, with good taste."}[LANG]
START = time.time()
# With a scene to join, or FILM_AGAIN set, the app is already set up and OUT has earlier recordings.
JOINED = "FILM_AGAIN" in os.environ or any(name.startswith("join:") for name in sys.argv[3:])
KEY = os.environ.get("OPD_AMR_KEY", "\0") if JOINED else os.environ["OPD_AMR_KEY"]  # joining types no key
events, scene, part, began, recorder, shots = {}, "setup", 0, time.time(), None, 0

if JOINED and (OUT / "events.json").exists():
    events = json.loads((OUT / "events.json").read_text())
    shots = len(list((OUT / "shots").glob("*.png")))

d = u2.connect()
d.jsonrpc.setConfigurator({"waitForIdleTimeout": 0, "waitForSelectorTimeout": 0, "actionAcknowledgmentTimeout": 100, "scrollAcknowledgmentTimeout": 200})


def sh(command, timeout=60):
    return subprocess.run(["adb", "shell", command], capture_output=True, timeout=timeout).stdout.decode(errors="replace")


def mark(what):
    events.setdefault(f"{scene}-{part}" if recorder else f"{scene}-off", []).append([round(time.time() - began, 2), what])
    print(f"{scene}-{part} {time.time() - began:6.1f} {what}", flush=True)
    tell(f"{scene}: {what}, {int(time.time() - START) // 60}:{int(time.time() - START) % 60:02d}")
    (OUT / "events.json").write_text(json.dumps(events, indent=1, ensure_ascii=False))


def rec(name=None):
    global scene, part, recorder, began
    stop()
    if name:
        scene, part = name, 0
    part += 1
    clear()
    recorder = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", "175", f"/sdcard/{scene}-{part}.mp4"])
    began = time.time()
    time.sleep(1.2)


def stop():
    global recorder
    if not recorder:
        return
    mark("stop")
    sh("pkill -INT screenrecord")
    try:
        recorder.wait(20)
    except subprocess.TimeoutExpired:
        recorder.kill()
    recorder = None
    time.sleep(1.2)
    name = f"{scene}-{part}.mp4"
    subprocess.run(["adb", "pull", f"/sdcard/{name}", str(OUT / name)], capture_output=True, timeout=300)
    sh(f"rm /sdcard/{name}")


def shot(name):
    global shots
    shots += 1
    stem = OUT / "shots" / f"{shots:03d}-{scene}-{name}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    png = subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout
    stem.with_suffix(".png").write_bytes(png)
    try:
        stem.with_suffix(".xml").write_text(d.dump_hierarchy().replace(KEY, "[key]"))
    except Exception as e:
        print("no tree", type(e).__name__, flush=True)


def look(label, exact=False):
    """The middle of what says `label`, or None."""
    for how in (("text", "description") if exact else ("text", "description", "textContains", "descriptionContains")):
        at = d(**{how: label})
        try:
            if at.exists:
                left, top, right, bottom = (at.info["bounds"][k] for k in ("left", "top", "right", "bottom"))
                if bottom > top:
                    return (left + right) // 2, (top + bottom) // 2
        except Exception:
            pass
    clear()
    return None


def clear():
    """Closes the emulator's own "isn't responding" dialogs, which lie over the app."""
    try:
        close = d(text="Close app")
        if close.exists:
            mark("closed a system dialog")
            close.click()
            time.sleep(1)
    except Exception:
        pass


def wait(label, seconds=20, exact=False):
    end = time.time() + seconds
    while time.time() < end:
        at = look(label, exact)
        if at:
            return at
        time.sleep(0.3)
    return None


def press(label, seconds=20, then=1.0, exact=False, need=True):
    at = wait(label, seconds, exact)
    if not at:
        shot("missing-" + re.sub(r"\W+", "-", label)[:30])
        if need:
            raise RuntimeError(f"not on the screen: {label}")
        return False
    mark(f"tap {label}")
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(then)
    return True


def reach(label, tries=12, up=500):
    for _ in range(tries):
        at = look(label)
        if at and 260 < at[1] < 2150:
            return at
        swipe(up)
    return look(label)


def swipe(up=700, ms=500, x=1040, y=1500):
    sh(f"input swipe {x} {y} {x} {y - up} {ms}")
    time.sleep(0.8)


def hide():
    """Puts the keyboard away. Text is set through accessibility, so nobody types on it."""
    for _ in range(3):
        if "mInputShown=true" not in sh("dumpsys input_method | grep mInputShown"):
            return
        sh("input keyevent 4")
        time.sleep(0.9)


def write(text, nth=0):
    """Types into the field in focus the way it looks when a person types: a few letters more each time."""
    hide()
    mark("type")
    field = d(className="android.widget.EditText", focused=True)
    if not field.exists:
        field = d(className="android.widget.EditText", instance=nth)
    step = max(2, len(text) // 14)  # a field takes seconds to set, so a few steps
    for end in range(step, len(text) + step, step):
        field.set_text(text[:end])
    mark("typed")
    hide()


def busy():
    return look("Stop", exact=True) is not None


def finish(minutes=12):
    """Waits for the build, answering what it asks. Films the first part only; the caller films the end."""
    end, quiet = time.time() + minutes * 60, 0
    while time.time() < end:
        if recorder and time.time() - began > 150:
            stop()
        tell(f"{scene}: the model is building, {int(time.time() - START) // 60} min in", every=90)
        if look("Or write your own answer below"):
            shot("question")
            mark("question")
            d(className="android.widget.EditText").set_text(NOBODY)
            hide()
            time.sleep(0.6)
            press("Answer", 5, exact=True, need=False)
            time.sleep(4)
            continue
        for again in ("Continue", "Try again"):
            if not busy() and look(again, exact=True):
                shot("pause")
                press(again, 3, exact=True, need=False)
                time.sleep(4)
                quiet = 0
        if busy():
            quiet = 0
        else:
            quiet += 1
            if quiet >= 4:
                mark("done")
                return True
        time.sleep(1.5)
    shot("too-long")
    press("Stop", 3, exact=True, need=False)
    return False


def allow():
    if wait("Allow", 5, exact=True):
        press("Allow", 2, exact=True, need=False)


def model(name):
    """In the list of models: looks for it by name and picks exactly that one."""
    wait("Search models", 20)
    time.sleep(1)
    press("Search models", 10, then=0.6)
    write(name.split("-1214")[0])
    time.sleep(1.5)
    shot("models")
    hits = [e for e in d.xpath('//*[@text!=""]').all() if e.text.strip().lower() == name and "EditText" not in e.info.get("className", "")]
    if hits:
        x, y = hits[0].center()
        mark(f"tap {name}")
        sh(f"input tap {x} {y}")
    else:
        rows = [e for e in d.xpath('//*[@text!=""]').all() if "eco" not in e.text.lower() and all(w in re.sub(r"[^a-z0-9.]", "", e.text.lower()) for w in name.split("-")) and "EditText" not in e.info.get("className", "")]
        if not rows:
            raise RuntimeError(f"no model {name}")
        x, y = rows[0].center()
        mark(f"tap {rows[0].text}")
        sh(f"input tap {x} {y}")
    time.sleep(1.5)


def effort(name):
    """How long the model may think, as the plan says: {"effort": {"deepseek-v4.1-flash-1214": "Max"}}. OPD Code 0.4.0 or newer."""
    level = PLAN.get("effort", {}).get(name)
    if not level or look(f"{level} effort", exact=True):
        return
    press("Effort", 8, then=1.4, exact=True)
    shot("effort")
    press(level, 5, then=1.4, exact=True)
    if not wait(f"{level} effort", 5, exact=True):
        raise RuntimeError(f"the effort is not {level}")


def key():
    for _ in range(12):  # a phone that has just started is busy, and its launcher may hang
        clear()
        time.sleep(2)
    if not wait("Watch it get built", 60):
        raise RuntimeError("the first screen did not come")
    shot("first")
    rec("start")
    time.sleep(4)
    swipe(500, 900)
    time.sleep(1.5)
    swipe(-500, 900)
    mark("first screen")
    stop()
    at = reach("omp pass key")
    if not at:
        raise RuntimeError("the key field cannot be reached")
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(1)
    hide()
    d(className="android.widget.EditText").set_text(KEY)
    time.sleep(1.5)
    hide()
    # The button starts below the fold, and stays there while the key field is long.
    if not reach("Check key and start", up=350):
        shot("no-button")
        raise RuntimeError("the button that checks the key cannot be reached")
    rec()
    press("Check key and start", 20, then=0.5)
    if not wait("What should we make?", 60):
        raise RuntimeError("the key was not accepted")
    mark("home")
    time.sleep(3)
    shot("home")
    stop()


def home():
    sh(f"am start -n {APP}/.MainActivity")
    time.sleep(2)
    for _ in range(5):
        if wait("What should we make?", 3):
            return
        sh("input keyevent 4")
        time.sleep(1)


def system(name):
    press("Design system", 10, then=1.2)
    swipe(900, 800)
    swipe(900, 800)
    press("Search 29 systems", 5, then=0.6, need=False) or [swipe(-1500, 200) for _ in range(3)]
    write(name)
    time.sleep(1)
    shot("systems")
    hits = [e for e in d.xpath('//*[@text!=""]').all() if e.text.strip() == name and "EditText" not in e.info.get("className", "")]
    if hits:
        x, y = hits[0].center()
        mark(f"tap {name}")
        sh(f"input tap {x} {y}")
        time.sleep(1.5)
    if not look("What should we make?"):
        shot("system-detail")
        for label in ("Use this design system", "Use this system", "Use it"):
            if look(label):
                press(label, 3, then=1.5)
                break


def templates():
    home()
    rec("templates")
    press("Template", 10, then=1.5)
    for _ in range(4):
        swipe(800, 900)
        time.sleep(0.5)
    shot("templates")
    sh("input keyevent 4")
    time.sleep(1)
    stop()


def build(name, request, who, look_of=None, minutes=12):
    home()
    rec(name)
    time.sleep(1)
    press("Describe a page", 15, then=1)
    write(request)
    time.sleep(1)
    if look_of:
        try:
            system(look_of)
        except Exception as e:
            print("system:", e, flush=True)
            home()
    at = look("Pick a model") or look("Model", exact=True)
    mark("tap model")
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(1.2)
    model(who)
    effort(who)
    shot("ready")
    reach("Build it")
    press("Build it", 15, then=2)
    allow()
    mark("building")
    shot("building")
    time.sleep(35)
    if name in ("site", "runner"):
        press("Code", 5, then=8, exact=True, need=False)
        shot("code-live")
        press("Chat", 5, then=2, exact=True, need=False)
    ok = finish(18 if name == "site" else minutes)
    rec()
    time.sleep(1)
    shot("built")
    return ok


def leave():
    """Out of the full screen and back to the chat."""
    for _ in range(6):
        if look("Leave full screen", exact=True):
            press("Leave full screen", 3, exact=True)
        if look("Chat", exact=True):
            break
        sh("input keyevent 4")
        time.sleep(1.2)
    press("Chat", 5, then=1.5, exact=True, need=False)


def tour(name):
    """Walks through a website or an app as the plan says: full, down N, up N, top, wait S, tap WORDS, at X Y, type WORDS."""
    for turn, step in enumerate(SAY["tour"][name]):
        what, _, more = step.partition(" ")
        if what == "full":
            press("Full screen", 8, then=4, exact=True, need=False)
        elif what in ("down", "up"):
            for _ in range(int(more or 1)):
                swipe(760 if what == "down" else -760, 1000, x=540)
                time.sleep(0.7)
        elif what == "top":
            for _ in range(8):
                swipe(-1300, 160, x=540, y=700)
        elif what == "wait":
            time.sleep(float(more))
        elif what == "at":
            mark(f"tap {more}")
            sh(f"input tap {more}")
            time.sleep(1.8)
        elif what == "type":
            write(more)
            hide()
            time.sleep(1)
        elif what == "tap" and not press(more, 6, then=1.8, need=False):
            print(f"no {more} in {name}", flush=True)
        shot(f"{name}-{turn}-{what}")
    stop()


def try_game(name):
    """A first look at a game inside the app: opens it, starts it and swipes the way a runner is played."""
    time.sleep(4)  # the line with the tokens of this request
    shot("summary-" + name)
    open_page()
    if "tour" in SAY:
        return tour(name)
    press("Full screen", 8, then=6, exact=True, need=False)
    spots = SAY.get("spots", {})  # where the buttons are, for a game that does not name them to the phone
    if LANG != "en":  # the phone is in English, and so are its games at first
        if look(LANG.upper(), exact=True):
            press(LANG.upper(), 3, then=2, exact=True, need=False)
        elif "lang" in spots:
            mark("tap the language")
            sh("input tap {} {}".format(*spots["lang"]))
            time.sleep(2)
    shot("title-" + name)
    for label in SAY["play"]:
        at = look(label, exact=True)
        if at:
            mark(f"tap {label}")
            sh(f"input tap {at[0]} {at[1]}")
            break
    else:
        mark("tap play")
        sh("input tap {} {}".format(*spots.get("play", [540, 1200])))
    time.sleep(1.5)
    shot("play-" + name)
    for x, y, dx, dy, ms in SAY.get("moves") or [(540, 1300, dx * 330, dy * 330, 90) for dx, dy in [(0, -1), (1, 0), (0, -1), (-1, 0), (-1, 0), (0, 1), (1, 0), (0, -1)] * 2]:
        sh(f"input swipe {x} {y} {x + dx} {y + dy} {ms}")
        time.sleep(0.35)
    shot("played-" + name)
    stop()


def runner():
    """The whole game from one request, by DeepSeek."""
    if "zip" in PLAN:  # the request goes to the project that was imported
        return polish("runner", "deepseek")
    build("runner", SAY["runner"], MODELS["deepseek"], minutes=35)
    try_game("runner")


def photos():
    """A new project from a zip in the phone's downloads, which holds the pictures for the page."""
    home()
    rec("photos")
    time.sleep(1)
    press("More ways to start", 8, then=1.2, exact=True)
    shot("home-menu")
    press("Import a project from a zip file", 6, then=2.5)
    if not look(PLAN["zip"]):
        press("Show roots", 6, then=1.2, need=False)
        press("Downloads", 6, then=1.5, need=False)
    shot("files")
    press(PLAN["zip"], 8, then=5)
    shot("imported")
    press("Code", 5, then=3, exact=True, need=False)
    shot("imported-files")
    press("Chat", 5, then=1.5, exact=True, need=False)
    stop()


def polish(name, who="kimi"):
    """The same game again in the same chat, now with Kimi."""
    leave()
    rec(name)
    at = look("Model", exact=True) or look("Pick a model")
    mark("tap model")
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(1.2)
    model(MODELS[who])
    effort(MODELS[who])
    shot(who)
    if not press("What should change?", 6, then=1.2, need=False):  # a chat with nothing in it asks something else
        at = d(className="android.widget.EditText").center()
        sh(f"input tap {at[0]} {at[1]}")
        time.sleep(1.2)
    write(SAY[name])
    shot("asked")
    press("Send", 8, then=2, exact=True)
    allow()
    mark("building")
    time.sleep(30)
    finish(35)
    rec()
    try_game(name)


def join(name):
    """The build of `name` that is under way: waits for its end and films the result."""
    global scene, part
    scene, part = name, max([int(p.stem.rsplit("-", 1)[1]) for p in OUT.glob(f"{name}-*.mp4")], default=0)
    finish(35)
    rec()
    try_game(name)


def art():
    polish("art")


def play():
    """The game as it is now, opened and played in the app."""
    leave()
    rec("play")
    try_game("play")


def fix():
    polish("fix")


def feel():
    polish("feel")


def final():
    polish("final")


def open_page():
    if not press("See the page", 8, then=5, need=False):
        press("Preview", 5, then=5, exact=True)
    want = SAY.get("page", "index.html")  # the preview stays on the file it showed last, which can be a script
    if "tour" in SAY and not look(want, exact=True) and not look("Full screen", exact=True):
        at = d.xpath('//*[contains(@text, ".js") or contains(@text, ".css") or contains(@text, ".html")]')
        if at.exists:
            x, y = at.center()
            sh(f"input tap {x} {y}")
            time.sleep(1.5)
            shot("which-page")
            press(want, 5, then=4, need=False)
    shot("page")


def pages(names, full=True):
    """Leafs through the finished pages in the preview."""
    if full:
        press("Full screen", 8, then=3, exact=True, need=False)
        shot("full")
    for _ in range(5):
        swipe(750, 1100, x=540)
        time.sleep(0.6)
    shot("scrolled")
    for _ in range(5):
        swipe(-1300, 250, x=540)
    for name in names:
        for _ in range(3):
            swipe(-1300, 250, x=540)
        at = look(name)
        if not at:
            at = look("Menu") or look("menu") or look("Abrir menu")
            if at:
                mark("tap menu")
                sh(f"input tap {at[0]} {at[1]}")
                time.sleep(1.5)
                at = look(name)
        if at:
            mark(f"tap page {name}")
            sh(f"input tap {at[0]} {at[1]}")
            time.sleep(3)
            shot("page-" + name)
            for _ in range(4):
                swipe(700, 1100, x=540)
                time.sleep(0.5)
            shot("page-end-" + name)
        else:
            print("no page", name, flush=True)


def site():
    build("site", SAY["site"], MODELS["deepseek"], "Linear")
    open_page()
    pages(["Passeios", "Reserva"] if LANG == "pt" else ["Tours", "Booking"])
    stop()
    # Out of the full screen, then the widths, the code and the next request.
    for _ in range(6):
        if look("Leave full screen", exact=True):
            press("Leave full screen", 3, exact=True)
        if look("Shown at"):
            break
        sh("input keyevent 4")
        time.sleep(1.2)
    rec("widths")
    press("index.html", 3, then=1, need=False)
    if look("Shown at"):
        for width in ("Tablet", "Desktop"):
            press("Shown at", 5, then=1)
            press(width, 5, then=4, exact=True, need=False)
            shot(width)
        press("Shown at", 5, then=1)
        press("Phone", 5, then=2, exact=True, need=False)
    press("Code", 5, then=2.5, exact=True)
    shot("files")
    press("index.html", 5, then=2, need=False)
    for _ in range(3):
        swipe(800, 900)
    shot("code")
    stop()


def refine():
    """The same site again, now with Kimi."""
    press("Chat", 5, then=1.5, exact=True, need=False)
    rec("refine")
    at = look("Model", exact=True)
    mark("tap model")
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(1.2)
    model(MODELS["kimi"])
    shot("kimi")
    if not look("Bring it to life"):
        at = look("Refine the design")
        if at:
            sh(f"input swipe 900 {at[1]} 250 {at[1]} 500")
            time.sleep(1)
    if not (press("Bring it to life", 6, then=1.5, need=False) or press("Refine the design", 6, then=1.5, need=False)):
        # No suggestions after a build that was stopped: the same request, typed.
        press("What should change?", 6, then=1.2)
        write(SAY["refine"])
    shot("asked")
    press("Send", 8, then=2, exact=True)
    mark("building")
    time.sleep(30)
    finish()
    rec()
    open_page()
    pages([])
    stop()
    for _ in range(4):
        if look("Project menu", exact=True):
            break
        sh("input keyevent 4")
        time.sleep(1.2)
    rec("menu")
    press("Project menu", 8, then=2, exact=True)
    shot("menu")
    press("Versions", 5, then=3)
    shot("versions")
    stop()


def toggles():
    """The switches of a page that are still off, top first; a row of days of the week is left alone."""
    found = []
    for e in d.xpath('//*[@checkable="true" and @checked="false"]').all():
        said = e.text or e.info.get("contentDescription") or ""
        x, y = e.center()
        if not re.search(r"\d+ (de|of) \d+|\d{1,2} (de )?[A-Za-z]{3,}", said) and 260 < y < 2100:
            found.append((y, x, said))
    return sorted(found)


def habits():
    build("app", SAY["app"], MODELS["kimi"])
    open_page()
    press("Full screen", 8, then=3, exact=True, need=False)
    shot("app-full")
    # Checks every habit off, which is when the app celebrates.
    for turn in range(14):
        off = toggles()
        if not off:
            if turn > 8 or not d.xpath('//*[@checkable="true"]').exists:
                break
            swipe(420, 1400, x=540)
            off = toggles()
            if not off:
                continue
        y, x, said = off[0]
        mark(f"check {said[:30]}")
        sh(f"input tap {min(x, 500)} {y}")
        time.sleep(1.8)
    mark("all checked")
    shot("app-checked")
    time.sleep(4)
    for _ in range(3):
        swipe(650, 1600, x=540)
        time.sleep(0.8)
    shot("app-end")
    for _ in range(3):
        swipe(-700, 1400, x=540)
        time.sleep(0.6)
    shot("app-top")
    stop()


def usage():
    home()
    rec("usage")
    press("Your projects", 5, then=1, need=False)
    for _ in range(3):
        swipe(600, 900)
    shot("projects")
    stop()
    for _ in range(5):
        swipe(-1300, 200)
    press("Settings and keys", 8, then=1.5)
    press("Keys and usage", 8, then=2.5)
    rec("usage-keys")  # names the end of the key: only to be shown with that part covered
    swipe(500, 900)
    time.sleep(2)
    shot("usage")
    stop()


failed = []
SCENES = {"photos": photos, "runner": runner, "art": art, "play": play, "fix": fix, "feel": feel, "final": final, "templates": templates, "site": site, "refine": refine, "app": habits, "usage": usage}
def joining(name):
    def step():
        join(name)
    step.__name__ = f"join-{name}"
    return step


asked = sys.argv[3:] or [name for name in SCENES if name not in ("fix", "play", "photos")]
steps = [joining(name[5:]) if name.startswith("join:") else SCENES[name] for name in asked]
going = JOINED or os.environ.get("FILM_GO_ON")  # an open chat goes on, with the key already in
for step in steps if going else (key, *steps):
    try:
        step()
    except Exception as e:
        failed.append(step.__name__)
        print(f"!! {step.__name__}: {e}".replace(KEY, "[key]"), flush=True)
        (OUT / f"error-{step.__name__}.txt").write_text(traceback.format_exc().replace(KEY, "[key]"))
        try:
            shot("failed")
            stop()
        except Exception as again:
            print("!!", type(again).__name__, flush=True)
        if step is key:
            break
stop()
tell("not filmed: " + ", ".join(failed) if failed else "filmed", "failure" if failed else "success")
sys.exit("not filmed: " + ", ".join(failed) if failed else 0)
