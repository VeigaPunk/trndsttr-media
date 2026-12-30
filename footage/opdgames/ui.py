"""Pokes the phone by hand, to learn a screen before filming it.   python ui.py 'tap Generate' 'type words' see 'swipe 600' back

Prints what the screen says after the last step and saves it to $OUT/ui.png. Never shows the key.
"""
import os
import re
import subprocess
import sys
import time

import uiautomator2 as u2

d, key = u2.connect(), os.environ.get("OPD_AMR_KEY", "\0")
sh = lambda c: subprocess.run(["adb", "shell", c], capture_output=True).stdout.decode(errors="replace")


def nodes():
    for tag in re.findall(r"<node [^>]*>", d.dump_hierarchy()):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        box = list(map(int, re.findall(r"-?\d+", at.get("bounds", "[0,0][0,0]"))[:4]))
        said = " | ".join(t for t in (at.get("text", ""), at.get("content-desc", "")) if t)
        if said or at.get("class", "").endswith(("EditText", "SeekBar")):
            yield box, at.get("class", "").split(".")[-1], said.replace(key, "[key]"), at


for step in sys.argv[1:]:
    what, _, rest = step.partition(" ")
    if what == "tap":
        x = y = None
        if re.fullmatch(r"\d+ \d+", rest):
            x, y = map(int, rest.split())
        else:
            for box, _, said, _ in nodes():
                if any(re.fullmatch(rest, part) for part in said.split(" | ")):
                    x, y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
                    break
        if x is None:
            print("not there:", rest)
            break
        sh(f"input tap {x} {y}")
    elif what == "field":
        n, _, text = rest.partition(" ")
        d(className="android.widget.EditText", instance=int(n)).set_text(key if text == "KEY" else text)
    elif what == "swipe":
        sh(f"input swipe 1060 1500 1060 {1500 - int(rest)} 400")
    elif what == "back":
        sh("input keyevent 4")
    elif what == "wait":
        time.sleep(float(rest))
    time.sleep(1.2)
for box, kind, said, at in nodes():
    print(box, kind, said[:160], "ON" if "true" in (at.get("checked"), at.get("selected")) else "")
open(os.environ.get("OUT", "/tmp") + "/ui.png", "wb").write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)
