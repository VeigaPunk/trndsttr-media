#!/bin/bash
# Installs OPD Studio on the running emulator and films it.   host.sh OUT
# OPD_MODE=mock films a debug build against tools/mock-cloud.py (free, for rehearsals).
# OPD_MODE=real films the released APK against Open Design with the key in OPD_AMR_KEY.
set -u
out=$1
here=$(dirname "$0")
mkdir -p "$out"
if [ "${OPD_MODE:-mock}" = real ]; then
  [ -n "${OPD_AMR_KEY:-}" ] || { echo "OPD_AMR_KEY is not set: add it as a repository secret"; exit 1; }
  curl -sSfL -o /tmp/opd-studio.apk https://github.com/VeigaPunk/opendesignapk/raw/downloads/opd-studio-0.3.0-release.apk
  echo "89ea9e4286b43feb81524434162c0fca68e85250998c1b7939575ec5e715a8c4  /tmp/opd-studio.apk" | sha256sum -c - || exit 1
else
  export OPD_AMR_KEY=pretend-key-1234
  # The live catalogue, so the forms are the ones the real service gives.
  curl -sSf -o opd/research/cloud-fixtures/catalog.json https://amr-api.open-design.ai/api/v1/public/media/catalog || true
  python3 opd/tools/mock-cloud.py --key "$OPD_AMR_KEY" > "$out/mock-cloud.log" 2>&1 &
  adb reverse tcp:8899 tcp:8899
  cp opd/app/build/outputs/apk/debug/app-debug.apk /tmp/opd-studio.apk
fi
sha256sum /tmp/opd-studio.apk | tee "$out/apk.txt"
adb install -g /tmp/opd-studio.apk
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
python3 "$here/film.py" "$out"
timeout 20 adb logcat -b crash -d > "$out/crashes.txt" 2>&1
{ free -m; pgrep -a qemu | cut -c1-80; ls -la /tmp/android-runner 2>&1; sudo dmesg 2>/dev/null | tail -40; } > "$out/host.txt" 2>&1
true
