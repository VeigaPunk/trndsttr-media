#!/usr/bin/env bash
# Runs as root in the WSL distribution: packages, a user, and a tmux session.
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq tmux git vim htop > /dev/null
id dev || useradd -m -s /bin/bash dev
printf '[user]\ndefault=dev\n' > /etc/wsl.conf
install -o dev -g dev tmux.conf /home/dev/.tmux.conf
su - dev -c 'git clone -q https://github.com/VeigaPunk/omegaG ~/omegaG'
cat > /home/dev/.bashrc <<'R'
PS1='\[\e[38;5;111m\]\W\[\e[0m\] \$ '
alias ls='ls --color=auto'
R
printf 'git log --oneline --graph --color -22\nls src\nwc -l src/*.rs | sort -n | tail -12\ngit show --stat --color HEAD~2 | head -30\ngit diff --stat HEAD~4\ncat packaging/linux/config.toml | head -30\nls website\ngit branch -a\ngit tag | tail -8\n' > /home/dev/.bash_history
chown dev: /home/dev/.bashrc /home/dev/.bash_history
printf 'syntax on\nset number\ncolorscheme desert\nset background=dark\n' > /home/dev/.vimrc; chown dev: /home/dev/.vimrc
