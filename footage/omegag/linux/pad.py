"""Play a pad script: send each line to the virtual controller and log when.

Script lines: `tap BUTTON`, `hold BUTTON MS`, `wait MS`, `swipe X0 Y0 X1 Y1 MS`,
`tilt l|r X Y MS`, `mark TEXT`, `run SHELL`. `#` starts a comment.
"""

import json
import subprocess
import sys
import time

script, fifo_path, log_path = sys.argv[1:4]
fifo = open(fifo_path, "w", buffering=1)
log = open(log_path, "w", buffering=1)
start = time.monotonic()


def note(kind, **data):
    log.write(json.dumps({"t": round(time.monotonic() - start, 4), "wall": time.time(), "kind": kind, **data}) + "\n")


def send(line):
    fifo.write(line + "\n")


def button(name, down):
    if name.startswith("dpad_"):
        send(f"dpad {name[5:] if down else 'none'}")
    else:
        send(f"{'press' if down else 'release'} {name}")
        if name in ("l2", "r2"):
            send(f"trigger {name[0]} {255 if down else 0}")
    note("down" if down else "up", button=name)


def pause(ms):
    time.sleep(float(ms) / 1000)


for raw in open(script):
    words = raw.split("#")[0].split()
    if not words:
        continue
    op, args = words[0], words[1:]
    if op == "tap":
        button(args[0], True); pause(90); button(args[0], False)
    elif op == "hold":
        button(args[0], True); pause(args[1]); button(args[0], False)
    elif op == "wait":
        pause(args[0])
    elif op == "swipe":
        x0, y0, x1, y1, ms = map(float, args)
        n = max(2, int(ms / 8))
        for i in range(n + 1):
            k = i / n; k = k * k * (3 - 2 * k)
            x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
            send(f"touch 0 {int(x)} {int(y)}")
            if i % 4 == 0:
                note("touch", x=x, y=y)
            time.sleep(0.008)
        send("untouch 0"); note("untouch")
    elif op == "tilt":
        send(f"stick {args[0]} {args[1]} {args[2]}")
        note("stick", side=args[0], x=int(args[1]), y=int(args[2]))
        pause(args[3])
        send(f"stick {args[0]} 128 128")
        note("stick", side=args[0], x=128, y=128)
    elif op == "mark":
        note("mark", text=" ".join(args))
    elif op == "run":
        note("run"); subprocess.run(raw.strip()[4:], shell=True)
    else:
        raise SystemExit(f"unknown line: {raw!r}")
note("end")
