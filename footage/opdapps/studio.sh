#!/bin/bash
# Makes the photos of a plan in OPD Studio on the phone of a Vercel Sandbox and films it.   studio.sh PLAN NAME...
# Run it inside a sandbox made from vercel-labs/sandbox/android, with OPD_AMR_KEY and VIEWER_URL set. The log goes to /tmp/film.log.
set -u
here=$(cd "$(dirname "$0")" && pwd)
plan=$1; shift
exec > >(tee /tmp/film.log) 2>&1
umask 077
android-up --wait ${VIEWER_URL:+--url "$VIEWER_URL"} > /tmp/phone.txt 2>&1 || { sed 's/#token=.*/#token=[hidden]/' /tmp/phone.txt; exit 1; }
sed -n 's/^LIVE_URL=//p' /tmp/phone.txt > /tmp/live-url.txt
adb shell wm size 1080x2400
adb shell wm density 420
adb shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.gestural
curl -sSfL -o /tmp/studio.apk https://veigapunk.dev/get/opd-studio.apk || exit 1
adb install -g /tmp/studio.apk
adb shell settings put global hide_error_dialogs 1
adb shell settings put system show_touches 1
adb shell settings put global sysui_demo_allowed 1
for c in "enter" "clock -e hhmm 1000" "battery -e level 100 -e plugged false" "network -e wifi show -e level 4 -e fully true -e mobile hide" "notifications -e visible false"; do
  adb shell am broadcast -a com.android.systemui.demo -e command $c >/dev/null
done
pip install -q --break-system-packages 'uiautomator2==3.*'
name=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
out=/tmp/www/$name/take; mkdir -p "$out"; : > /tmp/www/index.html
setsid python3 -m http.server 8090 --directory /tmp/www > /dev/null 2>&1 < /dev/null &
echo "take folder /$name/take"
python3 "$here/../opdgames/studio.py" "$out" "$plan" key
for photo; do python3 "$here/../opdgames/studio.py" "$out" "$plan" "make:$photo"; done
python3 "$here/../opdgames/studio.py" "$out" "$plan" library
sudo -n tar -C "/proc/$(pgrep -xo com.opdapk)/root/data/data/com.opdapk" --exclude='*key*' -cf "$out/files.tar" files
tar -C "$out" -cf "/tmp/www/$name/take.tar" .
echo "take: port 8090, /$name/take.tar, $(stat -c %s "/tmp/www/$name/take.tar") bytes"
