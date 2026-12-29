"""Records the simulator under the name found in DIR/want, until that changes.   python recorder.py UDID DIR"""

import signal
import subprocess
import sys
import time
from pathlib import Path

from tell import tell

udid, folder = sys.argv[1], Path(sys.argv[2])
current, process, going = "", None, True


def end(*_):
    global going
    going = False


signal.signal(signal.SIGTERM, end)
while going or current:
    marks = folder / "marks.tsv"
    if marks.exists() and marks.read_text().strip():
        name, _, what = marks.read_text().strip().splitlines()[-1].split("\t", 2)
        tell(f"{name or 'off camera'}: {what}", every=30)
    want = (folder / "want").read_text().strip() if going and (folder / "want").exists() else ""
    if want != current:
        if process:
            process.send_signal(signal.SIGINT)
            process.wait(60)
        process, current = None, want
        if want:
            log = folder / f"{want}.log"
            process = subprocess.Popen(["xcrun", "simctl", "io", udid, "recordVideo", "--codec=h264", "--force", str(folder / f"{want}.mp4")], stderr=log.open("w"))
            for _ in range(100):
                if "started" in log.read_text().lower():
                    break
                time.sleep(0.1)
            (folder / f"on-{want}").write_text(str(time.time()))
    time.sleep(0.1)
