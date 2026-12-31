"""Films an installed app on a connected Android phone or emulator.   python phone.py OUT.mp4 LABEL STEP...

It starts on the home screen, opens the app from the app drawer by its LABEL, and goes through the steps:
"tap TEXT" ("tap =TEXT" for something in a bar at the bottom), "wait SECONDS", "scroll PIXELS" (up, slowly, like a finger that reads) and "back".
"""
import subprocess
import sys
import time

import uiautomator2 as u2

out, label, steps = sys.argv[1], sys.argv[2], sys.argv[3:]
d = u2.connect()
d.jsonrpc.setConfigurator({"waitForIdleTimeout": 0, "waitForSelectorTimeout": 0, "actionAcknowledgmentTimeout": 100, "scrollAcknowledgmentTimeout": 200})


def sh(command):
    return subprocess.run(["adb", "shell", command], capture_output=True, text=True, timeout=90).stdout


def find(text, seconds=12, low=1900):
    end = time.time() + seconds
    while time.time() < end:
        for how in ("text", "description", "textContains", "descriptionContains"):
            for at in d(**{how: text}):
                b = at.info["bounds"]
                x, y = (b["left"] + b["right"]) // 2, (b["top"] + b["bottom"]) // 2
                if b["bottom"] - b["top"] < 9:
                    continue
                if y > low:  # it may lie under the app's bar: bring it up first
                    sh(f"input swipe 640 1600 640 {1600 - min(y - low + 260, 1100)} 600")
                    time.sleep(.9)
                    break
                return x, y
        time.sleep(.3)


sh("input keyevent KEYCODE_HOME")
time.sleep(1.5)
took = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", "170", "/sdcard/phone.mp4"])
began = time.time()
time.sleep(1.5)
sh("input swipe 540 1900 540 500 260")
time.sleep(1.2)
failed = False
for step in [f"tap {label}", *steps]:
    kind, _, what = step.partition(" ")
    if kind == "wait":
        time.sleep(float(what))
    elif kind == "scroll":
        sh(f"input swipe 640 1750 640 {1750 - int(what)} 650")
    elif kind == "back":
        sh("input keyevent KEYCODE_BACK")
    else:
        at = find(what[1:], low=9999) if what.startswith("=") else find(what)
        if not at:
            print("not found:", what, "|", " · ".join(x.info["text"] or "" for x in d(className="android.widget.TextView"))[:600])
            failed = True
            break
        sh(f"input tap {at[0]} {at[1]}")
        time.sleep(1.1)
    print(f"{time.time() - began:6.1f} {step}", flush=True)
sh("pkill -INT screenrecord")
took.wait(30)
time.sleep(1)
subprocess.run(["adb", "pull", "/sdcard/phone.mp4", out], capture_output=True)
sys.exit(failed)
