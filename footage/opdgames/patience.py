"""Lets a long build run past the time limit of ../opdcode/film.py.

  python patience.py &       while film.py runs: pauses it during a build, answers the app's own "Continue" and
                             "Try again", and wakes it when the app has nothing left to do. Ends with film.py.
  python patience.py --wait  does the same for a build that nobody films, and ends with the build.
"""
import os
import re
import signal
import subprocess
import sys
import time

import uiautomator2 as u2

d = u2.connect()


def film():
    found = subprocess.run(["pgrep", "-f", r"^python3 .*opdcode/film\.py"], capture_output=True, text=True).stdout.split()
    return int(found[0]) if found else None


def see():
    return re.findall(r'(?:text|content-desc)="([^"]+)"', d.dump_hierarchy())


def tap(label):
    at = d(text=label)
    if at.exists:
        at.click()


def calm():
    """Returns when the model has stopped working."""
    quiet, away, began = 0, 0, time.time()
    while quiet < 6:
        try:
            said = see()
        except Exception as e:
            print("no tree", type(e).__name__, flush=True)
            time.sleep(3)
            continue
        if "Stop" in said:
            quiet = away = 0
        else:
            again = next((a for a in ("Continue", "Try again") if a in said), None)
            if again:
                print(time.strftime("%H:%M:%S"), "tap", again, flush=True)
                tap(again)
                quiet = 0
                time.sleep(4)
            elif any("Or write your own answer below" in s for s in said):
                print(time.strftime("%H:%M:%S"), "a question", flush=True)
                break
            elif "Send" in said:
                quiet += 1
            else:  # the chat is out of sight, because someone looks at the code: that says nothing about the model
                away += 1
                if away % 30 == 5:
                    if not d(text="Chat").exists:  # the page fills the screen, and only this button leads back
                        d(description="Leave full screen").click_exists(timeout=2)
                    tap("Chat")
        time.sleep(2)
    print(time.strftime("%H:%M:%S"), f"quiet after {(time.time() - began) / 60:.1f} min", flush=True)


if "--wait" in sys.argv:
    calm()
while film():
    marks = open("/tmp/film.log").read().split("\n")
    last = [m for m in marks if re.match(r"(runner|art|feel|final)-1 ", m)][-1:]
    if not last or not last[0].endswith(" stop") or marks[-2] != last[0]:
        time.sleep(2)
        continue
    pid = film()
    os.kill(pid, signal.SIGSTOP)
    print(time.strftime("%H:%M:%S"), "paused after", last[0], flush=True)
    calm()
    os.kill(pid, signal.SIGCONT)
    time.sleep(25)
