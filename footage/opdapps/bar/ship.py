"""ship.py OUT.mp4 APK [look] : installs the app on the filming phone, opens it from the app list and orders a round, recorded.
With `look`, records nothing and prints what each screen says, to find the labels."""
import re, subprocess, sys, time
import uiautomator2 as u2
out, apk = sys.argv[1:3]
LOOK = len(sys.argv) > 3
PKG = "io.github.veigapunk.barquintorisco"
def sh(c, t=60): return subprocess.run(["adb", "shell", c], capture_output=True, timeout=t).stdout.decode(errors="replace")
d = u2.connect()
d.jsonrpc.setConfigurator({"waitForIdleTimeout": 0, "waitForSelectorTimeout": 0, "actionAcknowledgmentTimeout": 100, "scrollAcknowledgmentTimeout": 200})
t0 = time.time()
def mark(x): print(f"{time.time() - t0:6.1f} {x}", flush=True)
def says():
    xml = d.dump_hierarchy()
    for m in re.finditer(r'<node[^>]*?text="([^"]*)"[^>]*?class="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="([^"]*)"', xml):
        if m[1] or m[3]: print("   ", m[2].split(".")[-1], repr(m[1][:50]), repr(m[3][:50]), m[4], flush=True)
def look(label):
    for how in ("text", "description", "textContains", "descriptionContains"):
        at = d(**{how: label})
        try:
            if at.exists:
                b = at.info["bounds"]
                if b["bottom"] > b["top"]: return (b["left"] + b["right"]) // 2, (b["top"] + b["bottom"]) // 2
        except Exception: pass
def wait(label, s=12):
    end = time.time() + s
    while time.time() < end:
        at = look(label)
        if at: return at
        time.sleep(.3)
def tap(label, then=1.0, s=12):
    at = wait(label, s)
    if not at:
        mark("MISSING " + label); says(); return False
    mark("tap " + label); sh(f"input tap {at[0]} {at[1]}"); time.sleep(then); return True
def field(n, text):
    f = d(className="android.widget.EditText", instance=n)
    b = f.info["bounds"]; sh(f"input tap {(b['left'] + b['right']) // 2} {(b['top'] + b['bottom']) // 2}"); time.sleep(.8)
    mark("type " + text); sh(f"input text {text}"); time.sleep(.6)
def hide():
    for _ in range(3):
        if "mInputShown=true" not in sh("dumpsys input_method | grep mInputShown"): return
        sh("input keyevent 4"); time.sleep(.9)
subprocess.run(["adb", "uninstall", PKG], capture_output=True)
print(subprocess.run(["adb", "install", apk], capture_output=True).stdout.decode().strip(), flush=True)
sh("input keyevent 3"); time.sleep(2)
rec = None
if not LOOK:
    rec = subprocess.Popen(["adb", "shell", "screenrecord", "--bit-rate", "16000000", "--time-limit", "100", "/sdcard/ship.mp4"])
    t0 = time.time(); time.sleep(1.5)
try:
    sh("input swipe 540 1900 540 600 250"); time.sleep(1.8); mark("app list")
    if LOOK: says()
    if not tap("Bar Quinto", 3.5, 6):
        sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1"); time.sleep(3.5); mark("opened by command")
    if LOOK: says()
    sh("input tap 540 1340"); time.sleep(1.2); mark("type 7"); sh("input text 7"); time.sleep(.7)
    sh("input keyevent 61"); time.sleep(.8); mark("type Ken")
    for ch in "Ken": sh(f"input text {ch}"); time.sleep(.12)
    time.sleep(.8); sh("input keyevent 66"); mark("open tab"); time.sleep(2.8)
    sh("input tap 992 1092"); mark("item"); time.sleep(1.8)
    sh("input tap 540 2220"); mark("add"); time.sleep(2.2)
    for _ in range(3): sh("input tap 540 2100"); mark("one more"); time.sleep(1.3)
    sh("input tap 796 2260"); mark("tab"); time.sleep(3.5)
finally:
    if rec:
        mark("stop"); sh("pkill -INT screenrecord")
        try: rec.wait(20)
        except subprocess.TimeoutExpired: rec.kill()
        time.sleep(1.2)
        subprocess.run(["adb", "pull", "/sdcard/ship.mp4", out], capture_output=True, timeout=300); sh("rm /sdcard/ship.mp4")
    sh("input keyevent 3")
