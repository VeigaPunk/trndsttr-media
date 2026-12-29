#!/bin/bash
# Installs the released OPD Code on the running emulator and films it.   host.sh OUT LANG
# Needs the key in OPD_AMR_KEY. The take leaves the runner locked for the holder of take.key.
set -u
out=$1 lang=$2
here=$(dirname "$0")
mkdir -p "$out"
[ -n "${OPD_AMR_KEY:-}" ] || { echo "OPD_AMR_KEY is not set: add it as a repository secret"; exit 1; }
curl -sSfL -o /tmp/opd-code.apk https://veigapunk.dev/get/opd-code.apk || exit 1
sha256sum /tmp/opd-code.apk | tee "$out/apk.txt"
adb install /tmp/opd-code.apk
adb shell dumpsys package com.opdcode | grep -E 'versionName|versionCode' | tee -a "$out/apk.txt"
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
# Text is set through accessibility, so an empty keyboard bar would only cover the screen.
for k in $(adb shell ime list -s | tr -d '\r'); do adb shell ime disable "$k"; done
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e fully true -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
adb logcat -c
adb logcat -v time '*:W' > /tmp/logcat.txt 2>&1 &
pip install -q --break-system-packages uiautomator2==3.*
adb shell am start -W -n com.opdcode/.MainActivity
timeout 3900 python3 "$here/film.py" "$out" "$lang"
filmed=$?
# What was made, from the app's own folder.
adb root; sleep 4
adb exec-out tar -C /data/data/com.opdcode -cf - files --exclude='*key*' --exclude='*python*' 2>/dev/null > "$out/files.tar"
tail -n 800 /tmp/logcat.txt | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/logcat.txt"
adb logcat -b crash -d 2>&1 | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/crashes.txt"
bash "$here/lock.sh" "$out"
exit $filmed
