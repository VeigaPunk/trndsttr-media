#!/usr/bin/env bash
# Record omegaG on Hyprland, on a disposable GitHub runner. Runs as root.
#   host.sh IMAGE [ARCHIVE_DATE]
# The kernel's own hid-playstation driver binds a virtual DualSense, so input
# takes the path it takes with a real controller.
set -eux
image=$1 date=${2:-}
here=$(cd "$(dirname "$0")" && pwd)
for m in uinput uhid hid_playstation vkms; do modprobe "$m"; done
cat > /etc/udev/rules.d/99-footage.rules <<'R'
SUBSYSTEM=="input", KERNEL=="event*", MODE="0666"
SUBSYSTEM=="hidraw", MODE="0666"
KERNEL=="uinput", MODE="0666"
SUBSYSTEM=="drm", MODE="0666"
R
udevadm control --reload; udevadm trigger; udevadm settle
chmod 0666 /dev/uinput /dev/dri/* || true
grep -H DRIVER /sys/class/drm/card?/device/uevent || ls -l /sys/class/drm
cp "$here/../pad.py" "$here/pad.py"
mkdir -p "$here/out"; chmod 0777 "$here/out"
docker run --rm --privileged --net=host -v /dev:/dev -v /run/udev:/run/udev \
  -v "$here:/work" -v /tmp/omegag:/omegag:ro -e "ARCHIVE_DATE=$date" "$image" bash /work/container.sh
