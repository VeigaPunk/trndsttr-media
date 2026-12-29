#!/bin/bash
# Installs OPD Studio on the running emulator and films it.   host.sh OUT
# OPD_MODE=mock films a debug build against tools/mock-cloud.py (free, for rehearsals).
# OPD_MODE=real films against Open Design with the key in OPD_AMR_KEY.
# The app is the build in opd/ when the workflow made one, and the released APK otherwise.
set -u
out=$1
here=$(dirname "$0")
mkdir -p "$out"
built=opd/app/build/outputs/apk/debug/app-debug.apk
if [ "${OPD_MODE:-mock}" = real ]; then
  [ -n "${OPD_AMR_KEY:-}" ] || { echo "OPD_AMR_KEY is not set: add it as a repository secret"; exit 1; }
else
  export OPD_AMR_KEY=pretend-key-1234
  # The live catalogue, so the forms are the ones the real service gives.
  curl -sSf -o opd/research/cloud-fixtures/catalog.json https://amr-api.open-design.ai/api/v1/public/media/catalog || true
  python3 opd/tools/mock-cloud.py --key "$OPD_AMR_KEY" > "$out/mock-cloud.log" 2>&1 &
  adb reverse tcp:8899 tcp:8899
fi
if [ -f "$built" ]; then
  cp "$built" /tmp/opd-studio.apk
else
  curl -sSfL -o /tmp/opd-studio.apk https://github.com/VeigaPunk/opendesignapk/raw/downloads/opd-studio-0.3.0-release.apk
  echo "89ea9e4286b43feb81524434162c0fca68e85250998c1b7939575ec5e715a8c4  /tmp/opd-studio.apk" | sha256sum -c - || exit 1
fi
sha256sum /tmp/opd-studio.apk | tee "$out/apk.txt"
adb install -g /tmp/opd-studio.apk
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
adb logcat -c
adb logcat -v time '*:W' > /tmp/logcat.txt 2>&1 &
python3 "$here/film.py" "$out"
# What was made, straight from the app's own storage (a debug build lets adb read it).
mkdir -p "$out/media"
for f in $(adb shell run-as com.opdapk find . -type f -size +40k 2>/dev/null | tr -d '\r' | grep -E '/files/[^/]+$' | grep -v -E '\.thumb|thumbnail'); do
  adb exec-out run-as com.opdapk cat "$f" > "$out/media/$(basename "$f")"
done
( cd "$out/media" && for f in *; do [ -f "$f" ] && echo "$(file -b --mime-type "$f") $(stat -c %s "$f") $f"; done ) > "$out/media.txt" 2>&1
# What the phone complained about, without the key should anything have echoed it.
tail -n 600 /tmp/logcat.txt | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/logcat.txt"
timeout 20 adb logcat -b crash -d 2>&1 | sed "s/${OPD_AMR_KEY}/[key]/g" > "$out/crashes.txt"
{ free -m; pgrep -a qemu | cut -c1-80; ls -la /tmp/android-runner 2>&1; sudo dmesg 2>/dev/null | tail -40; } > "$out/host.txt" 2>&1
# The take shows the end of the key in places, and this repository's artifacts are public, so it
# leaves the runner locked with the key itself:
#   openssl enc -d -aes-256-cbc -pbkdf2 -pass env:OPD_AMR_KEY -in take.tar.enc | tar -x
tar -C "$out" -cf /tmp/take.tar . && openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:OPD_AMR_KEY -in /tmp/take.tar -out /tmp/take.tar.enc \
  && find "$out" -mindepth 1 -delete && mv /tmp/take.tar.enc "$out/"
rm -f /tmp/take.tar
true
