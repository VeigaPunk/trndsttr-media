#!/bin/bash
# Films an Android kit on the phone of a Vercel Sandbox.   sandbox.sh KIT [ARG...]
# Runs footage/KIT/host.sh OUT ARG... and serves the take on port 8090. Run it inside a sandbox made
# from the image vercel-labs/sandbox/android. SANDBOX.md has the whole procedure.
set -u
kit=${1:?Usage: sandbox.sh KIT [ARG...]}
shift
here=$(cd "$(dirname "$0")" && pwd)
[ -f "$here/$kit/host.sh" ] || { echo "no Android kit called $kit"; exit 2; }
cd "$here/.." || exit 1
exec > >(tee /tmp/film.log) 2>&1

# The viewer link lets anyone control the phone, so it goes to a file and not to the log.
umask 077
began=$(date +%s)
android-up --wait ${VIEWER_URL:+--url "$VIEWER_URL"} > /tmp/phone.txt 2>&1 || { sed 's/#token=.*/#token=[hidden]/' /tmp/phone.txt; exit 1; }
sed -n 's/^LIVE_URL=//p' /tmp/phone.txt > /tmp/live-url.txt
# The phone is 720x1520. The kits tap and film at the size of a Pixel 6.
adb shell wm size 1080x2400
adb shell wm density 420
adb shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.gestural
adb shell settings put secure immersive_mode_confirmations confirmed  # no "Viewing full screen" card over a game
sleep 3
echo "phone ready after $(($(date +%s) - began)) s"

# The folder's name is the only lock on the take, so the server's front page must not list it.
name=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
out=/tmp/www/$name/take
mkdir -p "$out"
: > /tmp/www/index.html
setsid python3 -m http.server 8090 --directory /tmp/www > /dev/null 2>&1 < /dev/null &

bash "footage/$kit/host.sh" "$out" "$@"
status=$?
tar -C "$out" -cf "/tmp/www/$name/take.tar" .
echo "filmed in $(($(date +%s) - began)) s, exit $status"
echo "take: port 8090, /$name/take.tar, $(stat -c %s "/tmp/www/$name/take.tar") bytes, sha256 $(sha256sum "/tmp/www/$name/take.tar" | cut -d' ' -f1)"
exit $status
