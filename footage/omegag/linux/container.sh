#!/usr/bin/env bash
# Inside the Arch container: install the desktop, then run the session as a user.
set -eux
if [ -n "${ARCHIVE_DATE:-}" ]; then
  echo "Server=https://archive.archlinux.org/repos/$ARCHIVE_DATE/\$repo/os/\$arch" > /etc/pacman.d/mirrorlist
fi
pacman -Syu --noconfirm --needed hyprland waybar foot tmux fuzzel wf-recorder grim swaybg seatd \
  ttf-jetbrains-mono-nerd ttf-nerd-fonts-symbols noto-fonts noto-fonts-emoji less inter-font python git neovim btop npm unzip libxkbcommon wtype jq \
  mesa mesa-utils adwaita-cursors chromium procps-ng ffmpeg dbus > /tmp/pacman.log 2>&1 || { tail -30 /tmp/pacman.log; exit 1; }
pacman -Q hyprland aquamarine mesa waybar tmux
npm i -g bun@latest @oh-my-pi/pi-coding-agent > /tmp/npm.log 2>&1 || tail -20 /tmp/npm.log
(cd "$(npm root -g)/bun" && node install.js)
omp --version || true
rm -f /usr/share/applications/{avahi,bssh,bvnc,qv4l2,qvidcap,foot-server,footclient,xgps}*  # clutter in the app launcher
useradd -m -u 1500 dev
curl -sfL https://github.com/VeigaPunk/omegaG/releases/download/v3.3.0/ds4cc-3.3.0-linux-x86_64.tar.gz | tar -xz -C /opt
install -m755 /opt/ds4cc-*/ds4cc /usr/local/bin/ds4cc
ds4cc --version
python /work/fixtures.py /tmp/fixtures
python -u /omegag/tools/linux-e2e/uhid_dualsense.py --fixtures /tmp/fixtures --control /tmp/pad.fifo \
  --stream-hz 250 > /work/out/pad.log 2>&1 &
sleep 2
seatd -u dev > /work/out/seatd.log 2>&1 &
sleep 1; ls -l /run/seatd.sock; chmod 666 /run/seatd.sock
install -d -m700 -o dev -g dev /run/user/1500
su dev -s /bin/bash -c 'bash /work/session.sh' || true
echo quit > /tmp/pad.fifo || true
chmod -R a+rwX /work/out
