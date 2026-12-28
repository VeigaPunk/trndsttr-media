#!/bin/bash
# Installs the released APK on the running emulator and films it.   host.sh OUT [SCENE...]
set -u
out=$1
curl -sSfL -o /tmp/blood-browser.apk https://github.com/VeigaPunk/bloodbrowser/releases/download/v0.1.0/blood-browser-0.1.0.apk
mkdir -p "$out"
sha256sum /tmp/blood-browser.apk | tee "$out/apk.txt"
adb install -g /tmp/blood-browser.apk
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
python3 "$(dirname "$0")/film.py" "$@"
true
