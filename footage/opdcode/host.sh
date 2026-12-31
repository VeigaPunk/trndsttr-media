#!/bin/bash
# Installs the released OPD Code on the running emulator and films it.   host.sh OUT LANG [SCENE...]
# Needs the key in OPD_AMR_KEY. The take leaves the runner locked for the holder of take.key.
set -u
out=$1 lang=$2
shift 2
here=$(dirname "$0")
mkdir -p "$out"
[ -n "${OPD_AMR_KEY:-}" ] || { echo "OPD_AMR_KEY is not set: add it as a repository secret"; exit 1; }
curl -sSfL -o /tmp/opd-code.apk "${OPD_CODE_APK:-https://veigapunk.dev/get/opd-code.apk}" || exit 1  # a file:// address films a build that is not released yet
sha256sum /tmp/opd-code.apk | tee "$out/apk.txt"
adb install -g /tmp/opd-code.apk  # with its permissions: the question about notifications can come late and cover the app
adb shell dumpsys package com.opdcode | grep -E 'versionName|versionCode' | tee -a "$out/apk.txt"
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e fully true -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
adb logcat -c
adb logcat -v time '*:W' > /tmp/logcat.txt 2>&1 &
pip install -q --break-system-packages uiautomator2==3.*
adb shell am start -W -n com.opdcode/.MainActivity
timeout "${FILM_LIMIT:-9600}" python3 "$here/film.py" "$out" "$lang" "$@"
filmed=$?
# What was made, from the app's own folder.
adb root; sleep 4
adb exec-out tar -C /data/data/com.opdcode -cf - files --exclude='*key*' --exclude='*python*' 2>/dev/null > "$out/files.tar"
if ! tar -tf "$out/files.tar" 2>/dev/null | grep -q chat.json; then
  # The phone in a Vercel Sandbox has no root shell, but its files can be read from the machine it runs on.
  sudo -n tar -C "/proc/$(pgrep -xo com.opdcode)/root/data/data/com.opdcode" --exclude='*key*' --exclude='*python*' -cf - files > "$out/files.tar"
fi
tail -n 800 /tmp/logcat.txt | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/logcat.txt"
adb logcat -b crash -d 2>&1 | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/crashes.txt"
bash "$here/lock.sh" "$out"
exit $filmed
