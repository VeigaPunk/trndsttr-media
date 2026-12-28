#!/usr/bin/env bash
# The desktop session that is filmed. Runs as the unprivileged user "dev".
set -x
cd ~; exec > /work/out/session.log 2>&1
export XDG_RUNTIME_DIR=/run/user/1500 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=Hyprland
export LIBSEAT_BACKEND=seatd LIBGL_ALWAYS_SOFTWARE=1 HYPRLAND_NO_SD_NOTIFY=1 OPENAI_API_KEY=not-a-key ANTHROPIC_API_KEY=not-a-key
card=$(grep -l vkms /sys/class/drm/card?/device/uevent | head -1 | cut -d/ -f5)
[ -n "$card" ] || card=$(readlink -f /sys/class/drm/card* | grep vkms | head -1 | grep -oE 'card[0-9]+' | head -1)
export AQ_DRM_DEVICES=/dev/dri/$card
eval "$(dbus-launch --sh-syntax)"
cp -r /work/home/. ~/
mkdir -p ~/projects && git clone -q https://github.com/VeigaPunk/omegaG ~/projects/omegaG
Hyprland --version | head -3
# omegaG 3.3.0 sends `hyprctl dispatch workspace N`, which Hyprland answers only with a hyprlang config.
cfg=~/.config/hypr/hyprland.conf
Hyprland --config "$cfg" > /work/out/hyprland.log 2>&1 &
for _ in $(seq 40); do s=$(ls $XDG_RUNTIME_DIR/hypr 2>/dev/null | head -1); [ -S "$XDG_RUNTIME_DIR/wayland-1" ] && break; sleep .5; done
export HYPRLAND_INSTANCE_SIGNATURE=$s WAYLAND_DISPLAY=wayland-1
hyprctl version; hyprctl monitors; hyprctl configerrors
echo "== the call omegaG makes for L1/R1"; hyprctl dispatch workspace 2; echo "exit $?"; hyprctl -j activeworkspace | jq -c .id
hyprctl dispatch workspace 1
bash ~/scene.sh
sleep 6
sleep 1; ds4cc --verbose > /work/out/ds4cc.log 2>&1 &
sleep 3
grim /work/out/start.png
wf-recorder -y -r 30 -c libx264 -p preset=ultrafast -p crf=14 -x yuv420p -f /work/out/linux.mp4 > /work/out/rec.log 2>&1 &
rec=$!
sleep 2
python /work/pad.py /work/show.txt /tmp/pad.fifo /work/out/events.jsonl
sleep 1; kill -INT $rec; wait $rec
grim /work/out/end.png; hyprctl clients | grep -E 'class|workspace:'
tail -5 /work/out/ds4cc.log
