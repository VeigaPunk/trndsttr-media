#!/bin/bash
# Sets the emulator's language and films the install.   host.sh OUT LANG
set -u
mkdir -p "$1"
adb root; sleep 3; adb wait-for-device
if [ "$2" != en-US ]; then
  adb shell setprop persist.sys.locale "$2"; adb reboot; adb wait-for-device
  until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
  adb root; sleep 3; adb wait-for-device
fi
sleep 45
adb shell "echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line"
adb shell am set-debug-app --persistent com.android.chrome
adb shell pm grant com.android.chrome android.permission.POST_NOTIFICATIONS
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in enter "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
sleep 3; python3 "$(dirname "$0")/film.py" "$1"
true
