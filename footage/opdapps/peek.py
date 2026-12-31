"""Films a build that is under way, while film.py waits for its end.   python peek.py OUT NAME [SECONDS]

Shows the code as it is written, then goes back to the chat. Gives OUT/peek-NAME.mp4.
"""
import subprocess
import sys
import time

import uiautomator2 as u2

out, name, seconds = sys.argv[1], sys.argv[2], int((sys.argv[3:] or ["40"])[0])
d = u2.connect()


def tap(text):
    at = d(text=text)
    if at.exists:
        at.click()
        return True


take = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", str(seconds + 6), "/sdcard/peek.mp4"])
time.sleep(3)
tap("Code")
time.sleep(seconds - 8)
tap("Chat")
take.wait(60)
time.sleep(1)
subprocess.run(["adb", "pull", "/sdcard/peek.mp4", f"{out}/peek-{name}.mp4"], capture_output=True)
print("peeked", name)
