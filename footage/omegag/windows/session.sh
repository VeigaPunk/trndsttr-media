#!/usr/bin/env bash
# Runs as the WSL user: the tmux session that is filmed.
cd ~/omegaG
tmux new-session -d -s work -n code -x 190 -y 45 'vim src/mapper.rs'
tmux new-window -t work -n git 'git log --graph --stat --color --format="%h %s" | head -200 | less -R'
tmux new-window -t work -n top htop
tmux new-window -t work -n shell
tmux new-window -t work -n config 'vim /mnt/c/Users/*/AppData/Roaming/ds4cc/config.toml'
tmux select-window -t work:1
sleep 2; tmux list-windows
nohup sleep 3600 > /dev/null 2>&1 &
