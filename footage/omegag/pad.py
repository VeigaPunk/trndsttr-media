"""Play a pad script: send each line to the virtual controller and log when.

Script lines: `tap BUTTON`, `hold BUTTON MS`, `wait MS`, `swipe X0 Y0 X1 Y1 MS`,
`tilt l|r X Y MS`, `mark TEXT`, `run SHELL`. `#` starts a comment.

The pad is a FIFO read by omegaG's uhid_dualsense.py (Linux), or `vigem` for
a virtual DualShock 4 on the ViGEm bus (Windows).
"""

import json
import subprocess
import sys
import time



class DualShock4:
    """Takes the same lines as the FIFO."""

    def __init__(self):
        import vgamepad

        self.vg, self.pad = vgamepad, vgamepad.VDS4Gamepad()
        self.pad.update()
        time.sleep(8)  # Windows installs the device, then omegaG opens it.

    def write(self, line):
        op, *args = line.split()
        buttons, special, dpad = self.vg.DS4_BUTTONS, self.vg.DS4_SPECIAL_BUTTONS, self.vg.DS4_DPAD_DIRECTIONS
        names = {"l1": "SHOULDER_LEFT", "r1": "SHOULDER_RIGHT", "l2": "TRIGGER_LEFT", "r2": "TRIGGER_RIGHT",
                 "l3": "THUMB_LEFT", "r3": "THUMB_RIGHT"}
        if op in ("press", "release") and args[0] in ("ps", "touchpad"):
            getattr(self.pad, f"{op}_special_button")(special[f"DS4_SPECIAL_BUTTON_{args[0].upper()}"])
        elif op in ("press", "release"):
            getattr(self.pad, f"{op}_button")(buttons["DS4_BUTTON_" + names.get(args[0], args[0].upper())])
        elif op == "dpad":
            names = {"up": "NORTH", "down": "SOUTH", "left": "WEST", "right": "EAST", "none": "NONE"}
            self.pad.directional_pad(dpad["DS4_BUTTON_DPAD_" + names[args[0]]])
        elif op == "stick":
            move = self.pad.left_joystick if args[0] == "l" else self.pad.right_joystick
            move(x_value=int(args[1]), y_value=int(args[2]))
        elif op == "trigger":
            (self.pad.left_trigger if args[0] == "l" else self.pad.right_trigger)(int(args[1]))
        else:
            raise SystemExit(f"a DualShock 4 cannot {line!r}")
        self.pad.update()


script, fifo_path, log_path = sys.argv[1:4]
fifo = DualShock4() if fifo_path == "vigem" else open(fifo_path, "w", buffering=1)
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
