"""Films a build that is under way, while film.py waits for its end.   python peek.py OUT NAME [SECONDS] [FILE]

Shows the code as it is written, or opens FILE and reads down it, then goes back to the chat. Gives OUT/peek-NAME.mp4.
"""
import os
import signal
import subprocess
import sys
import time

import uiautomator2 as u2

out, name, seconds, file = sys.argv[1], sys.argv[2], int((sys.argv[3:] or ["40"])[0]), (sys.argv[4:] or [None])[0]
d = u2.connect()


def tap(text):
    at = d(text=text)
    if at.exists:
        at.click()
        return True


# patience.py takes a chat out of sight for a build that is over, so it waits too.
waiting = [int(p) for p in subprocess.run(["pgrep", "-f", r"^python3 .*patience\.py"], capture_output=True, text=True).stdout.split()]
for pid in waiting:
    os.kill(pid, signal.SIGSTOP)
if d(description="Leave full screen").click_exists(timeout=1):
    time.sleep(1)
if tap("Chat"):
    time.sleep(1.5)
take = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", str(seconds + 6), "/sdcard/peek.mp4"])
time.sleep(3)
tap("Code")
if file and (time.sleep(2) or tap(file)):
    time.sleep(2)
    until = time.time() + seconds - 14
    while time.time() < until:  # a finger that reads, not one that flings
        subprocess.run(["adb", "shell", "input swipe 620 1700 620 900 700"])
        time.sleep(1.1)
    for _ in range(10):  # the tree is empty for a moment after a long scroll
        backs = [b.info["bounds"] for b in d(description="Back")]
        if len(backs) > 1:
            low = max(backs, key=lambda b: b["top"])  # of the file: the upper one leaves the project
            d.click((low["left"] + low["right"]) // 2, (low["top"] + low["bottom"]) // 2)
            break
        time.sleep(1)
    time.sleep(1)
else:
    time.sleep(seconds - 8)
tap("Chat")
take.wait(60)
for pid in waiting:
    os.kill(pid, signal.SIGCONT)
time.sleep(1)
subprocess.run(["adb", "pull", "/sdcard/peek.mp4", f"{out}/peek-{name}.mp4"], capture_output=True)
print("peeked", name)
