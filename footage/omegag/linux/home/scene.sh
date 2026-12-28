# What is open on each workspace before the show.
export PS1='\[\e[38;5;111m\]\W\[\e[0m\] $ '
echo "PS1='\[\e[38;5;111m\]\W\[\e[0m\] \$ '" > ~/.bashrc
mkdir -p ~/.omp/agent
printf 'symbolPreset: unicode\ncomposer:\n  shape: band\ntheme:\n  dark: titanium\nsetupVersion: 3\n' > ~/.omp/agent/config.yml
python - <<'P'
import struct, zlib
w, h = 1920, 1080
rows = bytearray()
for y in range(h):
    rows.append(0)
    a = y / h
    rows += bytes(v for x in range(w) for v in (int(14 + 40 * a * x / w), int(14 + 14 * a), int(24 + 70 * (1 - a) * (1 - x / w) + 50 * a * x / w)))
c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
open("wall.png", "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(bytes(rows))) + c(b"IEND", b""))
P
swaybg -i ~/wall.png -m fill >/dev/null 2>&1 &
waybar > /work/out/waybar.log 2>&1 &
go() { hyprctl dispatch workspace "$1" | grep -q ok || hyprctl dispatch "hl.dsp.focus({ workspace = $1 })"; }
git config --global core.pager cat
cd ~/projects/omegaG
# Uncommitted edits, so git status and git diff have something to show.
sed -i 's/^dead_zone   = 20/dead_zone   = 14/' README.md
printf '\n# try: horizontal scroll at half speed\n' >> packaging/linux/config.toml
echo '- map R3 to paste' > TODO.md
go 1; foot nvim -c 'set number' src/mapper.rs & sleep 2; foot -D ~/projects/omegaG bash -c 'git log --graph --color --stat --format="%C(yellow)%h%Creset %s" -30 | head -34; exec bash' & sleep 2
go 2; foot btop & sleep 2
go 3; chromium --ozone-platform=wayland --no-first-run --no-default-browser-check --password-store=basic --force-dark-mode --app="file://$HOME/projects/omegaG/website/mapping.html" > /dev/null 2>&1 & sleep 7
go 4; foot -D ~/projects/omegaG bash -c 'tmux -L show -f ~/.config/tmux/tmux.conf new -s work' & sleep 2
T="tmux -L show"
$T rename-window code; $T send-keys -t work 'nvim -c "set number" src/keys.rs' Enter
$T new-window -t work -n log -c ~/projects/omegaG; $T send-keys -t work:log 'git log --oneline --graph --stat -8 | head -40' Enter
$T new-window -t work -n top; $T send-keys -t work:top btop Enter
$T select-window -t work:code
go 1
