"""Films installing an APK from veigapunk.dev on a connected emulator: film.py OUT

One recording, OUT/take.mp4, and OUT/events.json with the second at which each step happened.
Taps what a person would tap, found by its label in English or Portuguese.
"""

import json
import re
import subprocess
import sys
import time
from html import unescape
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
APP, NAME = "Margin & Mustard", "margin"
events = []


def adb(*args):
    return subprocess.run(["adb", *args], capture_output=True, timeout=90).stdout


def sh(command):
    return adb("shell", command).decode(errors="replace")


def mark(what, *at):
    events.append([round(time.time() - began, 2), what, *at])
    print(events[-1], flush=True)
    (OUT / "events.json").write_text(json.dumps(events, indent=1, ensure_ascii=False))


def shot(name):
    (OUT / f"{len(events):02d}-{name}.png").write_bytes(adb("exec-out", "screencap", "-p"))


def nodes():
    tree = adb("exec-out", "uiautomator", "dump", "/dev/tty").decode(errors="replace")
    found = []
    for tag in re.findall(r"<node [^>]*>", tree):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", at["bounds"])[:4])
        if x2 > x1 and y2 > y1:
            found.append((unescape(at.get("text", "")), unescape(at.get("content-desc", "")), at["class"], (x1 + x2) // 2, (y1 + y2) // 2))
    return found


def find(label, wait=15.0, kind=""):
    end = time.time() + wait
    while True:
        seen = nodes()
        for text, says, cls, x, y in seen:
            if text in ("Wait", "Aguarde", "Esperar"):  # an emulator's own app that hangs
                sh(f"input tap {x} {y}")
        for text, says, cls, x, y in seen:
            if cls.endswith(kind) and any(re.fullmatch(label, s, re.I) for s in (text, says) if s or kind):
                return x, y
        if time.time() > end:
            return None


def press(label, name, wait=15.0, then=1.5, kind=""):
    at = find(label, wait, kind)
    if not at:
        mark(f"missing {name}")
        shot(f"missing-{name}")
        print([n for n in nodes() if n[0] or n[1]], flush=True)
        return False
    time.sleep(0.8)
    mark(name, *at)
    sh(f"input tap {at[0]} {at[1]}")
    time.sleep(then)
    shot(name)
    return True


sh("input keyevent HOME")
time.sleep(2)
camera = subprocess.Popen(["adb", "shell", "screenrecord --bit-rate 12000000 --time-limit 180 /sdcard/take.mp4"])
began = time.time()
time.sleep(2)
mark("open site")
sh("am start -a android.intent.action.VIEW -d https://veigapunk.dev/ com.android.chrome")
time.sleep(9)
for label in ("No thanks|Não.*obrigad.*", "Got it|Ok|Entendi"):
    at = find(label, 1)
    if at:
        sh(f"input tap {at[0]} {at[1]}")
        time.sleep(1)
shot("site")
mark("scroll")
row = None
for _ in range(16):
    row = next((n for n in nodes() if re.fullmatch(f"install {re.escape(APP)}", (n[1] or n[0]), re.I) and 500 < n[4] < 1950), None)
    if row:
        break
    sh("input swipe 540 1700 540 700 350")
    time.sleep(0.5)
shot("row")
mark(*("tap install on the site", *row[3:]) if row else ["missing row"])
if row:
    sh(f"input tap {row[3]} {row[4]}")
time.sleep(2)
shot("after-install")
press("Download anyway|Keep|Fazer (o )?download mesmo assim|Baixar mesmo assim|Manter", "download anyway", 6)
if not press("Open|Abrir", "open file", 12, 3):
    sh("cmd statusbar expand-notifications")
    time.sleep(2)
    shot("shade")
    press(f".*{NAME}.*apk.*", "open notification", 6, 3)
if press("Settings|Configurações|Definições", "settings", 8, 2.5):
    press("Allow from this source|Permitir (desta|dessa|esta) fonte|Autorizar (desta|dessa|esta) fonte", "allow", 8, 2)
    if not find("Install|Instalar", 5):  # most phones go on by themselves
        mark("back")
        sh("input keyevent BACK")
        time.sleep(2)
press("Install|Instalar", "install", 12, 2)
for label, name in (("More details|Mais detalhes", "play protect details"), ("Install anyway|Instalar mesmo assim", "install anyway"), ("Scan app|Verificar app", "scan")):
    if find(label, 2):
        press(label, name, 2)
press("Open|Abrir", "open app", 25, 7)
mark("app")
shot("app")
time.sleep(4)
sh("pkill -INT screenrecord")
camera.wait(30)
time.sleep(2)
adb("pull", "/sdcard/take.mp4", str(OUT / "take.mp4"))
